@echo off
title STOP BOT AUTO
cls
echo ====================================================
echo   DANG TAT TIEN TRINH BOT AUTO CLICK...
echo ====================================================
echo.
:: Lệnh này sẽ tìm và tắt tất cả các cửa sổ CMD đang chạy script Python
taskkill /F /FI "WINDOWTITLE eq BOT AUTO EASYOCR - RUNNING" /IM cmd.exe
:: Lệnh này phòng hờ tắt trực tiếp tiến trình python đang xử lý click ngầm
taskkill /F /IM python.exe
echo.
echo ====================================================
echo   DA TAT BOT THANH CONG!
echo ====================================================
timeout /t 3