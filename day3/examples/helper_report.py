"""Laporan HTML scorecard, hitam putih seperti halaman docs. Kolom yang nilainya sama di semua model ditandai "seri"."""

from html import escape
from pathlib import Path

RESULTS_DIR = Path(__file__).resolve().parent / "results"

STYLE = """
<style>
.sc { font:14px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif; color:#111; background:#fff; max-width:980px; }
.sc h2 { font-size:20px; margin:0 0 4px; }
.sc h3 { font-size:15px; margin:28px 0 6px; padding-top:12px; border-top:1.5px solid #111; }
.sc p { margin:4px 0; }
.sc .mut { color:#666; font-size:13px; }
.sc .wrap { overflow-x:auto; }
.sc table { border-collapse:collapse; margin:8px 0; width:100%; }
.sc th, .sc td { border:1.5px solid #111; padding:6px 10px; text-align:left; vertical-align:middle; }
.sc th { background:#f4f4f4; font-weight:600; }
.sc th small { display:block; font-weight:400; color:#666; }
.sc td.n { white-space:nowrap; }
.sc .bar { display:inline-block; width:56px; height:8px; background:#e5e5e5; margin-right:8px; vertical-align:middle; }
.sc .bar i { display:block; height:8px; background:#111; }
.sc .best { font-weight:700; }
.sc ul { margin:6px 0; padding-left:20px; }
</style>
"""

# (kolom DataFrame, judul, format, mode). low = makin kecil makin baik dan diberi batang, plain = angka saja
SPEED_COLUMNS = [
    ("median_detik", "Median", "{:.1f} dtk", "low"),
    ("p90_detik", "P90", "{:.1f} dtk", "low"),
    ("token_masuk", "Token masuk", "{:.0f}", "plain"),
    ("token_keluar", "Token keluar", "{:.0f}", "low"),
    ("reasoning %", "Berpikir", "{:.0f}%", "plain"),
]


def _cell(value, text, width, best):
    if value is None or value != value:
        return '<td class="n">-</td>'
    bar = f'<span class="bar"><i style="width:{width:.0f}%"></i></span>' if width is not None else ""
    cls = ' class="best"' if best else ""
    return f'<td class="n">{bar}<span{cls}>{text}</span></td>'


def _percent_table(df) -> str:
    """df: indeks = model, kolom = metrik, isi pecahan 0 sampai 1."""
    head = []
    best = {}
    for col in df.columns:
        values = df[col].dropna()
        tie = len(values) > 1 and values.max() == values.min()
        best[col] = None if tie else values.max()
        note = "<small>seri</small>" if tie else ""
        head.append(f"<th>{escape(str(col))}{note}</th>")
    rows = []
    for model, row in df.iterrows():
        cells = [
            _cell(row[c], f"{row[c] * 100:.0f}", row[c] * 100 if row[c] == row[c] else None, best[c] is not None and row[c] == best[c])
            for c in df.columns
        ]
        rows.append(f"<tr><th>{escape(str(model))}</th>{''.join(cells)}</tr>")
    return f'<div class="wrap"><table><tr><th>Model</th>{"".join(head)}</tr>{"".join(rows)}</table></div>'


def _speed_table(speed) -> str:
    columns = [c for c in SPEED_COLUMNS if c[0] in speed.columns]
    limits = {key: (speed[key].max(), speed[key].min()) for key, _, _, _ in columns}
    head = "".join(f"<th>{title}</th>" for _, title, _, _ in columns)
    rows = []
    for model, row in speed.iterrows():
        cells = []
        for key, _, fmt, mode in columns:
            top, low = limits[key]
            if mode == "low":
                width = row[key] / top * 100 if top else 0
                cells.append(_cell(row[key], fmt.format(row[key]), width, row[key] == low and top != low))
            else:
                cells.append(_cell(row[key], fmt.format(row[key]), None, False))
        rows.append(f"<tr><th>{escape(str(model))}</th>{''.join(cells)}</tr>")
    return f'<div class="wrap"><table><tr><th>Model</th>{head}</tr>{"".join(rows)}</table></div>'


def _failed_list(failed) -> str:
    items = "".join(
        f"<li><b>{escape(f['id'])}</b> ({escape(f['type'])}, {escape(f['cause'])}) {escape(f['question'])}</li>" for f in failed
    )
    return f"<ul>{items}</ul>"


def scorecard_html(quality, speed, by_type=None, failed=None, title="Scorecard eval model", subtitle="", notes=()) -> str:
    """quality : DataFrame, indeks model, kolom metrik kualitas, isi pecahan 0 sampai 1
    speed   : DataFrame dengan kolom median_detik, p90_detik, token_masuk, token_keluar, reasoning %
    by_type : DataFrame skor per tipe soal (pecahan 0 sampai 1), opsional
    failed  : daftar dict {id, type, question, cause} soal yang tidak dijawab benar semua model
    """
    parts = [f'<div class="sc">{STYLE}<h2>{escape(title)}</h2>']
    if subtitle:
        parts.append(f'<p class="mut">{escape(subtitle)}</p>')
    parts.append("<h3>Kualitas (persen)</h3>")
    parts.append(_percent_table(quality))
    if by_type is not None:
        parts.append("<h3>Jawaban per tipe soal (persen skor penuh)</h3>")
        parts.append(_percent_table(by_type))
    parts.append("<h3>Waktu dan token per jawaban</h3>")
    parts.append(_speed_table(speed))
    parts.append('<p class="mut">Token keluar sudah termasuk token berpikir. Waktu diukur dari sisi klien.</p>')
    if failed:
        parts.append(f"<h3>Soal yang tidak dijawab benar oleh semua model ({len(failed)})</h3>")
        parts.append('<p class="mut">cause = retrieval: faktanya tidak ada di konteks. cause = model: faktanya ada, tetap salah.</p>')
        parts.append(_failed_list(failed))
    if notes:
        parts.append("<h3>Catatan</h3><ul>" + "".join(f"<li>{escape(n)}</li>" for n in notes) + "</ul>")
    parts.append("</div>")
    return "".join(parts)


def save_report(html: str, filename: str = "scorecard.html", title: str = "Scorecard eval model") -> Path:
    """Simpan sebagai HTML mandiri di results/."""
    RESULTS_DIR.mkdir(exist_ok=True)
    document = (
        '<!DOCTYPE html>\n<html lang="id"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{escape(title)}</title></head>"
        f'<body style="margin:0;padding:24px;background:#fff">{html}</body></html>\n'
    )
    path = RESULTS_DIR / filename
    path.write_text(document, encoding="utf-8")
    return path
