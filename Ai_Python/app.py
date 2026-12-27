from detector import FootstepDetector
from microphone import Microphone


class FootstepApp:
    """Connects the microphone to the AI and prints the result."""

    LIMIT = 0.15  # lower = more sensitive, higher = fewer false alarms

    def __init__(self):
        self.mic = Microphone()
        self.detector = FootstepDetector()
        self.count = 0

    def run(self):
        print("Listening... press Ctrl+C to stop.")
        try:
            while True:
                score = self.detector.score(self.mic.listen(), self.mic.RATE)
                if score >= self.LIMIT:
                    self.count += 1
                    print(f"FOOTSTEPS detected! ({score:.0%})")
                else:
                    print(f"quiet... ({score:.0%})")
        except KeyboardInterrupt:
            print(f"\nStopped. Footsteps were heard {self.count} times.")
            self.detector.ai.close()