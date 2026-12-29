import cv2

SAME_FACE_SCORE = 0.36  # from OpenCV's guide: higher than this is the same face

class FaceMatcher:
    """Turns a face into numbers, so two pictures of one face can be matched."""

    def __init__(self):
        self.face_finder = cv2.FaceDetectorYN.create(
            "onnx/face_detection_yunet_2023mar.onnx", "", (320, 320), 0.8)
        self.face_reader = cv2.FaceRecognizerSF.create(
            "onnx/face_recognition_sface_2021dec_int8.onnx", "")

    def read_face(self, frame, box):
        """Returns two things: was a face seen, and its numbers (or None)."""
        left = max(box.origin_x, 0)
        top = max(box.origin_y, 0)
        cut = frame[top:top + box.height, left:left + box.width]
        if cut.shape[0] < 40 or cut.shape[1] < 40:  # too small to hold a face
            return False, None
        self.face_finder.setInputSize((cut.shape[1], cut.shape[0]))
        faces = self.face_finder.detect(cut)[1]
        if faces is None:
            return False, None
        if not self.is_facing_camera(faces[0]):  # side faces match badly
            return True, None
        straight_face = self.face_reader.alignCrop(cut, faces[0])
        return True, self.face_reader.feature(straight_face).copy()

    def is_facing_camera(self, face):
        """When you look at the camera, your nose is between your two eyes."""
        first_eye_x, second_eye_x, nose_x = face[4], face[6], face[8]
        eye_gap = second_eye_x - first_eye_x
        return bool(eye_gap > 0 and 0.25 < (nose_x - first_eye_x) / eye_gap < 0.75)

    def compare(self, first_face, second_face):
        return self.face_reader.match(first_face, second_face, cv2.FaceRecognizerSF_FR_COSINE)