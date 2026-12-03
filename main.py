import flet as ft
import math
import random
import string
import json
import urllib.request
import urllib.parse
from pathlib import Path
import httpx
from datetime import datetime

# BURAYA SUPABASE PROJECT URL VE PUBLISHABLE KEY BİLGİLERİNİ YAPIŞTIR
SUPABASE_URL = "https://uulfqjsuucsmpdylvtsx.supabase.co"
SUPABASE_KEY = "sb_publishable_d83o5vo8dApvtodj7FVD9Q_9ZLkdLZf"
CARD_LINK_FILE = Path.home() / ".kaganbank_cards.json"
CARD_APP_MARKER = "__CARD_APP__"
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


def main(page: ft.Page):
    page.title = "KağanBank - Okul Nöbet Simülasyonu"
    page.theme_mode = ft.ThemeMode.DARK
    page.window_width = 420
    page.window_height = 780
    page.padding = 20
    page.scroll = ft.ScrollMode.AUTO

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

    def deduct_across_cards(amount: float, extra_user_fields: dict = None) -> bool:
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
        for acc in active:
            if remaining <= 1e-9:
                break
            take = min(remaining, acc["balance"])
            new_bal = max(0.0, round(acc["balance"] - take, 6))
            remaining -= take
            if acc["is_primary"]:
                primary_new_bal = new_bal
            else:
                acc["card"]["balance"] = new_bal
                update_card_app_payload(acc["card"])

        user_patch = dict(extra_user_fields or {})
        if primary_new_bal is not None:
            user_patch["balance"] = primary_new_bal
        if user_patch:
            update_user_db(user_patch)
        return True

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
        target_cid = ft.TextField(label="Kişinin Müşteri Numarası")
        amount_field = ft.TextField(label="Gönderilecek KağanCoin", keyboard_type=ft.KeyboardType.NUMBER)

        def send_money(_):
            user = refresh_user()
            cur_sel = state.get("selected_card") or {**state["card"], "is_primary": True, "option": "Ana Kart"}
            is_primary = bool(cur_sel.get("is_primary"))
            card_bal = float(user["balance"]) if is_primary else float(cur_sel.get("balance", 0.0) or 0.0)

            try:
                amt = float(str(amount_field.value).strip().replace(",", "."))
            except (ValueError, TypeError):
                show_snack("Geçerli bir miktar girin!")
                return

            if not math.isfinite(amt) or amt <= 0:
                show_snack("Miktar 0'dan büyük olmalı!")
                return
            if card_bal < amt:
                show_snack("Kartta yeterli KağanCoin yok!")
                return

            cid_q = urllib.parse.quote(target_cid.value.strip().upper())
            targets = sb_request(f"users?customer_id=eq.{cid_q}")
            if not isinstance(targets, list) or len(targets) == 0:
                show_snack("Bu müşteri numarasına ait kullanıcı bulunamadı!")
                return

            target_u = targets[0]
            if target_u["username"] == user["username"]:
                show_snack("Kendinize para gönderemezsiniz!")
                return

            if is_primary:
                update_user_db({"balance": user["balance"] - amt})
            else:
                cur_sel["balance"] = max(0.0, round(card_bal - amt, 6))
                update_card_app_payload(cur_sel)
            sb_request(f"users?username=eq.{urllib.parse.quote(target_u['username'])}", "PATCH", {
                "balance": target_u["balance"] + amt
            })
            show_snack(f"{target_u['username']} kişisine {amt} KC gönderildi!", ft.Colors.GREEN_600)
            view_card_menu()

        page.add(
            ft.Column([
                ft.Text("Para Transferi", size=24, weight=ft.FontWeight.BOLD),
                ft.Text(f"Gönderen Kart: {sel['card_no']}", size=13, color=ft.Colors.AMBER),
                target_cid, amount_field,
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

            deduct_across_cards(actual_pay, {"debt": rem_debt, "credit_limit": new_lim})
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
                deduct_across_cards(kc_cost, {db_col: user[db_col] + qty})
                show_snack(f"{qty} {curr} alındı (-{kc_cost:.2f} KC)", ft.Colors.GREEN_600)
            else:
                if user[db_col] < qty:
                    show_snack(f"Yetersiz {curr} bakiyesi!")
                    return
                update_user_db({"balance": user["balance"] + kc_cost, db_col: user[db_col] - qty})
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
            })
            show_snack(f"Tebrikler! Yeni rütbeniz: {rank_obj['name']}", ft.Colors.GREEN_600)
            view_market()

        rank_cards = []
        for r in RANKS[1:]:
            is_owned = (user["rank"] == r["name"])
            rank_cards.append(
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

        page.add(
            ft.Column([
                ft.Text("Rütbe Marketi", size=24, weight=ft.FontWeight.BOLD),
                ft.Text(f"Toplam Bakiyeniz: {total_bal:.2f} KC", color=ft.Colors.AMBER),
                ft.Column(rank_cards, height=450, scroll=ft.ScrollMode.AUTO),
                ft.OutlinedButton("Geri", width=280, on_click=lambda _: view_operations())
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )
    # -----------------------------------------------------------------
    # 11. OYUNLAR MENÜSÜ + NÖBETÇİ GÖREV LİSTESİ (SUPABASE)
    # -----------------------------------------------------------------
    def view_games_menu():
        page.clean()
        page.add(
            ft.Column([
                ft.Text("Oyunlar ve Nöbet Sistemi", size=22, weight=ft.FontWeight.BOLD),
                ft.Button("📋 Nöbetçi Görev Listesi (+2 KC/Görev)", icon=ft.Icons.ASSIGNMENT_TURNED_IN,
                          width=310, height=50, bgcolor=ft.Colors.AMBER_900,
                          on_click=lambda _: view_duty_game()),
                ft.Divider(),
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
                if d_val == CARD_APP_MARKER:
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
