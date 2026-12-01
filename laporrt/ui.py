"""Antarmuka grafis (Tkinter) LaporRT bertema tradisional (batik sogan & emas)."""
import tkinter as tk
from tkinter import messagebox, ttk

from . import validasi
from .services import KODE_PENGURUS, LaporanService, urutkan

# ---------- palet warna bertema batik sogan ----------
KRIM, KARTU = "#F5ECD7", "#FFF8E7"
SOGAN, EMAS, MARUN, HIJAU = "#4A2C17", "#C9A227", "#7A1F1F", "#2F5D3A"
TEKS, GARIS, ZEBRA, HOVER = "#3B2415", "#D9C48F", "#F0E2BE", "#E8D49A"
WARNA_STATUS = {"Menunggu": MARUN, "Diproses": "#9A6A00", "Selesai": HIJAU}
FONT, FONT_JUDUL = ("Georgia", 10), ("Georgia", 22, "bold")

KOLOM = [("id", "ID", 65), ("pelapor", "Pelapor", 75), ("jenis", "Jenis", 75),
         ("judul", "Judul", 180),
         ("kategori", "Kategori", 120), ("lokasi", "Lokasi", 120),
         ("tanggal", "Tanggal", 85), ("status", "Status", 80)]


class TombolAdat(tk.Label):
    """Tombol kustom dengan efek hover (berubah warna saat kursor di atasnya)."""

    def __init__(self, master, teks, command, warna=SOGAN, besar=False, **kw):
        super().__init__(master, text=teks, bg=warna, fg=KRIM,
                         font=("Georgia", 13 if besar else 10, "bold"),
                         padx=26 if besar else 14, pady=14 if besar else 6, cursor="hand2", **kw)
        self.warna, self.command = warna, command
        self.bind("<Enter>", lambda e: self.config(bg=EMAS, fg=SOGAN))
        self.bind("<Leave>", lambda e: self.config(bg=self.warna, fg=KRIM))
        self.bind("<Button-1>", lambda e: self.command())


class LaporRTApp(tk.Tk):
    """Jendela utama: login -> dashboard sesuai role (warga / pengurus)."""

    def __init__(self, service=None):
        super().__init__()
        self.title("LaporRT - Smart Governance")
        self.geometry("1020x640")
        self.minsize(900, 560)
        self.configure(bg=KRIM)
        self.service = service or LaporanService()
        self.user = self.role = None
        self.kolom_urut, self.urut_balik = None, False
        self.pasang_gaya()
        self.tampil_login()


    def pasang_gaya(self):
        """Mengatur tema ttk (Treeview, Combobox, Scrollbar) agar bernuansa tradisional."""
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("Treeview", background=KARTU, fieldbackground=KARTU, foreground=TEKS,
                    rowheight=30, font=FONT, bordercolor=GARIS, borderwidth=1)
        s.configure("Treeview.Heading", background=SOGAN, foreground=EMAS,
                    font=("Georgia", 10, "bold"), relief="flat", padding=6)
        s.map("Treeview.Heading", background=[("active", MARUN)])
        s.map("Treeview", background=[("selected", EMAS)], foreground=[("selected", SOGAN)])
        s.configure("TCombobox", fieldbackground=KARTU, background=EMAS, foreground=TEKS,
                    arrowcolor=SOGAN, bordercolor=GARIS)
        s.configure("Vertical.TScrollbar", background=GARIS, troughcolor=KRIM, arrowcolor=SOGAN)

    def bersihkan(self):
        """Menghapus semua widget di jendela utama."""
        for w in self.winfo_children():
            w.destroy()

    def buat_entry(self, master, **kw):
        """Entry bergaya dengan bingkai emas."""
        return tk.Entry(master, font=FONT, bg=KARTU, fg=TEKS, relief="flat", insertbackground=SOGAN,
                        highlightthickness=1, highlightbackground=GARIS, highlightcolor=EMAS, **kw)

    def buat_teks(self, master, **kw):
        """Kotak teks multi-baris bergaya."""
        return tk.Text(master, font=FONT, bg=KARTU, fg=TEKS, relief="flat", wrap="word",
                       highlightthickness=1, highlightbackground=GARIS, highlightcolor=EMAS, **kw)

    def header(self, master, judul, sub, tinggi=90, warna=SOGAN):
        """Header berhias motif kawung (lingkaran & belah ketupat emas) yang digambar di Canvas."""
        c = tk.Canvas(master, height=tinggi, bg=warna, highlightthickness=0)

        def gambar(_=None):
            c.delete("all")
            w = c.winfo_width()
            for x in range(0, w + 40, 40):
                c.create_polygon(x, 8, x + 12, 20, x, 32, x - 12, 20, outline=EMAS, fill="")
                c.create_oval(x + 14, 14, x + 26, 26, outline=EMAS)
                c.create_polygon(x, tinggi - 32, x + 12, tinggi - 20, x, tinggi - 8,
                                 x - 12, tinggi - 20, outline=EMAS, fill="")
            c.create_text(w // 2, tinggi // 2 - 8, text=judul, fill=EMAS, font=FONT_JUDUL)
            c.create_text(w // 2, tinggi // 2 + 16, text=sub, fill=KRIM, font=("Georgia", 9, "italic"))
        c.bind("<Configure>", gambar)
        return c

    def toast(self, pesan, warna=HIJAU):
        """Menampilkan pesan singkat di bilah bawah yang hilang otomatis setelah 3 detik."""
        self.lbl_info.config(text="  " + pesan, bg=warna)
        self.after(3000, lambda: self.lbl_info.config(text="", bg=KRIM))

    def dialog(self, judul, lebar=460, tinggi=420):
        """Membuat jendela dialog modal bergaya."""
        win = tk.Toplevel(self)
        win.title(judul)
        win.configure(bg=KRIM)
        win.geometry(f"{lebar}x{tinggi}+{self.winfo_x() + 200}+{self.winfo_y() + 100}")
        win.transient(self)
        win.grab_set()
        return win

    # ---------- halaman login ----------
    def tampil_login(self):
        for ev in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.unbind_all(ev)
        self.bersihkan()
        self.header(self, "LaporRT", "Sugeng Rawuh - Gotong Royong Digital untuk Lingkungan Kita", 110
                    ).pack(fill="x")
        kartu = tk.Frame(self, bg=KARTU, padx=40, pady=30, highlightthickness=2, highlightbackground=EMAS)
        kartu.place(relx=.5, rely=.58, anchor="center")
        tk.Label(kartu, text="Masuk ke Akun", bg=KARTU, fg=SOGAN, font=("Georgia", 14, "bold")
                 ).grid(columnspan=2, pady=(0, 14))
        self.e_user, self.e_pass = self.buat_entry(kartu, width=26), self.buat_entry(kartu, width=26, show="*")
        for i, (t, e) in enumerate((("Username", self.e_user), ("Password", self.e_pass)), 1):
            tk.Label(kartu, text=t, bg=KARTU, fg=TEKS, font=FONT).grid(row=i, column=0, sticky="e", padx=6, pady=6)
            e.grid(row=i, column=1, ipady=4)
        lihat = tk.BooleanVar()
        tk.Checkbutton(kartu, text="Tampilkan password", variable=lihat, bg=KARTU, fg=TEKS, font=FONT,
                       activebackground=KARTU, selectcolor=KARTU,
                       command=lambda: self.e_pass.config(show="" if lihat.get() else "*")
                       ).grid(row=3, column=1, sticky="w")
        self.e_kode = self.buat_entry(kartu, width=26, show="*")
        tk.Label(kartu, text="Kode Pengurus", bg=KARTU, fg=TEKS, font=FONT).grid(row=4, column=0, sticky="e", padx=6, pady=6)
        self.e_kode.grid(row=4, column=1, ipady=4)
        tk.Label(kartu, text="(isi hanya saat mendaftar sebagai pengurus)", bg=KARTU, fg=MARUN,
                 font=("Georgia", 8, "italic")).grid(row=5, column=1, sticky="w")
        self.v_peran = tk.StringVar(value="warga")
        pilih = tk.Frame(kartu, bg=KARTU); pilih.grid(row=6, columnspan=2, pady=(10, 0))
        tk.Label(pilih, text="Masuk sebagai:", bg=KARTU, fg=TEKS, font=FONT).pack(side="left")
        for teks, nilai in (("Warga", "warga"), ("Pengurus RT/RW", "pengurus")):
            tk.Radiobutton(pilih, text=teks, value=nilai, variable=self.v_peran, bg=KARTU, fg=TEKS,
                           font=FONT, activebackground=KARTU, selectcolor=KARTU).pack(side="left", padx=4)
        tombol = tk.Frame(kartu, bg=KARTU)
        tombol.grid(row=7, columnspan=2, pady=(10, 0))
        tk.Label(kartu, text=f"", bg=KARTU, fg=MARUN,
                 font=("Georgia", 9, "italic")).grid(row=8, columnspan=2, pady=(10, 0))
        TombolAdat(tombol, "Masuk", self.aksi_login).pack(side="left", padx=4)
        TombolAdat(tombol, "Daftar Akun Baru", self.aksi_registrasi, warna=MARUN).pack(side="left", padx=4)
        self.lbl_info = tk.Label(self, text="", bg=KRIM, fg="white", font=FONT)
        self.lbl_info.pack(side="bottom", fill="x")
        self.e_user.focus()
        self.bind("<Return>", lambda e: self.aksi_login())

    def aksi_login(self):
        try:
            self.role = self.service.login(self.e_user.get(), self.e_pass.get(), self.v_peran.get())
        except ValueError as e:
            self.toast(str(e), MARUN)
            return
        self.user = self.e_user.get()
        self.service.muat_ulang()  # sinkronkan dengan file data terbaru
        self.unbind("<Return>")
        self.tampil_dashboard()

    def aksi_registrasi(self):
        try:
            self.service.registrasi(self.e_user.get().strip(), self.e_pass.get(),
                                    self.v_peran.get(), self.e_kode.get())
            self.toast(f"Akun {self.v_peran.get()} dibuat. Silakan masuk.")
        except (ValueError, AssertionError) as e:
            self.toast(str(e), MARUN)

    # ---------- dashboard ----------
    def tampil_dashboard(self):
        """Memilih dashboard sesuai peran: kartu ramah untuk warga, meja kerja untuk pengurus."""
        self.bersihkan()
        self.kolom_urut, self.urut_balik = None, False
        if self.role == "pengurus":
            self.dashboard_pengurus()
        else:
            self.dashboard_warga()

    # ----- dashboard warga -----
    def dashboard_warga(self):
        """Dashboard warga: tombol aksi besar dan daftar laporan berbentuk kartu + linimasa status."""
        self.header(self, "LaporRT", f"Sugeng rawuh, {self.user} - Warga", 80, warna=HIJAU).pack(fill="x")
        aksi = tk.Frame(self, bg=KRIM, pady=10); aksi.pack(fill="x", padx=12)
        TombolAdat(aksi, "Lapor Sekarang", lambda: self.form_laporan("Laporan"),
                   warna=HIJAU, besar=True).pack(side="left", padx=5)
        TombolAdat(aksi, "Sampaikan Aspirasi", lambda: self.form_laporan("Aspirasi"),
                   warna=MARUN, besar=True).pack(side="left", padx=5)
        TombolAdat(aksi, "Keluar", self.tampil_login, warna=SOGAN).pack(side="right", padx=5)

        bar = tk.Frame(self, bg=KRIM); bar.pack(fill="x", padx=12, pady=4)
        self.v_tampil = tk.StringVar(value="saya")
        for teks, nilai in (("Laporan saya", "saya"), ("Semua laporan warga", "semua")):
            tk.Radiobutton(bar, text=teks, value=nilai, variable=self.v_tampil, bg=KRIM, fg=SOGAN,
                           font=("Georgia", 10, "bold"), activebackground=KRIM, selectcolor=KARTU,
                           command=self.muat_kartu).pack(side="left", padx=6)
        tk.Label(bar, text="Cari:", bg=KRIM, fg=SOGAN, font=("Georgia", 10, "bold")).pack(side="left", padx=(20, 0))
        self.e_cari = self.buat_entry(bar, width=28); self.e_cari.pack(side="left", padx=6, ipady=3)
        self.e_cari.bind("<KeyRelease>", lambda e: self.muat_kartu())

        # area daftar kartu yang dapat di-scroll
        wadah = tk.Frame(self, bg=KRIM); wadah.pack(fill="both", expand=True, padx=12, pady=6)
        kanvas = tk.Canvas(wadah, bg=KRIM, highlightthickness=0)
        sb = ttk.Scrollbar(wadah, orient="vertical", command=kanvas.yview)
        self.isi = tk.Frame(kanvas, bg=KRIM)
        jendela = kanvas.create_window((0, 0), window=self.isi, anchor="nw")
        self.isi.bind("<Configure>", lambda e: kanvas.configure(scrollregion=kanvas.bbox("all")))
        kanvas.bind("<Configure>", lambda e: kanvas.itemconfig(jendela, width=e.width))
        kanvas.configure(yscrollcommand=sb.set)
        kanvas.pack(side="left", fill="both", expand=True); sb.pack(side="left", fill="y")

        def roda(e):
            """Scroll dengan roda mouse (aman jika kanvas sudah dihancurkan saat logout)."""
            try:
                arah = -1 if (e.delta > 0 or e.num == 4) else 1
                kanvas.yview_scroll(arah, "units")
            except tk.TclError:
                pass
        for ev in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.bind_all(ev, roda)

        self.lbl_info = tk.Label(self, text="", bg=KRIM, fg="white", font=FONT, anchor="w")
        self.lbl_info.pack(side="bottom", fill="x")
        self.muat_kartu()

    def muat_kartu(self):
        """Membangun ulang daftar kartu sesuai filter 'saya/semua' dan kata kunci (terbaru di atas)."""
        for w in self.isi.winfo_children():
            w.destroy()
        data = self.service.cari(self.e_cari.get(), data=self.data_role())
        if self.v_tampil.get() == "saya":
            data = [l for l in data if l.pelapor == self.user]
        data = urutkan(data, key=lambda l: l.id, balik=True)
        if not data:
            tk.Label(self.isi, text="Belum ada laporan. Klik 'Lapor Sekarang' untuk memulai.",
                     bg=KRIM, fg=SOGAN, font=("Georgia", 11, "italic"), pady=30).pack()
        for l in data:
            self.kartu_laporan(l)

    def kartu_laporan(self, l):
        """Satu kartu laporan: judul, info, linimasa status, catatan pengurus, dan tombol batal."""
        k = tk.Frame(self.isi, bg=KARTU, highlightthickness=1, highlightbackground=GARIS)
        k.pack(fill="x", padx=6, pady=5)
        tk.Frame(k, bg=WARNA_STATUS[l.status], width=8).pack(side="left", fill="y")
        badan = tk.Frame(k, bg=KARTU, padx=12, pady=8); badan.pack(side="left", fill="both", expand=True)
        tk.Label(badan, text=l.judul, bg=KARTU, fg=SOGAN, font=("Georgia", 12, "bold"), anchor="w").pack(fill="x")
        tk.Label(badan, text=f"{l.id}  |  {l.jenis}  |  {l.kategori}  |  {l.lokasi}  |  {l.tanggal}  |  oleh {l.pelapor}",
                 bg=KARTU, fg=TEKS, font=("Georgia", 9), anchor="w", wraplength=600, justify="left").pack(fill="x")
        tk.Label(badan, text=l.deskripsi, bg=KARTU, fg=TEKS, font=FONT, anchor="w",
                 wraplength=600, justify="left").pack(fill="x", pady=(4, 4))
        garis = tk.Frame(badan, bg=KARTU); garis.pack(fill="x")
        posisi = validasi.STATUS.index(l.status)
        for i, st in enumerate(validasi.STATUS):  # linimasa: Menunggu -> Diproses -> Selesai
            aktif = i <= posisi
            tk.Label(garis, text=("● " if aktif else "○ ") + st, bg=KARTU,
                     fg=WARNA_STATUS[l.status] if aktif else "#A89B7C",
                     font=("Georgia", 10, "bold" if i == posisi else "normal")).pack(side="left", padx=(0, 14))
        if l.catatan:
            tk.Label(badan, text="Tindak lanjut pengurus: " + l.catatan, bg=KARTU, fg=HIJAU,
                     font=("Georgia", 10, "italic"), anchor="w", wraplength=600, justify="left"
                     ).pack(fill="x", pady=(4, 0))
        if l.pelapor == self.user and l.status == "Menunggu":
            TombolAdat(k, "Batalkan", lambda i=l.id: self.batalkan(i), warna=MARUN).pack(side="right", padx=10)

    def batalkan(self, id_laporan):
        """Konfirmasi lalu membatalkan laporan milik sendiri."""
        if not messagebox.askyesno("Batalkan laporan", f"Yakin membatalkan laporan {id_laporan}?"):
            return
        try:
            self.service.batalkan(id_laporan, self.user)
        except ValueError as e:
            self.toast(str(e), MARUN)
            return
        self.muat_kartu()
        self.toast(f"Laporan {id_laporan} dibatalkan")

    def segarkan(self):
        """Menyegarkan tampilan sesuai peran setelah data berubah."""
        if self.role == "pengurus":
            self.muat_tabel()
        else:
            self.muat_kartu()

    # ----- dashboard pengurus -----
    def dashboard_pengurus(self):
        """Dashboard pengurus: meja kerja berisi tabel lengkap, filter, dan rincian laporan."""
        peran = "Pengurus RT/RW" if self.role == "pengurus" else "Warga"
        self.header(self, "LaporRT", f"Rahayu, {self.user} - {peran}", 80).pack(fill="x")

        # kartu ringkasan status (bisa diklik untuk memfilter)
        stat = tk.Frame(self, bg=KRIM, pady=8); stat.pack(fill="x", padx=12)
        self.kartu_stat = {}
        for st in validasi.STATUS:
            k = tk.Frame(stat, bg=KARTU, cursor="hand2", highlightthickness=2,
                         highlightbackground=WARNA_STATUS[st])
            k.pack(side="left", expand=True, fill="x", padx=5)
            angka = tk.Label(k, text="0", bg=KARTU, fg=WARNA_STATUS[st], font=("Georgia", 20, "bold"))
            angka.pack(); nama = tk.Label(k, text=st, bg=KARTU, fg=TEKS, font=FONT); nama.pack()
            for w in (k, angka, nama):
                w.bind("<Button-1>", lambda e, s=st: self.filter_status(s))
            self.kartu_stat[st] = angka
        TombolAdat(stat, "Keluar", self.tampil_login, warna=MARUN).pack(side="right", padx=5)

        # bilah pencarian (hasil langsung berubah saat mengetik)
        cari = tk.Frame(self, bg=KRIM); cari.pack(fill="x", padx=12, pady=4)
        tk.Label(cari, text="Cari:", bg=KRIM, fg=SOGAN, font=("Georgia", 10, "bold")).pack(side="left")
        self.e_cari = self.buat_entry(cari, width=30); self.e_cari.pack(side="left", padx=6, ipady=3)
        self.e_cari.bind("<KeyRelease>", lambda e: self.muat_tabel())
        tk.Label(cari, text="Status:", bg=KRIM, fg=SOGAN, font=("Georgia", 10, "bold")).pack(side="left", padx=(10, 0))
        self.c_status = ttk.Combobox(cari, values=[""] + validasi.STATUS, width=10, state="readonly")
        self.c_status.pack(side="left", padx=6)
        self.c_status.bind("<<ComboboxSelected>>", lambda e: self.muat_tabel())
        TombolAdat(cari, "Reset", self.reset_cari).pack(side="left", padx=6)

        # tabel + panel detail
        tengah = tk.Frame(self, bg=KRIM); tengah.pack(fill="both", expand=True, padx=12, pady=6)
        kiri = tk.Frame(tengah, bg=KRIM); kiri.pack(side="left", fill="both", expand=True)
        self.tree = ttk.Treeview(kiri, columns=[k[0] for k in KOLOM], show="headings", selectmode="browse")
        for kode, judul, lebar in KOLOM:
            self.tree.heading(kode, text=judul, command=lambda k=kode: self.urut_kolom(k))
            self.tree.column(kode, width=lebar, anchor="w")
        sb = ttk.Scrollbar(kiri, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True); sb.pack(side="left", fill="y")
        self.tree.tag_configure("genap", background=ZEBRA)
        self.tree.tag_configure("menunggu", background="#F6D9D2", font=("Georgia", 10, "bold"))
        for st, w in WARNA_STATUS.items():
            self.tree.tag_configure(st, foreground=w)
        self.tree.bind("<<TreeviewSelect>>", lambda e: self.isi_detail())
        self.tree.bind("<Double-1>", lambda e: self.aksi_utama())

        kanan = tk.Frame(tengah, bg=KARTU, width=270, highlightthickness=2, highlightbackground=EMAS)
        kanan.pack(side="left", fill="y", padx=(10, 0)); kanan.pack_propagate(False)
        tk.Label(kanan, text="Rincian Laporan", bg=SOGAN, fg=EMAS, font=("Georgia", 11, "bold"),
                 pady=6).pack(fill="x")
        self.t_detail = tk.Text(kanan, bg=KARTU, fg=TEKS, font=FONT, wrap="word", relief="flat",
                                padx=10, pady=8, state="disabled", cursor="arrow")
        self.t_detail.pack(fill="both", expand=True)
        self.t_detail.tag_configure("k", font=("Georgia", 10, "bold"), foreground=MARUN)

        # tombol aksi sesuai role
        bawah = tk.Frame(self, bg=KRIM); bawah.pack(fill="x", padx=12, pady=(0, 6))
        TombolAdat(bawah, "Perbarui Status", self.form_status, warna=HIJAU).pack(side="left")
        self.lbl_perlu = tk.Label(bawah, text="", bg=KRIM, fg=MARUN, font=("Georgia", 11, "bold"))
        self.lbl_perlu.pack(side="right")
        self.lbl_info = tk.Label(self, text="", bg=KRIM, fg="white", font=FONT, anchor="w")
        self.lbl_info.pack(side="bottom", fill="x")
        self.muat_tabel()

    def aksi_utama(self):
        """Klik ganda: pengurus membuka form status, warga cukup melihat rincian di panel."""
        if self.role == "pengurus":
            self.form_status()

    def data_role(self):
        """Semua akun melihat data laporan yang sama (satu basis data bersama)."""
        return list(self.service.laporan)

    def muat_tabel(self):
        """Mengisi tabel: cari kata kunci + filter status, lalu urutkan jika ada kolom aktif."""
        data = self.service.cari(self.e_cari.get(), data=self.data_role(), status=self.c_status.get())
        if self.kolom_urut:
            data = urutkan(data, key=lambda l: getattr(l, self.kolom_urut).lower(), balik=self.urut_balik)
        else:  # urutan bawaan: laporan 'Menunggu' paling atas agar segera ditangani
            data = urutkan(data, key=lambda l: validasi.STATUS.index(l.status))
        self.tree.delete(*self.tree.get_children())
        for i, l in enumerate(data):
            if l.status == "Menunggu":
                tag = (l.status, "menunggu")
            else:
                tag = (l.status, "genap") if i % 2 else (l.status,)
            self.tree.insert("", "end", iid=l.id, values=[getattr(l, k[0]) for k in KOLOM], tags=tag)
        for st, n in self.service.ringkasan(self.data_role()).items():
            self.kartu_stat[st].config(text=str(n))
        for kode, judul, _ in KOLOM:  # penanda arah urutan pada judul kolom
            panah = (" ▼" if self.urut_balik else " ▲") if kode == self.kolom_urut else ""
            self.tree.heading(kode, text=judul + panah)
        n = sum(1 for l in self.data_role() if l.status == "Menunggu")
        self.lbl_perlu.config(text=f"{n} laporan menunggu penanganan")
        self.isi_detail()

    def filter_status(self, status):
        """Dipanggil saat kartu ringkasan diklik: filter tabel menurut status tersebut."""
        self.c_status.set(status); self.muat_tabel()

    def reset_cari(self):
        self.e_cari.delete(0, "end"); self.c_status.set("")
        self.kolom_urut = None; self.muat_tabel()

    def urut_kolom(self, kolom):
        """Klik judul kolom: urutkan naik; klik lagi pada kolom sama: urutkan turun."""
        self.urut_balik = (not self.urut_balik) if kolom == self.kolom_urut else False
        self.kolom_urut = kolom
        self.muat_tabel()

    def terpilih(self):
        """Mengembalikan objek laporan yang dipilih di tabel (atau None)."""
        pilih = self.tree.selection()
        if not pilih:
            self.toast("Pilih satu laporan terlebih dahulu.", MARUN)
            return None
        return self.service.cari_id(pilih[0])

    def isi_detail(self):
        """Menampilkan rincian laporan terpilih pada panel kanan."""
        self.t_detail.config(state="normal")
        self.t_detail.delete("1.0", "end")
        pilih = self.tree.selection()
        if not pilih:
            self.t_detail.insert("end", "Klik salah satu baris untuk melihat rincian laporan.")
        else:
            l = self.service.cari_id(pilih[0])
            for nama, nilai in (("ID", l.id), ("Pelapor", l.pelapor), ("Jenis", l.jenis), ("Judul", l.judul),
                                ("Kategori", l.kategori), ("Lokasi", l.lokasi), ("Tanggal", l.tanggal),
                                ("Status", l.status), ("Deskripsi", l.deskripsi),
                                ("Tindak lanjut", l.catatan or "-")):
                self.t_detail.insert("end", nama + "\n", "k")
                self.t_detail.insert("end", nilai + "\n\n")
        self.t_detail.config(state="disabled")

    # ---------- form ----------
    def form_laporan(self, jenis_awal="Laporan"):
        """Dialog warga untuk mengirim laporan/aspirasi."""
        win = self.dialog("Form Laporan", 470, 440)
        f = tk.Frame(win, bg=KRIM, padx=18, pady=14); f.pack(fill="both", expand=True)
        jenis = ttk.Combobox(f, values=validasi.JENIS, state="readonly", width=34); jenis.set(jenis_awal)
        judul, lokasi = self.buat_entry(f, width=37), self.buat_entry(f, width=37)
        kat = ttk.Combobox(f, values=validasi.KATEGORI, state="readonly", width=34)
        desk = self.buat_teks(f, width=37, height=6)
        for i, (t, w) in enumerate((("Jenis", jenis), ("Judul", judul), ("Kategori", kat),
                                    ("Lokasi", lokasi), ("Deskripsi", desk))):
            tk.Label(f, text=t, bg=KRIM, fg=SOGAN, font=("Georgia", 10, "bold")).grid(
                row=i, column=0, sticky="ne", pady=6, padx=(0, 8))
            w.grid(row=i, column=1, pady=6)
        galat = tk.Label(f, text="", bg=KRIM, fg=MARUN, font=FONT); galat.grid(row=5, columnspan=2)

        def kirim():
            try:
                lap = self.service.kirim(self.user, jenis.get(), judul.get(), kat.get(),
                                         lokasi.get(), desk.get("1.0", "end"))
            except ValueError as e:
                galat.config(text=str(e)); return
            win.destroy(); self.segarkan()
            self.toast(f"Laporan terkirim dengan ID {lap.id}")
        TombolAdat(f, "Kirim", kirim, warna=HIJAU).grid(row=6, columnspan=2, pady=10)

    def form_status(self):
        """Dialog pengurus untuk memperbarui status dan catatan tindak lanjut."""
        l = self.terpilih()
        if not l:
            return
        win = self.dialog(f"Perbarui {l.id}", 430, 310)
        f = tk.Frame(win, bg=KRIM, padx=18, pady=14); f.pack(fill="both", expand=True)
        tk.Label(f, text=l.judul, bg=KRIM, fg=SOGAN, font=("Georgia", 12, "bold"),
                 wraplength=380).grid(columnspan=2, pady=(0, 10))
        st = ttk.Combobox(f, values=validasi.STATUS, state="readonly", width=30); st.set(l.status)
        cat = self.buat_teks(f, width=33, height=5); cat.insert("1.0", l.catatan)
        tk.Label(f, text="Status", bg=KRIM, fg=SOGAN, font=("Georgia", 10, "bold")).grid(row=1, column=0, sticky="e")
        st.grid(row=1, column=1, pady=6)
        tk.Label(f, text="Catatan", bg=KRIM, fg=SOGAN, font=("Georgia", 10, "bold")).grid(row=2, column=0, sticky="ne")
        cat.grid(row=2, column=1, pady=6)

        def simpan():
            try:
                self.service.ubah_status(l.id, st.get(), cat.get("1.0", "end"))
            except ValueError as e:
                messagebox.showerror("Gagal", str(e), parent=win); return
            win.destroy(); self.segarkan()
            self.toast(f"Status {l.id} diperbarui menjadi {st.get()}")
        TombolAdat(f, "Simpan", simpan, warna=HIJAU).grid(row=3, columnspan=2, pady=10)
