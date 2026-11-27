import base64
import hashlib
import random
from datetime import datetime
import pandas as pd
import requests
import streamlit as st

# ==========================================
# KONFIGURASI HALAMAN
# ==========================================
st.set_page_config(
    page_title="Mitra DapurKos.id — Dashboard Katering",
    page_icon="👨‍🍳",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ==========================================
# DATA MASTER MITRA, PESANAN & ULASAN
# ==========================================
def hash_password(raw_password: str) -> str:
    return hashlib.sha256(raw_password.encode("utf-8")).hexdigest()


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
        "loc": "Jl. Margonda Raya No.45, Depok",
        "max_radius": 5,
        "is_open": True,
        "desc": "Catering rumahan dengan menu sehat dan bergizi. Menggunakan bahan organik pilihan, cocok untuk anak kos yang ingin makan sehat tanpa ribet.",
        "badges": ["High Protein", "Dairy-Free"],
        "balance_available": 2450000,
        "balance_escrow": 910000,
        "payout_channel": "Transfer Bank",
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
        "provider": "google",
        "rating": 4.9,
        "reviews_count": 512,
        "loc": "Jl. Kenari No.8, Beji, Depok",
        "max_radius": 6,
        "is_open": True,
        "desc": "100% plant-based catering. Menu kreatif berbasis tumbuhan yang lezat dan bernutrisi tinggi. Tersertifikasi halal.",
        "badges": ["Vegan", "Gluten-Free"],
        "balance_available": 3820000,
        "balance_escrow": 1470000,
        "payout_channel": "Transfer Bank",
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
}

INITIAL_ORDERS = [
    {
        "order_id": "#DK-20261128-105",
        "partner_id": 1,
        "customer_name": "Nadia Putri",
        "customer_phone": "0812-8899-1122",
        "address": "Kost Putri Melati, Jl. Kober No.14, Beji, Depok",
        "menu_name": "Paket High Protein B",
        "duration_days": 14,
        "current_day": 0,
        "delivery_slot": "06:00 - 08:00 WIB",
        "notes": "Tolong tanpa sambal dan tanpa kacang ya Kak.",
        "total_gross": 492800,
        "payment_method": "GoPay / QRIS",
        "payment_status": "Lunas (Terverifikasi)",
        "status": "Baru",
        "daily_status": "Menunggu Konfirmasi",
    },
    {
        "order_id": "#DK-20261128-106",
        "partner_id": 1,
        "customer_name": "Dimas Anggara",
        "customer_phone": "0857-7721-3344",
        "address": "Wisma Mahasiswa UI, Jl. Kukusan Teknik No.9, Depok",
        "menu_name": "Paket Hemat Sehat",
        "duration_days": 7,
        "current_day": 0,
        "delivery_slot": "11:00 - 13:00 WIB",
        "notes": "Titip di pos satpam depan gerbang warna biru.",
        "total_gross": 143220,
        "payment_method": "Virtual Account BCA",
        "payment_status": "Lunas (Terverifikasi)",
        "status": "Baru",
        "daily_status": "Menunggu Konfirmasi",
    },
    {
        "order_id": "#DK-20261120-001",
        "partner_id": 1,
        "customer_name": "Rina Sari",
        "customer_phone": "0813-4455-6677",
        "address": "Kost Mawar, Jl. Margonda Raya No.12, Depok",
        "menu_name": "Paket High Protein A",
        "duration_days": 7,
        "current_day": 3,
        "delivery_slot": "06:00 - 08:00 WIB",
        "notes": "Porsi nasi merah standar, alergi produk susu.",
        "total_gross": 210000,
        "payment_method": "GoPay / QRIS",
        "payment_status": "Lunas (Terverifikasi)",
        "status": "Aktif",
        "daily_status": "Sedang Dimasak",
    },
    {
        "order_id": "#DK-20261119-008",
        "partner_id": 1,
        "customer_name": "Kevin Pratama",
        "customer_phone": "0821-9090-1212",
        "address": "Apartemen Margonda Residence 2, Tower J Lt. 11",
        "menu_name": "Paket High Protein A",
        "duration_days": 30,
        "current_day": 9,
        "delivery_slot": "06:00 - 08:00 WIB",
        "notes": "Titip di resepsionis lobby Tower J.",
        "total_gross": 738000,
        "payment_method": "OVO",
        "payment_status": "Lunas (Terverifikasi)",
        "status": "Aktif",
        "daily_status": "Siap Kirim",
    },
    {
        "order_id": "#DK-20261115-004",
        "partner_id": 1,
        "customer_name": "Salsabila Azzahra",
        "customer_phone": "0812-3344-9988",
        "address": "Kost Pondok Cina Indah No.3, Depok",
        "menu_name": "Paket Hemat Sehat",
        "duration_days": 14,
        "current_day": 13,
        "delivery_slot": "11:00 - 13:00 WIB",
        "notes": "-",
        "total_gross": 271040,
        "payment_method": "DANA",
        "payment_status": "Lunas (Terverifikasi)",
        "status": "Aktif",
        "daily_status": "Sedang Dikirim",
    },
    {
        "order_id": "#DK-20261101-019",
        "partner_id": 1,
        "customer_name": "Rina Sari",
        "customer_phone": "0813-4455-6677",
        "address": "Kost Mawar, Jl. Margonda Raya No.12, Depok",
        "menu_name": "Paket High Protein B",
        "duration_days": 14,
        "current_day": 14,
        "delivery_slot": "06:00 - 08:00 WIB",
        "notes": "-",
        "total_gross": 420000,
        "payment_method": "GoPay / QRIS",
        "payment_status": "Lunas (Terverifikasi)",
        "status": "Selesai",
        "daily_status": "Selesai",
    },
    {
        "order_id": "#DK-20261118-003",
        "partner_id": 2,
        "customer_name": "Rina Sari",
        "customer_phone": "0813-4455-6677",
        "address": "Kost Mawar, Jl. Margonda Raya No.12, Depok",
        "menu_name": "Paket Vegan Delight",
        "duration_days": 14,
        "current_day": 12,
        "delivery_slot": "06:00 - 08:00 WIB",
        "notes": "Tanpa bawang bombay mentah.",
        "total_gross": 490000,
        "payment_method": "Virtual Account Mandiri",
        "payment_status": "Lunas (Terverifikasi)",
        "status": "Aktif",
        "daily_status": "Sedang Dikirim",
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
        "text": "Menu variatif dan sehat. Sayangnya kemarin nasi agak sedikit lembek, tapi lauknya juara.",
        "reply": "",
    },
    {
        "id": 3,
        "partner_id": 1,
        "customer": "Ahmad Rizky",
        "menu": "Paket High Protein B",
        "rating": 5,
        "date": "15 Nov 2026",
        "text": "Harga terjangkau untuk kualitas salmon sekelas ini. Pengiriman pagi selalu tepat waktu sebelum kuliah jam 8!",
        "reply": "",
    },
    {
        "id": 4,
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
    {"partner_id": 1, "date": "10 Nov 2026", "ref": "IRIS-881045", "dest": "BCA •••• 2831", "amount": 2100000, "status": "Berhasil"},
    {"partner_id": 2, "date": "19 Nov 2026", "ref": "IRIS-882401", "dest": "Mandiri •••• 3746", "amount": 2500000, "status": "Berhasil"},
]

DIET_TAGS = ["High Protein", "Vegan", "Vegetarian", "Rendah Kalori", "Diet Keto", "Low Carb", "Paleo"]
ALLERGEN_TAGS = ["Dairy-Free", "Nut-Free", "Gluten-Free"]
DAILY_STAGES = ["Menunggu Masak", "Sedang Dimasak", "Siap Kirim", "Sedang Dikirim", "Terkirim Hari Ini"]


# ==========================================
# SECURITY & PAYOUT HELPERS (MIDTRANS IRIS)
# ==========================================
def is_google_oidc_configured() -> bool:
    try:
        return "auth" in st.secrets and hasattr(st, "login")
    except Exception:
        return False


def get_iris_creator_key() -> str:
    try:
        return st.secrets.get("MIDTRANS_IRIS_CREATOR_KEY", "")
    except Exception:
        return ""


def request_partner_payout(partner: dict, amount: int, channel: str, destination: str) -> dict:
    """
    Mengajukan pencairan dana (disbursement) ke rekening bank / e-wallet mitra.
    Mendukung Midtrans Iris Payouts API jika MIDTRANS_IRIS_CREATOR_KEY diisi di st.secrets,
    atau berjalan otomatis dalam mode Sandbox Simulator.
    """
    iris_key = get_iris_creator_key()
    ref_code = f"IRIS-{datetime.now().strftime('%y%m%d')}-{random.randint(1000, 9999)}"

    if not iris_key:
        return {
            "mode": "sandbox_simulator",
            "ref": ref_code,
            "status": "Berhasil (Instan Sandbox)",
        }

    auth_token = base64.b64encode(f"{iris_key}:".encode("utf-8")).decode("utf-8")
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Authorization": f"Basic {auth_token}",
    }
    payload = {
        "payouts": [
            {
                "beneficiary_name": partner["owner"],
                "beneficiary_account": destination.split()[0],
                "beneficiary_bank": channel.lower(),
                "beneficiary_email": partner["email"],
                "amount": str(amount),
                "notes": f"Pencairan DapurKos.id - {partner['name']}",
            }
        ]
    }
    try:
        resp = requests.post(
            "https://app.sandbox.midtrans.com/iris/api/v1/payouts",
            json=payload,
            headers=headers,
            timeout=12,
        )
        data = resp.json()
        if resp.status_code in (200, 201) and "payouts" in data:
            return {
                "mode": "iris_live_sandbox",
                "ref": data["payouts"][0].get("reference_no", ref_code),
                "status": "Diproses Iris",
            }
    except Exception:
        pass

    return {
        "mode": "sandbox_simulator",
        "ref": ref_code,
        "status": "Diproses",
    }


def logout_mitra():
    st.session_state.mitra_authenticated = False
    st.session_state.mitra_page = "dashboard"
    if hasattr(st, "user") and getattr(st.user, "is_logged_in", False):
        st.logout()
    st.rerun()


# ==========================================
# SESSION STATE
# ==========================================
def init_state():
    defaults = {
        "mitra_authenticated": False,
        "mitra_page": "dashboard",
        "active_partner_id": 1,
        "partners": INITIAL_PARTNERS,
        "orders": INITIAL_ORDERS,
        "reviews": INITIAL_REVIEWS,
        "payouts": INITIAL_PAYOUTS,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


init_state()

# Sinkronisasi jika mitra masuk menggunakan Google OIDC (st.login)
if hasattr(st, "user") and getattr(st.user, "is_logged_in", False) and not st.session_state.mitra_authenticated:
    g_email = getattr(st.user, "email", "mitra.baru@gmail.com").lower()
    g_name = getattr(st.user, "name", "Mitra DapurKos")
    existing = next((p for p in st.session_state.partners.values() if p["email"].lower() == g_email), None)
    if existing:
        st.session_state.active_partner_id = existing["id"]
    else:
        new_id = max(st.session_state.partners.keys(), default=0) + 1
        st.session_state.partners[new_id] = {
            "id": new_id,
            "name": f"Dapur {g_name.split()[0]}",
            "owner": g_name,
            "email": g_email,
            "phone": "0812-0000-0000",
            "password_hash": "",
            "provider": "google",
            "rating": 5.0,
            "reviews_count": 0,
            "loc": "Depok, Jawa Barat",
            "max_radius": 5,
            "is_open": True,
            "desc": "Katering sehat berlangganan untuk mahasiswa dan anak kos.",
            "badges": ["High Protein"],
            "balance_available": 0,
            "balance_escrow": 0,
            "payout_channel": "Transfer Bank",
            "bank_name": "BCA",
            "bank_account": f"Belum diatur a.n. {g_name}",
            "menus": [],
        }
        st.session_state.active_partner_id = new_id
    st.session_state.mitra_authenticated = True

# ==========================================
# CUSTOM CSS (SELARAS DENGAN DAPURKOS.ID)
# ==========================================
st.markdown(
    """
<style>
.block-container {
    padding-top: 1.2rem;
    padding-bottom: 3rem;
    max-width: 1080px;
}
.auth-mitra-hero {
    background: linear-gradient(135deg, #15421F 0%, #1d5a2a 100%);
    color: white;
    padding: 28px 24px;
    border-radius: 18px;
    text-align: center;
    margin-bottom: 20px;
    box-shadow: 0 6px 20px rgba(21, 66, 31, 0.2);
}
.mitra-banner {
    background: linear-gradient(135deg, #15421F 0%, #1d5a2a 100%);
    color: white;
    padding: 20px 26px;
    border-radius: 16px;
    margin-bottom: 16px;
    box-shadow: 0 4px 14px rgba(21, 66, 31, 0.18);
}
.mitra-brand {
    font-size: 1.55rem;
    font-weight: 800;
    letter-spacing: -0.5px;
}
.mitra-brand span {
    color: #8BC34A;
}
.mitra-badge {
    background: rgba(255, 255, 255, 0.16);
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 0.78rem;
    font-weight: 600;
    margin-left: 8px;
}
.kpi-card {
    background: #FFFFFF;
    border: 1px solid #E9ECEF;
    border-left: 5px solid #15421F;
    border-radius: 12px;
    padding: 16px 18px;
    box-shadow: 0 1px 4px rgba(0,0,0,0.04);
}
.kpi-title {
    font-size: 0.8rem;
    color: #6C757D;
    font-weight: 600;
    margin-bottom: 4px;
}
.kpi-value {
    font-size: 1.45rem;
    font-weight: 800;
    color: #212529;
}
.kpi-sub {
    font-size: 0.75rem;
    color: #2E7D32;
    margin-top: 4px;
    font-weight: 600;
}
.pill-green {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 12px;
    font-size: 0.72rem;
    font-weight: 600;
    background: #e8f5e9;
    color: #15421F;
    margin-right: 4px;
    margin-bottom: 4px;
}
.pill-orange {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 12px;
    font-size: 0.72rem;
    font-weight: 600;
    background: #FFF3E0;
    color: #E65100;
    margin-right: 4px;
    margin-bottom: 4px;
}
.pill-blue {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 12px;
    font-size: 0.72rem;
    font-weight: 700;
    background: #E3F2FD;
    color: #1565C0;
}
.pill-red {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 12px;
    font-size: 0.72rem;
    font-weight: 700;
    background: #FFEBEE;
    color: #C62828;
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
# HELPER FUNCTIONS
# ==========================================
def format_rupiah(amount: int) -> str:
    return f"Rp{amount:,.0f}".replace(",", ".")


def get_current_partner() -> dict:
    return st.session_state.partners[st.session_state.active_partner_id]


def get_partner_orders(status: str = None) -> list:
    pid = st.session_state.active_partner_id
    items = [o for o in st.session_state.orders if o["partner_id"] == pid]
    if status:
        items = [o for o in items if o["status"] == status]
    return items


# ==========================================
# HALAMAN AUTENTIKASI & ONBOARDING MITRA
# ==========================================
def render_mitra_auth():
    st.markdown(
        """
        <div class="auth-mitra-hero">
            <div style="font-size:2rem;font-weight:800;letter-spacing:-0.5px;">
                Dapur<span style="color:#8BC34A;">Kos</span>.id &nbsp;👨‍🍳
            </div>
            <div style="font-size:0.95rem;font-weight:600;margin-top:4px;color:#DCEDC8;">
                PORTAL MITRA KATERING & MANAJEMEN DAPUR
            </div>
            <p style="margin:6px 0 0 0;font-size:0.86rem;opacity:0.9;">
                Kelola paket langganan, rekap porsi harian, dan pencairan dana usaha kateringmu
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, center_col, _ = st.columns([0.6, 2.2, 0.6])
    with center_col:
        # 1. Sign in with Google untuk Mitra
        with st.container(border=True):
            st.markdown("#### 🚀 Masuk Cepat dengan Akun Google Mitra")
            if is_google_oidc_configured():
                if st.button("🔵 Sign in with Google", key="mitra_google_oidc", type="primary", use_container_width=True):
                    st.login("google")
            else:
                st.caption(
                    "Mode Uji Coba Aktif (Kredensial Google OAuth di `secrets.toml` belum diisi). "
                    "Pilih atau masukkan email Google Mitra untuk masuk 1-klik:"
                )
                gc1, gc2 = st.columns([2, 1])
                with gc1:
                    sim_g_email = st.selectbox(
                        "Akun Google Mitra Simulasi",
                        ["greenbowl@dapurkos.id", "ibu.ani@dapurkos.id", "dapur.baru@gmail.com"],
                        label_visibility="collapsed",
                    )
                with gc2:
                    if st.button("🔵 Masuk Google", key="mitra_google_sim", type="primary", use_container_width=True):
                        existing = next(
                            (p for p in st.session_state.partners.values() if p["email"].lower() == sim_g_email.lower()),
                            None,
                        )
                        if existing:
                            existing["provider"] = "google"
                            st.session_state.active_partner_id = existing["id"]
                            st.session_state.mitra_authenticated = True
                            st.toast(f"Selamat datang kembali, {existing['name']}!")
                            st.rerun()
                        else:
                            new_id = max(st.session_state.partners.keys(), default=0) + 1
                            owner_alias = sim_g_email.split("@")[0].replace(".", " ").title()
                            st.session_state.partners[new_id] = {
                                "id": new_id,
                                "name": f"Katering {owner_alias}",
                                "owner": owner_alias,
                                "email": sim_g_email,
                                "phone": "0812-0000-0000",
                                "password_hash": "",
                                "provider": "google",
                                "rating": 5.0,
                                "reviews_count": 0,
                                "loc": "Jl. Margonda Raya, Depok",
                                "max_radius": 5,
                                "is_open": True,
                                "desc": "Katering sehat mitra baru DapurKos.id.",
                                "badges": ["High Protein"],
                                "balance_available": 0,
                                "balance_escrow": 0,
                                "payout_channel": "Transfer Bank",
                                "bank_name": "BCA",
                                "bank_account": f"8800112233 a.n. {owner_alias}",
                                "menus": [],
                            }
                            st.session_state.active_partner_id = new_id
                            st.session_state.mitra_authenticated = True
                            st.toast(f"Akun mitra baru '{owner_alias}' dibuat via Google!")
                            st.rerun()

        # 2. Login Email/Sandi & Pendaftaran Mitra Baru
        tab_login, tab_register = st.tabs(["🔑 Masuk Akun Mitra", "🏪 Daftar Mitra Katering Baru"])

        with tab_login:
            with st.form("mitra_login_form"):
                m_email = st.text_input("Email Mitra", value="ibu.ani@dapurkos.id")
                m_pass = st.text_input("Kata Sandi", value="mitra123", type="password")
                st.caption("💡 Akun demo: `ibu.ani@dapurkos.id` | Sandi: `mitra123`")
                if st.form_submit_button("Masuk ke Dashboard Dapur", type="primary", use_container_width=True):
                    found = next(
                        (p for p in st.session_state.partners.values() if p["email"].lower() == m_email.strip().lower()),
                        None,
                    )
                    if found and found["password_hash"] == hash_password(m_pass):
                        st.session_state.active_partner_id = found["id"]
                        st.session_state.mitra_authenticated = True
                        st.toast(f"Berhasil masuk ke {found['name']}!")
                        st.rerun()
                    else:
                        st.error("Email atau kata sandi mitra tidak cocok.")

        with tab_register:
            with st.form("mitra_register_form"):
                st.markdown("**Informasi Usaha Katering**")
                reg_store = st.text_input("Nama Katering / Dapur", placeholder="Contoh: Dapur Sehat Nusantara")
                reg_owner = st.text_input("Nama Pemilik / PIC Dapur", placeholder="Contoh: Siti Rahmawati")
                rc1, rc2 = st.columns(2)
                with rc1:
                    reg_email = st.text_input("Email Usaha", placeholder="dapur@email.com")
                    reg_pass = st.text_input("Buat Kata Sandi", type="password")
                with rc2:
                    reg_phone = st.text_input("Nomor WhatsApp Dapur", placeholder="0812-xxxx-xxxx")
                    reg_badges = st.multiselect("Spesialisasi Diet", DIET_TAGS, default=["High Protein"])

                reg_loc = st.text_input("Alamat Lengkap Dapur", placeholder="Jl. Margonda Raya No.10, Depok")

                st.markdown("**Rekening Pencairan Dana (Payout)**")
                bc1, bc2 = st.columns(2)
                with bc1:
                    reg_bank = st.selectbox("Bank / E-Wallet Tujuan", ["BCA", "Mandiri", "BRI", "BNI", "GoPay", "OVO", "DANA"])
                with bc2:
                    reg_acc = st.text_input("Nomor Rekening / No. HP & Atas Nama", placeholder="1234567890 a.n. Siti Rahmawati")

                if st.form_submit_button("🚀 Daftarkan Katering & Buka Dashboard", type="primary", use_container_width=True):
                    if not reg_store.strip() or not reg_email.strip() or not reg_pass:
                        st.error("Nama katering, email usaha, dan kata sandi wajib diisi.")
                    elif any(p["email"].lower() == reg_email.strip().lower() for p in st.session_state.partners.values()):
                        st.error("Email tersebut sudah terdaftar sebagai mitra.")
                    else:
                        new_id = max(st.session_state.partners.keys(), default=0) + 1
                        ch_type = "E-Wallet" if reg_bank in ("GoPay", "OVO", "DANA") else "Transfer Bank"
                        st.session_state.partners[new_id] = {
                            "id": new_id,
                            "name": reg_store.strip(),
                            "owner": reg_owner.strip() or "Mitra DapurKos",
                            "email": reg_email.strip().lower(),
                            "phone": reg_phone.strip() or "0812-0000-0000",
                            "password_hash": hash_password(reg_pass),
                            "provider": "email",
                            "rating": 5.0,
                            "reviews_count": 0,
                            "loc": reg_loc.strip() or "Depok, Jawa Barat",
                            "max_radius": 5,
                            "is_open": True,
                            "desc": f"Katering sehat {reg_store.strip()} siap melayani langganan harian anak kos.",
                            "badges": reg_badges if reg_badges else ["High Protein"],
                            "balance_available": 0,
                            "balance_escrow": 0,
                            "payout_channel": ch_type,
                            "bank_name": reg_bank,
                            "bank_account": reg_acc.strip() or "Belum diisi",
                            "menus": [],
                        }
                        st.session_state.active_partner_id = new_id
                        st.session_state.mitra_authenticated = True
                        st.balloons()
                        st.toast(f"🎉 Selamat bergabung, {reg_store.strip()}!")
                        st.rerun()


# ==========================================
# HEADER & NAVIGASI UTAMA MITRA
# ==========================================
def render_header():
    partner = get_current_partner()
    status_dot = "🟢 Buka Menerima Pesanan" if partner["is_open"] else "🔴 Tutup Sementara"
    auth_badge = "🔵 Google Account" if partner.get("provider") == "google" else "✉️ Akun Mitra"

    col_banner, col_right = st.columns([4.3, 1])
    with col_banner:
        st.markdown(
            f"""
            <div class="mitra-banner">
                <div style="display:flex;align-items:center;flex-wrap:wrap;gap:8px;">
                    <div class="mitra-brand">Dapur<span>Kos</span>.id <span class="mitra-badge">PORTAL MITRA</span></div>
                    <span class="mitra-badge">{auth_badge}</span>
                </div>
                <div style="margin-top:8px;font-size:0.95rem;font-weight:600;">
                    🏪 {partner['name']} (PIC: {partner['owner']}) &nbsp;•&nbsp; {status_dot}
                </div>
                <div style="font-size:0.8rem;opacity:0.85;margin-top:2px;">
                    📍 {partner['loc']} &nbsp;|&nbsp; ⭐ {partner['rating']} ({partner['reviews_count']} ulasan)
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_right:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🚪 Logout", key="mitra_logout_top", use_container_width=True):
            logout_mitra()

    new_orders_cnt = len(get_partner_orders("Baru"))
    active_orders_cnt = len(get_partner_orders("Aktif"))
    unreplied_cnt = len(
        [r for r in st.session_state.reviews if r["partner_id"] == partner["id"] and not r["reply"]]
    )

    nav_items = [
        ("dashboard", "📊 Dashboard & Dapur"),
        ("orders", f"📦 Pesanan ({new_orders_cnt} Baru / {active_orders_cnt} Aktif)"),
        ("menus", f"🍱 Kelola Menu ({len(partner['menus'])})"),
        ("reviews", f"⭐ Ulasan ({unreplied_cnt})"),
        ("finance", "💰 Keuangan & Payout"),
        ("settings", "⚙️ Profil Toko"),
    ]
    cols = st.columns(len(nav_items))
    for idx, (key, label) in enumerate(nav_items):
        with cols[idx]:
            if st.button(
                label,
                key=f"mitra_nav_{key}",
                use_container_width=True,
                type="primary" if st.session_state.mitra_page == key else "secondary",
            ):
                st.session_state.mitra_page = key
                st.rerun()
    st.divider()


# ==========================================
# MODUL 1: DASHBOARD & REKAP DAPUR HARIAN
# ==========================================
def render_dashboard():
    partner = get_current_partner()
    active_orders = get_partner_orders("Aktif")
    new_orders = get_partner_orders("Baru")
    completed_orders = get_partner_orders("Selesai")

    total_gross_month = sum(o["total_gross"] for o in active_orders + completed_orders)
    total_net_month = int(total_gross_month * 0.90)

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-title">Pendapatan Bersih (Bulan Ini)</div>
                <div class="kpi-value">{format_rupiah(total_net_month)}</div>
                <div class="kpi-sub">Setelah potongan platform 10%</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-title">Langganan Aktif</div>
                <div class="kpi-value">{len(active_orders)} Pelanggan</div>
                <div class="kpi-sub">+{len(new_orders)} pesanan lunas menunggu</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k3:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-title">Porsi Dimasak Hari Ini</div>
                <div class="kpi-value">{len(active_orders)} Porsi</div>
                <div class="kpi-sub">Terjadwal dalam 3 kloter kirim</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k4:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-title">Saldo Siap Cair</div>
                <div class="kpi-value">{format_rupiah(partner['balance_available'])}</div>
                <div class="kpi-sub">Tujuan: {partner['bank_name']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("")
    left_col, right_col = st.columns([1.35, 1])

    with left_col:
        st.markdown("### 👨‍🍳 Rekap Persiapan Dapur Hari Ini")
        st.caption("Ringkasan otomatis porsi yang harus dimasak berdasarkan langganan aktif hari ini.")

        if not active_orders:
            st.info("Belum ada porsi aktif yang perlu dimasak hari ini.")
        else:
            slots = ["06:00 - 08:00 WIB", "11:00 - 13:00 WIB", "17:00 - 19:00 WIB"]
            for slot in slots:
                slot_orders = [o for o in active_orders if o["delivery_slot"] == slot]
                if slot_orders:
                    menu_counts = {}
                    for o in slot_orders:
                        menu_counts[o["menu_name"]] = menu_counts.get(o["menu_name"], 0) + 1

                    summary_lines = "".join(
                        f"<li><strong>{cnt}x</strong> {m_name}</li>" for m_name, cnt in menu_counts.items()
                    )
                    notes_list = [
                        f"• <b>{o['customer_name']}</b> ({o['menu_name']}): <i>{o['notes']}</i>"
                        for o in slot_orders
                        if o["notes"] and o["notes"] != "-"
                    ]
                    notes_html = (
                        "<div style='margin-top:8px;padding-top:6px;border-top:1px dashed #CED4DA;font-size:0.8rem;color:#E65100;'>"
                        "<b>⚠️ Catatan Khusus / Alergi:</b><br>" + "<br>".join(notes_list) + "</div>"
                        if notes_list
                        else ""
                    )

                    st.markdown(
                        f"""
                        <div class="prep-box">
                            <div style="display:flex;justify-content:space-between;align-items:center;">
                                <span style="font-weight:700;color:#15421F;">🕒 Kloter {slot}</span>
                                <span class="pill-green">Total: {len(slot_orders)} Porsi</span>
                            </div>
                            <ul style="margin:8px 0 0 18px;padding:0;font-size:0.88rem;">
                                {summary_lines}
                            </ul>
                            {notes_html}
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

    with right_col:
        st.markdown("### 📈 Tren Porsi Terkirim (7 Hari Terakhir)")
        chart_df = pd.DataFrame(
            {
                "Hari": ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"],
                "Porsi Terkirim": [18, 22, 20, 25, 24, 19, 15],
            }
        ).set_index("Hari")
        st.bar_chart(chart_df, color="#15421F", height=260)

        if new_orders:
            st.warning(f"🔔 Ada **{len(new_orders)} pesanan baru** (pembayaran terverifikasi) menunggu konfirmasi!")
            if st.button("Proses Pesanan Baru Sekarang →", type="primary", use_container_width=True):
                st.session_state.mitra_page = "orders"
                st.rerun()


# ==========================================
# MODUL 2: MANAJEMEN PESANAN & STATUS PEMBAYARAN
# ==========================================
def render_orders():
    st.markdown("## 📦 Manajemen Pesanan & Pengiriman Harian")

    new_orders = get_partner_orders("Baru")
    active_orders = get_partner_orders("Aktif")
    done_orders = get_partner_orders("Selesai")

    tab_new, tab_active, tab_done = st.tabs(
        [
            f"🆕 Perlu Konfirmasi ({len(new_orders)})",
            f"🚚 Langganan Aktif ({len(active_orders)})",
            f"✅ Riwayat Selesai ({len(done_orders)})",
        ]
    )

    with tab_new:
        if not new_orders:
            st.info("Tidak ada pesanan baru yang menunggu konfirmasi.")
        for o in new_orders:
            with st.container(border=True):
                c1, c2 = st.columns([3, 1.3])
                with c1:
                    st.markdown(
                        f"**{o['order_id']}** · <span class='pill-red'>Baru Masuk</span> "
                        f"<span class='pill-green'>💳 {o['payment_method']} — {o['payment_status']}</span>",
                        unsafe_allow_html=True,
                    )
                    st.markdown(f"#### {o['menu_name']} ({o['duration_days']} Hari)")
                    st.write(f"👤 **Pelanggan:** {o['customer_name']} (`{o['customer_phone']}`)")
                    st.write(f"📍 **Alamat Kos:** {o['address']}")
                    st.write(f"🕒 **Jadwal Kirim:** {o['delivery_slot']}")
                    if o["notes"] and o["notes"] != "-":
                        st.markdown(f"<span class='pill-orange'>⚠️ Catatan: {o['notes']}</span>", unsafe_allow_html=True)
                with c2:
                    net_val = int(o["total_gross"] * 0.90)
                    st.caption("Pendapatan Bersih Mitra")
                    st.markdown(f"### {format_rupiah(net_val)}")
                    st.caption(f"(Bruto: {format_rupiah(o['total_gross'])})")

                    if st.button("✅ Terima Pesanan", key=f"acc_{o['order_id']}", type="primary", use_container_width=True):
                        o["status"] = "Aktif"
                        o["current_day"] = 1
                        o["daily_status"] = "Menunggu Masak"
                        partner = get_current_partner()
                        partner["balance_escrow"] += net_val
                        st.toast(f"Pesanan {o['order_id']} diterima! Dana Rp{net_val:,} masuk ke saldo tertahan.")
                        st.rerun()

                    if st.button("❌ Tolak (Auto-Refund)", key=f"rej_{o['order_id']}", use_container_width=True):
                        st.session_state.orders = [x for x in st.session_state.orders if x["order_id"] != o["order_id"]]
                        st.toast(f"Pesanan {o['order_id']} ditolak, dana dikembalikan ke {o['payment_method']} pelanggan.")
                        st.rerun()

    with tab_active:
        if not active_orders:
            st.info("Belum ada langganan yang sedang berjalan.")
        for o in active_orders:
            with st.container(border=True):
                top_a, top_b = st.columns([3, 1])
                with top_a:
                    st.markdown(
                        f"**{o['order_id']}** · Hari ke-**{o['current_day']}** dari **{o['duration_days']}** hari · "
                        f"<span class='pill-green'>💳 {o['payment_method']}</span>",
                        unsafe_allow_html=True,
                    )
                    st.markdown(f"#### {o['menu_name']} — {o['customer_name']}")
                with top_b:
                    st.markdown(
                        f"<div style='text-align:right;'><span class='pill-blue'>{o['daily_status']}</span></div>",
                        unsafe_allow_html=True,
                    )

                st.progress(o["current_day"] / o["duration_days"])

                det1, det2 = st.columns([2.5, 1.5])
                with det1:
                    st.write(f"📍 {o['address']} (`{o['customer_phone']}`)")
                    st.write(f"🕒 Kloter: **{o['delivery_slot']}** | Catatan: _{o['notes']}_")
                with det2:
                    curr_stage_idx = DAILY_STAGES.index(o["daily_status"]) if o["daily_status"] in DAILY_STAGES else 0
                    new_stage = st.selectbox(
                        "Status Pengiriman Hari Ini",
                        DAILY_STAGES,
                        index=curr_stage_idx,
                        key=f"stage_{o['order_id']}",
                    )
                    b_upd1, b_upd2 = st.columns(2)
                    with b_upd1:
                        if st.button("Simpan Status", key=f"save_st_{o['order_id']}", use_container_width=True):
                            o["daily_status"] = new_stage
                            st.toast(f"Status {o['order_id']} diubah ke '{new_stage}'")
                            st.rerun()
                    with b_upd2:
                        if st.button("Lanjut Hari +1", key=f"next_day_{o['order_id']}", type="primary", use_container_width=True):
                            if o["current_day"] + 1 >= o["duration_days"]:
                                o["current_day"] = o["duration_days"]
                                o["status"] = "Selesai"
                                o["daily_status"] = "Selesai"
                                partner = get_current_partner()
                                net_earned = int(o["total_gross"] * 0.90)
                                partner["balance_escrow"] = max(0, partner["balance_escrow"] - net_earned)
                                partner["balance_available"] += net_earned
                                st.toast(f"🎉 Langganan {o['order_id']} selesai! Dana cair ke saldo aktif.")
                            else:
                                o["current_day"] += 1
                                o["daily_status"] = "Menunggu Masak"
                                st.toast(f"Berlanjut ke Hari ke-{o['current_day']}")
                            st.rerun()

    with tab_done:
        if not done_orders:
            st.info("Belum ada riwayat pesanan selesai.")
        for o in done_orders:
            with st.container(border=True):
                st.markdown(
                    f"**{o['order_id']}** · ✅ Selesai ({o['duration_days']} Hari) · "
                    f"<span class='pill-green'>💳 {o['payment_method']}</span>",
                    unsafe_allow_html=True,
                )
                st.write(
                    f"**{o['menu_name']}** — Pelanggan: {o['customer_name']} | "
                    f"Pendapatan Bersih: **{format_rupiah(int(o['total_gross'] * 0.90))}**"
                )


# ==========================================
# MODUL 3: KELOLA PAKET MENU
# ==========================================
def render_menus():
    partner = get_current_partner()
    st.markdown("## 🍱 Kelola Paket Menu Katering")

    with st.expander("➕ Tambah Paket Menu Baru", expanded=len(partner["menus"]) == 0):
        with st.form("form_add_menu", clear_on_submit=True):
            fc1, fc2 = st.columns(2)
            with fc1:
                m_name = st.text_input("Nama Paket Menu", placeholder="Contoh: Paket High Protein C")
                m_price = st.number_input("Harga per Hari (Rp)", min_value=10000, max_value=200000, value=30000, step=1000)
                m_tags = st.multiselect("Tag Kategori Diet", DIET_TAGS, default=["High Protein"])
            with fc2:
                m_img = st.text_input(
                    "URL Foto Menu",
                    value="https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=600&h=400&fit=crop",
                )
                m_allergens = st.multiselect("Tag Bebas Alergen", ALLERGEN_TAGS)

            m_desc = st.text_area("Deskripsi Lauk & Komposisi", placeholder="Jelaskan lauk utama, karbohidrat, sayur, dan keunggulannya...")

            st.markdown("**Informasi Nilai Gizi (per porsi)**")
            nc1, nc2, nc3, nc4 = st.columns(4)
            with nc1:
                m_cal = st.number_input("Kalori (kkal)", 100, 1500, 450, 10)
            with nc2:
                m_prot = st.number_input("Protein (g)", 1, 150, 32, 1)
            with nc3:
                m_carb = st.number_input("Karbohidrat (g)", 1, 200, 42, 1)
            with nc4:
                m_fat = st.number_input("Lemak (g)", 1, 100, 14, 1)

            submitted = st.form_submit_button("💾 Simpan Paket Menu", type="primary", use_container_width=True)
            if submitted:
                if not m_name.strip() or not m_desc.strip():
                    st.error("Nama paket dan deskripsi wajib diisi.")
                else:
                    new_id = max([m["id"] for m in partner["menus"]], default=100) + 1
                    partner["menus"].append(
                        {
                            "id": new_id,
                            "name": m_name.strip(),
                            "desc": m_desc.strip(),
                            "price": int(m_price),
                            "img": m_img.strip(),
                            "tags": m_tags if m_tags else ["High Protein"],
                            "allergens": m_allergens,
                            "cal": int(m_cal),
                            "protein": int(m_prot),
                            "carb": int(m_carb),
                            "fat": int(m_fat),
                            "available": True,
                        }
                    )
                    st.toast(f"Menu '{m_name}' berhasil ditambahkan!")
                    st.rerun()

    st.markdown(f"### Daftar Paket Menu ({len(partner['menus'])} Paket)")
    if not partner["menus"]:
        st.info("Belum ada paket menu. Tambahkan paket pertamamu lewat form di atas agar muncul di halaman pelanggan.")

    for idx, m in enumerate(partner["menus"]):
        with st.container(border=True):
            mc1, mc2, mc3 = st.columns([1.2, 2.8, 1.2])
            with mc1:
                st.image(m["img"], use_container_width=True)
            with mc2:
                status_badge = "<span class='pill-green'>Tersedia</span>" if m["available"] else "<span class='pill-red'>Habis / Nonaktif</span>"
                st.markdown(f"#### {m['name']} {status_badge}", unsafe_allow_html=True)
                st.write(m["desc"])
                tags_html = "".join(f"<span class='pill-green'>{t}</span>" for t in m["tags"])
                all_html = "".join(f"<span class='pill-orange'>⚠️ {a}</span>" for a in m["allergens"])
                st.markdown(tags_html + all_html, unsafe_allow_html=True)
                st.caption(f"🔥 {m['cal']} kkal · 💪 Protein {m['protein']}g · 🍚 Karbo {m['carb']}g · 🥑 Lemak {m['fat']}g")
            with mc3:
                st.caption("Harga / hari")
                st.markdown(f"### {format_rupiah(m['price'])}")

                toggle_lbl = "Nonaktifkan" if m["available"] else "Aktifkan"
                if st.button(toggle_lbl, key=f"tog_m_{m['id']}", use_container_width=True):
                    m["available"] = not m["available"]
                    st.toast(f"Status '{m['name']}' diperbarui.")
                    st.rerun()

                if st.button("🗑️ Hapus", key=f"del_m_{m['id']}", use_container_width=True):
                    partner["menus"].pop(idx)
                    st.toast(f"Menu '{m['name']}' dihapus.")
                    st.rerun()


# ==========================================
# MODUL 4: ULASAN PELANGGAN & BALASAN MITRA
# ==========================================
def render_reviews():
    partner = get_current_partner()
    st.markdown("## ⭐ Ulasan Pelanggan & Reputasi")

    partner_reviews = [r for r in st.session_state.reviews if r["partner_id"] == partner["id"]]
    if not partner_reviews:
        st.info("Belum ada ulasan dari pelanggan untuk katering ini.")
        return

    for r in partner_reviews:
        with st.container(border=True):
            st.markdown(f"**{r['customer']}** · Paket: _{r['menu']}_ · `{r['date']}`")
            st.markdown("⭐" * r["rating"] + "☆" * (5 - r["rating"]))
            st.write(r["text"])

            if r["reply"]:
                st.success(f"**Balasan {partner['name']}:** {r['reply']}")
            else:
                with st.form(key=f"reply_form_{r['id']}"):
                    reply_txt = st.text_input("Tulis balasan untuk pelanggan...", key=f"rep_in_{r['id']}")
                    if st.form_submit_button("Kirim Balasan", type="primary"):
                        if reply_txt.strip():
                            r["reply"] = reply_txt.strip()
                            st.toast("Balasan ulasan berhasil dipublikasikan!")
                            st.rerun()


# ==========================================
# MODUL 5: KEUANGAN & PENCAIRAN SALDO (BANK / E-WALLET)
# ==========================================
def render_finance():
    partner = get_current_partner()
    st.markdown("## 💰 Keuangan & Pencairan Dana (*Payout*)")

    f1, f2 = st.columns(2)
    with f1:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-title">Saldo Siap Ditarik</div>
                <div class="kpi-value">{format_rupiah(partner['balance_available'])}</div>
                <div class="kpi-sub">Tujuan Utama: {partner['bank_name']} ({partner['bank_account']})</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with f2:
        st.markdown(
            f"""
            <div class="kpi-card" style="border-left-color:#F57C00;">
                <div class="kpi-title">Dana Tertahan (Escrow Langganan Aktif)</div>
                <div class="kpi-value">{format_rupiah(partner['balance_escrow'])}</div>
                <div class="kpi-sub" style="color:#E65100;">Otomatis cair setelah durasi langganan selesai</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("")
    with st.container(border=True):
        st.markdown("### 🏦 Ajukan Pencairan Dana (Transfer Bank / E-Wallet)")
        st.caption("Mendukung pencairan langsung ke Rekening Bank (BCA, Mandiri, BRI, BNI) maupun E-Wallet (GoPay, OVO, DANA).")

        wc1, wc2, wc3 = st.columns([1.2, 1.5, 1.3])
        with wc1:
            channel_opts = ["BCA", "Mandiri", "BRI", "BNI", "GoPay", "OVO", "DANA"]
            def_idx = channel_opts.index(partner["bank_name"]) if partner["bank_name"] in channel_opts else 0
            selected_dest_bank = st.selectbox("Saluran Pencairan", channel_opts, index=def_idx)
        with wc2:
            dest_account = st.text_input("Nomor Rekening / No. HP E-Wallet", value=partner["bank_account"])
        with wc3:
            max_wd = max(50000, partner["balance_available"])
            withdraw_amount = st.number_input(
                "Nominal Penarikan (Rp)",
                min_value=50000,
                max_value=max_wd,
                value=min(500000, max_wd),
                step=50000,
            )

        if st.button("💸 Cairkan Dana Sekarang", type="primary", use_container_width=True):
            if partner["balance_available"] < withdraw_amount:
                st.error("Saldo siap tarik tidak mencukupi.")
            elif not dest_account.strip():
                st.error("Nomor rekening atau e-wallet tujuan wajib diisi.")
            else:
                res = request_partner_payout(
                    partner=partner,
                    amount=int(withdraw_amount),
                    channel=selected_dest_bank,
                    destination=dest_account.strip(),
                )
                partner["balance_available"] -= int(withdraw_amount)
                st.session_state.payouts.insert(
                    0,
                    {
                        "partner_id": partner["id"],
                        "date": datetime.now().strftime("%d %b %Y"),
                        "ref": res["ref"],
                        "dest": f"{selected_dest_bank} • {dest_account.strip()}",
                        "amount": int(withdraw_amount),
                        "status": res["status"],
                    },
                )
                st.toast(f"✅ Pencairan {format_rupiah(int(withdraw_amount))} ke {selected_dest_bank} berhasil diproses!")
                st.rerun()

    st.markdown("### 📜 Riwayat Pencairan Dana Mitra")
    my_payouts = [p for p in st.session_state.payouts if p["partner_id"] == partner["id"]]
    if not my_payouts:
        st.info("Belum ada riwayat penarikan dana.")
    else:
        payout_df = pd.DataFrame(my_payouts)[["date", "ref", "dest", "amount", "status"]]
        payout_df["amount"] = payout_df["amount"].apply(format_rupiah)
        payout_df.columns = ["Tanggal", "No. Referensi Iris", "Tujuan Pencairan", "Nominal", "Status"]
        st.dataframe(payout_df, use_container_width=True, hide_index=True)


# ==========================================
# MODUL 6: PROFIL & PENGATURAN OPERASIONAL TOKO
# ==========================================
def render_settings():
    partner = get_current_partner()
    st.markdown("## ⚙️ Profil & Operasional Katering")

    with st.form("form_store_settings"):
        s1, s2 = st.columns(2)
        with s1:
            store_name = st.text_input("Nama Katering", value=partner["name"])
            owner_name = st.text_input("Nama Pemilik / PIC Dapur", value=partner["owner"])
            max_rad = st.slider("Radius Maksimal Pengiriman (km)", 1, 15, int(partner["max_radius"]))
        with s2:
            is_open = st.toggle("Status Toko Buka (Menerima Langganan Baru)", value=partner["is_open"])
            bank_opts = ["BCA", "Mandiri", "BRI", "BNI", "GoPay", "OVO", "DANA"]
            b_idx = bank_opts.index(partner["bank_name"]) if partner["bank_name"] in bank_opts else 0
            bank_name = st.selectbox("Rekening / E-Wallet Utama", bank_opts, index=b_idx)
            bank_acc = st.text_input("Nomor & Atas Nama Rekening", value=partner["bank_account"])

        store_loc = st.text_input("Alamat Lengkap Dapur", value=partner["loc"])
        store_desc = st.text_area("Deskripsi Katering", value=partner["desc"])

        if st.form_submit_button("💾 Simpan Perubahan Toko", type="primary", use_container_width=True):
            partner["name"] = store_name.strip()
            partner["owner"] = owner_name.strip()
            partner["max_radius"] = max_rad
            partner["is_open"] = is_open
            partner["bank_name"] = bank_name
            partner["bank_account"] = bank_acc.strip()
            partner["loc"] = store_loc.strip()
            partner["desc"] = store_desc.strip()
            st.toast("✅ Pengaturan toko berhasil disimpan!")
            st.rerun()


# ==========================================
# ROUTER UTAMA MITRA
# ==========================================
if not st.session_state.mitra_authenticated:
    render_mitra_auth()
else:
    render_header()
    mitra_routes = {
        "dashboard": render_dashboard,
        "orders": render_orders,
        "menus": render_menus,
        "reviews": render_reviews,
        "finance": render_finance,
        "settings": render_settings,
    }
    mitra_routes.get(st.session_state.mitra_page, render_dashboard)()
