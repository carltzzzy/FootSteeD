from classes.camera.camera import Camera
from classes.sound.microphone import Microphone

class ButtonActions:
    """Knows what each button does."""

    def __init__(self, app):
        self.app = app

    def press(self, button_name):
        if button_name == "START":
            self.start_camera()
        elif button_name == "OPTIONS":
            self.app.change_scene("options")
        elif button_name == "REPORT":
            self.app.change_scene("report")
        elif button_name == "BACK":
            self.app.change_scene("title")
        elif button_name == "MENU":
            self.app.change_scene("title")
        elif button_name == "GUARD":
            self.app.guard.is_on = not self.app.guard.is_on  # on becomes off
        elif button_name == "SAVE":
            self.save_profiles()
        elif button_name == "SAVE REPORT":
            self.save_report()
        elif button_name == "MORE":
            self.app.sensitivity.hear_more()
        elif button_name == "LESS":
            self.app.sensitivity.hear_less()
        elif button_name == "MUSIC":
            self.app.speaker.toggle_music()
        elif button_name == "QUIT":
            self.app.is_running = False

    def start_camera(self):
        if self.app.camera is None:  # turn on only the first time
            self.app.camera = Camera()
            self.app.microphone = Microphone()
        self.app.guard.start_watching()
        self.app.change_scene("game")

    def save_profiles(self):
        profiles = self.app.person_detector.get_profiles()
        message = self.app.profile_saver.save(profiles)
        self.app.window.show_message(message)

    def save_report(self):
        profiles = self.app.person_detector.get_profiles()
        self.app.report.save(profiles, self.app.guard.alert_count)