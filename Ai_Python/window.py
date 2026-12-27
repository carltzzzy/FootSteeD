import ctypes
import math
import time
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# colors are (blue, green, red) because OpenCV is blue-first
WHITE, GRAY, DARK = (245, 242, 240), (175, 160, 148), (24, 18, 15)
ACCENT, GREEN = (248, 189, 56), (150, 215, 80)
CARD, CARD_LIGHT = (46, 35, 30), (72, 57, 48)
TOP_COLOR, BOTTOM_COLOR = (42, 26, 20), (16, 11, 9)
NORMAL_FONT, BOLD_FONT = "segoeui.ttf", "seguisb.ttf"  # Windows fonts
IDLE_SECONDS = 3  # wait this long before showing the hints
SCREEN_WIDTH, SCREEN_HEIGHT = 1180, 620
SCREEN_MIDDLE = SCREEN_WIDTH // 2
VIDEO_LEFT, VIDEO_TOP = 20, 70
VIDEO_WIDTH, VIDEO_HEIGHT = 640, 480
SIGN_LEFT, SIGN_WIDTH = 680, 200
ARROW_CURSOR = 32512  # Windows ID number of the normal arrow
CURSOR_SETTING = -12  # Windows ID number of a window's cursor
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
    """A clickable rectangle with a name and a shortcut key."""

    def __init__(self, name, left, top, shortcut, width=260, height=54):
        self.name, self.left, self.top = name, left, top
        self.width, self.height = width, height
        self.shortcut = shortcut

    def contains(self, mouse_x, mouse_y):
        inside_x = self.left <= mouse_x <= self.left + self.width
        inside_y = self.top <= mouse_y <= self.top + self.height
        return inside_x and inside_y

class ProfilePanel:
    """The list of profiles on the right side, with a scroll bar."""

    LEFT, TOP, WIDTH = 900, VIDEO_TOP, 240
    ROW_HEIGHT, VISIBLE_ROWS = 121, 4
    BAR_LEFT, BAR_WIDTH = 1152, 8
    BAR_HEIGHT = ROW_HEIGHT * VISIBLE_ROWS - 6

    def __init__(self, window):
        self.window = window
        self.first_row = 0  # the profile shown at the top
        self.row_count = 0

    def scroll(self, rows):
        last_first_row = max(0, self.row_count - self.VISIBLE_ROWS)
        self.first_row = min(max(self.first_row + rows, 0), last_first_row)

    def drag(self, mouse_x, mouse_y):
        if mouse_x >= self.BAR_LEFT - 8 and mouse_y >= self.TOP:
            row = (mouse_y - self.TOP) * self.row_count // self.BAR_HEIGHT
            self.scroll(row - self.VISIBLE_ROWS // 2 - self.first_row)

    def draw(self, screen, profiles, total_count):
        self.row_count = len(profiles)
        self.window.draw_text("Profiles", self.LEFT, 40, 22, font=BOLD_FONT)
        self.window.draw_text(f"Total: {total_count}", self.LEFT + self.WIDTH, 40, 16, GRAY, anchor="rs")
        visible_profiles = profiles[self.first_row:self.first_row + self.VISIBLE_ROWS]
        for row, person in enumerate(visible_profiles):
            self.draw_profile(screen, person, self.TOP + row * self.ROW_HEIGHT)
        if self.row_count > self.VISIBLE_ROWS:
            self.draw_scroll_bar(screen)

    def draw_profile(self, screen, person, top):
        left = self.LEFT
        self.window.draw_box(screen, left, top, self.WIDTH, 115, CARD)
        screen[top + 10:top + 80, left + 10:left + 70] = person.picture
        seconds_seen = int(person.last_seen - person.first_seen)
        self.window.draw_text(f"{person.kind} #{person.number}", left + 82, top + 30, 18, ACCENT, font=BOLD_FONT)
        self.window.draw_text(person.movement.title(), left + 82, top + 54, 16)
        self.window.draw_text(person.direction, left + 82, top + 76, 15, GRAY)
        self.window.draw_text(f"{person.arrival_time}  ({seconds_seen}s)", left + 12, top + 103, 14, GRAY)

    def draw_scroll_bar(self, screen):
        thumb_height = self.BAR_HEIGHT * self.VISIBLE_ROWS // self.row_count
        thumb_top = self.TOP + self.BAR_HEIGHT * self.first_row // self.row_count
        self.window.draw_box(screen, self.BAR_LEFT, self.TOP, self.BAR_WIDTH, self.BAR_HEIGHT, CARD)
        self.window.draw_box(screen, self.BAR_LEFT, thumb_top, self.BAR_WIDTH, thumb_height, ACCENT)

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
        cv2.setMouseCallback(self.TITLE, self.handle_mouse)  # OpenCV runs this for the mouse
        self.clicked_button = None
        self.fonts = {}  # fonts that are already loaded
        self.waiting_texts = []  # words to write on the next picture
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
        self.background = self.create_background()
        self.profile_panel = ProfilePanel(self)
        self.mouse_position = (0, 0)
        self.create_title_panel()
        self.create_options_panel()
        self.create_game_panel()
        self.show_buttons("title")

    def create_background(self):
        colors = np.linspace(TOP_COLOR, BOTTOM_COLOR, SCREEN_HEIGHT).astype(np.uint8)
        return np.repeat(colors[:, np.newaxis, :], SCREEN_WIDTH, axis=1)

    def create_title_panel(self):
        left = SCREEN_MIDDLE - 130
        self.title_panel = [Button("START", left, 250, "g"),
                            Button("OPTIONS", left, 318, "o"),
                            Button("QUIT", left, 386, "q")]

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
            screen = self.new_screen()
            self.draw_centered("AI Footstep Detector", 180, 44)
            spin_angle = int(time.time() * 400) % 360
            cv2.ellipse(screen, (SCREEN_MIDDLE, 275), (32, 32), spin_angle, 0, 270, ACCENT, 5, cv2.LINE_AA)
            self.draw_box(screen, 340, 362, 500, 10, CARD_LIGHT)
            self.draw_box(screen, 340, 362, 5 * percent, 10, ACCENT)
            self.draw_centered(f"{percent}%", 420, 24)
            self.draw_centered(message, 455, 16, GRAY)
            self.show(screen)
            cv2.waitKey(20)
            if not self.is_open():
                return False
        return True

    def draw_title_screen(self):
        screen = self.new_screen()
        self.draw_centered("AI Footstep Detector", 145, 52)
        self.draw_centered("See who is moving. Hear every step.", 190, 20, GRAY)
        self.draw_figure(screen, "WALKING", 290, 340)
        self.draw_figure(screen, "RUNNING", 890, 340)
        self.draw_centered("Use your mouse, or the Up, Down and Enter keys", 585, 16, GRAY)
        self.draw_buttons(screen)
        self.show(screen)

    def draw_options_screen(self, sensitivity_level, highest_level):
        screen = self.new_screen()
        self.draw_centered("Options", 130, 44)
        self.draw_box(screen, 390, 165, 400, 135, CARD)
        self.draw_centered(f"Sound sensitivity: {sensitivity_level} of {highest_level}", 210, 22)
        for level in range(highest_level):  # one small bar for each level
            color = ACCENT if level < sensitivity_level else CARD_LIGHT
            self.draw_box(screen, 422 + level * 34, 232, 28, 14, color)
        self.draw_centered("MORE hears softer steps", 280, 16, GRAY)
        self.draw_buttons(screen)
        self.show(screen)

    def draw_camera_screen(self, frame, people, cards, movement, profiles, total_count):
        screen = self.new_screen()
        self.draw_video(screen, frame, people)
        self.draw_text("AI Footstep Detector", VIDEO_LEFT, 44, 26, font=BOLD_FONT)
        for index, (title, value, is_active) in enumerate(cards):
            self.draw_card(screen, 20 + index * 385, title, value, is_active)
        self.draw_movement_sign(screen, movement)
        self.profile_panel.draw(screen, profiles, total_count)
        self.draw_buttons(screen)
        self.show(screen)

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
                self.draw_text(f"#{person.number}", label_left, label_bottom, 20, GREEN, font=BOLD_FONT)
        screen[top:top + video_height, left:left + video_width] = video

    def draw_card(self, screen, left, title, value, is_active):
        top = SCREEN_HEIGHT - 60
        color = ACCENT if is_active else WHITE
        self.draw_box(screen, left, top, 370, 52, CARD)
        cv2.circle(screen, (left + 22, top + 26), 6, ACCENT if is_active else CARD_LIGHT, -1, cv2.LINE_AA)
        self.draw_text(title, left + 42, top + 32, 14, GRAY)
        self.draw_text(value, left + 350, top + 34, 22, color, font=BOLD_FONT, anchor="rs")

    def draw_movement_sign(self, screen, movement):
        sign_middle = SIGN_LEFT + SIGN_WIDTH // 2
        self.draw_box(screen, SIGN_LEFT, VIDEO_TOP, SIGN_WIDTH, VIDEO_HEIGHT, CARD)
        self.draw_figure(screen, movement, sign_middle, 180)
        self.draw_text(movement.title(), sign_middle, 290, 24, ACCENT, font=BOLD_FONT, anchor="ms")
        for index, name in enumerate(MOVEMENTS):  # list of all types
            row_top = 315 + index * 34
            color = GRAY
            if name == movement:
                self.draw_box(screen, SIGN_LEFT + 16, row_top, SIGN_WIDTH - 32, 30, ACCENT)
                color = DARK
            self.draw_text(name.title(), sign_middle, row_top + 21, 15, color, anchor="ms")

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
            cv2.line(screen, hip, knee, ACCENT, 5, cv2.LINE_AA)
            cv2.line(screen, knee, foot, ACCENT, 5, cv2.LINE_AA)
            cv2.line(screen, shoulder, elbow, GREEN, 4, cv2.LINE_AA)
            cv2.line(screen, elbow, hand, GREEN, 4, cv2.LINE_AA)

    def point_from(self, start, degrees, length):
        """Return the point found by going from start at an angle (0 = down)."""
        angle = math.radians(degrees)
        return (int(start[0] + length * math.sin(angle)), int(start[1] + length * math.cos(angle)))

    def new_screen(self):
        self.waiting_texts = []
        return self.background.copy()

    def draw_box(self, screen, left, top, width, height, color):
        """Draw a filled rectangle with round corners."""
        if width <= 0:
            return
        radius = min(12, (width - 1) // 2, (height - 1) // 2)
        right, bottom = left + width - 1, top + height - 1
        cv2.rectangle(screen, (left + radius, top), (right - radius, bottom), color, -1)
        cv2.rectangle(screen, (left, top + radius), (right, bottom - radius), color, -1)
        for corner_x in (left + radius, right - radius):
            for corner_y in (top + radius, bottom - radius):
                cv2.circle(screen, (corner_x, corner_y), radius, color, -1, cv2.LINE_AA)

    def draw_buttons(self, screen):
        for index, button in enumerate(self.visible_buttons):
            box_color, text_color = CARD_LIGHT, WHITE
            if index == self.selected_index:  # highlighted
                box_color, text_color = ACCENT, DARK
            self.draw_box(screen, button.left, button.top, button.width, button.height, box_color)
            middle_x = button.left + button.width // 2
            middle_y = button.top + button.height // 2
            self.draw_text(button.name.title(), middle_x, middle_y, 20, text_color, font=BOLD_FONT, anchor="mm")
        if time.time() - self.last_input_time > IDLE_SECONDS:
            self.draw_hints(screen)

    def draw_hints(self, screen):
        """Animated arrows that point at each button and name its key."""
        slide = int(6 * math.sin(time.time() * 6))
        for button in self.visible_buttons:
            left = button.left + button.width + 14 + slide
            middle = button.top + button.height // 2
            cv2.arrowedLine(screen, (left + 30, middle), (left, middle), ACCENT, 2, cv2.LINE_AA, tipLength=0.4)
            self.draw_text(f"Press {button.shortcut.upper()}", left + 40, middle, 15, GRAY, anchor="lm")

    def draw_text(self, words, x, y, size, color=WHITE, font=NORMAL_FONT, anchor="ls"):
        """Remember the words. show() writes them all at once.
        anchor: "ls" = x is the left, "ms" = the middle, "rs" = the right."""
        self.waiting_texts.append((words, x, y, size, color, font, anchor))

    def draw_centered(self, words, bottom, size, color=WHITE):
        self.draw_text(words, SCREEN_MIDDLE, bottom, size, color, anchor="ms")

    def load_font(self, font, size):
        if (font, size) not in self.fonts:
            self.fonts[(font, size)] = ImageFont.truetype(font, size)
        return self.fonts[(font, size)]

    def show(self, screen):
        picture = Image.fromarray(screen)  # Pillow can write with smooth fonts
        pen = ImageDraw.Draw(picture)
        for words, x, y, size, color, font, anchor in self.waiting_texts:
            pen.text((x, y), words, font=self.load_font(font, size), fill=color, anchor=anchor)
        cv2.imshow(self.TITLE, np.asarray(picture))