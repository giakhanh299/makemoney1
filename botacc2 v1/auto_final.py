import random
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

try:
    import keyboard
    import pyautogui
    import numpy as np
    import easyocr
except ModuleNotFoundError as exc:
    print("Khong the khoi dong bot vi thieu thu vien Python.")
    print(f"Thu vien bi thieu: {exc.name}")
    print("Cai dat cac phu thuoc truoc khi chay: pip install -r requirements.txt")
    sys.exit(1)


BASE_DIR = Path(__file__).resolve().parent

try:
    # ==========================================
    # 1. KHỞI TẠO AI & CẤU HÌNH TỌA ĐỘ
    # ==========================================
    print("🖥️ BẢNG ĐIỀU KHIỂN TỔNG - Phiên Bản Nâng Cấp Quản Lý Vốn")
    try:
        import torch

        use_gpu = bool(torch.cuda.is_available())
    except Exception:
        use_gpu = False

    print(
        "⏳ Đang tải mô hình AI đọc chữ (EasyOCR) "
        + ("vào GPU" if use_gpu else "trên CPU")
        + "... (Vui lòng chờ)"
    )
    reader = easyocr.Reader(["vi", "en"], gpu=use_gpu)
    print("✅ Khởi tạo AI thành công!")

    VI_TRI_TAI = (1125, 400)
    VI_TRI_XIU = (778, 415)
    TOA_DO_NUT_CHINH_GIUA = (966, 772)  
    TOA_DO_PHINH_5K       = (850, 750)  
    TOA_DO_PHINH_1K       = (850, 750) 

    VUNG_QUET_CHU = (1172, 900, 40, 27) 
    VUNG_TRANG_THAI = (912, 292, 99, 28) 

    FILE_PATH = BASE_DIR / "ket_qua.txt"
    FILE_LOG_TIEN = BASE_DIR / "lich_su_tinh_tien.txt"

    # ==========================================
    # 2. BIẾN QUẢN LÝ DÒNG TIỀN VÀ TRẠNG THÁI
    # ==========================================
    VON_BAN_DAU = 500000        # Vốn mốc để tính lãi 200k
    TAI_KHOAN_HIEN_TAI = 500000 
    
    mang_tien_cuoc = [5000, 10000, 15000]
    buoc_thua = 0               # Thay thế bac_gap_thep (0=5k, 1=10k, 2=15k)
    
    lich_su_game = []           # Chứa T/X
    lich_su_thang_thua = []     # Chứa 1 (Thắng) / 0 (Thua) để tính Win-rate 6 ván
    
    dang_nghi_1_nhip = False    # Cờ đánh dấu đang nghỉ dò cầu bệt gãy
    trang_thai_do_cau = False   # Cờ khóa buoc_thua (đánh 1k thì không cộng dồn thua)
    
    muc_tieu_van_truoc = None
    tien_cuoc_van_truoc = 0
    loai_cau_hien_truoc_do = ""
    trang_thai_do_cau_truoc_do = False

    da_xu_ly_phien_nay = False 

    # ==========================================
    # 3. CÁC HÀM BỔ TRỢ XỬ LÝ
    # ==========================================
    def ghi_log_tinh_tien(noi_dung_log):
        thoi_gian = datetime.now().strftime("%H:%M:%S")
        with open(FILE_LOG_TIEN, "a", encoding="utf-8") as f:
            f.write(f"[{thoi_gian}] {noi_dung_log}\n")

    def thao_tac_chon_phinh(toa_do_menh_gia):
        pyautogui.click(TOA_DO_NUT_CHINH_GIUA, duration=0.15)
        time.sleep(0.5) 
        pyautogui.click(toa_do_menh_gia, duration=0.15)
        time.sleep(0.5) 

    def vao_lenh_cuoc(cua_cuoc, muc_tien):
        thoi_gian_cho = random.uniform(0.5, 1.5)
        print(f"🕵️ Giả lập người thật: Chờ {thoi_gian_cho:.2f}s...")
        time.sleep(thoi_gian_cho)

        so_lan_nhap = 1 
        if muc_tien == 1000:
            thao_tac_chon_phinh(TOA_DO_PHINH_1K)
            so_lan_nhap = 1
        elif muc_tien == 5000:
            thao_tac_chon_phinh(TOA_DO_PHINH_5K)
            so_lan_nhap = 1
        elif muc_tien == 10000:
            thao_tac_chon_phinh(TOA_DO_PHINH_5K)
            so_lan_nhap = 2  
        elif muc_tien == 15000:
            thao_tac_chon_phinh(TOA_DO_PHINH_5K)
            so_lan_nhap = 3  
        
        toa_do_click = VI_TRI_TAI if cua_cuoc == "T" else VI_TRI_XIU
        print(f"🖱️ Đang click {so_lan_nhap} lần vào cửa {cua_cuoc}...")
        
        for i in range(so_lan_nhap):
            pyautogui.click(toa_do_click, duration=0.15)
            time.sleep(0.8) 
        
        print(f"✅ VÀO LỆNH XONG: {muc_tien:,} VND vào cửa [{cua_cuoc}]")
        return muc_tien

    # Hàm chuyên phân tích để xử lý chuẩn T-T-T-X-T và T-T-T-X-X
    def phan_tich_cau(lich_su):
        if len(lich_su) < 3:
            return lich_su[-1] if lich_su else "T", "CHỜ ĐỦ LỊCH SỬ (Bám theo ván trước)"

        c1 = lich_su[-1] # Mới nhất
        c2 = lich_su[-2]
        c3 = lich_su[-3]
        
        if len(lich_su) >= 5:
            c4 = lich_su[-4]
            c5 = lich_su[-5]
            # Bắt T-T-T-X-T (Bệt gãy 1 nhịp)
            if c5 == c4 == c3 and c3 != c2 and c2 != c1 and c3 == c1:
                return c1, "BÁM BỆT RỚT 1 NHỊP"
            # Bắt T-T-T-X-X (Bệt màu mới / Chữ U)
            if c5 == c4 == c3 and c3 != c2 and c2 == c1:
                return c1, "BÁM BỆT MÀU MỚI (CHỮ U)"

        # Khóa Kép 2-2: T-T-X-X
        if len(lich_su) >= 4:
            c4 = lich_su[-4]
            if c1 == c2 and c3 == c4 and c1 != c3:
                return ("X" if c1 == "T" else "T"), "CẦU KHÓA KÉP 2-2 (Sniper)"

        # Ping-Pong 1-1: T-X-T
        if c1 != c2 and c2 != c3:
            return ("X" if c1 == "T" else "T"), "CẦU 1-1 (PING-PONG)"

        # Mặc định: Bám Bệt
        return c1, "BÁM CẦU BỆT"

    # ==========================================
    # 4. VÒNG LẶP CHÍNH XỬ LÝ TỰ ĐỘNG
    # ==========================================
    print("====================================================")
    print("🤖 BOT ĐANG CHẠY - BẢO TOÀN VỐN & NGẮT CẦU CHÌ ACTIVE")
    print("====================================================")

    while True:
        try:
            if keyboard.is_pressed("esc"): 
                print("\n⏸️ ĐÃ THOÁT TOOL THEO YÊU CẦU!")
                break

            scr_tt = pyautogui.screenshot(region=VUNG_TRANG_THAI)
            text_tt = "".join(reader.readtext(np.array(scr_tt), detail=0)).lower()
            tu_khoa_cuoc = ["cược", "cuoc", "ngay"]

            if not any(k in text_tt for k in tu_khoa_cuoc):
                if da_xu_ly_phien_nay:
                    print("⏳ Chờ mở bát... Đã mở khóa chốt chặn ván mới.")
                    da_xu_ly_phien_nay = False 
                time.sleep(1)
                continue

            if not da_xu_ly_phien_nay:
                print("\n🔔 Đã hiện CƯỢC NGAY! Đang đợi 0.5s để game load lịch sử...")
                time.sleep(0.5) 
                
                screenshot = pyautogui.screenshot(region=VUNG_QUET_CHU)
                van_ban = "".join(reader.readtext(np.array(screenshot), detail=0)).lower().strip()

                if not van_ban:
                    print("⚠️ Quét lần 1 không thấy chữ, thử quét lại lần 2...")
                    time.sleep(0.5)
                    screenshot = pyautogui.screenshot(region=VUNG_QUET_CHU)
                    van_ban = "".join(reader.readtext(np.array(screenshot), detail=0)).lower().strip()

                ket_qua_moi = None
                if not van_ban: 
                    ket_qua_moi = "BAO"
                elif any(k in van_ban for k in ["tài", "tai", "t"]): 
                    ket_qua_moi = "T"
                elif any(k in van_ban for k in ["xỉu", "xiu", "x"]): 
                    ket_qua_moi = "X"

                # === XỬ LÝ KẾT QUẢ VÁN TRƯỚC VÀ TÍNH TIỀN ===
                if ket_qua_moi:
                    if ket_qua_moi == "BAO":
                        print("⚠️ Trận trước ra BÃO hoặc đọc lỗi! Tạm nghỉ.")
                        if tien_cuoc_van_truoc > 0 and muc_tieu_van_truoc is not None:
                            TAI_KHOAN_HIEN_TAI -= tien_cuoc_van_truoc
                            msg_bao = f"❌ THUA VÌ BÃO! -{tien_cuoc_van_truoc:,} VND | Ví: {TAI_KHOAN_HIEN_TAI:,} VND"
                            print(msg_bao)
                            ghi_log_tinh_tien(msg_bao)
                        print("⏸️ NÉ BÃO THÀNH CÔNG: Tạm nghỉ ván này...")
                        tien_cuoc_van_truoc = 0
                        da_xu_ly_phien_nay = True
                        continue

                    # Nếu đọc được kết quả bình thường
                    with open(FILE_PATH, "w") as f:
                        f.write(ket_qua_moi)
                    print(f"📡 Kết quả quét được: {ket_qua_moi}")

                    if tien_cuoc_van_truoc > 0 and muc_tieu_van_truoc is not None:
                        if ket_qua_moi == muc_tieu_van_truoc:
                            # --- THẮNG ---
                            TAI_KHOAN_HIEN_TAI += tien_cuoc_van_truoc
                            lich_su_thang_thua.append(1)
                            msg = f"💸 THẮNG! +{tien_cuoc_van_truoc:,} VND ({loai_cau_hien_truoc_do}) | Ví: {TAI_KHOAN_HIEN_TAI:,} VND"
                            print(msg)
                            ghi_log_tinh_tien(msg)
                            
                            dang_nghi_1_nhip = False # Đang nghỉ dò gãy mà thắng thì tắt nghỉ
                            
                            if not trang_thai_do_cau_truoc_do:
                                buoc_thua = 0 # Đánh thật thắng -> Về 5k
                        else:
                            # --- THUA ---
                            TAI_KHOAN_HIEN_TAI -= tien_cuoc_van_truoc
                            lich_su_thang_thua.append(0)
                            msg = f"❌ THUA! -{tien_cuoc_van_truoc:,} VND ({loai_cau_hien_truoc_do}) | Ví: {TAI_KHOAN_HIEN_TAI:,} VND"
                            print(msg)
                            ghi_log_tinh_tien(msg)
                            
                            if not trang_thai_do_cau_truoc_do:
                                # Đánh thật thua -> Tăng bước
                                buoc_thua += 1
                                if buoc_thua > 2: # Max 15k
                                    buoc_thua = 0
                                    print("📉 Vượt mốc 15k, quay về 5k cắt dây đen.")
                                
                                # Gãy bệt -> Kích hoạt nghỉ 1 nhịp
                                if "BÁM CẦU BỆT" in loai_cau_hien_truoc_do and not dang_nghi_1_nhip:
                                    dang_nghi_1_nhip = True
                                    print("🛑 Gãy cầu Bệt! Kích hoạt dò đường 1k ở ván sau.")
                            else:
                                # Đang đánh dò 1k mà thua -> Hoàn thành việc nghỉ dò
                                if dang_nghi_1_nhip:
                                    dang_nghi_1_nhip = False
                                    print("🔍 Đã dò xong nhịp gãy, ván sau áp dụng đánh thật.")

                    # Giới hạn mảng win-rate 6 ván
                    if len(lich_su_thang_thua) > 6:
                        lich_su_thang_thua.pop(0)

                    print(f"💰 Ví tài khoản hiện tại: {TAI_KHOAN_HIEN_TAI:,} VND")

                    lich_su_game.append(ket_qua_moi)
                    if len(lich_su_game) > 10: lich_su_game.pop(0)
                    print(f"📊 Lịch sử cầu hiện tại: {lich_su_game}")

                    # === PHÂN TÍCH VÀ QUYẾT ĐỊNH VÀO LỆNH MỚI ===
                    muc_tieu, ten_cau = phan_tich_cau(lich_su_game)
                    
                    lai_hien_tai = TAI_KHOAN_HIEN_TAI - VON_BAN_DAU
                    win_rate_thap = (len(lich_su_thang_thua) == 6 and sum(lich_su_thang_thua) <= 2)
                    
                    # ƯU TIÊN 1: CHỐT LÃI 200K
                    if lai_hien_tai >= 200000:
                        muc_cuoc_cho_van_nay = 1000
                        loai_cau_hien_tai = ten_cau + " | 🛡️ CHỐT LÃI 200K"
                        trang_thai_do_cau = True
                    
                    # ƯU TIÊN 2: NGẮT CẦU CHÌ KHI NHẢY LOẠN (WIN <= 2/6)
                    elif win_rate_thap:
                        muc_cuoc_cho_van_nay = 1000
                        loai_cau_hien_tai = ten_cau + " | ⚠️ CẦU LOẠN (Dò 1k)"
                        trang_thai_do_cau = True
                    
                    # ƯU TIÊN 3: DÒ ĐƯỜNG 1 NHỊP KHI GÃY BỆT
                    elif dang_nghi_1_nhip:
                        muc_cuoc_cho_van_nay = 1000
                        loai_cau_hien_tai = ten_cau + " | ⏸️ DÒ ĐƯỜNG NHỊP GÃY (Dò 1k)"
                        trang_thai_do_cau = True
                        
                    # ƯU TIÊN 4: ĐÁNH THẬT 5-10-15
                    else:
                        muc_cuoc_cho_van_nay = mang_tien_cuoc[buoc_thua]
                        loai_cau_hien_tai = ten_cau
                        trang_thai_do_cau = False

                    print(f"🔮 Phân tích nhịp: [{loai_cau_hien_tai}] -> Đặt: [{muc_tieu}] - Lệnh: {muc_cuoc_cho_van_nay:,} VND")

                    # LƯU TRẠNG THÁI VÀ VÀO LỆNH
                    tien_cuoc_van_truoc = vao_lenh_cuoc(muc_tieu, muc_cuoc_cho_van_nay)
                    muc_tieu_van_truoc = muc_tieu
                    loai_cau_hien_truoc_do = loai_cau_hien_tai
                    trang_thai_do_cau_truoc_do = trang_thai_do_cau
                    da_xu_ly_phien_nay = True 

        except Exception as e:
            print(f"⚠️ Hệ thống đang tự xử lý lỗi màn hình: {e}")
            time.sleep(1)
            
        time.sleep(0.2)

except Exception as e:
    print("\n" + "="*60)
    print("❌ HỆ THỐNG PHÁT HIỆN LỖI KHI KHỞI TẠO:")
    traceback.print_exc()
    print("="*60)
    input("Nhấn phím Enter để thoát và gửi lỗi này lên đây nhé...")
    sys.exit()
