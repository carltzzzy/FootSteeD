import csv
import os
import time
import cv2

class ProfileSaver:
    """Keeps the profiles on your computer: photos and a list (CSV file)."""

    FOLDER = "saved_profiles"

    def save(self, profiles):
        """Save the profiles, then return a message to show on the screen."""
        if not profiles:
            return "No profiles to save yet"
        try:
            folder = os.path.join(self.FOLDER, time.strftime("%Y-%m-%d_%H-%M-%S"))
            os.makedirs(folder, exist_ok=True)
            list_path = os.path.join(folder, "profiles.csv")
            with open(list_path, "w", newline="", encoding="utf-8") as list_file:
                writer = csv.writer(list_file)
                writer.writerow(["Name", "Arrived", "Seconds seen", "Movement", "Direction", "Photo"])
                for person in profiles:
                    self.save_one(writer, folder, person)
        except OSError:
            return "Could not save the profiles"
        return f"Saved {len(profiles)} in {self.FOLDER}"

    def save_one(self, writer, folder, person):
        photo_name = f"{person.kind}_{person.number}.jpg"
        cv2.imwrite(os.path.join(folder, photo_name), person.picture)
        seconds_seen = int(person.last_seen - person.first_seen)
        writer.writerow([f"{person.kind} #{person.number}", person.arrival_time, seconds_seen,
                         person.movement.title(), person.direction, photo_name])