# 👁️ Ekran Başı Göz Sağlığı Asistanı

Web kamerasıyla bilgisayar başındaki kullanıcının göz kırpma sıklığını,
ekran mesafesini ve mola alışkanlıklarını takip eden, gerektiğinde uyarı
veren bir görüntü çözümleme uygulaması.

> Dijital Görüntü Çözümleme dersi final projesi

🔒 Kamera görüntüleri kaydedilmez; her şey bilgisayarda anlık işlenir.

## Durum
- [x] Yüz noktası tespiti ve göz açıklık oranı (EAR)
- [x] Göz kırpma algılama, kişiye özel kalibrasyon ve uyarı
- [ ] Klasik yöntem: Haar Cascade + koyu piksel oranı ile göz kırpma
- [ ] EAR canlı grafiği (hata ayıklama görünümü)
- [ ] Ekran mesafesi kestirimi (iris çapı ve gözler arası mesafe)
- [ ] Baş yönü tespiti (burun oranı ve solvePnP)
- [ ] 20-20-20 hatırlatıcısı ve sunum için demo modu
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

| Tuş | İşlev |
|---|---|
| `c` | Kalibrasyonu yeniden yap |
| `q` | Çıkış |
