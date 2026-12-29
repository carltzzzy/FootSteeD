import threading
import time
from classes.camera.camera import Camera
from classes.camera.person_detector import PersonDetector
from classes.camera.profile_saver import ProfileSaver
from classes.menu.window import Window
from classes.settings import (SECONDS_BETWEEN_AI_CHECKS, SECONDS_BETWEEN_SOUND_CHECKS,
    STARTING_TRIGGER, LOWEST_TRIGGER, HIGHEST_TRIGGER, TRIGGER_STEP)
from classes.sound.detector import FootstepDetector
from classes.sound.microphone import Microphone
from classes.sound.speaker import Speaker

HIGHEST_LEVEL = (HIGHEST_TRIGGER - LOWEST_TRIGGER) // TRIGGER_STEP + 1

class FootstepApp:
    """Switches between the menu screens and the camera screen."""

    def __init__(self):
        self.speaker = Speaker()
        self.window = Window(self.speaker)
        self.profile_saver = ProfileSaver()
        self.person_detector = None  # made on the loading screen
        self.footstep_detector = None
        self.camera = None
        self.microphone = None
        self.scene = "title"
        self.trigger_percent = STARTING_TRIGGER
        self.sound_score = 0.0
        self.last_sound_check = 0.0
        self.is_running = True
        self.newest_frame = None  # shared with the AI
        self.people = []  # the newest answer from the AI

    def load_files(self):
        """Show the loading screen while the AI files are loaded."""
        self.speaker.play_whoosh()
        if not self.window.animate_loading("Starting...", 0, 15):
            return False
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
        self.is_running = self.load_files()  # False if you closed the window
        ai_thread = threading.Thread(target=self.run_ai)  # the AI works beside the screen
        ai_thread.start()
        try:
            while self.is_running:
                self.draw()
                self.update()
                if not self.window.is_open():  # you clicked the X button
                    self.is_running = False
        finally:
            self.is_running = False  # tells the AI to stop, even after an error
            ai_thread.join()
            self.speaker.close()

    def run_ai(self):
        """Look and listen again and again, without making the screen wait."""
        checked_frame = None
        while self.is_running:
            frame = self.newest_frame
            if frame is None or frame is checked_frame:  # nothing new to check
                time.sleep(0.01)
                continue
            checked_frame = frame
            started = time.time()
            self.people = self.person_detector.find_people(frame)
            if time.time() - self.last_sound_check > SECONDS_BETWEEN_SOUND_CHECKS:
                self.sound_score = self.footstep_detector.get_score(
                    self.microphone.audio, self.microphone.SAMPLE_RATE)
                self.last_sound_check = time.time()
            time.sleep(max(0, SECONDS_BETWEEN_AI_CHECKS - (time.time() - started)))  # rest

    def update(self):  # reacts to the button you pressed
        self.window.read_keys()
        button_name = self.window.take_clicked_button()
        if button_name == "START":
            self.handle_start_clicked()
        elif button_name == "OPTIONS":
            self.change_scene("options")
        elif button_name == "SAVE":
            self.window.show_message(self.profile_saver.save(list(self.person_detector.profiles)))
        elif button_name in ("BACK", "MENU"):
            self.change_scene("title")
        elif button_name == "MORE":
            self.trigger_percent = max(LOWEST_TRIGGER, self.trigger_percent - TRIGGER_STEP)
        elif button_name == "LESS":
            self.trigger_percent = min(HIGHEST_TRIGGER, self.trigger_percent + TRIGGER_STEP)
        elif button_name == "MUSIC":
            self.speaker.toggle_music()
        elif button_name == "QUIT":
            self.is_running = False

    def handle_start_clicked(self):
        if self.camera is None:  # turn on camera and mic only when needed
            self.camera = Camera()
            self.microphone = Microphone()
        self.change_scene("game")

    def change_scene(self, new_scene):
        self.scene = new_scene
        # no music on the camera screen, so the microphone can hear footsteps
        self.speaker.music_wanted = new_scene != "game"
        self.newest_frame = None  # the AI rests outside the camera screen
        self.people = []
        self.window.show_buttons(new_scene)

    def draw(self):
        if self.scene == "title":
            self.window.draw_title_screen()
        elif self.scene == "options":
            self.draw_options_screen()
        else:
            self.draw_game_screen()

    def draw_options_screen(self):
        sensitivity_level = (HIGHEST_TRIGGER - self.trigger_percent) // TRIGGER_STEP + 1
        music_on = not self.speaker.music_muted
        self.window.draw_options_screen(sensitivity_level, HIGHEST_LEVEL, music_on)

    def draw_game_screen(self):
        frame = self.camera.read_frame()
        if frame is None:  # no camera picture: go back to the menu
            self.change_scene("title")
            return
        self.newest_frame = frame
        people = self.people
        movement = "NOBODY"  # stays this way when no one is in front
        biggest_area = 0
        for person in people:  # the sign follows the biggest one
            area = person.box.width * person.box.height
            if area > biggest_area:
                biggest_area = area
                movement = person.movement
        is_moving = movement not in ("STILL", "NOBODY")
        heard_footsteps = self.sound_score * 100 >= self.trigger_percent
        cards = [("PEOPLE / PETS", str(len(people)), False),
                 ("MOVEMENT", movement.title(), is_moving),
                 (f"SOUND {self.sound_score:.0%}", "Footsteps" if heard_footsteps else "Quiet", heard_footsteps)]
        self.window.draw_camera_screen(frame, people, cards, movement,
                                       list(self.person_detector.profiles),
                                       self.person_detector.total_count)