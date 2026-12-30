import time
import cv2
from classes.menu.profile_panel import ProfilePanel
from classes.menu.scanner import Scanner
from classes.menu.stick_figure import MOVEMENTS, StickFigure
from classes.settings import (WHITE, GRAY, DARK, ACCENT, GREEN, CARD, CARD_LIGHT, BOLD_FONT, APP_NAME,
    SCREEN_HEIGHT, VIDEO_LEFT, VIDEO_TOP, VIDEO_WIDTH, VIDEO_HEIGHT, SIGN_LEFT, SIGN_WIDTH)

class CameraScreen:
    """Draws the camera picture, the movement sign and the profiles."""

    def __init__(self, painter, buttons):
        self.painter = painter
        self.buttons = buttons
        self.figure = StickFigure()
        self.scanner = Scanner()
        self.profile_panel = ProfilePanel(painter)
        self.message = ""
        self.message_time = 0.0
        self.frames_per_second = 0.0
        self.last_frame_time = time.time()

    def show_message(self, words):
        self.message = words
        self.message_time = time.time()

    def find_movement(self, people):
        """The sign follows the biggest person or pet."""
        movement = "NOBODY"
        biggest_area = 0
        for person in people:
            area = person.box.width * person.box.height
            if area > biggest_area:
                biggest_area = area
                movement = person.movement
        return movement

    def make_cards(self, people, movement, sound_score, trigger_percent):
        is_moving = movement != "STILL" and movement != "NOBODY"
        heard_footsteps = sound_score * 100 >= trigger_percent
        sound_word = "Quiet"
        if heard_footsteps:
            sound_word = "Footsteps"
        sound_title = f"SOUND {sound_score:.0%}"
        # each card is: (title, value, light it up?)
        return [("PEOPLE / PETS", str(len(people)), False),
                ("MOVEMENT", movement.title(), is_moving),
                (sound_title, sound_word, heard_footsteps)]

    def draw(self, frame, people, profiles, total_count, sound_score, trigger_percent, guard_on):
        movement = self.find_movement(people)
        screen = self.painter.new_screen()
        self.draw_top_bar(screen, guard_on)
        self.draw_video(screen, frame, people)
        cards = self.make_cards(people, movement, sound_score, trigger_percent)
        for index, (title, value, is_active) in enumerate(cards):
            card_left = 20 + index * 385
            self.draw_card(screen, card_left, title, value, is_active)
        self.draw_movement_sign(screen, movement)
        self.profile_panel.draw(screen, profiles, total_count)
        self.buttons.draw(screen)
        if not self.scanner.is_on:  # the scanner shows its own help
            self.buttons.draw_hint()
        self.painter.show(screen)

    def draw_top_bar(self, screen, guard_on):
        now = time.time()
        frame_seconds = max(now - self.last_frame_time, 0.001)
        speed = 1 / frame_seconds  # pictures per second
        # mix the old and new number, so it does not jump around
        self.frames_per_second = self.frames_per_second * 0.9 + speed * 0.1
        self.last_frame_time = now
        self.painter.draw_box(screen, VIDEO_LEFT - 8, 14, 290, 44, CARD)
        self.painter.draw_text(f"{self.frames_per_second:.0f} FPS", 310, 44, 16, GRAY)
        title = APP_NAME
        if guard_on:
            title = "Guard is watching"
        if now - self.message_time < 3:  # a message stays for 3 seconds
            self.painter.draw_text(self.message, VIDEO_LEFT, 42, 17, ACCENT, font=BOLD_FONT)
        else:
            self.painter.draw_text(title, VIDEO_LEFT, 44, 24, font=BOLD_FONT)
        self.painter.draw_weather(785, 30, "ms")

    def draw_video(self, screen, frame, people):
        """Fit the camera picture without stretching it, then mark each person."""
        shrink = min(VIDEO_WIDTH / frame.shape[1], VIDEO_HEIGHT / frame.shape[0])
        video_width = int(frame.shape[1] * shrink)
        video_height = int(frame.shape[0] * shrink)
        left = VIDEO_LEFT + (VIDEO_WIDTH - video_width) // 2
        top = VIDEO_TOP + (VIDEO_HEIGHT - video_height) // 2
        video = frame.copy()  # the AI is still reading the original
        for person in people:
            box = person.box
            cv2.rectangle(video, (box.origin_x, box.origin_y, box.width, box.height),
                          GREEN, round(2 / shrink), cv2.LINE_AA)
            if person.number is not None:
                label_left = left + int(max(box.origin_x, 0) * shrink) + 8
                label_bottom = top + int(max(box.origin_y, 0) * shrink) + 24
                self.painter.draw_text(f"#{person.number}", label_left, label_bottom, 20, GREEN, font=BOLD_FONT)
        if self.scanner.is_on:
            message, color = self.scanner.draw(video, people)
            self.painter.draw_text(message, left + 14, top + 30, 20, color, font=BOLD_FONT, edge=2)
            help_words = "Arrows = move    Shift = fast    Enter = stop"
            self.painter.draw_text(help_words, left + 14, top + video_height - 14, 16, edge=2)
        self.painter.draw_picture(video, left, top, video_width, video_height)

    def draw_card(self, screen, left, title, value, is_active):
        top = SCREEN_HEIGHT - 60
        text_color = WHITE
        dot_color = CARD_LIGHT
        if is_active:
            text_color = ACCENT
            dot_color = ACCENT
        self.painter.draw_box(screen, left, top, 370, 52, CARD)
        cv2.circle(screen, (left + 22, top + 26), 6, dot_color, -1, cv2.LINE_AA)
        self.painter.draw_text(title, left + 42, top + 32, 14, GRAY)
        self.painter.draw_text(value, left + 350, top + 34, 22, text_color, font=BOLD_FONT, anchor="rs")

    def draw_movement_sign(self, screen, movement):
        sign_middle = SIGN_LEFT + SIGN_WIDTH // 2
        self.painter.draw_box(screen, SIGN_LEFT, VIDEO_TOP, SIGN_WIDTH, VIDEO_HEIGHT, CARD)
        if movement != "NOBODY":
            self.figure.draw(screen, movement, sign_middle, 180)
        self.painter.draw_text(movement.title(), sign_middle, 290, 24, ACCENT, font=BOLD_FONT, anchor="ms")
        for index, name in enumerate(MOVEMENTS):  # list of all types
            row_top = 315 + index * 34
            color = GRAY
            if name == movement:
                self.painter.draw_box(screen, SIGN_LEFT + 16, row_top, SIGN_WIDTH - 32, 30, ACCENT)
                color = DARK
            self.painter.draw_text(name.title(), sign_middle, row_top + 21, 15, color, anchor="ms")