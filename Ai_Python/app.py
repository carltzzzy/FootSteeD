import time
from camera import Camera
from detector import FootstepDetector
from microphone import Microphone
from person_detector import PersonDetector
from window import Window

class FootstepApp:  # the boss: joins ears, eyes and screen
    LIMIT = 0.10  # lower = hears farther, but more false alarms

    def __init__(self):
        self.camera, self.people = Camera(), PersonDetector()
        self.mic, self.sound = Microphone(), FootstepDetector()
        self.window = Window()
    def run(self):
        score, last = 0.0, 0.0
        while (frame := self.camera.read()) is not None:
            if time.time() - last > 0.5:  # check the sound twice a second
                score, last = self.sound.score(self.mic.audio, self.mic.RATE), time.time()
            boxes = self.people.find(frame)
            walking = " WALKING" if self.people.is_walking(boxes) else ""
            heard = "FOOTSTEPS" if score >= self.LIMIT else "quiet"
            lines = [f"People/pets: {len(boxes)}{walking}", f"Sound: {heard} ({score:.0%})"]
            if not self.window.show(frame, boxes, lines):
                break