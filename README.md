# MPM Honda Jatim — AI Training

Materi corporate training **Advanced AI Engineering** untuk tim AI MPM Honda Jatim.
Dikerjakan per hari: `day1/` (RAG), `day2/` (Agentic), `day3/` (LLM).

Pendekatan: **ukur dulu, baru pilih**. Satu eval set dipakai ulang lintas 3 hari.

## Prasyarat

- Python 3.12 atau lebih baru (uv bisa mengunduhnya otomatis)
- [uv](https://docs.astral.sh/uv/) sebagai package manager. **Jangan pakai `pip` langsung.**
- [Ollama](https://ollama.com/) (opsional, untuk LLM dan embedding lokal) atau endpoint OpenAI-compatible lain
- VS Code dengan ekstensi Jupyter untuk menjalankan notebook

## 1. Install uv

Windows (PowerShell):

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

macOS / Linux:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Alternatif: `winget install --id=astral-sh.uv -e` (Windows) atau `brew install uv` (macOS).

Tutup lalu buka ulang terminal, kemudian cek:

```bash
uv --version
```

## 2. Clone repo

```bash
git clone <url-repo-ini>
cd MPMHondaJatim
```

## 3. Install packages

```bash
uv sync
```

Perintah ini membuat `.venv/`, memasang Python 3.12 bila belum ada, dan menginstal semua dependency dari `pyproject.toml` / `uv.lock` (termasuk `ipykernel` untuk notebook).

Menjalankan script tanpa mengaktifkan venv:

```bash
uv run python <file.py>
```

> **Hati-hati:** `uv sync`, `uv add`, dan `uv remove` menyamakan venv dengan `pyproject.toml` dan menghapus paket yang tidak tercatat. Perintah ini juga gagal kalau kernel Jupyter sedang jalan (file terkunci, venv bisa setengah rusak). **Tutup semua kernel/notebook dulu**, baru jalankan.

Menambah paket baru:

```bash
uv add <nama-paket>
```

## 4. Setup `.env`

Salin template, lalu isi:

```bash
cp .env.example .env
```

Windows PowerShell: `Copy-Item .env.example .env`

| Key | Fungsi | Default |
|---|---|---|
| `LLM_BASE_URL` | Endpoint OpenAI-compatible | `http://localhost:11434/v1` (Ollama lokal) |
| `LLM_API_KEY` | API key | `ollama` |
| `LLM_MODEL` | Model chat | `qwen3.5:4b` |
| `EMBED_MODEL` | Model embedding | `bge-m3` |
| `VISION_BASE_URL`, `VISION_API_KEY`, `VISION_MODEL` | Model visi (notebook parsing 07) | kosong |
| `NEO4J_URI`, `NEO4J_USERNAME`, `NEO4J_PASSWORD`, `NEO4J_DATABASE` | Graf Neo4j (notebook embed 03) | kosong |

`.env` di-ignore git. Jangan di-commit.

Kalau pakai Ollama lokal, tarik model dulu:

```bash
ollama pull qwen3.5:4b
ollama pull bge-m3
```

## 5. Jalankan notebook

1. Buka folder project di VS Code.
2. Buka notebook `.ipynb`, pilih kernel **`.venv`** (Python 3.12).
3. Jalankan dengan working directory = folder notebook (path data relatif dari sana).

Mulai dari `day1/01_simple_chat.ipynb` (warm-up chat + streaming dengan Gradio).

## Struktur

```
knowledge-docs/      Data mentah dummy (FIKTIF): 8 PDF + motors.db. Read-only, jangan diubah.
tools/               generate_dummy_data.py, pembuat data di atas
docs/                Materi HTML (index.html, rag/ ...)
day1/
  01_simple_chat.ipynb
  examples/
    parsing/         Load & parse per sumber (teks, PDF, Markdown, web, YouTube, OCR, vision, SQLite)
    chunking/        Fixed/recursive, struktur Markdown, parent-child
    enrichment/      Contextual, metadata, ringkasan/pertanyaan, entitas-relasi
    embed/           Dense + Chroma, BM25 + Sastrawi, graf Neo4j
```

Regenerasi data dummy (timpa file lama dengan `--force`):

```bash
uv run --with reportlab python tools/generate_dummy_data.py --force
```

## Troubleshooting

- **`uv: command not found`** — buka ulang terminal setelah install, atau cek PATH.
- **`uv sync` gagal / file terkunci (Windows)** — tutup kernel Jupyter dan VS Code notebook, ulangi. Kalau venv rusak: hapus folder `.venv`, jalankan `uv sync` lagi.
- **Notebook tidak menemukan kernel** — pastikan `ipykernel` terpasang (`uv sync` sudah memasangnya), lalu pilih ulang kernel `.venv`.
- **Koneksi LLM gagal** — cek Ollama jalan (`ollama list`) dan `LLM_BASE_URL` di `.env`.

## Konvensi

- Bahasa konten materi, notebook, dan komentar: Bahasa Indonesia. Nama kode tetap English.
- Jangan pakai `langchain-community` (sudah sunset).
- Key baru di `.env` harus ditambah juga ke `.env.example`.
