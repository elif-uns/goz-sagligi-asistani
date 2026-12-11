# 👁️ Ekran Başı Göz Sağlığı Asistanı

Web kamerasıyla bilgisayar başındaki kullanıcının **göz kırpma sıklığını**,
**ekran mesafesini** ve **mola alışkanlıklarını** takip eden, gerektiğinde
uyarı veren bir görüntü çözümleme uygulaması.

> Elif Yaşar Ünsal · Aralık 2026

🔒 **Gizlilik:** Kamera görüntüleri hiçbir zaman kaydedilmez. Her kare bilgisayarda
anlık olarak işlenir; yalnızca dakikalık sayısal özetler yerel olarak saklanır ve
GitHub'a gönderilmez.

---

## İçindekiler
1. [Neden?](#-neden)
2. [Özellikler](#-özellikler)
3. [Kurulum](#-kurulum)
4. [Kullanım](#-kullanım)
5. [Nasıl Çalışır?](#-nasıl-çalışır)
6. [Sonuçlar](#-sonuçlar)
7. [Geliştirme Süreci ve Karşılaşılan Sorunlar](#️-geliştirme-süreci-ve-karşılaşılan-sorunlar)
8. [Proje Yapısı](#️-proje-yapısı)
9. [Benzer Çalışmalar](#-benzer-çalışmalar)
10. [Sınırlamalar](#️-sınırlamalar)
11. [Kaynaklar](#-kaynaklar)

---

## 📌 Neden?

Ekrana odaklandığımızda farkında olmadan göz sağlığımızı zorlayan üç alışkanlık edinebiliriz:

- **Daha az göz kırpmak:** Dinlenirken dakikada yaklaşık 15–20 kez göz kırparız; ekrana odaklanınca
  bu sayı belirgin şekilde düşer ve göz kuruluğuna yol açabilir.
- **Ekrana fazla yaklaşmak:** Ekranın kol boyu mesafede, yaklaşık 50–70 cm uzakta olması önerilir.
- **Mola vermeden çalışmak:** 20-20-20 kuralına göre her 20 dakikada bir, 20 feet (≈ 6 m) uzağa
  20 saniye bakılmalıdır.

Bu proje, ek donanım gerektirmeden yalnızca bir web kamerasıyla bu alışkanlıkları ölçer ve kullanıcıyı uyarır.

---

## ✨ Özellikler

| Modül | Ne yapar? | Kullanılan yöntemler |
|---|---|---|
| 👁️ **Göz kırpma sayacı** | Dakikadaki kırpma sayısını ölçer, dakikada 8'in altına düşerse uyarır | Göz açıklık oranı (EAR) ve klasik yöntem (Haar Cascade + göz merkezi koyuluk oranı) |
| 📏 **Ekran mesafesi** | Ekrana olan uzaklığı ölçer, 45 cm'den yakında 3 saniye kalınca uyarır | İğne deliği kamera modeli; iris çapı ve gözler arası mesafe |
| 🧭 **Baş yönü** | Kullanıcının ekrana mı, başka yere mi baktığını bulur | Burun konumu oranı ve solvePnP ile 3B baş açısı |
| ⏱️ **20-20-20 hatırlatıcısı** | 20 dakikada bir mola hatırlatır, gerçekten 20 saniye uzağa bakılıp bakılmadığını kontrol eder | Dört durumlu durum makinesi |
| 📈 **Sinyal grafiği** | EAR ve klasik yöntemin son 10 saniyesini eşikleriyle birlikte canlı çizer | OpenCV ile gerçek zamanlı çizim |
| 🗂️ **Kayıt, rapor ve panel** | Dakikalık kayıt, günlük rapor grafiği, göz sağlığı puanı ve tarayıcıda etkileşimli panel | CSV, Pandas, Matplotlib, Streamlit |

Proje boyunca her işlem için **birden fazla yöntem** uygulanmış ve sonuçlar sayısal olarak karşılaştırılmıştır.

---

## 🚀 Kurulum

Python 3.11 ve Anaconda ile:

```bash
git clone https://github.com/elif-uns/goz-sagligi-asistani.git
cd goz-sagligi-asistani
conda create -n goz python=3.11 -y
conda activate goz
pip install -r requirements.txt
python main.py
```

- Yüz noktası modeli `models/face_landmarker.task` dosyasıdır (MediaPipe Face Landmarker) ve repoda bulunur.
- Kütüphane sürümleri `requirements.txt` dosyasında sabitlenmiştir. Özellikle **MediaPipe 0.10.21**
  kullanılması önemlidir (bkz. Karşılaşılan Sorunlar).
- Bütün eşikler ve süreler `config.yaml` dosyasından değiştirilebilir.

---

## 🎮 Kullanım

1. `python main.py` ile programı açın. İlk 5 saniye **kalibrasyon** yapılır: gözleriniz açık, düz ekrana bakın.
2. Mesafe ölçümünü kendi kameranıza göre ayarlamak için bir kez **mesafe kalibrasyonu** yapın:
   gözleriniz kameradan tam 50 cm uzaktayken `k` tuşuna basın. Kalibrasyon `logs/kalibrasyon.json`
   dosyasına kaydedilir ve sonraki açılışlarda tekrar kullanılır.

Ekranın solunda kamera görüntüsü, sağında üç bölümlü bilgi paneli bulunur:
**[GÖZ KIRPMA]**, **[MESAFE]** ve **[20-20-20]**. Uyarılar görüntünün altında renkli bantlar olarak görünür.

| Tuş | İşlev |
|---|---|
| `c` | Göz ve baş duruşu kalibrasyonunu yeniden yap |
| `k` | Mesafe kalibrasyonu (50 cm uzaktayken) |
| `d` | Sinyal grafiğini ve klasik yöntemin göz kutularını göster/gizle |
| `m` | Uyarıları veren kırpma yöntemini değiştir (EAR / Klasik) |
| `r` | Günlük raporu oluştur ve aç |
| `q` | Çıkış |

**Sunum için demo modu:** `config.yaml` dosyasında `demo_modu: true` yapılırsa 20-20-20 hatırlatıcısının
süreleri 30 saniye çalışma / 5 saniye mola olur.

### Kayıt, rapor ve panel

Program çalışırken her dakika bir özet satırı `logs/kullanim_<tarih>.csv`, uyarılar ve molalar ise
`logs/olaylar_<tarih>.csv` dosyasına yazılır.

```bash
python rapor.py                      # Bugünün raporu (logs/raporlar/ klasörüne kaydedilir)
python rapor.py --tarih 2026-12-11   # Belirli bir günün raporu
python rapor.py --liste              # Kaydı olan günler
streamlit run panel.py               # Tarayıcıda etkileşimli panel
```

Panelde göz sağlığı puanı, ekran süresi, kırpma hızı ve mesafe kartları; zaman grafikleri;
EAR ile klasik yöntemin karşılaştırması; olay listesi ve ham veri bulunur.

**Göz sağlığı puanı** = 100 × (1 − 0,4 × düşük kırpma oranı − 0,3 × yakın oturma oranı − 0,3 × kaçırılan mola oranı)

---

## 🧠 Nasıl Çalışır?

```
Kamera ─┬─ MediaPipe yüz noktaları ─┬─ Göz açıklık oranı (EAR) ────── Kırpma algılama ──┐
        │                           ├─ İris çapı + pinhole modeli ─── Ekran mesafesi ───┤
        │                           └─ Burun oranı / solvePnP ─────── Baş yönü → 20-20-20 ┼─ Uyarılar
        └─ Haar Cascade → histogram eşitleme → göz merkezi koyuluğu → Kırpma algılama ─┘
                                                                                       └─ Kayıt → Rapor / Panel
```

### 1. Göz kırpma: EAR yöntemi

MediaPipe Face Landmarker yüzde 478 nokta bulur. Her gözden altı noktayla **göz açıklık oranı**
(Soukupová ve Čech, 2016) hesaplanır:

```
EAR = ( |p2 − p6| + |p3 − p5| ) / ( 2 · |p1 − p4| )
```

Pay göz kapakları arasındaki dikey açıklık, payda gözün genişliğidir. Oran olduğu için kameraya olan
uzaklıktan bağımsızdır; göz kapandığında hızla sıfıra yaklaşır.

- **Kişiye özel kalibrasyon:** İlk 5 saniyede açık gözün EAR değeri (75. yüzdelik) ölçülür; eşik bunun %72'sidir.
- **Uyarlanabilir eşik:** Eşik, son 3 saniyedeki açık göz değerine göre sürekli güncellenir. Böylece baş
  dönünce EAR yükselse bile kırpmalar kaçırılmaz.
- **Tek göz modu ve baş dönüklük kontrolü:** Baş dönükse kameraya yakın göz kullanılır; çok dönükse ölçüm durdurulur.
- **Kırpma kararı:** 0,06–0,4 saniye süren kapanma kırpma, daha uzunu "uzun kapanma" sayılır.
- **Kırpma hızı:** Son 60 saniyedeki kırpmalar kayan bir pencerede sayılır.

### 2. Göz kırpma: klasik yöntem

Hiçbir yapay zekâ modeli kullanmadan, yalnızca klasik görüntü işleme teknikleriyle çalışır. EAR ile
**aynı kareler üzerinde aynı anda** çalıştığı için iki yöntem adil biçimde karşılaştırılabilir:

1. Gri tonlama ve **Haar Cascade (Viola–Jones)** ile yüz ve göz bölgelerinin bulunması
2. Yüz bölgesine **histogram eşitleme**
3. Göz kutusunun orta kısmının (göz bebeği ve iris) **Gauss bulanıklaştırma** sonrası ortalama parlaklığı
4. Bunun yanak derisinin parlaklığıyla karşılaştırılması:
   `koyuluk = (deri seviyesi − göz merkezi ortalaması) / deri seviyesi`

Göz açıkken merkezde koyu iris bulunur ve oran yüksektir; göz kapanınca yerini deri rengindeki göz kapağı alır
ve oran düşer. Göz kapalıyken Haar gözü bulamadığı için göz kutusunun son bilinen konumu kullanılır.

### 3. Ekran mesafesi

**İğne deliği (pinhole) kamera modeli:**

```
Uzaklık = (Gerçek boyut × Odak uzaklığı) / Görüntüdeki boyut
```

- **İris yöntemi:** İnsan irisinin çapı yaklaşık 11,7 mm'dir ve kişiden kişiye çok az değişir.
  İrisin görüntüdeki çapı MediaPipe'ın iris noktalarından ölçülür.
- **Göz arası yöntemi:** İki iris merkezi arasındaki mesafe; kullanıcının gerçek değeri kalibrasyonda hesaplanır.
- **Kalibrasyon:** 50 cm'de `k` tuşuna basılınca kameranın odak uzaklığı formülden geri hesaplanır.
  Kalibrasyon yokken 60°'lik görüş açısından tahmin edilir.
- **Yumuşatma ve histerezis:** Ölçümler üstel hareketli ortalamayla yumuşatılır. Uyarı 45 cm'nin altında
  3 saniye kalınca açılır, 50 cm'nin üstüne çıkınca kapanır.

### 4. Baş yönü

- **Burun oranı yöntemi:** Burun ucunun gözlerin dış köşeleri arasındaki yatay konumu (yana dönüklük) ve
  göz hizası ile çene arasındaki dikey konumu (yukarı-aşağı eğim).
- **solvePnP yöntemi:** Genel bir 3B yüz modelinin altı noktası (burun, çene, göz ve ağız köşeleri)
  görüntüdeki noktalarla eşleştirilir; `cv2.solvePnP`, `cv2.Rodrigues` ve `cv2.RQDecomp3x3` ile baş açıları
  derece cinsinden bulunur.
- Kalibrasyonda başın normal duruşu kaydedilir; yana ya da yukarı belirgin sapma ve yüzün görünmemesi
  "ekrandan uzakta" sayılır. **Aşağı bakmak (klavye, telefon) mola sayılmaz**, çünkü kuralın amacı uzağa bakmaktır.

### 5. 20-20-20 hatırlatıcısı

| Durum | Ne oluyor? | Geçiş |
|---|---|---|
| Çalışma | Ekrana bakılan süre sayılır | 20 dk dolunca → Uyarı; kendiliğinden 20 sn uzağa bakılırsa süre sıfırlanır |
| Uyarı | Turuncu bant ve ses | Uzağa bakılınca → Mola |
| Mola | Geri sayım | 20 sn dolunca → Tamamlandı; erken dönülürse → Uyarı (yarıda kalan mola) |
| Tamamlandı | Teşekkür mesajı, süre sıfırlanır | 3 sn sonra → Çalışma |

Mola uyarısında açılır pencere kullanılmaz; pencereyi kapatmak için ekrana bakmak gerekirdi.

---

## 📊 Sonuçlar

### Ekran mesafesi doğruluğu

Mezurayla, 50 cm'de kalibrasyon yapıldıktan sonra ölçülmüştür:

| Gerçek mesafe | İris yöntemi | Göz arası yöntemi |
|---|---|---|
| 30 cm | 30 cm | 30 cm |
| 40 cm | 40 cm | 43 cm |
| 50 cm (kalibrasyon) | 50 cm | 50 cm |
| 60 cm | 60 cm | 60–62 cm |

İris yöntemi ölçülen bütün mesafelerde gerçek değerle aynı sonucu verdi; göz arası yöntemi en fazla 3 cm saptı.
Bu nedenle uyarıları iris yöntemi vermektedir.

### Göz kırpma: EAR ve klasik yöntem

| Oturum | EAR | Klasik | Not |
|---|---|---|---|
| 9 Aralık testi | 32 | 34 | Klasik yöntemin eşik ayarından sonra |
| 11 Aralık kullanım kaydı (~4,5 dk) | 98 | 80 | Klasik yöntem %18 daha az saydı |

Sinyal grafiğinde kırpmalar EAR'da keskin düşüşler, klasik yöntemde daha küçük çentikler olarak görülür.
Kullanıcı gözlerini kısınca ya da aşağı bakınca EAR bunu doğru şekilde kırpma saymazken, klasik yöntem
yanlış "kapanmalar" algılayabilmektedir. **Klasik yöntem ışığa, gölgeye ve bakış yönüne karşı daha hassastır.**

### Fonksiyonel testler

| Test | Sonuç |
|---|---|
| Kırpma sayımı (önden, 10 kırpma) | Doğru sayıldı |
| Uzun kapanma ile kırpma ayrımı | Doğru ayırt edildi |
| Düşük kırpma uyarısı | Dakikada 3 kırpmada uyarı verildi |
| Hafif yandan bakarken kırpma | Uyarlanabilir eşikten sonra sayıldı |
| Mesafe uyarısı | 45 cm'nin altında uyarı, 50 cm'nin üstünde kapanma |
| 20-20-20 (demo modu) | Uyarı, geri sayım, tamamlanan ve yarıda kalan mola doğru çalıştı |
| Rapor ve panel | Kayıtlardan rapor ve panel doğru oluşturuldu |

> 🔜 Göz kırpma doğruluğunun elle sayılan gerçek kırpmalarla karşılaştırılması (precision, recall, F1) ve
> mesafe ölçümünün sabit baş konumuyla tekrarlanması **doğrulama deneyleri** aşamasında eklenecektir.

---

## 🛠️ Geliştirme Süreci ve Karşılaşılan Sorunlar

| Tarih | Commit | İçerik |
|---|---|---|
| 5 Aralık | `a280776` | Proje yapısı, ayar dosyası, EAR hesaplama |
| 6 Aralık | `8294d9a` | Modüler yapı, göz kırpma algılama, kalibrasyon, uyarlanabilir eşik, uyarı |
| 10 Aralık | `a208800` | Klasik yöntem, sinyal grafiği, ekran mesafesi, baş yönü, 20-20-20 hatırlatıcısı |
| 11 Aralık | — | Kullanım kaydı, günlük rapor, Streamlit panosu, test düzeltmeleri |

**Karşılaşılan sorunlar ve çözümleri:**

- **Yandan bakınca kırpmaların kaçırılması:** Baş dönünce gözün yatay genişliği görüntüde kısalır ve EAR yükselir;
  sabit eşik işe yaramaz. → Uyarlanabilir eşik, tek göz modu, baş dönüklük kontrolü ve süreye dayalı kırpma kuralı.
- **Windows'un MediaPipe'ı engellemesi:** Windows'un Akıllı Uygulama Denetimi, yeni MediaPipe sürümlerinin
  DLL dosyasını engelledi (`WinError 4551`). Güvenlik ayarını kapatmak yerine engellenmeyen **MediaPipe 0.10.21**
  kullanıldı; NumPy, Protobuf, OpenCV, Pandas ve Streamlit sürümleri buna uyumlu olacak şekilde sabitlendi.
- **Klasik yöntemin ilk sürümünün başarısız olması:** Göz bölgesindeki "çok koyu" piksellerin sayılması, güçlü
  tepe ışığında aşırı gürültülü sonuç verdi. → Göz merkezinin ortalama koyuluğunun yanak derisiyle karşılaştırılması
  ve eşiğin bu yönteme göre ayarlanması.
- **Baş duruşu kalibrasyonu:** Kalibrasyon sırasında baş başka yöne dönükse düz bakış "yana bakıyor" sanıldı.
  → Panele "baş sapması" göstergesi eklendi; yukarı bakma sınırı gerçek ölçümlere göre ayarlandı.
- **Mesafe uyarısının erken gelmesi:** Nedenin hatalı kalibrasyon olduğu mezurayla gösterildi; kalibrasyon
  mezurayla yenilendi.

---

## 🗂️ Proje Yapısı

```
goz-sagligi-asistani/
├── main.py               Ana program
├── rapor.py              Günlük rapor oluşturma
├── panel.py              Streamlit panosu
├── config.yaml           Ayarlar
├── requirements.txt      Kütüphaneler
├── models/
│   └── face_landmarker.task
└── src/
    ├── config.py         Ayar dosyasını okuma
    ├── camera.py         Kamerayı açma
    ├── face_landmarks.py MediaPipe yüz noktaları
    ├── blink.py          EAR, kalibrasyon, kırpma algılama
    ├── classical.py      Klasik yöntem (Haar + koyuluk oranı)
    ├── distance.py       Ekran mesafesi
    ├── head_pose.py      Baş yönü
    ├── break_timer.py    20-20-20 durum makinesi
    ├── alerts.py         Uyarı penceresi, ses, bantlar
    ├── ui.py             Bilgi paneli ve sinyal grafiği
    ├── logger.py         Dakikalık kayıt
    └── report.py         Özet, puan ve rapor grafiği
```

---

## 🔍 Benzer Çalışmalar

- **BlinkEasy**, **SightKick**, **iBlink** gibi web kamerasıyla göz kırpmayı izleyen ticari uygulamalar
- iPhone ve iPad'deki **Ekran Mesafesi** özelliği (özel TrueDepth derinlik kamerası kullanır)
- GitHub'daki çeşitli açık kaynak göz kırpma ve 20-20-20 projeleri

**Bu projenin farkı:** Üç modülü tek uygulamada birleştirmesi; ekran mesafesini derinlik sensörü olmadan sıradan bir
web kamerasıyla ölçmesi; 20-20-20 kuralında kullanıcının gerçekten uzağa bakıp bakmadığını denetlemesi ve
her modülde farklı yöntemleri ölçülmüş sonuçlarla karşılaştırması.

---

## ⚠️ Sınırlamalar

- Tek kullanıcıyla ve kontrollü ortamda test edilmiştir.
- Klasik yöntem ışık ve gölgeye karşı hassastır.
- Kalın çerçeveli ya da yansıtıcı gözlükler göz noktalarını etkileyebilir; düşük ışıkta doğruluk düşer.
- Mesafe ölçümü kalibrasyonun doğruluğuna bağlıdır; ölçümler tek kişi tarafından yapıldığından 1–2 cm'lik hata payı olabilir.
- Bu uygulama **tıbbi bir cihaz değildir**; teşhis veya tedavi amacıyla kullanılamaz.

---

## 📚 Kaynaklar

- Soukupová, T., & Čech, J. (2016). *Real-Time Eye Blink Detection using Facial Landmarks.* 21st Computer Vision Winter Workshop.
- Viola, P., & Jones, M. (2001). *Rapid Object Detection using a Boosted Cascade of Simple Features.* CVPR.
- MediaPipe Face Landmarker dokümantasyonu
- OpenCV dokümantasyonu: Haar Cascade, solvePnP, Rodrigues, RQDecomp3x3
- Streamlit dokümantasyonu
