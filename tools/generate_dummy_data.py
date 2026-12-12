"""Bikin data dummy untuk latihan RAG.

Semua data FIKTIF: perusahaan, merek, model, harga, dan dealer tidak mewakili pihak nyata.

Hasil ditulis ke ../knowledge-docs (data mentah, jangan diubah):
  - motors.db         SQLite: tabel motors (120 baris) dan dealers (110 baris)
  - 01_*.pdf ... 08_*.pdf   informasi perusahaan, dipecah per topik. Angkanya diambil dari motors.db

Jalankan dari root project:
  uv run --with reportlab python tools/generate_dummy_data.py
Kalau knowledge-docs sudah terisi, script berhenti. Tambah --force untuk menimpa.
"""
import os
import stat
import sys
import random
import sqlite3
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (BaseDocTemplate, Frame, PageBreak, PageTemplate,
                                Paragraph, Spacer, Table, TableStyle)

OUT = Path(__file__).parent.parent / "knowledge-docs"
DB_PATH = OUT / "motors.db"
rnd = random.Random(42)  # seed tetap supaya hasil selalu sama

COMPANY = "PT Cakra Wahana Motor"
BRANDS = ["Garuda", "Surya", "Banyu", "Kencana"]

# ---------------------------------------------------------------- motors
STEMS = {
    "Matic": ["Lintas", "Kirana", "Cendana", "Pesona", "Samudra", "Nawasena", "Dharma", "Arunika", "Mentari", "Rimba"],
    "Bebek": ["Tangkas", "Satria", "Bayu", "Wibawa", "Gesit", "Handal", "Perkasa"],
    "Sport": ["Rajawali", "Arjuna", "Halilintar", "Cakrawala", "Mahesa", "Bhaskara", "Petir"],
    "Trail": ["Jelajah", "Elang", "Tualang"],
    "Cruiser": ["Gagah", "Kharisma", "Wirasena"],
}
CC = {"Matic": [110, 125, 150, 160], "Bebek": [110, 115, 125], "Sport": [150, 155, 250, 250, 400],
      "Trail": [150, 150, 250], "Cruiser": [250, 400]}
# harga dasar (juta rupiah) per kategori, naik mengikuti cc
BASE = {"Matic": 14, "Bebek": 13, "Sport": 22, "Trail": 24, "Cruiser": 35}
PER_CC = {"Matic": 0.08, "Bebek": 0.06, "Sport": 0.12, "Trail": 0.14, "Cruiser": 0.16}
VARIANTS = ["", " CBS", " ABS", " Deluxe", " Special Edition"]
MIX = {"Matic": 10, "Bebek": 7, "Sport": 7, "Trail": 3, "Cruiser": 3}  # per merek = 30


def make_motors():
    rows, seen = [], set()
    for brand in BRANDS:
        for kat, n in MIX.items():
            made = 0
            while made < n:
                cc = rnd.choice(CC[kat])
                stem = rnd.choice(STEMS[kat])
                jenis = f"{brand} {stem} {cc}{rnd.choice(VARIANTS)}"
                if jenis in seen:
                    continue
                seen.add(jenis)
                harga = (BASE[kat] + cc * PER_CC[kat]) * rnd.uniform(0.9, 1.15) * 1_000_000
                rows.append((kat, brand, jenis, int(round(harga, -5)), cc))
                made += 1
    rnd.shuffle(rows)
    return rows


# --------------------------------------------------------------- dealers
CITIES = {
    "Jawa Timur": ["Surabaya", "Malang", "Sidoarjo", "Gresik", "Kediri", "Jember", "Banyuwangi", "Madiun", "Mojokerto", "Pasuruan", "Probolinggo", "Blitar"],
    "Jawa Tengah": ["Semarang", "Solo", "Magelang", "Tegal", "Pekalongan"],
    "Jawa Barat": ["Bandung", "Bekasi", "Bogor", "Depok", "Cirebon"],
    "DKI Jakarta": ["Jakarta Selatan", "Jakarta Timur", "Jakarta Barat", "Jakarta Utara"],
    "Banten": ["Tangerang", "Serang", "Cilegon"],
    "Bali": ["Denpasar", "Badung", "Gianyar"],
    "DI Yogyakarta": ["Yogyakarta", "Sleman", "Bantul"],
    "Sumatera Utara": ["Medan", "Binjai"],
    "Sumatera Selatan": ["Palembang"],
    "Kalimantan Timur": ["Balikpapan", "Samarinda"],
    "Sulawesi Selatan": ["Makassar"],
    "Nusa Tenggara Barat": ["Mataram"],
}
# bobot: Jawa Timur paling banyak
WEIGHT = {"Jawa Timur": 45, "Jawa Tengah": 10, "Jawa Barat": 12, "DKI Jakarta": 8, "Banten": 6, "Bali": 6,
          "DI Yogyakarta": 5, "Sumatera Utara": 4, "Sumatera Selatan": 3, "Kalimantan Timur": 4,
          "Sulawesi Selatan": 3, "Nusa Tenggara Barat": 2}
W1 = ["Mitra", "Karya", "Sinar", "Bintang", "Putra", "Jaya", "Maju", "Sentosa", "Harapan", "Utama", "Prima", "Cipta", "Mulia", "Sejahtera", "Abadi"]
W2 = ["Wahana", "Roda", "Mandiri", "Lancar", "Makmur", "Santosa", "Gemilang", "Agung", "Nusantara", "Perkasa", "Anugerah", "Baru"]
STREETS = ["Jl. Ahmad Yani", "Jl. Diponegoro", "Jl. Gajah Mada", "Jl. Pahlawan", "Jl. Raya Darmo", "Jl. Sudirman",
           "Jl. Veteran", "Jl. Merdeka", "Jl. Basuki Rahmat", "Jl. Pemuda", "Jl. Gatot Subroto", "Jl. Imam Bonjol",
           "Jl. Kartini", "Jl. Hayam Wuruk", "Jl. Juanda", "Jl. Mayjen Sungkono", "Jl. Raya Industri", "Jl. Teuku Umar"]


def make_dealers(n=110):
    provs = list(WEIGHT)
    rows, seen = [], set()
    while len(rows) < n:
        prov = rnd.choices(provs, weights=[WEIGHT[p] for p in provs])[0]
        kota = rnd.choice(CITIES[prov])
        nama = f"{rnd.choice(['PT', 'PT', 'CV'])} {rnd.choice(W1)} {rnd.choice(W2)} Motor"
        if nama in seen:
            continue
        seen.add(nama)
        alamat = f"{rnd.choice(STREETS)} No. {rnd.randint(1, 250)}"
        rows.append((nama, alamat, kota, prov))
    rows.sort(key=lambda r: (r[3], r[2], r[0]))
    return rows


def build_db():
    DB_PATH.unlink(missing_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.executescript("""
        CREATE TABLE motors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kategori TEXT NOT NULL,
            merk TEXT NOT NULL,
            jenis TEXT NOT NULL,
            harga INTEGER NOT NULL,          -- rupiah
            volume_mesin_cc INTEGER NOT NULL
        );
        CREATE TABLE dealers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nama_perusahaan TEXT NOT NULL,
            alamat TEXT NOT NULL,
            kota TEXT NOT NULL,
            provinsi TEXT NOT NULL
        );
    """)
    con.executemany("INSERT INTO motors (kategori, merk, jenis, harga, volume_mesin_cc) VALUES (?,?,?,?,?)", make_motors())
    con.executemany("INSERT INTO dealers (nama_perusahaan, alamat, kota, provinsi) VALUES (?,?,?,?)", make_dealers())
    con.commit()
    return con


# ------------------------------------------------------------------- pdf
def rp(x):
    return "Rp " + f"{int(x):,}".replace(",", ".")


ss = getSampleStyleSheet()
BODY = ParagraphStyle("body", parent=ss["BodyText"], fontSize=10.5, leading=15, spaceAfter=6)
H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontSize=18, spaceBefore=6, spaceAfter=10)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=13, spaceBefore=10, spaceAfter=6)
TITLE = ParagraphStyle("title", parent=ss["Title"], fontSize=28, leading=34, alignment=0)
SUB = ParagraphStyle("sub", parent=BODY, fontSize=13, textColor=colors.HexColor("#555555"))
CELL = ParagraphStyle("cell", parent=BODY, fontSize=9.5, leading=12, spaceAfter=0)


class Doc(BaseDocTemplate):
    def __init__(self, path, title):
        super().__init__(path, pagesize=A4, leftMargin=2.2 * cm, rightMargin=2.2 * cm,
                         topMargin=2.2 * cm, bottomMargin=2.2 * cm,
                         title=title, author=COMPANY)
        frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="f")
        self.addPageTemplates([PageTemplate(id="p", frames=[frame], onPage=self.footer)])

    @staticmethod
    def footer(canv, doc):
        canv.setFont("Helvetica", 8.5)
        canv.setFillColor(colors.HexColor("#666666"))
        canv.drawString(2.2 * cm, 1.2 * cm, f"{COMPANY} - {doc.title} (data fiktif untuk pelatihan)")
        canv.drawRightString(A4[0] - 2.2 * cm, 1.2 * cm, f"Halaman {doc.page}")

    def afterFlowable(self, fl):
        # daftar isi/bookmark PDF dari heading
        if isinstance(fl, Paragraph) and fl.style.name in ("h1", "h2"):
            level = 0 if fl.style.name == "h1" else 1
            key = f"h{self.seq.nextf('bm')}"
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(fl.getPlainText(), key, level=level, closed=False)


def tbl(data, widths, header=True):
    rows = [[Paragraph(str(c), CELL) for c in r] for r in data]
    t = Table(rows, colWidths=[w * cm for w in widths], repeatRows=1 if header else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#999999")),
          ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    if header:
        st.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eeeeee")))
    t.setStyle(TableStyle(st))
    return t


def bullets(items):
    return [Paragraph(f"&bull; {i}", BODY) for i in items]


class Split:
    """Penanda awal satu file PDF."""
    def __init__(self, name, title):
        self.name, self.title = name, title


def build_pdf(con):
    q = lambda sql: con.execute(sql).fetchall()
    n_motor = q("SELECT COUNT(*) FROM motors")[0][0]
    n_dealer = q("SELECT COUNT(*) FROM dealers")[0][0]
    n_prov = q("SELECT COUNT(DISTINCT provinsi) FROM dealers")[0][0]
    n_kota = q("SELECT COUNT(DISTINCT kota) FROM dealers")[0][0]
    kategori = q("SELECT kategori, COUNT(*), MIN(harga), MAX(harga), MIN(volume_mesin_cc), MAX(volume_mesin_cc) "
                 "FROM motors GROUP BY kategori ORDER BY MIN(harga)")
    per_prov = q("SELECT provinsi, COUNT(*) FROM dealers GROUP BY provinsi ORDER BY COUNT(*) DESC, provinsi")
    jatim = q("SELECT COUNT(*) FROM dealers WHERE provinsi='Jawa Timur'")[0][0]
    jatim_kota = q("SELECT COUNT(DISTINCT kota) FROM dealers WHERE provinsi='Jawa Timur'")[0][0]

    s = []
    s.append(Split("01_profil_perusahaan", "Profil Perusahaan"))
    # --- 1 tentang
    s += [Paragraph("Tentang Perusahaan", H1),
          Paragraph(f"{COMPANY} (CWM) adalah perusahaan distribusi dan penjualan sepeda motor yang berkantor pusat "
                    f"di Surabaya, Jawa Timur. CWM berdiri pada 14 Maret 2004 dan saat ini mengelola {n_dealer} dealer "
                    f"resmi di {n_prov} provinsi dan {n_kota} kota. Perusahaan memasarkan {n_motor} varian motor dari "
                    f"empat merek: {', '.join(BRANDS)}.", BODY),
          Paragraph("Ringkasan singkat", H2),
          tbl([["Item", "Keterangan"],
               ["Nama resmi", COMPANY],
               ["Tahun berdiri", "2004"],
               ["Kantor pusat", "Jl. Raya Darmo No. 88, Surabaya, Jawa Timur"],
               ["Jumlah karyawan", "1.850 orang"],
               ["Jumlah dealer", f"{n_dealer} dealer di {n_prov} provinsi"],
               ["Merek yang didistribusikan", ", ".join(BRANDS)],
               ["Jumlah varian produk", f"{n_motor} varian"]], [5, 11]),
          Paragraph("Sejarah", H2),
          tbl([["Tahun", "Peristiwa"],
               ["2004", "CWM berdiri dengan satu dealer di Surabaya dan menjual merek Garuda."],
               ["2008", "Membuka 10 dealer di Jawa Timur dan menambah merek Surya."],
               ["2012", "Ekspansi ke Jawa Tengah, Jawa Barat, dan Bali. Layanan servis berkala keliling dimulai."],
               ["2016", "Merek Banyu bergabung. Pusat pelatihan mekanik pertama dibuka di Malang."],
               ["2019", "Merek Kencana bergabung. Jumlah dealer melewati 70 outlet."],
               ["2022", "Layanan pemesanan servis lewat aplikasi seluler diluncurkan."],
               ["2024", f"Mencapai {n_dealer} dealer di {n_prov} provinsi."]], [2.5, 13.5]),
          PageBreak()]

    s.append(Split("02_visi_misi_struktur_organisasi", "Visi, Misi, dan Struktur Organisasi"))
    # --- 2 visi misi
    s += [Paragraph("Visi, Misi, dan Nilai", H1),
          Paragraph("Visi", H2),
          Paragraph("Menjadi mitra mobilitas yang paling dipercaya pelanggan di Indonesia.", BODY),
          Paragraph("Misi", H2)]
    s += bullets(["Menyediakan sepeda motor yang aman, terjangkau, dan sesuai kebutuhan harian pelanggan.",
                  "Memberikan layanan purna jual yang cepat dan transparan di seluruh jaringan dealer.",
                  "Mengembangkan mekanik dan tenaga penjualan lewat pelatihan berkelanjutan.",
                  "Menjaga hubungan jangka panjang dengan dealer, pemasok, dan komunitas."])
    s += [Paragraph("Nilai perusahaan", H2),
          tbl([["Nilai", "Penjelasan"],
               ["Jujur", "Harga, biaya servis, dan syarat garansi dijelaskan di awal tanpa biaya tersembunyi."],
               ["Cepat", "Target waktu servis ringan maksimal 60 menit dan servis berkala maksimal 120 menit."],
               ["Peduli", "Keluhan pelanggan ditanggapi paling lambat 1 x 24 jam kerja."],
               ["Tumbuh bersama", "Dealer dan mekanik mendapat pelatihan minimal dua kali setahun."]], [3.5, 12.5]),
          Paragraph("Struktur organisasi", H2),
          tbl([["Jabatan", "Nama", "Tanggung jawab"],
               ["Direktur Utama", "Hendra Wijaksana", "Arah strategi dan hubungan dengan prinsipal merek"],
               ["Direktur Penjualan", "Ratna Kusumawati", "Target penjualan dan jaringan dealer"],
               ["Direktur Purna Jual", "Bambang Prasetyo", "Servis, suku cadang, dan garansi"],
               ["Direktur Keuangan", "Maya Anggraini", "Keuangan, pembiayaan, dan audit"],
               ["Kepala IT", "Dimas Aryanto", "Sistem dealer, aplikasi pelanggan, dan data"]], [4, 4.5, 7.5]),
          PageBreak()]

    s.append(Split("03_katalog_produk", "Katalog Produk"))
    # --- 3 produk
    s += [Paragraph("Produk", H1),
          Paragraph(f"CWM memasarkan {n_motor} varian motor dalam {len(kategori)} kategori. Daftar lengkap tiap varian "
                    "(merek, jenis, harga, dan volume mesin) tersimpan di basis data produk dan tidak dicetak ulang "
                    "di dokumen ini.", BODY),
          Paragraph("Ringkasan kategori", H2),
          tbl([["Kategori", "Jumlah varian", "Kisaran harga", "Volume mesin"]] +
              [[k, c, f"{rp(lo)} - {rp(hi)}", f"{cl} - {ch} cc"] for k, c, lo, hi, cl, ch in kategori],
              [3, 3, 6.5, 3.5]),
          Spacer(1, 0.3 * cm),
          Paragraph("Karakter tiap kategori", H2)]
    s += bullets(["<b>Matic:</b> mudah dikendarai, cocok untuk perjalanan harian di dalam kota.",
                  "<b>Bebek:</b> irit bahan bakar dan perawatannya sederhana, cocok untuk usaha dan jarak menengah.",
                  "<b>Sport:</b> performa lebih tinggi untuk pengendara yang menyukai akselerasi.",
                  "<b>Trail:</b> suspensi tinggi untuk jalan rusak dan medan campuran.",
                  "<b>Cruiser:</b> posisi duduk santai dan mesin bertenaga untuk perjalanan jauh."])
    s += [Paragraph("Catatan harga", H2),
          Paragraph("Harga yang tertera adalah harga on the road wilayah Surabaya dan dapat berbeda di kota lain. "
                    "Harga dapat berubah tanpa pemberitahuan. Promo tidak dapat digabung kecuali disebutkan "
                    "lain di materi promosi.", BODY),
          PageBreak()]

    s.append(Split("04_layanan_purna_jual", "Layanan Purna Jual"))
    # --- 4 purna jual
    s += [Paragraph("Layanan Purna Jual", H1),
          Paragraph("Servis berkala", H2),
          Paragraph("Servis berkala dilakukan berdasarkan jarak tempuh atau waktu, mana yang tercapai lebih dulu. "
                    "Pelanggan membawa buku servis setiap kunjungan.", BODY),
          tbl([["Servis ke", "Jarak tempuh", "Atau waktu", "Pekerjaan utama"],
               ["1", "1.000 km", "1 bulan", "Ganti oli mesin, periksa baut dan kelistrikan, gratis jasa"],
               ["2", "4.000 km", "4 bulan", "Ganti oli mesin, bersihkan filter udara, periksa rem"],
               ["3", "8.000 km", "8 bulan", "Ganti oli mesin dan oli gardan (matic), periksa kampas rem, setel rantai/V-belt"],
               ["4", "12.000 km", "12 bulan", "Ganti busi, ganti oli mesin, periksa suspensi dan kampas rem"],
               ["5", "16.000 km", "16 bulan", "Ganti filter udara, ganti oli mesin, setel klep"],
               ["6", "20.000 km", "20 bulan", "Ganti V-belt (matic) atau rantai (bebek dan sport), ganti kampas rem bila perlu"]],
              [2, 3, 2.5, 8.5]),
          Spacer(1, 0.3 * cm),
          Paragraph("Pemakaian berat seperti macet setiap hari atau sering membawa beban dianjurkan mempercepat "
                    "penggantian oli menjadi tiap 3.000 km.", BODY),
          Paragraph("Daftar suku cadang yang sering diganti", H2),
          tbl([["Kode part", "Nama part", "Dipakai untuk", "Harga"],
               ["OLI-CW-1030-08", "Oli mesin CW Prima 10W-30, 0,8 L", "Matic dan Bebek", rp(58000)],
               ["OLI-CW-1040-10", "Oli mesin CW Sport 10W-40, 1,0 L", "Sport, Trail, Cruiser", rp(96000)],
               ["OLI-GD-80-12", "Oli gardan CW 80W, 120 ml", "Matic", rp(21000)],
               ["BSI-CW-CR7", "Busi standar CR7", "Matic dan Bebek", rp(32000)],
               ["BSI-CW-CR8", "Busi standar CR8", "Sport dan Trail", rp(38000)],
               ["KMP-RM-D01", "Kampas rem depan (cakram)", "Semua kategori", rp(74000)],
               ["KMP-RM-B02", "Kampas rem belakang (tromol)", "Matic dan Bebek", rp(52000)],
               ["FLT-UD-A11", "Filter udara standar", "Matic dan Bebek", rp(45000)],
               ["VBL-MT-125", "V-belt set 110-125 cc", "Matic", rp(165000)],
               ["VBL-MT-160", "V-belt set 150-160 cc", "Matic", rp(210000)]],
              [3.2, 6, 3.8, 3]),
          PageBreak()]

    s.append(Split("05_garansi", "Garansi"))
    # --- 5 garansi
    s += [Paragraph("Garansi", H1),
          Paragraph("Masa garansi", H2),
          tbl([["Komponen", "Masa garansi"],
               ["Mesin dan transmisi", "3 tahun atau 30.000 km"],
               ["Rangka dan swingarm", "5 tahun atau 50.000 km"],
               ["Kelistrikan (CDI, kiprok, dinamo starter)", "2 tahun atau 20.000 km"],
               ["Aki dan busi", "6 bulan"],
               ["Cat dan stiker", "1 tahun"]], [9, 7]),
          Paragraph("Syarat berlakunya garansi", H2)]
    s += bullets(["Kendaraan dirawat sesuai jadwal servis berkala di dealer resmi CWM.",
                  "Buku servis terisi dan cap dealer tersedia untuk tiap servis.",
                  "Kerusakan bukan akibat kecelakaan, banjir, modifikasi mesin, atau pemakaian balap.",
                  "Memakai suku cadang dan oli yang direkomendasikan CWM.",
                  "Klaim diajukan paling lambat 14 hari setelah kerusakan diketahui."])
    s += [Paragraph("Cara mengajukan klaim", H2)]
    s += bullets(["Bawa kendaraan dan buku servis ke dealer resmi terdekat.",
                  "Petugas memeriksa kendaraan dan mencatat kerusakan dalam waktu 1 hari kerja.",
                  "Bila klaim disetujui, perbaikan selesai paling lama 7 hari kerja setelah suku cadang tersedia.",
                  "Bila klaim ditolak, dealer memberi alasan tertulis dan pelanggan dapat banding ke kantor pusat."])
    s += [PageBreak()]

    s.append(Split("06_pembelian_dan_pembiayaan", "Pembelian dan Pembiayaan"))
    # --- 6 pembelian
    s += [Paragraph("Pembelian dan Pembiayaan", H1),
          Paragraph("Metode pembayaran", H2)]
    s += bullets(["Tunai: pembayaran penuh di dealer, motor dapat dibawa setelah administrasi selesai.",
                  "Kredit: melalui perusahaan pembiayaan mitra CWM.",
                  "Tukar tambah: motor lama dihargai sesuai kondisi dan dikurangkan dari harga motor baru."])
    s += [Paragraph("Ketentuan kredit", H2),
          tbl([["Kategori", "Uang muka minimal", "Tenor tersedia"],
               ["Matic dan Bebek", "15% dari harga", "12, 18, 24, 30, 36 bulan"],
               ["Sport dan Trail", "20% dari harga", "12, 24, 36 bulan"],
               ["Cruiser", "25% dari harga", "12, 24, 36 bulan"]], [5, 5, 6]),
          Spacer(1, 0.3 * cm),
          Paragraph("Dokumen yang diperlukan", H2)]
    s += bullets(["KTP pemohon dan pasangan (bila menikah).", "Kartu keluarga.",
                  "Slip gaji tiga bulan terakhir atau rekening koran untuk wiraswasta.",
                  "NPWP untuk pembelian di atas Rp 50.000.000."])
    s += [Paragraph("Biaya lain", H2),
          Paragraph("Harga belum termasuk biaya pengurusan STNK dan BPKB yang besarnya berbeda tiap provinsi. "
                    "Biaya administrasi kredit ditetapkan oleh perusahaan pembiayaan.", BODY),
          PageBreak()]

    s.append(Split("07_jaringan_dealer", "Jaringan Dealer"))
    # --- 7 dealer
    s += [Paragraph("Jaringan Dealer", H1),
          Paragraph(f"CWM memiliki {n_dealer} dealer resmi yang tersebar di {n_prov} provinsi. Jawa Timur adalah "
                    f"wilayah dengan dealer terbanyak, yaitu {jatim} dealer di {jatim_kota} kota. Daftar lengkap "
                    "nama dealer, alamat, kota, dan provinsi tersimpan di basis data dealer.", BODY),
          tbl([["Provinsi", "Jumlah dealer"]] + [[p, c] for p, c in per_prov], [9, 4]),
          Spacer(1, 0.3 * cm),
          Paragraph("Setiap dealer menyediakan tiga layanan (3S): penjualan (sales), servis (service), dan suku cadang "
                    "(spare part). Klaim garansi rangka dan mesin dilayani di semua dealer.", BODY),
          PageBreak()]

    s.append(Split("08_faq_dan_kontak", "FAQ dan Kontak"))
    # --- 8 faq
    faq = [("Berapa lama servis berkala biasanya?", "Servis ringan sekitar 60 menit dan servis berkala sekitar 120 menit. Pemesanan lewat aplikasi mempersingkat antrean."),
           ("Apakah servis pertama gratis?", "Servis pertama pada 1.000 km gratis jasa. Pelanggan hanya membayar oli dan suku cadang yang diganti."),
           ("Oli apa yang direkomendasikan untuk motor matic?", "Gunakan oli CW Prima 10W-30 (kode part OLI-CW-1030-08) dengan volume 0,8 liter untuk penggantian berkala."),
           ("Apakah garansi tetap berlaku bila servis di bengkel umum?", "Tidak. Garansi hanya berlaku bila servis berkala dilakukan di dealer resmi CWM dan tercatat di buku servis."),
           ("Bagaimana bila buku servis hilang?", "Hubungi dealer tempat pembelian. Dealer dapat menerbitkan buku pengganti dengan riwayat servis dari sistem, dengan biaya administrasi Rp 25.000."),
           ("Bisakah membeli motor dari dealer di luar kota?", "Bisa. Harga mengikuti daftar wilayah dealer tersebut, dan pengurusan STNK dilakukan sesuai domisili pembeli."),
           ("Kapan sebaiknya mengganti V-belt?", "Setiap 20.000 km atau bila terdengar bunyi kasar dan tarikan terasa berat.")]
    s += [Paragraph("Pertanyaan yang Sering Diajukan", H1)]
    for qn, an in faq:
        s += [Paragraph(f"<b>{qn}</b>", BODY), Paragraph(an, BODY)]

    # --- 9 kontak
    s += [Paragraph("Kontak", H1),
          tbl([["Layanan", "Kontak", "Jam layanan"],
               ["Pusat layanan pelanggan", "0800-1-555-010 (bebas pulsa)", "Senin - Sabtu, 07.00 - 20.00 WIB"],
               ["Klaim garansi", "garansi@cakrawahana.example", "Senin - Jumat, 08.00 - 16.00 WIB"],
               ["Informasi dealer dan pembelian", "info@cakrawahana.example", "Senin - Sabtu, 08.00 - 17.00 WIB"],
               ["Kantor pusat", "Jl. Raya Darmo No. 88, Surabaya", "Senin - Jumat, 08.00 - 16.00 WIB"]],
              [5, 6, 5])]

    # bagi daftar flowable per penanda, satu PDF per bagian
    docs, cur = [], None
    for f in s:
        if isinstance(f, Split):
            cur = (f, [])
            docs.append(cur)
        elif not isinstance(f, PageBreak):
            cur[1].append(f)
    for sp, flow in docs:
        Doc(str(OUT / f"{sp.name}.pdf"), sp.title).build(flow)
        print("  pdf:", sp.name + ".pdf")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    existing = [p for p in OUT.iterdir() if p.suffix in (".pdf", ".db")]
    if existing and "--force" not in sys.argv:
        sys.exit(f"{OUT} sudah berisi {len(existing)} file. Data mentah tidak boleh berubah. Pakai --force untuk menimpa.")
    for p in existing:
        os.chmod(p, stat.S_IWRITE)  # read-only di Windows menghalangi hapus/timpa
    con = build_db()
    for t in ("motors", "dealers"):
        print(t, con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0], "baris")
    build_pdf(con)
    con.close()
    # tandai read-only supaya tidak berubah tanpa sengaja
    for p in OUT.iterdir():
        if p.suffix in (".pdf", ".db"):
            os.chmod(p, stat.S_IREAD)
    print("selesai:", OUT)
