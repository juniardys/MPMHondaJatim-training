# Metode RAG

Peta metode, konsep, dan strategi RAG, per fase dan per langkah. Tanda ★ berarti Tier A di rencana Day 1 (lab utama).

- **Fase 1: Indexing** (offline): menyiapkan dokumen jadi knowledge base. Langkah 1 sampai 4.
- **Fase 2: Query** (online, tiap ada pertanyaan): mengambil data yang relevan lalu menjawab. Langkah 5 sampai 8.

# Fase 1: Indexing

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

# Fase 2: Query

Alur: Pertanyaan → 5. Query transform → 6. Retrieval → 7. Reranking → 8. Generation → Jawaban.

Contoh kode ada di `day1/examples/rag_generation/` (`01_indexing_dense.ipynb` untuk indeks, `02_generation.ipynb` untuk seluruh alur sampai chat Gradio). Alur di notebook memakai satu indeks saja: dense embedding di Chroma.

## 5. Query transform ★

Mengubah pertanyaan user sebelum dicari. Pertanyaan asli sering jelek untuk pencarian: terlalu singkat, bergantung pada percakapan sebelumnya, memakai bahasa sehari-hari, atau berisi beberapa pertanyaan sekaligus. Tiap teknik menambah satu panggilan LLM, jadi latensi naik.

- **Rewriting ★:** LLM menulis ulang pertanyaan lanjutan ("mesinnya berapa cc?") jadi pertanyaan lengkap yang berdiri sendiri, memakai riwayat chat. Hampir selalu dibutuhkan di chat multi-turn. Risiko: LLM kecil bisa menambah kata yang tidak ada.
- **Multi-query:** LLM membuat beberapa versi pertanyaan dengan kata berbeda, semuanya dicari, hasilnya digabung. Menolong saat kata user jauh dari kata di dokumen. Tidak menjamin tiap versi benar, dan tidak menggantikan rewriting.
- **HyDE (Hypothetical Document Embeddings):** LLM menulis jawaban karangan, lalu yang dicari adalah karangan itu, bukan pertanyaannya. Bentuknya mirip dokumen, jadi vektornya lebih dekat. Isi karangan boleh salah karena hanya dipakai untuk mencari. Bisa menyesatkan kalau topiknya tidak dikuasai LLM.
- **Decomposition:** pertanyaan majemuk dipecah jadi pertanyaan sederhana, tiap pertanyaan dicari sendiri. Satu vektor hanya bisa mewakili satu arah, jadi pertanyaan yang menanyakan banyak hal sekaligus butuh dipecah. Pertanyaan tunggal tidak berubah.
- **Step-back:** LLM membuat versi yang lebih umum dari pertanyaan, untuk mencari konsep di balik pertanyaan spesifik (konsep saja).
- **Routing dan self-query:** LLM memilih sumber mana yang dicari, atau mengekstrak filter metadata dari pertanyaan ("dealer di Surabaya" jadi filter kota). Terhubung ke metadata filtering di langkah 6.

Tidak ada teknik yang selalu menang. Query transform bisa memperbaiki satu pertanyaan dan merusak yang lain, jadi dipilih berdasarkan gejala dan diukur di golden set.

## 6. Retrieval ★

Mengambil chunk kandidat dari indeks. Ambil lebih banyak dari yang akan dipakai (misalnya 10 sampai 20), karena chunk yang benar sering ada di urutan 3 sampai 10 dan reranking di langkah berikutnya yang memilih.

- **Dense (vektor):** cari tetangga terdekat dari vektor pertanyaan. Kuat di makna dan parafrase, lemah di kode part dan nomor model. Dipakai di contoh kode.
- **Sparse (BM25):** kecocokan kata persis. Kuat di kode part dan istilah langka.
- **Hybrid + RRF ★:** dense dan BM25 dijalankan bersama, lalu peringkatnya digabung dengan Reciprocal Rank Fusion: tiap chunk dapat skor dari urutannya di tiap daftar, tanpa perlu menyamakan skala skor yang berbeda. Biasanya lebih baik dari salah satu saja.
- **Metadata filtering:** batasi pencarian dengan metadata (topik, kota, model motor, hak akses) sebelum atau saat mencari. Mengurangi kandidat yang salah sejak awal.
- **Parent-child retrieval:** cari di child (kecil, presisi), kirim parent (besar, lengkap) ke LLM. Pasangan dari chunking parent-child.
- **Graph retrieval (GraphRAG):** telusuri entitas dan relasi untuk pertanyaan yang butuh banyak lompatan (demo saja).
- **Multi-vector (ColBERT):** pencocokan per token (konsep saja).
- **Agentic RAG:** LLM memutuskan kapan dan apa yang dicari, dan bisa mencari berulang kalau hasil pertama kurang (demo saja).

## 7. Reranking ★

Mengurutkan ulang kandidat dari retrieval, lalu mengambil beberapa teratas (di diagram: top-5). Retrieval mengukur kemiripan vektor ("mirip"), reranker membaca pertanyaan dan satu chunk bersama-sama dan menilai apakah chunk itu menjawab. Lebih akurat tapi lebih mahal, jadi hanya dipakai pada kandidat yang sedikit.

- **Cross-encoder:** model khusus reranking, misalnya `bge-reranker-v2-m3` (multibahasa). Pilihan umum di produksi.
- **LLM sebagai reranker:** LLM menilai tiap chunk (misalnya 0 sampai 10) terhadap pertanyaan. Dipakai di contoh kode karena Ollama lokal tidak punya model reranker. Fleksibel, tapi satu panggilan LLM per kandidat, jadi lambat di CPU.
- **Reranker lewat API:** layanan reranking siap pakai (Cohere, Jina, dan lain-lain), tanpa perlu menjalankan model sendiri.

Reranking paling terasa saat chunk yang benar ada di urutan bawah. Kalau retrieval sudah menaruhnya di urutan 1, urutannya tidak berubah.

## 8. Generation

LLM menjawab dari konteks yang sudah dipilih, bukan dari ingatannya.

- **Prompt berbasis konteks:** konteks ditempel di prompt, dengan aturan jawab hanya dari konteks dan katakan tidak tahu kalau jawabannya tidak ada. Ini yang menekan halusinasi.
- **Sitasi:** tiap chunk diberi nomor, jawaban menyebut nomornya, dan daftar sumber ditampilkan di akhir. User bisa memeriksa asal jawaban.
- **Riwayat chat:** tetap dikirim sebagai `messages`, supaya kata seperti "mesinnya" dipahami.
- **Streaming:** jawaban ditampilkan bertahap. Di contoh kode lewat Gradio `ChatInterface`, struktur fungsi `chat(message, history)` sama dengan `day1/01_simple_chat.ipynb`.
- **Batas konteks:** makin banyak chunk, makin besar prompt. Chunk yang terlalu banyak atau tidak relevan bisa menurunkan kualitas jawaban, jadi jumlah chunk dan reranking ikut menentukan.
- **Koreksi sendiri (Self-RAG, CRAG):** LLM menilai sendiri apakah konteks cukup dan mencari lagi kalau tidak (konsep saja).

Retrieval dan generation dinilai terpisah, supaya tahu mana yang salah (lihat `RAG_Flow.html`).
