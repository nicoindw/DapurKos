import base64
import hashlib
import random
import urllib.parse
from datetime import datetime, timedelta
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
# SECURITY & OAUTH 2.0 GOOGLE HELPERS
# ==========================================
def hash_password(raw_password: str) -> str:
    return hashlib.sha256(raw_password.encode("utf-8")).hexdigest()


def get_google_oauth_config() -> dict:
    """Membaca kredensial Google OAuth dari st.secrets dan memvalidasi format Client ID."""
    try:
        client_id = st.secrets.get("GOOGLE_CLIENT_ID", "")
        client_secret = st.secrets.get("GOOGLE_CLIENT_SECRET", "")
        redirect_uri = st.secrets.get(
            "GOOGLE_REDIRECT_URI",
            "https://dapurkos-rmruc6hnqhqrdghfsvv2co.streamlit.app",
        )
        if not client_id and "auth" in st.secrets:
            auth_sec = st.secrets["auth"]
            if "redirect_uri" in auth_sec:
                redirect_uri = auth_sec["redirect_uri"].replace("/oauth2callback", "")
            if "google" in auth_sec:
                client_id = auth_sec["google"].get("client_id", "")
                client_secret = auth_sec["google"].get("client_secret", "")

        client_id = client_id.strip()
        client_secret = client_secret.strip()
        if (
            not client_id.endswith(".apps.googleusercontent.com")
            or "ISI_DENGAN" in client_id
            or "TEMPEL_" in client_id
        ):
            client_id = ""
            client_secret = ""

        return {
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": redirect_uri.strip().rstrip("/"),
        }
    except Exception:
        return {"client_id": "", "client_secret": "", "redirect_uri": ""}


def build_google_auth_url(role: str) -> str:
    cfg = get_google_oauth_config()
    params = {
        "client_id": cfg["client_id"],
        "redirect_uri": cfg["redirect_uri"],
        "response_type": "code",
        "scope": "openid email profile",
        "state": f"dapurkos_{role}",
        "prompt": "select_account",
        "access_type": "online",
    }
    return f"https://accounts.google.com/o/oauth2/v2/auth?{urllib.parse.urlencode(params)}"


def exchange_google_code(code: str) -> dict:
    """Menukar authorization code dari Google menjadi profil pengguna (email & nama)."""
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
    va_number = f"88010{random.randint(1000000000, 9999999999)}"
    qris_ref = f"QRIS-DK-{random.randint(100000, 999999)}"

    if not server_key or "XXXX" in server_key:
        return {
            "mode": "sandbox_simulator",
            "order_id": order_id,
            "redirect_url": None,
            "va_number": va_number,
            "qris_ref": qris_ref,
        }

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
        resp = requests.post(
            "https://app.sandbox.midtrans.com/snap/v1/transactions",
            json=payload,
            headers=headers,
            timeout=12,
        )
        data = resp.json()
        if resp.status_code in (200, 201) and "redirect_url" in data:
            return {
                "mode": "midtrans_live_sandbox",
                "order_id": order_id,
                "redirect_url": data["redirect_url"],
                "va_number": va_number,
                "qris_ref": qris_ref,
            }
    except Exception:
        pass

    return {
        "mode": "sandbox_simulator",
        "order_id": order_id,
        "redirect_url": None,
        "va_number": va_number,
        "qris_ref": qris_ref,
    }


def check_midtrans_status(order_id: str) -> str:
    server_key = get_midtrans_server_key()
    if not server_key or "XXXX" in server_key:
        return "pending"
    auth_token = base64.b64encode(f"{server_key}:".encode("utf-8")).decode("utf-8")
    try:
        resp = requests.get(
            f"https://api.sandbox.midtrans.com/v2/{order_id}/status",
            headers={"Accept": "application/json", "Authorization": f"Basic {auth_token}"},
            timeout=10,
        )
        if resp.status_code == 200:
            return resp.json().get("transaction_status", "pending")
    except Exception:
        pass
    return "pending"


# ==========================================
# DATA MASTER TERPADU (MITRA, MENU, PESANAN)
# ==========================================
INITIAL_PARTNERS = {
    1: {
        "id": 1,
        "name": "Dapur Sehat Ibu Ani",
        "owner": "Ibu Ani Suryani",
        "email": "ibu.ani@dapurkos.id",
        "phone": "0812-1111-2222",
        "password_hash": hash_password("mitra123"),
        "provider": "email",
        "rating": 4.8,
        "reviews_count": 234,
        "distance": 1.2,
        "halal": True,
        "img": "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=600&h=400&fit=crop",
        "loc": "Jl. Margonda Raya No.45, Depok",
        "max_radius": 5,
        "is_open": True,
        "desc": "Catering rumahan dengan menu sehat dan bergizi. Menggunakan bahan organik pilihan, cocok untuk anak kos yang ingin makan sehat tanpa ribet.",
        "badges": ["High Protein", "Dairy-Free"],
        "balance_available": 2450000,
        "balance_escrow": 210000,
        "bank_name": "BCA",
        "bank_account": "8820192831 a.n. Ani Suryani",
        "menus": [
            {
                "id": 101,
                "name": "Paket High Protein A",
                "desc": "Ayam panggang, nasi merah, sayur bayam, telur rebus. Tinggi protein untuk mendukung aktivitasmu.",
                "price": 30000,
                "img": "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=600&h=400&fit=crop",
                "tags": ["High Protein"],
                "allergens": ["Dairy-Free"],
                "cal": 450,
                "protein": 35,
                "carb": 40,
                "fat": 15,
                "available": True,
            },
            {
                "id": 102,
                "name": "Paket High Protein B",
                "desc": "Ikan salmon, kentang tumbuk, brokoli panggang. Menu premium kaya omega-3.",
                "price": 40000,
                "img": "https://images.unsplash.com/photo-1467003909585-2f8a72700288?w=600&h=400&fit=crop",
                "tags": ["High Protein"],
                "allergens": ["Nut-Free"],
                "cal": 520,
                "protein": 42,
                "carb": 35,
                "fat": 18,
                "available": True,
            },
            {
                "id": 103,
                "name": "Paket Hemat Sehat",
                "desc": "Ayam kukus bumbu rempah, nasi putih, tumis kangkung, tahu goreng.",
                "price": 22000,
                "img": "https://images.unsplash.com/photo-1490645935967-10de6ba17061?w=600&h=400&fit=crop",
                "tags": ["Rendah Kalori"],
                "allergens": [],
                "cal": 380,
                "protein": 28,
                "carb": 45,
                "fat": 10,
                "available": True,
            },
        ],
    },
    2: {
        "id": 2,
        "name": "GreenBowl Catering",
        "owner": "Raka Pratama",
        "email": "greenbowl@dapurkos.id",
        "phone": "0813-3333-4444",
        "password_hash": hash_password("mitra123"),
        "provider": "email",
        "rating": 4.9,
        "reviews_count": 512,
        "distance": 0.8,
        "halal": True,
        "img": "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=600&h=400&fit=crop",
        "loc": "Jl. Kenari No.8, Beji, Depok",
        "max_radius": 6,
        "is_open": True,
        "desc": "100% plant-based catering. Menu kreatif berbasis tumbuhan yang lezat dan bernutrisi tinggi. Tersertifikasi halal.",
        "badges": ["Vegan", "Gluten-Free"],
        "balance_available": 3820000,
        "balance_escrow": 490000,
        "bank_name": "Mandiri",
        "bank_account": "1330019283746 a.n. Raka Pratama",
        "menus": [
            {
                "id": 201,
                "name": "Paket Vegan Delight",
                "desc": "Buddha bowl dengan quinoa, edamame, avocado, hummus, dan sayuran segar.",
                "price": 35000,
                "img": "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=600&h=400&fit=crop",
                "tags": ["Vegan", "Gluten-Free"],
                "allergens": ["Dairy-Free", "Nut-Free"],
                "cal": 420,
                "protein": 18,
                "carb": 55,
                "fat": 14,
                "available": True,
            },
            {
                "id": 202,
                "name": "Paket Green Power",
                "desc": "Smoothie bowl hijau, salad kacang merah, roti gandum toasted.",
                "price": 32000,
                "img": "https://images.unsplash.com/photo-1498837167922-ddd27525d352?w=600&h=400&fit=crop",
                "tags": ["Vegan"],
                "allergens": ["Gluten-Free"],
                "cal": 350,
                "protein": 15,
                "carb": 50,
                "fat": 10,
                "available": True,
            },
        ],
    },
    3: {
        "id": 3,
        "name": "NutriBox",
        "owner": "Dina Kartika",
        "email": "nutribox@dapurkos.id",
        "phone": "0815-5555-6666",
        "password_hash": hash_password("mitra123"),
        "provider": "email",
        "rating": 4.7,
        "reviews_count": 189,
        "distance": 2.1,
        "halal": True,
        "img": "https://images.unsplash.com/photo-1490645935967-10de6ba17061?w=600&h=400&fit=crop",
        "loc": "Jl. UI Timur No.22, Depok",
        "max_radius": 5,
        "is_open": True,
        "desc": "Catering diet terjangkau untuk mahasiswa. Menu bergizi dengan porsi pas dan kalori terkontrol.",
        "badges": ["Rendah Kalori", "Vegetarian"],
        "balance_available": 1750000,
        "balance_escrow": 0,
        "bank_name": "BRI",
        "bank_account": "034101009988502 a.n. Dina Kartika",
        "menus": [
            {
                "id": 301,
                "name": "Paket Rendah Kalori A",
                "desc": "Salad ayam dengan dressing rendah lemak, buah segar, dan air infused lemon.",
                "price": 28000,
                "img": "https://images.unsplash.com/photo-1490645935967-10de6ba17061?w=600&h=400&fit=crop",
                "tags": ["Rendah Kalori"],
                "allergens": [],
                "cal": 300,
                "protein": 22,
                "carb": 30,
                "fat": 8,
                "available": True,
            },
            {
                "id": 302,
                "name": "Paket Rendah Kalori B",
                "desc": "Sup ayam sayuran, roti gandum, buah potong segar.",
                "price": 25000,
                "img": "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=600&h=400&fit=crop",
                "tags": ["Rendah Kalori", "Vegetarian"],
                "allergens": ["Dairy-Free"],
                "cal": 280,
                "protein": 20,
                "carb": 35,
                "fat": 6,
                "available": True,
            },
        ],
    },
    4: {
        "id": 4,
        "name": "KetoKitchen",
        "owner": "Chef Hendra",
        "email": "ketokitchen@dapurkos.id",
        "phone": "0817-7777-8888",
        "password_hash": hash_password("mitra123"),
        "provider": "email",
        "rating": 4.6,
        "reviews_count": 156,
        "distance": 3.5,
        "halal": True,
        "img": "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=600&h=400&fit=crop",
        "loc": "Jl. Sawangan Raya No.15, Depok",
        "max_radius": 7,
        "is_open": True,
        "desc": "Spesialis menu keto dan low carb. Makanan tinggi lemak sehat, rendah karbohidrat untuk metabolisme optimal.",
        "badges": ["Diet Keto", "Low Carb"],
        "balance_available": 2900000,
        "balance_escrow": 0,
        "bank_name": "BNI",
        "bank_account": "0981234567 a.n. Hendra Wijaya",
        "menus": [
            {
                "id": 401,
                "name": "Paket Keto Premium",
                "desc": "Steak tenderloin, salad alpukat, keju panggang, almond butter.",
                "price": 45000,
                "img": "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=600&h=400&fit=crop",
                "tags": ["Diet Keto", "Low Carb"],
                "allergens": [],
                "cal": 600,
                "protein": 35,
                "carb": 10,
                "fat": 48,
                "available": True,
            }
        ],
    },
}

INITIAL_UNIFIED_ORDERS = [
    {
        "order_id": "#DK-20261128-001",
        "partner_id": 1,
        "catering_name": "Dapur Sehat Ibu Ani",
        "menu_id": 101,
        "menu_name": "Paket High Protein A",
        "customer_email": "rina.sari@email.com",
        "customer_name": "Rina Sari",
        "customer_phone": "0812-3456-7890",
        "address": "Kost Mawar, Jl. Margonda Raya No.12, Depok",
        "duration_days": 7,
        "current_day": 3,
        "delivery_slot": "06:00 - 08:00 WIB",
        "start_date": "25 Nov 2026",
        "notes": "Porsi nasi merah standar, alergi produk susu.",
        "total": 210000,
        "payment_method": "GoPay",
        "payment_status": "Lunas (Terverifikasi)",
        "status": "Aktif",
        "daily_status": "Sedang Dimasak",
        "img": "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=400&h=300&fit=crop",
    },
    {
        "order_id": "#DK-20261128-003",
        "partner_id": 2,
        "catering_name": "GreenBowl Catering",
        "menu_id": 201,
        "menu_name": "Paket Vegan Delight",
        "customer_email": "rina.sari@email.com",
        "customer_name": "Rina Sari",
        "customer_phone": "0812-3456-7890",
        "address": "Kost Mawar, Jl. Margonda Raya No.12, Depok",
        "duration_days": 14,
        "current_day": 12,
        "delivery_slot": "06:00 - 08:00 WIB",
        "start_date": "16 Nov 2026",
        "notes": "Tanpa bawang bombay mentah.",
        "total": 490000,
        "payment_method": "Virtual Account (BCA / Mandiri / BRI / BNI)",
        "payment_status": "Lunas (Terverifikasi)",
        "status": "Aktif",
        "daily_status": "Sedang Dikirim",
        "img": "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=400&h=300&fit=crop",
    },
    {
        "order_id": "#DK-20261128-105",
        "partner_id": 1,
        "catering_name": "Dapur Sehat Ibu Ani",
        "menu_id": 102,
        "menu_name": "Paket High Protein B",
        "customer_email": "nadia@email.com",
        "customer_name": "Nadia Putri",
        "customer_phone": "0812-8899-1122",
        "address": "Kost Putri Melati, Jl. Kober No.14, Beji, Depok",
        "duration_days": 14,
        "current_day": 0,
        "delivery_slot": "06:00 - 08:00 WIB",
        "start_date": "29 Nov 2026",
        "notes": "Tolong tanpa sambal dan tanpa kacang ya Kak.",
        "total": 492800,
        "payment_method": "QRIS (Semua E-Wallet & M-Banking)",
        "payment_status": "Lunas (Terverifikasi)",
        "status": "Baru",
        "daily_status": "Menunggu Konfirmasi Mitra",
        "img": "https://images.unsplash.com/photo-1467003909585-2f8a72700288?w=400&h=300&fit=crop",
    },
    {
        "order_id": "#DK-20261110-019",
        "partner_id": 3,
        "catering_name": "NutriBox",
        "menu_id": 302,
        "menu_name": "Paket Rendah Kalori B",
        "customer_email": "rina.sari@email.com",
        "customer_name": "Rina Sari",
        "customer_phone": "0812-3456-7890",
        "address": "Kost Mawar, Jl. Margonda Raya No.12, Depok",
        "duration_days": 7,
        "current_day": 7,
        "delivery_slot": "11:00 - 13:00 WIB",
        "start_date": "03 Nov 2026",
        "notes": "-",
        "total": 245000,
        "payment_method": "OVO",
        "payment_status": "Lunas (Terverifikasi)",
        "status": "Selesai",
        "daily_status": "Selesai",
        "img": "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=400&h=300&fit=crop",
    },
]

INITIAL_REVIEWS = [
    {
        "id": 1,
        "partner_id": 1,
        "customer": "Budi Santoso",
        "menu": "Paket High Protein A",
        "rating": 5,
        "date": "20 Nov 2026",
        "text": "Makanannya enak banget! Porsi pas, bumbunya mantap. Sudah langganan 3 bulan dan selalu puas.",
        "reply": "Terima kasih banyak Kak Budi sudah setia berlangganan di Dapur Sehat Ibu Ani! Sehat selalu ya.",
    },
    {
        "id": 2,
        "partner_id": 1,
        "customer": "Dewi Lestari",
        "menu": "Paket Hemat Sehat",
        "rating": 4,
        "date": "18 Nov 2026",
        "text": "Menu variatif dan sehat. Sayangnya kadang nasi agak sedikit lembek, tapi lauknya juara.",
        "reply": "",
    },
    {
        "id": 3,
        "partner_id": 2,
        "customer": "Siti Nurhaliza",
        "menu": "Paket Vegan Delight",
        "rating": 5,
        "date": "21 Nov 2026",
        "text": "Buddha bowl-nya segar banget, hummus-nya creamy dan tidak eneg. Packaging juga ramah lingkungan.",
        "reply": "",
    },
]

INITIAL_PAYOUTS = [
    {"partner_id": 1, "date": "20 Nov 2026", "ref": "IRIS-882910", "dest": "BCA •••• 2831", "amount": 1500000, "status": "Berhasil"},
    {"partner_id": 2, "date": "19 Nov 2026", "ref": "IRIS-882401", "dest": "Mandiri •••• 3746", "amount": 2500000, "status": "Berhasil"},
]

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
# SESSION STATE & OAUTH CALLBACK HANDLER
# ==========================================
def init_state():
    default_customers = {
        "rina.sari@email.com": {
            "name": "Rina Sari",
            "email": "rina.sari@email.com",
            "phone": "0812-3456-7890",
            "password_hash": hash_password("123456"),
            "provider": "email",
            "address_label": "Kost Mawar",
            "address_full": "Jl. Margonda Raya No.12, Depok, Jawa Barat 16424",
            "payment_default": "GoPay",
            "diet_pref": ["High Protein"],
        }
    }
    defaults = {
        "authenticated": False,
        "role": "pembeli",
        "show_google_picker": False,
        "customers": default_customers,
        "partners": INITIAL_PARTNERS,
        "active_customer": dict(default_customers["rina.sari@email.com"]),
        "active_partner_id": 1,
        "cust_page": "home",
        "mitra_page": "dashboard",
        "favorites": {1, 2},
        "cart": [],
        "pending_payment": None,
        "selected_catering_id": 1,
        "selected_menu_id": 101,
        "review_target": {"partner_id": 3, "menu": "Paket Rendah Kalori B", "catering": "NutriBox"},
        "home_category": "Semua",
        "filter_query": "",
        "filter_diets": ["Semua"],
        "filter_dairy_free": False,
        "filter_nut_free": False,
        "filter_gluten_free": False,
        "filter_halal": False,
        "filter_rating": 3.0,
        "filter_price": 60000,
        "filter_dist": 5,
        "orders": INITIAL_UNIFIED_ORDERS,
        "reviews": INITIAL_REVIEWS,
        "payouts": INITIAL_PAYOUTS,
        "oauth_error": "",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


init_state()


def login_as_customer(email: str, name: str, provider: str = "email"):
    em = email.strip().lower()
    if em not in st.session_state.customers:
        st.session_state.customers[em] = {
            "name": name,
            "email": em,
            "phone": "0812-0000-0000",
            "password_hash": "",
            "provider": provider,
            "address_label": "Kost Saya",
            "address_full": "Jl. Margonda Raya, Depok, Jawa Barat",
            "payment_default": "GoPay",
            "diet_pref": ["High Protein"],
        }
    else:
        st.session_state.customers[em]["provider"] = provider
    st.session_state.active_customer = dict(st.session_state.customers[em])
    st.session_state.role = "pembeli"
    st.session_state.authenticated = True
    st.session_state.cust_page = "home"


def login_as_partner(email: str, name: str, provider: str = "email"):
    em = email.strip().lower()
    existing = next((p for p in st.session_state.partners.values() if p["email"].lower() == em), None)
    if existing:
        existing["provider"] = provider
        st.session_state.active_partner_id = existing["id"]
    else:
        new_id = max(st.session_state.partners.keys(), default=0) + 1
        alias = name.split()[0] if name else "Mitra"
        st.session_state.partners[new_id] = {
            "id": new_id,
            "name": f"Dapur {alias}",
            "owner": name or "Mitra DapurKos",
            "email": em,
            "phone": "0812-0000-0000",
            "password_hash": "",
            "provider": provider,
            "rating": 5.0,
            "reviews_count": 0,
            "distance": 1.0,
            "halal": True,
            "img": "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=600&h=400&fit=crop",
            "loc": "Jl. Margonda Raya, Depok",
            "max_radius": 5,
            "is_open": True,
            "desc": "Katering sehat mitra baru DapurKos.id untuk mahasiswa dan anak kos.",
            "badges": ["High Protein"],
            "balance_available": 0,
            "balance_escrow": 0,
            "bank_name": "BCA",
            "bank_account": f"8800112233 a.n. {name}",
            "menus": [],
        }
        st.session_state.active_partner_id = new_id
    st.session_state.role = "mitra"
    st.session_state.authenticated = True
    st.session_state.mitra_page = "dashboard"


# Tangkap callback Google OAuth 2.0 jika URL memiliki ?code=...
if "code" in st.query_params and not st.session_state.authenticated:
    auth_code = st.query_params.get("code")
    oauth_state = st.query_params.get("state", "dapurkos_pembeli")
    target_role = "mitra" if "mitra" in oauth_state else "pembeli"
    try:
        profile = exchange_google_code(auth_code)
        g_email = profile.get("email", "")
        g_name = profile.get("name", "Pengguna Google")
        st.query_params.clear()
        if g_email:
            if target_role == "mitra":
                login_as_partner(g_email, g_name, provider="google")
            else:
                login_as_customer(g_email, g_name, provider="google")
            st.rerun()
    except Exception as exc:
        st.query_params.clear()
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
.promo-box {
    border-radius: 14px;
    padding: 18px;
    color: white;
    min-height: 140px;
    box-shadow: 0 3px 10px rgba(0,0,0,0.08);
}
.promo-green { background: linear-gradient(135deg, #15421F, #2E7D32); }
.promo-orange { background: linear-gradient(135deg, #E65100, #F57C00); }
.promo-blue { background: linear-gradient(135deg, #1565C0, #42A5F5); }
.promo-box h4 { margin: 0 0 6px 0; color: white; font-size: 1.05rem; font-weight: 700; }
.promo-box p { margin: 0; font-size: 0.83rem; opacity: 0.92; }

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

.payment-box {
    background: #F8F9FA;
    border: 2px dashed #15421F;
    border-radius: 14px;
    padding: 20px;
    text-align: center;
    margin: 14px 0;
}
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
def format_rupiah(amount: int) -> str:
    return f"Rp{amount:,.0f}".replace(",", ".")


def get_partner(partner_id: int) -> dict:
    return st.session_state.partners.get(partner_id, list(st.session_state.partners.values())[0])


def get_partner_min_price(partner: dict) -> int:
    avail = [m["price"] for m in partner["menus"] if m.get("available", True)]
    return min(avail) if avail else 25000


def get_menu(partner_id: int, menu_id: int) -> dict:
    p = get_partner(partner_id)
    if not p["menus"]:
        return {}
    return next((m for m in p["menus"] if m["id"] == menu_id), p["menus"][0])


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

    if st.session_state.oauth_error:
        st.error(st.session_state.oauth_error)
        st.session_state.oauth_error = ""

    _, center, _ = st.columns([0.5, 2.4, 0.5])
    with center:
        # 1. Pilih Peran Akun
        st.markdown("#### 1️⃣ Pilih Peran Akun")
        role_choice = st.radio(
            "Masuk sebagai:",
            ["🛍️ Pembeli (Anak Kos / Pelanggan)", "👨‍🍳 Mitra Katering (Pemilik Dapur)"],
            horizontal=True,
            label_visibility="collapsed",
        )
        selected_role = "mitra" if "Mitra" in role_choice else "pembeli"

        # 2. Masuk dengan Google (Pilih Akun Terlebih Dahulu)
        with st.container(border=True):
            st.markdown("#### 2️⃣ Masuk dengan Akun Google")
            g_cfg = get_google_oauth_config()

            if g_cfg["client_id"] and g_cfg["client_secret"]:
                auth_url = build_google_auth_url(selected_role)
                st.link_button(
                    f"🔵 Pilih Akun Google & Masuk ({'Mitra' if selected_role == 'mitra' else 'Pembeli'})",
                    url=auth_url,
                    type="primary",
                    use_container_width=True,
                )
                st.caption("Kamu akan diarahkan ke halaman Google untuk memilih akun terlebih dahulu.")
            else:
                if not st.session_state.show_google_picker:
                    if st.button(
                        f"🔵 Pilih Akun Google ({'Mitra' if selected_role == 'mitra' else 'Pembeli'})",
                        type="primary",
                        use_container_width=True,
                    ):
                        st.session_state.show_google_picker = True
                        st.rerun()
                else:
                    st.markdown("**Pilih akun Google untuk melanjutkan ke DapurKos.id:**")
                    if selected_role == "pembeli":
                        saved_accounts = [
                            ("Rina Sari", "rina.sari@email.com"),
                            ("Nicolas Indra Dewa", "nicodewa@students.unnes.ac.id"),
                            ("Nadia Putri", "nadia.putri@gmail.com"),
                        ]
                        for c_em, c_data in st.session_state.customers.items():
                            if not any(em == c_em for _, em in saved_accounts):
                                saved_accounts.append((c_data["name"], c_em))
                    else:
                        saved_accounts = [
                            (f"{p['owner']} ({p['name']})", p["email"])
                            for p in st.session_state.partners.values()
                        ]

                    for acc_name, acc_email in saved_accounts:
                        col_info, col_btn = st.columns([3, 1.2])
                        with col_info:
                            st.markdown(f"**👤 {acc_name}**  \n`{acc_email}`")
                        with col_btn:
                            if st.button("Pilih Akun", key=f"gpick_{selected_role}_{acc_email}", use_container_width=True):
                                st.session_state.show_google_picker = False
                                if selected_role == "mitra":
                                    login_as_partner(acc_email, acc_name.split(" (")[0], provider="google")
                                else:
                                    login_as_customer(acc_email, acc_name, provider="google")
                                st.rerun()

                    st.divider()
                    with st.form("custom_google_account_form"):
                        st.markdown("**➕ Gunakan akun Google lain**")
                        new_g_name = st.text_input("Nama Tampilan Google", placeholder="Contoh: Budi Santoso")
                        new_g_email = st.text_input("Alamat Email Google", placeholder="contoh@gmail.com")
                        fc1, fc2 = st.columns(2)
                        with fc1:
                            if st.form_submit_button("Lanjutkan dengan Akun Ini", type="primary", use_container_width=True):
                                if new_g_email.strip():
                                    em = new_g_email.strip().lower()
                                    nm = new_g_name.strip() or em.split("@")[0].replace(".", " ").title()
                                    st.session_state.show_google_picker = False
                                    if selected_role == "mitra":
                                        login_as_partner(em, nm, provider="google")
                                    else:
                                        login_as_customer(em, nm, provider="google")
                                    st.rerun()
                                else:
                                    st.error("Masukkan alamat email Google terlebih dahulu.")
                        with fc2:
                            if st.form_submit_button("Batal", use_container_width=True):
                                st.session_state.show_google_picker = False
                                st.rerun()

        # 3. Login & Register Manual
        tab_in, tab_up = st.tabs(["🔑 Masuk dengan Email & Sandi", "📝 Daftar Akun Baru"])

        with tab_in:
            with st.form("unified_login_form"):
                def_em = "ibu.ani@dapurkos.id" if selected_role == "mitra" else "rina.sari@email.com"
                def_pw = "mitra123" if selected_role == "mitra" else "123456"
                in_email = st.text_input("Email", value=def_em)
                in_pass = st.text_input("Kata Sandi", value=def_pw, type="password")
                st.caption(
                    "💡 **Akun Demo:** Pembeli (`rina.sari@email.com` / `123456`) • "
                    "Mitra (`ibu.ani@dapurkos.id` / `mitra123`)"
                )

                if st.form_submit_button("Masuk Sekarang", type="primary", use_container_width=True):
                    em_clean = in_email.strip().lower()
                    if selected_role == "mitra":
                        found_p = next(
                            (p for p in st.session_state.partners.values() if p["email"].lower() == em_clean),
                            None,
                        )
                        if found_p and found_p["password_hash"] == hash_password(in_pass):
                            st.session_state.active_partner_id = found_p["id"]
                            st.session_state.role = "mitra"
                            st.session_state.authenticated = True
                            st.rerun()
                        else:
                            st.error("Email atau kata sandi Mitra Katering tidak cocok.")
                    else:
                        found_c = st.session_state.customers.get(em_clean)
                        if found_c and found_c["password_hash"] == hash_password(in_pass):
                            st.session_state.active_customer = dict(found_c)
                            st.session_state.role = "pembeli"
                            st.session_state.authenticated = True
                            st.rerun()
                        else:
                            st.error("Email atau kata sandi Pembeli tidak cocok.")

        with tab_up:
            if selected_role == "pembeli":
                with st.form("reg_customer_form"):
                    c_name = st.text_input("Nama Lengkap", placeholder="Contoh: Budi Santoso")
                    c_email = st.text_input("Email", placeholder="budi@email.com")
                    c_phone = st.text_input("Nomor WhatsApp", placeholder="0812-xxxx-xxxx")
                    c_addr_lbl = st.text_input("Nama Kost / Asrama", value="Kost Putra Melati")
                    c_addr_full = st.text_input("Alamat Lengkap", value="Jl. Margonda Raya No.20, Depok")
                    c_pass = st.text_input("Buat Kata Sandi", type="password")
                    if st.form_submit_button("Daftar sebagai Pembeli", type="primary", use_container_width=True):
                        em = c_email.strip().lower()
                        if not c_name.strip() or not em or not c_pass:
                            st.error("Nama, email, dan kata sandi wajib diisi.")
                        elif em in st.session_state.customers:
                            st.error("Email sudah terdaftar.")
                        else:
                            st.session_state.customers[em] = {
                                "name": c_name.strip(),
                                "email": em,
                                "phone": c_phone.strip() or "0812-0000-0000",
                                "password_hash": hash_password(c_pass),
                                "provider": "email",
                                "address_label": c_addr_lbl.strip() or "Kost Saya",
                                "address_full": c_addr_full.strip() or "Depok, Jawa Barat",
                                "payment_default": "GoPay",
                                "diet_pref": ["High Protein"],
                            }
                            login_as_customer(em, c_name.strip(), provider="email")
                            st.rerun()
            else:
                with st.form("reg_partner_form"):
                    p_store = st.text_input("Nama Katering / Dapur", placeholder="Contoh: Dapur Sehat Nusantara")
                    p_owner = st.text_input("Nama Pemilik / PIC", placeholder="Contoh: Siti Rahmawati")
                    p_email = st.text_input("Email Usaha", placeholder="dapur@email.com")
                    p_phone = st.text_input("Nomor WhatsApp Dapur", placeholder="0812-xxxx-xxxx")
                    p_loc = st.text_input("Alamat Dapur", value="Jl. Margonda Raya No.10, Depok")
                    p_bank = st.selectbox("Rekening / E-Wallet Payout", ["BCA", "Mandiri", "BRI", "BNI", "GoPay", "OVO", "DANA"])
                    p_acc = st.text_input("Nomor Rekening / No. HP & Atas Nama", placeholder="1234567890 a.n. Siti")
                    p_pass = st.text_input("Buat Kata Sandi", type="password")
                    if st.form_submit_button("Daftar sebagai Mitra Katering", type="primary", use_container_width=True):
                        em = p_email.strip().lower()
                        if not p_store.strip() or not em or not p_pass:
                            st.error("Nama katering, email, dan kata sandi wajib diisi.")
                        elif any(p["email"].lower() == em for p in st.session_state.partners.values()):
                            st.error("Email mitra sudah terdaftar.")
                        else:
                            new_id = max(st.session_state.partners.keys(), default=0) + 1
                            st.session_state.partners[new_id] = {
                                "id": new_id,
                                "name": p_store.strip(),
                                "owner": p_owner.strip() or "Mitra DapurKos",
                                "email": em,
                                "phone": p_phone.strip() or "0812-0000-0000",
                                "password_hash": hash_password(p_pass),
                                "provider": "email",
                                "rating": 5.0,
                                "reviews_count": 0,
                                "distance": 1.0,
                                "halal": True,
                                "img": "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=600&h=400&fit=crop",
                                "loc": p_loc.strip(),
                                "max_radius": 5,
                                "is_open": True,
                                "desc": f"Katering sehat {p_store.strip()} di DapurKos.id.",
                                "badges": ["High Protein"],
                                "balance_available": 0,
                                "balance_escrow": 0,
                                "bank_name": p_bank,
                                "bank_account": p_acc.strip() or "Belum diisi",
                                "menus": [],
                            }
                            st.session_state.active_partner_id = new_id
                            st.session_state.role = "mitra"
                            st.session_state.authenticated = True
                            st.rerun()


# ==========================================
# TOP BAR TERPADU (BISA SWITCH MODE & LOGOUT)
# ==========================================
def render_unified_topbar():
    is_mitra = st.session_state.role == "mitra"
    if is_mitra:
        partner = get_partner(st.session_state.active_partner_id)
        title_line = f"🏪 {partner['name']} (PIC: {partner['owner']})"
        sub_line = f"📍 {partner['loc']} · ⭐ {partner['rating']} · {'🟢 Buka' if partner['is_open'] else '🔴 Tutup'}"
        role_label = "MODE MITRA KATERING"
    else:
        cust = st.session_state.active_customer
        title_line = f"👋 Halo, {cust['name']}"
        sub_line = f"📍 {cust['address_label']}, {cust['address_full']}"
        role_label = "MODE PEMBELI"

    col_left, col_right = st.columns([3.8, 1.4])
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
            st.session_state.role = "pembeli" if is_mitra else "mitra"
            st.rerun()
        if st.button("🚪 Keluar (Logout)", key="logout_btn", use_container_width=True):
            st.session_state.authenticated = False
            st.session_state.show_google_picker = False
            st.query_params.clear()
            st.rerun()


# ==============================================================================
# BAGIAN A: ANTARMUKA PEMBELI (PELANGGAN)
# ==============================================================================
def render_customer_nav():
    cust = st.session_state.active_customer
    my_active_orders = [
        o for o in st.session_state.orders if o["customer_email"] == cust["email"] and o["status"] != "Selesai"
    ]
    nav_items = [
        ("home", "🏠 Beranda"),
        ("filter", "🔍 Cari & Filter"),
        ("cart", f"🛒 Keranjang ({len(st.session_state.cart)})"),
        ("orders", f"📦 Pesanan ({len(my_active_orders)})"),
        ("favorites", f"❤️ Favorit ({len(st.session_state.favorites)})"),
        ("profile", "👤 Profil"),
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
    with st.container(border=True):
        st.image(p["img"], use_container_width=True)
        badges_html = "".join(f'<span class="badge-pill">{b}</span>' for b in p["badges"])
        if not p.get("is_open", True):
            badges_html += '<span class="badge-red">Tutup Sementara</span>'
        st.markdown(badges_html, unsafe_allow_html=True)
        st.markdown(f"**{p['name']}**")
        st.caption(f"⭐ {p['rating']} ({p['reviews_count']} review) · 📍 {p['distance']} km")
        st.markdown(
            f'<div class="price-tag">{format_rupiah(min_price)} <span style="font-size:0.78rem;color:#6c757d;font-weight:400;">/ hari</span></div>',
            unsafe_allow_html=True,
        )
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

    p1, p2, p3 = st.columns(3)
    with p1:
        st.markdown(
            '<div class="promo-box promo-green"><h4>🎉 Diskon 30% Minggu Ini!</h4>'
            "<p>Langganan 1 bulan paket diet sehat, mulai Rp25rb/hari.</p></div>",
            unsafe_allow_html=True,
        )
    with p2:
        st.markdown(
            '<div class="promo-box promo-orange"><h4>🔥 Gratis Ongkir!</h4>'
            "<p>Untuk langganan 7 hari pertama catering baru.</p></div>",
            unsafe_allow_html=True,
        )
    with p3:
        st.markdown(
            '<div class="promo-box promo-blue"><h4>💪 Challenge Sehat 30 Hari</h4>'
            "<p>Ikuti tantangan diet sehat dan dapatkan hadiah menarik!</p></div>",
            unsafe_allow_html=True,
        )

    st.markdown("### 🥗 Kategori Diet")
    cat_labels = [f"{icon} {name}" for name, icon in DIET_CATEGORIES]
    idx_cur = next((i for i, (n, _) in enumerate(DIET_CATEGORIES) if n == st.session_state.home_category), 0)
    chosen_lbl = st.radio("Kategori", cat_labels, index=idx_cur, horizontal=True, label_visibility="collapsed")
    chosen_cat = chosen_lbl.split(" ", 1)[1]
    st.session_state.home_category = chosen_cat

    all_partners = list(st.session_state.partners.values())
    pop_list = all_partners if chosen_cat == "Semua" else [p for p in all_partners if chosen_cat in p["badges"]]

    st.markdown("### Catering Populer 🔥")
    if not pop_list:
        st.info(f"Belum ada catering pada kategori **{chosen_cat}**.")
    else:
        cols = st.columns(2)
        for i, p in enumerate(pop_list):
            with cols[i % 2]:
                render_catering_card(p, "pop")

    st.markdown("### Terdekat dari Kamu 📍")
    near_list = sorted(all_partners, key=lambda x: x["distance"])[:4]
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
        min_r = sc1.slider("Rating Minimum", 1.0, 5.0, float(st.session_state.filter_rating), 0.5)
        max_p = sc2.slider("Harga Maks/hari", 15000, 100000, int(st.session_state.filter_price), 5000)
        max_d = sc3.slider("Jarak Maks (km)", 1, 15, int(st.session_state.filter_dist), 1)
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
                or any(ql in b.lower() for b in p["badges"])
                or any(ql in m["name"].lower() for m in p["menus"])
            ):
                continue
        if diets and "Semua" not in diets and not any(b in diets for b in p["badges"]):
            continue
        if req_tags:
            all_t = set(p["badges"])
            for m in p["menus"]:
                all_t.update(m["allergens"])
            if not all(r in all_t for r in req_tags):
                continue
        if get_partner_min_price(p) > max_p or p["rating"] < min_r or p["distance"] > max_d:
            continue
        results.append(p)

    st.markdown(f"### Hasil ({len(results)} catering)")
    cols = st.columns(2)
    for i, p in enumerate(results):
        with cols[i % 2]:
            render_catering_card(p, "flt")


def cust_detail():
    p = get_partner(st.session_state.selected_catering_id)
    if st.button("← Kembali ke Beranda"):
        st.session_state.cust_page = "home"
        st.rerun()

    st.image(p["img"], use_container_width=True)
    st.markdown(f"## {p['name']}")
    st.markdown(f"⭐ **{p['rating']}** ({p['reviews_count']} review) · 📍 **{p['distance']} km** · {p['loc']}")
    st.markdown("".join(f'<span class="badge-pill">{b}</span>' for b in p["badges"]), unsafe_allow_html=True)
    st.write(p["desc"])

    t_menu, t_rev, t_info = st.tabs(["🍱 Daftar Paket Menu", "⭐ Ulasan Pelanggan", "ℹ️ Info Dapur"])
    with t_menu:
        avail_menus = [m for m in p["menus"] if m.get("available", True)]
        if not avail_menus:
            st.info("Katering ini belum memiliki paket menu aktif.")
        for m in avail_menus:
            with st.container(border=True):
                c1, c2 = st.columns([1, 2.2])
                with c1:
                    st.image(m["img"], use_container_width=True)
                with c2:
                    st.markdown(f"**{m['name']}**")
                    st.caption(m["desc"])
                    tags_h = "".join(f'<span class="badge-pill">{t}</span>' for t in m["tags"])
                    all_h = "".join(f'<span class="badge-warn">⚠️ {a}</span>' for a in m["allergens"])
                    st.markdown(tags_h + all_h, unsafe_allow_html=True)
                    st.markdown(f'<div class="price-tag">{format_rupiah(m["price"])} / hari</div>', unsafe_allow_html=True)
                    if st.button("Pilih Durasi Langganan →", key=f"sel_m_{m['id']}", type="primary"):
                        st.session_state.selected_menu_id = m["id"]
                        st.session_state.cust_page = "menu_detail"
                        st.rerun()

    with t_rev:
        revs = [r for r in st.session_state.reviews if r["partner_id"] == p["id"]]
        if not revs:
            st.info("Belum ada ulasan.")
        for r in revs:
            with st.container(border=True):
                st.markdown(f"**{r['customer']}** · _{r['date']}_ · {'⭐' * r['rating']}")
                st.write(r["text"])
                if r.get("reply"):
                    st.success(f"**Balasan {p['name']}:** {r['reply']}")

    with t_info:
        st.write(f"**Alamat Dapur:** {p['loc']}")
        st.write("**Jam Operasional:** Senin - Sabtu (06:00 - 20:00 WIB) | Minggu (07:00 - 15:00 WIB)")


def cust_menu_detail():
    p = get_partner(st.session_state.selected_catering_id)
    m = get_menu(p["id"], st.session_state.selected_menu_id)
    if st.button(f"← Kembali ke {p['name']}"):
        st.session_state.cust_page = "detail"
        st.rerun()

    st.image(m["img"], use_container_width=True)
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

    for idx, item in enumerate(st.session_state.cart):
        with st.container(border=True):
            c1, c2, c3 = st.columns([1, 3, 1])
            c1.image(item["menu"]["img"], use_container_width=True)
            c2.markdown(f"**{item['menu']['name']}** ({item['partner']['name']})")
            c2.caption(f"Durasi: {item['duration']['label']} · {format_rupiah(item['total'])}")
            if c3.button("Hapus", key=f"del_ci_{idx}"):
                st.session_state.cart.pop(idx)
                st.rerun()

    jc1, jc2 = st.columns(2)
    start_dt = jc1.date_input("Tanggal Mulai", value=datetime.now().date() + timedelta(days=1))
    slot = jc2.selectbox("Jam Pengiriman", ["06:00 - 08:00 WIB", "11:00 - 13:00 WIB", "17:00 - 19:00 WIB"])
    notes = st.text_input("Catatan untuk Dapur", placeholder="Contoh: Tanpa sambal, titip di pos satpam...")

    st.markdown("### 💳 Metode Pembayaran")
    ch_names = list(PAYMENT_CHANNELS.keys())
    sel_ch = st.radio("Metode Bayar", ch_names, label_visibility="collapsed")
    st.caption(f"ℹ️ {PAYMENT_CHANNELS[sel_ch]['desc']}")

    subtotal = sum(x["total"] for x in st.session_state.cart)
    ongkir = 5000
    diskon = round(subtotal * 0.05)
    grand_total = subtotal + ongkir - diskon

    with st.container(border=True):
        st.write(f"Subtotal: **{format_rupiah(subtotal)}** | Ongkir: **{format_rupiah(ongkir)}** | Diskon 5%: **-{format_rupiah(diskon)}**")
        st.markdown(f"### Total Pembayaran: {format_rupiah(grand_total)}")

    if st.button("💳 Lanjut ke Pembayaran", type="primary", use_container_width=True):
        cust = st.session_state.active_customer
        oid = f"DK-{datetime.now().strftime('%Y%m%d')}-{random.randint(1000, 9999)}"
        snap_items = [
            {"id": str(x["menu"]["id"]), "price": int(x["total"]), "quantity": 1, "name": x["menu"]["name"][:45]}
            for x in st.session_state.cart
        ]
        snap_items.append({"id": "ONGKIR", "price": ongkir, "quantity": 1, "name": "Ongkos Kirim"})
        snap_items.append({"id": "DISKON", "price": -diskon, "quantity": 1, "name": "Diskon Langganan 5%"})

        gw = create_midtrans_transaction(
            order_id=oid,
            gross_amount=grand_total,
            customer_name=cust["name"],
            customer_email=cust["email"],
            customer_phone=cust.get("phone", "081200000000"),
            enabled_payments=PAYMENT_CHANNELS[sel_ch]["enabled_payments"],
            items=snap_items,
        )
        st.session_state.pending_payment = {
            "order_id": oid,
            "channel": sel_ch,
            "grand_total": grand_total,
            "start_date": start_dt.strftime("%d %b %Y"),
            "delivery_slot": slot,
            "notes": notes.strip() or "-",
            "cart_snapshot": list(st.session_state.cart),
            "gateway": gw,
        }
        st.session_state.cust_page = "payment"
        st.rerun()


def finalize_customer_payment(pending: dict):
    cust = st.session_state.active_customer
    for idx, item in enumerate(pending["cart_snapshot"]):
        partner = item["partner"]
        new_order = {
            "order_id": f"#{pending['order_id']}-{idx + 1}",
            "partner_id": partner["id"],
            "catering_name": partner["name"],
            "menu_id": item["menu"]["id"],
            "menu_name": item["menu"]["name"],
            "customer_email": cust["email"],
            "customer_name": cust["name"],
            "customer_phone": cust.get("phone", "0812-0000-0000"),
            "address": f"{cust['address_label']}, {cust['address_full']}",
            "duration_days": item["duration"]["days"],
            "current_day": 0,
            "delivery_slot": pending["delivery_slot"],
            "start_date": pending["start_date"],
            "notes": pending["notes"],
            "total": item["total"],
            "payment_method": pending["channel"],
            "payment_status": "Lunas (Terverifikasi)",
            "status": "Baru",
            "daily_status": "Menunggu Konfirmasi Mitra",
            "img": item["menu"]["img"],
        }
        st.session_state.orders.insert(0, new_order)

    st.session_state.cart = []
    st.session_state.pending_payment = None
    st.balloons()
    st.toast("🎉 Pembayaran berhasil! Pesanan langsung masuk ke dapur Mitra Katering.")
    st.session_state.cust_page = "orders"
    st.rerun()


def cust_payment():
    pending = st.session_state.pending_payment
    if not pending:
        st.session_state.cust_page = "cart"
        st.rerun()
        return

    if st.button("← Kembali ke Keranjang"):
        st.session_state.cust_page = "cart"
        st.rerun()

    gw = pending["gateway"]
    st.markdown("## 💳 Pembayaran Digital")
    with st.container(border=True):
        st.markdown(f"**ID Transaksi:** `{pending['order_id']}` · **Metode:** {pending['channel']}")
        st.markdown(f"### Total Tagihan: {format_rupiah(pending['grand_total'])}")

        if gw.get("mode") == "midtrans_live_sandbox" and gw.get("redirect_url"):
            st.link_button(
                "🌐 Buka Halaman Pembayaran Midtrans (GoPay / QRIS / VA)",
                url=gw["redirect_url"],
                type="primary",
                use_container_width=True,
            )
            if st.button("🔄 Cek Status Pembayaran", type="primary", use_container_width=True):
                if check_midtrans_status(pending["order_id"]) in ("settlement", "capture"):
                    finalize_customer_payment(pending)
                else:
                    st.warning("Pembayaran belum terdeteksi lunas.")
        else:
            st.info("🧪 **Mode Simulator Pembayaran Sandbox** — Klik konfirmasi di bawah untuk menyelesaikan pembayaran.")
            code_display = gw["va_number"] if "Virtual Account" in pending["channel"] else gw["qris_ref"]
            st.markdown(
                f"""
                <div class="payment-box">
                    <div style="font-size:0.9rem;font-weight:700;color:#15421F;">{pending['channel']}</div>
                    <div style="font-size:1.5rem;font-weight:800;margin:8px 0;letter-spacing:1px;">{code_display}</div>
                    <div style="font-size:0.8rem;color:#6C757D;">a.n. PT DapurKos Indonesia</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button("✅ Simulasikan Pembayaran Lunas", type="primary", use_container_width=True):
                finalize_customer_payment(pending)


def cust_orders():
    cust = st.session_state.active_customer
    my_orders = [o for o in st.session_state.orders if o["customer_email"] == cust["email"]]
    aktif = [o for o in my_orders if o["status"] != "Selesai"]
    riwayat = [o for o in my_orders if o["status"] == "Selesai"]

    st.markdown("## 📦 Pesanan Saya")
    t1, t2 = st.tabs([f"🚚 Aktif ({len(aktif)})", f"📜 Riwayat ({len(riwayat)})"])
    with t1:
        if not aktif:
            st.info("Belum ada pesanan aktif.")
        for o in aktif:
            with st.container(border=True):
                st.markdown(
                    f"**{o['order_id']}** · <span class='badge-pill'>{o['status']}</span> "
                    f"<span class='badge-blue'>{o['daily_status']}</span> · 💳 {o['payment_method']}",
                    unsafe_allow_html=True,
                )
                prog = max(0.05, o["current_day"] / max(1, o["duration_days"]))
                st.progress(prog, text=f"Progres Langganan: Hari ke-{o['current_day']} dari {o['duration_days']} hari")
                c1, c2 = st.columns([1, 4])
                c1.image(o["img"], use_container_width=True)
                c2.markdown(f"**{o['menu_name']}** — {o['catering_name']}")
                c2.caption(f"Mulai {o['start_date']} ({o['delivery_slot']}) · Total: {format_rupiah(o['total'])}")

    with t2:
        if not riwayat:
            st.info("Belum ada riwayat pesanan selesai.")
        for idx, h in enumerate(riwayat):
            with st.container(border=True):
                st.markdown(f"**{h['menu_name']}** ({h['catering_name']}) · {h['duration_days']} Hari")
                st.caption(f"Total: {format_rupiah(h['total'])}")
                if st.button("⭐ Beri Review", key=f"rev_btn_{idx}"):
                    st.session_state.review_target = {
                        "partner_id": h["partner_id"],
                        "menu": h["menu_name"],
                        "catering": h["catering_name"],
                    }
                    st.session_state.cust_page = "review"
                    st.rerun()


def cust_review():
    if st.button("← Kembali"):
        st.session_state.cust_page = "orders"
        st.rerun()
    t = st.session_state.review_target
    st.markdown(f"## ⭐ Beri Review untuk {t['catering']}")
    rating = st.slider("Rating", 1, 5, 5)
    txt = st.text_area("Ulasan")
    if st.button("Kirim Review", type="primary"):
        if txt.strip():
            st.session_state.reviews.insert(
                0,
                {
                    "id": len(st.session_state.reviews) + 1,
                    "partner_id": t["partner_id"],
                    "customer": st.session_state.active_customer["name"],
                    "menu": t["menu"],
                    "rating": rating,
                    "date": datetime.now().strftime("%d %b %Y"),
                    "text": txt.strip(),
                    "reply": "",
                },
            )
            st.toast("✅ Review terkirim dan langsung muncul di halaman Mitra!")
            st.session_state.cust_page = "orders"
            st.rerun()


def cust_favorites():
    st.markdown("## ❤️ Catering Favorit")
    favs = [p for p in st.session_state.partners.values() if p["id"] in st.session_state.favorites]
    if not favs:
        st.info("Belum ada favorit.")
    cols = st.columns(2)
    for i, p in enumerate(favs):
        with cols[i % 2]:
            render_catering_card(p, "fav")


def cust_profile():
    cust = st.session_state.active_customer
    st.markdown("## 👤 Profil Pengguna")
    with st.form("cust_prof_form"):
        nm = st.text_input("Nama Lengkap", value=cust["name"])
        ph = st.text_input("Nomor WhatsApp", value=cust.get("phone", "0812-3456-7890"))
        al = st.text_input("Label Alamat", value=cust["address_label"])
        af = st.text_area("Alamat Lengkap", value=cust["address_full"])
        if st.form_submit_button("Simpan Perubahan", type="primary"):
            cust.update({"name": nm, "phone": ph, "address_label": al, "address_full": af})
            if cust["email"] in st.session_state.customers:
                st.session_state.customers[cust["email"]].update(cust)
            st.toast("Profil diperbarui!")
            st.rerun()


# ==============================================================================
# BAGIAN B: ANTARMUKA MITRA KATERING
# ==============================================================================
def render_mitra_nav():
    pid = st.session_state.active_partner_id
    partner = get_partner(pid)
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
        ("settings", "⚙️ Profil Toko"),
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
    p_orders = [o for o in st.session_state.orders if o["partner_id"] == pid]
    aktif = [o for o in p_orders if o["status"] == "Aktif"]
    baru = [o for o in p_orders if o["status"] == "Baru"]
    selesai = [o for o in p_orders if o["status"] == "Selesai"]

    net_month = int(sum(o["total"] for o in aktif + selesai) * 0.90)

    k1, k2, k3, k4 = st.columns(4)
    k1.markdown(
        f'<div class="kpi-card"><div class="kpi-title">Pendapatan Bersih</div>'
        f'<div class="kpi-value">{format_rupiah(net_month)}</div><div class="kpi-sub">Potongan platform 10%</div></div>',
        unsafe_allow_html=True,
    )
    k2.markdown(
        f'<div class="kpi-card"><div class="kpi-title">Langganan Aktif</div>'
        f'<div class="kpi-value">{len(aktif)} Pelanggan</div><div class="kpi-sub">+{len(baru)} pesanan lunas baru</div></div>',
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
                li = "".join(f"<li><b>{v}x</b> {k}</li>" for k, v in counts.items())
                notes = [f"• <b>{o['customer_name']}</b>: <i>{o['notes']}</i>" for o in s_ord if o["notes"] != "-"]
                n_html = f"<div style='margin-top:6px;font-size:0.8rem;color:#E65100;'>⚠️ {'<br>'.join(notes)}</div>" if notes else ""
                st.markdown(
                    f'<div class="prep-box"><b>🕒 Kloter {slot}</b> ({len(s_ord)} Porsi)<ul>{li}</ul>{n_html}</div>',
                    unsafe_allow_html=True,
                )

    with right:
        st.markdown("### 📈 Tren Porsi Mingguan")
        df = pd.DataFrame({"Hari": ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"], "Porsi": [18, 22, 20, 25, 24, 19, 15]}).set_index("Hari")
        st.bar_chart(df, color="#15421F", height=240)
        if baru:
            st.warning(f"🔔 Ada **{len(baru)} pesanan baru** dari pembeli menunggu konfirmasi!")
            if st.button("Proses Pesanan Baru →", type="primary", use_container_width=True):
                st.session_state.mitra_page = "orders"
                st.rerun()


def mitra_orders():
    pid = st.session_state.active_partner_id
    partner = get_partner(pid)
    p_orders = [o for o in st.session_state.orders if o["partner_id"] == pid]
    baru = [o for o in p_orders if o["status"] == "Baru"]
    aktif = [o for o in p_orders if o["status"] == "Aktif"]
    selesai = [o for o in p_orders if o["status"] == "Selesai"]

    st.markdown("## 📦 Manajemen Pesanan Masuk & Langganan")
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
                    st.write(f"👤 **{o['customer_name']}** (`{o['customer_phone']}`) · 📍 {o['address']}")
                    st.caption(f"Mulai {o['start_date']} ({o['delivery_slot']}) · Catatan: {o['notes']}")
                with c2:
                    net = int(o["total"] * 0.90)
                    st.markdown(f"### {format_rupiah(net)}")
                    if st.button("✅ Terima Pesanan", key=f"m_acc_{o['order_id']}", type="primary", use_container_width=True):
                        o["status"] = "Aktif"
                        o["current_day"] = 1
                        o["daily_status"] = "Menunggu Masak"
                        partner["balance_escrow"] += net
                        st.toast("Pesanan diterima & masuk jadwal masak!")
                        st.rerun()
                    if st.button("❌ Tolak", key=f"m_rej_{o['order_id']}", use_container_width=True):
                        st.session_state.orders = [x for x in st.session_state.orders if x["order_id"] != o["order_id"]]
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
                c1.markdown(f"**{o['menu_name']}** — {o['customer_name']} (`{o['customer_phone']}`)")
                c1.caption(f"📍 {o['address']} | Kloter {o['delivery_slot']} | Catatan: {o['notes']}")
                with c2:
                    idx_s = DAILY_STAGES.index(o["daily_status"]) if o["daily_status"] in DAILY_STAGES else 0
                    new_s = st.selectbox("Status Harian", DAILY_STAGES, index=idx_s, key=f"msel_{o['order_id']}")
                    b1, b2 = st.columns(2)
                    if b1.button("Simpan", key=f"msav_{o['order_id']}", use_container_width=True):
                        o["daily_status"] = new_s
                        st.rerun()
                    if b2.button("Hari +1", key=f"mnxt_{o['order_id']}", type="primary", use_container_width=True):
                        if o["current_day"] + 1 >= o["duration_days"]:
                            o["current_day"] = o["duration_days"]
                            o["status"] = "Selesai"
                            o["daily_status"] = "Selesai"
                            net = int(o["total"] * 0.90)
                            partner["balance_escrow"] = max(0, partner["balance_escrow"] - net)
                            partner["balance_available"] += net
                            st.toast("🎉 Langganan selesai! Dana cair ke saldo aktif.")
                        else:
                            o["current_day"] += 1
                            o["daily_status"] = "Menunggu Masak"
                        st.rerun()

    with t3:
        if not selesai:
            st.info("Belum ada riwayat pesanan selesai.")
        for o in selesai:
            with st.container(border=True):
                st.markdown(f"**{o['order_id']}** · ✅ Selesai · **{o['menu_name']}** ({o['customer_name']})")


def mitra_menus():
    partner = get_partner(st.session_state.active_partner_id)
    st.markdown("## 🍱 Kelola Paket Menu")

    with st.expander("➕ Tambah Paket Menu Baru", expanded=len(partner["menus"]) == 0):
        with st.form("m_add_menu", clear_on_submit=True):
            fc1, fc2 = st.columns(2)
            m_name = fc1.text_input("Nama Paket", placeholder="Paket High Protein C")
            m_price = fc1.number_input("Harga/Hari (Rp)", 10000, 200000, 30000, 1000)
            m_tags = fc1.multiselect("Kategori Diet", DIET_TAGS, default=["High Protein"])
            m_img = fc2.text_input("URL Foto", value="https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=600&h=400&fit=crop")
            m_all = fc2.multiselect("Bebas Alergen", ALLERGEN_TAGS)
            m_desc = st.text_area("Deskripsi Menu")
            nc1, nc2, nc3, nc4 = st.columns(4)
            cal = nc1.number_input("Kalori", 100, 1500, 450, 10)
            pro = nc2.number_input("Protein (g)", 1, 150, 30, 1)
            crb = nc3.number_input("Karbo (g)", 1, 200, 40, 1)
            fat = nc4.number_input("Lemak (g)", 1, 100, 15, 1)
            if st.form_submit_button("Simpan Paket Menu", type="primary"):
                if m_name.strip() and m_desc.strip():
                    nid = max([m["id"] for m in partner["menus"]], default=100) + 1
                    partner["menus"].append(
                        {
                            "id": nid,
                            "name": m_name.strip(),
                            "desc": m_desc.strip(),
                            "price": int(m_price),
                            "img": m_img.strip(),
                            "tags": m_tags or ["High Protein"],
                            "allergens": m_all,
                            "cal": int(cal),
                            "protein": int(pro),
                            "carb": int(crb),
                            "fat": int(fat),
                            "available": True,
                        }
                    )
                    st.toast("Paket menu ditambahkan & langsung tampil di halaman Pembeli!")
                    st.rerun()

    for idx, m in enumerate(partner["menus"]):
        with st.container(border=True):
            c1, c2, c3 = st.columns([1.2, 2.8, 1.2])
            c1.image(m["img"], use_container_width=True)
            c2.markdown(f"**{m['name']}** — {format_rupiah(m['price'])}/hari")
            c2.caption(m["desc"])
            if c3.button("Nonaktifkan" if m["available"] else "Aktifkan", key=f"mtog_{m['id']}", use_container_width=True):
                m["available"] = not m["available"]
                st.rerun()
            if c3.button("Hapus", key=f"mdel_{m['id']}", use_container_width=True):
                partner["menus"].pop(idx)
                st.rerun()


def mitra_reviews():
    partner = get_partner(st.session_state.active_partner_id)
    st.markdown("## ⭐ Ulasan Pelanggan")
    revs = [r for r in st.session_state.reviews if r["partner_id"] == partner["id"]]
    if not revs:
        st.info("Belum ada ulasan.")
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
                            st.rerun()


def mitra_finance():
    partner = get_partner(st.session_state.active_partner_id)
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
        c1, c2, c3 = st.columns([1.2, 1.5, 1.3])
        bank_opts = ["BCA", "Mandiri", "BRI", "BNI", "GoPay", "OVO", "DANA"]
        def_b = bank_opts.index(partner["bank_name"]) if partner["bank_name"] in bank_opts else 0
        dest_ch = c1.selectbox("Tujuan", bank_opts, index=def_b)
        dest_acc = c2.text_input("Nomor Rekening / E-Wallet", value=partner["bank_account"])
        max_w = max(50000, partner["balance_available"])
        wd_amt = c3.number_input("Nominal (Rp)", 50000, max_w, min(500000, max_w), 50000)
        if st.button("💸 Cairkan Dana", type="primary", use_container_width=True):
            if partner["balance_available"] >= wd_amt:
                partner["balance_available"] -= int(wd_amt)
                st.session_state.payouts.insert(
                    0,
                    {
                        "partner_id": partner["id"],
                        "date": datetime.now().strftime("%d %b %Y"),
                        "ref": f"WD-{random.randint(100000, 999999)}",
                        "dest": f"{dest_ch} • {dest_acc}",
                        "amount": int(wd_amt),
                        "status": "Berhasil",
                    },
                )
                st.toast("Pencairan dana berhasil diproses!")
                st.rerun()
            else:
                st.error("Saldo siap tarik tidak mencukupi.")

    my_wd = [p for p in st.session_state.payouts if p["partner_id"] == partner["id"]]
    if my_wd:
        df = pd.DataFrame(my_wd)[["date", "ref", "dest", "amount", "status"]]
        df["amount"] = df["amount"].apply(format_rupiah)
        df.columns = ["Tanggal", "Referensi", "Tujuan", "Nominal", "Status"]
        st.dataframe(df, use_container_width=True, hide_index=True)


def mitra_settings():
    partner = get_partner(st.session_state.active_partner_id)
    st.markdown("## ⚙️ Profil & Pengaturan Toko")
    with st.form("m_set_form"):
        nm = st.text_input("Nama Katering", value=partner["name"])
        ow = st.text_input("Nama Pemilik", value=partner["owner"])
        op = st.toggle("Toko Buka Menerima Pesanan", value=partner["is_open"])
        lc = st.text_input("Alamat Dapur", value=partner["loc"])
        ds = st.text_area("Deskripsi Katering", value=partner["desc"])
        if st.form_submit_button("Simpan Pengaturan", type="primary"):
            partner.update({"name": nm, "owner": ow, "is_open": op, "loc": lc, "desc": ds})
            st.toast("Pengaturan toko disimpan!")
            st.rerun()


# ==========================================
# ROUTER UTAMA APLIKASI TERPADU
# ==========================================
if not st.session_state.authenticated:
    render_unified_auth()
else:
    render_unified_topbar()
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
