"""Aşama 1: Kameradan ya da videodan görüntü alır, MediaPipe ile vücut iskeletini çizer.

Çalıştırma:  .venv/bin/python kamera_iskelet.py
Çıkış:       pencere açıkken 'q' tuşu
Video ile:   .venv/bin/python kamera_iskelet.py --video dosya.mp4
Hızlı model: .venv/bin/python kamera_iskelet.py --model lite

Ekrandaki iki sayı:
  Kamera FPS -> kaynaktan saniyede gelen kare sayısı
  Islem FPS  -> programın saniyede işleyebildiği kare sayısı
"""
import argparse
import time
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

MODELLER = Path(__file__).parent / "models"
BAGLANTILAR = vision.PoseLandmarksConnections.POSE_LANDMARKS
HEDEF_FPS = 60


def iskelet_ciz(kare, noktalar):
    """Eklem noktalarını ve aralarındaki çizgileri karenin üzerine çizer."""
    h, w = kare.shape[:2]
    piksel = [(int(n.x * w), int(n.y * h)) for n in noktalar]
    for b in BAGLANTILAR:
        if noktalar[b.start].visibility > 0.5 and noktalar[b.end].visibility > 0.5:
            cv2.line(kare, piksel[b.start], piksel[b.end], (255, 255, 255), 2)
    for n, p in zip(noktalar, piksel):
        if n.visibility > 0.5:
            cv2.circle(kare, p, 4, (0, 200, 255), -1)


def kamera_ac(numara, genislik, yukseklik):
    """Kamerayı 60 FPS isteyerek açar. MJPG formatı çoğu webcam'de daha yüksek FPS verir."""
    cap = cv2.VideoCapture(numara, cv2.CAP_V4L2)
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, genislik)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, yukseklik)
    cap.set(cv2.CAP_PROP_FPS, HEDEF_FPS)
    return cap


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kamera", type=int, default=0, help="kamera numarası (0, 1...)")
    ap.add_argument("--video", help="kamera yerine video dosyası (ör. telefonla 60 FPS çekilmiş)")
    ap.add_argument("--model", choices=["full", "lite"], default="full",
                    help="full: daha doğru, lite: daha hızlı")
    ap.add_argument("--genislik", type=int, default=640)
    ap.add_argument("--yukseklik", type=int, default=480)
    args = ap.parse_args()

    if args.video:
        cap = cv2.VideoCapture(args.video)
        kaynak = args.video
    else:
        cap = kamera_ac(args.kamera, args.genislik, args.yukseklik)
        kaynak = f"kamera {args.kamera}"
    if not cap.isOpened():
        print(f"Kaynak açılamadı: {kaynak}. Kamera için --kamera 1 deneyin.")
        return

    bildirilen = cap.get(cv2.CAP_PROP_FPS)
    print(f"{kaynak}: {int(cap.get(3))}x{int(cap.get(4))}, bildirilen FPS: {bildirilen:.0f}")
    if bildirilen < HEDEF_FPS:
        print(f"UYARI: Bu kaynak {HEDEF_FPS} FPS vermiyor. 60 FPS için 60 FPS destekli bir "
              "webcam ya da telefonla 60 FPS çekilmiş video (--video) kullanın.")

    secenek = vision.PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(MODELLER / f"pose_landmarker_{args.model}.task")),
        running_mode=vision.RunningMode.VIDEO,
        num_poses=1,
    )
    with vision.PoseLandmarker.create_from_options(secenek) as tespit:
        baslangic = time.time()
        onceki_kare_zamani = baslangic
        kamera_fps = islem_fps = 0.0
        son_zaman_ms = -1
        while True:
            ok, kare = cap.read()
            if not ok:
                break
            simdi = time.time()

            if args.video:
                # Videoda zaman, dosyanın kendi zaman damgasından gelir (her kare işlenir).
                zaman_ms = int(cap.get(cv2.CAP_PROP_POS_MSEC))
                kamera_fps = bildirilen
            else:
                kare = cv2.flip(kare, 1)  # ayna görüntüsü, canlıda daha doğal
                zaman_ms = int((simdi - baslangic) * 1000)
                anlik = 1 / max(simdi - onceki_kare_zamani, 1e-6)
                kamera_fps = 0.9 * kamera_fps + 0.1 * anlik if kamera_fps else anlik
            onceki_kare_zamani = simdi
            zaman_ms = max(zaman_ms, son_zaman_ms + 1)  # MediaPipe artan zaman ister
            son_zaman_ms = zaman_ms

            t0 = time.perf_counter()
            rgb = cv2.cvtColor(kare, cv2.COLOR_BGR2RGB)
            sonuc = tespit.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), zaman_ms)
            anlik_islem = 1 / max(time.perf_counter() - t0, 1e-6)
            islem_fps = 0.9 * islem_fps + 0.1 * anlik_islem if islem_fps else anlik_islem

            if sonuc.pose_landmarks:
                iskelet_ciz(kare, sonuc.pose_landmarks[0])
                durum = "Iskelet bulundu"
            else:
                durum = "Kisi gorunmuyor"

            renk = (0, 255, 0) if kamera_fps >= HEDEF_FPS - 3 else (0, 0, 255)
            cv2.putText(kare, durum, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            cv2.putText(kare, f"Kamera FPS: {kamera_fps:.0f}  Islem FPS: {islem_fps:.0f}  (cikis: q)",
                        (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.6, renk, 2)
            cv2.imshow("Boks Analiz - Asama 1", kare)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
