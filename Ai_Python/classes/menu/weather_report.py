"""The real time in the Philippines, and the real weather from the internet."""
import http.client
import json
import threading
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from classes.settings import WEATHER_CITY, WEATHER_LATITUDE, WEATHER_LONGITUDE

WEATHER_ADDRESS = ("https://api.open-meteo.com/v1/forecast?current=temperature_2m,weather_code,is_day"
    f"&latitude={WEATHER_LATITUDE}&longitude={WEATHER_LONGITUDE}")
PHILIPPINE_TIME = timezone(timedelta(hours=8))  # 8 hours ahead of world time
MINUTES_BETWEEN_CHECKS = 10
MINUTES_UNTIL_OLD = 30  # after this, an old answer is not trusted

class WeatherReport:
    """Asks Open-Meteo (a free weather website) about the weather now."""

    def __init__(self):
        self.kind = "CLEAR"  # CLEAR, PARTLY, CLOUDY, RAIN or STORM
        self.temperature = None
        self.is_day = True
        self.answered_at = 0.0  # when the internet last answered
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
        self.answered_at = time.time()

    def name_weather(self, code):
        """Turn the world weather code number into a simple word."""
        if code >= 95:
            return "STORM"
        if 51 <= code <= 67 or 80 <= code <= 82:
            return "RAIN"
        if code >= 3:
            return "CLOUDY"
        if code == 2:
            return "PARTLY"
        return "CLEAR"

    def is_fresh(self):
        return time.time() - self.answered_at < MINUTES_UNTIL_OLD * 60

    def get_kind(self):
        if self.is_fresh():
            return self.kind
        return "CLEAR"  # no news from the internet

    def get_period(self):
        """MORNING, AFTERNOON or NIGHT."""
        hour = datetime.now(PHILIPPINE_TIME).hour
        is_day = 6 <= hour < 18  # guess from the clock
        if self.is_fresh():
            is_day = self.is_day  # the internet knows better
        if not is_day:
            return "NIGHT"
        if hour < 12:
            return "MORNING"
        return "AFTERNOON"

    def get_time_label(self):
        clock = datetime.now(PHILIPPINE_TIME).strftime("%I:%M %p").lstrip("0")
        return f"{clock}  {self.get_period().title()}"

    def get_weather_label(self):
        if not self.is_fresh():
            return "Weather offline"
        words = {"CLEAR": "Clear", "PARTLY": "Partly cloudy",
                 "CLOUDY": "Cloudy", "RAIN": "Rainy", "STORM": "Storm"}
        word = words[self.kind]
        if self.kind == "CLEAR" and self.is_day:
            word = "Sunny"
        return f"{WEATHER_CITY}  {self.temperature}°C  {word}"