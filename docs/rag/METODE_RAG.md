# Metode RAG: Fase 1 Indexing

Peta metode, konsep, dan strategi di fase Indexing, per langkah. Tanda ★ berarti Tier A di rencana Day 1 (lab utama).

Alur: Dokumen → 1. Load & parse → 2. Chunking → 3. Enrichment → 4. Embed & simpan → Knowledge base.

## 1. Load & parse

Mengubah sumber mentah jadi teks bersih. Hasil akhirnya selalu objek `Document` dari `langchain-core` (`page_content` + `metadata`), apa pun sumbernya. Fokus training: 7 jenis sumber di bawah, plus SQL.

- **Teks biasa:** file `.txt` atau string, dibaca dengan `Path.read_text()` lalu dibungkus `Document`. Tidak ada struktur yang perlu dibaca.
- **PDF:** `PyMuPDF4LLMLoader` (paket `langchain-pymupdf4llm`) menghasilkan Markdown, jadi heading dan tabel terjaga. Teks polos (`pymupdf`, PyPDF, pdfplumber) cepat, tapi tabel dan layout kolom sering rusak.
- **Markdown:** dibaca apa adanya. Heading tetap ada untuk chunking struktur.
- **Website:** `requests` + BeautifulSoup. Perlu memilih elemen isi dan membuang menu, footer, dan iklan.
- **YouTube transcript:** `youtube-transcript-api`. Teks dari subtitle video, tanpa perlu unduh video. Hanya jalan kalau video punya transkrip.
- **PDF (OCR):** untuk PDF hasil scan, yang tidak punya lapisan teks. Halaman dirender jadi gambar lalu dibaca `RapidOCR`. Alternatif: Tesseract, PaddleOCR.
- **Vision (VLM):** halaman atau gambar dikirim ke model visi, dan model menulis isinya (teks, tabel, deskripsi diagram). Bagus untuk diagram dan tabel rumit, tapi paling lambat dan mahal. Dipanggil lewat chat model yang mendukung gambar (`ChatOpenAI`).
- **Data tabel (SQLite/SQL):** satu baris jadi satu `Document`: teks kalimat untuk dicari, nilai asli di metadata untuk filter.

Catatan: loader siap pakai LangChain (`TextLoader`, `WebBaseLoader`, `YoutubeLoader`, `SQLDatabaseLoader`, `PyMuPDFLoader`) ada di `langchain-community`, yang sudah sunset dan tidak disarankan lagi. Karena itu training hanya memakai `Document`-nya, dan `PyMuPDF4LLMLoader` yang paketnya mandiri.

Di luar itu ada parser sadar layout seperti Docling, Unstructured, LlamaParse, dan Marker. Mereka mengenali heading, tabel, dan daftar. Bisa dicoba kalau parser di atas kurang.

Di dokumen manual servis, kegagalan paling sering ada di langkah ini, bukan di retrieval.

## 2. Chunking ★

Memotong dokumen jadi bagian kecil. Contoh kode memakai text splitter dari `langchain-text-splitters`.

- **Fixed-size:** potong per N karakter atau token, dengan overlap. Paling sederhana. Di LangChain: `CharacterTextSplitter` dengan `separator=""`.
- **Recursive:** potong berdasarkan pemisah paragraf, lalu kalimat, lalu kata, supaya tidak memotong di tengah. Di LangChain: `RecursiveCharacterTextSplitter`.
- **Berdasarkan struktur:** potong per heading atau bab (dari Markdown atau HTML). Hasilnya paling koheren. Di LangChain: `MarkdownHeaderTextSplitter`, jalur heading masuk ke metadata.
- **Semantic chunking:** potong di titik topik berubah, dideteksi dari jarak embedding antar kalimat. Lebih mahal, dan hasilnya tidak selalu lebih baik.
- **Parent-child:** cari di potongan kecil (child), tapi serahkan potongan besar (parent) ke LLM. Presisi pencarian dan kelengkapan konteks sama-sama dapat. Di contoh: dua tingkat `MarkdownHeaderTextSplitter` (bab jadi parent, sub-bab jadi child), dihubungkan lewat `parent_id`.
- **Sentence window:** mirip parent-child, tapi konteksnya "N kalimat di sekitar".

Splitter LangChain tidak mengulang judul kolom tabel saat memecah tabel panjang. Itu ditulis sendiri di contoh (`split_table`).

## 3. Enrichment ★

Menambah informasi ke chunk sebelum diindeks.

- **Contextual retrieval:** LLM menulis 1-2 kalimat konteks per chunk ("potongan ini dari bab rem, Honda Vario...") lalu ditempel di depannya. Menyelesaikan masalah chunk yang kehilangan konteks.
- **Metadata:** judul, bab, nomor halaman, tipe dokumen, tanggal, model motor, hak akses. Dipakai untuk filtering saat query.
- **Ringkasan dan pertanyaan hipotetis:** per chunk dibuat ringkasan atau pertanyaan yang bisa dijawabnya, lalu itu yang diindeks.
- **RAPTOR:** chunk diringkas bertingkat jadi pohon ringkasan (konsep saja).
- **Ekstraksi entitas dan relasi:** dasar GraphRAG dan LightRAG (demo saja).

## 4. Embed & simpan ★

Membuat struktur data yang cepat dicari.

- **Dense embedding (vektor):** pilihan modelnya penting, terutama untuk bahasa Indonesia (bge-m3, multilingual-e5).
- **Sparse/leksikal (BM25):** indeks kata. Unggul untuk kode part dan nomor model. Perlu tokenisasi dan stemming bahasa Indonesia.
- **Multi-vector (ColBERT):** satu vektor per token (konsep saja).
- **Graph index:** simpan entitas dan relasi (GraphRAG).
- **Pilihan vector DB dan index:** HNSW, IVF, kuantisasi vektor. Ini soal skala dan kecepatan, bukan kualitas jawaban.
