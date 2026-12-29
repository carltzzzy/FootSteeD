import time
import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision
from classes.camera.face_matcher import FaceMatcher, SAME_FACE_SCORE
from classes.camera.person import Person
from classes.camera.pet_filter import PetFilter

MINIMUM_SCORE = 0.5  # how sure the AI must be (0 to 1)
SECONDS_BEFORE_PROFILE = 1
SECONDS_BETWEEN_FACE_CHECKS = 0.2  # also how often the profile picture moves
FACES_FOR_NEW_PROFILE = 5  # look this many times before saying "someone new"
SAME_LOOK_SCORE = 0.7  # 1 means the colors are exactly alike

class PersonDetector:
    """Camera AI: finds people and pets, and remembers who is who."""

    def __init__(self):
        options = vision.ObjectDetectorOptions(
            base_options=BaseOptions(model_asset_path="tflite/efficientdet_lite0.tflite"),
            category_allowlist=["person", "cat", "dog"], score_threshold=MINIMUM_SCORE)
        self.object_model = vision.ObjectDetector.create_from_options(options)
        self.face_matcher = FaceMatcher()
        self.pet_filter = PetFilter()
        self.people_in_view = []
        self.profiles = []  # newest first
        self.total_count = 0
        self.last_number = 0

    def find_people(self, frame):
        rgb_frame = frame[:, :, ::-1].copy()  # OpenCV is blue-first, the AI wants red-first
        picture = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        self.forget_missing_people()  # anyone gone for 2 seconds
        visible_people = []
        detections = self.object_model.detect(picture).detections
        for detection in self.pet_filter.remove_false_pets(detections):
            kind = detection.categories[0].category_name.title()
            box = detection.bounding_box
            person = self.find_same_person(box, visible_people)
            if person is None:
                person = Person(kind, box)
                self.people_in_view.append(person)
            else:
                person.update(box, frame.shape[1])
                if kind == "Person":  # it was mistaken for a pet before
                    person.kind = kind
            visible_people.append(person)
        for person in visible_people:
            self.check_profile(person, frame, visible_people)
        return visible_people

    def check_profile(self, person, frame, visible_people):
        """People get a profile only after their face is seen. Pets need no face."""
        now = time.time()
        if person.kind != "Person":
            person.take_picture(frame)
        elif now - person.last_face_check >= SECONDS_BETWEEN_FACE_CHECKS:
            person.last_face_check = now
            saw_face, face = self.face_matcher.read_face(frame, person.box)
            if face is not None:
                person.remember_face(face)
            if saw_face:  # so the picture is never an empty room
                person.take_picture(frame)
        has_picture = person.kind != "Person" or len(person.faces) > 0
        if person.number is None and has_picture and now - person.first_seen >= SECONDS_BEFORE_PROFILE:
            self.add_profile(person, visible_people)

    def find_same_person(self, box, already_matched):
        """Return the known person closest to this box, or None if new."""
        closest_person = None
        closest_distance = box.width  # farther than this means someone else
        for person in self.people_in_view:
            distance = abs(person.get_center(box) - person.get_center(person.box))
            if person not in already_matched and distance < closest_distance:
                closest_person = person
                closest_distance = distance
        return closest_person

    def forget_missing_people(self):
        still_here = []
        for person in self.people_in_view:
            if time.time() - person.last_seen < 2:
                still_here.append(person)
        self.people_in_view = still_here

    def add_profile(self, person, visible_people):
        person.look = person.get_look()
        old_profile = self.find_old_profile(person, visible_people)
        if old_profile is not None:
            self.continue_profile(person, old_profile)
        elif self.is_surely_new(person, visible_people):
            self.last_number += 1
            person.number = self.last_number
            self.profiles.insert(0, person)
        self.total_count = len(self.profiles)

    def is_surely_new(self, person, visible_people):
        if person.kind != "Person":
            return True
        if len(person.faces) < FACES_FOR_NEW_PROFILE:
            return False  # keep looking
        for other in visible_people:  # a second box around the same person
            if other is not person and other.number is not None:
                if self.compare_faces(person, other) >= SAME_FACE_SCORE:
                    return False
        return True

    def continue_profile(self, person, old_profile):
        """Someone who came back keeps the same number."""
        person.number = old_profile.number
        person.arrival_time = old_profile.arrival_time
        person.first_seen -= old_profile.last_seen - old_profile.first_seen
        person.faces = (old_profile.faces + person.faces)[-person.FACES_KEPT:]
        if person in self.profiles:
            self.profiles.remove(person)
        self.profiles.remove(old_profile)
        if old_profile in self.people_in_view:
            self.people_in_view.remove(old_profile)
        self.profiles.insert(0, person)
        self.total_count = len(self.profiles)

    def find_old_profile(self, person, visible_people):
        """Return the saved profile of this same person or pet, or None."""
        best_profile = None
        best_score = 0.0
        for profile in self.profiles:
            if profile.kind != person.kind or profile in visible_people:
                continue
            if person.kind == "Person":  # people are matched by face only
                score = self.compare_faces(person, profile)
                is_same = score >= SAME_FACE_SCORE
            else:  # pets are matched by their colors
                score = cv2.compareHist(profile.look, person.look, cv2.HISTCMP_CORREL)
                is_same = score >= SAME_LOOK_SCORE
            if is_same and score > best_score:
                best_profile = profile
                best_score = score
        return best_profile

    def compare_faces(self, person, profile):
        best_score = -1.0
        for new_face in person.faces:
            for old_face in profile.faces:
                best_score = max(best_score, self.face_matcher.compare(new_face, old_face))
        return best_score