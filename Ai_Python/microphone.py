import numpy as np
import sounddevice as sd

class Microphone:  # the ears: keeps the last second of sound
    RATE = 16000

    def __init__(self):
        self.audio = np.zeros(15600, dtype="float32")
        self.stream = sd.InputStream(samplerate=self.RATE, channels=1,
                                     dtype="float32", callback=self.save)
        self.stream.start()
    def save(self, data, *args):
        self.audio = np.concatenate([self.audio, data[:, 0]])[-15600:]