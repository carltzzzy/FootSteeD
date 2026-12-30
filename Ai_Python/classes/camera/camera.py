import cv2

class Camera:
    """The eyes: your webcam."""

    def __init__(self):
        self.webcam = cv2.VideoCapture(0, cv2.CAP_DSHOW)  # faster on Windows
        if not self.webcam.isOpened():
            self.webcam = cv2.VideoCapture(0)
        # MJPG sends small packed pictures, so big ones are not slow
        self.webcam.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        self.webcam.set(cv2.CAP_PROP_FRAME_WIDTH, 960)
        self.webcam.set(cv2.CAP_PROP_FRAME_HEIGHT, 540)

    def read_frame(self):
        was_read, frame = self.webcam.read()
        if not was_read:
            return None
        return cv2.flip(frame, 1)  # 1 = swap left and right, like a mirror