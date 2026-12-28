import math
import time
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from classes.settings import (WHITE, DARK, ACCENT, BOLD_FONT, SKY_TOP, SKY_BOTTOM, SUN_COLOR, SAND_COLOR, DUNES,
    SAND_GRAINS, NORMAL_FONT, SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_MIDDLE)

class Painter:
    """Draws boxes and words, then shows the picture at full window size."""

    def __init__(self, title, scale):
        self.title = title
        self.scale = scale  # how much bigger the window is than the design
        self.fonts = {}  # fonts that are already loaded
        self.waiting_texts = []  # words to write on the next picture
        self.background = self.create_background()
        self.cloud = None  # (words, x, y) while a hint cloud is showing

    def create_background(self):
        """Paint the desert once: sky, sun, then dunes from far to near."""
        colors = np.linspace(SKY_TOP, SKY_BOTTOM, SCREEN_HEIGHT).astype(np.uint8)
        desert = np.repeat(colors[:, np.newaxis, :], SCREEN_WIDTH, axis=1)
        glow = desert.copy()
        for radius in (150, 115, 85):  # soft light around the sun
            cv2.circle(glow, (930, 300), radius, SUN_COLOR, -1, cv2.LINE_AA)
            desert = cv2.addWeighted(glow, 0.12, desert, 0.88, 0)
        cv2.circle(desert, (930, 300), 62, SUN_COLOR, -1, cv2.LINE_AA)
        across = np.arange(0, SCREEN_WIDTH + 10, 10)
        for color, height, wave_size, wave_length, shift in DUNES:
            down = height + wave_size * np.sin(across / wave_length + shift)
            points = list(zip(across, down.astype(int)))
            points += [(SCREEN_WIDTH, SCREEN_HEIGHT), (0, SCREEN_HEIGHT)]
            cv2.fillPoly(desert, [np.array(points, np.int32)], color, cv2.LINE_AA)
        return desert

    def new_screen(self):
        self.waiting_texts = []
        self.waiting_pictures = []
        self.cloud = None
        screen = self.background.copy()
        wind = time.time() * 90  # how far the sand has blown
        for grain in range(SAND_GRAINS):
            x = int(grain * 173 + wind * (1 + grain % 3 / 2)) % SCREEN_WIDTH
            y = 250 + grain * 97 % 350 + int(6 * math.sin(time.time() * 2 + grain))
            cv2.circle(screen, (x, y), 1 + grain % 2, SAND_COLOR, -1)
        return screen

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
        y = self.scaled(y + 5 * math.sin(time.time() * 2))  # float up and down
        word_font = self.load_font(BOLD_FONT, self.scaled(17))
        half_width = int(word_font.getlength(words)) // 2 + self.scaled(12)
        x = min(self.scaled(x), screen.shape[1] - half_width - self.scaled(40))  # stay inside
        for puff_x in range(x - half_width, x + half_width + 1, self.scaled(30)):  # fluffy edges
            cv2.circle(screen, (puff_x, y - self.scaled(14)), self.scaled(30), WHITE, -1, cv2.LINE_AA)
            cv2.circle(screen, (puff_x, y + self.scaled(14)), self.scaled(26), WHITE, -1, cv2.LINE_AA)
        cv2.rectangle(screen, (x - half_width, y - self.scaled(20)),
                      (x + half_width, y + self.scaled(20)), WHITE, -1)
        for move_left, move_down, radius in ((0, 52, 9), (20, 68, 5)):  # little thought bubbles
            center = (x - half_width - self.scaled(move_left), y + self.scaled(move_down))
            cv2.circle(screen, center, self.scaled(radius), WHITE, -1, cv2.LINE_AA)
        picture = Image.fromarray(screen)
        pen = ImageDraw.Draw(picture)
        small_font = self.load_font(NORMAL_FONT, self.scaled(15))
        pen.text((x, y - self.scaled(14)), "Psst! Shortcut keys:", font=small_font, fill=ACCENT, anchor="mm")
        pen.text((x, y + self.scaled(12)), words, font=word_font, fill=DARK, anchor="mm")
        screen[:] = np.asarray(picture)

    def load_font(self, font, size):
        if (font, size) not in self.fonts:
            self.fonts[(font, size)] = ImageFont.truetype(font, size)
        return self.fonts[(font, size)]

    def show(self, screen):
        window_size = (self.scaled(screen.shape[1]), self.scaled(screen.shape[0]))
        big_screen = cv2.resize(screen, window_size)
        for photo, left, top, width, height in self.waiting_pictures:
            size = (self.scaled(width), self.scaled(height))
            x, y = self.scaled(left), self.scaled(top)
            big_screen[y:y + size[1], x:x + size[0]] = cv2.resize(photo, size, interpolation=cv2.INTER_AREA)
        picture = Image.fromarray(big_screen)  # Pillow can write with smooth fonts
        pen = ImageDraw.Draw(picture)
        for words, x, y, size, color, font, anchor in self.waiting_texts:
            pen.text((self.scaled(x), self.scaled(y)), words,
                     font=self.load_font(font, self.scaled(size)), fill=color, anchor=anchor)
        finished_screen = np.array(picture)
        if self.cloud is not None:
            self.paint_cloud(finished_screen)
        cv2.imshow(self.title, finished_screen)