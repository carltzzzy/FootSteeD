import time
import cv2
import numpy as np

class Person:
    """One person or pet, and the information shown in its profile."""

    PICTURE_WIDTH, PICTURE_HEIGHT = 120, 140
    FACES_KEPT = 20
    FIRST_FACES_KEPT = 5  # never forgotten, so you stay recognizable

    def __init__(self, kind, box):
        self.kind = kind
        self.box = box
        self.look = None  # the colors of this person, saved with the profile
        self.faces = []  # face numbers, kept only while the program runs
        self.last_face_check = 0.0
        self.number = None  # given after half a second in view
        self.picture = np.zeros((self.PICTURE_HEIGHT, self.PICTURE_WIDTH, 3), np.uint8)
        self.first_seen = time.time()
        self.last_seen = self.first_seen
        self.arrival_time = time.strftime("%I:%M:%S %p")
        self.start_center = self.get_center(box)
        self.recent_positions = []  # (time, center, height) from the last second
        self.movement = "STILL"
        self.direction = "Stayed"
        self.was_alerted = False  # did the guard already ring for this one?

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

    def remember_face(self, face):
        self.faces.append(face)
        if len(self.faces) > self.FACES_KEPT:  # forget a middle one
            del self.faces[self.FIRST_FACES_KEPT]

    def take_picture(self, frame):
        """Save the newest view. The last one stays when the person leaves."""
        left = max(self.box.origin_x, 0)
        top = max(self.box.origin_y, 0)
        bottom = top + max(self.box.height, 1)
        right = left + max(self.box.width, 1)
        cropped = frame[top:bottom, left:right]
        if cropped.size > 0:
            self.picture = cv2.resize(cropped, (self.PICTURE_WIDTH, self.PICTURE_HEIGHT))

    def get_look(self):
        """Count the colors in the middle of the picture (less background)."""
        left = self.PICTURE_WIDTH // 4
        right = self.PICTURE_WIDTH * 3 // 4
        middle = self.picture[:, left:right]
        hsv_picture = cv2.cvtColor(middle, cv2.COLOR_BGR2HSV)
        color_count = cv2.calcHist([hsv_picture], [0, 1, 2], None, [8, 4, 4],
                                   [0, 180, 0, 256, 0, 256])
        return cv2.normalize(color_count, None)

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
        sideways_pixels = abs(center - old_center)
        sideways = sideways_pixels / self.box.height
        height_change = abs(self.box.height - old_height)
        near_or_far = height_change / self.box.height * 2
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