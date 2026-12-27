import ctypes
import math
import time
import cv2
import numpy as np

WHITE, ORANGE, GREEN = (235, 235, 235), (60, 160, 255), (140, 220, 60)
DARK, CARD = (32, 24, 20), (55, 43, 37)
SCREEN_WIDTH, SCREEN_HEIGHT = 1180, 620
UP_KEYS = [2490368, 65362, ord("w")]  # up arrow (Windows, Linux) or W
DOWN_KEYS = [2621440, 65364, ord("s")]  # down arrow or S
ENTER_KEY = 13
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

    def __init__(self, speaker):
        self.speaker = speaker
        self.selected_index = 0  # which button is highlighted
        screen_width = ctypes.windll.user32.GetSystemMetrics(0)
        screen_height = ctypes.windll.user32.GetSystemMetrics(1)
        # the biggest size that still fits on your screen
        scale = min(screen_width * 0.9 / SCREEN_WIDTH, screen_height * 0.8 / SCREEN_HEIGHT)
        width = int(SCREEN_WIDTH * scale)
        height = int(SCREEN_HEIGHT * scale)
        cv2.namedWindow(self.TITLE, cv2.WINDOW_NORMAL | cv2.WINDOW_GUI_NORMAL)
        cv2.resizeWindow(self.TITLE, width, height)
        cv2.moveWindow(self.TITLE, (screen_width - width) // 2, (screen_height - height) // 2)
        cv2.setMouseCallback(self.TITLE, self.handle_mouse)  # OpenCV runs this for the mouse
        self.clicked_button = None
        self.initialize_ui()

    def initialize_ui(self):
        self.create_title_panel()
        self.create_options_panel()
        self.show_buttons("title")

    def create_title_panel(self):
        self.title_panel = [Button("START", 490, 250), Button("OPTIONS", 490, 325), Button("QUIT", 490, 400)]

    def create_options_panel(self):
        self.options_panel = [Button("LESS", 380, 300), Button("MORE", 600, 300), Button("BACK", 490, 400)]

    def show_buttons(self, scene):
        self.selected_index = 0
        if scene == "title":
            self.visible_buttons = self.title_panel
        elif scene == "options":
            self.visible_buttons = self.options_panel
        else:
            self.visible_buttons = []

    def handle_mouse(self, event, mouse_x, mouse_y, flags, extra):
        for index, button in enumerate(self.visible_buttons):
            if button.contains(mouse_x, mouse_y):
                if event == cv2.EVENT_MOUSEMOVE:
                    self.select_button(index)
                elif event == cv2.EVENT_LBUTTONDOWN:
                    self.press_button(button)

    def select_button(self, index):
        if index != self.selected_index:
            self.selected_index = index
            self.speaker.play_tick()

    def press_button(self, button):
        self.clicked_button = button.name
        self.speaker.play_click()

    def take_clicked_button(self):
        button_name = self.clicked_button
        self.clicked_button = None
        return button_name

    def read_key(self):
        """Move through the menu with the keyboard, or return the letter typed."""
        key_code = cv2.waitKeyEx(10)
        if key_code == -1:  # nothing pressed
            return ""
        button_count = len(self.visible_buttons)
        if button_count > 0:
            if key_code in UP_KEYS:
                self.select_button((self.selected_index - 1) % button_count)
            elif key_code in DOWN_KEYS:
                self.select_button((self.selected_index + 1) % button_count)
            elif key_code == ENTER_KEY:
                self.press_button(self.visible_buttons[self.selected_index])
        return chr(key_code & 0xFF).lower()

    def is_open(self):
        try:
            return cv2.getWindowProperty(self.TITLE, cv2.WND_PROP_VISIBLE) >= 1
        except cv2.error:  # the window no longer exists
            return False

    def animate_loading(self, message, start_percent, end_percent):
        """Fill the loading bar. Returns False if you closed the window."""
        for step in range(36):
            percent = start_percent + (end_percent - start_percent) * step // 35
            screen = self.new_screen()
            self.draw_centered(screen, "AI Footstep Detector", 180, 1.3)
            spin = int(time.time() * 400) % 360
            cv2.ellipse(screen, (590, 275), (35, 35), spin, 0, 270, ORANGE, 6, cv2.LINE_AA)
            cv2.rectangle(screen, (290, 360, 600, 22), CARD, -1)
            cv2.rectangle(screen, (290, 360, 6 * percent, 22), ORANGE, -1)
            self.draw_centered(screen, f"{percent}%", 420, 0.8)
            self.draw_centered(screen, message, 465, 0.6)
            cv2.imshow(self.TITLE, screen)
            cv2.waitKey(20)
            if not self.is_open():
                return False
        return True

    def draw_title_screen(self):
        screen = self.new_screen()
        self.draw_centered(screen, "AI Footstep Detector", 170, 1.3)
        self.draw_figure(screen, "WALKING", 290, 340)
        self.draw_figure(screen, "RUNNING", 890, 340)
        self.draw_centered(screen, "Mouse or Up/Down + Enter     M = menu     Q = quit", 540, 0.55)
        self.draw_buttons(screen)

    def draw_options_screen(self, trigger_percent):
        screen = self.new_screen()
        self.draw_text(screen, "OPTIONS", 515, 150, 1.2)
        self.draw_text(screen, f"Sound trigger: {trigger_percent}%", 460, 240, 0.8)
        self.draw_text(screen, "MORE = hears softer steps", 460, 275, 0.55)
        self.draw_buttons(screen)

    def draw_camera_screen(self, frame, people, cards, movement):
        for person in people:
            box = person.box
            cv2.rectangle(frame, (box.origin_x, box.origin_y, box.width, box.height), GREEN, 2)
            if person.number is not None:
                self.draw_text(frame, f"#{person.number}", box.origin_x + 5, box.origin_y + 25, 0.8, GREEN)
        # shrink the camera picture without stretching it
        shrink = min(640 / frame.shape[1], 480 / frame.shape[0])
        video = cv2.resize(frame, None, fx=shrink, fy=shrink)
        video_height, video_width = video.shape[:2]
        left = 20 + (640 - video_width) // 2
        top = 60 + (480 - video_height) // 2
        screen = self.new_screen()
        screen[top:top + video_height, left:left + video_width] = video
        self.draw_text(screen, "AI Footstep Detector   (M = menu)", 20, 40, 0.8)
        for index, (title, value, is_active) in enumerate(cards):
            left, top = 20 + index * 385, SCREEN_HEIGHT - 70
            color = ORANGE if is_active else WHITE
            cv2.rectangle(screen, (left, top, 370, 62), CARD, -1)
            cv2.rectangle(screen, (left, top, 5, 62), color, -1)
            self.draw_text(screen, title, left + 15, top + 22, 0.45)
            self.draw_text(screen, value, left + 15, top + 50, 0.65, color)
        self.draw_movement_sign(screen, movement)
        self.camera_screen = screen  # shown after the profiles are added

    def draw_profiles(self, profiles, total_count):
        screen = self.camera_screen
        self.draw_text(screen, f"PROFILES  (total: {total_count})", 900, 40, 0.6)
        for index, person in enumerate(profiles):
            top = 60 + index * 121
            cv2.rectangle(screen, (900, top, 260, 115), CARD, -1)
            screen[top + 10:top + 80, 910:970] = person.picture
            seconds = int(person.last_seen - person.first_seen)
            self.draw_text(screen, f"{person.kind} #{person.number}", 980, top + 25, 0.6, ORANGE)
            self.draw_text(screen, person.movement.title(), 980, top + 50, 0.5)
            self.draw_text(screen, person.direction, 980, top + 72, 0.5)
            self.draw_text(screen, f"{person.arrival_time}  ({seconds}s)", 910, top + 103, 0.45)
        cv2.imshow(self.TITLE, screen)

    def draw_movement_sign(self, screen, movement):
        cv2.rectangle(screen, (680, 60, 200, 480), CARD, -1)
        self.draw_figure(screen, movement, 770, 165)
        self.draw_text(screen, movement, 700, 270, 0.75, ORANGE)
        for index, name in enumerate(MOVEMENTS):  # list of all types
            color = ORANGE if name == movement else WHITE
            self.draw_text(screen, name, 700, 305 + index * 20, 0.45, color)

    def draw_figure(self, screen, movement, hip_x, hip_y):
        steps_per_second, leg_swing, lean, crouch = MOVEMENTS[movement]
        swing = leg_swing * math.sin(time.time() * steps_per_second * math.pi)
        hip = (hip_x, hip_y + crouch)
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

    def new_screen(self):
        return np.full((SCREEN_HEIGHT, SCREEN_WIDTH, 3), DARK, np.uint8)

    def draw_buttons(self, screen):
        for index, button in enumerate(self.visible_buttons):
            area = (button.left, button.top, button.width, button.height)
            text_color = WHITE
            if index == self.selected_index:  # highlighted: filled and a bit bigger
                area = (button.left - 8, button.top - 3, button.width + 16, button.height + 6)
                cv2.rectangle(screen, area, ORANGE, -1)
                text_color = DARK
            else:
                cv2.rectangle(screen, area, CARD, -1)
            cv2.rectangle(screen, area, ORANGE, 2)
            self.draw_text(screen, button.name, button.left + 50, button.top + 36, 0.8, text_color)
        cv2.imshow(self.TITLE, screen)

    def draw_centered(self, screen, words, bottom, size):
        text_width = cv2.getTextSize(words, cv2.FONT_HERSHEY_DUPLEX, size, 1)[0][0]
        self.draw_text(screen, words, (SCREEN_WIDTH - text_width) // 2, bottom, size)

    def draw_text(self, screen, words, left, bottom, size, color=WHITE):
        cv2.putText(screen, words, (left, bottom), cv2.FONT_HERSHEY_DUPLEX, size, color, 1, cv2.LINE_AA)