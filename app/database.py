"""
Modul database.py
Mengelola koneksi dan operasi CRUD lokal SQLite untuk aplikasi CekBawaan (Fitur F1, F2, F4, F5, F6).
"""

import os
import sqlite3
import sys
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "cekbawaan.db"


def lokasi_database() -> Path:
    """Di Android memakai folder data aplikasi, di laptop tetap di folder proyek."""
    if "ANDROID_ARGUMENT" in os.environ or sys.platform == "android":
        from PySide6.QtCore import QStandardPaths

        folder = Path(QStandardPaths.writableLocation(QStandardPaths.AppDataLocation))
        folder.mkdir(parents=True, exist_ok=True)
        return folder / "cekbawaan.db"
    return DB_PATH


def koneksi() -> sqlite3.Connection:
    """Membuka koneksi ke database SQLite dengan dukungan foreign key aktif."""
    conn = sqlite3.connect(lokasi_database())
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def buat_tabel() -> None:
    """Membuat skema tabel kategori, barang, dan pengingat jika belum tersedia, serta data awal."""
    with koneksi() as conn:
        # Tabel Kategori Aktivitas (F1 & F6)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS kategori (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nama TEXT NOT NULL UNIQUE
            )
        """)

        # Tabel Daftar Barang (F1, F2, F4, F6)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS barang (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kategori_id INTEGER NOT NULL,
                nama TEXT NOT NULL,
                prioritas INTEGER NOT NULL DEFAULT 0,
                tercentang INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (kategori_id) REFERENCES kategori(id) ON DELETE CASCADE
            )
        """)

        # Tabel Jadwal Pengingat Keberangkatan (F5 & F6)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS pengingat (
                kategori_id INTEGER PRIMARY KEY,
                waktu_target TEXT NOT NULL,
                aktif INTEGER NOT NULL DEFAULT 1,
                FOREIGN KEY (kategori_id) REFERENCES kategori(id) ON DELETE CASCADE
            )
        """)

        # Mengisi kategori bawaan jika database masih kosong (seeding awal)
        jumlah_kategori = conn.execute("SELECT COUNT(*) FROM kategori").fetchone()[0]
        if jumlah_kategori == 0:
            kategori_awal = [("Kuliah",), ("Praktikum",), ("Olahraga",), ("Bepergian",)]
            conn.executemany("INSERT INTO kategori (nama) VALUES (?)", kategori_awal)

            # Contoh barang awal pada kategori Kuliah
            id_kuliah = conn.execute("SELECT id FROM kategori WHERE nama = 'Kuliah'").fetchone()[0]
            barang_awal = [
                (id_kuliah, "KTM & Dompet", 1, 0),
                (id_kuliah, "Laptop & Charger", 1, 0),
                (id_kuliah, "Buku Catatan & Pulpen", 0, 0),
                (id_kuliah, "Botol Minum", 0, 0),
            ]
            conn.executemany(
                "INSERT INTO barang (kategori_id, nama, prioritas, tercentang) VALUES (?, ?, ?, ?)",
                barang_awal,
            )


# ======================================
# OPERASI KATEGORI AKTIVITAS (F1 & F6)
# ======================================

def ambil_semua_kategori() -> list[tuple[int, str]]:
    """Mengembalikan daftar tuple (id, nama) seluruh kategori urut abjad."""
    with koneksi() as conn:
        return conn.execute("SELECT id, nama FROM kategori ORDER BY id ASC").fetchall()


def tambah_kategori(nama: str) -> int:
    """Menambahkan kategori baru dan mengembalikan ID kategori tersebut."""
    with koneksi() as conn:
        cursor = conn.execute("INSERT INTO kategori (nama) VALUES (?)", (nama,))
        return cursor.lastrowid


def hapus_kategori(kategori_id: int) -> int:
    """Menghapus kategori beserta seluruh barang dan pengingat di dalamnya."""
    with koneksi() as conn:
        hasil = conn.execute("DELETE FROM kategori WHERE id = ?", (kategori_id,))
        return hasil.rowcount


# ======================================
# OPERASI DAFTAR BARANG (F1, F2, F4, F6)
# ======================================

def ambil_barang_by_kategori(kategori_id: int) -> list[tuple[int, str, int, int]]:
    """
    Mengambil daftar barang pada kategori tertentu.
    Diurutkan agar barang prioritas wajib tampil di bagian atas.
    """
    with koneksi() as conn:
        return conn.execute(
            """SELECT id, nama, prioritas, tercentang
               FROM barang
               WHERE kategori_id = ?
               ORDER BY prioritas DESC, id ASC""",
            (kategori_id,),
        ).fetchall()


def tambah_barang(kategori_id: int, nama: str, prioritas: int = 0) -> None:
    """Menambahkan barang baru ke dalam kategori."""
    with koneksi() as conn:
        conn.execute(
            """INSERT INTO barang (kategori_id, nama, prioritas, tercentang)
               VALUES (?, ?, ?, 0)""",
            (kategori_id, nama, prioritas),
        )


def ubah_barang(barang_id: int, nama: str, prioritas: int) -> int:
    """Memperbarui nama dan status prioritas barang."""
    with koneksi() as conn:
        hasil = conn.execute(
            """UPDATE barang
               SET nama = ?, prioritas = ?
               WHERE id = ?""",
            (nama, prioritas, barang_id),
        )
        return hasil.rowcount


def ubah_status_centang(barang_id: int, tercentang: int) -> int:
    """Memperbarui status centang (1 = sudah disiapkan, 0 = belum)."""
    with koneksi() as conn:
        hasil = conn.execute(
            "UPDATE barang SET tercentang = ? WHERE id = ?",
            (tercentang, barang_id),
        )
        return hasil.rowcount


def hapus_barang(barang_id: int) -> int:
    """Menghapus satu barang berdasarkan ID."""
    with koneksi() as conn:
        hasil = conn.execute("DELETE FROM barang WHERE id = ?", (barang_id,))
        return hasil.rowcount


def reset_centang_kategori(kategori_id: int) -> int:
    """Mengosongkan seluruh centang pada kategori agar daftar dapat dipakai ulang (F6)."""
    with koneksi() as conn:
        hasil = conn.execute(
            "UPDATE barang SET tercentang = 0 WHERE kategori_id = ?",
            (kategori_id,),
        )
        return hasil.rowcount


# ======================================
# OPERASI JADWAL PENGINGAT (F5 & F6)
# ======================================

def simpan_pengingat(kategori_id: int, waktu_target: str, aktif: int = 1) -> None:
    """Menyimpan atau memperbarui jadwal pengingat keberangkatan (format ISO YYYY-MM-DD HH:MM)."""
    with koneksi() as conn:
        conn.execute(
            """INSERT INTO pengingat (kategori_id, waktu_target, aktif)
               VALUES (?, ?, ?)
               ON CONFLICT(kategori_id) DO UPDATE SET
                   waktu_target = excluded.waktu_target,
                   aktif = excluded.aktif""",
            (kategori_id, waktu_target, aktif),
        )


def ambil_pengingat_kategori(kategori_id: int) -> tuple[str, int] | None:
    """Mengambil jadwal pengingat (waktu_target, aktif) untuk kategori tertentu."""
    with koneksi() as conn:
        return conn.execute(
            "SELECT waktu_target, aktif FROM pengingat WHERE kategori_id = ?",
            (kategori_id,),
        ).fetchone()


def ambil_semua_pengingat_aktif() -> list[tuple[int, str, str]]:
    """Mengambil seluruh pengingat aktif beserta nama kategorinya."""
    with koneksi() as conn:
        return conn.execute(
            """SELECT p.kategori_id, k.nama, p.waktu_target
               FROM pengingat p
               JOIN kategori k ON p.kategori_id = k.id
               WHERE p.aktif = 1"""
        ).fetchall()


def nonaktifkan_pengingat(kategori_id: int) -> None:
    """Menonaktifkan pengingat setelah alarm berbunyi atau dibatalkan pengguna."""
    with koneksi() as conn:
        conn.execute(
            "UPDATE pengingat SET aktif = 0 WHERE kategori_id = ?",
            (kategori_id,),
        )


if __name__ == "__main__":
    buat_tabel()
    print(f"Database CekBawaan siap digunakan di: {lokasi_database()}")