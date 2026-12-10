# Cuaca Asikk: Perencana Perjalanan & Aktivitas Berbasis Cuaca

Aplikasi Streamlit untuk Project Besar Praktikum Algoritma dan Struktur Data. Pengguna masuk lewat akun, memilih satu atau beberapa kota (maksimal 5), lalu aplikasi mengambil prakiraan cuaca, memberi skor kecocokan aktivitas, menyusun rencana harian lengkap dengan rekomendasi tempat wisata, membandingkan kota, menampilkan grafik, dan menyusun saran lewat Gemini. Hasilnya bisa diunduh sebagai PDF, Excel, atau JSON.

## Fitur
- **Login dan register** dengan password ter-hash (PBKDF2-HMAC-SHA256 + salt acak), disimpan di SQLite (`users.db`).
- **Input kota** dengan dua cara: memilih dari daftar `kota_contoh.csv` atau mengetik manual (satu kota per baris). Maksimal 5 kota per pencarian.
- **Pengaturan**: pilihan aktivitas (5 jenis) dan jumlah hari prakiraan (3 sampai 7 hari).
- **Prakiraan dan grafik**: tabel data harian, grafik suhu, dan grafik curah hujan.
- **Rencana perjalanan**: aktivitas terbaik tiap hari berdasarkan skor 0-100, perlengkapan yang perlu dibawa, dan **rekomendasi tempat wisata** dari `wisata.csv`.
- **Perbandingan kota** (jika memilih lebih dari satu kota): peringkat destinasi berdasarkan rata-rata skor.
- **Riwayat pencarian** dan tombol **Kembali** ke pencarian sebelumnya.
- **Saran AI** dari Gemini berdasarkan data hasil olahan aplikasi.
- **Ekspor** laporan ke PDF, Excel, dan JSON.

## Menjalankan
```bash
pip install -r requirements.txt
streamlit run app.py
```

### API key Gemini (untuk fitur Saran AI)
Buat file `.streamlit/secrets.toml` di folder proyek:
```toml
GEMINI_API_KEY = "isi_api_key_anda"
# opsional, bawaan: gemini-flash-latest
# GEMINI_MODEL = "gemini-flash-latest"
```
Alternatifnya, isi environment variable `GEMINI_API_KEY`. Aplikasi tetap berjalan tanpa API key, hanya fitur Saran AI yang menampilkan pesan bahwa key belum diatur. Jangan commit `secrets.toml` dan `users.db` ke repository.

## Pemenuhan requirements
| Requirement | Penerapan |
|---|---|
| Data input | Pilihan kota dari `kota_contoh.csv`, input kota manual, pilihan aktivitas dan jumlah hari, serta data tempat wisata dari `wisata.csv` |
| Data eksternal | Open-Meteo Geocoding dan Forecast API, dengan Nominatim (OpenStreetMap) sebagai cadangan geocoding (`cuaca.py`) |
| Struktur data | Dictionary (cache dengan masa berlaku 30 menit, counter kondisi cuaca, peta kecamatan ke kabupaten), Stack (riwayat pencarian dan tombol Kembali), Set (mencegah tempat wisata berulang), list of dictionary (prakiraan, rencana, data wisata) |
| Algoritma | Merge sort (`urut_gabung`) untuk hari terbaik dan peringkat kota, skor kecocokan (`hitung_skor`), pencarian wisata bertingkat dengan penyaringan linear (`tambah_wisata`) |
| Visualisasi | Grafik garis suhu, grafik batang curah hujan, dan grafik batang horizontal peringkat kota (Plotly) |
| Ekspor | PDF, Excel, JSON (`ekspor.py`) |
| AI | Gemini API (`ai.py`) menerima skor, rencana, dan peringkat sebagai konteks |

## Cara kerja singkat
1. **Cuaca diambil** dari Open-Meteo: kode cuaca, suhu maksimum dan minimum, curah hujan, peluang hujan, kecepatan angin, dan indeks UV. Hasilnya disimpan di cache selama 30 menit.
2. **Skor dihitung** untuk tiap aktivitas (`logika.py`). Skor dimulai dari 100 lalu dikurangi jika suhu, hujan, angin, atau UV melewati batas nyaman aktivitas itu (`PROFIL_AKTIVITAS`). Batas nyaman adalah asumsi tim dan dapat diubah di `PROFIL_AKTIVITAS`.
3. **Rencana harian dibuat**: aktivitas dengan skor tertinggi dipilih. Jika semua skor di bawah 45, aplikasi menyarankan aktivitas dalam ruangan.
4. **Tempat wisata dicocokkan** dengan aktivitas hari itu dari `wisata.csv`. Pencarian dimulai dari kecamatan yang dipilih, lalu kabupaten/kota yang sama, lalu seluruh DIY. Tempat yang sudah dipakai di hari sebelumnya dilewati. Kota di luar DIY tidak mendapat rekomendasi tempat (ditampilkan `-`).
5. **Peringkat kota** dihitung dari rata-rata skor terbaik harian tiap kota dan diurutkan dengan merge sort.

## Format file data
**`kota_contoh.csv`**: daftar kota/kecamatan untuk pilihan di aplikasi.
```
kota,kabupaten_kota
```

**`wisata.csv`**: daftar tempat wisata dan kuliner (wilayah DIY).
```
kota,kabupaten,nama,aktivitas,dalam_ruangan,keterangan
```
- `kota` harus sama dengan nama di `kota_contoh.csv`.
- `aktivitas` harus sama persis dengan salah satu nama aktivitas di `PROFIL_AKTIVITAS`, atau `Aktivitas dalam ruangan`.
- `dalam_ruangan` berisi `ya` atau `tidak`.
- Untuk menambah tempat, cukup tambah baris baru tanpa mengubah kode.

## Struktur proyek
| File | Isi |
|---|---|
| `app.py` | Antarmuka Streamlit, login, alur pencarian, tab hasil |
| `auth.py` | Register dan login (SQLite, PBKDF2-HMAC-SHA256) |
| `cuaca.py` | Pemanggilan API Open-Meteo dan Nominatim, cache, penanganan error |
| `logika.py` | Stack, merge sort, skor kecocokan, rencana, peringkat kota, pencarian wisata |
| `ai.py` | Penyusunan prompt dan pemanggilan Gemini |
| `ekspor.py` | Ekspor PDF, Excel, JSON |
| `kota_contoh.csv` | Daftar kota/kecamatan |
| `wisata.csv` | Data tempat wisata |
| `logo.png` | Logo aplikasi |
| `users.db` | Database pengguna (dibuat otomatis) |

## Keterbatasan
- Data wisata baru mencakup wilayah DIY dan dibuat manual.
- Prakiraan cuaca bersifat perkiraan dan bisa meleset, terutama untuk hari yang jauh.
- Cache hanya disimpan di memori, sehingga hilang saat aplikasi dijalankan ulang.
- Batas kenyamanan aktivitas adalah asumsi, bukan standar resmi.