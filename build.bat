@echo off
chcp 65001 >nul
echo ════════════════════════════════════════════════
echo   TOF BeamNG Mod Manager - Build Tool
echo ════════════════════════════════════════════════
echo.

echo [1/5] Bağımlılıklar kontrol ediliyor...
pip install pyinstaller pywebview groq google-genai
if %ERRORLEVEL% neq 0 (
    echo HATA: Bağımlılıklar yüklenemedi!
    pause
    exit /b 1
)
echo.

echo [2/5] Önceki build temizleniyor...
if exist "dist" rmdir /s /q "dist"
if exist "build" rmdir /s /q "build"
if exist "installer_output" rmdir /s /q "installer_output"
echo.

echo [3/5] EXE dosyası oluşturuluyor (PyInstaller)...
pyinstaller build.spec --clean --noconfirm
if %ERRORLEVEL% neq 0 (
    echo HATA: PyInstaller build başarısız!
    pause
    exit /b 1
)
echo.

echo [4/5] Portable ZIP oluşturuluyor...
if not exist "installer_output" mkdir "installer_output"
powershell -Command "Compress-Archive -Path 'dist\TOF BeamNG Mod Manager\*' -DestinationPath 'installer_output\TOF_BeamNG_Mod_Manager_Portable.zip' -Force"
echo.

echo [5/5] Installer oluşturuluyor (Inno Setup)...
set "ISCC="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"

if defined ISCC (
    "%ISCC%" installer.iss
    if %ERRORLEVEL% neq 0 (
        echo UYARI: Installer oluşturulamadı!
    ) else (
        echo.
        echo ✅ Installer: installer_output\TOF_BeamNG_Mod_Manager_Setup.exe
    )
) else (
    echo UYARI: Inno Setup bulunamadı. Setup.exe oluşturulamadı.
    echo        Inno Setup 6 yükleyin: https://jrsoftware.org/isinfo.php
    echo        Sonra bu script'i tekrar çalıştırın.
)
echo.

echo ════════════════════════════════════════════════
echo   BUILD TAMAMLANDI
echo ════════════════════════════════════════════════
echo.
echo   📁 EXE:      dist\TOF BeamNG Mod Manager\TOF BeamNG Mod Manager.exe
echo   📦 Portable: installer_output\TOF_BeamNG_Mod_Manager_Portable.zip
echo.
pause
