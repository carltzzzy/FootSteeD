"""Sizes, colors and texts. Change them here."""
# colors are (blue, green, red) because OpenCV is blue-first
WHITE, GRAY, DARK = (232, 245, 255), (150, 200, 232), (14, 26, 45)
ACCENT, GREEN = (40, 180, 255), (140, 215, 130)  # sun yellow, cactus green
CARD, CARD_LIGHT = (24, 42, 70), (40, 70, 112)  # dark and light brown
SKY_TOP, SKY_BOTTOM = (20, 60, 140), (70, 185, 250)  # burnt orange to yellow
SUN_COLOR, SAND_COLOR = (170, 235, 255), (150, 215, 255)
# each dune: (color, height on the screen, wave size, wave length, shift)
DUNES = [((40, 130, 225), 390, 45, 190, 0.0),
         ((30, 100, 190), 455, 35, 140, 2.0),
         ((24, 70, 135), 525, 25, 230, 4.0),
         ((16, 40, 80), 585, 14, 160, 1.0)]
SAND_GRAINS = 70  # tiny dots that blow across the screen
MOST_STRETCH = 0.1  # a window shape this close (10%) is filled completely
BIGGEST_SCALE = 1.7  # sharpest drawing size; lower it if the app is slow
SMALLEST_SCALE = 0.4  # letters cannot be drawn smaller than this
MAXIMIZE_WINDOW = 3  # Windows ID number for "make the window full size"
HIDE_WINDOW = 0  # Windows ID number for "hide the window"
START_FULL_SCREEN = True  # False = start with the title bar and taskbar
SECONDS_BETWEEN_AI_CHECKS = 0.1  # leaves the processor time to draw
NORMAL_FONT, BOLD_FONT = "trebuc.ttf", "trebucbd.ttf"  # Trebuchet, a Windows font
# the place for the real weather (Manila is 14.60, 120.98 and Davao is 7.07, 125.61)
WEATHER_CITY = "Cebu City"
WEATHER_LATITUDE, WEATHER_LONGITUDE = 10.32, 123.89
HINT_EVERY_SECONDS = 30  # while you are idle, the cloud comes back this often
HINT_STAYS_SECONDS = 6  # how long the cloud stays each time
SCREEN_WIDTH, SCREEN_HEIGHT = 1180, 664  # the shape of a full screen (16 by 9)
SCREEN_MIDDLE = SCREEN_WIDTH // 2
LOGO_FILE = "Eon.png"
LOGO_SIZE, LOGO_TOP = 120, 20
APP_NAME = "AI Movement Sensor"
CREDIT_TEXT = "Made by: Carltzzy"
PURPOSE_TEXT = "Made for school purposes only"
SMALL_ICON_SIZE, BIG_ICON_SIZE = 32, 256  # title bar and taskbar
SMALL_ICON_SETTING, BIG_ICON_SETTING = -34, -14  # Windows ID numbers for a window's icons
APP_ID = "Carltzzy.AIMovementSensor"  # the taskbar tells apps apart with this
ICON_VERSION = 0x00030000  # number that Windows asks for
SET_ICON_MESSAGE = 0x0080  # tells a window to change its icon
VIDEO_LEFT, VIDEO_TOP = 20, 70
VIDEO_WIDTH, VIDEO_HEIGHT = 640, 480
SIGN_LEFT, SIGN_WIDTH = 680, 200
ARROW_CURSOR = 32512  # Windows ID number of the normal arrow
SHIFT_KEY, ALT_KEY, F4_KEY = 0x10, 0x12, 0x73  # Windows ID numbers of these keys
RESTORE_WINDOW = 9  # Windows ID number for "normal size again"
# sound score (in percent) needed to say "Footsteps"; lower = more sensitive
STARTING_TRIGGER = 10
LOWEST_TRIGGER, HIGHEST_TRIGGER = 5, 50
TRIGGER_STEP = 5
SECONDS_BETWEEN_SOUND_CHECKS = 0.5
CURSOR_SETTING = -12  # Windows ID number of a window's cursor