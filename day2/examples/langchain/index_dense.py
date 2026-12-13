"""Indexing dense (Chroma) untuk semua knowledge-docs, untuk contoh Agentic RAG.

Sama dengan day1/examples/rag_generation/01_indexing_dense.ipynb, tapi sebagai script
tanpa visualisasi. Hasil disimpan di folder chroma_dense/ di samping script ini.

Jalankan dari mana saja:
    uv run day2/examples/langchain/index_dense.py
"""

import glob
import logging
import os
import re
import sqlite3
from pathlib import Path

import pymupdf
from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_pymupdf4llm import PyMuPDF4LLMLoader
from langchain_text_splitters import MarkdownHeaderTextSplitter

# path (relatif ke file ini, jadi aman dijalankan dari folder mana pun)
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
KNOWLEDGE_DOCS = ROOT / "knowledge-docs"
CHROMA_DIR = HERE / "chroma_dense"
COLLECTION = "mpm_semua"

# setup model embedding (OpenAI-compatible, default bge-m3 di Ollama)
load_dotenv(ROOT / ".env", override=True)
embeddings = OpenAIEmbeddings(
    model=os.getenv("EMBED_MODEL", "bge-m3"),
    base_url=os.getenv("LLM_BASE_URL"),
    api_key=os.getenv("LLM_API_KEY"),
    check_embedding_ctx_length=False,  # teks dikirim apa adanya, tanpa tokenizer OpenAI
)

# peringatan OCR PyMuPDF disembunyikan
pymupdf.set_messages(pylogging=True)
logging.getLogger("pymupdf").setLevel(logging.ERROR)


def clean(md):
    md = re.sub(r"\*\*", "", md)                                       # penanda tebal
    md = md.replace("<br>", " ")                                        # baris baru di dalam sel tabel
    md = re.sub(r"^PT Cakra Wahana Motor - .*$", "", md, flags=re.M)    # footer
    md = re.sub(r"^Halaman \d+\s*$", "", md, flags=re.M)                # nomor halaman
    md = re.sub(r"[ \t]+$", "", md, flags=re.M)
    return re.sub(r"\n{3,}", "\n\n", md).strip() + "\n"


def load_chunks():
    """8 PDF jadi Markdown bersih, dipotong per sub-bab (heading hanya di metadata)."""
    splitter = MarkdownHeaderTextSplitter([("#", "bab"), ("##", "sub")], strip_headers=True)
    topic_by_pdf = {"01": "perusahaan", "02": "perusahaan", "03": "produk", "04": "layanan",
                 "05": "layanan", "06": "pembiayaan", "07": "dealer", "08": "faq"}
    chunks = []
    for path in sorted(glob.glob(str(KNOWLEDGE_DOCS / "*.pdf"))):
        filename = Path(path).name
        doc = PyMuPDF4LLMLoader(path, mode="single").load()[0]
        for c in splitter.split_text(clean(doc.page_content)):
            chunks.append(Document(
                page_content=c.page_content.strip(),
                metadata={**c.metadata, "sumber": filename, "topik": topic_by_pdf[filename[:2]]},
            ))
    return chunks


def format_rupiah(number):
    return "Rp " + f"{number:,}".replace(",", ".")


def load_rows():
    """Tiap baris tabel motors dan dealers jadi satu Document."""
    con = sqlite3.connect(KNOWLEDGE_DOCS / "motors.db")
    con.row_factory = sqlite3.Row
    motors = [Document(
        page_content=f"{r['jenis']} adalah motor {r['kategori'].lower()} merek {r['merk']} dengan mesin {r['volume_mesin_cc']} cc. Harga {format_rupiah(r['harga'])}.",
        metadata={"sumber": "motors", "topik": "produk"})
        for r in con.execute("SELECT * FROM motors ORDER BY id")]
    dealers = [Document(
        page_content=f"{r['nama_perusahaan']} adalah dealer resmi di {r['kota']}, {r['provinsi']}. Alamat: {r['alamat']}, {r['kota']}.",
        metadata={"sumber": "dealers", "topik": "dealer"})
        for r in con.execute("SELECT * FROM dealers ORDER BY id")]
    return motors, dealers


def main():
    pdf_chunks = load_chunks()
    motors, dealers = load_rows()
    all_docs = pdf_chunks + motors + dealers
    print(f"{len(pdf_chunks)} chunk PDF + {len(motors)} motor + {len(dealers)} dealer = {len(all_docs)} dokumen")

    kwargs = dict(collection_name=COLLECTION, embedding_function=embeddings,
                  persist_directory=str(CHROMA_DIR), collection_metadata={"hnsw:space": "cosine"})
    Chroma(**kwargs).delete_collection()   # buang koleksi lama supaya aman dijalankan berulang
    store = Chroma(**kwargs)
    store.add_documents(all_docs)
    print(store._collection.count(), "dokumen tersimpan di", CHROMA_DIR)

    # cek cepat: satu pencarian
    query = "Berapa lama batas waktu mengajukan klaim garansi?"
    print(f"\nQ: {query}")
    for doc, distance in store.similarity_search_with_score(query, k=3):
        print(f"  {distance:.3f}  [{doc.metadata['sumber'][:2]}] {doc.metadata.get('sub')}")


if __name__ == "__main__":
    main()
