"""
Modul main.py
Antarmuka grafis utama (PySide6) aplikasi CekBawaan:
- Halaman 0: Layar Awal (Judul Besar CEK BAWAAN, Kalender Biru, Tombol Mulai & Keluar)
- Halaman 1: Layar Utama Checklist (F1 - F7) dengan Pemilih Jam Pengingat & Suara pengingat.mp3
"""

import sys
import sqlite3
from datetime import datetime

from PySide6.QtCore import Qt, QTimer, QDate, QTime, QUrl
from PySide6.QtGui import QColor, QFont
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QPushButton,
    QVBoxLayout, QHBoxLayout, QMessageBox, QTableWidget,
    QTableWidgetItem, QComboBox, QCheckBox, QProgressBar,
    QDateEdit, QTimeEdit, QGroupBox, QHeaderView,
    QInputDialog, QStackedWidget, QFrame, QScrollArea
)

from database import (
    buat_tabel,
    ambil_semua_kategori,
    tambah_kategori,
    hapus_kategori,
    ambil_barang_by_kategori,
    tambah_barang,
    ubah_barang,
    ubah_status_centang,
    hapus_barang,
    reset_centang_kategori,
    simpan_pengingat,
    ambil_pengingat_kategori,
    ambil_semua_pengingat_aktif,
    nonaktifkan_pengingat,
)
from suara import siapkan_suara
from logic import (
    hitung_persentase_kelengkapan,
    validasi_waktu_pengingat,
    evaluasi_kesiapan_berangkat,
)

# Gaya umum: warna terang tetap dan tombol cukup besar untuk disentuh
GAYA_HP = """
    QWidget { font-size: 15px; color: #0F172A; background-color: #F8FAFC; }
    QPushButton {
        min-height: 40px; padding: 4px 10px; border-radius: 6px;
        border: 1px solid #94A3B8; background-color: #E2E8F0;
    }
    QPushButton:disabled { color: #94A3B8; }
    QLineEdit, QComboBox, QDateEdit, QTimeEdit {
        min-height: 38px; background-color: #FFFFFF; border: 1px solid #94A3B8; border-radius: 6px;
    }
    QCheckBox { min-height: 34px; }
    QCheckBox::indicator, QTableView::indicator { width: 24px; height: 24px; }
    QTableWidget { background-color: #FFFFFF; }
    QGroupBox { font-weight: bold; margin-top: 22px; padding-top: 6px; }
    QGroupBox::title { subcontrol-origin: margin; left: 6px; }
"""


class CekBawaanApp(QWidget):
    """Jendela utama aplikasi CekBawaan dengan navigasi Layar Awal dan Layar Checklist."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("CekBawaan - Pemeriksa Kelengkapan Barang Bawaan")
        self.resize(400, 760)

        self._sedang_memuat_tabel = False
        self._id_barang_terpilih: int | None = None
        self._tanggal_aktif: QDate = QDate.currentDate()

        # Pemutar audio untuk file pengingat.mp3 (Fitur F5)
        self.audio_output = QAudioOutput(self)
        self.audio_output.setVolume(1.0)
        self.player_pengingat = QMediaPlayer(self)
        self.player_pengingat.setAudioOutput(self.audio_output)

        # Menggunakan QStackedWidget untuk berpindah antara Layar Awal (0) dan Layar Utama (1)
        layout_root = QVBoxLayout(self)
        layout_root.setContentsMargins(0, 0, 0, 0)

        self.stack = QStackedWidget()
        layout_root.addWidget(self.stack)

        self.halaman_awal = self._buat_halaman_awal()
        self.halaman_utama = self._buat_halaman_utama()

        self.stack.addWidget(self.halaman_awal)   # Indeks 0
        self.stack.addWidget(self.halaman_utama)  # Indeks 1
        self.stack.setCurrentIndex(0)

        self._hubungkan_sinyal()
        self._muat_kategori()

        # Timer latar belakang setiap 3 detik untuk memeriksa jadwal pengingat (F5)
        self.timer_pengingat = QTimer(self)
        self.timer_pengingat.timeout.connect(self._cek_jadwal_pengingat)
        self.timer_pengingat.start(3000)

    # ======================================
    # HALAMAN 0: INTERFACE AWALAN (WELCOME)
    # ======================================

    def _buat_halaman_awal(self) -> QWidget:
        halaman = QWidget()
        halaman.setStyleSheet("background-color: #F8FAFC;")

        layout = QVBoxLayout(halaman)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(18)

        kartu = QFrame()
        kartu.setMaximumWidth(480)
        kartu.setMinimumWidth(300)
        kartu.setStyleSheet("""
            QFrame {
                background-color: #FFFFFF;
                border: 2px solid #1E3A8A;
                border-radius: 14px;
            }
        """)
        layout_kartu = QVBoxLayout(kartu)
        layout_kartu.setContentsMargins(18, 28, 18, 28)
        layout_kartu.setSpacing(18)

        # Judul Aplikasi Besar di Awal
        label_judul_besar = QLabel("CEK BAWAAN")
        label_judul_besar.setAlignment(Qt.AlignCenter)
        label_judul_besar.setStyleSheet("""
            font-size: 30px;
            font-weight: 900;
            color: #1E3A8A;
            letter-spacing: 2px;
            border: none;
        """)

        label_subjudul = QLabel("Pemeriksa Kelengkapan Barang Bawaan Berbasis Checklist")
        label_subjudul.setAlignment(Qt.AlignCenter)
        label_subjudul.setWordWrap(True)
        label_subjudul.setStyleSheet("""
            font-size: 13px;
            color: #475569;
            border: none;
        """)

        # Input Pilih Tanggal dengan Tema Biru
        label_tanggal = QLabel("Pilih Tanggal Aktivitas / Keberangkatan:")
        label_tanggal.setStyleSheet("font-size: 13px; font-weight: bold; color: #1E3A8A; border: none;")

        self.input_tanggal_awal = QDateEdit()
        self.input_tanggal_awal.setDate(QDate.currentDate())
        self.input_tanggal_awal.setDisplayFormat("dddd, dd MMMM yyyy")
        self.input_tanggal_awal.setCalendarPopup(True)
        self.input_tanggal_awal.setMinimumHeight(42)
        self.input_tanggal_awal.setStyleSheet("""
            QDateEdit {
                font-size: 14px;
                font-weight: bold;
                padding: 6px 12px;
                border: 2px solid #2563EB;
                border-radius: 8px;
                background-color: #DBEAFE;
                color: #1E3A8A;
            }
            QDateEdit:hover {
                background-color: #BFDBFE;
            }
            QDateEdit::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 32px;
                border-left: 1.5px solid #2563EB;
                background-color: #2563EB;
                border-top-right-radius: 6px;
                border-bottom-right-radius: 6px;
            }
            QCalendarWidget QWidget {
                background-color: #EFF6FF;
                color: #1E3A8A;
            }
            QCalendarWidget QToolButton {
                background-color: #2563EB;
                color: #FFFFFF;
                font-weight: bold;
                border-radius: 4px;
                padding: 4px;
            }
            QCalendarWidget QAbstractItemView:enabled {
                background-color: #FFFFFF;
                color: #1E3A8A;
                selection-background-color: #2563EB;
                selection-color: #FFFFFF;
            }
        """)

        # Tombol Mulai & Keluar
        layout_tombol = QHBoxLayout()
        layout_tombol.setSpacing(14)

        self.tombol_mulai = QPushButton("Mulai")
        self.tombol_mulai.setMinimumHeight(44)
        self.tombol_mulai.setCursor(Qt.PointingHandCursor)
        self.tombol_mulai.setStyleSheet("""
            QPushButton {
                background-color: #1E3A8A;
                color: #FFFFFF;
                font-size: 15px;
                font-weight: bold;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #1D4ED8;
            }
        """)

        self.tombol_keluar = QPushButton("Keluar")
        self.tombol_keluar.setMinimumHeight(44)
        self.tombol_keluar.setCursor(Qt.PointingHandCursor)
        self.tombol_keluar.setStyleSheet("""
            QPushButton {
                background-color: #DC2626;
                color: #FFFFFF;
                font-size: 15px;
                font-weight: bold;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #B91C1C;
            }
        """)

        layout_tombol.addWidget(self.tombol_mulai, 2)
        layout_tombol.addWidget(self.tombol_keluar, 1)

        layout_kartu.addWidget(label_judul_besar)
        layout_kartu.addWidget(label_subjudul)
        layout_kartu.addSpacing(8)
        layout_kartu.addWidget(label_tanggal)
        layout_kartu.addWidget(self.input_tanggal_awal)
        layout_kartu.addSpacing(8)
        layout_kartu.addLayout(layout_tombol)

        layout.addWidget(kartu)
        return halaman

    # ======================================
    # HALAMAN 1: INTERFACE UTAMA (F1 - F7)
    # ======================================

    def _buat_halaman_utama(self) -> QWidget:
        halaman = QWidget()
        layout_utama = QVBoxLayout(halaman)
        layout_utama.setContentsMargins(16, 14, 16, 14)
        layout_utama.setSpacing(10)

        # --- HEADER BESAR DI DALAM APLIKASI ---
        header_bar = QFrame()
        header_bar.setStyleSheet("""
            QFrame {
                background-color: #1E3A8A;
                border-radius: 10px;
            }
        """)
        layout_header = QVBoxLayout(header_bar)
        layout_header.setContentsMargins(16, 10, 16, 10)

        self.tombol_kembali_awal = QPushButton("← Awal")
        self.tombol_kembali_awal.setCursor(Qt.PointingHandCursor)
        self.tombol_kembali_awal.setStyleSheet("""
            QPushButton {
                background-color: #FDBA74;
                color: #1E3A8A;
                font-weight: bold;
                padding: 6px 12px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #FED7AA;
            }
        """)

        label_judul_dalam = QLabel("CEK BAWAAN")
        label_judul_dalam.setAlignment(Qt.AlignCenter)
        label_judul_dalam.setStyleSheet("""
            font-size: 24px;
            font-weight: 900;
            color: #FFFFFF;
            background-color: transparent;
            letter-spacing: 2px;
            border: none;
        """)

        self.label_tanggal_terpilih = QLabel()
        self.label_tanggal_terpilih.setAlignment(Qt.AlignCenter)
        self.label_tanggal_terpilih.setStyleSheet("""
            font-size: 13px;
            font-weight: bold;
            color: #FDBA74;
            background-color: transparent;
            border: none;
        """)

        layout_header.addWidget(self.tombol_kembali_awal)
        layout_header.addWidget(label_judul_dalam)
        layout_header.addWidget(self.label_tanggal_terpilih)
        layout_utama.addWidget(header_bar)

        # --- BAGIAN 1: PILIH / KELOLA KATEGORI AKTIVITAS (F1) ---
        grup_kategori = QGroupBox("1. Kategori Aktivitas (F1)")
        layout_kategori = QVBoxLayout()

        self.combo_kategori = QComboBox()
        self.combo_kategori.setMinimumWidth(180)

        self.tombol_tambah_kategori = QPushButton("+ Kategori Baru")
        self.tombol_hapus_kategori = QPushButton("Hapus Kategori")

        layout_kategori.addWidget(QLabel("Pilih Aktivitas:"))
        layout_kategori.addWidget(self.combo_kategori)
        layout_kategori.addWidget(self.tombol_tambah_kategori)
        layout_kategori.addWidget(self.tombol_hapus_kategori)
        grup_kategori.setLayout(layout_kategori)
        layout_utama.addWidget(grup_kategori)

        # --- BAGIAN 2: FORM KELOLA DAFTAR BARANG & PRIORITAS (F2 & F4) ---
        grup_barang = QGroupBox("2. Kelola Daftar Barang & Penanda Prioritas (F2 & F4)")
        layout_form = QVBoxLayout()

        self.input_nama_barang = QLineEdit()
        self.input_nama_barang.setPlaceholderText("Nama barang (contoh: KTM)")

        self.cek_prioritas = QCheckBox("Barang Prioritas (Wajib)")

        self.tombol_simpan = QPushButton("Tambah Barang")
        self.tombol_ubah = QPushButton("Simpan Perubahan")
        self.tombol_ubah.setEnabled(False)
        self.tombol_batal_pilih = QPushButton("Batal Pilih")
        self.tombol_batal_pilih.setEnabled(False)

        layout_form.addWidget(self.input_nama_barang)
        layout_form.addWidget(self.cek_prioritas)
        layout_form.addWidget(self.tombol_simpan)
        layout_form.addWidget(self.tombol_ubah)
        layout_form.addWidget(self.tombol_batal_pilih)
        grup_barang.setLayout(layout_form)
        layout_utama.addWidget(grup_barang)

        # --- BAGIAN 3: INDIKATOR PERSENTASE KELENGKAPAN (F3) ---
        grup_progres = QGroupBox("3. Indikator Kelengkapan Barang (F3)")
        layout_progres = QVBoxLayout()

        self.label_progres = QLabel("Kelengkapan: 0/0 barang (0.0%)")
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)

        layout_progres.addWidget(self.label_progres)
        layout_progres.addWidget(self.progress_bar)
        grup_progres.setLayout(layout_progres)
        layout_utama.addWidget(grup_progres)

        # --- BAGIAN 4: TABEL CHECKLIST BARANG (F1, F4, F6) ---
        self.tabel_barang = QTableWidget(0, 4)
        self.tabel_barang.setHorizontalHeaderLabels(
            ["Siap?", "Nama Barang", "Prioritas", "ID"]
        )
        self.tabel_barang.setColumnHidden(3, True)
        header = self.tabel_barang.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.tabel_barang.setSelectionBehavior(QTableWidget.SelectRows)
        self.tabel_barang.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabel_barang.setMinimumHeight(300)
        self.tabel_barang.verticalHeader().setVisible(False)
        self.tabel_barang.verticalHeader().setDefaultSectionSize(48)
        layout_utama.addWidget(self.tabel_barang, 1)

        # Baris tombol aksi tabel
        layout_aksi_tabel = QVBoxLayout()
        self.tombol_hapus_barang = QPushButton("Hapus Barang Terpilih")
        self.tombol_reset_centang = QPushButton("Reset Semua Centang (F6)")
        layout_aksi_tabel.addWidget(self.tombol_hapus_barang)
        layout_aksi_tabel.addWidget(self.tombol_reset_centang)
        layout_utama.addLayout(layout_aksi_tabel)

        # --- BAGIAN 5: PENGINGAT KEBERANGKATAN (PEMILIH JAM) & PEMERIKSAAN AKHIR (F5 & F7) ---
        grup_pengingat = QGroupBox("4. Pengingat Keberangkatan & Pengecekan Akhir (F5 & F7)")
        layout_pengingat = QVBoxLayout()

        # Pemilih JAM khusus (lebih mudah memilih jam & menit tanpa kalender)
        self.input_jam_pengingat = QTimeEdit()
        self.input_jam_pengingat.setDisplayFormat("HH:mm")
        self.input_jam_pengingat.setTime(QTime.currentTime().addSecs(1800))
        self.input_jam_pengingat.setMinimumWidth(95)
        self.input_jam_pengingat.setStyleSheet("""
            QTimeEdit {
                font-size: 14px;
                font-weight: bold;
                padding: 4px 8px;
                border: 1.5px solid #2563EB;
                border-radius: 6px;
                background-color: #EFF6FF;
                color: #1E3A8A;
            }
        """)

        self.tombol_set_pengingat = QPushButton("Atur Jam Pengingat (F5)")
        self.label_status_pengingat = QLabel("Pengingat: Belum diatur")
        self.label_status_pengingat.setWordWrap(True)

        self.tombol_siap_berangkat = QPushButton("Cek Siap Berangkat (F7)")
        self.tombol_siap_berangkat.setStyleSheet(
            "background-color: #1E3A8A; color: white; font-weight: bold; padding: 6px 14px; border-radius: 6px;"
        )

        layout_pengingat.addWidget(QLabel("Jam Berangkat:"))
        layout_pengingat.addWidget(self.input_jam_pengingat)
        layout_pengingat.addWidget(self.tombol_set_pengingat)
        layout_pengingat.addWidget(self.label_status_pengingat)
        layout_pengingat.addWidget(self.tombol_siap_berangkat)
        grup_pengingat.setLayout(layout_pengingat)
        layout_utama.addWidget(grup_pengingat)

        # Halaman dapat digulir di layar HP
        area_gulir = QScrollArea()
        area_gulir.setWidgetResizable(True)
        area_gulir.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        area_gulir.setWidget(halaman)
        return area_gulir

    # ======================================
    # NAVIGASI LAYAR AWAL <-> LAYAR UTAMA
    # ======================================

    def _hubungkan_sinyal(self) -> None:
        # Sinyal Halaman Awal
        self.tombol_mulai.clicked.connect(self._aksi_mulai_aplikasi)
        self.tombol_keluar.clicked.connect(self._aksi_keluar_aplikasi)
        self.tombol_kembali_awal.clicked.connect(lambda: self.stack.setCurrentIndex(0))

        # Sinyal Halaman Utama
        self.combo_kategori.currentIndexChanged.connect(self._saat_kategori_berubah)
        self.tombol_tambah_kategori.clicked.connect(self._aksi_tambah_kategori)
        self.tombol_hapus_kategori.clicked.connect(self._aksi_hapus_kategori)

        self.tombol_simpan.clicked.connect(self._aksi_tambah_barang)
        self.tombol_ubah.clicked.connect(self._aksi_ubah_barang)
        self.tombol_batal_pilih.clicked.connect(self._reset_form_barang)
        self.tombol_hapus_barang.clicked.connect(self._aksi_hapus_barang)
        self.tombol_reset_centang.clicked.connect(self._aksi_reset_centang)

        self.tabel_barang.itemChanged.connect(self._saat_centang_berubah)
        self.tabel_barang.cellClicked.connect(self._saat_baris_dipilih)

        self.tombol_set_pengingat.clicked.connect(self._aksi_atur_pengingat)
        self.tombol_siap_berangkat.clicked.connect(self._aksi_cek_siap_berangkat)

    def _aksi_mulai_aplikasi(self) -> None:
        """Menyimpan tanggal pilihan dari layar awal dan berpindah ke layar utama."""
        self._tanggal_aktif = self.input_tanggal_awal.date()
        self.label_tanggal_terpilih.setText(
            f"Tanggal: {self._tanggal_aktif.toString('dd MMM yyyy')}"
        )

        # Atur default jam pengingat 30 menit dari jam sekarang
        self.input_jam_pengingat.setTime(QTime.currentTime().addSecs(1800))
        self.stack.setCurrentIndex(1)

    def _aksi_keluar_aplikasi(self) -> None:
        """Menutup aplikasi dengan konfirmasi."""
        konfirmasi = QMessageBox.question(
            self,
            "Keluar Aplikasi",
            "Apakah Anda yakin ingin keluar dari CekBawaan?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if konfirmasi == QMessageBox.Yes:
            QApplication.quit()

    # ======================================
    # PEMUTAR SUARA PENGINGAT (pengingat.mp3)
    # ======================================

    def _putar_suara_pengingat(self) -> None:
        """Memutar file pengingat.mp3 saat waktu pengingat tiba."""
        try:
            lokasi = siapkan_suara()
        except OSError:
            # Cadangan bunyi sistem jika file suara gagal disiapkan
            QApplication.beep()
            return
        self.player_pengingat.stop()
        self.player_pengingat.setSource(QUrl.fromLocalFile(str(lokasi)))
        self.player_pengingat.play()

    def _hentikan_suara_pengingat(self) -> None:
        """Menghentikan pemutaran audio pengingat."""
        if self.player_pengingat.playbackState() == QMediaPlayer.PlayingState:
            self.player_pengingat.stop()

    # ======================================
    # PEMBANTU DATA & TAMPILAN
    # ======================================

    def _ambil_id_kategori_aktif(self) -> int | None:
        return self.combo_kategori.currentData()

    def _muat_kategori(self, pilih_id: int | None = None) -> None:
        self.combo_kategori.blockSignals(True)
        self.combo_kategori.clear()

        daftar_kategori = ambil_semua_kategori()
        for kat_id, nama in daftar_kategori:
            self.combo_kategori.addItem(nama, kat_id)

        if pilih_id is not None:
            indeks = self.combo_kategori.findData(pilih_id)
            if indeks >= 0:
                self.combo_kategori.setCurrentIndex(indeks)

        self.combo_kategori.blockSignals(False)
        self._saat_kategori_berubah()

    def _saat_kategori_berubah(self) -> None:
        self._reset_form_barang()
        self.tampilkan_data()
        self._perbarui_label_pengingat()

    def tampilkan_data(self) -> None:
        """Memuat ulang daftar barang kategori aktif ke tabel & memperbarui persentase (F1, F3, F4)."""
        kategori_id = self._ambil_id_kategori_aktif()
        self._sedang_memuat_tabel = True
        self.tabel_barang.setRowCount(0)

        if kategori_id is None:
            self._sedang_memuat_tabel = False
            self._perbarui_indikator_progres([])
            return

        daftar_barang = ambil_barang_by_kategori(kategori_id)

        for barang_id, nama, prioritas, tercentang in daftar_barang:
            baris = self.tabel_barang.rowCount()
            self.tabel_barang.insertRow(baris)

            # Kolom 0: Kotak Centang (F1)
            item_cek = QTableWidgetItem()
            item_cek.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            item_cek.setCheckState(Qt.Checked if tercentang == 1 else Qt.Unchecked)
            self.tabel_barang.setItem(baris, 0, item_cek)

            # Kolom 1: Nama Barang
            item_nama = QTableWidgetItem(nama)
            if tercentang == 1:
                font_coret = item_nama.font()
                font_coret.setStrikeOut(True)
                item_nama.setFont(font_coret)
                item_nama.setForeground(QColor("#6B7280"))
            self.tabel_barang.setItem(baris, 1, item_nama)

            # Kolom 2: Penanda Barang Prioritas (F4)
            teks_prioritas = "WAJIB" if prioritas == 1 else "Opsional"
            item_prioritas = QTableWidgetItem(teks_prioritas)
            if prioritas == 1:
                font_tebal = QFont()
                font_tebal.setBold(True)
                item_prioritas.setFont(font_tebal)
                item_prioritas.setForeground(QColor("#B91C1C"))
                item_nama.setBackground(QColor("#FEF2F2"))
                item_prioritas.setBackground(QColor("#FEF2F2"))
            self.tabel_barang.setItem(baris, 2, item_prioritas)

            # Kolom 3: ID Tersembunyi
            self.tabel_barang.setItem(baris, 3, QTableWidgetItem(str(barang_id)))

        self._sedang_memuat_tabel = False
        self._perbarui_indikator_progres(daftar_barang)

    def _perbarui_indikator_progres(self, daftar_barang: list[tuple[int, str, int, int]]) -> None:
        tercentang, total, persen = hitung_persentase_kelengkapan(daftar_barang)
        self.label_progres.setText(f"Kelengkapan: {tercentang}/{total} barang ({persen:.1f}%)")
        self.progress_bar.setValue(int(round(persen)))

    def _perbarui_label_pengingat(self) -> None:
        kategori_id = self._ambil_id_kategori_aktif()
        if kategori_id is None:
            self.label_status_pengingat.setText("Pengingat: -")
            return

        data_pengingat = ambil_pengingat_kategori(kategori_id)
        if data_pengingat and data_pengingat[1] == 1:
            self.label_status_pengingat.setText(f"Aktif: {data_pengingat[0]}")
            self.label_status_pengingat.setStyleSheet("color: #047857; font-weight: bold;")
        else:
            self.label_status_pengingat.setText("Pengingat: Belum diatur / Nonaktif")
            self.label_status_pengingat.setStyleSheet("color: #4B5563;")

    def _reset_form_barang(self) -> None:
        self._id_barang_terpilih = None
        self.input_nama_barang.clear()
        self.cek_prioritas.setChecked(False)
        self.tombol_simpan.setEnabled(True)
        self.tombol_ubah.setEnabled(False)
        self.tombol_batal_pilih.setEnabled(False)
        self.tabel_barang.clearSelection()

    # ======================================
    # AKSI PENGGUNA (F1 - F7)
    # ======================================

    def _aksi_tambah_kategori(self) -> None:
        nama_baru, ok = QInputDialog.getText(
            self, "Tambah Kategori Aktivitas", "Nama kategori aktivitas baru:"
        )
        if not ok:
            return

        nama_bersih = nama_baru.strip()
        if not nama_bersih:
            QMessageBox.warning(self, "Validasi Gagal", "Nama kategori tidak boleh kosong!")
            return

        try:
            id_baru = tambah_kategori(nama_bersih)
            self._muat_kategori(pilih_id=id_baru)
            QMessageBox.information(self, "Berhasil", f"Kategori '{nama_bersih}' ditambahkan.")
        except sqlite3.IntegrityError:
            QMessageBox.warning(self, "Gagal", f"Kategori '{nama_bersih}' sudah ada!")

    def _aksi_hapus_kategori(self) -> None:
        kategori_id = self._ambil_id_kategori_aktif()
        if kategori_id is None:
            return

        nama_kat = self.combo_kategori.currentText()
        konfirmasi = QMessageBox.question(
            self,
            "Konfirmasi Hapus Kategori",
            f"Yakin ingin menghapus kategori '{nama_kat}' beserta seluruh daftar barangnya?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if konfirmasi == QMessageBox.Yes:
            hapus_kategori(kategori_id)
            self._muat_kategori()

    def _aksi_tambah_barang(self) -> None:
        kategori_id = self._ambil_id_kategori_aktif()
        if kategori_id is None:
            QMessageBox.warning(self, "Info", "Pilih atau buat kategori aktivitas terlebih dahulu!")
            return

        nama = self.input_nama_barang.text().strip()
        if not nama:
            QMessageBox.warning(self, "Validasi Input (F2)", "Nama barang tidak boleh kosong!")
            return

        prioritas = 1 if self.cek_prioritas.isChecked() else 0
        try:
            tambah_barang(kategori_id, nama, prioritas)
            self._reset_form_barang()
            self.tampilkan_data()
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Kesalahan Database", f"Gagal menyimpan barang: {e}")

    def _saat_baris_dipilih(self, baris: int, _kolom: int) -> None:
        item_id = self.tabel_barang.item(baris, 3)
        item_nama = self.tabel_barang.item(baris, 1)
        item_prioritas = self.tabel_barang.item(baris, 2)

        if item_id and item_nama and item_prioritas:
            self._id_barang_terpilih = int(item_id.text())
            self.input_nama_barang.setText(item_nama.text())
            self.cek_prioritas.setChecked(item_prioritas.text().startswith("WAJIB"))
            self.tombol_simpan.setEnabled(False)
            self.tombol_ubah.setEnabled(True)
            self.tombol_batal_pilih.setEnabled(True)

    def _aksi_ubah_barang(self) -> None:
        if self._id_barang_terpilih is None:
            return

        nama = self.input_nama_barang.text().strip()
        if not nama:
            QMessageBox.warning(self, "Validasi Input (F2)", "Nama barang tidak boleh kosong!")
            return

        prioritas = 1 if self.cek_prioritas.isChecked() else 0
        try:
            ubah_barang(self._id_barang_terpilih, nama, prioritas)
            self._reset_form_barang()
            self.tampilkan_data()
            QMessageBox.information(self, "Berhasil", "Data barang berhasil diperbarui.")
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Kesalahan Database", f"Gagal memperbarui barang: {e}")

    def _saat_centang_berubah(self, item: QTableWidgetItem) -> None:
        if self._sedang_memuat_tabel or item.column() != 0:
            return

        baris = item.row()
        item_id = self.tabel_barang.item(baris, 3)
        if not item_id:
            return

        barang_id = int(item_id.text())
        status_baru = 1 if item.checkState() == Qt.Checked else 0
        ubah_status_centang(barang_id, status_baru)
        self.tampilkan_data()

    def _aksi_hapus_barang(self) -> None:
        baris = self.tabel_barang.currentRow()
        if baris < 0:
            QMessageBox.warning(self, "Info", "Pilih baris barang yang ingin dihapus terlebih dahulu!")
            return

        barang_id = int(self.tabel_barang.item(baris, 3).text())
        nama_barang = self.tabel_barang.item(baris, 1).text()

        konfirmasi = QMessageBox.question(
            self,
            "Konfirmasi Hapus Barang",
            f"Apakah Anda yakin ingin menghapus barang '{nama_barang}'?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if konfirmasi == QMessageBox.Yes:
            hapus_barang(barang_id)
            self._reset_form_barang()
            self.tampilkan_data()

    def _aksi_reset_centang(self) -> None:
        kategori_id = self._ambil_id_kategori_aktif()
        if kategori_id is None:
            return

        konfirmasi = QMessageBox.question(
            self,
            "Reset Daftar (F6)",
            "Kosongkan semua tanda centang pada kategori ini agar dapat digunakan kembali?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if konfirmasi == QMessageBox.Yes:
            reset_centang_kategori(kategori_id)
            self.tampilkan_data()

    def _aksi_atur_pengingat(self) -> None:
        """Menggabungkan tanggal dari layar awal dengan jam dari input_jam_pengingat (F5)."""
        kategori_id = self._ambil_id_kategori_aktif()
        if kategori_id is None:
            return

        jam_pilihan = self.input_jam_pengingat.time()
        waktu_pilihan = datetime(
            self._tanggal_aktif.year(),
            self._tanggal_aktif.month(),
            self._tanggal_aktif.day(),
            jam_pilihan.hour(),
            jam_pilihan.minute(),
        )

        if not validasi_waktu_pengingat(waktu_pilihan):
            QMessageBox.warning(
                self,
                "Waktu Tidak Valid (F5)",
                "Gabungan tanggal pilihan dan jam pengingat harus lebih besar dari waktu saat ini!",
            )
            return

        format_waktu = waktu_pilihan.strftime("%Y-%m-%d %H:%M")
        simpan_pengingat(kategori_id, format_waktu, aktif=1)
        self._perbarui_label_pengingat()
        QMessageBox.information(
            self,
            "Pengingat Tersimpan (F5)",
            f"Pengingat keberangkatan diatur pada {format_waktu} (suara: pengingat.mp3).",
        )

    def _cek_jadwal_pengingat(self) -> None:
        """Memeriksa pengingat aktif dari SQLite, memutar pengingat.mp3, dan memicu evaluasi F7."""
        sekarang = datetime.now()
        for kategori_id, nama_kategori, waktu_str in ambil_semua_pengingat_aktif():
            waktu_target = datetime.strptime(waktu_str, "%Y-%m-%d %H:%M")
            if sekarang >= waktu_target:
                nonaktifkan_pengingat(kategori_id)
                if self._ambil_id_kategori_aktif() == kategori_id:
                    self._perbarui_label_pengingat()

                # Putar suara pengingat.mp3
                self._putar_suara_pengingat()
                self._tampilkan_dialog_evaluasi_f7(
                    kategori_id, nama_kategori, sumber="Waktu Pengingat Tiba"
                )
                self._hentikan_suara_pengingat()

    def _aksi_cek_siap_berangkat(self) -> None:
        kategori_id = self._ambil_id_kategori_aktif()
        if kategori_id is None:
            return
        nama_kategori = self.combo_kategori.currentText()
        self._tampilkan_dialog_evaluasi_f7(kategori_id, nama_kategori, sumber="Pemeriksaan Manual")

    def _tampilkan_dialog_evaluasi_f7(
        self, kategori_id: int, nama_kategori: str, sumber: str
    ) -> None:
        """Menjalankan sub-proses pengecekan akhir F7 sesuai Flowchart 2 proposal."""
        daftar_barang = ambil_barang_by_kategori(kategori_id)
        hasil = evaluasi_kesiapan_berangkat(daftar_barang)
        status = hasil["status"]

        if status == "KOSONG":
            QMessageBox.information(
                self,
                f"Pengecekan Akhir ({sumber})",
                f"Kategori '{nama_kategori}' belum memiliki daftar barang.",
            )
        elif status == "SIAP":
            QMessageBox.information(
                self,
                f"Siap Berangkat! ({sumber})",
                f"Seluruh barang pada kategori '{nama_kategori}' telah dicentang (100%). Selamat beraktivitas!",
            )
        elif status == "PERINGATAN_PRIORITAS":
            daftar_wajib = "\n".join(f"• {b}" for b in hasil["prioritas_tertinggal"])
            daftar_opsional = "\n".join(f"• {b}" for b in hasil["opsional_tertinggal"])
            pesan = (
                f"PERINGATAN TEGAS ({nama_kategori}):\n"
                f"Barang PRIORITAS WAJIB berikut belum dicentang:\n{daftar_wajib}"
            )
            if daftar_opsional:
                pesan += f"\n\nBarang opsional yang juga belum dicentang:\n{daftar_opsional}"
            QMessageBox.critical(self, "Barang Prioritas Wajib Belum Dibawa (F7)", pesan)
        else:
            daftar_opsional = "\n".join(f"• {b}" for b in hasil["opsional_tertinggal"])
            QMessageBox.warning(
                self,
                f"Pemberitahuan Barang Opsional ({sumber})",
                f"Semua barang wajib sudah siap, namun barang opsional berikut belum dicentang:\n{daftar_opsional}",
            )


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("CekBawaan")
    app.setStyle("Fusion")
    app.setStyleSheet(GAYA_HP)
    buat_tabel()
    window = CekBawaanApp()
    window.show()
    sys.exit(app.exec())