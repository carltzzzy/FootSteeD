import numpy as np
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.audio import AudioClassifier, AudioClassifierOptions
from mediapipe.tasks.python.components.containers import AudioData

class FootstepDetector:
    """Sound AI: scores how much the sound is like footsteps."""

    def __init__(self):
        options = AudioClassifierOptions(
            base_options=BaseOptions(model_asset_path="tflite/yamnet.tflite"),
            category_allowlist=["Walk, footsteps", "Run", "Shuffle"])
        self.sound_model = AudioClassifier.create_from_options(options)

    def get_score(self, audio, sample_rate):
        loudest = max(np.abs(audio).max(), 0.001)
        boost = min(10, 0.5 / loudest)  # makes far sounds up to 10x louder
        sound = AudioData.create_from_array(audio * boost, sample_rate)
        result = self.sound_model.classify(sound)
        best_score = 0.0
        for category in result[0].classifications[0].categories:
            best_score = max(best_score, category.score)
        return best_score
