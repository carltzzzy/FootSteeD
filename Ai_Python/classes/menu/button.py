import time
from classes.settings import (WHITE, DARK, ACCENT, CARD_LIGHT, BOLD_FONT, SCREEN_MIDDLE,
    VIDEO_LEFT, VIDEO_WIDTH, HINT_EVERY_SECONDS, HINT_STAYS_SECONDS)

class Button:
    """A rectangle with a name. You choose it with the arrows and press Enter."""

    def __init__(self, name, left, top, width=260, height=54):
        self.name = name
        self.left = left
        self.top = top
        self.width = width
        self.height = height

class ButtonMenu:
    """The buttons of each screen, and which one is highlighted."""

    SIDE_BY_SIDE_SCREENS = ["report", "game"]  # their buttons are in a row

    def __init__(self, painter):
        self.painter = painter
        left = SCREEN_MIDDLE - 130
        self.panels = {
            "title": [Button("START", left, 252), Button("OPTIONS", left, 320),
                      Button("REPORT", left, 388), Button("QUIT", left, 456)],
            "options": [Button("LESS", left, 330), Button("MORE", left, 398),
                        Button("MUSIC", left, 466), Button("GUARD", left, 534),
                        Button("BACK", left, 602)],
            "report": [Button("SAVE REPORT", SCREEN_MIDDLE - 270, 590),
                       Button("BACK", SCREEN_MIDDLE + 10, 590)],
            "game": [Button("SCAN", 370, 16, width=95, height=40),
                     Button("SAVE", 475, 16, width=95, height=40),
                     Button("MENU", 580, 16, width=95, height=40)]}
        self.show("title")

    def show(self, scene):
        self.scene = scene
        self.selected_index = 0
        self.last_input_time = time.time()

    def is_side_by_side(self):
        return self.scene in self.SIDE_BY_SIDE_SCREENS

    def move(self, step):
        button_count = len(self.panels[self.scene])
        # after the last button comes the first one again
        self.selected_index = (self.selected_index + step) % button_count

    def get_selected_name(self):
        return self.panels[self.scene][self.selected_index].name

    def draw(self, screen):
        for index, button in enumerate(self.panels[self.scene]):
            box_color = CARD_LIGHT
            text_color = WHITE
            if index == self.selected_index:  # highlighted
                box_color = ACCENT
                text_color = DARK
            self.painter.draw_box(screen, button.left, button.top, button.width, button.height, box_color)
            middle_x = button.left + button.width // 2
            middle_y = button.top + button.height // 2
            self.painter.draw_text(button.name.title(), middle_x, middle_y, 20, text_color,
                                   font=BOLD_FONT, anchor="mm")
            if index == self.selected_index and self.is_side_by_side():
                self.draw_side_arrows(button, middle_y, text_color)

    def draw_side_arrows(self, button, middle_y, color):
        """Show < and > so you know which keys switch the buttons."""
        left_x = button.left + 12
        right_x = button.left + button.width - 12
        self.painter.draw_text("<", left_x, middle_y, 20, color, font=BOLD_FONT, anchor="mm")
        self.painter.draw_text(">", right_x, middle_y, 20, color, font=BOLD_FONT, anchor="mm")

    def draw_hint(self):
        """While you are idle, a cloud appears now and then to show the controls."""
        idle_seconds = time.time() - self.last_input_time
        if idle_seconds < HINT_EVERY_SECONDS:
            return  # you pressed a key not long ago
        if idle_seconds % HINT_EVERY_SECONDS > HINT_STAYS_SECONDS:
            return  # the cloud rests until the next turn
        if self.scene == "game":
            words = "< and > = Choose    Up/Down = Profiles    Enter = Press"
            self.painter.draw_cloud(words, VIDEO_LEFT + VIDEO_WIDTH // 2, 470)
        elif self.scene == "report":
            words = "< and > = Choose    Enter = Press    F11 = Full screen"
            self.painter.draw_cloud(words, 900, 80)
        else:
            words = "Up/Down = Choose    Enter = Press    F11 = Full screen"
            self.painter.draw_cloud(words, 900, 80)