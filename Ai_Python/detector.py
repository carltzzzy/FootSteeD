import numpy as np
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.audio import AudioClassifier, AudioClassifierOptions
from mediapipe.tasks.python.components.containers import AudioData

class FootstepDetector:  # sound AI
    BOOST = 10  # makes far (quiet) sounds up to 10x louder

    def __init__(self):
        self.ai = AudioClassifier.create_from_options(AudioClassifierOptions(
            base_options=BaseOptions(model_asset_path="yamnet.tflite"),
            category_allowlist=["Walk, footsteps", "Run", "Shuffle"]))
    def score(self, audio, rate):
        gain = min(self.BOOST, 0.5 / max(np.abs(audio).max(), 0.001))
        sound = AudioData.create_from_array(audio * gain, rate)
        found = self.ai.classify(sound)[0].classifications[0].categories
        return max((c.score for c in found), default=0.0)