import time
import cv2
from classes.menu.button import ButtonMenu
from classes.menu.camera_screen import CameraScreen
from classes.menu.logo import Logo
from classes.menu.menu_screens import MenuScreens
from classes.menu.text import Painter
from classes.menu.profile_panel import ProfilePanel
from classes.settings import (WHITE, GRAY, DARK, ACCENT, GREEN, CARD, CARD_LIGHT, BOLD_FONT, IDLE_SECONDS,
    SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_MIDDLE, CREDIT_TEXT, PURPOSE_TEXT,
    VIDEO_LEFT, VIDEO_TOP, VIDEO_WIDTH, VIDEO_HEIGHT, SIGN_LEFT, SIGN_WIDTH,
    ARROW_CURSOR, CURSOR_SETTING)
from classes.menu.stick_figure import MOVEMENTS, StickFigure

UP_KEYS = [2490368, 65362, ord("w")]  # up arrow (Windows, Linux) or W
DOWN_KEYS = [2621440, 65364, ord("s")]  # down arrow or S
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
        self.use_arrow_cursor()
        self.logo = Logo()
        self.logo.use_as_icon(self.TITLE)
        self.painter = Painter(self.TITLE)
        self.figure = StickFigure()
        cv2.setMouseCallback(self.TITLE, self.handle_mouse)  # OpenCV runs this for the mouse
        self.clicked_button = None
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
        self.mouse_position = (0, 0)
        self.create_title_panel()
        self.create_options_panel()
        self.create_game_panel()
        self.show_buttons("title")

    def create_title_panel(self):
        left = SCREEN_MIDDLE - 130
        self.title_panel = [Button("START", left, 252, "g"),
                            Button("OPTIONS", left, 320, "o"),
                            Button("QUIT", left, 388, "q")]

    def create_options_panel(self):
        left = SCREEN_MIDDLE - 130
        self.options_panel = [Button("LESS", left, 330, "l"),
                              Button("MORE", left, 398, "h"),
                              Button("BACK", left, 466, "m")]

    def create_game_panel(self):
        right_edge = VIDEO_LEFT + VIDEO_WIDTH
        self.game_panel = [Button("MENU", right_edge - 110, 16, "m", width=110, height=40)]

    def show_buttons(self, scene):
        self.scene = scene
        self.selected_index = 0
        self.last_input_time = time.time()
        if scene == "title":
            self.visible_buttons = self.title_panel
        elif scene == "options":
            self.visible_buttons = self.options_panel
        else:
            self.visible_buttons = self.game_panel

    def handle_mouse(self, event, mouse_x, mouse_y, flags, extra):
        if event != cv2.EVENT_MOUSEMOVE or (mouse_x, mouse_y) != self.mouse_position:
            self.last_input_time = time.time()  # you are not idle
        self.mouse_position = (mouse_x, mouse_y)
        if self.scene == "game":
            if event == cv2.EVENT_MOUSEWHEEL:
                self.profile_panel.scroll(-1 if flags > 0 else 1)
                return
            if flags & cv2.EVENT_FLAG_LBUTTON:
                self.profile_panel.drag(mouse_x, mouse_y)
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
        """Move through the menu with the keyboard, or return the typed_letter typed."""
        key_code = cv2.waitKeyEx(10)
        if key_code == -1:  # nothing pressed
            return ""
        self.last_input_time = time.time()
        typed_letter = chr(key_code & 0xFF).lower()
        if key_code in UP_KEYS:
            self.move_selection(-1)
        elif key_code in DOWN_KEYS:
            self.move_selection(1)
        elif key_code == ENTER_KEY:
            self.press_button(self.visible_buttons[self.selected_index])
        for button in self.visible_buttons:
            if typed_letter == button.shortcut:
                self.press_button(button)
        return typed_letter

    def move_selection(self, step):
        if self.scene == "game":  # up and down scroll the profiles here
            self.profile_panel.scroll(step)
        else:
            self.select_button((self.selected_index + step) % len(self.visible_buttons))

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
            self.painter.draw_centered("AI Footstep Detector", 200, 44)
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
        self.painter.draw_centered("AI Footstep Detector", 190, 46)
        self.painter.draw_centered("See who is moving. Hear every step.", 228, 18, GRAY)
        self.figure.draw(screen, "WALKING", 290, 340)
        self.figure.draw(screen, "RUNNING", 890, 340)
        self.painter.draw_centered("Use your mouse, or the Up, Down and Enter keys", 545, 16, GRAY)
        self.painter.draw_text(PURPOSE_TEXT, 20, SCREEN_HEIGHT - 20, 16, GRAY)
        self.painter.draw_text(CREDIT_TEXT, SCREEN_WIDTH - 20, SCREEN_HEIGHT - 20, 16, GRAY, anchor="rs")
        self.draw_buttons(screen)
        self.painter.show(screen)

    def draw_options_screen(self, sensitivity_level, highest_level):
        screen = self.painter.new_screen()
        self.painter.draw_centered("Options", 130, 44)
        self.painter.draw_box(screen, 390, 165, 400, 135, CARD)
        self.painter.draw_centered(f"Sound sensitivity: {sensitivity_level} of {highest_level}", 210, 22)
        for level in range(highest_level):  # one small bar for each level
            color = ACCENT if level < sensitivity_level else CARD_LIGHT
            self.painter.draw_box(screen, 422 + level * 34, 232, 28, 14, color)
        self.painter.draw_centered("MORE hears softer steps", 280, 16, GRAY)
        self.draw_buttons(screen)
        self.painter.show(screen)

    def draw_camera_screen(self, frame, people, cards, movement, profiles, total_count):
        screen = self.painter.new_screen()
        self.draw_video(screen, frame, people)
        self.painter.draw_text("AI Footstep Detector", VIDEO_LEFT, 44, 26, font=BOLD_FONT)
        for index, (title, value, is_active) in enumerate(cards):
            self.draw_card(screen, 20 + index * 385, title, value, is_active)
        self.draw_movement_sign(screen, movement)
        self.profile_panel.draw(screen, profiles, total_count)
        self.draw_buttons(screen)
        self.painter.show(screen)

    def draw_video(self, screen, frame, people):
        """Shrink the camera picture without stretching it, then mark each person."""
        shrink = min(VIDEO_WIDTH / frame.shape[1], VIDEO_HEIGHT / frame.shape[0])
        video = cv2.resize(frame, None, fx=shrink, fy=shrink)
        video_height, video_width = video.shape[:2]
        left = VIDEO_LEFT + (VIDEO_WIDTH - video_width) // 2
        top = VIDEO_TOP + (VIDEO_HEIGHT - video_height) // 2
        for person in people:
            box = person.box
            box_left, box_top = int(box.origin_x * shrink), int(box.origin_y * shrink)
            box_size = (int(box.width * shrink), int(box.height * shrink))
            cv2.rectangle(video, (box_left, box_top, *box_size), GREEN, 2, cv2.LINE_AA)
            if person.number is not None:
                label_left = left + max(box_left, 0) + 8
                label_bottom = top + max(box_top, 0) + 24
                self.painter.draw_text(f"#{person.number}", label_left, label_bottom, 20, GREEN, font=BOLD_FONT)
        screen[top:top + video_height, left:left + video_width] = video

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
        if time.time() - self.last_input_time > IDLE_SECONDS:
            self.draw_hints(screen)

    def draw_hints(self, screen):
        """Animated arrows that point at each button and name its key."""
        slide = int(6 * math.sin(time.time() * 6))
        for button in self.visible_buttons:
            left = button.left + button.width + 14 + slide
            middle = button.top + button.height // 2
            cv2.arrowedLine(screen, (left + 30, middle), (left, middle), ACCENT, 2, cv2.LINE_AA, tipLength=0.4)
            self.painter.draw_text(f"Press {button.shortcut.upper()}", left + 40, middle, 15, GRAY, anchor="lm")
