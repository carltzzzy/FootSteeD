import time
import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision
from classes.camera.person import Person

MINIMUM_SCORE = 0.5  # how sure the AI must be (0 to 1)
MINIMUM_PET_SCORE = 0.6  # pets must be surer, to avoid false pets
SAME_BODY_OVERLAP = 0.7  # a pet box this much inside a person box is that person
SECONDS_BEFORE_PROFILE = 1
SAME_LOOK_SCORE = 0.7  # 1 means the colors are exactly alike

class PersonDetector:
    """Camera AI: finds people and pets, and remembers who is who."""

    def __init__(self):
        options = vision.ObjectDetectorOptions(
            base_options=BaseOptions(model_asset_path="tflite/efficientdet_lite0.tflite"),
            category_allowlist=["person", "cat", "dog"], score_threshold=MINIMUM_SCORE)
        self.object_model = vision.ObjectDetector.create_from_options(options)
        self.people_in_view = []
        self.profiles = []  # newest first
        self.total_count = 0

    def find_people(self, frame):
        rgb_frame = frame[:, :, ::-1].copy()  # OpenCV is blue-first, the AI wants red-first
        picture = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        self.forget_missing_people()  # anyone gone for 2 seconds
        visible_people = []
        detections = self.object_model.detect(picture).detections
        for detection in self.remove_false_pets(detections):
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
            person.take_picture(frame)  # this makes the profile a live video
        for person in visible_people:
            if person.number is None and time.time() - person.first_seen >= SECONDS_BEFORE_PROFILE:
                self.add_profile(person, visible_people)
        return visible_people

    def remove_false_pets(self, detections):
        """Return the people first, then only the pets that are real."""
        people = []
        pets = []
        for detection in detections:
            if detection.categories[0].category_name == "person":
                people.append(detection)
            elif detection.categories[0].score >= MINIMUM_PET_SCORE:
                pets.append(detection)
        real_pets = []
        for pet in pets:
            if not self.is_on_a_person(pet.bounding_box, people):
                real_pets.append(pet)
        return people + real_pets

    def is_on_a_person(self, pet_box, people):
        for person in people:
            box = person.bounding_box
            right = min(pet_box.origin_x + pet_box.width, box.origin_x + box.width)
            bottom = min(pet_box.origin_y + pet_box.height, box.origin_y + box.height)
            shared_width = max(0, right - max(pet_box.origin_x, box.origin_x))
            shared_height = max(0, bottom - max(pet_box.origin_y, box.origin_y))
            if shared_width * shared_height > SAME_BODY_OVERLAP * pet_box.width * pet_box.height:
                return True
        return False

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
        if old_profile is None:  # someone new
            self.total_count += 1
            person.number = self.total_count
        else:  # someone who came back keeps the same number
            person.number = old_profile.number
            person.arrival_time = old_profile.arrival_time
            person.first_seen -= old_profile.last_seen - old_profile.first_seen
            self.profiles.remove(old_profile)
            if old_profile in self.people_in_view:
                self.people_in_view.remove(old_profile)
        self.profiles.insert(0, person)

    def find_old_profile(self, person, visible_people):
        """Return the saved profile that looks most like this person, or None."""
        best_profile = None
        best_score = SAME_LOOK_SCORE
        for profile in self.profiles:
            if profile.kind == person.kind and profile not in visible_people:
                score = cv2.compareHist(profile.look, person.look, cv2.HISTCMP_CORREL)
                if score >= best_score:
                    best_profile = profile
                    best_score = score
        return best_profile
