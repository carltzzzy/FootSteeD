from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.audio import AudioClassifier, AudioClassifierOptions
from mediapipe.tasks.python.components.containers import AudioData


class FootstepDetector:
    """The AI part: gives a score of how much a sound is like footsteps."""

    SOUNDS = ["Walk, footsteps", "Run", "Shuffle"]

    def __init__(self, model="yamnet.tflite"):
        options = AudioClassifierOptions(
            base_options=BaseOptions(model_asset_path=model),
            category_allowlist=self.SOUNDS)
        self.ai = AudioClassifier.create_from_options(options)

    def score(self, audio, rate):
        result = self.ai.classify(AudioData.create_from_array(audio, rate))
        found = result[0].classifications[0].categories
        return max((c.score for c in found), default=0.0)