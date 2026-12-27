import sounddevice as sd


class Microphone:
    """Records about one second of sound at a time."""

    RATE = 16000

    def listen(self):
        audio = sd.rec(15600, samplerate=self.RATE, channels=1, dtype="float32")
        sd.wait()
        return audio[:, 0]