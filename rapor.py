import argparse
import os

from src.config import load_config
from src.report import available_dates, create_report, open_file

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def main():
    parser = argparse.ArgumentParser(description="Günlük göz sağlığı raporu oluşturur.")
    parser.add_argument("--tarih", help="Rapor tarihi (YYYY-AA-GG). Verilmezse bugün.")
    parser.add_argument("--liste", action="store_true", help="Kaydı olan tarihleri listeler.")
    args = parser.parse_args()

    config = load_config(os.path.join(BASE_DIR, "config.yaml"))
    log_dir = os.path.join(BASE_DIR, config["kayit"]["klasor"])

    if args.liste:
        dates = available_dates(log_dir)
        print("\n".join(dates) if dates else "Henüz kayıt yok.")
        return

    path, summary = create_report(log_dir, config, args.tarih)
    if path is None:
        print("Bu tarih için kayıt bulunamadı. Önce python main.py ile uygulamayı bir süre kullanın.")
        return

    rate = summary["ort_kirpma_hizi"]
    distance = summary["ort_mesafe_cm"]
    print(f"Rapor kaydedildi: {path}")
    print(f"Göz sağlığı puanı : {summary['puan']:.0f}/100")
    print(f"Ekran süresi      : {summary['ekran_dk']:.1f} dk")
    print(f"Ort. kırpma hızı  : {rate:.1f} /dk" if rate is not None else "Ort. kırpma hızı  : -")
    print(f"Ort. mesafe       : {distance:.0f} cm" if distance is not None else "Ort. mesafe       : -")
    print(f"Yakın oturma      : %{summary['yakin_orani'] * 100:.0f}")
    print(f"Molalar           : {summary['mola_tamam']} tamamlandı, {summary['mola_yarida']} yarıda kaldı")
    open_file(path)


if __name__ == "__main__":
    main()
