import os
import time

import cv2
import numpy as np

from src.alerts import AlertManager, play_sound
from src.blink import LEFT_EYE, RIGHT_EYE, BlinkDetector, eye_measurements
from src.break_timer import BreakTimer
from src.camera import open_camera
from src.classical import ClassicalEyeDetector
from src.config import load_config
from src.distance import DistanceEstimator, DistanceMonitor, default_focal_length
from src.face_landmarks import FaceLandmarkDetector
from src.head_pose import HeadPoseEstimator
from src.logger import UsageLogger
from src.report import create_report, open_file
from src.ui import BLUE, GRAY, GREEN, RED, WHITE, YELLOW, SignalGraph, draw_banners, draw_progress, render_sidebar

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config.yaml")
MODEL_PATH = os.path.join(BASE_DIR, "models", "face_landmarker.task")
WINDOW_NAME = "Goz Sagligi Asistani"
GRAPH_WINDOW = "Sinyal Grafigi"
METHOD_NAMES = {"ear": "EAR", "klasik": "Klasik"}
MODE_NAMES = {"iki_goz": "iki goz", "sol": "tek goz (sol)", "sag": "tek goz (sag)"}
AWAY_NAMES = {"yana": "yana bakiyor", "yukari": "yukari bakiyor", "yuz_yok": "ekranda degil"}

BREAK_EVENTS = {
    "uyari": "mola_uyarisi",
    "mola_tamam": "mola_tamam",
    "mola_yarida": "mola_yarida",
    "dogal_mola": "dogal_mola",
}

ORANGE = (0, 140, 255)
DARK_RED = (0, 0, 190)
DARK_GREEN = (0, 140, 0)


def build_blink_detector(cfg, threshold_ratio, single_eye_turn):
    return BlinkDetector(
        threshold_ratio=threshold_ratio,
        min_duration=cfg["min_sure_sn"],
        max_duration=cfg["max_sure_sn"],
        rate_window=cfg["hiz_penceresi_sn"],
        calibration_seconds=cfg["kalibrasyon_sn"],
        adaptive=cfg["uyarlanabilir_esik"],
        baseline_window=cfg["taban_penceresi_sn"],
        single_eye_turn=single_eye_turn,
        max_turn=cfg["bas_donuk_esigi"],
    )


def format_seconds(seconds):
    minutes, secs = divmod(int(seconds), 60)
    return f"{minutes:02d}:{secs:02d}"


def main():
    config = load_config(CONFIG_PATH)
    camera_cfg = config["kamera"]
    blink_cfg = config["goz_kirpma"]
    distance_cfg = config["mesafe"]
    break_cfg = config["mola_20_20_20"]
    log_dir = os.path.join(BASE_DIR, config["kayit"]["klasor"])
    logger = UsageLogger(log_dir, config["kayit"]["aralik_sn"])

    detector = FaceLandmarkDetector(MODEL_PATH)
    classical = ClassicalEyeDetector(dark_factor=blink_cfg["klasik_karanlik_katsayi"])
    cap = open_camera(camera_cfg["indeks"])
    if cap is None:
        print("Kamera açılamadı! Başka bir uygulama kamerayı kullanıyor olabilir.")
        detector.close()
        return

    blinks = {
        "ear": build_blink_detector(blink_cfg, blink_cfg["esik_orani"], blink_cfg["tek_goz_esigi"]),
        "klasik": build_blink_detector(blink_cfg, blink_cfg["klasik_esik_orani"], 2.0),
    }
    active_method = blink_cfg["yontem"] if blink_cfg["yontem"] in blinks else "ear"

    distance = DistanceEstimator(
        iris_mm=distance_cfg["iris_cap_mm"],
        default_ipd_mm=distance_cfg["goz_arasi_mm_varsayilan"],
        smoothing=distance_cfg["yumusatma"],
        field_of_view_deg=distance_cfg["varsayilan_gorus_acisi"],
        calibration_path=os.path.join(log_dir, "kalibrasyon.json"),
    )
    distance_method = distance_cfg["yontem"] if distance_cfg["yontem"] in ("iris", "goz_arasi") else "iris"
    monitor = DistanceMonitor(distance_cfg["uyari_acilma_cm"], distance_cfg["uyari_kapanma_cm"],
                              distance_cfg["uyari_suresi_sn"])

    head = HeadPoseEstimator(
        method=break_cfg["bas_yonu_yontemi"],
        turn_limit=break_cfg["burun_esigi"],
        up_limit=break_cfg["yukari_esigi"],
        yaw_limit_deg=break_cfg["yaw_esigi_derece"],
        pitch_limit_deg=break_cfg["pitch_esigi_derece"],
    )
    if break_cfg["demo_modu"]:
        work_seconds, break_seconds = break_cfg["demo_calisma_sn"], break_cfg["demo_mola_sn"]
    else:
        work_seconds, break_seconds = break_cfg["calisma_suresi_dk"] * 60, break_cfg["mola_suresi_sn"]
    breaks = BreakTimer(work_seconds, break_seconds)

    alerts = AlertManager(cooldown_seconds=blink_cfg["uyari_bekleme_sn"])
    graph = SignalGraph()
    show_graph = False
    graph_open = False
    info_text, info_until = None, 0.0
    last_break_sound = 0.0

    def start_calibration(now):
        for blink in blinks.values():
            blink.start_calibration(now)
        head.start_calibration()

    start_calibration(time.time())
    logger.event(time.time(), "oturum_basladi")
    fps = 0.0
    previous_time = time.time()

    while True:
        ok, frame = cap.read()
        if not ok:
            print("Kameradan görüntü alınamadı.")
            break
        if camera_cfg["ayna_goruntusu"]:
            frame = cv2.flip(frame, 1)
        h, w = frame.shape[:2]

        now = time.time()
        frame_time = now - previous_time
        previous_time = now
        if frame_time > 0:
            fps = 1.0 / frame_time if fps == 0 else 0.9 * fps + 0.1 / frame_time

        was_calibrating = blinks["ear"].calibrating
        focal = distance.focal_px or default_focal_length(w, distance_cfg["varsayilan_gorus_acisi"])
        landmarks = detector.detect(frame)
        classic = classical.process(frame)

        measurements = None
        pose = None
        looking_away, away_reason = True, "yuz_yok"
        distances = {}
        if landmarks is None:
            blinks["ear"].face_lost()
        else:
            measurements = eye_measurements(landmarks)
            blinks["ear"].update(measurements, now)
            pose = head.measure(landmarks, w, h, focal)
            if was_calibrating:
                head.add_calibration_sample(pose)
            looking_away, away_reason = head.looking_away(pose)
            distances = distance.measure(landmarks, w)

        if classic is None:
            blinks["klasik"].face_lost()
        else:
            if measurements is not None:
                classic["donukluk"] = measurements["donukluk"]
            blinks["klasik"].update(classic, now)

        if was_calibrating and not blinks["ear"].calibrating:
            head.finish_calibration()

        ear_blink, classic_blink = blinks["ear"], blinks["klasik"]
        if measurements is not None and not ear_blink.calibrating:
            graph.add("ear", now, measurements[ear_blink.mode], ear_blink.threshold, ear_blink.is_closed)
        if classic is not None and not classic_blink.calibrating:
            graph.add("klasik", now, classic["iki_goz"], classic_blink.threshold, classic_blink.is_closed)

        if landmarks is not None:
            eye_color = YELLOW if ear_blink.paused else (RED if ear_blink.is_closed else GREEN)
            for x, y in landmarks[LEFT_EYE + RIGHT_EYE]:
                cv2.circle(frame, (int(x), int(y)), 2, eye_color, -1)
        if show_graph:
            for rx, ry, rw, rh in classical.last_rects.values():
                cv2.rectangle(frame, (rx, ry), (rx + rw, ry + rh), BLUE, 1)
            if classic is not None:
                fx, fy, fw, fh = classic["yuz"]
                cv2.rectangle(frame, (fx, fy), (fx + fw, fy + fh), BLUE, 1)

        lines = [(f"FPS: {fps:.0f}", GRAY)]
        banners = []

        if landmarks is None:
            lines.append(("Yuz bulunamadi", RED))

        if ear_blink.calibrating:
            lines.append(("KALIBRASYON: gozler acik, ekrana bakin", YELLOW))
            draw_progress(frame, ear_blink.calibration_progress(now))
        else:
            active = blinks[active_method]
            lines.append((f"[GOZ KIRPMA]  aktif yontem: {METHOD_NAMES[active_method]}", WHITE))
            if measurements is not None:
                lines.append((f"EAR: {measurements[ear_blink.mode]:.3f}  esik: {ear_blink.threshold:.3f}"
                              f"  ({MODE_NAMES[ear_blink.mode]})", WHITE))
            if classic is not None and classic_blink.threshold is not None:
                lines.append((f"Klasik: {classic['iki_goz']:.3f}  esik: {classic_blink.threshold:.3f}", WHITE))
            lines.append((f"Kirpma  EAR: {ear_blink.total_blinks}   Klasik: {classic_blink.total_blinks}", WHITE))
            rate = active.blink_rate(now)
            low_rate = rate is not None and rate < blink_cfg["uyari_esigi_dk"]
            rate_text = f"Kirpma/dk: {rate:.1f}" if rate is not None else "Kirpma/dk: olculuyor..."
            lines.append((rate_text, RED if low_rate else GREEN))
            lines.append((f"Uzun kapanma: {active.long_closures}", WHITE))
            if ear_blink.paused:
                lines.append(("Yuz yana donuk: kirpma olcumu durdu", YELLOW))
            if active.last_blink_time is not None and now - active.last_blink_time < 0.4:
                lines.append(("KIRPMA!", YELLOW))
            if low_rate and active.window_full(now):
                triggered = alerts.trigger(
                    key="kirpma",
                    title="Göz Sağlığı Asistanı",
                    message=(f"Göz kırpma hızınız düştü (dakikada {rate:.0f}).\n"
                             "Gözlerinizi nemlendirmek için birkaç kez yavaşça göz kırpın."),
                    banner_text="Goz kirpmayi unutma!",
                    now=now,
                )
                if triggered:
                    logger.event(now, "kirpma_uyarisi", f"{rate:.1f} kirpma/dk")

            lines.append(("[MESAFE]", WHITE))
            if distances:
                lines.append((f"Iris: {distances.get('iris', 0):.0f} cm   Goz arasi: {distances.get('goz_arasi', 0):.0f} cm",
                              RED if monitor.too_close else GREEN))
            else:
                lines.append(("Olculemiyor", GRAY))
            if not distance.calibrated:
                lines.append((f"Kalibrasyon yok: {distance_cfg['kalibrasyon_cm']} cm uzakta k tusuna basin", YELLOW))
            if monitor.update(distances.get(distance_method), now):
                logger.event(now, "mesafe_uyarisi", f"{distances.get(distance_method, 0):.0f} cm")
                alerts.trigger(
                    key="mesafe",
                    title="Göz Sağlığı Asistanı",
                    message="Ekrana çok yakınsınız.",
                    banner_text="Ekrana cok yakinsin!",
                    now=now,
                    cooldown=distance_cfg["uyari_bekleme_sn"],
                    popup=False,
                    sound=True,
                )
            if monitor.too_close:
                banners.append(("Ekrana cok yakinsin! Biraz uzaklas", DARK_RED))

            if head.neutral is not None:
                event = breaks.update(looking_away, now)
                if event in BREAK_EVENTS:
                    logger.event(now, BREAK_EVENTS[event])
                if event == "uyari" or (breaks.state == "uyari" and now - last_break_sound > break_cfg["uyari_tekrar_sn"]):
                    play_sound()
                    last_break_sound = now
            lines.append(("[20-20-20]", WHITE))
            lines.append((f"Ekran suresi: {format_seconds(breaks.screen_time)} / {format_seconds(work_seconds)}", WHITE))
            deviation = head.deviations(pose) if pose is not None else None
            if deviation is not None:
                if head.method == "solvepnp" and "yaw" in deviation:
                    lines.append((f"Bas sapmasi: yana {deviation['yaw']:+.0f} derece  egim {deviation['pitch']:+.0f} derece", GRAY))
                else:
                    lines.append((f"Bas sapmasi: yana {deviation['donukluk']:+.2f}  yukari {-deviation['egim_orani']:+.2f}", GRAY))
            lines.append(((f"Ekrandan uzakta ({AWAY_NAMES.get(away_reason, away_reason)})"
                           if looking_away else "Ekrana bakiyor"), YELLOW if looking_away else GREEN))
            lines.append((f"Tamamlanan mola: {breaks.completed_breaks}   Yarida kalan: {breaks.interrupted_breaks}", WHITE))
            if breaks.state == "uyari":
                banners.append((f"Mola zamani: {break_seconds:.0f} saniye uzaga bak", ORANGE))
            elif breaks.state == "mola":
                banners.append((f"Mola: {breaks.remaining_break():.0f} sn kaldi, uzaga bakmaya devam et", DARK_GREEN))
            elif breaks.state == "tamam":
                banners.append(("Mola tamamlandi, tesekkurler!", DARK_GREEN))

        if not ear_blink.calibrating:
            logger.update(
                now=now,
                dt=min(1.0, max(0.0, frame_time)),
                face_present=landmarks is not None,
                looking_away=looking_away and landmarks is not None,
                distance_cm=distances.get(distance_method),
                too_close=monitor.too_close,
                totals={
                    "kirpma_ear": ear_blink.total_blinks,
                    "kirpma_klasik": classic_blink.total_blinks,
                    "uzun_kapanma": ear_blink.long_closures,
                },
                active_method=active_method,
            )

        banner = alerts.active_banner(now)
        if banner:
            banners.append((banner, DARK_RED))
        if info_text and now < info_until:
            banners.append((info_text, DARK_GREEN))

        draw_banners(frame, banners)
        cv2.imshow(WINDOW_NAME, np.hstack([frame, render_sidebar(lines, h)]))

        if show_graph:
            cv2.imshow(GRAPH_WINDOW, graph.render(now))
            graph_open = True
        elif graph_open:
            cv2.destroyWindow(GRAPH_WINDOW)
            graph_open = False

        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        if key == ord("c"):
            start_calibration(now)
            logger.event(now, "kalibrasyon")
        elif key == ord("k"):
            if distance.calibrate(distance_cfg["kalibrasyon_cm"]):
                info_text = f"Mesafe kalibrasyonu kaydedildi ({distance_cfg['kalibrasyon_cm']} cm)"
                logger.event(now, "mesafe_kalibrasyonu", f"{distance_cfg['kalibrasyon_cm']} cm")
            else:
                info_text = "Mesafe kalibrasyonu icin yuz gorunmeli"
            info_until = now + 3
        elif key == ord("d"):
            show_graph = not show_graph
        elif key == ord("m"):
            active_method = "klasik" if active_method == "ear" else "ear"
            info_text = f"Aktif kirpma yontemi: {METHOD_NAMES[active_method]}"
            info_until = now + 3
            logger.event(now, "yontem_degisti", METHOD_NAMES[active_method])
        elif key == ord("r"):
            logger.flush(now)
            report_path, _ = create_report(log_dir, config)
            if report_path:
                open_file(report_path)
                info_text = "Gunluk rapor olusturuldu"
            else:
                info_text = "Rapor icin henuz yeterli kayit yok (1 dakika bekleyin)"
            info_until = now + 3

    logger.event(time.time(), "oturum_bitti")
    logger.close_session(time.time())
    cap.release()
    cv2.destroyAllWindows()
    detector.close()


if __name__ == "__main__":
    main()
