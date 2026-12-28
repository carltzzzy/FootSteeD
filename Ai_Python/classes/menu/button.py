class Button:
    """A rectangle with a name. You choose it with the arrows and press Enter."""

    def __init__(self, name, left, top, width=260, height=54):
        self.name, self.left, self.top = name, left, top
        self.width, self.height = width, height