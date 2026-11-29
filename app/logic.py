"""
Modul logic.py
Berisi logika bisnis aplikasi CekBawaan:
- Perhitungan persentase kelengkapan (Fitur F3)
- Validasi waktu pengingat (Fitur F5)
- Evaluasi barang belum dicentang & filter prioritas (Fitur F7)
"""

from datetime import datetime


def hitung_persentase_kelengkapan(daftar_barang: list[tuple[int, str, int, int]]) -> tuple[int, int, float]:
    """
    Menghitung persentase kelengkapan barang sesuai rumus pada Proposal (F3):
    Persentase = (Jumlah Tercentang / Total Barang) * 100%

    Args:
        daftar_barang: List tuple (id, nama, prioritas, tercentang)

    Returns:
        Tuple (jumlah_tercentang, total_barang, persentase_bulat)
    """
    total_barang = len(daftar_barang)
    if total_barang == 0:
        # Mencegah ZeroDivisionError saat kategori kosong (skenario uji F3)
        return 0, 0, 0.0

    jumlah_tercentang = sum(1 for item in daftar_barang if item[3] == 1)
    persentase = round((jumlah_tercentang / total_barang) * 100, 1)
    return jumlah_tercentang, total_barang, persentase


def validasi_waktu_pengingat(waktu_target: datetime, waktu_sekarang: datetime | None = None) -> bool:
    """
    Memvalidasi bahwa waktu pengingat berada di masa depan (Flowchart 2 - F5).
    """
    sekarang = waktu_sekarang or datetime.now()
    return waktu_target > sekarang


def evaluasi_kesiapan_berangkat(daftar_barang: list[tuple[int, str, int, int]]) -> dict:
    """
    Mengevaluasi status kelengkapan akhir sesuai Flowchart 2 (Sub-Proses Pengecekan Akhir F7).

    Returns:
        Dictionary berisi:
        - status: 'KOSONG' | 'SIAP' | 'PERINGATAN_PRIORITAS' | 'PERINGATAN_OPSIONAL'
        - prioritas_tertinggal: list nama barang prioritas yang belum dicentang
        - opsional_tertinggal: list nama barang non-prioritas yang belum dicentang
    """
    if not daftar_barang:
        return {
            "status": "KOSONG",
            "prioritas_tertinggal": [],
            "opsional_tertinggal": [],
        }

    prioritas_tertinggal = [
        item[1] for item in daftar_barang if item[3] == 0 and item[2] == 1
    ]
    opsional_tertinggal = [
        item[1] for item in daftar_barang if item[3] == 0 and item[2] == 0
    ]

    if not prioritas_tertinggal and not opsional_tertinggal:
        status = "SIAP"
    elif prioritas_tertinggal:
        status = "PERINGATAN_PRIORITAS"
    else:
        status = "PERINGATAN_OPSIONAL"

    return {
        "status": status,
        "prioritas_tertinggal": prioritas_tertinggal,
        "opsional_tertinggal": opsional_tertinggal,
    }