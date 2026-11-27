// Boks Analiz - telefonda canlı iskelet tespiti (MediaPipe Pose, tarayıcıda çalışır).
// Görüntü telefondan hiçbir yere gönderilmez; tüm işlem telefonun kendisinde yapılır.
import { FilesetResolver, PoseLandmarker } from "./lib/vision_bundle.mjs";
import { IskeletYumusatici, iskeletCiz } from "./iskelet.js";

const HEDEF_FPS = 60;
const video = document.getElementById("video");
const tuval = document.getElementById("tuval");
const ctx = tuval.getContext("2d");
const durumYazi = document.getElementById("durum");
const fpsYazi = document.getElementById("fps");
const baslaBtn = document.getElementById("basla");
const hataYazi = document.getElementById("hata");

let dosyalar, tespit, akis;
let model = "lite";
let yon = "user"; // "user" ön kamera, "environment" arka kamera
let kameraFps = 0, islemFps = 0, sonKareZamani = 0, sonVideoZamani = -1, sonZamanDamgasi = 0,
    pencereBaslangic = 0, pencereKare = 0, yedekKareSayaci = 0;
const yumusatici = new IskeletYumusatici();

async function modelYukle() {
  if (tespit) tespit.close();
  const ayar = (delegate) => ({
    baseOptions: { modelAssetPath: `models/pose_landmarker_${model}.task`, delegate },
    runningMode: "VIDEO",
    numPoses: 1,
  });
  try {
    tespit = await PoseLandmarker.createFromOptions(dosyalar, ayar("GPU"));
  } catch (e) {
    console.warn("GPU kullanılamadı, CPU'ya geçiliyor", e);
    tespit = await PoseLandmarker.createFromOptions(dosyalar, ayar("CPU"));
  }
  document.getElementById("modelDegis").textContent = `Model: ${model}`;
}

async function kameraAc() {
  // Test için: sayfa ?video=dosya.mp4 ile açılırsa kamera yerine o video oynatılır
  const testVideo = new URLSearchParams(location.search).get("video");
  if (testVideo) {
    video.src = testVideo;
    video.loop = true;
    await video.play();
    tuval.width = video.videoWidth;
    tuval.height = video.videoHeight;
    return;
  }
  if (akis) akis.getTracks().forEach((t) => t.stop());
  try {
    akis = await navigator.mediaDevices.getUserMedia({
      audio: false,
      video: {
        facingMode: yon,
        frameRate: { ideal: HEDEF_FPS },
        width: { ideal: 1280 },
        height: { ideal: 720 },
      },
    });
  } catch (e) {
    // İzin reddi dışındaki hatalarda en basit ayarla bir kez daha dene
    if (e.name === "NotAllowedError" || e.name === "SecurityError") throw e;
    console.warn("İstenen kamera ayarları olmadı, basit ayarla deneniyor", e);
    akis = await navigator.mediaDevices.getUserMedia({ audio: false, video: { facingMode: yon } });
  }
  video.srcObject = akis;
  await video.play();
  tuval.width = video.videoWidth;
  tuval.height = video.videoHeight;
  tuval.classList.toggle("ayna", yon === "user");
  const ayarlar = akis.getVideoTracks()[0].getSettings();
  console.log("Kamera ayarları", ayarlar);
}

function ortalama(eski, yeni) {
  return eski ? eski * 0.9 + yeni * 0.1 : yeni;
}

// Her yeni kamera karesinde bir kez çalışır. Tarayıcı destekliyorsa gerçek kare zamanını
// (requestVideoFrameCallback) kullanır; böylece FPS ölçümü doğru olur.
const kareDestegi = "requestVideoFrameCallback" in HTMLVideoElement.prototype;

function sonrakiKare() {
  if (kareDestegi) video.requestVideoFrameCallback(kareIsle);
  else requestAnimationFrame(() => kareIsle(performance.now(), null));
}

function kareIsle(simdi, meta) {
  // Yedek yol: currentTime değişmediyse yeni kare yok demektir
  if (!meta && video.currentTime === sonVideoZamani) return sonrakiKare();
  sonVideoZamani = video.currentTime;
  if (video.readyState >= 2) {
    // Kamera FPS: son 1 saniyede gelen kare sayısı (atlanan kareler de sayılır)
    const kareNo = meta ? meta.presentedFrames : ++yedekKareSayaci;
    if (!pencereBaslangic) { pencereBaslangic = simdi; pencereKare = kareNo; }
    if (simdi - pencereBaslangic >= 1000) {
      kameraFps = (kareNo - pencereKare) * 1000 / (simdi - pencereBaslangic);
      pencereBaslangic = simdi; pencereKare = kareNo;
    }

    if (tuval.width !== video.videoWidth) {
      tuval.width = video.videoWidth;
      tuval.height = video.videoHeight;
    }
    const t0 = performance.now();
    const sonuc = tespit.detectForVideo(video, Math.max(t0, sonZamanDamgasi + 1));
    sonZamanDamgasi = t0;
    islemFps = ortalama(islemFps, 1000 / Math.max(performance.now() - t0, 0.1));

    ctx.drawImage(video, 0, 0, tuval.width, tuval.height);
    if (sonuc.landmarks.length) {
      const noktalar = yumusatici.uygula(sonuc.landmarks[0], t0);
      iskeletCiz(ctx, noktalar, tuval.width, tuval.height);
      durumYazi.textContent = "İskelet bulundu";
    } else {
      durumYazi.textContent = "Kişi görünmüyor, biraz uzaklaşın";
      yumusatici.sifirla();
    }
    const sinif = kameraFps >= HEDEF_FPS - 3 ? "iyi" : "kotu";
    fpsYazi.innerHTML =
      `Kamera: <span class="${sinif}">${kameraFps.toFixed(0)} FPS</span> · ` +
      `İşlem kapasitesi: ${islemFps.toFixed(0)} FPS · ${video.videoWidth}x${video.videoHeight}`;
  }
  sonrakiKare();
}

async function hazirla() {
  if (!window.isSecureContext || !navigator.mediaDevices) {
    hataYazi.textContent = "Kamera için sayfa https:// ile açılmalı.";
    return;
  }
  try {
    dosyalar = await FilesetResolver.forVisionTasks("./lib/wasm");
    await modelYukle();
    baslaBtn.disabled = false;
    baslaBtn.textContent = "Başla";
  } catch (e) {
    hataYazi.textContent = "Model yüklenemedi: " + e.message;
  }
}

baslaBtn.onclick = async () => {
  try {
    await kameraAc();
    document.getElementById("giris").hidden = true;
    document.getElementById("alt").hidden = false;
    sonrakiKare();
  } catch (e) {
    const aciklama = {
      NotAllowedError: "Kamera izni verilmedi ya da tarayıcı bu adreste kamerayı engelliyor.",
      NotFoundError: "Kamera bulunamadı.",
      NotReadableError: "Kamera başka bir uygulama tarafından kullanılıyor olabilir.",
      SecurityError: "Tarayıcı bu adresi güvenli saymıyor.",
    }[e.name] || "";
    hataYazi.textContent = `Kamera açılamadı (${e.name}): ${aciklama} ${e.message}`;
  }
};

document.getElementById("kameraDegis").onclick = async () => {
  yon = yon === "user" ? "environment" : "user";
  kameraFps = 0; pencereBaslangic = 0; yumusatici.sifirla();
  await kameraAc();
};

document.getElementById("modelDegis").onclick = async () => {
  model = model === "lite" ? "full" : "lite";
  durumYazi.textContent = "Model değişiyor...";
  await modelYukle();
  islemFps = 0;
};

hazirla();
