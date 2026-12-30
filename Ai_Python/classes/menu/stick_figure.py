import math
import time
import cv2
from classes.settings import ACCENT, GREEN, WHITE

# movement: (steps per second, leg swing, body lean, crouch)
MOVEMENTS = {
    "STILL": (0, 0, 0, 0),
    "SNEAKING": (0.6, 20, 25, 18),
    "WALKING": (1.0, 28, 5, 0),
    "BRISK WALK": (1.5, 36, 10, 0),
    "RUNNING": (2.2, 50, 22, 4),
    "SPRINTING": (3.2, 65, 35, 6),
}

class StickFigure:
    """The little animated person."""

    def draw(self, screen, movement, hip_x, hip_y):
        steps_per_second, leg_swing, lean, crouch = MOVEMENTS[movement]
        wave = math.sin(time.time() * steps_per_second * math.pi)  # goes -1 to 1
        swing = leg_swing * wave
        hip = (hip_x, hip_y + crouch)
        shoulder = self.point_from(hip, 180 - lean, 55)
        head = self.point_from(shoulder, 180 - lean, 22)
        cv2.line(screen, hip, shoulder, WHITE, 5, cv2.LINE_AA)
        cv2.circle(screen, head, 15, WHITE, -1, cv2.LINE_AA)
        for side in (swing, -swing):  # one leg and arm forward, the other back
            knee = self.point_from(hip, side + crouch, 35)
            foot = self.point_from(knee, side - leg_swing / 2 - crouch, 35)
            elbow = self.point_from(shoulder, -side, 28)
            hand = self.point_from(elbow, -side + leg_swing, 25)
            cv2.line(screen, hip, knee, ACCENT, 5, cv2.LINE_AA)
            cv2.line(screen, knee, foot, ACCENT, 5, cv2.LINE_AA)
            cv2.line(screen, shoulder, elbow, GREEN, 4, cv2.LINE_AA)
            cv2.line(screen, elbow, hand, GREEN, 4, cv2.LINE_AA)

    def point_from(self, start, degrees, length):
        """Return the point found by going from start at an angle (0 = down)."""
        angle = math.radians(degrees)
        x = int(start[0] + length * math.sin(angle))
        y = int(start[1] + length * math.cos(angle))
        return (x, y)