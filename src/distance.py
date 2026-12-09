import json
import math
import os

import numpy as np

LEFT_IRIS_CENTER = 468
LEFT_IRIS = [469, 470, 471, 472]
RIGHT_IRIS_CENTER = 473
RIGHT_IRIS = [474, 475, 476, 477]


def iris_diameter(landmarks, indices):
    p = landmarks[indices]
    horizontal = np.linalg.norm(p[0] - p[2])
    vertical = np.linalg.norm(p[1] - p[3])
    return float(max(horizontal, vertical))


def default_focal_length(frame_width, field_of_view_deg):
    return frame_width / (2.0 * math.tan(math.radians(field_of_view_deg) / 2.0))


class DistanceEstimator:
    def __init__(self, iris_mm, default_ipd_mm, smoothing, field_of_view_deg, calibration_path):
        self.iris_mm = iris_mm
        self.ipd_mm = default_ipd_mm
        self.smoothing = smoothing
        self.field_of_view_deg = field_of_view_deg
        self.calibration_path = calibration_path
        self.focal_px = None
        self.calibrated = False
        self._smoothed = {}
        self.last_pixels = None
        self._load()

    def _load(self):
        if not os.path.exists(self.calibration_path):
            return
        try:
            with open(self.calibration_path, encoding="utf-8") as f:
                data = json.load(f)
            self.focal_px = float(data["odak_uzakligi_px"])
            self.ipd_mm = float(data["goz_arasi_mm"])
            self.calibrated = True
        except (OSError, ValueError, KeyError):
            self.calibrated = False

    def _save(self, distance_cm):
        folder = os.path.dirname(self.calibration_path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        with open(self.calibration_path, "w", encoding="utf-8") as f:
            json.dump({
                "odak_uzakligi_px": self.focal_px,
                "goz_arasi_mm": self.ipd_mm,
                "kalibrasyon_mesafesi_cm": distance_cm,
            }, f, ensure_ascii=False, indent=2)

    def pixel_sizes(self, landmarks):
        left = iris_diameter(landmarks, LEFT_IRIS)
        right = iris_diameter(landmarks, RIGHT_IRIS)
        ipd = float(np.linalg.norm(landmarks[LEFT_IRIS_CENTER] - landmarks[RIGHT_IRIS_CENTER]))
        return {"iris": max(left, right), "goz_arasi": ipd}

    def _focal(self, frame_width):
        if self.focal_px is not None:
            return self.focal_px
        return default_focal_length(frame_width, self.field_of_view_deg)

    def _smooth(self, key, value):
        previous = self._smoothed.get(key)
        result = value if previous is None else (1 - self.smoothing) * previous + self.smoothing * value
        self._smoothed[key] = result
        return result

    def measure(self, landmarks, frame_width):
        pixels = self.pixel_sizes(landmarks)
        self.last_pixels = pixels
        focal = self._focal(frame_width)
        result = {}
        for key, real_mm in (("iris", self.iris_mm), ("goz_arasi", self.ipd_mm)):
            if pixels[key] <= 1:
                continue
            distance_cm = focal * real_mm / pixels[key] / 10.0
            result[key] = self._smooth(key, distance_cm)
        return result

    def calibrate(self, distance_cm):
        if self.last_pixels is None or self.last_pixels["iris"] <= 1:
            return False
        distance_mm = distance_cm * 10.0
        self.focal_px = self.last_pixels["iris"] * distance_mm / self.iris_mm
        self.ipd_mm = self.last_pixels["goz_arasi"] * distance_mm / self.focal_px
        self.calibrated = True
        self._smoothed = {}
        self._save(distance_cm)
        return True


class DistanceMonitor:
    def __init__(self, open_cm, close_cm, hold_seconds):
        self.open_cm = open_cm
        self.close_cm = close_cm
        self.hold_seconds = hold_seconds
        self.too_close = False
        self._close_since = None

    def update(self, distance_cm, now):
        if distance_cm is None:
            self._close_since = None
            return False
        became_close = False
        if distance_cm < self.open_cm:
            if self._close_since is None:
                self._close_since = now
            if not self.too_close and now - self._close_since >= self.hold_seconds:
                self.too_close = True
                became_close = True
        elif distance_cm > self.close_cm:
            self.too_close = False
            self._close_since = None
        elif not self.too_close:
            self._close_since = None
        return became_close
