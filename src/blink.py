from collections import deque

import numpy as np

LEFT_EYE = [33, 160, 158, 133, 153, 144]
RIGHT_EYE = [362, 385, 387, 263, 373, 380]
NOSE_TIP = 1
MODES = ("iki_goz", "sol", "sag")


def eye_aspect_ratio(points):
    p1, p2, p3, p4, p5, p6 = points
    vertical_1 = np.linalg.norm(p2 - p6)
    vertical_2 = np.linalg.norm(p3 - p5)
    horizontal = np.linalg.norm(p1 - p4)
    if horizontal == 0:
        return 0.0
    return (vertical_1 + vertical_2) / (2.0 * horizontal)


def eye_width(points):
    return float(np.linalg.norm(points[0] - points[3]))


def head_turn(landmarks):
    left_corner = landmarks[LEFT_EYE[0]][0]
    right_corner = landmarks[RIGHT_EYE[3]][0]
    span = right_corner - left_corner
    if abs(span) < 1e-6:
        return 1.0
    ratio = (landmarks[NOSE_TIP][0] - left_corner) / span
    return float(np.clip((ratio - 0.5) * 2.0, -1.0, 1.0))


def eye_measurements(landmarks):
    left = landmarks[LEFT_EYE]
    right = landmarks[RIGHT_EYE]
    left_ear = eye_aspect_ratio(left)
    right_ear = eye_aspect_ratio(right)
    return {
        "sol": left_ear,
        "sag": right_ear,
        "iki_goz": (left_ear + right_ear) / 2.0,
        "sol_genislik": eye_width(left),
        "sag_genislik": eye_width(right),
        "donukluk": head_turn(landmarks),
    }


def mean_ear(landmarks):
    return eye_measurements(landmarks)["iki_goz"]


class BlinkDetector:
    def __init__(self, threshold_ratio, min_duration, max_duration, rate_window, calibration_seconds,
                 adaptive=True, baseline_window=3.0, single_eye_turn=0.25, max_turn=0.6):
        self.threshold_ratio = threshold_ratio
        self.min_duration = min_duration
        self.max_duration = max_duration
        self.rate_window = rate_window
        self.calibration_seconds = calibration_seconds
        self.adaptive = adaptive
        self.baseline_window = baseline_window
        self.single_eye_turn = single_eye_turn
        self.max_turn = max_turn
        self.open_ear = None
        self.threshold = None
        self.baseline = None
        self.mode = "iki_goz"
        self.paused = False
        self.calibrating = False
        self._calibration_values = {m: [] for m in MODES}
        self._calibration_start = None
        self._calibrated = {}
        self._history = {m: deque() for m in MODES}
        self.reset_counts()

    def reset_counts(self):
        self.blink_times = deque()
        self.total_blinks = 0
        self.long_closures = 0
        self.last_blink_time = None
        self.start_time = None
        self.is_closed = False
        self._closed_frames = 0
        self._closed_start = None

    def start_calibration(self, now):
        self.calibrating = True
        self._calibration_values = {m: [] for m in MODES}
        self._calibration_start = now

    def calibration_progress(self, now):
        if not self.calibrating:
            return 1.0
        return min(1.0, (now - self._calibration_start) / self.calibration_seconds)

    def _finish_calibration(self, now):
        self._calibrated = {m: float(np.percentile(v, 75)) for m, v in self._calibration_values.items()}
        self._history = {m: deque() for m in MODES}
        self.open_ear = self._calibrated["iki_goz"]
        self.baseline = self.open_ear
        self.threshold = self.open_ear * self.threshold_ratio
        self.calibrating = False
        self.reset_counts()
        self.start_time = now

    def _select_mode(self, measurements):
        turn = abs(measurements["donukluk"])
        if turn < self.single_eye_turn:
            return "iki_goz"
        return "sol" if measurements["sol_genislik"] >= measurements["sag_genislik"] else "sag"

    def _update_baseline(self, mode, ear, now):
        history = self._history[mode]
        history.append((now, ear))
        while history and now - history[0][0] > self.baseline_window:
            history.popleft()
        calibrated = self._calibrated[mode]
        if not self.adaptive or len(history) < 10:
            return calibrated
        recent = float(np.percentile([value for _, value in history], 75))
        return max(recent, calibrated * 0.5)

    def _end_closure(self):
        self._closed_frames = 0
        self._closed_start = None
        self.is_closed = False

    def update(self, measurements, now):
        if self.calibrating:
            for m in MODES:
                self._calibration_values[m].append(measurements[m])
            elapsed = now - self._calibration_start
            if elapsed >= self.calibration_seconds and len(self._calibration_values["iki_goz"]) >= 10:
                self._finish_calibration(now)
            return False

        if self.threshold is None:
            return False

        if abs(measurements["donukluk"]) > self.max_turn:
            self.paused = True
            self._end_closure()
            return False
        self.paused = False

        mode = self._select_mode(measurements)
        if mode != self.mode:
            self.mode = mode
            self._end_closure()
        ear = measurements[mode]
        self.baseline = self._update_baseline(mode, ear, now)
        self.threshold = self.baseline * self.threshold_ratio

        if ear < self.threshold:
            if self._closed_start is None:
                self._closed_start = now
            self._closed_frames += 1
            self.is_closed = True
            return False

        blinked = False
        if self._closed_start is not None:
            duration = now - self._closed_start
            if duration >= self.min_duration and duration <= self.max_duration:
                self.total_blinks += 1
                self.blink_times.append(now)
                self.last_blink_time = now
                blinked = True
            elif duration > self.max_duration:
                self.long_closures += 1
        self._end_closure()
        return blinked

    def face_lost(self):
        self._end_closure()

    def blink_rate(self, now):
        if self.start_time is None:
            return None
        while self.blink_times and now - self.blink_times[0] > self.rate_window:
            self.blink_times.popleft()
        elapsed = now - self.start_time
        if elapsed < 10:
            return None
        window = min(elapsed, self.rate_window)
        return len(self.blink_times) * 60.0 / window

    def window_full(self, now):
        return self.start_time is not None and now - self.start_time >= self.rate_window
