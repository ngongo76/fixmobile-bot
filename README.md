# Fix Mobile Panic Bot

Bot Telegram tra cứu mã lỗi panic log iPhone cho thợ Fix Mobile.

## Tính năng

- 🔍 **Tìm kiếm tự do**: gõ trực tiếp mã lỗi (vd: `AOP`, `0x80000`, `i2c0`) hoặc từ khóa Việt (`pin`, `màn hình`)
- 📂 **Menu phân loại**: AOP Panic, SMC/Sensor Array, i2c, Watchdog, A–Z
- 📱 **Phân loại theo dòng CPU**: với lỗi i2c, hiển thị chip cụ thể theo dòng iPhone (A8 → A12)
- 🇻🇳 **199 mã lỗi đã việt hóa** sẵn sàng cho thợ Việt

## Cấu trúc file

```
fixmobile_bot/
├── fix_mobile_bot.py     # Code chính của bot
├── panic_data.json       # Database 199 mã lỗi (sửa file này để thêm/sửa nội dung)
├── Bot_Fixmobile_VN.xlsx # File Excel để Kevin review/chỉnh sửa
├── build_data.py         # Script tạo lại Excel + JSON khi cần
├── requirements.txt      # Thư viện Python cần cài
└── README.md             # File này
```

## Cài đặt (Lần đầu)

### Bước 1: Tạo bot trên Telegram

1. Mở Telegram, chat với [@BotFather](https://t.me/BotFather)
2. Gõ `/newbot`
3. Đặt tên bot: vd. `Fix Mobile Panic`
4. Đặt username: vd. `fixmobile_panic_bot` (phải kết thúc bằng `bot`)
5. BotFather sẽ trả về **API Token** dạng: `1234567890:ABCdefGHIjklMNOpqrSTUvwxYZ`
6. **Lưu token này** — đây là chìa khóa của bot

### Bước 2: Cài Python và thư viện

Yêu cầu: Python 3.9+

```bash
# Cài thư viện
pip install -r requirements.txt
```

### Bước 3: Chạy bot

#### Cách 1: Chạy trên máy local (test)

```bash
# Linux/Mac
export BOT_TOKEN="dán_token_BotFather_vào_đây"
python fix_mobile_bot.py

# Windows (CMD)
set BOT_TOKEN=dán_token_BotFather_vào_đây
python fix_mobile_bot.py
```

#### Cách 2: Chạy trên VPS / Server (production)

Để bot chạy 24/7, cần host trên server. Khuyến nghị:

- **Railway.app** — có free tier, dễ deploy
- **Render.com** — free tier 750h/tháng
- **VPS rẻ** — Vultr/DigitalOcean/Vietnix ~100-200k VND/tháng

Trên VPS dùng `systemd` hoặc `screen`/`tmux` để bot chạy ngầm:

```bash
# Tạo file service /etc/systemd/system/fixmobile-bot.service
[Unit]
Description=Fix Mobile Panic Bot
After=network.target

[Service]
Type=simple
WorkingDirectory=/home/ubuntu/fixmobile_bot
Environment="BOT_TOKEN=token_của_bạn"
ExecStart=/usr/bin/python3 fix_mobile_bot.py
Restart=always
User=ubuntu

[Install]
WantedBy=multi-user.target
```

Sau đó:
```bash
sudo systemctl enable fixmobile-bot
sudo systemctl start fixmobile-bot
sudo systemctl status fixmobile-bot
```

## Cập nhật nội dung database

Khi cần thêm/sửa mã lỗi:

### Cách 1: Sửa file Excel (dễ cho non-dev)

1. Mở `Bot_Fixmobile_VN.xlsx`
2. Thêm/sửa dòng trong sheet tương ứng
3. Lưu file
4. Cập nhật mảng dữ liệu trong `build_data.py` (copy data từ Excel)
5. Chạy lại: `python build_data.py`
6. Restart bot

### Cách 2: Sửa trực tiếp `panic_data.json` (cho dev)

Sửa file JSON trực tiếp theo cấu trúc:

```json
{
  "categories": {
    "aop": {
      "title": "AOP PANIC",
      "title_vi": "Lỗi AOP (vi xử lý luôn bật)",
      "entries": [
        {"code": "...", "en": "...", "vi": "..."}
      ]
    }
  },
  "alphabet": {
    "A": [{"code": "...", "en": "...", "vi": "..."}]
  }
}
```

Sau khi sửa xong, restart bot.

## Thêm bot vào nhóm Fix Mobile

1. Mở nhóm Telegram Fix Mobile
2. Bấm tên nhóm → **Add Member**
3. Gõ username bot (vd. `@fixmobile_panic_bot`)
4. Add và cấp quyền nếu cần

**Lưu ý:** Trong nhóm, bot mặc định chỉ phản hồi với lệnh `/` (vd `/start`). Nếu muốn bot trả lời mọi tin nhắn (tìm kiếm), vào BotFather:
- `/setprivacy` → chọn bot → **Disable**

## Hướng phát triển tiếp

- [ ] Thêm hình ảnh sơ đồ vị trí chip cho mỗi lỗi
- [ ] Lọc kết quả theo dòng máy (iPhone X, 11, 12...) cho phần Bảng chữ cái
- [ ] Thêm tính năng OCR: thợ chụp ảnh panic log → bot tự đọc mã
- [ ] Thống kê: lỗi nào hay tra nhất → biết cần training thợ phần nào
- [ ] Admin panel để thêm/sửa lỗi qua giao diện web

## Liên hệ

Bot phát triển cho **Fix Mobile** (fixmobile.vn).
Database: 199 mã lỗi đã việt hóa.
