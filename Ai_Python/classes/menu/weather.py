"""How the sky looks: the time of day and the weather."""
import math
import time
import cv2
import numpy as np
from classes.menu.weather_report import WeatherReport
from classes.settings import SKY_TOP, SKY_BOTTOM, SUN_COLOR, WHITE, SCREEN_WIDTH, SCREEN_HEIGHT

class Sky:
    """Paints the sky: sun or moon, stars, clouds, rain and lightning."""

    MORNING_PLACE, AFTERNOON_PLACE, NIGHT_PLACE = 250, 930, 930  # left to right
    MIDDLE_HEIGHT, RADIUS = 290, 62

    def __init__(self):
        self.report = WeatherReport()
        self.across = self.AFTERNOON_PLACE  # where the sun or moon is now
        # top and bottom colors (blue, green, red) of each sky
        self.skies = {"MORNING": self.make_gradient((215, 165, 110), (170, 215, 255)),
                      "AFTERNOON": self.make_gradient(SKY_TOP, SKY_BOTTOM),
                      "GRAY": self.make_gradient((80, 75, 75), (150, 165, 180)),
                      "NIGHT": self.make_gradient((45, 20, 12), (110, 60, 45))}

    def make_gradient(self, top_color, bottom_color):
        colors = np.linspace(top_color, bottom_color, SCREEN_HEIGHT).astype(np.uint8)
        return np.repeat(colors[:, np.newaxis, :], SCREEN_WIDTH, axis=1)

    def paint(self):
        """Make a new picture of everything behind the dunes."""
        now = time.time()
        kind, period = self.report.get_kind(), self.report.get_period()
        gray = kind in ("CLOUDY", "RAIN", "STORM")
        self.across = self.find_sun_place(period)
        if period == "NIGHT":
            screen = self.skies["NIGHT"].copy()
            self.draw_stars(screen, now)
            self.draw_moon(screen, now)
        elif gray:  # the clouds hide the sun
            screen = self.skies["GRAY"].copy()
        else:
            screen = self.skies[period].copy()
            self.draw_sun(screen, now)
        cloud_color = (215, 225, 235)  # white clouds
        if gray:
            cloud_color = (105, 100, 100)  # rain clouds
        if kind != "CLEAR":
            self.draw_clouds(screen, now, cloud_color)
        return screen

    def find_sun_place(self, period):
        if period == "MORNING":
            return self.MORNING_PLACE
        if period == "AFTERNOON":
            return self.AFTERNOON_PLACE
        return self.NIGHT_PLACE

    def draw_sun(self, screen, now):
        height = int(self.MIDDLE_HEIGHT + 60 * math.sin(now * 0.3))  # up and down
        for ray in range(12):
            angle = now * 0.25 + ray * math.pi / 6  # all rays turn slowly
            ray_end = 92 + 10 * math.sin(now * 2 + ray)  # longer and shorter
            cv2.line(screen, self.find_point(height, angle, 74),
                     self.find_point(height, angle, ray_end), SUN_COLOR, 4, cv2.LINE_AA)
        cv2.circle(screen, (self.across, height), self.RADIUS, SUN_COLOR, -1, cv2.LINE_AA)

    def find_point(self, height, angle, distance):
        return (int(self.across + distance * math.cos(angle)),
                int(height + distance * math.sin(angle)))

    def draw_moon(self, screen, now):
        height = int(self.MIDDLE_HEIGHT - 40 + 15 * math.sin(now * 0.3))
        cv2.circle(screen, (self.across, height), 48, (215, 240, 250), -1, cv2.LINE_AA)
        shadow_color = screen[height - 20, self.across + 80].tolist()  # same as the sky
        cv2.circle(screen, (self.across + 24, height - 14), 42, shadow_color, -1, cv2.LINE_AA)

    def draw_stars(self, screen, now):
        for star in range(60):
            x = star * 197 % SCREEN_WIDTH
            y = star * 89 % 330
            size = 1
            if math.sin(now * 2 + star) > 0.6:  # twinkle
                size = 2
            cv2.circle(screen, (x, y), size, WHITE, -1, cv2.LINE_AA)

    def draw_clouds(self, screen, now, color):
        for cloud in range(5):
            x = int(cloud * 290 + now * (12 + cloud * 3)) % (SCREEN_WIDTH + 300) - 150
            y = 110 + cloud * 67 % 150
            for move_across, move_down, radius in ((-45, 8, 30), (0, -8, 45), (48, 10, 32)):
                cv2.circle(screen, (x + move_across, y + move_down), radius, color, -1, cv2.LINE_AA)

    def paint_rain(self, screen):
        """Drawn after the dunes, so the rain falls in front of them."""
        kind = self.report.get_kind()
        if kind not in ("RAIN", "STORM"):
            return
        now = time.time()
        for drop in range(130):
            x = int(drop * 137 - now * 90) % SCREEN_WIDTH
            y = int(drop * 71 + now * (550 + drop % 5 * 40)) % SCREEN_HEIGHT
            cv2.line(screen, (x, y), (x - 3, y + 16), (235, 215, 190), 1, cv2.LINE_AA)
        if kind == "STORM" and now % 9 < 0.12:  # a soft flash of lightning
            cv2.convertScaleAbs(screen, dst=screen, beta=35)