class Button:
    """A clickable rectangle with a name and a shortcut key."""

    def __init__(self, name, left, top, shortcut, width=260, height=54):
        self.name, self.left, self.top = name, left, top
        self.width, self.height = width, height
        self.shortcut = shortcut

    def contains(self, mouse_x, mouse_y):
        inside_x = self.left <= mouse_x <= self.left + self.width
        inside_y = self.top <= mouse_y <= self.top + self.height
        return inside_x and inside_y
