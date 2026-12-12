"""Helper kecil untuk notebook chunking: baca PDF dari knowledge-docs lewat LangChain, jadi Document Markdown bersih."""
import glob
import logging
import re
from pathlib import Path

import pymupdf
from langchain_core.documents import Document
from langchain_pymupdf4llm import PyMuPDF4LLMLoader

# peringatan OCR dari library tidak relevan di sini, jadi disembunyikan
pymupdf.set_messages(pylogging=True)
logging.getLogger("pymupdf").setLevel(logging.ERROR)


# folder knowledge-docs, relatif dari folder notebook (day1/examples/chunking)
KNOWLEDGE_DOCS = Path("../../../knowledge-docs")


def clean(md):
    md = re.sub(r"\*\*", "", md)                          # penanda tebal
    md = md.replace("<br>", " ")                           # baris baru di dalam sel tabel
    md = re.sub(r"^PT Cakra Wahana Motor - .*$", "", md, flags=re.M)  # footer
    md = re.sub(r"^Halaman \d+\s*$", "", md, flags=re.M)             # nomor halaman
    md = re.sub(r"[ \t]+$", "", md, flags=re.M)
    return re.sub(r"\n{3,}", "\n\n", md).strip() + "\n"


def load_document(name):
    """name: nama file PDF di knowledge-docs, misal '04_layanan_purna_jual.pdf'. Hasil: satu Document Markdown bersih."""
    path = str(KNOWLEDGE_DOCS / name)
    doc = PyMuPDF4LLMLoader(path, mode="single").load()[0]
    return Document(page_content=clean(doc.page_content), metadata={"source": name})


def load_all():
    """Semua PDF di knowledge-docs, hasilnya {nama_file: Document}."""
    docs = {}
    filenames = sorted(glob.glob(str(KNOWLEDGE_DOCS / "*.pdf")))
    for filename in filenames:
        name = Path(filename).name
        docs[name] = load_document(name)
    return docs
