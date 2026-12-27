import cv2

class Camera:
    """The eyes: your webcam."""

    def __init__(self):
        self.webcam = cv2.VideoCapture(0)

    def read_frame(self):
        was_read, frame = self.webcam.read()
        if was_read:
            return frame
        return None
