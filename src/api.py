# Python API Bridge for pywebview — exposes backend functions to JS frontend
import os
import sys
import json
import shutil
import base64
import webbrowser
import zipfile
import re

# Ensure src is on path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from logic import detect_beamng_directory, load_saved_directory


class Api:
    """pywebview JS-Python bridge. All public methods are callable from JS."""

    def __init__(self):
        self.beamng_directory = None  # User data dir (e.g. %LocalAppData%/BeamNG/BeamNG.drive)
        self.game_install_dir = None  # Steam install dir (e.g. Steam/.../BeamNG.drive)
        self._init_directory()

    def _init_directory(self):
        self.beamng_directory = load_saved_directory()
        if not self.beamng_directory:
            self.beamng_directory = detect_beamng_directory()
        self.game_install_dir = self._find_game_install()

    def _find_game_install(self):
        """Find the Steam/game installation directory."""
        candidates = [
            "C:/Program Files (x86)/Steam/steamapps/common/BeamNG.drive",
            "C:/Program Files/Steam/steamapps/common/BeamNG.drive",
            "D:/SteamLibrary/steamapps/common/BeamNG.drive",
            "D:/Steam/steamapps/common/BeamNG.drive",
            "E:/SteamLibrary/steamapps/common/BeamNG.drive",
        ]
        for p in candidates:
            if os.path.exists(p) and os.path.exists(os.path.join(p, "content")):
                return p
        return None

    def _get_user_mods_dir(self):
        """Get the correct user data mods directory."""
        # BeamNG user mods go in: %LocalAppData%/BeamNG/BeamNG.drive/current/mods/
        # or %LocalAppData%/BeamNG/BeamNG.drive/0.xx/mods/
        user_data_paths = [
            os.path.expandvars("%LocalAppData%/BeamNG/BeamNG.drive"),
            os.path.expandvars("%LocalAppData%/BeamNG.drive"),
            os.path.expandvars("%UserProfile%/AppData/Local/BeamNG/BeamNG.drive"),
        ]

        for base in user_data_paths:
            if not os.path.exists(base):
                continue
            # Check for 'current' folder first
            current_mods = os.path.join(base, "current", "mods")
            if os.path.exists(os.path.join(base, "current")):
                os.makedirs(current_mods, exist_ok=True)
                return current_mods
            # Check for versioned folders (0.32, 0.31, etc.)
            try:
                items = os.listdir(base)
                version_dirs = sorted([d for d in items if d.startswith("0.") and os.path.isdir(os.path.join(base, d))], reverse=True)
                if version_dirs:
                    mods_path = os.path.join(base, version_dirs[0], "mods")
                    os.makedirs(mods_path, exist_ok=True)
                    return mods_path
            except Exception:
                pass

        # Fallback: game install dir mods
        if self.game_install_dir:
            mods = os.path.join(self.game_install_dir, "mods")
            os.makedirs(mods, exist_ok=True)
            return mods

        return None

    # ─── Mod Operations ───

    def get_directory_info(self):
        """Return current BeamNG directory info."""
        if self.beamng_directory:
            short = self.beamng_directory.replace("\\", "/").split("/")[-1]
            return {"found": True, "path": self.beamng_directory, "short": short}
        return {"found": False, "path": "", "short": "Bulunamadı"}

    def analyze_mod(self, path):
        """AI-analyze a mod file."""
        try:
            from ai_engine import ai_analyze_mod
            return ai_analyze_mod(path)
        except Exception as e:
            return {"error": str(e)}

    def check_conflicts(self):
        """Check conflicts between all installed mods."""
        try:
            from ai_engine import ai_analyze_mod, ai_check_conflicts
            mods = self.get_mods()
            analyzed = []
            for mod in mods:
                result = ai_analyze_mod(mod.get("path", ""))
                if "error" not in result:
                    analyzed.append(result)
            return ai_check_conflicts(analyzed)
        except Exception as e:
            return {"error": str(e)}

    def add_mod(self, file_path):
        """Install a mod to user data mods folder."""
        if not file_path:
            return {"success": False, "message": "Dosya seçilmedi."}
        try:
            return self._install_mod_zip(file_path)
        except Exception as e:
            return {"success": False, "message": str(e)}

    # ─── AI Chat ───

    def chat(self, message):
        """Send a chat message to AI assistant."""
        try:
            from ai_engine import ai_chat
            mods = self.get_mods()
            mods_dir = self._get_user_mods_dir() or "Bilinmiyor"
            context = []
            for m in mods[:15]:
                mod_entry = {
                    "name": m.get("name", ""),
                    "path": m.get("path", ""),
                    "size_mb": round(m.get("size", 0) / (1024 * 1024), 1)
                }
                context.append(mod_entry)
            # Add system info to context
            extra_info = f"\n\nMod dizini: {mods_dir}\nToplam mod sayısı: {len(mods)}"
            if self.game_install_dir:
                extra_info += f"\nOyun kurulum dizini: {self.game_install_dir}"
            return {"response": ai_chat(message, context, extra_info)}
        except Exception as e:
            return {"response": f"AI yanıt veremedi: {e}"}

    # ─── Settings ───

    def has_api_keys(self):
        """Check if any API key is configured."""
        try:
            from ai_engine import has_api_keys
            return has_api_keys()
        except Exception:
            return False

    def get_api_keys(self):
        """Get current API keys (masked)."""
        try:
            from ai_engine import _load_api_keys
            keys = _load_api_keys()
            return {
                "groq": keys.get("groq_api_key", ""),
                "gemini": keys.get("gemini_api_key", ""),
            }
        except Exception:
            return {"groq": "", "gemini": ""}

    def save_api_keys(self, groq_key, gemini_key):
        """Save API keys to config."""
        try:
            from ai_engine import save_api_keys, reset_clients
            save_api_keys(gemini_key=gemini_key, groq_key=groq_key)
            reset_clients()
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def pick_file(self):
        """Open native file dialog and return selected path."""
        import webview
        result = webview.windows[0].create_file_dialog(
            webview.OPEN_DIALOG,
            file_types=('Mod Dosyaları (*.zip)',),
        )
        if result and len(result) > 0:
            return result[0]
        return None

    # ─── File Operations ───

    def get_mods(self):
        """Return list of installed mods from user data mods folder."""
        mods = []
        mods_dir = self._get_user_mods_dir()
        if not mods_dir or not os.path.exists(mods_dir):
            return []
        try:
            for f in os.listdir(mods_dir):
                fp = os.path.join(mods_dir, f)
                if os.path.isfile(fp) and not f.startswith('.'):
                    mods.append({
                        "name": f,
                        "size": os.path.getsize(fp),
                        "path": fp
                    })
        except Exception as e:
            print(f"Error listing mods: {e}")
        return mods

    def _get_mods_dir(self):
        """Get the mods directory path (alias for _get_user_mods_dir)."""
        return self._get_user_mods_dir()

    def rename_mod(self, old_path, new_name):
        """Rename a mod file."""
        if not old_path or not os.path.exists(old_path):
            return {"success": False, "message": "Dosya bulunamadı."}
        try:
            directory = os.path.dirname(old_path)
            new_path = os.path.join(directory, new_name)
            if os.path.exists(new_path):
                return {"success": False, "message": "Bu isimde bir dosya zaten var."}
            os.rename(old_path, new_path)
            return {"success": True, "new_path": new_path, "old_name": os.path.basename(old_path)}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def delete_mod(self, file_path):
        """Delete a mod file (moves to trash/backup first)."""
        if not file_path or not os.path.exists(file_path):
            return {"success": False, "message": "Dosya bulunamadı."}
        try:
            # Create backup OUTSIDE the mods folder
            trash_base = os.path.expandvars("%LocalAppData%/BeamNG/BeamNG.drive/.mod_trash")
            os.makedirs(trash_base, exist_ok=True)
            backup_path = os.path.join(trash_base, os.path.basename(file_path))
            shutil.move(file_path, backup_path)
            return {"success": True, "backup_path": backup_path}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def toggle_mod(self, file_path):
        """Enable/disable a mod by toggling .disabled extension."""
        if not file_path or not os.path.exists(file_path):
            return {"success": False, "message": "Dosya bulunamadı."}
        try:
            if file_path.endswith('.disabled'):
                new_path = file_path[:-9]  # Remove .disabled
                os.rename(file_path, new_path)
                return {"success": True, "message": f"Mod aktif edildi: {os.path.basename(new_path)}"}
            else:
                new_path = file_path + '.disabled'
                os.rename(file_path, new_path)
                return {"success": True, "message": f"Mod pasif edildi: {os.path.basename(new_path)}"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def export_mod(self, file_path):
        """Copy mod to Desktop."""
        if not file_path or not os.path.exists(file_path):
            return {"success": False, "message": "Dosya bulunamadı."}
        try:
            desktop = os.path.join(os.path.expanduser('~'), 'Desktop')
            dest = os.path.join(desktop, os.path.basename(file_path))
            shutil.copy2(file_path, dest)
            return {"success": True, "dest": dest}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def undo_action(self, action_json):
        """Undo a previous action."""
        try:
            action = json.loads(action_json)
            action_type = action.get('type')

            if action_type == 'delete':
                # Restore from trash
                backup = action.get('path')
                original = action.get('originalPath')
                if backup and os.path.exists(backup):
                    shutil.move(backup, original)
                    return {"success": True, "message": f"'{action.get('name', 'Dosya')}' geri yüklendi."}
                return {"success": False, "message": "Yedek dosya bulunamadı."}

            elif action_type == 'rename':
                old_path = action.get('oldPath')
                old_name = action.get('oldName')
                if old_path and os.path.exists(old_path):
                    directory = os.path.dirname(old_path)
                    restore_path = os.path.join(directory, old_name)
                    os.rename(old_path, restore_path)
                    return {"success": True, "message": f"İsim geri alındı: '{old_name}'"}
                return {"success": False, "message": "Dosya bulunamadı."}

            return {"success": False, "message": "Bilinmeyen işlem türü."}
        except Exception as e:
            return {"success": False, "message": str(e)}

    # ─── Open URL in browser ───

    def open_url(self, url):
        """Open a URL in the user's default browser."""
        if url and url.startswith(('http://', 'https://')):
            webbrowser.open(url)

    # ─── Drag & Drop Install (chunked for large files) ───

    def install_dropped_start(self, filename):
        """Start a chunked drop install — create temp file and return handle."""
        if not filename:
            return {"success": False, "message": "Dosya adı boş."}
        mods_dir = self._get_user_mods_dir()
        if not mods_dir:
            return {"success": False, "message": "Mods klasörü bulunamadı."}

        safe_name = re.sub(r'[<>:"/\\|?*]', '_', filename)
        import tempfile
        tmp_fd, tmp_path = tempfile.mkstemp(suffix='.tmp', dir=mods_dir)
        os.close(tmp_fd)
        self._drop_tmp = tmp_path
        self._drop_dest = os.path.join(mods_dir, safe_name)
        self._drop_mods_dir = mods_dir
        self._drop_filename = safe_name
        return {"success": True, "tmp": tmp_path}

    def install_dropped_chunk(self, chunk_b64):
        """Append a base64 chunk to the temp file."""
        try:
            data = base64.b64decode(chunk_b64)
            with open(self._drop_tmp, 'ab') as f:
                f.write(data)
            return {"success": True}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def install_dropped_finish(self):
        """Finalize chunked drop install — rename temp to dest and validate."""
        try:
            tmp = self._drop_tmp
            dest = self._drop_dest
            mods_dir = self._drop_mods_dir
            safe_name = self._drop_filename

            if os.path.exists(dest):
                os.replace(tmp, dest)
            else:
                os.rename(tmp, dest)

            mod_type = self._detect_mod_type_from_zip(dest)
            validation = self._validate_mod_zip(dest)

            return {
                "success": True,
                "message": f"'{safe_name}' başarıyla kuruldu.",
                "details": {
                    "filename": safe_name,
                    "mod_type": mod_type,
                    "dest_path": dest,
                    "mods_dir": mods_dir
                },
                "validation": validation
            }
        except Exception as e:
            # Clean up temp on failure
            try:
                if hasattr(self, '_drop_tmp') and os.path.exists(self._drop_tmp):
                    os.unlink(self._drop_tmp)
            except Exception:
                pass
            return {"success": False, "message": str(e)}

    def install_dropped_mod(self, filename, base64_data):
        """Install a mod from base64-encoded file data (drag & drop, small files)."""
        if not filename:
            return {"success": False, "message": "Dosya adı boş."}
        if not base64_data:
            return {"success": False, "message": "Dosya verisi alınamadı. Dosya çok büyük olabilir."}

        try:
            mods_dir = self._get_user_mods_dir()
            if not mods_dir:
                return {"success": False, "message": "Mods klasörü bulunamadı."}

            # Sanitize filename
            safe_name = re.sub(r'[<>:"/\\|?*]', '_', filename)
            dest_path = os.path.join(mods_dir, safe_name)

            # Decode base64 and write file
            file_bytes = base64.b64decode(base64_data)
            with open(dest_path, 'wb') as f:
                f.write(file_bytes)

            # Detect mod type and validate
            mod_type = self._detect_mod_type_from_zip(dest_path)
            validation = self._validate_mod_zip(dest_path)

            return {
                "success": True,
                "message": f"'{safe_name}' başarıyla kuruldu.",
                "details": {
                    "filename": safe_name,
                    "mod_type": mod_type,
                    "dest_path": dest_path,
                    "mods_dir": mods_dir
                },
                "validation": validation
            }
        except Exception as e:
            return {"success": False, "message": str(e)}

    def _install_mod_zip(self, source_path):
        """Install a mod zip to user data mods folder. Returns detailed result."""
        mods_dir = self._get_user_mods_dir()
        if not mods_dir:
            return {"success": False, "message": "Mods klasörü bulunamadı."}

        filename = os.path.basename(source_path)
        dest_path = os.path.join(mods_dir, filename)

        if os.path.abspath(source_path) == os.path.abspath(dest_path):
            return {"success": False, "message": "Dosya zaten mods klasöründe."}

        shutil.copy2(source_path, dest_path)

        # Detect mod type and validate
        mod_type = self._detect_mod_type_from_zip(dest_path)
        validation = self._validate_mod_zip(dest_path)

        return {
            "success": True,
            "message": f"'{filename}' başarıyla kuruldu.",
            "details": {
                "filename": filename,
                "mod_type": mod_type,
                "source_path": source_path,
                "dest_path": dest_path,
                "mods_dir": mods_dir
            },
            "validation": validation
        }

    def _detect_mod_type_from_zip(self, zip_path):
        """Detect mod type by examining zip contents."""
        try:
            with zipfile.ZipFile(zip_path, 'r') as zf:
                names = zf.namelist()
                has_vehicles = any(n.startswith('vehicles/') for n in names)
                has_levels = any(n.startswith('levels/') for n in names)
                has_lua = any(n.startswith('lua/') for n in names)
                if has_vehicles:
                    return 'vehicle'
                elif has_levels:
                    return 'map'
                elif has_lua:
                    return 'script'
        except Exception:
            pass
        return 'other'

    def _validate_mod_zip(self, zip_path):
        """Validate a mod zip and return warnings/errors list."""
        warnings = []
        filename = os.path.basename(zip_path)

        # Check if valid zip
        if not zipfile.is_zipfile(zip_path):
            return [{"level": "error", "msg": "Dosya geçerli bir ZIP arşivi değil."}]

        try:
            with zipfile.ZipFile(zip_path, 'r') as zf:
                names = zf.namelist()

                # Check for corruption (skip for large files — very slow)
                file_size = os.path.getsize(zip_path)
                if file_size < 100 * 1024 * 1024:  # Only test files < 100MB
                    bad = zf.testzip()
                    if bad:
                        warnings.append({"level": "error", "msg": f"ZIP içinde bozuk dosya: {bad}"})

                if not names:
                    warnings.append({"level": "error", "msg": "ZIP dosyası boş."})
                    return warnings

                # Check for nested zip (common mistake: zip inside zip)
                inner_zips = [n for n in names if n.endswith('.zip')]
                if inner_zips:
                    warnings.append({"level": "warning", "msg": f"ZIP içinde başka ZIP dosyası var: {inner_zips[0]} — Mod çift paketlenmiş olabilir."})

                # Check BeamNG structure
                has_vehicles = any(n.startswith('vehicles/') for n in names)
                has_levels = any(n.startswith('levels/') for n in names)
                has_lua = any(n.startswith('lua/') for n in names)
                has_jbeam = any(n.endswith('.jbeam') for n in names)
                has_pc = any(n.endswith('.pc') for n in names)
                has_dds = any(n.endswith('.dds') for n in names)

                # Vehicle mod checks
                if has_vehicles:
                    # Check for .jbeam files (required for vehicles)
                    vehicle_jbeams = [n for n in names if 'vehicles/' in n and n.endswith('.jbeam')]
                    if not vehicle_jbeams:
                        warnings.append({"level": "error", "msg": "Araç modu .jbeam dosyası içermiyor — araç oyunda yüklenmeyebilir."})

                    # Check for proper folder structure: vehicles/VEHICLE_NAME/
                    vehicle_folders = set()
                    for n in names:
                        if n.startswith('vehicles/') and '/' in n[9:]:
                            vehicle_folders.add(n.split('/')[1])
                    if not vehicle_folders:
                        warnings.append({"level": "warning", "msg": "vehicles/ altında araç klasörü bulunamadı."})

                    # Check for "Copy" files (sloppy packaging)
                    copy_files = [n for n in names if ' - Copy' in n or ' Copy' in n or '(1)' in n or '(2)' in n]
                    if copy_files:
                        warnings.append({"level": "warning", "msg": f"Kopya dosyalar bulundu ({len(copy_files)} adet) — mod düzgün paketlenmemiş olabilir: {os.path.basename(copy_files[0])}"})

                    # Check jbeam files for serious errors (not trailing commas — BeamNG allows those)
                    if vehicle_jbeams:
                        jbeam_errors = 0
                        for jb in vehicle_jbeams:
                            try:
                                with zf.open(jb) as f:
                                    content = f.read().decode('utf-8', errors='ignore').strip()
                                    # BeamNG jbeam is relaxed JSON — trailing commas, comments are OK
                                    # Check for fundamentally broken structure
                                    if not content.startswith('{') or not content.endswith('}'):
                                        jbeam_errors += 1
                            except Exception:
                                jbeam_errors += 1
                        if jbeam_errors > 0:
                            warnings.append({"level": "error", "msg": f"{jbeam_errors} adet .jbeam dosyasında yapısal hata — araç oyunda çalışmayabilir."})

                    # Check for mesh/model files
                    mesh_files = [n for n in names if n.endswith(('.dae', '.cdae', '.pc'))]
                    if not mesh_files:
                        warnings.append({"level": "warning", "msg": "3D model dosyası (dae/pc) bulunamadı — araç modeli eksik olabilir."})

                elif has_levels:
                    level_info = [n for n in names if 'levels/' in n and n.endswith('.json')]
                    if not level_info:
                        warnings.append({"level": "warning", "msg": "Harita modunda bilgi dosyası (.json) eksik olabilir."})

                elif not has_vehicles and not has_levels and not has_lua:
                    # No recognized BeamNG structure
                    if has_jbeam or has_pc or has_dds:
                        warnings.append({"level": "warning", "msg": "Mod dosyaları var ama klasör yapısı (vehicles/, levels/) eksik — doğru paketlenmemiş olabilir."})
                    else:
                        warnings.append({"level": "warning", "msg": "Standart BeamNG mod yapısı algılanamadı (vehicles/, levels/, lua/ yok)."})

                # Check .pc config files for missing Name field (causes Fatal Lua Error)
                pc_files = [n for n in names if n.endswith('.pc')]
                if pc_files:
                    pc_missing_name = 0
                    for pc in pc_files:
                        try:
                            with zf.open(pc) as f:
                                pc_data = json.loads(f.read().decode('utf-8', errors='ignore'))
                                if 'Name' not in pc_data:
                                    pc_missing_name += 1
                        except Exception:
                            pass
                    if pc_missing_name > 0:
                        warnings.append({"level": "error", "msg": f"{pc_missing_name} adet .pc konfigürasyon dosyasında 'Name' alanı eksik — oyunda Fatal Lua Error verir. Sorun Teşhisi > Onar ile düzeltilebilir.", "repairable": True})

                # Check for info.json
                has_info = any(os.path.basename(n) in ('info.json', 'modinfo.json') for n in names)
                if not has_info:
                    warnings.append({"level": "info", "msg": "info.json bulunamadı — mod bilgileri eksik olabilir."})

                # Check for non-mod files at root (URLs, READMEs etc.)
                root_junk = [n for n in names if '/' not in n and not n.startswith('.') and n.lower().endswith(('.url', '.txt', '.html', '.exe'))]
                if root_junk:
                    warnings.append({"level": "info", "msg": f"Mod dışı dosyalar var: {', '.join(root_junk)}"})

                # Windows path length warning
                full_path = os.path.abspath(zip_path)
                if len(full_path) > 240:
                    warnings.append({"level": "warning", "msg": f"Dosya yolu çok uzun ({len(full_path)} karakter). Windows sınırı 260 karakterdir, sorun çıkabilir."})

        except zipfile.BadZipFile:
            warnings.append({"level": "error", "msg": "Dosya bozuk veya geçerli bir ZIP değil."})
        except Exception as e:
            warnings.append({"level": "error", "msg": f"Doğrulama hatası: {e}"})

        return warnings

    def diagnose_mod(self, file_path):
        """Deep-diagnose a mod: validation + AI analysis."""
        if not file_path or not os.path.exists(file_path):
            return {"success": False, "message": "Dosya bulunamadı."}

        # Run local validation
        validation = self._validate_mod_zip(file_path)
        mod_type = self._detect_mod_type_from_zip(file_path)
        filename = os.path.basename(file_path)
        file_size_mb = os.path.getsize(file_path) / (1024 * 1024)

        # Try AI analysis
        ai_diagnosis = None
        try:
            from ai_engine import ai_analyze_mod
            ai_result = ai_analyze_mod(file_path)
            if "error" not in ai_result:
                ai_diagnosis = ai_result
        except Exception:
            pass

        # Check if any validation issue is repairable
        repairable = any(w.get('repairable') for w in validation)

        return {
            "success": True,
            "filename": filename,
            "mod_type": mod_type,
            "file_path": file_path,
            "file_size_mb": round(file_size_mb, 1),
            "validation": validation,
            "ai_analysis": ai_diagnosis,
            "repairable": repairable
        }

    def repair_mod(self, file_path):
        """Attempt to auto-repair known mod issues (e.g. missing Name in .pc files)."""
        if not file_path or not os.path.exists(file_path):
            return {"success": False, "message": "Dosya bulunamadı."}

        if not zipfile.is_zipfile(file_path):
            return {"success": False, "message": "Geçerli bir ZIP dosyası değil."}

        fixes = []
        try:
            import tempfile
            # Read all entries
            with zipfile.ZipFile(file_path, 'r') as zf:
                entries = {}
                for name in zf.namelist():
                    entries[name] = zf.read(name)

            # Fix .pc files missing Name field
            for name in list(entries.keys()):
                if not name.endswith('.pc'):
                    continue
                try:
                    pc_data = json.loads(entries[name].decode('utf-8', errors='ignore'))
                    if 'Name' not in pc_data:
                        # Derive Name from filename (e.g. "SRT8.pc" -> "SRT8")
                        config_name = os.path.splitext(os.path.basename(name))[0]
                        pc_data['Name'] = config_name
                        entries[name] = json.dumps(pc_data, indent=2, ensure_ascii=False).encode('utf-8')
                        fixes.append(f".pc dosyasına Name eklendi: {config_name}")
                except Exception:
                    pass

            if not fixes:
                return {"success": False, "message": "Onarılacak sorun bulunamadı."}

            # Backup original
            backup_dir = os.path.expandvars("%LocalAppData%/BeamNG/BeamNG.drive/.mod_backup")
            os.makedirs(backup_dir, exist_ok=True)
            backup_path = os.path.join(backup_dir, os.path.basename(file_path))
            shutil.copy2(file_path, backup_path)

            # Write repaired zip
            tmp_fd, tmp_path = tempfile.mkstemp(suffix='.zip', dir=os.path.dirname(file_path))
            os.close(tmp_fd)
            with zipfile.ZipFile(tmp_path, 'w', zipfile.ZIP_DEFLATED) as zf_out:
                for name, data in entries.items():
                    zf_out.writestr(name, data)

            # Replace original with repaired
            os.replace(tmp_path, file_path)

            return {
                "success": True,
                "message": f"Mod onarıldı! {len(fixes)} düzeltme yapıldı.",
                "fixes": fixes,
                "backup_path": backup_path
            }
        except Exception as e:
            return {"success": False, "message": f"Onarım başarısız: {e}"}
