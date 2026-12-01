"""Unit test (unittest) untuk logika data, pencarian, dan pengurutan - tanpa UI."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from laporrt import storage
from laporrt.services import LaporanService, urutkan, hitung_total


class TestLaporRT(unittest.TestCase):
    """Pengujian service, storage, validasi, sorting, dan searching."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.svc = LaporanService(os.path.join(self.tmp.name, "l.csv"),
                                  os.path.join(self.tmp.name, "u.csv"))
        self.svc.kirim("budi", "Laporan", "Lampu mati", "Lampu Jalan", "Gang Mawar", "Mati sejak kemarin")
        self.svc.kirim("sari", "Aspirasi", "Tambah tong sampah", "Sampah", "Blok C", "Usul tong baru")
        self.svc.kirim("budi", "Laporan", "Jalan berlubang", "Jalan Rusak", "Jl. Melati", "Lubang besar")

    def tearDown(self):
        self.tmp.cleanup()

    def test_kirim_membuat_id_berurutan(self):
        self.assertEqual([l.id for l in self.svc.laporan], ["LP-001", "LP-002", "LP-003"])

    def test_validasi_field_kosong_raise(self):
        with self.assertRaises(ValueError):
            self.svc.kirim("budi", "Laporan", "", "Sampah", "X", "Y")

    def test_pencarian_kata_dan_filter(self):
        self.assertEqual(len(self.svc.cari("lampu")), 1)
        self.assertEqual(len(self.svc.cari("", pelapor="budi")), 2)
        self.assertEqual(self.svc.cari("tidak-ada"), [])

    def test_pengurutan_asc_dan_desc(self):
        data = [3, 1, 2, 5, 4]
        self.assertEqual(urutkan(data), [1, 2, 3, 4, 5])
        self.assertEqual(urutkan(data, balik=True), [5, 4, 3, 2, 1])
        judul = [l.judul for l in urutkan(self.svc.laporan, key=lambda l: l.judul)]
        self.assertEqual(judul, sorted(judul))

    def test_ubah_status_tersimpan_permanen(self):
        self.svc.ubah_status("LP-001", "Diproses", "Menunggu petugas PLN")
        baru = LaporanService(self.svc.path_laporan, self.svc.path_user)
        self.assertEqual(baru.cari_id("LP-001").status, "Diproses")

    def test_file_hilang_tidak_crash(self):
        self.assertEqual(storage.muat_laporan(os.path.join(self.tmp.name, "tidak_ada.csv")), [])

    def test_batalkan_hanya_milik_sendiri_dan_menunggu(self):
        with self.assertRaises(ValueError):
            self.svc.batalkan("LP-001", "sari")        # bukan pemilik
        self.svc.ubah_status("LP-003", "Diproses")
        with self.assertRaises(ValueError):
            self.svc.batalkan("LP-003", "budi")        # sudah diproses
        self.svc.batalkan("LP-001", "budi")
        self.assertEqual(len(self.svc.laporan), 2)

    def test_hitung_total_args(self):
        self.assertEqual(hitung_total(1, 2, 3), 6)


if __name__ == "__main__":
    unittest.main()
