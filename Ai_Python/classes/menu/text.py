import math
import time
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from classes.settings import (WHITE, DARK, ACCENT, BOLD_FONT, TOP_COLOR, BOTTOM_COLOR, NORMAL_FONT, SCREEN_WIDTH, SCREEN_HEIGHT,
    SCREEN_MIDDLE)

class Painter:
    """Draws boxes and words, then shows the picture."""

    def __init__(self, title):
        self.title = title
        self.fonts = {}  # fonts that are already loaded
        self.waiting_texts = []  # words to write on the next picture
        self.background = self.create_background()
        self.cloud = None  # (words, x, y) while a hint cloud is showing

    def create_background(self):
        colors = np.linspace(TOP_COLOR, BOTTOM_COLOR, SCREEN_HEIGHT).astype(np.uint8)
        return np.repeat(colors[:, np.newaxis, :], SCREEN_WIDTH, axis=1)

    def new_screen(self):
        self.waiting_texts = []
        self.cloud = None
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

    def draw_cloud(self, words, x, y):
        """Remember the cloud. show() paints it on top of everything."""
        self.cloud = (words, x, y)

    def paint_cloud(self, screen):
        words, x, y = self.cloud
        y += int(5 * math.sin(time.time() * 2))  # float up and down
        half_width = int(self.load_font(BOLD_FONT, 17).getlength(words)) // 2 + 12
        x = min(x, SCREEN_WIDTH - half_width - 40)  # stay inside the screen
        for puff_x in range(x - half_width, x + half_width + 1, 30):  # fluffy edges
            cv2.circle(screen, (puff_x, y - 14), 30, WHITE, -1, cv2.LINE_AA)
            cv2.circle(screen, (puff_x, y + 14), 26, WHITE, -1, cv2.LINE_AA)
        cv2.rectangle(screen, (x - half_width, y - 20), (x + half_width, y + 20), WHITE, -1)
        cv2.circle(screen, (x - half_width, y + 52), 9, WHITE, -1, cv2.LINE_AA)
        cv2.circle(screen, (x - half_width - 20, y + 68), 5, WHITE, -1, cv2.LINE_AA)
        picture = Image.fromarray(screen)
        pen = ImageDraw.Draw(picture)
        pen.text((x, y - 14), "Psst! Shortcut keys:", font=self.load_font(NORMAL_FONT, 15), fill=ACCENT, anchor="mm")
        pen.text((x, y + 12), words, font=self.load_font(BOLD_FONT, 17), fill=DARK, anchor="mm")
        screen[:] = np.asarray(picture)

    def load_font(self, font, size):
        if (font, size) not in self.fonts:
            self.fonts[(font, size)] = ImageFont.truetype(font, size)
        return self.fonts[(font, size)]

    def show(self, screen):
        picture = Image.fromarray(screen)  # Pillow can write with smooth fonts
        pen = ImageDraw.Draw(picture)
        for words, x, y, size, color, font, anchor in self.waiting_texts:
            pen.text((x, y), words, font=self.load_font(font, size), fill=color, anchor=anchor)
        finished_screen = np.array(picture)
        if self.cloud is not None:
            self.paint_cloud(finished_screen)
        cv2.imshow(self.title, finished_screen)