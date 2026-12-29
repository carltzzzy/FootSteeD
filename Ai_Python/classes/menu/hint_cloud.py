import math
import time
import cv2
import numpy as np
from PIL import Image, ImageDraw
from classes.settings import WHITE, DARK, ACCENT, BOLD_FONT, NORMAL_FONT

class HintCloud:
    """A floating cloud that shows how to control the app."""

    def __init__(self, painter):
        self.painter = painter  # for fonts and sizes

    def paint(self, screen, words, x, y):
        y = self.painter.scaled(y + 5 * math.sin(time.time() * 2))  # float up and down
        word_font = self.painter.load_font(BOLD_FONT, self.painter.scaled(17))
        half_width = int(word_font.getlength(words)) // 2 + self.painter.scaled(12)
        x = min(self.painter.scaled(x), screen.shape[1] - half_width - self.painter.scaled(40))  # stay inside
        for puff_x in range(x - half_width, x + half_width + 1, self.painter.scaled(30)):  # fluffy edges
            cv2.circle(screen, (puff_x, y - self.painter.scaled(14)), self.painter.scaled(30), WHITE, -1, cv2.LINE_AA)
            cv2.circle(screen, (puff_x, y + self.painter.scaled(14)), self.painter.scaled(26), WHITE, -1, cv2.LINE_AA)
        cv2.rectangle(screen, (x - half_width, y - self.painter.scaled(20)),
                      (x + half_width, y + self.painter.scaled(20)), WHITE, -1)
        for move_left, move_down, radius in ((0, 52, 9), (20, 68, 5)):  # little thought bubbles
            center = (x - half_width - self.painter.scaled(move_left), y + self.painter.scaled(move_down))
            cv2.circle(screen, center, self.painter.scaled(radius), WHITE, -1, cv2.LINE_AA)
        picture = Image.fromarray(screen)
        pen = ImageDraw.Draw(picture)
        small_font = self.painter.load_font(NORMAL_FONT, self.painter.scaled(15))
        pen.text((x, y - self.painter.scaled(14)), "Psst! How to control:", font=small_font, fill=ACCENT, anchor="mm")
        pen.text((x, y + self.painter.scaled(12)), words, font=word_font, fill=DARK, anchor="mm")
        screen[:] = np.asarray(picture)