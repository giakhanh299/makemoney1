import random
import time
import easyocr
import keyboard
import numpy as np
import pyautogui

# ==========================================
# 1. KHỎI TẠO AI & CẤU HÌNH TỌA ĐỘ
# ==========================================
print("🖥️ BẢNG ĐIỀU KHIỂN - ACC 2: Đang khởi tạo AI EasyOCR (Sử dụng GPU)...")
reader = easyocr.Reader(["vi", "en"], gpu=True)

# Tọa độ Click Cửa
VI_TRI_TAI = (1125, 400)
VI_TRI_XIU = (778, 415)

# Tọa độ Khay Phỉnh (Cơ chế 2 bước)
TOA_DO_NUT_CHINH_GIUA = (966, 772)  
TOA_DO_PHINH_1K       = (850, 750)  
TOA_DO_PHINH_5K       = (864, 676)  # CHUẨN ĐỒNG 5K

# Vùng quét Lịch sử 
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
MUC_CUOC_GOC = 5000  # CHỈ ĐÁNH ĐỀU TAY 5K
dang_chay_tu_dong = True

muc_tieu = None
tien_cuoc_van_truoc = 0
loai_cau_hien_tai = "CHƯA RÕ"

# ==========================================
# 3. CÁC HÀM XỬ LÝ LÕI
# ==========================================
def thao_tac_chon_phinh(toa_do_menh_gia):
    pyautogui.click(TOA_DO_NUT_CHINH_GIUA, duration=0.15)
    time.sleep(0.5) 
    pyautogui.click(toa_do_menh_gia, duration=0.15)
    time.sleep(0.3)

def doc_lich_su_tren_man_hinh():
    screenshot = pyautogui.screenshot(region=VUNG_QUET_LICH_SU)
    img_np = np.array(screenshot)
    ket_qua_doc = reader.readtext(img_np, detail=1) 
    
    danh_sach_tam = []
    for item in ket_qua_doc:
        toado_X = item 
        chu_viet = str(item).lower().strip()
        
        # Loại bỏ hoàn toàn khoảng trắng để tránh nhận diện sai
        chu_viet = chu_viet.replace(" ", "")
        
        if any(k in chu_viet for k in ["tài", "tai", "đại", "dai", "t"]):
            danh_sach_tam.append((toado_X, "T"))
        elif any(k in chu_viet for k in ["xỉu", "xiu", "tiểu", "tieu", "x"]):
            danh_sach_tam.append((toado_X, "X"))

    danh_sach_tam.sort(key=lambda x: x)
    return [item for item in danh_sach_tam]

def cho_chu_cuoc_ngay_xuat_hien():
    print(f"\n⏳ Đợi phiên mới... | Ví Acc 2: {TAI_KHOAN_HIEN_TAI:,} VND")
    while True:
        if not kiem_tra_phim_bam_nhanh(): return False
        screenshot = pyautogui.screenshot(region=VUNG_QUET_CUOC_NGAY)
        img_np = np.array(screenshot)
        ket_qua_doc = reader.readtext(img_np, detail=0)
        van_ban = "".join(ket_qua_doc).lower().strip()

        if "cuoc" in van_ban or "ngay" in van_ban or "cược" in van_ban:
            return True
        time.sleep(0.1)

def thuc_thi_acc2_thuan_the():
    global TAI_KHOAN_HIEN_TAI, muc_tieu, tien_cuoc_van_truoc, loai_cau_hien_tai
    
    lich_su_game = doc_lich_su_tren_man_hinh()
    print(f"📊 Cầu hiện tại (Trái->Phải): {lich_su_game}")
    
    # FIX LỖI: Nếu mảng rỗng (khoảng trắng/không đọc được), bỏ qua không đánh
    if len(lich_su_game) < 1:
        print("⚠️ Khoảng trắng hoặc không đọc được lịch sử. KHÔNG ĐÁNH phiên này để an toàn!")
        muc_tieu = None
        tien_cuoc_van_truoc = 0
        return

    cuoi = lich_su_game[-1]

    # --- 1. THANH TOÁN TIỀN VÁN TRƯỚC ---
    if tien_cuoc_van_truoc > 0 and muc_tieu is not None:
        if cuoi == muc_tieu:
            TAI_KHOAN_HIEN_TAI += tien_cuoc_van_truoc
            print(f"   💸 THẮNG! +{tien_cuoc_van_truoc:,} VND (Bắt chuẩn {loai_cau_hien_tai})")
        else:
            TAI_KHOAN_HIEN_TAI -= tien_cuoc_van_truoc
            print(f"   ❌ THUA! -{tien_cuoc_van_truoc:,} VND (Cầu đã gãy hoặc chuyển nhịp)")
            
        tien_cuoc_van_truoc = 0 

    # --- 2. LOGIC ĐỌC NHỊP CẦU (Bắt 3 nhịp) ---
    if len(lich_su_game) >= 3:
        c1, c2, c3 = lich_su_game[-1], lich_su_game[-2], lich_su_game[-3]
        
        # Nhận diện Ping-pong 3 nhịp: T-X-T hoặc X-T-X
        if c1 != c2 and c2 != c3:
            muc_tieu = "X" if c1 == "T" else "T"
            loai_cau_hien_tai = "CẦU 1-1 (PING-PONG 3 NHỊP)"
            print(f"   🔄 Phát hiện {loai_cau_hien_tai}! Bám theo nhịp nhảy -> Đánh [{muc_tieu}]")
        else:
            # Nếu không phải 1-1 thì bám bệt ván trước
            muc_tieu = c1
            loai_cau_hien_tai = "BÁM CẦU BỆT"
            print(f"   🔥 Đang thuận thế {loai_cau_hien_tai}! Bám sát -> Đánh [{muc_tieu}]")
    else:
        muc_tieu = cuoi
        loai_cau_hien_tai = "BÁM CẦU (Mặc định)"
        print(f"   🔥 Bám sát theo ván trước -> Đánh [{muc_tieu}]")

    # --- 3. VÀO LỆNH ---
    tien_cuoc = MUC_CUOC_GOC
    so_lan_click = int(tien_cuoc / 5000) 
    
    thoi_gian_cho = random.uniform(0.5, 1.5)
    print(f"🕵️ Giả lập người thật: Chờ {thoi_gian_cho:.2f}s trước khi cược...")
    time.sleep(thoi_gian_cho)

    thao_tac_chon_phinh(TOA_DO_PHINH_5K)
    print(f"   🎯 VÀO LỆNH: {tien_cuoc:,} VND vào cửa [{muc_tieu}] (Bấm {so_lan_click} lần phỉnh 5K)")
    
    toa_do_click = VI_TRI_TAI if muc_tieu == "T" else VI_TRI_XIU
    for _ in range(so_lan_click):
        pyautogui.click(toa_do_click, duration=0.05)
        time.sleep(0.15)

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
    print("🤖 BẮT ĐẦU AUTO - ACC 2: ĐÁNH ĐỀU TAY 5K (BÁM BỆT + 1-1)")
    print("====================================================")
    time.sleep(3)

    while True:
        if cho_chu_cuoc_ngay_xuat_hien():
            thuc_thi_acc2_thuan_the()
            print("⏰ Đóng băng 25 giây chờ phiên cược kế tiếp...")
            for _ in range(250):
                if keyboard.is_pressed("esc"): exit()
                time.sleep(0.1)