import cv2
import numpy as np

DEFAULT_EYE_BOXES = {
    "sol": (0.14, 0.24, 0.32, 0.2),
    "sag": (0.54, 0.24, 0.32, 0.2),
}


class ClassicalEyeDetector:
    def __init__(self, dark_factor=0.6, smoothing=0.3, detection_scale=0.5):
        base = cv2.data.haarcascades
        self.face_cascade = cv2.CascadeClassifier(base + "haarcascade_frontalface_default.xml")
        self.eye_cascade = cv2.CascadeClassifier(base + "haarcascade_eye.xml")
        if self.face_cascade.empty() or self.eye_cascade.empty():
            raise RuntimeError("Haar Cascade dosyaları yüklenemedi.")
        self.dark_factor = dark_factor
        self.smoothing = smoothing
        self.detection_scale = detection_scale
        self.face_box = None
        self.eye_boxes = dict(DEFAULT_EYE_BOXES)
        self.eyes_locked = False
        self.last_rects = {}
        self.last_masks = {}

    def _detect_face(self, gray):
        small = cv2.resize(gray, None, fx=self.detection_scale, fy=self.detection_scale)
        min_side = int(120 * self.detection_scale)
        faces = self.face_cascade.detectMultiScale(small, scaleFactor=1.1, minNeighbors=5,
                                                   minSize=(min_side, min_side))
        if len(faces) == 0:
            return None
        x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
        found = np.array([x, y, w, h], dtype=float) / self.detection_scale
        if self.face_box is None:
            self.face_box = found
        else:
            self.face_box = (1 - self.smoothing) * self.face_box + self.smoothing * found
        return self.face_box.astype(int)

    def _update_eye_boxes(self, face_gray):
        fh, fw = face_gray.shape
        upper = face_gray[: int(fh * 0.6), :]
        min_side = max(12, fw // 8)
        eyes = self.eye_cascade.detectMultiScale(upper, scaleFactor=1.1, minNeighbors=6,
                                                 minSize=(min_side, min_side))
        if len(eyes) < 2:
            return False
        eyes = sorted(eyes, key=lambda e: e[2] * e[3], reverse=True)[:2]
        eyes = sorted(eyes, key=lambda e: e[0])
        left, right = eyes
        if left[0] + left[2] / 2 > fw / 2 or right[0] + right[2] / 2 < fw / 2:
            return False
        for name, (x, y, w, h) in zip(("sol", "sag"), (left, right)):
            new = np.array([x / fw, y / fh, w / fw, h / fh])
            old = np.array(self.eye_boxes[name])
            weight = self.smoothing if self.eyes_locked else 1.0
            self.eye_boxes[name] = tuple((1 - weight) * old + weight * new)
        self.eyes_locked = True
        return True

    def _openness(self, roi, skin_level):
        h, w = roi.shape
        center = roi[int(h * 0.3):int(h * 0.8), int(w * 0.25):int(w * 0.75)]
        if center.size == 0:
            return 0.0, np.zeros_like(roi)
        blurred = cv2.GaussianBlur(center, (5, 5), 0)
        darkness = max(0.0, (skin_level - float(blurred.mean())) / max(skin_level, 1.0))
        mask = (blurred < self.dark_factor * skin_level).astype(np.uint8) * 255
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        return darkness, mask

    def process(self, frame_bgr):
        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
        box = self._detect_face(gray)
        if box is None:
            return None
        x, y, w, h = box
        H, W = gray.shape
        x, y = max(0, x), max(0, y)
        w, h = min(w, W - x), min(h, H - y)
        if w < 40 or h < 40:
            return None
        face = cv2.equalizeHist(gray[y:y + h, x:x + w])
        self._update_eye_boxes(face)
        skin = face[int(h * 0.55):int(h * 0.8), int(w * 0.25):int(w * 0.75)]
        skin_level = float(np.median(skin)) if skin.size else float(np.median(face))

        values = {}
        self.last_rects = {}
        self.last_masks = {}
        for name, (rx, ry, rw, rh) in self.eye_boxes.items():
            ex, ey = int(rx * w), int(ry * h)
            ew, eh = max(4, int(rw * w)), max(4, int(rh * h))
            roi = face[ey:ey + eh, ex:ex + ew]
            if roi.size == 0:
                return None
            ratio, mask = self._openness(roi, skin_level)
            values[name] = ratio
            self.last_rects[name] = (x + ex, y + ey, ew, eh)
            self.last_masks[name] = mask

        return {
            "sol": values["sol"],
            "sag": values["sag"],
            "iki_goz": (values["sol"] + values["sag"]) / 2.0,
            "sol_genislik": 1.0,
            "sag_genislik": 1.0,
            "donukluk": 0.0,
            "yuz": (x, y, w, h),
        }
