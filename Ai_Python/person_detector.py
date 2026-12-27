import time
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

class PersonDetector:
    """Camera AI: finds people and pets, and how fast they move."""

    def __init__(self):
        options = vision.ObjectDetectorOptions(
            base_options=BaseOptions(model_asset_path="efficientdet_lite0.tflite"),
            category_allowlist=["person", "cat", "dog"], score_threshold=0.4)
        self.object_model = vision.ObjectDetector.create_from_options(options)
        self.recent_positions = []  # (time, center, height) from the last second

    def find_boxes(self, frame):
        rgb_frame = frame[:, :, ::-1].copy()  # OpenCV is blue-first, the AI wants red-first
        picture = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        boxes = []
        for detection in self.object_model.detect(picture).detections:
            boxes.append(detection.bounding_box)
        return boxes

    def find_biggest(self, boxes):
        biggest = boxes[0]
        for box in boxes:
            if box.width * box.height > biggest.width * biggest.height:
                biggest = box
        return biggest

    def get_movement(self, boxes):
        if len(boxes) == 0:
            self.recent_positions = []
            return "STILL"
        box = self.find_biggest(boxes)
        now = time.time()
        center = box.origin_x + box.width / 2
        if self.recent_positions:  # a big jump means it is a different person
            if abs(center - self.recent_positions[-1][1]) > box.width:
                self.recent_positions = []
        self.recent_positions.append((now, center, box.height))
        while now - self.recent_positions[0][0] > 1:  # keep only the last second
            self.recent_positions.pop(0)
        old_time, old_center, old_height = self.recent_positions[0]
        seconds = now - old_time
        if seconds < 0.4:  # not enough to measure yet
            return "STILL"
        sideways = abs(center - old_center) / box.height
        near_or_far = abs(box.height - old_height) / box.height * 2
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