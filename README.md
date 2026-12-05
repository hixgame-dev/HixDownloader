# HixDownloader

Apple Silicon (M serisi) Mac’ler için açık kaynak YouTube indirme uygulaması. MP4 çözünürlük sınırı veya MP3 bit hızı seçilebilir; kayıt klasörü ve özel profiller desteklenir.

- [Hazır Mac derlemesi](https://github.com/hixgame-dev/HixDownloader/releases/latest)
- İndirme Mac’te çalışır. Uygulama bir indirme sunucusu kullanmaz ve tarayıcı çerezlerini okumaz.
- Profil ayarları yalnızca kendi Mac’inde, `~/Library/Application Support/HixDownloader/settings.json` konumunda saklanır.
- Yalnızca indirme iznin olan içerikleri kullan.

## Kaynaktan çalıştırma

[Homebrew](https://brew.sh/) üzerinden gereken araçları yükle. [Python.org](https://www.python.org/downloads/macos/) üzerinden Tk desteği bulunan Apple Silicon uyumlu Python 3.14 kullan.

```sh
brew install yt-dlp ffmpeg node
python3.14 HixDownloader.py
```

## macOS uygulaması olarak derleme

Bir Apple Silicon Mac’te, bu deponun klasöründe:

```sh
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements-build.txt
.venv/bin/python make_icon.py
iconutil -c icns assets/HixDownloader.iconset -o assets/HixDownloader.icns
.venv/bin/python -m PyInstaller --noconfirm HixDownloader.spec
```

Uygulama `dist/HixDownloader.app` altında oluşur. `yt-dlp`, FFmpeg ve Node.js uygulamaya gömülmez. Otomatik arayüz kontrolü için `dist/HixDownloader.app/Contents/MacOS/HixDownloader --smoke /tmp/hixdownloader-smoke.txt` çalıştırabilirsin.

HixDownloader kaynak kodu [MIT](LICENSE) lisanslıdır. Harici araçlar kendi lisanslarıyla dağıtılır.
