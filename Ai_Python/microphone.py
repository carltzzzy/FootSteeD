import numpy as np
import sounddevice as sd

class Microphone:
    """The ears: keeps the last second of sound."""

    SAMPLE_RATE = 16000  # sound samples per second
    SAMPLES_KEPT = 15600  # about one second

    def __init__(self):
        self.audio = np.zeros(self.SAMPLES_KEPT, dtype="float32")
        self.stream = sd.InputStream(samplerate=self.SAMPLE_RATE, channels=1,
                                     dtype="float32", callback=self.handle_new_sound)
        self.stream.start()

    def handle_new_sound(self, new_sound, frame_count, time_info, status):
        joined_audio = np.concatenate([self.audio, new_sound[:, 0]])
        self.audio = joined_audio[-self.SAMPLES_KEPT:]

class Speaker:
    """The mouth: makes the whoosh, beep and click sounds (no sound files needed)."""

    SAMPLE_RATE = 44100

    def make_tone(self, pitch, seconds):
        times = np.arange(int(self.SAMPLE_RATE * seconds)) / self.SAMPLE_RATE
        fade = np.minimum(1, np.minimum(times, seconds - times) / 0.01)  # no popping noise
        return 0.3 * np.sin(2 * np.pi * pitch * times) * fade

    def play_tick(self):
        self.play(self.make_tone(600, 0.03))

    def play_click(self):
        self.play(self.make_tone(880, 0.08))

    def play_beeps(self):
        beep = self.make_tone(1200, 0.09)
        silence = np.zeros(int(self.SAMPLE_RATE * 0.07))
        self.play(np.concatenate([beep, silence, beep]))

    def play_whoosh(self):
        length = int(self.SAMPLE_RATE * 0.7)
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
        try:
            sd.play(sound.astype("float32"), self.SAMPLE_RATE)
        except sd.PortAudioError:
            print("No speaker found, so there is no sound.")