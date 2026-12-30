import cv2
from classes.camera.face_matcher import SAME_FACE_SCORE

FACES_FOR_NEW_PROFILE = 5  # look this many times before saying "someone new"
SAME_LOOK_SCORE = 0.7  # 1 means the colors are exactly alike

class ProfileBook:
    """The list of everyone seen. It gives each one a number."""

    def __init__(self, face_matcher):
        self.face_matcher = face_matcher
        self.profiles = []  # newest first
        self.last_number = 0

    def add(self, person, visible_people, people_in_view):
        person.look = person.get_look()
        old_profile = self.find_old_profile(person, visible_people)
        if old_profile is not None:  # we know this one
            self.continue_profile(person, old_profile, people_in_view)
        elif self.is_surely_new(person, visible_people):
            self.last_number += 1
            person.number = self.last_number
            self.profiles.insert(0, person)  # 0 = top of the list

    def is_surely_new(self, person, visible_people):
        if person.kind != "Person":
            return True
        if len(person.faces) < FACES_FOR_NEW_PROFILE:
            return False  # keep looking
        for other in visible_people:  # a second box around the same person
            if other is person or other.number is None:
                continue
            if self.compare_faces(person, other) >= SAME_FACE_SCORE:
                return False
        return True

    def continue_profile(self, person, old_profile, people_in_view):
        """Someone who came back keeps the same number."""
        person.number = old_profile.number
        person.arrival_time = old_profile.arrival_time
        old_seen_seconds = old_profile.last_seen - old_profile.first_seen
        person.first_seen -= old_seen_seconds  # add the old time to the new time
        all_faces = old_profile.faces + person.faces
        person.faces = all_faces[-person.FACES_KEPT:]  # keep the newest ones
        if person in self.profiles:
            self.profiles.remove(person)
        self.profiles.remove(old_profile)
        if old_profile in people_in_view:
            people_in_view.remove(old_profile)
        self.profiles.insert(0, person)

    def find_old_profile(self, person, visible_people):
        """Return the saved profile of this same person or pet, or None."""
        best_profile = None
        best_score = 0.0
        for profile in self.profiles:
            if profile.kind != person.kind or profile in visible_people:
                continue
            if person.kind == "Person":  # people are matched by face
                score = self.compare_faces(person, profile)
                needed_score = SAME_FACE_SCORE
            else:  # pets are matched by their colors
                score = cv2.compareHist(profile.look, person.look, cv2.HISTCMP_CORREL)
                needed_score = SAME_LOOK_SCORE
            if score >= needed_score and score > best_score:
                best_profile = profile
                best_score = score
        return best_profile

    def compare_faces(self, person, profile):
        best_score = -1.0
        for new_face in person.faces:
            for old_face in profile.faces:
                score = self.face_matcher.compare(new_face, old_face)
                best_score = max(best_score, score)
        return best_score