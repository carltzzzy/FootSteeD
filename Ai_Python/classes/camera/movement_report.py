import csv
import os
import time
from classes.menu.stick_figure import MOVEMENTS

class MovementReport:
    """Adds up what the sensor saw since you opened the app."""

    FOLDER = "saved_profiles"

    def __init__(self):
        self.seconds = {}  # seconds spent in each movement
        for movement in MOVEMENTS:
            self.seconds[movement] = 0.0
        self.most_at_once = 0  # most people and pets seen together
        self.last_time = time.time()
        self.saved_message = ""  # shown after you press Save Report

    def add(self, people):
        now = time.time()
        passed_seconds = now - self.last_time
        passed_seconds = min(passed_seconds, 0.5)  # do not count time spent in menus
        self.last_time = now
        self.most_at_once = max(self.most_at_once, len(people))
        for person in people:
            if person.kind == "Person":
                self.seconds[person.movement] += passed_seconds

    def count_people(self, profiles):
        people_count = 0
        for profile in profiles:
            if profile.kind == "Person":
                people_count += 1
        return people_count

    def count_direction(self, profiles, direction):
        """How many went this way: "Went left" or "Went right"."""
        direction_count = 0
        for profile in profiles:
            if profile.direction == direction:
                direction_count += 1
        return direction_count

    def get_totals(self, profiles, alert_count):
        """The four numbers of the report, each with its name."""
        people_count = self.count_people(profiles)
        pet_count = len(profiles) - people_count
        return [("People seen", people_count),
                ("Pets seen", pet_count),
                ("Most at once", self.most_at_once),
                ("Guard alerts", alert_count)]

    def save(self, profiles, alert_count):
        """Write the report into a file that Excel can open."""
        file_name = time.strftime("report_%Y-%m-%d_%H-%M-%S") + ".csv"
        file_path = os.path.join(self.FOLDER, file_name)
        try:
            os.makedirs(self.FOLDER, exist_ok=True)
            with open(file_path, "w", newline="", encoding="utf-8") as report_file:
                writer = csv.writer(report_file)
                for name, number in self.get_totals(profiles, alert_count):
                    writer.writerow([name, number])
                for direction in ["Went left", "Went right"]:
                    writer.writerow([direction, self.count_direction(profiles, direction)])
                for movement, spent_seconds in self.seconds.items():
                    writer.writerow([movement.title() + " seconds", int(spent_seconds)])
        except OSError:
            self.saved_message = "Could not save the report"
            return
        self.saved_message = "Report saved in " + self.FOLDER