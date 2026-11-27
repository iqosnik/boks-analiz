"""Bir video dosyasını kare kare işler, iskeleti çizer ve tarayıcıda oynayan yeni bir video yazar."""
from pathlib import Path
import time

import cv2
import imageio_ffmpeg
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

from kamera_iskelet import MODELLER, iskelet_ciz

EN_UZUN_KENAR = 1280  # çıktı videosu bundan büyükse küçültülür (hız için)


def videoyu_isle(giris, cikis, model="full", ilerleme=None):
    """giris videosunu işler, iskeletli videoyu cikis yoluna yazar, özet bilgileri döndürür.

    ilerleme: (oran 0-1) alan bir fonksiyon; arayüzdeki ilerleme çubuğu için.
    """
    cap = cv2.VideoCapture(str(giris))
    if not cap.isOpened():
        raise ValueError("Video açılamadı. MP4 veya MOV dosyası deneyin.")

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    toplam = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    secenek = vision.PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(MODELLER / f"pose_landmarker_{model}.task")),
        running_mode=vision.RunningMode.VIDEO,
        num_poses=1,
    )
    yazici = None
    islenen = bulunan = 0
    son_zaman_ms = -1
    t0 = time.perf_counter()
    with vision.PoseLandmarker.create_from_options(secenek) as tespit:
        while True:
            ok, kare = cap.read()
            if not ok:
                break
            if yazici is None:
                # İlk kareye göre çıktı boyutu (telefon videoları dik olabilir)
                kh, kw = kare.shape[:2]
                olcek = min(1.0, EN_UZUN_KENAR / max(kh, kw))
                cw, ch = int(kw * olcek) // 2 * 2, int(kh * olcek) // 2 * 2
                yazici = imageio_ffmpeg.write_frames(
                    str(cikis), (cw, ch), fps=fps, codec="libx264", pix_fmt_in="rgb24",
                    pix_fmt_out="yuv420p", macro_block_size=1, quality=6,
                )
                yazici.send(None)
            kare = cv2.resize(kare, (cw, ch))

            zaman_ms = max(int(cap.get(cv2.CAP_PROP_POS_MSEC)), son_zaman_ms + 1)
            son_zaman_ms = zaman_ms
            rgb = cv2.cvtColor(kare, cv2.COLOR_BGR2RGB)
            sonuc = tespit.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), zaman_ms)
            if sonuc.pose_landmarks:
                iskelet_ciz(kare, sonuc.pose_landmarks[0])
                bulunan += 1
            islenen += 1
            yazici.send(cv2.cvtColor(kare, cv2.COLOR_BGR2RGB))
            if ilerleme and islenen % 10 == 0:
                ilerleme(min(islenen / toplam, 1.0))

    cap.release()
    if yazici is not None:
        yazici.close()
    if islenen == 0:
        raise ValueError("Videodan hiç kare okunamadı.")
    sure = time.perf_counter() - t0
    return {
        "fps": fps,
        "boyut": f"{w}x{h}",
        "kare": islenen,
        "sure_sn": islenen / fps,
        "iskelet_orani": bulunan / islenen,
        "islem_fps": islenen / sure,
    }
