import time
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

class PersonDetector:  # camera AI: finds people
    def __init__(self):
        self.ai = vision.ObjectDetector.create_from_options(
            vision.ObjectDetectorOptions(
                base_options=BaseOptions(model_asset_path="efficientdet_lite0.tflite"),
                category_allowlist=["person"], score_threshold=0.4))
        self.history = []  # (time, center, height) of the biggest person
    def find(self, frame):
        picture = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame[:, :, ::-1].copy())
        return [d.bounding_box for d in self.ai.detect(picture).detections]
    def is_walking(self, boxes, now=None):
        if not boxes:
            self.history = []
            return False
        now = time.time() if now is None else now
        b = max(boxes, key=lambda b: b.width * b.height)
        self.history = [h for h in self.history if now - h[0] <= 1]
        self.history.append((now, b.origin_x + b.width / 2, b.height))
        _, x, height = self.history[0]
        # moved sideways, or came nearer / went farther
        return abs(self.history[-1][1] - x) > 0.25 * b.width or abs(b.height - height) > 0.15 * b.height