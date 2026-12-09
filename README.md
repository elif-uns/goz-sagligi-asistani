# 👁️ Ekran Başı Göz Sağlığı Asistanı

Web kamerasıyla bilgisayar başındaki kullanıcının göz kırpma sıklığını,
ekran mesafesini ve mola alışkanlıklarını takip eden, gerektiğinde uyarı
veren bir görüntü çözümleme uygulaması.

> Dijital Görüntü Çözümleme dersi final projesi

🔒 Kamera görüntüleri kaydedilmez; her şey bilgisayarda anlık işlenir.

## Durum
- [x] Yüz noktası tespiti ve göz açıklık oranı (EAR)
- [x] Göz kırpma algılama, kişiye özel kalibrasyon ve uyarı
- [x] Klasik yöntem: Haar Cascade + koyu piksel oranı ile göz kırpma
- [x] EAR canlı grafiği (hata ayıklama görünümü)
- [x] Ekran mesafesi kestirimi (iris çapı ve gözler arası mesafe)
- [x] Baş yönü tespiti (burun oranı ve solvePnP)
- [x] 20-20-20 hatırlatıcısı ve sunum için demo modu
- [ ] Kullanım kaydı, günlük rapor ve Streamlit panosu
- [ ] Doğrulama deneyleri ve sonuç tabloları

## Kurulum

```bash
conda create -n goz python=3.11 -y
conda activate goz
pip install -r requirements.txt
python main.py
```

Yüz noktası modeli `models/face_landmarker.task` dosyasıdır
(MediaPipe Face Landmarker).

Ayarlar `config.yaml` dosyasından değiştirilebilir.

## Kullanım

Program açıldığında 5 saniyelik kalibrasyon yapılır: bu sürede gözlerinizi
açık tutup ekrana bakın.

Ekran mesafesini doğru ölçmek için bir kez mesafe kalibrasyonu yapın:
ekrandan 50 cm uzağa oturup `k` tuşuna basın. Kalibrasyon `logs/kalibrasyon.json`
dosyasına kaydedilir ve sonraki açılışlarda tekrar kullanılır.

| Tuş | İşlev |
|---|---|
| `c` | Göz ve baş pozisyonu kalibrasyonunu yeniden yap |
| `k` | Mesafe kalibrasyonu (50 cm uzaktayken) |
| `d` | Sinyal grafiğini ve klasik yöntemin göz bölgelerini göster/gizle |
| `m` | Aktif göz kırpma yöntemini değiştir (EAR / Klasik) |
| `q` | Çıkış |

Sunumda 20-20-20 hatırlatıcısını hızlı göstermek için `config.yaml` dosyasında
`demo_modu: true` yapın: çalışma süresi 30 saniyeye, mola süresi 5 saniyeye iner.
