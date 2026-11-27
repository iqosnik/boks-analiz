# Boks Analiz

Kamerayla jab ve cross tekniğini ölçmeyi hedefleyen, iskelet tespitine dayalı uygulama.

## Telefonda canlı analiz (mobil/)
Tüm işlem telefonun tarayıcısında yapılır (MediaPipe Pose, JavaScript + WebAssembly).
Görüntü hiçbir yere gönderilmez. Kurulum gerekmez; sayfayı açıp "Başla"ya basmak yeterli.

Yayınlanan sürüm: https://iqosnik.github.io/boks-analiz

Yerelde test:

    python3 mobil/sunucu.py --http          # bilgisayarda: http://localhost:8000
    python3 mobil/sunucu.py --wifi          # aynı ağdaki telefondan: http://<bilgisayar IP>:8000

Kamera yerine video ile test: `http://localhost:8000/?video=dosya.mp4` (dosya mobil/ içinde olmalı).

Not: Tarayıcılar kamerayı yalnızca HTTPS ya da localhost üzerinde açar. Ağdan http ile
denemek için telefonda Chrome'da `chrome://flags/#unsafely-treat-insecure-origin-as-secure`
ayarına sunucu adresi eklenmelidir.

Güncellemeyi yayınlamak için (commit sonrası):

    ./yayinla.sh

## Bilgisayar sürümü (Python)
Kurulum:

    python3 -m venv .venv
    .venv/bin/pip install -r requirements.txt

Kamerada iskelet:

    .venv/bin/python kamera_iskelet.py                 # canlı kamera, çıkış: q
    .venv/bin/python kamera_iskelet.py --kamera 1      # başka kamera
    .venv/bin/python kamera_iskelet.py --video a.mp4   # video dosyası
    .venv/bin/python kamera_iskelet.py --model lite    # daha hızlı model

Video yükleme arayüzü (Streamlit):

    .venv/bin/streamlit run web_arayuz.py              # http://localhost:8501

## Modeller
`models/` ve `mobil/models/`: MediaPipe Pose Landmarker (full ve lite).
