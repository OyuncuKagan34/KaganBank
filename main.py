import flet as ft
import math
import os
import re
import random
import string
import sys
import json
import urllib.request
import urllib.parse
from pathlib import Path
import httpx
from datetime import datetime

# BURAYA SUPABASE PROJECT URL VE PUBLISHABLE KEY BİLGİLERİNİ YAPIŞTIR
SUPABASE_URL = "https://uulfqjsuucsmpdylvtsx.supabase.co"
SUPABASE_KEY = "sb_publishable_d83o5vo8dApvtodj7FVD9Q_9ZLkdLZf"
APP_VERSION = "0.3.4"
CATBOX_API_URL = "https://catbox.moe/user/api.php"
CHAT_EMOJIS = [
    "😀", "😂", "😍", "🥳", "😎", "🤔", "😢", "😡",
    "👍", "👎", "👏", "🙏", "❤️", "🔥", "🎉", "💯",
    "🪙", "💎", "🏆", "🎮", "🚀", "✨", "🎵", "📎",
]
CARD_LINK_FILE = Path.home() / ".kaganbank_cards.json"
CARD_APP_MARKER = "__CARD_APP__"
CARD_TX_MARKER = "__CARD_TX__"
CHAT_GLOBAL_MARKER = "__CHAT_GLOBAL__"
CHAT_DM_MARKER = "__CHAT_DM__"
CHAT_META_MARKER = "__CHAT_META__"
MARKET_PRODUCT_MARKER = "__MARKET_PRODUCT__"
MARKET_ORDER_MARKER = "__MARKET_ORDER__"
USER_GAME_MARKER = "__USER_GAME__"
GAMEPASS_OWNED_MARKER = "__GAMEPASS_OWNED__"
GAME_SCORE_MARKER = "__GAME_SCORE__"
SYSTEM_LOG_MARKERS = {
    CARD_APP_MARKER,
    CARD_TX_MARKER,
    CHAT_GLOBAL_MARKER,
    CHAT_DM_MARKER,
    CHAT_META_MARKER,
    MARKET_PRODUCT_MARKER,
    MARKET_ORDER_MARKER,
    USER_GAME_MARKER,
    GAMEPASS_OWNED_MARKER,
    GAME_SCORE_MARKER,
    "__IHUB_TX__",
}
GAME_BG_THEMES = {
    "space": ("Uzay Siyahı", "#0F172A"),
    "forest": ("Orman Yeşili", "#064E3B"),
    "ocean": ("Okyanus Mavisi", "#0C4A6E"),
    "desert": ("Çöl Kumlu", "#78350F"),
    "neon": ("Mor Neon", "#3B0764"),
}
GAME_HERO_ICONS = {
    "knight": ("Şövalye 🛡️", "🛡️"),
    "ninja": ("Ninja 🥷", "🥷"),
    "robot": ("Robot 🤖", "🤖"),
    "alien": ("Uzaylı 👽", "👽"),
    "cat": ("Kedi 🐱", "🐱"),
}
GAMEPASS_EFFECTS = {
    "shield": "Kalkan (+1 Can Koruması)",
    "double_score": "2x Skor (Altınlar 2 Kat Puan)",
    "vip_door": "VIP Kapı Açma (+50 Puan)",
    "extra_time": "Ekstra Enerji (+20 Puan Başlangıç)",
}
CARD_OPTIONS = [
    {"option": "Sanal Kart(mCD)", "kind": "Sanal Kart", "company": "mCD"},
    {"option": "Sanal Kart(İletişimHUB)", "kind": "Sanal Kart", "company": "İletişimHUB"},
    {"option": "Kredi Kartı(mCD)", "kind": "Kredi Kartı", "company": "mCD"},
    {"option": "Kredi Kartı(İletişimHUB)", "kind": "Kredi Kartı", "company": "İletişimHUB"},
]

RANKS = [
    {"name": "Yeni Kullanıcı", "price": 0},
    {"name": "Çaylak (LT1)", "price": 150},
    {"name": "Pro (LT2)", "price": 300},
    {"name": "Pro+ (LT3)", "price": 500},
    {"name": "UltraPro (LT4)", "price": 1000},
    {"name": "UltraPro+ (LT5)", "price": 1500},
    {"name": "UltraMega (LT6)", "price": 2500},
    {"name": "Premium (HT5)", "price": 3000},
    {"name": "UltraPremium (HT4)", "price": 5000},
    {"name": "Şampiyon (HT3)", "price": 10000},
    {"name": "Zengin (HT2)", "price": 15000},
    {"name": "HT1", "price": 20000},
]

EXCHANGE_RATES = {"TL": 0.20, "Dolar": 10.0, "Euro": 11.0}

def sb_request(endpoint, method="GET", data=None):
    url = f"{SUPABASE_URL}/rest/v1/{endpoint}"
    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "return=representation"
    }
    try:
        with httpx.Client(timeout=10.0) as client:
            if method == "GET":
                resp = client.get(url, headers=headers)
            elif method == "POST":
                resp = client.post(url, headers=headers, json=data)
            elif method == "PATCH":
                resp = client.patch(url, headers=headers, json=data)
            elif method == "DELETE":
                resp = client.delete(url, headers=headers)
            return resp.json() if resp.text else []
    except Exception as e:
        return {"error": str(e)}


def normalize_tr(text: str) -> str:
    """Normalize Turkish text to lowercase ASCII for case-insensitive matching."""
    if not text:
        return ""
    tr_map = str.maketrans("çğıöşüÇĞİÖŞÜİI", "cgiosucgiosuii")
    return text.translate(tr_map).lower().strip()


def load_card_links() -> dict:
    try:
        if CARD_LINK_FILE.exists():
            data = json.loads(CARD_LINK_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}


def save_card_link(username: str, card_no: str):
    try:
        links = load_card_links()
        links[username] = card_no
        CARD_LINK_FILE.write_text(json.dumps(links, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def resolve_user_card(user: dict):
    """Resolve the user's real card record directly from Supabase."""
    if not user:
        return None

    # 1. Direct card_no column if present on user record
    if user.get("card_no"):
        cards = sb_request(f"approved_cards?card_no=eq.{urllib.parse.quote(str(user['card_no']))}")
        if isinstance(cards, list) and len(cards) > 0:
            return cards[0]

    # 2. Local username -> card_no mapping, always refreshed from server
    cached_no = load_card_links().get(user["username"])
    if cached_no:
        cards = sb_request(f"approved_cards?card_no=eq.{urllib.parse.quote(str(cached_no))}")
        if isinstance(cards, list) and len(cards) > 0:
            return cards[0]

    # 3. Match against used approved_cards on server by cardholder full_name
    used_cards = sb_request("approved_cards?is_used=eq.true")
    if not isinstance(used_cards, list) or len(used_cards) == 0:
        return None

    u_norm = normalize_tr(user["username"])
    exact = [c for c in used_cards if normalize_tr(c.get("full_name", "")) == u_norm]
    if len(exact) == 1:
        save_card_link(user["username"], exact[0]["card_no"])
        return exact[0]

    scored = []
    for c in used_cards:
        c_norm = normalize_tr(c.get("full_name", ""))
        tokens = [t for t in c_norm.split() if len(t) >= 3]
        score = sum(1 for t in tokens if t in u_norm)
        if score == 0 and len(u_norm) >= 3 and u_norm in c_norm:
            score = 1
        if score > 0:
            scored.append((score, c))

    if scored:
        max_score = max(s for s, _ in scored)
        top = [c for s, c in scored if s == max_score]
        if len(top) == 1:
            save_card_link(user["username"], top[0]["card_no"])
            return top[0]

    return None


def fetch_user_card_apps(username: str) -> list:
    """Fetch user's card applications and approved extra cards from Supabase."""
    q_u = urllib.parse.quote(username)
    rows = sb_request(f"duty_logs?username=eq.{q_u}&date_str=eq.{CARD_APP_MARKER}&order=id.asc")
    if not isinstance(rows, list):
        return []
    items = []
    for row in rows:
        try:
            payload = json.loads(row.get("description") or "{}")
            if not isinstance(payload, dict):
                continue
        except Exception:
            continue
        payload["id"] = row["id"]
        payload["username"] = row["username"]
        payload["balance"] = float(payload.get("balance", 0.0) or 0.0)
        items.append(payload)
    return items


def update_card_app_payload(app_item: dict):
    """Persist updated extra card / application JSON back to Supabase."""
    payload = {k: v for k, v in app_item.items() if k not in ("id", "username", "is_primary")}
    sb_request(f"duty_logs?id=eq.{app_item['id']}", "PATCH", {
        "description": json.dumps(payload, ensure_ascii=False)
    })


def get_total_balance(user: dict, extra_cards: list) -> float:
    base = float(user.get("balance", 0.0) or 0.0)
    extra = sum(float(c.get("balance", 0.0) or 0.0) for c in extra_cards)
    return base + extra


def get_card_key(card_obj: dict) -> str:
    if not isinstance(card_obj, dict) or card_obj.get("is_primary") or "id" not in card_obj:
        return "primary"
    return f"extra:{card_obj['id']}"


def log_card_tx(username: str, card_key: str, tx_type: str, amount: float, title: str, detail: str = ""):
    """Record a card-scoped transaction in Supabase duty_logs."""
    sb_request("duty_logs", "POST", {
        "username": username,
        "date_str": CARD_TX_MARKER,
        "description": json.dumps({
            "card_key": card_key,
            "type": tx_type,
            "amount": round(float(amount), 4),
            "title": title,
            "detail": detail,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }, ensure_ascii=False),
    })


def fetch_card_tx(username: str, card_key: str) -> list:
    """Fetch recent transactions for a specific card from Supabase."""
    q_u = urllib.parse.quote(username)
    rows = sb_request(f"duty_logs?username=eq.{q_u}&date_str=eq.{CARD_TX_MARKER}&order=id.desc")
    if not isinstance(rows, list):
        return []
    result = []
    for r in rows:
        try:
            payload = json.loads(r.get("description") or "{}")
            if isinstance(payload, dict) and payload.get("card_key") == card_key:
                result.append(payload)
        except Exception:
            continue
    return result


def make_dm_room_id(u1: str, u2: str) -> str:
    a, b = sorted([u1, u2])
    return f"dm:{a}|{b}"


def get_chat_meta(username: str) -> tuple:
    q_u = urllib.parse.quote(username)
    rows = sb_request(f"duty_logs?username=eq.{q_u}&date_str=eq.{CHAT_META_MARKER}&order=id.desc&limit=1")
    if isinstance(rows, list) and len(rows) > 0:
        try:
            meta = json.loads(rows[0].get("description") or "{}")
            if isinstance(meta, dict):
                meta.setdefault("cleared", {})
                meta.setdefault("recent_dms", [])
                return rows[0]["id"], meta
        except Exception:
            pass
    return None, {"cleared": {}, "recent_dms": []}


def save_chat_meta(username: str, row_id, meta: dict):
    desc = json.dumps(meta, ensure_ascii=False)
    if row_id is not None:
        sb_request(f"duty_logs?id=eq.{row_id}", "PATCH", {"description": desc})
    else:
        sb_request("duty_logs", "POST", {
            "username": username,
            "date_str": CHAT_META_MARKER,
            "description": desc,
        })


def record_opened_dm(username: str, partner_user: dict):
    row_id, meta = get_chat_meta(username)
    recent = [
        item for item in meta.get("recent_dms", [])
        if item.get("username") != partner_user["username"]
    ]
    recent.insert(0, {
        "username": partner_user["username"],
        "customer_id": partner_user.get("customer_id", ""),
    })
    meta["recent_dms"] = recent[:30]
    save_chat_meta(username, row_id, meta)


def fetch_chat_messages(room_type: str, username: str, partner_username: str = None) -> tuple:
    room_id = "global" if room_type == "global" else make_dm_room_id(username, partner_username)
    _, meta = get_chat_meta(username)
    cleared_after = int(meta.get("cleared", {}).get(room_id, 0) or 0)

    marker = CHAT_GLOBAL_MARKER if room_type == "global" else CHAT_DM_MARKER
    rows = sb_request(f"duty_logs?date_str=eq.{marker}&order=id.asc")
    if not isinstance(rows, list):
        return [], cleared_after

    msgs = []
    max_id = cleared_after
    for r in rows:
        try:
            p = json.loads(r.get("description") or "{}")
            if not isinstance(p, dict):
                continue
        except Exception:
            continue
        if room_type == "dm" and p.get("room_id") != room_id:
            continue
        rid = int(r.get("id", 0) or 0)
        if rid > max_id:
            max_id = rid
        if rid > cleared_after:
            p["id"] = rid
            msgs.append(p)
    return msgs, max_id


def upload_to_catbox(file_name: str, file_bytes: bytes, mime_type: str = "application/octet-stream") -> tuple:
    """Upload binary content to catbox.moe and return (url, error_msg)."""
    if not file_bytes:
        return None, "Boş dosya yüklenemez!"
    if len(file_bytes) > 50 * 1024 * 1024:
        return None, "Dosya boyutu 50 MB sınırını aşıyor!"
    try:
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(
                CATBOX_API_URL,
                data={"reqtype": "fileupload"},
                files={"fileToUpload": (file_name, file_bytes, mime_type)},
            )
        txt = resp.text.strip()
        if resp.status_code == 200 and txt.startswith("http"):
            return txt, ""
        return None, f"Catbox yükleme hatası (HTTP {resp.status_code}): {txt[:120]}"
    except Exception as exc:
        return None, f"Catbox bağlantı hatası: {exc}"


def format_file_size(num_bytes: int) -> str:
    n = max(0, int(num_bytes or 0))
    if n < 1024:
        return f"{n} B"
    if n < 1024 * 1024:
        return f"{n / 1024:.1f} KB"
    return f"{n / (1024 * 1024):.2f} MB"


class WindowsVoiceRecorder:
    """Lightweight Windows MCI microphone recorder using built-in winmm.dll."""
    def __init__(self):
        self.alias = "kagan_voice_rec"
        self.recording = False
        self.tmp_path = None

    def is_supported(self) -> bool:
        return sys.platform.startswith("win") or os.name == "nt"

    def _mci(self, cmd: str) -> tuple:
        import ctypes
        buf = ctypes.create_unicode_buffer(256)
        rc = ctypes.windll.winmm.mciSendStringW(cmd, buf, 255, 0)
        return rc, buf.value

    def start(self) -> tuple:
        if not self.is_supported():
            return False, "Dahili mikrofon kaydı yalnızca Windows'ta desteklenir; mobilde ses dosyası seçebilirsiniz."
        if self.recording:
            self.cancel()
        import tempfile
        fd, p = tempfile.mkstemp(prefix="kb_voice_", suffix=".wav")
        os.close(fd)
        self.tmp_path = p
        rc1, _ = self._mci(f"open new type waveaudio alias {self.alias}")
        if rc1 != 0:
            self.cancel()
            return False, "Mikrofon açılamadı! Ses giriş cihazınızı kontrol edin."
        self._mci(f"set {self.alias} time format ms bitspersample 16 channels 1 samplespersec 16000")
        rc2, _ = self._mci(f"record {self.alias}")
        if rc2 != 0:
            self.cancel()
            return False, "Ses kaydı başlatılamadı!"
        self.recording = True
        return True, ""

    def stop_bytes(self) -> tuple:
        if not self.recording or not self.tmp_path:
            return None, "Aktif kayıt bulunamadı!"
        try:
            self._mci(f"stop {self.alias}")
            rc_save, _ = self._mci(f'save {self.alias} "{self.tmp_path}"')
            self._mci(f"close {self.alias}")
            self.recording = False
            if rc_save != 0 or not Path(self.tmp_path).exists():
                return None, "Ses kaydı dosyaya yazılamadı!"
            raw = Path(self.tmp_path).read_bytes()
            return raw, Path(self.tmp_path).name
        except Exception as exc:
            return None, f"Ses kaydı hatası: {exc}"
        finally:
            try:
                if self.tmp_path and Path(self.tmp_path).exists():
                    Path(self.tmp_path).unlink()
            except Exception:
                pass
            self.tmp_path = None

    def cancel(self):
        try:
            if self.is_supported():
                self._mci(f"close {self.alias}")
        except Exception:
            pass
        self.recording = False
        if self.tmp_path:
            try:
                Path(self.tmp_path).unlink(missing_ok=True)
            except Exception:
                pass
            self.tmp_path = None


def send_chat_message(
    room_type: str,
    sender: dict,
    text: str = "",
    partner_user: dict = None,
    msg_type: str = "text",
    file_url: str = "",
    file_name: str = "",
    file_size: int = 0,
):
    room_id = "global" if room_type == "global" else make_dm_room_id(sender["username"], partner_user["username"])
    marker = CHAT_GLOBAL_MARKER if room_type == "global" else CHAT_DM_MARKER
    payload = {
        "room_id": room_id,
        "sender": sender["username"],
        "sender_cid": sender.get("customer_id", ""),
        "receiver": partner_user["username"] if partner_user else "",
        "msg_type": msg_type or "text",
        "text": text or "",
        "file_url": file_url or "",
        "file_name": file_name or "",
        "file_size": int(file_size or 0),
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    return sb_request("duty_logs", "POST", {
        "username": sender["username"],
        "date_str": marker,
        "description": json.dumps(payload, ensure_ascii=False),
    })


def fetch_past_dm_partners(username: str) -> list:
    _, meta = get_chat_meta(username)
    seen = {}
    ordered = []
    for item in meta.get("recent_dms", []):
        uname = item.get("username")
        if uname and uname != username and uname not in seen:
            seen[uname] = True
            ordered.append({"username": uname, "customer_id": item.get("customer_id", "")})

    rows = sb_request(f"duty_logs?date_str=eq.{CHAT_DM_MARKER}&order=id.desc")
    if isinstance(rows, list):
        for r in rows:
            try:
                p = json.loads(r.get("description") or "{}")
            except Exception:
                continue
            s = p.get("sender")
            rec = p.get("receiver")
            other = rec if s == username else (s if rec == username else None)
            if other and other != username and other not in seen:
                seen[other] = True
                ordered.append({"username": other, "customer_id": ""})

    # Enrich missing customer_id from users table
    for item in ordered:
        if not item.get("customer_id"):
            u_res = sb_request(f"users?username=eq.{urllib.parse.quote(item['username'])}&select=customer_id")
            if isinstance(u_res, list) and len(u_res) > 0:
                item["customer_id"] = u_res[0].get("customer_id", "")
    return ordered


# ---------------------------------------------------------------------
# 0.3.0 YARDIMCILARI: ÖZEL MARKET ÜRÜNLERİ, .KBG OYUNLAR & GAMEPASS
# ---------------------------------------------------------------------
def parse_semver(ver_str: str) -> tuple:
    nums = [int(x) for x in re.findall(r"\d+", str(ver_str or "0"))]
    while len(nums) < 3:
        nums.append(0)
    return tuple(nums[:3])


def is_kb_version_compatible(required_ver: str, current_ver: str = APP_VERSION) -> bool:
    req = str(required_ver or "0.3.0").strip()
    if not req or "tüm" in req.lower() or "all" in req.lower():
        return True
    return parse_semver(current_ver) >= parse_semver(req)


def get_primary_games_dir() -> Path:
    """Return requested installed games folder: Program Files on Windows, app storage on Mobile."""
    if sys.platform.startswith("win") or os.name == "nt":
        sys_drive = os.environ.get("SYSTEMDRIVE", "C:")
        if not sys_drive.endswith(("\\", "/")):
            sys_drive += "\\"
        return Path(sys_drive) / "Program Files" / "KaganBank" / "games"
    storage_data = os.environ.get("FLET_APP_STORAGE_DATA")
    if storage_data:
        return Path(storage_data) / "KaganBank" / "games"
    return Path.home() / "KaganBank" / "games"


def get_writable_games_dir() -> tuple:
    """Return writable (games_dir, used_fallback_bool) tuple."""
    primary = get_primary_games_dir()
    try:
        primary.mkdir(parents=True, exist_ok=True)
        probe = primary / ".kb_write_test"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return primary, False
    except Exception:
        if sys.platform.startswith("win") or os.name == "nt":
            fallback = Path.home() / "AppData" / "Local" / "KaganBank" / "games"
        else:
            fallback = Path.home() / ".kaganbank_games"
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback, True


def get_all_games_dirs() -> list:
    dirs = [get_primary_games_dir()]
    if sys.platform.startswith("win") or os.name == "nt":
        dirs.append(Path.home() / "AppData" / "Local" / "KaganBank" / "games")
    else:
        dirs.append(Path.home() / ".kaganbank_games")
    unique = []
    for d in dirs:
        if d not in unique:
            unique.append(d)
    return unique


def get_exports_dir() -> Path:
    """Return default local Downloads / exports folder."""
    dl = Path.home() / "Downloads"
    try:
        dl.mkdir(parents=True, exist_ok=True)
        return dl
    except Exception:
        storage_data = os.environ.get("FLET_APP_STORAGE_DATA")
        fallback = Path(storage_data) / "exports" if storage_data else (Path.home() / "KaganBank" / "exports")
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback


def default_game_grid(size: int = 8) -> list:
    grid = [["." for _ in range(size)] for _ in range(size)]
    grid[1][1] = "P"
    grid[1][5] = "C"
    grid[3][3] = "#"
    grid[3][4] = "#"
    grid[4][2] = "C"
    grid[5][5] = "E"
    grid[2][6] = "C"
    grid[size - 2][size - 2] = "G"
    return ["".join(r) for r in grid]


def normalize_game_payload(raw: dict) -> dict:
    grid = raw.get("grid") or default_game_grid(8)
    if not isinstance(grid, list) or len(grid) != 8 or any(not isinstance(r, str) or len(r) != 8 for r in grid):
        grid = default_game_grid(8)
    gamepasses = raw.get("gamepasses") or []
    if not isinstance(gamepasses, list):
        gamepasses = []
    return {
        "format": "KaganBankGame",
        "format_version": 1,
        "game_id": str(raw.get("game_id") or "").strip(),
        "title": str(raw.get("title") or "İsimsiz Oyun").strip(),
        "version": str(raw.get("version") or "1.0.0").strip(),
        "author": str(raw.get("author") or "Bilinmeyen").strip(),
        "description": str(raw.get("description") or "").strip(),
        "min_kb_version": str(raw.get("min_kb_version") or APP_VERSION).strip(),
        "mode": str(raw.get("mode") or "collect").strip(),
        "bg_theme": str(raw.get("bg_theme") or "space").strip(),
        "hero_icon": str(raw.get("hero_icon") or "knight").strip(),
        "reward_kc": max(0.0, min(5.0, float(raw.get("reward_kc", 1.0) or 0.0))),
        "grid": grid,
        "gamepasses": gamepasses,
        "updated_at": str(raw.get("updated_at") or datetime.now().strftime("%Y-%m-%d %H:%M")),
    }


def serialize_kbg(game_data: dict) -> bytes:
    payload = normalize_game_payload(game_data)
    return json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")


def parse_kbg(raw_bytes_or_text) -> tuple:
    try:
        text = raw_bytes_or_text.decode("utf-8-sig") if isinstance(raw_bytes_or_text, (bytes, bytearray)) else str(raw_bytes_or_text)
        data = json.loads(text)
        if not isinstance(data, dict) or data.get("format") != "KaganBankGame":
            return None, "Geçersiz .kbg oyun dosyası biçimi!"
        return normalize_game_payload(data), ""
    except Exception as exc:
        return None, f".kbg dosyası okunamadı: {exc}"


def make_kbg_filename(game_data: dict) -> str:
    slug = re.sub(r"[^A-Za-z0-9_-]+", "_", str(game_data.get("title") or "oyun")).strip("_") or "oyun"
    gid = str(game_data.get("game_id") or "draft")
    return f"{slug}_{gid}.kbg"


def save_kbg_to_games_dir(game_data: dict) -> tuple:
    target_dir, used_fallback = get_writable_games_dir()
    fname = make_kbg_filename(game_data)
    out_path = target_dir / fname
    out_path.write_bytes(serialize_kbg(game_data))
    return out_path, used_fallback


def load_installed_kbg_games() -> list:
    games = []
    seen_files = set()
    for d in get_all_games_dirs():
        if not d.exists():
            continue
        for f in sorted(d.glob("*.kbg")):
            if f.name in seen_files:
                continue
            try:
                parsed, err = parse_kbg(f.read_bytes())
                if parsed:
                    parsed["_local_path"] = str(f)
                    games.append(parsed)
                    seen_files.add(f.name)
            except Exception:
                continue
    return games


def generate_9_digit_game_id() -> str:
    for _ in range(15):
        cand = str(random.randint(100000000, 999999999))
        existing = fetch_published_game_by_id(cand)
        if not existing:
            return cand
    return str(random.randint(100000000, 999999999))


def fetch_published_games() -> list:
    rows = sb_request(f"duty_logs?date_str=eq.{USER_GAME_MARKER}&order=id.desc")
    if not isinstance(rows, list):
        return []
    out = []
    for r in rows:
        try:
            payload = json.loads(r.get("description") or "{}")
            if isinstance(payload, dict):
                g = normalize_game_payload(payload)
                g["row_id"] = r["id"]
                g["owner_username"] = r.get("username", g.get("author", ""))
                out.append(g)
        except Exception:
            continue
    return out


def fetch_published_game_by_id(game_id: str) -> dict | None:
    gid = str(game_id or "").strip()
    if not gid:
        return None
    for g in fetch_published_games():
        if g.get("game_id") == gid:
            return g
    return None


def fetch_my_published_games(username: str) -> list:
    q_u = urllib.parse.quote(username)
    rows = sb_request(f"duty_logs?username=eq.{q_u}&date_str=eq.{USER_GAME_MARKER}&order=id.desc")
    if not isinstance(rows, list):
        return []
    out = []
    for r in rows:
        try:
            payload = json.loads(r.get("description") or "{}")
            if isinstance(payload, dict):
                g = normalize_game_payload(payload)
                g["row_id"] = r["id"]
                g["owner_username"] = r.get("username", username)
                out.append(g)
        except Exception:
            continue
    return out


def save_or_update_published_game(owner_username: str, game_data: dict, row_id=None) -> tuple:
    norm = normalize_game_payload(game_data)
    if not norm["game_id"] or len(norm["game_id"]) != 9 or not norm["game_id"].isdigit():
        norm["game_id"] = generate_9_digit_game_id()
    norm["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")

    if row_id is None:
        existing = fetch_published_game_by_id(norm["game_id"])
        if existing and existing.get("owner_username") == owner_username:
            row_id = existing.get("row_id")

    desc = json.dumps(norm, ensure_ascii=False)
    if row_id is not None:
        sb_request(f"duty_logs?id=eq.{row_id}", "PATCH", {"description": desc})
        norm["row_id"] = row_id
    else:
        res = sb_request("duty_logs", "POST", {
            "username": owner_username,
            "date_str": USER_GAME_MARKER,
            "description": desc,
        })
        if isinstance(res, list) and res:
            norm["row_id"] = res[0].get("id")
    norm["owner_username"] = owner_username
    return norm


def fetch_owned_gamepasses(username: str, game_id: str) -> set:
    if not game_id:
        return set()
    q_u = urllib.parse.quote(username)
    rows = sb_request(f"duty_logs?username=eq.{q_u}&date_str=eq.{GAMEPASS_OWNED_MARKER}")
    if not isinstance(rows, list):
        return set()
    owned = set()
    for r in rows:
        try:
            p = json.loads(r.get("description") or "{}")
            if isinstance(p, dict) and str(p.get("game_id")) == str(game_id):
                owned.add(str(p.get("pass_id")))
        except Exception:
            continue
    return owned


def grant_gamepass_ownership(username: str, game_id: str, pass_item: dict):
    sb_request("duty_logs", "POST", {
        "username": username,
        "date_str": GAMEPASS_OWNED_MARKER,
        "description": json.dumps({
            "game_id": str(game_id),
            "pass_id": str(pass_item.get("pass_id")),
            "pass_name": pass_item.get("name", ""),
            "effect": pass_item.get("effect", ""),
            "bought_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }, ensure_ascii=False),
    })


def fetch_market_products() -> list:
    rows = sb_request(f"duty_logs?date_str=eq.{MARKET_PRODUCT_MARKER}&order=id.desc")
    if not isinstance(rows, list):
        return []
    items = []
    for r in rows:
        try:
            p = json.loads(r.get("description") or "{}")
            if isinstance(p, dict):
                p["row_id"] = r["id"]
                p["seller"] = r.get("username", p.get("seller", ""))
                items.append(p)
        except Exception:
            continue
    return items


def create_market_product(seller_user: dict, name: str, desc: str, price: float, category: str, stock: int):
    payload = {
        "name": name.strip(),
        "description": desc.strip(),
        "price": round(float(price), 2),
        "category": category.strip() or "Diğer",
        "stock": int(stock),
        "sold_count": 0,
        "seller": seller_user["username"],
        "seller_cid": seller_user.get("customer_id", ""),
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    return sb_request("duty_logs", "POST", {
        "username": seller_user["username"],
        "date_str": MARKET_PRODUCT_MARKER,
        "description": json.dumps(payload, ensure_ascii=False),
    })


def update_market_product(product: dict):
    payload = {k: v for k, v in product.items() if k != "row_id"}
    sb_request(f"duty_logs?id=eq.{product['row_id']}", "PATCH", {
        "description": json.dumps(payload, ensure_ascii=False)
    })


def fetch_my_market_orders(username: str) -> list:
    q_u = urllib.parse.quote(username)
    rows = sb_request(f"duty_logs?username=eq.{q_u}&date_str=eq.{MARKET_ORDER_MARKER}&order=id.desc")
    if not isinstance(rows, list):
        return []
    out = []
    for r in rows:
        try:
            p = json.loads(r.get("description") or "{}")
            if isinstance(p, dict):
                out.append(p)
        except Exception:
            continue
    return out


def record_game_score(username: str, game_id: str, game_title: str, score: int, cumulative: bool = False):
    """Persist player's best or cumulative score for a game in Supabase duty_logs."""
    try:
        sc = int(score)
    except (ValueError, TypeError):
        return
    if sc <= 0 or not username:
        return
    gid = str(game_id or game_title or "unknown")
    q_u = urllib.parse.quote(username)
    rows = sb_request(f"duty_logs?username=eq.{q_u}&date_str=eq.{GAME_SCORE_MARKER}")
    existing_row = None
    existing_payload = None
    if isinstance(rows, list):
        for r in rows:
            try:
                p = json.loads(r.get("description") or "{}")
                if isinstance(p, dict) and str(p.get("game_id")) == gid:
                    existing_row = r
                    existing_payload = p
                    break
            except Exception:
                continue

    if existing_row and existing_payload:
        old_best = int(existing_payload.get("best_score", 0) or 0)
        new_best = (old_best + sc) if cumulative else max(old_best, sc)
        if not cumulative and new_best <= old_best and existing_payload.get("game_title") == game_title:
            return
        existing_payload["best_score"] = new_best
        existing_payload["game_title"] = game_title
        existing_payload["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
        sb_request(f"duty_logs?id=eq.{existing_row['id']}", "PATCH", {
            "description": json.dumps(existing_payload, ensure_ascii=False)
        })
    else:
        payload = {
            "game_id": gid,
            "game_title": game_title,
            "best_score": sc,
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
        sb_request("duty_logs", "POST", {
            "username": username,
            "date_str": GAME_SCORE_MARKER,
            "description": json.dumps(payload, ensure_ascii=False),
        })


def fetch_leaderboard_data() -> dict:
    """Fetch ranked leaderboards for money (KC), ranks, and game scores."""
    users = sb_request("users?select=username,balance,rank,total_duty_count,is_banned,customer_id")
    if not isinstance(users, list):
        users = []

    extra_rows = sb_request(f"duty_logs?date_str=eq.{CARD_APP_MARKER}")
    extra_bal_by_user = {}
    if isinstance(extra_rows, list):
        for r in extra_rows:
            try:
                p = json.loads(r.get("description") or "{}")
                if isinstance(p, dict) and p.get("state") == "approved":
                    u = r.get("username", "")
                    extra_bal_by_user[u] = extra_bal_by_user.get(u, 0.0) + float(p.get("balance", 0.0) or 0.0)
            except Exception:
                continue

    rank_order = {r["name"]: idx for idx, r in enumerate(RANKS)}
    active_users = []
    for u in users:
        if u.get("is_banned"):
            continue
        if str(u.get("customer_id", "")).upper().startswith("GUEST-") or u.get("rank") == "Misafir":
            continue
        uname = u.get("username", "")
        total_bal = round(float(u.get("balance", 0.0) or 0.0) + extra_bal_by_user.get(uname, 0.0), 2)
        r_name = u.get("rank") or "Yeni Kullanıcı"
        active_users.append({
            "username": uname,
            "customer_id": u.get("customer_id", ""),
            "total_balance": total_bal,
            "rank": r_name,
            "rank_index": rank_order.get(r_name, 0),
            "total_duty_count": int(u.get("total_duty_count", 0) or 0),
        })

    money_board = sorted(
        active_users,
        key=lambda x: (-x["total_balance"], -x["rank_index"], x["username"].lower()),
    )
    rank_board = sorted(
        active_users,
        key=lambda x: (-x["rank_index"], -x["total_duty_count"], -x["total_balance"], x["username"].lower()),
    )

    score_rows = sb_request(f"duty_logs?date_str=eq.{GAME_SCORE_MARKER}")
    raw_scores = []
    games_catalog = {}
    if isinstance(score_rows, list):
        for r in score_rows:
            try:
                p = json.loads(r.get("description") or "{}")
                if not isinstance(p, dict):
                    continue
                gid = str(p.get("game_id") or "")
                gtitle = str(p.get("game_title") or gid)
                sc = int(p.get("best_score", 0) or 0)
                if not gid or sc <= 0:
                    continue
                raw_scores.append({
                    "username": r.get("username", ""),
                    "game_id": gid,
                    "game_title": gtitle,
                    "score": sc,
                    "updated_at": p.get("updated_at", ""),
                })
                games_catalog[gid] = gtitle
            except Exception:
                continue

    return {
        "money": money_board,
        "ranks": rank_board,
        "raw_scores": raw_scores,
        "games_catalog": sorted(games_catalog.items(), key=lambda x: x[1].lower()),
    }


def main(page: ft.Page):
    page.title = "KağanBank - Okul Nöbet Simülasyonu"
    page.theme_mode = ft.ThemeMode.DARK
    page.window_width = 420
    page.window_height = 780
    page.padding = 20
    page.scroll = ft.ScrollMode.AUTO

    file_picker = ft.FilePicker()
    url_launcher = ft.UrlLauncher()
    if hasattr(page, "services") and isinstance(page.services, list):
        page.services.append(file_picker)
        page.services.append(url_launcher)

    state = {
        "user": None,
        "card": None,
        "selected_card": None,
        "card_apps": [],
        "extra_cards": [],
        "temp_card": None,
        "temp_reg": None,
    }

    def show_snack(msg, color=ft.Colors.RED_400):
        sb = ft.SnackBar(ft.Text(msg, color=ft.Colors.WHITE), bgcolor=color, open=True)
        page.overlay.append(sb)
        page.update()

    def clear_session():
        state["user"] = None
        state["card"] = None
        state["selected_card"] = None
        state["card_apps"] = []
        state["extra_cards"] = []

    def refresh_user():
        if not state["user"]:
            return None
        uname = urllib.parse.quote(state["user"]["username"])
        res = sb_request(f"users?username=eq.{uname}")
        if isinstance(res, list) and len(res) > 0:
            state["user"] = res[0]
            if state["card"] and state["card"].get("card_no"):
                cards = sb_request(f"approved_cards?card_no=eq.{urllib.parse.quote(state['card']['card_no'])}")
                if isinstance(cards, list) and len(cards) > 0:
                    state["card"] = cards[0]
            else:
                state["card"] = resolve_user_card(state["user"])

            apps = fetch_user_card_apps(state["user"]["username"])
            state["card_apps"] = apps
            state["extra_cards"] = [a for a in apps if a.get("state") == "approved"]

            sel = state.get("selected_card")
            if sel:
                if sel.get("is_primary") and state["card"]:
                    state["selected_card"] = {**state["card"], "is_primary": True, "option": "Ana Kart"}
                else:
                    match = next((ec for ec in state["extra_cards"] if ec["id"] == sel.get("id")), None)
                    state["selected_card"] = ({**match, "is_primary": False} if match else None)
        return state["user"]

    def update_user_db(fields: dict):
        uname = urllib.parse.quote(state["user"]["username"])
        sb_request(f"users?username=eq.{uname}", "PATCH", fields)
        state["user"].update(fields)

    def get_user_cards_list(user_obj: dict = None, extra_cards_list: list = None) -> list:
        """Return list of user's active cards starting with primary card then approved extra cards."""
        u = user_obj or state["user"]
        p = state["card"]
        ecs = extra_cards_list if extra_cards_list is not None else state["extra_cards"]
        cards = []
        if p:
            cards.append({**p, "is_primary": True, "option": "Ana Kart", "balance": float(u.get("balance", 0.0) or 0.0)})
        for ec in ecs:
            cards.append({**ec, "is_primary": False})
        return cards

    def deduct_across_cards(amount: float, extra_user_fields: dict = None, tx_title: str = "", tx_detail: str = "") -> bool:
        """Deduct amount across all active cards, draining smaller-balance cards first."""
        user = state["user"]
        extra_cards = state["extra_cards"]
        if get_total_balance(user, extra_cards) + 1e-9 < amount:
            return False

        accounts = [{"is_primary": True, "balance": float(user.get("balance", 0.0) or 0.0)}]
        for ec in extra_cards:
            accounts.append({"is_primary": False, "card": ec, "balance": float(ec.get("balance", 0.0) or 0.0)})

        active = [a for a in accounts if a["balance"] > 0]
        active.sort(key=lambda a: (a["balance"], 0 if a["is_primary"] else 1))

        remaining = float(amount)
        primary_new_bal = None
        tx_records = []
        for acc in active:
            if remaining <= 1e-9:
                break
            take = min(remaining, acc["balance"])
            new_bal = max(0.0, round(acc["balance"] - take, 6))
            remaining -= take
            if acc["is_primary"]:
                primary_new_bal = new_bal
                if tx_title and state.get("card"):
                    tx_records.append((get_card_key(state["card"]), round(take, 6)))
            else:
                acc["card"]["balance"] = new_bal
                update_card_app_payload(acc["card"])
                if tx_title:
                    tx_records.append((get_card_key(acc["card"]), round(take, 6)))

        user_patch = dict(extra_user_fields or {})
        if primary_new_bal is not None:
            user_patch["balance"] = primary_new_bal
        if user_patch:
            update_user_db(user_patch)
        for ck, took in tx_records:
            log_card_tx(user["username"], ck, "out", took, tx_title, tx_detail)
        return True

    def transfer_to_user(source_card: dict, target_customer_id: str, amount_raw) -> tuple:
        """Transfer KC from a selected user card to another user by customer_id. Returns (ok, msg)."""
        user = refresh_user()
        is_primary = bool(source_card.get("is_primary"))
        if not is_primary:
            source_card = next((ec for ec in state["extra_cards"] if ec["id"] == source_card.get("id")), source_card)
        card_bal = float(user["balance"]) if is_primary else float(source_card.get("balance", 0.0) or 0.0)

        try:
            amt = float(str(amount_raw).strip().replace(",", "."))
        except (ValueError, TypeError):
            return False, "Geçerli bir miktar girin!"

        if not math.isfinite(amt) or amt <= 0:
            return False, "Miktar 0'dan büyük olmalı!"
        if card_bal + 1e-9 < amt:
            return False, "Kartta yeterli KağanCoin yok!"

        cid_clean = str(target_customer_id or "").strip().upper()
        if not cid_clean:
            return False, "Müşteri numarası girin!"
        targets = sb_request(f"users?customer_id=eq.{urllib.parse.quote(cid_clean)}")
        if not isinstance(targets, list) or len(targets) == 0:
            return False, "Bu müşteri numarasına ait kullanıcı bulunamadı!"

        target_u = targets[0]
        if target_u["username"] == user["username"]:
            return False, "Kendinize para gönderemezsiniz!"
        if str(target_u.get("customer_id", "")).upper().startswith("GUEST-"):
            return False, "Misafir hesaplara (GUEST-) KağanCoin gönderilemez!"

        if is_primary:
            update_user_db({"balance": max(0.0, round(float(user["balance"]) - amt, 6))})
        else:
            source_card["balance"] = max(0.0, round(card_bal - amt, 6))
            update_card_app_payload(source_card)
        sb_request(f"users?username=eq.{urllib.parse.quote(target_u['username'])}", "PATCH", {
            "balance": round(float(target_u["balance"]) + amt, 6)
        })

        src_key = get_card_key({**state["card"], "is_primary": True} if is_primary else source_card)
        log_card_tx(user["username"], src_key, "out", amt, f"Transfer -> {target_u['username']}", f"Müşteri No: {target_u.get('customer_id', cid_clean)}")
        log_card_tx(target_u["username"], "primary", "in", amt, f"Transfer <- {user['username']}", f"Müşteri No: {user.get('customer_id', '')}")
        return True, f"{target_u['username']} kişisine {amt} KC gönderildi!"

    def transfer_between_cards(source_card: dict, dest_card: dict, amount_raw) -> tuple:
        """Transfer KC between two active cards owned by the current user. Returns (ok, msg)."""
        user = refresh_user()
        src_is_p = bool(source_card.get("is_primary"))
        dst_is_p = bool(dest_card.get("is_primary"))
        if src_is_p == dst_is_p and (src_is_p or source_card.get("id") == dest_card.get("id")):
            return False, "Kaynak ve hedef kart aynı olamaz!"

        if not src_is_p:
            source_card = next((ec for ec in state["extra_cards"] if ec["id"] == source_card.get("id")), source_card)
        if not dst_is_p:
            dest_card = next((ec for ec in state["extra_cards"] if ec["id"] == dest_card.get("id")), dest_card)

        src_bal = float(user["balance"]) if src_is_p else float(source_card.get("balance", 0.0) or 0.0)
        dst_bal = float(user["balance"]) if dst_is_p else float(dest_card.get("balance", 0.0) or 0.0)

        try:
            amt = float(str(amount_raw).strip().replace(",", "."))
        except (ValueError, TypeError):
            return False, "Geçerli bir miktar girin!"

        if not math.isfinite(amt) or amt <= 0:
            return False, "Miktar 0'dan büyük olmalı!"
        if src_bal + 1e-9 < amt:
            return False, "Gönderen kartta yeterli KağanCoin yok!"

        if src_is_p:
            update_user_db({"balance": max(0.0, round(src_bal - amt, 6))})
        else:
            source_card["balance"] = max(0.0, round(src_bal - amt, 6))
            update_card_app_payload(source_card)

        if dst_is_p:
            update_user_db({"balance": round(dst_bal + amt, 6)})
        else:
            dest_card["balance"] = round(dst_bal + amt, 6)
            update_card_app_payload(dest_card)

        src_name = source_card.get("option", "Ana Kart")
        dst_name = dest_card.get("option", "Ana Kart")
        log_card_tx(user["username"], get_card_key(source_card), "out", amt, f"Kartlar Arası -> {dst_name}", dest_card.get("card_no", ""))
        log_card_tx(user["username"], get_card_key(dest_card), "in", amt, f"Kartlar Arası <- {src_name}", source_card.get("card_no", ""))
        return True, f"{src_name} -> {dst_name} hesabına {amt} KC aktarıldı!"

    def get_rank_credit_limit(rank_name):
        for r in RANKS:
            if r["name"] == rank_name:
                return float(r["price"])
        return 0.0
    # -----------------------------------------------------------------
    # 1. GİRİŞ SAYFASI & 2. YENİ HESAP OLUŞTURMA (SUPABASE)
    # -----------------------------------------------------------------
    def view_login():
        page.clean()
        if state["user"]:
            view_pin_login()
            return

        page.add(
            ft.Column([
                ft.Icon(ft.Icons.ACCOUNT_BALANCE, size=70, color=ft.Colors.AMBER),
                ft.Text("KağanBank", size=34, weight=ft.FontWeight.BOLD, color=ft.Colors.AMBER),
                ft.Text("Okul Nöbet ve Ekonomi Simülasyonu", size=14, color=ft.Colors.GREY_400),
                ft.Divider(height=30),
                ft.Button("Yeni Hesap Oluştur", icon=ft.Icons.PERSON_ADD, width=280, height=50,
                          on_click=lambda _: view_register_step1()),
                ft.OutlinedButton("Eski Hesabıma Giriş Yap", icon=ft.Icons.LOGIN, width=280, height=50,
                                  on_click=lambda _: view_old_login()),
                ft.Container(height=40),
                ft.Text("Not: Bu uygulama tamamen oyun amaçlıdır. Gerçek para içermez.",
                        size=11, color=ft.Colors.GREY_500, text_align=ft.TextAlign.CENTER)
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, alignment=ft.MainAxisAlignment.CENTER)
        )

    def view_register_step1():
        page.clean()
        c_no = ft.TextField(label="Kart Numarası")
        c_name = ft.TextField(label="Adı Soyadı")
        c_exp = ft.TextField(label="Son Kullanma Tarihi (AA/YY)")
        c_cvv = ft.TextField(label="CVV", password=True)

        def check_card(_):
            q_no = urllib.parse.quote(c_no.value.strip())
            res = sb_request(f"approved_cards?card_no=eq.{q_no}&is_used=eq.false")
            if not isinstance(res, list) or len(res) == 0:
                show_snack("Kart bilgileri hatalı veya böyle bir kart kaydedilmemiş!")
                return
            card = res[0]
            if (card["full_name"].lower() != c_name.value.strip().lower() or
                card["expiry"] != c_exp.value.strip() or
                card["cvv"] != c_cvv.value.strip()):
                show_snack("Kart bilgileri hatalı veya böyle bir kart kaydedilmemiş!")
                return
            state["temp_card"] = card
            view_register_step2()

        page.add(
            ft.Column([
                ft.Text("Yeni Hesap Oluştur", size=24, weight=ft.FontWeight.BOLD),
                ft.Text("Okulda Kağan'ın verdiği kart bilgileri", color=ft.Colors.AMBER),
                c_no, c_name, c_exp, c_cvv,
                ft.Button("Devam Et", width=280, on_click=check_card),
                ft.TextButton("Geri", on_click=lambda _: view_login())
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_register_step2():
        page.clean()
        u_name = ft.TextField(label="Kullanıcı Adı Belirle")
        u_pass = ft.TextField(label="Hesap Şifresi", password=True, can_reveal_password=True)

        def check_user(_):
            uname = u_name.value.strip()
            if not uname or not u_pass.value:
                show_snack("Alanlar boş bırakılamaz!")
                return
            existing = sb_request(f"users?username=eq.{urllib.parse.quote(uname)}")
            if isinstance(existing, list) and len(existing) > 0:
                show_snack("Bu kullanıcı adı zaten alınmış!")
                return
            state["temp_reg"] = {"username": uname, "password": u_pass.value}
            view_register_step3()

        page.add(
            ft.Column([
                ft.Text("Kullanıcı Bilgileri", size=24, weight=ft.FontWeight.BOLD),
                u_name, u_pass,
                ft.Button("Devam Et", width=280, on_click=check_user),
                ft.TextButton("Geri", on_click=lambda _: view_register_step1())
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_register_step3():
        page.clean()
        pin_field = ft.TextField(label="Hesap İçi Şifre (PIN)", password=True, keyboard_type=ft.KeyboardType.NUMBER)

        def finish_reg(_):
            if not pin_field.value.strip():
                show_snack("Lütfen hesap içi şifre belirleyin!")
                return
            uname = state["temp_reg"]["username"]
            card = state["temp_card"]
            chars = string.ascii_uppercase + string.digits
            cid = ''.join(random.choices(chars, k=4))
            today = datetime.now().strftime("%Y-%m-%d")

            sb_request(f"approved_cards?id=eq.{card['id']}", "PATCH", {"is_used": True})
            new_u = {
                "username": uname,
                "password": state["temp_reg"]["password"],
                "pin": pin_field.value.strip(),
                "customer_id": cid,
                "rank": "Yeni Kullanıcı",
                "balance": 50.0,
                "credit_limit": 0.0,
                "debt": 0.0,
                "tl_balance": 0.0,
                "usd_balance": 0.0,
                "eur_balance": 0.0,
                "total_duty_count": 0,
                "is_banned": False,
                "last_daily_bonus": today
            }
            created = sb_request("users", "POST", new_u)
            if isinstance(created, list) and len(created) > 0:
                state["user"] = created[0]
                state["card"] = card
                save_card_link(uname, card["card_no"])
                show_snack("Hesap oluşturuldu! +50 KC eklendi.", ft.Colors.GREEN_600)
                view_home()
            else:
                show_snack("Kayıt sırasında bir hata oluştu!")

        page.add(
            ft.Column([
                ft.Text("Hesap İçi Şifre Oluşturma", size=24, weight=ft.FontWeight.BOLD),
                ft.Text("Uygulamaya hızlı girişlerde bu şifreyi kullanacaksın.", size=12),
                pin_field,
                ft.Button("Hesabı Tamamla", width=280, on_click=finish_reg)
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    # -----------------------------------------------------------------
    # 3. ESKİ HESABA GİRİŞ & HESAP İÇİ ŞİFRE GİRME
    # -----------------------------------------------------------------
    def view_old_login():
        page.clean()
        u_name = ft.TextField(label="Kullanıcı Adı")
        u_pass = ft.TextField(label="Hesap Şifresi", password=True)
        u_pin = ft.TextField(label="Hesap İçi Şifre", password=True)

        def do_login(_):
            q_u = urllib.parse.quote(u_name.value.strip())
            res = sb_request(f"users?username=eq.{q_u}")
            if not isinstance(res, list) or len(res) == 0:
                show_snack("Bilgiler bulunamadı veya hatalı!")
                return
            user = res[0]
            if user["password"] != u_pass.value or user["pin"] != u_pin.value.strip():
                show_snack("Bilgiler bulunamadı veya hatalı!")
                return
            if user["is_banned"]:
                show_snack("Hesabınız yönetici (Kağan) tarafından yasaklanmıştır!")
                return

            state["user"] = user
            state["card"] = resolve_user_card(user)

            today = datetime.now().strftime("%Y-%m-%d")
            if user["last_daily_bonus"] != today:
                update_user_db({"balance": user["balance"] + 50.0, "last_daily_bonus": today})
                if state.get("card"):
                    log_card_tx(user["username"], get_card_key(state["card"]), "in", 50.0, "Günlük Giriş Bonusu", today)
                show_snack("Günlük +50 KağanCoin hesabına eklendi!", ft.Colors.GREEN_600)
            view_home()

        page.add(
            ft.Column([
                ft.Text("Eski Hesaba Giriş", size=24, weight=ft.FontWeight.BOLD),
                u_name, u_pass, u_pin,
                ft.Button("Giriş Yap", width=280, on_click=do_login),
                ft.TextButton("Geri", on_click=lambda _: view_login())
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_pin_login():
        page.clean()
        user = state["user"]
        pin_input = ft.TextField(label="Hesap İçi Şifre", password=True, autofocus=True)

        def check_pin(_):
            if pin_input.value.strip() == user["pin"]:
                refresh_user()
                if state["user"]["is_banned"]:
                    show_snack("Hesabınız yasaklanmıştır!")
                    clear_session()
                    view_login()
                    return
                view_home()
            else:
                show_snack("Hesap içi şifre hatalı!")

        def switch_account(_):
            clear_session()
            view_login()

        page.add(
            ft.Column([
                ft.Icon(ft.Icons.LOCK, size=60, color=ft.Colors.AMBER),
                ft.Text(f"Hoş geldin, {user['username']}", size=24, weight=ft.FontWeight.BOLD),
                pin_input,
                ft.Button("Giriş Yap", width=280, on_click=check_pin),
                ft.TextButton("Farklı Hesaba Geç / Çıkış Yap", on_click=switch_account)
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )
    # -----------------------------------------------------------------
    # 4. ANA SAYFA & 5. İŞLEMLER MENÜSÜ
    # -----------------------------------------------------------------
    def view_home():
        page.clean()
        user = refresh_user()
        if user["is_banned"]:
            show_snack("Hesabınız yönetici tarafından yasaklanmıştır!")
            clear_session()
            view_login()
            return

        def logout(_):
            clear_session()
            view_login()

        total_balance = get_total_balance(user, state["extra_cards"])
        top_bar = ft.Row([
            ft.Container(width=60),
            ft.Button("İşlemler", icon=ft.Icons.MENU, on_click=lambda _: view_operations()),
            ft.IconButton(ft.Icons.LOGOUT, tooltip="Çıkış Yap", icon_color=ft.Colors.RED_400, on_click=logout)
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)

        page.add(
            ft.Column([
                top_bar,
                ft.Container(height=80),
                ft.Text("Toplam Bakiyeniz", size=16, color=ft.Colors.GREY_400),
                ft.Text(f"{total_balance:,.2f} KC", size=42, weight=ft.FontWeight.BOLD, color=ft.Colors.AMBER),
                ft.Chip(label=ft.Text(f"Rütbe: {user['rank']}"), bgcolor=ft.Colors.BLUE_GREY_900),
                ft.Container(height=40),
                ft.Text(f"Müşteri No: {user['customer_id']}", color=ft.Colors.GREY_500)
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_operations():
        page.clean()

        def logout(_):
            clear_session()
            view_login()

        menu_items = [
            ("Kart İşlemleri", ft.Icons.CREDIT_CARD, view_card_select),
            ("Kredi İşlemleri", ft.Icons.REQUEST_QUOTE, view_credit),
            ("Hesap İşlemleri", ft.Icons.PERSON, view_account),
            ("KağanBank Sohbet", ft.Icons.CHAT, view_chat_menu),
            ("Liderlik Tablosu", ft.Icons.LEADERBOARD, lambda: view_leaderboard("money", on_back=view_operations)),
            ("Döviz", ft.Icons.CURRENCY_EXCHANGE, view_forex),
            ("Market", ft.Icons.STORE, view_market),
            ("Oyunlar", ft.Icons.SPORTS_ESPORTS, view_games_menu),
            ("Hakkında", ft.Icons.INFO, view_about),
        ]

        buttons = [
            ft.Button(title, icon=icon, width=300, height=45, on_click=lambda _, fn=func: fn())
            for title, icon, func in menu_items
        ]

        page.add(
            ft.Column([
                ft.Text("İşlemler Menüsü", size=24, weight=ft.FontWeight.BOLD),
                *buttons,
                ft.Divider(),
                ft.Button("Çıkış Yap", icon=ft.Icons.LOGOUT, width=300, color=ft.Colors.RED_400, on_click=logout),
                ft.OutlinedButton("Geri", icon=ft.Icons.ARROW_BACK, width=300, on_click=lambda _: view_home())
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    # -----------------------------------------------------------------
    # 6. KART İŞLEMLERİ
    # -----------------------------------------------------------------
    def view_link_card():
        page.clean()
        user = refresh_user()
        c_no = ft.TextField(label="Kart Numarası")
        c_name = ft.TextField(label="Kart Sahibinin Adı Soyadı")
        c_exp = ft.TextField(label="Son Kullanma Tarihi (AA/YY)")
        c_cvv = ft.TextField(label="CVV", password=True, can_reveal_password=True)

        def verify_and_link(_):
            q_no = urllib.parse.quote(c_no.value.strip())
            res = sb_request(f"approved_cards?card_no=eq.{q_no}&is_used=eq.true")
            if not isinstance(res, list) or len(res) == 0:
                show_snack("Kart bilgileri hatalı veya kayıtlı değil!")
                return
            card = res[0]
            if (normalize_tr(card["full_name"]) != normalize_tr(c_name.value) or
                card["expiry"] != c_exp.value.strip() or
                card["cvv"] != c_cvv.value.strip()):
                show_snack("Kart bilgileri eşleşmedi!")
                return
            state["card"] = card
            save_card_link(user["username"], card["card_no"])
            show_snack("Kart hesabınıza bağlandı!", ft.Colors.GREEN_600)
            view_card_select()

        page.add(
            ft.Column([
                ft.Text("Kart Doğrulama", size=24, weight=ft.FontWeight.BOLD),
                ft.Text("Kart bilgilerinizi sunucudan çekmek için kartınızı doğrulayın.", size=12, color=ft.Colors.GREY_400),
                c_no, c_name, c_exp, c_cvv,
                ft.Button("Kartı Bağla", icon=ft.Icons.LINK, width=280, on_click=verify_and_link),
                ft.OutlinedButton("Geri", width=280, on_click=lambda _: view_operations())
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def ensure_card_loaded():
        user = refresh_user()
        if not state["card"]:
            state["card"] = resolve_user_card(user)
        if not state["card"]:
            view_link_card()
            return None, None
        return user, state["card"]

    def cancel_extra_card(extra_card: dict, on_done):
        """Cancel an extra card (primary card cannot be cancelled) and move remaining balance to primary card."""
        user = refresh_user()
        latest = next((ec for ec in state["extra_cards"] if ec["id"] == extra_card["id"]), extra_card)
        rem_bal = float(latest.get("balance", 0.0) or 0.0)
        if rem_bal > 0:
            update_user_db({"balance": float(user["balance"]) + rem_bal})
            if state.get("card"):
                log_card_tx(user["username"], get_card_key(state["card"]), "in", rem_bal, f"Kart İptal Aktarımı ({latest.get('option', 'Ek Kart')})", latest.get("card_no", ""))
        sb_request(f"duty_logs?id=eq.{latest['id']}", "DELETE")
        if state.get("selected_card") and not state["selected_card"].get("is_primary") and state["selected_card"].get("id") == latest["id"]:
            state["selected_card"] = None
        show_snack(
            f"{latest.get('option', 'Kart')} iptal edildi." + (f" ({rem_bal:.2f} KC ana karta aktarıldı)" if rem_bal > 0 else ""),
            ft.Colors.ORANGE_600
        )
        on_done()

    def confirm_cancel_extra_card(extra_card: dict, on_done):
        def do_cancel(_):
            page.pop_dialog()
            cancel_extra_card(extra_card, on_done)

        dlg = ft.AlertDialog(
            title=ft.Text("Kartı İptal Ettir"),
            content=ft.Text(
                f"{extra_card.get('option', 'Kart')} ({extra_card.get('card_no', '')}) iptal edilsin mi?\n"
                "Varsa karttaki bakiye ana kartınıza aktarılacaktır."
            ),
            actions=[
                ft.TextButton("Vazgeç", on_click=lambda _: page.pop_dialog()),
                ft.Button("İptal Ettir", bgcolor=ft.Colors.RED_700, on_click=do_cancel),
            ]
        )
        page.show_dialog(dlg)

    def view_card_select():
        page.clean()
        user, c = ensure_card_loaded()
        if not c:
            return

        def select_primary(_):
            state["selected_card"] = {**c, "is_primary": True, "option": "Ana Kart"}
            view_card_menu()

        def select_extra(ec):
            state["selected_card"] = {**ec, "is_primary": False}
            view_card_menu()

        card_controls = [
            ft.Button(
                f"Ana Kart: {c['card_no']} ({user['balance']:.2f} KC)",
                icon=ft.Icons.CREDIT_CARD, width=320,
                on_click=select_primary
            )
        ]

        for ec in state["extra_cards"]:
            card_controls.append(
                ft.Row([
                    ft.Button(
                        f"{ec.get('option', 'Ek Kart')}: {ec.get('card_no', '')} ({ec['balance']:.2f} KC)",
                        icon=ft.Icons.CREDIT_CARD, expand=True,
                        on_click=lambda _, item=ec: select_extra(item)
                    ),
                    ft.OutlinedButton(
                        "İptal Ettir",
                        on_click=lambda _, item=ec: confirm_cancel_extra_card(item, view_card_select)
                    )
                ], width=320, alignment=ft.MainAxisAlignment.CENTER)
            )

        page.add(
            ft.Column([
                ft.Text("Kart Seçiniz", size=24, weight=ft.FontWeight.BOLD),
                *card_controls,
                ft.OutlinedButton("Geri", width=320, on_click=lambda _: view_operations())
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_card_history():
        page.clean()
        user, primary = ensure_card_loaded()
        if not primary:
            return
        sel = state.get("selected_card") or {**primary, "is_primary": True, "option": "Ana Kart"}
        card_key = get_card_key(sel)
        tx_list = fetch_card_tx(user["username"], card_key)

        list_col = ft.Column([], spacing=8, scroll=ft.ScrollMode.AUTO, height=340)
        if not tx_list:
            list_col.controls.append(
                ft.Container(
                    content=ft.Text("Bu kart ile henüz kayıtlı işlem yok.", color=ft.Colors.GREY_400),
                    padding=20,
                    alignment=ft.Alignment.CENTER,
                )
            )
        else:
            for tx in tx_list:
                is_in = tx.get("type") == "in"
                sign = "+" if is_in else "-"
                amt_color = ft.Colors.GREEN_400 if is_in else ft.Colors.RED_400
                detail = tx.get("detail", "")
                ts = tx.get("created_at", "")
                sub_parts = [p for p in [detail, ts] if p]
                list_col.controls.append(
                    ft.Container(
                        content=ft.Row([
                            ft.Column([
                                ft.Text(tx.get("title", "İşlem"), weight=ft.FontWeight.BOLD, size=14),
                                ft.Text(" • ".join(sub_parts), size=11, color=ft.Colors.GREY_400) if sub_parts else ft.Container(),
                            ], expand=True, spacing=2),
                            ft.Text(f"{sign}{float(tx.get('amount', 0.0)):,.2f} KC", color=amt_color, weight=ft.FontWeight.BOLD, size=14),
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                        padding=10,
                        border_radius=8,
                        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    )
                )

        page.add(
            ft.Column([
                ft.Text("Kart İşlemleri", size=24, weight=ft.FontWeight.BOLD),
                ft.Text(f"{sel.get('option', 'Ana Kart')} • {sel.get('card_no', '')}", size=13, color=ft.Colors.AMBER),
                ft.Container(
                    content=list_col,
                    width=360,
                    padding=8,
                    border=ft.Border.all(1, ft.Colors.GREY_800),
                    border_radius=10,
                ),
                ft.OutlinedButton("Geri", width=280, on_click=lambda _: view_card_menu()),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_card_menu():
        page.clean()
        user, primary = ensure_card_loaded()
        if not primary:
            return
        sel = state.get("selected_card")
        if not sel:
            sel = {**primary, "is_primary": True, "option": "Ana Kart"}
            state["selected_card"] = sel

        page.add(
            ft.Column([
                ft.Text(f"Seçili Kart: {sel['card_no']}", size=22, weight=ft.FontWeight.BOLD),
                ft.Text(sel.get("option", "Ana Kart"), size=14, color=ft.Colors.AMBER),
                ft.Button("Kart Bilgileri", icon=ft.Icons.VISIBILITY, width=280, on_click=lambda _: view_card_info()),
                ft.Button("Kart İşlemleri", icon=ft.Icons.RECEIPT_LONG, width=280, on_click=lambda _: view_card_history()),
                ft.Button("Para Transferi", icon=ft.Icons.SEND, width=280, on_click=lambda _: view_transfer()),
                ft.Button("Yeni Kart Başvurusu Yap", icon=ft.Icons.ADD_CARD, width=280, on_click=lambda _: view_new_card_app()),
                ft.OutlinedButton("Geri", width=280, on_click=lambda _: view_card_select())
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_new_card_app():
        page.clean()
        user, primary = ensure_card_loaded()
        if not primary:
            return

        apps = state["card_apps"]
        active_by_option = {}
        for a in apps:
            if a.get("state") in ("pending", "approved"):
                active_by_option[a.get("option")] = a

        def apply_card(opt_info):
            refresh_user()
            existing = [a for a in state["card_apps"] if a.get("option") == opt_info["option"] and a.get("state") in ("pending", "approved")]
            if existing:
                show_snack("Bu kart için zaten aktif veya bekleyen bir başvurunuz var!")
                view_new_card_app()
                return

            payload = {
                "option": opt_info["option"],
                "kind": opt_info["kind"],
                "company": opt_info["company"],
                "state": "pending",
                "status_text": "Başvuru alındı, yönetici onayı bekleniyor.",
                "card_no": "",
                "full_name": primary["full_name"],
                "expiry": "",
                "cvv": "",
                "balance": 0.0,
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M")
            }
            res = sb_request("duty_logs", "POST", {
                "username": user["username"],
                "date_str": CARD_APP_MARKER,
                "description": json.dumps(payload, ensure_ascii=False)
            })
            if isinstance(res, dict) and "error" in res:
                show_snack("Başvuru gönderilirken hata oluştu!")
                return
            show_snack(f"{opt_info['option']} başvurunuz yöneticiye iletildi!", ft.Colors.GREEN_600)
            view_new_card_app()

        option_buttons = []
        for opt in CARD_OPTIONS:
            existing = active_by_option.get(opt["option"])
            if existing:
                tag = "Aktif" if existing.get("state") == "approved" else "Başvuruldu"
                btn = ft.Button(
                    f"{opt['option']} ({tag})",
                    icon=ft.Icons.LOCK,
                    width=320,
                    disabled=True
                )
            else:
                btn = ft.Button(
                    opt["option"],
                    icon=ft.Icons.ADD_CARD,
                    width=320,
                    on_click=lambda _, item=opt: apply_card(item)
                )
            option_buttons.append(btn)

        app_status_cards = []
        for a in reversed(apps):
            st = a.get("state", "pending")
            if st == "approved":
                st_label, st_color = "Onaylandı", ft.Colors.GREEN_400
            elif st == "cancelled":
                st_label, st_color = "İptal Edildi", ft.Colors.RED_400
            else:
                st_label, st_color = "Beklemede", ft.Colors.AMBER
            app_status_cards.append(
                ft.Container(
                    content=ft.Column([
                        ft.Row([
                            ft.Text(a.get("option", ""), weight=ft.FontWeight.BOLD, size=14),
                            ft.Text(st_label, color=st_color, weight=ft.FontWeight.BOLD, size=12)
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                        ft.Text(f"Şirket: {a.get('company', '-')}", size=12, color=ft.Colors.GREY_400),
                        ft.Text(f"Kart Durumu: {a.get('status_text', '-')}", size=13, color=ft.Colors.CYAN_200),
                    ], spacing=4),
                    padding=12, bgcolor=ft.Colors.BLUE_GREY_900, border_radius=8, width=320
                )
            )

        page.add(
            ft.Column([
                ft.Text("Yeni Kart Başvurusu", size=24, weight=ft.FontWeight.BOLD),
                ft.Text("Başvurmak istediğiniz kartı seçin:", size=13, color=ft.Colors.GREY_400),
                *option_buttons,
                ft.Divider(),
                ft.Text("Başvurularım & Kart Durumları", size=18, weight=ft.FontWeight.BOLD),
                *(app_status_cards if app_status_cards else [ft.Text("Henüz yeni kart başvurunuz yok.", color=ft.Colors.GREY_500)]),
                ft.OutlinedButton("Geri", width=320, on_click=lambda _: view_card_menu())
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_card_info():
        page.clean()
        user, primary = ensure_card_loaded()
        if not primary:
            return
        sel = state.get("selected_card")
        if not sel:
            sel = {**primary, "is_primary": True, "option": "Ana Kart"}
            state["selected_card"] = sel

        is_primary = bool(sel.get("is_primary"))
        bal = float(user["balance"]) if is_primary else float(sel.get("balance", 0.0) or 0.0)
        info_controls = [
            ft.Text(f"Kart Türü: {sel.get('option', 'Ana Kart')}", size=16, color=ft.Colors.CYAN_300),
            ft.Text(f"Kart Numarası: {sel['card_no']}", size=18),
            ft.Text(f"Ad Soyad: {sel['full_name']}", size=18),
            ft.Text(f"Son Kullanma: {sel['expiry']}", size=18),
            ft.Text(f"CVV: {sel['cvv']}", size=18),
            ft.Text(f"Bakiye: {bal:.2f} KC", size=18, color=ft.Colors.AMBER),
        ]
        if not is_primary:
            info_controls.append(ft.Text(f"Kart Durumu: {sel.get('status_text', '-')}", size=14, color=ft.Colors.GREEN_300))

        action_buttons = []
        if not is_primary:
            action_buttons.append(
                ft.Button(
                    "İptal Ettir",
                    icon=ft.Icons.DELETE_FOREVER,
                    bgcolor=ft.Colors.RED_700,
                    width=280,
                    on_click=lambda _: confirm_cancel_extra_card(sel, view_card_select)
                )
            )

        page.add(
            ft.Column([
                ft.Text("Kart Bilgileri", size=24, weight=ft.FontWeight.BOLD),
                ft.Container(
                    content=ft.Column(info_controls),
                    padding=20, bgcolor=ft.Colors.BLUE_GREY_900, border_radius=12, width=320
                ),
                *action_buttons,
                ft.OutlinedButton("Geri", width=280, on_click=lambda _: view_card_menu())
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_transfer():
        page.clean()
        user, primary = ensure_card_loaded()
        if not primary:
            return
        sel = state.get("selected_card") or {**primary, "is_primary": True, "option": "Ana Kart"}
        cards = get_user_cards_list(user)
        sel_key = get_card_key(sel)
        other_cards = [c for c in cards if get_card_key(c) != sel_key]

        mode_dd = ft.Dropdown(
            label="Transfer Türü",
            value="user",
            options=[
                ft.dropdown.Option("user", "Başka Kişiye Gönder (Müşteri No)"),
                ft.dropdown.Option("internal", "Kendi Kartlarım Arası Transfer"),
            ],
            width=300,
        )
        target_cid = ft.TextField(label="Kişinin Müşteri Numarası", width=300)
        dest_card_dd = ft.Dropdown(
            label="Hedef Kartınız",
            width=300,
            value=get_card_key(other_cards[0]) if other_cards else None,
            options=[
                ft.dropdown.Option(get_card_key(c), f"{c.get('option', 'Kart')} ({c.get('card_no', '')[-4:]}) - {float(c.get('balance', 0.0)):,.2f} KC")
                for c in other_cards
            ],
            visible=False,
        )
        no_other_lbl = ft.Text("Kartlar arası transfer için en az 2 aktif kartınız olmalıdır.", color=ft.Colors.ORANGE_400, size=12, visible=False)
        amount_field = ft.TextField(label="Gönderilecek KağanCoin", keyboard_type=ft.KeyboardType.NUMBER, width=300)

        def on_mode_change(_):
            is_internal = mode_dd.value == "internal"
            target_cid.visible = not is_internal
            dest_card_dd.visible = is_internal and len(other_cards) > 0
            no_other_lbl.visible = is_internal and len(other_cards) == 0
            page.update()

        mode_dd.on_select = on_mode_change

        def send_money(_):
            cur_user = refresh_user()
            cur_cards = get_user_cards_list(cur_user)
            cur_sel = next((c for c in cur_cards if get_card_key(c) == sel_key), cur_cards[0])
            if mode_dd.value == "internal":
                if not other_cards:
                    show_snack("Aktarılacak başka bir kartınız yok!")
                    return
                dst = next((c for c in cur_cards if get_card_key(c) == dest_card_dd.value), None)
                if not dst:
                    show_snack("Lütfen hedef kartı seçin!")
                    return
                ok, msg = transfer_between_cards(cur_sel, dst, amount_field.value)
            else:
                ok, msg = transfer_to_user(cur_sel, target_cid.value, amount_field.value)

            if not ok:
                show_snack(msg)
                return
            show_snack(msg, ft.Colors.GREEN_600)
            view_card_menu()

        page.add(
            ft.Column([
                ft.Text("Para Transferi", size=24, weight=ft.FontWeight.BOLD),
                ft.Text(f"Gönderen Kart: {sel.get('option', 'Ana Kart')} • {sel['card_no']}", size=13, color=ft.Colors.AMBER),
                mode_dd,
                target_cid,
                dest_card_dd,
                no_other_lbl,
                amount_field,
                ft.Button("Gönder", icon=ft.Icons.SEND, width=280, on_click=send_money),
                ft.OutlinedButton("Geri", width=280, on_click=lambda _: view_card_menu())
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )
    # -----------------------------------------------------------------
    # 7. KREDİ İŞLEMLERİ, 8. HESAP İŞLEMLERİ, 9. DÖVİZ, 10. MARKET
    # -----------------------------------------------------------------
    def view_credit():
        page.clean()
        user = refresh_user()
        rank_limit = get_rank_credit_limit(user["rank"])

        if user["credit_limit"] == 0 and rank_limit > 0 and user["debt"] == 0:
            update_user_db({"credit_limit": rank_limit})
            user["credit_limit"] = rank_limit

        credit_input = ft.TextField(label="Çekilecek Kredi Değeri", keyboard_type=ft.KeyboardType.NUMBER)

        def take_credit(_):
            if user["rank"] == "Yeni Kullanıcı":
                show_snack("Yeni Kullanıcı rütbesi için kredi çekmek kapalıdır!")
                return
            try:
                val = float(str(credit_input.value).strip().replace(",", "."))
            except (ValueError, TypeError):
                show_snack("Geçerli bir sayı girin!")
                return

            if not math.isfinite(val) or val <= 0 or val > user["credit_limit"]:
                show_snack(f"Kredi miktarı 0 ile {user['credit_limit']:.2f} KC arasında olmalı!")
                return

            new_bal = user["balance"] + val
            new_debt = user["debt"] + (val * 1.05)
            new_lim = max(0.0, user["credit_limit"] - (val / 2))
            update_user_db({"balance": new_bal, "debt": new_debt, "credit_limit": new_lim})
            if state.get("card"):
                log_card_tx(user["username"], get_card_key(state["card"]), "in", val, "Kredi Çekimi", f"Geri ödeme: {val*1.05:.2f} KC")
            show_snack(f"{val:.2f} KC kredi çekildi! Geri ödeme: {val*1.05:.2f} KC", ft.Colors.GREEN_600)
            view_credit()

        def open_debts(_):
            if user["debt"] <= 0:
                show_snack("Aktif borcunuz bulunmadığı için bu menü kilitlidir!")
                return
            view_debts()

        credit_box = ft.Container(
            content=ft.Column([
                ft.Text("Çekilecek Kredi Ücreti", size=18, weight=ft.FontWeight.BOLD),
                ft.Text(f"Kredi Sınırı: {user['credit_limit']:.2f} KC", color=ft.Colors.AMBER),
                ft.Text("(Yeni Kullanıcı için kapalıdır)" if user["rank"] == "Yeni Kullanıcı" else "", size=12, color=ft.Colors.RED_300),
                credit_input
            ]),
            padding=15, border=ft.Border.all(1, ft.Colors.AMBER), border_radius=10, width=320
        )

        page.add(
            ft.Column([
                ft.Text("Kredi İşlemleri", size=24, weight=ft.FontWeight.BOLD),
                credit_box,
                ft.Row([
                    ft.Button("Borçlar", on_click=open_debts),
                    ft.Button("Kredi Çek", on_click=take_credit),
                ], alignment=ft.MainAxisAlignment.CENTER),
                ft.OutlinedButton("Geri", width=280, on_click=lambda _: view_operations())
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_debts():
        page.clean()
        user = refresh_user()
        pay_input = ft.TextField(label="Ödenecek Tutar", keyboard_type=ft.KeyboardType.NUMBER)

        def pay_debt(_):
            try:
                pay_val = float(str(pay_input.value).strip().replace(",", "."))
            except (ValueError, TypeError):
                show_snack("Geçerli bir tutar girin!")
                return

            if not math.isfinite(pay_val) or pay_val <= 0:
                show_snack("Geçerli bir tutar girin!")
                return
            if pay_val > round(user["debt"], 2) + 1e-9:
                show_snack("Ödeme tutarı borç miktarını geçemez!")
                return
            actual_pay = min(pay_val, user["debt"])
            if get_total_balance(user, state["extra_cards"]) + 1e-9 < actual_pay:
                show_snack("Hesabınızda yeterli bakiye yok!")
                return

            rem_debt = user["debt"] - actual_pay
            new_lim = user["credit_limit"]
            if rem_debt < 0.01:
                rem_debt = 0.0
                new_lim = get_rank_credit_limit(user["rank"])

            deduct_across_cards(actual_pay, {"debt": rem_debt, "credit_limit": new_lim}, tx_title="Kredi Borcu Ödeme", tx_detail=f"Kalan borç: {rem_debt:.2f} KC")
            show_snack(f"{actual_pay:.2f} KC borç ödendi!", ft.Colors.GREEN_600)
            view_credit() if rem_debt == 0 else view_debts()

        page.add(
            ft.Column([
                ft.Text("Borç Ödeme", size=24, weight=ft.FontWeight.BOLD),
                ft.Text(f"Güncel Borcunuz: {user['debt']:.2f} KC", size=22, color=ft.Colors.RED_400),
                pay_input,
                ft.Button("Öde", width=280, on_click=pay_debt),
                ft.OutlinedButton("Geri", width=280, on_click=lambda _: view_credit())
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_account():
        page.clean()
        user = refresh_user()
        page.add(
            ft.Column([
                ft.Text("Hesap Bilgileri", size=24, weight=ft.FontWeight.BOLD),
                ft.Container(
                    content=ft.Column([
                        ft.Text(f"Kullanıcı Adı: {user['username']}", size=18),
                        ft.Text(f"Müşteri Numarası: {user['customer_id']}", size=18, color=ft.Colors.AMBER),
                        ft.Text(f"Rütbe: {user['rank']}", size=18, color=ft.Colors.CYAN_300),
                        ft.Text(f"Toplam Yapılan Görev: {user['total_duty_count']}", size=16),
                    ]),
                    padding=20, bgcolor=ft.Colors.BLUE_GREY_900, border_radius=12, width=320
                ),
                ft.OutlinedButton("Geri", width=280, on_click=lambda _: view_operations())
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    # -----------------------------------------------------------------
    # 8B. KAĞANBANK SOHBET
    # -----------------------------------------------------------------
    def view_chat_room(room_type: str, partner_user: dict = None):
        page.clean()
        user = refresh_user()
        room_id = "global" if room_type == "global" else make_dm_room_id(user["username"], partner_user["username"])
        title = "Tüm KağanBank Sohbeti" if room_type == "global" else f"{partner_user['username']} ({partner_user.get('customer_id', '')})"

        msg_list_col = ft.Column([], spacing=8, scroll=ft.ScrollMode.AUTO, height=320)
        msg_input = ft.TextField(label="Mesajınız (Metin veya Emoji)", expand=True, multiline=False)
        latest_max_id = [0]
        recorder = WindowsVoiceRecorder()

        async def launch_media_url(url: str):
            try:
                await url_launcher.launch_url(url)
            except Exception as exc:
                show_snack(f"Bağlantı açılamadı: {exc}")

        def load_messages():
            msg_list_col.controls.clear()
            msgs, max_id = fetch_chat_messages(room_type, user["username"], partner_user["username"] if partner_user else None)
            latest_max_id[0] = max_id
            if not msgs:
                msg_list_col.controls.append(
                    ft.Container(
                        content=ft.Text("Henüz mesaj yok. İlk mesajı gönderin!", color=ft.Colors.GREY_400),
                        padding=20,
                        alignment=ft.Alignment.CENTER,
                    )
                )
            else:
                for m in msgs:
                    is_me = m.get("sender") == user["username"]
                    scid = str(m.get("sender_cid", "") or "")
                    guest_tag = " [Misafir]" if scid.upper().startswith("GUEST-") else ""
                    sender_lbl = "Siz" if is_me else f"{m.get('sender', '?')}{guest_tag} ({scid})"
                    mtype = m.get("msg_type", "text")
                    body_controls = [
                        ft.Text(sender_lbl, size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.AMBER_200 if is_me else ft.Colors.CYAN_200),
                    ]
                    if mtype == "audio" and m.get("file_url"):
                        furl = m["file_url"]
                        fname = m.get("file_name") or "ses_mesaji.wav"
                        fsize = format_file_size(m.get("file_size", 0))
                        body_controls.append(
                            ft.Row([
                                ft.Icon(ft.Icons.GRAPHIC_EQ, color=ft.Colors.GREEN_300, size=18),
                                ft.Text(f"Ses: {fname} ({fsize})", size=12, expand=True),
                                ft.Button("Dinle / Aç", icon=ft.Icons.PLAY_ARROW, on_click=lambda _, u=furl: page.run_task(launch_media_url, u)),
                            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
                        )
                    elif mtype == "file" and m.get("file_url"):
                        furl = m["file_url"]
                        fname = m.get("file_name") or "dosya"
                        fsize = format_file_size(m.get("file_size", 0))
                        body_controls.append(
                            ft.Row([
                                ft.Icon(ft.Icons.INSERT_DRIVE_FILE, color=ft.Colors.ORANGE_300, size=18),
                                ft.Text(f"{fname} ({fsize})", size=12, expand=True),
                                ft.Button("İndir / Aç", icon=ft.Icons.OPEN_IN_NEW, on_click=lambda _, u=furl: page.run_task(launch_media_url, u)),
                            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
                        )
                    if m.get("text"):
                        txt_val = str(m["text"])
                        is_big_emoji = (mtype == "emoji") or (len(txt_val) <= 4 and any(ch in CHAT_EMOJIS for ch in txt_val))
                        body_controls.append(ft.Text(txt_val, size=24 if is_big_emoji else 14))
                    body_controls.append(ft.Text(m.get("created_at", ""), size=10, color=ft.Colors.GREY_400))

                    bubble = ft.Container(
                        content=ft.Column(body_controls, spacing=4),
                        padding=10,
                        border_radius=10,
                        bgcolor=ft.Colors.BLUE_GREY_800 if is_me else ft.Colors.SURFACE_CONTAINER_HIGHEST,
                        width=300,
                    )
                    msg_list_col.controls.append(
                        ft.Row([bubble], alignment=ft.MainAxisAlignment.END if is_me else ft.MainAxisAlignment.START)
                    )
            page.update()

        def handle_send(_):
            txt = (msg_input.value or "").strip()
            if not txt:
                return
            mtype = "emoji" if (len(txt) <= 4 and all(ch in CHAT_EMOJIS or ch.isspace() for ch in txt)) else "text"
            send_chat_message(room_type, user, txt, partner_user, msg_type=mtype)
            if room_type == "dm" and partner_user:
                record_opened_dm(user["username"], partner_user)
            msg_input.value = ""
            load_messages()

        def open_emoji_dialog(_):
            def on_emoji_click(em: str, send_now: bool):
                if send_now:
                    page.pop_dialog()
                    send_chat_message(room_type, user, em, partner_user, msg_type="emoji")
                    if room_type == "dm" and partner_user:
                        record_opened_dm(user["username"], partner_user)
                    load_messages()
                else:
                    msg_input.value = (msg_input.value or "") + em
                    page.pop_dialog()
                    page.update()

            quick_send_sw = ft.Switch(label="Tıklayınca hemen gönder", value=True)
            emoji_btns = [
                ft.TextButton(em, on_click=lambda _, e_ch=em: on_emoji_click(e_ch, bool(quick_send_sw.value)))
                for em in CHAT_EMOJIS
            ]
            dlg = ft.AlertDialog(
                title=ft.Text("Emoji Seç"),
                content=ft.Column([
                    quick_send_sw,
                    ft.Row(emoji_btns, wrap=True, width=290),
                ], tight=True, scroll=ft.ScrollMode.AUTO, height=260),
                actions=[ft.TextButton("Kapat", on_click=lambda _: page.pop_dialog())],
            )
            page.show_dialog(dlg)

        async def handle_pick_and_send_file(_):
            try:
                files = await file_picker.pick_files(
                    dialog_title="Sohbete Gönderilecek Dosyayı Seç",
                    file_type=ft.FilePickerFileType.ANY,
                    with_data=True,
                )
            except Exception as exc:
                show_snack(f"Dosya seçici açılamadı: {exc}")
                return
            if not files:
                return
            f = files[0]
            raw = getattr(f, "bytes", None)
            if not raw and getattr(f, "path", None):
                raw = Path(f.path).read_bytes()
            if not raw:
                show_snack("Seçilen dosya okunamadı!")
                return
            fname = getattr(f, "name", None) or "dosya"
            show_snack(f"'{fname}' catbox.moe sunucusuna yükleniyor...", ft.Colors.BLUE_700)
            url, err = upload_to_catbox(fname, raw)
            if not url:
                show_snack(err)
                return
            send_chat_message(room_type, user, msg_input.value or "", partner_user, msg_type="file", file_url=url, file_name=fname, file_size=len(raw))
            if room_type == "dm" and partner_user:
                record_opened_dm(user["username"], partner_user)
            msg_input.value = ""
            show_snack("Dosya gönderildi!", ft.Colors.GREEN_600)
            load_messages()

        def open_voice_dialog(_):
            rec_status = ft.Text(
                "Bilgisayarda mikrofondan kaydedebilir veya ses dosyası seçebilirsiniz." if recorder.is_supported() else "Telefondan bir ses dosyası / kayıt seçip gönderebilirsiniz.",
                size=12,
                color=ft.Colors.GREY_300,
            )
            start_btn = ft.Button("Kaydı Başlat", icon=ft.Icons.MIC, visible=recorder.is_supported())
            stop_btn = ft.Button("Durdur ve Gönder", icon=ft.Icons.STOP_CIRCLE, bgcolor=ft.Colors.RED_700, visible=False)

            def start_rec(_):
                ok, err = recorder.start()
                if not ok:
                    show_snack(err)
                    return
                start_btn.visible = False
                stop_btn.visible = True
                rec_status.value = "🔴 Kayıt yapılıyor... Bitince 'Durdur ve Gönder'e basın."
                rec_status.color = ft.Colors.RED_300
                page.update()

            def stop_and_send(_):
                raw, fname_or_err = recorder.stop_bytes()
                if not raw:
                    show_snack(fname_or_err)
                    page.pop_dialog()
                    return
                page.pop_dialog()
                show_snack("Ses kaydı catbox.moe'ye yükleniyor...", ft.Colors.BLUE_700)
                url, err = upload_to_catbox(fname_or_err, raw, "audio/wav")
                if not url:
                    show_snack(err)
                    return
                send_chat_message(room_type, user, msg_input.value or "", partner_user, msg_type="audio", file_url=url, file_name=fname_or_err, file_size=len(raw))
                if room_type == "dm" and partner_user:
                    record_opened_dm(user["username"], partner_user)
                msg_input.value = ""
                show_snack("Ses mesajı gönderildi!", ft.Colors.GREEN_600)
                load_messages()

            async def pick_audio_file(_):
                try:
                    files = await file_picker.pick_files(
                        dialog_title="Gönderilecek Ses Dosyasını Seç",
                        file_type=ft.FilePickerFileType.AUDIO,
                        with_data=True,
                    )
                except Exception as exc:
                    show_snack(f"Ses seçici açılamadı: {exc}")
                    return
                if not files:
                    return
                f = files[0]
                raw = getattr(f, "bytes", None)
                if not raw and getattr(f, "path", None):
                    raw = Path(f.path).read_bytes()
                if not raw:
                    show_snack("Ses dosyası okunamadı!")
                    return
                fname = getattr(f, "name", None) or "ses.mp3"
                page.pop_dialog()
                show_snack(f"'{fname}' catbox.moe'ye yükleniyor...", ft.Colors.BLUE_700)
                url, err = upload_to_catbox(fname, raw, "audio/mpeg")
                if not url:
                    show_snack(err)
                    return
                send_chat_message(room_type, user, msg_input.value or "", partner_user, msg_type="audio", file_url=url, file_name=fname, file_size=len(raw))
                if room_type == "dm" and partner_user:
                    record_opened_dm(user["username"], partner_user)
                msg_input.value = ""
                show_snack("Ses dosyası gönderildi!", ft.Colors.GREEN_600)
                load_messages()

            start_btn.on_click = start_rec
            stop_btn.on_click = stop_and_send

            def close_voice(_):
                recorder.cancel()
                page.pop_dialog()

            dlg = ft.AlertDialog(
                title=ft.Text("Ses Mesajı Gönder (Catbox)"),
                content=ft.Column([
                    rec_status,
                    start_btn,
                    stop_btn,
                    ft.Divider(),
                    ft.OutlinedButton("Ses Dosyası Seç", icon=ft.Icons.AUDIO_FILE, on_click=pick_audio_file),
                ], tight=True),
                actions=[ft.TextButton("İptal", on_click=close_voice)],
            )
            page.show_dialog(dlg)

        def handle_clear_chat(_):
            row_id, meta = get_chat_meta(user["username"])
            msgs, max_id = fetch_chat_messages(room_type, user["username"], partner_user["username"] if partner_user else None)
            target_id = max(latest_max_id[0], max_id)
            meta.setdefault("cleared", {})[room_id] = target_id
            save_chat_meta(user["username"], row_id, meta)
            show_snack("Sohbet görünümü temizlendi!", ft.Colors.ORANGE_600)
            load_messages()

        def open_send_money_dialog(_):
            cur_user = refresh_user()
            cards = get_user_cards_list(cur_user)
            if not cards:
                show_snack("Önce bir karta sahip olmalısınız!")
                return
            card_dd = ft.Dropdown(
                label="Gönderen Kart",
                value=get_card_key(cards[0]),
                options=[
                    ft.dropdown.Option(get_card_key(c), f"{c.get('option', 'Ana Kart')} - {float(c.get('balance', 0.0)):,.2f} KC")
                    for c in cards
                ],
                width=260,
            )
            cid_default = partner_user.get("customer_id", "") if (room_type == "dm" and partner_user) else ""
            cid_field = ft.TextField(
                label="Alıcı Müşteri Numarası",
                value=cid_default,
                read_only=(room_type == "dm" and bool(cid_default)),
                width=260,
            )
            amt_field = ft.TextField(label="Miktar (KC)", keyboard_type=ft.KeyboardType.NUMBER, width=260)

            def do_transfer(_):
                chosen = next((c for c in cards if get_card_key(c) == card_dd.value), cards[0])
                ok, msg = transfer_to_user(chosen, cid_field.value, amt_field.value)
                if not ok:
                    show_snack(msg)
                    return
                page.pop_dialog()
                show_snack(msg, ft.Colors.GREEN_600)

            dlg = ft.AlertDialog(
                title=ft.Text("Sohbetten Para Gönder"),
                content=ft.Column([card_dd, cid_field, amt_field], tight=True),
                actions=[
                    ft.TextButton("İptal", on_click=lambda _: page.pop_dialog()),
                    ft.Button("Gönder", icon=ft.Icons.SEND, on_click=do_transfer),
                ],
            )
            page.show_dialog(dlg)

        msg_input.on_submit = handle_send
        back_fn = (lambda _: view_chat_menu()) if room_type == "global" else (lambda _: view_chat_history())

        page.add(
            ft.Column([
                ft.Text(title, size=20, weight=ft.FontWeight.BOLD),
                ft.Row([
                    ft.OutlinedButton("Yenile", icon=ft.Icons.REFRESH, on_click=lambda _: load_messages()),
                    ft.OutlinedButton("Sohbeti Temizle", icon=ft.Icons.DELETE_SWEEP, on_click=handle_clear_chat),
                    ft.Button("Para Gönder", icon=ft.Icons.PAYMENTS, on_click=open_send_money_dialog),
                ], alignment=ft.MainAxisAlignment.CENTER, wrap=True),
                ft.Container(
                    content=msg_list_col,
                    width=360,
                    padding=8,
                    border=ft.Border.all(1, ft.Colors.GREY_800),
                    border_radius=10,
                ),
                ft.Row([
                    ft.IconButton(icon=ft.Icons.EMOJI_EMOTIONS, icon_color=ft.Colors.YELLOW_400, tooltip="Emoji", on_click=open_emoji_dialog),
                    ft.IconButton(icon=ft.Icons.MIC, icon_color=ft.Colors.GREEN_400, tooltip="Ses Gönder", on_click=open_voice_dialog),
                    ft.IconButton(icon=ft.Icons.ATTACH_FILE, icon_color=ft.Colors.CYAN_300, tooltip="Dosya Gönder", on_click=handle_pick_and_send_file),
                    msg_input,
                    ft.IconButton(icon=ft.Icons.SEND, icon_color=ft.Colors.AMBER, tooltip="Gönder", on_click=handle_send),
                ], width=360),
                ft.OutlinedButton("Geri", width=280, on_click=back_fn),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )
        load_messages()

    def view_chat_dm_lookup():
        page.clean()
        user = refresh_user()
        cid_input = ft.TextField(label="Kişinin Müşteri Numarası (Örn: KB-123456 veya GUEST-000000)", width=300)

        def open_dm(_):
            cid_clean = (cid_input.value or "").strip().upper()
            if not cid_clean:
                show_snack("Müşteri numarası girin!")
                return
            res = sb_request(f"users?customer_id=eq.{urllib.parse.quote(cid_clean)}")
            if not isinstance(res, list) or len(res) == 0:
                show_snack("Bu müşteri numarası ile eşleşen kişi bulunamadı!")
                return
            partner = res[0]
            if partner["username"] == user["username"]:
                show_snack("Kendinizle sohbet açamazsınız!")
                return
            record_opened_dm(user["username"], partner)
            view_chat_room("dm", partner_user=partner)

        page.add(
            ft.Column([
                ft.Text("Bir Kişiyle Sohbet", size=24, weight=ft.FontWeight.BOLD),
                ft.Text("Sohbet açmak istediğiniz kişinin müşteri numarasını girin:", size=13, color=ft.Colors.GREY_400),
                cid_input,
                ft.Button("Sohbeti Aç", icon=ft.Icons.CHAT, width=280, on_click=open_dm),
                ft.OutlinedButton("Geri", width=280, on_click=lambda _: view_chat_menu()),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_chat_history():
        page.clean()
        user = refresh_user()
        partners = fetch_past_dm_partners(user["username"])
        list_col = ft.Column([], spacing=8, scroll=ft.ScrollMode.AUTO, height=340)

        if not partners:
            list_col.controls.append(
                ft.Container(
                    content=ft.Text("Önceden açılmış birebir sohbet bulunamadı.", color=ft.Colors.GREY_400),
                    padding=20,
                    alignment=ft.Alignment.CENTER,
                )
            )
        else:
            for p in partners:
                list_col.controls.append(
                    ft.ListTile(
                        leading=ft.Icon(ft.Icons.PERSON, color=ft.Colors.AMBER),
                        title=ft.Text(p["username"], weight=ft.FontWeight.BOLD),
                        subtitle=ft.Text(f"Müşteri No: {p.get('customer_id', '-')}"),
                        trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT),
                        on_click=lambda _, partner=p: view_chat_room("dm", partner_user=partner),
                    )
                )

        page.add(
            ft.Column([
                ft.Text("Geçmiş Sohbetler", size=24, weight=ft.FontWeight.BOLD),
                ft.Button("Tüm KağanBank Sohbeti", icon=ft.Icons.GROUPS, width=300, on_click=lambda _: view_chat_room("global")),
                ft.Container(
                    content=list_col,
                    width=340,
                    padding=6,
                    border=ft.Border.all(1, ft.Colors.GREY_800),
                    border_radius=10,
                ),
                ft.OutlinedButton("Geri", width=280, on_click=lambda _: view_chat_menu()),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_chat_menu():
        page.clean()
        page.add(
            ft.Column([
                ft.Icon(ft.Icons.FORUM, size=56, color=ft.Colors.AMBER),
                ft.Text("KağanBank Sohbet", size=24, weight=ft.FontWeight.BOLD),
                ft.Button("Bir Kişiyle Sohbet", icon=ft.Icons.PERSON_SEARCH, width=300, height=48, on_click=lambda _: view_chat_dm_lookup()),
                ft.Button("Tüm KağanBank ile Sohbet", icon=ft.Icons.GROUPS, width=300, height=48, on_click=lambda _: view_chat_room("global")),
                ft.Button("Geçmiş Sohbetler", icon=ft.Icons.HISTORY, width=300, height=48, on_click=lambda _: view_chat_history()),
                ft.OutlinedButton("Geri", width=300, on_click=lambda _: view_operations()),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_forex():
        page.clean()
        user = refresh_user()

        EXCHANGE_RATES["TL"] = round(random.uniform(0.18, 0.22), 3)
        EXCHANGE_RATES["Dolar"] = round(random.uniform(9.5, 10.5), 2)
        EXCHANGE_RATES["Euro"] = round(random.uniform(10.5, 11.5), 2)

        currency_dd = ft.Dropdown(
            label="Döviz Türü", value="Dolar",
            options=[ft.dropdown.Option("TL"), ft.dropdown.Option("Dolar"), ft.dropdown.Option("Euro")]
        )
        amt_field = ft.TextField(label="Döviz Miktarı", keyboard_type=ft.KeyboardType.NUMBER)

        def trade(is_buy):
            try:
                qty = float(str(amt_field.value).strip().replace(",", "."))
            except (ValueError, TypeError):
                show_snack("Geçerli miktar girin!")
                return
            if not math.isfinite(qty) or qty <= 0:
                return

            curr = currency_dd.value
            key_map = {"TL": "tl_balance", "Dolar": "usd_balance", "Euro": "eur_balance"}
            db_col = key_map[curr]
            rate = EXCHANGE_RATES[curr]
            kc_cost = qty * rate * (1.02 if is_buy else 0.98)

            if is_buy:
                if get_total_balance(user, state["extra_cards"]) + 1e-9 < kc_cost:
                    show_snack("Yetersiz KC bakiyesi!")
                    return
                deduct_across_cards(kc_cost, {db_col: user[db_col] + qty}, tx_title=f"Döviz Alış ({qty} {curr})", tx_detail=f"Kur: {rate}")
                show_snack(f"{qty} {curr} alındı (-{kc_cost:.2f} KC)", ft.Colors.GREEN_600)
            else:
                if user[db_col] < qty:
                    show_snack(f"Yetersiz {curr} bakiyesi!")
                    return
                update_user_db({"balance": user["balance"] + kc_cost, db_col: user[db_col] - qty})
                if state.get("card"):
                    log_card_tx(user["username"], get_card_key(state["card"]), "in", kc_cost, f"Döviz Satış ({qty} {curr})", f"Kur: {rate}")
                show_snack(f"{qty} {curr} satıldı (+{kc_cost:.2f} KC)", ft.Colors.GREEN_600)
            view_forex()

        page.add(
            ft.Column([
                ft.Text("Döviz Borsası (Sanal)", size=24, weight=ft.FontWeight.BOLD),
                ft.Text(f"1 KC ≈ {1/EXCHANGE_RATES['TL']:.2f} TL | 1 Dolar = {EXCHANGE_RATES['Dolar']} KC | 1 Euro = {EXCHANGE_RATES['Euro']} KC", size=12, color=ft.Colors.AMBER),
                ft.Text(f"Cüzdan: {user['tl_balance']:.1f} TL | {user['usd_balance']:.1f} $ | {user['eur_balance']:.1f} €"),
                currency_dd, amt_field,
                ft.Row([
                    ft.Button("Satın Al", on_click=lambda _: trade(True)),
                    ft.Button("Bozdur (Sat)", on_click=lambda _: trade(False)),
                ], alignment=ft.MainAxisAlignment.CENTER),
                ft.Text("Not: Kurlar ve dövizler tamamen hayalidir.", size=11, color=ft.Colors.GREY_500),
                ft.OutlinedButton("Geri", width=280, on_click=lambda _: view_operations())
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_market():
        page.clean()
        user = refresh_user()
        total_bal = get_total_balance(user, state["extra_cards"])
        active_tab = ["ranks"]

        def buy_rank(rank_obj):
            if user["debt"] > 0:
                show_snack("Aktif kredi borcunuz varken rütbe satın alamazsınız!")
                return
            if user["rank"] == rank_obj["name"]:
                show_snack("Zaten bu rütbeye sahipsiniz!")
                return
            if get_total_balance(user, state["extra_cards"]) + 1e-9 < rank_obj["price"]:
                show_snack("Yetersiz KağanCoin!")
                return

            deduct_across_cards(float(rank_obj["price"]), {
                "rank": rank_obj["name"],
                "credit_limit": float(rank_obj["price"])
            }, tx_title=f"Rütbe Satın Alma ({rank_obj['name']})", tx_detail="Market")
            show_snack(f"Tebrikler! Yeni rütbeniz: {rank_obj['name']}", ft.Colors.GREEN_600)
            view_market()

        def open_add_product_dialog(_):
            p_name = ft.TextField(label="Ürün Adı")
            p_desc = ft.TextField(label="Açıklama", multiline=True, min_lines=2, max_lines=3)
            p_price = ft.TextField(label="Fiyat (KC)", keyboard_type=ft.KeyboardType.NUMBER)
            p_cat = ft.Dropdown(
                label="Kategori",
                value="Dijital Ürün",
                options=[
                    ft.dropdown.Option("Dijital Ürün"),
                    ft.dropdown.Option("Sınıf İçi Hizmet"),
                    ft.dropdown.Option("Koleksiyon / Rozet"),
                    ft.dropdown.Option("Diğer"),
                ],
            )
            p_stock = ft.TextField(label="Stok (-1 = Sınırsız)", value="-1", keyboard_type=ft.KeyboardType.NUMBER)

            def submit_prod(_):
                name_v = (p_name.value or "").strip()
                desc_v = (p_desc.value or "").strip()
                if not name_v:
                    show_snack("Ürün adı boş bırakılamaz!")
                    return
                try:
                    price_v = float(str(p_price.value).strip().replace(",", "."))
                except (ValueError, TypeError):
                    show_snack("Geçerli bir KC fiyatı girin!")
                    return
                if not math.isfinite(price_v) or price_v <= 0:
                    show_snack("Fiyat 0'dan büyük olmalı!")
                    return
                try:
                    stock_v = int(str(p_stock.value or "-1").strip())
                except ValueError:
                    show_snack("Stok tam sayı olmalı (-1 sınırsız)!")
                    return
                if stock_v == 0 or stock_v < -1:
                    show_snack("Stok -1 (sınırsız) veya en az 1 olmalı!")
                    return

                create_market_product(user, name_v, desc_v, price_v, p_cat.value, stock_v)
                page.pop_dialog()
                show_snack(f"'{name_v}' markete eklendi!", ft.Colors.GREEN_600)
                active_tab[0] = "products"
                render_market_list()

            dlg = ft.AlertDialog(
                title=ft.Text("Markete Ürün Ekle"),
                content=ft.Column([p_name, p_desc, p_price, p_cat, p_stock], tight=True, scroll=ft.ScrollMode.AUTO, height=340),
                actions=[
                    ft.TextButton("İptal", on_click=lambda _: page.pop_dialog()),
                    ft.Button("Yayınla", icon=ft.Icons.ADD_BUSINESS, on_click=submit_prod),
                ],
            )
            page.show_dialog(dlg)

        def buy_custom_product(prod: dict):
            cur_user = refresh_user()
            if prod["seller"] == cur_user["username"]:
                show_snack("Kendi ürününüzü satın alamazsınız!")
                return
            stock_val = int(prod.get("stock", -1))
            if stock_val == 0:
                show_snack("Bu ürünün stoğu tükenmiş!")
                return
            price_val = float(prod.get("price", 0.0) or 0.0)
            if get_total_balance(cur_user, state["extra_cards"]) + 1e-9 < price_val:
                show_snack("Yetersiz KağanCoin!")
                return

            if not deduct_across_cards(price_val, tx_title=f"Market: {prod['name']}", tx_detail=f"Satıcı: {prod['seller']}"):
                show_snack("Yetersiz KağanCoin!")
                return

            seller_res = sb_request(f"users?username=eq.{urllib.parse.quote(prod['seller'])}")
            if isinstance(seller_res, list) and seller_res:
                su = seller_res[0]
                sb_request(f"users?username=eq.{urllib.parse.quote(su['username'])}", "PATCH", {
                    "balance": round(float(su["balance"]) + price_val, 6)
                })
                log_card_tx(su["username"], "primary", "in", price_val, f"Market Satışı: {prod['name']}", f"Alıcı: {cur_user['username']}")

            if stock_val > 0:
                prod["stock"] = stock_val - 1
            prod["sold_count"] = int(prod.get("sold_count", 0) or 0) + 1
            update_market_product(prod)

            sb_request("duty_logs", "POST", {
                "username": cur_user["username"],
                "date_str": MARKET_ORDER_MARKER,
                "description": json.dumps({
                    "name": prod["name"],
                    "price": price_val,
                    "seller": prod["seller"],
                    "category": prod.get("category", "Diğer"),
                    "bought_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
                }, ensure_ascii=False),
            })
            show_snack(f"'{prod['name']}' satın alındı! (-{price_val:.2f} KC)", ft.Colors.GREEN_600)
            view_market()

        def remove_custom_product(prod: dict):
            sb_request(f"duty_logs?id=eq.{prod['row_id']}", "DELETE")
            show_snack("Ürün marketten kaldırıldı.", ft.Colors.ORANGE_600)
            render_market_list()

        list_col = ft.Column([], height=410, scroll=ft.ScrollMode.AUTO, spacing=8)
        bal_lbl = ft.Text(f"Toplam Bakiyeniz: {total_bal:.2f} KC", color=ft.Colors.AMBER)

        def render_market_list():
            cur_user = refresh_user()
            bal_lbl.value = f"Toplam Bakiyeniz: {get_total_balance(cur_user, state['extra_cards']):.2f} KC"
            list_col.controls.clear()
            if active_tab[0] == "ranks":
                for r in RANKS[1:]:
                    is_owned = (cur_user["rank"] == r["name"])
                    list_col.controls.append(
                        ft.ListTile(
                            title=ft.Text(r["name"], weight=ft.FontWeight.BOLD),
                            subtitle=ft.Text(f"Fiyat & Kredi Sınırı: {r['price']} KC"),
                            trailing=ft.Button(
                                "Mevcut" if is_owned else "Satın Al",
                                disabled=is_owned,
                                on_click=lambda _, item=r: buy_rank(item)
                            )
                        )
                    )
            elif active_tab[0] == "products":
                prods = fetch_market_products()
                if not prods:
                    list_col.controls.append(ft.Text("Henüz kullanıcı ürünü eklenmemiş.", color=ft.Colors.GREY_400))
                for p in prods:
                    is_mine = (p["seller"] == cur_user["username"])
                    stock_val = int(p.get("stock", -1))
                    stock_txt = "Sınırsız" if stock_val < 0 else f"Stok: {stock_val}"
                    desc_line = f"{p.get('category', '')} • Satıcı: {p['seller']} • {stock_txt}"
                    if p.get("description"):
                        desc_line += f"\n{p['description']}"
                    if is_mine:
                        action_btn = ft.OutlinedButton("Kaldır", on_click=lambda _, item=p: remove_custom_product(item))
                    else:
                        action_btn = ft.Button(
                            "Tükendi" if stock_val == 0 else f"Al ({float(p['price']):.2f} KC)",
                            disabled=(stock_val == 0),
                            on_click=lambda _, item=p: buy_custom_product(item),
                        )
                    list_col.controls.append(
                        ft.Container(
                            content=ft.Row([
                                ft.Column([
                                    ft.Text(p["name"], weight=ft.FontWeight.BOLD, size=15),
                                    ft.Text(desc_line, size=12, color=ft.Colors.GREY_300),
                                ], expand=True, spacing=3),
                                action_btn,
                            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            padding=10,
                            border_radius=8,
                            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                        )
                    )
            else:
                orders = fetch_my_market_orders(cur_user["username"])
                if not orders:
                    list_col.controls.append(ft.Text("Henüz satın aldığınız özel ürün yok.", color=ft.Colors.GREY_400))
                for o in orders:
                    list_col.controls.append(
                        ft.ListTile(
                            leading=ft.Icon(ft.Icons.SHOPPING_BAG, color=ft.Colors.GREEN_400),
                            title=ft.Text(o.get("name", "Ürün"), weight=ft.FontWeight.BOLD),
                            subtitle=ft.Text(f"Satıcı: {o.get('seller', '-')} • {float(o.get('price', 0)):.2f} KC • {o.get('bought_at', '')}"),
                        )
                    )
            page.update()

        def switch_tab(tab_name):
            active_tab[0] = tab_name
            render_market_list()

        page.add(
            ft.Column([
                ft.Text("KağanBank Market", size=24, weight=ft.FontWeight.BOLD),
                bal_lbl,
                ft.Row([
                    ft.Button("Rütbeler", on_click=lambda _: switch_tab("ranks")),
                    ft.Button("Ürünler", on_click=lambda _: switch_tab("products")),
                    ft.Button("Aldıklarım", on_click=lambda _: switch_tab("orders")),
                ], alignment=ft.MainAxisAlignment.CENTER, wrap=True),
                ft.Button("Kendi Ürününü Ekle", icon=ft.Icons.ADD_SHOPPING_CART, width=300, bgcolor=ft.Colors.TEAL_700, on_click=open_add_product_dialog),
                ft.Container(content=list_col, width=360, padding=6),
                ft.OutlinedButton("Geri", width=280, on_click=lambda _: view_operations())
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )
        render_market_list()
    # -----------------------------------------------------------------
    # 11. OYUNLAR MENÜSÜ + 2D OYUN YAPICI + GAMEPASS + NÖBETÇİ GÖREV
    # -----------------------------------------------------------------
    def export_game_kbg(game_data: dict):
        raw_bytes = serialize_kbg(game_data)
        fname = make_kbg_filename(game_data)
        if sys.platform.startswith("win") or os.name == "nt":
            out_path = get_exports_dir() / fname
            out_path.write_bytes(raw_bytes)
            show_snack(f"İndirilenler klasörüne dışa aktarıldı: {out_path}", ft.Colors.GREEN_600)
            return

        async def _mobile_save():
            try:
                saved = await file_picker.save_file(
                    dialog_title="Oyunu Dışa Aktar (.kbg)",
                    file_name=fname,
                    file_type=ft.FilePickerFileType.CUSTOM,
                    allowed_extensions=["kbg"],
                    src_bytes=raw_bytes,
                )
                if saved:
                    show_snack(f"Oyun dışa aktarıldı: {saved}", ft.Colors.GREEN_600)
                    return
            except Exception:
                pass
            out_path = get_exports_dir() / fname
            out_path.write_bytes(raw_bytes)
            show_snack(f"Dışa aktarıldı: {out_path}", ft.Colors.GREEN_600)

        if hasattr(page, "run_task"):
            page.run_task(_mobile_save)
        else:
            out_path = get_exports_dir() / fname
            out_path.write_bytes(raw_bytes)
            show_snack(f"Dışa aktarıldı: {out_path}", ft.Colors.GREEN_600)

    def import_kbg_bytes(raw_bytes, on_success=None):
        cur_user = state["user"]
        parsed, err = parse_kbg(raw_bytes)
        if not parsed:
            show_snack(err)
            return False
        if not is_kb_version_compatible(parsed.get("min_kb_version", "0.3.0"), APP_VERSION):
            show_snack(f"Uyumsuz KağanBank sürümü! Gereken: {parsed.get('min_kb_version')} (Mevcut: {APP_VERSION})")
            return False
        out_path, used_fallback = save_kbg_to_games_dir(parsed)
        if used_fallback:
            show_snack(f"'{parsed['title']}' yerel oyun klasörüne yüklendi (Program Files yazma izni yok): {out_path}", ft.Colors.GREEN_600)
        else:
            show_snack(f"'{parsed['title']}' başarıyla yüklendi: {out_path}", ft.Colors.GREEN_600)
        if on_success:
            on_success(parsed)
        return True

    def buy_gamepass_flow(game_data: dict, pass_item: dict, on_bought=None):
        cur_user = refresh_user()
        gid = str(game_data.get("game_id") or "")
        if not gid:
            show_snack("Gamepass satın almak için oyunun yayınlanmış bir 9 haneli ID'si olmalıdır!")
            return
        owned = fetch_owned_gamepasses(cur_user["username"], gid)
        if str(pass_item.get("pass_id")) in owned:
            show_snack("Bu Gamepass'e zaten sahipsiniz!")
            return
        price = float(pass_item.get("price", 0.0) or 0.0)
        if price <= 0:
            show_snack("Geçersiz Gamepass fiyatı!")
            return
        if get_total_balance(cur_user, state["extra_cards"]) + 1e-9 < price:
            show_snack("Yetersiz KağanCoin!")
            return

        if not deduct_across_cards(price, tx_title=f"Gamepass: {pass_item['name']}", tx_detail=game_data.get("title", "")):
            show_snack("Yetersiz KağanCoin!")
            return

        owner_uname = game_data.get("owner_username") or game_data.get("author", "")
        if owner_uname and owner_uname != cur_user["username"]:
            ores = sb_request(f"users?username=eq.{urllib.parse.quote(owner_uname)}")
            if isinstance(ores, list) and ores:
                ou = ores[0]
                sb_request(f"users?username=eq.{urllib.parse.quote(ou['username'])}", "PATCH", {
                    "balance": round(float(ou["balance"]) + price, 6)
                })
                log_card_tx(ou["username"], "primary", "in", price, f"Gamepass Satışı: {pass_item['name']}", f"Alıcı: {cur_user['username']}")

        grant_gamepass_ownership(cur_user["username"], gid, pass_item)
        show_snack(f"'{pass_item['name']}' Gamepass alındı! (-{price:.2f} KC)", ft.Colors.GREEN_600)
        if on_bought:
            on_bought()

    def view_play_user_game(game_data: dict, is_preview: bool = False, on_back=None):
        page.clean()
        user = refresh_user()
        norm = normalize_game_payload(game_data)
        gid = norm.get("game_id", "")
        owned_ids = fetch_owned_gamepasses(user["username"], gid) if gid else set()
        owned_effects = set()
        for gp in norm.get("gamepasses", []):
            if is_preview or str(gp.get("pass_id")) in owned_ids:
                owned_effects.add(gp.get("effect", ""))

        bg_hex = GAME_BG_THEMES.get(norm.get("bg_theme", "space"), ("Uzay", "#0F172A"))[1]
        hero_emoji = GAME_HERO_ICONS.get(norm.get("hero_icon", "knight"), ("Şövalye", "🛡️"))[1]

        grid = [list(r) for r in norm["grid"]]
        player_pos = [0, 0]
        enemies = []
        coins_left = [0]
        for r in range(8):
            for c in range(8):
                ch = grid[r][c]
                if ch == "P":
                    player_pos = [r, c]
                    grid[r][c] = "."
                elif ch == "E":
                    enemies.append({"r": r, "c": c, "dc": 1})
                    grid[r][c] = "."
                elif ch == "C":
                    coins_left[0] += 1

        game_state = {
            "lives": 2 if "shield" in owned_effects else 1,
            "score": 20 if "extra_time" in owned_effects else 0,
            "ended": False,
            "msg": "Oyuna başla! Altınları topla / Bitişe ulaş.",
        }

        hud_lbl = ft.Text("", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.AMBER)
        status_lbl = ft.Text(game_state["msg"], size=13, color=ft.Colors.CYAN_200, text_align=ft.TextAlign.CENTER)
        board_col = ft.Column([], spacing=2, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        prev_kb_handler = getattr(page, "on_keyboard_event", None)

        def exit_game(_=None):
            page.on_keyboard_event = prev_kb_handler
            if on_back:
                on_back()
            else:
                view_game_lobby(norm)

        def finish_win():
            game_state["ended"] = True
            reward = float(norm.get("reward_kc", 0.0) or 0.0)
            if not is_preview and game_state["score"] > 0:
                record_game_score(user["username"], gid or f"local:{norm['title']}", norm["title"], game_state["score"], cumulative=False)
            if not is_preview and reward > 0:
                cur_u = refresh_user()
                update_user_db({"balance": round(float(cur_u["balance"]) + reward, 6)})
                if state.get("card"):
                    log_card_tx(cur_u["username"], get_card_key(state["card"]), "in", reward, f"Oyun Ödülü: {norm['title']}", f"Skor: {game_state['score']}")
                game_state["msg"] = f"TEBRİKLER KAZANDIN! (+{reward:.1f} KC, Skor: {game_state['score']})"
                show_snack(game_state["msg"], ft.Colors.GREEN_600)
            else:
                game_state["msg"] = f"TEBRİKLER KAZANDIN! (Skor: {game_state['score']})"
                show_snack(game_state["msg"], ft.Colors.GREEN_600)
            status_lbl.color = ft.Colors.GREEN_400

        def apply_hit(reason: str):
            game_state["lives"] -= 1
            if game_state["lives"] <= 0:
                game_state["ended"] = True
                if not is_preview and game_state["score"] > 0:
                    record_game_score(user["username"], gid or f"local:{norm['title']}", norm["title"], game_state["score"], cumulative=False)
                game_state["msg"] = f"KAYBETTİN! ({reason}) Skor: {game_state['score']}"
                status_lbl.color = ft.Colors.RED_400
                show_snack(game_state["msg"])
            else:
                game_state["msg"] = f"Kalkan korudu! Kalan Can: {game_state['lives']}"
                status_lbl.color = ft.Colors.ORANGE_300

        def render_board():
            board_col.controls.clear()
            enemy_coords = {(e["r"], e["c"]) for e in enemies}
            tile_visuals = {
                "#": ("🧱", "#334155"),
                "C": ("🪙", bg_hex),
                "X": ("🔥", "#7F1D1D"),
                "G": ("🏁", "#14532D"),
                "V": ("💎", "#581C87"),
                ".": ("", bg_hex),
            }
            for r in range(8):
                row_ctrls = []
                for c in range(8):
                    if (r, c) == (player_pos[0], player_pos[1]):
                        txt, cell_bg = hero_emoji, "#1D4ED8"
                    elif (r, c) in enemy_coords:
                        txt, cell_bg = "👾", "#991B1B"
                    else:
                        txt, cell_bg = tile_visuals.get(grid[r][c], ("", bg_hex))
                    row_ctrls.append(
                        ft.Container(
                            content=ft.Text(txt, size=16),
                            width=36,
                            height=36,
                            bgcolor=cell_bg,
                            border=ft.Border.all(1, "#1E293B"),
                            border_radius=5,
                            alignment=ft.Alignment.CENTER,
                        )
                    )
                board_col.controls.append(ft.Row(row_ctrls, spacing=2, alignment=ft.MainAxisAlignment.CENTER))

            passes_txt = f" | Aktif Güç: {len(owned_effects)}" if owned_effects else ""
            hud_lbl.value = f"Skor: {game_state['score']} | Can: {game_state['lives']} | Kalan Altın: {coins_left[0]}{passes_txt}"
            status_lbl.value = game_state["msg"]
            page.update()

        def step_game(dr: int, dc: int):
            if game_state["ended"]:
                return
            nr = player_pos[0] + dr
            nc = player_pos[1] + dc
            if not (0 <= nr < 8 and 0 <= nc < 8):
                return
            tile = grid[nr][nc]
            if tile == "#":
                return
            if tile == "V":
                if "vip_door" in owned_effects:
                    grid[nr][nc] = "."
                    game_state["score"] += 50
                    game_state["msg"] = "VIP Kapı açıldı! +50 puan"
                else:
                    game_state["msg"] = "VIP Kapı kilitli! 'VIP Kapı Açma' Gamepass gerekli."
                    render_board()
                    return

            player_pos[0], player_pos[1] = nr, nc

            if tile == "C":
                grid[nr][nc] = "."
                coins_left[0] = max(0, coins_left[0] - 1)
                pts = 20 if "double_score" in owned_effects else 10
                game_state["score"] += pts
                game_state["msg"] = f"+{pts} puan!"
            elif tile == "X":
                apply_hit("Tuzağa bastın")

            if not game_state["ended"]:
                for e in enemies:
                    ec_next = e["c"] + e["dc"]
                    if not (0 <= ec_next < 8) or grid[e["r"]][ec_next] in ("#", "V", "G"):
                        e["dc"] *= -1
                        ec_next = e["c"] + e["dc"]
                    if 0 <= ec_next < 8 and grid[e["r"]][ec_next] not in ("#", "V", "G"):
                        e["c"] = ec_next
                    if (e["r"], e["c"]) == (player_pos[0], player_pos[1]):
                        apply_hit("Düşman yakaladı")
                        break

            if not game_state["ended"]:
                mode = norm.get("mode", "collect")
                if mode == "collect" and coins_left[0] == 0:
                    finish_win()
                elif mode == "reach_goal" and grid[player_pos[0]][player_pos[1]] == "G":
                    finish_win()
                elif mode == "both" and coins_left[0] == 0 and grid[player_pos[0]][player_pos[1]] == "G":
                    finish_win()

            render_board()

        def on_kb(e):
            k = str(getattr(e, "key", "")).lower()
            if k in ("arrow up", "w"):
                step_game(-1, 0)
            elif k in ("arrow down", "s"):
                step_game(1, 0)
            elif k in ("arrow left", "a"):
                step_game(0, -1)
            elif k in ("arrow right", "d"):
                step_game(0, 1)

        page.on_keyboard_event = on_kb

        def open_ingame_pass_store(_):
            if not norm.get("gamepasses"):
                show_snack("Bu oyunda tanımlı Gamepass yok.")
                return
            if is_preview:
                show_snack("Önizleme modunda tüm Gamepass etkileri açıktır!", ft.Colors.CYAN_400)
                return
            items_col = ft.Column([], tight=True, scroll=ft.ScrollMode.AUTO, height=260)
            cur_owned = fetch_owned_gamepasses(user["username"], gid) if gid else set()
            for gp in norm["gamepasses"]:
                has_it = str(gp.get("pass_id")) in cur_owned
                eff_txt = GAMEPASS_EFFECTS.get(gp.get("effect", ""), gp.get("effect", ""))
                items_col.controls.append(
                    ft.ListTile(
                        title=ft.Text(gp["name"], weight=ft.FontWeight.BOLD),
                        subtitle=ft.Text(f"{eff_txt} • {float(gp['price']):.2f} KC"),
                        trailing=ft.Button(
                            "Sahipsin ✓" if has_it else f"Al ({float(gp['price']):.1f} KC)",
                            disabled=has_it,
                            on_click=lambda _, p=gp: buy_gamepass_flow(norm, p, on_bought=lambda: (page.pop_dialog(), view_play_user_game(norm, is_preview=is_preview, on_back=on_back))),
                        ),
                    )
                )
            dlg = ft.AlertDialog(
                title=ft.Text("Oyun İçi Gamepass Mağazası"),
                content=items_col,
                actions=[ft.TextButton("Kapat", on_click=lambda _: page.pop_dialog())],
            )
            page.show_dialog(dlg)

        controls_pad = ft.Column([
            ft.IconButton(icon=ft.Icons.ARROW_UPWARD, on_click=lambda _: step_game(-1, 0)),
            ft.Row([
                ft.IconButton(icon=ft.Icons.ARROW_BACK, on_click=lambda _: step_game(0, -1)),
                ft.IconButton(icon=ft.Icons.ARROW_DOWNWARD, on_click=lambda _: step_game(1, 0)),
                ft.IconButton(icon=ft.Icons.ARROW_FORWARD, on_click=lambda _: step_game(0, 1)),
            ], alignment=ft.MainAxisAlignment.CENTER),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=0)

        page.add(
            ft.Column([
                ft.Text(f"{norm['title']} (v{norm['version']})", size=20, weight=ft.FontWeight.BOLD),
                ft.Text(f"Yapımcı: {norm['author']}" + (" • ÖNİZLEME" if is_preview else ""), size=12, color=ft.Colors.GREY_400),
                hud_lbl,
                status_lbl,
                ft.Container(content=board_col, padding=6, border=ft.Border.all(1, ft.Colors.GREY_700), border_radius=10),
                controls_pad,
                ft.Row([
                    ft.Button("Tekrar Oyna", icon=ft.Icons.REPLAY, on_click=lambda _: view_play_user_game(norm, is_preview=is_preview, on_back=on_back)),
                    ft.Button("Gamepass Al", icon=ft.Icons.WORKSPACE_PREMIUM, on_click=open_ingame_pass_store),
                ], alignment=ft.MainAxisAlignment.CENTER, wrap=True),
                ft.OutlinedButton("Çıkış", width=280, on_click=exit_game),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )
        render_board()

    def view_game_lobby(game_data: dict, on_back=None):
        page.clean()
        user = refresh_user()
        norm = normalize_game_payload(game_data)
        if not norm.get("game_id") and game_data.get("game_id"):
            norm["game_id"] = game_data["game_id"]
        norm["owner_username"] = game_data.get("owner_username", norm.get("author", ""))
        gid = norm.get("game_id", "")
        is_compat = is_kb_version_compatible(norm.get("min_kb_version", "0.3.0"), APP_VERSION)
        owned_ids = fetch_owned_gamepasses(user["username"], gid) if gid else set()

        gp_col = ft.Column([], spacing=6)
        if not norm["gamepasses"]:
            gp_col.controls.append(ft.Text("Bu oyunda Gamepass bulunmuyor.", size=12, color=ft.Colors.GREY_400))
        else:
            for gp in norm["gamepasses"]:
                has_it = str(gp.get("pass_id")) in owned_ids
                eff_txt = GAMEPASS_EFFECTS.get(gp.get("effect", ""), gp.get("effect", ""))
                gp_col.controls.append(
                    ft.Container(
                        content=ft.Row([
                            ft.Column([
                                ft.Text(gp["name"], weight=ft.FontWeight.BOLD, size=14),
                                ft.Text(f"{eff_txt} • {gp.get('description', '')}", size=11, color=ft.Colors.GREY_300),
                            ], expand=True, spacing=2),
                            ft.Button(
                                "Sahipsin ✓" if has_it else f"Al ({float(gp['price']):.1f} KC)",
                                disabled=has_it,
                                on_click=lambda _, item=gp: buy_gamepass_flow(norm, item, on_bought=lambda: view_game_lobby(norm, on_back=on_back)),
                            ),
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                        padding=8,
                        border_radius=8,
                        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    )
                )

        back_cb = on_back or (lambda: view_installed_games())
        page.add(
            ft.Column([
                ft.Text(norm["title"], size=24, weight=ft.FontWeight.BOLD),
                ft.Text(f"Sürüm: v{norm['version']} • Yapımcı: {norm['author']}", size=13, color=ft.Colors.AMBER),
                ft.Text(f"Oyun ID: {gid or 'Yerel (.kbg)'} • Uyumlu KB: {norm['min_kb_version']}+", size=12, color=ft.Colors.CYAN_300),
                ft.Container(
                    content=ft.Text(norm["description"] or "Açıklama yok.", size=13),
                    width=340,
                    padding=10,
                    border_radius=8,
                    bgcolor=ft.Colors.BLUE_GREY_900,
                ),
                ft.Text(
                    f"⚠️ Uyarı: Bu oyun KağanBank {norm['min_kb_version']} veya üstü için yapılmıştır!" if not is_compat else "✅ KağanBank sürümünüzle uyumlu",
                    size=12,
                    color=ft.Colors.RED_400 if not is_compat else ft.Colors.GREEN_400,
                ),
                ft.Button(
                    "Oyunu Başlat",
                    icon=ft.Icons.PLAY_ARROW,
                    width=280,
                    height=46,
                    disabled=not is_compat,
                    on_click=lambda _: view_play_user_game(norm, is_preview=False, on_back=lambda: view_game_lobby(norm, on_back=on_back)),
                ),
                ft.Button("Oyunu Dışa Aktar (.kbg)", icon=ft.Icons.DOWNLOAD, width=280, on_click=lambda _: export_game_kbg(norm)),
                ft.OutlinedButton(
                    "Liderlik Tablosu (Skorlar)",
                    icon=ft.Icons.LEADERBOARD,
                    width=280,
                    on_click=lambda _: view_leaderboard("games", game_filter=gid or f"local:{norm['title']}", on_back=lambda: view_game_lobby(norm, on_back=on_back)),
                ),
                ft.Text("Gamepass Mağazası", size=18, weight=ft.FontWeight.BOLD),
                ft.Container(content=gp_col, width=350, padding=6),
                ft.OutlinedButton("Geri", width=280, on_click=lambda _: back_cb()),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_game_builder(existing_game: dict = None, on_back=None):
        page.clean()
        user = refresh_user()
        is_update = bool(existing_game and existing_game.get("game_id"))
        base = normalize_game_payload(existing_game) if existing_game else normalize_game_payload({
            "title": "",
            "version": "1.0.0",
            "author": user["username"],
            "description": "",
            "min_kb_version": APP_VERSION,
        })
        grid_matrix = [list(r) for r in base["grid"]]
        passes_list = [dict(gp) for gp in base.get("gamepasses", [])]
        selected_brush = ["#"]

        title_tf = ft.TextField(label="Oyun Adı", value="" if not existing_game else base["title"], width=320)
        ver_tf = ft.TextField(label="Oyun Sürümü", value=base["version"], width=155)
        author_tf = ft.TextField(label="Yapımcı", value=base["author"], width=155)
        desc_tf = ft.TextField(label="Oyun Açıklaması", value=base["description"], multiline=True, min_lines=2, max_lines=3, width=320)
        compat_dd = ft.Dropdown(
            label="Uyumlu KağanBank Sürümü",
            value=base["min_kb_version"] if base["min_kb_version"] in ("0.3.0", "0.2.0", "Tüm Sürümler") else "0.3.0",
            options=[
                ft.dropdown.Option("0.3.0", "KağanBank 0.3.0+"),
                ft.dropdown.Option("0.2.0", "KağanBank 0.2.0+"),
                ft.dropdown.Option("Tüm Sürümler", "Tüm KağanBank Sürümleri"),
            ],
            width=320,
        )
        mode_dd = ft.Dropdown(
            label="Kazanma Koşulu (2D Mod)",
            value=base["mode"],
            options=[
                ft.dropdown.Option("collect", "Tüm Altınları Topla"),
                ft.dropdown.Option("reach_goal", "Bitiş Bayrağına Ulaş"),
                ft.dropdown.Option("both", "Altınları Topla + Bayrağa Ulaş"),
            ],
            width=320,
        )
        bg_dd = ft.Dropdown(
            label="Arka Plan Teması",
            value=base["bg_theme"],
            options=[ft.dropdown.Option(k, v[0]) for k, v in GAME_BG_THEMES.items()],
            width=155,
        )
        hero_dd = ft.Dropdown(
            label="Karakter Simgesi",
            value=base["hero_icon"],
            options=[ft.dropdown.Option(k, v[0]) for k, v in GAME_HERO_ICONS.items()],
            width=155,
        )
        reward_dd = ft.Dropdown(
            label="Kazanma Ödülü (KC)",
            value=str(int(base["reward_kc"])) if float(base["reward_kc"]).is_integer() else "1",
            options=[ft.dropdown.Option(str(x), f"+{x} KC") for x in (0, 1, 2, 3, 5)],
            width=320,
        )

        grid_col = ft.Column([], spacing=2, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        gp_preview_col = ft.Column([], spacing=4)
        brush_lbl = ft.Text("Seçili Fırça: Duvar (#)", size=12, color=ft.Colors.AMBER)

        brush_meta = [
            ("P", "Oyuncu 🧑", "#1D4ED8"),
            ("#", "Duvar 🧱", "#334155"),
            ("C", "Altın 🪙", "#854D0E"),
            ("E", "Düşman 👾", "#991B1B"),
            ("X", "Tuzak 🔥", "#7F1D1D"),
            ("G", "Bitiş 🏁", "#14532D"),
            ("V", "VIP 💎", "#581C87"),
            (".", "Sil ⬜", "#1E293B"),
        ]

        def render_editor_grid():
            grid_col.controls.clear()
            tile_map = {
                "P": ("🧑", "#1D4ED8"),
                "#": ("🧱", "#334155"),
                "C": ("🪙", "#854D0E"),
                "E": ("👾", "#991B1B"),
                "X": ("🔥", "#7F1D1D"),
                "G": ("🏁", "#14532D"),
                "V": ("💎", "#581C87"),
                ".": ("", "#0F172A"),
            }
            for r in range(8):
                row_items = []
                for c in range(8):
                    ch = grid_matrix[r][c]
                    sym, clr = tile_map.get(ch, ("", "#0F172A"))
                    def paint_cell(_, rr=r, cc=c):
                        b = selected_brush[0]
                        if b == "P":
                            for xr in range(8):
                                for xc in range(8):
                                    if grid_matrix[xr][xc] == "P":
                                        grid_matrix[xr][xc] = "."
                        grid_matrix[rr][cc] = b
                        render_editor_grid()
                    row_items.append(
                        ft.Container(
                            content=ft.Text(sym, size=14),
                            width=35,
                            height=35,
                            bgcolor=clr,
                            border=ft.Border.all(1, ft.Colors.GREY_700),
                            border_radius=4,
                            alignment=ft.Alignment.CENTER,
                            on_click=paint_cell,
                        )
                    )
                grid_col.controls.append(ft.Row(row_items, spacing=2, alignment=ft.MainAxisAlignment.CENTER))
            page.update()

        def render_gp_list():
            gp_preview_col.controls.clear()
            if not passes_list:
                gp_preview_col.controls.append(ft.Text("Henüz Gamepass eklenmedi.", size=12, color=ft.Colors.GREY_400))
            for idx, gp in enumerate(passes_list):
                eff_txt = GAMEPASS_EFFECTS.get(gp.get("effect", ""), gp.get("effect", ""))
                def del_gp(_, i=idx):
                    passes_list.pop(i)
                    render_gp_list()
                gp_preview_col.controls.append(
                    ft.Row([
                        ft.Text(f"• {gp['name']} ({float(gp['price']):.1f} KC) - {eff_txt}", size=12, expand=True),
                        ft.IconButton(icon=ft.Icons.DELETE, icon_color=ft.Colors.RED_400, on_click=del_gp),
                    ])
                )
            page.update()

        def open_add_gp_dialog(_):
            gn = ft.TextField(label="Gamepass Adı (Örn: Kalkan)")
            gd = ft.TextField(label="Açıklama")
            gprice = ft.TextField(label="Fiyat (KC)", keyboard_type=ft.KeyboardType.NUMBER, value="15")
            geff = ft.Dropdown(
                label="Oyun İçi Etki",
                value="shield",
                options=[ft.dropdown.Option(k, v) for k, v in GAMEPASS_EFFECTS.items()],
            )
            def add_gp(_):
                if not (gn.value or "").strip():
                    show_snack("Gamepass adı boş olamaz!")
                    return
                try:
                    pv = float(str(gprice.value).strip().replace(",", "."))
                except (ValueError, TypeError):
                    show_snack("Geçerli fiyat girin!")
                    return
                if not math.isfinite(pv) or pv <= 0:
                    show_snack("Fiyat 0'dan büyük olmalı!")
                    return
                passes_list.append({
                    "pass_id": "".join(random.choices(string.ascii_lowercase + string.digits, k=8)),
                    "name": gn.value.strip(),
                    "description": (gd.value or "").strip(),
                    "price": round(pv, 2),
                    "effect": geff.value,
                })
                page.pop_dialog()
                render_gp_list()
            dlg = ft.AlertDialog(
                title=ft.Text("Gamepass Ekle"),
                content=ft.Column([gn, gd, gprice, geff], tight=True),
                actions=[
                    ft.TextButton("İptal", on_click=lambda _: page.pop_dialog()),
                    ft.Button("Ekle", on_click=add_gp),
                ],
            )
            page.show_dialog(dlg)

        def collect_draft(require_title: bool = True) -> dict | None:
            t = (title_tf.value or "").strip()
            if require_title and not t:
                show_snack("Oyun adı girmelisiniz!")
                return None
            has_hero = any("P" in row for row in grid_matrix)
            if not has_hero:
                grid_matrix[0][0] = "P"
            draft = normalize_game_payload({
                "game_id": base.get("game_id", ""),
                "title": t or "Taslak Oyun",
                "version": (ver_tf.value or "1.0.0").strip(),
                "author": (author_tf.value or user["username"]).strip(),
                "description": (desc_tf.value or "").strip(),
                "min_kb_version": compat_dd.value or APP_VERSION,
                "mode": mode_dd.value or "collect",
                "bg_theme": bg_dd.value or "space",
                "hero_icon": hero_dd.value or "knight",
                "reward_kc": float(reward_dd.value or "1"),
                "grid": ["".join(r) for r in grid_matrix],
                "gamepasses": passes_list,
            })
            if existing_game and existing_game.get("row_id") is not None:
                draft["row_id"] = existing_game["row_id"]
            draft["owner_username"] = user["username"]
            return draft

        def publish_game(_):
            draft = collect_draft(require_title=True)
            if not draft:
                return
            saved = save_or_update_published_game(user["username"], draft, row_id=draft.get("row_id"))
            msg = (
                f"'{saved['title']}' güncellendi! (ID: {saved['game_id']}, v{saved['version']})"
                if is_update
                else f"Oyununuz yayınlandı! 9 Haneli Oyun ID: {saved['game_id']}"
            )
            dlg = ft.AlertDialog(
                title=ft.Text("Yayınlama Başarılı"),
                content=ft.Text(f"{msg}\n\nArkadaşlarınız bu 9 haneli ID ile veya .kbg dosyasını içe aktararak oyunu oynayabilir!"),
                actions=[ft.Button("Tamam", on_click=lambda _: (page.pop_dialog(), view_my_games()))],
            )
            page.show_dialog(dlg)

        def export_draft(_):
            draft = collect_draft(require_title=True)
            if not draft:
                return
            export_game_kbg(draft)

        def test_draft(_):
            draft = collect_draft(require_title=False)
            if not draft:
                return
            view_play_user_game(draft, is_preview=True, on_back=lambda: view_game_builder(draft, on_back=on_back))

        palette_btns = []
        for code, label, _clr in brush_meta:
            def pick_brush(_, cd=code, lb=label):
                selected_brush[0] = cd
                brush_lbl.value = f"Seçili Fırça: {lb}"
                page.update()
            palette_btns.append(ft.OutlinedButton(label, on_click=pick_brush))

        back_cb = on_back or (lambda: view_games_menu())
        page.add(
            ft.Column([
                ft.Text("Oyun Güncelle" if is_update else "2D Oyun Oluşturucu (Kodsuz)", size=22, weight=ft.FontWeight.BOLD),
                ft.Text(f"Yayın ID: {base['game_id']}", color=ft.Colors.AMBER) if is_update else ft.Text("Bloklara tıklayarak kendi 2D oyununu tasarla!", size=12, color=ft.Colors.GREY_400),
                title_tf,
                ft.Row([ver_tf, author_tf], alignment=ft.MainAxisAlignment.CENTER),
                desc_tf,
                compat_dd,
                mode_dd,
                ft.Row([bg_dd, hero_dd], alignment=ft.MainAxisAlignment.CENTER),
                reward_dd,
                ft.Divider(),
                ft.Text("2D Harita Tasarımcısı (8x8)", size=16, weight=ft.FontWeight.BOLD),
                brush_lbl,
                ft.Row(palette_btns, wrap=True, alignment=ft.MainAxisAlignment.CENTER, width=350),
                ft.Container(content=grid_col, padding=6, border=ft.Border.all(1, ft.Colors.GREY_800), border_radius=8),
                ft.Divider(),
                ft.Row([
                    ft.Text("Gamepassler (KC)", size=16, weight=ft.FontWeight.BOLD),
                    ft.Button("+ Gamepass Ekle", on_click=open_add_gp_dialog),
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, width=330),
                ft.Container(content=gp_preview_col, width=330),
                ft.Divider(),
                ft.Button("Oyunu Test Et", icon=ft.Icons.PLAY_CIRCLE, width=300, on_click=test_draft),
                ft.Button(
                    "Güncellemeyi Yayınla" if is_update else "Yayınla (9 Haneli ID)",
                    icon=ft.Icons.CLOUD_UPLOAD,
                    width=300,
                    bgcolor=ft.Colors.GREEN_700,
                    on_click=publish_game,
                ),
                ft.Button("Oyunu Dışa Aktar (.kbg)", icon=ft.Icons.SAVE_ALT, width=300, on_click=export_draft),
                ft.OutlinedButton("Geri", width=300, on_click=lambda _: back_cb()),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )
        render_editor_grid()
        render_gp_list()

    def view_my_games():
        page.clean()
        user = refresh_user()
        my_games = fetch_my_published_games(user["username"])
        list_col = ft.Column([], spacing=10, scroll=ft.ScrollMode.AUTO, height=400)

        if not my_games:
            list_col.controls.append(ft.Text("Henüz yayınladığınız bir oyun yok. 'Oyun Oluştur' ile hemen yapın!", color=ft.Colors.GREY_400))
        else:
            for g in my_games:
                list_col.controls.append(
                    ft.Container(
                        content=ft.Column([
                            ft.Text(f"{g['title']} (v{g['version']})", size=16, weight=ft.FontWeight.BOLD),
                            ft.Text(f"9 Haneli ID: {g['game_id']} • Uyumlu KB: {g['min_kb_version']}+", size=12, color=ft.Colors.AMBER),
                            ft.Text(g.get("description") or "Açıklama yok.", size=12, color=ft.Colors.GREY_300),
                            ft.Row([
                                ft.Button("Oyna", on_click=lambda _, item=g: view_game_lobby(item, on_back=view_my_games)),
                                ft.Button("Güncelleme getir", bgcolor=ft.Colors.INDIGO_700, on_click=lambda _, item=g: view_game_builder(existing_game=item, on_back=view_my_games)),
                                ft.OutlinedButton("Dışa Aktar", on_click=lambda _, item=g: export_game_kbg(item)),
                            ], wrap=True),
                        ], spacing=4),
                        padding=10,
                        border_radius=8,
                        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    )
                )

        page.add(
            ft.Column([
                ft.Text("Oyunlarım", size=24, weight=ft.FontWeight.BOLD),
                ft.Container(content=list_col, width=360, padding=6),
                ft.OutlinedButton("Geri", width=280, on_click=lambda _: view_games_menu()),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_installed_games():
        page.clean()
        games = load_installed_kbg_games()
        games_dir, used_fallback = get_writable_games_dir()
        list_col = ft.Column([], spacing=10, scroll=ft.ScrollMode.AUTO, height=390)

        def delete_local(g_item):
            lp = g_item.get("_local_path")
            if lp and Path(lp).exists():
                Path(lp).unlink()
                show_snack("Oyun yüklü listeden kaldırıldı.", ft.Colors.ORANGE_600)
            view_installed_games()

        if not games:
            list_col.controls.append(ft.Text("Henüz içe aktarılmış .kbg oyunu yok.", color=ft.Colors.GREY_400))
        else:
            for g in games:
                compat_ok = is_kb_version_compatible(g.get("min_kb_version", "0.3.0"), APP_VERSION)
                list_col.controls.append(
                    ft.Container(
                        content=ft.Column([
                            ft.Text(f"{g['title']} (v{g['version']})", size=16, weight=ft.FontWeight.BOLD),
                            ft.Text(f"Yapımcı: {g['author']} • Uyumlu KB: {g['min_kb_version']}+", size=12, color=ft.Colors.AMBER),
                            ft.Text(g.get("description") or "", size=12, color=ft.Colors.GREY_300),
                            ft.Row([
                                ft.Button("Oyna", disabled=not compat_ok, on_click=lambda _, item=g: view_game_lobby(item, on_back=view_installed_games)),
                                ft.OutlinedButton("Sil", on_click=lambda _, item=g: delete_local(item)),
                            ]),
                        ], spacing=4),
                        padding=10,
                        border_radius=8,
                        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    )
                )

        page.add(
            ft.Column([
                ft.Text("Yüklü Oyun Listem", size=24, weight=ft.FontWeight.BOLD),
                ft.Text(f"Klasör: {games_dir}" + (" (Yerel)" if used_fallback else ""), size=11, color=ft.Colors.GREY_400),
                ft.Container(content=list_col, width=360, padding=6),
                ft.OutlinedButton("Geri", width=280, on_click=lambda _: view_games_menu()),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_import_game():
        page.clean()
        path_tf = ft.TextField(label="Veya .kbg Dosya Yolunu Girin", width=320)
        id_tf = ft.TextField(label="9 Haneli Oyun ID ile İndir / Yükle", width=320, keyboard_type=ft.KeyboardType.NUMBER)

        async def pick_kbg_file(_):
            try:
                files = await file_picker.pick_files(
                    dialog_title=".kbg Oyun Dosyası Seç",
                    file_type=ft.FilePickerFileType.CUSTOM,
                    allowed_extensions=["kbg"],
                    with_data=True,
                )
            except Exception as exc:
                show_snack(f"Dosya seçici açılamadı: {exc}")
                return
            if not files:
                return
            f = files[0]
            raw = getattr(f, "bytes", None)
            if not raw and getattr(f, "path", None):
                raw = Path(f.path).read_bytes()
            if not raw:
                show_snack("Seçilen dosya okunamadı!")
                return
            import_kbg_bytes(raw, on_success=lambda _: view_installed_games())

        def import_from_path(_):
            p_str = (path_tf.value or "").strip().strip('"')
            if not p_str:
                show_snack("Dosya yolu girin!")
                return
            p = Path(p_str)
            if not p.exists() or not p.is_file():
                show_snack("Belirtilen .kbg dosyası bulunamadı!")
                return
            import_kbg_bytes(p.read_bytes(), on_success=lambda _: view_installed_games())

        def import_by_id(_):
            gid = (id_tf.value or "").strip()
            if len(gid) != 9 or not gid.isdigit():
                show_snack("Lütfen geçerli 9 haneli sayısal oyun ID girin!")
                return
            g = fetch_published_game_by_id(gid)
            if not g:
                show_snack("Bu 9 haneli ID ile yayınlanmış bir oyun bulunamadı!")
                return
            if not is_kb_version_compatible(g.get("min_kb_version", "0.3.0"), APP_VERSION):
                show_snack(f"Uyumsuz sürüm! Gereken KağanBank: {g['min_kb_version']}")
                return
            out_path, _ = save_kbg_to_games_dir(g)
            show_snack(f"'{g['title']}' yüklü oyun listene eklendi: {out_path}", ft.Colors.GREEN_600)
            view_installed_games()

        page.add(
            ft.Column([
                ft.Text("Oyun İçe Aktar (.kbg)", size=24, weight=ft.FontWeight.BOLD),
                ft.Button(".kbg Dosyası Seç", icon=ft.Icons.UPLOAD_FILE, width=300, height=48, on_click=pick_kbg_file),
                path_tf,
                ft.OutlinedButton("Yoldan İçe Aktar", width=300, on_click=import_from_path),
                ft.Divider(),
                id_tf,
                ft.Button("9 Haneli ID ile Yükle ve Aç", icon=ft.Icons.CLOUD_DOWNLOAD, width=300, on_click=import_by_id),
                ft.OutlinedButton("Geri", width=300, on_click=lambda _: view_games_menu()),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_lookup_online_game():
        page.clean()
        id_tf = ft.TextField(label="9 Haneli Oyun ID", keyboard_type=ft.KeyboardType.NUMBER, width=300)

        def find_and_open(_):
            gid = (id_tf.value or "").strip()
            if len(gid) != 9 or not gid.isdigit():
                show_snack("Lütfen geçerli 9 haneli bir ID girin!")
                return
            g = fetch_published_game_by_id(gid)
            if not g:
                show_snack("Bu ID'ye sahip oyun bulunamadı!")
                return
            view_game_lobby(g, on_back=view_games_menu)

        pub_games = fetch_published_games()[:10]
        recent_col = ft.Column([], spacing=6, height=260, scroll=ft.ScrollMode.AUTO)
        for g in pub_games:
            recent_col.controls.append(
                ft.ListTile(
                    title=ft.Text(f"{g['title']} (v{g['version']})"),
                    subtitle=ft.Text(f"ID: {g['game_id']} • Yapımcı: {g['author']}"),
                    trailing=ft.Icon(ft.Icons.PLAY_ARROW),
                    on_click=lambda _, item=g: view_game_lobby(item, on_back=view_lookup_online_game),
                )
            )

        page.add(
            ft.Column([
                ft.Text("9 Haneli ID ile Oyun Bul", size=22, weight=ft.FontWeight.BOLD),
                id_tf,
                ft.Button("Oyuna Git", icon=ft.Icons.SEARCH, width=280, on_click=find_and_open),
                ft.Text("Son Yayınlanan Oyunlar", size=15, weight=ft.FontWeight.BOLD),
                ft.Container(content=recent_col, width=350, padding=4),
                ft.OutlinedButton("Geri", width=280, on_click=lambda _: view_games_menu()),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_leaderboard(initial_tab: str = "money", game_filter: str = "all", on_back=None):
        page.clean()
        user = refresh_user()
        active_tab = [initial_tab if initial_tab in ("money", "ranks", "games") else "money"]
        sel_game = [game_filter or "all"]
        list_col = ft.Column([], spacing=8, height=400, scroll=ft.ScrollMode.AUTO)

        game_filter_dd = ft.Dropdown(
            label="Oyun Seçimi",
            value="all",
            options=[ft.dropdown.Option("all", "Tüm Oyunlar (Toplam Skor)")],
            width=330,
            visible=False,
        )

        def medal_for(pos: int) -> str:
            return {1: "🥇", 2: "🥈", 3: "🥉"}.get(pos, f"{pos}.")

        def render_board():
            data = fetch_leaderboard_data()
            catalog = data["games_catalog"]
            opts = [ft.dropdown.Option("all", "Tüm Oyunlar (Toplam Skor)")]
            for gid_k, gtitle_v in catalog:
                opts.append(ft.dropdown.Option(gid_k, gtitle_v))
            game_filter_dd.options = opts
            valid_keys = {o.key for o in opts}
            if sel_game[0] not in valid_keys:
                sel_game[0] = "all"
            game_filter_dd.value = sel_game[0]
            game_filter_dd.visible = (active_tab[0] == "games")

            list_col.controls.clear()
            rows_to_render = []

            if active_tab[0] == "money":
                for idx, item in enumerate(data["money"], 1):
                    rows_to_render.append((
                        idx,
                        item["username"],
                        f"Rütbe: {item['rank']} • No: {item.get('customer_id', '-')}",
                        f"{item['total_balance']:,.2f} KC",
                    ))
            elif active_tab[0] == "ranks":
                for idx, item in enumerate(data["ranks"], 1):
                    rows_to_render.append((
                        idx,
                        item["username"],
                        f"Görev: {item['total_duty_count']} • {item['total_balance']:,.2f} KC",
                        item["rank"],
                    ))
            else:
                if sel_game[0] == "all":
                    totals = {}
                    games_cnt = {}
                    for s in data["raw_scores"]:
                        u = s["username"]
                        totals[u] = totals.get(u, 0) + s["score"]
                        games_cnt[u] = games_cnt.get(u, 0) + 1
                    ordered = sorted(totals.items(), key=lambda x: (-x[1], x[0].lower()))
                    for idx, (uname, tot) in enumerate(ordered, 1):
                        rows_to_render.append((
                            idx,
                            uname,
                            f"{games_cnt.get(uname, 0)} oyunda rekor",
                            f"{tot} Puan",
                        ))
                else:
                    filtered = [s for s in data["raw_scores"] if s["game_id"] == sel_game[0]]
                    filtered.sort(key=lambda x: (-x["score"], x["username"].lower()))
                    for idx, s in enumerate(filtered, 1):
                        rows_to_render.append((
                            idx,
                            s["username"],
                            f"{s['game_title']} • {s.get('updated_at', '')}",
                            f"{s['score']} Puan",
                        ))

            if not rows_to_render:
                list_col.controls.append(
                    ft.Container(
                        content=ft.Text("Henüz sıralama verisi bulunmuyor.", color=ft.Colors.GREY_400),
                        padding=20,
                        alignment=ft.Alignment.CENTER,
                    )
                )
            else:
                for idx, uname, sub_txt, right_txt in rows_to_render:
                    is_me = (uname == user["username"])
                    list_col.controls.append(
                        ft.Container(
                            content=ft.Row([
                                ft.Text(medal_for(idx), size=16, weight=ft.FontWeight.BOLD, width=36),
                                ft.Column([
                                    ft.Text(f"{uname} (Siz)" if is_me else uname, size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.AMBER if is_me else ft.Colors.WHITE),
                                    ft.Text(sub_txt, size=11, color=ft.Colors.GREY_400),
                                ], expand=True, spacing=2),
                                ft.Text(right_txt, size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.CYAN_300),
                            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            padding=10,
                            border_radius=8,
                            border=ft.Border.all(1, ft.Colors.AMBER if is_me else ft.Colors.GREY_800),
                            bgcolor=ft.Colors.BLUE_GREY_900 if is_me else ft.Colors.SURFACE_CONTAINER_HIGHEST,
                        )
                    )
            page.update()

        def switch_tab(tname: str):
            active_tab[0] = tname
            render_board()

        def on_game_filter_change(_):
            sel_game[0] = game_filter_dd.value or "all"
            render_board()

        game_filter_dd.on_select = on_game_filter_change
        back_cb = on_back or view_operations

        page.add(
            ft.Column([
                ft.Text("🏆 Liderlik Tablosu", size=24, weight=ft.FontWeight.BOLD),
                ft.Row([
                    ft.Button("Para (KC)", on_click=lambda _: switch_tab("money")),
                    ft.Button("Rütbeler", on_click=lambda _: switch_tab("ranks")),
                    ft.Button("Oyun Skorları", on_click=lambda _: switch_tab("games")),
                ], alignment=ft.MainAxisAlignment.CENTER, wrap=True),
                game_filter_dd,
                ft.OutlinedButton("Yenile", icon=ft.Icons.REFRESH, on_click=lambda _: render_board()),
                ft.Container(content=list_col, width=360, padding=6),
                ft.OutlinedButton("Geri", width=280, on_click=lambda _: back_cb()),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )
        render_board()

    def view_games_menu():
        page.clean()
        page.add(
            ft.Column([
                ft.Button("Oyun Oluştur", icon=ft.Icons.BUILD, width=310, height=46, bgcolor=ft.Colors.GREEN_800, on_click=lambda _: view_game_builder()),
                ft.Button("Oyunlarım", icon=ft.Icons.FOLDER_SPECIAL, width=310, height=46, on_click=lambda _: view_my_games()),
                ft.Button("Yüklü oyun listem", icon=ft.Icons.SPORTS_ESPORTS, width=310, height=46, on_click=lambda _: view_installed_games()),
                ft.Button("İçe Aktar", icon=ft.Icons.FILE_UPLOAD, width=310, height=46, on_click=lambda _: view_import_game()),
                ft.OutlinedButton("9 Haneli ID ile Oyun Bul", icon=ft.Icons.NUMBERS, width=310, on_click=lambda _: view_lookup_online_game()),
                ft.Button("🏆 Liderlik Tablosu", icon=ft.Icons.LEADERBOARD, width=310, bgcolor=ft.Colors.INDIGO_800, on_click=lambda _: view_leaderboard("games", on_back=view_games_menu)),
                ft.Divider(),
                ft.Text("Oyunlar ve Nöbet Sistemi", size=20, weight=ft.FontWeight.BOLD),
                ft.Button("📋 Nöbetçi Görev Listesi (+2 KC/Görev)", icon=ft.Icons.ASSIGNMENT_TURNED_IN,
                          width=310, height=50, bgcolor=ft.Colors.AMBER_900,
                          on_click=lambda _: view_duty_game()),
                ft.Button("1. Hızlı Matematik Yarışı", width=310, on_click=lambda _: view_game_math()),
                ft.Button("2. Kelime Tahmin (Adam Asmaca)", width=310, on_click=lambda _: view_game_word()),
                ft.Button("3. Başkent Bilmece", width=310, on_click=lambda _: view_game_capital()),
                ft.Button("4. Hafıza Sayı Dizisi", width=310, on_click=lambda _: view_game_memory()),
                ft.Button("5. Yazım Yanlışı Avı (TDK)", width=310, on_click=lambda _: view_game_spelling()),
                ft.OutlinedButton("Geri", width=310, on_click=lambda _: view_operations())
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_duty_game():
        page.clean()
        user = refresh_user()
        today_str = datetime.now().strftime("%Y-%m-%d")

        def open_add_duty(_):
            desc_field = ft.TextField(label="Yapılan Görev Açıklaması")
            def save_duty(e):
                if not desc_field.value.strip():
                    show_snack("Görev açıklaması boş olamaz!")
                    return
                sb_request("duty_logs", "POST", {
                    "username": user["username"],
                    "date_str": today_str,
                    "description": desc_field.value.strip()
                })
                update_user_db({
                    "total_duty_count": user["total_duty_count"] + 1,
                    "balance": user["balance"] + 2.0
                })
                if state.get("card"):
                    log_card_tx(user["username"], get_card_key(state["card"]), "in", 2.0, "Nöbet Görevi Ödülü", desc_field.value.strip()[:60])
                page.pop_dialog()
                show_snack("Görev eklendi! +2 KC kazandın.", ft.Colors.GREEN_600)
                view_duty_game()

            dlg = ft.AlertDialog(
                title=ft.Text("Yeni Görev Ekle"),
                content=desc_field,
                actions=[
                    ft.TextButton("İptal", on_click=lambda _: page.pop_dialog()),
                    ft.Button("Ekle", on_click=save_duty)
                ]
            )
            page.show_dialog(dlg)

        def open_cancel_duty(_):
            q_u = urllib.parse.quote(user["username"])
            todays_duties = sb_request(f"duty_logs?username=eq.{q_u}&date_str=eq.{today_str}")
            if not isinstance(todays_duties, list) or len(todays_duties) == 0:
                show_snack("Bugün eklenmiş iptal edilecek görev yok!")
                return

            def remove_item(duty_id):
                sb_request(f"duty_logs?id=eq.{duty_id}", "DELETE")
                update_user_db({
                    "total_duty_count": max(0, user["total_duty_count"] - 1),
                    "balance": max(0.0, user["balance"] - 2.0)
                })
                if state.get("card"):
                    log_card_tx(user["username"], get_card_key(state["card"]), "out", 2.0, "Görev İptal Kesintisi", today_str)
                page.pop_dialog()
                show_snack("Görev iptal edildi (-2 KC).", ft.Colors.ORANGE_600)
                view_duty_game()

            items = [
                ft.ListTile(title=ft.Text(d["description"]), trailing=ft.Icon(ft.Icons.DELETE, color=ft.Colors.RED),
                            on_click=lambda _, did=d["id"]: remove_item(did))
                for d in todays_duties
            ]
            dlg = ft.AlertDialog(title=ft.Text("Bugünkü Görevlerden İptal Et"), content=ft.Column(items, height=250, scroll=ft.ScrollMode.AUTO))
            page.show_dialog(dlg)

        def open_duty_history(_):
            date_input = ft.TextField(label="Tarih Girin (YYYY-AA-GG)", value=today_str)
            result_col = ft.Column(height=200, scroll=ft.ScrollMode.AUTO)

            def search_date(_):
                result_col.controls.clear()
                d_val = date_input.value.strip()
                if d_val in SYSTEM_LOG_MARKERS:
                    result_col.controls.append(ft.Text("Bu tarihte görev kaydı bulunamadı."))
                    page.update()
                    return
                q_u = urllib.parse.quote(user["username"])
                q_d = urllib.parse.quote(d_val)
                rows = sb_request(f"duty_logs?username=eq.{q_u}&date_str=eq.{q_d}")
                if not isinstance(rows, list) or len(rows) == 0:
                    result_col.controls.append(ft.Text("Bu tarihte görev kaydı bulunamadı."))
                else:
                    for idx, r in enumerate(rows, 1):
                        result_col.controls.append(ft.Text(f"{idx}. {r['description']}"))
                page.update()

            search_date(None)
            dlg = ft.AlertDialog(
                title=ft.Text("Görev Listesi"),
                content=ft.Column([date_input, ft.Button("Listele", on_click=search_date), result_col], height=320),
                actions=[ft.TextButton("Kapat", on_click=lambda _: page.pop_dialog())]
            )
            page.show_dialog(dlg)

        page.add(
            ft.Column([
                ft.Text("Nöbetçi Görev Listesi", size=24, weight=ft.FontWeight.BOLD),
                ft.Container(height=20),
                ft.Text("Yapılan Görev Sayısı", size=16, color=ft.Colors.GREY_400),
                ft.Text(str(user["total_duty_count"]), size=64, weight=ft.FontWeight.BOLD, color=ft.Colors.AMBER),
                ft.Text(f"Toplam Kazanılan: {user['total_duty_count'] * 2} KC", color=ft.Colors.GREEN_400),
                ft.Container(height=20),
                ft.Button("Yeni Görev Ekle", icon=ft.Icons.ADD, width=280, on_click=open_add_duty),
                ft.Button("Görev İptal", icon=ft.Icons.CANCEL, width=280, on_click=open_cancel_duty),
                ft.Button("Görev Listesi", icon=ft.Icons.HISTORY, width=280, on_click=open_duty_history),
                ft.OutlinedButton("Geri", width=280, on_click=lambda _: view_games_menu())
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )
    # -----------------------------------------------------------------
    # 5 EĞİTİCİ MİNİ OYUN & 12. HAKKINDA
    # -----------------------------------------------------------------
    def view_game_math():
        page.clean()
        user = refresh_user()
        a, b = random.randint(10, 50), random.randint(10, 50)
        ans_field = ft.TextField(label="Cevabınız", keyboard_type=ft.KeyboardType.NUMBER)

        def check(_):
            if ans_field.value.strip() == str(a + b):
                update_user_db({"balance": user["balance"] + 5.0})
                if state.get("card"):
                    log_card_tx(user["username"], get_card_key(state["card"]), "in", 5.0, "Mini Oyun: Hızlı Matematik")
                record_game_score(user["username"], "builtin_math", "Hızlı Matematik", 10, cumulative=True)
                show_snack("Doğru cevap! +5 KC kazandın!", ft.Colors.GREEN_600)
                view_game_math()
            else:
                show_snack("Yanlış cevap, tekrar dene!")

        page.add(
            ft.Column([
                ft.Text("Hızlı Matematik (+5 KC)", size=22, weight=ft.FontWeight.BOLD),
                ft.Text(f"{a} + {b} = ?", size=36, color=ft.Colors.AMBER),
                ans_field,
                ft.Button("Kontrol Et", width=250, on_click=check),
                ft.OutlinedButton("Geri", width=250, on_click=lambda _: view_games_menu())
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_game_word():
        page.clean()
        user = refresh_user()
        words = [("KÜTÜPHANE", "Okulda kitap okunan sessiz yer"), ("NÖBETÇİ", "Okul düzenini sağlayan görevli öğrenci"), ("DİSİPLİN", "Kurallara uyma düzeni")]
        word, hint = random.choice(words)
        guess_field = ft.TextField(label="Kelimeyi Tahmin Et")

        def check(_):
            if guess_field.value.strip().upper() == word:
                update_user_db({"balance": user["balance"] + 10.0})
                if state.get("card"):
                    log_card_tx(user["username"], get_card_key(state["card"]), "in", 10.0, "Mini Oyun: Kelime Tahmin")
                record_game_score(user["username"], "builtin_word", "Kelime Tahmin", 20, cumulative=True)
                show_snack("Tebrikler! +10 KC kazandın!", ft.Colors.GREEN_600)
                view_game_word()
            else:
                show_snack("Yanlış tahmin!")

        page.add(
            ft.Column([
                ft.Text("Kelime Tahmin (+10 KC)", size=22, weight=ft.FontWeight.BOLD),
                ft.Text(f"İpucu: {hint}", size=16, color=ft.Colors.CYAN_300),
                ft.Text(f"Harf Sayısı: {len(word)}", color=ft.Colors.AMBER),
                guess_field,
                ft.Button("Tahmin Et", width=250, on_click=check),
                ft.OutlinedButton("Geri", width=250, on_click=lambda _: view_games_menu())
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_game_capital():
        page.clean()
        user = refresh_user()
        questions = [("Japonya", "Tokyo", ["Seul", "Tokyo", "Pekin", "Bangkok"]),
                     ("İtalya", "Roma", ["Madrid", "Paris", "Roma", "Viyana"]),
                     ("Kanada", "Ottawa", ["Toronto", "Ottawa", "Montreal", "Vancouver"])]
        country, correct, options = random.choice(questions)

        def check(opt):
            if opt == correct:
                update_user_db({"balance": user["balance"] + 5.0})
                if state.get("card"):
                    log_card_tx(user["username"], get_card_key(state["card"]), "in", 5.0, "Mini Oyun: Başkent Bilmece")
                record_game_score(user["username"], "builtin_capital", "Başkent Bilmece", 10, cumulative=True)
                show_snack("Doğru! +5 KC kazandın!", ft.Colors.GREEN_600)
                view_game_capital()
            else:
                show_snack("Yanlış başkent!")

        btns = [ft.Button(o, width=250, on_click=lambda _, x=o: check(x)) for o in options]
        page.add(
            ft.Column([
                ft.Text("Başkent Bilmece (+5 KC)", size=22, weight=ft.FontWeight.BOLD),
                ft.Text(f"{country} ülkesinin başkenti neresidir?", size=18),
                *btns,
                ft.OutlinedButton("Geri", width=250, on_click=lambda _: view_games_menu())
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_game_memory():
        page.clean()
        user = refresh_user()
        secret_num = str(random.randint(10000, 99999))
        num_text = ft.Text(secret_num, size=36, weight=ft.FontWeight.BOLD, color=ft.Colors.AMBER)
        ans_field = ft.TextField(label="Sayıyı Yazın", visible=False)
        check_btn = ft.Button("Kontrol Et", visible=False)

        def hide_num(_):
            num_text.value = "*****"
            ans_field.visible = True
            check_btn.visible = True
            hide_btn.visible = False
            page.update()

        def check(_):
            if ans_field.value.strip() == secret_num:
                update_user_db({"balance": user["balance"] + 8.0})
                if state.get("card"):
                    log_card_tx(user["username"], get_card_key(state["card"]), "in", 8.0, "Mini Oyun: Hafıza Testi")
                record_game_score(user["username"], "builtin_memory", "Hafıza Testi", 15, cumulative=True)
                show_snack("Harika hafıza! +8 KC kazandın!", ft.Colors.GREEN_600)
                view_game_memory()
            else:
                show_snack(f"Yanlış! Sayı {secret_num} idi.")
                view_game_memory()

        hide_btn = ft.Button("Ezberledim, Gizle", on_click=hide_num)
        check_btn.on_click = check

        page.add(
            ft.Column([
                ft.Text("Hafıza Testi (+8 KC)", size=22, weight=ft.FontWeight.BOLD),
                ft.Text("Sayıyı aklında tut ve gizle tuşuna bas:"),
                num_text, hide_btn, ans_field, check_btn,
                ft.OutlinedButton("Geri", width=250, on_click=lambda _: view_games_menu())
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_game_spelling():
        page.clean()
        user = refresh_user()
        pairs = [("Herkes", "Herkez"), ("Yalnız", "Yanlız"), ("Şarj", "Şarz"), ("Sürpriz", "Süpriz")]
        correct, wrong = random.choice(pairs)
        choices = [correct, wrong]
        random.shuffle(choices)

        def check(choice):
            if choice == correct:
                update_user_db({"balance": user["balance"] + 5.0})
                if state.get("card"):
                    log_card_tx(user["username"], get_card_key(state["card"]), "in", 5.0, "Mini Oyun: Yazım Yanlışı Avı")
                record_game_score(user["username"], "builtin_spelling", "TDK Yazım Avı", 10, cumulative=True)
                show_snack("Doğru yazım! +5 KC kazandın!", ft.Colors.GREEN_600)
                view_game_spelling()
            else:
                show_snack("Yazım yanlışı yaptın!")

        page.add(
            ft.Column([
                ft.Text("TDK Yazım Yanlışı Avı (+5 KC)", size=22, weight=ft.FontWeight.BOLD),
                ft.Text("Hangisinin yazımı doğrudur?", size=16),
                ft.Button(choices[0], width=250, on_click=lambda _: check(choices[0])),
                ft.Button(choices[1], width=250, on_click=lambda _: check(choices[1])),
                ft.OutlinedButton("Geri", width=250, on_click=lambda _: view_games_menu())
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    def view_about():
        page.clean()
        about_text = (
            f"Sürüm: {APP_VERSION}\n\n"
            "KağanBank kesinlikle gerçek bir banka değildir,\n"
            "içinde geçen para birimler, döviz kurları, ve kazanılan paraların hiçbiri gerçek değildir!\n\n"
            "KağanBank sınıf ve okul nöbetçilerinin görevlerini yapması için ve öğrencilerin rekabete girip yarışması için yapılmış bir oyundur, banka değildir.\n"
            "Fikir: Mehmet Kağan Duran\n"
            "Tasarım: xJfTeam\n"
            "Kodlama: OyuncuGroup"
        )
        page.add(
            ft.Column([
                ft.Text("Hakkında", size=24, weight=ft.FontWeight.BOLD),
                ft.Container(
                    content=ft.Text(about_text, size=14),
                    padding=20, bgcolor=ft.Colors.BLUE_GREY_900, border_radius=12, width=340
                ),
                ft.OutlinedButton("Geri", width=280, on_click=lambda _: view_operations())
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )

    view_login()

ft.run(main)
