import cv2
import numpy as np

from src.blink import head_turn

NOSE_TIP = 1
CHIN = 152
EYE_OUTER_LEFT = 33
EYE_OUTER_RIGHT = 263
MOUTH_LEFT = 61
MOUTH_RIGHT = 291
PNP_INDICES = [NOSE_TIP, CHIN, EYE_OUTER_LEFT, EYE_OUTER_RIGHT, MOUTH_LEFT, MOUTH_RIGHT]
MODEL_POINTS = np.array([
    (0.0, 0.0, 0.0),
    (0.0, -330.0, -65.0),
    (-225.0, 170.0, -135.0),
    (225.0, 170.0, -135.0),
    (-150.0, -150.0, -125.0),
    (150.0, -150.0, -125.0),
], dtype=np.float64)


def pitch_ratio(landmarks):
    eye_y = (landmarks[EYE_OUTER_LEFT][1] + landmarks[EYE_OUTER_RIGHT][1]) / 2.0
    span = landmarks[CHIN][1] - eye_y
    if abs(span) < 1e-6:
        return 0.0
    return float((landmarks[NOSE_TIP][1] - eye_y) / span)


def angle_difference(a, b):
    return (a - b + 180.0) % 360.0 - 180.0


def solve_pnp_angles(landmarks, frame_width, frame_height, focal_px):
    image_points = landmarks[PNP_INDICES].astype(np.float64)
    camera_matrix = np.array([
        [focal_px, 0, frame_width / 2.0],
        [0, focal_px, frame_height / 2.0],
        [0, 0, 1],
    ], dtype=np.float64)
    ok, rotation_vector, _ = cv2.solvePnP(MODEL_POINTS, image_points, camera_matrix, np.zeros((4, 1)),
                                          flags=cv2.SOLVEPNP_ITERATIVE)
    if not ok:
        return None
    rotation_matrix, _ = cv2.Rodrigues(rotation_vector)
    angles, *_ = cv2.RQDecomp3x3(rotation_matrix)
    return {"pitch": float(angles[0]), "yaw": float(angles[1]), "roll": float(angles[2])}


class HeadPoseEstimator:
    def __init__(self, method, turn_limit, up_limit, yaw_limit_deg, pitch_limit_deg):
        self.method = method
        self.turn_limit = turn_limit
        self.up_limit = up_limit
        self.yaw_limit_deg = yaw_limit_deg
        self.pitch_limit_deg = pitch_limit_deg
        self.neutral = None
        self._samples = []

    def measure(self, landmarks, frame_width, frame_height, focal_px):
        result = {"donukluk": head_turn(landmarks), "egim_orani": pitch_ratio(landmarks)}
        angles = solve_pnp_angles(landmarks, frame_width, frame_height, focal_px)
        if angles is not None:
            result.update(angles)
        return result

    def start_calibration(self):
        self._samples = []

    def add_calibration_sample(self, pose):
        self._samples.append(pose)

    def finish_calibration(self):
        if not self._samples:
            return False
        keys = set.intersection(*(set(s) for s in self._samples))
        self.neutral = {k: float(np.median([s[k] for s in self._samples])) for k in keys}
        self._samples = []
        return True

    def deviations(self, pose):
        if self.neutral is None:
            return None
        result = {
            "donukluk": pose["donukluk"] - self.neutral.get("donukluk", 0.0),
            "egim_orani": pose["egim_orani"] - self.neutral.get("egim_orani", 0.0),
        }
        for key in ("yaw", "pitch"):
            if key in pose and key in self.neutral:
                result[key] = angle_difference(pose[key], self.neutral[key])
        return result

    def looking_away(self, pose):
        dev = self.deviations(pose)
        if dev is None:
            return False, ""
        looking_up = -dev["egim_orani"]
        if self.method == "solvepnp" and "yaw" in dev:
            if abs(dev["yaw"]) > self.yaw_limit_deg:
                return True, "yana"
            if looking_up > 0 and abs(dev["pitch"]) > self.pitch_limit_deg:
                return True, "yukari"
            return False, ""
        if abs(dev["donukluk"]) > self.turn_limit:
            return True, "yana"
        if looking_up > self.up_limit:
            return True, "yukari"
        return False, ""
