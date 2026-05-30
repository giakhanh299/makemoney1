import random
import time
import easyocr
import keyboard
import numpy as np
import pyautogui

# ==========================================
# 1. KHỞI TẠO AI & CẤU HÌNH TỌA ĐỘ
# ==========================================
print("🖥️ BẢNG ĐIỀU KHIỂN - ACC 1: Đang khởi tạo AI EasyOCR (Sử dụng GPU)...")
reader = easyocr.Reader(["vi", "en"], gpu=True)

# Tọa độ Click Cửa
VI_TRI_TAI = (1125, 400)
VI_TRI_XIU = (778, 415)

# Tọa độ Khay Phỉnh (Cơ chế 2 bước)
TOA_DO_NUT_CHINH_GIUA = (966, 772)  # Nút giữa để mở menu phỉnh
TOA_DO_PHINH_1K       = (850, 750)  # Đồng 1K
TOA_DO_PHINH_10K      = (864, 676)  # Đồng 5K

# Vùng quét Lịch sử (Kéo dài hình chữ nhật để lấy 4-5 ô kết quả)
X_TRAI, Y_TREN = 965, 900  
X_PHAI, Y_DUOI = 1216, 920 
VUNG_QUET_LICH_SU = (X_TRAI, Y_TREN, X_PHAI - X_TRAI, Y_DUOI - Y_TREN)

# Vùng quét Nút "CƯỢC NGAY"
X_GIAY_1, Y_GIAY_1 = 912, 292
X_GIAY_2, Y_GIAY_2 = 1013, 335
VUNG_QUET_CUOC_NGAY = (X_GIAY_1, Y_GIAY_1, X_GIAY_2 - X_GIAY_1, Y_GIAY_2 - Y_GIAY_1)

# ==========================================
# 2. BIẾN QUẢN LÝ DÒNG TIỀN VÀ TRẠNG THÁI
# ==========================================
TAI_KHOAN_HIEN_TAI = 500000  
MUC_CUOC_GOC = 10000         
dang_chay_tu_dong = True

# Trạng thái Tên lửa
parlay_step = 0
in_streak = False
target_side = None
tien_cuoc_van_truoc = 0  

# ==========================================
# 3. CÁC HÀM XỬ LÝ LÕI
# ==========================================
def thao_tac_chon_phinh(toa_do_menh_gia):
    """Macro giả lập chọn phỉnh 2 bước chuẩn UI game đã được tối ưu."""
    pyautogui.click(TOA_DO_NUT_CHINH_GIUA, duration=0.15)
    time.sleep(0.5) 
    pyautogui.click(toa_do_menh_gia, duration=0.15)
    time.sleep(0.3)

def doc_lich_su_tren_man_hinh():
    """Quét vùng dài, lọc chữ T/X và sắp xếp đúng trình tự thời gian."""
    screenshot = pyautogui.screenshot(region=VUNG_QUET_LICH_SU)
    img_np = np.array(screenshot)
    ket_qua_doc = reader.readtext(img_np, detail=1) 
    
    danh_sach_tam = []
    for item in ket_qua_doc:
        toado_X = item[0][0][0] 
        chu_viet = str(item[1]).lower().strip()
        
        if any(k in chu_viet for k in ["tài", "tai", "đại", "dai", "t"]):
            danh_sach_tam.append((toado_X, "T"))
        elif any(k in chu_viet for k in ["xỉu", "xiu", "tiểu", "tieu", "x"]):
            danh_sach_tam.append((toado_X, "X"))

    danh_sach_tam.sort(key=lambda x: x[0])
    return [item[1] for item in danh_sach_tam]

def cho_chu_cuoc_ngay_xuat_hien():
    print(f"\n⏳ Đợi phiên mới... | Ví Acc 1: {TAI_KHOAN_HIEN_TAI:,} VND")
    while True:
        if not kiem_tra_phim_bam_nhanh(): return False
        screenshot = pyautogui.screenshot(region=VUNG_QUET_CUOC_NGAY)
        img_np = np.array(screenshot)
        ket_qua_doc = reader.readtext(img_np, detail=0)
        van_ban = "".join(ket_qua_doc).lower().strip()

        if "cuoc" in van_ban or "ngay" in van_ban or "cược" in van_ban:
            return True
        time.sleep(0.1)

def thuc_thi_ten_lua():
    global TAI_KHOAN_HIEN_TAI, parlay_step, in_streak, target_side, tien_cuoc_van_truoc
    
    lich_su_game = doc_lich_su_tren_man_hinh()
    print(f"📊 Cầu hiện tại (Trái->Phải): {lich_su_game}")
    
    if len(lich_su_game) < 3:
        print("⚠️ Chưa đủ dữ liệu cầu (Bão hoặc lag), đánh mồi 1K giữ chỗ.")
        thao_tac_chon_phinh(TOA_DO_PHINH_1K)
        pyautogui.click(random.choice([VI_TRI_TAI, VI_TRI_XIU]), duration=0.1)
        TAI_KHOAN_HIEN_TAI -= 1000
        return

    cuoi = lich_su_game[-1]
    giua = lich_su_game[-2]

    # --- 1. THANH TOÁN TIỀN VÁN TRƯỚC (NẾU CÓ) ---
    if tien_cuoc_van_truoc > 0:
        if cuoi == target_side:
            TAI_KHOAN_HIEN_TAI += tien_cuoc_van_truoc
            parlay_step += 1
            print(f"   💸 THẮNG! Lên bậc Parlay {parlay_step}/3.")
            if parlay_step == 3:
                print("   🏆 HOÀN THÀNH CHU KỲ 3 TAY! Đút túi lãi, reset về 10k.")
                in_streak = False
                parlay_step = 0
        else:
            TAI_KHOAN_HIEN_TAI -= tien_cuoc_van_truoc
            print("   ❌ GÃY CẦU! Cắt lỗ ván này, reset rình lại từ đầu.")
            in_streak = False
            parlay_step = 0
            
        tien_cuoc_van_truoc = 0 # Thanh toán xong

    # --- 2. QUYẾT ĐỊNH ĐÁNH VÁN NÀY ---
    if not in_streak:
        # Kiểm tra điều kiện vào bệt
        if cuoi == giua:
            in_streak = True
            target_side = cuoi
            parlay_step = 0
            print(f"🚀 Khớp bộ lọc bệt [{giua}-{cuoi}]! Chuẩn bị kích hoạt Tên Lửa.")
        else:
            # Cơ chế Anti-AFK
            print("⏳ Cầu chưa vào form -> Đánh duy trì 1K chống kick.")
            thao_tac_chon_phinh(TOA_DO_PHINH_1K)
            pyautogui.click(random.choice([VI_TRI_TAI, VI_TRI_XIU]), duration=0.1)
            TAI_KHOAN_HIEN_TAI -= 1000
            return

    if in_streak:
        # Bắt đầu quy trình vả tiền
        tien_cuoc = MUC_CUOC_GOC * (2 ** parlay_step)
        so_lan_click = int(tien_cuoc / 10000)
        
        # Tối ưu delay: Dùng uniform chờ mượt hơn
        thoi_gian_cho = random.uniform(0.5, 1.5)
        print(f"🕵️ Giả lập người thật: Chờ {thoi_gian_cho:.2f}s trước khi cược...")
        time.sleep(thoi_gian_cho)

        thao_tac_chon_phinh(TOA_DO_PHINH_10K)
        print(f"🎯 VÀO LỆNH TÊN LỬA: {tien_cuoc:,} VND vào cửa [{target_side}] (Click {so_lan_click} lần phỉnh 10K)")
        
        toa_do_click = VI_TRI_TAI if target_side == "T" else VI_TRI_XIU
        for _ in range(so_lan_click):
            pyautogui.click(toa_do_click, duration=0.05)
            time.sleep(0.15)

        # Lưu lại tiền để ván sau check kết quả
        tien_cuoc_van_truoc = tien_cuoc 

def kiem_tra_phim_bam_nhanh():
    global dang_chay_tu_dong
    if keyboard.is_pressed("space"):
        dang_chay_tu_dong = not dang_chay_tu_dong
        if dang_chay_tu_dong: print("\n▶️ TIẾP TỤC CHẠY TỰ ĐỘNG!")
        else: print("\n⏸️ TẠM DỪNG TOOL!")
        while keyboard.is_pressed("space"): time.sleep(0.05)
    if keyboard.is_pressed("esc"): exit()
    while not dang_chay_tu_dong:
        if keyboard.is_pressed("space"): dang_chay_tu_dong = True; break
        if keyboard.is_pressed("esc"): exit()
        time.sleep(0.1)
    return True

# ==========================================
# 4. VÒNG LẶP CHÍNH (MAIN LOOP)
# ==========================================
if __name__ == "__main__":
    print("====================================================")
    print("🚀 BẮT ĐẦU AUTO - ACC 1: TÊN LỬA SĂN BỆT")
    print("====================================================")
    time.sleep(3)

    while True:
        if cho_chu_cuoc_ngay_xuat_hien():
            thuc_thi_ten_lua()
            print("⏰ Đóng băng 25 giây chờ phiên cược kế tiếp...")
            for _ in range(250):
                if keyboard.is_pressed("esc"): exit()
                time.sleep(0.1)