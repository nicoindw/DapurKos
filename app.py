import streamlit as st
from datetime import datetime, timedelta

# ==========================================
# KONFIGURASI HALAMAN
# ==========================================
st.set_page_config(
    page_title="Dapur Kos.id — Catering Berlangganan",
    page_icon="🥗",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ==========================================
# DATA MASTER (CATERING, DURASI, ULASAN)
# ==========================================
CATERINGS = [
    {
        "id": 1,
        "name": "Dapur Sehat Ibu Ani",
        "rating": 4.8,
        "reviews": 234,
        "distance": 1.2,
        "price": 30000,
        "badges": ["High Protein", "Dairy-Free"],
        "halal": True,
        "img": "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=600&h=400&fit=crop",
        "desc": "Catering rumahan dengan menu sehat dan bergizi. Menggunakan bahan organik pilihan, cocok untuk anak kos yang ingin makan sehat tanpa ribet.",
        "loc": "Jl. Margonda Raya No.45, Depok",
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
            },
        ],
    },
    {
        "id": 2,
        "name": "GreenBowl Catering",
        "rating": 4.9,
        "reviews": 512,
        "distance": 0.8,
        "price": 35000,
        "badges": ["Vegan", "Gluten-Free"],
        "halal": True,
        "img": "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=600&h=400&fit=crop",
        "desc": "100% plant-based catering. Menu kreatif berbasis tumbuhan yang lezat dan bernutrisi tinggi. Tersertifikasi halal.",
        "loc": "Jl. Kenari No.8, Beji, Depok",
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
            },
        ],
    },
    {
        "id": 3,
        "name": "NutriBox",
        "rating": 4.7,
        "reviews": 189,
        "distance": 2.1,
        "price": 28000,
        "badges": ["Rendah Kalori", "Vegetarian"],
        "halal": True,
        "img": "https://images.unsplash.com/photo-1490645935967-10de6ba17061?w=600&h=400&fit=crop",
        "desc": "Catering diet terjangkau untuk mahasiswa. Menu bergizi dengan porsi pas dan kalori terkontrol.",
        "loc": "Jl. UI Timur No.22, Depok",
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
            },
        ],
    },
    {
        "id": 4,
        "name": "KetoKitchen",
        "rating": 4.6,
        "reviews": 156,
        "distance": 3.5,
        "price": 45000,
        "badges": ["Diet Keto", "Low Carb"],
        "halal": True,
        "img": "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=600&h=400&fit=crop",
        "desc": "Spesialis menu keto dan low carb. Makanan tinggi lemak sehat, rendah karbohidrat untuk metabolisme optimal.",
        "loc": "Jl. Sawangan Raya No.15, Depok",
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
            },
            {
                "id": 402,
                "name": "Paket Keto Basic",
                "desc": "Ayam butter, brokoli saus keju, telur dadar jamur.",
                "price": 38000,
                "img": "https://images.unsplash.com/photo-1467003909585-2f8a72700288?w=600&h=400&fit=crop",
                "tags": ["Diet Keto"],
                "allergens": ["Nut-Free"],
                "cal": 520,
                "protein": 30,
                "carb": 12,
                "fat": 40,
            },
        ],
    },
    {
        "id": 5,
        "name": "Fit Meals ID",
        "rating": 4.5,
        "reviews": 98,
        "distance": 1.8,
        "price": 32000,
        "badges": ["High Protein", "Paleo"],
        "halal": True,
        "img": "https://images.unsplash.com/photo-1467003909585-2f8a72700288?w=600&h=400&fit=crop",
        "desc": "Meal prep sehat untuk gaya hidup aktif. Menu rotasi harian agar tidak bosan.",
        "loc": "Jl. Juanda No.30, Depok",
        "menus": [
            {
                "id": 501,
                "name": "Paket Muscle Builder",
                "desc": "Dada ayam panggang, nasi merah, sayur buncis, telur mata sapi.",
                "price": 32000,
                "img": "https://images.unsplash.com/photo-1467003909585-2f8a72700288?w=600&h=400&fit=crop",
                "tags": ["High Protein", "Paleo"],
                "allergens": ["Dairy-Free"],
                "cal": 500,
                "protein": 40,
                "carb": 42,
                "fat": 14,
            }
        ],
    },
    {
        "id": 6,
        "name": "SaladBar Depok",
        "rating": 4.4,
        "reviews": 67,
        "distance": 4.2,
        "price": 26000,
        "badges": ["Vegan", "Rendah Kalori"],
        "halal": True,
        "img": "https://images.unsplash.com/photo-1498837167922-ddd27525d352?w=600&h=400&fit=crop",
        "desc": "Salad segar setiap hari langsung dari kebun. Topping premium dan dressing homemade.",
        "loc": "Jl. Raya Sawangan No.88, Depok",
        "menus": [
            {
                "id": 601,
                "name": "Paket Salad Supreme",
                "desc": "Mix greens, cherry tomato, feta, granola, dressing balsamic.",
                "price": 26000,
                "img": "https://images.unsplash.com/photo-1498837167922-ddd27525d352?w=600&h=400&fit=crop",
                "tags": ["Vegan", "Rendah Kalori"],
                "allergens": ["Gluten-Free"],
                "cal": 250,
                "protein": 12,
                "carb": 28,
                "fat": 10,
            }
        ],
    },
    {
        "id": 7,
        "name": "Bento Sehat Mama",
        "rating": 4.3,
        "reviews": 145,
        "distance": 1.5,
        "price": 20000,
        "badges": ["Vegetarian"],
        "halal": True,
        "img": "https://images.unsplash.com/photo-1540189549336-e6e99c3679fe?w=600&h=400&fit=crop",
        "desc": "Bento rumahan bergizi lengkap. Porsi pas kenyang, harga ramah kantong mahasiswa.",
        "loc": "Jl. Nusantara Raya No.5, Depok",
        "menus": [
            {
                "id": 701,
                "name": "Bento Spesial Sayuran",
                "desc": "Nasi putih, capcay, tahu bacem, tempe orek, acar timun.",
                "price": 20000,
                "img": "https://images.unsplash.com/photo-1540189549336-e6e99c3679fe?w=600&h=400&fit=crop",
                "tags": ["Vegetarian"],
                "allergens": [],
                "cal": 400,
                "protein": 18,
                "carb": 55,
                "fat": 12,
            }
        ],
    },
    {
        "id": 8,
        "name": "Clean Eats Co.",
        "rating": 4.8,
        "reviews": 310,
        "distance": 2.8,
        "price": 38000,
        "badges": ["High Protein", "Gluten-Free"],
        "halal": True,
        "img": "https://images.unsplash.com/photo-1547592180-85f173990554?w=600&h=400&fit=crop",
        "desc": "Premium clean eating catering. Tanpa MSG, tanpa pengawet, 100% bahan segar pilihan.",
        "loc": "Jl. Kemang Selatan No.12, Depok",
        "menus": [
            {
                "id": 801,
                "name": "Paket Clean Supreme",
                "desc": "Grilled chicken breast, quinoa, roasted vegetables, lemon herb sauce.",
                "price": 38000,
                "img": "https://images.unsplash.com/photo-1547592180-85f173990554?w=600&h=400&fit=crop",
                "tags": ["High Protein", "Gluten-Free"],
                "allergens": ["Dairy-Free", "Nut-Free"],
                "cal": 480,
                "protein": 38,
                "carb": 38,
                "fat": 16,
            }
        ],
    },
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

SEARCH_SUGGESTIONS = [
    "High Protein",
    "Ayam Panggang",
    "Dapur Sehat Ibu Ani",
    "Vegan",
    "Salad",
    "Diet Keto",
    "GreenBowl Catering",
    "Rendah Kalori",
    "NutriBox",
    "Quinoa Bowl",
]

DEFAULT_REVIEWS = [
    {"name": "Budi Santoso", "initial": "BS", "rating": 5, "date": "20 Sep 2026", "text": "Makanannya enak banget! Porsi pas, bumbunya mantap. Sudah langganan 3 bulan dan selalu puas."},
    {"name": "Dewi Lestari", "initial": "DL", "rating": 4, "date": "18 Sep 2026", "text": "Menu variatif dan sehat. Sayangnya kadang nasi terlalu lembek, tapi overall bagus."},
    {"name": "Ahmad Rizky", "initial": "AR", "rating": 5, "date": "15 Sep 2026", "text": "Harga terjangkau untuk kualitas sekelas ini. Pengiriman selalu tepat waktu. Recommended!"},
    {"name": "Siti Nurhaliza", "initial": "SN", "rating": 4, "date": "10 Sep 2026", "text": "Senang banget ada opsi dairy-free. Packaging rapi dan ramah lingkungan."},
    {"name": "Fajar Prasetyo", "initial": "FP", "rating": 5, "date": "5 Sep 2026", "text": "Paket keto-nya juara! Sudah turun 5kg dalam sebulan. Terima kasih DapurKos!"},
]

DEFAULT_ACTIVE_ORDERS = [
    {
        "order_id": "#DK-20260920-001",
        "status": "Diproses",
        "step": 3,
        "menu_name": "Paket High Protein A",
        "catering_name": "Dapur Sehat Ibu Ani",
        "duration_label": "7 Hari",
        "progress_text": "Hari ke-3 dari 7",
        "total": 210000,
        "img": "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=200&h=200&fit=crop",
    },
    {
        "order_id": "#DK-20260918-003",
        "status": "Dikirim",
        "step": 4,
        "menu_name": "Paket Vegan Delight",
        "catering_name": "GreenBowl Catering",
        "duration_label": "14 Hari",
        "progress_text": "Hari ke-12 dari 14",
        "total": 490000,
        "img": "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=200&h=200&fit=crop",
    },
]

DEFAULT_HISTORY_ORDERS = [
    {
        "catering_id": 3,
        "menu_id": 302,
        "menu_name": "Paket Rendah Kalori B",
        "catering_name": "NutriBox",
        "duration_label": "7 Hari",
        "completed_date": "10 Sep 2026",
        "total": 245000,
        "img": "https://images.unsplash.com/photo-1490645935967-10de6ba17061?w=200&h=200&fit=crop",
    },
    {
        "catering_id": 4,
        "menu_id": 401,
        "menu_name": "Paket Diet Keto Premium",
        "catering_name": "KetoKitchen",
        "duration_label": "30 Hari",
        "completed_date": "1 Sep 2026",
        "total": 750000,
        "img": "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=200&h=200&fit=crop",
    },
    {
        "catering_id": 1,
        "menu_id": 102,
        "menu_name": "Paket High Protein B",
        "catering_name": "Dapur Sehat Ibu Ani",
        "duration_label": "14 Hari",
        "completed_date": "15 Aug 2026",
        "total": 420000,
        "img": "https://images.unsplash.com/photo-1498837167922-ddd27525d352?w=200&h=200&fit=crop",
    },
]

# ==========================================
# STATE MANAGEMENT
# ==========================================
def init_state():
    defaults = {
        "page": "home",
        "favorites": {1, 2},
        "cart": [],
        "selected_catering_id": 1,
        "selected_menu_id": 101,
        "review_target": {"menu": "Paket Rendah Kalori B", "catering": "NutriBox Catering"},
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
        "reviews": list(DEFAULT_REVIEWS),
        "active_orders": list(DEFAULT_ACTIVE_ORDERS),
        "history_orders": list(DEFAULT_HISTORY_ORDERS),
        "user_profile": {
            "name": "Rina Sari",
            "email": "rina.sari@email.com",
            "address_label": "Kost Mawar",
            "address_full": "Jl. Margonda Raya No.12, Depok, Jawa Barat 16424",
            "payment_default": "OVO",
            "diet_pref": ["High Protein"],
        },
        "profile_subview": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


init_state()

# ==========================================
# CUSTOM CSS (TEMA DAPUR KOS.ID)
# ==========================================
st.markdown(
    """
<style>
:root {
    --primary: #15421F;
    --primary-light: #1d5a2a;
    --primary-lighter: #e8f5e9;
    --accent: #8BC34A;
}
.block-container {
    padding-top: 1.2rem;
    padding-bottom: 3rem;
    max-width: 820px;
}
.dk-header {
    background: linear-gradient(135deg, #15421F 0%, #1d5a2a 100%);
    color: white;
    padding: 18px 22px;
    border-radius: 16px;
    margin-bottom: 14px;
    box-shadow: 0 4px 14px rgba(21, 66, 31, 0.18);
}
.dk-brand {
    font-size: 1.55rem;
    font-weight: 800;
    letter-spacing: -0.5px;
}
.dk-brand span {
    color: #8BC34A;
}
.dk-loc {
    font-size: 0.85rem;
    opacity: 0.9;
    margin-top: 4px;
}
.promo-box {
    border-radius: 14px;
    padding: 18px;
    color: white;
    min-height: 145px;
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
.price-tag {
    color: #15421F;
    font-weight: 800;
    font-size: 1.05rem;
}
.nutrition-card {
    background: #F8F9FA;
    border-radius: 10px;
    padding: 12px 8px;
    text-align: center;
    border: 1px solid #E9ECEF;
}
.nutrition-val {
    font-size: 1.15rem;
    font-weight: 800;
    color: #15421F;
}
.nutrition-lbl {
    font-size: 0.75rem;
    color: #6C757D;
}
.status-active {
    background: #e8f5e9;
    color: #15421F;
    padding: 4px 12px;
    border-radius: 12px;
    font-size: 0.75rem;
    font-weight: 700;
}
.status-shipping {
    background: #E3F2FD;
    color: #1976D2;
    padding: 4px 12px;
    border-radius: 12px;
    font-size: 0.75rem;
    font-weight: 700;
}
.profile-banner {
    background: linear-gradient(135deg, #15421F, #2E7D32);
    color: white;
    padding: 28px 20px;
    border-radius: 16px;
    text-align: center;
    margin-bottom: 16px;
}
.avatar-circle {
    width: 68px;
    height: 68px;
    border-radius: 50%;
    background: rgba(255,255,255,0.2);
    border: 3px solid rgba(255,255,255,0.45);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.4rem;
    font-weight: 700;
    margin: 0 auto 10px auto;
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


def get_catering(cat_id: int):
    return next((c for c in CATERINGS if c["id"] == cat_id), CATERINGS[0])


def get_menu(cat_id: int, menu_id: int):
    cat = get_catering(cat_id)
    return next((m for m in cat["menus"] if m["id"] == menu_id), cat["menus"][0])


def navigate_to(page: str, **kwargs):
    for k, v in kwargs.items():
        st.session_state[k] = v
    st.session_state.page = page
    st.rerun()


def toggle_favorite(cat_id: int):
    if cat_id in st.session_state.favorites:
        st.session_state.favorites.remove(cat_id)
        st.toast("Dihapus dari favorit")
    else:
        st.session_state.favorites.add(cat_id)
        st.toast("Ditambahkan ke favorit ❤️")


def render_top_shell():
    prof = st.session_state.user_profile
    st.markdown(
        f"""
        <div class="dk-header">
            <div style="display:flex;justify-content:space-between;align-items:center;">
                <div class="dk-brand">Dapur<span>Kos</span>.id</div>
                <div style="font-size:0.8rem;background:rgba(255,255,255,0.15);padding:4px 10px;border-radius:12px;">
                    Halo, {prof['name'].split()[0]} 👋
                </div>
            </div>
            <div class="dk-loc">📍 {prof['address_label']}, {prof['address_full']}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    cart_count = len(st.session_state.cart)
    order_count = len(st.session_state.active_orders)
    fav_count = len(st.session_state.favorites)

    nav_items = [
        ("home", "🏠 Beranda"),
        ("filter", "🔍 Cari"),
        ("cart", f"🛒 Keranjang ({cart_count})"),
        ("orders", f"📦 Pesanan ({order_count})"),
        ("favorites", f"❤️ Favorit ({fav_count})"),
        ("profile", "👤 Profil"),
    ]
    cols = st.columns(len(nav_items))
    for idx, (page_key, label) in enumerate(nav_items):
        is_current = st.session_state.page == page_key or (
            page_key == "home" and st.session_state.page in ("detail", "menu_detail")
        ) or (page_key == "orders" and st.session_state.page == "review")
        with cols[idx]:
            if st.button(
                label,
                key=f"nav_{page_key}",
                use_container_width=True,
                type="primary" if is_current else "secondary",
            ):
                navigate_to(page_key)


def render_catering_card(c: dict, prefix: str):
    is_fav = c["id"] in st.session_state.favorites
    with st.container(border=True):
        st.image(c["img"], use_container_width=True)
        badges_html = "".join(f'<span class="badge-pill">{b}</span>' for b in c["badges"])
        st.markdown(badges_html, unsafe_allow_html=True)
        st.markdown(f"**{c['name']}**")
        st.caption(f"⭐ {c['rating']} ({c['reviews']} review) · 📍 {c['distance']} km")
        st.markdown(
            f'<div class="price-tag">{format_rupiah(c["price"])} <span style="font-size:0.78rem;color:#6c757d;font-weight:400;">/ hari</span></div>',
            unsafe_allow_html=True,
        )
        b1, b2 = st.columns([3, 1])
        with b1:
            if st.button("Lihat Menu", key=f"{prefix}_open_{c['id']}", use_container_width=True, type="primary"):
                navigate_to("detail", selected_catering_id=c["id"])
        with b2:
            if st.button("❤️" if is_fav else "🤍", key=f"{prefix}_fav_{c['id']}", use_container_width=True):
                toggle_favorite(c["id"])
                st.rerun()


# ==========================================
# HALAMAN 1: BERANDA (HOME)
# ==========================================
def render_home():
    # Search Bar & Filter Shortcut
    c_search, c_sugg, c_btn = st.columns([3, 2, 1])
    with c_search:
        q = st.text_input(
            "Pencarian",
            placeholder="Cari catering, menu, atau diet...",
            label_visibility="collapsed",
            key="home_search_input",
        )
    with c_sugg:
        quick_pick = st.selectbox(
            "Saran Cepat",
            ["⚡ Saran Pencarian..."] + SEARCH_SUGGESTIONS,
            label_visibility="collapsed",
            key="home_quick_pick",
        )
    with c_btn:
        if st.button("🎛️ Filter", key="home_go_filter", use_container_width=True):
            chosen_q = q if q else ("" if quick_pick.startswith("⚡") else quick_pick)
            navigate_to("filter", filter_query=chosen_q)

    if q or (quick_pick and not quick_pick.startswith("⚡")):
        target_q = q if q else quick_pick
        if st.button(f"🔍 Cari '{target_q}' di Halaman Pencarian →", key="home_exec_search", type="primary"):
            navigate_to("filter", filter_query=target_q)

    # Promo Banner
    st.markdown("### 🎁 Promo Spesial")
    p1, p2, p3 = st.columns(3)
    with p1:
        st.markdown(
            """
            <div class="promo-box promo-green">
                <h4>🎉 Diskon 30% Minggu Ini!</h4>
                <p>Langganan 1 bulan paket diet sehat, mulai Rp25rb/hari.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with p2:
        st.markdown(
            """
            <div class="promo-box promo-orange">
                <h4>🔥 Gratis Ongkir!</h4>
                <p>Untuk langganan 7 hari pertama catering baru.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with p3:
        st.markdown(
            """
            <div class="promo-box promo-blue">
                <h4>💪 Challenge Sehat 30 Hari</h4>
                <p>Ikuti tantangan diet sehat dan dapatkan hadiah menarik!</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Kategori Diet
    st.markdown("### 🥗 Kategori Diet")
    cat_labels = [f"{icon} {name}" for name, icon in DIET_CATEGORIES]
    current_idx = next(
        (i for i, (name, _) in enumerate(DIET_CATEGORIES) if name == st.session_state.home_category),
        0,
    )
    selected_label = st.radio(
        "Pilih Kategori",
        cat_labels,
        index=current_idx,
        horizontal=True,
        label_visibility="collapsed",
        key="home_cat_radio",
    )
    chosen_cat = selected_label.split(" ", 1)[1]
    st.session_state.home_category = chosen_cat

    # Filter populer berdasarkan chip kategori
    if chosen_cat == "Semua":
        popular_list = CATERINGS[:4]
    else:
        popular_list = [c for c in CATERINGS if chosen_cat in c["badges"]]

    # Catering Populer
    h_pop1, h_pop2 = st.columns([4, 1])
    with h_pop1:
        st.markdown("### Catering Populer 🔥")
    with h_pop2:
        if st.button("Lihat Semua →", key="see_all_pop"):
            navigate_to("filter")

    if not popular_list:
        st.info(f"Belum ada catering pada kategori **{chosen_cat}**.")
    else:
        cols = st.columns(2)
        for i, c in enumerate(popular_list):
            with cols[i % 2]:
                render_catering_card(c, prefix="home_pop")

    # Terdekat dari Kamu
    h_near1, h_near2 = st.columns([4, 1])
    with h_near1:
        st.markdown("### Terdekat dari Kamu 📍")
    with h_near2:
        if st.button("Lihat Semua →", key="see_all_near"):
            navigate_to("filter")

    nearby_list = sorted(CATERINGS, key=lambda x: x["distance"])[:4]
    cols_near = st.columns(2)
    for i, c in enumerate(nearby_list):
        with cols_near[i % 2]:
            render_catering_card(c, prefix="home_near")


# ==========================================
# HALAMAN 2: FILTER & PENCARIAN
# ==========================================
def render_filter():
    st.markdown("## 🔍 Filter & Pencarian")

    query = st.text_input(
        "Cari catering, menu, atau kategori diet",
        value=st.session_state.filter_query,
        placeholder="Contoh: Ayam, Vegan, Ibu Ani...",
    )
    st.session_state.filter_query = query

    with st.expander("⚙️ Pengaturan Filter Lanjutan", expanded=True):
        diet_names = [name for name, _ in DIET_CATEGORIES]
        selected_diets = st.multiselect(
            "🥗 Kategori Diet",
            options=diet_names,
            default=st.session_state.filter_diets,
        )
        st.session_state.filter_diets = selected_diets

        st.markdown("**⚠️ Kebutuhan Khusus / Alergi**")
        ac1, ac2 = st.columns(2)
        with ac1:
            dairy_free = st.checkbox("Bebas Dairy (Dairy-Free)", value=st.session_state.filter_dairy_free)
            nut_free = st.checkbox("Bebas Kacang (Nut-Free)", value=st.session_state.filter_nut_free)
        with ac2:
            gluten_free = st.checkbox("Bebas Gluten (Gluten-Free)", value=st.session_state.filter_gluten_free)
            halal_cert = st.checkbox("Halal Certified", value=st.session_state.filter_halal)

        st.session_state.filter_dairy_free = dairy_free
        st.session_state.filter_nut_free = nut_free
        st.session_state.filter_gluten_free = gluten_free
        st.session_state.filter_halal = halal_cert

        sc1, sc2, sc3 = st.columns(3)
        with sc1:
            min_rating = st.slider("⭐ Rating Minimum", 1.0, 5.0, float(st.session_state.filter_rating), 0.5)
            st.session_state.filter_rating = min_rating
        with sc2:
            max_price = st.slider("💰 Harga Maks/hari", 15000, 100000, int(st.session_state.filter_price), 5000)
            st.session_state.filter_price = max_price
        with sc3:
            max_dist = st.slider("📍 Jarak Maks (km)", 1, 15, int(st.session_state.filter_dist), 1)
            st.session_state.filter_dist = max_dist

        if st.button("🔄 Reset Filter", key="btn_reset_filter"):
            st.session_state.filter_query = ""
            st.session_state.filter_diets = ["Semua"]
            st.session_state.filter_dairy_free = False
            st.session_state.filter_nut_free = False
            st.session_state.filter_gluten_free = False
            st.session_state.filter_halal = False
            st.session_state.filter_rating = 3.0
            st.session_state.filter_price = 60000
            st.session_state.filter_dist = 5
            st.rerun()

    # Proses filtering
    q_low = query.strip().lower()
    required_tags = []
    if dairy_free:
        required_tags.append("Dairy-Free")
    if nut_free:
        required_tags.append("Nut-Free")
    if gluten_free:
        required_tags.append("Gluten-Free")

    results = []
    for c in CATERINGS:
        # Match query di nama catering, badge, atau nama menu
        if q_low:
            in_name = q_low in c["name"].lower()
            in_badge = any(q_low in b.lower() for b in c["badges"])
            in_menu = any(q_low in m["name"].lower() or q_low in m["desc"].lower() for m in c["menus"])
            if not (in_name or in_badge or in_menu):
                continue

        # Match diet category
        if selected_diets and "Semua" not in selected_diets:
            if not any(b in selected_diets for b in c["badges"]):
                continue

        # Match allergen/special needs
        if required_tags:
            cat_all_tags = set(c["badges"])
            for m in c["menus"]:
                cat_all_tags.update(m["allergens"])
            if not all(req in cat_all_tags for req in required_tags):
                continue

        if halal_cert and not c.get("halal", True):
            continue
        if c["price"] > max_price:
            continue
        if c["rating"] < min_rating:
            continue
        if c["distance"] > max_dist:
            continue

        results.append(c)

    st.markdown(f"### Hasil Pencarian ({len(results)} catering)")
    if not results:
        st.warning("Tidak ada hasil yang cocok. Coba ubah kata kunci atau longgarkan filter pencarian.")
    else:
        cols = st.columns(2)
        for i, c in enumerate(results):
            with cols[i % 2]:
                render_catering_card(c, prefix="filter_res")


# ==========================================
# HALAMAN 3: DETAIL CATERING
# ==========================================
def render_detail():
    c = get_catering(st.session_state.selected_catering_id)
    is_fav = c["id"] in st.session_state.favorites

    top1, top2, top3 = st.columns([2, 1, 1])
    with top1:
        if st.button("← Kembali ke Beranda", key="detail_back"):
            navigate_to("home")
    with top2:
        if st.button("❤️ Hapus Favorit" if is_fav else "🤍 Simpan Favorit", key="detail_fav", use_container_width=True):
            toggle_favorite(c["id"])
            st.rerun()
    with top3:
        if st.button("🔗 Bagikan", key="detail_share", use_container_width=True):
            st.toast(f"Link {c['name']} disalin ke clipboard!")

    st.image(c["img"], use_container_width=True)
    st.markdown(f"## {c['name']}")
    st.markdown(f"⭐ **{c['rating']}** ({c['reviews']} review) · 📍 **{c['distance']} km**")
    st.markdown("".join(f'<span class="badge-pill">{b}</span>' for b in c["badges"]), unsafe_allow_html=True)
    st.write(c["desc"])

    tab_menu, tab_review, tab_info = st.tabs(["🍱 Menu", "⭐ Review", "ℹ️ Info"])

    with tab_menu:
        for m in c["menus"]:
            with st.container(border=True):
                mc1, mc2 = st.columns([1, 2])
                with mc1:
                    st.image(m["img"], use_container_width=True)
                with mc2:
                    st.markdown(f"**{m['name']}**")
                    st.caption(m["desc"])
                    tags_html = "".join(f'<span class="badge-pill">{t}</span>' for t in m["tags"])
                    allergens_html = "".join(f'<span class="badge-warn">⚠️ {a}</span>' for a in m["allergens"])
                    st.markdown(tags_html + allergens_html, unsafe_allow_html=True)
                    st.markdown(
                        f'<div class="price-tag">{format_rupiah(m["price"])} <span style="font-size:0.78rem;color:#6c757d;font-weight:400;">/ hari</span></div>',
                        unsafe_allow_html=True,
                    )
                    if st.button("Pilih Paket & Durasi →", key=f"open_menu_{m['id']}", type="primary"):
                        navigate_to("menu_detail", selected_catering_id=c["id"], selected_menu_id=m["id"])

    with tab_review:
        for r in st.session_state.reviews[:4]:
            with st.container(border=True):
                stars = "⭐" * r["rating"] + "☆" * (5 - r["rating"])
                st.markdown(f"**{r['name']}** · _{r['date']}_")
                st.markdown(stars)
                st.write(r["text"])

    with tab_info:
        st.markdown("#### Tentang Catering")
        st.write(c["desc"])
        st.markdown("#### Jam Operasional")
        st.write("- **Senin - Sabtu:** 06:00 - 20:00 WIB\n- **Minggu:** 07:00 - 15:00 WIB")
        st.markdown("#### Lokasi")
        st.write(f"📍 {c['loc']}")


# ==========================================
# HALAMAN 4: DETAIL MENU & PILIH DURASI
# ==========================================
def render_menu_detail():
    c = get_catering(st.session_state.selected_catering_id)
    m = get_menu(c["id"], st.session_state.selected_menu_id)

    if st.button(f"← Kembali ke {c['name']}", key="md_back"):
        navigate_to("detail", selected_catering_id=c["id"])

    st.image(m["img"], use_container_width=True)
    st.markdown(f"## {m['name']}")
    st.caption(f"Oleh **{c['name']}**")
    st.write(m["desc"])

    # Informasi Nutrisi
    st.markdown("#### 📊 Informasi Nilai Gizi (per porsi)")
    n1, n2, n3, n4 = st.columns(4)
    nutrition_items = [
        (n1, f"{m['cal']}", "Kalori (kkal)"),
        (n2, f"{m['protein']}g", "Protein"),
        (n3, f"{m['carb']}g", "Karbohidrat"),
        (n4, f"{m['fat']}g", "Lemak"),
    ]
    for col, val, lbl in nutrition_items:
        with col:
            st.markdown(
                f'<div class="nutrition-card"><div class="nutrition-val">{val}</div><div class="nutrition-lbl">{lbl}</div></div>',
                unsafe_allow_html=True,
            )

    # Tag Alergen & Diet
    st.markdown("#### 🏷️ Tag Alergen & Diet")
    safe_html = "".join(f'<span class="badge-pill">✅ {t}</span>' for t in m["tags"])
    warn_html = "".join(f'<span class="badge-warn">⚠️ {a}</span>' for a in m["allergens"])
    st.markdown(safe_html + warn_html, unsafe_allow_html=True)

    # Pilih Durasi Langganan
    st.markdown("#### 📅 Pilih Durasi Langganan")
    dur_options = [
        f"{d['label']} — {format_rupiah(round(m['price'] * d['discount'] * d['days']))}"
        for d in DURATIONS
    ]
    chosen_dur_str = st.radio(
        "Durasi Paket",
        dur_options,
        index=2,  # Default: 7 Hari
        label_visibility="collapsed",
        key=f"dur_radio_{m['id']}",
    )
    dur_idx = dur_options.index(chosen_dur_str)
    selected_dur = DURATIONS[dur_idx]
    total_price = round(m["price"] * selected_dur["discount"] * selected_dur["days"])

    st.divider()
    p_left, p_right = st.columns([2, 2])
    with p_left:
        st.caption("Total Harga Langganan")
        st.markdown(f"### {format_rupiah(total_price)}")
    with p_right:
        if st.button("🛒 Tambah ke Keranjang", key="md_add_cart", type="primary", use_container_width=True):
            st.session_state.cart.append(
                {
                    "menu": m,
                    "catering": c,
                    "duration": selected_dur,
                    "total": total_price,
                }
            )
            st.toast("Ditambahkan ke keranjang! 🛒")
            navigate_to("cart")


# ==========================================
# HALAMAN 5: KERANJANG & CHECKOUT
# ==========================================
def render_cart():
    h1, h2 = st.columns([4, 1])
    with h1:
        st.markdown("## 🛒 Keranjang Belanja")
    with h2:
        if st.session_state.cart:
            if st.button("🗑️ Hapus Semua", key="cart_clear"):
                st.session_state.cart = []
                st.toast("Keranjang dikosongkan")
                st.rerun()

    if not st.session_state.cart:
        st.info("Keranjang kosong. Yuk mulai pesan catering sehat favoritmu!")
        if st.button("🔍 Jelajahi Catering", key="cart_empty_explore", type="primary"):
            navigate_to("home")
        return

    # Daftar item di keranjang
    for idx, item in enumerate(st.session_state.cart):
        with st.container(border=True):
            ic1, ic2, ic3 = st.columns([1, 3, 1])
            with ic1:
                st.image(item["menu"]["img"], use_container_width=True)
            with ic2:
                st.markdown(f"**{item['menu']['name']}**")
                st.caption(f"{item['catering']['name']} · 📅 {item['duration']['label']}")
                st.markdown(f'<div class="price-tag">{format_rupiah(item["total"])}</div>', unsafe_allow_html=True)
            with ic3:
                if st.button("Hapus", key=f"rm_cart_{idx}"):
                    st.session_state.cart.pop(idx)
                    st.toast("Item dihapus dari keranjang")
                    st.rerun()

    st.markdown("### 📅 Jadwal Pengiriman")
    jc1, jc2 = st.columns(2)
    with jc1:
        start_date = st.date_input("Tanggal Mulai", value=datetime.now().date() + timedelta(days=1))
    with jc2:
        delivery_slot = st.selectbox("Jam Kirim", ["06:00 - 08:00 WIB", "11:00 - 13:00 WIB", "17:00 - 19:00 WIB"])

    st.markdown("### 📍 Alamat Pengiriman")
    prof = st.session_state.user_profile
    with st.container(border=True):
        st.markdown(f"**{prof['address_label']}**")
        st.caption(prof["address_full"])

    st.markdown("### 💳 Metode Pembayaran")
    payment_method = st.radio(
        "Pilih Metode Pembayaran",
        ["OVO", "GoPay", "DANA", "Transfer BCA"],
        horizontal=True,
        label_visibility="collapsed",
    )

    # Ringkasan Pembayaran
    subtotal = sum(item["total"] for item in st.session_state.cart)
    delivery_fee = 5000
    discount = round(subtotal * 0.05)
    grand_total = subtotal + delivery_fee - discount

    st.markdown("### 📝 Ringkasan Pembayaran")
    with st.container(border=True):
        r1, r2 = st.columns([3, 1])
        r1.write("Subtotal")
        r2.write(f"**{format_rupiah(subtotal)}**")

        r1.write("Ongkos Kirim")
        r2.write(f"**{format_rupiah(delivery_fee)}**")

        r1.write("Diskon Langganan (5%)")
        r2.markdown(f"<span style='color:#2E7D32;font-weight:700;'>-{format_rupiah(discount)}</span>", unsafe_allow_html=True)

        st.divider()
        t1, t2 = st.columns([3, 1])
        t1.markdown("#### Total Bayar")
        t2.markdown(f"#### {format_rupiah(grand_total)}")

    if st.button("✅ Konfirmasi Pesanan", key="btn_checkout", type="primary", use_container_width=True):
        for idx, item in enumerate(st.session_state.cart):
            new_order = {
                "order_id": f"#DK-{datetime.now().strftime('%Y%m%d')}-{100 + len(st.session_state.active_orders) + idx}",
                "status": "Diproses",
                "step": 2,
                "menu_name": item["menu"]["name"],
                "catering_name": item["catering"]["name"],
                "duration_label": item["duration"]["label"],
                "progress_text": f"Mulai {start_date.strftime('%d %b %Y')} ({delivery_slot}) · {payment_method}",
                "total": item["total"],
                "img": item["menu"]["img"],
            }
            st.session_state.active_orders.insert(0, new_order)

        st.session_state.cart = []
        st.balloons()
        st.toast("🎉 Pesanan berhasil dibuat!")
        navigate_to("orders")


# ==========================================
# HALAMAN 6: PESANAN SAYA (AKTIF & RIWAYAT)
# ==========================================
def render_orders():
    st.markdown("## 📦 Pesanan Saya")
    tab_aktif, tab_riwayat = st.tabs(["🚚 Pesanan Aktif", "📜 Riwayat Pesanan"])

    with tab_aktif:
        if not st.session_state.active_orders:
            st.info("Belum ada pesanan aktif saat ini.")
        for o in st.session_state.active_orders:
            with st.container(border=True):
                oh1, oh2 = st.columns([3, 1])
                oh1.caption(f"**{o['order_id']}**")
                badge_cls = "status-active" if o["status"] == "Diproses" else "status-shipping"
                oh2.markdown(f'<div style="text-align:right;"><span class="{badge_cls}">{o["status"]}</span></div>', unsafe_allow_html=True)

                st.progress(o["step"] / 4, text=f"Tahap Pengiriman: {o['step']} dari 4 ({o['status']})")

                ob1, ob2 = st.columns([1, 4])
                with ob1:
                    st.image(o["img"], use_container_width=True)
                with ob2:
                    st.markdown(f"**{o['menu_name']}**")
                    st.caption(f"{o['duration_label']} • {o['catering_name']}")
                    st.markdown(f"🕒 {o['progress_text']} — **{format_rupiah(o['total'])}**")

    with tab_riwayat:
        for idx, h in enumerate(st.session_state.history_orders):
            with st.container(border=True):
                hc1, hc2 = st.columns([1, 4])
                with hc1:
                    st.image(h["img"], use_container_width=True)
                with hc2:
                    st.markdown(f"**{h['menu_name']}**")
                    st.caption(f"{h['catering_name']} • {h['duration_label']} • Selesai {h['completed_date']}")
                    st.markdown(f'<div class="price-tag">{format_rupiah(h["total"])}</div>', unsafe_allow_html=True)

                    ac1, ac2 = st.columns(2)
                    with ac1:
                        if st.button("🔄 Pesan Lagi", key=f"reorder_{idx}", type="primary", use_container_width=True):
                            cat = get_catering(h["catering_id"])
                            menu = get_menu(h["catering_id"], h["menu_id"])
                            st.session_state.cart.append(
                                {
                                    "menu": menu,
                                    "catering": cat,
                                    "duration": DURATIONS[2],
                                    "total": round(menu["price"] * DURATIONS[2]["discount"] * DURATIONS[2]["days"]),
                                }
                            )
                            st.toast("Ditambahkan ke keranjang! 🛒")
                            navigate_to("cart")
                    with ac2:
                        if st.button("⭐ Beri Review", key=f"give_rev_{idx}", use_container_width=True):
                            navigate_to(
                                "review",
                                review_target={"menu": h["menu_name"], "catering": h["catering_name"]},
                            )


# ==========================================
# HALAMAN 7: BERI REVIEW
# ==========================================
def render_review():
    if st.button("← Kembali ke Pesanan Saya", key="rev_back"):
        navigate_to("orders")

    target = st.session_state.review_target
    st.markdown("## ⭐ Beri Review")
    with st.container(border=True):
        st.markdown(f"### {target['menu']}")
        st.caption(target["catering"])

        rating = st.slider("Berikan Rating (1 - 5 Bintang)", 1, 5, 5)
        st.markdown("⭐" * rating)
        comment = st.text_area("Tulis Ulasan", placeholder="Ceritakan pengalamanmu dengan catering ini...")

        if st.button("Kirim Review", key="submit_rev_btn", type="primary", use_container_width=True):
            if not comment.strip():
                st.warning("Tulis ulasan singkat terlebih dahulu.")
            else:
                prof = st.session_state.user_profile
                initials = "".join(p[0].upper() for p in prof["name"].split()[:2])
                st.session_state.reviews.insert(
                    0,
                    {
                        "name": prof["name"],
                        "initial": initials,
                        "rating": rating,
                        "date": datetime.now().strftime("%d %b %Y"),
                        "text": comment.strip(),
                    },
                )
                st.toast("✅ Review berhasil dikirim!")
                navigate_to("orders")

    st.markdown("### 💬 Review Lainnya")
    for r in st.session_state.reviews:
        with st.container(border=True):
            st.markdown(f"**{r['name']}** · _{r['date']}_")
            st.markdown("⭐" * r["rating"])
            st.write(r["text"])


# ==========================================
# HALAMAN 8: FAVORIT SAYA
# ==========================================
def render_favorites():
    st.markdown("## ❤️ Favorit Saya")
    fav_cats = [c for c in CATERINGS if c["id"] in st.session_state.favorites]

    if not fav_cats:
        st.info("Belum ada catering favorit. Klik ikon hati pada catering yang kamu suka untuk menyimpannya di sini.")
        return

    for c in fav_cats:
        with st.container(border=True):
            fc1, fc2, fc3 = st.columns([1, 3, 1])
            with fc1:
                st.image(c["img"], use_container_width=True)
            with fc2:
                st.markdown(f"**{c['name']}**")
                st.caption(f"⭐ {c['rating']} · 📍 {c['distance']} km · {format_rupiah(c['price'])}/hari")
                st.markdown("".join(f'<span class="badge-pill">{b}</span>' for b in c["badges"]), unsafe_allow_html=True)
            with fc3:
                if st.button("Buka", key=f"fav_open_{c['id']}", type="primary", use_container_width=True):
                    navigate_to("detail", selected_catering_id=c["id"])
                if st.button("Hapus", key=f"fav_rm_{c['id']}", use_container_width=True):
                    toggle_favorite(c["id"])
                    st.rerun()


# ==========================================
# HALAMAN 9: PROFIL PENGGUNA
# ==========================================
def render_profile():
    prof = st.session_state.user_profile
    initials = "".join(p[0].upper() for p in prof["name"].split()[:2])

    st.markdown(
        f"""
        <div class="profile-banner">
            <div class="avatar-circle">{initials}</div>
            <div style="font-size:1.2rem;font-weight:700;">{prof['name']}</div>
            <div style="font-size:0.85rem;opacity:0.85;">{prof['email']}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.expander("👤 Edit Profil"):
        new_name = st.text_input("Nama Lengkap", value=prof["name"])
        new_email = st.text_input("Email", value=prof["email"])
        if st.button("Simpan Profil", key="save_prof", type="primary"):
            st.session_state.user_profile["name"] = new_name
            st.session_state.user_profile["email"] = new_email
            st.toast("Profil diperbarui!")
            st.rerun()

    with st.expander("📍 Alamat Pengiriman"):
        new_lbl = st.text_input("Label Alamat", value=prof["address_label"])
        new_addr = st.text_area("Alamat Lengkap", value=prof["address_full"])
        if st.button("Simpan Alamat", key="save_addr", type="primary"):
            st.session_state.user_profile["address_label"] = new_lbl
            st.session_state.user_profile["address_full"] = new_addr
            st.toast("Alamat pengiriman diperbarui!")
            st.rerun()

    with st.expander("💳 Metode Pembayaran Utama"):
        pay_def = st.selectbox(
            "Metode Default",
            ["OVO", "GoPay", "DANA", "Transfer BCA"],
            index=["OVO", "GoPay", "DANA", "Transfer BCA"].index(prof["payment_default"]),
        )
        if st.button("Simpan Metode Pembayaran", key="save_pay"):
            st.session_state.user_profile["payment_default"] = pay_def
            st.toast(f"Metode pembayaran utama diatur ke {pay_def}")

    with st.expander("🥗 Preferensi Diet"):
        diet_opts = [name for name, _ in DIET_CATEGORIES if name != "Semua"]
        prefs = st.multiselect("Pilih Preferensi Dietmu", diet_opts, default=prof["diet_pref"])
        if st.button("Simpan Preferensi Diet", key="save_diet"):
            st.session_state.user_profile["diet_pref"] = prefs
            st.toast("Preferensi diet disimpan!")

    p_btn1, p_btn2 = st.columns(2)
    with p_btn1:
        if st.button("📜 Riwayat Pesanan", key="prof_orders", use_container_width=True):
            navigate_to("orders")
    with p_btn2:
        if st.button("❤️ Favorit Saya", key="prof_favs", use_container_width=True):
            navigate_to("favorites")

    with st.expander("❓ Pusat Bantuan & Tentang DapurKos.id"):
        st.write(
            "**DapurKos.id** adalah platform catering berlangganan sehat yang dirancang khusus untuk mahasiswa dan penghuni kos."
        )
        st.write("📞 Layanan Pelanggan: `cs@dapurkos.id` | WhatsApp: `0812-0000-2026`")

    if st.button("🚪 Keluar dari Akun", key="prof_logout", use_container_width=True):
        st.toast("Berhasil keluar dari akun (mode demo)")


# ==========================================
# ROUTER UTAMA
# ==========================================
render_top_shell()

page_map = {
    "home": render_home,
    "filter": render_filter,
    "detail": render_detail,
    "menu_detail": render_menu_detail,
    "cart": render_cart,
    "orders": render_orders,
    "review": render_review,
    "favorites": render_favorites,
    "profile": render_profile,
}

page_map.get(st.session_state.page, render_home)()