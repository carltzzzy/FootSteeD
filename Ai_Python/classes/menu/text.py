import math
import time
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from classes.menu.hint_cloud import HintCloud
from classes.menu.weather import Sky
from classes.settings import (WHITE, DARK, BOLD_FONT, SAND_COLOR, DUNES,
    SAND_GRAINS, NORMAL_FONT, SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_MIDDLE,
    BIGGEST_SCALE, SMALLEST_SCALE, CARD, MOST_STRETCH)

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
        self.dunes, self.dune_shape = self.create_dunes()
        self.night_dunes = cv2.convertScaleAbs(self.dunes, alpha=0.55)  # darker
        self.cloud = None  # (words, x, y) while a hint cloud is showing

    def create_dunes(self):
        """Paint the dunes once, from far to near, and remember their shape."""
        dunes = np.zeros((SCREEN_HEIGHT, SCREEN_WIDTH, 3), np.uint8)
        dune_shape = np.zeros((SCREEN_HEIGHT, SCREEN_WIDTH), np.uint8)
        across = np.arange(0, SCREEN_WIDTH + 10, 10)
        for color, height, wave_size, wave_length, shift in DUNES:
            down = height + wave_size * np.sin(across / wave_length + shift)
            points = list(zip(across, down.astype(int)))
            points += [(SCREEN_WIDTH, SCREEN_HEIGHT), (0, SCREEN_HEIGHT)]
            corners = np.array(points, np.int32)
            cv2.fillPoly(dunes, [corners], color)
            cv2.fillPoly(dune_shape, [corners], 255)
        return dunes, dune_shape

    def new_screen(self):
        self.waiting_texts = []
        self.waiting_pictures = []
        self.cloud = None
        screen = self.sky.paint()
        is_night = self.sky.report.get_period() == "NIGHT"
        dunes = self.night_dunes if is_night else self.dunes
        cv2.copyTo(dunes, self.dune_shape, screen)  # the dunes cover the sun
        wind = time.time() * 90  # how far the sand has blown
        for grain in range(SAND_GRAINS):
            x = int(grain * 173 + wind * (1 + grain % 3 / 2)) % SCREEN_WIDTH
            y = 250 + grain * 97 % 350 + int(6 * math.sin(time.time() * 2 + grain))
            cv2.circle(screen, (x, y), 1 + grain % 2, SAND_COLOR, -1)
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
        self.read_window_size()
        self.scale = min(max(self.find_fit(), SMALLEST_SCALE), BIGGEST_SCALE)
        window_size = (self.scaled(screen.shape[1]), self.scaled(screen.shape[0]))
        big_screen = cv2.resize(screen, window_size)
        for photo, left, top, width, height in self.waiting_pictures:
            size = (self.scaled(width), self.scaled(height))
            x, y = self.scaled(left), self.scaled(top)
            big_screen[y:y + size[1], x:x + size[0]] = cv2.resize(photo, size, interpolation=cv2.INTER_AREA)
        picture = Image.fromarray(big_screen)  # Pillow can write with smooth fonts
        pen = ImageDraw.Draw(picture)
        for words, x, y, size, color, font, anchor, edge in self.waiting_texts:
            pen.text((self.scaled(x), self.scaled(y)), words,
                     font=self.load_font(font, self.scaled(size)), fill=color, anchor=anchor,
                     stroke_width=self.scaled(edge), stroke_fill=DARK)
        finished_screen = np.array(picture)
        if self.cloud is not None:
            self.hint_cloud.paint(finished_screen, *self.cloud)
        cv2.imshow(self.title, self.fill_window(finished_screen))