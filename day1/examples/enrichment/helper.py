"""Helper kecil untuk notebook enrichment: chunk per heading dan panggil LLM."""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_text_splitters import MarkdownHeaderTextSplitter
from openai import OpenAI

# pakai ulang loader PDF dari notebook chunking
sys.path.insert(0, str(Path("../chunking").resolve()))
from parsing import load_all  # noqa: E402,F401

# .env ada di root repo, relatif dari folder notebook (day1/examples/enrichment)
load_dotenv(Path("../../../.env"), override=True)
client = OpenAI(base_url=os.getenv("LLM_BASE_URL"), api_key=os.getenv("LLM_API_KEY"))
MODEL = os.getenv("LLM_MODEL", "qwen3.5:4b")

# heading dibuang dari teks chunk (strip_headers=True), jadi chunk "kehilangan konteks"
_splitter = MarkdownHeaderTextSplitter([("#", "bab"), ("##", "sub")], strip_headers=True)


def chunk_docs(docs):
    """docs: {nama_file: Document}. Hasil: list Document, satu per sub-bab, heading hanya ada di metadata."""
    chunks = []
    for nama, doc in docs.items():
        for c in _splitter.split_text(doc.page_content):
            c.metadata["sumber"] = nama
            chunks.append(Document(page_content=c.page_content.strip(), metadata=c.metadata))
    return chunks


def ask(prompt):
    """Satu pertanyaan ke LLM, thinking dimatikan supaya jawaban langsung keluar."""
    r = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
        # reasoning_effort="none",
    )
    return r.choices[0].message.content.strip()

