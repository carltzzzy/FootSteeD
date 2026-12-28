"""Sizes, colors and texts. Change them here."""
# colors are (blue, green, red) because OpenCV is blue-first
WHITE, GRAY, DARK = (245, 242, 240), (175, 160, 148), (24, 18, 15)
ACCENT, GREEN = (248, 189, 56), (150, 215, 80)
CARD, CARD_LIGHT = (46, 35, 30), (72, 57, 48)
TOP_COLOR, BOTTOM_COLOR = (42, 26, 20), (16, 11, 9)
NORMAL_FONT, BOLD_FONT = "segoeui.ttf", "seguisb.ttf"  # Windows fonts
HINT_EVERY_SECONDS = 30  # while you are idle, the cloud comes back this often
HINT_STAYS_SECONDS = 6  # how long the cloud stays each time
SCREEN_WIDTH, SCREEN_HEIGHT = 1180, 620
SCREEN_MIDDLE = SCREEN_WIDTH // 2
LOGO_FILE = "Eon.png"
LOGO_SIZE, LOGO_TOP = 120, 20
APP_NAME = "AI Movement Sensor"
CREDIT_TEXT = "Made by: Carltzzy"
PURPOSE_TEXT = "Made for school purposes only"
ICON_SIZE = 64
ICON_VERSION = 0x00030000  # number that Windows asks for
SET_ICON_MESSAGE = 0x0080  # tells a window to change its icon
VIDEO_LEFT, VIDEO_TOP = 20, 70
VIDEO_WIDTH, VIDEO_HEIGHT = 640, 480
SIGN_LEFT, SIGN_WIDTH = 680, 200
ARROW_CURSOR = 32512  # Windows ID number of the normal arrow
CURSOR_SETTING = -12  # Windows ID number of a window's cursor