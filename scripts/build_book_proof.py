"""
Пробная вёрстка Книги 4 Том 1 — одна глава в книжном формате.
Образец: Книга 3 «Призвание и Путь Целителя» (155×217 мм).
Рендеринг: Playwright (Chromium).
"""

import re
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

# ── Пути ──────────────────────────────────────────────
PROJECT = Path(r"C:\Users\Lenovo\Documents\КНИГИ 007")
HTML_DIR = PROJECT / "ФИНАЛ 999" / "HTML+"
OUTPUT = PROJECT / "book" / "BOOK4-TOM1-proof.pdf"

# ── Берём первую главу (Введение + Глава 1) ──────────
src_html = (HTML_DIR / "1+В.html").read_text(encoding="utf-8")

# Извлекаем содержимое <body>
body_match = re.search(r"<body[^>]*>(.*)</body>", src_html, re.DOTALL)
if not body_match:
    print("Не удалось извлечь <body>"); sys.exit(1)
body_content = body_match.group(1)

# Удаляем артефакты браузерной печати (footer со ссылками file:///)
body_content = re.sub(r'<footer class="chap-footer">.*?</footer>', '', body_content, flags=re.DOTALL)

# ── Размеры страницы (как Книга 3) ───────────────────
# 155mm × 217mm ≈ 6.10in × 8.54in
PAGE_W_MM = 155
PAGE_H_MM = 217

# ── Книжный CSS ──────────────────────────────────────
BOOK_CSS = """
@page {
    size: 155mm 217mm;
    margin: 22mm 18mm 28mm 22mm;
}

:root {
    --ink: #1c1c1e;
    --gold: #a07830;
    --gold-light: #d4a853;
    --bg: #ffffff;
    --surface: #ffffff;
    --border: #e2ddd5;
    --muted: #6b6560;
    --accent-bg: #f0ebe0;
    --bq-bg: #faf8f3;
    --cb-bg: #f0f4fc;
    --cb-border: #1a4a8a;
    --cb2-bg: #fff6ed;
    --cb2-border: #c05a00;
    --heading-inset: 8mm;           /* ← боковые отступы заголовков */
}

* { box-sizing: border-box; margin: 0; padding: 0; }

body {
    font-family: Georgia, 'Times New Roman', serif;
    background: white;
    color: var(--ink);
    font-size: 10pt;
    line-height: 1.65;
}

/* ══════════════════════════════════════════════════════
   ПРАВИЛО 1 — ЗАГОЛОВКИ: обязательные отступы от краёв
   ══════════════════════════════════════════════════════ */

/* ── Титульная страница ── */
.title-page {
    text-align: center;
    padding: 45mm var(--heading-inset) 35mm;
    background: var(--ink);
    color: #f0ebe0;
    margin: -22mm -22mm 0 -22mm;
    padding-left: calc(22mm + var(--heading-inset));
    padding-right: calc(22mm + var(--heading-inset));
    page-break-after: always;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
}
.tp-school  { font-family: Arial, sans-serif; font-size: 8pt; letter-spacing: 3px; text-transform: uppercase; color: var(--gold-light); margin-bottom: 18px; }
.tp-authors { font-size: 10pt; color: #c8c0b0; margin-bottom: 6px; }
.tp-series  { font-size: 13pt; font-weight: bold; margin: 12px 0 4px; }
.tp-booksub { font-size: 9pt; color: #908070; font-style: italic; margin-bottom: 18px; }
.tp-chapnum { font-family: Arial, sans-serif; font-size: 8pt; letter-spacing: 2px; text-transform: uppercase; color: var(--gold-light); margin-bottom: 8px; }
.tp-title   { font-size: 18pt; font-weight: normal; line-height: 1.3; margin: 0 0 10px; }
.tp-sub     { font-size: 10pt; color: #b0a090; font-style: italic; margin-bottom: 4px; }
.tp-sub2    { font-size: 8pt; color: #807060; font-style: italic; }
.tp-year    { margin-top: 22px; font-family: Arial, sans-serif; font-size: 9pt; color: #604030; }

/* ── Основной текст ── */
main {
    max-width: 100%;
    padding: 0;
}

/* ══════════════════════════════════════════════════════
   ПРАВИЛО 2 — ЗАПРЕТ РАЗРЫВОВ внутри абзацев, таблиц,
   блоков. Если не помещается — перенос на следующую страницу.
   orphans/widows = 99 → фактически запрещает разрыв абзаца.
   ══════════════════════════════════════════════════════ */
p {
    margin-bottom: 0.8em;
    text-align: justify;
    text-indent: 1.2em;
    orphans: 99;
    widows: 99;
    break-inside: avoid;
}
p:first-child, h2 + p, h3 + p, .ornament + p, .box-principle + p,
.box-note + p, .box-author + p, .epigraph-block + p,
.reader-note + p, .echo-block + p, .chapter-divider + div + p,
blockquote + p { text-indent: 0; }

/* ── Заголовки разделов — с боковыми отступами ── */
.sec-label {
    font-family: Arial, sans-serif;
    font-size: 7pt;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: var(--gold);
    display: block;
    margin-top: 28px;
    margin-bottom: 3px;
    padding-left: var(--heading-inset);
    padding-right: var(--heading-inset);
}
h2.sec {
    font-size: 11pt;
    font-weight: bold;
    margin: 3px 0 10px;
    color: var(--ink);
    border-left: 3px solid var(--gold);
    padding-left: calc(var(--heading-inset) + 10px);
    padding-right: var(--heading-inset);
    break-after: avoid;
    break-inside: avoid;
}
h3.ssec {
    font-size: 10pt;
    font-weight: bold;
    margin: 18px 0 8px;
    color: var(--ink);
    padding-left: var(--heading-inset);
    padding-right: var(--heading-inset);
    break-after: avoid;
    break-inside: avoid;
}

/* ── Орнаменты ── */
.ornament {
    text-align: center;
    color: var(--gold-light);
    margin: 18px 0;
    font-size: 10pt;
    letter-spacing: 6px;
    break-inside: avoid;
}

/* ── Эпиграфы ── */
.epigraph-cross { text-align: center; font-size: 14pt; color: var(--gold-light); margin: 14px 0 8px; }
.epigraph-block {
    margin: 14px 0 18px;
    break-inside: avoid;
}
.epigraph {
    border-left: 2px solid var(--gold-light);
    padding: 6px 12px 6px 10px;
    margin-bottom: 6px;
    background: var(--bq-bg);
    border-radius: 0 2px 2px 0;
    break-inside: avoid;
}
.eq { font-style: italic; color: #3a2c18; font-size: 9.5pt; }
.esrc { font-family: Arial, sans-serif; font-size: 7pt; color: var(--muted); margin-top: 3px; }

/* ── Блок-цитаты ── */
blockquote.pq {
    border-left: 2px solid var(--gold);
    padding: 8px 12px;
    margin: 12px 0;
    background: var(--accent-bg);
    font-style: italic;
    color: #4a3810;
    font-size: 9.5pt;
    break-inside: avoid;
}
blockquote.pq .attr {
    font-family: Arial, sans-serif;
    font-size: 7pt;
    font-style: normal;
    color: var(--muted);
    margin-top: 4px;
    display: block;
}

/* ── Блоки (принципы, заметки, авторские) ── */
.box-principle {
    background: var(--surface);
    border: 1px solid var(--border);
    border-top: 2px solid var(--gold);
    padding: 10px 12px;
    margin: 14px 0;
    border-radius: 2px;
    break-inside: avoid;
}
.box-principle .lbl {
    font-family: Arial, sans-serif;
    font-size: 7pt;
    text-transform: uppercase;
    letter-spacing: 1px;
    color: var(--gold);
    margin-bottom: 6px;
    font-weight: bold;
}
.box-principle p { text-indent: 0; }

.box-note {
    background: var(--cb2-bg);
    border-left: 3px solid var(--cb2-border);
    padding: 10px 12px;
    margin: 12px 0;
    border-radius: 2px;
    break-inside: avoid;
}
.box-note .lbl {
    font-family: Arial, sans-serif;
    font-size: 7pt;
    font-weight: bold;
    letter-spacing: 1px;
    text-transform: uppercase;
    color: var(--cb2-border);
    margin-bottom: 6px;
}
.box-note p { text-indent: 0; }

.box-author {
    background: var(--cb-bg);
    border-left: 3px solid var(--cb-border);
    padding: 10px 12px;
    margin: 12px 0;
    border-radius: 2px;
    break-inside: avoid;
}
.box-author .lbl {
    font-family: Arial, sans-serif;
    font-size: 7pt;
    font-weight: bold;
    letter-spacing: 1px;
    text-transform: uppercase;
    color: var(--cb-border);
    margin-bottom: 6px;
}

/* ── Таблицы — запрет разрыва ── */
table, .nav-table, .terms-table {
    break-inside: avoid;
}
.nav-table, .terms-table { width: 100%; border-collapse: collapse; margin: 12px 0; font-size: 8.5pt; }
.nav-table th {
    background: var(--ink);
    color: var(--gold-light);
    font-family: Arial, sans-serif;
    font-size: 7pt;
    letter-spacing: 1px;
    text-transform: uppercase;
    padding: 5px 7px;
    text-align: left;
    border: 1px solid #3a3a3a;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
}
.nav-table td, .terms-table td { padding: 5px 7px; border: 1px solid var(--border); vertical-align: top; }
.nav-table tr:nth-child(even) td, .terms-table tr:nth-child(even) td { background: var(--bq-bg); }
.nav-table .nav-num { font-family: Arial, sans-serif; font-weight: bold; color: var(--gold); }
.terms-table td:first-child { font-weight: bold; white-space: nowrap; color: var(--ink); width: 28%; }

/* ── Разделитель глав — с боковыми отступами ── */
.chapter-divider {
    background: var(--ink);
    color: #f0ebe0;
    text-align: center;
    padding: 28px 18px 24px;
    margin: 30px -22mm 0 -22mm;
    padding-left: calc(22mm + var(--heading-inset));
    padding-right: calc(22mm + var(--heading-inset));
    border-top: 2px solid var(--gold);
    border-bottom: 2px solid var(--gold);
    break-before: page;
    break-inside: avoid;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
}
.chapter-divider .cd-label { font-family: Arial, sans-serif; font-size: 7pt; letter-spacing: 3px; text-transform: uppercase; color: var(--gold-light); margin-bottom: 10px; }
.chapter-divider .cd-title { font-size: 15pt; font-weight: normal; line-height: 1.3; margin-bottom: 8px; padding: 0 var(--heading-inset); }
.chapter-divider .cd-sub { font-size: 8.5pt; color: #b0a090; font-style: italic; padding: 0 var(--heading-inset); }

/* ── Заметка для читателей ── */
.reader-note {
    background: var(--ink);
    color: #f0ebe0;
    text-align: center;
    padding: 24px 26px 20px;
    margin: 0 0 24px;
    border-top: 2px solid var(--gold);
    border-bottom: 2px solid var(--gold);
    break-inside: avoid;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
}
.reader-note .rn-label { font-family: Arial, sans-serif; font-size: 7pt; letter-spacing: 3px; text-transform: uppercase; color: var(--gold-light); margin-bottom: 12px; }
.reader-note p { color: #e8e0d0; font-size: 9.5pt; line-height: 1.7; margin-bottom: 0.6em; text-indent: 0; break-inside: auto; orphans: 2; widows: 2; }
.reader-note p:last-child { margin-bottom: 0; color: var(--gold-light); font-style: italic; }

/* ── Блок Echo ── */
.echo-block {
    background: var(--bq-bg);
    border: 1px solid var(--border);
    border-left: 3px solid var(--gold-light);
    padding: 10px 12px;
    margin: 0 0 20px;
    border-radius: 2px;
    break-inside: avoid;
}
.echo-block .lbl { font-family: Arial, sans-serif; font-size: 7pt; text-transform: uppercase; letter-spacing: 1px; color: var(--gold); font-weight: bold; margin-bottom: 6px; }

/* ── Итог главы ── */
.conclusion-block {
    background: var(--ink);
    color: #e8e0d0;
    padding: 22px 24px;
    margin: 26px 0;
    border-top: 2px solid var(--gold);
    border-bottom: 2px solid var(--gold);
    break-inside: avoid;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
}
.conclusion-block h2 {
    color: var(--gold-light);
    font-size: 9pt;
    font-family: Arial, sans-serif;
    letter-spacing: 2px;
    text-transform: uppercase;
    margin-bottom: 10px;
    font-weight: normal;
    padding: 0 var(--heading-inset);
}
.conclusion-block p { color: #d8d0c0; line-height: 1.7; margin-bottom: 0.8em; font-size: 9.5pt; text-indent: 0; break-inside: auto; orphans: 2; widows: 2; }
.conclusion-block p:last-child { margin-bottom: 0; color: #b0a090; font-style: italic; }

/* ── Послесловие ── */
.afterword {
    background: var(--bq-bg);
    border: 1px solid var(--border);
    padding: 16px 18px;
    margin: 20px 0;
    border-radius: 2px;
    break-inside: avoid;
}
.afterword .lbl { font-family: Arial, sans-serif; font-size: 7pt; text-transform: uppercase; letter-spacing: 2px; color: var(--gold); font-weight: bold; margin-bottom: 10px; }
.afterword p { color: #3a3a3a; margin-bottom: 0.7em; }
"""

# ── Собираем HTML ─────────────────────────────────────
full_html = f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<title>Книга 4 — Том 1 — Введение + Глава 1 (пробная вёрстка)</title>
<style>
{BOOK_CSS}
</style>
</head>
<body>
{body_content}
</body>
</html>
"""

# ── Сохраняем HTML и генерируем PDF ──────────────────
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
html_path = OUTPUT.with_suffix('.html')
html_path.write_text(full_html, encoding='utf-8')
print(f"HTML сохранён: {html_path}")

print(f"Генерация PDF через Playwright...")
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page()
    page.goto(html_path.as_uri())
    page.pdf(
        path=str(OUTPUT),
        width=f"{PAGE_W_MM}mm",
        height=f"{PAGE_H_MM}mm",
        margin={
            "top": "22mm",
            "right": "18mm",
            "bottom": "28mm",
            "left": "22mm",
        },
        print_background=True,
        display_header_footer=True,
        header_template="""
        <div style="width:100%; text-align:center; font-family:Arial,sans-serif; font-size:7pt; letter-spacing:1.5px; text-transform:uppercase; color:#a07830; padding-top:6mm;">
            Книга 4 · Радикальное исцеление души · Том 1
        </div>
        """,
        footer_template="""
        <div style="width:100%; text-align:center; font-family:Georgia,serif; font-size:9pt; color:#6b6560; padding-bottom:8mm;">
            <span class="pageNumber"></span>
        </div>
        """,
    )
    browser.close()

print(f"Готово! PDF: {OUTPUT}")
print(f"Откройте файл для оценки пробной вёрстки.")
