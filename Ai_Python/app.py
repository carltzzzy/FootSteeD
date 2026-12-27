import time
from camera import Camera
from detector import FootstepDetector
from microphone import Microphone
from person_detector import PersonDetector
from window import Window

class FootstepApp:
    """Switches between the menu screens and the camera screen."""

    def __init__(self):
        self.window = Window()
        self.person_detector = PersonDetector()
        self.footstep_detector = FootstepDetector()
        self.camera = None
        self.microphone = None
        self.scene = "title"
        self.trigger_percent = 10  # sound score needed to say "Footsteps"
        self.sound_score = 0.0
        self.last_sound_check = 0.0
        self.is_running = True

    def run(self):
        while self.is_running:
            self.draw()
            self.update()
            if not self.window.is_open():  # you clicked the X button
                self.is_running = False

    def update(self):  # reacts to buttons and keys
        button_name = self.window.take_clicked_button()
        key = self.window.read_key()
        if button_name == "START" or (key == "enter" and self.scene == "title"):
            self.handle_start_clicked()
        elif button_name == "OPTIONS":
            self.change_scene("options")
        elif button_name == "BACK" or key == "m":
            self.change_scene("title")
        elif button_name == "MORE":
            self.trigger_percent = max(5, self.trigger_percent - 5)
        elif button_name == "LESS":
            self.trigger_percent = min(50, self.trigger_percent + 5)
        elif button_name == "QUIT" or key == "q":
            self.is_running = False

    def handle_start_clicked(self):
        if self.camera is None:  # turn on camera and mic only when needed
            self.camera = Camera()
            self.microphone = Microphone()
        self.change_scene("game")

    def change_scene(self, new_scene):
        self.scene = new_scene
        self.window.show_buttons(new_scene)

    def draw(self):
        if self.scene == "title":
            self.window.draw_title_screen()
        elif self.scene == "options":
            self.window.draw_options_screen(self.trigger_percent)
        else:
            self.draw_game_screen()

    def draw_game_screen(self):
        frame = self.camera.read_frame()
        if frame is None:  # no camera picture: go back to the menu
            self.change_scene("title")
            return
        if time.time() - self.last_sound_check > 0.5:
            self.sound_score = self.footstep_detector.get_score(self.microphone.audio, self.microphone.SAMPLE_RATE)
            self.last_sound_check = time.time()
        people = self.person_detector.find_people(frame)
        movement = "STILL"
        biggest_area = 0
        for person in people:  # the sign follows the biggest one
            area = person.box.width * person.box.height
            if area > biggest_area:
                biggest_area = area
                movement = person.movement
        is_moving = movement != "STILL"
        heard_footsteps = self.sound_score * 100 >= self.trigger_percent
        cards = [("PEOPLE / PETS", str(len(people)), False),
                 ("MOVEMENT", movement.title(), is_moving),
                 (f"SOUND {self.sound_score:.0%}", "Footsteps" if heard_footsteps else "Quiet", heard_footsteps)]
        self.window.draw_camera_screen(frame, people, cards, movement)
        self.window.draw_profiles(self.person_detector.profiles, self.person_detector.total_count)