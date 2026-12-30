import os
import time
import cv2

SECONDS_TO_STEP_AWAY = 5  # time for you to leave before the guard starts
SECONDS_BETWEEN_ALARMS = 8
SECONDS_IN_VIEW = 1  # ignore things that only flash for a moment

class Guard:
    """When somebody new appears, it tells the app and saves a photo."""

    FOLDER = os.path.join("saved_profiles", "guard")

    def __init__(self):
        self.is_on = False
        self.alert_count = 0
        self.ready_time = 0.0  # no alarms before this time

    def start_watching(self):
        self.ready_time = time.time() + SECONDS_TO_STEP_AWAY

    def check(self, frame, people):
        """Returns True when the alarm should sound."""
        now = time.time()
        if not self.is_on or now < self.ready_time:
            return False
        newcomers = self.find_newcomers(people)
        if len(newcomers) == 0:
            return False
        for person in newcomers:
            person.was_alerted = True
        self.save_photo(frame)
        self.alert_count += 1
        self.ready_time = now + SECONDS_BETWEEN_ALARMS
        return True

    def find_newcomers(self, people):
        """People the guard has not rung for yet."""
        newcomers = []
        for person in people:
            seen_seconds = time.time() - person.first_seen
            if not person.was_alerted and seen_seconds >= SECONDS_IN_VIEW:
                newcomers.append(person)
        return newcomers

    def save_photo(self, frame):
        os.makedirs(self.FOLDER, exist_ok=True)
        photo_name = time.strftime("%Y-%m-%d_%H-%M-%S") + ".jpg"
        cv2.imwrite(os.path.join(self.FOLDER, photo_name), frame)