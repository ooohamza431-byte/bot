import logging
import asyncio
import json
import os
import random
import string
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ChatMember, ReplyKeyboardMarkup, KeyboardButton
from telegram.request import HTTPXRequest
from telegram.ext import (
    ApplicationBuilder, CommandHandler, CallbackQueryHandler,
    ContextTypes, MessageHandler, filters
)

# ===================== CONFIG =====================
BOT_TOKEN = "8655447189:AAG1nsoyUcrDq8QZqVzFn3Gt_dXCoesJ8Jo"
ADMIN_IDS = [8331650861, 7700420333]
WHATSAPP_CHANNEL = "https://whatsapp.com/channel/0029Vb6xMeJ7IUYbIB9W4U1d"
DATA_FILE = "bot_data.json"
# ==================================================

logging.basicConfig(level=logging.INFO)

DEFAULT_SOURCES = [
    {
        "id": "sc_yt001",
        "name": "🎬 YT Downloader",
        "desc": "YouTube Video Downloader Source Code",
        "link": "https://www.mediafire.com/file/z3hx1l31cjdv7sl/index.html/file",
        "free": False
    },
    {
        "id": "sc_sim002",
        "name": "📱 SIM DB",
        "desc": "SIM Database Source Code",
        "link": "https://www.mediafire.com/file/gin9cxcj5dudvxm/index+(2).html/file",
        "free": False
    },
    {
        "id": "sc_fb003",
        "name": "📘 M1 FB Downloader",
        "desc": "Facebook Video Downloader Source Code",
        "link": "https://www.mediafire.com/file/3n7oil9yfngt0dm/index.html/file",
        "free": False
    },
    {
        "id": "sc_tts004",
        "name": "🔊 TTS (Text to Speech)",
        "desc": "Text To Speech Source Code",
        "link": "https://www.mediafire.com/file/77qdmmnr6ts2dc4/index.html/file",
        "free": False
    }
]

# ─── Data Load/Save ───────────────────────────────
def load_data():
    data = load_data_safe()
    if data is not None:
        changed = False
        if "source_codes" not in data:
            data["source_codes"] = DEFAULT_SOURCES.copy()
            changed = True
        else:
            # Add free field if missing
            for s in data["source_codes"]:
                if "free" not in s:
                    s["free"] = False
                    changed = True
        if "extra_sources" in data:
            for s in data["extra_sources"]:
                if not any(x["id"] == s["id"] for x in data["source_codes"]):
                    s["free"] = s.get("free", False)
                    data["source_codes"].append(s)
            del data["extra_sources"]
            changed = True
        if "bot_locked" not in data:
            data["bot_locked"] = False
            changed = True
        if "promo_codes" not in data:
            data["promo_codes"] = {}
            changed = True
        if "wa_code" not in data:
            data["wa_code"] = "M1FREE"
            changed = True
        if "wa_verified_users" not in data:
            data["wa_verified_users"] = []
            changed = True
        if "blocked_users" not in data:
            data["blocked_users"] = {}
            changed = True
        if "checkins" not in data:
            data["checkins"] = {}
            changed = True
        if "scheduled_broadcasts" not in data:
            data["scheduled_broadcasts"] = []
            changed = True
        if "user_countries" not in data:
            data["user_countries"] = {}
            changed = True
        if "referrals" not in data:
            data["referrals"] = {}
            changed = True
        if "referral_reward_days" not in data:
            data["referral_reward_days"] = 3
            changed = True
        if "api_codes" not in data:
            data["api_codes"] = []
            changed = True
        if "api_codes" not in data:
            data["api_codes"] = []
            changed = True
        if changed:
            with open(DATA_FILE, "w") as f:
                json.dump(data, f, indent=2)
        return data

    default_data = {
        "keys": {},
        "activated_users": {},
        "source_codes": DEFAULT_SOURCES.copy(),
        "promo_codes": {},
        "bot_locked": False,
        "wa_code": "M1FREE",
        "wa_verified_users": [],
        "blocked_users": {},
        "checkins": {},
        "scheduled_broadcasts": [],
        "user_countries": {},
        "referrals": {},
        "referral_reward_days": 3,
        "api_codes": [],
        "api_codes": []
    }
    with open(DATA_FILE, "w") as f:
        json.dump(default_data, f, indent=2)
    return default_data

def save_data(data):
    # Save main file
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)
    # Save backup
    with open(DATA_FILE + ".backup", "w") as f:
        json.dump(data, f, indent=2)

def load_data_safe():
    """Try main file, fallback to backup"""
    for fname in [DATA_FILE, DATA_FILE + ".backup"]:
        if os.path.exists(fname):
            try:
                with open(fname, "r") as f:
                    return json.load(f)
            except:
                continue
    return None

def get_all_sources():
    return load_data().get("source_codes", [])

def get_free_sources():
    return [s for s in get_all_sources() if s.get("free", False)]

def get_paid_sources():
    return [s for s in get_all_sources() if not s.get("free", False)]

def get_all_apis():
    return load_data().get("api_codes", [])

def get_free_apis():
    return [a for a in get_all_apis() if a.get("free", False)]

def get_paid_apis():
    return [a for a in get_all_apis() if not a.get("free", False)]

# ─── Helpers ──────────────────────────────────────
def generate_key(length=16):
    chars = string.ascii_uppercase + string.digits
    return "PREM-" + "".join(random.choices(chars, k=length))

def generate_promo(length=8):
    chars = string.ascii_uppercase + string.digits
    return "PROMO-" + "".join(random.choices(chars, k=length))

def get_expiry_str(days: int) -> str:
    expiry = datetime.now() + timedelta(days=days)
    return expiry.strftime("%Y-%m-%d %H:%M:%S")

def is_expired(expiry_str: str) -> bool:
    try:
        expiry = datetime.strptime(expiry_str, "%Y-%m-%d %H:%M:%S")
        return datetime.now() > expiry
    except:
        return True

def days_left(expiry_str: str) -> int:
    try:
        expiry = datetime.strptime(expiry_str, "%Y-%m-%d %H:%M:%S")
        delta = expiry - datetime.now()
        return max(0, delta.days)
    except:
        return 0

def is_premium(user_id: int) -> bool:
    data = load_data()
    uid = str(user_id)
    if uid not in data["activated_users"]:
        return False
    # Don't auto-remove here — just check
    if is_expired(data["activated_users"][uid]["expiry"]):
        return False
    return True

def clean_expired_users(data):
    """Call this explicitly when needed"""
    expired = [uid for uid, info in data["activated_users"].items() if is_expired(info["expiry"])]
    for uid in expired:
        del data["activated_users"][uid]
    if expired:
        save_data(data)
    return data

def get_user_info(user_id: int):
    data = load_data()
    return data["activated_users"].get(str(user_id))

def is_blocked(user_id: int, data=None):
    if data is None:
        data = load_data()
    return str(user_id) in data.get("blocked_users", {})

def get_block_reason(user_id: int, data=None):
    if data is None:
        data = load_data()
    return data.get("blocked_users", {}).get(str(user_id), "No reason given.")

def is_bot_locked(data=None):
    if data is None:
        data = load_data()
    return data.get("bot_locked", False)

# ─── Reply Keyboard Buttons ──────────────────────
def user_keyboard():
    keyboard = [
        [KeyboardButton("💎 Premium Sources"), KeyboardButton("🆓 Free Tools")],
        [KeyboardButton("💎 Premium APIs"), KeyboardButton("🆓 Free APIs")],
        [KeyboardButton("📊 My Status"), KeyboardButton("✅ Daily Check-in")],
        [KeyboardButton("🎁 My Referral"), KeyboardButton("❓ Help")],
        [KeyboardButton("📩 Contact Admin"), KeyboardButton("📢 Join Our Channel")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

def admin_keyboard():
    keyboard = [
        [KeyboardButton("💎 Sources"), KeyboardButton("🆓 Free Tools")],
        [KeyboardButton("💎 APIs"), KeyboardButton("🆓 Free APIs")],
        [KeyboardButton("➕ Add Source"), KeyboardButton("➕ Add API")],
        [KeyboardButton("🔑 Gen Key"), KeyboardButton("👥 List Users")],
        [KeyboardButton("📦 List Sources"), KeyboardButton("📋 List Keys")],
        [KeyboardButton("🌐 List APIs"), KeyboardButton("🔒 Lock Bot")],
        [KeyboardButton("🔓 Unlock Bot"), KeyboardButton("📢 Join Our Channel")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

# ─── Join Channel Gate (WhatsApp) ─────────────────
async def check_membership(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    return True  # WhatsApp channel cannot be verified, just show button

# ─── /start ───────────────────────────────────────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    uid = user.id

    # Handle referral link
    if context.args and context.args[0].startswith("ref_"):
        referrer_id = context.args[0].replace("ref_", "").strip()
        if referrer_id != str(uid) and uid not in ADMIN_IDS:
            data = load_data()
            referrals = data.get("referrals", {})
            reward_days = data.get("referral_reward_days", 3)

            # Check if this user was already referred
            already_referred = any(
                str(uid) in info.get("referred", [])
                for info in referrals.values()
            )

            if not already_referred:
                if referrer_id not in referrals:
                    referrals[referrer_id] = {"referred": [], "total_earned": 0}

                referrals[referrer_id]["referred"].append(str(uid))
                referrals[referrer_id]["total_earned"] = referrals[referrer_id].get("total_earned", 0) + reward_days
                data["referrals"] = referrals

                # Give reward to referrer
                if referrer_id in data.get("activated_users", {}):
                    info = data["activated_users"][referrer_id]
                    try:
                        exp = datetime.strptime(info["expiry"], "%Y-%m-%d %H:%M:%S")
                    except:
                        exp = datetime.now()
                    new_exp = exp + timedelta(days=reward_days)
                    data["activated_users"][referrer_id]["expiry"] = new_exp.strftime("%Y-%m-%d %H:%M:%S")

                save_data(data)

                # Notify referrer
                try:
                    ref_udata = data.get("activated_users", {}).get(referrer_id, {})
                    await context.bot.send_message(
                        chat_id=int(referrer_id),
                        text=f"🎉 <b>Referral Reward!</b>\n\n"
                             f"Someone joined using your link!\n"
                             f"🎁 <b>+{reward_days} free days</b> added to your account!\n\n"
                             f"Keep sharing your link for more rewards! 🚀",
                        parse_mode="HTML"
                    )
                except:
                    pass

    if uid in ADMIN_IDS:
        await update.message.reply_text(
            "👑 *Welcome Admin!*\n\nUse /help to see all commands.",
            reply_markup=admin_keyboard(),
            parse_mode="Markdown"
        )
        return

    # Check bot lock
    data = load_data()
    if is_bot_locked(data):
        await update.message.reply_text(
            "🔒 *Bot is currently locked!*\n\n"
            "The bot is under maintenance. Please try again later.",
            parse_mode="Markdown"
        )
        return

    # Check if user is blocked
    if is_blocked(uid, data):
        reason = get_block_reason(uid, data)
        keyboard = [[InlineKeyboardButton("📩 Contact Admin", callback_data="blocked_contact")]]
        await update.message.reply_text(
            f"🚫 *You Have Been Blocked!*\n\n"
            f"📋 *Reason:* {reason}\n\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"✅ *What you CAN do:*\n\n"
            f"📩 Contact admin to appeal:\n"
            f"`/contactadmin Your message here`\n\n"
            f"*Example:*\n"
            f"`/contactadmin Please unblock me, I will not spam again`\n\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"❌ *What you CANNOT do:*\n"
            f"• Access premium sources\n"
            f"• Access free tools\n"
            f"• Use any other commands\n\n"
            f"_Click the button below to contact admin 👇_",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown"
        )
        return

    # Check channel membership
    if not await check_membership(update, context):
        return

    if is_premium(uid):
        info = get_user_info(uid)
        left = days_left(info["expiry"])
        await update.message.reply_text(
            f"✅ *Premium Active!*\n\n"
            f"👤 Welcome back, *{user.first_name}*!\n"
            f"⏳ Time Remaining: *{left} days*\n"
            f"📅 Expiry: `{info['expiry']}`\n\n"
            f"Use the buttons below 👇",
            reply_markup=user_keyboard(),
            parse_mode="Markdown"
        )
    else:
        await update.message.reply_text(
            "🔒 *Welcome to M1 Premium Bot!*\n\n"
            "🆓 Free tools available for everyone!\n"
            "💎 Premium tools require a key.\n\n"
            "📩 Contact admin to get your key.\n\n"
            "👉 To activate:\n"
            "`/activate YOUR_KEY`\n\n"
            "Use the buttons below 👇",
            reply_markup=user_keyboard(),
            parse_mode="Markdown"
        )

# ─── /help ────────────────────────────────────────
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    if user.id in ADMIN_IDS:
        msg = (
            "👑 *ADMIN HELP MENU*\n"
            "━━━━━━━━━━━━━━━━━━\n\n"
            "🔑 *KEYS*\n"
            "`/genkey 30` — 1 key (30 days)\n"
            "`/genkey 7 5` — 5 keys (7 days each)\n"
            "`/listkeys` — All keys with status\n"
            "`/editkey PREM-XXXX 30` — Change key days\n\n"
            "🎟 *PROMO CODES*\n"
            "`/genpromo 7 50` — Code: 7 days, 50 uses\n"
            "`/listpromos` — All promos + uses left\n"
            "`/deletepromo PROMO-XXXX` — Delete promo\n\n"
            "📦 *SOURCE CODES*\n"
            "`/listsources` — All sources with IDs\n"
            "`/addsource Name|Desc|URL|free` — Add free tool\n"
            "`/addsource Name|Desc|URL|paid` — Add paid tool\n"
            "`/editsource sc_id|Name|Desc|URL|paid` — Edit source\n"
            "`/togglesource sc_id` — Switch free ↔ paid\n"
            "`/removesource sc_id` — Delete source\n\n"
            "👥 *USERS*\n"
            "`/listusers` — All users (🟢🟡🔴⛔)\n"
            "`/removeuser 123456` — Remove from premium\n"
            "`/extenduser 123456 30` — Add 30 days\n\n"
            "📩 *CONTACT & REPLY*\n"
            "`/replyuser 123456 Your msg` — Private reply\n\n"
            "🚫 *BLOCK / UNBLOCK*\n"
            "`/blockuser` — Show user list (click to block)\n"
            "`/blockuser 123456 Reason` — Direct block\n"
            "`/unblockuser` — Show blocked list (click to unblock)\n"
            "`/unblockuser 123456` — Direct unblock\n"
            "`/listblocked` — All blocked users\n\n"
            "⚙️ *BOT CONTROL*\n"
            "`/lockbot` — Lock bot (maintenance)\n"
            "`/unlockbot` — Unlock bot\n"
            "`/restart` — Restart bot (data safe)\n"
            "`/broadcast Hello!` — Message all users\n"
            "`/schedulebc 10:30 Message` — Schedule broadcast\n"
            "`/listscheduled` — View scheduled\n"
            "`/cancelscheduled 1` — Cancel scheduled\n"
            "`/setchannel @MyChannel` — Set join channel\n\n"
            "🎁 *REFERRALS*\n"
            "`/referralstats` — All referral stats\n"
            "`/setreferralreward 3` — Set reward days per referral\n\n"
            "━━━━━━━━━━━━━━━━━━\n"
            "`/sources` — Premium sources | `/freetools` — Free tools"
        )
        await update.message.reply_text(msg, parse_mode="Markdown")
    else:
        msg = (
            "❓ *HELP MENU*\n"
            "━━━━━━━━━━━━━━━━━━\n\n"
            "🔓 *GETTING ACCESS*\n"
            "`/activate PREM-XXXX`\n"
            "   ➜ Activate your premium key\n\n"
            "`/redeem PROMO-XXXX`\n"
            "   ➜ Redeem promo code for free access\n\n"
            "📦 *SOURCE CODES*\n"
            "`/sources` — Premium tools (key required)\n"
            "`/freetools` — Free tools (no key needed)\n"
            "`/apis` — API collection (free + premium)\n\n"
            "🔌 *APIs*\n"
            "`/apis` — Premium APIs (key required)\n"
            "`/freeapis` — Free APIs (no key needed)\n\n"
            "📊 *YOUR ACCOUNT*\n"
            "`/mystatus` — Days left & expiry date\n"
            "`/checkin` — Daily check-in\n"
            "   ➜ 7 days streak = +1 free day\n"
            "   ➜ 14 days streak = +2 free days\n"
            "   ➜ 30 days streak = +5 free days\n\n"
            "`/start` — Main menu\n\n"
            "🎁 *REFERRAL*\n"
            "`/referral` — Your unique referral link\n"
            "   ➜ Share link with friends\n"
            "   ➜ Each friend joins = +3 free days for you!\n\n"
            "📩 *CONTACT ADMIN*\n"
            "`/contactadmin My key is not working`\n"
            "   ➜ Send message to admin\n\n"
            "━━━━━━━━━━━━━━━━━━\n"
            "📩 *Need a key?* Contact the admin!"
        )
        await update.message.reply_text(msg, parse_mode="Markdown")
# ─── /activate ────────────────────────────────────
async def activate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    uid = user.id

    data = load_data()
    if is_bot_locked(data) and uid not in ADMIN_IDS:
        await update.message.reply_text("🔒 Bot is currently locked!")
        return

    if is_premium(uid):
        info = get_user_info(uid)
        left = days_left(info["expiry"])
        await update.message.reply_text(
            f"✅ Your premium is already active!\n⏳ *{left} days* remaining.",
            parse_mode="Markdown"
        )
        return

    if not context.args:
        await update.message.reply_text(
            "❗ Please provide your key!\n\nExample: `/activate PREM-XXXX`",
            parse_mode="Markdown"
        )
        return

    entered_key = context.args[0].strip().upper()

    if entered_key not in data["keys"]:
        await update.message.reply_text("❌ *Invalid Key!* This key does not exist.", parse_mode="Markdown")
        return

    key_info = data["keys"][entered_key]
    if key_info["used"]:
        await update.message.reply_text("⚠️ This key has already been used!", parse_mode="Markdown")
        return

    days = key_info["days"]
    expiry_str = get_expiry_str(days)
    data["keys"][entered_key]["used"] = True
    data["keys"][entered_key]["used_by"] = uid
    data["activated_users"][str(uid)] = {
        "name": user.full_name,
        "username": user.username,
        "key": entered_key,
        "days": days,
        "expiry": expiry_str
    }
    save_data(data)

    await update.message.reply_text(
        f"🎉 *Premium Activated!*\n\n"
        f"Welcome *{user.first_name}*!\n\n"
        f"⏳ Access Duration: *{days} days*\n"
        f"📅 Expiry: `{expiry_str}`\n\n"
        f"💎 /sources — Premium source codes\n"
        f"🆓 /freetools — Free tools\n"
        f"❓ /help — Help menu",
        parse_mode="Markdown"
    )

# ─── /redeem (Promo Code) ─────────────────────────
async def redeem(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    uid = user.id

    data = load_data()
    if is_bot_locked(data) and uid not in ADMIN_IDS:
        await update.message.reply_text("🔒 Bot is currently locked!")
        return

    if not context.args:
        await update.message.reply_text(
            "❗ Provide promo code!\n\nExample: `/redeem PROMO-XXXX`",
            parse_mode="Markdown"
        )
        return

    code = context.args[0].strip().upper()
    promos = data.get("promo_codes", {})

    if code not in promos:
        await update.message.reply_text("❌ *Invalid Promo Code!*", parse_mode="Markdown")
        return

    promo = promos[code]

    if promo["uses_left"] <= 0:
        await update.message.reply_text("⚠️ This promo code has expired or has no uses left!", parse_mode="Markdown")
        return

    if str(uid) in promo.get("used_by", []):
        await update.message.reply_text("⚠️ You have already used this promo code!", parse_mode="Markdown")
        return

    days = promo["days"]

    # If already premium, extend
    if is_premium(uid):
        info = data["activated_users"][str(uid)]
        current_expiry = datetime.strptime(info["expiry"], "%Y-%m-%d %H:%M:%S")
        new_expiry = current_expiry + timedelta(days=days)
        data["activated_users"][str(uid)]["expiry"] = new_expiry.strftime("%Y-%m-%d %H:%M:%S")
        data["activated_users"][str(uid)]["days"] += days
    else:
        expiry_str = get_expiry_str(days)
        data["activated_users"][str(uid)] = {
            "name": user.full_name,
            "username": user.username,
            "key": code,
            "days": days,
            "expiry": expiry_str
        }

    promo["uses_left"] -= 1
    if "used_by" not in promo:
        promo["used_by"] = []
    promo["used_by"].append(str(uid))
    save_data(data)

    await update.message.reply_text(
        f"🎉 *Promo Code Redeemed!*\n\n"
        f"Welcome *{user.first_name}*!\n"
        f"⏳ *{days} days* added to your account!\n\n"
        f"💎 /sources — Premium source codes",
        parse_mode="Markdown"
    )

# ─── /freetools ───────────────────────────────────
async def show_free_sources(message):
    sources = get_free_sources()
    if not sources:
        await message.reply_text("📭 No free tools available yet.\n\nCheck back soon! 🔜")
        return
    keyboard = [[InlineKeyboardButton(sc["name"], callback_data=f"src_{sc['id']}")] for sc in sources]
    await message.reply_text(
        f"🆓 *Free Tools*\n\n{len(sources)} tools available. Choose one below 👇",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

async def freetools(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    data = load_data()

    if is_bot_locked(data) and user.id not in ADMIN_IDS:
        await update.message.reply_text("🔒 Bot is currently locked!")
        return

    # Admin bypass — show directly
    if user.id in ADMIN_IDS:
        await show_free_sources(update.message)
        return

    # Already verified — show directly
    if user.id in data.get("wa_verified_users", []):
        await show_free_sources(update.message)
        return

    # Not verified — Step 1: Only show Join button, no verify yet
    keyboard = [
        [InlineKeyboardButton("📢 Join WhatsApp Channel 👆", callback_data="wa_join_clicked")]
    ]
    await update.message.reply_text(
        "📢 *Join Our WhatsApp Channel!*\n\n"
        "To unlock free tools:\n\n"
        "1️⃣ Click *Join WhatsApp Channel* below\n"
        "2️⃣ Join our channel\n"
        "3️⃣ Verify button will appear automatically!\n\n"
        "⚠️ *Verify button appears ONLY after clicking Join!*",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

# ─── /sources ─────────────────────────────────────
async def sources_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    data = load_data()

    if is_bot_locked(data) and user.id not in ADMIN_IDS:
        await update.message.reply_text("🔒 Bot is currently locked!")
        return

    if user.id not in ADMIN_IDS and not is_premium(user.id):
        await update.message.reply_text(
            "🔒 *Premium key required!*\n\n"
            "Use `/activate YOUR_KEY` to unlock.\n"
            "📩 Contact admin to get a key!\n\n"
            "🆓 /freetools — Free tools available!",
            parse_mode="Markdown"
        )
        return

    if not await check_membership(update, context):
        return

    loading_msg = await update.message.reply_text("⏳ Loading...\n\n▱▱▱▱▱▱▱▱ 0%")
    await loading_animation(loading_msg)

    sources = get_paid_sources()
    if not sources:
        await loading_msg.edit_text("📭 No premium source codes available yet.")
        return

    keyboard = [[InlineKeyboardButton(sc["name"], callback_data=f"src_{sc['id']}")] for sc in sources]
    await loading_msg.edit_text(
        f"💎 *Premium Source Codes*\n\n{len(sources)} tools available. Choose one below 👇",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

# ─── Callback ─────────────────────────────────────
async def source_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = query.from_user

    # Admin picked user to block from list
    if query.data.startswith("blockpick_"):
        uid = query.data.replace("blockpick_", "")
        data = load_data()
        info = data.get("activated_users", {}).get(uid, {})
        name = info.get("name", "Unknown")
        uname = f"@{info['username']}" if info.get("username") else "No username"
        expiry = info.get("expiry", "N/A")
        left = days_left(info.get("expiry", ""))
        key = info.get("key", "N/A")
        blocked = data.get("blocked_users", {})

        await query.answer()

        keyboard = [
            [
                InlineKeyboardButton("🚫 Spam", callback_data=f"blockdo_{uid}_Spamming the bot"),
                InlineKeyboardButton("⚠️ Rule Violation", callback_data=f"blockdo_{uid}_Violated rules")
            ],
            [
                InlineKeyboardButton("🤬 Abuse", callback_data=f"blockdo_{uid}_Abusive behavior"),
                InlineKeyboardButton("🔑 Key Misuse", callback_data=f"blockdo_{uid}_Key misuse")
            ],
            [InlineKeyboardButton("✏️ Custom Reason — Type Below", callback_data=f"blocktype_{uid}")],
            [InlineKeyboardButton("❌ Cancel", callback_data="blockcancel")]
        ]

        await query.message.edit_text(
            f"🚫 <b>Block This User?</b>\n\n"
            f"👤 <b>Name:</b> {name}\n"
            f"🔖 <b>Username:</b> {uname}\n"
            f"🆔 <b>ID:</b> <code>{uid}</code>\n"
            f"🔑 <b>Key:</b> <code>{key}</code>\n"
            f"📅 <b>Expiry:</b> {expiry}\n"
            f"⏳ <b>Days Left:</b> {left} days\n\n"
            f"📋 <b>Select block reason below:</b>",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="HTML"
        )
        return

    # Admin confirmed block with preset reason
    if query.data.startswith("blockdo_"):
        parts = query.data.replace("blockdo_", "").split("_", 1)
        uid = parts[0]
        reason = parts[1] if len(parts) > 1 else "No reason given"
        data = load_data()
        await query.answer("🚫 User Blocked!", show_alert=True)
        try:
            await query.message.delete()
        except:
            pass
        await do_block_user(context, query.message, uid, reason, data)
        return

    # Admin wants custom reason — ask to type
    if query.data.startswith("blocktype_"):
        uid = query.data.replace("blocktype_", "")
        context.user_data["pending_block_uid"] = uid
        await query.answer()
        await query.message.edit_text(
            f"✏️ <b>Type your custom reason:</b>\n\nSend: <code>/blockconfirm Your reason here</code>",
            parse_mode="HTML"
        )
        return

    # Cancel block
    if query.data == "blockcancel":
        await query.answer("Cancelled!", show_alert=False)
        try:
            await query.message.delete()
        except:
            pass
        return

    # Admin picked blocked user to unblock
    if query.data.startswith("unblockpick_"):
        uid = query.data.replace("unblockpick_", "")
        data = load_data()
        info = data.get("activated_users", {}).get(uid, {})
        name = info.get("name", "Unknown")
        uname = f"@{info['username']}" if info.get("username") else "No username"
        expiry = info.get("expiry", "N/A")
        left = days_left(info.get("expiry", ""))
        reason = data.get("blocked_users", {}).get(uid, "No reason")

        await query.answer()
        keyboard = [
            [InlineKeyboardButton("✅ Yes, Unblock!", callback_data=f"unblockdo_{uid}")],
            [InlineKeyboardButton("❌ Cancel", callback_data="unblockcancel")]
        ]
        await query.message.edit_text(
            f"🔓 <b>Unblock This User?</b>\n\n"
            f"👤 <b>Name:</b> {name}\n"
            f"🔖 <b>Username:</b> {uname}\n"
            f"🆔 <b>ID:</b> <code>{uid}</code>\n"
            f"📅 <b>Expiry:</b> {expiry}\n"
            f"⏳ <b>Days Left:</b> {left} days\n"
            f"📋 <b>Block Reason:</b> {reason}\n\n"
            f"Are you sure you want to unblock this user?",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="HTML"
        )
        return

    # Confirmed unblock
    if query.data.startswith("unblockdo_"):
        uid = query.data.replace("unblockdo_", "")
        data = load_data()
        await query.answer("✅ User Unblocked!", show_alert=True)
        try:
            await query.message.delete()
        except:
            pass
        await do_unblock_user(context, query.message, uid, data)
        return

    # Cancel unblock
    if query.data == "unblockcancel":
        await query.answer("Cancelled!", show_alert=False)
        try:
            await query.message.delete()
        except:
            pass
        return

    # Blocked user contact admin button
    if query.data == "blocked_contact":
        await query.answer()
        await query.message.reply_text(
            "📩 *Contact Admin*\n\n"
            "Type your message like this and send:\n\n"
            "`/contactadmin Your message here`\n\n"
            "*Example:*\n"
            "`/contactadmin Please unblock me, I will follow the rules`",
            parse_mode="Markdown"
        )
        return

    # Admin source/api remove+toggle callbacks
    if query.data.startswith("adm_del_src_"):
        sc_id = query.data.replace("adm_del_src_", "")
        data = load_data()
        src = next((s for s in data.get("source_codes", []) if s["id"] == sc_id), None)
        if not src:
            await query.answer("❌ Already removed!", show_alert=True)
            return
        kb = [
            [InlineKeyboardButton("✅ Yes, Remove", callback_data=f"adm_delconfirm_src_{sc_id}"),
             InlineKeyboardButton("❌ Cancel", callback_data="adm_cancel_del")]
        ]
        await query.answer()
        await query.message.edit_reply_markup(reply_markup=InlineKeyboardMarkup(kb))
        return

    if query.data.startswith("adm_delconfirm_src_"):
        sc_id = query.data.replace("adm_delconfirm_src_", "")
        data = load_data()
        src = next((s for s in data.get("source_codes", []) if s["id"] == sc_id), None)
        if src:
            data["source_codes"] = [s for s in data["source_codes"] if s["id"] != sc_id]
            save_data(data)
            await query.answer("🗑 Removed!", show_alert=True)
            await query.message.delete()
        else:
            await query.answer("❌ Not found!", show_alert=True)
        return

    if query.data.startswith("adm_toggle_src_"):
        sc_id = query.data.replace("adm_toggle_src_", "")
        data = load_data()
        for s in data["source_codes"]:
            if s["id"] == sc_id:
                s["free"] = not s.get("free", False)
                new_tag = "🆓 Free" if s["free"] else "💎 Paid"
                toggle_label = "🔄 Make Paid" if s["free"] else "🔄 Make Free"
                new_text = (
                    f"📦 *{s['name']}* [{new_tag}]\n"
                    f"📝 {s['desc']}\n"
                    f"🔗 {s['link']}\n"
                    f"🆔 `{s['id']}`"
                )
                kb = [[
                    InlineKeyboardButton(toggle_label, callback_data=f"adm_toggle_src_{sc_id}"),
                    InlineKeyboardButton("🗑 Remove", callback_data=f"adm_del_src_{sc_id}")
                ]]
                save_data(data)
                await query.answer(f"✅ Now {new_tag}!")
                await query.message.edit_text(new_text, reply_markup=InlineKeyboardMarkup(kb), parse_mode="Markdown")
                return
        await query.answer("❌ Not found!", show_alert=True)
        return

    if query.data.startswith("adm_del_api_"):
        api_id = query.data.replace("adm_del_api_", "")
        data = load_data()
        api = next((a for a in data.get("api_codes", []) if a["id"] == api_id), None)
        if not api:
            await query.answer("❌ Already removed!", show_alert=True)
            return
        kb = [
            [InlineKeyboardButton("✅ Yes, Remove", callback_data=f"adm_delconfirm_api_{api_id}"),
             InlineKeyboardButton("❌ Cancel", callback_data="adm_cancel_del")]
        ]
        await query.answer()
        await query.message.edit_reply_markup(reply_markup=InlineKeyboardMarkup(kb))
        return

    if query.data.startswith("adm_delconfirm_api_"):
        api_id = query.data.replace("adm_delconfirm_api_", "")
        data = load_data()
        api = next((a for a in data.get("api_codes", []) if a["id"] == api_id), None)
        if api:
            data["api_codes"] = [a for a in data["api_codes"] if a["id"] != api_id]
            save_data(data)
            await query.answer("🗑 Removed!", show_alert=True)
            await query.message.delete()
        else:
            await query.answer("❌ Not found!", show_alert=True)
        return

    if query.data.startswith("adm_toggle_api_"):
        api_id = query.data.replace("adm_toggle_api_", "")
        data = load_data()
        for a in data["api_codes"]:
            if a["id"] == api_id:
                a["free"] = not a.get("free", False)
                new_tag = "🆓 Free" if a["free"] else "💎 Paid"
                toggle_label = "🔄 Make Paid" if a["free"] else "🔄 Make Free"
                new_text = (
                    f"🌐 *{a['name']}* [{new_tag}]\n"
                    f"📝 {a['desc']}\n"
                    f"🔑 `{a['value']}`\n"
                    f"🆔 `{a['id']}`"
                )
                kb = [[
                    InlineKeyboardButton(toggle_label, callback_data=f"adm_toggle_api_{api_id}"),
                    InlineKeyboardButton("🗑 Remove", callback_data=f"adm_del_api_{api_id}")
                ]]
                save_data(data)
                await query.answer(f"✅ Now {new_tag}!")
                await query.message.edit_text(new_text, reply_markup=InlineKeyboardMarkup(kb), parse_mode="Markdown")
                return
        await query.answer("❌ Not found!", show_alert=True)
        return

    if query.data == "adm_cancel_del":
        await query.answer("Cancelled!")
        data = load_data()
        # try to restore original buttons — just remove markup change
        await query.message.edit_reply_markup(reply_markup=None)
        return

    # Wizard callbacks
    if query.data == "wizard_cancel":
        context.user_data.pop("wizard", None)
        context.user_data.pop("wizard_step", None)
        context.user_data.pop("wizard_data", None)
        await query.answer("Cancelled!")
        await query.message.delete()
        return

    if query.data in ("wizard_type_free", "wizard_type_paid"):
        is_free = query.data == "wizard_type_free"
        wdata = context.user_data.get("wizard_data", {})
        wizard_type = context.user_data.get("wizard")
        await query.answer()
        await query.message.delete()
        context.user_data.pop("wizard", None)
        context.user_data.pop("wizard_step", None)
        context.user_data.pop("wizard_data", None)
        await finish_wizard(context, query.message, is_free, wdata, wizard_type)
        return

    # API section callbacks
    if query.data == "api_noop":
        await query.answer()
        return

    if query.data.startswith("apicopy_"):
        api_id = query.data.replace("apicopy_", "")
        data = load_data()
        api = next((a for a in data.get("api_codes", []) if a["id"] == api_id), None)
        if not api:
            await query.answer("❌ Not found!", show_alert=True)
            return
        val = api.get("value", "")
        await query.answer()
        await query.message.reply_text(
            f"`{val}`\n\n_Tap above to copy!_",
            parse_mode="Markdown",
            disable_web_page_preview=True
        )
        return

    if query.data == "api_locked":
        await query.answer("🔒 Premium required! Use /activate YOUR_KEY", show_alert=True)
        return

    if query.data.startswith("api_"):
        api_id = query.data.replace("api_", "")
        data = load_data()
        api = next((a for a in data.get("api_codes", []) if a["id"] == api_id), None)
        if not api:
            await query.answer("❌ API not found!", show_alert=True)
            return
        is_free = api.get("free", False)
        if not is_free and not is_premium(user.id) and user.id not in ADMIN_IDS:
            await query.answer("🔒 Premium required!", show_alert=True)
            return
        await query.answer()
        tag = "🆓 Free API" if is_free else "💎 Premium API"
        val = api.get("value", "")
        is_url = val.startswith("http")
        label = "🔗 *API Link:*" if is_url else "🔑 *API Key:*"

        # Two action buttons
        action_kb = [[InlineKeyboardButton("📋 Copy API", callback_data=f"apicopy_{api['id']}")]]
        if is_url:
            action_kb[0].append(InlineKeyboardButton("🌐 Visit & Test API", url=val))

        await query.message.reply_text(
            f"🌐 *{api['name']}*\n"
            f"🏷 {tag}\n\n"
            f"📝 *Description:*\n{api['desc']}\n\n"
            f"{label}\n`{val}`",
            reply_markup=InlineKeyboardMarkup(action_kb),
            parse_mode="Markdown",
            disable_web_page_preview=True
        )
        return

    # Check join callback
    if query.data == "check_join":
        await query.message.reply_text(
            "✅ Thanks for joining! Use /start to continue.",
            parse_mode="Markdown"
        )
        return

    # Step 1: User clicked Join button — open WA and show Verify button
    if query.data == "wa_join_clicked":
        await query.answer()
        keyboard = [
            [InlineKeyboardButton("📢 Open WhatsApp Channel", url=WHATSAPP_CHANNEL)],
            [InlineKeyboardButton("✅ I Joined — Verify Now!", callback_data="wa_verify")]
        ]
        await query.message.edit_text(
            "✅ *Good! Now join the channel and verify!*\n\n"
            "1️⃣ Click *Open WhatsApp Channel*\n"
            "2️⃣ Join the channel\n"
            "3️⃣ Come back and click *I Joined — Verify Now!*",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown"
        )
        return

    # Step 2: User clicked Verify — now verify them
    if query.data == "wa_verify":
        data = load_data()
        if user.id not in data.get("wa_verified_users", []):
            data["wa_verified_users"].append(user.id)
            save_data(data)
        await query.answer("✅ Verified!", show_alert=True)
        sources = get_free_sources()
        if not sources:
            await query.message.edit_text("📭 No free tools available yet.\n\nCheck back soon! 🔜")
            return
        keyboard = [[InlineKeyboardButton(sc["name"], callback_data=f"src_{sc['id']}")] for sc in sources]
        await query.message.edit_text(
            "✅ *Verified! Welcome!*\n\n"
            "🆓 *Free Tools Unlocked!*\n\n"
            "Choose a tool below 👇",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown"
        )
        return





    sc_id = query.data.replace("src_", "")
    sources = get_all_sources()
    source = next((s for s in sources if s["id"] == sc_id), None)
    if not source:
        return

    # Free source — anyone can access
    if source.get("free", False):
        keyboard = [[InlineKeyboardButton("⬇️ Download Now", url=source["link"])]]
        await query.message.reply_text(
            f"*{source['name']}*\n\n"
            f"📝 {source['desc']}\n\n"
            f"Click the button below to download 👇\n\n"
            f"🔜 *New Source Codes Coming Soon...*",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown"
        )
        return

    # Paid source — check premium
    if user.id not in ADMIN_IDS and not is_premium(user.id):
        await query.message.reply_text(
            "⌛ *Premium required!*\n\n"
            "Contact admin for a key and use /activate.",
            parse_mode="Markdown"
        )
        return

    keyboard = [[InlineKeyboardButton("⬇️ Download Now", url=source["link"])]]
    await query.message.reply_text(
        f"*{source['name']}*\n\n"
        f"📝 {source['desc']}\n\n"
        f"Click the button below to download 👇\n\n"
        f"🔜 *New Source Codes Coming Soon...*",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

# ─── ADMIN: /genkey ───────────────────────────────
async def genkey(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        await update.message.reply_text("❌ Only admin can use this command.")
        return

    if not context.args:
        await update.message.reply_text(
            "❗ *Usage:*\n"
            "`/genkey 1` — 1 day trial\n"
            "`/genkey 7` — 7 days\n"
            "`/genkey 30` — 30 days\n"
            "`/genkey 30 5` — 5 keys of 30 days",
            parse_mode="Markdown"
        )
        return

    try:
        days = int(context.args[0])
        count = int(context.args[1]) if len(context.args) > 1 else 1
        count = min(count, 20)
    except:
        await update.message.reply_text("❌ Wrong format!\nExample: `/genkey 30 5`", parse_mode="Markdown")
        return

    if days <= 0:
        await update.message.reply_text("❌ Days must be greater than 0!", parse_mode="Markdown")
        return

    data = load_data()
    new_keys = []
    for _ in range(count):
        key = generate_key()
        data["keys"][key] = {"used": False, "used_by": None, "days": days}
        new_keys.append(key)
    save_data(data)

    keys_text = "\n".join([f"`{k}`" for k in new_keys])
    if days == 1: label = "1 Day (Trial)"
    elif days == 7: label = "7 Days (1 Week)"
    elif days == 30: label = "30 Days (1 Month)"
    elif days == 365: label = "365 Days (1 Year)"
    else: label = f"{days} Days"

    await update.message.reply_text(
        f"✅ *{count} Key(s) Generated!*\n"
        f"⏳ Access: *{label}*\n\n"
        f"{keys_text}\n\n"
        f"_Timer starts on activation._",
        parse_mode="Markdown"
    )

# ─── ADMIN: /editkey ──────────────────────────────
async def editkey(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return

    if len(context.args) < 2:
        await update.message.reply_text(
            "❗ *Usage:*\n`/editkey PREM-XXXX 30`\n\n"
            "This changes the key's days to 30.",
            parse_mode="Markdown"
        )
        return

    key = context.args[0].strip().upper()
    try:
        new_days = int(context.args[1])
    except:
        await update.message.reply_text("❌ Invalid days!", parse_mode="Markdown")
        return

    data = load_data()
    if key not in data["keys"]:
        await update.message.reply_text("❌ Key not found!", parse_mode="Markdown")
        return

    data["keys"][key]["days"] = new_days

    # If key is already used, also update user's expiry
    used_by = data["keys"][key].get("used_by")
    if used_by and str(used_by) in data["activated_users"]:
        new_expiry = get_expiry_str(new_days)
        data["activated_users"][str(used_by)]["expiry"] = new_expiry
        data["activated_users"][str(used_by)]["days"] = new_days

    save_data(data)
    await update.message.reply_text(
        f"✅ Key `{key}` updated to *{new_days} days*!\n"
        f"{'User expiry also updated.' if used_by else ''}",
        parse_mode="Markdown"
    )

# ─── ADMIN: /genpromo ─────────────────────────────
async def genpromo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return

    if len(context.args) < 2:
        await update.message.reply_text(
            "❗ *Usage:*\n"
            "`/genpromo [days] [max_uses]`\n\n"
            "*Example:*\n"
            "`/genpromo 7 50` — 7 days, usable by 50 people",
            parse_mode="Markdown"
        )
        return

    try:
        days = int(context.args[0])
        max_uses = int(context.args[1])
    except:
        await update.message.reply_text("❌ Wrong format!\nExample: `/genpromo 7 50`", parse_mode="Markdown")
        return

    data = load_data()
    code = generate_promo()
    data["promo_codes"][code] = {
        "days": days,
        "max_uses": max_uses,
        "uses_left": max_uses,
        "used_by": []
    }
    save_data(data)

    await update.message.reply_text(
        f"🎟 *Promo Code Created!*\n\n"
        f"Code: `{code}`\n"
        f"⏳ Days: *{days}*\n"
        f"👥 Max Uses: *{max_uses}*\n\n"
        f"_Share this code publicly! Users redeem with /redeem {code}_",
        parse_mode="Markdown"
    )

# ─── ADMIN: /listpromos ───────────────────────────
async def listpromos(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return

    data = load_data()
    promos = data.get("promo_codes", {})

    if not promos:
        await update.message.reply_text("📭 No promo codes found.")
        return

    lines = [f"🎟 *All Promo Codes ({len(promos)} total):*\n"]
    for code, info in promos.items():
        lines.append(
            f"• `{code}`\n"
            f"  ⏳ {info['days']} days | 👥 {info['uses_left']}/{info['max_uses']} uses left"
        )
    await update.message.reply_text("\n\n".join(lines), parse_mode="Markdown")

# ─── ADMIN: /deletepromo ──────────────────────────
async def deletepromo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return

    if not context.args:
        await update.message.reply_text("❗ `/deletepromo PROMO-XXXX`", parse_mode="Markdown")
        return

    code = context.args[0].strip().upper()
    data = load_data()

    if code not in data.get("promo_codes", {}):
        await update.message.reply_text("❌ Promo code not found!", parse_mode="Markdown")
        return

    del data["promo_codes"][code]
    save_data(data)
    await update.message.reply_text(f"✅ Promo code `{code}` deleted.", parse_mode="Markdown")

# ─── ADMIN: /extenduser ───────────────────────────
async def extenduser(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return

    if len(context.args) < 2:
        await update.message.reply_text(
            "❗ *Usage:*\n`/extenduser [user_id] [days]`\n\n"
            "Example: `/extenduser 123456789 30`",
            parse_mode="Markdown"
        )
        return

    uid = context.args[0].strip()
    try:
        extra_days = int(context.args[1])
    except:
        await update.message.reply_text("❌ Invalid days!", parse_mode="Markdown")
        return

    data = load_data()
    if uid not in data["activated_users"]:
        await update.message.reply_text("❌ User not found in premium list!", parse_mode="Markdown")
        return

    info = data["activated_users"][uid]
    try:
        current = datetime.strptime(info["expiry"], "%Y-%m-%d %H:%M:%S")
    except:
        current = datetime.now()

    new_expiry = current + timedelta(days=extra_days)
    data["activated_users"][uid]["expiry"] = new_expiry.strftime("%Y-%m-%d %H:%M:%S")
    data["activated_users"][uid]["days"] = data["activated_users"][uid].get("days", 0) + extra_days
    save_data(data)

    await update.message.reply_text(
        f"✅ *{info['name']}*'s premium extended by *{extra_days} days*!\n"
        f"📅 New Expiry: `{data['activated_users'][uid]['expiry']}`",
        parse_mode="Markdown"
    )

# ─── ADMIN: /lockbot & /unlockbot ─────────────────
async def lockbot(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    data = load_data()
    data["bot_locked"] = True
    save_data(data)
    await update.message.reply_text(
        "🔒 *Bot is now LOCKED!*\n\nUsers cannot access the bot until you /unlockbot.",
        parse_mode="Markdown"
    )

async def unlockbot(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    data = load_data()
    data["bot_locked"] = False
    save_data(data)
    await update.message.reply_text(
        "🔓 *Bot is now UNLOCKED!*\n\nUsers can access the bot again.",
        parse_mode="Markdown"
    )

# ─── ADMIN: /setchannel ───────────────────────────
async def setchannel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    if not context.args:
        await update.message.reply_text(
            "❗ Usage: `/setchannel @YourChannel`",
            parse_mode="Markdown"
        )
        return
    global CHANNEL_USERNAME
    CHANNEL_USERNAME = context.args[0].strip()
    await update.message.reply_text(
        f"✅ Channel set to *{CHANNEL_USERNAME}*\n\nUsers must join this channel to use the bot.",
        parse_mode="Markdown"
    )

# ─── ADMIN: /broadcast ────────────────────────────
async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return

    if not context.args:
        await update.message.reply_text(
            "❗ *Usage:*\n`/broadcast Your message here`",
            parse_mode="Markdown"
        )
        return

    message = " ".join(context.args)
    data = load_data()
    data = clean_expired_users(data)
    users = data["activated_users"]

    if not users:
        await update.message.reply_text("👥 No active premium users.")
        return

    broadcast_msg = f"📢 *Announcement*\n\n{message}"
    success = 0
    failed = 0
    status_msg = await update.message.reply_text(f"📤 Sending to {len(users)} users...")

    for uid in users:
        try:
            await context.bot.send_message(chat_id=int(uid), text=broadcast_msg, parse_mode="Markdown")
            success += 1
        except:
            failed += 1

    await status_msg.edit_text(
        f"✅ *Broadcast Complete!*\n\n📨 Sent: *{success}*\n❌ Failed: *{failed}*",
        parse_mode="Markdown"
    )

# ─── ADMIN: /listsources ──────────────────────────
async def listsources(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    sources = get_all_sources()
    if not sources:
        await update.message.reply_text("📭 No sources found.\n\nUse ➕ Add Source button to add one.")
        return
    for s in sources:
        tag = "🆓 Free" if s.get("free") else "💎 Paid"
        toggle_label = "🔄 Make Paid" if s.get("free") else "🔄 Make Free"
        keyboard = [
            [
                InlineKeyboardButton(toggle_label, callback_data=f"adm_toggle_src_{s['id']}"),
                InlineKeyboardButton("🗑 Remove", callback_data=f"adm_del_src_{s['id']}")
            ]
        ]
        await update.message.reply_text(
            f"📦 *{s['name']}* [{tag}]\n"
            f"📝 {s['desc']}\n"
            f"🔗 {s['link']}\n"
            f"🆔 `{s['id']}`",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown"
        )

# ─── ADMIN: /addsource ────────────────────────────
async def addsource(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return

    if not context.args:
        await update.message.reply_text(
            "❗ *Usage:*\n"
            "`/addsource Name | Desc | URL | free/paid`\n\n"
            "*Examples:*\n"
            "`/addsource 🔥 IP Tracker | Track IP | https://link.com | paid`\n"
            "`/addsource 🆓 Free Tool | A free tool | https://link.com | free`",
            parse_mode="Markdown"
        )
        return

    full_text = " ".join(context.args)
    parts = [p.strip() for p in full_text.split("|")]

    if len(parts) < 3:
        await update.message.reply_text("❌ Wrong format! Need at least 3 parts separated by |", parse_mode="Markdown")
        return

    name = parts[0]
    desc = parts[1]
    link = parts[2]
    is_free = len(parts) > 3 and parts[3].lower() == "free"

    if not link.startswith("http"):
        await update.message.reply_text("❌ Invalid URL!", parse_mode="Markdown")
        return

    data = load_data()
    sc_id = "sc_" + "".join(random.choices(string.ascii_lowercase + string.digits, k=6))
    data["source_codes"].append({"id": sc_id, "name": name, "desc": desc, "link": link, "free": is_free})
    save_data(data)

    tag = "🆓 Free" if is_free else "💎 Paid"
    await update.message.reply_text(
        f"✅ *Source Code Added!*\n\n"
        f"📦 *{name}* [{tag}]\n"
        f"📝 {desc}\n"
        f"🆔 `{sc_id}`\n\n"
        f"_Remove: /removesource {sc_id}_",
        parse_mode="Markdown"
    )
    # Auto announce to all premium users
    await announce_new_source(context, name, "free" if is_free else "paid")

# ─── ADMIN: /editsource ───────────────────────────
async def editsource(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return

    if not context.args:
        await update.message.reply_text(
            "❗ *Usage:*\n"
            "`/editsource [id] | Name | Desc | URL | free/paid`\n\n"
            "Example:\n"
            "`/editsource sc_yt001 | 🎬 YT Downloader | Updated desc | https://newlink.com | paid`",
            parse_mode="Markdown"
        )
        return

    full_text = " ".join(context.args)
    parts = [p.strip() for p in full_text.split("|")]

    if len(parts) < 4:
        await update.message.reply_text("❌ Wrong format!", parse_mode="Markdown")
        return

    sc_id = parts[0]
    name = parts[1]
    desc = parts[2]
    link = parts[3]
    is_free = len(parts) > 4 and parts[4].lower() == "free"

    data = load_data()
    source = next((s for s in data["source_codes"] if s["id"] == sc_id), None)

    if not source:
        await update.message.reply_text(f"❌ Source `{sc_id}` not found!", parse_mode="Markdown")
        return

    for s in data["source_codes"]:
        if s["id"] == sc_id:
            s["name"] = name
            s["desc"] = desc
            s["link"] = link
            s["free"] = is_free
            break

    save_data(data)
    tag = "🆓 Free" if is_free else "💎 Paid"
    await update.message.reply_text(
        f"✅ *Source Updated!*\n\n"
        f"📦 *{name}* [{tag}]\n"
        f"📝 {desc}\n"
        f"🆔 `{sc_id}`",
        parse_mode="Markdown"
    )

# ─── ADMIN: /removesource ─────────────────────────
# ─── ADMIN: /togglesource ─────────────────────────
async def togglesource(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return

    if not context.args:
        await update.message.reply_text(
            "❗ *Usage:*\n`/togglesource [id]`\n\n"
            "This will switch a paid tool to free or free tool to paid.\n\n"
            "Use /listsources to see all IDs.",
            parse_mode="Markdown"
        )
        return

    sc_id = context.args[0].strip()
    data = load_data()
    source = next((s for s in data.get("source_codes", []) if s["id"] == sc_id), None)

    if not source:
        await update.message.reply_text(f"❌ Source `{sc_id}` not found!\n\nUse /listsources to see all IDs.", parse_mode="Markdown")
        return

    for s in data["source_codes"]:
        if s["id"] == sc_id:
            s["free"] = not s.get("free", False)
            new_type = "🆓 Free" if s["free"] else "💎 Paid"
            break

    save_data(data)
    await update.message.reply_text(
        f"✅ *{source['name']}* is now *{new_type}*!\n\n"
        f"🆔 ID: `{sc_id}`",
        parse_mode="Markdown"
    )

async def removesource(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    if not context.args:
        await update.message.reply_text("❗ `/removesource [id]`\n\nUse /listsources to see IDs.", parse_mode="Markdown")
        return
    sc_id = context.args[0].strip()
    data = load_data()
    source = next((s for s in data.get("source_codes", []) if s["id"] == sc_id), None)
    if not source:
        await update.message.reply_text(f"❌ Source `{sc_id}` not found.", parse_mode="Markdown")
        return
    data["source_codes"] = [s for s in data["source_codes"] if s["id"] != sc_id]
    save_data(data)
    await update.message.reply_text(f"✅ *{source['name']}* removed.", parse_mode="Markdown")

# ─── ADMIN: /listkeys ─────────────────────────────
async def listkeys(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    data = load_data()
    if not data["keys"]:
        await update.message.reply_text("📭 No keys found.")
        return
    lines = ["🔑 *All Keys:*\n"]
    for k, v in data["keys"].items():
        status = f"✅ Used ({v['days']} days)" if v["used"] else f"🟢 Available ({v['days']} days)"
        lines.append(f"`{k}` — {status}")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

# ─── ADMIN: /listusers ────────────────────────────
async def loading_animation(message, steps=8):
    """Show loading animation 0% to 100%"""
    bars = ["▱▱▱▱▱▱▱▱", "█▱▱▱▱▱▱▱", "██▱▱▱▱▱▱", "███▱▱▱▱▱",
            "████▱▱▱▱", "█████▱▱▱", "██████▱▱", "███████▱", "████████"]
    percents = [0, 13, 25, 38, 50, 63, 75, 88, 100]
    for i in range(steps + 1):
        bar = bars[i]
        pct = percents[i]
        try:
            await message.edit_text(f"⏳ Loading...\n\n{bar} {pct}%")
            await asyncio.sleep(0.3)
        except:
            break

async def listusers(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return

    # Loading animation
    loading_msg = await update.message.reply_text("⏳ Loading...\n\n▱▱▱▱▱▱▱▱ 0%")
    await loading_animation(loading_msg)

    data = load_data()
    users = data.get("activated_users", {})

    if not users:
        await loading_msg.edit_text("👥 No premium users found.")
        return

    active = []
    expired_list = []

    for uid, info in users.items():
        try:
            left = days_left(info.get("expiry", ""))
            exp = is_expired(info.get("expiry", ""))
            raw_uname = info.get("username") or ""
            uname = f"@{raw_uname}" if raw_uname else "No username"
            name = info.get("name") or "Unknown"
            expiry = info.get("expiry") or "N/A"

            # Use HTML to avoid markdown breaking on special chars
            entry = (
                f"👤 <b>{name}</b> ({uname})\n"
                f"   🆔 <code>{uid}</code>\n"
                f"   📅 Expiry: <code>{expiry}</code>"
            )
            if exp:
                expired_list.append("⛔ " + entry + f"\n   ❌ <b>Expired</b>")
            elif left <= 1:
                expired_list.append("🔴 " + entry + f"\n   ⏳ <b>{left} day left!</b>")
            elif left <= 3:
                active.append("🟡 " + entry + f"\n   ⏳ <b>{left} days left</b>")
            else:
                active.append("🟢 " + entry + f"\n   ⏳ <b>{left} days left</b>")
        except Exception as e:
            expired_list.append(f"⚠️ User <code>{uid}</code> — data error: {e}")

    total = len(users)
    active_count = len(active)
    expired_count = len(expired_list)

    header = (
        f"👥 <b>Premium Users — Total: {total}</b>\n"
        f"✅ Active: <b>{active_count}</b> | ⛔ Expired/Low: <b>{expired_count}</b>\n"
        f"━━━━━━━━━━━━━━━━━━"
    )

    await loading_msg.edit_text(header, parse_mode="HTML")

    if active:
        active_msg = "🟢 <b>Active Users:</b>\n\n" + "\n\n".join(active)
        chunks = [active_msg[i:i+4000] for i in range(0, len(active_msg), 4000)]
        for chunk in chunks:
            await update.message.reply_text(chunk, parse_mode="HTML")

    if expired_list:
        expired_msg = "⛔ <b>Expired / Low Users:</b>\n\n" + "\n\n".join(expired_list)
        chunks = [expired_msg[i:i+4000] for i in range(0, len(expired_msg), 4000)]
        for chunk in chunks:
            await update.message.reply_text(chunk, parse_mode="HTML")

    if not active and not expired_list:
        await update.message.reply_text("👥 No users found.")

# ─── ADMIN: /removeuser ───────────────────────────
async def removeuser(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    if not context.args:
        await update.message.reply_text("❗ `/removeuser 123456789`", parse_mode="Markdown")
        return
    uid = context.args[0].strip()
    data = load_data()
    if uid not in data["activated_users"]:
        await update.message.reply_text("❌ User not found in premium list.")
        return
    name = data["activated_users"][uid]["name"]
    del data["activated_users"][uid]
    save_data(data)
    await update.message.reply_text(f"✅ *{name}* removed from premium.", parse_mode="Markdown")

# ─── /mystatus ────────────────────────────────────
async def mystatus(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not is_premium(user.id):
        await update.message.reply_text(
            "❌ You Are Free User!\n\n📩 Contact Admin For Premium Key.",
            parse_mode="Markdown"
        )
        return
    info = get_user_info(user.id)
    left = days_left(info["expiry"])
    warn = ""
    if left <= 1:
        warn = "\n\n⚠️ *Expires tomorrow! Contact admin to renew.*"
    elif left <= 3:
        warn = f"\n\n⚠️ *Only {left} days left! Contact admin to renew.*"
    await update.message.reply_text(
        f"📊 *Your Premium Status:*\n\n"
        f"👤 Name: *{info['name']}*\n"
        f"⏳ Remaining: *{left} days*\n"
        f"📅 Expiry: `{info['expiry']}`{warn}",
        parse_mode="Markdown"
    )

# ─── Button Handler ──────────────────────────────
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user = update.effective_user

    # Block check — only allow /contactadmin for blocked users
    if user.id not in ADMIN_IDS:
        data = load_data()
        if is_blocked(user.id, data):
            reason = get_block_reason(user.id, data)
            if text.startswith("/contactadmin") or text == "📩 Contact Admin":
                pass  # Allow contact admin
            else:
                keyboard = [[InlineKeyboardButton("📩 Contact Admin", callback_data="blocked_contact")]]
                await update.message.reply_text(
                    f"🚫 *You Are Blocked!*\n\n"
                    f"📋 *Reason:* {reason}\n\n"
                    f"━━━━━━━━━━━━━━━━━━\n"
                    f"✅ *Only thing you can do:*\n\n"
                    f"📩 `/contactadmin Your message`\n\n"
                    f"*Example:*\n"
                    f"`/contactadmin Please unblock me`\n\n"
                    f"_Or click button below 👇_",
                    reply_markup=InlineKeyboardMarkup(keyboard),
                    parse_mode="Markdown"
                )
                return

    if text in ["💎 Premium Sources", "💎 Sources"]:
        await sources_command(update, context)
    elif text == "🆓 Free Tools":
        await freetools(update, context)
    elif text == "📊 My Status":
        await mystatus(update, context)
    elif text == "❓ Help":
        await help_command(update, context)
    elif text == "💎 Premium APIs":
        await apis_command(update, context)
    elif text == "🆓 Free APIs":
        await freeapis(update, context)
    elif text == "✅ Daily Check-in":
        await checkin(update, context)
    elif text == "🎁 My Referral":
        await referral(update, context)
    elif text == "📩 Contact Admin":
        await update.message.reply_text(
            "📩 *Contact Admin*\n\n"
            "Send your message like this:\n"
            "`/contactadmin Your message here`\n\n"
            "Example:\n"
            "`/contactadmin I have a problem with my key`",
            parse_mode="Markdown"
        )
    elif text == "📢 Join Our Channel":
        keyboard = [[InlineKeyboardButton("📢 Join Our WhatsApp Channel", url=WHATSAPP_CHANNEL)]]
        await update.message.reply_text(
            "📢 *Join our WhatsApp channel for updates, free keys & announcements!*",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown"
        )
    elif text == "🔑 Gen Key" and user.id in ADMIN_IDS:
        await update.message.reply_text(
            "❗ *Usage:*\n`/genkey [days]` or `/genkey [days] [count]`\n\nExample: `/genkey 30 5`",
            parse_mode="Markdown"
        )
    elif text == "👥 List Users" and user.id in ADMIN_IDS:
        await listusers(update, context)
    elif text == "📦 List Sources" and user.id in ADMIN_IDS:
        await listsources(update, context)
    elif text == "📋 List Keys" and user.id in ADMIN_IDS:
        await listkeys(update, context)
    elif text == "🔒 Lock Bot" and user.id in ADMIN_IDS:
        await lockbot(update, context)
    elif text == "🔓 Unlock Bot" and user.id in ADMIN_IDS:
        await unlockbot(update, context)
    elif text == "🌐 List APIs" and user.id in ADMIN_IDS:
        await listapis(update, context)
    elif text == "💎 APIs" and user.id in ADMIN_IDS:
        await apis_command(update, context)
    elif text == "➕ Add Source" and user.id in ADMIN_IDS:
        await start_add_source_wizard(update, context)
    elif text == "➕ Add API" and user.id in ADMIN_IDS:
        await start_add_api_wizard(update, context)
    else:
        # Check if wizard active
        if user.id in ADMIN_IDS and context.user_data.get("wizard"):
            consumed = await handle_wizard(update, context)
            if consumed:
                return
        # Any other message — just show keyboard again
        if user.id in ADMIN_IDS:
            await update.message.reply_text(
                "👑 Use buttons below or type a command!",
                reply_markup=admin_keyboard()
            )
        else:
            await update.message.reply_text(
                "👇 Use the buttons below!",
                reply_markup=user_keyboard()
            )

# ─── ADMIN: /setwacode ───────────────────────────
async def setwacode(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    if not context.args:
        await update.message.reply_text(
            "❗ *Usage:* `/setwacode YOURCODE`\n\n"
            "Example: `/setwacode M1SECRET`\n\n"
            "Post this code in your WhatsApp channel. Users type it here to unlock free tools.",
            parse_mode="Markdown"
        )
        return
    code = context.args[0].strip().upper()
    data = load_data()
    data["wa_code"] = code
    save_data(data)
    await update.message.reply_text(
        f"✅ *WhatsApp Secret Code Updated!*\n\n"
        f"🔑 New Code: `{code}`\n\n"
        f"Post this in your WhatsApp channel. Users must type it to unlock free tools.",
        parse_mode="Markdown"
    )

async def getwacde(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    data = load_data()
    code = data.get("wa_code", "M1FREE")
    verified = len(data.get("wa_verified_users", []))
    await update.message.reply_text(
        f"🔑 *Current WhatsApp Code:* `{code}`\n"
        f"👥 *Verified Users:* {verified}",
        parse_mode="Markdown"
    )

# ─── /contactadmin ───────────────────────────────
async def contactadmin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    data = load_data()

    if is_bot_locked(data) and user.id not in ADMIN_IDS:
        await update.message.reply_text("🔒 Bot is currently locked!")
        return

    if user.id in ADMIN_IDS:
        await update.message.reply_text(
            "ℹ️ You are an admin. Users contact you through this feature.",
            parse_mode="Markdown"
        )
        return

    if not context.args:
        await update.message.reply_text(
            "📩 *Contact Admin*\n\n"
            "Send your message like this:\n"
            "`/contactadmin Your message here`\n\n"
            "Example:\n"
            "`/contactadmin I have a problem with my key`",
            parse_mode="Markdown"
        )
        return

    msg = " ".join(context.args)
    uname = f"@{user.username}" if user.username else "No username"

    # Forward to all admins
    for admin_id in ADMIN_IDS:
        try:
            await context.bot.send_message(
                chat_id=admin_id,
                text=f"📩 <b>New Message from User</b>\n\n"
                     f"👤 <b>{user.full_name}</b> ({uname})\n"
                     f"🆔 <code>{user.id}</code>\n\n"
                     f"💬 <b>Message:</b>\n{msg}\n\n"
                     f"<i>Reply to this user:</i>\n"
                     f"<code>/replyuser {user.id} Your reply here</code>",
                parse_mode="HTML"
            )
        except:
            pass

    await update.message.reply_text(
        "✅ *Message Sent to Admin!*\n\n"
        "Admin will reply you soon. 📩",
        parse_mode="Markdown"
    )

# ─── /replyuser ──────────────────────────────────
async def replyuser(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        await update.message.reply_text("❌ Only admin can use this command.")
        return

    if len(context.args) < 2:
        await update.message.reply_text(
            "❗ *Usage:*\n`/replyuser [user_id] Your reply message`\n\n"
            "Example:\n`/replyuser 123456789 Your key has been activated!`",
            parse_mode="Markdown"
        )
        return

    target_id = context.args[0].strip()
    reply_msg = " ".join(context.args[1:])

    try:
        await context.bot.send_message(
            chat_id=int(target_id),
            text=f"📩 <b>Message from Admin</b>\n\n"
                 f"💬 {reply_msg}",
            parse_mode="HTML"
        )
        await update.message.reply_text(
            f"✅ Reply sent to user <code>{target_id}</code>!",
            parse_mode="HTML"
        )
    except Exception as e:
        await update.message.reply_text(
            f"❌ Failed to send message!\nError: {e}"
        )

# ─── Block helper ────────────────────────────────
async def do_block_user(context, reply_target, uid, reason, data=None):
    if data is None:
        data = load_data()
    if uid in data.get("blocked_users", {}):
        await reply_target.reply_text(f"⚠️ User `{uid}` is already blocked!", parse_mode="Markdown")
        return
    data.setdefault("blocked_users", {})[uid] = reason

    # Auto remove premium access
    was_premium = uid in data.get("activated_users", {})
    if was_premium:
        del data["activated_users"][uid]

    save_data(data)
    try:
        from telegram import InlineKeyboardButton, InlineKeyboardMarkup
        kb = [[InlineKeyboardButton("📩 Contact Admin", callback_data="blocked_contact")]]
        await context.bot.send_message(
            chat_id=int(uid),
            text=f"🚫 <b>You have been blocked!</b>\n\n"
                 f"📋 <b>Reason:</b> {reason}\n\n"
                 f"━━━━━━━━━━━━━━━━━━\n"
                 f"✅ <b>What you CAN do:</b>\n"
                 f"📩 /contactadmin Your message\n\n"
                 f"❌ <b>What you CANNOT do:</b>\n"
                 f"• Access premium sources\n"
                 f"• Access free tools\n"
                 f"• Use any other commands",
            reply_markup=InlineKeyboardMarkup(kb),
            parse_mode="HTML"
        )
    except:
        pass
    await reply_target.reply_text(
        f"✅ User <code>{uid}</code> blocked!\n📋 Reason: {reason}",
        parse_mode="HTML"
    )

# ─── ADMIN: /blockuser ───────────────────────────
async def blockuser(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return

    data = load_data()

    # No args — show user list with buttons
    if not context.args:
        users = data.get("activated_users", {})
        blocked = data.get("blocked_users", {})

        if not users:
            await update.message.reply_text("👥 No users found.")
            return

        keyboard = []
        for uid, info in users.items():
            if uid in blocked:
                continue  # skip already blocked
            name = info.get("name", "Unknown")
            uname = f"@{info['username']}" if info.get("username") else ""
            label = f"👤 {name} {uname}".strip()
            keyboard.append([InlineKeyboardButton(label, callback_data=f"blockpick_{uid}")])

        if not keyboard:
            await update.message.reply_text("⚠️ All users are already blocked or no users found.")
            return

        await update.message.reply_text(
            "🚫 *Select User to Block:*\n\nClick a user to block them 👇",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown"
        )
        return

    # Args provided — direct block
    if len(context.args) < 2:
        await update.message.reply_text(
            "❗ *Usage:*\n`/blockuser [user_id] [reason]`\n\n"
            "Or just `/blockuser` to see user list with buttons.",
            parse_mode="Markdown"
        )
        return

    uid = context.args[0].strip()
    reason = " ".join(context.args[1:])
    await do_block_user(context, update.message, uid, reason, data)

# ─── ADMIN: /unblockuser ─────────────────────────
async def unblockuser(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return

    data = load_data()
    blocked = data.get("blocked_users", {})

    # No args — show blocked users list with buttons
    if not context.args:
        if not blocked:
            await update.message.reply_text("✅ No blocked users found.")
            return

        keyboard = []
        for uid, reason in blocked.items():
            # Get name from activated_users if exists
            info = data.get("activated_users", {}).get(uid, {})
            name = info.get("name", "Unknown")
            uname = f"@{info['username']}" if info.get("username") else ""
            label = f"🔴 {name} {uname}".strip()
            keyboard.append([InlineKeyboardButton(label, callback_data=f"unblockpick_{uid}")])

        await update.message.reply_text(
            f"🔓 *Select User to Unblock:*\n\n{len(blocked)} blocked users. Click to unblock 👇",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown"
        )
        return

    # Direct unblock by ID
    uid = context.args[0].strip()
    await do_unblock_user(context, update.message, uid, data)


async def do_unblock_user(context, reply_target, uid, data=None):
    if data is None:
        data = load_data()
    blocked = data.get("blocked_users", {})
    if uid not in blocked:
        await reply_target.reply_text(f"⚠️ User <code>{uid}</code> is not blocked!", parse_mode="HTML")
        return
    del data["blocked_users"][uid]
    save_data(data)
    try:
        await context.bot.send_message(
            chat_id=int(uid),
            text="✅ <b>You have been unblocked!</b>\n\nYou can now use the bot again.\nUse /start to continue! 🎉",
            parse_mode="HTML"
        )
    except:
        pass
    info = data.get("activated_users", {}).get(uid, {})
    name = info.get("name", uid)
    await reply_target.reply_text(
        f"✅ <b>{name}</b> (<code>{uid}</code>) has been unblocked!\n\nUser has been notified. ✅",
        parse_mode="HTML"
    )

# ─── ADMIN: /listblocked ─────────────────────────
async def listblocked(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return

    data = load_data()
    blocked = data.get("blocked_users", {})

    if not blocked:
        await update.message.reply_text("✅ No blocked users.")
        return

    lines = [f"🚫 <b>Blocked Users ({len(blocked)}):</b>\n"]
    for uid, reason in blocked.items():
        lines.append(f"🔴 <code>{uid}</code>\n   📋 {reason}")

    await update.message.reply_text("\n\n".join(lines), parse_mode="HTML")

# ─── ADMIN: /blockconfirm ────────────────────────
async def blockconfirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return

    uid = context.user_data.get("pending_block_uid")
    name = context.user_data.get("pending_block_name", uid)

    if not uid:
        await update.message.reply_text(
            "❗ Use `/blockuser` first to select a user.",
            parse_mode="Markdown"
        )
        return

    if not context.args:
        await update.message.reply_text(
            "❗ Provide a reason: `/blockconfirm Reason here`",
            parse_mode="Markdown"
        )
        return

    reason = " ".join(context.args)
    data = load_data()
    await do_block_user(context, update.message, uid, reason, data)

    # Clear pending
    context.user_data.pop("pending_block_uid", None)
    context.user_data.pop("pending_block_name", None)

# ─── FEATURE 31: Daily Check-in ──────────────────
async def checkin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    uid = str(user.id)
    data = load_data()

    if is_bot_locked(data) and user.id not in ADMIN_IDS:
        await update.message.reply_text("🔒 Bot is currently locked!")
        return

    if is_blocked(user.id, data):
        await update.message.reply_text("🚫 You are blocked!")
        return

    today = datetime.now().strftime("%Y-%m-%d")
    checkins = data.get("checkins", {})
    user_checkins = checkins.get(uid, {"last": "", "streak": 0, "total": 0})

    last_checkin = user_checkins.get("last", "")
    streak = user_checkins.get("streak", 0)
    total = user_checkins.get("total", 0)

    if last_checkin == today:
        next_checkin = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        await update.message.reply_text(
            f"⏰ *Already checked in today!*\n\n"
            f"🔥 Current Streak: *{streak} days*\n"
            f"📅 Next check-in: *Tomorrow*\n\n"
            f"Keep your streak going! 💪",
            parse_mode="Markdown"
        )
        return

    # Check streak continuity
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    if last_checkin == yesterday:
        streak += 1
    else:
        streak = 1

    total += 1
    reward_msg = ""

    # Streak rewards
    if streak == 7:
        reward_msg = "\n🎁 *7-Day Streak Reward: 1 FREE day added!*"
        if uid in data.get("activated_users", {}):
            info = data["activated_users"][uid]
            try:
                exp = datetime.strptime(info["expiry"], "%Y-%m-%d %H:%M:%S")
            except:
                exp = datetime.now()
            new_exp = exp + timedelta(days=1)
            data["activated_users"][uid]["expiry"] = new_exp.strftime("%Y-%m-%d %H:%M:%S")
    elif streak == 14:
        reward_msg = "\n🎁 *14-Day Streak Reward: 2 FREE days added!*"
        if uid in data.get("activated_users", {}):
            info = data["activated_users"][uid]
            try:
                exp = datetime.strptime(info["expiry"], "%Y-%m-%d %H:%M:%S")
            except:
                exp = datetime.now()
            new_exp = exp + timedelta(days=2)
            data["activated_users"][uid]["expiry"] = new_exp.strftime("%Y-%m-%d %H:%M:%S")
    elif streak == 30:
        reward_msg = "\n🎁 *30-Day Streak Reward: 5 FREE days added!*"
        if uid in data.get("activated_users", {}):
            info = data["activated_users"][uid]
            try:
                exp = datetime.strptime(info["expiry"], "%Y-%m-%d %H:%M:%S")
            except:
                exp = datetime.now()
            new_exp = exp + timedelta(days=5)
            data["activated_users"][uid]["expiry"] = new_exp.strftime("%Y-%m-%d %H:%M:%S")

    data["checkins"][uid] = {"last": today, "streak": streak, "total": total}
    save_data(data)

    fire = "🔥" * min(streak, 10)
    await update.message.reply_text(
        f"✅ *Daily Check-in Done!*\n\n"
        f"{fire}\n"
        f"🔥 Streak: *{streak} days*\n"
        f"📊 Total Check-ins: *{total}*\n\n"
        f"🎁 *Streak Rewards:*\n"
        f"• 7 days  → +1 free day\n"
        f"• 14 days → +2 free days\n"
        f"• 30 days → +5 free days"
        f"{reward_msg}",
        parse_mode="Markdown"
    )

# ─── FEATURE 41: Scheduled Broadcast ─────────────
async def schedulebroadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return

    if len(context.args) < 2:
        await update.message.reply_text(
            "❗ *Usage:*\n`/schedulebc HH:MM Your message`\n\n"
            "*Example:*\n"
            "`/schedulebc 10:30 🔥 New tools added! Check /sources`\n\n"
            "Time is in 24hr format. Broadcast will send today at that time.",
            parse_mode="Markdown"
        )
        return

    time_str = context.args[0].strip()
    message = " ".join(context.args[1:])

    try:
        hour, minute = map(int, time_str.split(":"))
        assert 0 <= hour <= 23 and 0 <= minute <= 59
    except:
        await update.message.reply_text("❌ Invalid time format! Use HH:MM (e.g. 10:30)", parse_mode="Markdown")
        return

    now = datetime.now()
    scheduled_time = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if scheduled_time < now:
        scheduled_time += timedelta(days=1)

    data = load_data()
    data["scheduled_broadcasts"].append({
        "time": scheduled_time.strftime("%Y-%m-%d %H:%M:%S"),
        "message": message,
        "created_by": update.effective_user.id
    })
    save_data(data)

    await update.message.reply_text(
        f"⏰ *Broadcast Scheduled!*\n\n"
        f"📅 Time: *{scheduled_time.strftime('%Y-%m-%d %H:%M')}*\n"
        f"💬 Message: {message}\n\n"
        f"Use /listscheduled to view all scheduled broadcasts.",
        parse_mode="Markdown"
    )

async def listscheduled(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    data = load_data()
    scheduled = data.get("scheduled_broadcasts", [])
    if not scheduled:
        await update.message.reply_text("📭 No scheduled broadcasts.")
        return
    lines = [f"⏰ *Scheduled Broadcasts ({len(scheduled)}):*\n"]
    for i, s in enumerate(scheduled):
        lines.append(f"{i+1}. 📅 `{s['time']}`\n   💬 {s['message'][:50]}...")
    lines.append("\n_Use /cancelscheduled [number] to cancel_")
    await update.message.reply_text("\n\n".join(lines), parse_mode="Markdown")

async def cancelscheduled(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    if not context.args:
        await update.message.reply_text("❗ `/cancelscheduled 1`", parse_mode="Markdown")
        return
    try:
        idx = int(context.args[0]) - 1
        data = load_data()
        scheduled = data.get("scheduled_broadcasts", [])
        if idx < 0 or idx >= len(scheduled):
            await update.message.reply_text("❌ Invalid number!")
            return
        removed = scheduled.pop(idx)
        save_data(data)
        await update.message.reply_text(f"✅ Scheduled broadcast cancelled:\n`{removed['message'][:50]}`", parse_mode="Markdown")
    except:
        await update.message.reply_text("❌ Invalid number!")

async def check_scheduled_broadcasts(context):
    """Job: runs every minute to check and send scheduled broadcasts"""
    now = datetime.now()
    data = load_data()
    scheduled = data.get("scheduled_broadcasts", [])
    to_send = []
    remaining = []

    for s in scheduled:
        try:
            scheduled_time = datetime.strptime(s["time"], "%Y-%m-%d %H:%M:%S")
            if now >= scheduled_time:
                to_send.append(s)
            else:
                remaining.append(s)
        except:
            pass

    if not to_send:
        return

    data["scheduled_broadcasts"] = remaining
    save_data(data)

    users = data.get("activated_users", {})
    for s in to_send:
        msg = f"📢 *Scheduled Announcement*\n\n{s['message']}"
        success = 0
        for uid in users:
            try:
                if not is_expired(users[uid].get("expiry", "")):
                    await context.bot.send_message(chat_id=int(uid), text=msg, parse_mode="Markdown")
                    success += 1
            except:
                pass
        # Notify admins
        for admin_id in ADMIN_IDS:
            try:
                await context.bot.send_message(
                    chat_id=admin_id,
                    text=f"✅ *Scheduled broadcast sent!*\n📨 Sent to {success} users.\n💬 {s['message'][:50]}",
                    parse_mode="Markdown"
                )
            except:
                pass

# ─── FEATURE 3: Auto announce when source added ───
async def announce_new_source(context, source_name, source_type):
    """Auto notify all active users when new source added"""
    data = load_data()
    users = data.get("activated_users", {})
    tag = "🆓 Free Tool" if source_type == "free" else "💎 Premium Tool"
    emoji = "🆓" if source_type == "free" else "💎"

    msg = (
        f"🔔 *New Source Code Added!*\n"
        f"━━━━━━━━━━━━━━━━━━\n\n"
        f"{emoji} *{source_name}*\n"
        f"🏷 {tag}\n\n"
        f"✅ Go check it out now!\n"
        f"👉 /sources"
    )

    success = 0
    for uid in users:
        try:
            if not is_expired(users[uid].get("expiry", "")):
                await context.bot.send_message(chat_id=int(uid), text=msg, parse_mode="Markdown")
                success += 1
        except:
            pass

    # Notify admins how many got the message
    for admin_id in ADMIN_IDS:
        try:
            await context.bot.send_message(
                chat_id=admin_id,
                text=f"📢 *Auto Announcement Sent!*\n\n"
                     f"📦 *{source_name}* [{tag}]\n"
                     f"✅ Delivered to *{success}* active users.",
                parse_mode="Markdown"
            )
        except:
            pass

# ─── Referral System ─────────────────────────────
async def referral(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    uid = str(user.id)
    data = load_data()

    if is_bot_locked(data) and user.id not in ADMIN_IDS:
        await update.message.reply_text("🔒 Bot is currently locked!")
        return

    if is_blocked(user.id, data):
        await update.message.reply_text("🚫 You are blocked!")
        return

    reward_days = data.get("referral_reward_days", 3)
    referrals = data.get("referrals", {})
    my_refs = referrals.get(uid, {"referred": [], "total_earned": 0})
    total_refs = len(my_refs.get("referred", []))
    earned = my_refs.get("total_earned", 0)

    bot_username = (await context.bot.get_me()).username
    ref_link = f"https://t.me/{bot_username}?start=ref_{uid}"

    await update.message.reply_text(
        f"🎁 *Your Referral Link*\n\n"
        f"Share this link with friends!\n"
        f"Each friend who joins = *+{reward_days} free days* for you!\n\n"
        f"🔗 Your Link:\n`{ref_link}`\n\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"👥 Total Referrals: *{total_refs}*\n"
        f"🎁 Total Days Earned: *{earned} days*\n\n"
        f"_Share link → Friend joins → You get {reward_days} free days!_",
        parse_mode="Markdown"
    )

async def setreferralreward(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    if not context.args:
        await update.message.reply_text(
            "❗ *Usage:* `/setreferralreward [days]`\n\n"
            "Example: `/setreferralreward 5` — 5 days per referral",
            parse_mode="Markdown"
        )
        return
    try:
        days = int(context.args[0])
        assert days > 0
    except:
        await update.message.reply_text("❌ Invalid days!")
        return
    data = load_data()
    data["referral_reward_days"] = days
    save_data(data)
    await update.message.reply_text(
        f"✅ Referral reward set to *{days} days* per referral!",
        parse_mode="Markdown"
    )

async def referralstats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    data = load_data()
    referrals = data.get("referrals", {})
    reward_days = data.get("referral_reward_days", 3)

    if not referrals:
        await update.message.reply_text("📭 No referrals yet.")
        return

    lines = [f"📊 *Referral Stats*\nReward: *{reward_days} days* per referral\n━━━━━━━━━━━━━━━━\n"]
    for uid, info in sorted(referrals.items(), key=lambda x: len(x[1].get("referred",[])), reverse=True):
        udata = data.get("activated_users", {}).get(uid, {})
        name = udata.get("name", f"User {uid}")
        count = len(info.get("referred", []))
        earned = info.get("total_earned", 0)
        lines.append(f"👤 *{name}*\n   👥 Refs: {count} | 🎁 Earned: {earned} days")

    await update.message.reply_text("\n\n".join(lines), parse_mode="Markdown")

# ─── /apis (Premium API section) ────────────────
async def apis_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    data = load_data()

    if is_bot_locked(data) and user.id not in ADMIN_IDS:
        await update.message.reply_text("🔒 Bot is currently locked!")
        return

    if user.id not in ADMIN_IDS and not is_premium(user.id):
        await update.message.reply_text(
            "🔒 *Premium key required!*\n\n"
            "Use `/activate YOUR_KEY` to unlock.\n"
            "📩 Contact admin to get a key!\n\n"
            "🆓 /freeapis — Free APIs available!",
            parse_mode="Markdown"
        )
        return

    loading_msg = await update.message.reply_text("⏳ Loading...\n\n▱▱▱▱▱▱▱▱ 0%")
    await loading_animation(loading_msg)

    apis = get_paid_apis()
    if not apis:
        await loading_msg.edit_text("📭 No premium APIs available yet.\n\nCheck back soon! 🔜")
        return

    keyboard = [[InlineKeyboardButton(a["name"], callback_data=f"api_{a['id']}")] for a in apis]
    await loading_msg.edit_text(
        f"🔌 *Premium APIs*\n\n{len(apis)} APIs available. Choose one below 👇",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

# ─── /freeapis ───────────────────────────────────
async def freeapis(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    data = load_data()

    if is_bot_locked(data) and user.id not in ADMIN_IDS:
        await update.message.reply_text("🔒 Bot is currently locked!")
        return

    if user.id not in ADMIN_IDS:
        if user.id not in data.get("wa_verified_users", []):
            keyboard = [
                [InlineKeyboardButton("📢 Join WhatsApp Channel", url=WHATSAPP_CHANNEL)],
                [InlineKeyboardButton("✅ I Joined — Verify Me!", callback_data="wa_verify")]
            ]
            await update.message.reply_text(
                "📢 *Join Our WhatsApp Channel First!*\n\n"
                "1️⃣ Click *Join WhatsApp Channel*\n"
                "2️⃣ Join our channel\n"
                "3️⃣ Click *I Joined — Verify Me!*\n\n"
                "🔓 Free APIs will unlock instantly!",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="Markdown"
            )
            return

    apis = get_free_apis()
    if not apis:
        await update.message.reply_text(
            "📭 *No free APIs available yet.*\n\nCheck back soon! 🔜",
            parse_mode="Markdown"
        )
        return

    keyboard = [[InlineKeyboardButton(a["name"], callback_data=f"api_{a['id']}")] for a in apis]
    await update.message.reply_text(
        f"🆓 *Free APIs*\n\n{len(apis)} APIs available. No key needed! 👇",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

# ─── ADMIN: /addapi ──────────────────────────────
async def addapi(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return

    if not context.args:
        await update.message.reply_text(
            "❗ *Usage:*\n"
            "`/addapi Name | Description | API_Key_or_URL | free/paid`\n\n"
            "*Examples:*\n"
            "`/addapi 🔥 IP API | Get IP info | https://api.ipify.org | free`\n"
            "`/addapi 🔑 SMS API | Send SMS | YOUR_API_KEY_HERE | paid`",
            parse_mode="Markdown"
        )
        return

    full_text = " ".join(context.args)
    parts = [p.strip() for p in full_text.split("|")]

    if len(parts) < 3:
        await update.message.reply_text("❌ Need at least 3 parts separated by |", parse_mode="Markdown")
        return

    name = parts[0]
    desc = parts[1]
    api_value = parts[2]
    is_free = len(parts) > 3 and parts[3].lower() == "free"

    data = load_data()
    api_id = "api_" + "".join(random.choices(string.ascii_lowercase + string.digits, k=6))
    data["api_codes"].append({
        "id": api_id,
        "name": name,
        "desc": desc,
        "value": api_value,
        "free": is_free
    })
    save_data(data)

    tag = "🆓 Free" if is_free else "💎 Paid"
    await update.message.reply_text(
        f"✅ *API Added!*\n\n"
        f"🔌 *{name}* [{tag}]\n"
        f"📝 {desc}\n"
        f"🆔 `{api_id}`\n\n"
        f"_Remove: /removeapi {api_id}_",
        parse_mode="Markdown"
    )

# ─── ADMIN: /removeapi ───────────────────────────
async def removeapi(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    if not context.args:
        await update.message.reply_text("❗ `/removeapi [id]`\n\nUse /listapis to see IDs.", parse_mode="Markdown")
        return
    api_id = context.args[0].strip()
    data = load_data()
    api = next((a for a in data.get("api_codes", []) if a["id"] == api_id), None)
    if not api:
        await update.message.reply_text(f"❌ API `{api_id}` not found.", parse_mode="Markdown")
        return
    data["api_codes"] = [a for a in data["api_codes"] if a["id"] != api_id]
    save_data(data)
    await update.message.reply_text(f"✅ *{api['name']}* removed.", parse_mode="Markdown")

# ─── ADMIN: /listapis ────────────────────────────
async def listapis(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    apis = get_all_apis()
    if not apis:
        await update.message.reply_text("📭 No APIs found.\n\nUse ➕ Add API button to add one.")
        return
    for a in apis:
        tag = "🆓 Free" if a.get("free") else "💎 Paid"
        toggle_label = "🔄 Make Paid" if a.get("free") else "🔄 Make Free"
        keyboard = [
            [
                InlineKeyboardButton(toggle_label, callback_data=f"adm_toggle_api_{a['id']}"),
                InlineKeyboardButton("🗑 Remove", callback_data=f"adm_del_api_{a['id']}")
            ]
        ]
        val = a.get("value", "")
        label = "🔗 Link" if val.startswith("http") else "🔑 Key"
        await update.message.reply_text(
            f"🌐 *{a['name']}* [{tag}]\n"
            f"📝 {a['desc']}\n"
            f"{label}: `{val}`\n"
            f"🆔 `{a['id']}`",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown",
            disable_web_page_preview=True
        )

# ─── ADMIN: /toggleapi ───────────────────────────
async def toggleapi(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    if not context.args:
        await update.message.reply_text("❗ `/toggleapi [id]`", parse_mode="Markdown")
        return
    api_id = context.args[0].strip()
    data = load_data()
    api = next((a for a in data.get("api_codes", []) if a["id"] == api_id), None)
    if not api:
        await update.message.reply_text(f"❌ API `{api_id}` not found!", parse_mode="Markdown")
        return
    for a in data["api_codes"]:
        if a["id"] == api_id:
            a["free"] = not a.get("free", False)
            new_type = "🆓 Free" if a["free"] else "💎 Paid"
            break
    save_data(data)
    await update.message.reply_text(
        f"✅ *{api['name']}* is now *{new_type}*!\n🆔 `{api_id}`",
        parse_mode="Markdown"
    )

# ─── APIs Section ─────────────────────────────────
async def apis_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    data = load_data()

    if is_bot_locked(data) and user.id not in ADMIN_IDS:
        await update.message.reply_text("🔒 Bot is currently locked!")
        return

    if is_blocked(user.id, data):
        await update.message.reply_text("🚫 You are blocked!")
        return

    all_apis = data.get("api_codes", [])
    is_admin = user.id in ADMIN_IDS
    is_prem = is_premium(user.id)

    # Free APIs visible to all verified users, paid only to premium
    if not all_apis:
        await update.message.reply_text(
            "📭 *No APIs available yet.*\n\nCheck back soon! 🔜",
            parse_mode="Markdown"
        )
        return

    free_apis = [a for a in all_apis if a.get("free")]
    paid_apis = [a for a in all_apis if not a.get("free")]

    loading_msg = await update.message.reply_text("⏳ Loading...\n\n▱▱▱▱▱▱▱▱ 0%")
    await loading_animation(loading_msg)

    keyboard = []

    if free_apis:
        keyboard.append([InlineKeyboardButton("━━ 🆓 FREE APIs ━━", callback_data="api_noop")])
        for a in free_apis:
            keyboard.append([InlineKeyboardButton(a["name"], callback_data=f"api_{a['id']}")])

    if paid_apis:
        keyboard.append([InlineKeyboardButton("━━ 💎 PREMIUM APIs ━━", callback_data="api_noop")])
        if is_admin or is_prem:
            for a in paid_apis:
                keyboard.append([InlineKeyboardButton(a["name"], callback_data=f"api_{a['id']}")])
        else:
            keyboard.append([InlineKeyboardButton("🔒 Unlock Premium to Access", callback_data="api_locked")])

    total = len(free_apis) + (len(paid_apis) if (is_admin or is_prem) else 0)
    await loading_msg.edit_text(
        f"🌐 *API Collection*\n\n"
        f"🆓 Free: {len(free_apis)} | 💎 Premium: {len(paid_apis)}\n\n"
        f"Select an API below 👇",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

# (duplicate listapis removed)

async def addapi(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    if not context.args:
        await update.message.reply_text(
            "❗ *Usage:*\n"
            "`/addapi Name | Desc | API_Key_or_URL | free/paid`\n\n"
            "*Examples:*\n"
            "`/addapi 🔥 IP API | Get IP info | https://api.ipify.org | free`\n"
            "`/addapi 🤖 AI API | GPT API key | sk-xxxxxxxxxxxx | paid`",
            parse_mode="Markdown"
        )
        return
    full_text = " ".join(context.args)
    parts = [p.strip() for p in full_text.split("|")]
    if len(parts) < 3:
        await update.message.reply_text("❌ Wrong format! Need at least 3 parts separated by |")
        return
    name = parts[0]
    desc = parts[1]
    key_or_url = parts[2]
    is_free = len(parts) > 3 and parts[3].lower() == "free"

    data = load_data()
    api_id = "api_" + "".join(random.choices(string.ascii_lowercase + string.digits, k=6))
    data["api_codes"].append({"id": api_id, "name": name, "desc": desc, "value": key_or_url, "free": is_free})
    save_data(data)

    tag = "🆓 Free" if is_free else "💎 Paid"
    await update.message.reply_text(
        f"✅ *API Added!*\n\n"
        f"🌐 *{name}* [{tag}]\n"
        f"📝 {desc}\n"
        f"🆔 `{api_id}`\n\n"
        f"_Remove: /removeapi {api_id}_",
        parse_mode="Markdown"
    )

async def editapi(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    if not context.args:
        await update.message.reply_text(
            "❗ *Usage:*\n`/editapi [id] | Name | Desc | Key/URL | free/paid`",
            parse_mode="Markdown"
        )
        return
    full_text = " ".join(context.args)
    parts = [p.strip() for p in full_text.split("|")]
    if len(parts) < 4:
        await update.message.reply_text("❌ Wrong format!")
        return
    api_id = parts[0]
    name = parts[1]
    desc = parts[2]
    key_or_url = parts[3]
    is_free = len(parts) > 4 and parts[4].lower() == "free"

    data = load_data()
    found = False
    for a in data["api_codes"]:
        if a["id"] == api_id:
            a["name"] = name
            a["desc"] = desc
            a["value"] = key_or_url
            a["free"] = is_free
            found = True
            break
    if not found:
        await update.message.reply_text(f"❌ API `{api_id}` not found!\n\nUse /listapis to see IDs.", parse_mode="Markdown")
        return
    save_data(data)
    tag = "🆓 Free" if is_free else "💎 Paid"
    await update.message.reply_text(
        f"✅ *API Updated!*\n\n🌐 *{name}* [{tag}]\n📝 {desc}\n🆔 `{api_id}`",
        parse_mode="Markdown"
    )

async def toggleapi(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    if not context.args:
        await update.message.reply_text("❗ `/toggleapi [id]`\n\nUse /listapis to see IDs.", parse_mode="Markdown")
        return
    api_id = context.args[0].strip()
    data = load_data()
    found = False
    new_type = ""
    api_name = ""
    for a in data["api_codes"]:
        if a["id"] == api_id:
            a["free"] = not a.get("free", False)
            new_type = "🆓 Free" if a["free"] else "💎 Paid"
            api_name = a["name"]
            found = True
            break
    if not found:
        await update.message.reply_text(f"❌ API `{api_id}` not found!", parse_mode="Markdown")
        return
    save_data(data)
    await update.message.reply_text(
        f"✅ *{api_name}* is now *{new_type}*!\n🆔 `{api_id}`",
        parse_mode="Markdown"
    )

async def removeapi(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    if not context.args:
        await update.message.reply_text("❗ `/removeapi [id]`\n\nUse /listapis to see IDs.", parse_mode="Markdown")
        return
    api_id = context.args[0].strip()
    data = load_data()
    api = next((a for a in data.get("api_codes", []) if a["id"] == api_id), None)
    if not api:
        await update.message.reply_text(f"❌ API `{api_id}` not found.", parse_mode="Markdown")
        return
    data["api_codes"] = [a for a in data["api_codes"] if a["id"] != api_id]
    save_data(data)
    await update.message.reply_text(f"✅ *{api['name']}* removed.", parse_mode="Markdown")

# ─── ADD SOURCE/API WIZARD ───────────────────────
async def start_add_source_wizard(update, context):
    context.user_data["wizard"] = "add_source"
    context.user_data["wizard_step"] = "name"
    context.user_data["wizard_data"] = {}
    kb = [[InlineKeyboardButton("❌ Cancel", callback_data="wizard_cancel")]]
    await update.message.reply_text(
        "➕ *Add New Source Code*\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        "*Step 1/4* — Send the *Name* of the source:\n\n"
        "Example: `🎬 YT Downloader Pro`",
        reply_markup=InlineKeyboardMarkup(kb),
        parse_mode="Markdown"
    )

async def start_add_api_wizard(update, context):
    context.user_data["wizard"] = "add_api"
    context.user_data["wizard_step"] = "name"
    context.user_data["wizard_data"] = {}
    kb = [[InlineKeyboardButton("❌ Cancel", callback_data="wizard_cancel")]]
    await update.message.reply_text(
        "➕ *Add New API*\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        "*Step 1/4* — Send the *Name* of the API:\n\n"
        "Example: `🤖 GPT-4 API`",
        reply_markup=InlineKeyboardMarkup(kb),
        parse_mode="Markdown"
    )

async def handle_wizard(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Returns True if wizard consumed the message"""
    wizard = context.user_data.get("wizard")
    if not wizard:
        return False

    # Get text — also handle when Telegram auto-converts URL to a file preview
    raw = update.message.text or update.message.caption or ""
    text = raw.strip()
    if not text:
        return False
    step = context.user_data.get("wizard_step")
    wdata = context.user_data.get("wizard_data", {})
    is_source = wizard == "add_source"
    kb = [[InlineKeyboardButton("❌ Cancel", callback_data="wizard_cancel")]]

    if step == "name":
        wdata["name"] = text
        context.user_data["wizard_data"] = wdata
        context.user_data["wizard_step"] = "desc"
        await update.message.reply_text(
            f"✅ Name: *{text}*\n\n"
            f"*Step 2/4* — Send the *Description*:\n\n"
            f"Example: `Download any YouTube video in HD`",
            reply_markup=InlineKeyboardMarkup(kb),
            parse_mode="Markdown"
        )
        return True

    elif step == "desc":
        wdata["desc"] = text
        context.user_data["wizard_data"] = wdata
        context.user_data["wizard_step"] = "link"
        label = "API Key or URL" if not is_source else "Link / URL"
        example = "`sk-xxxxxxxxxxxxxxxx`" if not is_source else "`https://yourlink.com`"
        await update.message.reply_text(
            f"✅ Description saved!\n\n"
            f"*Step 3/4* — Send the *{label}*:\n\n"
            f"Example: {example}",
            reply_markup=InlineKeyboardMarkup(kb),
            parse_mode="Markdown"
        )
        return True

    elif step == "link":
        wdata["link"] = text
        context.user_data["wizard_data"] = wdata
        context.user_data["wizard_step"] = "type"
        kb2 = [
            [InlineKeyboardButton("🆓 Free", callback_data="wizard_type_free"),
             InlineKeyboardButton("💎 Paid", callback_data="wizard_type_paid")],
            [InlineKeyboardButton("❌ Cancel", callback_data="wizard_cancel")]
        ]
        await update.message.reply_text(
            f"✅ Saved: `{text}`\n\n"
            f"*Step 4/4* — Choose the *Type*:",
            reply_markup=InlineKeyboardMarkup(kb2),
            parse_mode="Markdown",
            disable_web_page_preview=True
        )
        return True

    return False

async def finish_wizard(context, message, is_free, wdata, wizard_type):
    import random, string as _string
    data = load_data()
    name = wdata.get("name", "Untitled")
    desc = wdata.get("desc", "")
    link = wdata.get("link", "")
    tag = "🆓 Free" if is_free else "💎 Paid"

    if wizard_type == "add_source":
        sc_id = "sc_" + "".join(random.choices(_string.ascii_lowercase + _string.digits, k=6))
        data["source_codes"].append({"id": sc_id, "name": name, "desc": desc, "link": link, "free": is_free})
        save_data(data)
        await message.reply_text(
            f"✅ *Source Code Added!*\n"
            f"━━━━━━━━━━━━━━━━━━\n\n"
            f"📦 *{name}* [{tag}]\n"
            f"📝 {desc}\n"
            f"🔗 {link}\n"
            f"🆔 `{sc_id}`\n\n"
            f"_Remove: /removesource {sc_id}_",
            parse_mode="Markdown"
        )
        # Auto announce
        await announce_new_source(context, name, "free" if is_free else "paid")
    else:
        api_id = "api_" + "".join(random.choices(_string.ascii_lowercase + _string.digits, k=6))
        data["api_codes"].append({"id": api_id, "name": name, "desc": desc, "value": link, "free": is_free})
        save_data(data)
        await message.reply_text(
            f"✅ *API Added!*\n"
            f"━━━━━━━━━━━━━━━━━━\n\n"
            f"🌐 *{name}* [{tag}]\n"
            f"📝 {desc}\n"
            f"🔑 `{link}`\n"
            f"🆔 `{api_id}`\n\n"
            f"_Remove: /removeapi {api_id}_",
            parse_mode="Markdown"
        )

# ─── ADMIN: /restart ─────────────────────────────
async def restart_bot(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return

    # Show loading animation
    loading_msg = await update.message.reply_text("🔄 Restarting Bot...\n\n▱▱▱▱▱▱▱▱ 0%")
    bars = ["▱▱▱▱▱▱▱▱","█▱▱▱▱▱▱▱","██▱▱▱▱▱▱","███▱▱▱▱▱",
            "████▱▱▱▱","█████▱▱▱","██████▱▱","███████▱","████████"]
    percents = [0,13,25,38,50,63,75,88,100]
    for i in range(9):
        try:
            await loading_msg.edit_text(f"🔄 Restarting Bot...\n\n{bars[i]} {percents[i]}%")
            await asyncio.sleep(0.4)
        except:
            break

    await loading_msg.edit_text(
        "✅ *Bot Restarted Successfully!*\n\n"
        "💾 All data is safe — nothing was reset.\n"
        "🟢 Bot is running normally!",
        parse_mode="Markdown"
    )

    import os, sys
    os.execv(sys.executable, [sys.executable] + sys.argv)

# ─── Main ─────────────────────────────────────────
def main():
    import httpx
    # PythonAnywhere proxy fix
    proxy_url = "http://proxy.server:3128"
    try:
        request = HTTPXRequest(proxy=proxy_url)
        app = ApplicationBuilder().token(BOT_TOKEN).request(request).build()
    except Exception:
        app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("activate", activate))
    app.add_handler(CommandHandler("redeem", redeem))
    app.add_handler(CommandHandler("sources", sources_command))
    app.add_handler(CommandHandler("freetools", freetools))
    app.add_handler(CommandHandler("mystatus", mystatus))
    app.add_handler(CommandHandler("genkey", genkey))
    app.add_handler(CommandHandler("editkey", editkey))
    app.add_handler(CommandHandler("listkeys", listkeys))
    app.add_handler(CommandHandler("listusers", listusers))
    app.add_handler(CommandHandler("removeuser", removeuser))
    app.add_handler(CommandHandler("extenduser", extenduser))
    app.add_handler(CommandHandler("genpromo", genpromo))
    app.add_handler(CommandHandler("listpromos", listpromos))
    app.add_handler(CommandHandler("deletepromo", deletepromo))
    app.add_handler(CommandHandler("addsource", addsource))
    app.add_handler(CommandHandler("editsource", editsource))
    app.add_handler(CommandHandler("removesource", removesource))
    app.add_handler(CommandHandler("togglesource", togglesource))
    app.add_handler(CommandHandler("listsources", listsources))
    app.add_handler(CommandHandler("broadcast", broadcast))
    app.add_handler(CommandHandler("lockbot", lockbot))
    app.add_handler(CommandHandler("unlockbot", unlockbot))
    app.add_handler(CommandHandler("setchannel", setchannel))
    app.add_handler(CommandHandler("setwacode", setwacode))
    app.add_handler(CommandHandler("getwacde", getwacde))
    app.add_handler(CommandHandler("contactadmin", contactadmin))
    app.add_handler(CommandHandler("replyuser", replyuser))
    app.add_handler(CommandHandler("blockuser", blockuser))
    app.add_handler(CommandHandler("unblockuser", unblockuser))
    app.add_handler(CommandHandler("listblocked", listblocked))
    app.add_handler(CommandHandler("blockconfirm", blockconfirm))
    app.add_handler(CommandHandler("checkin", checkin))
    app.add_handler(CommandHandler("schedulebc", schedulebroadcast))
    app.add_handler(CommandHandler("listscheduled", listscheduled))
    app.add_handler(CommandHandler("cancelscheduled", cancelscheduled))
    app.add_handler(CommandHandler("restart", restart_bot))
    app.add_handler(CommandHandler("apis", apis_command))
    app.add_handler(CommandHandler("listapis", listapis))
    app.add_handler(CommandHandler("addapi", addapi))
    app.add_handler(CommandHandler("editapi", editapi))
    app.add_handler(CommandHandler("toggleapi", toggleapi))
    app.add_handler(CommandHandler("removeapi", removeapi))
    app.add_handler(CommandHandler("referral", referral))
    app.add_handler(CommandHandler("apis", apis_command))
    app.add_handler(CommandHandler("freeapis", freeapis))
    app.add_handler(CommandHandler("addapi", addapi))
    app.add_handler(CommandHandler("removeapi", removeapi))
    app.add_handler(CommandHandler("listapis", listapis))
    app.add_handler(CommandHandler("toggleapi", toggleapi))
    app.add_handler(CommandHandler("referralstats", referralstats))
    app.add_handler(CommandHandler("setreferralreward", setreferralreward))
    app.add_handler(CallbackQueryHandler(source_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, button_handler))
    app.add_handler(MessageHandler(filters.Document.ALL & ~filters.COMMAND, button_handler))
    # Job queue for scheduled broadcasts
    job_queue = app.job_queue
    if job_queue:
        job_queue.run_repeating(check_scheduled_broadcasts, interval=60, first=10)
    print("✅ Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()