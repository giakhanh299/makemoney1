import random
import time
import easyocr
import keyboard
import numpy as np
import pyautogui

# --- 1. KHỞI TẠO AI EASYOCR ---
print("Đang khởi tạo mô hình AI EasyOCR... Vui lòng đợi...")
reader = easyocr.Reader(["vi", "en"], gpu=True)

# --- 2. CẤU HÌNH TỌA ĐỘ CLICK CHUẨN ---
VI_TRI_TAI = (1125, 400)
VI_TRI_XIU = (778, 415)

# --- 3. CẤU HÌNH 2 VÙNG QUÉT ĐỘC LẬP ---
# VỊ TRÍ O CHỮ KẾT QUẢ TÀI/XỈU (Tọa độ bạn cung cấp)
X1, Y1, X2, Y2 = 1167, 880, 1210, 927
VUNG_QUET_KET_QUA = (X1, Y1, X2 - X1, Y2 - Y1)

# VỊ TRÍ Ô CHỮ "CƯỢC NGAY" ĐỂ CANH PHIÊN MỚI
# (Hãy thay tọa độ ô hiển thị chữ Cược Ngay của bạn vào đây nếu nó nằm chỗ khác)
X_GIAY_1, Y_GIAY_1 = 912, 292
X_GIAY_2, Y_GIAY_2 = 1013, 335
VUNG_QUET_CUOC_NGAY = (
    X_GIAY_1,
    Y_GIAY_1,
    X_GIAY_2 - X_GIAY_1,
    Y_GIAY_2 - Y_GIAY_1,
)

dang_chay_tu_dong = True


def cho_chu_cuoc_ngay_xuat_hien():
    """Hàm liên tục chụp ảnh vùng đếm giây cho đến khi thấy chữ 'cược' hoặc

    'ngay' xuất hiện thì mới cho qua để đặt cược (Chống trượt giây).
    """
    print("⏳ Đang đợi chữ [Cược Ngay] của phiên mới xuất hiện...")
    while True:
        if not kiem_tra_phim_bam_nhanh():
            return False

        # Chụp vùng cược ngay
        screenshot = pyautogui.screenshot(region=VUNG_QUET_CUOC_NGAY)
        img_np = np.array(screenshot)
        ket_qua_doc = reader.readtext(img_np, detail=0)
        van_ban = "".join(ket_qua_doc).lower().strip()

        # Chỉ cần thấy chữ 'cuoc' hoặc 'ngay' hiển thị trên màn hình
        if "cuoc" in van_ban or "ngay" in van_ban or "cược" in van_ban:
            print("✨ Kích hoạt! Đã phát hiện chữ [Cược Ngay] xuất hiện.")
            return True

        # Quét liên tục tần số cao mỗi 0.1 giây
        time.sleep(0.1)


def xu_ly_quet_va_click():
    """Hàm quét ô kết quả Tài/Xỉu đúng 1 lần và click đặt cược luôn."""
    print("\n--- Tiến hành phân tích kết quả Tài/Xỉu ---")
    screenshot = pyautogui.screenshot(region=VUNG_QUET_KET_QUA)
    img_np = np.array(screenshot)

    # Nếu muốn kiểm tra xem ảnh chụp trúng ô nào, bỏ dấu '#' dòng dưới
    # screenshot.save("kiem_tra_vung_chup.png")

    ket_qua_doc = reader.readtext(img_np, detail=0)
    chu_nhan_dien = " ".join(ket_qua_doc).lower().strip()

    print(f"-> Chữ AI đọc được tại ô kết quả: '{chu_nhan_dien}'")

    # Điều kiện TÀI
    if (
        "tài" in chu_nhan_dien
        or "tai" in chu_nhan_dien
        or "đại" in chu_nhan_dien
        or "dai" in chu_nhan_dien
    ):
        print("🎯 Kết quả nhận diện: TÀI -> Click TÀI")
        pyautogui.click(VI_TRI_TAI)

    # Điều kiện XỈU
    elif (
        "xỉu" in chu_nhan_dien
        or "xiu" in chu_nhan_dien
        or "tiểu" in chu_nhan_dien
        or "tieu" in chu_nhan_dien
    ):
        print("🎯 Kết quả nhận diện: XỈU -> Click XỈU")
        pyautogui.click(VI_TRI_XIU)

    # Nếu KHÔNG CÓ CHỮ (Ô TRỐNG) -> ĐÁNH NGẪU NHIÊN PHOÒNG THỦ
    else:
        print(
            "❓ Ô trống hoặc chưa hiện rõ chữ -> Kích hoạt đánh NGẪU NHIÊN"
        )
        if random.choice(["TAI", "XIU"]) == "TAI":
            print("🎲 Chọn ngẫu nhiên: TÀI -> Click TÀI")
            pyautogui.click(VI_TRI_TAI)
        else:
            print("🎲 Chọn ngẫu nhiên: XỈU -> Click XỈU")
            pyautogui.click(VI_TRI_XIU)


def kiem_tra_phim_bam_nhanh():
    """Hàm bắt phím SPACE để Tạm dừng và ESC để Thoát."""
    global dang_chay_tu_dong
    if keyboard.is_pressed("space"):
        dang_chay_tu_dong = not dang_chay_tu_dong
        if dang_chay_tu_dong:
            print("\n▶️  TIẾP TỤC! Tool quay lại chế độ chạy tự động...")
        else:
            print("\n⏸️  TẠM DỪNG! Hãy bấm phím Cách để chạy tiếp...")
        while keyboard.is_pressed("space"):
            time.sleep(0.05)

    if keyboard.is_pressed("esc"):
        print("\n🛑 Đã nhận lệnh thoát hoàn toàn.")
        exit()

    while not dang_chay_tu_dong:
        if keyboard.is_pressed("space"):
            dang_chay_tu_dong = True
            print("\n▶️  TIẾP TỤC! Tool quay lại chế độ chạy tự động...")
            while keyboard.is_pressed("space"):
                time.sleep(0.05)
            break
        if keyboard.is_pressed("esc"):
            print("\n🛑 Đã nhận lệnh thoát hoàn toàn.")
            exit()
        time.sleep(0.1)
    return True


# --- VÒNG LẶP CHẠY TỰ ĐỘNG CHÍNH ---
if __name__ == "__main__":
    print("====================================================")
    print("⚡ BOT ĐÃ CẬP NHẬT CHẾ ĐỘ: BẮT CHỮ [CƯỢC NGAY] THẾ HỆ MỚI")
    print("   - BẤM PHÍM 'CÁCH' (SPACE): Để TẠM DỪNG hoặc TIẾP TỤC tool.")
    print("   - GIỮ PHÍM 'ESC': Để THOÁT hẳn tool ra ngoài.")
    print("====================================================")
    print("Tool bắt đầu kích hoạt sau 3 giây...")
    time.sleep(3)

    while True:
        # BƯỚC 1: Đợi chữ "Cược ngay" xuất hiện trên màn hình
        hop_le = cho_chu_cuoc_ngay_xuat_hien()

        if hop_le:
            # BƯỚC 2: Quét đúng 1 lần duy nhất rồi thực hiện click đặt cược luôn
            xu_ly_quet_va_click()

            # BƯỚC 3: Đặt cược xong, khóa bot lại 25 giây để đóng băng hoàn toàn
            # Điều này giúp phiên hiện tại không bao giờ bị click lại lần thứ 2
            print(
                "⏰ Đã đặt cược xong! Khóa bot 25 giây chống đặt cược trùng..."
            )
            for _ in range(250):  # Khóa 25 giây (250 * 0.1s)
                if keyboard.is_pressed("esc"):
                    exit()
                time.sleep(0.1)

            print("⏳ Hết thời gian khóa. Quay trở lại vòng đợi phiên mới...")