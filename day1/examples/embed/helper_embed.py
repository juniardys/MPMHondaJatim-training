"""Helper kecil untuk notebook embed: chunk per sub-bab, model embedding, dan LLM."""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings

# pakai ulang loader, pemotong, dan pemanggil LLM dari notebook enrichment
sys.path.insert(0, str(Path("../enrichment").resolve()))
from helper import load_all, chunk_docs, ask  # noqa: E402,F401

# .env ada di root repo, relatif dari folder notebook (day1/examples/embed)
load_dotenv(Path("../../../.env"), override=True)

# model embedding lewat API OpenAI-compatible yang sama dengan LLM (default: bge-m3 di Ollama)
# check_embedding_ctx_length=False: teks dikirim apa adanya, tanpa tokenizer OpenAI (tiktoken)
embeddings = OpenAIEmbeddings(
    model=os.getenv("EMBED_MODEL", "bge-m3"),
    base_url=os.getenv("LLM_BASE_URL"),
    api_key=os.getenv("LLM_API_KEY"),
    check_embedding_ctx_length=False,
)
