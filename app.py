import base64
import os
from datetime import datetime

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ai
import auth
import cuaca
import ekspor
import logika

LOGO = "logo.png"
ADA_LOGO = os.path.exists(LOGO)

st.set_page_config(page_title="Cuaca Asikk", page_icon=LOGO if ADA_LOGO else "🌤️", layout="wide")

# ---------- Tampilan khusus Login & Register ----------
GAYA_AUTH = """
<style>
.st-key-navbar, .st-key-kartu {border:1px solid rgba(128,128,128,.3); border-radius:10px;}
.st-key-navbar {padding:12px 24px;}
.st-key-kartu {padding:24px; box-shadow:0 2px 10px rgba(0,0,0,.08);}
.st-key-kartu [data-testid="stForm"] {border:none; padding:0;}
.merek {display:flex; align-items:center; gap:10px; font-size:26px; font-weight:700;}
.merek img {height:42px;}
.merek.besar {justify-content:center; font-size:36px; margin:24px 0 12px;}
.merek.besar img {height:72px;}
</style>
"""


def merek(kelas=""):
    """Logo dan nama aplikasi. Memakai logo.png bila ada."""
    if ADA_LOGO:
        with open(LOGO, "rb") as f:
            ikon = f'<img src="data:image/png;base64,{base64.b64encode(f.read()).decode()}" alt="logo">'
    else:
        ikon = "<span>🌤️</span>"
    st.markdown(f'<div class="merek {kelas}">{ikon}<span>Cuaca Asikk</span></div>', unsafe_allow_html=True)


@st.cache_data
def muat_daftar_kota_backend(path_csv="kota_contoh.csv"):
    """Membaca daftar kota dari file CSV yang tersedia di backend."""
    if not os.path.exists(path_csv):
        return []
    try:
        tabel = pd.read_csv(path_csv)
        kolom = next((c for c in tabel.columns if c.strip().lower() == "kota"), None)
        if kolom is None:
            return []
        return tabel[kolom].dropna().astype(str).str.strip().tolist()
    except Exception:
        return []


FOLDER_APP = os.path.dirname(os.path.abspath(__file__))
# Cari wisata.csv di folder app.py, folder kerja saat ini, lalu folder induknya
KANDIDAT_WISATA = [
    os.path.join(FOLDER_APP, "wisata.csv"),
    os.path.join(os.getcwd(), "wisata.csv"),
    os.path.join(os.path.dirname(FOLDER_APP), "wisata.csv"),
]
PATH_WISATA = next((p for p in KANDIDAT_WISATA if os.path.exists(p)), KANDIDAT_WISATA[0])


def muat_wisata(path_csv=PATH_WISATA):
    """Membaca daftar tempat wisata dari CSV: list of dictionary."""
    if not os.path.exists(path_csv):
        return []
    try:
        return pd.read_csv(path_csv).fillna("").to_dict("records")
    except Exception:
        return []


@st.cache_data
def muat_peta_kabupaten(path_csv="kota_contoh.csv"):
    """Dictionary: nama kota/kecamatan (huruf kecil) -> kabupaten/kota."""
    if not os.path.exists(path_csv):
        return {}
    try:
        tabel = pd.read_csv(path_csv).fillna("")
        return {str(r["kota"]).strip().lower(): r["kabupaten_kota"] for _, r in tabel.iterrows()}
    except Exception:
        return {}


# ---------- State ----------
if "halaman" not in st.session_state:
    st.session_state.halaman = "login"   
if "user" not in st.session_state:
    st.session_state.user = None
if "riwayat" not in st.session_state:
    st.session_state.riwayat = logika.Tumpukan()   # Stack riwayat pencarian
if "hasil" not in st.session_state:
    st.session_state.hasil = None
if "saran_ai" not in st.session_state:
    st.session_state.saran_ai = None
if "input_kota" not in st.session_state:
    st.session_state.input_kota = ""
if "kota_csv_terpilih" not in st.session_state:
    daftar_awal = muat_daftar_kota_backend("kota_contoh.csv")
    st.session_state.kota_csv_terpilih = (
        ["Yogyakarta"] if "Yogyakarta" in daftar_awal else (daftar_awal[:1] if daftar_awal else [])
    )


def pindah(halaman):
    st.session_state.halaman = halaman


def tampilkan_halaman_auth():
    """Menampilkan halaman Register atau Login jika pengguna belum masuk."""
    st.markdown(GAYA_AUTH, unsafe_allow_html=True)
    di_login = st.session_state.halaman == "login"
   

    _, tengah, _ = st.columns([1, 1.1, 1])
    with tengah:
        merek("besar")
        with st.container(key="kartu"):
            if di_login:
                halaman_login()
            else:
                halaman_register()


def halaman_login():
    pesan_sukses = st.session_state.pop("pesan_sukses", None)
    if pesan_sukses:
        st.success(pesan_sukses)
    with st.form("form_login"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submit_login = st.form_submit_button("LOG IN", type="primary", width="stretch")

    if submit_login:
        sukses, hasil_auth = auth.login_user(username, password)
        if sukses:
            st.session_state.user = hasil_auth
            st.rerun()
        else:
            st.error(hasil_auth)
    st.button("Belum punya akun? Register", type="tertiary", on_click=pindah, args=("register",))


def halaman_register():
    with st.form("form_register"):
        nama_baru = st.text_input("Nama Lengkap")
        username_baru = st.text_input("Username (minimal 4 karakter, tanpa spasi)")
        password_baru = st.text_input("Password (minimal 6 karakter)", type="password")
        konfirmasi_password = st.text_input("Konfirmasi Password", type="password")
        submit_register = st.form_submit_button("REGISTER", type="primary", width="stretch")

    if submit_register:
        if password_baru != konfirmasi_password:
            st.error("Konfirmasi password tidak cocok.")
        else:
            sukses, pesan = auth.register_user(username_baru, nama_baru, password_baru)
            if sukses:
                st.session_state.pesan_sukses = "Registrasi berhasil! Silakan login."
                pindah("login")
                st.rerun()
            else:
                st.error(pesan)
    st.button("Sudah punya akun? Login", type="tertiary", on_click=pindah, args=("login",))


def logout():
    """Membersihkan sesi pengguna saat keluar."""
    st.session_state.user = None
    st.session_state.halaman = "login"
    st.session_state.hasil = None
    st.session_state.saran_ai = None
    st.session_state.riwayat = logika.Tumpukan()


# ---------- Gerbang Autentikasi ----------
if st.session_state.user is None:
    tampilkan_halaman_auth()
    st.stop()

def ambil_rahasia(nama):
    """Membaca nilai dari .streamlit/secrets.toml atau environment variable."""
    try:
        nilai = st.secrets.get(nama)
    except Exception:
        nilai = None
    return nilai or os.environ.get(nama)


def kembali():
    """Callback tombol Kembali: pop pencarian saat ini lalu muat pencarian sebelumnya."""
    riwayat = st.session_state.riwayat
    riwayat.keluarkan()
    sebelumnya = riwayat.intip()
    if sebelumnya:
        daftar_csv = muat_daftar_kota_backend("kota_contoh.csv")
        kota_sebelumnya = sebelumnya["kota"]
        st.session_state.kota_csv_terpilih = [k for k in kota_sebelumnya if k in daftar_csv]
        st.session_state.input_kota = "\n".join([k for k in kota_sebelumnya if k not in daftar_csv])
        st.session_state.muat_ulang = sebelumnya


def jalankan_pencarian(daftar_kota, jumlah_hari, aktivitas, dorong=True):
    hasil_prakiraan, lokasi_kota, nama_input, kesalahan = {}, {}, {}, []
    for nama in daftar_kota:
        try:
            lokasi = cuaca.cari_koordinat(nama)
            label = f"{lokasi['nama']}" + (f", {lokasi['negara']}" if lokasi["negara"] else "")
            hasil_prakiraan[label] = cuaca.ambil_prakiraan(lokasi, jumlah_hari)
            lokasi_kota[label] = lokasi
            nama_input[label] = nama
        except cuaca.GagalAmbilData as e:
            kesalahan.append(f"{nama}: {e}")
    for pesan in kesalahan:
        st.warning(pesan)
    if not hasil_prakiraan:
        st.session_state.hasil = None
        return
    wisata, peta_kab = muat_wisata(), muat_peta_kabupaten()
    if not wisata:
        st.warning("File wisata.csv tidak ditemukan atau kosong. Sudah dicari di:\n\n"
                   + "\n".join(f"- {p}" for p in dict.fromkeys(KANDIDAT_WISATA)))
    rencana = {}
    for k, p in hasil_prakiraan.items():
        nama = nama_input[k]
        rencana[k] = logika.tambah_wisata(
            logika.buat_rencana(p, aktivitas), wisata, nama, peta_kab.get(nama.strip().lower(), ""))
    peringkat = logika.peringkat_kota(hasil_prakiraan, aktivitas) if len(hasil_prakiraan) > 1 else []
    st.session_state.hasil = {
        "prakiraan": hasil_prakiraan, "rencana": rencana, "peringkat": peringkat,
        "aktivitas": aktivitas, "hari": jumlah_hari,
    }
    st.session_state.saran_ai = None
    if dorong:
        st.session_state.riwayat.dorong({"kota": list(daftar_kota), "hari": jumlah_hari, "aktivitas": aktivitas})


# ---------- Sidebar ----------
with st.sidebar:
    st.markdown(f"👤 Halo, **{st.session_state.user['nama_lengkap']}**")
    st.caption(f"@{st.session_state.user['username']}")
    
    st.header("Pengaturan")
    aktivitas = st.multiselect(
        "Aktivitas yang diminati",
        list(logika.PROFIL_AKTIVITAS),
        default=["Olahraga luar ruang", "Wisata kota & kuliner"],
    )
    jumlah_hari = st.slider("Jumlah hari prakiraan", 3, 7)

    st.subheader("Riwayat pencarian")
    semua = st.session_state.riwayat.semua()
    if semua:
        for item in reversed(semua):
            st.caption("• " + ", ".join(item["kota"]))
        st.button(
            "⬅ Kembali ke pencarian sebelumnya",
            on_click=kembali,
            disabled=st.session_state.riwayat.ukuran() < 2,
        )
    else:
        st.caption("Belum ada riwayat.")

    if st.button("Keluar (Logout)", use_container_width=True):
        logout()
        st.rerun()
        
# ---------- Input ----------
if ADA_LOGO:
    with open(LOGO, "rb") as f:
        data_logo = base64.b64encode(f.read()).decode()
    st.markdown(
        f'<h1><img src="data:image/png;base64,{data_logo}" alt="logo" '
        'style="height:1.3em; vertical-align:middle; margin-right:12px;">'
        'Perencana Perjalanan &amp; Aktivitas Berbasis Cuaca</h1>',
        unsafe_allow_html=True,
    )
else:
    st.title("🌤️ Perencana Perjalanan & Aktivitas Berbasis Cuaca")


daftar_kota_backend = muat_daftar_kota_backend("kota_contoh.csv")

if daftar_kota_backend:
    terpilih = st.multiselect(
        "Pilih kota dari daftar (maksimal 5 kota):",
        options=daftar_kota_backend,
        key="kota_csv_terpilih",
    )
else:
    st.warning("File daftar kota (kota_contoh.csv) tidak ditemukan atau kosong di backend.")
    terpilih = []

st.text_area(
    "Atau tambah nama kota manual (satu kota per baris)",
    key="input_kota",
    placeholder="Masukkan nama kota",
)

kota_manual = [k.strip() for k in st.session_state.input_kota.splitlines() if k.strip()]
daftar_kota = list(dict.fromkeys(terpilih + kota_manual))

if st.button("Lihat Rencana", type="primary"):
    if not daftar_kota:
        st.error("Pilih atau masukkan minimal satu kota.")
    elif not aktivitas:
        st.error("Pilih minimal satu aktivitas di sidebar.")
    elif len(daftar_kota) > 5:
        st.error("Maksimal 5 kota agar tidak melebihi batas permintaan API.")
    else:
        with st.spinner("Mengambil data cuaca..."):
            jalankan_pencarian(daftar_kota, jumlah_hari, aktivitas)

if "muat_ulang" in st.session_state:
    pilihan = st.session_state.pop("muat_ulang")
    with st.spinner("Memuat pencarian sebelumnya..."):
        jalankan_pencarian(pilihan["kota"], pilihan["hari"], pilihan["aktivitas"], dorong=False)

# ---------- Hasil ----------
hasil = st.session_state.hasil
if not hasil:
    st.info("Hasil akan tampil di sini setelah Anda menekan Lihat Rencana.")
    st.stop()

prakiraan, rencana, peringkat = hasil["prakiraan"], hasil["rencana"], hasil["peringkat"]
nama_tab = ["Prakiraan & Grafik", "Rencana Perjalanan"]
if peringkat:
    nama_tab.append("Perbandingan Kota")
nama_tab += ["Saran AI", "Ekspor"]
tab = st.tabs(nama_tab)

with tab[0]:
    kota_dipilih = st.selectbox("Kota", list(prakiraan), key="kota_grafik")
    data = prakiraan[kota_dipilih]
    df = pd.DataFrame(data)
    st.dataframe(df, hide_index=True, width="stretch")
    k1, k2 = st.columns(2)
    with k1:   # Visualisasi 1: grafik garis suhu 
        g1 = go.Figure()
        g1.add_trace(go.Scatter(x=df["tanggal"], y=df["suhu_maks"], name="Suhu maks (°C)", mode="lines+markers"))
        g1.add_trace(go.Scatter(x=df["tanggal"], y=df["suhu_min"], name="Suhu min (°C)", mode="lines+markers"))
        g1.update_layout(title="Suhu harian", yaxis_title="°C", margin=dict(t=40, b=10))
        st.plotly_chart(g1, width="stretch")
    with k2:   # Visualisasi 2: grafik batang curah hujan
        g2 = go.Figure(go.Bar(x=df["tanggal"], y=df["hujan_mm"], name="Curah hujan (mm)"))
        g2.update_layout(title="Curah hujan harian", yaxis_title="mm", margin=dict(t=40, b=10))
        st.plotly_chart(g2, width="stretch")
    frek = logika.hitung_frekuensi(data)      # Dictionary counter
    st.caption("Jumlah hari per kondisi: " + ", ".join(f"{k} = {v}" for k, v in frek.items()))

with tab[1]:
    kota_r = st.selectbox("Kota", list(rencana), key="kota_rencana")
    st.caption(f"Data wisata dimuat: {len(muat_wisata())} tempat (file: {PATH_WISATA})")
    df_r = pd.DataFrame(rencana[kota_r])
    st.dataframe(df_r, hide_index=True, width="stretch")
    terurut = logika.urut_gabung(rencana[kota_r], "skor", menurun=True)   # Merge sort
    st.subheader("Hari terbaik")
    for r in terurut[:3]:
        st.write(f"**{r['tanggal']}**: {r['aktivitas']} di **{r['wisata']}** (skor {r['skor']}) – bawa: {r['perlengkapan']}")

idx = 2
if peringkat:
    with tab[idx]:
        df_p = pd.DataFrame(peringkat)
        st.dataframe(df_p, hide_index=True, width="stretch")
        # Visualisasi 3: batang horizontal peringkat kota
        urut = df_p.sort_values("skor_rata")
        g3 = go.Figure(go.Bar(x=urut["skor_rata"], y=urut["kota"], orientation="h"))
        g3.update_layout(title="Skor rata-rata kecocokan per kota", xaxis_title="Skor (0-100)", margin=dict(t=40, b=10))
        st.plotly_chart(g3, width="stretch")
        st.success(f"Destinasi terbaik: {peringkat[0]['kota']} (skor {peringkat[0]['skor_rata']}).")
    idx += 1

with tab[idx]:
    st.write("AI menerima data hasil olahan aplikasi (skor, rencana, peringkat) sebagai konteks.")
    if st.button("Minta Saran AI"):
        with st.spinner("Gemini menyusun saran..."):
            try:
                prompt = ai.susun_prompt(hasil["aktivitas"], rencana, peringkat)
                st.session_state.saran_ai = ai.minta_saran(
                    prompt, ambil_rahasia("GEMINI_API_KEY"), ambil_rahasia("GEMINI_MODEL") or ai.MODEL_BAWAAN)
            except ai.GagalAI as e:
                st.error(str(e))
    if st.session_state.saran_ai:
        st.markdown(st.session_state.saran_ai)
idx += 1

with tab[idx]:
    paket = {
        "dibuat": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "parameter": {
            "kota": ", ".join(prakiraan),
            "aktivitas": ", ".join(hasil["aktivitas"]),
            "jumlah_hari": hasil["hari"],
            "sumber_data": "Open-Meteo",
        },
        "prakiraan": prakiraan,
        "rencana": rencana,
        "peringkat_kota": peringkat,
        "saran_ai": st.session_state.saran_ai,
    }
    if not st.session_state.saran_ai:
        st.caption("Tip: buat Saran AI dulu agar masuk ke laporan.")
    
    # menyesuaikan angka [1, 1.1, 1, 4] jika jaraknya dirasa masih kurang pas
    e1, e2, e3, _ = st.columns([1, 1.1, 1, 4], gap="small")
    
    e1.download_button("Unduh PDF", ekspor.ke_pdf(paket), "laporan_cuaca.pdf", "application/pdf", use_container_width=True)
    e2.download_button("Unduh Excel", ekspor.ke_excel(paket), "laporan_cuaca.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
    e3.download_button("Unduh JSON", ekspor.ke_json(paket), "laporan_cuaca.json", "application/json", use_container_width=True)