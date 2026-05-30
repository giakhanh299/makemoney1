import sys
import time

try:
    import pyautogui
except ModuleNotFoundError:
    print("Khong the chay checktoado.py vi thieu thu vien pyautogui.")
    print("Cai dat cac phu thuoc truoc khi chay: pip install -r requirements.txt")
    sys.exit(1)

print("Mở game lên vị trí cũ nhé, 3 giây nữa bot sẽ chụp ảnh...")
time.sleep(5)

# Tọa độ bạn đang kiểm tra
VUNG_QUET_CHU = (1172, 900, 40, 27)

# Bot tiến hành chụp
anh_chup = pyautogui.screenshot(region=VUNG_QUET_CHU)

# Lệnh này sẽ tự động mở bức ảnh vừa chụp lên màn hình cho bạn xem ngay lập tức
print("✅ Đã chụp xong! Bức ảnh đang được mở lên...")
anh_chup.show()
