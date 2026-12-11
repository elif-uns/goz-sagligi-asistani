import csv
import os
from datetime import datetime

MINUTE_FIELDS = [
    "zaman", "sure_sn", "ekran_sn", "uzakta_sn", "yuz_yok_sn",
    "kirpma_ear", "kirpma_klasik", "aktif_yontem", "kirpma_hizi_dk", "uzun_kapanma",
    "ort_mesafe_cm", "min_mesafe_cm", "yakin_sn",
    "kirpma_uyarisi", "mesafe_uyarisi", "mola_uyarisi", "mola_tamam", "mola_yarida", "dogal_mola",
]
EVENT_FIELDS = ["zaman", "olay", "aciklama"]
COUNTED_EVENTS = ["kirpma_uyarisi", "mesafe_uyarisi", "mola_uyarisi", "mola_tamam", "mola_yarida", "dogal_mola"]


def usage_path(folder, date_text):
    return os.path.join(folder, f"kullanim_{date_text}.csv")


def events_path(folder, date_text):
    return os.path.join(folder, f"olaylar_{date_text}.csv")


def _append_row(path, fields, row):
    is_new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        if is_new:
            writer.writeheader()
        writer.writerow(row)


class UsageLogger:
    def __init__(self, folder, interval_seconds=60):
        self.folder = folder
        self.interval_seconds = interval_seconds
        os.makedirs(folder, exist_ok=True)
        self._last_totals = {}
        self.active_method = "ear"
        self._reset(None)

    def _reset(self, now):
        self.start = now
        self.screen = 0.0
        self.away = 0.0
        self.no_face = 0.0
        self.close = 0.0
        self.distance_sum = 0.0
        self.distance_count = 0
        self.distance_min = None
        self.counts = {"kirpma_ear": 0, "kirpma_klasik": 0, "uzun_kapanma": 0}
        self.event_counts = {name: 0 for name in COUNTED_EVENTS}

    def _add_total(self, name, total):
        last = self._last_totals.get(name, 0)
        delta = total - last if total >= last else total
        self._last_totals[name] = total
        self.counts[name] += delta

    def update(self, now, dt, face_present, looking_away, distance_cm, too_close, totals, active_method):
        if self.start is None:
            self.start = now
        if not face_present:
            self.no_face += dt
        elif looking_away:
            self.away += dt
        else:
            self.screen += dt
        if distance_cm is not None:
            self.distance_sum += distance_cm
            self.distance_count += 1
            self.distance_min = distance_cm if self.distance_min is None else min(self.distance_min, distance_cm)
        if too_close:
            self.close += dt
        for name, total in totals.items():
            self._add_total(name, total)
        self.active_method = active_method
        if now - self.start >= self.interval_seconds:
            self.flush(now)

    def event(self, now, name, detail=""):
        if name in self.event_counts:
            self.event_counts[name] += 1
        moment = datetime.fromtimestamp(now)
        _append_row(events_path(self.folder, moment.strftime("%Y-%m-%d")), EVENT_FIELDS, {
            "zaman": moment.strftime("%Y-%m-%d %H:%M:%S"),
            "olay": name,
            "aciklama": detail,
        })

    def flush(self, now):
        if self.start is None or now - self.start < 1:
            return
        duration = now - self.start
        face_time = self.screen + self.away
        active_blinks = self.counts.get(f"kirpma_{self.active_method}", 0)
        rate = active_blinks * 60.0 / face_time if face_time >= 10 else ""
        moment = datetime.fromtimestamp(now)
        row = {
            "zaman": moment.strftime("%Y-%m-%d %H:%M:%S"),
            "sure_sn": round(duration, 1),
            "ekran_sn": round(self.screen, 1),
            "uzakta_sn": round(self.away, 1),
            "yuz_yok_sn": round(self.no_face, 1),
            "kirpma_ear": self.counts["kirpma_ear"],
            "kirpma_klasik": self.counts["kirpma_klasik"],
            "aktif_yontem": self.active_method,
            "kirpma_hizi_dk": round(rate, 1) if rate != "" else "",
            "uzun_kapanma": self.counts["uzun_kapanma"],
            "ort_mesafe_cm": round(self.distance_sum / self.distance_count, 1) if self.distance_count else "",
            "min_mesafe_cm": round(self.distance_min, 1) if self.distance_min is not None else "",
            "yakin_sn": round(self.close, 1),
        }
        row.update(self.event_counts)
        _append_row(usage_path(self.folder, moment.strftime("%Y-%m-%d")), MINUTE_FIELDS, row)
        self._reset(now)

    def close_session(self, now):
        self.flush(now)
