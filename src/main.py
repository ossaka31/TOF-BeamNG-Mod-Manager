# Entry point for the BeamNG Mod Manager application
import os
import sys

# PyInstaller uyumluluğu
if getattr(sys, 'frozen', False):
    # Frozen: kaynaklar _MEIPASS içinde, config exe yanında
    base_dir = sys._MEIPASS
    app_dir = os.path.dirname(sys.executable)
    os.chdir(app_dir)
else:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    app_dir = base_dir
    sys.path.insert(0, base_dir)

import webview
from api import Api


def main():
    api = Api()

    # HTML dosyasının yolunu bul
    html_path = os.path.join(base_dir, "index.html")

    # favicon.ico yolunu bul
    ico_path = os.path.join(base_dir, "favicon.ico")
    if not os.path.exists(ico_path):
        ico_path = None

    window = webview.create_window(
        "TOF BeamNG Mod Manager",
        url=html_path,
        js_api=api,
        width=1150,
        height=750,
        min_size=(1000, 650),
        background_color="#08080e",
        frameless=False,
        easy_drag=False,
    )

    # Start webview with Edge/Chromium renderer
    webview.start(debug=False, gui="edgechromium")


if __name__ == "__main__":
    main()