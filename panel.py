import base64
import io
import os

import altair as alt
import matplotlib.pyplot as plt
import streamlit as st

from src.config import load_config
from src.report import available_dates, build_figure, load_day, summarize

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EVENT_NAMES = {
    "kirpma_uyarisi": "Düşük kırpma uyarısı",
    "mesafe_uyarisi": "Yakınlık uyarısı",
    "mola_uyarisi": "Mola uyarısı",
    "mola_tamam": "Mola tamamlandı",
    "mola_yarida": "Mola yarıda kaldı",
    "dogal_mola": "Kendiliğinden mola",
    "kalibrasyon": "Göz kalibrasyonu",
    "mesafe_kalibrasyonu": "Mesafe kalibrasyonu",
    "yontem_degisti": "Kırpma yöntemi değişti",
    "oturum_basladi": "Oturum başladı",
    "oturum_bitti": "Oturum bitti",
}

COUNTED_EVENT_KEYS = ["kirpma_uyarisi", "mesafe_uyarisi", "mola_uyarisi", "mola_tamam", "mola_yarida", "dogal_mola"]

st.set_page_config(page_title="Göz Sağlığı Paneli", page_icon="👁️", layout="wide")
config = load_config(os.path.join(BASE_DIR, "config.yaml"))
log_dir = os.path.join(BASE_DIR, config["kayit"]["klasor"])

st.title("👁️ Göz Sağlığı Paneli")
st.caption("Web kamerasıyla ölçülen göz kırpma, ekran mesafesi ve mola istatistikleri. "
           "Görüntü kaydedilmez; yalnızca dakikalık sayısal özetler saklanır.")

dates = available_dates(log_dir)
if not dates:
    st.info("Henüz kayıt yok. Önce `python main.py` ile uygulamayı birkaç dakika kullanın.")
    st.stop()

with st.sidebar:
    st.header("Ayarlar")
    date_text = st.selectbox("Tarih", list(reversed(dates)))
    st.button("Yenile")

usage, events = load_day(log_dir, date_text)
summary = summarize(usage, config)
if summary is None:
    st.warning("Bu tarih için kayıt yok.")
    st.stop()

rate = summary["ort_kirpma_hizi"]
distance = summary["ort_mesafe_cm"]
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Göz sağlığı puanı", f"{summary['puan']:.0f} / 100")
c2.metric("Ekran süresi", f"{summary['ekran_dk']:.0f} dk")
c3.metric("Ort. kırpma hızı", f"{rate:.1f} / dk" if rate is not None else "-",
          help=f"Normal: 15–20 / dk. Uyarı sınırı: {config['goz_kirpma']['uyari_esigi_dk']} / dk")
c4.metric("Ort. ekran mesafesi", f"{distance:.0f} cm" if distance is not None else "-",
          help=f"Yakınlık sınırı: {config['mesafe']['uyari_acilma_cm']} cm")
c5.metric("Tamamlanan mola", f"{summary['mola_tamam']}", help=f"Yarıda kalan: {summary['mola_yarida']}")

tab_charts, tab_compare, tab_events, tab_data = st.tabs(["Grafikler", "Yöntem karşılaştırması", "Olaylar", "Ham veri"])

with tab_charts:
    figure = build_figure(usage, summary, config, title=date_text)
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", dpi=110, bbox_inches="tight")
    plt.close(figure)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    st.markdown(f'<img src="data:image/png;base64,{encoded}" style="width:100%;border-radius:6px">',
                unsafe_allow_html=True)

with tab_compare:
    st.subheader("EAR ve klasik yöntemin saydığı kırpmalar")
    k1, k2, k3 = st.columns(3)
    k1.metric("EAR (MediaPipe)", summary["kirpma_ear"])
    k2.metric("Klasik (Haar)", summary["kirpma_klasik"])
    difference = summary["kirpma_klasik"] - summary["kirpma_ear"]
    k3.metric("Fark (Klasik − EAR)", difference)
    comparison = usage.set_index("zaman")[["kirpma_ear", "kirpma_klasik"]].rename(
        columns={"kirpma_ear": "EAR", "kirpma_klasik": "Klasik"})
    comparison.index = comparison.index.strftime("%H:%M:%S")
    comparison.index.name = "Saat"
    st.bar_chart(comparison, stack=False, x_label="Saat", y_label="Kırpma sayısı")
    st.caption("Her çubuk bir kayıt aralığında (varsayılan 1 dakika) sayılan kırpmaları gösterir.")

with tab_events:
    if events.empty:
        st.write("Bu gün için olay kaydı yok.")
    else:
        shown = events.copy().fillna("")
        counted = shown[shown["olay"].isin(COUNTED_EVENT_KEYS)]["olay"].map(lambda name: EVENT_NAMES.get(name, name))
        shown["olay"] = shown["olay"].map(lambda name: EVENT_NAMES.get(name, name))
        shown = shown.rename(columns={"zaman": "Zaman", "olay": "Olay", "aciklama": "Açıklama"})
        st.dataframe(shown, hide_index=True)
        if not counted.empty:
            st.subheader("Uyarı ve mola sayıları")
            counts = counted.value_counts().rename_axis("Olay").reset_index(name="Sayı")
            chart = alt.Chart(counts).mark_bar().encode(
                x=alt.X("Olay:N", sort="-y", axis=alt.Axis(labelAngle=0)),
                y=alt.Y("Sayı:Q", scale=alt.Scale(domainMin=0), axis=alt.Axis(tickMinStep=1)),
            )
            st.altair_chart(chart)

with tab_data:
    st.dataframe(usage, hide_index=True)
    st.download_button("CSV olarak indir", usage.to_csv(index=False).encode("utf-8-sig"),
                       file_name=f"kullanim_{date_text}.csv", mime="text/csv")

with st.expander("Göz sağlığı puanı nasıl hesaplanıyor?"):
    st.markdown(
        "Puan = 100 × (1 − 0,4 × **düşük kırpma oranı** − 0,3 × **yakın oturma oranı** − 0,3 × **kaçırılan mola oranı**)\n\n"
        f"- **Düşük kırpma oranı:** Kırpma hızının {config['goz_kirpma']['uyari_esigi_dk']}/dk altında olduğu dakikaların oranı "
        f"(bu gün: %{summary['dusuk_kirpma_orani'] * 100:.0f})\n"
        f"- **Yakın oturma oranı:** Ekrana {config['mesafe']['uyari_acilma_cm']} cm'den yakın geçen sürenin oranı "
        f"(bu gün: %{summary['yakin_orani'] * 100:.0f})\n"
        f"- **Kaçırılan mola oranı:** Tamamlanmayan mola uyarılarının oranı "
        f"({summary['mola_uyarisi']} uyarı, {summary['mola_tamam']} tamamlandı)"
    )
