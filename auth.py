import hashlib
import os
import sqlite3

DB_PATH = "users.db"


def inisialisasi_db():
    """Membuat tabel pengguna jika belum ada."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                nama_lengkap TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                dibuat_pada TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()


def _hash_password(password: str, salt: str) -> str:
    """Mengenkripsi password menggunakan PBKDF2-HMAC-SHA256."""
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        100_000,
    )
    return dk.hex()


def register_user(username: str, nama_lengkap: str, password: str) -> tuple[bool, str]:
    """Mendaftarkan pengguna baru ke database."""
    inisialisasi_db()
    username = username.strip().lower()
    nama_lengkap = nama_lengkap.strip()

    if not username or not nama_lengkap or not password:
        return False, "Semua kolom wajib diisi."
    if len(username) < 4:
        return False, "Username minimal 4 karakter."
    if " " in username:
        return False, "Username tidak boleh mengandung spasi."
    if len(password) < 6:
        return False, "Password minimal 6 karakter."

    salt = os.urandom(16).hex()
    password_hash = _hash_password(password, salt)

    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "INSERT INTO users (username, nama_lengkap, password_hash, salt) VALUES (?, ?, ?, ?)",
                (username, nama_lengkap, password_hash, salt),
            )
            conn.commit()
        return True, "Registrasi berhasil! Silakan masuk pada tab Login."
    except sqlite3.IntegrityError:
        return False, "Username sudah digunakan. Silakan pilih username lain."
    except Exception as e:
        return False, f"Terjadi kesalahan sistem: {e}"


def login_user(username: str, password: str) -> tuple[bool, dict | str]:
    """Memverifikasi kredensial pengguna."""
    inisialisasi_db()
    username = username.strip().lower()

    if not username or not password:
        return False, "Username dan password wajib diisi."

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            "SELECT username, nama_lengkap, password_hash, salt FROM users WHERE username = ?",
            (username,),
        )
        row = cursor.fetchone()

    if not row:
        return False, "Username tidak ditemukan."

    db_username, nama_lengkap, db_hash, salt = row
    if _hash_password(password, salt) == db_hash:
        return True, {"username": db_username, "nama_lengkap": nama_lengkap}

    return False, "Password salah."