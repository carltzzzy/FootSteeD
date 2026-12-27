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
