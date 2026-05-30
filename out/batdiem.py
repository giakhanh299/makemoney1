import os
import pyautogui

print("=== CÔNG CỤ BẮT ĐIỂM TỌA ĐỘ ===")
print("Di chuột đến vị trí cần lấy (ví dụ nút Tài/Xỉu) rồi nhấn ENTER...")

try:
    while True:
        input()  # Đợi bạn nhấn Enter
        # Lấy tọa độ con chuột hiện tại
        x, y = pyautogui.position()
        print(f"📍 Tọa độ hiện tại: VI_TRI = ({x}, {y})")
        print("Tiếp tục di chuột và nhấn ENTER để lấy điểm khác... (Ctrl+C để thoát)")
except KeyboardInterrupt:
    print("\nĐã dừng công cụ.")