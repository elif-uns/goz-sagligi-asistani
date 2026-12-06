import os
import time

import cv2

from src.alerts import AlertManager
from src.blink import LEFT_EYE, RIGHT_EYE, BlinkDetector, eye_measurements
from src.camera import open_camera
from src.config import load_config
from src.face_landmarks import FaceLandmarkDetector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config.yaml")
MODEL_PATH = os.path.join(BASE_DIR, "models", "face_landmarker.task")
WINDOW_NAME = "Goz Sagligi Asistani"

WHITE = (255, 255, 255)
GREEN = (0, 220, 0)
RED = (0, 0, 255)
YELLOW = (0, 220, 255)


def draw_panel(frame, lines):
    line_height = 26
    width = 420
    height = line_height * len(lines) + 14
    overlay = frame.copy()
    cv2.rectangle(overlay, (10, 10), (10 + width, 10 + height), (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.55, frame, 0.45, 0, frame)
    for i, (text, color) in enumerate(lines):
        cv2.putText(frame, text, (22, 38 + i * line_height),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)


def draw_progress(frame, progress):
    h, w = frame.shape[:2]
    x1, y1, x2, y2 = 40, h - 50, w - 40, h - 30
    cv2.rectangle(frame, (x1, y1), (x2, y2), WHITE, 2)
    cv2.rectangle(frame, (x1, y1), (x1 + int((x2 - x1) * progress), y2), YELLOW, -1)


def draw_banner(frame, text):
    h, w = frame.shape[:2]
    cv2.rectangle(frame, (0, h - 60), (w, h), (0, 0, 190), -1)
    cv2.putText(frame, text, (20, h - 22), cv2.FONT_HERSHEY_SIMPLEX, 0.8, WHITE, 2)


def main():
    config = load_config(CONFIG_PATH)
    camera_cfg = config["kamera"]
    blink_cfg = config["goz_kirpma"]

    if blink_cfg["yontem"] != "ear":
        print("Klasik yöntem henüz eklenmedi, EAR yöntemi kullanılıyor.")

    detector = FaceLandmarkDetector(MODEL_PATH)
    cap = open_camera(camera_cfg["indeks"])
    if cap is None:
        print("Kamera açılamadı! Başka bir uygulama kamerayı kullanıyor olabilir.")
        detector.close()
        return

    blink = BlinkDetector(
        threshold_ratio=blink_cfg["esik_orani"],
        min_duration=blink_cfg["min_sure_sn"],
        max_duration=blink_cfg["max_sure_sn"],
        rate_window=blink_cfg["hiz_penceresi_sn"],
        calibration_seconds=blink_cfg["kalibrasyon_sn"],
        adaptive=blink_cfg["uyarlanabilir_esik"],
        baseline_window=blink_cfg["taban_penceresi_sn"],
        single_eye_turn=blink_cfg["tek_goz_esigi"],
        max_turn=blink_cfg["bas_donuk_esigi"],
    )
    alerts = AlertManager(cooldown_seconds=blink_cfg["uyari_bekleme_sn"])
    blink.start_calibration(time.time())
    fps = 0.0
    previous_time = time.time()

    while True:
        ok, frame = cap.read()
        if not ok:
            print("Kameradan görüntü alınamadı.")
            break

        if camera_cfg["ayna_goruntusu"]:
            frame = cv2.flip(frame, 1)
        now = time.time()
        frame_time = now - previous_time
        previous_time = now
        if frame_time > 0:
            fps = 1.0 / frame_time if fps == 0 else 0.9 * fps + 0.1 / frame_time
        landmarks = detector.detect(frame)
        lines = []

        if landmarks is None:
            blink.face_lost()
            lines.append(("Yuz bulunamadi", RED))
        else:
            measurements = eye_measurements(landmarks)
            blink.update(measurements, now)
            eye_color = YELLOW if blink.paused else (RED if blink.is_closed else GREEN)
            for x, y in landmarks[LEFT_EYE + RIGHT_EYE]:
                cv2.circle(frame, (int(x), int(y)), 2, eye_color, -1)
            shown_ear = measurements[blink.mode] if not blink.calibrating else measurements["iki_goz"]
            lines.append((f"EAR: {shown_ear:.3f}   FPS: {fps:.0f}", WHITE))
            lines.append((f"Bas donuklugu: {measurements['donukluk']:+.2f}", WHITE))

        if blink.calibrating:
            lines.append(("KALIBRASYON: gozler acik, ekrana bakin", YELLOW))
            draw_progress(frame, blink.calibration_progress(now))
        else:
            rate = blink.blink_rate(now)
            rate_text = f"Kirpma/dk: {rate:.1f}" if rate is not None else "Kirpma/dk: olculuyor..."
            rate_color = RED if rate is not None and rate < blink_cfg["uyari_esigi_dk"] else GREEN
            mode_names = {"iki_goz": "iki goz", "sol": "tek goz (sol)", "sag": "tek goz (sag)"}
            if blink.paused:
                lines.append(("Yuz yana donuk: olcum durduruldu", YELLOW))
            else:
                lines.append((f"Olcum: {mode_names[blink.mode]}", WHITE))
            lines.append((f"Esik: {blink.threshold:.3f}  (taban: {blink.baseline:.3f})", WHITE))
            lines.append((f"Toplam kirpma: {blink.total_blinks}", WHITE))
            lines.append((rate_text, rate_color))
            lines.append((f"Uzun kapanma: {blink.long_closures}", WHITE))
            if blink.last_blink_time is not None and now - blink.last_blink_time < 0.4:
                lines.append(("KIRPMA!", YELLOW))

            if rate is not None and blink.window_full(now) and rate < blink_cfg["uyari_esigi_dk"]:
                alerts.trigger(
                    key="kirpma",
                    title="Göz Sağlığı Asistanı",
                    message=(f"Göz kırpma hızınız düştü (dakikada {rate:.0f}).\n"
                             "Gözlerinizi nemlendirmek için birkaç kez yavaşça göz kırpın."),
                    banner_text="Goz kirpmayi unutma!",
                    now=now,
                )

        draw_panel(frame, lines)
        banner = alerts.active_banner(now)
        if banner:
            draw_banner(frame, banner)

        cv2.imshow(WINDOW_NAME, frame)
        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        if key == ord("c"):
            blink.start_calibration(now)

    cap.release()
    cv2.destroyAllWindows()
    detector.close()


if __name__ == "__main__":
    main()
