"""Telefondan açmak için yerel HTTPS sunucusu (kamera izni https ister).

Çalıştırma:  python3 mobil/sunucu.py
Telefonda:   https://<bilgisayar IP>:8443  (ilk açılışta güvenlik uyarısını "yine de devam et" ile geçin)
"""
import http.server, socket, ssl, os, sys
from pathlib import Path

KLASOR = Path(__file__).parent
PORT = 8443
os.chdir(KLASOR)

class Isleyici(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".mjs": "text/javascript", ".js": "text/javascript", ".wasm": "application/wasm"}

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")  # geliştirirken hep en yeni dosya gelsin
        super().end_headers()

def ip_bul():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1)); return s.getsockname()[0]
    except OSError:
        return "localhost"
    finally:
        s.close()

if "--http" in sys.argv:  # bilgisayarda test için (localhost https gerektirmez)
    print("Bilgisayarda açın: http://localhost:8000")
    http.server.ThreadingHTTPServer(("127.0.0.1", 8000), Isleyici).serve_forever()

if "--wifi" in sys.argv:  # telefondan http ile (Chrome'da güvenli sayılacak adres ayarı gerekir)
    print(f"Telefonda açın: http://{ip_bul()}:8000   (durdurmak için Ctrl+C)")
    http.server.ThreadingHTTPServer(("0.0.0.0", 8000), Isleyici).serve_forever()

sunucu = http.server.ThreadingHTTPServer(("0.0.0.0", PORT), Isleyici)
bag = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
bag.load_cert_chain("sertifika/sertifika.pem", "sertifika/anahtar.pem")
sunucu.socket = bag.wrap_socket(sunucu.socket, server_side=True)
print(f"Telefonda açın: https://{ip_bul()}:{PORT}   (durdurmak için Ctrl+C)")
sunucu.serve_forever()
