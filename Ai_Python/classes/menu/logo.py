import ctypes
import cv2
import numpy as np
from classes.settings import (SCREEN_MIDDLE, LOGO_FILE, LOGO_SIZE, LOGO_TOP, SMALL_ICON_SIZE, BIG_ICON_SIZE,
    ICON_VERSION, SET_ICON_MESSAGE, SMALL_ICON_SETTING, BIG_ICON_SETTING)

class Logo:
    """The app picture: on the screen and on the window."""

    def __init__(self):
        self.picture = self.load_picture()

    def load_picture(self):
        """Cut away the empty space, but keep the see-through background."""
        picture = cv2.imread(LOGO_FILE, cv2.IMREAD_UNCHANGED)
        if picture is None:
            raise FileNotFoundError(f"Put {LOGO_FILE} in the same folder as main.py")
        see_through = picture[:, :, 3]  # 0 = empty, 255 = solid
        left, top, width, height = cv2.boundingRect(see_through)
        side = max(width, height)
        square = np.zeros((side, side, 4), np.uint8)  # empty square
        start_x, start_y = (side - width) // 2, (side - height) // 2
        cropped = picture[top:top + height, left:left + width]
        square[start_y:start_y + height, start_x:start_x + width] = cropped
        return square

    def draw(self, screen):
        left = SCREEN_MIDDLE - LOGO_SIZE // 2
        small_logo = cv2.resize(self.picture, (LOGO_SIZE, LOGO_SIZE), interpolation=cv2.INTER_AREA)
        behind_logo = screen[LOGO_TOP:LOGO_TOP + LOGO_SIZE, left:left + LOGO_SIZE]
        solid = small_logo[:, :, 3:] / 255  # how much of each dot is logo
        behind_logo[:] = small_logo[:, :, :3] * solid + behind_logo * (1 - solid)

    def use_as_icon(self, title):
        """Show the logo on the title bar and on the taskbar."""
        user32 = ctypes.windll.user32
        handle_type = ctypes.c_void_p
        user32.FindWindowW.restype = handle_type
        user32.SendMessageW.argtypes = [handle_type, ctypes.c_uint, handle_type, handle_type]
        user32.SetClassLongPtrW.argtypes = [handle_type, ctypes.c_int, handle_type]
        outer_window = user32.FindWindowW(None, title)
        small_icon = self.make_icon(SMALL_ICON_SIZE)
        big_icon = self.make_icon(BIG_ICON_SIZE)
        user32.SendMessageW(outer_window, SET_ICON_MESSAGE, 0, small_icon)  # 0 = small
        user32.SendMessageW(outer_window, SET_ICON_MESSAGE, 1, big_icon)  # 1 = big
        # replace OpenCV's blank icon too
        user32.SetClassLongPtrW(outer_window, SMALL_ICON_SETTING, small_icon)
        user32.SetClassLongPtrW(outer_window, BIG_ICON_SETTING, big_icon)

    def make_icon(self, size):
        user32 = ctypes.windll.user32
        user32.CreateIconFromResourceEx.restype = ctypes.c_void_p
        small_logo = cv2.resize(self.picture, (size, size), interpolation=cv2.INTER_AREA)
        png_data = cv2.imencode(".png", small_logo)[1].tobytes()
        return user32.CreateIconFromResourceEx(png_data, len(png_data), True, ICON_VERSION,
                                               size, size, 0)