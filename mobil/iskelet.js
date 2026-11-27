// İskelet çizimi ve titreme filtresi.
//
// Titreme: MediaPipe'ın noktaları her karede birkaç piksel oynar. "One Euro" filtresi
// yavaş hareketlerde güçlü yumuşatır (titreme kaybolur), hızlı hareketlerde (yumruk)
// yumuşatmayı azaltır, böylece iskelet yumruğun gerisinde kalmaz.

// --- Ayarlar ---
const MIN_KESIM = 0.5;   // düşük = durağanken daha az titreme (ama daha fazla gecikme)
const HIZ_KATSAYI = 30;  // yüksek = hızlı harekette (yumruk) daha az gecikme
const TUREV_KESIM = 1.0;
const GORUNURLUK = 0.5;

// Vücut bağlantıları (yüz noktaları 0-10 hariç). Numaralar MediaPipe Pose sırasıdır:
// 11/12 omuz, 13/14 dirsek, 15/16 bilek, 17-22 el, 23/24 kalça, 25/26 diz, 27/28 ayak bileği, 29-32 ayak
const BAGLANTILAR = [
  [11, 12], [11, 23], [12, 24], [23, 24],           // gövde
  [11, 13], [13, 15], [12, 14], [14, 16],           // kollar
  [15, 17], [15, 19], [15, 21], [17, 19],           // sol el
  [16, 18], [16, 20], [16, 22], [18, 20],           // sağ el
  [23, 25], [25, 27], [24, 26], [26, 28],           // bacaklar
  [27, 29], [29, 31], [27, 31], [28, 30], [30, 32], [28, 32], // ayaklar
];
const NOKTALAR = [11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28];

function alfa(kesim, dt) {
  const tau = 1 / (2 * Math.PI * kesim);
  return 1 / (1 + tau / dt);
}

class OneEuro {
  constructor() { this.x = null; this.dx = 0; }
  filtrele(deger, dt) {
    if (this.x === null) { this.x = deger; return deger; }
    const turev = (deger - this.x) / dt;
    this.dx += alfa(TUREV_KESIM, dt) * (turev - this.dx);
    const kesim = MIN_KESIM + HIZ_KATSAYI * Math.abs(this.dx);
    this.x += alfa(kesim, dt) * (deger - this.x);
    return this.x;
  }
}

export class IskeletYumusatici {
  constructor() { this.sifirla(); }
  sifirla() { this.filtreler = null; this.sonZaman = null; }

  // noktalar: MediaPipe'ın normalize (0-1) noktaları; zamanMs: kare zamanı
  uygula(noktalar, zamanMs) {
    if (!this.filtreler) {
      this.filtreler = noktalar.map(() => [new OneEuro(), new OneEuro(), new OneEuro()]);
    }
    const dt = this.sonZaman === null ? 1 / 30 : Math.max((zamanMs - this.sonZaman) / 1000, 1 / 240);
    this.sonZaman = zamanMs;
    return noktalar.map((n, i) => {
      const [fx, fy, fz] = this.filtreler[i];
      return {
        x: fx.filtrele(n.x, dt),
        y: fy.filtrele(n.y, dt),
        z: fz.filtrele(n.z, dt),
        visibility: n.visibility,
      };
    });
  }
}

const gorunur = (n) => (n.visibility ?? 1) > GORUNURLUK;

// Baş ovali: kulak, göz, burun ve omuzlardan başın merkezini, büyüklüğünü ve eğimini tahmin eder.
// Kulaklar ovalin dışında kalır. Yandan bakışta burun-kulak mesafesi ve omuz genişliği ovalin boyunu korur.
function basOvali(n, w, h) {
  const p = (i) => ({ x: n[i].x * w, y: n[i].y * h });
  const mesafe = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
  const kulakSol = p(7), kulakSag = p(8), burun = p(0), omuzSol = p(11), omuzSag = p(12);
  const gozOrta = { x: (n[2].x + n[5].x) / 2 * w, y: (n[2].y + n[5].y) / 2 * h };
  const kulakOrta = { x: (kulakSol.x + kulakSag.x) / 2, y: (kulakSol.y + kulakSag.y) / 2 };
  const kulakArasi = mesafe(kulakSol, kulakSag);
  // Yatay yarıçap: kulaklar ovalin hemen dışında kalsın diye kulak arası mesafenin yarısından az.
  // Yandan bakışta kulaklar üst üste gelir; o zaman burun-kulak mesafesi ve omuz genişliği devreye girer.
  const a = Math.max(kulakArasi * 0.4, mesafe(burun, kulakOrta) * 0.8, mesafe(omuzSol, omuzSag) * 0.15);
  const b = a * 1.3; // dikey yarıçap: insan başı enine göre ~1.3 kat uzun
  // Gözler başın dikey ortasına yakın; merkez göz hizasının biraz üstü, yatayda kulak ortası ile burun arası
  const merkez = {
    x: kulakOrta.x * 0.6 + burun.x * 0.4,
    y: gozOrta.y - b * 0.1,
  };
  // Baş yana eğilince oval de eğilsin (kulaklar arası çizginin açısı); yandan bakışta düz kalsın
  let aci = 0;
  if (kulakArasi > a) {
    const [sol, sag] = kulakSol.x < kulakSag.x ? [kulakSol, kulakSag] : [kulakSag, kulakSol];
    aci = Math.atan2(sag.y - sol.y, sag.x - sol.x);
  }
  return { merkez, a, b, aci };
}

export function iskeletCiz(ctx, n, w, h) {
  ctx.lineCap = "round";
  ctx.lineWidth = Math.max(3, w / 220);
  ctx.strokeStyle = "#ffffff";
  ctx.beginPath();
  for (const [a, b] of BAGLANTILAR) {
    if (!gorunur(n[a]) || !gorunur(n[b])) continue;
    ctx.moveTo(n[a].x * w, n[a].y * h);
    ctx.lineTo(n[b].x * w, n[b].y * h);
  }
  ctx.stroke();

  // Boyun: omuz ortasından başın altına
  if ([0, 2, 5, 7, 8, 11, 12].every((i) => gorunur(n[i]))) {
    const { merkez, a, b, aci } = basOvali(n, w, h);
    const omuzOrta = { x: (n[11].x + n[12].x) / 2 * w, y: (n[11].y + n[12].y) / 2 * h };
    // Boyun: omuz ortasından ovalin kenarına (o yöndeki oval yarıçapı hesaplanır)
    const yon = Math.atan2(omuzOrta.y - merkez.y, omuzOrta.x - merkez.x);
    const yerel = yon - aci;
    const r = (a * b) / Math.hypot(b * Math.cos(yerel), a * Math.sin(yerel));
    ctx.beginPath();
    ctx.moveTo(omuzOrta.x, omuzOrta.y);
    ctx.lineTo(merkez.x + Math.cos(yon) * r, merkez.y + Math.sin(yon) * r);
    ctx.stroke();
    ctx.beginPath();
    ctx.ellipse(merkez.x, merkez.y, a, b, aci, 0, Math.PI * 2);
    ctx.stroke();
  }

  ctx.fillStyle = "#ffb000";
  const yaricap = Math.max(4, w / 200);
  for (const i of NOKTALAR) {
    if (!gorunur(n[i])) continue;
    ctx.beginPath();
    ctx.arc(n[i].x * w, n[i].y * h, yaricap, 0, Math.PI * 2);
    ctx.fill();
  }
}
