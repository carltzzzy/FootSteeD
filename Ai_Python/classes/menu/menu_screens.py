import time
import cv2
from classes.settings import (GRAY, ACCENT, CARD, CARD_LIGHT, APP_NAME, SCREEN_WIDTH, SCREEN_HEIGHT,
    SCREEN_MIDDLE, CREDIT_TEXT, PURPOSE_TEXT)

class MenuScreens:
    """Draws the loading, title and options screens."""

    def __init__(self, painter, logo, buttons, frame):
        self.painter = painter
        self.logo = logo
        self.buttons = buttons
        self.frame = frame  # the window

    def animate_loading(self, message, start_percent, end_percent):
        """Fill the loading bar. Returns False if you closed the app."""
        for step in range(36):
            percent = start_percent + (end_percent - start_percent) * step // 35
            screen = self.painter.new_screen()
            self.logo.draw(screen)
            self.painter.draw_centered(APP_NAME, 200, 44)
            spin_angle = int(time.time() * 400) % 360
            cv2.ellipse(screen, (SCREEN_MIDDLE, 275), (32, 32), spin_angle, 0, 270, ACCENT, 5, cv2.LINE_AA)
            self.painter.draw_box(screen, 340, 362, 500, 10, CARD_LIGHT)
            self.painter.draw_box(screen, 340, 362, 5 * percent, 10, ACCENT)
            self.painter.draw_centered(f"{percent}%", 420, 24)
            self.painter.draw_centered(message, 455, 16, GRAY)
            self.painter.show(screen)
            cv2.waitKey(20)
            if not self.frame.is_open() or self.frame.is_alt_f4_pressed():
                return False
        return True

    def draw_title_screen(self):
        screen = self.painter.new_screen()
        self.logo.draw(screen)
        self.painter.draw_centered(APP_NAME, 190, 46)
        self.painter.draw_centered("See who is moving. Hear every step.", 228, 18, GRAY)
        self.painter.draw_weather(20, 32, "ls")
        self.painter.draw_centered("Use the arrow keys to choose, then press Enter", 545, 16, GRAY)
        self.painter.draw_text(PURPOSE_TEXT, 20, SCREEN_HEIGHT - 20, 16, GRAY)
        self.painter.draw_text(CREDIT_TEXT, SCREEN_WIDTH - 20, SCREEN_HEIGHT - 20, 16, GRAY, anchor="rs")
        self.buttons.draw(screen)
        self.buttons.draw_hint()
        self.painter.show(screen)

    def draw_options_screen(self, sensitivity_level, highest_level, music_on):
        screen = self.painter.new_screen()
        self.painter.draw_centered("Options", 130, 44)
        self.painter.draw_weather(20, 32, "ls")
        self.painter.draw_text("Weather data: Open-Meteo.com", 20, SCREEN_HEIGHT - 20, 14, edge=2)
        self.painter.draw_box(screen, 390, 165, 400, 135, CARD)
        self.painter.draw_centered(f"Sound sensitivity: {sensitivity_level} of {highest_level}", 210, 22)
        for level in range(highest_level):  # one small bar for each level
            color = ACCENT if level < sensitivity_level else CARD_LIGHT
            self.painter.draw_box(screen, 422 + level * 34, 232, 28, 14, color)
        music_word = "On" if music_on else "Off"
        self.painter.draw_centered(f"MORE hears softer steps.    Music: {music_word}", 280, 16, GRAY)
        self.buttons.draw(screen)
        self.buttons.draw_hint()
        self.painter.show(screen)