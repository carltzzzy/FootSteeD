import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from classes.settings import (WHITE, TOP_COLOR, BOTTOM_COLOR, NORMAL_FONT, SCREEN_WIDTH, SCREEN_HEIGHT,
    SCREEN_MIDDLE)

class Painter:
    """Draws boxes and words, then shows the picture."""

    def __init__(self, title):
        self.title = title
        self.fonts = {}  # fonts that are already loaded
        self.waiting_texts = []  # words to write on the next picture
        self.background = self.create_background()

    def create_background(self):
        colors = np.linspace(TOP_COLOR, BOTTOM_COLOR, SCREEN_HEIGHT).astype(np.uint8)
        return np.repeat(colors[:, np.newaxis, :], SCREEN_WIDTH, axis=1)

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
        cv2.imshow(self.title, np.asarray(picture))
