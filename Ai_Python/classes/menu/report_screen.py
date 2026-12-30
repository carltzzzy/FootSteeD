from classes.settings import GRAY, ACCENT, CARD, CARD_LIGHT, SCREEN_WIDTH

class ReportScreen:
    """Draws the numbers and bars of the movement report."""

    def __init__(self, painter, buttons):
        self.painter = painter
        self.buttons = buttons

    def draw(self, report, profiles, alert_count):
        screen = self.painter.new_screen()
        self.painter.draw_centered("Movement Report", 90, 40)
        totals = report.get_totals(profiles, alert_count)
        for index, (name, number) in enumerate(totals):
            left = 250 + index * 175
            self.painter.draw_box(screen, left, 120, 155, 90, CARD)
            self.painter.draw_text(str(number), left + 77, 165, 32, ACCENT, anchor="ms")
            self.painter.draw_text(name, left + 77, 196, 15, GRAY, anchor="ms")
        left_count = report.count_direction(profiles, "Went left")
        right_count = report.count_direction(profiles, "Went right")
        direction_words = f"Went left: {left_count}        Went right: {right_count}"
        self.painter.draw_centered(direction_words, 229, 16)
        self.painter.draw_centered(report.saved_message, 585, 14)
        self.draw_bars(screen, report.seconds)
        self.buttons.draw(screen)
        self.buttons.draw_hint()
        self.painter.show(screen)

    def draw_bars(self, screen, seconds):
        """One bar for each movement: longer means more time."""
        self.painter.draw_box(screen, 250, 235, SCREEN_WIDTH - 500, 335, CARD)
        longest = max(max(seconds.values()), 1)
        for row, (movement, spent) in enumerate(seconds.items()):
            top = 262 + row * 50
            self.painter.draw_text(movement.title(), 280, top + 15, 18)
            self.painter.draw_box(screen, 420, top, 380, 18, CARD_LIGHT)
            if spent > 0:
                bar_width = int(380 * spent / longest)
                self.painter.draw_box(screen, 420, top, bar_width, 18, ACCENT)
            self.painter.draw_text(f"{int(spent)}s", 900, top + 15, 18, GRAY, anchor="rs")