import ctypes
import cv2

class Window:  # the screen: modern dark design, centered, resizable
    NAME = "Footstep Detector - press Q to quit"
    def __init__(self):
        screen_w, screen_h = (ctypes.windll.user32.GetSystemMetrics(i) for i in (0, 1))
        width, height = int(screen_h * 0.75) * 68 // 62, int(screen_h * 0.75)
        cv2.namedWindow(self.NAME, cv2.WINDOW_NORMAL | cv2.WINDOW_GUI_NORMAL)
        cv2.resizeWindow(self.NAME, width, height)
        cv2.moveWindow(self.NAME, (screen_w - width) // 2, (screen_h - height) // 2)
    def show(self, frame, boxes, cards):  # returns False when you quit
        for b in boxes:
            cv2.rectangle(frame, (b.origin_x, b.origin_y, b.width, b.height), (140, 220, 60), 2)
        video = cv2.resize(frame, (640, frame.shape[0] * 640 // frame.shape[1]))
        page = cv2.copyMakeBorder(video, 60, 80, 20, 20, cv2.BORDER_CONSTANT, value=(32, 24, 20))
        self.text(page, "AI Footstep Detector", 20, 40, 0.9)
        for i, (title, value, active) in enumerate(cards):
            x, y, color = 20 + i * 217, len(page) - 70, (60, 160, 255) if active else (235, 235, 235)
            cv2.rectangle(page, (x, y, 206, 62), (55, 43, 37), -1)
            cv2.rectangle(page, (x, y, 5, 62), color, -1)
            self.text(page, title, x + 15, y + 22, 0.45)
            self.text(page, value, x + 15, y + 50, 0.65, color)
        cv2.imshow(self.NAME, page)
        return cv2.waitKey(1) & 0xFF != ord("q") and cv2.getWindowProperty(self.NAME, cv2.WND_PROP_VISIBLE) >= 1
    def text(self, page, words, x, y, size, color=(235, 235, 235)):
        cv2.putText(page, words, (x, y), cv2.FONT_HERSHEY_DUPLEX, size, color, 1, cv2.LINE_AA)