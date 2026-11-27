import streamlit as st
import pandas as pd
from datetime import datetime, timedelta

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
# DATA MASTER MITRA & PESANAN
# ==========================================
PARTNERS = {
    1: {
        "id": 1,
        "name": "Dapur Sehat Ibu Ani",
        "owner": "Ibu Ani Suryani",
        "rating": 4.8,
        "reviews_count": 234,
        "loc": "Jl. Margonda Raya No.45, Depok",
        "max_radius": 5,
        "is_open": True,
        "desc": "Catering rumahan dengan menu sehat dan bergizi. Menggunakan bahan organik pilihan, cocok untuk anak kos yang ingin makan sehat tanpa ribet.",
        "badges": ["High Protein", "Dairy-Free"],
        "balance_available": 2450000,
        "balance_escrow": 910000,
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
        "rating": 4.9,
        "reviews_count": 512,
        "loc": "Jl. Kenari No.8, Beji, Depok",
        "max_radius": 6,
        "is_open": True,
        "desc": "100% plant-based catering. Menu kreatif berbasis tumbuhan yang lezat dan bernutrisi tinggi. Tersertifikasi halal.",
        "badges": ["Vegan", "Gluten-Free"],
        "balance_available": 3820000,
        "balance_escrow": 1470000,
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
        "order_id": "#DK-20261127-105",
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
        "status": "Baru",
        "daily_status": "Menunggu Konfirmasi",
    },
    {
        "order_id": "#DK-20261127-106",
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
    {"date": "20 Nov 2026", "ref": "WD-882910", "bank": "BCA •••• 2831", "amount": 1500000, "status": "Berhasil"},
    {"date": "10 Nov 2026", "ref": "WD-881045", "bank": "BCA •••• 2831", "amount": 2100000, "status": "Berhasil"},
]

DIET_TAGS = ["High Protein", "Vegan", "Vegetarian", "Rendah Kalori", "Diet Keto", "Low Carb", "Paleo"]
ALLERGEN_TAGS = ["Dairy-Free", "Nut-Free", "Gluten-Free"]
DAILY_STAGES = ["Menunggu Masak", "Sedang Dimasak", "Siap Kirim", "Sedang Dikirim", "Terkirim Hari Ini"]


# ==========================================
# SESSION STATE
# ==========================================
def init_state():
    defaults = {
        "mitra_page": "dashboard",
        "active_partner_id": 1,
        "partners": PARTNERS,
        "orders": INITIAL_ORDERS,
        "reviews": INITIAL_REVIEWS,
        "payouts": INITIAL_PAYOUTS,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


init_state()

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


def render_header():
    partner = get_current_partner()
    status_dot = "🟢 Buka Menerima Pesanan" if partner["is_open"] else "🔴 Tutup Sementara"

    col_banner, col_switch = st.columns([4, 1.3])
    with col_banner:
        st.markdown(
            f"""
            <div class="mitra-banner">
                <div style="display:flex;align-items:center;flex-wrap:wrap;gap:8px;">
                    <div class="mitra-brand">Dapur<span>Kos</span>.id <span class="mitra-badge">PORTAL MITRA</span></div>
                </div>
                <div style="margin-top:8px;font-size:0.95rem;font-weight:600;">
                    🏪 {partner['name']} &nbsp;•&nbsp; {status_dot}
                </div>
                <div style="font-size:0.8rem;opacity:0.85;margin-top:2px;">
                    📍 {partner['loc']} &nbsp;|&nbsp; ⭐ {partner['rating']} ({partner['reviews_count']} ulasan)
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_switch:
        st.caption("🔄 Simulasi Akun Mitra:")
        partner_options = {p["id"]: p["name"] for p in st.session_state.partners.values()}
        chosen_id = st.selectbox(
            "Pilih Mitra",
            options=list(partner_options.keys()),
            format_func=lambda x: partner_options[x],
            index=list(partner_options.keys()).index(st.session_state.active_partner_id),
            label_visibility="collapsed",
        )
        if chosen_id != st.session_state.active_partner_id:
            st.session_state.active_partner_id = chosen_id
            st.rerun()

    # Navigasi Utama Mitra
    new_orders_cnt = len(get_partner_orders("Baru"))
    active_orders_cnt = len(get_partner_orders("Aktif"))
    unreplied_cnt = len(
        [r for r in st.session_state.reviews if r["partner_id"] == partner["id"] and not r["reply"]]
    )

    nav_items = [
        ("dashboard", "📊 Dashboard & Dapur"),
        ("orders", f"📦 Pesanan ({new_orders_cnt} Baru / {active_orders_cnt} Aktif)"),
        ("menus", f"🍱 Kelola Menu ({len(partner['menus'])})"),
        ("reviews", f"⭐ Ulasan ({unreplied_cnt} Belum Dibalas)"),
        ("finance", "💰 Keuangan"),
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

    # Estimasi omzet bersih (potong komisi platform 10%)
    total_gross_month = sum(o["total_gross"] for o in active_orders + completed_orders)
    total_net_month = int(total_gross_month * 0.90)

    # KPI Cards
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-title">Pendapatan Bersih (Bulan Ini)</div>
                <div class="kpi-value">{format_rupiah(total_net_month)}</div>
                <div class="kpi-sub">Setelah potongan komisi 10%</div>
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
                <div class="kpi-sub">+{len(new_orders)} pesanan baru menunggu</div>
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
                <div class="kpi-sub">Untuk pengiriman 3 kloter</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k4:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-title">Rating & Performa Toko</div>
                <div class="kpi-value">⭐ {partner['rating']} / 5.0</div>
                <div class="kpi-sub">Dari {partner['reviews_count']} ulasan anak kos</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("")
    left_col, right_col = st.columns([1.35, 1])

    # Rekap Persiapan Dapur (Kitchen Prep) per Kloter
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
                    # Hitung jumlah per menu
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

    # Grafik Penjualan Mingguan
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
            st.warning(f"🔔 Ada **{len(new_orders)} pesanan langganan baru** yang menunggu konfirmasi dapur!")
            if st.button("Proses Pesanan Baru Sekarang →", type="primary", use_container_width=True):
                st.session_state.mitra_page = "orders"
                st.rerun()


# ==========================================
# MODUL 2: MANAJEMEN PESANAN & PENGIRIMAN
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

    # Tab 1: Pesanan Baru
    with tab_new:
        if not new_orders:
            st.info("Tidak ada pesanan baru yang menunggu konfirmasi.")
        for o in new_orders:
            with st.container(border=True):
                c1, c2 = st.columns([3, 1.2])
                with c1:
                    st.markdown(f"**{o['order_id']}** · <span class='pill-red'>Baru Masuk</span>", unsafe_allow_html=True)
                    st.markdown(f"#### {o['menu_name']} ({o['duration_days']} Hari)")
                    st.write(f"👤 **Pelanggan:** {o['customer_name']} (`{o['customer_phone']}`)")
                    st.write(f"📍 **Alamat Kos:** {o['address']}")
                    st.write(f"🕒 **Jadwal Kirim:** {o['delivery_slot']}")
                    if o["notes"] and o["notes"] != "-":
                        st.markdown(f"<span class='pill-orange'>⚠️ Catatan: {o['notes']}</span>", unsafe_allow_html=True)
                with c2:
                    net_val = int(o["total_gross"] * 0.90)
                    st.caption("Pendapatan Bersih")
                    st.markdown(f"### {format_rupiah(net_val)}")
                    st.caption(f"(Bruto: {format_rupiah(o['total_gross'])})")

                    if st.button("✅ Terima Pesanan", key=f"acc_{o['order_id']}", type="primary", use_container_width=True):
                        o["status"] = "Aktif"
                        o["current_day"] = 1
                        o["daily_status"] = "Menunggu Masak"
                        st.toast(f"Pesanan {o['order_id']} diterima! Masuk jadwal dapur.")
                        st.rerun()

                    if st.button("❌ Tolak", key=f"rej_{o['order_id']}", use_container_width=True):
                        st.session_state.orders = [x for x in st.session_state.orders if x["order_id"] != o["order_id"]]
                        st.toast(f"Pesanan {o['order_id']} ditolak.")
                        st.rerun()

    # Tab 2: Langganan Aktif (Update Status Harian)
    with tab_active:
        if not active_orders:
            st.info("Belum ada langganan yang sedang berjalan.")
        for o in active_orders:
            with st.container(border=True):
                top_a, top_b = st.columns([3, 1])
                with top_a:
                    st.markdown(
                        f"**{o['order_id']}** · Hari ke-**{o['current_day']}** dari **{o['duration_days']}** hari"
                    )
                    st.markdown(f"#### {o['menu_name']} — {o['customer_name']}")
                with top_b:
                    st.markdown(f"<div style='text-align:right;'><span class='pill-blue'>{o['daily_status']}</span></div>", unsafe_allow_html=True)

                st.progress(o["current_day"] / o["duration_days"])

                det1, det2 = st.columns([2.5, 1.5])
                with det1:
                    st.write(f"📍 {o['address']} (`{o['customer_phone']}`)")
                    st.write(f"🕒 Kloter: **{o['delivery_slot']}** | Catatan: _{o['notes']}_")
                with det2:
                    curr_stage_idx = (
                        DAILY_STAGES.index(o["daily_status"]) if o["daily_status"] in DAILY_STAGES else 0
                    )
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
                                st.toast(f"🎉 Langganan {o['order_id']} selesai! Dana masuk ke saldo aktif.")
                            else:
                                o["current_day"] += 1
                                o["daily_status"] = "Menunggu Masak"
                                st.toast(f"Berlanjut ke Hari ke-{o['current_day']}")
                            st.rerun()

    # Tab 3: Riwayat Selesai
    with tab_done:
        if not done_orders:
            st.info("Belum ada riwayat pesanan selesai.")
        for o in done_orders:
            with st.container(border=True):
                st.markdown(f"**{o['order_id']}** · ✅ Selesai ({o['duration_days']} Hari)")
                st.write(f"**{o['menu_name']}** — Pelanggan: {o['customer_name']} | Total Bruto: **{format_rupiah(o['total_gross'])}**")


# ==========================================
# MODUL 3: KELOLA PAKET MENU
# ==========================================
def render_menus():
    partner = get_current_partner()
    st.markdown("## 🍱 Kelola Paket Menu Katering")

    # Form Tambah Paket Menu Baru
    with st.expander("➕ Tambah Paket Menu Baru", expanded=False):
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

    # Daftar Menu Aktif Mitra
    st.markdown(f"### Daftar Paket Menu ({len(partner['menus'])} Paket)")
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
# MODUL 5: KEUANGAN & PENARIKAN SALDO
# ==========================================
def render_finance():
    partner = get_current_partner()
    st.markdown("## 💰 Keuangan & Pencairan Dana")

    f1, f2 = st.columns(2)
    with f1:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-title">Saldo Siap Ditarik</div>
                <div class="kpi-value">{format_rupiah(partner['balance_available'])}</div>
                <div class="kpi-sub">Rekening Tujuan: {partner['bank_name']} ({partner['bank_account']})</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with f2:
        st.markdown(
            f"""
            <div class="kpi-card" style="border-left-color:#F57C00;">
                <div class="kpi-title">Dana Tertahan (Langganan Berjalan)</div>
                <div class="kpi-value">{format_rupiah(partner['balance_escrow'])}</div>
                <div class="kpi-sub" style="color:#E65100;">Otomatis cair setelah durasi langganan selesai</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("")
    with st.container(border=True):
        st.markdown("### 🏦 Tarik Saldo ke Rekening")
        wc1, wc2 = st.columns([2, 1])
        with wc1:
            withdraw_amount = st.number_input(
                "Nominal Penarikan (Rp)",
                min_value=50000,
                max_value=max(50000, partner["balance_available"]),
                value=min(500000, max(50000, partner["balance_available"])),
                step=50000,
            )
        with wc2:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("💸 Ajukan Penarikan", type="primary", use_container_width=True):
                if partner["balance_available"] < withdraw_amount:
                    st.error("Saldo siap tarik tidak mencukupi.")
                else:
                    partner["balance_available"] -= int(withdraw_amount)
                    st.session_state.payouts.insert(
                        0,
                        {
                            "date": datetime.now().strftime("%d %b %Y"),
                            "ref": f"WD-{datetime.now().strftime('%H%M%S')}",
                            "bank": f"{partner['bank_name']} •••• {partner['bank_account'][:4]}",
                            "amount": int(withdraw_amount),
                            "status": "Diproses",
                        },
                    )
                    st.toast(f"Penarikan {format_rupiah(int(withdraw_amount))} berhasil diajukan!")
                    st.rerun()

    st.markdown("### 📜 Riwayat Pencairan Dana")
    payout_df = pd.DataFrame(st.session_state.payouts)
    if not payout_df.empty:
        payout_df["amount"] = payout_df["amount"].apply(format_rupiah)
        payout_df.columns = ["Tanggal", "No. Referensi", "Rekening Tujuan", "Nominal", "Status"]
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
            bank_name = st.selectbox("Bank Pencairan", ["BCA", "Mandiri", "BRI", "BNI"], index=["BCA", "Mandiri", "BRI", "BNI"].index(partner["bank_name"]))
            bank_acc = st.text_input("Nomor & Nama Rekening", value=partner["bank_account"])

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