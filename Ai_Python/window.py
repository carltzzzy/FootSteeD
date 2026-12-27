import ctypes
import math
import time
import cv2
import numpy as np

WHITE, ORANGE, GREEN = (235, 235, 235), (60, 160, 255), (140, 220, 60)
DARK, CARD = (32, 24, 20), (55, 43, 37)
# movement: (steps per second, leg swing, body lean, crouch)
MOVEMENTS = {
    "STILL": (0, 0, 0, 0),
    "SNEAKING": (0.6, 20, 25, 18),
    "WALKING": (1.0, 28, 5, 0),
    "BRISK WALK": (1.5, 36, 10, 0),
    "RUNNING": (2.2, 50, 22, 4),
    "SPRINTING": (3.2, 65, 35, 6),
}

class Button:
    """A clickable rectangle with a name."""

    def __init__(self, name, left, top):
        self.name, self.left, self.top = name, left, top
        self.width, self.height = 200, 55

    def contains(self, mouse_x, mouse_y):
        inside_x = self.left <= mouse_x <= self.left + self.width
        inside_y = self.top <= mouse_y <= self.top + self.height
        return inside_x and inside_y

class Window:
    """Everything you see: the menu, the camera and the animated sign."""

    TITLE = "Footstep Detector"

    def __init__(self):
        screen_width = ctypes.windll.user32.GetSystemMetrics(0)
        screen_height = ctypes.windll.user32.GetSystemMetrics(1)
        height = int(screen_height * 0.75)
        width = height * 90 // 62
        cv2.namedWindow(self.TITLE, cv2.WINDOW_NORMAL | cv2.WINDOW_GUI_NORMAL)
        cv2.resizeWindow(self.TITLE, width, height)
        cv2.moveWindow(self.TITLE, (screen_width - width) // 2, (screen_height - height) // 2)
        cv2.setMouseCallback(self.TITLE, self.handle_mouse_click)  # OpenCV runs this on a click
        self.clicked_button = None
        self.initialize_ui()

    def initialize_ui(self):
        self.create_title_panel()
        self.create_options_panel()
        self.show_buttons("title")

    def create_title_panel(self):
        self.title_panel = [Button("START", 350, 250), Button("OPTIONS", 350, 325), Button("QUIT", 350, 400)]

    def create_options_panel(self):
        self.options_panel = [Button("LESS", 240, 300), Button("MORE", 460, 300), Button("BACK", 350, 400)]

    def show_buttons(self, scene):
        if scene == "title":
            self.visible_buttons = self.title_panel
        elif scene == "options":
            self.visible_buttons = self.options_panel
        else:
            self.visible_buttons = []

    def handle_mouse_click(self, event, mouse_x, mouse_y, flags, extra):
        if event == cv2.EVENT_LBUTTONDOWN:
            for button in self.visible_buttons:
                if button.contains(mouse_x, mouse_y):
                    self.clicked_button = button.name

    def take_clicked_button(self):
        button_name = self.clicked_button
        self.clicked_button = None
        return button_name

    def read_key(self):
        key_code = cv2.waitKey(10) & 0xFF
        if key_code == 13:
            return "enter"
        return chr(key_code).lower()

    def is_open(self):
        try:
            return cv2.getWindowProperty(self.TITLE, cv2.WND_PROP_VISIBLE) >= 1
        except cv2.error:  # the window no longer exists
            return False

    def draw_title_screen(self):
        screen = self.new_screen(620)
        self.draw_text(screen, "AI Footstep Detector", 240, 170, 1.3)
        self.draw_text(screen, "Enter = start    M = menu    Q = quit", 275, 540, 0.55)
        self.draw_buttons(screen)

    def draw_options_screen(self, trigger_percent):
        screen = self.new_screen(620)
        self.draw_text(screen, "OPTIONS", 375, 150, 1.2)
        self.draw_text(screen, f"Sound trigger: {trigger_percent}%", 320, 240, 0.8)
        self.draw_text(screen, "MORE = hears softer steps", 320, 275, 0.55)
        self.draw_buttons(screen)

    def draw_camera_screen(self, frame, boxes, cards, movement):
        for box in boxes:
            cv2.rectangle(frame, (box.origin_x, box.origin_y, box.width, box.height), GREEN, 2)
        video = cv2.resize(frame, (640, frame.shape[0] * 640 // frame.shape[1]))
        screen = self.new_screen(len(video) + 140)
        screen[60:60 + len(video), 20:660] = video
        self.draw_text(screen, "AI Footstep Detector   (M = menu)", 20, 40, 0.8)
        for index, (title, value, is_active) in enumerate(cards):
            left, top = 20 + index * 292, len(screen) - 70
            color = ORANGE if is_active else WHITE
            cv2.rectangle(screen, (left, top, 280, 62), CARD, -1)
            cv2.rectangle(screen, (left, top, 5, 62), color, -1)
            self.draw_text(screen, title, left + 15, top + 22, 0.45)
            self.draw_text(screen, value, left + 15, top + 50, 0.65, color)
        self.draw_movement_sign(screen, movement, len(video))
        cv2.imshow(self.TITLE, screen)

    def draw_movement_sign(self, screen, movement, panel_height):
        cv2.rectangle(screen, (680, 60, 200, panel_height), CARD, -1)
        self.draw_figure(screen, movement)
        self.draw_text(screen, movement, 700, 270, 0.75, ORANGE)
        for index, name in enumerate(MOVEMENTS):  # list of all types
            color = ORANGE if name == movement else WHITE
            self.draw_text(screen, name, 700, 305 + index * 20, 0.45, color)

    def draw_figure(self, screen, movement):
        steps_per_second, leg_swing, lean, crouch = MOVEMENTS[movement]
        swing = leg_swing * math.sin(time.time() * steps_per_second * math.pi)
        hip = (770, 165 + crouch)
        shoulder = self.point_from(hip, 180 - lean, 55)
        head = self.point_from(shoulder, 180 - lean, 22)
        cv2.line(screen, hip, shoulder, WHITE, 5, cv2.LINE_AA)
        cv2.circle(screen, head, 15, WHITE, -1, cv2.LINE_AA)
        for side in (swing, -swing):  # one leg and arm forward, the other back
            knee = self.point_from(hip, side + crouch, 35)
            foot = self.point_from(knee, side - leg_swing / 2 - crouch, 35)
            elbow = self.point_from(shoulder, -side, 28)
            hand = self.point_from(elbow, -side + leg_swing, 25)
            cv2.line(screen, hip, knee, ORANGE, 5, cv2.LINE_AA)
            cv2.line(screen, knee, foot, ORANGE, 5, cv2.LINE_AA)
            cv2.line(screen, shoulder, elbow, GREEN, 4, cv2.LINE_AA)
            cv2.line(screen, elbow, hand, GREEN, 4, cv2.LINE_AA)

    def point_from(self, start, degrees, length):
        """Return the point found by going from start at an angle (0 = down)."""
        angle = math.radians(degrees)
        return (int(start[0] + length * math.sin(angle)), int(start[1] + length * math.cos(angle)))

    def new_screen(self, height):
        return np.full((height, 900, 3), DARK, np.uint8)

    def draw_buttons(self, screen):
        for button in self.visible_buttons:
            area = (button.left, button.top, button.width, button.height)
            cv2.rectangle(screen, area, CARD, -1)
            cv2.rectangle(screen, area, ORANGE, 2)
            self.draw_text(screen, button.name, button.left + 50, button.top + 36, 0.8)
        cv2.imshow(self.TITLE, screen)

    def draw_text(self, screen, words, left, bottom, size, color=WHITE):
        cv2.putText(screen, words, (left, bottom), cv2.FONT_HERSHEY_DUPLEX, size, color, 1, cv2.LINE_AA)