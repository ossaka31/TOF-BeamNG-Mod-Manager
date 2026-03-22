# 🎮 TOF BeamNG Mod Manager

BeamNG.drive için AI destekli mod yönetim aracı.

![Python](https://img.shields.io/badge/Python-3.13-blue)
![License](https://img.shields.io/badge/License-MIT-green)
![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey)

## ✨ Özellikler

- **Sürükle & Bırak** ile mod kurulumu (434 MB+ dosyalar dahil)
- **AI Mod Analizi** — Groq/Gemini AI ile mod içeriği analizi
- **Çakışma Tespiti** — Modlar arası çakışma kontrolü
- **Mod Onarımı** — Bozuk `.pc` dosyalarını otomatik tamir
- **Sorun Teşhisi** — ZIP yapısı, jbeam hataları, eksik dosya kontrolü
- **Otomatik Dizin Tespiti** — BeamNG.drive kurulumunu otomatik bulur
- **Mod Yönetimi** — Aktif/pasif yapma, yeniden adlandırma, dışa aktarma

## 📥 Kurulum

1. [Releases](https://github.com/ossaka31/TOF-BeamNG-Mod-Manager/releases) sayfasından `TOF_BeamNG_Mod_Manager_Setup.exe` dosyasını indirin
2. Setup'ı çalıştırın → İleri → Kur
3. Uygulama BeamNG.drive dizinini otomatik tespit edecektir

## 🔧 Gereksinimler

- Windows 10/11
- Microsoft Edge WebView2 Runtime (genellikle zaten yüklüdür)
- BeamNG.drive (Steam)

## 🤖 AI Özellikleri

Uygulama AI özelliklerini kullanmak için bir API key gerektirir:
- **Groq** (ücretsiz): [console.groq.com](https://console.groq.com)
- **Google Gemini** (ücretsiz): [aistudio.google.com](https://aistudio.google.com)

Ayarlar menüsünden API key'inizi girebilirsiniz.

## 🛠️ Geliştirici

### Kaynak Koddan Çalıştırma

```bash
pip install pywebview groq google-genai
cd src
python main.py
```

### Build (EXE + Installer)

```bash
pip install pyinstaller
python -m PyInstaller build.spec --noconfirm
```

Inno Setup 6 yüklüyse `build.bat` ile hem EXE hem Setup.exe oluşturulur.

## 🔒 Güvenlik

Bu uygulama tamamen açık kaynaklıdır. VirusTotal taramasında bazı antivirüs motorları PyInstaller paketleme yöntemi nedeniyle yanlış pozitif (false positive) verebilir. Bu, PyInstaller ile derlenen tüm Python uygulamalarında bilinen bir durumdur. Detaylar için VirusTotal tarama sonuçlarını inceleyebilirsiniz.

## 📄 Lisans

MIT License — Detaylar için [LICENSE](LICENSE) dosyasına bakın.

## 👤 Geliştirici

**OSAKA** — [@ossaka31](https://github.com/ossaka31)
