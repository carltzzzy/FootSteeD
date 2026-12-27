import cv2

class Camera:  # the eyes: webcam
    def __init__(self, source=0):
        self.video = cv2.VideoCapture(source)
    def read(self):
        return self.video.read()[1]  # None if no picture