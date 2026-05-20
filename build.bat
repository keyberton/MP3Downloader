@echo off
chcp 65001 >nul
echo Instalando dependencias...
pip install -r requirements.txt
pip install pyinstaller
echo.
echo Compilando...
python -m PyInstaller --onefile --console --add-data "ffmpeg_bin;ffmpeg_bin" --icon "icon.ico" --name "MP3Downloader" --distpath "." --specpath "." --noconfirm main.py
echo.
echo Limpiando...
rmdir /s /q build 2>nul
del MP3Downloader.spec 2>nul
echo.
echo Listo! El ejecutable esta en MP3Downloader.exe
pause
