import math
import time
import cv2
from classes.settings import ACCENT, GREEN

class Scanner:
    """A cursor you move over the camera picture to check who is there."""

    STEP = 0.03  # how far one arrow press moves (1 = the whole picture)
    BOOST = 4  # times faster while you hold Shift

    def __init__(self):
        self.is_on = False
        self.across, self.down = 0.5, 0.5  # start in the middle

    def move(self, steps_across, steps_down, boosted):
        step = self.STEP * self.BOOST if boosted else self.STEP
        self.across = min(max(self.across + steps_across * step, 0), 1)
        self.down = min(max(self.down + steps_down * step, 0), 1)

    def find_person(self, x, y, people):
        for person in people:
            box = person.box
            if box.origin_x <= x <= box.origin_x + box.width and box.origin_y <= y <= box.origin_y + box.height:
                return person
        return None

    def draw(self, video, people):
        """Draw the cursor. Returns what it found and the color to write it in."""
        x = int(self.across * (video.shape[1] - 1))
        y = int(self.down * (video.shape[0] - 1))
        person = self.find_person(x, y, people)
        color, message = ACCENT, "Scanning..."
        if person is not None:  # the cursor is on somebody
            color = GREEN
            number = f" #{person.number}" if person.number is not None else ""
            seconds_seen = int(person.last_seen - person.first_seen)
            message = f"{person.kind}{number}: {person.movement.title()}, {seconds_seen}s"
        radius = int(34 + 5 * math.sin(time.time() * 6))  # the ring pulses
        spin_angle = int(time.time() * 180) % 360
        cv2.circle(video, (x, y), radius, color, 2, cv2.LINE_AA)
        cv2.ellipse(video, (x, y), (radius + 9, radius + 9), spin_angle, 0, 100, color, 4, cv2.LINE_AA)
        cv2.line(video, (x - 18, y), (x + 18, y), color, 2, cv2.LINE_AA)
        cv2.line(video, (x, y - 18), (x, y + 18), color, 2, cv2.LINE_AA)
        return message, color