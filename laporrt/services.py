"""Logika bisnis LaporRT: pengolahan data, pencarian, pengurutan, autentikasi."""
from datetime import date

from . import storage, validasi
from .models import Laporan


KODE_PENGURUS = "PENGURUS2026"  


def urutkan(data, key=lambda x: x, balik=False):
    """Merge sort (stabil, O(n log n)) buatan sendiri.

    Args:
        data: list yang diurutkan.
        key: fungsi (lambda) pengambil nilai pembanding.
        balik: True untuk urutan menurun.
    """
    if len(data) <= 1:
        return list(data)
    tengah = len(data) // 2
    kiri = urutkan(data[:tengah], key, balik)
    kanan = urutkan(data[tengah:], key, balik)
    hasil, i, j = [], 0, 0
    while i < len(kiri) and j < len(kanan):
        a, b = key(kiri[i]), key(kanan[j])
        ambil_kiri = a >= b if balik else a <= b
        if ambil_kiri:
            hasil.append(kiri[i]); i += 1
        else:
            hasil.append(kanan[j]); j += 1
    return hasil + kiri[i:] + kanan[j:]


def hitung_total(*args):
    """Menjumlahkan sejumlah angka (contoh penggunaan *args)."""
    return sum(args)


class LaporanService:
    """Mengelola data laporan dan akun (lapisan logika di atas storage)."""

    def __init__(self, path_laporan=storage.FILE_LAPORAN, path_user=storage.FILE_USER):
        self.path_laporan = path_laporan
        self.path_user = path_user
        self.laporan = storage.muat_laporan(path_laporan)
        self.users = storage.muat_user(path_user)

    def muat_ulang(self):
        """Membaca ulang data dari file CSV agar semua akun melihat data terbaru yang sama."""
        self.laporan = storage.muat_laporan(self.path_laporan)
        self.users = storage.muat_user(self.path_user)

    # ---------- akun ----------
    def registrasi(self, username, password, role="warga", kode=""):
        """Membuat akun baru. Akun pengurus wajib memakai kode pengurus yang benar.

        Raises:
            ValueError: username sudah ada, input tidak valid, atau kode pengurus salah.
        """
        validasi.validasi_akun(username, password)
        if role == "pengurus" and kode != KODE_PENGURUS:
            raise ValueError("Kode pengurus salah.")
        if any(u["username"] == username for u in self.users):
            raise ValueError("Username sudah dipakai.")
        self.users.append({"username": username, "password": password, "role": role})
        storage.simpan_user(self.users, self.path_user)

    def login(self, username, password, role=None):
        """Mengembalikan role ('warga'/'pengurus') jika cocok, selain itu ValueError.

        Jika `role` diisi, akun harus memiliki role tersebut (login sebagai warga/pengurus).
        """
        for u in self.users:
            if u["username"] == username and u["password"] == password:
                if role and u["role"] != role:
                    raise ValueError(f"Akun ini bukan akun {role}.")
                return u["role"]
        raise ValueError("Username atau password salah.")

    # ---------- laporan ----------
    def _id_baru(self):
        """Membuat ID laporan berurutan, mis. LP-001."""
        angka = [int(l.id.split("-")[1]) for l in self.laporan if l.id.startswith("LP-")]
        return f"LP-{(max(angka) if angka else 0) + 1:03d}"

    def kirim(self, pelapor, jenis, judul, kategori, lokasi, deskripsi):
        """Memvalidasi lalu menyimpan laporan baru dengan status 'Menunggu'."""
        validasi.validasi_laporan(judul, kategori, lokasi, deskripsi)
        lap = Laporan(self._id_baru(), pelapor, jenis, judul.strip(), kategori,
                      lokasi.strip(), deskripsi.strip(), date.today().isoformat())
        self.laporan.append(lap)
        storage.tambah_baris(lap, self.path_laporan)
        return lap

    def ubah_status(self, id_laporan, status, catatan=""):
        """Pengurus memperbarui status dan catatan tindak lanjut."""
        if status not in validasi.STATUS:
            raise ValueError("Status tidak valid.")
        lap = self.cari_id(id_laporan)
        lap.status, lap.catatan = status, catatan.strip()
        storage.simpan_laporan(self.laporan, self.path_laporan)

    def batalkan(self, id_laporan, pengguna):
        """Warga membatalkan (menghapus) laporannya sendiri selama masih berstatus Menunggu.

        Raises:
            ValueError: bukan pemilik laporan, atau status sudah bukan 'Menunggu'.
        """
        lap = self.cari_id(id_laporan)
        if lap.pelapor != pengguna:
            raise ValueError("Hanya pelapor yang dapat membatalkan laporan ini.")
        if lap.status != "Menunggu":
            raise ValueError("Laporan yang sudah diproses tidak dapat dibatalkan.")
        self.laporan.remove(lap)
        storage.simpan_laporan(self.laporan, self.path_laporan)

    def cari_id(self, id_laporan):
        """Pencarian linear berdasarkan ID. Raises ValueError jika tidak ada."""
        for l in self.laporan:
            if l.id == id_laporan:
                return l
        raise ValueError(f"Laporan {id_laporan} tidak ditemukan.")

    def cari(self, kata="", data=None, **filter):
        """Pencarian kata kunci (judul/lokasi/deskripsi/ID) + filter via **kwargs.

        Contoh: cari("lampu", status="Menunggu", pelapor="budi")
        """
        kata = kata.lower().strip()
        hasil = []
        for l in (self.laporan if data is None else data):
            teks = f"{l.id} {l.judul} {l.lokasi} {l.deskripsi}".lower()
            if kata in teks and all(getattr(l, k) == v for k, v in filter.items() if v):
                hasil.append(l)
        return hasil

    def ringkasan(self, data=None):
        """Jumlah laporan per status, dipakai untuk dashboard."""
        data = self.laporan if data is None else data
        return {s: hitung_total(*[1 for l in data if l.status == s]) for s in validasi.STATUS}
