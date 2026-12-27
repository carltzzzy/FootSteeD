import time
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

class PersonDetector:  # camera AI: finds people
    def __init__(self):
        self.ai = vision.ObjectDetector.create_from_options(vision.ObjectDetectorOptions(
            base_options=BaseOptions("efficientdet_lite0.tflite"),
            category_allowlist=["person", "cat", "dog"], score_threshold=0.4))
        self.history = []  # (time, center, height) of the biggest person
    def find(self, frame):
        picture = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame[:, :, ::-1].copy())
        return [d.bounding_box for d in self.ai.detect(picture).detections]
    def is_walking(self, boxes):
        self.history = [h for h in self.history if boxes and time.time() - h[0] <= 1]
        if not boxes:
            return False
        b = max(boxes, key=lambda b: b.width * b.height)
        self.history.append((time.time(), b.origin_x + b.width / 2, b.height))
        _, x, height = self.history[0]
        return abs(self.history[-1][1] - x) > 0.25 * b.width or abs(b.height - height) > 0.15 * b.height