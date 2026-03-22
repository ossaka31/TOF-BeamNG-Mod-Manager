# Logic module for the BeamNG Mod Manager

import os
import json
import subprocess
import zipfile

def detect_beamng_directory():
    """
    AI destekli BeamNG dizin tespiti.
    Önce AI motoru ile gelişmiş tarama yapar, başarısız olursa lokal yöntem kullanır.
    """
    try:
        from ai_engine import ai_detect_beamng_directory
        path, message = ai_detect_beamng_directory()
        if path:
            print(message)
            return path
    except Exception as e:
        print(f"AI dizin tespiti başarısız: {e}")

    # Fallback: Lokal tarama
    search_paths = [
        os.path.expandvars("%LocalAppData%/BeamNG.drive/"),
        "C:/Program Files (x86)/Steam/steamapps/common/BeamNG.drive/",
        "D:/SteamLibrary/steamapps/common/BeamNG.drive/",
        "E:/SteamLibrary/steamapps/common/BeamNG.drive/",
        os.path.expandvars("%UserProfile%/Documents/BeamNG.drive/")
    ]

    for path in search_paths:
        if os.path.exists(path):
            print(f"BeamNG dizini bulundu: {path}")
            return path

    # Son çare: LocalAppData altında oluştur
    default_path = os.path.expandvars("%LocalAppData%/BeamNG.drive/")
    if not os.path.exists(default_path):
        try:
            os.makedirs(default_path)
            print(f"Varsayılan dizin oluşturuldu: {default_path}")
        except Exception as e:
            print(f"Varsayılan dizin oluşturulamadı: {e}")
            return None

    return default_path

def select_and_save_directory():
    """
    Kullanıcının seçtiği dizini kaydeder. Eğer kullanıcı seçim yapmazsa varsayılan bir dizin döndürür.

    Returns:
        str: Seçilen veya varsayılan dizin yolu.
    """
    default_path = os.path.expandvars("%UserProfile%/Documents/BeamNG.drive/")
    try:
        with open("config.json", "w") as config_file:
            json.dump({"beamng_directory": default_path}, config_file)
        print(f"Varsayılan dizin kaydedildi: {default_path}")
        return default_path
    except Exception as e:
        print(f"Dizin kaydedilemedi: {e}")

    return None

def load_saved_directory():
    """
    Daha önce kaydedilmiş dizini yükler.

    Returns:
        str: Kaydedilmiş dizin yolu veya None.
    """
    try:
        with open("config.json", "r") as config_file:  # Updated path
            config = json.load(config_file)
            saved_path = config.get("beamng_directory")
            if saved_path and os.path.exists(saved_path):
                print(f"Kaydedilmiş dizin yüklendi: {saved_path}")
                return saved_path
    except FileNotFoundError:
        print("config.json dosyası bulunamadı. Lütfen bir dizin seçin ve kaydedin.")  # Improved message
    except Exception as e:
        print(f"Dizin yüklenirken hata: {e}")

    return None

def list_mods(directory):
    """
    List all .zip files in the specified directory.
    Args:
        directory (str): Path to the directory to scan for mods.
    Returns:
        list: A list of dictionaries containing mod details (name, size, date).
    """
    mods = []
    try:
        for file_name in os.listdir(directory):
            if file_name.endswith(".zip"):
                file_path = os.path.join(directory, file_name)
                mod_info = {
                    "name": file_name,
                    "size": os.path.getsize(file_path),
                    "date": os.path.getmtime(file_path)
                }
                mods.append(mod_info)
    except Exception as e:
        print(f"Error listing mods: {e}")
    return mods

def analyze_mod_zip(file_path):
    """
    Bir modun .zip dosyasını analiz eder ve detaylı bilgi çıkarır.

    Args:
        file_path (str): Modun .zip dosyasının yolu.

    Returns:
        dict: Modun detayları (isim, yapımcı, versiyon, thumbnail yolu).
    """
    mod_details = {
        "name": None,
        "author": None,
        "version": None,
        "thumbnail": None,
        "status": "Sağlam"  # Varsayılan olarak sağlam kabul edilir
    }

    try:
        with zipfile.ZipFile(file_path, 'r') as mod_zip:
            # info.json veya modinfo.json dosyasını ara
            for info_file in ["info.json", "modinfo.json"]:
                if info_file in mod_zip.namelist():
                    with mod_zip.open(info_file) as info:
                        data = json.load(info)
                        mod_details["name"] = data.get("name", "Bilinmeyen Mod")
                        mod_details["author"] = data.get("author", "Bilinmeyen Yapımcı")
                        mod_details["version"] = data.get("version", "1.0")
                        break

            # thumbnail.png veya preview.jpg dosyasını ara ve temp/ klasörüne çıkar
            for image_file in ["thumbnail.png", "preview.jpg"]:
                if image_file in mod_zip.namelist():
                    temp_dir = "temp"
                    os.makedirs(temp_dir, exist_ok=True)
                    thumbnail_path = os.path.join(temp_dir, os.path.basename(image_file))
                    with open(thumbnail_path, "wb") as thumbnail:
                        thumbnail.write(mod_zip.read(image_file))
                    mod_details["thumbnail"] = thumbnail_path
                    break

    except zipfile.BadZipFile:
        mod_details["status"] = "Bozuk Arşiv"
    except Exception as e:
        print(f"Hata: {e}")
        mod_details["status"] = "Hata"

    return mod_details

def toggle_mod_status(file_path, enable=True):
    """
    Modun aktif/pasif durumunu değiştirir.

    Args:
        file_path (str): Modun tam dosya yolu.
        enable (bool): True ise modu aktif yapar, False ise pasif yapar.

    Returns:
        bool: İşlem başarılıysa True, aksi halde False.
    """
    try:
        if enable:
            # .disabled uzantısını kaldır
            if file_path.endswith(".disabled"):
                new_path = file_path[:-9]
                os.rename(file_path, new_path)
        else:
            # .disabled uzantısı ekle
            if not file_path.endswith(".disabled"):
                new_path = file_path + ".disabled"
                os.rename(file_path, new_path)
        return True
    except PermissionError:
        print("Oyun açıkken mod değiştiremezsiniz.")
        return False
    except Exception as e:
        print(f"Hata: {e}")
        return False

def launch_beamng():
    """
    BeamNG.drive oyununu başlatır.
    """
    try:
        subprocess.Popen(["steam://rungameid/284160"], shell=True)
    except Exception as e:
        print(f"BeamNG başlatılamadı: {e}")

def get_default_mod_directory(mod_type):
    """
    Mod türüne göre varsayılan yükleme dizinini döndürür.

    Args:
        mod_type (str): Modun türü ("vehicle", "map", "scenario", vb.).

    Returns:
        str: Varsayılan mod dizini veya None.
    """
    base_paths = [
        os.path.expandvars("%LocalAppData%/BeamNG.drive/current"),
        "C:/Program Files (x86)/Steam/steamapps/common/BeamNG.drive/content"
    ]

    subfolders = {
        "vehicle": "vehicles",
        "map": "levels",
        "scenario": "scenarios",
        "script": "scripts"
    }

    for base_path in base_paths:
        if os.path.exists(base_path):
            subfolder = subfolders.get(mod_type, "")
            target_path = os.path.join(base_path, subfolder)
            if os.path.exists(target_path):
                return target_path
            else:
                # Alt dizin yoksa oluştur
                try:
                    os.makedirs(target_path)
                    print(f"'{subfolder}' alt dizini oluşturuldu: {target_path}")
                    return target_path
                except Exception as e:
                    print(f"Dizin oluşturulamadı: {e}")

    print("Hata: Uygun bir BeamNG mod dizini bulunamadı. Lütfen manuel olarak bir dizin seçin.")
    return None

def move_mod_to_directory(mod_path, mod_type):
    """
    Modu türüne göre doğru dizine taşır.

    Args:
        mod_path (str): Modun tam dosya yolu.
        mod_type (str): Modun türü ("vehicle", "map", "scenario", vb.).

    Returns:
        bool: İşlem başarılıysa True, aksi halde False.
    """
    target_directory = get_default_mod_directory(mod_type)

    if not target_directory:
        print("Hedef dizin bulunamadı. Lütfen manuel olarak seçin.")
        return False

    try:
        if not os.path.exists(target_directory):
            os.makedirs(target_directory)

        mod_name = os.path.basename(mod_path)
        target_path = os.path.join(target_directory, mod_name)
        os.rename(mod_path, target_path)
        print(f"{mod_name} başarıyla {target_directory} dizinine taşındı.")
        return True
    except Exception as e:
        print(f"Mod taşınırken hata oluştu: {e}")
        return False

def detect_mod_type(file_path):
    """
    Mod dosyasının türünü algılar.

    Args:
        file_path (str): Mod dosyasının yolu.

    Returns:
        str: Mod türü ("vehicle", "map", "scenario", "script") veya None.
    """
    if file_path.endswith(".zip"):
        if "vehicle" in file_path.lower():
            return "vehicle"
        elif "map" in file_path.lower() or "level" in file_path.lower():
            return "map"
        elif "scenario" in file_path.lower():
            return "scenario"
        elif "script" in file_path.lower():
            return "script"
    return None

