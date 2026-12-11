import os

import yaml

DEFAULTS = {
    "kamera": {"indeks": 0, "ayna_goruntusu": True},
    "goz_kirpma": {
        "yontem": "ear",
        "kalibrasyon_sn": 5,
        "esik_orani": 0.72,
        "min_sure_sn": 0.06,
        "max_sure_sn": 0.4,
        "uyarlanabilir_esik": True,
        "taban_penceresi_sn": 3,
        "tek_goz_esigi": 0.25,
        "bas_donuk_esigi": 0.6,
        "hiz_penceresi_sn": 60,
        "uyari_esigi_dk": 8,
        "uyari_bekleme_sn": 300,
        "klasik_esik_orani": 0.9,
        "klasik_karanlik_katsayi": 0.6,
    },
    "mesafe": {
        "yontem": "iris",
        "iris_cap_mm": 11.7,
        "kalibrasyon_cm": 50,
        "uyari_acilma_cm": 45,
        "uyari_kapanma_cm": 50,
        "uyari_suresi_sn": 3,
        "uyari_bekleme_sn": 60,
        "goz_arasi_mm_varsayilan": 63,
        "varsayilan_gorus_acisi": 60,
        "yumusatma": 0.2,
    },
    "mola_20_20_20": {
        "calisma_suresi_dk": 20,
        "mola_suresi_sn": 20,
        "bas_yonu_yontemi": "burun",
        "burun_esigi": 0.3,
        "yukari_esigi": 0.12,
        "yaw_esigi_derece": 25,
        "pitch_esigi_derece": 15,
        "uyari_tekrar_sn": 60,
        "demo_modu": False,
        "demo_calisma_sn": 30,
        "demo_mola_sn": 5,
    },
    "kayit": {"klasor": "logs", "aralik_sn": 60},
}


def _merge(base, override):
    result = dict(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _merge(result[key], value)
        else:
            result[key] = value
    return result


def load_config(path):
    data = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
    return _merge(DEFAULTS, data)
