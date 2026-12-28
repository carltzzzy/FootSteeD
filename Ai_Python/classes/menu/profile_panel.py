import time
from classes.settings import GRAY, ACCENT, CARD, BOLD_FONT, VIDEO_TOP

class ProfilePanel:
    """The list of profiles on the right side, with a scroll bar."""

    LEFT, TOP, WIDTH = 900, VIDEO_TOP, 240
    ROW_HEIGHT, VISIBLE_ROWS = 121, 4
    BAR_LEFT, BAR_WIDTH = 1152, 8
    BAR_HEIGHT = ROW_HEIGHT * VISIBLE_ROWS - 6

    def __init__(self, painter):
        self.painter = painter
        self.first_row = 0  # the profile shown at the top
        self.row_count = 0

    def scroll(self, rows):
        last_first_row = max(0, self.row_count - self.VISIBLE_ROWS)
        self.first_row = min(max(self.first_row + rows, 0), last_first_row)

    def drag(self, mouse_x, mouse_y):
        if mouse_x >= self.BAR_LEFT - 8 and mouse_y >= self.TOP:
            row = (mouse_y - self.TOP) * self.row_count // self.BAR_HEIGHT
            self.scroll(row - self.VISIBLE_ROWS // 2 - self.first_row)

    def draw(self, screen, profiles, total_count):
        self.row_count = len(profiles)
        self.painter.draw_text("Profiles", self.LEFT, 40, 22, font=BOLD_FONT)
        self.painter.draw_text(f"Total: {total_count}", self.LEFT + self.WIDTH, 40, 16, GRAY, anchor="rs")
        visible_profiles = profiles[self.first_row:self.first_row + self.VISIBLE_ROWS]
        for row, person in enumerate(visible_profiles):
            self.draw_profile(screen, person, self.TOP + row * self.ROW_HEIGHT)
        if self.row_count > self.VISIBLE_ROWS:
            self.draw_scroll_bar(screen)

    def draw_profile(self, screen, person, top):
        left = self.LEFT
        self.painter.draw_box(screen, left, top, self.WIDTH, 115, CARD)
        self.painter.draw_picture(person.picture, left + 10, top + 10, 60, 70)
        seconds_seen = int(person.last_seen - person.first_seen)
        self.painter.draw_text(f"{person.kind} #{person.number}", left + 82, top + 30, 18, ACCENT, font=BOLD_FONT)
        status = "Left"
        if time.time() - person.last_seen < 1:  # still in front of the camera
            status = person.movement.title()
        self.painter.draw_text(status, left + 82, top + 54, 16)
        self.painter.draw_text(person.direction, left + 82, top + 76, 15, GRAY)
        self.painter.draw_text(f"{person.arrival_time}  ({seconds_seen}s)", left + 12, top + 103, 14, GRAY)

    def draw_scroll_bar(self, screen):
        thumb_height = self.BAR_HEIGHT * self.VISIBLE_ROWS // self.row_count
        thumb_top = self.TOP + self.BAR_HEIGHT * self.first_row // self.row_count
        self.painter.draw_box(screen, self.BAR_LEFT, self.TOP, self.BAR_WIDTH, self.BAR_HEIGHT, CARD)
        self.painter.draw_box(screen, self.BAR_LEFT, thumb_top, self.BAR_WIDTH, thumb_height, ACCENT)