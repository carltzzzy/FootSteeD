"""The real weather from the internet, and how the sky looks because of it."""
import http.client
import json
import math
import threading
import time
import urllib.request
import cv2
import numpy as np
from classes.settings import (SKY_TOP, SKY_BOTTOM, SUN_COLOR, WHITE, SCREEN_WIDTH, SCREEN_HEIGHT,
    WEATHER_CITY, WEATHER_LATITUDE, WEATHER_LONGITUDE)

WEATHER_ADDRESS = ("https://api.open-meteo.com/v1/forecast?current=temperature_2m,weather_code,is_day"
    f"&latitude={WEATHER_LATITUDE}&longitude={WEATHER_LONGITUDE}")
MINUTES_BETWEEN_CHECKS = 10

class WeatherReport:
    """Asks Open-Meteo (a free weather website) about the weather now."""

    def __init__(self):
        self.kind = "CLEAR"  # CLEAR, CLOUDY, RAIN or STORM
        self.temperature = None  # None until the internet answers
        self.is_day = 6 <= time.localtime().tm_hour < 18  # guess from your clock
        threading.Thread(target=self.keep_checking, daemon=True).start()

    def keep_checking(self):
        while True:
            wait_minutes = MINUTES_BETWEEN_CHECKS
            try:
                with urllib.request.urlopen(WEATHER_ADDRESS, timeout=10) as answer:
                    self.read_answer(json.load(answer))
            except (OSError, ValueError, KeyError, http.client.HTTPException):
                wait_minutes = 1  # no internet: try again soon
            time.sleep(wait_minutes * 60)

    def read_answer(self, data):
        current = data["current"]
        self.kind = self.name_weather(current["weather_code"])
        self.is_day = current["is_day"] == 1
        self.temperature = round(current["temperature_2m"])

    def name_weather(self, code):
        """Turn the world weather code number into a simple word."""
        if code >= 95:
            return "STORM"
        if 51 <= code <= 67 or 80 <= code <= 82:
            return "RAIN"
        if code >= 2:
            return "CLOUDY"
        return "CLEAR"

    def get_label(self):
        if self.temperature is None:
            return "Weather offline"
        words = {"CLEAR": "Sunny" if self.is_day else "Clear", "CLOUDY": "Cloudy",
                 "RAIN": "Rainy", "STORM": "Storm"}
        return f"{WEATHER_CITY}  {self.temperature}°C  {words[self.kind]}"

class Sky:
    """Paints the sky: sun or moon, stars, clouds, rain and lightning."""

    ACROSS, MIDDLE_HEIGHT, RADIUS = 930, 290, 62  # where the sun and moon are

    def __init__(self):
        self.report = WeatherReport()
        # top and bottom colors (blue, green, red) of each sky
        self.skies = {"DAY": self.make_gradient(SKY_TOP, SKY_BOTTOM),
                      "GRAY": self.make_gradient((80, 75, 75), (150, 165, 180)),
                      "NIGHT": self.make_gradient((45, 20, 12), (110, 60, 45))}

    def make_gradient(self, top_color, bottom_color):
        colors = np.linspace(top_color, bottom_color, SCREEN_HEIGHT).astype(np.uint8)
        return np.repeat(colors[:, np.newaxis, :], SCREEN_WIDTH, axis=1)

    def paint(self):
        """Make a new picture of everything behind the dunes."""
        now = time.time()
        kind = self.report.kind
        rainy = kind in ("RAIN", "STORM")
        if not self.report.is_day:
            screen = self.skies["NIGHT"].copy()
            self.draw_stars(screen, now)
            self.draw_moon(screen, now)
        elif rainy:
            screen = self.skies["GRAY"].copy()
        else:
            screen = self.skies["DAY"].copy()
            self.draw_sun(screen, now)
        if kind != "CLEAR":
            self.draw_clouds(screen, now, (105, 100, 100) if rainy else (215, 225, 235))
        return screen

    def draw_sun(self, screen, now):
        height = int(self.MIDDLE_HEIGHT + 60 * math.sin(now * 0.3))  # up and down
        for ray in range(12):
            angle = now * 0.25 + ray * math.pi / 6  # all rays turn slowly
            ray_end = 92 + 10 * math.sin(now * 2 + ray)  # longer and shorter
            cv2.line(screen, self.find_point(height, angle, 74),
                     self.find_point(height, angle, ray_end), SUN_COLOR, 4, cv2.LINE_AA)
        cv2.circle(screen, (self.ACROSS, height), self.RADIUS, SUN_COLOR, -1, cv2.LINE_AA)

    def find_point(self, height, angle, distance):
        return (int(self.ACROSS + distance * math.cos(angle)),
                int(height + distance * math.sin(angle)))

    def draw_moon(self, screen, now):
        height = int(self.MIDDLE_HEIGHT - 40 + 15 * math.sin(now * 0.3))
        cv2.circle(screen, (self.ACROSS, height), 48, (215, 240, 250), -1, cv2.LINE_AA)
        shadow_color = screen[height - 20, self.ACROSS + 80].tolist()  # same as the sky
        cv2.circle(screen, (self.ACROSS + 24, height - 14), 42, shadow_color, -1, cv2.LINE_AA)

    def draw_stars(self, screen, now):
        for star in range(60):
            x, y = star * 197 % SCREEN_WIDTH, star * 89 % 330
            size = 2 if math.sin(now * 2 + star) > 0.6 else 1  # twinkle
            cv2.circle(screen, (x, y), size, WHITE, -1, cv2.LINE_AA)

    def draw_clouds(self, screen, now, color):
        for cloud in range(5):
            x = int(cloud * 290 + now * (12 + cloud * 3)) % (SCREEN_WIDTH + 300) - 150
            y = 110 + cloud * 67 % 150
            for move_across, move_down, radius in ((-45, 8, 30), (0, -8, 45), (48, 10, 32)):
                cv2.circle(screen, (x + move_across, y + move_down), radius, color, -1, cv2.LINE_AA)

    def paint_rain(self, screen):
        """Drawn after the dunes, so the rain falls in front of them."""
        if self.report.kind not in ("RAIN", "STORM"):
            return
        now = time.time()
        for drop in range(130):
            x = int(drop * 137 - now * 90) % SCREEN_WIDTH
            y = int(drop * 71 + now * (550 + drop % 5 * 40)) % SCREEN_HEIGHT
            cv2.line(screen, (x, y), (x - 3, y + 16), (235, 215, 190), 1, cv2.LINE_AA)
        if self.report.kind == "STORM" and now % 9 < 0.12:  # a soft flash of lightning
            cv2.convertScaleAbs(screen, dst=screen, beta=35)