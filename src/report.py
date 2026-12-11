import glob
import os
import re
import sys
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from src.logger import events_path, usage_path

NORMAL_BLINK_RANGE = (15, 20)


def available_dates(log_dir):
    dates = []
    for path in glob.glob(os.path.join(log_dir, "kullanim_*.csv")):
        match = re.search(r"kullanim_(\d{4}-\d{2}-\d{2})\.csv$", path)
        if match:
            dates.append(match.group(1))
    return sorted(dates)


def load_day(log_dir, date_text):
    path = usage_path(log_dir, date_text)
    usage = pd.read_csv(path, encoding="utf-8-sig") if os.path.exists(path) else pd.DataFrame()
    if not usage.empty:
        usage["zaman"] = pd.to_datetime(usage["zaman"])
        for column in ("kirpma_hizi_dk", "ort_mesafe_cm", "min_mesafe_cm"):
            usage[column] = pd.to_numeric(usage[column], errors="coerce")
    path = events_path(log_dir, date_text)
    events = pd.read_csv(path, encoding="utf-8-sig") if os.path.exists(path) else pd.DataFrame(columns=["zaman", "olay", "aciklama"])
    return usage, events


def summarize(usage, config):
    blink_limit = config["goz_kirpma"]["uyari_esigi_dk"]
    if usage.empty:
        return None
    face_time = float((usage["ekran_sn"] + usage["uzakta_sn"]).sum())
    active_blinks = float(sum(row[f"kirpma_{row['aktif_yontem']}"] for _, row in usage.iterrows()))
    valid_rates = usage["kirpma_hizi_dk"].dropna()
    low_ratio = float((valid_rates < blink_limit).mean()) if len(valid_rates) else 0.0
    close_ratio = float(usage["yakin_sn"].sum() / face_time) if face_time > 0 else 0.0
    break_alerts = int(usage["mola_uyarisi"].sum())
    completed = int(usage["mola_tamam"].sum())
    missed_ratio = (max(0, break_alerts - completed) / break_alerts) if break_alerts else 0.0
    score = 100.0 * (1 - 0.4 * low_ratio - 0.3 * close_ratio - 0.3 * missed_ratio)
    distances = usage["ort_mesafe_cm"].dropna()
    return {
        "toplam_dk": float(usage["sure_sn"].sum()) / 60.0,
        "ekran_dk": float(usage["ekran_sn"].sum()) / 60.0,
        "uzakta_dk": float(usage["uzakta_sn"].sum()) / 60.0,
        "ort_kirpma_hizi": active_blinks * 60.0 / face_time if face_time >= 10 else None,
        "dusuk_kirpma_orani": low_ratio,
        "kirpma_ear": int(usage["kirpma_ear"].sum()),
        "kirpma_klasik": int(usage["kirpma_klasik"].sum()),
        "uzun_kapanma": int(usage["uzun_kapanma"].sum()),
        "ort_mesafe_cm": float(distances.mean()) if len(distances) else None,
        "min_mesafe_cm": float(usage["min_mesafe_cm"].min()) if usage["min_mesafe_cm"].notna().any() else None,
        "yakin_orani": close_ratio,
        "kirpma_uyarisi": int(usage["kirpma_uyarisi"].sum()),
        "mesafe_uyarisi": int(usage["mesafe_uyarisi"].sum()),
        "mola_uyarisi": break_alerts,
        "mola_tamam": completed,
        "mola_yarida": int(usage["mola_yarida"].sum()),
        "dogal_mola": int(usage["dogal_mola"].sum()),
        "puan": max(0.0, min(100.0, score)),
    }


def build_figure(usage, summary, config, title=""):
    blink_limit = config["goz_kirpma"]["uyari_esigi_dk"]
    distance_limit = config["mesafe"]["uyari_acilma_cm"]
    fig, axes = plt.subplots(3, 1, figsize=(11, 10), sharex=True)
    times = usage["zaman"]

    ax = axes[0]
    ax.axhspan(*NORMAL_BLINK_RANGE, color="tab:green", alpha=0.12, label="Normal aralık (15–20)")
    ax.axhline(blink_limit, color="tab:red", linestyle="--", label=f"Uyarı sınırı ({blink_limit})")
    ax.plot(times, usage["kirpma_hizi_dk"], marker="o", color="tab:blue", label="Kırpma hızı")
    ax.set_ylabel("Kırpma / dakika")
    ax.set_title("Göz kırpma hızı")
    ax.legend(loc="best", fontsize=8)
    ax.grid(alpha=0.3)

    ax = axes[1]
    ax.axhline(distance_limit, color="tab:red", linestyle="--", label=f"Yakınlık sınırı ({distance_limit} cm)")
    ax.plot(times, usage["ort_mesafe_cm"], marker="o", color="tab:purple", label="Ortalama mesafe")
    ax.plot(times, usage["min_mesafe_cm"], linestyle=":", color="tab:purple", alpha=0.7, label="En yakın mesafe")
    ax.set_ylabel("cm")
    ax.set_title("Ekran mesafesi")
    ax.legend(loc="best", fontsize=8)
    ax.grid(alpha=0.3)

    ax = axes[2]
    durations = pd.to_timedelta(usage["sure_sn"], unit="s")
    centers = times - durations / 2
    widths = (usage["sure_sn"] * 0.9) / 86400.0
    screen = usage["ekran_sn"] / 60.0
    away = usage["uzakta_sn"] / 60.0
    missing = usage["yuz_yok_sn"] / 60.0
    ax.bar(centers, screen, width=widths, color="tab:blue", label="Ekrana bakıyor")
    ax.bar(centers, away, width=widths, bottom=screen, color="tab:orange", label="Uzağa bakıyor")
    ax.bar(centers, missing, width=widths, bottom=screen + away, color="tab:gray", label="Ekranda değil")
    ax.set_ylabel("Dakika")
    ax.set_title("Zaman dağılımı")
    ax.legend(loc="best", fontsize=8)
    ax.grid(alpha=0.3, axis="y")
    span = (times.max() - times.min()).total_seconds() if len(times) > 1 else 0
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S" if span < 600 else "%H:%M"))
    fig.autofmt_xdate()

    if summary:
        rate = summary["ort_kirpma_hizi"]
        distance = summary["ort_mesafe_cm"]
        parts = [f"Göz sağlığı puanı: {summary['puan']:.0f}/100", f"Ekran süresi: {summary['ekran_dk']:.0f} dk"]
        if rate is not None:
            parts.append(f"Ort. kırpma: {rate:.1f}/dk")
        if distance is not None:
            parts.append(f"Ort. mesafe: {distance:.0f} cm")
        parts.append(f"Mola: {summary['mola_tamam']} tamamlandı, {summary['mola_yarida']} yarıda kaldı")
        text = "   |   ".join(parts)
        fig.suptitle(f"{title}\n{text}", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    return fig


def create_report(log_dir, config, date_text=None, output_dir=None):
    date_text = date_text or datetime.now().strftime("%Y-%m-%d")
    usage, _ = load_day(log_dir, date_text)
    if usage.empty:
        return None, None
    summary = summarize(usage, config)
    fig = build_figure(usage, summary, config, title=f"Günlük Göz Sağlığı Raporu – {date_text}")
    output_dir = output_dir or os.path.join(log_dir, "raporlar")
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, f"rapor_{date_text}.png")
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path, summary


def open_file(path):
    if sys.platform.startswith("win"):
        os.startfile(path)
