from collections import deque

import cv2
import numpy as np

WHITE = (255, 255, 255)
GREEN = (0, 220, 0)
RED = (0, 0, 255)
YELLOW = (0, 220, 255)
BLUE = (255, 160, 0)
GRAY = (160, 160, 160)
FONT = cv2.FONT_HERSHEY_SIMPLEX


def draw_panel(frame, lines, origin=(10, 10), width=340, scale=0.5, line_height=20):
    x, y = origin
    height = line_height * len(lines) + 12
    overlay = frame.copy()
    cv2.rectangle(overlay, (x, y), (x + width, y + height), (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.55, frame, 0.45, 0, frame)
    for i, (text, color) in enumerate(lines):
        cv2.putText(frame, text, (x + 10, y + 22 + i * line_height), FONT, scale, color, 1, cv2.LINE_AA)


def render_sidebar(lines, height, width=400, scale=0.5, line_height=22):
    sidebar = np.full((height, width, 3), 30, dtype=np.uint8)
    for i, (text, color) in enumerate(lines):
        y = 28 + i * line_height
        if y > height - 6:
            break
        cv2.putText(sidebar, text, (12, y), FONT, scale, color, 1, cv2.LINE_AA)
    return sidebar


def draw_progress(frame, progress, y_offset=50):
    h, w = frame.shape[:2]
    x1, y1, x2, y2 = 40, h - y_offset, w - 40, h - y_offset + 20
    cv2.rectangle(frame, (x1, y1), (x2, y2), WHITE, 2)
    cv2.rectangle(frame, (x1, y1), (x1 + int((x2 - x1) * progress), y2), YELLOW, -1)


def draw_banners(frame, banners):
    h, w = frame.shape[:2]
    for i, (text, color) in enumerate(reversed(banners)):
        y2 = h - i * 44
        cv2.rectangle(frame, (0, y2 - 42), (w, y2), color, -1)
        cv2.putText(frame, text, (16, y2 - 14), FONT, 0.7, WHITE, 2, cv2.LINE_AA)


class SignalGraph:
    def __init__(self, seconds=10.0, width=640, height=420):
        self.seconds = seconds
        self.width = width
        self.height = height
        self.series = {"ear": deque(), "klasik": deque()}

    def add(self, name, now, value, threshold, closed):
        data = self.series[name]
        data.append((now, value, threshold, closed))
        while data and now - data[0][0] > self.seconds:
            data.popleft()

    def _plot(self, canvas, top, height, data, now, title, color):
        cv2.rectangle(canvas, (0, top), (self.width - 1, top + height - 1), (60, 60, 60), 1)
        cv2.putText(canvas, title, (10, top + 20), FONT, 0.55, WHITE, 1, cv2.LINE_AA)
        if len(data) < 2:
            return
        values = np.array([d[1] for d in data] + [d[2] for d in data if d[2] is not None])
        upper = max(float(values.max()) * 1.2, 1e-3)

        def to_point(t, v):
            x = int((1 - (now - t) / self.seconds) * (self.width - 20)) + 10
            y = int(top + height - 10 - (v / upper) * (height - 40))
            return x, y

        points = [to_point(t, v) for t, v, _, _ in data]
        for (t, _, _, closed), (px, py) in zip(data, points):
            if closed:
                cv2.line(canvas, (px, top + 28), (px, top + height - 10), (0, 0, 90), 1)
        cv2.polylines(canvas, [np.array(points, dtype=np.int32)], False, color, 2, cv2.LINE_AA)
        thresholds = [(t, th) for t, _, th, _ in data if th is not None]
        if len(thresholds) >= 2:
            th_points = [to_point(t, th) for t, th in thresholds]
            cv2.polylines(canvas, [np.array(th_points, dtype=np.int32)], False, RED, 1, cv2.LINE_AA)
        cv2.putText(canvas, f"{data[-1][1]:.3f}", (self.width - 90, top + 20), FONT, 0.55, color, 1, cv2.LINE_AA)

    def render(self, now):
        canvas = np.zeros((self.height, self.width, 3), dtype=np.uint8)
        half = self.height // 2
        self._plot(canvas, 0, half, self.series["ear"], now, "EAR (MediaPipe)  -  kirmizi: esik", GREEN)
        self._plot(canvas, half, half, self.series["klasik"], now, "Klasik: goz merkezi koyuluk orani  -  kirmizi: esik", BLUE)
        return canvas
