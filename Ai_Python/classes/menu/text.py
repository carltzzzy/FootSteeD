import math
import time
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from classes.settings import (WHITE, TOP_COLOR, BOTTOM_COLOR, NORMAL_FONT, SCREEN_WIDTH, SCREEN_HEIGHT,
    SCREEN_MIDDLE)

class Painter:
    """Draws boxes and words, then shows the picture at full window size."""

    def __init__(self, title, scale):
        self.title = title
        self.fonts = {}  # fonts that are already loaded
        self.waiting_texts = []  # words to write on the next picture
        self.background = self.create_background()

    def create_background(self):
        colors = np.linspace(TOP_COLOR, BOTTOM_COLOR, SCREEN_HEIGHT).astype(np.uint8)
        return np.repeat(colors[:, np.newaxis, :], SCREEN_WIDTH, axis=1)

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

    def draw_text(self, words, x, y, size, color=WHITE, font=NORMAL_FONT, anchor="ls", edge=0):
        """Remember the words. show() writes them all at once.
        anchor: "ls" = x is the left, "ms" = the middle, "rs" = the right.
        edge = thickness of a dark line around the letters."""
        self.waiting_texts.append((words, x, y, size, color, font, anchor, edge))

    def draw_centered(self, words, bottom, size, color=WHITE):
        self.draw_text(words, SCREEN_MIDDLE, bottom, size, color, anchor="ms")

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
        fit = self.find_fit()
        width, height = int(SCREEN_WIDTH * fit), int(SCREEN_HEIGHT * fit)
        if (width, height) != (picture.shape[1], picture.shape[0]):  # very big or small window
            picture = cv2.resize(picture, (width, height))
        left, top = (self.window_width - width) // 2, (self.window_height - height) // 2
        return cv2.copyMakeBorder(picture, top, self.window_height - height - top,
                                  left, self.window_width - width - left,
                                  cv2.BORDER_CONSTANT, value=CARD)

    def show(self, screen):
        picture = Image.fromarray(screen)  # Pillow can write with smooth fonts
        pen = ImageDraw.Draw(picture)
        for words, x, y, size, color, font, anchor in self.waiting_texts:
            pen.text((x, y), words, font=self.load_font(font, size), fill=color, anchor=anchor)
        cv2.imshow(self.title, np.asarray(picture))
