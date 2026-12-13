"""Slot model dari .env (LLM_BASE_URL_EVAL_1, LLM_API_KEY_EVAL_1, LLM_MODEL_EVAL_1, dst) dan pemanggilan API OpenAI-compatible."""

import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

HERE = Path(__file__).resolve().parent
RESULTS_DIR = HERE / "results"
MAX_SLOTS = 20
# Tidak diulang: budget habis, kunci salah, request salah
NO_RETRY_STATUS = {400, 401, 402, 403, 404, 422}

load_dotenv(HERE.parents[1] / ".env", override=True)


def load_slot(prefix: str, number: int | None = None) -> dict | None:
    """Baca satu slot dari .env. Return None kalau ada yang kosong."""
    suffix = f"{prefix}_{number}" if number else prefix
    base_url = os.getenv(f"LLM_BASE_URL_{suffix}")
    api_key = os.getenv(f"LLM_API_KEY_{suffix}")
    model = os.getenv(f"LLM_MODEL_{suffix}")
    if not (base_url and api_key and model):
        return None
    return {
        "slot": suffix,
        "model": model,
        "client": OpenAI(base_url=base_url, api_key=api_key, timeout=180, max_retries=0),
    }


def load_eval_models() -> list[dict]:
    slots = (load_slot("EVAL", n) for n in range(1, MAX_SLOTS + 1))
    return [s for s in slots if s]


def load_judge() -> dict:
    judge = load_slot("JUDGE")
    if not judge:
        raise RuntimeError("Slot JUDGE belum lengkap di .env")
    return judge


def call_model(slot: dict, messages: list[dict], retries: int = 2, **kwargs) -> dict:
    """Gagal tidak melempar error, tapi dicatat di key 'error'."""
    kwargs.setdefault("max_tokens", 3000)
    start = time.time()
    for attempt in range(retries + 1):
        try:
            response = slot["client"].chat.completions.create(model=slot["model"], messages=messages, **kwargs)
            message = response.choices[0].message
            usage = response.usage
            details = getattr(usage, "completion_tokens_details", None)
            return {
                "text": (message.content or "").strip(),
                "tool_calls": [
                    {"name": t.function.name, "arguments": t.function.arguments} for t in (message.tool_calls or [])
                ],
                "seconds": round(time.time() - start, 2),
                "prompt_tokens": usage.prompt_tokens if usage else None,
                "completion_tokens": usage.completion_tokens if usage else None,
                "reasoning_tokens": (getattr(details, "reasoning_tokens", None) or 0) if details else 0,
                "finish_reason": response.choices[0].finish_reason,
                "error": None,
            }
        except Exception as e:
            error = f"{type(e).__name__}: {str(e)[:200]}"
            if getattr(e, "status_code", None) in NO_RETRY_STATUS:
                break
            time.sleep(2 * (attempt + 1))
    return {"text": "", "tool_calls": [], "seconds": round(time.time() - start, 2), "prompt_tokens": None,
            "completion_tokens": None, "reasoning_tokens": 0, "finish_reason": None, "error": error}


def parse_model(slot: dict, messages: list[dict], schema, retries: int = 2, **kwargs) -> dict:
    """Hasil di key 'parsed': objek schema, atau None kalau gagal."""
    kwargs.setdefault("max_tokens", 3000)
    start = time.time()
    for attempt in range(retries + 1):
        try:
            response = slot["client"].chat.completions.parse(
                model=slot["model"], messages=messages, response_format=schema, **kwargs
            )
            message = response.choices[0].message
            usage = response.usage
            details = getattr(usage, "completion_tokens_details", None)
            return {
                "parsed": message.parsed,
                "text": (message.content or "").strip(),
                "seconds": round(time.time() - start, 2),
                "prompt_tokens": usage.prompt_tokens if usage else None,
                "completion_tokens": usage.completion_tokens if usage else None,
                "reasoning_tokens": (getattr(details, "reasoning_tokens", None) or 0) if details else 0,
                "error": None,
            }
        except Exception as e:
            error = f"{type(e).__name__}: {str(e)[:200]}"
            if getattr(e, "status_code", None) in NO_RETRY_STATUS:
                break
            time.sleep(2 * (attempt + 1))
    return {"parsed": None, "text": "", "seconds": round(time.time() - start, 2), "prompt_tokens": None,
            "completion_tokens": None, "reasoning_tokens": 0, "error": error}


def run_parallel(function, jobs: list, workers: int = 12) -> list:
    """Hasil mengikuti urutan jobs."""
    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(function, jobs))


def run_cached(name: str, jobs: list, function, job_key, workers: int = 12) -> list:
    """Simpan hasil di results/<name>. Hasil lama yang sukses dipakai ulang, hanya job yang belum ada atau gagal yang dijalankan.

    Kalau masih ada yang gagal, yang sukses tetap disimpan lalu error dilempar, supaya error tidak terhitung sebagai jawaban salah.
    job_key(job) harus cocok dengan (model, id, mode) di hasil.
    """

    result_key = lambda r: (r["model"], r["id"], r.get("mode"))
    path = RESULTS_DIR / name
    done = {}
    if path.exists():
        done = {result_key(r): r for r in load_json(name) if not r.get("error")}
    todo = [job for job in jobs if job_key(job) not in done]
    print(f"{len(done)} hasil lama dipakai ulang, {len(todo)} dijalankan")

    results = list(done.values()) + run_parallel(function, todo, workers)
    order = {job_key(job): i for i, job in enumerate(jobs)}
    results.sort(key=lambda r: order.get(result_key(r), len(order)))
    save_json(name, results)

    failed = [r for r in results if r.get("error")]
    if failed:
        raise RuntimeError(
            f"{len(failed)} dari {len(results)} panggilan gagal, contoh: {failed[0]['error'][:150]}. "
            "Hasil yang sukses sudah disimpan. Perbaiki penyebabnya (budget, kunci, jaringan), "
            "lalu jalankan ulang sel ini: hanya yang gagal diulang."
        )
    return results


def normalize(text: str) -> str:
    """Samakan '3.705.000' dan '3705000': huruf kecil, buang spasi, titik, koma, strip."""
    return re.sub(r"[\s.,\-–—]", "", text.lower())


def contains_all(text: str, must_include: list[str]) -> bool:
    """True kalau semua item ada di text. Item boleh punya alternatif dipisah '|'."""
    target = normalize(text)
    return all(any(normalize(alt) in target for alt in item.split("|")) for item in must_include)


def save_json(name: str, data) -> None:
    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_json(name: str):
    return json.loads((RESULTS_DIR / name).read_text(encoding="utf-8"))
