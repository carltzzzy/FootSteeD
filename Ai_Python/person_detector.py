import time
import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions, vision

class Person:
    """One person or pet, and the information shown in its profile."""

    PICTURE_WIDTH, PICTURE_HEIGHT = 60, 70

    def __init__(self, kind, box):
        self.kind = kind
        self.box = box
        self.number = None  # given after half a second in view
        self.picture = np.zeros((self.PICTURE_HEIGHT, self.PICTURE_WIDTH, 3), np.uint8)
        self.first_seen = time.time()
        self.last_seen = self.first_seen
        self.arrival_time = time.strftime("%I:%M:%S %p")
        self.start_center = self.get_center(box)
        self.recent_positions = []  # (time, center, height) from the last second
        self.movement = "STILL"
        self.direction = "Stayed"

    def get_center(self, box):
        return box.origin_x + box.width / 2

    def update(self, box, frame_width):
        self.box = box
        self.last_seen = time.time()
        distance = self.get_center(box) - self.start_center
        if distance > frame_width * 0.15:
            self.direction = "Went right"
        elif distance < -frame_width * 0.15:
            self.direction = "Went left"
        if box.width > frame_width * 0.6:  # too close to judge the speed
            self.recent_positions = []
            self.movement = "STILL"
        else:
            self.movement = self.measure_movement()

    def take_picture(self, frame):
        """Save the newest view. The last one stays when the person leaves."""
        left = max(self.box.origin_x, 0)
        top = max(self.box.origin_y, 0)
        bottom = top + max(self.box.height, 1)
        right = left + max(self.box.width, 1)
        cropped = frame[top:bottom, left:right]
        if cropped.size > 0:
            self.picture = cv2.resize(cropped, (self.PICTURE_WIDTH, self.PICTURE_HEIGHT))

    def measure_movement(self):
        now = self.last_seen
        center = self.get_center(self.box)
        self.recent_positions.append((now, center, self.box.height))
        while now - self.recent_positions[0][0] > 1:  # keep only the last second
            self.recent_positions.pop(0)
        old_time, old_center, old_height = self.recent_positions[0]
        seconds = now - old_time
        if seconds < 0.4:  # not enough to measure yet
            return "STILL"
        sideways = abs(center - old_center) / self.box.height
        near_or_far = abs(self.box.height - old_height) / self.box.height * 2
        speed = (sideways + near_or_far) / seconds  # body heights per second
        return self.name_speed(speed)

    def name_speed(self, speed):
        if speed < 0.15:
            return "STILL"
        if speed < 0.4:
            return "SNEAKING"
        if speed < 0.95:
            return "WALKING"
        if speed < 1.35:
            return "BRISK WALK"
        if speed < 2.8:
            return "RUNNING"
        return "SPRINTING"

class PersonDetector:
    """Camera AI: finds people and pets, and remembers who is who."""

    def __init__(self):
        options = vision.ObjectDetectorOptions(
            base_options=BaseOptions(model_asset_path="efficientdet_lite0.tflite"),
            category_allowlist=["person", "cat", "dog"], score_threshold=0.4)
        self.object_model = vision.ObjectDetector.create_from_options(options)
        self.people_in_view = []
        self.profiles = []  # newest first
        self.total_count = 0

    def find_people(self, frame):
        rgb_frame = frame[:, :, ::-1].copy()  # OpenCV is blue-first, the AI wants red-first
        picture = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        self.forget_missing_people()  # anyone gone for 2 seconds
        visible_people = []
        for detection in self.object_model.detect(picture).detections:
            kind = detection.categories[0].category_name.title()
            box = detection.bounding_box
            person = self.find_same_person(kind, box, visible_people)
            if person is None:
                person = Person(kind, box)
                self.people_in_view.append(person)
            else:
                person.update(box, frame.shape[1])
            visible_people.append(person)
            if person.number is None and time.time() - person.first_seen >= 0.5:
                self.add_profile(person)
            person.take_picture(frame)  # this makes the profile a live video
        return visible_people

    def find_same_person(self, kind, box, already_matched):
        """Return the known person closest to this box, or None if new."""
        closest_person = None
        closest_distance = box.width  # farther than this means someone else
        for person in self.people_in_view:
            distance = abs(person.get_center(box) - person.get_center(person.box))
            if person.kind == kind and person not in already_matched and distance < closest_distance:
                closest_person = person
                closest_distance = distance
        return closest_person

    def forget_missing_people(self):
        still_here = []
        for person in self.people_in_view:
            if time.time() - person.last_seen < 2:
                still_here.append(person)
        self.people_in_view = still_here

    def add_profile(self, person):
        self.total_count += 1
        person.number = self.total_count
        self.profiles.insert(0, person)