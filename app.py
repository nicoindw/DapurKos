import base64
import hashlib
import hmac
import json
import math
import random
import secrets
import time
import urllib.parse
import uuid
from datetime import datetime, timedelta, timezone
from html import escape as esc
import gspread
from google.oauth2.service_account import Credentials
import pandas as pd
import requests
import streamlit as st

# ==========================================
# KONFIGURASI HALAMAN
# ==========================================
st.set_page_config(
    page_title="DapurKos.id — Ekosistem Catering Berlangganan",
    page_icon="🥗",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ==========================================
# KONEKSI & PENYIMPANAN PERMANEN GOOGLE SHEETS
# ==========================================
GSHEET_SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

SHEET_SCHEMAS = {
    "customers": [
        "email", "name", "phone", "password_hash", "provider",
        "address_label", "address_full", "lat", "lon", "payment_default", "diet_pref",
    ],
    "partners": [
        "id", "name", "owner", "email", "phone", "password_hash", "provider",
        "rating", "reviews_count", "halal", "img", "loc", "lat", "lon",
        "max_radius", "is_open", "desc", "badges", "balance_available",
        "balance_escrow", "bank_name", "bank_account",
    ],
    "menus": [
        "id", "partner_id", "name", "desc", "price", "img",
        "tags", "allergens", "cal", "protein", "carb", "fat", "available",
    ],
    "orders": [
        "order_id", "partner_id", "catering_name", "menu_id", "menu_name",
        "customer_email", "customer_name", "customer_phone", "address",
        "dest_lat", "dest_lon", "distance_km", "duration_days", "current_day",
        "delivery_slot", "start_date", "notes", "total", "payment_method",
        "payment_status", "status", "daily_status", "img", "pay_url", "last_advance",
    ],
    "reviews": ["id", "partner_id", "customer", "menu", "rating", "date", "text", "reply"],
    "payouts": ["partner_id", "date", "ref", "dest", "amount", "status"],
}


def is_gsheet_configured() -> bool:
    try:
        return bool(st.secrets.get("GSHEET_URL", "").strip()) and "gcp_service_account" in st.secrets
    except Exception:
        return False


def _ensure_worksheets(ss):
    """Pastikan semua tab ada & header lengkap (kolom baru ditambahkan di kanan). Dijalankan sekali per proses."""
    existing = {ws.title: ws for ws in ss.worksheets()}
    for name, headers in SHEET_SCHEMAS.items():
        ws = existing.get(name)
        if ws is None:
            ws = ss.add_worksheet(title=name, rows=1000, cols=len(headers))
            ws.update([headers], "A1", value_input_option="RAW")
            continue
        first = ws.row_values(1)
        if first != headers and (not first or headers[: len(first)] == first):
            if ws.col_count < len(headers):
                ws.add_cols(len(headers) - ws.col_count)
            ws.update([headers], "A1", value_input_option="RAW")


@st.cache_resource(ttl=3000, show_spinner=False)
def _open_spreadsheet():
    """Membuka spreadsheet SEKALI per proses (di-cache) — bukan di setiap interaksi."""
    sa_info = dict(st.secrets["gcp_service_account"])
    if "private_key" in sa_info and isinstance(sa_info["private_key"], str):
        sa_info["private_key"] = sa_info["private_key"].replace("\\n", "\n").strip()
    creds = Credentials.from_service_account_info(sa_info, scopes=GSHEET_SCOPES)
    client = gspread.authorize(creds)
    ss = client.open_by_url(st.secrets["GSHEET_URL"].strip())
    _ensure_worksheets(ss)
    return ss


@st.cache_resource(show_spinner=False)
def _ws_registry() -> dict:
    return {}


def get_gsheet_spreadsheet():
    """Mengambil spreadsheet (cached). Mengembalikan None bila belum dikonfigurasi / gagal."""
    if not is_gsheet_configured():
        st.session_state.gsheet_error = (
            "`GSHEET_URL` atau `[gcp_service_account]` belum diatur di Secrets Streamlit Cloud."
        )
        return None
    try:
        return _open_spreadsheet()
    except Exception as e:
        st.session_state.gsheet_error = f"Koneksi kredensial Google Sheets gagal ({type(e).__name__}): {e}"
        return None


def get_or_create_worksheet(ss, sheet_name: str):
    reg = _ws_registry()
    if sheet_name not in reg:
        reg[sheet_name] = ss.worksheet(sheet_name)
    return reg[sheet_name]


@st.cache_data(ttl=15, show_spinner=False)
def _fetch_all_records(_ss) -> dict:
    """Membaca SEMUA tab dengan 1 panggilan API. Semua nilai berupa teks (angka 0 di depan HP tidak hilang)."""
    names = list(SHEET_SCHEMAS.keys())
    res = _ss.values_batch_get(names)
    out = {}
    for name, vr in zip(names, res.get("valueRanges", [])):
        vals = vr.get("values", [])
        if not vals:
            out[name] = []
            continue
        header = vals[0]
        recs = []
        for row in vals[1:]:
            row = list(row) + [""] * (len(header) - len(row))
            recs.append(dict(zip(header, row)))
        out[name] = recs
    for name in names:
        out.setdefault(name, [])
    return out


def _parse_json_list(val) -> list:
    if isinstance(val, list):
        return val
    if not val or not str(val).strip():
        return []
    try:
        parsed = json.loads(str(val))
        return parsed if isinstance(parsed, list) else []
    except Exception:
        return []


def _parse_bool(val, default=True) -> bool:
    if isinstance(val, bool):
        return val
    s = str(val).strip().lower()
    if s in ("true", "1", "yes", "ya"):
        return True
    if s in ("false", "0", "no", "tidak"):
        return False
    return default


def _parse_float(val, default=0.0) -> float:
    try:
        return float(val)
    except Exception:
        return default


def _parse_int(val, default=0) -> int:
    try:
        return int(float(val))
    except Exception:
        return default


SHEET_KEYS = {
    "customers": "email", "partners": "id", "menus": "id",
    "orders": "order_id", "reviews": "id", "payouts": "ref",
}


def _serialize_row(item: dict, headers: list) -> list:
    row = []
    for col in headers:
        v = item.get(col, "")
        if isinstance(v, (list, dict)):
            row.append(json.dumps(v, ensure_ascii=False))
        elif isinstance(v, bool):
            row.append("TRUE" if v else "FALSE")
        elif v is None:
            row.append("")
        else:
            row.append(str(v))
    return row


def _snapshot_source(sheet_name: str) -> list:
    if sheet_name == "customers":
        return list(st.session_state.customers.values())
    if sheet_name == "partners":
        return list(st.session_state.partners.values())
    if sheet_name == "menus":
        out = []
        for p in st.session_state.partners.values():
            for m in p.get("menus", []):
                mc = dict(m)
                mc["partner_id"] = p["id"]
                out.append(mc)
        return out
    return list(getattr(st.session_state, sheet_name))


def _rebuild_snapshots():
    """Catat kondisi data saat terakhir dimuat. Penyimpanan hanya menulis baris yang BERUBAH dibanding snapshot ini."""
    snap = {}
    for sheet, headers in SHEET_SCHEMAS.items():
        ki = headers.index(SHEET_KEYS[sheet])
        snap[sheet] = {}
        for item in _snapshot_source(sheet):
            row = _serialize_row(item, headers)
            snap[sheet][row[ki]] = row
    st.session_state.db_snap = snap


def write_sheet_rows(sheet_name: str, dict_rows: list) -> bool:
    """Upsert per baris (tanpa ws.clear()). Hanya baris yang diubah sesi ini yang ditulis,
    sehingga data milik pengguna lain tidak tertimpa oleh salinan lama di sesi ini."""
    if not is_gsheet_configured():
        return False
    if not st.session_state.get("db_ok"):
        msg = (
            "Penyimpanan dibatalkan karena data terbaru belum berhasil dimuat dari Google Sheets "
            "(mencegah data tertimpa). Tekan 🔄 Sync lalu coba lagi."
        )
        st.session_state.gsheet_error = msg
        st.error(msg)
        return False
    ss = get_gsheet_spreadsheet()
    if ss is None:
        return False
    try:
        headers = SHEET_SCHEMAS[sheet_name]
        ki = headers.index(SHEET_KEYS[sheet_name])
        snap = st.session_state.db_snap.setdefault(sheet_name, {})
        changed = []
        for item in dict_rows:
            row = _serialize_row(item, headers)
            if row[ki] and snap.get(row[ki]) != row:
                changed.append(row)
        if not changed:
            return True

        ws = get_or_create_worksheet(ss, sheet_name)
        existing_keys = ws.col_values(ki + 1)
        index = {k: i + 1 for i, k in enumerate(existing_keys) if i > 0 and k}
        updates, appends = [], []
        for row in changed:
            pos = index.get(row[ki])
            if pos:
                updates.append({"range": f"{sheet_name}!A{pos}", "values": [row]})
            else:
                appends.append(row)
        if updates:
            ss.values_batch_update(body={"valueInputOption": "RAW", "data": updates})
        if appends:
            ws.append_rows(appends, value_input_option="RAW")
        for row in changed:
            snap[row[ki]] = row
        _fetch_all_records.clear()
        st.session_state.gsheet_error = ""
        return True
    except Exception as e:
        st.session_state.gsheet_error = f"Gagal menyimpan ke tab '{sheet_name}' ({type(e).__name__}): {e}"
        st.error(st.session_state.gsheet_error)
        return False


def delete_sheet_row(sheet_name: str, key_value) -> bool:
    """Hapus satu baris berdasarkan kunci uniknya (dipakai untuk hapus menu)."""
    if not is_gsheet_configured() or not st.session_state.get("db_ok"):
        return False
    ss = get_gsheet_spreadsheet()
    if ss is None:
        return False
    try:
        headers = SHEET_SCHEMAS[sheet_name]
        ki = headers.index(SHEET_KEYS[sheet_name])
        ws = get_or_create_worksheet(ss, sheet_name)
        for i, k in enumerate(ws.col_values(ki + 1)):
            if i > 0 and k == str(key_value):
                ws.delete_rows(i + 1)
                break
        st.session_state.db_snap.get(sheet_name, {}).pop(str(key_value), None)
        _fetch_all_records.clear()
        return True
    except Exception as e:
        st.session_state.gsheet_error = f"Gagal menghapus data di tab '{sheet_name}' ({type(e).__name__}): {e}"
        st.error(st.session_state.gsheet_error)
        return False


def save_customers_to_db():
    write_sheet_rows("customers", list(st.session_state.customers.values()))


def save_partners_to_db():
    write_sheet_rows("partners", list(st.session_state.partners.values()))


def save_menus_to_db():
    all_menus = []
    for p in st.session_state.partners.values():
        for m in p.get("menus", []):
            m_copy = dict(m)
            m_copy["partner_id"] = p["id"]
            all_menus.append(m_copy)
    write_sheet_rows("menus", all_menus)


def save_orders_to_db():
    write_sheet_rows("orders", st.session_state.orders)


def save_reviews_to_db():
    write_sheet_rows("reviews", st.session_state.reviews)


def save_payouts_to_db():
    write_sheet_rows("payouts", st.session_state.payouts)


def load_all_from_db(force: bool = False) -> bool:
    """Memuat data dari Google Sheets (1 panggilan API, cache 15 dtk). force=True untuk data paling baru."""
    ss = get_gsheet_spreadsheet()
    if ss is None:
        return False

    try:
        if force:
            _fetch_all_records.clear()
        data = _fetch_all_records(ss)
        # 1. Customers
        customers = {}
        for r in data["customers"]:
            em = str(r.get("email", "")).strip().lower()
            if em:
                customers[em] = {
                    "email": em,
                    "name": str(r.get("name", "")),
                    "phone": str(r.get("phone", "")),
                    "password_hash": str(r.get("password_hash", "")),
                    "provider": str(r.get("provider", "email")),
                    "address_label": str(r.get("address_label", "Kos Saya")),
                    "address_full": str(r.get("address_full", "")),
                    "lat": _parse_float(r.get("lat"), DEFAULT_COORDS[0]),
                    "lon": _parse_float(r.get("lon"), DEFAULT_COORDS[1]),
                    "payment_default": str(r.get("payment_default", "GoPay")),
                    "diet_pref": _parse_json_list(r.get("diet_pref")),
                }

        # 2. Partners
        partners = {}
        for r in data["partners"]:
            pid = _parse_int(r.get("id"), 0)
            if pid > 0:
                partners[pid] = {
                    "id": pid,
                    "name": str(r.get("name", "")),
                    "owner": str(r.get("owner", "")),
                    "email": str(r.get("email", "")).strip().lower(),
                    "phone": str(r.get("phone", "")),
                    "password_hash": str(r.get("password_hash", "")),
                    "provider": str(r.get("provider", "email")),
                    "rating": _parse_float(r.get("rating"), 0.0),
                    "reviews_count": _parse_int(r.get("reviews_count"), 0),
                    "halal": _parse_bool(r.get("halal"), True),
                    "img": str(r.get("img", "")) or DEFAULT_COVER_IMG,
                    "loc": str(r.get("loc", "")),
                    "lat": _parse_float(r.get("lat"), DEFAULT_COORDS[0]),
                    "lon": _parse_float(r.get("lon"), DEFAULT_COORDS[1]),
                    "max_radius": _parse_int(r.get("max_radius"), 5),
                    "is_open": _parse_bool(r.get("is_open"), True),
                    "desc": str(r.get("desc", "")),
                    "badges": _parse_json_list(r.get("badges")),
                    "balance_available": _parse_int(r.get("balance_available"), 0),
                    "balance_escrow": _parse_int(r.get("balance_escrow"), 0),
                    "bank_name": str(r.get("bank_name", "BCA")),
                    "bank_account": str(r.get("bank_account", "")),
                    "menus": [],
                }

        # 3. Menus
        for r in data["menus"]:
            mid = _parse_int(r.get("id"), 0)
            pid = _parse_int(r.get("partner_id"), 0)
            if mid > 0 and pid in partners:
                partners[pid]["menus"].append(
                    {
                        "id": mid,
                        "partner_id": pid,
                        "name": str(r.get("name", "")),
                        "desc": str(r.get("desc", "")),
                        "price": _parse_int(r.get("price"), 25000),
                        "img": str(r.get("img", "")) or DEFAULT_COVER_IMG,
                        "tags": _parse_json_list(r.get("tags")),
                        "allergens": _parse_json_list(r.get("allergens")),
                        "cal": _parse_int(r.get("cal"), 400),
                        "protein": _parse_int(r.get("protein"), 25),
                        "carb": _parse_int(r.get("carb"), 40),
                        "fat": _parse_int(r.get("fat"), 12),
                        "available": _parse_bool(r.get("available"), True),
                    }
                )

        # 4. Orders
        orders = []
        for r in data["orders"]:
            oid = str(r.get("order_id", "")).strip()
            if oid:
                orders.append(
                    {
                        "order_id": oid,
                        "partner_id": _parse_int(r.get("partner_id"), 0),
                        "catering_name": str(r.get("catering_name", "")),
                        "menu_id": _parse_int(r.get("menu_id"), 0),
                        "menu_name": str(r.get("menu_name", "")),
                        "customer_email": str(r.get("customer_email", "")).strip().lower(),
                        "customer_name": str(r.get("customer_name", "")),
                        "customer_phone": str(r.get("customer_phone", "")),
                        "address": str(r.get("address", "")),
                        "dest_lat": _parse_float(r.get("dest_lat"), DEFAULT_COORDS[0]),
                        "dest_lon": _parse_float(r.get("dest_lon"), DEFAULT_COORDS[1]),
                        "distance_km": _parse_float(r.get("distance_km"), 1.0),
                        "duration_days": _parse_int(r.get("duration_days"), 1),
                        "current_day": _parse_int(r.get("current_day"), 0),
                        "delivery_slot": str(r.get("delivery_slot", "")),
                        "start_date": str(r.get("start_date", "")),
                        "notes": str(r.get("notes", "-")),
                        "total": _parse_int(r.get("total"), 0),
                        "payment_method": str(r.get("payment_method", "")),
                        "payment_status": str(r.get("payment_status", "")),
                        "status": str(r.get("status", "Baru")),
                        "daily_status": str(r.get("daily_status", "Menunggu Konfirmasi Mitra")),
                        "pay_url": str(r.get("pay_url", "")),
                        "last_advance": str(r.get("last_advance", "")),
                        "img": str(r.get("img", "")) or DEFAULT_COVER_IMG,
                    }
                )

        # 5. Reviews
        reviews = []
        for r in data["reviews"]:
            rid = _parse_int(r.get("id"), 0)
            if rid > 0:
                reviews.append(
                    {
                        "id": rid,
                        "partner_id": _parse_int(r.get("partner_id"), 0),
                        "customer": str(r.get("customer", "")),
                        "menu": str(r.get("menu", "")),
                        "rating": _parse_int(r.get("rating"), 5),
                        "date": str(r.get("date", "")),
                        "text": str(r.get("text", "")),
                        "reply": str(r.get("reply", "")),
                    }
                )

        # 6. Payouts
        payouts = []
        for r in data["payouts"]:
            ref = str(r.get("ref", "")).strip()
            if ref:
                payouts.append(
                    {
                        "partner_id": _parse_int(r.get("partner_id"), 0),
                        "date": str(r.get("date", "")),
                        "ref": ref,
                        "dest": str(r.get("dest", "")),
                        "amount": _parse_int(r.get("amount"), 0),
                        "status": str(r.get("status", "Berhasil")),
                    }
                )

        st.session_state.customers = customers
        st.session_state.partners = partners
        st.session_state.orders = orders
        st.session_state.reviews = reviews
        st.session_state.payouts = payouts
        st.session_state.gsheet_error = ""
        _rebuild_snapshots()
        st.session_state.db_ok = True

        if st.session_state.active_customer:
            cur_em = st.session_state.active_customer.get("email", "")
            if cur_em in customers:
                st.session_state.active_customer = dict(customers[cur_em])

        return True

    except Exception as e:
        err_detail = str(e)
        if "403" in err_detail or "PERMISSION_DENIED" in err_detail or "disabled" in err_detail.lower():
            st.session_state.gsheet_error = (
                "Akses Google Sheets ditolak (403). Pastikan Google Sheets API & Google Drive API sudah di-Enable "
                "di Google Cloud Console, dan file Spreadsheet sudah di-Share sebagai Editor ke `client_email` Service Account."
            )
        elif "404" in err_detail or "NOT_FOUND" in err_detail:
            st.session_state.gsheet_error = (
                "Spreadsheet tidak ditemukan (404). Periksa kembali URL `GSHEET_URL` di Secrets Streamlit Cloud."
            )
        else:
            st.session_state.gsheet_error = f"Gagal membaca Google Sheets ({type(e).__name__}): {e}"
        return False


# ==========================================
# GEOLOCATION, PETA & GOOGLE MAPS NAVIGASI (100% GRATIS)
# ==========================================
DEFAULT_COORDS = (-7.0507, 110.3924)


def geocode_address_free(address: str):
    if not address or not address.strip():
        return None
    try:
        resp = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": address.strip(), "format": "json", "limit": 1, "countrycodes": "id"},
            headers={"User-Agent": "DapurKosID-App/1.0"},
            timeout=8,
        )
        data = resp.json()
        if data:
            return (float(data[0]["lat"]), float(data[0]["lon"]))
    except Exception:
        pass
    return None


def calculate_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    straight_km = 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    road_km = max(0.2, straight_km * 1.25)
    return round(road_km, 1)


def compute_shipping_fee(distance_km: float) -> int:
    if distance_km <= 2.0:
        return 3000
    extra_km = math.ceil(distance_km - 2.0)
    return 3000 + (extra_km * 1500)


def build_gmaps_pin_url(lat: float, lon: float) -> str:
    return f"https://www.google.com/maps/search/?api=1&query={lat},{lon}"


def build_gmaps_route_url(origin_lat: float, origin_lon: float, dest_lat: float, dest_lon: float) -> str:
    return (
        f"https://www.google.com/maps/dir/?api=1"
        f"&origin={origin_lat},{origin_lon}"
        f"&destination={dest_lat},{dest_lon}"
        f"&travelmode=two-wheeler"
    )


def get_partner_distance_to_customer(partner: dict) -> float:
    cust = st.session_state.active_customer
    if not cust:
        return 1.0
    c_lat = cust.get("lat", DEFAULT_COORDS[0])
    c_lon = cust.get("lon", DEFAULT_COORDS[1])
    p_lat = partner.get("lat", DEFAULT_COORDS[0])
    p_lon = partner.get("lon", DEFAULT_COORDS[1])
    return calculate_distance_km(p_lat, p_lon, c_lat, c_lon)


# ==========================================
# SECURITY & OAUTH 2.0 GOOGLE HELPERS
# ==========================================
PBKDF2_ITERATIONS = 200_000


def hash_password(raw_password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", raw_password.encode("utf-8"), bytes.fromhex(salt), PBKDF2_ITERATIONS).hex()
    return f"pbkdf2${PBKDF2_ITERATIONS}${salt}${dk}"


def verify_password(raw_password: str, stored: str) -> bool:
    """Mendukung format baru (PBKDF2+salt) dan hash SHA-256 lama (akan di-upgrade saat login)."""
    if not stored:
        return False
    if stored.startswith("pbkdf2$"):
        try:
            _, iters, salt, dk = stored.split("$")
            calc = hashlib.pbkdf2_hmac("sha256", raw_password.encode("utf-8"), bytes.fromhex(salt), int(iters)).hex()
            return hmac.compare_digest(calc, dk)
        except Exception:
            return False
    legacy = hashlib.sha256(raw_password.encode("utf-8")).hexdigest()
    return hmac.compare_digest(legacy, stored)


def get_google_oauth_config() -> dict:
    try:
        client_id = st.secrets.get("GOOGLE_CLIENT_ID", "")
        client_secret = st.secrets.get("GOOGLE_CLIENT_SECRET", "")
        redirect_uri = st.secrets.get("GOOGLE_REDIRECT_URI", "")

        if not client_id and "auth" in st.secrets:
            auth_sec = st.secrets["auth"]
            if "redirect_uri" in auth_sec:
                redirect_uri = auth_sec["redirect_uri"].replace("/oauth2callback", "")
            if "google" in auth_sec:
                client_id = auth_sec["google"].get("client_id", "")
                client_secret = auth_sec["google"].get("client_secret", "")

        client_id = client_id.strip()
        client_secret = client_secret.strip()
        redirect_uri = redirect_uri.strip().rstrip("/")

        if not client_id.endswith(".apps.googleusercontent.com") or not client_secret or not redirect_uri:
            return {"client_id": "", "client_secret": "", "redirect_uri": ""}

        return {
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": redirect_uri,
        }
    except Exception:
        return {"client_id": "", "client_secret": "", "redirect_uri": ""}


def make_oauth_state(role: str) -> str:
    """State bertanda tangan HMAC (tahan terhadap pemalsuan; tidak butuh session karena redirect = sesi baru)."""
    payload = f"{role}.{int(time.time())}.{secrets.token_hex(6)}"
    key = (get_google_oauth_config().get("client_secret") or "dapurkos").encode()
    sig = hmac.new(key, payload.encode(), hashlib.sha256).hexdigest()[:24]
    return f"{payload}.{sig}"


def parse_oauth_state(state: str):
    try:
        role, ts, nonce, sig = str(state).split(".")
        key = (get_google_oauth_config().get("client_secret") or "dapurkos").encode()
        expected = hmac.new(key, f"{role}.{ts}.{nonce}".encode(), hashlib.sha256).hexdigest()[:24]
        if not hmac.compare_digest(sig, expected) or abs(time.time() - int(ts)) > 3600:
            return None
        return role if role in ("pembeli", "mitra") else None
    except Exception:
        return None


def build_google_auth_url(role: str) -> str:
    cfg = get_google_oauth_config()
    params = {
        "client_id": cfg["client_id"],
        "redirect_uri": cfg["redirect_uri"],
        "response_type": "code",
        "scope": "openid email profile",
        "state": make_oauth_state(role),
        "prompt": "select_account",
        "access_type": "online",
    }
    return f"https://accounts.google.com/o/oauth2/v2/auth?{urllib.parse.urlencode(params)}"


def exchange_google_code(code: str) -> dict:
    cfg = get_google_oauth_config()
    token_resp = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "code": code,
            "client_id": cfg["client_id"],
            "client_secret": cfg["client_secret"],
            "redirect_uri": cfg["redirect_uri"],
            "grant_type": "authorization_code",
        },
        timeout=12,
    )
    token_data = token_resp.json()
    if "access_token" not in token_data:
        err_msg = token_data.get("error_description") or token_data.get("error") or "Gagal menukar token Google."
        raise ValueError(err_msg)

    user_resp = requests.get(
        "https://www.googleapis.com/oauth2/v3/userinfo",
        headers={"Authorization": f"Bearer {token_data['access_token']}"},
        timeout=12,
    )
    return user_resp.json()


# ==========================================
# PAYMENT GATEWAY HELPERS (MIDTRANS SNAP)
# ==========================================
def get_midtrans_server_key() -> str:
    try:
        return st.secrets.get("MIDTRANS_SERVER_KEY", "").strip()
    except Exception:
        return ""


def create_midtrans_transaction(
    order_id: str,
    gross_amount: int,
    customer_name: str,
    customer_email: str,
    customer_phone: str,
    enabled_payments: list,
    items: list,
) -> dict:
    server_key = get_midtrans_server_key()
    if not server_key or "XXXX" in server_key:
        return {
            "status": "unconfigured",
            "order_id": order_id,
            "redirect_url": None,
            "message": "MIDTRANS_SERVER_KEY belum dikonfigurasi pada Secrets server.",
        }

    is_sandbox = server_key.startswith("SB-")
    snap_url = (
        "https://app.sandbox.midtrans.com/snap/v1/transactions"
        if is_sandbox
        else "https://app.midtrans.com/snap/v1/transactions"
    )

    auth_token = base64.b64encode(f"{server_key}:".encode("utf-8")).decode("utf-8")
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Authorization": f"Basic {auth_token}",
    }
    payload = {
        "transaction_details": {"order_id": order_id, "gross_amount": int(gross_amount)},
        "enabled_payments": enabled_payments,
        "item_details": items,
        "customer_details": {
            "first_name": customer_name,
            "email": customer_email,
            "phone": customer_phone,
        },
    }
    try:
        resp = requests.post(snap_url, json=payload, headers=headers, timeout=12)
        data = resp.json()
        if resp.status_code in (200, 201) and "redirect_url" in data:
            return {
                "status": "ready",
                "order_id": order_id,
                "redirect_url": data["redirect_url"],
                "message": "",
            }
        err_list = data.get("error_messages", ["Gagal membuat transaksi Midtrans."])
        return {
            "status": "error",
            "order_id": order_id,
            "redirect_url": None,
            "message": ", ".join(err_list),
        }
    except Exception as exc:
        return {
            "status": "error",
            "order_id": order_id,
            "redirect_url": None,
            "message": str(exc),
        }


def check_midtrans_status(order_id: str) -> str:
    server_key = get_midtrans_server_key()
    if not server_key or "XXXX" in server_key:
        return "pending"

    is_sandbox = server_key.startswith("SB-")
    status_url = (
        f"https://api.sandbox.midtrans.com/v2/{order_id}/status"
        if is_sandbox
        else f"https://api.midtrans.com/v2/{order_id}/status"
    )

    auth_token = base64.b64encode(f"{server_key}:".encode("utf-8")).decode("utf-8")
    try:
        resp = requests.get(
            status_url,
            headers={"Accept": "application/json", "Authorization": f"Basic {auth_token}"},
            timeout=10,
        )
        if resp.status_code == 200:
            return resp.json().get("transaction_status", "pending")
    except Exception:
        pass
    return "pending"


def check_midtrans_payment(order_id: str, expected_amount: int) -> str:
    """'paid' hanya jika settlement/capture + fraud_status accept + nominal sama persis. Selain itu status mentah Midtrans."""
    server_key = get_midtrans_server_key()
    if not server_key or "XXXX" in server_key:
        return "pending"
    is_sandbox = server_key.startswith("SB-")
    status_url = (
        f"https://api.sandbox.midtrans.com/v2/{order_id}/status"
        if is_sandbox
        else f"https://api.midtrans.com/v2/{order_id}/status"
    )
    auth_token = base64.b64encode(f"{server_key}:".encode("utf-8")).decode("utf-8")
    try:
        resp = requests.get(
            status_url,
            headers={"Accept": "application/json", "Authorization": f"Basic {auth_token}"},
            timeout=10,
        )
        if resp.status_code == 200:
            data = resp.json()
            ts = data.get("transaction_status", "pending")
            if ts in ("settlement", "capture") and data.get("fraud_status", "accept") == "accept":
                gross = _parse_int(data.get("gross_amount"), -1)
                return "paid" if gross == int(expected_amount) else "amount_mismatch"
            return ts
    except Exception:
        pass
    return "pending"


# ==========================================
# KONFIGURASI REFERENSI STATIS APLIKASI
# ==========================================
DEFAULT_COVER_IMG = "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=600&h=400&fit=crop"

DURATIONS = [
    {"label": "1 Hari", "days": 1, "discount": 1.00},
    {"label": "3 Hari", "days": 3, "discount": 0.97},
    {"label": "7 Hari", "days": 7, "discount": 0.93},
    {"label": "14 Hari", "days": 14, "discount": 0.88},
    {"label": "1 Bulan", "days": 30, "discount": 0.82},
]

DIET_CATEGORIES = [
    ("Semua", "🥗"),
    ("High Protein", "💪"),
    ("Vegan", "🌱"),
    ("Vegetarian", "🥬"),
    ("Rendah Kalori", "🔥"),
    ("Diet Keto", "🥑"),
    ("Low Carb", "🍚"),
    ("Paleo", "🥩"),
]

DIET_TAGS = ["High Protein", "Vegan", "Vegetarian", "Rendah Kalori", "Diet Keto", "Low Carb", "Paleo"]
ALLERGEN_TAGS = ["Dairy-Free", "Nut-Free", "Gluten-Free"]
DAILY_STAGES = ["Menunggu Masak", "Sedang Dimasak", "Siap Kirim", "Sedang Dikirim", "Terkirim Hari Ini"]

PAYMENT_CHANNELS = {
    "GoPay": {
        "enabled_payments": ["gopay"],
        "desc": "Bayar instan menggunakan saldo GoPay via aplikasi Gojek atau kode QR.",
    },
    "QRIS (Semua E-Wallet & M-Banking)": {
        "enabled_payments": ["other_qris"],
        "desc": "Scan satu kode QRIS dari GoPay, OVO, DANA, ShopeePay, BCA Mobile, Livin, BRImo.",
    },
    "OVO": {
        "enabled_payments": ["other_qris"],
        "desc": "Pembayaran praktis melalui aplikasi OVO.",
    },
    "DANA": {
        "enabled_payments": ["other_qris"],
        "desc": "Pembayaran langsung menggunakan saldo DANA.",
    },
    "Virtual Account (BCA / Mandiri / BRI / BNI)": {
        "enabled_payments": ["bca_va", "echannel", "bri_va", "bni_va"],
        "desc": "Transfer otomatis via nomor Virtual Account bank pilihanmu.",
    },
}


# ==========================================
# SESSION STATE & INITIAL LOAD DARI GOOGLE SHEETS
# ==========================================
def init_state():
    defaults = {
        "db_loaded": False,
        "gsheet_error": "",
        "authenticated": False,
        "role": "pembeli",
        "customers": {},
        "partners": {},
        "active_customer": None,
        "active_partner_id": None,
        "cust_page": "home",
        "mitra_page": "dashboard",
        "favorites": set(),
        "cart": [],
        "pending_payment": None,
        "selected_catering_id": None,
        "selected_menu_id": None,
        "review_target": None,
        "home_category": "Semua",
        "filter_query": "",
        "filter_diets": ["Semua"],
        "filter_dairy_free": False,
        "filter_nut_free": False,
        "filter_gluten_free": False,
        "filter_halal": False,
        "filter_rating": 0.0,
        "filter_price": 150000,
        "filter_dist": 20,
        "orders": [],
        "reviews": [],
        "payouts": [],
        "oauth_error": "",
        "db_ok": False,
        "db_snap": {},
        "switch_target": None,
        "auth_method": "",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


init_state()

if not st.session_state.db_loaded:
    load_all_from_db()
    st.session_state.db_loaded = True


def login_as_customer(email: str, name: str, provider: str = "email"):
    load_all_from_db()
    em = email.strip().lower()
    if em not in st.session_state.customers:
        st.session_state.customers[em] = {
            "name": name,
            "email": em,
            "phone": "",
            "password_hash": "",
            "provider": provider,
            "address_label": "Kos Saya",
            "address_full": "",
            "lat": DEFAULT_COORDS[0],
            "lon": DEFAULT_COORDS[1],
            "payment_default": "GoPay",
            "diet_pref": [],
        }
        save_customers_to_db()
    else:
        if provider == "google" and st.session_state.customers[em].get("provider") != "google":
            # Pemilik email terbukti lewat Google: hapus sandi lama agar tidak bisa dipakai pihak yang mendaftar duluan.
            st.session_state.customers[em]["password_hash"] = ""
        st.session_state.customers[em]["provider"] = provider
        save_customers_to_db()
    st.session_state.active_customer = dict(st.session_state.customers[em])
    st.session_state.role = "pembeli"
    st.session_state.authenticated = True
    st.session_state.auth_method = "google" if provider == "google" else "password"
    st.session_state.cust_page = "home"


def login_as_partner(email: str, name: str, provider: str = "email"):
    load_all_from_db()
    em = email.strip().lower()
    existing = next((p for p in st.session_state.partners.values() if p["email"].lower() == em), None)
    if existing:
        if provider == "google" and existing.get("provider") != "google":
            existing["password_hash"] = ""
        existing["provider"] = provider
        st.session_state.active_partner_id = existing["id"]
        save_partners_to_db()
    else:
        new_id = max(st.session_state.partners.keys(), default=0) + 1
        alias = name.split()[0] if name else "Mitra"
        st.session_state.partners[new_id] = {
            "id": new_id,
            "name": f"Dapur {alias}",
            "owner": name or "Mitra DapurKos",
            "email": em,
            "phone": "",
            "password_hash": "",
            "provider": provider,
            "rating": 0.0,
            "reviews_count": 0,
            "halal": True,
            "img": DEFAULT_COVER_IMG,
            "loc": "",
            "lat": DEFAULT_COORDS[0],
            "lon": DEFAULT_COORDS[1],
            "max_radius": 5,
            "is_open": True,
            "desc": "",
            "badges": [],
            "balance_available": 0,
            "balance_escrow": 0,
            "bank_name": "BCA",
            "bank_account": "",
            "menus": [],
        }
        st.session_state.active_partner_id = new_id
        save_partners_to_db()
    st.session_state.role = "mitra"
    st.session_state.authenticated = True
    st.session_state.auth_method = "google" if provider == "google" else "password"
    st.session_state.mitra_page = "dashboard"


# Tangkap callback Google OAuth 2.0 jika URL memiliki ?code=...
if "code" in st.query_params and not st.session_state.authenticated:
    auth_code = st.query_params.get("code")
    target_role = parse_oauth_state(st.query_params.get("state", ""))
    st.query_params.clear()
    try:
        if target_role is None:
            raise ValueError("State login tidak valid atau kedaluwarsa. Silakan coba lagi.")
        profile = exchange_google_code(auth_code)
        if not profile.get("email_verified", False):
            raise ValueError("Email Google belum terverifikasi.")
        g_email = profile.get("email", "")
        g_name = profile.get("name", "Pengguna Google")
        if g_email:
            if target_role == "mitra":
                login_as_partner(g_email, g_name, provider="google")
            else:
                login_as_customer(g_email, g_name, provider="google")
            st.rerun()
    except Exception as exc:
        st.session_state.oauth_error = f"Login Google gagal: {exc}"


# ==========================================
# CUSTOM CSS (TEMA UNIFIED DAPURKOS.ID)
# ==========================================
st.markdown(
    """
<style>
.block-container {
    padding-top: 1.2rem;
    padding-bottom: 3rem;
    max-width: 1060px;
}
.dk-hero {
    background: linear-gradient(135deg, #15421F 0%, #1d5a2a 100%);
    color: white;
    padding: 22px 26px;
    border-radius: 16px;
    margin-bottom: 16px;
    box-shadow: 0 4px 14px rgba(21, 66, 31, 0.18);
}
.dk-brand {
    font-size: 1.65rem;
    font-weight: 800;
    letter-spacing: -0.5px;
}
.dk-brand span {
    color: #8BC34A;
}
.role-pill {
    background: rgba(255,255,255,0.18);
    padding: 4px 12px;
    border-radius: 16px;
    font-size: 0.78rem;
    font-weight: 700;
    margin-left: 8px;
}
.badge-pill {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 12px;
    font-size: 0.72rem;
    font-weight: 600;
    background-color: #e8f5e9;
    color: #15421F;
    margin-right: 4px;
    margin-bottom: 4px;
}
.badge-warn {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 12px;
    font-size: 0.72rem;
    font-weight: 600;
    background-color: #FFF3E0;
    color: #E65100;
    margin-right: 4px;
    margin-bottom: 4px;
}
.badge-blue {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 12px;
    font-size: 0.72rem;
    font-weight: 700;
    background-color: #E3F2FD;
    color: #1565C0;
}
.badge-red {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 12px;
    font-size: 0.72rem;
    font-weight: 700;
    background-color: #FFEBEE;
    color: #C62828;
}
.price-tag {
    color: #15421F;
    font-weight: 800;
    font-size: 1.05rem;
}
.kpi-card {
    background: #FFFFFF;
    border: 1px solid #E9ECEF;
    border-left: 5px solid #15421F;
    border-radius: 12px;
    padding: 16px 18px;
    box-shadow: 0 1px 4px rgba(0,0,0,0.04);
}
.kpi-title { font-size: 0.8rem; color: #6C757D; font-weight: 600; margin-bottom: 4px; }
.kpi-value { font-size: 1.4rem; font-weight: 800; color: #212529; }
.kpi-sub { font-size: 0.75rem; color: #2E7D32; margin-top: 4px; font-weight: 600; }

.nutrition-card {
    background: #F8F9FA;
    border-radius: 10px;
    padding: 12px 8px;
    text-align: center;
    border: 1px solid #E9ECEF;
}
.nutrition-val { font-size: 1.15rem; font-weight: 800; color: #15421F; }
.nutrition-lbl { font-size: 0.75rem; color: #6C757D; }

.prep-box {
    background: #F8F9FA;
    border: 1px solid #DEE2E6;
    border-radius: 12px;
    padding: 14px 16px;
    margin-bottom: 10px;
}
div.stButton > button[kind="primary"] {
    background-color: #15421F;
    border-color: #15421F;
}
div.stButton > button[kind="primary"]:hover {
    background-color: #1d5a2a;
    border-color: #1d5a2a;
}
</style>
""",
    unsafe_allow_html=True,
)


# ==========================================
# GENERAL HELPERS
# ==========================================
WIB = timezone(timedelta(hours=7))


def today_wib():
    """Tanggal hari ini di WIB (server Streamlit Cloud berjalan di UTC)."""
    return datetime.now(WIB).date()


def parse_order_date(text: str):
    for fmt in ("%Y-%m-%d", "%d %b %Y"):
        try:
            return datetime.strptime(str(text).strip(), fmt).date()
        except Exception:
            continue
    return None


def order_started(o: dict) -> bool:
    d = parse_order_date(o.get("start_date", ""))
    return d is None or d <= today_wib()


def find_order(order_id: str):
    return next((o for o in st.session_state.orders if o["order_id"] == order_id), None)


def _midtrans_id(order_id: str) -> str:
    """'#DK-20261129-AB12CD34-2' -> 'DK-20261129-AB12CD34' (ID transaksi Midtrans)."""
    return str(order_id).lstrip("#").rsplit("-", 1)[0]


def format_rupiah(amount: int) -> str:
    return f"Rp{amount:,.0f}".replace(",", ".")


def get_partner(partner_id):
    if partner_id is None:
        return None
    return st.session_state.partners.get(partner_id)


def get_partner_min_price(partner: dict) -> int:
    avail = [m["price"] for m in partner.get("menus", []) if m.get("available", True)]
    return min(avail) if avail else 0


def get_menu(partner_id, menu_id):
    p = get_partner(partner_id)
    if not p or not p.get("menus"):
        return None
    return next((m for m in p["menus"] if m["id"] == menu_id), None)


def recalculate_partner_rating(partner_id: int):
    p = get_partner(partner_id)
    if not p:
        return
    p_revs = [r["rating"] for r in st.session_state.reviews if r["partner_id"] == partner_id]
    p["reviews_count"] = len(p_revs)
    p["rating"] = round(sum(p_revs) / len(p_revs), 1) if p_revs else 0.0
    save_partners_to_db()


def render_map_pin(lat: float, lon: float, label: str):
    df_pin = pd.DataFrame([{"lat": float(lat), "lon": float(lon)}])
    st.map(df_pin, latitude="lat", longitude="lon", zoom=15, height=220)
    st.caption(f"📍 **{label}** (`{lat:.5f}, {lon:.5f}`) — [Buka Titik di Google Maps ↗]({build_gmaps_pin_url(lat, lon)})")


# ==========================================
# HALAMAN LOGIN & DAFTAR TERPADU (PEMBELI / MITRA)
# ==========================================
def render_unified_auth():
    st.markdown(
        """
        <div class="dk-hero" style="text-align:center;">
            <div style="font-size:2.1rem;font-weight:800;letter-spacing:-0.5px;">
                Dapur<span style="color:#8BC34A;">Kos</span>.id 🥗
            </div>
            <p style="margin:6px 0 0 0;font-size:0.95rem;opacity:0.92;">
                Platform Terpadu Catering Berlangganan — Akses Pembeli & Mitra Katering dalam Satu Pintu
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.session_state.gsheet_error:
        st.warning(f"⚠️ **Status Database Google Sheets:** {st.session_state.gsheet_error}")
        if is_gsheet_configured() and not st.session_state.db_ok:
            if st.button("🔄 Coba muat ulang database"):
                load_all_from_db(force=True)
                st.rerun()

    if st.session_state.oauth_error:
        st.error(st.session_state.oauth_error)
        st.session_state.oauth_error = ""

    _, center, _ = st.columns([0.5, 2.4, 0.5])
    with center:
        st.markdown("#### 1️⃣ Pilih Peran Akun")
        role_choice = st.radio(
            "Masuk sebagai:",
            ["🛍️ Pembeli (Anak Kos / Pelanggan)", "👨‍🍳 Mitra Katering (Pemilik Dapur)"],
            horizontal=True,
            label_visibility="collapsed",
        )
        selected_role = "mitra" if "Mitra" in role_choice else "pembeli"

        with st.container(border=True):
            st.markdown("#### 2️⃣ Masuk dengan Akun Google")
            g_cfg = get_google_oauth_config()
            if g_cfg["client_id"] and g_cfg["client_secret"] and g_cfg["redirect_uri"]:
                auth_url = build_google_auth_url(selected_role)
                st.link_button(
                    f"🔵 Pilih Akun Google & Masuk ({'Mitra' if selected_role == 'mitra' else 'Pembeli'})",
                    url=auth_url,
                    type="primary",
                    use_container_width=True,
                )
            else:
                st.info("Kredensial Google OAuth 2.0 belum dikonfigurasi pada server.")

        tab_in, tab_up = st.tabs(["🔑 Masuk dengan Email & Sandi", "📝 Daftar Akun Baru"])

        with tab_in:
            with st.form("unified_login_form"):
                in_email = st.text_input("Email", value="", placeholder="nama@email.com")
                in_pass = st.text_input("Kata Sandi", value="", type="password", placeholder="Masukkan kata sandi")

                if st.form_submit_button("Masuk Sekarang", type="primary", use_container_width=True):
                    load_all_from_db()
                    em_clean = in_email.strip().lower()
                    if not em_clean or not in_pass:
                        st.error("Masukkan email dan kata sandi terlebih dahulu.")
                    elif selected_role == "mitra":
                        found_p = next(
                            (p for p in st.session_state.partners.values() if p["email"].lower() == em_clean),
                            None,
                        )
                        if found_p and verify_password(in_pass, found_p["password_hash"]):
                            if not found_p["password_hash"].startswith("pbkdf2$"):
                                found_p["password_hash"] = hash_password(in_pass)
                                save_partners_to_db()
                            st.session_state.active_partner_id = found_p["id"]
                            st.session_state.role = "mitra"
                            st.session_state.authenticated = True
                            st.rerun()
                        else:
                            st.error("Akun Mitra Katering tidak ditemukan atau kata sandi salah.")
                    else:
                        found_c = st.session_state.customers.get(em_clean)
                        if found_c and verify_password(in_pass, found_c["password_hash"]):
                            if not found_c["password_hash"].startswith("pbkdf2$"):
                                found_c["password_hash"] = hash_password(in_pass)
                                save_customers_to_db()
                            st.session_state.active_customer = dict(found_c)
                            st.session_state.role = "pembeli"
                            st.session_state.authenticated = True
                            st.rerun()
                        else:
                            st.error("Akun Pembeli tidak ditemukan atau kata sandi salah.")

        with tab_up:
            if selected_role == "pembeli":
                with st.form("reg_customer_form"):
                    c_name = st.text_input("Nama Lengkap", placeholder="Nama lengkap kamu")
                    c_email = st.text_input("Email", placeholder="nama@email.com")
                    c_phone = st.text_input("Nomor WhatsApp", placeholder="08xxxxxxxxxx")
                    c_addr_lbl = st.text_input("Nama Kost / Asrama", placeholder="Contoh: Kost Melati")
                    c_addr_full = st.text_input("Alamat Lengkap Kos", placeholder="Jalan, nomor, kelurahan, kota")
                    c_pass = st.text_input("Buat Kata Sandi", type="password", placeholder="Minimal 6 karakter")
                    if st.form_submit_button("Daftar sebagai Pembeli", type="primary", use_container_width=True):
                        load_all_from_db(force=True)
                        em = c_email.strip().lower()
                        if not c_name.strip() or not em or not c_pass:
                            st.error("Nama, email, dan kata sandi wajib diisi.")
                        elif em in st.session_state.customers:
                            st.error("Email sudah terdaftar.")
                        else:
                            coords = geocode_address_free(c_addr_full) or DEFAULT_COORDS
                            st.session_state.customers[em] = {
                                "name": c_name.strip(),
                                "email": em,
                                "phone": c_phone.strip(),
                                "password_hash": hash_password(c_pass),
                                "provider": "email",
                                "address_label": c_addr_lbl.strip() or "Kos Saya",
                                "address_full": c_addr_full.strip(),
                                "lat": coords[0],
                                "lon": coords[1],
                                "payment_default": "GoPay",
                                "diet_pref": [],
                            }
                            save_customers_to_db()
                            login_as_customer(em, c_name.strip(), provider="email")
                            st.rerun()
            else:
                with st.form("reg_partner_form"):
                    p_store = st.text_input("Nama Katering / Dapur", placeholder="Nama usaha katering")
                    p_owner = st.text_input("Nama Pemilik / PIC", placeholder="Nama lengkap pemilik")
                    p_email = st.text_input("Email Usaha", placeholder="usaha@email.com")
                    p_phone = st.text_input("Nomor WhatsApp Dapur", placeholder="08xxxxxxxxxx")
                    p_loc = st.text_input("Alamat Lengkap Dapur", placeholder="Jalan, nomor, kelurahan, kota")
                    p_rad = st.number_input("Radius Maksimal Pengantaran (km)", 1, 25, 5, 1)
                    p_bank = st.selectbox("Rekening / E-Wallet Payout", ["BCA", "Mandiri", "BRI", "BNI", "GoPay", "OVO", "DANA"])
                    p_acc = st.text_input("Nomor Rekening / No. HP & Atas Nama", placeholder="Nomor rekening a.n. Nama")
                    p_pass = st.text_input("Buat Kata Sandi", type="password", placeholder="Minimal 6 karakter")
                    if st.form_submit_button("Daftar sebagai Mitra Katering", type="primary", use_container_width=True):
                        load_all_from_db(force=True)
                        em = p_email.strip().lower()
                        if not p_store.strip() or not em or not p_pass:
                            st.error("Nama katering, email, dan kata sandi wajib diisi.")
                        elif any(p["email"].lower() == em for p in st.session_state.partners.values()):
                            st.error("Email mitra sudah terdaftar.")
                        else:
                            coords = geocode_address_free(p_loc) or DEFAULT_COORDS
                            new_id = max(st.session_state.partners.keys(), default=0) + 1
                            st.session_state.partners[new_id] = {
                                "id": new_id,
                                "name": p_store.strip(),
                                "owner": p_owner.strip() or "Mitra DapurKos",
                                "email": em,
                                "phone": p_phone.strip(),
                                "password_hash": hash_password(p_pass),
                                "provider": "email",
                                "rating": 0.0,
                                "reviews_count": 0,
                                "halal": True,
                                "img": DEFAULT_COVER_IMG,
                                "loc": p_loc.strip(),
                                "lat": coords[0],
                                "lon": coords[1],
                                "max_radius": int(p_rad),
                                "is_open": True,
                                "desc": "",
                                "badges": [],
                                "balance_available": 0,
                                "balance_escrow": 0,
                                "bank_name": p_bank,
                                "bank_account": p_acc.strip(),
                                "menus": [],
                            }
                            save_partners_to_db()
                            st.session_state.active_partner_id = new_id
                            st.session_state.role = "mitra"
                            st.session_state.authenticated = True
                            st.rerun()


# ==========================================
# TOP BAR TERPADU (SWITCH MODE, SINKRONISASI & LOGOUT)
# ==========================================
def is_google_session() -> bool:
    return st.session_state.get("auth_method") == "google"


def _current_identity_email() -> str:
    if st.session_state.role == "mitra":
        p = get_partner(st.session_state.active_partner_id)
        if p:
            return p["email"].strip().lower()
    c = st.session_state.active_customer
    return c["email"].strip().lower() if c else ""


def _find_partner_by_email(em: str):
    return next((p for p in st.session_state.partners.values() if p["email"].strip().lower() == em), None)


def _activate_customer(em: str):
    st.session_state.active_customer = dict(st.session_state.customers[em])
    st.session_state.role = "pembeli"
    st.session_state.cust_page = "home"
    st.session_state.switch_target = None


def _activate_partner(pid):
    st.session_state.active_partner_id = pid
    st.session_state.role = "mitra"
    st.session_state.mitra_page = "dashboard"
    st.session_state.switch_target = None


def request_role_switch():
    """Pindah peran hanya jika identitas terbukti (login Google) atau sandi akun tujuan diverifikasi.
    Sebelumnya cukup mencocokkan email, sehingga akun orang lain bisa diambil alih."""
    load_all_from_db(force=True)
    em = _current_identity_email()
    if not em:
        st.toast("Identitas akun tidak ditemukan. Silakan login ulang.")
        return
    if st.session_state.role == "mitra":
        if em not in st.session_state.customers:
            src = _find_partner_by_email(em) or {}
            st.session_state.customers[em] = {
                "email": em,
                "name": src.get("owner", "Pengguna"),
                "phone": src.get("phone", ""),
                "password_hash": src.get("password_hash", ""),
                "provider": src.get("provider", "email"),
                "address_label": "Kos Saya",
                "address_full": "",
                "lat": DEFAULT_COORDS[0],
                "lon": DEFAULT_COORDS[1],
                "payment_default": "GoPay",
                "diet_pref": [],
            }
            save_customers_to_db()
            _activate_customer(em)
        elif is_google_session():
            _activate_customer(em)
        else:
            st.session_state.switch_target = "pembeli"
    else:
        acct = _find_partner_by_email(em)
        if acct is None:
            st.session_state.active_partner_id = None
            st.session_state.role = "mitra"
            st.session_state.mitra_page = "dashboard"
            st.session_state.switch_target = None
        elif is_google_session():
            _activate_partner(acct["id"])
        else:
            st.session_state.switch_target = "mitra"
    st.rerun()


def render_switch_prompt():
    target = st.session_state.get("switch_target")
    if not target:
        return
    label = "Mitra Katering" if target == "mitra" else "Pembeli"
    em = _current_identity_email()
    acct = _find_partner_by_email(em) if target == "mitra" else st.session_state.customers.get(em)
    with st.container(border=True):
        st.markdown(
            f"🔐 **Verifikasi akun {label}** — email ini sudah punya akun {label}. "
            "Masukkan kata sandi akun tersebut untuk berpindah."
        )
        if acct is not None and not acct.get("password_hash"):
            st.info("Akun tujuan dibuat lewat Google. Keluar, lalu masuk dengan tombol Google untuk berpindah peran.")
        with st.form("switch_verify_form", clear_on_submit=True):
            pw = st.text_input(f"Kata sandi akun {label}", type="password")
            c1, c2 = st.columns(2)
            ok = c1.form_submit_button("Verifikasi & Pindah", type="primary", use_container_width=True)
            cancel = c2.form_submit_button("Batal", use_container_width=True)
        if cancel:
            st.session_state.switch_target = None
            st.rerun()
        if ok:
            if acct is not None and verify_password(pw, acct.get("password_hash", "")):
                if target == "mitra":
                    _activate_partner(acct["id"])
                else:
                    _activate_customer(em)
                st.rerun()
            else:
                st.error("Kata sandi salah.")


def render_unified_topbar():
    if st.session_state.gsheet_error:
        st.warning(f"⚠️ **Status Database Google Sheets:** {st.session_state.gsheet_error}")

    is_mitra = st.session_state.role == "mitra"
    if is_mitra:
        partner = get_partner(st.session_state.active_partner_id)
        if partner:
            loc_txt = partner["loc"] if partner["loc"] else "Alamat dapur belum diatur"
            title_line = f"🏪 {esc(partner['name'])} (PIC: {esc(partner['owner'])})"
            sub_line = f"📍 {esc(loc_txt)} (Radius {partner['max_radius']} km) · ⭐ {partner['rating']} · {'🟢 Buka' if partner['is_open'] else '🔴 Tutup'}"
        else:
            title_line = "🏪 Akun Mitra Katering"
            sub_line = "Lengkapi profil dapur untuk mulai mengelola katering"
        role_label = "MODE MITRA KATERING"
    else:
        cust = st.session_state.active_customer or {"name": "Pengguna", "address_label": "", "address_full": ""}
        addr_txt = f"{cust['address_label']}, {cust['address_full']}".strip(", ") or "Alamat kos belum diatur"
        title_line = f"👋 Halo, {esc(cust['name'])}"
        sub_line = f"📍 {esc(addr_txt)}"
        role_label = "MODE PEMBELI"

    col_left, col_right = st.columns([3.7, 1.5])
    with col_left:
        st.markdown(
            f"""
            <div class="dk-hero">
                <div style="display:flex;align-items:center;flex-wrap:wrap;gap:6px;">
                    <div class="dk-brand">Dapur<span>Kos</span>.id</div>
                    <span class="role-pill">{role_label}</span>
                </div>
                <div style="margin-top:8px;font-size:0.95rem;font-weight:600;">{title_line}</div>
                <div style="font-size:0.8rem;opacity:0.88;margin-top:2px;">{sub_line}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_right:
        switch_lbl = "🛍️ Pindah ke Pembeli" if is_mitra else "👨‍🍳 Pindah ke Mitra"
        if st.button(switch_lbl, key="switch_role_btn", use_container_width=True):
            request_role_switch()

        b_sync, b_out = st.columns(2)
        with b_sync:
            if st.button("🔄 Sync", key="sync_db_btn", use_container_width=True):
                if load_all_from_db(force=True):
                    st.toast("Data disinkronkan dari Google Sheets!")
                st.rerun()
        with b_out:
            if st.button("🚪 Keluar", key="logout_btn", use_container_width=True):
                st.session_state.authenticated = False
                st.session_state.active_customer = None
                st.session_state.active_partner_id = None
                st.session_state.auth_method = ""
                st.session_state.switch_target = None
                st.session_state.cart = []
                st.session_state.pending_payment = None
                st.query_params.clear()
                st.rerun()


# ==============================================================================
# BAGIAN A: ANTARMUKA PEMBELI (PELANGGAN)
# ==============================================================================
def render_customer_nav():
    cust = st.session_state.active_customer
    cust_em = cust["email"] if cust else ""
    my_active_orders = [
        o for o in st.session_state.orders
        if o["customer_email"] == cust_em and o["status"] in ("Menunggu Pembayaran", "Baru", "Aktif")
    ]
    valid_favs = [fid for fid in st.session_state.favorites if fid in st.session_state.partners]
    nav_items = [
        ("home", "🏠 Beranda"),
        ("filter", "🔍 Cari & Filter"),
        ("cart", f"🛒 Keranjang ({len(st.session_state.cart)})"),
        ("orders", f"📦 Pesanan ({len(my_active_orders)})"),
        ("favorites", f"❤️ Favorit ({len(valid_favs)})"),
        ("profile", "👤 Profil & Alamat Kos"),
    ]
    cols = st.columns(len(nav_items))
    for idx, (key, label) in enumerate(nav_items):
        active = (
            st.session_state.cust_page == key
            or (key == "home" and st.session_state.cust_page in ("detail", "menu_detail"))
            or (key == "cart" and st.session_state.cust_page == "payment")
            or (key == "orders" and st.session_state.cust_page == "review")
        )
        with cols[idx]:
            if st.button(label, key=f"cnav_{key}", use_container_width=True, type="primary" if active else "secondary"):
                st.session_state.cust_page = key
                st.rerun()
    st.divider()


def render_catering_card(p: dict, prefix: str):
    is_fav = p["id"] in st.session_state.favorites
    min_price = get_partner_min_price(p)
    dist_km = get_partner_distance_to_customer(p)
    in_range = dist_km <= p.get("max_radius", 5)

    with st.container(border=True):
        st.image(p.get("img") or DEFAULT_COVER_IMG, use_container_width=True)
        badges_html = "".join(f'<span class="badge-pill">{esc(b)}</span>' for b in p.get("badges", []))
        if not p.get("is_open", True):
            badges_html += '<span class="badge-red">Tutup Sementara</span>'
        if not in_range:
            badges_html += f'<span class="badge-warn">Di Luar Radius ({p.get("max_radius", 5)} km)</span>'
        if badges_html:
            st.markdown(badges_html, unsafe_allow_html=True)

        st.markdown(f"**{p['name']}**")
        st.caption(f"⭐ {p['rating']} ({p['reviews_count']} review) · 📍 **{dist_km} km** dari kos kamu")
        if min_price > 0:
            st.markdown(
                f'<div class="price-tag">{format_rupiah(min_price)} <span style="font-size:0.78rem;color:#6c757d;font-weight:400;">/ hari</span></div>',
                unsafe_allow_html=True,
            )
        else:
            st.caption("Menu belum tersedia")

        b1, b2 = st.columns([3, 1])
        with b1:
            if st.button("Lihat Menu", key=f"{prefix}_open_{p['id']}", use_container_width=True, type="primary"):
                st.session_state.selected_catering_id = p["id"]
                st.session_state.cust_page = "detail"
                st.rerun()
        with b2:
            if st.button("❤️" if is_fav else "🤍", key=f"{prefix}_fav_{p['id']}", use_container_width=True):
                if p["id"] in st.session_state.favorites:
                    st.session_state.favorites.remove(p["id"])
                else:
                    st.session_state.favorites.add(p["id"])
                st.rerun()


def cust_home():
    cust = st.session_state.active_customer
    if cust and not cust.get("address_full"):
        st.warning("📍 Alamat kos kamu belum diatur. Lengkapi di tab **Profil & Alamat Kos** agar jarak & ongkir dihitung akurat.")

    c1, c2 = st.columns([4, 1])
    with c1:
        q = st.text_input("Cari", placeholder="Cari catering, menu sehat, atau diet...", label_visibility="collapsed")
    with c2:
        if st.button("🎛️ Filter", use_container_width=True):
            st.session_state.filter_query = q
            st.session_state.cust_page = "filter"
            st.rerun()

    if q:
        if st.button(f"🔍 Cari '{q}' →", type="primary"):
            st.session_state.filter_query = q
            st.session_state.cust_page = "filter"
            st.rerun()

    st.markdown("### 🥗 Kategori Diet")
    cat_labels = [f"{icon} {name}" for name, icon in DIET_CATEGORIES]
    idx_cur = next((i for i, (n, _) in enumerate(DIET_CATEGORIES) if n == st.session_state.home_category), 0)
    chosen_lbl = st.radio("Kategori", cat_labels, index=idx_cur, horizontal=True, label_visibility="collapsed")
    chosen_cat = chosen_lbl.split(" ", 1)[1]
    st.session_state.home_category = chosen_cat

    all_partners = list(st.session_state.partners.values())
    pop_list = all_partners if chosen_cat == "Semua" else [p for p in all_partners if chosen_cat in p.get("badges", [])]

    st.markdown("### Catering Populer 🔥")
    if not pop_list:
        st.info("Belum ada mitra catering yang terdaftar.")
    else:
        cols = st.columns(2)
        for i, p in enumerate(pop_list):
            with cols[i % 2]:
                render_catering_card(p, "pop")

    st.markdown("### Terdekat dari Kos Kamu 📍")
    near_list = sorted(all_partners, key=get_partner_distance_to_customer)[:4]
    if not near_list:
        st.info("Belum ada catering terdekat yang tersedia.")
    else:
        cols_n = st.columns(2)
        for i, p in enumerate(near_list):
            with cols_n[i % 2]:
                render_catering_card(p, "near")


def cust_filter():
    st.markdown("## 🔍 Filter & Pencarian")
    q = st.text_input("Kata kunci catering atau menu", value=st.session_state.filter_query)
    st.session_state.filter_query = q

    with st.expander("⚙️ Pengaturan Filter", expanded=True):
        diets = st.multiselect("Kategori Diet", [n for n, _ in DIET_CATEGORIES], default=st.session_state.filter_diets)
        st.session_state.filter_diets = diets
        ac1, ac2 = st.columns(2)
        df_chk = ac1.checkbox("Bebas Dairy (Dairy-Free)", value=st.session_state.filter_dairy_free)
        nf_chk = ac1.checkbox("Bebas Kacang (Nut-Free)", value=st.session_state.filter_nut_free)
        gf_chk = ac2.checkbox("Bebas Gluten (Gluten-Free)", value=st.session_state.filter_gluten_free)
        hl_chk = ac2.checkbox("Halal Certified", value=st.session_state.filter_halal)

        st.session_state.filter_dairy_free = df_chk
        st.session_state.filter_nut_free = nf_chk
        st.session_state.filter_gluten_free = gf_chk
        st.session_state.filter_halal = hl_chk

        sc1, sc2, sc3 = st.columns(3)
        min_r = sc1.slider("Rating Minimum", 0.0, 5.0, float(st.session_state.filter_rating), 0.5)
        max_p = sc2.slider("Harga Maks/hari", 15000, 150000, int(st.session_state.filter_price), 5000)
        max_d = sc3.slider("Jarak Maks dari Kos (km)", 1, 25, int(st.session_state.filter_dist), 1)
        st.session_state.filter_rating = min_r
        st.session_state.filter_price = max_p
        st.session_state.filter_dist = max_d

    req_tags = []
    if df_chk:
        req_tags.append("Dairy-Free")
    if nf_chk:
        req_tags.append("Nut-Free")
    if gf_chk:
        req_tags.append("Gluten-Free")

    results = []
    ql = q.strip().lower()
    for p in st.session_state.partners.values():
        if hl_chk and not p.get("halal", True):
            continue
        if ql:
            if not (
                ql in p["name"].lower()
                or any(ql in b.lower() for b in p.get("badges", []))
                or any(ql in m["name"].lower() for m in p.get("menus", []))
            ):
                continue
        if diets and "Semua" not in diets and not any(b in diets for b in p.get("badges", [])):
            continue
        if req_tags:
            all_t = set(p.get("badges", []))
            for m in p.get("menus", []):
                all_t.update(m.get("allergens", []))
            if not all(r in all_t for r in req_tags):
                continue
        min_p = get_partner_min_price(p)
        dist_km = get_partner_distance_to_customer(p)
        if (min_p > 0 and min_p > max_p) or p.get("rating", 0.0) < min_r or dist_km > max_d:
            continue
        results.append(p)

    st.markdown(f"### Hasil ({len(results)} catering)")
    if not results:
        st.info("Tidak ada catering yang sesuai dengan filter pencarian.")
    else:
        cols = st.columns(2)
        for i, p in enumerate(results):
            with cols[i % 2]:
                render_catering_card(p, "flt")


def cust_detail():
    p = get_partner(st.session_state.selected_catering_id)
    if not p:
        st.session_state.cust_page = "home"
        st.rerun()
        return

    if st.button("← Kembali ke Beranda"):
        st.session_state.cust_page = "home"
        st.rerun()

    dist_km = get_partner_distance_to_customer(p)
    st.image(p.get("img") or DEFAULT_COVER_IMG, use_container_width=True)
    st.markdown(f"## {p['name']}")
    st.markdown(
        f"⭐ **{p['rating']}** ({p['reviews_count']} review) · 📍 **{dist_km} km** dari kos kamu · {p['loc'] or 'Lokasi belum diisi'}"
    )
    if p.get("badges"):
        st.markdown("".join(f'<span class="badge-pill">{esc(b)}</span>' for b in p["badges"]), unsafe_allow_html=True)
    if p.get("desc"):
        st.write(p["desc"])

    t_menu, t_rev, t_map = st.tabs(["🍱 Daftar Paket Menu", "⭐ Ulasan Pelanggan", "🗺️ Lokasi & Rute Google Maps"])
    with t_menu:
        avail_menus = [m for m in p.get("menus", []) if m.get("available", True)]
        if not avail_menus:
            st.info("Katering ini belum menambahkan paket menu.")
        for m in avail_menus:
            with st.container(border=True):
                c1, c2 = st.columns([1, 2.2])
                with c1:
                    st.image(m.get("img") or DEFAULT_COVER_IMG, use_container_width=True)
                with c2:
                    st.markdown(f"**{m['name']}**")
                    st.caption(m["desc"])
                    tags_h = "".join(f'<span class="badge-pill">{esc(t)}</span>' for t in m.get("tags", []))
                    all_h = "".join(f'<span class="badge-warn">⚠️ {esc(a)}</span>' for a in m.get("allergens", []))
                    if tags_h or all_h:
                        st.markdown(tags_h + all_h, unsafe_allow_html=True)
                    st.markdown(f'<div class="price-tag">{format_rupiah(m["price"])} / hari</div>', unsafe_allow_html=True)
                    if st.button("Pilih Durasi Langganan →", key=f"sel_m_{m['id']}", type="primary"):
                        st.session_state.selected_menu_id = m["id"]
                        st.session_state.cust_page = "menu_detail"
                        st.rerun()

    with t_rev:
        revs = [r for r in st.session_state.reviews if r["partner_id"] == p["id"]]
        if not revs:
            st.info("Belum ada ulasan pelanggan.")
        for r in revs:
            with st.container(border=True):
                st.markdown(f"**{r['customer']}** · _{r['date']}_ · {'⭐' * r['rating']}")
                st.write(r["text"])
                if r.get("reply"):
                    st.success(f"**Balasan {p['name']}:** {r['reply']}")

    with t_map:
        p_lat = p.get("lat", DEFAULT_COORDS[0])
        p_lon = p.get("lon", DEFAULT_COORDS[1])
        st.write(f"**Alamat Dapur:** {p['loc'] or 'Belum diisi'}")
        st.write(f"**Jarak ke Kos Kamu:** **{dist_km} km** (Maksimal jangkauan dapur: {p.get('max_radius', 5)} km)")
        st.write(f"**Estimasi Ongkir:** **{format_rupiah(compute_shipping_fee(dist_km))} / hari**")
        render_map_pin(p_lat, p_lon, p["name"])
        cust = st.session_state.active_customer
        if cust:
            route_url = build_gmaps_route_url(p_lat, p_lon, cust.get("lat", DEFAULT_COORDS[0]), cust.get("lon", DEFAULT_COORDS[1]))
            st.link_button("🗺️ Lihat Rute Dapur → Kos di Google Maps", url=route_url)


def cust_menu_detail():
    p = get_partner(st.session_state.selected_catering_id)
    m = get_menu(st.session_state.selected_catering_id, st.session_state.selected_menu_id)
    if not p or not m:
        st.session_state.cust_page = "home"
        st.rerun()
        return

    if st.button(f"← Kembali ke {p['name']}"):
        st.session_state.cust_page = "detail"
        st.rerun()

    st.image(m.get("img") or DEFAULT_COVER_IMG, use_container_width=True)
    st.markdown(f"## {m['name']}")
    st.caption(f"Oleh **{p['name']}**")
    st.write(m["desc"])

    n1, n2, n3, n4 = st.columns(4)
    for col, val, lbl in [
        (n1, f"{m['cal']}", "Kalori (kkal)"),
        (n2, f"{m['protein']}g", "Protein"),
        (n3, f"{m['carb']}g", "Karbohidrat"),
        (n4, f"{m['fat']}g", "Lemak"),
    ]:
        col.markdown(
            f'<div class="nutrition-card"><div class="nutrition-val">{val}</div><div class="nutrition-lbl">{lbl}</div></div>',
            unsafe_allow_html=True,
        )

    st.markdown("#### 📅 Pilih Durasi Langganan")
    dur_opts = [f"{d['label']} — {format_rupiah(round(m['price'] * d['discount'] * d['days']))}" for d in DURATIONS]
    chosen = st.radio("Durasi", dur_opts, index=2, label_visibility="collapsed")
    sel_dur = DURATIONS[dur_opts.index(chosen)]
    total_p = round(m["price"] * sel_dur["discount"] * sel_dur["days"])

    st.divider()
    cl, cr = st.columns([2, 2])
    cl.markdown(f"### Total: {format_rupiah(total_p)}")
    if cr.button("🛒 Tambah ke Keranjang", type="primary", use_container_width=True):
        st.session_state.cart.append({"menu": m, "partner": p, "duration": sel_dur, "total": total_p})
        st.toast("Ditambahkan ke keranjang! 🛒")
        st.session_state.cust_page = "cart"
        st.rerun()


def cust_cart():
    st.markdown("## 🛒 Keranjang & Checkout")
    if not st.session_state.cart:
        st.info("Keranjang masih kosong.")
        return

    cust = st.session_state.active_customer
    total_ongkir = 0

    for idx, item in enumerate(st.session_state.cart):
        dist_km = get_partner_distance_to_customer(item["partner"])
        daily_fee = compute_shipping_fee(dist_km)
        item_ongkir = daily_fee * item["duration"]["days"]
        total_ongkir += item_ongkir

        with st.container(border=True):
            c1, c2, c3 = st.columns([1, 3, 1])
            c1.image(item["menu"].get("img") or DEFAULT_COVER_IMG, use_container_width=True)
            c2.markdown(f"**{item['menu']['name']}** ({item['partner']['name']})")
            c2.caption(
                f"Durasi: {item['duration']['label']} · Paket: {format_rupiah(item['total'])} · "
                f"Jarak {dist_km} km (Ongkir {format_rupiah(item_ongkir)})"
            )
            if c3.button("Hapus", key=f"del_ci_{idx}"):
                st.session_state.cart.pop(idx)
                st.rerun()

    if cust:
        with st.container(border=True):
            st.markdown(f"**📍 Tujuan Pengantaran:** {cust.get('address_label', 'Kos')} — {cust.get('address_full') or 'Alamat belum diisi'}")
            render_map_pin(cust.get("lat", DEFAULT_COORDS[0]), cust.get("lon", DEFAULT_COORDS[1]), cust.get("address_label", "Titik Kos"))

    jc1, jc2 = st.columns(2)
    start_dt = jc1.date_input(
        "Tanggal Mulai", value=today_wib() + timedelta(days=1), min_value=today_wib()
    )
    slot = jc2.selectbox("Jam Pengiriman", ["06:00 - 08:00 WIB", "11:00 - 13:00 WIB", "17:00 - 19:00 WIB"])
    notes = st.text_input("Catatan untuk Dapur & Kurir", placeholder="Contoh: Tanpa sambal, titip di rak sepatu depan kamar 4...")

    st.markdown("### 💳 Metode Pembayaran")
    ch_names = list(PAYMENT_CHANNELS.keys())
    sel_ch = st.radio("Metode Bayar", ch_names, label_visibility="collapsed")
    st.caption(f"ℹ️ {PAYMENT_CHANNELS[sel_ch]['desc']}")

    subtotal = sum(x["total"] for x in st.session_state.cart)
    grand_total = subtotal + total_ongkir

    with st.container(border=True):
        st.write(f"Subtotal Paket: **{format_rupiah(subtotal)}** | Total Ongkir Jarak: **{format_rupiah(total_ongkir)}**")
        st.markdown(f"### Total Pembayaran: {format_rupiah(grand_total)}")

    if st.button("💳 Lanjut ke Pembayaran", type="primary", use_container_width=True):
        load_all_from_db(force=True)
        cust = st.session_state.active_customer
        if not cust or not cust.get("address_full"):
            st.warning("Lengkapi alamat kos kamu pada menu **Profil & Alamat Kos** terlebih dahulu sebelum checkout.")
            return
        if (round(float(cust.get("lat", 0)), 4), round(float(cust.get("lon", 0)), 4)) == (
            round(DEFAULT_COORDS[0], 4),
            round(DEFAULT_COORDS[1], 4),
        ):
            st.warning(
                "Titik koordinat kos belum diatur dengan akurat (masih titik bawaan), sehingga ongkir bisa salah. "
                "Perbarui di **Profil & Alamat Kos** (aktifkan pencarian koordinat otomatis atau isi manual)."
            )
            return
        problems = []
        for item in st.session_state.cart:
            p_live = get_partner(item["partner"]["id"])
            if not p_live or not p_live.get("is_open", True):
                problems.append(f"**{item['partner']['name']}** sedang tutup / tidak menerima pesanan.")
            elif get_partner_distance_to_customer(p_live) > p_live.get("max_radius", 5):
                problems.append(f"**{item['partner']['name']}** di luar radius pengantaran ({p_live.get('max_radius', 5)} km).")
        if problems:
            for pr in problems:
                st.error(pr)
            return

        oid = f"DK-{today_wib().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
        snap_items = [
            {"id": str(x["menu"]["id"]), "price": int(x["total"]), "quantity": 1, "name": x["menu"]["name"][:45]}
            for x in st.session_state.cart
        ]
        snap_items.append({"id": "ONGKIR", "price": int(total_ongkir), "quantity": 1, "name": "Ongkos Kirim Jarak"})

        gw = create_midtrans_transaction(
            order_id=oid,
            gross_amount=grand_total,
            customer_name=cust["name"],
            customer_email=cust["email"],
            customer_phone=cust.get("phone") or "081200000000",
            enabled_payments=PAYMENT_CHANNELS[sel_ch]["enabled_payments"],
            items=snap_items,
        )
        if gw.get("status") != "ready" or not gw.get("redirect_url"):
            st.error(gw.get("message") or "Gateway pembayaran belum siap.")
            return

        # Simpan pesanan LEBIH DULU (status Menunggu Pembayaran) agar tidak hilang jika halaman ditutup setelah bayar.
        new_orders = []
        for idx, item in enumerate(st.session_state.cart):
            partner = item["partner"]
            dist_km = get_partner_distance_to_customer(partner)
            item_ongkir = compute_shipping_fee(dist_km) * item["duration"]["days"]
            new_orders.append(
                {
                    "order_id": f"#{oid}-{idx + 1}",
                    "partner_id": partner["id"],
                    "catering_name": partner["name"],
                    "menu_id": item["menu"]["id"],
                    "menu_name": item["menu"]["name"],
                    "customer_email": cust["email"],
                    "customer_name": cust["name"],
                    "customer_phone": cust.get("phone") or "-",
                    "address": f"{cust['address_label']}, {cust['address_full']}",
                    "dest_lat": cust.get("lat", DEFAULT_COORDS[0]),
                    "dest_lon": cust.get("lon", DEFAULT_COORDS[1]),
                    "distance_km": dist_km,
                    "duration_days": item["duration"]["days"],
                    "current_day": 0,
                    "delivery_slot": slot,
                    "start_date": start_dt.isoformat(),
                    "notes": notes.strip() or "-",
                    "total": item["total"] + item_ongkir,
                    "payment_method": sel_ch,
                    "payment_status": "Menunggu Pembayaran",
                    "status": "Menunggu Pembayaran",
                    "daily_status": "Menunggu Pembayaran",
                    "img": item["menu"].get("img") or DEFAULT_COVER_IMG,
                    "pay_url": gw["redirect_url"],
                    "last_advance": "",
                }
            )
        for o_new in reversed(new_orders):
            st.session_state.orders.insert(0, o_new)
        save_orders_to_db()
        st.session_state.cart = []
        st.session_state.pending_payment = {
            "order_id": oid,
            "channel": sel_ch,
            "grand_total": sum(int(o_["total"]) for o_ in new_orders),
            "pay_url": gw["redirect_url"],
        }
        st.session_state.cust_page = "payment"
        st.rerun()


def verify_and_activate(oid: str) -> str:
    """Cek Midtrans (status + nominal) lalu aktifkan pesanan. Return: paid | expired | notfound | amount_mismatch | <status>."""
    load_all_from_db(force=True)
    cust_em = (st.session_state.active_customer or {}).get("email", "")
    grp = [o for o in st.session_state.orders if o["customer_email"] == cust_em and _midtrans_id(o["order_id"]) == oid]
    if not grp:
        return "notfound"
    waiting = [o for o in grp if o["status"] == "Menunggu Pembayaran"]
    if not waiting:
        return "paid" if any(o["status"] in ("Baru", "Aktif", "Selesai") for o in grp) else "expired"
    res = check_midtrans_payment(oid, sum(int(o["total"]) for o in waiting))
    if res == "paid":
        for o in waiting:
            o["payment_status"] = "Lunas (Terverifikasi)"
            o["status"] = "Baru"
            o["daily_status"] = "Menunggu Konfirmasi Mitra"
        save_orders_to_db()
        return "paid"
    if res in ("expire", "cancel", "deny"):
        for o in waiting:
            o["payment_status"] = "Dibatalkan"
            o["status"] = "Dibatalkan"
            o["daily_status"] = "Dibatalkan"
        save_orders_to_db()
        return "expired"
    return res


def handle_payment_check(oid: str) -> bool:
    """Menampilkan hasil pengecekan; True bila pembayaran sudah terverifikasi."""
    res = verify_and_activate(oid)
    if res == "paid":
        st.balloons()
        st.toast("🎉 Pembayaran terverifikasi! Pesanan diteruskan ke Mitra Katering.")
        return True
    if res == "expired":
        st.warning("Transaksi kedaluwarsa atau dibatalkan. Silakan checkout ulang.")
    elif res == "amount_mismatch":
        st.error("Nominal pembayaran tidak sesuai tagihan. Hubungi admin DapurKos.")
    elif res == "notfound":
        st.error("Pesanan tidak ditemukan.")
    else:
        st.warning(f"Status transaksi saat ini: {res}. Selesaikan pembayaran terlebih dahulu.")
    return False


def cust_payment():
    pending = st.session_state.pending_payment
    if not pending:
        st.session_state.cust_page = "orders"
        st.rerun()
        return

    if st.button("← Lihat Pesanan Saya"):
        st.session_state.cust_page = "orders"
        st.rerun()

    st.markdown("## 💳 Pembayaran Digital")
    with st.container(border=True):
        st.markdown(f"**ID Transaksi:** `{pending['order_id']}` · **Metode:** {pending['channel']}")
        st.markdown(f"### Total Tagihan: {format_rupiah(pending['grand_total'])}")
        st.caption(
            "Pesanan sudah tersimpan dengan status *Menunggu Pembayaran*. Jika halaman ini tertutup, "
            "lanjutkan lewat menu **Pesanan → Menunggu Bayar**."
        )
        if pending.get("pay_url"):
            st.link_button("🌐 Buka Halaman Pembayaran Midtrans", url=pending["pay_url"], type="primary", use_container_width=True)
        if st.button("🔄 Verifikasi Status Pembayaran", type="primary", use_container_width=True):
            if handle_payment_check(pending["order_id"]):
                st.session_state.pending_payment = None
                st.session_state.cust_page = "orders"
                st.rerun()


def cust_orders():
    cust = st.session_state.active_customer
    cust_em = cust["email"] if cust else ""
    my_orders = [o for o in st.session_state.orders if o["customer_email"] == cust_em]
    menunggu = [o for o in my_orders if o["status"] == "Menunggu Pembayaran"]
    aktif = [o for o in my_orders if o["status"] in ("Baru", "Aktif")]
    riwayat = [o for o in my_orders if o["status"] in ("Selesai", "Ditolak", "Dibatalkan")]

    st.markdown("## 📦 Pesanan Saya")
    t1, t0, t2 = st.tabs(
        [f"🚚 Aktif ({len(aktif)})", f"⏳ Menunggu Bayar ({len(menunggu)})", f"📜 Riwayat ({len(riwayat)})"]
    )
    with t1:
        if not aktif:
            st.info("Belum ada pesanan aktif.")
        for o in aktif:
            with st.container(border=True):
                st.markdown(
                    f"**{o['order_id']}** · <span class='badge-pill'>{esc(o['status'])}</span> "
                    f"<span class='badge-blue'>{esc(o['daily_status'])}</span> · 💳 {esc(o['payment_method'])}",
                    unsafe_allow_html=True,
                )
                prog = max(0.0, min(1.0, o["current_day"] / max(1, o["duration_days"])))
                st.progress(prog, text=f"Progres Langganan: Hari ke-{o['current_day']} dari {o['duration_days']} hari")
                c1, c2 = st.columns([1, 4])
                c1.image(o.get("img") or DEFAULT_COVER_IMG, use_container_width=True)
                c2.markdown(f"**{o['menu_name']}** — {o['catering_name']}")
                c2.caption(f"Mulai {o['start_date']} ({o['delivery_slot']}) · Jarak {o.get('distance_km', 1.0)} km · Total: {format_rupiah(o['total'])}")

    with t0:
        if not menunggu:
            st.info("Tidak ada tagihan yang menunggu pembayaran.")
        groups = {}
        for o in menunggu:
            groups.setdefault(_midtrans_id(o["order_id"]), []).append(o)
        for gid, items in groups.items():
            with st.container(border=True):
                st.markdown(f"**Tagihan `{gid}`** · {format_rupiah(sum(int(x['total']) for x in items))}")
                st.caption(" · ".join(f"{x['menu_name']} ({x['duration_days']} hari)" for x in items))
                b1, b2, b3 = st.columns(3)
                if items[0].get("pay_url"):
                    b1.link_button("💳 Bayar", url=items[0]["pay_url"], use_container_width=True)
                if b2.button("🔄 Cek Status", key=f"chk_{gid}", use_container_width=True):
                    if handle_payment_check(gid):
                        st.rerun()
                if b3.button("🗑️ Batalkan", key=f"cxl_{gid}", use_container_width=True):
                    if verify_and_activate(gid) == "paid":
                        st.toast("Ternyata pembayaran sudah diterima — pesanan diaktifkan.")
                    else:
                        for x in st.session_state.orders:
                            if x["customer_email"] == cust_em and _midtrans_id(x["order_id"]) == gid and x["status"] == "Menunggu Pembayaran":
                                x["status"] = "Dibatalkan"
                                x["payment_status"] = "Dibatalkan"
                                x["daily_status"] = "Dibatalkan"
                        save_orders_to_db()
                    st.rerun()

    with t2:
        if not riwayat:
            st.info("Belum ada riwayat pesanan.")
        for idx, h in enumerate(riwayat):
            with st.container(border=True):
                st.markdown(
                    f"**{h['menu_name']}** ({h['catering_name']}) · {h['duration_days']} Hari · "
                    f"<span class='badge-pill'>{esc(h['status'])}</span>",
                    unsafe_allow_html=True,
                )
                st.caption(f"Total: {format_rupiah(h['total'])} · Pembayaran: {h['payment_status']}")
                if h["status"] == "Selesai":
                    already = any(
                        r["partner_id"] == h["partner_id"] and r["customer"] == (cust or {}).get("name") and r["menu"] == h["menu_name"]
                        for r in st.session_state.reviews
                    )
                    if already:
                        st.caption("✅ Sudah diulas")
                    elif st.button("⭐ Beri Review", key=f"rev_btn_{h['order_id']}_{idx}"):
                        st.session_state.review_target = {
                            "partner_id": h["partner_id"],
                            "menu": h["menu_name"],
                            "catering": h["catering_name"],
                        }
                        st.session_state.cust_page = "review"
                        st.rerun()
                elif h["status"] == "Ditolak":
                    st.warning("Pesanan ditolak oleh mitra. Pengembalian dana diproses manual oleh admin DapurKos.")


def cust_review():
    if st.button("← Kembali"):
        st.session_state.cust_page = "orders"
        st.rerun()
    t = st.session_state.review_target
    if not t:
        st.session_state.cust_page = "orders"
        st.rerun()
        return

    st.markdown(f"## ⭐ Beri Review untuk {t['catering']}")
    rating = st.slider("Rating", 1, 5, 5)
    txt = st.text_area("Ulasan", placeholder="Tuliskan pengalaman berlangganan kamu...")
    if st.button("Kirim Review", type="primary"):
        if txt.strip():
            load_all_from_db(force=True)
            if any(
                r["partner_id"] == t["partner_id"]
                and r["customer"] == st.session_state.active_customer["name"]
                and r["menu"] == t["menu"]
                for r in st.session_state.reviews
            ):
                st.error("Kamu sudah mengulas paket ini.")
                return
            new_rid = max([r["id"] for r in st.session_state.reviews], default=0) + 1
            st.session_state.reviews.insert(
                0,
                {
                    "id": new_rid,
                    "partner_id": t["partner_id"],
                    "customer": st.session_state.active_customer["name"],
                    "menu": t["menu"],
                    "rating": rating,
                    "date": datetime.now().strftime("%d %b %Y"),
                    "text": txt.strip(),
                    "reply": "",
                },
            )
            save_reviews_to_db()
            recalculate_partner_rating(t["partner_id"])
            st.toast("✅ Review tersimpan!")
            st.session_state.cust_page = "orders"
            st.rerun()
        else:
            st.error("Tulis ulasan terlebih dahulu.")


def cust_favorites():
    st.markdown("## ❤️ Catering Favorit")
    favs = [p for p in st.session_state.partners.values() if p["id"] in st.session_state.favorites]
    if not favs:
        st.info("Belum ada catering favorit.")
        return
    cols = st.columns(2)
    for i, p in enumerate(favs):
        with cols[i % 2]:
            render_catering_card(p, "fav")


def cust_profile():
    cust = st.session_state.active_customer
    if not cust:
        return
    st.markdown("## 👤 Profil & Titik Alamat Kos")
    with st.form("cust_prof_form"):
        nm = st.text_input("Nama Lengkap", value=cust["name"])
        ph = st.text_input("Nomor WhatsApp", value=cust.get("phone", ""), placeholder="08xxxxxxxxxx")
        al = st.text_input("Nama Kos / Gedung", value=cust.get("address_label", ""), placeholder="Contoh: Kost Putri Melati Kamar 5")
        af = st.text_area("Alamat Lengkap Kos", value=cust.get("address_full", ""), placeholder="Contoh: Jl. Taman Siswa Sekaran, Gunungpati, Semarang")
        find_pin = st.checkbox("Cari koordinat otomatis dari alamat teks di atas saat menyimpan", value=True)
        cc1, cc2 = st.columns(2)
        lat_in = cc1.number_input("Latitude Titik Kos", value=float(cust.get("lat", DEFAULT_COORDS[0])), format="%.6f")
        lon_in = cc2.number_input("Longitude Titik Kos", value=float(cust.get("lon", DEFAULT_COORDS[1])), format="%.6f")

        if st.form_submit_button("Simpan Profil & Lokasi Kos", type="primary"):
            load_all_from_db()
            new_lat, new_lon = lat_in, lon_in
            if find_pin and af.strip():
                found_coords = geocode_address_free(af.strip())
                if found_coords:
                    new_lat, new_lon = found_coords
            cust.update(
                {
                    "name": nm.strip(),
                    "phone": ph.strip(),
                    "address_label": al.strip(),
                    "address_full": af.strip(),
                    "lat": float(new_lat),
                    "lon": float(new_lon),
                }
            )
            st.session_state.customers[cust["email"]] = dict(cust)
            save_customers_to_db()
            st.toast("Profil & titik peta kos tersimpan permanen!")
            st.rerun()

    st.markdown("### 🗺️ Pratinjau Titik Pengantaran Kos Kamu")
    render_map_pin(cust.get("lat", DEFAULT_COORDS[0]), cust.get("lon", DEFAULT_COORDS[1]), cust.get("address_label") or "Titik Kos")


# ==============================================================================
# BAGIAN B: ANTARMUKA MITRA KATERING
# ==============================================================================
def render_partner_onboarding():
    cust = st.session_state.active_customer or {"name": "", "email": "", "phone": ""}
    st.markdown("## 👨‍🍳 Aktivasi Dapur Mitra Katering")
    st.info("Akun Anda belum memiliki profil dapur mitra. Lengkapi data berikut untuk mulai membuka katering.")
    with st.form("onboard_partner_form"):
        p_store = st.text_input("Nama Katering / Dapur", placeholder="Nama usaha katering")
        p_owner = st.text_input("Nama Pemilik / PIC", value=cust.get("name", ""))
        p_phone = st.text_input("Nomor WhatsApp Dapur", value=cust.get("phone", ""), placeholder="08xxxxxxxxxx")
        p_loc = st.text_input("Alamat Lengkap Dapur", placeholder="Contoh: Jl. Kalimasada Sekaran, Gunungpati, Semarang")
        p_rad = st.number_input("Radius Maksimal Pengantaran (km)", 1, 25, 5, 1)
        p_bank = st.selectbox("Rekening / E-Wallet Payout", ["BCA", "Mandiri", "BRI", "BNI", "GoPay", "OVO", "DANA"])
        p_acc = st.text_input("Nomor Rekening / No. HP & Atas Nama", placeholder="Nomor rekening a.n. Nama")
        if st.form_submit_button("Buat Profil Dapur Mitra", type="primary", use_container_width=True):
            if not p_store.strip():
                st.error("Nama katering wajib diisi.")
            else:
                load_all_from_db()
                coords = geocode_address_free(p_loc) or DEFAULT_COORDS
                new_id = max(st.session_state.partners.keys(), default=0) + 1
                st.session_state.partners[new_id] = {
                    "id": new_id,
                    "name": p_store.strip(),
                    "owner": p_owner.strip() or "Mitra DapurKos",
                    "email": cust.get("email", f"mitra{new_id}@dapurkos.id"),
                    "phone": p_phone.strip(),
                    "password_hash": cust.get("password_hash", ""),
                    "provider": "email",
                    "rating": 0.0,
                    "reviews_count": 0,
                    "halal": True,
                    "img": DEFAULT_COVER_IMG,
                    "loc": p_loc.strip(),
                    "lat": coords[0],
                    "lon": coords[1],
                    "max_radius": int(p_rad),
                    "is_open": True,
                    "desc": "",
                    "badges": [],
                    "balance_available": 0,
                    "balance_escrow": 0,
                    "bank_name": p_bank,
                    "bank_account": p_acc.strip(),
                    "menus": [],
                }
                save_partners_to_db()
                st.session_state.active_partner_id = new_id
                st.rerun()


def render_mitra_nav():
    pid = st.session_state.active_partner_id
    partner = get_partner(pid)
    if not partner:
        return

    p_orders = [o for o in st.session_state.orders if o["partner_id"] == pid]
    baru_cnt = len([o for o in p_orders if o["status"] == "Baru"])
    aktif_cnt = len([o for o in p_orders if o["status"] == "Aktif"])
    unrep_cnt = len([r for r in st.session_state.reviews if r["partner_id"] == pid and not r.get("reply")])

    nav_items = [
        ("dashboard", "📊 Dashboard & Dapur"),
        ("orders", f"📦 Pesanan ({baru_cnt} Baru / {aktif_cnt} Aktif)"),
        ("menus", f"🍱 Kelola Menu ({len(partner['menus'])})"),
        ("reviews", f"⭐ Ulasan ({unrep_cnt})"),
        ("finance", "💰 Keuangan & Payout"),
        ("settings", "⚙️ Profil & Lokasi Dapur"),
    ]
    cols = st.columns(len(nav_items))
    for idx, (key, label) in enumerate(nav_items):
        with cols[idx]:
            if st.button(
                label,
                key=f"mnav_{key}",
                use_container_width=True,
                type="primary" if st.session_state.mitra_page == key else "secondary",
            ):
                st.session_state.mitra_page = key
                st.rerun()
    st.divider()


def mitra_dashboard():
    pid = st.session_state.active_partner_id
    partner = get_partner(pid)
    if not partner:
        render_partner_onboarding()
        return

    p_orders = [o for o in st.session_state.orders if o["partner_id"] == pid]
    aktif = [o for o in p_orders if o["status"] == "Aktif"]
    baru = [o for o in p_orders if o["status"] == "Baru"]
    selesai = [o for o in p_orders if o["status"] == "Selesai"]

    net_month = int(sum(o["total"] for o in aktif + selesai) * 0.90)
    aktif_all = aktif
    aktif = [o for o in aktif if order_started(o)]  # porsi hari ini hanya untuk langganan yang sudah dimulai

    k1, k2, k3, k4 = st.columns(4)
    k1.markdown(
        f'<div class="kpi-card"><div class="kpi-title">Pendapatan Bersih</div>'
        f'<div class="kpi-value">{format_rupiah(net_month)}</div><div class="kpi-sub">Potongan platform 10%</div></div>',
        unsafe_allow_html=True,
    )
    k2.markdown(
        f'<div class="kpi-card"><div class="kpi-title">Langganan Aktif</div>'
        f'<div class="kpi-value">{len(aktif_all)} Pelanggan</div><div class="kpi-sub">{len(baru)} pesanan baru</div></div>',
        unsafe_allow_html=True,
    )
    k3.markdown(
        f'<div class="kpi-card"><div class="kpi-title">Porsi Dimasak Hari Ini</div>'
        f'<div class="kpi-value">{len(aktif)} Porsi</div><div class="kpi-sub">Terjadwal dalam 3 kloter</div></div>',
        unsafe_allow_html=True,
    )
    k4.markdown(
        f'<div class="kpi-card"><div class="kpi-title">Saldo Siap Tarik</div>'
        f'<div class="kpi-value">{format_rupiah(partner["balance_available"])}</div><div class="kpi-sub">{partner["bank_name"]}</div></div>',
        unsafe_allow_html=True,
    )

    st.markdown("")
    left, right = st.columns([1.35, 1])
    with left:
        st.markdown("### 👨‍🍳 Rekap Persiapan Dapur Hari Ini")
        if not aktif:
            st.info("Belum ada porsi aktif hari ini.")
        for slot in ["06:00 - 08:00 WIB", "11:00 - 13:00 WIB", "17:00 - 19:00 WIB"]:
            s_ord = [o for o in aktif if o["delivery_slot"] == slot]
            if s_ord:
                counts = {}
                for o in s_ord:
                    counts[o["menu_name"]] = counts.get(o["menu_name"], 0) + 1
                li = "".join(f"<li><b>{v}x</b> {esc(k)}</li>" for k, v in counts.items())
                notes = [f"• <b>{esc(o['customer_name'])}</b>: <i>{esc(o['notes'])}</i>" for o in s_ord if o["notes"] != "-"]
                n_html = f"<div style='margin-top:6px;font-size:0.8rem;color:#E65100;'>⚠️ {'<br>'.join(notes)}</div>" if notes else ""
                st.markdown(
                    f'<div class="prep-box"><b>🕒 Kloter {slot}</b> ({len(s_ord)} Porsi)<ul>{li}</ul>{n_html}</div>',
                    unsafe_allow_html=True,
                )

    with right:
        st.markdown("### 📈 Rekap Porsi per Kloter")
        slot_counts = [
            len([o for o in aktif if o["delivery_slot"] == "06:00 - 08:00 WIB"]),
            len([o for o in aktif if o["delivery_slot"] == "11:00 - 13:00 WIB"]),
            len([o for o in aktif if o["delivery_slot"] == "17:00 - 19:00 WIB"]),
        ]
        df = pd.DataFrame({"Kloter": ["Pagi", "Siang", "Sore"], "Porsi": slot_counts}).set_index("Kloter")
        st.bar_chart(df, color="#15421F", height=240)
        if baru:
            st.warning(f"🔔 Ada **{len(baru)} pesanan baru** dari pembeli menunggu konfirmasi!")


def mitra_orders():
    pid = st.session_state.active_partner_id
    partner = get_partner(pid)
    if not partner:
        render_partner_onboarding()
        return

    p_orders = [o for o in st.session_state.orders if o["partner_id"] == pid]
    baru = [o for o in p_orders if o["status"] == "Baru"]
    aktif = [o for o in p_orders if o["status"] == "Aktif"]
    selesai = [o for o in p_orders if o["status"] == "Selesai"]

    p_lat = partner.get("lat", DEFAULT_COORDS[0])
    p_lon = partner.get("lon", DEFAULT_COORDS[1])

    st.markdown("## 📦 Manajemen Pesanan Masuk & Rute Kurir")
    t1, t2, t3 = st.tabs([f"🆕 Perlu Konfirmasi ({len(baru)})", f"🚚 Aktif ({len(aktif)})", f"✅ Selesai ({len(selesai)})"])

    with t1:
        if not baru:
            st.info("Tidak ada pesanan baru.")
        for o in baru:
            with st.container(border=True):
                c1, c2 = st.columns([3, 1.3])
                with c1:
                    st.markdown(
                        f"**{o['order_id']}** · <span class='badge-red'>Baru</span> "
                        f"<span class='badge-pill'>💳 {o['payment_method']} — {o['payment_status']}</span>",
                        unsafe_allow_html=True,
                    )
                    st.markdown(f"#### {o['menu_name']} ({o['duration_days']} Hari)")
                    st.write(f"👤 **{o['customer_name']}** (`{o['customer_phone']}`) · 📍 {o['address']} (**{o.get('distance_km', 1.0)} km**)")
                    st.caption(f"Mulai {o['start_date']} ({o['delivery_slot']}) · Catatan: {o['notes']}")
                    route_url = build_gmaps_route_url(p_lat, p_lon, o.get("dest_lat", DEFAULT_COORDS[0]), o.get("dest_lon", DEFAULT_COORDS[1]))
                    st.markdown(f"[🗺️ Cek Rute Pengantaran di Google Maps ↗]({route_url})")
                with c2:
                    net = int(o["total"] * 0.90)
                    st.markdown(f"### {format_rupiah(net)}")
                    if st.button("✅ Terima Pesanan", key=f"m_acc_{o['order_id']}", type="primary", use_container_width=True):
                        load_all_from_db(force=True)
                        o2 = find_order(o["order_id"])
                        p2 = get_partner(pid)
                        if not o2 or not p2 or o2["status"] != "Baru":
                            st.toast("Status pesanan sudah berubah. Data disegarkan.")
                        else:
                            o2["status"] = "Aktif"
                            o2["current_day"] = 1
                            o2["daily_status"] = "Menunggu Masak"
                            p2["balance_escrow"] += int(o2["total"] * 0.90)
                            save_orders_to_db()
                            save_partners_to_db()
                            st.toast("Pesanan diterima & tersimpan!")
                        st.rerun()
                    if st.button("❌ Tolak", key=f"m_rej_{o['order_id']}", use_container_width=True):
                        load_all_from_db(force=True)
                        o2 = find_order(o["order_id"])
                        if o2 and o2["status"] == "Baru":
                            # Tidak dihapus: pesanan sudah dibayar, jadi harus tercatat untuk proses refund.
                            o2["status"] = "Ditolak"
                            o2["payment_status"] = "Perlu Refund"
                            o2["daily_status"] = "Ditolak Mitra"
                            save_orders_to_db()
                            st.toast("Pesanan ditolak. Admin akan memproses refund ke pembeli.")
                        st.rerun()

    with t2:
        if not aktif:
            st.info("Belum ada langganan aktif.")
        for o in aktif:
            with st.container(border=True):
                st.markdown(
                    f"**{o['order_id']}** · Hari ke-**{o['current_day']}** dari **{o['duration_days']}** hari · "
                    f"<span class='badge-blue'>{o['daily_status']}</span>",
                    unsafe_allow_html=True,
                )
                st.progress(o["current_day"] / max(1, o["duration_days"]))
                c1, c2 = st.columns([2.5, 1.5])
                with c1:
                    st.markdown(f"**{o['menu_name']}** — {o['customer_name']} (`{o['customer_phone']}`)")
                    st.caption(f"📍 {o['address']} ({o.get('distance_km', 1.0)} km) | Kloter {o['delivery_slot']} | Catatan: {o['notes']}")
                    route_url = build_gmaps_route_url(p_lat, p_lon, o.get("dest_lat", DEFAULT_COORDS[0]), o.get("dest_lon", DEFAULT_COORDS[1]))
                    st.link_button("🛵 Navigasi Kurir via Google Maps", url=route_url)
                with c2:
                    idx_s = DAILY_STAGES.index(o["daily_status"]) if o["daily_status"] in DAILY_STAGES else 0
                    new_s = st.selectbox("Status Harian", DAILY_STAGES, index=idx_s, key=f"msel_{o['order_id']}")
                    b1, b2 = st.columns(2)
                    if b1.button("Simpan", key=f"msav_{o['order_id']}", use_container_width=True):
                        o["daily_status"] = new_s
                        save_orders_to_db()
                        st.rerun()
                    if b2.button("Hari +1", key=f"mnxt_{o['order_id']}", type="primary", use_container_width=True):
                        load_all_from_db(force=True)
                        o2 = find_order(o["order_id"])
                        p2 = get_partner(pid)
                        today_iso = today_wib().isoformat()
                        if not o2 or not p2 or o2["status"] != "Aktif":
                            st.warning("Data pesanan berubah. Tekan 🔄 Sync.")
                        elif not order_started(o2):
                            st.warning(f"Langganan baru dimulai {o2['start_date']}.")
                        elif o2["daily_status"] != "Terkirim Hari Ini":
                            st.warning("Ubah status harian ke **Terkirim Hari Ini** dan klik Simpan sebelum lanjut ke hari berikutnya.")
                        elif o2.get("last_advance") == today_iso:
                            st.warning("Pengiriman hari ini sudah dicatat. Lanjut ke hari berikutnya besok.")
                        else:
                            o2["last_advance"] = today_iso
                            if o2["current_day"] >= o2["duration_days"]:
                                o2["current_day"] = o2["duration_days"]
                                o2["status"] = "Selesai"
                                o2["daily_status"] = "Selesai"
                                net = int(o2["total"] * 0.90)
                                p2["balance_escrow"] = max(0, p2["balance_escrow"] - net)
                                p2["balance_available"] += net
                                save_orders_to_db()
                                save_partners_to_db()
                                st.toast("🎉 Langganan selesai! Dana cair ke saldo aktif.")
                            else:
                                o2["current_day"] += 1
                                o2["daily_status"] = "Menunggu Masak"
                                save_orders_to_db()
                            st.rerun()

    with t3:
        if not selesai:
            st.info("Belum ada riwayat pesanan selesai.")
        for o in selesai:
            with st.container(border=True):
                st.markdown(f"**{o['order_id']}** · ✅ Selesai · **{o['menu_name']}** ({o['customer_name']})")


def mitra_menus():
    partner = get_partner(st.session_state.active_partner_id)
    if not partner:
        render_partner_onboarding()
        return

    st.markdown("## 🍱 Kelola Paket Menu")

    with st.expander("➕ Tambah Paket Menu Baru", expanded=len(partner["menus"]) == 0):
        with st.form("m_add_menu", clear_on_submit=True):
            fc1, fc2 = st.columns(2)
            m_name = fc1.text_input("Nama Paket", placeholder="Contoh: Paket Ayam Panggang")
            m_price = fc1.number_input("Harga/Hari (Rp)", 10000, 250000, 25000, 1000)
            m_tags = fc1.multiselect("Kategori Diet", DIET_TAGS)
            m_img = fc2.text_input("URL Foto Menu", placeholder="https://...")
            m_all = fc2.multiselect("Bebas Alergen", ALLERGEN_TAGS)
            m_desc = st.text_area("Deskripsi Menu", placeholder="Komposisi lauk, nasi, sayur, dll.")
            nc1, nc2, nc3, nc4 = st.columns(4)
            cal = nc1.number_input("Kalori", 50, 2000, 400, 10)
            pro = nc2.number_input("Protein (g)", 1, 200, 25, 1)
            crb = nc3.number_input("Karbo (g)", 1, 300, 40, 1)
            fat = nc4.number_input("Lemak (g)", 1, 150, 12, 1)
            if st.form_submit_button("Simpan Paket Menu", type="primary"):
                if m_name.strip() and m_desc.strip():
                    load_all_from_db(force=True)
                    partner = get_partner(st.session_state.active_partner_id)
                    existing_ids = [
                        m["id"] for p in st.session_state.partners.values() for m in p.get("menus", [])
                    ]
                    nid = max(existing_ids, default=100) + 1
                    chosen_tags = m_tags or ["High Protein"]
                    partner["menus"].append(
                        {
                            "id": nid,
                            "partner_id": partner["id"],
                            "name": m_name.strip(),
                            "desc": m_desc.strip(),
                            "price": int(m_price),
                            "img": m_img.strip() or DEFAULT_COVER_IMG,
                            "tags": chosen_tags,
                            "allergens": m_all,
                            "cal": int(cal),
                            "protein": int(pro),
                            "carb": int(crb),
                            "fat": int(fat),
                            "available": True,
                        }
                    )
                    all_partner_tags = set(partner.get("badges", []))
                    all_partner_tags.update(chosen_tags)
                    partner["badges"] = list(all_partner_tags)

                    save_menus_to_db()
                    save_partners_to_db()
                    st.toast("Paket menu tersimpan permanen ke Google Sheets!")
                    st.rerun()
                else:
                    st.error("Nama paket dan deskripsi wajib diisi.")

    if not partner["menus"]:
        st.info("Belum ada paket menu. Tambahkan paket menu pertama Anda di atas.")

    for idx, m in enumerate(partner["menus"]):
        with st.container(border=True):
            c1, c2, c3 = st.columns([1.2, 2.8, 1.2])
            c1.image(m.get("img") or DEFAULT_COVER_IMG, use_container_width=True)
            c2.markdown(f"**{m['name']}** — {format_rupiah(m['price'])}/hari")
            c2.caption(m["desc"])
            if c3.button("Nonaktifkan" if m["available"] else "Aktifkan", key=f"mtog_{m['id']}", use_container_width=True):
                m["available"] = not m["available"]
                save_menus_to_db()
                st.rerun()
            if c3.button("Hapus", key=f"mdel_{m['id']}", use_container_width=True):
                partner["menus"].pop(idx)
                delete_sheet_row("menus", m["id"])
                st.rerun()


def mitra_reviews():
    partner = get_partner(st.session_state.active_partner_id)
    if not partner:
        render_partner_onboarding()
        return

    st.markdown("## ⭐ Ulasan Pelanggan")
    revs = [r for r in st.session_state.reviews if r["partner_id"] == partner["id"]]
    if not revs:
        st.info("Belum ada ulasan dari pelanggan.")
    for r in revs:
        with st.container(border=True):
            st.markdown(f"**{r['customer']}** · {r['menu']} · {'⭐' * r['rating']}")
            st.write(r["text"])
            if r.get("reply"):
                st.success(f"**Balasan Anda:** {r['reply']}")
            else:
                with st.form(f"rep_f_{r['id']}"):
                    rep = st.text_input("Tulis balasan...")
                    if st.form_submit_button("Kirim Balasan", type="primary"):
                        if rep.strip():
                            r["reply"] = rep.strip()
                            save_reviews_to_db()
                            st.rerun()


def mitra_finance():
    partner = get_partner(st.session_state.active_partner_id)
    if not partner:
        render_partner_onboarding()
        return

    st.markdown("## 💰 Keuangan & Pencairan Dana")
    f1, f2 = st.columns(2)
    f1.markdown(
        f'<div class="kpi-card"><div class="kpi-title">Saldo Siap Tarik</div>'
        f'<div class="kpi-value">{format_rupiah(partner["balance_available"])}</div></div>',
        unsafe_allow_html=True,
    )
    f2.markdown(
        f'<div class="kpi-card" style="border-left-color:#F57C00;"><div class="kpi-title">Dana Tertahan (Escrow)</div>'
        f'<div class="kpi-value">{format_rupiah(partner["balance_escrow"])}</div></div>',
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        st.markdown("### 🏦 Tarik Saldo ke Rekening / E-Wallet")
        if partner["balance_available"] < 50000:
            st.info(
                f"Saldo siap tarik saat ini **{format_rupiah(partner['balance_available'])}**. "
                "Minimal pencairan dana adalah Rp50.000."
            )
        else:
            c1, c2, c3 = st.columns([1.2, 1.5, 1.3])
            bank_opts = ["BCA", "Mandiri", "BRI", "BNI", "GoPay", "OVO", "DANA"]
            def_b = bank_opts.index(partner["bank_name"]) if partner["bank_name"] in bank_opts else 0
            dest_ch = c1.selectbox("Tujuan", bank_opts, index=def_b)
            dest_acc = c2.text_input("Nomor Rekening / E-Wallet", value=partner["bank_account"])
            avail = int(partner["balance_available"])
            wd_amt = c3.number_input("Nominal (Rp)", min_value=50000, max_value=avail, value=min(500000, avail), step=10000)
            if st.button("💸 Cairkan Dana", type="primary", use_container_width=True):
                if not dest_acc.strip():
                    st.error("Masukkan nomor rekening atau akun e-wallet tujuan.")
                else:
                    load_all_from_db(force=True)  # cek saldo TERBARU (cegah tarik ganda dari dua tab)
                    partner = get_partner(st.session_state.active_partner_id)
                    if not partner or partner["balance_available"] < wd_amt:
                        st.error("Saldo tidak mencukupi (data sudah berubah). Muat ulang halaman.")
                        return
                    partner["balance_available"] -= int(wd_amt)
                    st.session_state.payouts.insert(
                        0,
                        {
                            "partner_id": partner["id"],
                            "date": datetime.now().strftime("%d %b %Y"),
                            "ref": f"WD-{random.randint(100000, 999999)}",
                            "dest": f"{dest_ch} • {dest_acc.strip()}",
                            "amount": int(wd_amt),
                            "status": "Berhasil",
                        },
                    )
                    save_partners_to_db()
                    save_payouts_to_db()
                    st.toast("Pencairan dana berhasil diproses!")
                    st.rerun()

    st.markdown("### 📜 Riwayat Pencairan Dana")
    my_wd = [p for p in st.session_state.payouts if p["partner_id"] == partner["id"]]
    if not my_wd:
        st.info("Belum ada riwayat pencairan dana.")
    else:
        df = pd.DataFrame(my_wd)[["date", "ref", "dest", "amount", "status"]]
        df["amount"] = df["amount"].apply(format_rupiah)
        df.columns = ["Tanggal", "Referensi", "Tujuan", "Nominal", "Status"]
        st.dataframe(df, use_container_width=True, hide_index=True)


def mitra_settings():
    partner = get_partner(st.session_state.active_partner_id)
    if not partner:
        render_partner_onboarding()
        return

    st.markdown("## ⚙️ Profil & Lokasi Dapur Katering")
    with st.form("m_set_form"):
        nm = st.text_input("Nama Katering", value=partner["name"])
        ow = st.text_input("Nama Pemilik", value=partner["owner"])
        ph = st.text_input("Nomor WhatsApp Dapur", value=partner.get("phone", ""))
        op = st.toggle("Toko Buka Menerima Pesanan", value=partner["is_open"])
        lc = st.text_input("Alamat Lengkap Dapur", value=partner["loc"], placeholder="Contoh: Jl. Kalimasada Sekaran, Gunungpati, Semarang")
        rad = st.number_input("Radius Maksimal Pengantaran (km)", 1, 25, int(partner.get("max_radius", 5)), 1)
        find_pin = st.checkbox("Cari koordinat otomatis dari alamat teks dapur saat menyimpan", value=True)
        cc1, cc2 = st.columns(2)
        lat_in = cc1.number_input("Latitude Dapur", value=float(partner.get("lat", DEFAULT_COORDS[0])), format="%.6f")
        lon_in = cc2.number_input("Longitude Dapur", value=float(partner.get("lon", DEFAULT_COORDS[1])), format="%.6f")
        img_url = st.text_input("URL Foto Sampul Dapur", value=partner.get("img", ""))
        ds = st.text_area("Deskripsi Katering", value=partner["desc"])

        if st.form_submit_button("Simpan Pengaturan & Lokasi Dapur", type="primary"):
            load_all_from_db(force=True)
            partner = get_partner(st.session_state.active_partner_id) or partner
            new_lat, new_lon = lat_in, lon_in
            if find_pin and lc.strip():
                found_coords = geocode_address_free(lc.strip())
                if found_coords:
                    new_lat, new_lon = found_coords
            partner.update(
                {
                    "name": nm.strip(),
                    "owner": ow.strip(),
                    "phone": ph.strip(),
                    "is_open": op,
                    "loc": lc.strip(),
                    "lat": float(new_lat),
                    "lon": float(new_lon),
                    "max_radius": int(rad),
                    "img": img_url.strip() or DEFAULT_COVER_IMG,
                    "desc": ds.strip(),
                }
            )
            save_partners_to_db()
            st.toast("Pengaturan & lokasi dapur tersimpan permanen!")
            st.rerun()

    st.markdown("### 🗺️ Pratinjau Lokasi Dapur Katering")
    render_map_pin(partner.get("lat", DEFAULT_COORDS[0]), partner.get("lon", DEFAULT_COORDS[1]), partner["name"])


# ==========================================
# ROUTER UTAMA APLIKASI TERPADU
# ==========================================
if not st.session_state.authenticated:
    render_unified_auth()
else:
    render_unified_topbar()
    render_switch_prompt()
    if st.session_state.role == "pembeli":
        render_customer_nav()
        {
            "home": cust_home,
            "filter": cust_filter,
            "detail": cust_detail,
            "menu_detail": cust_menu_detail,
            "cart": cust_cart,
            "payment": cust_payment,
            "orders": cust_orders,
            "review": cust_review,
            "favorites": cust_favorites,
            "profile": cust_profile,
        }.get(st.session_state.cust_page, cust_home)()
    else:
        render_mitra_nav()
        {
            "dashboard": mitra_dashboard,
            "orders": mitra_orders,
            "menus": mitra_menus,
            "reviews": mitra_reviews,
            "finance": mitra_finance,
            "settings": mitra_settings,
        }.get(st.session_state.mitra_page, mitra_dashboard)()
