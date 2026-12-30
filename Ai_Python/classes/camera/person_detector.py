import time
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision
from classes.camera.face_matcher import FaceMatcher
from classes.camera.person import Person
from classes.camera.pet_filter import PetFilter
from classes.camera.profile_book import ProfileBook

MINIMUM_SCORE = 0.5  # how sure the AI must be (0 to 1)
SECONDS_BEFORE_PROFILE = 1
SECONDS_BETWEEN_FACE_CHECKS = 0.2  # also how often the profile picture moves
SECONDS_BEFORE_FORGOTTEN = 2

class PersonDetector:
    """Camera AI: finds people and pets in the picture."""

    def __init__(self):
        model_file = BaseOptions(model_asset_path="tflite/efficientdet_lite0.tflite")
        options = vision.ObjectDetectorOptions(
            base_options=model_file,
            category_allowlist=["person", "cat", "dog"],
            score_threshold=MINIMUM_SCORE)
        self.object_model = vision.ObjectDetector.create_from_options(options)
        self.face_matcher = FaceMatcher()
        self.pet_filter = PetFilter()
        self.profile_book = ProfileBook(self.face_matcher)  # remembers who is who
        self.people_in_view = []

    def get_profiles(self):
        return list(self.profile_book.profiles)  # a copy of the list

    def find_boxes(self, frame):
        """Ask the AI where the people and pets are."""
        # OpenCV keeps colors as blue-green-red, but the AI wants red-green-blue
        rgb_frame = frame[:, :, ::-1].copy()
        picture = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        result = self.object_model.detect(picture)
        return self.pet_filter.remove_false_pets(result.detections)

    def find_people(self, frame):
        self.forget_missing_people()
        visible_people = []
        for detection in self.find_boxes(frame):
            kind = detection.categories[0].category_name.title()
            box = detection.bounding_box
            person = self.find_same_person(box, visible_people)
            if person is None:  # someone new walked in
                person = Person(kind, box)
                self.people_in_view.append(person)
            else:
                frame_width = frame.shape[1]
                person.update(box, frame_width)
                if kind == "Person":  # it was mistaken for a pet before
                    person.kind = kind
            visible_people.append(person)
        for person in visible_people:
            self.check_profile(person, frame, visible_people)
        return visible_people

    def check_profile(self, person, frame, visible_people):
        """People need a face for a profile. Pets do not."""
        if person.kind == "Person":
            self.look_at_face(person, frame)
        else:
            person.take_picture(frame)
        if self.is_ready_for_profile(person):
            self.profile_book.add(person, visible_people, self.people_in_view)

    def look_at_face(self, person, frame):
        now = time.time()
        if now - person.last_face_check < SECONDS_BETWEEN_FACE_CHECKS:
            return  # we looked just a moment ago
        person.last_face_check = now
        saw_face, face = self.face_matcher.read_face(frame, person.box)
        if face is not None:
            person.remember_face(face)
        if saw_face:  # so the picture is never an empty room
            person.take_picture(frame)

    def is_ready_for_profile(self, person):
        if person.number is not None:
            return False  # already has a profile
        if person.kind == "Person" and len(person.faces) == 0:
            return False  # no face seen yet
        seen_seconds = time.time() - person.first_seen
        return seen_seconds >= SECONDS_BEFORE_PROFILE

    def find_same_person(self, box, already_matched):
        """Return the known person closest to this box, or None if new."""
        closest_person = None
        closest_distance = box.width  # farther than this means someone else
        for person in self.people_in_view:
            if person in already_matched:
                continue  # skip, this one already has a box
            old_center = person.get_center(person.box)
            new_center = person.get_center(box)
            distance = abs(new_center - old_center)
            if distance < closest_distance:
                closest_person = person
                closest_distance = distance
        return closest_person

    def forget_missing_people(self):
        still_here = []
        for person in self.people_in_view:
            missing_seconds = time.time() - person.last_seen
            if missing_seconds < SECONDS_BEFORE_FORGOTTEN:
                still_here.append(person)
        self.people_in_view = still_here