import math
import time
import cv2
import numpy as np
from classes.settings import DUNES, SAND_COLOR, SAND_GRAINS, SCREEN_WIDTH, SCREEN_HEIGHT

class Desert:
    """The sand dunes and the blowing sand."""

    def __init__(self):
        picture_size = (SCREEN_HEIGHT, SCREEN_WIDTH)
        self.dunes = np.zeros((SCREEN_HEIGHT, SCREEN_WIDTH, 3), np.uint8)
        self.dune_shape = np.zeros(picture_size, np.uint8)  # where the dunes are
        for color, height, wave_size, wave_length, shift in DUNES:  # far to near
            self.paint_dune(color, height, wave_size, wave_length, shift)
        self.night_dunes = cv2.convertScaleAbs(self.dunes, alpha=0.55)  # darker

    def paint_dune(self, color, height, wave_size, wave_length, shift):
        across = np.arange(0, SCREEN_WIDTH + 10, 10)
        wave = np.sin(across / wave_length + shift)
        down = height + wave_size * wave
        points = list(zip(across, down.astype(int)))
        points.append((SCREEN_WIDTH, SCREEN_HEIGHT))  # bottom right corner
        points.append((0, SCREEN_HEIGHT))  # bottom left corner
        corners = np.array(points, np.int32)
        cv2.fillPoly(self.dunes, [corners], color)
        cv2.fillPoly(self.dune_shape, [corners], 255)

    def paint(self, screen, is_night):
        dunes = self.dunes
        if is_night:
            dunes = self.night_dunes
        cv2.copyTo(dunes, self.dune_shape, screen)  # the dunes cover the sun
        self.paint_sand(screen)

    def paint_sand(self, screen):
        wind = time.time() * 90  # how far the sand has blown
        for grain in range(SAND_GRAINS):
            speed = 1 + grain % 3 / 2  # three different speeds
            x = int(grain * 173 + wind * speed) % SCREEN_WIDTH
            bounce = int(6 * math.sin(time.time() * 2 + grain))
            y = 250 + grain * 97 % 350 + bounce
            size = 1 + grain % 2
            cv2.circle(screen, (x, y), size, SAND_COLOR, -1)