import time
import requests

URL_GEOCODING = "https://geocoding-api.open-meteo.com/v1/search"
URL_NOMINATIM = "https://nominatim.openstreetmap.org/search"
URL_PRAKIRAAN = "https://api.open-meteo.com/v1/forecast"
BATAS_WAKTU = 15          # detik, timeout request
MASA_CACHE = 30 * 60      # detik, cache berlaku 30 menit

# Dictionary (hash table) sebagai cache: kunci -> (waktu_simpan, nilai)
_cache = {}


class GagalAmbilData(Exception):
    """Dilempar jika data dari API gagal diambil."""


def _ambil_cache(kunci):
    isi = _cache.get(kunci)
    if isi and time.time() - isi[0] < MASA_CACHE:
        return isi[1]
    return None


def _simpan_cache(kunci, nilai):
    _cache[kunci] = (time.time(), nilai)
    return nilai


def _get_json(url, parameter, headers=None):
    try:
        respons = requests.get(url, params=parameter, headers=headers, timeout=BATAS_WAKTU)
    except requests.exceptions.Timeout:
        raise GagalAmbilData("Koneksi ke server data melebihi batas waktu. Coba lagi.")
    except requests.exceptions.RequestException:
        raise GagalAmbilData("Tidak dapat terhubung ke server data. Periksa koneksi internet.")
    if respons.status_code == 429:
        raise GagalAmbilData("Batas permintaan tercapai. Tunggu beberapa saat.")
    if respons.status_code != 200:
        raise GagalAmbilData(f"Server mengembalikan kesalahan {respons.status_code}.")
    return respons.json()


# Cadangan terakhir jika semua API gagal (koordinat perkiraan, silakan tambah sendiri)
KOORDINAT_MANUAL = {
    "gondokusuman": {"nama": "Gondokusuman", "wilayah": "DI Yogyakarta", "negara": "Indonesia",
                     "lat": -7.7826, "lon": 110.3890},
}


def _lokasi_dari_open_meteo(nama):
    data = _get_json(URL_GEOCODING, {"name": nama, "count": 1, "language": "id"})
    hasil = data.get("results")
    if not hasil:
        return None
    h = hasil[0]
    return {
        "nama": h.get("name", nama),
        "wilayah": h.get("admin1", ""),
        "negara": h.get("country", ""),
        "lat": h["latitude"],
        "lon": h["longitude"],
    }


def _lokasi_dari_nominatim(nama):
    # Coba beberapa variasi pencarian, dari yang paling spesifik
    variasi = [nama]
    if "indonesia" not in nama.lower():
        variasi.append(f"{nama}, Indonesia")
    for q in variasi:
        time.sleep(1)  # Nominatim membatasi ~1 request per detik
        data = _get_json(
            URL_NOMINATIM,
            {"q": q, "format": "json", "limit": 1, "addressdetails": 1,
             "countrycodes": "id", "accept-language": "id"},
            headers={"User-Agent": "smart-weather-travel-planner/1.0 (tugas kuliah)"},
        )
        if data:
            d = data[0]
            alamat = d.get("address", {})
            return {
                "nama": d.get("name") or d["display_name"].split(",")[0],
                "wilayah": alamat.get("city") or alamat.get("county") or alamat.get("state", ""),
                "negara": alamat.get("country", ""),
                "lat": float(d["lat"]),
                "lon": float(d["lon"]),
            }
    return None


def cari_koordinat(nama_kota):
    """Geocoding bertingkat: Open-Meteo -> Nominatim (kecamatan) -> koordinat manual."""
    nama_kota = nama_kota.strip()
    kunci = ("geo", nama_kota.lower())
    tersimpan = _ambil_cache(kunci)
    if tersimpan:
        return tersimpan

    # Open-Meteo tidak menerima format "A, B", jadi pakai bagian pertama saja
    nama_pendek = nama_kota.split(",")[0].strip()

    lokasi = _lokasi_dari_open_meteo(nama_pendek)

    if not lokasi:
        try:
            lokasi = _lokasi_dari_nominatim(nama_kota)
        except GagalAmbilData:
            lokasi = None

    if not lokasi:
        lokasi = KOORDINAT_MANUAL.get(nama_pendek.lower())

    if not lokasi:
        raise GagalAmbilData(f"[v2] Kota/kecamatan '{nama_kota}' tidak ditemukan di Open-Meteo maupun Nominatim.")
    return _simpan_cache(kunci, lokasi)


def kode_ke_kondisi(kode):
    """Mengubah kode cuaca WMO menjadi (teks kondisi, kategori)."""
    if kode in (0, 1):
        return "Cerah", "Cerah"
    if kode in (2, 3):
        return "Berawan", "Berawan"
    if kode in (45, 48):
        return "Berkabut", "Berkabut"
    if kode in (51, 53, 55, 56, 57):
        return "Gerimis", "Hujan"
    if kode in (61, 63, 65, 66, 67, 80, 81, 82):
        return "Hujan", "Hujan"
    if kode in (95, 96, 99):
        return "Badai petir", "Badai"
    if kode in (71, 73, 75, 77, 85, 86):
        return "Salju", "Salju"
    return "Tidak diketahui", "Lainnya"


def ambil_prakiraan(lokasi, jumlah_hari):
    """Mengambil prakiraan harian. Mengembalikan list of dictionary (satu dict per hari)."""
    kunci = ("cuaca", round(lokasi["lat"], 2), round(lokasi["lon"], 2), jumlah_hari)
    tersimpan = _ambil_cache(kunci)
    if tersimpan:
        return tersimpan
    data = _get_json(URL_PRAKIRAAN, {
        "latitude": lokasi["lat"],
        "longitude": lokasi["lon"],
        "daily": ",".join([
            "weather_code", "temperature_2m_max", "temperature_2m_min",
            "precipitation_sum", "precipitation_probability_max",
            "wind_speed_10m_max", "uv_index_max",
        ]),
        "timezone": "auto",
        "forecast_days": jumlah_hari,
    })
    harian = data.get("daily")
    if not harian or not harian.get("time"):
        raise GagalAmbilData("Data prakiraan kosong untuk lokasi ini.")
    daftar = []
    for i, tanggal in enumerate(harian["time"]):
        kode = harian["weather_code"][i]
        kondisi, kategori = kode_ke_kondisi(kode)
        daftar.append({
            "tanggal": tanggal,
            "kondisi": kondisi,
            "kategori": kategori,
            "suhu_maks": harian["temperature_2m_max"][i],
            "suhu_min": harian["temperature_2m_min"][i],
            "hujan_mm": harian["precipitation_sum"][i] or 0,
            "peluang_hujan": harian["precipitation_probability_max"][i] or 0,
            "angin_kmj": harian["wind_speed_10m_max"][i] or 0,
            "uv": harian["uv_index_max"][i] or 0,
        })
    return _simpan_cache(kunci, daftar)