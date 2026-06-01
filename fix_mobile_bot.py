"""
Fix Mobile Panic Bot - Tra cứu mã lỗi panic log iPhone
Dùng cho thợ sửa chữa của Fix Mobile

Cài đặt:
    pip install -r requirements.txt

Chạy:
    export BOT_TOKEN="your_token_from_botfather"
    python fix_mobile_bot.py
"""
import json
import logging
import os
from pathlib import Path

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ============================================================
# LOAD DATA
# ============================================================
DATA_FILE = Path(__file__).parent / "panic_data.json"
with open(DATA_FILE, encoding="utf-8") as f:
    DATA = json.load(f)

CATEGORIES = DATA["categories"]
ALPHABET_DATA = DATA["alphabet"]
ALPHABET_LETTERS = sorted(ALPHABET_DATA.keys())

# ============================================================
# UI HELPERS
# ============================================================
BRAND = "🔧 *Fix Mobile Panic Bot*"

WELCOME_TEXT = (
    f"{BRAND}\n\n"
    "Bot tra cứu mã lỗi panic log iPhone cho thợ Fix Mobile.\n\n"
    "📌 *Cách dùng:*\n"
    "• Chọn nhóm lỗi bên dưới\n"
    "• Hoặc gõ trực tiếp mã lỗi để tìm (vd: `AOP`, `0x80000`, `SMC`)\n"
    "• Hoặc tra theo chữ cái A–Z"
)


def main_menu_keyboard() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton("⚡ AOP Panic — Vi xử lý luôn bật", callback_data="c:aop")],
        [InlineKeyboardButton("🔋 SMC / Sensor Array (1)", callback_data="c:sensor_1")],
        [InlineKeyboardButton("🔋 SMC / Sensor Array (2)", callback_data="c:sensor_2")],
        [InlineKeyboardButton("🔌 i2c — Bus giao tiếp", callback_data="c:i2c")],
        [InlineKeyboardButton("⏱ Userspace watchdog timeout", callback_data="c:watchdog")],
        [InlineKeyboardButton("🔤 Tra theo chữ cái A–Z", callback_data="alpha")],
        [InlineKeyboardButton("ℹ️ Hướng dẫn", callback_data="help")],
    ]
    return InlineKeyboardMarkup(rows)


def nav_buttons(back_data: str = "main") -> list:
    """Standard navigation buttons (back + home)."""
    return [
        InlineKeyboardButton("◀️ Quay lại", callback_data=back_data),
        InlineKeyboardButton("🏠 Menu chính", callback_data="main"),
    ]


def category_list_keyboard(cat_key: str) -> InlineKeyboardMarkup:
    """List all entries in a category."""
    entries = CATEGORIES[cat_key]["entries"]
    rows = []
    for i, entry in enumerate(entries):
        label = entry["code"]
        # For i2c, include CPU series in label
        if cat_key == "i2c":
            label = f"{entry['code']} — {entry['cpu']}"
        # Truncate long labels for Telegram button
        if len(label) > 50:
            label = label[:47] + "..."
        rows.append([InlineKeyboardButton(label, callback_data=f"e:{cat_key}:{i}")])
    rows.append(nav_buttons())
    return InlineKeyboardMarkup(rows)


def alphabet_keyboard() -> InlineKeyboardMarkup:
    """Grid of A-Z letters."""
    rows = []
    row = []
    for letter in ALPHABET_LETTERS:
        count = len(ALPHABET_DATA[letter])
        row.append(InlineKeyboardButton(f"{letter} ({count})", callback_data=f"a:{letter}"))
        if len(row) == 4:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append(nav_buttons())
    return InlineKeyboardMarkup(rows)


def alphabet_letter_keyboard(letter: str) -> InlineKeyboardMarkup:
    """Entries under a specific letter."""
    entries = ALPHABET_DATA[letter]
    rows = []
    for i, entry in enumerate(entries):
        label = entry["code"]
        if len(label) > 60:
            label = label[:57] + "..."
        rows.append([InlineKeyboardButton(label, callback_data=f"ae:{letter}:{i}")])
    rows.append([
        InlineKeyboardButton("◀️ Quay lại A–Z", callback_data="alpha"),
        InlineKeyboardButton("🏠 Menu chính", callback_data="main"),
    ])
    return InlineKeyboardMarkup(rows)


def format_entry(entry: dict, category_title: str) -> str:
    """Format an entry for detail view."""
    code = entry["code"]
    vi = entry.get("vi", "")
    en = entry.get("en", "")
    cpu = entry.get("cpu", "")

    text = f"📂 *{category_title}*\n\n"
    text += f"🔖 *Mã lỗi:* `{code}`\n\n"

    if cpu:
        text += f"📱 *Dòng máy / CPU:*\n{cpu}\n\n"
        text += f"🔧 *Chip / Linh kiện cần kiểm tra:*\n{vi}\n"
    else:
        text += f"🇻🇳 *Ý nghĩa:*\n{vi}\n\n"
        if en:
            text += f"🇬🇧 _Nguyên văn EN:_\n_{en}_\n"

    return text


# ============================================================
# COMMAND HANDLERS
# ============================================================
async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        WELCOME_TEXT,
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=main_menu_keyboard(),
    )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        f"{BRAND}\n\n"
        "*Cách sử dụng:*\n\n"
        "1️⃣ Bấm /start để mở menu chính\n"
        "2️⃣ Chọn nhóm lỗi muốn tra cứu\n"
        "3️⃣ Hoặc gõ trực tiếp mã lỗi vào ô chat:\n"
        "   • Ví dụ: `AOP`, `SMC`, `0x80000`, `i2c0`\n"
        "   • Bot sẽ tìm trong toàn bộ database\n\n"
        "*Các nhóm lỗi:*\n"
        "• *AOP Panic* — Vi xử lý luôn bật (Always-On Processor)\n"
        "• *Sensor Array* — Mã hex cảm biến SMC\n"
        "• *i2c* — Bus giao tiếp giữa các chip (phân theo dòng CPU)\n"
        "• *Watchdog timeout* — Treo tiến trình\n"
        "• *A–Z* — Tra cứu theo chữ cái đầu của mã lỗi\n\n"
        "_Database: 199 mã lỗi đã việt hóa cho thợ Fix Mobile_"
    )
    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)


# ============================================================
# SEARCH HANDLER
# ============================================================
def search_all(query: str) -> list:
    """Search across all entries. Returns list of (label, callback_data, snippet)."""
    q = query.lower().strip()
    results = []

    for cat_key, cat in CATEGORIES.items():
        for i, entry in enumerate(cat["entries"]):
            haystack = " ".join([
                entry.get("code", ""),
                entry.get("en", ""),
                entry.get("vi", ""),
                entry.get("cpu", ""),
            ]).lower()
            if q in haystack:
                label = entry["code"]
                if cat_key == "i2c":
                    label = f"{entry['code']} — {entry['cpu']}"
                results.append((
                    label,
                    f"e:{cat_key}:{i}",
                    cat["title_vi"],
                ))

    for letter, entries in ALPHABET_DATA.items():
        for i, entry in enumerate(entries):
            haystack = " ".join([
                entry.get("code", ""),
                entry.get("en", ""),
                entry.get("vi", ""),
            ]).lower()
            if q in haystack:
                results.append((
                    entry["code"],
                    f"ae:{letter}:{i}",
                    f"Chữ cái {letter}",
                ))

    return results


async def on_text_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle free text → search."""
    query = update.message.text.strip()
    if not query:
        return

    results = search_all(query)

    if not results:
        await update.message.reply_text(
            f"❌ Không tìm thấy mã lỗi nào khớp với *`{query}`*\n\n"
            "Thử lại với:\n"
            "• Một phần của mã lỗi (vd: `AOP`, `SMC`, `i2c0`)\n"
            "• Mã hex (vd: `0x80000`, `0x41`)\n"
            "• Từ khóa Việt (vd: `pin`, `màn hình`, `camera`)",
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=InlineKeyboardMarkup([nav_buttons()]),
        )
        return

    # Build results list (cap at 30 to fit Telegram message limits)
    MAX_RESULTS = 30
    shown = results[:MAX_RESULTS]
    rows = []
    for label, cb_data, category in shown:
        text = label if len(label) < 55 else label[:52] + "..."
        rows.append([InlineKeyboardButton(f"{text}  ·  {category}", callback_data=cb_data)])
    rows.append(nav_buttons())

    header = f"🔍 Tìm thấy *{len(results)}* kết quả cho `{query}`"
    if len(results) > MAX_RESULTS:
        header += f" (hiển thị {MAX_RESULTS} đầu tiên)"

    await update.message.reply_text(
        header,
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=InlineKeyboardMarkup(rows),
    )


# ============================================================
# CALLBACK HANDLER (button clicks)
# ============================================================
async def on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data == "main":
        await query.edit_message_text(
            WELCOME_TEXT,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=main_menu_keyboard(),
        )
        return

    if data == "help":
        text = (
            f"{BRAND}\n\n"
            "*Hướng dẫn nhanh:*\n\n"
            "• Chọn nhóm lỗi để xem danh sách\n"
            "• Hoặc *gõ trực tiếp* mã lỗi vào ô chat\n"
            "• Bấm vào mã lỗi để xem chi tiết\n\n"
            "_Database: 199 mã lỗi panic log iPhone đã việt hóa_"
        )
        await query.edit_message_text(
            text,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=InlineKeyboardMarkup([nav_buttons()]),
        )
        return

    if data == "alpha":
        await query.edit_message_text(
            "🔤 *Tra cứu theo chữ cái đầu của mã lỗi*\n\n_Chọn chữ cái:_",
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=alphabet_keyboard(),
        )
        return

    # Category list: c:CATEGORY
    if data.startswith("c:"):
        cat_key = data[2:]
        if cat_key not in CATEGORIES:
            await query.edit_message_text("Lỗi: nhóm không tồn tại.", reply_markup=main_menu_keyboard())
            return
        title = CATEGORIES[cat_key]["title_vi"]
        count = len(CATEGORIES[cat_key]["entries"])
        await query.edit_message_text(
            f"📂 *{title}*\n_{count} mã lỗi — chọn 1 để xem chi tiết:_",
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=category_list_keyboard(cat_key),
        )
        return

    # Entry detail: e:CATEGORY:INDEX
    if data.startswith("e:"):
        _, cat_key, idx = data.split(":", 2)
        idx = int(idx)
        cat = CATEGORIES[cat_key]
        entry = cat["entries"][idx]
        text = format_entry(entry, cat["title_vi"])
        rows = [[
            InlineKeyboardButton("◀️ Danh sách", callback_data=f"c:{cat_key}"),
            InlineKeyboardButton("🏠 Menu chính", callback_data="main"),
        ]]
        await query.edit_message_text(
            text,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=InlineKeyboardMarkup(rows),
        )
        return

    # Alphabet letter: a:LETTER
    if data.startswith("a:"):
        letter = data[2:]
        if letter not in ALPHABET_DATA:
            await query.edit_message_text("Chữ cái không có dữ liệu.", reply_markup=main_menu_keyboard())
            return
        count = len(ALPHABET_DATA[letter])
        await query.edit_message_text(
            f"🔤 *Chữ cái: {letter}* ({count} mã lỗi)\n_Chọn mã lỗi để xem chi tiết:_",
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=alphabet_letter_keyboard(letter),
        )
        return

    # Alphabet entry: ae:LETTER:INDEX
    if data.startswith("ae:"):
        _, letter, idx = data.split(":", 2)
        idx = int(idx)
        entry = ALPHABET_DATA[letter][idx]
        text = format_entry(entry, f"Chữ cái {letter}")
        rows = [[
            InlineKeyboardButton("◀️ Quay lại", callback_data=f"a:{letter}"),
            InlineKeyboardButton("🏠 Menu chính", callback_data="main"),
        ]]
        await query.edit_message_text(
            text,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=InlineKeyboardMarkup(rows),
        )
        return


# ============================================================
# MAIN
# ============================================================
def main():
    token = os.environ.get("BOT_TOKEN")
    if not token:
        raise RuntimeError(
            "Chưa có BOT_TOKEN. Đặt biến môi trường:\n"
            "  export BOT_TOKEN='your_token_from_botfather'"
        )

    app = Application.builder().token(token).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CallbackQueryHandler(on_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text_message))

    logger.info("Bot khởi động...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
