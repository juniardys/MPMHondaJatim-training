# MPM Honda Jatim — AI Training

Materi corporate training **Advanced AI Engineering** (Perfect10) untuk tim AI MPM Honda Jatim. Owner/trainer: Juniardy (Software Engineer, 10 thn, pernah bangun Kolfly: cuma vector embedding). Dikerjakan per hari (`day1/`, `day2/`, `day3/`).

## Training

- Jadwal: Senin-Rabu **14-16 Des 2026**, Surabaya, 08:00-17:00. Alur tiap hari: Fundamental Knowledge, Practice, Blueprint Finalization.
- Trainer teknis cuma Juniardy untuk ketiga hari. Rekan pendamping non-teknis (timekeeper, logistik, pre/post test, parking lot). Paket ada bonus 2x diskusi online.
- Ekspektasi MPM (inti: "cara terbaik bikin agentic"):
  - **Day 1 (RAG):** metode selain vector embedding; mana yang lebih baik untuk diterapkan.
  - **Day 2 (Agentic):** LangChain vs LangGraph yang lebih efektif, dan opsi di luar framework itu. Draft PDF awalnya "Agentic AI Beyond LangGraph".
  - **Day 3 (LLM):** mereka sudah pakai Qwen & Gemma di vLLM production, tapi learning by doing; mau tahu mana tepat untuk kasus apa. Draft PDF awalnya "Open-Source LLM in Production".
- Stack MPM sekarang: RAG vector embedding, agent LangChain + LangGraph, vLLM (Qwen, Gemma).
- Pendekatan yang disepakati: **ukur dulu, baru pilih**. Satu eval set (golden set 30-50 Q&A dokumen Indonesia) dipakai ulang lintas 3 hari. Jawaban "mana lebih baik" berupa diagnosis gejala ke metode, bukan peringkat.
- Prioritas Day 1: Tier A (lab utama) eval RAG, chunking struktur/parent-child, hybrid BM25+vektor+RRF, reranker, contextual retrieval + query rewriting. Tier B (demo) metadata filtering, GraphRAG, agentic RAG. Tier C (konsep) RAPTOR, ColBERT.
- Satu lab utama per hari yang sudah dijalankan sendiri; sisanya live demo. Checkpoint repo wajib supaya peserta yang macet bisa lompat.
- Catatan: LangChain terbaru berjalan di atas runtime LangGraph (dari ingatan, **verifikasi di docs** sebelum diucapkan). Day 3 jangan ajari serving dasar; fokus metodologi pilih model per use case (tool-calling, structured output, kuantisasi, concurrency).
- Sumber konteks: `C:\Users\junia\Downloads\session_history.json`.

Materi RAG referensi (belajar satu per satu: chunking, BM25, hybrid+RRF, reranker, ColBERT, RAPTOR, GraphRAG, agentic RAG, dll) ada di sibling repo lab `D:\Workshop\experiments\training-labs`:
- `docs/learn/*.html` — penjelasan visual per metode RAG (`index.html` = daftar, gambar di `img/`)
- `rag-experiments/` — Python + uv, kode contoh RAG
- `langchain-fullstack/` — boilerplate Bun workspace: `apps/backend` (Hono) + `apps/web` (Next.js)

## Stack

- Python >=3.12, **uv** (`uv sync`, `uv run`). Jangan pakai pip langsung.
- Deps: `openai`, `gradio`, `dotenv`, `ipywidgets`, `pymupdf4llm`, `langchain-pymupdf4llm`, `langchain-text-splitters`, `langchain-openai`, `beautifulsoup4`, `requests`, `youtube-transcript-api`, `rapidocr`, `onnxruntime`. Dev: `ipykernel` (jangan dihapus, notebook VS Code butuh).
- **Jangan pakai `langchain-community`**: sudah sunset (repo diarsipkan Jun 2026), docs LangChain bilang jangan dipakai lagi. Format bersama = `Document` dari `langchain-core`; sumber dibaca dengan library dasar. Loader LangChain yang dipakai: `PyMuPDF4LLMLoader` saja (paket mandiri).
- Hati-hati `uv add/remove/sync`: menyamakan venv dengan `pyproject.toml` dan menghapus paket yang tidak tercatat, juga gagal kalau kernel Jupyter sedang jalan (file terkunci, venv jadi setengah rusak). Tutup kernel dulu.
- LLM via OpenAI-compatible API. Config di `.env` (git-ignored), template di `.env.example`:
  - `LLM_BASE_URL` (default Ollama lokal `http://localhost:11434/v1`)
  - `LLM_API_KEY`
- Pola load: `load_dotenv(override=True)` → `OpenAI(base_url=..., api_key=...)`

## Struktur

- `knowledge-docs/` — data mentah dummy (FIKTIF): 8 PDF per topik (profil, visi-misi & struktur organisasi, katalog produk, purna jual, garansi, pembiayaan, jaringan dealer, FAQ & kontak) + `motors.db` (SQLite: `motors` 120 baris, `dealers` 110 baris). **Read-only, jangan diubah.** Hasil olahan (parse, chunk, index) disimpan di folder kode masing-masing, bukan di sini.
- `tools/generate_dummy_data.py` — pembuat data di atas (`uv run --with reportlab python tools/generate_dummy_data.py`, tambah `--force` untuk menimpa).
- `docs/` — materi HTML (`index.html`, `rag/`: RAG_Flow, parsing, chunking, METODE_RAG.md = peta metode Indexing).
- `day1/examples/parsing/` — notebook Load & Parse, satu per sumber: 01 teks biasa, 02 PDF, 03 Markdown, 04 website, 05 YouTube, 06 PDF OCR, 07 vision (butuh model visi, isi `VISION_MODEL` di `.env`; belum teruji dengan model visi sungguhan), 08 SQLite. Data kecil di `day1/examples/parsing/data/`.
- `day1/examples/chunking/` — notebook chunking pakai `langchain-text-splitters` (01 fixed/recursive, 02 struktur `MarkdownHeaderTextSplitter`, 03 parent-child). Membaca PDF dari `knowledge-docs/` lewat `parsing.py` (`PyMuPDF4LLMLoader`, footer dibuang). Contoh di `docs/rag/chunking.html` harus selalu cocok dengan output notebook (data: `04_layanan_purna_jual.pdf`, `05_garansi.pdf`, size 260 / overlap 40).
- `day1/examples/enrichment/` — notebook enrichment (01 contextual, 02 metadata, 03 ringkasan/pertanyaan, 04 entitas-relasi); `helper.py` dipakai ulang.
- `day1/examples/embed/` — notebook embed & simpan: 01 dense + Chroma (`chroma_dense/`), 02 BM25 + Sastrawi (`bm25_index/`), 03 graf Neo4j (`NEO4J_*` di `.env`). `helper_embed.py` (model embedding `EMBED_MODEL`, default `bge-m3` di Ollama). Folder DB git-ignored. Teori: `docs/rag/embed.html`.
- Path folder: relatif sederhana dari folder notebook (`Path("../../../knowledge-docs")`), jalankan notebook dengan working dir = folder notebook.
- `day2/examples/langchain/` (01 tool, 02 agentic RAG, 03 memory, 04 structured output, 05 middleware, 06 streaming; `index_dense.py` membuat `chroma_dense/`, tracked di git) dan `day2/examples/langgraph/` (01 basic graph sampai 06 multi-agent). `day2/simple_*.ipynb` = warm-up.
- `day3/examples/` — eval model per use case lewat API OpenAI-compatible (tanpa GPU). Slot `LLM_*_EVAL_1..6` dan `LLM_*_JUDGE` di `.env`. Notebook: 01 golden set (68 soal, retrieval dihitung sekali), 02 run models, 03 tool calling, 04 structured output, 05 LLM judge (skor 0-2, dicek silang dengan kata kunci), 06 scorecard (laporan HTML dari `helper_report.py`, tersimpan di `results/scorecard.html`). `helper_eval.py`: `run_cached` memakai ulang hasil sukses dan berhenti kalau ada error (jangan hitung error sebagai jawaban salah). Hasil di `results/`. Teori dan hasil: `docs/llm/evaluasi-model.html`. Gateway punya budget; `ExceededBudget` (422) = berhenti, jangan diulang.
- `day1/01_simple_chat.ipynb` — chat sederhana pakai Gradio `ChatInterface` + OpenAI client
- `main.py` — placeholder, belum dipakai
- Notebook diberi nama `NN_topik.ipynb` di folder `dayN/`

## Konvensi

- Bahasa konten materi/notebook/komentar: **Bahasa Indonesia**. Nama kode/identifier tetap English.
- Notebook: satu cell markdown judul + penjelasan singkat, lalu cell kecil bertahap dengan komentar header (`# import library`, `# setup chat function`, dst). Simple, mudah diikuti peserta.
- Jangan commit `.env`; tambah key baru ke `.env.example`.
- Boleh bikin ilustrasi HTML untuk materi (taruh di `docs/`). Preferensi: diagram flowchart **kiri ke kanan**, bahasa mudah, rumus pakai gambar bukan teks. UI/visual simple hitam-putih, hindari AI slop (skill `/antislop`).

## Catatan

- `day1/01_simple_chat.ipynb` cuma warm-up (chat + streaming), bukan lab RAG utama.
- Folder ini baru punya sedikit commit; cek `git status` sebelum asumsi.
- Memory project lab lama (`~/.claude/projects/D--Workshop-experiments-training-labs/memory/`) kosong; konteks di atas diambil dari riwayat sesi.
