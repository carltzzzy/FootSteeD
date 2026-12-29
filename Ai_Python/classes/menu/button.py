import time
from classes.settings import (WHITE, DARK, ACCENT, CARD_LIGHT, BOLD_FONT, SCREEN_MIDDLE,
    VIDEO_LEFT, VIDEO_WIDTH, HINT_EVERY_SECONDS, HINT_STAYS_SECONDS)

class Button:
    """A rectangle with a name. You choose it with the arrows and press Enter."""

    def __init__(self, name, left, top, width=260, height=54):
        self.name, self.left, self.top = name, left, top
        self.width, self.height = width, height

class ButtonMenu:
    """The buttons of each screen, and which one is highlighted."""

    def __init__(self, painter):
        self.painter = painter
        left = SCREEN_MIDDLE - 130
        self.panels = {
            "title": [Button("START", left, 252), Button("OPTIONS", left, 320),
                      Button("QUIT", left, 388)],
            "options": [Button("LESS", left, 330), Button("MORE", left, 398),
                        Button("MUSIC", left, 466), Button("BACK", left, 534)],
            "game": [Button("SCAN", 370, 16, width=95, height=40),
                     Button("SAVE", 475, 16, width=95, height=40),
                     Button("MENU", 580, 16, width=95, height=40)]}
        self.show("title")

    def show(self, scene):
        self.scene = scene
        self.selected_index = 0
        self.last_input_time = time.time()

    def move(self, step):
        self.selected_index = (self.selected_index + step) % len(self.panels[self.scene])

    def get_selected_name(self):
        return self.panels[self.scene][self.selected_index].name

    def draw(self, screen):
        for index, button in enumerate(self.panels[self.scene]):
            box_color, text_color = CARD_LIGHT, WHITE
            if index == self.selected_index:  # highlighted
                box_color, text_color = ACCENT, DARK
            self.painter.draw_box(screen, button.left, button.top, button.width, button.height, box_color)
            middle_x = button.left + button.width // 2
            middle_y = button.top + button.height // 2
            self.painter.draw_text(button.name.title(), middle_x, middle_y, 20, text_color,
                                   font=BOLD_FONT, anchor="mm")

    def draw_hint(self):
        """While you are idle, a cloud appears now and then to show the controls."""
        idle_seconds = time.time() - self.last_input_time
        if idle_seconds < HINT_EVERY_SECONDS or idle_seconds % HINT_EVERY_SECONDS > HINT_STAYS_SECONDS:
            return
        if self.scene != "game":
            words = "Arrows = Choose    Enter = Press    F11 = Full screen"
            self.painter.draw_cloud(words, 900, 80)
        else:
            words = "Left/Right = Choose    Up/Down = Profiles    Enter = Press"
            self.painter.draw_cloud(words, VIDEO_LEFT + VIDEO_WIDTH // 2, 470)