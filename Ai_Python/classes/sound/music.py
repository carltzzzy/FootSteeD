import numpy as np

SAMPLE_RATE = 44100  # sound samples in one second

class Music:
    """A desert tune made with math. It plays again and again."""

    BEAT_SECONDS = 0.5
    BEATS = 32  # 16 seconds, then it starts again
    # each note and how high it sounds
    NOTES = {"D": 293.7, "Eb": 311.1, "F#": 370.0, "G": 392.0,
             "A": 440.0, "Bb": 466.2, "C": 523.3, "D2": 587.3}
    # (beat to play on, note)
    MELODY = [(0, "D"), (1.5, "Eb"), (2, "F#"), (4, "A"), (6, "G"), (7, "F#"),
              (8, "Eb"), (10, "D"), (12, "F#"), (13, "G"), (14, "A"), (16, "D2"),
              (18, "C"), (19, "Bb"), (20, "A"), (22, "G"), (24, "A"), (25.5, "Bb"),
              (26, "A"), (27, "G"), (28, "F#"), (29, "Eb"), (30, "D")]

    def make_loop(self):
        length = int(SAMPLE_RATE * self.BEAT_SECONDS * self.BEATS)
        song = self.make_wind(length)
        for beat, note in self.MELODY:
            pitch = self.NOTES[note]
            self.add_sound(song, beat, self.make_pluck(pitch))
        for beat in range(0, self.BEATS, 2):  # two soft "footstep" drums
            self.add_sound(song, beat, self.make_step(0.22))
            self.add_sound(song, beat + 0.75, self.make_step(0.12))
        return song.astype("float32")

    def make_wind(self, length):
        """A low humming sound that slowly grows and shrinks."""
        seconds = length / SAMPLE_RATE
        times = np.arange(length) / SAMPLE_RATE
        hum = np.zeros(length)
        for pitch in (73.4, 110.0, 146.8):
            whole_waves = round(pitch * seconds)  # so the loop has no click
            smooth_pitch = whole_waves / seconds
            wave = np.sin(2 * np.pi * smooth_pitch * times)
            hum += 0.05 * wave
        swell = np.sin(2 * np.pi * 2 * times / seconds)
        return hum * (0.75 + 0.25 * swell)

    def make_pluck(self, pitch):
        """A guitar string: loud at first, then it fades away."""
        times = np.arange(int(SAMPLE_RATE * 1.4)) / SAMPLE_RATE
        main_wave = np.sin(2 * np.pi * pitch * times)
        high_wave = 0.3 * np.sin(4 * np.pi * pitch * times)
        fade_in = np.minimum(1, times / 0.01)
        fade_out = np.minimum(1, (1.4 - times) / 0.1)
        fade_away = np.exp(-3 * times)
        return 0.16 * (main_wave + high_wave) * fade_away * fade_in * fade_out

    def make_step(self, loudness):
        times = np.arange(int(SAMPLE_RATE * 0.25)) / SAMPLE_RATE
        thump = np.sin(2 * np.pi * 65 * times)
        fade_in = np.minimum(1, times / 0.005)
        fade_away = np.exp(-18 * times)
        return loudness * thump * fade_in * fade_away

    def add_sound(self, song, beat, sound):
        start = int(beat * self.BEAT_SECONDS * SAMPLE_RATE)
        places = start + np.arange(len(sound))
        places = places % len(song)  # sound past the end goes to the start
        song[places] += sound