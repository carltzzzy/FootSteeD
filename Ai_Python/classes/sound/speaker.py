import numpy as np
import sounddevice as sd

SAMPLE_RATE = 44100

class Music:
    """An original desert tune, made with math. It repeats without a gap."""

    BEAT_SECONDS = 0.5
    BEATS = 32  # 16 seconds, then it starts again
    # pitches of the notes (a desert-like scale starting on D)
    NOTES = {"D": 293.7, "Eb": 311.1, "F#": 370.0, "G": 392.0, "A": 440.0, "Bb": 466.2, "C": 523.3, "D2": 587.3}
    # (beat to play on, note)
    MELODY = [(0, "D"), (1.5, "Eb"), (2, "F#"), (4, "A"), (6, "G"), (7, "F#"), (8, "Eb"), (10, "D"),
              (12, "F#"), (13, "G"), (14, "A"), (16, "D2"), (18, "C"), (19, "Bb"), (20, "A"),
              (22, "G"), (24, "A"), (25.5, "Bb"), (26, "A"), (27, "G"), (28, "F#"), (29, "Eb"), (30, "D")]

    def make_loop(self):
        length = int(SAMPLE_RATE * self.BEAT_SECONDS * self.BEATS)
        song = self.make_wind_drone(length)
        for beat, note in self.MELODY:
            self.add_sound(song, beat, self.make_pluck(self.NOTES[note]))
        for beat in range(0, self.BEATS, 2):  # two soft drum "footsteps"
            self.add_sound(song, beat, self.make_step(0.22))
            self.add_sound(song, beat + 0.75, self.make_step(0.12))
        return song.astype("float32")

    def make_wind_drone(self, length):
        """A low humming sound that slowly grows and shrinks."""
        seconds = length / SAMPLE_RATE
        times = np.arange(length) / SAMPLE_RATE
        drone = np.zeros(length)
        for pitch in (73.4, 110.0, 146.8):
            smooth_pitch = round(pitch * seconds) / seconds  # fits the loop exactly
            drone += 0.05 * np.sin(2 * np.pi * smooth_pitch * times)
        return drone * (0.75 + 0.25 * np.sin(2 * np.pi * 2 * times / seconds))

    def make_pluck(self, pitch):
        """A string being plucked: loud at first, then fading away."""
        times = np.arange(int(SAMPLE_RATE * 1.4)) / SAMPLE_RATE
        tone = np.sin(2 * np.pi * pitch * times) + 0.3 * np.sin(4 * np.pi * pitch * times)
        start = np.minimum(1, times / 0.01)
        end = np.minimum(1, (1.4 - times) / 0.1)
        return 0.16 * tone * np.exp(-3 * times) * start * end

    def make_step(self, loudness):
        times = np.arange(int(SAMPLE_RATE * 0.25)) / SAMPLE_RATE
        return loudness * np.sin(2 * np.pi * 65 * times) * np.exp(-18 * times) * np.minimum(1, times / 0.005)

    def add_sound(self, song, beat, sound):
        start = int(beat * self.BEAT_SECONDS * SAMPLE_RATE)
        places = (start + np.arange(len(sound))) % len(song)  # the end wraps to the start
        song[places] += sound

class SoundEffect:
    """One short sound that is playing, like a click or a beep."""

    def __init__(self, sound):
        self.sound = sound
        self.played = 0  # how far it has played

    def add_to(self, mixed):
        piece = self.sound[self.played:self.played + len(mixed)]
        mixed[:len(piece)] += piece
        self.played += len(mixed)

    def is_finished(self):
        return self.played >= len(self.sound)

class Speaker:
    """The mouth: plays the music and the effects together."""

    MUSIC_VOLUME = 0.6  # change this from 0 (silent) to 1 (loud)

    def __init__(self):
        self.music = Music().make_loop()
        self.music_position = 0
        self.volume_now = 0.0  # the music fades in and out
        self.music_wanted = True  # off on the camera screen
        self.music_muted = False  # you press N
        self.effects = []  # the SoundEffects playing now
        self.stream = None
        try:
            self.stream = sd.OutputStream(samplerate=SAMPLE_RATE, channels=1,
                                          dtype="float32", callback=self.fill_sound)
            self.stream.start()
        except sd.PortAudioError:
            print("No speaker found, so there is no sound.")

    def fill_sound(self, output, frame_count, time_info, status):
        """The sound library runs this whenever it needs the next bit of sound."""
        target = self.MUSIC_VOLUME
        if self.music_muted or not self.music_wanted:
            target = 0.0
        step = frame_count / SAMPLE_RATE  # a full fade takes about one second
        new_volume = self.volume_now + max(-step, min(step, target - self.volume_now))
        places = (self.music_position + np.arange(frame_count)) % len(self.music)
        mixed = self.music[places] * np.linspace(self.volume_now, new_volume, frame_count)
        self.volume_now = new_volume
        self.music_position = (self.music_position + frame_count) % len(self.music)
        for effect in list(self.effects):  # a copy, so we can remove while looping
            effect.add_to(mixed)
            if effect.is_finished():
                self.effects.remove(effect)
        output[:, 0] = np.clip(mixed, -1, 1)

    def toggle_music(self):
        self.music_muted = not self.music_muted

    def make_tone(self, pitch, seconds):
        times = np.arange(int(SAMPLE_RATE * seconds)) / SAMPLE_RATE
        fade = np.minimum(1, np.minimum(times, seconds - times) / 0.01)  # no popping noise
        return 0.3 * np.sin(2 * np.pi * pitch * times) * fade

    def play_tick(self):
        self.play(self.make_tone(600, 0.03))

    def play_click(self):
        self.play(self.make_tone(880, 0.08))

    def play_beeps(self):
        beep = self.make_tone(1200, 0.09)
        silence = np.zeros(int(SAMPLE_RATE * 0.07))
        self.play(np.concatenate([beep, silence, beep]))

    def play_whoosh(self):
        length = int(SAMPLE_RATE * 0.7)
        noise = np.random.uniform(-1, 1, length)
        loudness = np.sin(np.linspace(0, np.pi, length))  # rises, then falls
        whoosh = np.zeros(length)
        smooth_value = 0.0
        for index in range(length):  # less smoothing in the middle sounds like wind
            sharpness = 0.01 + 0.25 * loudness[index]
            smooth_value += sharpness * (noise[index] - smooth_value)
            whoosh[index] = smooth_value * loudness[index]
        self.play(whoosh)

    def play(self, sound):
        if self.stream is not None:
            self.effects.append(SoundEffect(sound))

    def close(self):
        if self.stream is not None:
            self.stream.close()