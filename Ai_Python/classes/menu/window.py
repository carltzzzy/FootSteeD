import ctypes
import math
import time
import cv2
from classes.menu.button import Button
from classes.menu.logo import Logo
from classes.menu.text import Painter
from classes.menu.profile_panel import ProfilePanel
from classes.settings import (WHITE, GRAY, DARK, ACCENT, GREEN, CARD, CARD_LIGHT, BOLD_FONT, APP_NAME,
    SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_MIDDLE, CREDIT_TEXT, PURPOSE_TEXT,
    VIDEO_LEFT, VIDEO_TOP, VIDEO_WIDTH, VIDEO_HEIGHT, SIGN_LEFT, SIGN_WIDTH,
    ARROW_CURSOR, CURSOR_SETTING, BIGGEST_SCALE, HINT_EVERY_SECONDS, HINT_STAYS_SECONDS)
from classes.menu.stick_figure import MOVEMENTS, StickFigure

# arrow key numbers: (Windows, Linux)
LEFT_KEYS, UP_KEYS = [2424832, 65361], [2490368, 65362]
RIGHT_KEYS, DOWN_KEYS = [2555904, 65363], [2621440, 65364]
ENTER_KEY = 13

class Scanner:
    """A cursor you move over the camera picture to check who is there."""

    STEP = 0.04  # how far one arrow press moves (1 = the whole picture)

    def __init__(self):
        self.is_on = False
        self.across, self.down = 0.5, 0.5  # start in the middle

    def move(self, steps_across, steps_down):
        self.across = min(max(self.across + steps_across * self.STEP, 0), 1)
        self.down = min(max(self.down + steps_down * self.STEP, 0), 1)

    def find_person(self, x, y, people):
        for person in people:
            box = person.box
            if box.origin_x <= x <= box.origin_x + box.width and box.origin_y <= y <= box.origin_y + box.height:
                return person
        return None

    def draw(self, video, people):
        x = int(self.across * (video.shape[1] - 1))
        y = int(self.down * (video.shape[0] - 1))
        person = self.find_person(x, y, people)
        color, message = ACCENT, "Scanning..."
        if person is not None:  # the cursor is on somebody
            color = GREEN
            number = f" #{person.number}" if person.number is not None else ""
            seconds_seen = int(person.last_seen - person.first_seen)
            message = f"{person.kind}{number}: {person.movement.title()}, {seconds_seen}s"
        radius = int(34 + 5 * math.sin(time.time() * 6))  # the ring pulses
        spin_angle = int(time.time() * 180) % 360
        cv2.circle(video, (x, y), radius, color, 2, cv2.LINE_AA)
        cv2.ellipse(video, (x, y), (radius + 9, radius + 9), spin_angle, 0, 100, color, 4, cv2.LINE_AA)
        cv2.line(video, (x - 18, y), (x + 18, y), color, 2, cv2.LINE_AA)
        cv2.line(video, (x, y - 18), (x, y + 18), color, 2, cv2.LINE_AA)
        self.write(video, message, 20, 40, color)
        self.write(video, "Arrows = move   Enter = stop", 20, video.shape[0] - 20, WHITE)

    def write(self, video, words, x, y, color):
        for text_color, thickness in ((DARK, 6), (color, 2)):  # dark edge, then color
            cv2.putText(video, words, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.8, text_color, thickness, cv2.LINE_AA)

class Window:
    """Everything you see: the menu, the camera and the animated sign."""

    TITLE = APP_NAME

    def __init__(self, speaker):
        self.speaker = speaker
        self.selected_index = 0  # which button is highlighted
        ctypes.windll.user32.SetProcessDPIAware()  # stops Windows from blurring the window
        screen_width = ctypes.windll.user32.GetSystemMetrics(0)
        screen_height = ctypes.windll.user32.GetSystemMetrics(1)
        # the biggest size that still fits on your screen
        scale = min(screen_width * 0.9 / SCREEN_WIDTH, screen_height * 0.8 / SCREEN_HEIGHT)
        scale = min(scale, BIGGEST_SCALE)
        self.scale = scale
        width = int(SCREEN_WIDTH * scale)
        height = int(SCREEN_HEIGHT * scale)
        cv2.namedWindow(self.TITLE, cv2.WINDOW_NORMAL | cv2.WINDOW_GUI_NORMAL)
        cv2.resizeWindow(self.TITLE, width, height)
        cv2.moveWindow(self.TITLE, (screen_width - width) // 2, (screen_height - height) // 2)
        self.use_arrow_cursor()
        self.logo = Logo()
        self.logo.use_as_icon(self.TITLE)
        self.painter = Painter(self.TITLE, scale)
        self.figure = StickFigure()
        self.scanner = Scanner()
        self.clicked_button = None
        self.frames_per_second = 0.0
        self.last_frame_time = time.time()
        self.initialize_ui()

    def use_arrow_cursor(self):
        """OpenCV shows a + cursor, so tell Windows to use the normal arrow."""
        user32 = ctypes.windll.user32
        handle_type = ctypes.c_void_p  # Windows calls its ID numbers "handles"
        user32.FindWindowW.restype = handle_type
        user32.FindWindowExW.restype = handle_type
        user32.FindWindowExW.argtypes = [handle_type, handle_type, handle_type, handle_type]
        user32.LoadCursorW.restype = handle_type
        user32.LoadCursorW.argtypes = [handle_type, handle_type]
        user32.SetClassLongPtrW.argtypes = [handle_type, ctypes.c_int, handle_type]
        outer_window = user32.FindWindowW(None, self.TITLE)
        picture_area = user32.FindWindowExW(outer_window, None, None, None)
        arrow_cursor = user32.LoadCursorW(None, ARROW_CURSOR)
        for window_handle in (outer_window, picture_area):
            user32.SetClassLongPtrW(window_handle, CURSOR_SETTING, arrow_cursor)

    def initialize_ui(self):
        self.profile_panel = ProfilePanel(self.painter)
        self.create_title_panel()
        self.create_options_panel()
        self.create_game_panel()
        self.show_buttons("title")

    def create_title_panel(self):
        left = SCREEN_MIDDLE - 130
        self.title_panel = [Button("START", left, 252),
                            Button("OPTIONS", left, 320),
                            Button("QUIT", left, 388)]

    def create_options_panel(self):
        left = SCREEN_MIDDLE - 130
        self.options_panel = [Button("LESS", left, 330),
                              Button("MORE", left, 398),
                              Button("MUSIC", left, 466),
                              Button("BACK", left, 534)]

    def create_game_panel(self):
        self.game_panel = [Button("SCAN", 435, 16, width=105, height=40),
                           Button("MENU", 550, 16, width=110, height=40)]

    def show_buttons(self, scene):
        self.scene = scene
        self.selected_index = 0
        self.scanner.is_on = False
        self.last_input_time = time.time()
        if scene == "title":
            self.visible_buttons = self.title_panel
        elif scene == "options":
            self.visible_buttons = self.options_panel
        else:
            self.visible_buttons = self.game_panel

    def select_button(self, step):
        self.selected_index = (self.selected_index + step) % len(self.visible_buttons)
        self.speaker.play_tick()

    def press_button(self):
        button = self.visible_buttons[self.selected_index]
        self.speaker.play_click()
        if button.name == "SCAN":
            self.scanner.is_on = True
        else:
            self.clicked_button = button.name

    def take_clicked_button(self):
        button_name = self.clicked_button
        self.clicked_button = None
        return button_name

    def read_keys(self):
        wait = 1 if self.scene == "game" else 15  # the camera already sets the pace
        key_code = cv2.waitKeyEx(wait)
        if key_code == -1:  # nothing pressed
            return
        self.last_input_time = time.time()
        if self.scanner.is_on:
            self.control_scanner(key_code)
        else:
            self.control_menu(key_code)

    def control_scanner(self, key_code):
        if key_code in LEFT_KEYS:
            self.scanner.move(-1, 0)
        elif key_code in RIGHT_KEYS:
            self.scanner.move(1, 0)
        elif key_code in UP_KEYS:
            self.scanner.move(0, -1)
        elif key_code in DOWN_KEYS:
            self.scanner.move(0, 1)
        elif key_code == ENTER_KEY:
            self.scanner.is_on = False
            self.speaker.play_click()

    def control_menu(self, key_code):
        in_game = self.scene == "game"  # there, up and down scroll the profiles
        if key_code in LEFT_KEYS:
            self.select_button(-1)
        elif key_code in RIGHT_KEYS:
            self.select_button(1)
        elif key_code in UP_KEYS:
            if in_game:
                self.profile_panel.scroll(-1)
            else:
                self.select_button(-1)
        elif key_code in DOWN_KEYS:
            if in_game:
                self.profile_panel.scroll(1)
            else:
                self.select_button(1)
        elif key_code == ENTER_KEY:
            self.press_button()

    def is_open(self):
        try:
            return cv2.getWindowProperty(self.TITLE, cv2.WND_PROP_VISIBLE) >= 1
        except cv2.error:  # the window no longer exists
            return False

    def animate_loading(self, message, start_percent, end_percent):
        """Fill the loading bar. Returns False if you closed the window."""
        for step in range(36):
            percent = start_percent + (end_percent - start_percent) * step // 35
            screen = self.painter.new_screen()
            self.logo.draw(screen)
            self.painter.draw_centered(APP_NAME, 200, 44)
            spin_angle = int(time.time() * 400) % 360
            cv2.ellipse(screen, (SCREEN_MIDDLE, 275), (32, 32), spin_angle, 0, 270, ACCENT, 5, cv2.LINE_AA)
            self.painter.draw_box(screen, 340, 362, 500, 10, CARD_LIGHT)
            self.painter.draw_box(screen, 340, 362, 5 * percent, 10, ACCENT)
            self.painter.draw_centered(f"{percent}%", 420, 24)
            self.painter.draw_centered(message, 455, 16, GRAY)
            self.painter.show(screen)
            cv2.waitKey(20)
            if not self.is_open():
                return False
        return True

    def draw_title_screen(self):
        screen = self.painter.new_screen()
        self.logo.draw(screen)
        self.painter.draw_centered(APP_NAME, 190, 46)
        self.painter.draw_centered("See who is moving. Hear every step.", 228, 18, GRAY)
        self.figure.draw(screen, "WALKING", 290, 340)
        self.figure.draw(screen, "RUNNING", 890, 340)
        self.painter.draw_centered("Use the arrow keys to choose, then press Enter", 545, 16, GRAY)
        self.painter.draw_text(PURPOSE_TEXT, 20, SCREEN_HEIGHT - 20, 16, GRAY)
        self.painter.draw_text(CREDIT_TEXT, SCREEN_WIDTH - 20, SCREEN_HEIGHT - 20, 16, GRAY, anchor="rs")
        self.draw_buttons(screen)
        self.painter.show(screen)

    def draw_options_screen(self, sensitivity_level, highest_level, music_on):
        screen = self.painter.new_screen()
        self.painter.draw_centered("Options", 130, 44)
        self.painter.draw_box(screen, 390, 165, 400, 135, CARD)
        self.painter.draw_centered(f"Sound sensitivity: {sensitivity_level} of {highest_level}", 210, 22)
        for level in range(highest_level):  # one small bar for each level
            color = ACCENT if level < sensitivity_level else CARD_LIGHT
            self.painter.draw_box(screen, 422 + level * 34, 232, 28, 14, color)
        music_word = "On" if music_on else "Off"
        self.painter.draw_centered(f"MORE hears softer steps.    Music: {music_word}", 280, 16, GRAY)
        self.draw_buttons(screen)
        self.painter.show(screen)

    def draw_camera_screen(self, frame, people, cards, movement, profiles, total_count):
        screen = self.painter.new_screen()
        now = time.time()
        speed = 1 / max(now - self.last_frame_time, 0.001)
        self.frames_per_second = self.frames_per_second * 0.9 + speed * 0.1  # steady number
        self.last_frame_time = now
        self.painter.draw_box(screen, VIDEO_LEFT - 8, 14, 345, 44, CARD)
        self.painter.draw_text(f"{self.frames_per_second:.0f} FPS", 370, 44, 16, GRAY)
        self.draw_video(screen, frame, people)
        self.painter.draw_text(APP_NAME, VIDEO_LEFT, 44, 26, font=BOLD_FONT)
        for index, (title, value, is_active) in enumerate(cards):
            self.draw_card(screen, 20 + index * 385, title, value, is_active)
        self.draw_movement_sign(screen, movement)
        self.profile_panel.draw(screen, profiles, total_count)
        self.draw_buttons(screen)
        self.painter.show(screen)

    def draw_video(self, screen, frame, people):
        """Fit the camera picture without stretching it, then mark each person."""
        shrink = min(VIDEO_WIDTH / frame.shape[1], VIDEO_HEIGHT / frame.shape[0])
        video_width, video_height = int(frame.shape[1] * shrink), int(frame.shape[0] * shrink)
        left = VIDEO_LEFT + (VIDEO_WIDTH - video_width) // 2
        top = VIDEO_TOP + (VIDEO_HEIGHT - video_height) // 2
        video = frame.copy()  # the AI is still reading the original
        for person in people:
            box = person.box
            cv2.rectangle(video, (box.origin_x, box.origin_y, box.width, box.height),
                          GREEN, round(2 / shrink), cv2.LINE_AA)
            if person.number is not None:
                label_left = left + int(max(box.origin_x, 0) * shrink) + 8
                label_bottom = top + int(max(box.origin_y, 0) * shrink) + 24
                self.painter.draw_text(f"#{person.number}", label_left, label_bottom, 20, GREEN, font=BOLD_FONT)
        if self.scanner.is_on:
            self.scanner.draw(video, people)
        self.painter.draw_picture(video, left, top, video_width, video_height)

    def draw_card(self, screen, left, title, value, is_active):
        top = SCREEN_HEIGHT - 60
        color = ACCENT if is_active else WHITE
        self.painter.draw_box(screen, left, top, 370, 52, CARD)
        cv2.circle(screen, (left + 22, top + 26), 6, ACCENT if is_active else CARD_LIGHT, -1, cv2.LINE_AA)
        self.painter.draw_text(title, left + 42, top + 32, 14, GRAY)
        self.painter.draw_text(value, left + 350, top + 34, 22, color, font=BOLD_FONT, anchor="rs")

    def draw_movement_sign(self, screen, movement):
        sign_middle = SIGN_LEFT + SIGN_WIDTH // 2
        self.painter.draw_box(screen, SIGN_LEFT, VIDEO_TOP, SIGN_WIDTH, VIDEO_HEIGHT, CARD)
        if movement != "NOBODY":
            self.figure.draw(screen, movement, sign_middle, 180)
        self.painter.draw_text(movement.title(), sign_middle, 290, 24, ACCENT, font=BOLD_FONT, anchor="ms")
        for index, name in enumerate(MOVEMENTS):  # list of all types
            row_top = 315 + index * 34
            color = GRAY
            if name == movement:
                self.painter.draw_box(screen, SIGN_LEFT + 16, row_top, SIGN_WIDTH - 32, 30, ACCENT)
                color = DARK
            self.painter.draw_text(name.title(), sign_middle, row_top + 21, 15, color, anchor="ms")

    def draw_buttons(self, screen):
        for index, button in enumerate(self.visible_buttons):
            box_color, text_color = CARD_LIGHT, WHITE
            if index == self.selected_index:  # highlighted
                box_color, text_color = ACCENT, DARK
            self.painter.draw_box(screen, button.left, button.top, button.width, button.height, box_color)
            middle_x = button.left + button.width // 2
            middle_y = button.top + button.height // 2
            self.painter.draw_text(button.name.title(), middle_x, middle_y, 20, text_color, font=BOLD_FONT, anchor="mm")
        self.draw_cloud_hint()

    def draw_cloud_hint(self):
        """While you are idle, a cloud appears now and then to show the controls."""
        idle_seconds = time.time() - self.last_input_time
        if idle_seconds < HINT_EVERY_SECONDS or idle_seconds % HINT_EVERY_SECONDS > HINT_STAYS_SECONDS:
            return
        if self.scene != "game":
            self.painter.draw_cloud("Arrows = Choose    Enter = Press", 990, 80)
        elif not self.scanner.is_on:  # the scanner shows its own help
            words = "Left/Right = Choose    Up/Down = Profiles    Enter = Press"
            self.painter.draw_cloud(words, VIDEO_LEFT + VIDEO_WIDTH // 2, 470)