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
    },
    "mesafe": {
        "yontem": "iris",
        "iris_cap_mm": 11.7,
        "kalibrasyon_cm": 50,
        "uyari_acilma_cm": 45,
        "uyari_kapanma_cm": 50,
        "uyari_suresi_sn": 3,
    },
    "mola_20_20_20": {
        "calisma_suresi_dk": 20,
        "mola_suresi_sn": 20,
        "bas_yonu_yontemi": "burun",
        "demo_modu": False,
    },
    "kayit": {"klasor": "logs"},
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
