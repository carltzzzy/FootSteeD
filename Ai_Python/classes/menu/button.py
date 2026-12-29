import time
from classes.settings import (WHITE, DARK, ACCENT, CARD_LIGHT, BOLD_FONT, SCREEN_MIDDLE,
    VIDEO_LEFT, VIDEO_WIDTH, HINT_EVERY_SECONDS, HINT_STAYS_SECONDS)

class Button:
    """A rectangle with a name. You choose it with the arrows and press Enter."""

    def __init__(self, name, left, top, width=260, height=54):
        self.name, self.left, self.top = name, left, top
        self.width, self.height = width, height
        self.shortcut = shortcut

    def contains(self, mouse_x, mouse_y):
        inside_x = self.left <= mouse_x <= self.left + self.width
        inside_y = self.top <= mouse_y <= self.top + self.height
        return inside_x and inside_y
