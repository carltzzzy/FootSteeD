import time
import cv2
from camera import Camera
from detector import FootstepDetector
from microphone import Microphone
from person_detector import PersonDetector

class FootstepApp:  # the boss: joins ears and eyes
    LIMIT = 0.10  # lower = hears farther, but more false alarms

    def __init__(self):
        self.camera, self.people = Camera(), PersonDetector()
        self.mic, self.sound = Microphone(), FootstepDetector()
    def run(self):
        score, last = 0.0, 0.0
        while (frame := self.camera.read()) is not None:
            if time.time() - last > 0.5:  # check the sound twice a second
                score, last = self.sound.score(self.mic.audio, self.mic.RATE), time.time()
            boxes = self.people.find(frame)
            walking = self.people.is_walking(boxes)
            for b in boxes:
                cv2.rectangle(frame, (b.origin_x, b.origin_y, b.width, b.height), (0, 255, 0), 2)
            self.write(frame, f"People: {len(boxes)}" + (" WALKING" if walking else ""), 30)
            heard = "FOOTSTEPS" if score >= self.LIMIT else "quiet"
            self.write(frame, f"Sound: {heard} ({score:.0%})", 65)
            cv2.imshow("Footstep Detector - press Q to quit", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
        cv2.destroyAllWindows()
    def write(self, frame, text, y):
        cv2.putText(frame, text, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)