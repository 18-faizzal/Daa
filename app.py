import html
import json
import os
import time
import types
from pathlib import Path

import streamlit as st

FOLDER = Path(__file__).parent
DATASET = "tokopedia_product_reviews_2025.csv"
PER_HALAMAN = 8


@st.cache_resource
def muat_backend(versi):
    """Menjalankan sel kode backend.ipynb dan mengembalikannya sebagai modul."""
    modul = types.ModuleType("backend")
    notebook = json.loads((FOLDER / "backend.ipynb").read_text(encoding="utf-8"))
    for sel in notebook["cells"]:
        if sel["cell_type"] == "code":
            baris = "".join(sel["source"]).splitlines()
            kode = "\n".join(b for b in baris if not b.lstrip().startswith(("%", "!")))
            exec(compile(kode, "backend.ipynb", "exec"), modul.__dict__)
    return modul


be = muat_backend((FOLDER / "backend.ipynb").stat().st_mtime)


@st.cache_data(show_spinner="Memuat dataset...")
def muat_produk():
    return be.preprocessing()


# ---------- Tampilan ----------
st.set_page_config(page_title="Cari Produk", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;800&display=swap');
html, body, .stApp, button, input, h1, p {font-family:'Plus Jakarta Sans',sans-serif}
.stApp {background:#F4F6F5}
header[data-testid="stHeader"] {background:transparent}
.block-container {max-width:1240px; padding-top:2.5rem}
.judul {text-align:center; font-size:2.6rem; font-weight:800; color:#12332C; letter-spacing:-.02em}
.sub {text-align:center; color:#5C6F6A; margin-bottom:1.5rem}
div[data-testid="stTextInput"] div[data-baseweb="input"] {border-radius:14px; background:#fff}
div[data-testid="stTextInput"] input {background:#fff; padding-block:.75rem}
div.stButton button {border-radius:12px; background:#fff; border:1px solid #D5DEDB; transition:.15s}
div.stButton button:hover {border-color:#0F6B57; color:#0F6B57; transform:translateY(-1px)}
div.stButton button[kind="primary"] {background:#0F6B57; border-color:#0F6B57; color:#fff}
.st-key-filter {background:#fff; border-radius:16px; box-shadow:0 4px 18px #12332c14}
.kartu {background:#fff; border-radius:16px; overflow:hidden; margin-bottom:1rem;
        box-shadow:0 2px 10px #12332c12; transition:.18s}
.kartu:hover {transform:translateY(-4px); box-shadow:0 12px 24px #12332c22}
.gambar {aspect-ratio:4/3; display:flex; align-items:center; justify-content:center;
         font-size:2.6rem; font-weight:800; color:#12332C}
.isi {padding:.8rem}
.nama {font-size:.9rem; height:2.7em; line-height:1.35; overflow:hidden; color:#23302D}
.harga {font-weight:800; font-size:1.1rem; color:#0F6B57; margin:.35rem 0}
.info {display:flex; justify-content:space-between; font-size:.78rem; color:#677773}
.nilai {background:#FFF3D6; color:#7A5200; border-radius:6px; padding:0 .4rem; font-weight:600}
</style>""", unsafe_allow_html=True)

s = st.session_state
for k, v in {"q": "", "mode": "Smart", "urutan": be.URUTAN[0], "min": "", "maks": "",
             "bintang": False, "kategori": None, "cari": False, "hal": 1}.items():
    s[k] = s.get(k, v)  # simpan nilai widget saat berpindah halaman


def mulai_cari():
    s.cari, s.hal = True, 1


def pilih_kategori(nama):
    s.kategori = None if s.kategori == nama else nama
    mulai_cari()


def reset_halaman():
    s.hal = 1


def geser(arah):
    s.hal += arah


def ke_beranda():
    s.update(q="", kategori=None, cari=False, hal=1)


def kolom_cari():
    st.text_input("Cari", key="q", placeholder="Cari kebutuhan disini", icon=":material/search:",
                  label_visibility="collapsed", on_change=mulai_cari)


def tombol_mode():
    st.segmented_control("Mode", ["Smart", "Basic"], key="mode", label_visibility="collapsed")


os.chdir(FOLDER)  # preprocessing() membaca CSV dari folder kerja
if not os.path.exists(DATASET):
    st.error(f"Letakkan {DATASET} di folder yang sama dengan app.py, lalu muat ulang.")
    st.stop()
try:
    produk = muat_produk()
except (KeyError, ValueError) as e:
    st.error(f"Dataset tidak bisa dibaca. Periksa format dan nama kolomnya: {e}")
    st.stop()

if not s.cari:  # Halaman beranda (desain 2)
    st.container(height=110, border=False)
    st.markdown('<div class="judul">Mau cari apa hari ini?</div>'
                '<div class="sub">Temukan produk dan bandingkan harga, rating, serta penjualannya.</div>',
                unsafe_allow_html=True)
    _, tengah, _ = st.columns([1, 8, 1])
    with tengah:
        with st.container(horizontal=True, horizontal_alignment="right"):
            tombol_mode()
        kolom_cari()
        with st.container(horizontal=True, horizontal_alignment="center"):
            for nama, (ikon, _pola) in be.KATEGORI.items():
                st.button(nama, icon=ikon, on_click=pilih_kategori, args=(nama,))
    st.stop()

# Halaman hasil (desain 1)
a, b, c = st.columns([1, 7, 2], vertical_alignment="center")
a.button("Beranda", icon=":material/arrow_back:", on_click=ke_beranda)
with b:
    kolom_cari()
with c:
    tombol_mode()

kiri, kanan = st.columns([1, 4], gap="medium")

with kanan:
    _, label, pilihan = st.columns([5, 1, 2], vertical_alignment="center")
    label.markdown("**Urutkan:**")
    pilihan.selectbox("Urutkan", be.URUTAN, key="urutan", label_visibility="collapsed", on_change=reset_halaman)

with kiri:
    st.markdown("**Filter**")
    with st.container(border=True, key="filter"):
        st.markdown("**Harga**")
        for label_h, k in (("Harga Minimum", "min"), ("Harga Maksimum", "maks")):
            st.text_input(label_h, key=k, placeholder=f"Rp  {label_h}",
                          label_visibility="collapsed", on_change=reset_halaman)
        st.markdown("**Rating**")
        st.checkbox("Rating 4 ke atas", key="bintang", on_change=reset_halaman)
        if s.kategori:
            st.markdown("**Kategori**")
            st.button(s.kategori, icon=":material/close:", on_click=pilih_kategori, args=(s.kategori,))

with kanan:
    hmin, hmaks = be.baca_harga(s["min"]), be.baca_harga(s.maks)
    if "salah" in (hmin, hmaks):
        st.warning("Harga hanya boleh berisi angka, contoh 25000 atau Rp25.000.")
        hmin = None if hmin == "salah" else hmin
        hmaks = None if hmaks == "salah" else hmaks
    if hmin is not None and hmaks is not None and hmin > hmaks:
        hmin, hmaks = hmaks, hmin
        st.info("Harga minimum lebih besar dari maksimum, jadi nilainya ditukar.")
    hasil = be.cari_produk(produk, s.q, s.kategori, hmin, hmaks, s.bintang)

    if hasil.empty:
        st.info("Produk tidak ditemukan. Coba kata kunci lain atau longgarkan filter.")
        st.stop()

    basic = s["mode"] == "Basic"
    mulai = time.perf_counter()
    terurut = be.urutkan(hasil, s.urutan, s["mode"])
    durasi = (time.perf_counter() - mulai) * 1000
    st.caption(f"{len(terurut)} produk, diurutkan dengan "
               f"{'Merge Sort klasik' if basic else 'Smart Divide and Conquer'} dalam {durasi:.2f} ms")

    jumlah_hal = (len(terurut) - 1) // PER_HALAMAN + 1
    s.hal = min(s.hal, jumlah_hal)
    tampil = terurut[(s.hal - 1) * PER_HALAMAN:s.hal * PER_HALAMAN]
    for awal in range(0, len(tampil), 4):
        for kolom, p in zip(st.columns(4), tampil[awal:awal + 4]):
            nama = html.escape(p["Product Name"]).replace("$", "&#36;")
            huruf = html.escape("".join(k[0] for k in p["Product Name"].split()[:2]).upper()).replace("$", "&#36;")
            warna = ["#DCEFE8", "#FDEBD3", "#E3E8FA", "#FBE1E4"][sum(map(ord, nama)) % 4]
            harga = f"Rp{p['Price']:,.0f}".replace(",", ".")
            terjual = f"{p['Number Sold']:,.0f}".replace(",", ".")
            kolom.markdown(
                f'<div class="kartu"><div class="gambar" style="background:{warna}">{huruf}</div>'
                f'<div class="isi"><div class="nama" title="{nama}">{nama}</div>'
                f'<div class="harga">{harga}</div><div class="info">'
                f'<span class="nilai">★ {p["Overall Rating"]:.1f}</span><span>{terjual} terjual</span>'
                f'</div></div></div>', unsafe_allow_html=True)
    if jumlah_hal > 1:
        kiri_h, tengah_h, kanan_h = st.columns([1, 3, 1], vertical_alignment="center")
        kiri_h.button("Sebelumnya", icon=":material/chevron_left:", disabled=s.hal <= 1,
                      on_click=geser, args=(-1,), width="stretch")
        tengah_h.markdown(f"<div class='sub' style='margin:0'>Halaman {s.hal} dari {jumlah_hal}</div>",
                          unsafe_allow_html=True)
        kanan_h.button("Berikutnya", icon=":material/chevron_right:", disabled=s.hal >= jumlah_hal,
                       on_click=geser, args=(1,), width="stretch")
