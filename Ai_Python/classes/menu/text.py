import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from classes.menu.desert import Desert
from classes.menu.hint_cloud import HintCloud
from classes.menu.weather import Sky
from classes.settings import (WHITE, DARK, BOLD_FONT, NORMAL_FONT, SCREEN_WIDTH,
    SCREEN_HEIGHT, SCREEN_MIDDLE, BIGGEST_SCALE, SMALLEST_SCALE, CARD, MOST_STRETCH)

class Painter:
    """Draws boxes and words, then shows the picture at full window size."""

    def __init__(self, title, scale):
        self.title = title
        self.scale = scale  # how much bigger we draw than the design
        self.window_width = int(SCREEN_WIDTH * scale)  # the window's size now
        self.window_height = int(SCREEN_HEIGHT * scale)
        self.fonts = {}  # fonts that are already loaded
        self.waiting_texts = []  # words to write on the next picture
        self.sky = Sky()
        self.hint_cloud = HintCloud(self)
        self.desert = Desert()
        self.cloud = None  # (words, x, y) while a hint cloud is showing

    def new_screen(self):
        """Start a clean picture with the sky and the desert."""
        self.waiting_texts = []
        self.waiting_pictures = []
        self.cloud = None
        screen = self.sky.paint()
        is_night = self.sky.report.get_period() == "NIGHT"
        self.desert.paint(screen, is_night)
        self.sky.paint_rain(screen)
        return screen

    def draw_weather(self, x, y, anchor):
        """The time on the first line, the weather under it."""
        report = self.sky.report
        self.draw_text(report.get_time_label(), x, y, 16, font=BOLD_FONT, anchor=anchor, edge=2)
        self.draw_text(report.get_weather_label(), x, y + 21, 14, anchor=anchor, edge=2)

    def draw_picture(self, picture, left, top, width, height):
        """Remember a photo, so show() can place it without losing sharpness."""
        self.waiting_pictures.append((picture, left, top, width, height))

    def scaled(self, number):
        return int(number * self.scale)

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

    def draw_text(self, words, x, y, size, color=WHITE, font=NORMAL_FONT, anchor="ls", edge=0):
        """Remember the words. show() writes them all at once.
        anchor: "ls" = x is the left, "ms" = the middle, "rs" = the right.
        edge = thickness of a dark line around the letters."""
        self.waiting_texts.append((words, x, y, size, color, font, anchor, edge))

    def draw_centered(self, words, bottom, size, color=WHITE):
        self.draw_text(words, SCREEN_MIDDLE, bottom, size, color, anchor="ms")

    def draw_cloud(self, words, x, y):
        """Remember the cloud. show() paints it on top of everything."""
        self.cloud = (words, x, y)

    def load_font(self, font, size):
        if (font, size) not in self.fonts:
            self.fonts[(font, size)] = ImageFont.truetype(font, size)
        return self.fonts[(font, size)]

    def read_window_size(self):
        """You can resize the window, so ask how big it is now."""
        width, height = cv2.getWindowImageRect(self.title)[2:]
        if width > 0 and height > 0:  # not minimized
            self.window_width, self.window_height = width, height

    def find_fit(self):
        """The biggest size that fits the window without stretching."""
        return min(self.window_width / SCREEN_WIDTH, self.window_height / SCREEN_HEIGHT)

    def fill_window(self, picture):
        """Put the picture in the middle of a screen exactly as big as the window."""
        shape_change = (self.window_width / self.window_height) / (SCREEN_WIDTH / SCREEN_HEIGHT)
        if abs(shape_change - 1) <= MOST_STRETCH:  # almost the same shape: fill it all
            return cv2.resize(picture, (self.window_width, self.window_height))
        fit = self.find_fit()
        width, height = int(SCREEN_WIDTH * fit), int(SCREEN_HEIGHT * fit)
        if (width, height) != (picture.shape[1], picture.shape[0]):  # very big or small window
            picture = cv2.resize(picture, (width, height))
        left, top = (self.window_width - width) // 2, (self.window_height - height) // 2
        return cv2.copyMakeBorder(picture, top, self.window_height - height - top,
                                  left, self.window_width - width - left,
                                  cv2.BORDER_CONSTANT, value=CARD)

    def show(self, screen):
        """Make the picture as big as the window, then add photos and words."""
        self.read_window_size()
        fit = self.find_fit()
        self.scale = min(max(fit, SMALLEST_SCALE), BIGGEST_SCALE)
        new_size = (self.scaled(screen.shape[1]), self.scaled(screen.shape[0]))
        big_screen = cv2.resize(screen, new_size)
        self.paste_photos(big_screen)
        finished_screen = self.write_words(big_screen)
        if self.cloud is not None:
            words, x, y = self.cloud
            self.hint_cloud.paint(finished_screen, words, x, y)
        cv2.imshow(self.title, self.fill_window(finished_screen))

    def paste_photos(self, big_screen):
        for photo, left, top, width, height in self.waiting_pictures:
            x = self.scaled(left)
            y = self.scaled(top)
            new_width = self.scaled(width)
            new_height = self.scaled(height)
            small_photo = cv2.resize(photo, (new_width, new_height), interpolation=cv2.INTER_AREA)
            big_screen[y:y + new_height, x:x + new_width] = small_photo

    def write_words(self, big_screen):
        picture = Image.fromarray(big_screen)  # Pillow can write with smooth fonts
        pen = ImageDraw.Draw(picture)
        for words, x, y, size, color, font, anchor, edge in self.waiting_texts:
            place = (self.scaled(x), self.scaled(y))
            letters = self.load_font(font, self.scaled(size))
            pen.text(place, words, font=letters, fill=color, anchor=anchor,
                     stroke_width=self.scaled(edge), stroke_fill=DARK)
        return np.array(picture)