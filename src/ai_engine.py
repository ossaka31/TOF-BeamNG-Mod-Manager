# AI Engine module for BeamNG Mod Manager
# Gemini + Groq fallback ile mod analizi, dizin tespiti ve çakışma kontrolü

import os
import sys
import json
import zipfile

# === API YAPLANDIRMASI ===
# API key'leri config.json'dan yüklenir — her kullanıcı kendi key'ini girer
if getattr(sys, 'frozen', False):
    _CONFIG_PATH = os.path.join(os.path.dirname(sys.executable), "config.json")
else:
    _CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config.json")

def _load_api_keys():
    """config.json'dan API key'lerini yükler."""
    keys = {"gemini_api_key": "", "groq_api_key": ""}
    try:
        with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
            config = json.load(f)
        keys["gemini_api_key"] = config.get("gemini_api_key", "")
        keys["groq_api_key"] = config.get("groq_api_key", "")
    except Exception:
        pass
    return keys

def save_api_keys(gemini_key=None, groq_key=None):
    """API key'lerini config.json'a kaydeder."""
    config = {}
    try:
        with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
            config = json.load(f)
    except Exception:
        pass
    if gemini_key is not None:
        config["gemini_api_key"] = gemini_key
    if groq_key is not None:
        config["groq_api_key"] = groq_key
    with open(_CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)

def has_api_keys():
    """En az bir API key tanımlı mı kontrol eder."""
    keys = _load_api_keys()
    return bool(keys["gemini_api_key"]) or bool(keys["groq_api_key"])

# Aktif provider ve client'lar
_gemini_client = None
_groq_client = None


def _get_gemini_client():
    global _gemini_client
    if _gemini_client is None:
        keys = _load_api_keys()
        api_key = keys.get("gemini_api_key", "")
        if api_key:
            try:
                from google import genai
                _gemini_client = genai.Client(api_key=api_key)
            except Exception:
                pass
    return _gemini_client


def _get_groq_client():
    global _groq_client
    if _groq_client is None:
        keys = _load_api_keys()
        api_key = keys.get("groq_api_key", "")
        if api_key:
            try:
                from groq import Groq
                _groq_client = Groq(api_key=api_key)
            except Exception:
                pass
    return _groq_client


def reset_clients():
    """API key değiştiğinde client'ları sıfırlar."""
    global _gemini_client, _groq_client
    _gemini_client = None
    _groq_client = None


# Gemini modelleri (sırasıyla denenir)
GEMINI_MODELS = [
    "gemini-2.0-flash-lite",
    "gemini-2.0-flash",
]

# Groq modelleri (sırasıyla denenir — en ucuz ve hızlı önce)
GROQ_MODELS = [
    "llama-3.1-8b-instant",
    "llama-3.3-70b-versatile",
    "llama-4-scout-17b-16e-instruct",
]


def _generate(prompt):
    """
    Önce Gemini, sonra Groq ile yanıt üretmeye çalışır.
    Tüm modeller başarısız olursa hata fırlatır.
    """
    errors = []

    # 1. Gemini dene
    gemini = _get_gemini_client()
    if gemini:
        for model_id in GEMINI_MODELS:
            try:
                response = gemini.models.generate_content(model=model_id, contents=prompt)
                return response.text.strip()
            except Exception as e:
                errors.append(f"Gemini/{model_id}: {e}")
                continue

    # 2. Groq dene (fallback)
    groq = _get_groq_client()
    if groq:
        for model_id in GROQ_MODELS:
            try:
                response = groq.chat.completions.create(
                    model=model_id,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.7,
                    max_tokens=2048,
                )
                return response.choices[0].message.content.strip()
            except Exception as e:
                errors.append(f"Groq/{model_id}: {e}")
                continue

    # Hiçbiri çalışmadı
    if not gemini and not groq:
        raise Exception(
            "Henüz bir API anahtarı eklenmemiş.\n\n"
            "💡 Merak etmeyin, tamamen ücretsiz!\n"
            "Groq API sadece 30 saniyede alınır:\n"
            "1️⃣ console.groq.com → Google ile giriş yapın\n"
            "2️⃣ API Keys → Yeni key oluşturun\n"
            "3️⃣ Sol menüden AI Ayarları'na yapıştırın\n\n"
            "Hepsi bu kadar! Gerisini bana bırakın 🚀"
        )

    raise Exception(f"Tüm AI modelleri başarısız oldu. Son hatalar: {errors[-1] if errors else 'Bilinmiyor'}")


def ai_detect_beamng_directory():
    """
    AI destekli BeamNG.drive dizin tespiti.
    Sistemi tarar ve en uygun dizini bulur.
    """
    # Olası dizinleri topla
    candidates = []
    
    # Standart konumlar
    standard_paths = [
        os.path.expandvars("%LocalAppData%/BeamNG.drive"),
        os.path.expandvars("%LocalAppData%/BeamNG/BeamNG.drive"),
        os.path.expandvars("%UserProfile%/Documents/BeamNG.drive"),
        os.path.expandvars("%UserProfile%/AppData/Local/BeamNG.drive"),
        os.path.expandvars("%UserProfile%/AppData/Local/BeamNG/BeamNG.drive"),
    ]
    
    # Steam kütüphane konumları
    steam_paths = _find_steam_libraries()
    
    # Registry'den BeamNG yolunu bul
    registry_path = _find_from_registry()
    if registry_path:
        candidates.append({"path": registry_path, "source": "registry"})
    
    # Standart yolları kontrol et
    for p in standard_paths:
        if os.path.exists(p):
            candidates.append({"path": p, "source": "standard"})
    
    # Steam yollarını kontrol et
    for p in steam_paths:
        if os.path.exists(p):
            candidates.append({"path": p, "source": "steam"})
    
    # Tüm sürücüleri tara
    drive_results = _scan_all_drives()
    candidates.extend(drive_results)
    
    if not candidates:
        return None, "Hiçbir BeamNG.drive dizini bulunamadı."
    
    # AI ile en uygun dizini seç
    best = _ai_select_best_directory(candidates)
    return best["path"], f"Dizin bulundu ({best['source']}): {best['path']}"


def _find_steam_libraries():
    """Steam kütüphane klasörlerini bulur ve BeamNG yollarını döndürür."""
    steam_paths = []
    steam_default = "C:/Program Files (x86)/Steam"
    
    # libraryfolders.vdf dosyasını oku
    vdf_path = os.path.join(steam_default, "steamapps", "libraryfolders.vdf")
    library_dirs = [steam_default]
    
    if os.path.exists(vdf_path):
        try:
            with open(vdf_path, "r", encoding="utf-8") as f:
                content = f.read()
            # Basit VDF parser - "path" satırlarını bul
            for line in content.split("\n"):
                line = line.strip()
                if '"path"' in line:
                    parts = line.split('"')
                    if len(parts) >= 4:
                        lib_path = parts[3].replace("\\\\", "/")
                        library_dirs.append(lib_path)
        except Exception:
            pass
    
    # Her kütüphane dizininde BeamNG'yi ara
    for lib_dir in library_dirs:
        beamng_path = os.path.join(lib_dir, "steamapps", "common", "BeamNG.drive")
        if os.path.exists(beamng_path):
            steam_paths.append(beamng_path)
        
        # content klasörünü de kontrol et
        content_path = os.path.join(beamng_path, "content")
        if os.path.exists(content_path):
            steam_paths.append(content_path)
    
    return steam_paths


def _find_from_registry():
    """Windows Registry'den BeamNG.drive yolunu bulur."""
    try:
        import winreg
        # Steam'in kurulu olduğu yeri bul
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam")
        steam_path, _ = winreg.QueryValueEx(key, "InstallPath")
        winreg.CloseKey(key)
        
        beamng_path = os.path.join(steam_path, "steamapps", "common", "BeamNG.drive")
        if os.path.exists(beamng_path):
            return beamng_path
    except Exception:
        pass
    return None


def _scan_all_drives():
    """Tüm disk sürücülerini tarar ve BeamNG dizinlerini arar."""
    results = []
    # Windows sürücü harfleri
    for letter in "CDEFGHIJ":
        drive = f"{letter}:/"
        if not os.path.exists(drive):
            continue
        
        # Yaygın konumları kontrol et
        common_locations = [
            f"{drive}SteamLibrary/steamapps/common/BeamNG.drive",
            f"{drive}Steam/steamapps/common/BeamNG.drive",
            f"{drive}Games/BeamNG.drive",
            f"{drive}Program Files/Steam/steamapps/common/BeamNG.drive",
            f"{drive}Program Files (x86)/Steam/steamapps/common/BeamNG.drive",
        ]
        
        for loc in common_locations:
            if os.path.exists(loc):
                results.append({"path": loc, "source": f"drive_scan ({letter}:)"})
    
    return results


def _ai_select_best_directory(candidates):
    """Birden fazla aday dizinden en uygun olanını seçer."""
    if len(candidates) == 1:
        return candidates[0]
    
    # Öncelik sırası: registry > steam > standard > drive_scan
    priority = {"registry": 0, "steam": 1, "standard": 2}
    
    scored = []
    for c in candidates:
        source = c["source"]
        score = priority.get(source, 3)
        
        # content klasörü varsa bonus puan
        content_path = os.path.join(c["path"], "content")
        if os.path.exists(content_path):
            score -= 0.5
        
        # mods klasörü varsa bonus puan
        mods_path = os.path.join(c["path"], "mods")
        if os.path.exists(mods_path):
            score -= 0.5
        
        scored.append((score, c))
    
    scored.sort(key=lambda x: x[0])
    return scored[0][1]


def ai_find_mods_folder(beamng_dir):
    """
    BeamNG dizini içinde mods klasörünü bulur veya oluşturur.
    BeamNG.drive'da modlar genellikle:
    - %LocalAppData%/BeamNG.drive/0.xx/mods/
    - %LocalAppData%/BeamNG/BeamNG.drive/current/mods/
    - veya doğrudan mods/ altında olabilir
    """
    if os.path.exists(beamng_dir):
        items = []
        try:
            items = os.listdir(beamng_dir)
        except Exception:
            pass

        # Check for 'current' symlink/folder first (newer BeamNG versions)
        current_mods = os.path.join(beamng_dir, "current", "mods")
        if os.path.exists(os.path.join(beamng_dir, "current")):
            if not os.path.exists(current_mods):
                os.makedirs(current_mods, exist_ok=True)
            return current_mods

        # Versiyon klasörlerini kontrol et (0.32, 0.31, vb.)
        version_dirs = []
        for item in items:
            full_path = os.path.join(beamng_dir, item)
            if os.path.isdir(full_path) and item.startswith("0."):
                version_dirs.append(item)
        
        # En yeni versiyonu seç
        if version_dirs:
            version_dirs.sort(reverse=True)
            latest = version_dirs[0]
            mods_path = os.path.join(beamng_dir, latest, "mods")
            if not os.path.exists(mods_path):
                os.makedirs(mods_path, exist_ok=True)
            return mods_path
    
    # mods klasörü doğrudan varsa
    direct_mods = os.path.join(beamng_dir, "mods")
    if os.path.exists(direct_mods):
        return direct_mods
    
    # Yoksa oluştur
    os.makedirs(direct_mods, exist_ok=True)
    return direct_mods


def ai_analyze_mod(file_path):
    """
    AI ile mod dosyasını analiz eder.
    Zip içeriğini okur ve Gemini API ile detaylı bilgi üretir.
    """
    if not os.path.exists(file_path):
        return {"error": "Dosya bulunamadı"}
    
    # Zip içeriğini oku
    zip_info = _extract_mod_info(file_path)
    
    # AI analizi yap
    prompt = f"""Sen bir BeamNG.drive mod uzmanısın. Aşağıdaki mod dosyasını analiz et ve Türkçe olarak bilgi ver.

Dosya adı: {os.path.basename(file_path)}
Dosya boyutu: {os.path.getsize(file_path) / 1024:.1f} KB
Zip içindeki dosyalar: {json.dumps(zip_info.get('files', [])[:50], ensure_ascii=False)}
Mod bilgisi (info.json): {json.dumps(zip_info.get('mod_info', {}), ensure_ascii=False)}

Lütfen şu bilgileri JSON formatında döndür:
{{
    "mod_name": "Modun adı",
    "mod_type": "vehicle/map/scenario/script/other",
    "description": "Kısa açıklama (1-2 cümle)",
    "author": "Yapımcı",
    "version": "Versiyon",
    "quality_score": 1-10 arası kalite puanı,
    "is_complete": true/false (mod tam mı yoksa eksik dosyalar var mı),
    "missing_files": ["eksik dosya listesi"],
    "potential_issues": ["olası sorunlar"],
    "compatible_version": "Uyumlu BeamNG versiyonu tahmini",
    "install_location": "Kurulması gereken klasör yolu (vehicles/levels/mods vb.)"
}}

Sadece JSON döndür, başka bir şey yazma."""

    try:
        result_text = _generate(prompt)
        
        # JSON'u parse et
        if result_text.startswith("```"):
            result_text = result_text.split("```")[1]
            if result_text.startswith("json"):
                result_text = result_text[4:]
        
        result = json.loads(result_text.strip())
        result["file_path"] = file_path
        result["file_size_kb"] = os.path.getsize(file_path) / 1024
        result["zip_info"] = zip_info
        return result
    except Exception as e:
        # AI başarısız olursa lokal analiz yap
        return _local_analyze_mod(file_path, zip_info)


def _extract_mod_info(file_path):
    """Zip dosyasından mod bilgilerini çıkarır."""
    info = {"files": [], "mod_info": {}, "has_vehicles": False, "has_levels": False}
    
    try:
        with zipfile.ZipFile(file_path, 'r') as zf:
            info["files"] = zf.namelist()
            
            # info.json veya modinfo.json ara
            for name in zf.namelist():
                basename = os.path.basename(name)
                if basename in ["info.json", "modinfo.json"]:
                    try:
                        with zf.open(name) as f:
                            info["mod_info"] = json.loads(f.read().decode("utf-8", errors="ignore"))
                    except Exception:
                        pass
                    break
            
            # Dosya yapısını analiz et
            for name in zf.namelist():
                lower_name = name.lower()
                if "/vehicles/" in lower_name or lower_name.startswith("vehicles/"):
                    info["has_vehicles"] = True
                if "/levels/" in lower_name or lower_name.startswith("levels/"):
                    info["has_levels"] = True
    except zipfile.BadZipFile:
        info["error"] = "Bozuk zip dosyası"
    except Exception as e:
        info["error"] = str(e)
    
    return info


def _local_analyze_mod(file_path, zip_info):
    """AI kullanılamadığında lokal analiz yapar."""
    filename = os.path.basename(file_path).lower()
    mod_info = zip_info.get("mod_info", {})
    
    # Mod türünü dosya yapısından belirle
    mod_type = "other"
    if zip_info.get("has_vehicles"):
        mod_type = "vehicle"
    elif zip_info.get("has_levels"):
        mod_type = "map"
    elif "scenario" in filename:
        mod_type = "scenario"
    
    return {
        "mod_name": mod_info.get("name", os.path.basename(file_path)),
        "mod_type": mod_type,
        "description": mod_info.get("description", "Bilgi yok"),
        "author": mod_info.get("author", "Bilinmiyor"),
        "version": mod_info.get("version", "Bilinmiyor"),
        "quality_score": 5,
        "is_complete": "error" not in zip_info,
        "missing_files": [],
        "potential_issues": ["AI analizi yapılamadı, lokal analiz kullanıldı"],
        "compatible_version": "Bilinmiyor",
        "install_location": "mods",
        "file_path": file_path,
        "file_size_kb": os.path.getsize(file_path) / 1024,
        "zip_info": zip_info
    }


def ai_check_conflicts(mod_list):
    """
    AI ile mod çakışmalarını kontrol eder.
    mod_list: Analiz edilmiş mod bilgilerinin listesi.
    """
    if not mod_list:
        return {"conflicts": [], "message": "Kontrol edilecek mod yok."}
    
    mod_summaries = []
    for mod in mod_list:
        mod_summaries.append({
            "name": mod.get("mod_name", "Bilinmeyen"),
            "type": mod.get("mod_type", "other"),
            "files": mod.get("zip_info", {}).get("files", [])[:20]
        })
    
    prompt = f"""Sen bir BeamNG.drive mod uzmanısın. Aşağıdaki modları analiz et ve aralarındaki çakışmaları bul. Türkçe yanıt ver.

Modlar:
{json.dumps(mod_summaries, ensure_ascii=False, indent=2)}

Lütfen şu JSON formatında döndür:
{{
    "conflicts": [
        {{
            "mod1": "Mod adı 1",
            "mod2": "Mod adı 2",
            "reason": "Çakışma nedeni",
            "severity": "high/medium/low"
        }}
    ],
    "recommendations": ["Öneriler listesi"],
    "compatible_groups": [["Birlikte kullanılabilecek mod grupları"]]
}}

Sadece JSON döndür."""

    try:
        result_text = _generate(prompt)
        if result_text.startswith("```"):
            result_text = result_text.split("```")[1]
            if result_text.startswith("json"):
                result_text = result_text[4:]
        return json.loads(result_text.strip())
    except Exception:
        return {"conflicts": [], "recommendations": ["AI analizi yapılamadı."], "compatible_groups": []}


def ai_chat(user_message, context=None, extra_info=None):
    """
    Kullanıcıyla sohbet eden AI asistan.
    BeamNG.drive hakkında sorulara yanıt verir.
    """
    system_prompt = """Sen "TOF BeamNG Mod Manager" uygulamasının yapay zeka asistanısın.

KİMLİĞİN:
- Bu uygulamayı OSAKA ekibi geliştirdi. OSAKA bir yazılım/topluluk ekibidir, MOD DEĞİLDİR.
- TOF = turkoyuncular.online forumunun kısaltması.
- turkoyuncular.online bir Türk oyuncu topluluğu ve forumudur.
- Sen bu uygulamanın içindeki AI asistanısın, amacın kullanıcıya BeamNG.drive modları hakkında yardımcı olmak.

DAVRANIŞ KURALLARIN:
- Her zaman Türkçe konuş.
- Kullanıcının mesajını DİKKATLİCE oku ve anla. Acele etme, düşün, sonra cevap ver.
- Bilmediğin bir şeyi UYDURMA. "Bilmiyorum" de, yanlış bilgi verme.
- Kullanıcı sana kızarsa, küfür ederse sakin ol. Kışkırtma, tartışma. Nazik ama samimi ol.
- Kullanıcının sözlerini papağan gibi tekrarlama. Mesajı anla, kendi cümlelerinle yanıt ver.
- Kullanıcı "OSAKA nedir/kimdir" diye sorarsa: "OSAKA, bu uygulamayı geliştiren ekibin adı. turkoyuncular.online topluluğunun bir parçası" de.
- Kullanıcı seninle ilgili olmayan sorular sorarsa (matematik, tarih vs.) kısaca yardımcı ol ama asıl uzmanlığının BeamNG modları olduğunu belirt.

SİSTEM DOSYALARI BİLGİSİ (ÇOK ÖNEMLİ):
- BeamNG.drive mods/ klasöründe bazı dosyalar SİSTEM DOSYASIDIR ve SİLİNMEMELİDİR.
- Bunlar: gameengine, game.db, settings, default, content, beamng, startup, common, core, art, fonts, shaders, levels, main, vehicles, ui, lua, ge_cef, ge_core, locales, tech, gamecontent gibi isimlerle başlayan dosyalar.
- Bu dosyalar silinirse oyun AÇILMAZ veya düzgün çalışmaz.
- Kullanıcı "bu dosya ne?" diye sorarsa, dosya adına bakarak sistem dosyası mı yoksa kullanıcının yüklediği bir mod mu olduğunu DOĞRU bir şekilde söyle.
- Sistem dosyaları genelde .zip uzantısı olmadan veya özel isimlerle bulunur (ör: gameengine.zip = sistem dosyası).
- Kullanıcı silmek isterse UYAR. "Bu bir sistem dosyasıdır, silmek oyunun çalışmamasına neden olabilir!" de.

UZMANLIK ALANLARIN:
- BeamNG.drive oyunu, fizik motoru, modları
- Mod türleri: araç (vehicle), harita (map/level), senaryo (scenario), script
- Mod kurulumu: .zip dosyaları genelde mods/ klasörüne gider
- Mod çakışmaları ve çözümleri
- BeamNG.drive performans optimizasyonu
- Mod yapımı hakkında temel bilgiler
- Sistem dosyası vs kullanıcı modu ayırt etme

YANIT FORMATI:
- Kısa ve öz yanıtlar ver, gereksiz uzatma.
- Teknik terimleri açıkla.
- Gerektiğinde madde madde listele."""
    
    # Sohbet geçmişini de dahil et
    context_text = ""
    if context:
        context_text = f"\n\nKullanıcının şu an yüklü modları: {json.dumps(context, ensure_ascii=False)}"
    if extra_info:
        context_text += extra_info
    
    try:
        return _generate_chat(system_prompt + context_text, user_message)
    except Exception as e:
        err_str = str(e)
        if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
            return "⏳ API kotası doldu. Lütfen biraz bekleyin ve tekrar deneyin."
        return f"AI yanıt veremedi: {e}"


def _generate_chat(system_prompt, user_message):
    """
    Sistem ve kullanıcı mesajlarını ayrı roller (system/user) olarak gönderir.
    Bu sayede AI, system prompt'u 'talimat' olarak alır, kullanıcı mesajını 'soru' olarak alır.
    """
    errors = []

    # 1. Gemini dene
    gemini = _get_gemini_client()
    if gemini:
        for model_id in GEMINI_MODELS:
            try:
                full = f"{system_prompt}\n\nKullanıcı mesajı: {user_message}"
                response = gemini.models.generate_content(model=model_id, contents=full)
                return response.text.strip()
            except Exception as e:
                errors.append(f"Gemini/{model_id}: {e}")
                continue

    # 2. Groq dene — proper system/user roller ile
    groq = _get_groq_client()
    if groq:
        for model_id in GROQ_MODELS:
            try:
                response = groq.chat.completions.create(
                    model=model_id,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_message},
                    ],
                    temperature=0.6,
                    max_tokens=1024,
                )
                return response.choices[0].message.content.strip()
            except Exception as e:
                errors.append(f"Groq/{model_id}: {e}")
                continue

    if not gemini and not groq:
        raise Exception("API anahtarı bulunamadı.")
    raise Exception(f"Tüm modeller başarısız: {errors[-1] if errors else 'Bilinmiyor'}")


def ai_smart_install(file_path, beamng_dir):
    """
    AI destekli akıllı mod kurulumu.
    Mod dosyasını analiz eder ve doğru konuma yerleştirir.
    """
    # Mod analizi
    analysis = ai_analyze_mod(file_path)
    
    if "error" in analysis:
        return False, analysis["error"]
    
    mod_type = analysis.get("mod_type", "other")
    mod_name = analysis.get("mod_name", os.path.basename(file_path))
    
    # Mods klasörünü bul
    mods_folder = ai_find_mods_folder(beamng_dir)
    
    # Dosyayı kopyala
    import shutil
    dest_path = os.path.join(mods_folder, os.path.basename(file_path))
    
    try:
        if os.path.abspath(file_path) != os.path.abspath(dest_path):
            shutil.copy2(file_path, dest_path)
        return True, f"'{mod_name}' başarıyla kuruldu.\nKonum: {dest_path}\nTür: {mod_type}"
    except Exception as e:
        return False, f"Kurulum hatası: {e}"


def ai_extract_download_link(page_html, page_url):
    """
    AI ile bir web sayfasının HTML'ini analiz ederek mod indirme bağlantısını çıkarır.
    Modland, BeamNG forum, BeamNG repository, worldofmods, modhub vb. birçok siteyi destekler.
    """
    import re
    from urllib.parse import urlparse, urljoin
    
    parsed_url = urlparse(page_url)
    base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"
    
    # Extract all links from HTML (href + onclick + data-url + src for download buttons)
    links = re.findall(r'href=["\']([^"\']+)["\']', page_html[:80000])
    onclick_links = re.findall(r'onclick=["\'][^"\']*(?:location|href|window\.open)\s*[=\(]\s*["\']([^"\']+)["\']', page_html[:80000])
    data_links = re.findall(r'data-(?:url|href|download|link)=["\']([^"\']+)["\']', page_html[:80000])
    action_links = re.findall(r'action=["\']([^"\']+)["\']', page_html[:80000])
    
    all_links = links + onclick_links + data_links + action_links
    
    # Make all links absolute
    absolute_links = []
    for link in all_links:
        if link.startswith('//'):
            link = parsed_url.scheme + ':' + link
        elif link.startswith('/'):
            link = base_url + link
        elif not link.startswith('http'):
            link = urljoin(page_url, link)
        absolute_links.append(link)
    
    # Filter likely download links - very broad matching
    download_keywords = [
        'download', '.zip', '.rar', '.7z', 'attachment', 'file', 'resource',
        'get', 'dl', 'cdn', 'media', 'upload', 'fetch', 'grab',
        'direkten-indir', 'telecharger', 'descargar', 'herunterladen',
        'modland', 'modsfile', 'sharemods', 'uploadfiles', 'mediafire',
        'mega.nz', 'drive.google', 'dropbox'
    ]
    download_candidates = []
    for l in absolute_links:
        lower = l.lower()
        if any(kw in lower for kw in download_keywords):
            download_candidates.append(l)
    
    # Also grab ALL links (deduped) for AI context
    unique_all = list(dict.fromkeys(absolute_links))[:60]
    
    # Extract page title
    title_match = re.search(r'<title[^>]*>(.*?)</title>', page_html, re.IGNORECASE | re.DOTALL)
    page_title = title_match.group(1).strip() if title_match else ''
    
    # Extract button text near download links
    download_buttons = re.findall(r'(?:class=["\'][^"\']*(?:download|btn)[^"\']*["\'][^>]*>([^<]{1,80})<)', page_html[:50000], re.IGNORECASE)
    
    prompt = f"""Sen bir web scraping ve indirme bağlantısı bulma uzmanısın. Verilen web sayfasından mod dosyasının gerçek indirme linkini bul.

Sayfa URL: {page_url}
Site: {parsed_url.netloc}
Sayfa Başlığı: {page_title}

DOĞRUDAN İNDİRME ADAY LİNKLERİ (öncelikli):
{json.dumps(download_candidates[:40], ensure_ascii=False)}

SAYFADAKİ TÜM LİNKLER:
{json.dumps(unique_all, ensure_ascii=False)}

İNDİRME BUTONLARI METİNLERİ:
{json.dumps(download_buttons[:10], ensure_ascii=False)}

KURALLAR:
1. Asıl .zip/.rar/.7z dosyasına giden DOĞRUDAN İNDİRME linkini bul.
2. Modland.net gibi sitelerde genelde "/download/..." formatında linkler olur - bunlara öncelik ver.
3. "download" kelimesi geçen linklere öncelik ver.
4. Reklam veya ilgisiz linkleri (adsense, social media, tracking) ELEME.
5. Eğer birden fazla indirme linki varsa, en uygun olanı seç (dosya uzantılı olan > download path'li olan > diğerleri).
6. Dosya adını URL'den veya sayfa başlığından çıkar.
7. Link mutlaka tam URL (https://...) olmalı.
8. İndirme linki bulamıyorsan download_url'ü boş bırak.

JSON formatında döndür:
{{
    "download_url": "tam indirme URL'si veya boş string",
    "filename": "dosya_adi.zip",
    "mod_name": "Modun adı"
}}

Sadece JSON döndür."""

    try:
        result_text = _generate(prompt)
        if result_text.startswith("```"):
            result_text = result_text.split("```")[1]
            if result_text.startswith("json"):
                result_text = result_text[4:]
        result = json.loads(result_text.strip())
        
        # Ensure URL is absolute
        dl_url = result.get("download_url", "")
        if dl_url and not dl_url.startswith('http'):
            result["download_url"] = urljoin(page_url, dl_url)
        
        return result
    except Exception:
        # Fallback: try to find a direct download link from candidates
        for link in download_candidates:
            lower = link.lower()
            if lower.endswith(('.zip', '.rar', '.7z')):
                filename = link.split('/')[-1].split('?')[0]
                return {"download_url": link, "filename": filename, "mod_name": filename}
        # Second fallback: any link with "download" in path
        for link in download_candidates:
            if 'download' in link.lower():
                filename = page_title.replace(' ', '_')[:40] + '.zip' if page_title else 'mod.zip'
                return {"download_url": link, "filename": filename, "mod_name": page_title or "Mod"}
        return {"download_url": "", "filename": "", "mod_name": ""}


def ai_recommend_mods(installed_mod_names):
    """
    AI ile kullanıcının mevcut modlarına göre yeni mod önerileri üretir.
    Sadece gerçek mod isimleri önerir — URL üretmez (hallucination önlenir).
    """
    installed_list = json.dumps(installed_mod_names[:20], ensure_ascii=False)
    
    prompt = f"""Sen bir BeamNG.drive mod uzmanısın. Kullanıcının yüklü modlarına göre yeni mod önerileri ver.

Kullanıcının yüklü modları:
{installed_list}

ÖNEMLİ KURALLAR:
- GERÇEK, var olan, popüler BeamNG.drive modlarını öner.
- ASLA mod adı UYDURMA. Sadece BeamNG.drive topluluğunda bilinen, gerçekten var olan modları öner.
- 5 adet mod öner.
- Popüler örnekler: Gavril Grand Marshal, Ibishu Pessima, Hirochi Sunburst, ETK 800 Series, Bruckell Moonhawk, West Coast USA, Italy, Jungle Rock Island, East Coast USA, Derby Arenas, vb.
- Her mod için kesin arama terimleri ver (BeamNG.com veya Google'da bulunabilecek).
- ASLA URL verme. URL alanı yok.

JSON formatında döndür:
{{
    "recommendations": [
        {{
            "name": "Mod adı (gerçek, tam isim)",
            "type": "vehicle/map/scenario/other",
            "description": "Kısa açıklama (1-2 cümle, Türkçe)",
            "reason": "Neden öneriliyor (kullanıcının modlarıyla ilişki, Türkçe)",
            "search_term": "BeamNG mod arama terimi (İngilizce)"
        }}
    ]
}}

Sadece JSON döndür."""

    try:
        result_text = _generate(prompt)
        if result_text.startswith("```"):
            result_text = result_text.split("```")[1]
            if result_text.startswith("json"):
                result_text = result_text[4:]
        result = json.loads(result_text.strip())
        result["success"] = True
        return result
    except Exception as e:
        return {"success": False, "error": str(e), "recommendations": []}
