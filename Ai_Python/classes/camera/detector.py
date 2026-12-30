import numpy as np
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.audio import AudioClassifier, AudioClassifierOptions
from mediapipe.tasks.python.components.containers import AudioData
from classes.settings import STARTING_TRIGGER, LOWEST_TRIGGER, HIGHEST_TRIGGER, TRIGGER_STEP

HIGHEST_LEVEL = (HIGHEST_TRIGGER - LOWEST_TRIGGER) // TRIGGER_STEP + 1

class Sensitivity:
    """How soft a footstep can be and still be heard."""

    def __init__(self):
        self.trigger_percent = STARTING_TRIGGER  # lower = hears softer steps

    def hear_more(self):
        self.trigger_percent = max(LOWEST_TRIGGER, self.trigger_percent - TRIGGER_STEP)

    def hear_less(self):
        self.trigger_percent = min(HIGHEST_TRIGGER, self.trigger_percent + TRIGGER_STEP)

    def get_level(self):
        return (HIGHEST_TRIGGER - self.trigger_percent) // TRIGGER_STEP + 1

class FootstepDetector:
    """Sound AI: scores how much the sound is like footsteps."""

    def __init__(self):
        options = AudioClassifierOptions(
            base_options=BaseOptions(model_asset_path="tflite/yamnet.tflite"),
            category_allowlist=["Walk, footsteps", "Run", "Shuffle"])
        self.sound_model = AudioClassifier.create_from_options(options)

    def get_score(self, audio, sample_rate):
        loudest = max(np.abs(audio).max(), 0.001)
        boost = 0.5 / loudest
        boost = min(10, boost)  # far sounds become up to 10 times louder
        sound = AudioData.create_from_array(audio * boost, sample_rate)
        result = self.sound_model.classify(sound)
        best_score = 0.0
        for category in result[0].classifications[0].categories:
            best_score = max(best_score, category.score)
        return best_score