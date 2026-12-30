import time
import cv2
from classes.menu.button import ButtonMenu
from classes.menu.camera_screen import CameraScreen
from classes.menu.logo import Logo
from classes.menu.menu_screens import MenuScreens
from classes.menu.report_screen import ReportScreen
from classes.menu.text import Painter
from classes.menu.window_frame import WindowFrame

# key numbers: arrow keys (Windows, Linux), then the < and > keys
LEFT_KEYS = [2424832, 65361, ord("<"), ord(",")]
RIGHT_KEYS = [2555904, 65363, ord(">"), ord(".")]
UP_KEYS = [2490368, 65362]
DOWN_KEYS = [2621440, 65364]
F11_KEYS = [7995392, 65480]
ENTER_KEY = 13

class Window:
    """Connects the window, the screens and your keyboard."""

    def __init__(self, speaker):
        self.speaker = speaker
        self.clicked_button = None
        self.frame = WindowFrame()
        logo = Logo()
        self.frame.hide()  # set the logo while hidden
        logo.use_as_icon(self.frame.TITLE)
        self.frame.open_window()
        painter = Painter(self.frame.TITLE, self.frame.scale)
        self.buttons = ButtonMenu(painter)
        self.menu_screens = MenuScreens(painter, logo, self.buttons, self.frame)
        self.camera_screen = CameraScreen(painter, self.buttons)
        self.report_screen = ReportScreen(painter, self.buttons)

    def is_open(self):
        return self.frame.is_open()

    def animate_loading(self, message, start_percent, end_percent):
        return self.menu_screens.animate_loading(message, start_percent, end_percent)

    def draw_title_screen(self):
        self.menu_screens.draw_title_screen()

    def draw_options_screen(self, sensitivity_level, highest_level, music_on, guard_on):
        self.menu_screens.draw_options_screen(sensitivity_level, highest_level, music_on, guard_on)

    def draw_report_screen(self, report, profiles, alert_count):
        self.report_screen.draw(report, profiles, alert_count)

    def draw_camera_screen(self, frame, people, profiles, total_count,
                           sound_score, trigger_percent, guard_on):
        self.camera_screen.draw(frame, people, profiles, total_count,
                                sound_score, trigger_percent, guard_on)

    def show_buttons(self, scene):
        self.camera_screen.scanner.is_on = False
        self.buttons.show(scene)

    def show_message(self, words):
        self.camera_screen.show_message(words)

    def select_button(self, step):
        self.buttons.move(step)
        self.speaker.play_tick()

    def press_button(self):
        button_name = self.buttons.get_selected_name()
        self.speaker.play_click()
        if button_name == "SCAN":
            self.camera_screen.scanner.is_on = True
        else:
            self.clicked_button = button_name

    def take_clicked_button(self):
        button_name = self.clicked_button
        self.clicked_button = None
        return button_name

    def read_keys(self):
        wait_time = 15  # thousandths of a second
        if self.buttons.scene == "game":
            wait_time = 1  # the camera already slows it down
        key_code = cv2.waitKeyEx(wait_time)
        if self.frame.is_alt_f4_pressed():
            self.clicked_button = "QUIT"
        if key_code == -1:  # nothing pressed
            return
        self.buttons.last_input_time = time.time()
        if key_code in F11_KEYS:
            self.frame.toggle_full_screen()
        elif self.camera_screen.scanner.is_on:
            self.control_scanner(key_code)
        else:
            self.control_menu(key_code)

    def control_scanner(self, key_code):
        boosted = self.frame.is_shift_held()
        if key_code in LEFT_KEYS:
            self.camera_screen.scanner.move(-1, 0, boosted)
        elif key_code in RIGHT_KEYS:
            self.camera_screen.scanner.move(1, 0, boosted)
        elif key_code in UP_KEYS:
            self.camera_screen.scanner.move(0, -1, boosted)
        elif key_code in DOWN_KEYS:
            self.camera_screen.scanner.move(0, 1, boosted)
        elif key_code == ENTER_KEY:
            self.camera_screen.scanner.is_on = False
            self.speaker.play_click()

    def control_menu(self, key_code):
        if key_code == ENTER_KEY:
            self.press_button()
        elif self.buttons.is_side_by_side():
            self.control_row(key_code)
        else:
            self.control_column(key_code)

    def control_row(self, key_code):
        """Buttons beside each other: switch with < and >."""
        if key_code in LEFT_KEYS:
            self.select_button(-1)
        elif key_code in RIGHT_KEYS:
            self.select_button(1)
        elif self.buttons.scene == "game":  # up and down scroll the profiles
            self.scroll_profiles(key_code)

    def control_column(self, key_code):
        """Buttons on top of each other: switch with up and down."""
        if key_code in UP_KEYS or key_code in LEFT_KEYS:
            self.select_button(-1)
        elif key_code in DOWN_KEYS or key_code in RIGHT_KEYS:
            self.select_button(1)

    def scroll_profiles(self, key_code):
        if key_code in UP_KEYS:
            self.camera_screen.profile_panel.scroll(-1)
        elif key_code in DOWN_KEYS:
            self.camera_screen.profile_panel.scroll(1)