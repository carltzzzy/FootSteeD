class SoundEffect:
    """One short sound that is playing, like a click or a beep."""

    def __init__(self, sound):
        self.sound = sound
        self.played = 0  # how far it has played

    def add_to(self, mixed):
        """Put the next piece of this sound on top of the music."""
        end = self.played + len(mixed)
        piece = self.sound[self.played:end]
        mixed[:len(piece)] += piece
        self.played = end

    def is_finished(self):
        return self.played >= len(self.sound)