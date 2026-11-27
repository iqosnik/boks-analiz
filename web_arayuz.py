"""Telefondan (aynı Wi-Fi) açılabilen web arayüzü.

Çalıştırma:  .venv/bin/streamlit run web_arayuz.py
Telefonda:   tarayıcıda http://<bilgisayarın IP adresi>:8501
"""
import tempfile
from pathlib import Path

import streamlit as st

from video_isle import videoyu_isle

st.set_page_config(page_title="Boks Analiz", page_icon="🥊", layout="centered")
st.title("🥊 Boks Analiz")
st.caption("Aşama 1: videodaki iskeleti çizme. Puanlama sonraki aşamalarda gelecek.")

st.markdown(
    "**Telefonda nasıl çekilir:** Kamera ayarlarından **60 FPS** seçin, telefonu sabitleyin, "
    "tüm vücudunuz kadrajda olsun. Aşağıdaki düğmeden videoyu seçin ya da doğrudan çekin."
)

model = st.radio("Model", ["full", "lite"], horizontal=True,
                 help="full: daha doğru, lite: daha hızlı")
dosya = st.file_uploader("Video yükle", type=["mp4", "mov", "m4v", "avi", "webm", "3gp"])

if dosya is not None:
    klasor = Path(tempfile.mkdtemp(prefix="boks_"))
    giris = klasor / ("giris" + Path(dosya.name).suffix.lower())
    giris.write_bytes(dosya.getbuffer())
    cikis = klasor / "iskelet.mp4"

    cubuk = st.progress(0.0, text="Video işleniyor...")
    try:
        bilgi = videoyu_isle(giris, cikis, model=model,
                             ilerleme=lambda o: cubuk.progress(o, text=f"Video işleniyor... %{o*100:.0f}"))
    except ValueError as e:
        cubuk.empty()
        st.error(str(e))
        st.stop()
    cubuk.progress(1.0, text="Bitti")

    a, b, c = st.columns(3)
    a.metric("Video FPS", f"{bilgi['fps']:.0f}")
    b.metric("Süre", f"{bilgi['sure_sn']:.1f} sn")
    c.metric("İskelet bulunan kare", f"%{bilgi['iskelet_orani']*100:.0f}")
    if bilgi["fps"] < 59:
        st.warning(f"Bu video {bilgi['fps']:.0f} FPS. Hızlı yumruklar için telefonda 60 FPS seçin.")
    if bilgi["iskelet_orani"] < 0.8:
        st.warning("Karelerin çoğunda iskelet bulunamadı. Daha uzaktan, iyi ışıkta ve tüm vücut görünecek şekilde çekin.")
    st.caption(f"Çözünürlük {bilgi['boyut']}, {bilgi['kare']} kare, işleme hızı {bilgi['islem_fps']:.0f} kare/sn")

    st.video(str(cikis))
    st.download_button("İskeletli videoyu indir", cikis.read_bytes(),
                       file_name="iskelet.mp4", mime="video/mp4")
