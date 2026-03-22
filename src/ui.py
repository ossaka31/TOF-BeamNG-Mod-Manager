import customtkinter as ctk
from tkinter import messagebox
from logic import detect_beamng_directory, load_saved_directory, list_mods
import os
import sys
import webbrowser
import tkinter.filedialog as filedialog
import threading
import time
from PIL import Image
import ctypes
from ctypes import wintypes

# ══════════════════════════════════════════════════════════════
# RENK PALETİ — Premium Dark Theme (Discord/Spotify Inspired)
# ══════════════════════════════════════════════════════════════
COLORS = {
    "bg_darkest":    "#08080e",    # Ana arka plan (neredeyse siyah)
    "bg_dark":       "#10101c",    # Panel arka planı
    "bg_card":       "#181832",    # Kart arka planı
    "bg_card_hover": "#222248",    # Kart hover
    "bg_input":      "#141428",    # Input arka plan
    "bg_elevated":   "#1e1e40",    # Yükseltilmiş elementler
    "sidebar":       "#0c0c16",    # Sidebar arka planı
    "topbar":        "#0a0a14",    # Üst bar
    "glass":         "#141428",    # Liquid glass arka plan
    "glass_border":  "#5858a8",    # Glass kenar — PARLAK, belirgin!
    "glass_light":   "#1c1c3a",    # Glass açık ton

    "accent":        "#8b7cf8",    # Ana vurgu (yumuşak mor)
    "accent_hover":  "#7a6be6",    # Vurgu hover
    "accent_light":  "#a99dfc",    # Açık vurgu
    "accent_subtle": "#2a2050",    # Çok hafif vurgu
    "green":         "#43b581",    # Başarı / Aktif
    "green_hover":   "#3ca374",
    "red":           "#ed4245",    # Hata / Sil
    "red_hover":     "#d63a3c",
    "orange":        "#faa61a",    # Uyarı
    "cyan":          "#00d4aa",    # AI vurgu

    "text_primary":  "#ffffff",    # Ana metin (beyaz)
    "text_secondary":"#e0e0e8",    # İkincil metin (açık)
    "text_muted":    "#b0b5be",    # Soluk metin
    "text_faint":    "#72767d",    # Çok soluk

    "border":        "#3a3a6a",    # Kenar çizgisi
    "divider":       "#2a2a50",    # Ayırıcı
}

# Fontlar
FONT = {
    "h1":       ("Segoe UI", 22, "bold"),
    "h2":       ("Segoe UI", 16, "bold"),
    "h3":       ("Segoe UI", 14, "bold"),
    "body":     ("Segoe UI", 13),
    "body_sm":  ("Segoe UI", 12),
    "caption":  ("Segoe UI", 11),
    "small":    ("Segoe UI", 10),
    "mono":     ("Cascadia Code", 12),
}

# Global değişkenler
beamng_directory = None
mods = []


def _get_icon_path():
    """favicon.ico yolunu döndürür (PyInstaller uyumlu)."""
    if getattr(sys, 'frozen', False):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    ico = os.path.join(base, "favicon.ico")
    if os.path.exists(ico):
        return ico
    # Proje kök dizinine de bak
    root_ico = os.path.join(os.path.dirname(base), "favicon.ico")
    if os.path.exists(root_ico):
        return root_ico
    return None


def _set_icon(window):
    """Pencereye favicon ayarlar."""
    ico = _get_icon_path()
    if ico:
        try:
            window.iconbitmap(ico)
        except Exception:
            pass


def _apply_blur(hwnd):
    """Windows DWM ile pencereye Acrylic/Mica blur efekti uygular."""
    try:
        # Mica/Dark mode (Windows 11)
        DWMWA_USE_IMMERSIVE_DARK_MODE = 20
        DWMWA_MICA_EFFECT = 1029
        DWMWA_SYSTEMBACKDROP_TYPE = 38

        val = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE,
            ctypes.byref(val), ctypes.sizeof(val)
        )

        # Try Mica Alt (Win11 22H2+)
        val2 = ctypes.c_int(4)  # DWMSBT_TABBEDWINDOW (Mica Alt)
        result = ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd, DWMWA_SYSTEMBACKDROP_TYPE,
            ctypes.byref(val2), ctypes.sizeof(val2)
        )
        if result == 0:
            return True

        # Fallback: Acrylic blur (Win10/11)
        class ACCENT_POLICY(ctypes.Structure):
            _fields_ = [
                ("AccentState", ctypes.c_uint),
                ("AccentFlags", ctypes.c_uint),
                ("GradientColor", ctypes.c_uint),
                ("AnimationId", ctypes.c_uint),
            ]

        class WINCOMPATTRDATA(ctypes.Structure):
            _fields_ = [
                ("Attribute", ctypes.c_int),
                ("Data", ctypes.POINTER(ACCENT_POLICY)),
                ("SizeOfData", ctypes.c_size_t),
            ]

        accent = ACCENT_POLICY()
        accent.AccentState = 3  # ACCENT_ENABLE_ACRYLICBLURBEHIND
        accent.GradientColor = 0x99000000  # AABBGGRR — siyahımsı saydam

        data = WINCOMPATTRDATA()
        data.Attribute = 19  # WCA_ACCENT_POLICY
        data.Data = ctypes.pointer(accent)
        data.SizeOfData = ctypes.sizeof(accent)

        ctypes.windll.user32.SetWindowCompositionAttribute(hwnd, ctypes.byref(data))
        return True
    except Exception:
        return False


def launch_ui():
    global beamng_directory

    beamng_directory = load_saved_directory()
    if not beamng_directory:
        beamng_directory = detect_beamng_directory()

    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("dark-blue")

    root = ctk.CTk()
    root.title("TOF BeamNG Mod Manager")
    root.geometry("1150x750")
    root.minsize(1000, 650)
    root.configure(fg_color=COLORS["bg_darkest"])
    _set_icon(root)

    # Windows DWM Blur/Acrylic efekti (pencere transparan olmalı)
    root.update_idletasks()
    hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
    blur_active = _apply_blur(hwnd)

    # Eğer blur aktifse arka planları daha da saydam yap
    if blur_active:
        root.configure(fg_color="#04040a")

    # ══════════════════════════════════════════════
    # TITLE BAR — Glass
    # ══════════════════════════════════════════════
    topbar = ctk.CTkFrame(root, height=60, fg_color=COLORS["glass"],
                          corner_radius=20, border_width=2,
                          border_color=COLORS["glass_border"])
    topbar.pack(side="top", fill="x", padx=10, pady=(10, 0))
    topbar.pack_propagate(False)

    # Sol: Logo + Brand
    brand_frame = ctk.CTkFrame(topbar, fg_color="transparent")
    brand_frame.pack(side="left", padx=20)

    # Favicon icon’u yükle
    _ico = _get_icon_path()
    if _ico:
        try:
            _logo_img = ctk.CTkImage(light_image=Image.open(_ico),
                                     dark_image=Image.open(_ico), size=(24, 24))
            ctk.CTkLabel(brand_frame, image=_logo_img, text="").pack(side="left", padx=(0, 8))
        except Exception:
            ctk.CTkLabel(brand_frame, text="⚡", font=("Segoe UI", 24)).pack(side="left", padx=(0, 8))
    else:
        ctk.CTkLabel(brand_frame, text="⚡", font=("Segoe UI", 24)).pack(side="left", padx=(0, 8))
    ctk.CTkLabel(brand_frame, text="TOF", font=("Segoe UI", 20, "bold"),
                 text_color=COLORS["accent"]).pack(side="left")
    ctk.CTkLabel(brand_frame, text="Mod Manager", font=("Segoe UI", 20),
                 text_color=COLORS["text_primary"]).pack(side="left", padx=(6, 0))

    # Sağ: Durum göstergesi
    status_frame = ctk.CTkFrame(topbar, fg_color="transparent")
    status_frame.pack(side="right", padx=20)

    ai_dot = ctk.CTkLabel(status_frame, text="●", font=("Segoe UI", 14),
                          text_color=COLORS["green"])
    ai_dot.pack(side="left", padx=(0, 6))
    ctk.CTkLabel(status_frame, text="AI Hazır", font=FONT["caption"],
                 text_color=COLORS["text_muted"]).pack(side="left")

    # Dizin bilgisi
    dir_short = beamng_directory.replace("\\", "/").split("/")[-1] if beamng_directory else "Bulunamadı"
    dir_indicator = ctk.CTkLabel(topbar, text=f"📁 {dir_short}", font=FONT["caption"],
                                 text_color=COLORS["text_muted"])
    dir_indicator.pack(side="right", padx=20)

    # ═══════════════════════════════════════════════
    # ANA İÇERİK ALANI
    # ═══════════════════════════════════════════════
    content = ctk.CTkFrame(root, fg_color="transparent")
    content.pack(fill="both", expand=True, padx=10, pady=8)

    # ═══════════════════════════════════════════════
    # SOL SIDEBAR — Glass Panel
    # ═══════════════════════════════════════════════
    sidebar = ctk.CTkFrame(content, width=220, fg_color=COLORS["glass"],
                           corner_radius=20, border_width=2,
                           border_color=COLORS["glass_border"])
    sidebar.pack(side="left", fill="y", padx=(0, 6), pady=0)
    sidebar.pack_propagate(False)

    # Sidebar başlık
    ctk.CTkLabel(sidebar, text="MENÜ", font=("Segoe UI", 11, "bold"),
                 text_color=COLORS["text_faint"]).pack(anchor="w", padx=18, pady=(20, 10))

    def _sidebar_btn(parent, text, icon, command, color=None):
        """Glass sidebar butonu oluşturur."""
        fg = color or COLORS["glass_light"]
        hover = COLORS["accent"] if not color else COLORS["accent_hover"]
        btn = ctk.CTkButton(
            parent, text=f"  {icon}  {text}", command=command,
            fg_color=fg, hover_color=hover,
            height=42, corner_radius=16,
            border_width=1, border_color=COLORS["glass_border"],
            font=FONT["body"], text_color=COLORS["text_primary"],
            anchor="w"
        )
        btn.pack(pady=3, padx=12, fill="x")
        return btn

    # ─── Mod İşlemleri ───
    def smart_add_mod():
        file_path = filedialog.askopenfilename(
            title="Mod Dosyasını Seçin",
            filetypes=[("Mod Dosyaları", "*.zip"), ("Tüm Dosyalar", "*.*")]
        )
        if not file_path:
            return
        _set_status("loading", "Mod analiz ediliyor...")

        def install_thread():
            try:
                from ai_engine import ai_smart_install
                success, message = ai_smart_install(file_path, beamng_directory)
                root.after(0, lambda s=success, m=message: _finish_install(s, m))
            except Exception as e:
                err_msg = f"Hata: {e}"
                root.after(0, lambda m=err_msg: _finish_install(False, m))

        def _finish_install(success, message):
            if success:
                _set_status("success", "Mod kuruldu")
                _toast("Başarılı", message, "green")
            else:
                _set_status("error", "Kurulum başarısız")
                _toast("Hata", message, "red")
            update_mod_list()

        threading.Thread(target=install_thread, daemon=True).start()

    def check_conflicts():
        if not mods:
            _toast("Bilgi", "Kontrol edilecek mod yok.", "orange")
            return
        _set_status("loading", "Çakışmalar kontrol ediliyor...")

        def conflict_thread():
            try:
                from ai_engine import ai_analyze_mod, ai_check_conflicts
                analyzed = []
                for mod in mods:
                    result = ai_analyze_mod(mod.get("path", ""))
                    if "error" not in result:
                        analyzed.append(result)
                conflicts = ai_check_conflicts(analyzed)
                root.after(0, lambda c=conflicts: _show_conflicts(c))
            except Exception as e:
                err_msg = f"Hata: {e}"
                root.after(0, lambda m=err_msg: _set_status("error", m))

        def _show_conflicts(conflicts):
            conflict_list = conflicts.get("conflicts", [])
            recs = conflicts.get("recommendations", [])
            if not conflict_list:
                _set_status("success", "Çakışma yok")
                _toast("Temiz", "Modlar arasında çakışma bulunamadı!", "green")
            else:
                _set_status("warning", f"{len(conflict_list)} çakışma")
                msg = ""
                for c in conflict_list:
                    msg += f"• {c['mod1']} ↔ {c['mod2']}: {c['reason']}\n"
                if recs:
                    msg += "\nÖneriler:\n" + "\n".join(f"• {r}" for r in recs)
                _toast(f"{len(conflict_list)} Çakışma Bulundu", msg, "red")

        threading.Thread(target=conflict_thread, daemon=True).start()

    _sidebar_btn(sidebar, "Mod Ekle", "➕", smart_add_mod, COLORS["accent"])
    _sidebar_btn(sidebar, "Çakışma Kontrol", "🔍", check_conflicts)
    _sidebar_btn(sidebar, "Yenile", "🔄", lambda: update_mod_list())

    # Ayırıcı
    ctk.CTkFrame(sidebar, height=1, fg_color=COLORS["divider"]).pack(fill="x", padx=18, pady=12)

    ctk.CTkLabel(sidebar, text="AYARLAR", font=("Segoe UI", 11, "bold"),
                 text_color=COLORS["text_faint"]).pack(anchor="w", padx=18, pady=(4, 6))

    # ─── Ayarlar Dialogu ───
    def open_settings():
        from ai_engine import _load_api_keys, save_api_keys, reset_clients

        win = ctk.CTkToplevel(root)
        win.title("AI Ayarları")
        win.geometry("520x560")
        win.configure(fg_color=COLORS["bg_dark"])
        win.resizable(False, False)
        win.grab_set()
        _set_icon(win)

        # Header
        header = ctk.CTkFrame(win, fg_color=COLORS["accent"], height=80, corner_radius=0)
        header.pack(fill="x")
        header.pack_propagate(False)
        ctk.CTkLabel(header, text="⚙️  AI Yapılandırması", font=FONT["h2"],
                     text_color="white").pack(side="left", padx=24, pady=20)

        body = ctk.CTkFrame(win, fg_color=COLORS["bg_dark"])
        body.pack(fill="both", expand=True, padx=24, pady=20)

        keys = _load_api_keys()

        # ─ Groq Section ─
        groq_frame = ctk.CTkFrame(body, fg_color=COLORS["bg_card"], corner_radius=14)
        groq_frame.pack(fill="x", pady=(0, 14))

        groq_header = ctk.CTkFrame(groq_frame, fg_color="transparent")
        groq_header.pack(fill="x", padx=16, pady=(14, 4))
        ctk.CTkLabel(groq_header, text="🚀 Groq API", font=FONT["h3"],
                     text_color=COLORS["text_primary"]).pack(side="left")
        ctk.CTkLabel(groq_header, text="ÜCRETSİZ", font=("Segoe UI", 10, "bold"),
                     text_color=COLORS["green"]).pack(side="right")

        ctk.CTkLabel(groq_frame, text="Ücretsiz AI modellerine erişim sağlar • Günlük 14,400 istek",
                     font=FONT["small"], text_color=COLORS["text_muted"]).pack(anchor="w", padx=16)

        groq_entry = ctk.CTkEntry(groq_frame, placeholder_text="gsk_xxxxxxxxxxxx...",
                                  fg_color=COLORS["bg_input"], border_color=COLORS["border"],
                                  height=40, font=FONT["mono"], corner_radius=8)
        groq_entry.pack(fill="x", padx=16, pady=(8, 4))
        if keys.get("groq_api_key"):
            groq_entry.insert(0, keys["groq_api_key"])

        # Nasıl alınır rehberi
        guide_frame = ctk.CTkFrame(groq_frame, fg_color=COLORS["bg_elevated"], corner_radius=10)
        guide_frame.pack(fill="x", padx=16, pady=(4, 14))
        guide_text = (
            "📋 Ücretsiz API Key Nasıl Alınır?\n"
            "1. console.groq.com adresine gidin\n"
            "2. Google/GitHub ile ücretsiz kayıt olun\n"
            "3. 'API Keys' sayfasından yeni key oluşturun\n"
            "4. gsk_ ile başlayan key'i kopyalayıp buraya yapıştırın"
        )
        ctk.CTkLabel(guide_frame, text=guide_text, font=FONT["small"],
                     text_color=COLORS["text_secondary"], justify="left",
                     anchor="w").pack(padx=12, pady=10, fill="x")

        # ─ Gemini Section ─
        gemini_frame = ctk.CTkFrame(body, fg_color=COLORS["bg_card"], corner_radius=14)
        gemini_frame.pack(fill="x", pady=(0, 14))

        gemini_header = ctk.CTkFrame(gemini_frame, fg_color="transparent")
        gemini_header.pack(fill="x", padx=16, pady=(14, 4))
        ctk.CTkLabel(gemini_header, text="✨ Google Gemini", font=FONT["h3"],
                     text_color=COLORS["text_primary"]).pack(side="left")
        ctk.CTkLabel(gemini_header, text="İSTEĞE BAĞLI", font=("Segoe UI", 10, "bold"),
                     text_color=COLORS["orange"]).pack(side="right")

        ctk.CTkLabel(gemini_frame, text="Alternatif AI sağlayıcı • aistudio.google.com/apikey",
                     font=FONT["small"], text_color=COLORS["text_muted"]).pack(anchor="w", padx=16)

        gemini_entry = ctk.CTkEntry(gemini_frame, placeholder_text="AIzaSy...",
                                    fg_color=COLORS["bg_input"], border_color=COLORS["border"],
                                    height=40, font=FONT["mono"], corner_radius=8)
        gemini_entry.pack(fill="x", padx=16, pady=(8, 14))
        if keys.get("gemini_api_key"):
            gemini_entry.insert(0, keys["gemini_api_key"])

        # Kaydet butonu
        def save_settings():
            groq_key = groq_entry.get().strip()
            gemini_key = gemini_entry.get().strip()
            save_api_keys(gemini_key=gemini_key, groq_key=groq_key)
            reset_clients()
            # AI durumunu güncelle
            if groq_key or gemini_key:
                ai_dot.configure(text_color=COLORS["green"])
            _toast("Kaydedildi", "API anahtarları başarıyla güncellendi.", "green")
            win.destroy()

        ctk.CTkButton(body, text="💾  Kaydet", command=save_settings,
                      fg_color=COLORS["accent"], hover_color=COLORS["accent_hover"],
                      height=44, corner_radius=14, font=FONT["body"]).pack(fill="x")

    _sidebar_btn(sidebar, "AI Ayarları", "⚙️", open_settings)

    # Ayırıcı
    ctk.CTkFrame(sidebar, height=1, fg_color=COLORS["divider"]).pack(fill="x", padx=18, pady=12)

    ctk.CTkLabel(sidebar, text="DİĞER", font=("Segoe UI", 11, "bold"),
                 text_color=COLORS["text_faint"]).pack(anchor="w", padx=18, pady=(4, 6))

    # ─── Kurallar Dialogu ───
    def open_rules():
        win = ctk.CTkToplevel(root)
        win.title("Kurallar")
        win.geometry("540x580")
        win.configure(fg_color=COLORS["bg_dark"])
        win.resizable(False, False)
        win.grab_set()
        _set_icon(win)

        # Header — cam efektli, yumuşak köşeler
        header_wrap = ctk.CTkFrame(win, fg_color="transparent")
        header_wrap.pack(fill="x", padx=16, pady=(16, 0))
        header = ctk.CTkFrame(header_wrap, fg_color=COLORS["red"], height=64,
                              corner_radius=16, border_width=1, border_color="#ff6b6b")
        header.pack(fill="x")
        header.pack_propagate(False)
        ctk.CTkLabel(header, text="📜  Kullanım Kuralları", font=FONT["h2"],
                     text_color="white").pack(side="left", padx=20, pady=16)

        body = ctk.CTkScrollableFrame(win, fg_color=COLORS["bg_dark"])
        body.pack(fill="both", expand=True, padx=20, pady=12)

        rules = [
            ("1. API Kullanımı",
             "Her kullanıcı kendi Groq API anahtarını kullanmalıdır. "
             "Başkasının API anahtarını izinsiz kullanmak yasaktır."),
            ("2. Mod Güvenliği",
             "Zararlı yazılım içeren, virüslü veya kötü amaçlı mod "
             "dosyaları yüklemek kesinlikle yasaktır."),
            ("3. Telif Hakları",
             "Ücretli modları izinsiz paylaşmak, kopyalamak veya "
             "dağıtmak yasaktır. Mod yapımcılarının haklarına saygı gösterin."),
            ("4. AI Kötüye Kullanım",
             "AI asistanı spam yapmak, anlamsız tekrarlayan istekler "
             "göndermek veya sistemi manipüle etmeye çalışmak yasaktır."),
            ("5. Topluluk Kuralları",
             "Topluluk içinde saygılı olun. Nefret söylemi, taciz, "
             "ayrımcılık ve kişisel saldırılar kesinlikle yasaktır."),
            ("6. Hile ve Exploit",
             "Online oyun modlarında hile, exploit veya haksız "
             "avantaj sağlayan modlar kullanmak yasaktır."),
        ]

        for title, desc in rules:
            rule_card = ctk.CTkFrame(body, fg_color=COLORS["bg_card"], corner_radius=14)
            rule_card.pack(fill="x", pady=4)
            ctk.CTkLabel(rule_card, text=title, font=FONT["h3"],
                         text_color=COLORS["text_primary"],
                         anchor="w").pack(padx=14, pady=(10, 2), fill="x")
            ctk.CTkLabel(rule_card, text=desc, font=FONT["body_sm"],
                         text_color=COLORS["text_secondary"], wraplength=440,
                         justify="left", anchor="w").pack(padx=14, pady=(0, 10), fill="x")

        # Uyarı bandı — yumuşak köşeler
        warn_wrap = ctk.CTkFrame(win, fg_color="transparent")
        warn_wrap.pack(fill="x", side="bottom", padx=16, pady=(0, 12))
        warn_frame = ctk.CTkFrame(warn_wrap, fg_color=COLORS["glass"], corner_radius=14,
                                  height=64, border_width=1, border_color=COLORS["glass_border"])
        warn_frame.pack(fill="x")
        warn_frame.pack_propagate(False)
        ctk.CTkLabel(warn_frame,
                     text="⚠️  Kuralları ihlal edenler kalıcı olarak engellenecektir.",
                     font=FONT["caption"], text_color=COLORS["red"]).pack(pady=(10, 2))
        ctk.CTkLabel(warn_frame,
                     text="© OSAKA • turkoyuncular.online",
                     font=("Segoe UI", 9), text_color=COLORS["text_faint"]).pack()

    _sidebar_btn(sidebar, "Kurallar", "📜", open_rules)

    # ─── Topluluk Butonları ───
    ctk.CTkFrame(sidebar, height=1, fg_color=COLORS["divider"]).pack(fill="x", padx=18, pady=12)

    ctk.CTkLabel(sidebar, text="TOPLULUK", font=("Segoe UI", 11, "bold"),
                 text_color=COLORS["text_faint"]).pack(anchor="w", padx=18, pady=(4, 6))

    def _open_discord():
        webbrowser.open("https://discord.gg/dRVpchH3Qu")

    def _open_forum():
        webbrowser.open("https://turkoyuncular.online")

    _sidebar_btn(sidebar, "Discord", "💬", _open_discord, "#5865F2")
    _sidebar_btn(sidebar, "Forum", "🌐", _open_forum)

    # Sidebar alt — Credits (kompakt)
    sidebar_bottom = ctk.CTkFrame(sidebar, fg_color="transparent")
    sidebar_bottom.pack(side="bottom", fill="x", padx=12, pady=(6, 10))
    ctk.CTkFrame(sidebar_bottom, height=1, fg_color=COLORS["divider"]).pack(fill="x", pady=(0, 6))
    credit_line = ctk.CTkLabel(sidebar_bottom, text="TOF Mod Manager v1.0 • OSAKA",
                               font=("Segoe UI", 9), text_color=COLORS["text_faint"])
    credit_line.pack()
    forum_link = ctk.CTkLabel(sidebar_bottom, text="turkoyuncular.online", font=("Segoe UI", 9),
                              text_color=COLORS["accent_light"], cursor="hand2")
    forum_link.pack(pady=(1, 0))
    forum_link.bind("<Button-1>", lambda e: _open_forum())

    # ═══════════════════════════════════════════════
    # ORTA ALAN — MOD LİSTESİ
    # ═══════════════════════════════════════════════
    center = ctk.CTkFrame(content, fg_color=COLORS["glass"],
                          corner_radius=20, border_width=2,
                          border_color=COLORS["glass_border"])
    center.pack(side="left", fill="both", expand=True, padx=0)

    # Mod header bar
    mod_topbar = ctk.CTkFrame(center, fg_color="transparent", height=48)
    mod_topbar.pack(fill="x", padx=16, pady=(16, 8))

    ctk.CTkLabel(mod_topbar, text="📦  Yüklü Modlar", font=FONT["h2"],
                 text_color=COLORS["text_primary"]).pack(side="left")

    mod_count_badge = ctk.CTkLabel(mod_topbar, text="0", font=("Segoe UI", 11, "bold"),
                                   text_color="#ffffff", fg_color=COLORS["accent_subtle"],
                                   corner_radius=12, width=36, height=24)
    mod_count_badge.pack(side="left", padx=10)

    # Arama çubuğu
    search_var = ctk.StringVar()
    search_entry = ctk.CTkEntry(mod_topbar, placeholder_text="🔎  Mod ara...",
                                textvariable=search_var,
                                fg_color=COLORS["glass"], border_color=COLORS["glass_border"],
                                height=36, width=200, corner_radius=18, font=FONT["body_sm"])
    search_entry.pack(side="right")

    def on_search(*_args):
        _render_mod_cards()
    search_var.trace_add("write", on_search)

    # Mod scroll alanı
    mod_scroll = ctk.CTkScrollableFrame(center, fg_color="transparent",
                                         scrollbar_button_color=COLORS["bg_elevated"],
                                         scrollbar_button_hover_color=COLORS["accent"])
    mod_scroll.pack(fill="both", expand=True, padx=10, pady=(0, 6))

    def _render_mod_cards():
        for widget in mod_scroll.winfo_children():
            widget.destroy()

        query = search_var.get().lower().strip()
        filtered = [m for m in mods if query in m.get("name", "").lower()] if query else mods

        if not beamng_directory:
            _empty_state(mod_scroll, "🎮", "BeamNG.drive Bulunamadı",
                         "Programı BeamNG.drive kurulu bir bilgisayarda çalıştırın.")
            return

        if not filtered:
            if query:
                _empty_state(mod_scroll, "🔍", "Sonuç Bulunamadı",
                             f'"{query}" ile eşleşen mod yok.')
            else:
                _empty_state(mod_scroll, "📦", "Henüz Mod Yok",
                             "Sol menüden 'Mod Ekle' butonuyla\nilk modunuzu yükleyin.")
            return

        for i, mod in enumerate(filtered):
            _create_mod_card(mod_scroll, mod, i)

    def _empty_state(parent, icon, title, desc):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(expand=True, pady=60)
        ctk.CTkLabel(frame, text=icon, font=("Segoe UI", 48)).pack()
        ctk.CTkLabel(frame, text=title, font=FONT["h2"],
                     text_color=COLORS["text_primary"]).pack(pady=(10, 4))
        ctk.CTkLabel(frame, text=desc, font=FONT["body"],
                     text_color=COLORS["text_muted"], justify="center").pack()

    def _create_mod_card(parent, mod, index):
        card = ctk.CTkFrame(parent, corner_radius=18, fg_color=COLORS["glass"],
                            border_width=1, border_color=COLORS["glass_border"], height=64)
        card.pack(pady=3, padx=6, fill="x")
        card.pack_propagate(False)

        # Sol: İkon + İsim
        left = ctk.CTkFrame(card, fg_color="transparent")
        left.pack(side="left", fill="y", padx=14)

        # Mod türüne göre ikon
        name_lower = mod.get("name", "").lower()
        if any(k in name_lower for k in ["vehicle", "car", "truck"]):
            icon = "🚗"
        elif any(k in name_lower for k in ["map", "level", "terrain"]):
            icon = "🗺️"
        elif any(k in name_lower for k in ["scenario", "mission"]):
            icon = "🎯"
        else:
            icon = "📦"

        ctk.CTkLabel(left, text=icon, font=("Segoe UI", 22)).pack(side="left", padx=(0, 10))

        name_frame = ctk.CTkFrame(left, fg_color="transparent")
        name_frame.pack(side="left", fill="y", pady=8)

        display_name = mod["name"].replace(".zip", "")
        if len(display_name) > 40:
            display_name = display_name[:37] + "..."
        ctk.CTkLabel(name_frame, text=display_name, font=FONT["body"],
                     text_color=COLORS["text_primary"], anchor="w").pack(anchor="w")

        # Boyut + Tarih satırı
        size_kb = mod.get('size', 0) / 1024
        size_text = f"{size_kb:.0f} KB" if size_kb < 1024 else f"{size_kb/1024:.1f} MB"
        ctk.CTkLabel(name_frame, text=size_text, font=FONT["small"],
                     text_color=COLORS["text_muted"], anchor="w").pack(anchor="w")

        # Sağ: Butonlar
        right = ctk.CTkFrame(card, fg_color="transparent")
        right.pack(side="right", padx=12)

        def analyze_mod(path=mod.get("path", "")):
            if not path:
                return
            _set_status("loading", "AI analiz ediyor...")

            def analyze_thread():
                try:
                    from ai_engine import ai_analyze_mod
                    result = ai_analyze_mod(path)
                    root.after(0, lambda r=result: _show_analysis(r))
                except Exception as e:
                    err_msg = f"Hata: {e}"
                    root.after(0, lambda m=err_msg: _set_status("error", m))

            def _show_analysis(result):
                msg = (
                    f"📦  {result.get('mod_name', 'Bilinmiyor')}\n"
                    f"━━━━━━━━━━━━━━━━━━━━━━\n"
                    f"📂  Tür: {result.get('mod_type', 'Bilinmiyor')}\n"
                    f"👤  Yapımcı: {result.get('author', 'Bilinmiyor')}\n"
                    f"📝  {result.get('description', '')}\n"
                    f"⭐  Kalite: {result.get('quality_score', '?')}/10\n"
                    f"✅  Tam: {'Evet' if result.get('is_complete') else 'Hayır'}\n"
                )
                issues = result.get("potential_issues", [])
                if issues:
                    msg += f"\n⚠️  Olası Sorunlar:\n"
                    for issue in issues:
                        msg += f"   • {issue}\n"
                _toast("AI Mod Analizi", msg, "accent")
                _set_status("success", "Analiz tamamlandı")

            threading.Thread(target=analyze_thread, daemon=True).start()

        ctk.CTkButton(right, text="🤖 Analiz", width=80, height=32,
                      fg_color=COLORS["glass_light"], hover_color=COLORS["accent"],
                      border_width=1, border_color=COLORS["glass_border"],
                      font=FONT["caption"], corner_radius=16,
                      command=analyze_mod).pack(side="left", padx=4)

    def update_mod_list():
        global mods
        mods = []

        if not beamng_directory:
            _render_mod_cards()
            mod_count_badge.configure(text="0")
            return

        mods = list_mods(beamng_directory)

        try:
            from ai_engine import ai_find_mods_folder
            mods_folder = ai_find_mods_folder(beamng_directory)
            if mods_folder and os.path.exists(mods_folder):
                for f in os.listdir(mods_folder):
                    if f.endswith(".zip"):
                        fp = os.path.join(mods_folder, f)
                        already = any(m.get("path") == fp for m in mods)
                        if not already:
                            mods.append({"name": f, "size": os.path.getsize(fp), "path": fp})
        except Exception:
            pass

        _render_mod_cards()
        mod_count_badge.configure(text=str(len(mods)))
        _set_status("success", f"{len(mods)} mod yüklü")

    # ═══════════════════════════════════════════════
    # SAĞ PANEL — AI SOHBET (Glass)
    # ═══════════════════════════════════════════════
    chat_panel = ctk.CTkFrame(content, width=310, fg_color=COLORS["glass"],
                              corner_radius=20, border_width=2,
                              border_color=COLORS["glass_border"])
    chat_panel.pack(side="right", fill="y", padx=(6, 0))
    chat_panel.pack_propagate(False)

    # Chat header — Glass
    chat_header = ctk.CTkFrame(chat_panel, fg_color=COLORS["glass_light"], height=52,
                               corner_radius=16, border_width=1, border_color=COLORS["glass_border"])
    chat_header.pack(fill="x", padx=8, pady=(8, 0))
    chat_header.pack_propagate(False)
    ctk.CTkLabel(chat_header, text="🤖  AI Asistan", font=FONT["h3"],
                 text_color=COLORS["text_primary"]).pack(side="left", padx=16)
    ctk.CTkLabel(chat_header, text="●  Çevrimiçi", font=FONT["small"],
                 text_color=COLORS["green"]).pack(side="right", padx=16)

    # Chat display
    chat_display = ctk.CTkTextbox(chat_panel, fg_color=COLORS["glass_light"],
                                   text_color=COLORS["text_secondary"], font=FONT["body_sm"],
                                   wrap="word", border_width=1,
                                   border_color=COLORS["glass_border"],
                                   corner_radius=16)
    chat_display.pack(fill="both", expand=True, padx=8, pady=6)
    chat_display.insert("end", "  Merhaba! 👋\n\n")
    chat_display.insert("end", "  BeamNG.drive modları hakkında\n  sorularınızı yanıtlayabilirim.\n\n")
    chat_display.insert("end", "  Örnek sorular:\n")
    chat_display.insert("end", "  • Bu mod ne işe yarar?\n")
    chat_display.insert("end", "  • Araç modları nasıl kurulur?\n")
    chat_display.insert("end", "  • Modlar çakışır mı?\n")
    chat_display.configure(state="disabled")

    # Chat input — Glass
    chat_input_frame = ctk.CTkFrame(chat_panel, fg_color=COLORS["glass_light"], height=64,
                                    corner_radius=20, border_width=1, border_color=COLORS["glass_border"])
    chat_input_frame.pack(fill="x", side="bottom", padx=8, pady=(4, 8))
    chat_input_frame.pack_propagate(False)

    chat_entry = ctk.CTkEntry(chat_input_frame, placeholder_text="Mesajınızı yazın...",
                              fg_color=COLORS["glass"], border_color=COLORS["glass_border"],
                              height=38, corner_radius=20, font=FONT["body_sm"])
    chat_entry.pack(side="left", fill="x", expand=True, padx=(12, 8), pady=13)

    def send_chat(event=None):
        msg = chat_entry.get().strip()
        if not msg:
            return
        chat_entry.delete(0, "end")

        chat_display.configure(state="normal")
        chat_display.insert("end", f"\n  🧑  {msg}\n")
        chat_display.insert("end", "  ⏳ Düşünüyor...\n")
        chat_display.configure(state="disabled")
        chat_display.see("end")

        def chat_thread():
            try:
                from ai_engine import ai_chat
                context = [{"name": m.get("name", "")} for m in mods[:10]]
                response = ai_chat(msg, context)
                root.after(0, lambda r=response: _show_response(r))
            except Exception as e:
                err_msg = f"Bağlantı hatası: {e}"
                root.after(0, lambda m=err_msg: _show_response(m))

        def _show_response(response):
            chat_display.configure(state="normal")
            # "Düşünüyor..." satırını sil
            content_text = chat_display.get("1.0", "end")
            if "⏳ Düşünüyor..." in content_text:
                idx = chat_display.search("⏳ Düşünüyor...", "1.0", "end")
                if idx:
                    line = idx.split(".")[0]
                    chat_display.delete(f"{line}.0", f"{int(line)+1}.0")
            chat_display.insert("end", f"  🤖  {response}\n")
            chat_display.configure(state="disabled")
            chat_display.see("end")

        threading.Thread(target=chat_thread, daemon=True).start()

    chat_entry.bind("<Return>", send_chat)

    send_btn = ctk.CTkButton(chat_input_frame, text="↑", width=34, height=34,
                             fg_color=COLORS["glass"],
                             hover_color=COLORS["accent"],
                             text_color=COLORS["text_primary"],
                             border_width=1, border_color=COLORS["glass_border"],
                             corner_radius=17, font=("Segoe UI", 18, "bold"),
                             command=send_chat)
    send_btn.pack(side="right", padx=(0, 12), pady=13)

    # ═══════════════════════════════════════════════
    # ALT DURUM ÇUBUĞU
    # ═══════════════════════════════════════════════
    statusbar = ctk.CTkFrame(root, height=36, fg_color=COLORS["glass"],
                             corner_radius=18, border_width=1,
                             border_color=COLORS["glass_border"])
    statusbar.pack(side="bottom", fill="x", padx=10, pady=(0, 8))
    statusbar.pack_propagate(False)

    status_dot = ctk.CTkLabel(statusbar, text="●", font=("Segoe UI", 10),
                              text_color=COLORS["green"])
    status_dot.pack(side="left", padx=(16, 6))

    status_label = ctk.CTkLabel(statusbar, text="Hazır", font=FONT["small"],
                                text_color=COLORS["text_muted"])
    status_label.pack(side="left")

    version_label = ctk.CTkLabel(statusbar, text="v1.0  •  by OSAKA  •  Groq AI", font=FONT["small"],
                                 text_color=COLORS["text_faint"])
    version_label.pack(side="right", padx=16)

    def _set_status(state, text):
        colors_map = {
            "success": COLORS["green"],
            "error": COLORS["red"],
            "warning": COLORS["orange"],
            "loading": COLORS["cyan"],
        }
        status_dot.configure(text_color=colors_map.get(state, COLORS["text_muted"]))
        status_label.configure(text=text)

    # ═══════════════════════════════════════════════
    # TOAST BİLDİRİM SİSTEMİ
    # ═══════════════════════════════════════════════
    def _toast(title, message, color_name="accent"):
        toast_color = COLORS.get(color_name, COLORS["accent"])

        # Glass efektli dış çerçeve
        toast = ctk.CTkFrame(root, fg_color=COLORS["glass"],
                             corner_radius=20,
                             border_width=1, border_color=COLORS["glass_border"])

        # Üst ince renk şeridi (status indicator)
        accent_bar = ctk.CTkFrame(toast, fg_color=toast_color, height=3,
                                   corner_radius=2)
        accent_bar.pack(fill="x", padx=16, pady=(12, 0))

        # İçerik satırı
        row = ctk.CTkFrame(toast, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=(8, 12))

        # Sol: başlık + mesaj
        text_frame = ctk.CTkFrame(row, fg_color="transparent")
        text_frame.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(text_frame, text=title, font=FONT["h3"],
                     text_color=COLORS["text_primary"]).pack(anchor="w")
        ctk.CTkLabel(text_frame, text=message, font=FONT["body_sm"],
                     text_color=COLORS["text_secondary"], justify="left",
                     wraplength=320).pack(anchor="w", pady=(2, 0))

        # Sağ: Kapat butonu — glass stil
        close_btn = ctk.CTkButton(row, text="✕", width=30, height=30,
                                  fg_color=COLORS["glass"],
                                  hover_color=COLORS["red"],
                                  text_color=COLORS["text_secondary"],
                                  border_width=1, border_color=COLORS["glass_border"],
                                  font=("Segoe UI", 12),
                                  corner_radius=15,
                                  command=toast.destroy)
        close_btn.pack(side="right", padx=(12, 0))

        toast.place(relx=0.5, rely=0.04, anchor="n")
        root.after(5000, lambda: toast.destroy() if toast.winfo_exists() else None)

    # ═══════════════════════════════════════════════
    # BAŞLANGIÇ
    # ═══════════════════════════════════════════════
    update_mod_list()

    from ai_engine import has_api_keys
    if not has_api_keys():
        ai_dot.configure(text_color=COLORS["orange"])
        root.after(600, open_settings)

    root.mainloop()