import random
import os
import json
import sys
import time
import traceback
import threading
from datetime import datetime
from pathlib import Path
from urllib import error as urllib_error
from urllib import parse as urllib_parse
from urllib import request as urllib_request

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


def env_int(name, default):
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    try:
        return int(value)
    except ValueError:
        print(f"Canh bao: {name} khong hop le ({value!r}), dung gia tri mac dinh {default}.")
        return default


def env_bool(name, default):
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}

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

    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    TARGET_PROFIT_VND = env_int("TARGET_PROFIT_VND", 200000)
    STOP_LOSS_VND = env_int("STOP_LOSS_VND", -100000)
    STOP_AFTER_TARGET = env_bool("STOP_AFTER_TARGET", True)
    DEFAULT_BET_AMOUNT = env_int("DEFAULT_BET_AMOUNT", 5000)
    if DEFAULT_BET_AMOUNT not in (5000, 10000, 15000):
        print(
            f"Canh bao: DEFAULT_BET_AMOUNT={DEFAULT_BET_AMOUNT} khong hop le, "
            "dung 5000."
        )
        DEFAULT_BET_AMOUNT = 5000

    TOA_DO_PHINH_5K_CUSTOM = None
    TOA_DO_PHINH_15K_CUSTOM = None

    BET_AMOUNT_TO_INDEX = {5000: 0, 10000: 1, 15000: 2}
    CURRENT_BET_AMOUNT = DEFAULT_BET_AMOUNT
    CURRENT_BET_INDEX = BET_AMOUNT_TO_INDEX[CURRENT_BET_AMOUNT]

    BOT_PAUSED = False
    BOT_STOP_REQUESTED = False
    BOT_PAUSE_REASON = ""
    AUTO_PAUSED_AFTER_TARGET = False
    TARGET_ALERT_SENT = False
    STOP_LOSS_ALERT_SENT = False
    OCR_ERROR_STREAK = 0
    OCR_ERROR_ALERT_SENT = False
    OCR_ERROR_ALERT_THRESHOLD = 3
    TELEGRAM_LAST_UPDATE_ID = 0
    TELEGRAM_POLL_STOP = threading.Event()

    def telegram_enabled():
        return bool(TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID)

    def telegram_api_url(method):
        return f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/{method}"

    def send_telegram_message(text):
        if not telegram_enabled():
            return False
        try:
            payload = urllib_parse.urlencode(
                {"chat_id": TELEGRAM_CHAT_ID, "text": text}
            ).encode("utf-8")
            request = urllib_request.Request(
                telegram_api_url("sendMessage"),
                data=payload,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                method="POST",
            )
            with urllib_request.urlopen(request, timeout=15) as response:
                response.read()
            return True
        except Exception as exc:
            print(f"Canh bao Telegram: khong gui duoc tin nhan ({exc}).")
            return False

    def telegram_get_updates(offset):
        if not telegram_enabled():
            return []
        params = {
            "timeout": 20,
            "allowed_updates": json.dumps(["message"]),
        }
        if offset:
            params["offset"] = offset
        url = telegram_api_url("getUpdates") + "?" + urllib_parse.urlencode(params)
        with urllib_request.urlopen(url, timeout=25) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if not payload.get("ok"):
            return []
        return payload.get("result", [])

    def telegram_delete_webhook():
        if not telegram_enabled():
            return
        url = telegram_api_url("deleteWebhook") + "?drop_pending_updates=true"
        try:
            with urllib_request.urlopen(url, timeout=15) as response:
                response.read()
        except Exception as exc:
            print(f"Canh bao Telegram: khong xoa duoc webhook ({exc}).")

    def current_profit_vnd():
        return TAI_KHOAN_HIEN_TAI - VON_BAN_DAU

    def current_bet_amount():
        return mang_tien_cuoc[buoc_thua]

    def recommendation_text():
        profit = current_profit_vnd()
        if profit <= STOP_LOSS_VND:
            return "stop"
        if profit >= TARGET_PROFIT_VND and STOP_AFTER_TARGET:
            return "stop"
        return "continue"

    def status_text():
        running_status = "stopped" if BOT_STOP_REQUESTED else ("paused" if BOT_PAUSED else "running")
        recommendation = recommendation_text()
        return (
            f"Profit: {current_profit_vnd():,} VND\n"
            f"Current bet: {current_bet_amount():,} VND\n"
            f"Target profit: {TARGET_PROFIT_VND:,} VND\n"
            f"Stop-loss: {STOP_LOSS_VND:,} VND\n"
            f"Status: {running_status}\n"
            f"Recommendation: {recommendation}"
        )

    def set_bet_amount(amount):
        global CURRENT_BET_AMOUNT, CURRENT_BET_INDEX, buoc_thua
        if amount not in BET_AMOUNT_TO_INDEX:
            return False
        CURRENT_BET_AMOUNT = amount
        CURRENT_BET_INDEX = BET_AMOUNT_TO_INDEX[amount]
        buoc_thua = CURRENT_BET_INDEX
        return True

    def bet_coord_warning(amount):
        if amount == 5000 and TOA_DO_PHINH_5K_CUSTOM is None:
            return "Canh bao: chua cau hinh toa do phin 5k. Dang tam dung toa do 10k hien co."
        if amount == 15000 and TOA_DO_PHINH_15K_CUSTOM is None:
            return "Canh bao: chua cau hinh toa do phin 15k. Dang tam dung toa do 10k hien co."
        return None

    def select_bet_coord(amount):
        if amount == 5000:
            return TOA_DO_PHINH_5K_CUSTOM or TOA_DO_PHINH_5K
        if amount == 10000:
            return TOA_DO_PHINH_5K
        if amount == 15000:
            return TOA_DO_PHINH_15K_CUSTOM or TOA_DO_PHINH_5K
        return TOA_DO_PHINH_5K

    def alert_target_or_stop_loss():
        global TARGET_ALERT_SENT, STOP_LOSS_ALERT_SENT, BOT_PAUSED, BOT_PAUSE_REASON, AUTO_PAUSED_AFTER_TARGET
        profit = current_profit_vnd()
        if profit >= TARGET_PROFIT_VND and not TARGET_ALERT_SENT:
            TARGET_ALERT_SENT = True
            if STOP_AFTER_TARGET:
                BOT_PAUSED = True
                BOT_PAUSE_REASON = "target"
                AUTO_PAUSED_AFTER_TARGET = True
                message = (
                    f"Target reached. Recommended action: STOP.\n"
                    f"Profit: {profit:,} VND\n"
                    f"Target: {TARGET_PROFIT_VND:,} VND"
                )
            else:
                message = (
                    f"Target reached. Recommended action: CONTINUE with caution.\n"
                    f"Profit: {profit:,} VND\n"
                    f"Target: {TARGET_PROFIT_VND:,} VND"
                )
            send_telegram_message(message)
            print(message)
        if profit <= STOP_LOSS_VND and not STOP_LOSS_ALERT_SENT:
            STOP_LOSS_ALERT_SENT = True
            BOT_PAUSED = True
            BOT_PAUSE_REASON = "stop-loss"
            message = (
                f"Stop-loss reached. Recommended action: STOP.\n"
                f"Profit: {profit:,} VND\n"
                f"Stop-loss: {STOP_LOSS_VND:,} VND"
            )
            send_telegram_message(message)
            print(message)

    def notify_pause_state(action_text):
        send_telegram_message(action_text)
        print(action_text)

    def record_ocr_success():
        global OCR_ERROR_STREAK, OCR_ERROR_ALERT_SENT
        OCR_ERROR_STREAK = 0
        OCR_ERROR_ALERT_SENT = False

    def record_ocr_error(reason):
        global OCR_ERROR_STREAK, OCR_ERROR_ALERT_SENT
        OCR_ERROR_STREAK += 1
        if OCR_ERROR_STREAK >= OCR_ERROR_ALERT_THRESHOLD and not OCR_ERROR_ALERT_SENT:
            OCR_ERROR_ALERT_SENT = True
            send_telegram_message(
                f"OCR/read error repeated {OCR_ERROR_STREAK} times. Last issue: {reason}"
            )

    def read_ocr_text(region, retry_once=False):
        try:
            screenshot = pyautogui.screenshot(region=region)
            text = "".join(reader.readtext(np.array(screenshot), detail=0)).lower().strip()
            if text:
                record_ocr_success()
            return text
        except Exception as exc:
            record_ocr_error(str(exc))
            if retry_once:
                return ""
            return ""

    def handle_telegram_command(text):
        global BOT_PAUSED, BOT_STOP_REQUESTED, BOT_PAUSE_REASON, AUTO_PAUSED_AFTER_TARGET
        command_parts = text.strip().split(maxsplit=1)
        command = command_parts[0].split("@", 1)[0].lower()
        argument = command_parts[1].strip() if len(command_parts) > 1 else ""

        if command == "/status":
            send_telegram_message(status_text())
            return

        if command == "/mode":
            send_telegram_message(f"Current recommendation: {recommendation_text()}")
            return

        if command == "/bet":
            try:
                amount = int(argument)
            except ValueError:
                send_telegram_message("Usage: /bet 5000 | /bet 10000 | /bet 15000")
                return
            if amount not in BET_AMOUNT_TO_INDEX:
                send_telegram_message("Invalid bet amount. Use 5000, 10000, or 15000.")
                return
            set_bet_amount(amount)
            warning = bet_coord_warning(amount)
            msg = f"Bet amount changed to {amount:,} VND."
            if warning:
                msg += f"\n{warning}"
            send_telegram_message(msg)
            print(msg)
            return

        if command == "/pause":
            BOT_PAUSED = True
            BOT_PAUSE_REASON = "manual"
            AUTO_PAUSED_AFTER_TARGET = False
            notify_pause_state("Bot paused.")
            return

        if command == "/resume":
            BOT_PAUSED = False
            BOT_PAUSE_REASON = ""
            AUTO_PAUSED_AFTER_TARGET = False
            notify_pause_state("Bot resumed.")
            return

        if command == "/stop":
            BOT_STOP_REQUESTED = True
            BOT_PAUSED = True
            BOT_PAUSE_REASON = "stopped"
            AUTO_PAUSED_AFTER_TARGET = False
            notify_pause_state("Bot stopped safely.")
            TELEGRAM_POLL_STOP.set()
            return

        send_telegram_message("Unknown command. Use /status, /bet, /pause, /resume, /stop, or /mode.")

    def telegram_poll_loop():
        global TELEGRAM_LAST_UPDATE_ID
        if not telegram_enabled():
            return
        telegram_delete_webhook()
        while not TELEGRAM_POLL_STOP.is_set() and not BOT_STOP_REQUESTED:
            try:
                updates = telegram_get_updates(TELEGRAM_LAST_UPDATE_ID + 1)
                for update in updates:
                    update_id = update.get("update_id", 0)
                    TELEGRAM_LAST_UPDATE_ID = max(TELEGRAM_LAST_UPDATE_ID, update_id)
                    message = update.get("message", {})
                    chat = message.get("chat", {})
                    chat_id = str(chat.get("id", ""))
                    if chat_id != TELEGRAM_CHAT_ID:
                        continue
                    text = message.get("text", "")
                    if text.startswith("/"):
                        handle_telegram_command(text)
                time.sleep(0.5)
            except urllib_error.URLError as exc:
                print(f"Canh bao Telegram polling: {exc}")
                time.sleep(2)
            except Exception as exc:
                print(f"Canh bao Telegram polling loi: {exc}")
                time.sleep(2)

    # ==========================================
    # 2. BIẾN QUẢN LÝ DÒNG TIỀN VÀ TRẠNG THÁI
    # ==========================================
    VON_BAN_DAU = 500000        # Vốn mốc để tính lãi 200k
    TAI_KHOAN_HIEN_TAI = 500000 
    
    mang_tien_cuoc = [5000, 10000, 15000]
    buoc_thua = BET_AMOUNT_TO_INDEX[DEFAULT_BET_AMOUNT]               # Thay thế bac_gap_thep (0=5k, 1=10k, 2=15k)
    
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

    def place_bet_chip(amount):
        warning = bet_coord_warning(amount)
        if warning:
            print(warning)
        coord = select_bet_coord(amount)
        thao_tac_chon_phinh(coord)

    def vao_lenh_cuoc(cua_cuoc, muc_tien):
        thoi_gian_cho = random.uniform(0.5, 1.5)
        print(f"🕵️ Giả lập người thật: Chờ {thoi_gian_cho:.2f}s...")
        time.sleep(thoi_gian_cho)

        so_lan_nhap = 1 
        if muc_tien == 1000:
            thao_tac_chon_phinh(TOA_DO_PHINH_1K)
            so_lan_nhap = 1
        elif muc_tien == 5000:
            place_bet_chip(5000)
            so_lan_nhap = 1
        elif muc_tien == 10000:
            place_bet_chip(10000)
            so_lan_nhap = 2  
        elif muc_tien == 15000:
            place_bet_chip(15000)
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

        def tail_is(*pattern):
            return len(lich_su) >= len(pattern) and tuple(lich_su[-len(pattern):]) == pattern

        if tail_is("T", "T", "X", "X"):
            return "T", "CẦU KHÓA 2-2 (TTXXTT)"
        if tail_is("X", "X", "T", "T"):
            return "X", "CẦU KHÓA 2-2 (XXTTXX)"
        if tail_is("T", "T", "T", "X"):
            return "X", "BÁM BỆT RỚT 1 NHỊP (TTTX)"
        if tail_is("X", "X", "X", "T"):
            return "T", "BÁM BỆT RỚT 1 NHỊP (XXXT)"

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

    if telegram_enabled():
        telegram_thread = threading.Thread(target=telegram_poll_loop, daemon=True)
        telegram_thread.start()
        print("Telegram control enabled.")
    else:
        print("Telegram control disabled. Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID to enable.")

    print(f"Default bet amount: {current_bet_amount():,} VND")

    while True:
        try:
            if BOT_STOP_REQUESTED:
                print("\n⏹️ Bot da duoc dung an toan.")
                break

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
                
                van_ban = read_ocr_text(VUNG_QUET_CHU)

                if not van_ban:
                    print("⚠️ Quét lần 1 không thấy chữ, thử quét lại lần 2...")
                    time.sleep(0.5)
                    van_ban = read_ocr_text(VUNG_QUET_CHU)
                    if van_ban:
                        record_ocr_success()
                    else:
                        record_ocr_error("result text empty after retry")
                else:
                    record_ocr_success()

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
                                buoc_thua += 1
                                if buoc_thua > 2:
                                    buoc_thua = 0
                        else:
                            # --- THUA ---
                            TAI_KHOAN_HIEN_TAI -= tien_cuoc_van_truoc
                            lich_su_thang_thua.append(0)
                            msg = f"❌ THUA! -{tien_cuoc_van_truoc:,} VND ({loai_cau_hien_truoc_do}) | Ví: {TAI_KHOAN_HIEN_TAI:,} VND"
                            print(msg)
                            ghi_log_tinh_tien(msg)
                            
                            if not trang_thai_do_cau_truoc_do:
                                # Đánh thật thua -> reset về 5k, không tăng stake
                                buoc_thua = 0
                                print("📉 Thua xác nhận, reset stake về 5k.")
                                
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
                    alert_target_or_stop_loss()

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
                    if BOT_STOP_REQUESTED:
                        da_xu_ly_phien_nay = True
                        break
                    if BOT_PAUSED:
                        da_xu_ly_phien_nay = True
                        print("Bot dang tam dung, khong dat lenh moi.")
                        continue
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
