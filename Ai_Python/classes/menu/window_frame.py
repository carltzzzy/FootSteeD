import ctypes
import cv2
from classes.settings import (APP_NAME, SCREEN_WIDTH, SCREEN_HEIGHT, BIGGEST_SCALE, ARROW_CURSOR,
    CURSOR_SETTING, MAXIMIZE_WINDOW, RESTORE_WINDOW, SHIFT_KEY, ALT_KEY, F4_KEY)

class WindowFrame:
    """The window itself: its size, full screen, cursor and special keys."""

    TITLE = APP_NAME

    def __init__(self):
        self.is_full_screen = False
        self.user32 = ctypes.windll.user32
        self.user32.SetProcessDPIAware()  # stops Windows from blurring the window
        screen_width = self.user32.GetSystemMetrics(0)
        screen_height = self.user32.GetSystemMetrics(1)
        # the biggest size that still fits on your screen, used when not maximized
        scale = min(screen_width * 0.9 / SCREEN_WIDTH, screen_height * 0.8 / SCREEN_HEIGHT)
        self.scale = min(scale, BIGGEST_SCALE)
        width = int(SCREEN_WIDTH * self.scale)
        height = int(SCREEN_HEIGHT * self.scale)
        # FREERATIO lets you drag the window into any shape
        cv2.namedWindow(self.TITLE, cv2.WINDOW_NORMAL | cv2.WINDOW_FREERATIO | cv2.WINDOW_GUI_NORMAL)
        cv2.resizeWindow(self.TITLE, width, height)
        cv2.moveWindow(self.TITLE, (screen_width - width) // 2, (screen_height - height) // 2)
        self.outer_window = self.find_window()
        self.hide_mouse_cursor()
        self.show(MAXIMIZE_WINDOW)

    def find_window(self):
        handle_type = ctypes.c_void_p  # Windows calls its ID numbers "handles"
        self.user32.FindWindowW.restype = handle_type
        self.user32.GetForegroundWindow.restype = handle_type
        return self.user32.FindWindowW(None, self.TITLE)

    def hide_mouse_cursor(self):
        """No cursor over the app. The title bar keeps the normal arrow."""
        handle_type = ctypes.c_void_p
        self.user32.FindWindowExW.restype = handle_type
        self.user32.FindWindowExW.argtypes = [handle_type, handle_type, handle_type, handle_type]
        self.user32.LoadCursorW.restype = handle_type
        self.user32.LoadCursorW.argtypes = [handle_type, handle_type]
        self.user32.SetClassLongPtrW.argtypes = [handle_type, ctypes.c_int, handle_type]
        picture_area = self.user32.FindWindowExW(self.outer_window, None, None, None)
        arrow_cursor = self.user32.LoadCursorW(None, ARROW_CURSOR)
        self.user32.SetClassLongPtrW(self.outer_window, CURSOR_SETTING, arrow_cursor)
        self.user32.SetClassLongPtrW(picture_area, CURSOR_SETTING, None)  # None = no cursor

    def show(self, how):
        self.user32.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
        self.user32.ShowWindow(self.outer_window, how)

    def toggle_full_screen(self):
        self.is_full_screen = not self.is_full_screen
        if self.is_full_screen:
            self.show(RESTORE_WINDOW)  # leave "maximized" first
            cv2.setWindowProperty(self.TITLE, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
        else:
            cv2.setWindowProperty(self.TITLE, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_NORMAL)
            self.show(MAXIMIZE_WINDOW)

    def is_held(self, key):
        return bool(self.user32.GetAsyncKeyState(key) & 0x8000)

    def is_shift_held(self):
        return self.is_held(SHIFT_KEY)

    def is_alt_f4_pressed(self):
        """OpenCV ignores Alt+F4, so we check the two keys ourselves."""
        in_front = self.user32.GetForegroundWindow() == self.outer_window
        return in_front and self.is_held(ALT_KEY) and self.is_held(F4_KEY)

    def is_open(self):
        try:
            return cv2.getWindowProperty(self.TITLE, cv2.WND_PROP_VISIBLE) >= 1
        except cv2.error:  # the window no longer exists
            return False