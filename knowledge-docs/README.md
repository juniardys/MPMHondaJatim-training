# knowledge-docs

Data mentah (dummy) untuk latihan RAG. **Jangan diubah, ditimpa, atau ditambah hasil olahan di sini.**

Hasil parsing, chunking, index, dan output lain disimpan di folder kode masing-masing (misal `day1/...`), bukan di sini.

Semua data fiktif. Perusahaan, merek, produk, harga, dan dealer tidak mewakili pihak nyata.

| File | Isi |
|---|---|
| `01_profil_perusahaan.pdf` | Tentang perusahaan, ringkasan, sejarah |
| `02_visi_misi_struktur_organisasi.pdf` | Visi, misi, nilai, struktur organisasi |
| `03_katalog_produk.pdf` | Ringkasan kategori dan harga produk |
| `04_layanan_purna_jual.pdf` | Jadwal servis berkala, daftar suku cadang |
| `05_garansi.pdf` | Masa garansi, syarat, cara klaim |
| `06_pembelian_dan_pembiayaan.pdf` | Metode bayar, ketentuan kredit, dokumen |
| `07_jaringan_dealer.pdf` | Ringkasan jumlah dealer per provinsi |
| `08_faq_dan_kontak.pdf` | Pertanyaan umum dan kontak |
| `motors.db` | SQLite: tabel `motors` (120 baris: kategori, merk, jenis, harga, volume_mesin_cc) dan `dealers` (110 baris: nama_perusahaan, alamat, kota, provinsi) |

File dibuat oleh `tools/generate_dummy_data.py` dan ditandai read-only.
