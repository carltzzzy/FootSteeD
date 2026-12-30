import threading
import time
from classes.button_actions import ButtonActions
from classes.camera.guard import Guard
from classes.camera.movement_report import MovementReport
from classes.camera.person_detector import PersonDetector
from classes.camera.profile_saver import ProfileSaver
from classes.menu.window import Window
from classes.settings import SECONDS_BETWEEN_AI_CHECKS, SECONDS_BETWEEN_SOUND_CHECKS
from classes.sound.detector import FootstepDetector, Sensitivity, HIGHEST_LEVEL
from classes.sound.speaker import Speaker

class FootstepApp:
    """The boss of the app. It tells the other classes what to do."""

    def __init__(self):
        self.speaker = Speaker()
        self.window = Window(self.speaker)
        self.profile_saver = ProfileSaver()
        self.guard = Guard()
        self.report = MovementReport()
        self.sensitivity = Sensitivity()
        self.actions = ButtonActions(self)  # what each button does
        self.person_detector = None  # made on the loading screen
        self.footstep_detector = None  # made on the loading screen
        self.camera = None  # turned on when you press START
        self.microphone = None  # turned on when you press START
        self.scene = "title"  # the screen you are on now
        self.sound_score = 0.0  # how much the sound is like footsteps
        self.last_sound_check = 0.0
        self.is_running = True
        self.newest_frame = None  # the latest camera picture
        self.people = []  # who the camera sees now

    def load_files(self):
        """Show the loading screen while the AI files are loaded."""
        self.speaker.play_whoosh()
        if not self.window.animate_loading("Starting...", 0, 15):
            return False  # you closed the window
        self.speaker.play_beeps()
        if not self.window.animate_loading("Loading efficientdet_lite0.tflite", 15, 55):
            return False
        self.person_detector = PersonDetector()
        self.speaker.play_beeps()
        if not self.window.animate_loading("Loading yamnet.tflite", 55, 90):
            return False
        self.footstep_detector = FootstepDetector()
        self.speaker.play_whoosh()
        return self.window.animate_loading("Ready!", 90, 100)

    def run(self):
        self.is_running = self.load_files()
        # a "thread" lets the AI work while the screen keeps moving
        ai_thread = threading.Thread(target=self.run_ai)
        ai_thread.start()
        try:
            while self.is_running:
                self.draw()
                self.check_buttons()
                if not self.window.is_open():  # you clicked the X button
                    self.is_running = False
        finally:  # this part runs even if there is an error
            self.is_running = False  # tells the AI to stop
            ai_thread.join()  # wait for the AI to finish
            self.speaker.close()

    def run_ai(self):
        """Look and listen again and again."""
        checked_frame = None
        while self.is_running:
            frame = self.newest_frame
            if frame is None or frame is checked_frame:  # nothing new to check
                time.sleep(0.01)
                continue
            checked_frame = frame
            started = time.time()
            self.look_for_people(frame)
            self.listen_for_footsteps()
            used_seconds = time.time() - started
            rest_seconds = SECONDS_BETWEEN_AI_CHECKS - used_seconds
            if rest_seconds > 0:
                time.sleep(rest_seconds)

    def look_for_people(self, frame):
        self.people = self.person_detector.find_people(frame)
        self.report.add(self.people)
        if self.guard.check(frame, self.people):
            self.speaker.play_alarm()
            self.window.show_message("Someone is here!")

    def listen_for_footsteps(self):
        waited_seconds = time.time() - self.last_sound_check
        if waited_seconds > SECONDS_BETWEEN_SOUND_CHECKS:
            audio = self.microphone.audio
            sample_rate = self.microphone.SAMPLE_RATE
            self.sound_score = self.footstep_detector.get_score(audio, sample_rate)
            self.last_sound_check = time.time()

    def check_buttons(self):
        """Read the keyboard, then do what the pressed button says."""
        self.window.read_keys()
        button_name = self.window.take_clicked_button()
        if button_name is not None:
            self.actions.press(button_name)

    def change_scene(self, new_scene):
        self.scene = new_scene
        # no music on the camera screen, so the microphone can hear footsteps
        self.speaker.music_wanted = new_scene != "game"
        self.newest_frame = None  # the AI rests outside the camera screen
        self.people = []
        self.report.saved_message = ""
        self.window.show_buttons(new_scene)

    def draw(self):
        if self.scene == "title":
            self.window.draw_title_screen()
        elif self.scene == "options":
            self.draw_options_screen()
        elif self.scene == "report":
            self.draw_report_screen()
        else:
            self.draw_game_screen()

    def draw_options_screen(self):
        sensitivity_level = self.sensitivity.get_level()
        music_on = not self.speaker.music_muted
        self.window.draw_options_screen(sensitivity_level, HIGHEST_LEVEL,
                                        music_on, self.guard.is_on)

    def draw_report_screen(self):
        profiles = self.person_detector.get_profiles()
        self.window.draw_report_screen(self.report, profiles, self.guard.alert_count)

    def draw_game_screen(self):
        frame = self.camera.read_frame()
        if frame is None:  # no camera picture: go back to the menu
            self.change_scene("title")
            return
        self.newest_frame = frame  # give the picture to the AI
        profiles = self.person_detector.get_profiles()
        total_count = len(profiles)
        self.window.draw_camera_screen(frame, self.people, profiles, total_count,
                                       self.sound_score, self.sensitivity.trigger_percent,
                                       self.guard.is_on)