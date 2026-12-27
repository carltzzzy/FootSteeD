import ctypes
import cv2

class Window:  # the screen: resizable and centered
    NAME = "Footstep Detector - press Q to quit"
    def __init__(self):
        screen_w, screen_h = (ctypes.windll.user32.GetSystemMetrics(i) for i in (0, 1))  # ask Windows
        height = int(screen_h * 0.7)  # change 0.7 for a bigger or smaller start
        width = height * 4 // 3
        cv2.namedWindow(self.NAME, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(self.NAME, width, height)
        cv2.moveWindow(self.NAME, (screen_w - width) // 2, (screen_h - height) // 2)
    def show(self, frame, boxes, lines):  # returns False when you quit
        for b in boxes:
            cv2.rectangle(frame, (b.origin_x, b.origin_y, b.width, b.height), (0, 255, 0), 2)
        for i, text in enumerate(lines):
            cv2.putText(frame, text, (10, 30 + i * 35), 0, 0.8, (0, 255, 255), 2)
        cv2.imshow(self.NAME, frame)
        return cv2.waitKey(1) & 0xFF != ord("q") and cv2.getWindowProperty(self.NAME, cv2.WND_PROP_VISIBLE) >= 1