"""
Публикация главы Книги 4 Том 1 в три формата: HTML (книжный), PDF, Markdown.
Применяет правила вёрстки из book/Правила верстки.html.
"""

import re
import sys
import html as html_mod
from pathlib import Path
from playwright.sync_api import sync_playwright

PROJECT = Path(r"C:\Users\Lenovo\Documents\КНИГИ 007")
FINAL_DIR = PROJECT / "book" / "Book 4 TOM 1 FINAL"
HTML_DIR = FINAL_DIR / "HTML"
PDF_DIR = FINAL_DIR / "PDF"
MD_DIR = FINAL_DIR / "md"

PAGE_W_MM = 155
PAGE_H_MM = 217

# ── Книжный CSS (из правил вёрстки) ──────────────────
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
    --heading-inset: 8mm;
}

* { box-sizing: border-box; margin: 0; padding: 0; }

body {
    font-family: Georgia, 'Times New Roman', serif;
    background: white;
    color: var(--ink);
    font-size: 10pt;
    line-height: 1.65;
}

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

main { max-width: 100%; padding: 0; }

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

.ornament { text-align: center; color: var(--gold-light); margin: 18px 0; font-size: 10pt; letter-spacing: 6px; break-inside: avoid; }
.epigraph-cross { text-align: center; font-size: 14pt; color: var(--gold-light); margin: 14px 0 8px; }
.epigraph-block { margin: 14px 0 18px; break-inside: avoid; }
.epigraph { border-left: 2px solid var(--gold-light); padding: 6px 12px 6px 10px; margin-bottom: 6px; background: var(--bq-bg); border-radius: 0 2px 2px 0; break-inside: avoid; }
.eq { font-style: italic; color: #3a2c18; font-size: 9.5pt; }
.esrc { font-family: Arial, sans-serif; font-size: 7pt; color: var(--muted); margin-top: 3px; }

blockquote.pq { border-left: 2px solid var(--gold); padding: 8px 12px; margin: 12px 0; background: var(--accent-bg); font-style: italic; color: #4a3810; font-size: 9.5pt; break-inside: avoid; }
blockquote.pq .attr { font-family: Arial, sans-serif; font-size: 7pt; font-style: normal; color: var(--muted); margin-top: 4px; display: block; }

.box-principle { background: var(--surface); border: 1px solid var(--border); border-top: 2px solid var(--gold); padding: 10px 12px; margin: 14px 0; border-radius: 2px; break-inside: avoid; }
.box-principle .lbl { font-family: Arial, sans-serif; font-size: 7pt; text-transform: uppercase; letter-spacing: 1px; color: var(--gold); margin-bottom: 6px; font-weight: bold; }
.box-principle p { text-indent: 0; }

.box-note { background: var(--cb2-bg); border-left: 3px solid var(--cb2-border); padding: 10px 12px; margin: 12px 0; border-radius: 2px; break-inside: avoid; }
.box-note .lbl { font-family: Arial, sans-serif; font-size: 7pt; font-weight: bold; letter-spacing: 1px; text-transform: uppercase; color: var(--cb2-border); margin-bottom: 6px; }
.box-note p { text-indent: 0; }

.box-author { background: var(--cb-bg); border-left: 3px solid var(--cb-border); padding: 10px 12px; margin: 12px 0; border-radius: 2px; break-inside: avoid; }
.box-author .lbl { font-family: Arial, sans-serif; font-size: 7pt; font-weight: bold; letter-spacing: 1px; text-transform: uppercase; color: var(--cb-border); margin-bottom: 6px; }

table, .nav-table, .terms-table, .matrix-table, .diag-table, .zone-table { break-inside: avoid; }
.nav-table, .terms-table { width: 100%; border-collapse: collapse; margin: 12px 0; font-size: 8.5pt; }
.nav-table th { background: var(--ink); color: var(--gold-light); font-family: Arial, sans-serif; font-size: 7pt; letter-spacing: 1px; text-transform: uppercase; padding: 5px 7px; text-align: left; border: 1px solid #3a3a3a; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.nav-table td, .terms-table td { padding: 5px 7px; border: 1px solid var(--border); vertical-align: top; }
.nav-table tr:nth-child(even) td, .terms-table tr:nth-child(even) td { background: var(--bq-bg); }
.nav-table .nav-num { font-family: Arial, sans-serif; font-weight: bold; color: var(--gold); }
.terms-table td:first-child { font-weight: bold; white-space: nowrap; color: var(--ink); width: 28%; }

.chapter-divider {
    background: var(--ink); color: #f0ebe0; text-align: center;
    padding: 28px 18px 24px; margin: 30px -22mm 0 -22mm;
    padding-left: calc(22mm + var(--heading-inset));
    padding-right: calc(22mm + var(--heading-inset));
    border-top: 2px solid var(--gold); border-bottom: 2px solid var(--gold);
    break-before: page; break-inside: avoid;
    -webkit-print-color-adjust: exact; print-color-adjust: exact;
}
.chapter-divider .cd-label { font-family: Arial, sans-serif; font-size: 7pt; letter-spacing: 3px; text-transform: uppercase; color: var(--gold-light); margin-bottom: 10px; }
.chapter-divider .cd-title { font-size: 15pt; font-weight: normal; line-height: 1.3; margin-bottom: 8px; padding: 0 var(--heading-inset); }
.chapter-divider .cd-sub { font-size: 8.5pt; color: #b0a090; font-style: italic; padding: 0 var(--heading-inset); }

.reader-note { background: var(--ink); color: #f0ebe0; text-align: center; padding: 24px 26px 20px; margin: 0 0 24px; border-top: 2px solid var(--gold); border-bottom: 2px solid var(--gold); break-inside: avoid; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.reader-note .rn-label { font-family: Arial, sans-serif; font-size: 7pt; letter-spacing: 3px; text-transform: uppercase; color: var(--gold-light); margin-bottom: 12px; }
.reader-note p { color: #e8e0d0; font-size: 9.5pt; line-height: 1.7; margin-bottom: 0.6em; text-indent: 0; break-inside: auto; orphans: 2; widows: 2; }
.reader-note p:last-child { margin-bottom: 0; color: var(--gold-light); font-style: italic; }

.echo-block { background: var(--bq-bg); border: 1px solid var(--border); border-left: 3px solid var(--gold-light); padding: 10px 12px; margin: 0 0 20px; border-radius: 2px; break-inside: avoid; }
.echo-block .lbl { font-family: Arial, sans-serif; font-size: 7pt; text-transform: uppercase; letter-spacing: 1px; color: var(--gold); font-weight: bold; margin-bottom: 6px; }

.conclusion-block { background: var(--ink); color: #e8e0d0; padding: 22px 24px; margin: 26px 0; border-top: 2px solid var(--gold); border-bottom: 2px solid var(--gold); break-inside: avoid; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.conclusion-block h2 { color: var(--gold-light); font-size: 9pt; font-family: Arial, sans-serif; letter-spacing: 2px; text-transform: uppercase; margin-bottom: 10px; font-weight: normal; padding: 0 var(--heading-inset); }
.conclusion-block p { color: #d8d0c0; line-height: 1.7; margin-bottom: 0.8em; font-size: 9.5pt; text-indent: 0; break-inside: auto; orphans: 2; widows: 2; }
.conclusion-block p:last-child { margin-bottom: 0; color: #b0a090; font-style: italic; }
.conclusion-block .gold-accent { color: var(--gold-light); }

.afterword { background: var(--bq-bg); border: 1px solid var(--border); padding: 16px 18px; margin: 20px 0; border-radius: 2px; break-inside: avoid; }
.afterword .lbl { font-family: Arial, sans-serif; font-size: 7pt; text-transform: uppercase; letter-spacing: 2px; color: var(--gold); font-weight: bold; margin-bottom: 10px; }
.afterword p { color: #3a3a3a; margin-bottom: 0.7em; }

.practice-box { border: 1px solid var(--border); border-left: 4px solid var(--gold); padding: 14px 18px; margin: 16px 0; background: var(--surface); border-radius: 2px; break-inside: avoid; }
.practice-box .practice-label { font-family: Arial, sans-serif; font-size: 7pt; font-weight: bold; letter-spacing: 2px; text-transform: uppercase; color: var(--gold); margin-bottom: 8px; }
.practice-box ol { padding-left: 20px; }
.practice-box ol li { margin-bottom: .5em; }

.stage-item { border: 1px solid var(--border); border-left: 4px solid var(--gold); padding: 12px 16px; margin-bottom: 10px; border-radius: 2px; background: var(--surface); break-inside: avoid; }
.stage-item .s-num { font-family: Arial, sans-serif; font-size: 7pt; letter-spacing: 2px; text-transform: uppercase; color: var(--gold); margin-bottom: 3px; }
.stage-item .s-title { font-weight: bold; margin-bottom: 6px; }

.model-item { border-left: 4px solid var(--gold); padding: 10px 14px; margin-bottom: 10px; background: var(--bq-bg); border-radius: 0 3px 3px 0; break-inside: avoid; }
.model-item .m-label { font-family: Arial, sans-serif; font-size: 7pt; font-weight: bold; letter-spacing: 1.5px; text-transform: uppercase; color: var(--gold); margin-bottom: 4px; }
.model-item .m-q { font-size: 9pt; color: var(--muted); font-style: italic; margin-bottom: 3px; }
"""


def clean_body(html_text: str) -> str:
    """Извлечь <body>, убрать артефакты, применить редакторские правки."""
    m = re.search(r"<body[^>]*>(.*)</body>", html_text, re.DOTALL)
    if not m:
        raise ValueError("Не найден <body>")
    body = m.group(1)
    # Удаляем footer-артефакт
    body = re.sub(r'<footer class="chap-footer">.*?</footer>', '', body, flags=re.DOTALL)
    # Удаляем инлайн-стили (все margin/padding/color/width инлайны)
    # Сохраняем только gold-accent как класс
    body = re.sub(r'<strong style="color:var\(--gold-light\)">', '<strong class="gold-accent">', body)
    # Удаляем все оставшиеся style="" атрибуты
    body = re.sub(r'\s+style="[^"]*"', '', body)
    return body


def apply_corrections(body: str, corrections: dict[str, str]) -> str:
    """Применить текстовые замены (редакторские правки)."""
    for old, new in corrections.items():
        body = body.replace(old, new)
    # Д. В. Щедровицкий — добавить инициалы где их нет
    # Не трогаем: уже с инициалами (Д. В.), полное имя (Владимирович), сноску (<sup>)
    body = re.sub(
        r'(?<!В\. )(?<!Владимирович )(?<!Владимировича )'
        r'(?<!<strong>)(Щедровицк(?:ий|ого|ому|им|ом))',
        r'Д. В. \1', body)
    return body


def build_book_html(body: str, title: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<title>{title}</title>
<style>
{BOOK_CSS}
</style>
</head>
<body>
{body}
</body>
</html>
"""


def html_to_markdown(body: str) -> str:
    """Конвертация HTML-тела в Markdown."""
    text = body

    # Title page → heading
    tp = re.search(r'<div class="title-page">(.*?)</div>\s*\n', text, re.DOTALL)
    if tp:
        tp_content = tp.group(1)
        series = re.search(r'class="tp-series">(.*?)</div>', tp_content)
        title = re.search(r'class="tp-title">(.*?)</div>', tp_content)
        sub = re.search(r'class="tp-sub">(.*?)</div>', tp_content)
        md_title = ""
        if series:
            md_title += f"# {series.group(1).strip()}\n\n"
        if title:
            md_title += f"## {title.group(1).strip()}\n\n"
        if sub:
            md_title += f"*{sub.group(1).strip()}*\n\n"
        text = text[:tp.start()] + md_title + text[tp.end():]

    # Chapter divider
    for m in re.finditer(r'<div class="chapter-divider">(.*?)</div>\s*\n', text, re.DOTALL):
        cd_title = re.search(r'class="cd-title">(.*?)</div>', m.group(1))
        cd_sub = re.search(r'class="cd-sub">(.*?)</div>', m.group(1))
        replacement = "\n---\n\n"
        if cd_title:
            replacement += f"## {cd_title.group(1).strip()}\n\n"
        if cd_sub:
            replacement += f"*{cd_sub.group(1).strip()}*\n\n"
        text = text.replace(m.group(0), replacement)

    # Section labels
    text = re.sub(r'<span class="sec-label">(.*?)</span>\s*\n?', lambda m: f"\n### {m.group(1).strip()}\n", text)

    # h2.sec
    text = re.sub(r'<h2 class="sec">(.*?)</h2>', lambda m: f"\n## {m.group(1).strip()}\n", text)

    # h3.ssec
    text = re.sub(r'<h3 class="ssec">(.*?)</h3>', lambda m: f"\n### {m.group(1).strip()}\n", text)

    # Ornaments
    text = re.sub(r'<div class="ornament">.*?</div>', '\n---\n', text)

    # Epigraph cross
    text = re.sub(r'<div class="epigraph-cross">.*?</div>', '\n✠\n', text)

    # Epigraphs
    def convert_epigraph(m):
        content = m.group(1)
        eq = re.search(r'class="eq">(.*?)</div>', content)
        esrc = re.search(r'class="esrc">(.*?)</div>', content)
        result = ""
        if eq:
            result += f"> *{eq.group(1).strip()}*\n"
        if esrc:
            result += f"> {esrc.group(1).strip()}\n"
        return result + "\n"
    text = re.sub(r'<div class="epigraph">(.*?)</div>\s*\n?\s*</div>', convert_epigraph, text, flags=re.DOTALL)
    text = re.sub(r'<div class="epigraph-block">\s*\n?', '', text)

    # Blockquotes
    def convert_bq(m):
        content = m.group(1)
        content = re.sub(r'<span class="attr">(.*?)</span>', r'\n> — \1', content)
        content = re.sub(r'<[^>]+>', '', content).strip()
        return f"\n> *{content}*\n\n"
    text = re.sub(r'<blockquote class="pq">(.*?)</blockquote>', convert_bq, text, flags=re.DOTALL)

    # Boxes
    def convert_box(m):
        content = m.group(1)
        lbl = re.search(r'class="lbl">(.*?)</div>', content)
        label = lbl.group(1).strip() if lbl else ""
        # Remove label div
        content = re.sub(r'<div class="lbl">.*?</div>', '', content)
        content = re.sub(r'<[^>]+>', '', content).strip()
        return f"\n> **{label}**\n> {content}\n\n"
    text = re.sub(r'<div class="box-principle">(.*?)</div>\s*\n?\s*</div>', convert_box, text, flags=re.DOTALL)
    text = re.sub(r'<div class="box-note">(.*?)</div>\s*\n?\s*</div>', convert_box, text, flags=re.DOTALL)
    text = re.sub(r'<div class="box-author">(.*?)</div>\s*\n?\s*</div>', convert_box, text, flags=re.DOTALL)

    # Conclusion block
    def convert_conclusion(m):
        content = m.group(1)
        h2 = re.search(r'<h2>(.*?)</h2>', content)
        title = h2.group(1).strip() if h2 else "Итог"
        content = re.sub(r'<h2>.*?</h2>', '', content)
        content = re.sub(r'<[^>]+>', '', content).strip()
        return f"\n---\n\n**{title}**\n\n{content}\n\n---\n"
    text = re.sub(r'<div class="conclusion-block">(.*?)</div>\s*\n?\s*</div>', convert_conclusion, text, flags=re.DOTALL)

    # Tables → simplified
    def convert_table(m):
        table_html = m.group(0)
        rows = re.findall(r'<tr>(.*?)</tr>', table_html, re.DOTALL)
        result = "\n"
        for i, row in enumerate(rows):
            cells = re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', row, re.DOTALL)
            cells = [re.sub(r'<[^>]+>', '', c).strip() for c in cells]
            result += "| " + " | ".join(cells) + " |\n"
            if i == 0 and '<th' in row:
                result += "| " + " | ".join(["---"] * len(cells)) + " |\n"
        return result + "\n"
    text = re.sub(r'<table[^>]*>.*?</table>', convert_table, text, flags=re.DOTALL)

    # Remaining HTML tags
    text = re.sub(r'<strong class="gold-accent">(.*?)</strong>', r'**\1**', text)
    text = re.sub(r'<strong>(.*?)</strong>', r'**\1**', text)
    text = re.sub(r'<em>(.*?)</em>', r'*\1*', text)
    text = re.sub(r'<p>(.*?)</p>', lambda m: m.group(1).strip() + '\n\n', text, flags=re.DOTALL)
    text = re.sub(r'</?main>', '', text)
    text = re.sub(r'</?div[^>]*>', '', text)
    text = re.sub(r'<!--.*?-->', '', text, flags=re.DOTALL)
    text = re.sub(r'<[^>]+>', '', text)

    # Clean up whitespace
    text = re.sub(r'\n{4,}', '\n\n\n', text)
    text = text.strip() + '\n'

    return text


def publish_chapter(src_path: Path, chapter_name: str, corrections: dict[str, str],
                    header_right: str, header_left: str):
    """Полный цикл публикации одной главы."""
    print(f"\n{'='*60}")
    print(f"Публикация: {chapter_name}")
    print(f"{'='*60}")

    # 1. Читаем исходный HTML
    src_html = src_path.read_text(encoding="utf-8")

    # 2. Извлекаем и чистим body
    body = clean_body(src_html)

    # 3. Применяем редакторские правки
    body = apply_corrections(body, corrections)

    # 4. Строим книжный HTML
    title = f"Книга 4 — Том 1 — {chapter_name}"
    book_html = build_book_html(body, title)

    # 5. Сохраняем HTML
    html_path = HTML_DIR / f"{chapter_name}.html"
    html_path.write_text(book_html, encoding="utf-8")
    print(f"  HTML: {html_path.name}")

    # 6. Генерируем Markdown
    md_text = html_to_markdown(body)
    md_path = MD_DIR / f"{chapter_name}.md"
    md_path.write_text(md_text, encoding="utf-8")
    print(f"  MD:   {md_path.name}")

    # 7. Генерируем PDF
    pdf_path = PDF_DIR / f"{chapter_name}.pdf"

    return html_path, pdf_path, header_right, header_left


def generate_pdfs(chapters: list[tuple[Path, Path, str, str]]):
    """Генерируем все PDF за одну сессию браузера."""
    print(f"\nГенерация PDF ({len(chapters)} файлов)...")
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for html_path, pdf_path, header_right, header_left in chapters:
            page = browser.new_page()
            page.goto(html_path.as_uri())
            page.pdf(
                path=str(pdf_path),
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
                header_template=f"""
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
            page.close()
            print(f"  PDF:  {pdf_path.name}")
        browser.close()
    print("Готово!")


if __name__ == "__main__":
    # ── Общие правки для всех глав ────────────────────
    COMMON_CORRECTIONS = {
        "Хелен Шакман": "Хелен Шухман",
    }

    chapters_to_publish = []
    HTML_SRC = PROJECT / "ФИНАЛ 999" / "HTML+"

    # ── Глава 1 (Введение + Глава 1) ─────────────────
    ch1_corrections = {
        **COMMON_CORRECTIONS,
        "от базовых практик мета-метода (Гл. 8) через карту ловушек восприятия (Гл. 9–11) — к инструментам радикального исцеления (Гл. 12–13)":
        "от базовых практик мета-метода (Глава 8) через карту ловушек восприятия (Главы 9–11) — к инструментам радикального исцеления (Главы 12–13)",
    }
    chapters_to_publish.append(publish_chapter(
        src_path=HTML_SRC / "1+В.html",
        chapter_name="Введение + Глава 1",
        corrections=ch1_corrections,
        header_right="Книга 4 · Радикальное исцеление души · Том 1",
        header_left="Введение + Глава 1 · Библейская картина грехопадения",
    ))

    # ── Глава 2 ───────────────────────────────────────
    ch2_corrections = {
        **COMMON_CORRECTIONS,
        "отдельен": "отделён",
        "эго как аварийная ошибка": "эго как аварийная система",
    }
    chapters_to_publish.append(publish_chapter(
        src_path=HTML_SRC / "Глава_2_финал.html",
        chapter_name="Глава 2",
        corrections=ch2_corrections,
        header_right="Книга 4 · Радикальное исцеление души · Том 1",
        header_left="Глава 2 · Анатомия отделения",
    ))

    # ── Глава 3 ───────────────────────────────────────
    ch3_corrections = {
        **COMMON_CORRECTIONS,
        # Некорректное сокращение страниц (ни русское «С.», ни английское «p.»)
        "— Р. 86–88": "— p. 86–88",
        # Ложная этимология: корень Нефеш — «нафаш», а не «нашам» (корень Нешамы)
        '«Нефеш» происходит от того же корня, что и «нашам» — дышать':
        '«Нефеш» происходит от корня «нафаш» — дышать, отдыхать',
    }
    chapters_to_publish.append(publish_chapter(
        src_path=HTML_SRC / "3.html",
        chapter_name="Глава 3",
        corrections=ch3_corrections,
        header_right="Книга 4 · Радикальное исцеление души · Том 1",
        header_left="Глава 3 · Страдание Нефеш",
    ))

    # ── Глава 4 ───────────────────────────────────────
    ch4_corrections = {
        **COMMON_CORRECTIONS,
        "единного Сыновства": "единого Сыновства",
        "Тшувы Шлема": "Тешувы Шлема",
        "Тшуву Шлемы": "Тешуву Шлемы",
        "жизни*": "жизни",
        "работа*": "работа",
    }
    chapters_to_publish.append(publish_chapter(
        src_path=HTML_SRC / "4.html",
        chapter_name="Глава 4",
        corrections=ch4_corrections,
        header_right="Книга 4 · Радикальное исцеление души · Том 1",
        header_left="Глава 4 · Раздвоенный Руах",
    ))

    # ── Глава 5 ───────────────────────────────────────
    ch5_corrections = {
        **COMMON_CORRECTIONS,
        # Артефакты: завершающие звёздочки
        "— Источник.*": "— Источник.",
        "«The Body Keeps the Score»*": "«The Body Keeps the Score»",
        "«Сулам»*": "«Сулам»",
        "Высшим Я*": "Высшим Я",
        "к</em> сердцу*": "к сердцу",
        "Не* по тому, чего": "Не по тому, чего",
        "тогда* —": "тогда —",
        "Что* ты хочешь сказать им": "Что ты хочешь сказать им",
        "что* я могу положить": "что я могу положить",
        "что делаю.*": "что делаю.",
        "есть Присутствие.*": "есть Присутствие.",
        "возвращения*": "возвращения",
        # Артефакты: начальные звёздочки
        "<p>*Продолжительность: 20–25 минут · Движение: от тела к образу, от образа<em> к присутствию</em></p>":
        "<p><em>Продолжительность: 20–25 минут · Движение: от тела к образу, от образа к присутствию</em></p>",
        "<p>*Продолжительность: 10–15 минут · Движение: от сакрального пространства<em> к обычному дню</em>":
        "<p><em>Продолжительность: 10–15 минут · Движение: от сакрального пространства к обычному дню</em>",
        "<strong>*Пока однажды — не останусь навсегда.»</strong>":
        "<strong>Пока однажды — не останусь навсегда.»</strong>",
        # Markdown-жирный в HTML
        '**— [Авт. прочтение]': '— [Авт. прочтение]',
        # Разбитая строка 229: звёздочки вокруг блока цитаты
        "<em>*▸ Страх потери": "<em>▸ Страх потери",
        "пробуждения».*</em>": "пробуждения».</em>",
        # Строка 435: неправильно закрытый strong
        '— Мейстер Экхарт</strong></div></div>': '— Мейстер Экхарт</div></div>',
        'сердце» <strong>— [Авт. прочтение]': 'сердце» — [Авт. прочтение]',
        # Строка 240: Мудрый Раджа говорит:** (двойная звёздочка)
        'Мудрый Раджа говорит:**': 'Мудрый Раджа говорит:',
        'Земля Обетованная:**': 'Земля Обетованная:',
        # Строка 215: Markdown-жирный внутри таблицы-эпиграфа
        '<strong> </strong>Египет:<strong>': ' Египет:',
        '</strong>Фараон:<strong>': ' Фараон:',
        '</strong>Народ в рабстве:<strong>': ' Народ в рабстве:',
        '</strong>Моисей в пустыне:<strong>': ' Моисей в пустыне:',
        '</strong>Горящий куст:<strong>': ' Горящий куст:',
        '</strong>Возвращение Моисея:<strong>': ' Возвращение Моисея:',
        '</strong>Десять казней:<strong>': ' Десять казней:',
        '</strong>Исход:<strong>': ' Исход:',
        # Строка 240: аналогичные артефакты
        '<strong> *Представьте:': ' Представьте:',
        'отдохнуть.* </strong>Строгий Раджа говорит:<strong>': 'отдохнуть. Строгий Раджа говорит:',
        '</strong>Плотский Руах говорит:<strong>': ' Плотский Руах говорит:',
        # Строки 425-427: сломанная ASCII-таблица
        r"\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-—":
        "",
        # Строка 448: сломанный em-тег
        "от ума к телу, от тела к</em> сердцу":
        "от ума к телу, от тела к сердцу</em>",
        # Строка 294: завершающая звёздочка в блоке 6 страхов
        "прорваться».*</em>": "прорваться».</em>",
        # Строка 603: ИТОГ ГЛАВЫ 5 — markdown-жирный артефакты
        '<strong> </strong>Центральный диагноз:<strong>': ' Центральный диагноз:',
        '</strong>Центральное тождество:<strong>': ' Центральное тождество:',
        '</strong>Перекличка с Книгами 1–3:<strong>': ' Перекличка с Книгами 1–3:',
        '</strong>Перекличка с «LEECностью»:<strong>': ' Перекличка с «LEECностью»:',
        '</strong>Перекличка с «Курсом Чудес»:<strong>': ' Перекличка с «Курсом Чудес»:',
        '</strong>Архетип Исхода:<strong>': ' Архетип Исхода:',
        'Центральный вывод:**': 'Центральный вывод:',
    }
    chapters_to_publish.append(publish_chapter(
        src_path=HTML_SRC / "5.html",
        chapter_name="Глава 5",
        corrections=ch5_corrections,
        header_right="Книга 4 · Радикальное исцеление души · Том 1",
        header_left="Глава 5 · Забытая Нешама",
    ))

    # ── Глава 6 ───────────────────────────────────────
    ch6_corrections = {
        **COMMON_CORRECTIONS,
        # Грамматика: неправильное согласование причастия
        "в книгу, написанной авторами еврейской духовной традиции":
        "в книгу, написанную авторами еврейской духовной традиции",
        # Транслитерация: Зелигман → Селигман
        "Мартина Зелигмана": "Мартина Селигмана",
        # Неверная цитата Исайи 40:1
        "«Утешайтесь, утешайте народ Мой» — это призыв":
        "«Утешайте, утешайте народ Мой» — это призыв",
        # Грамматика: неправильное управление глагола
        "«и работали израильтян жестоко» (Исх. 1:13)":
        "«и изнуряли сынов Израилевых работою» (Исх. 1:13)",
        # Каббалистическая терминология: стандартная транслитерация
        "Кесер (Кроны)": "Кетер (Короны)",
    }
    chapters_to_publish.append(publish_chapter(
        src_path=HTML_SRC / "6.html",
        chapter_name="Глава 6",
        corrections=ch6_corrections,
        header_right="Книга 4 · Радикальное исцеление души · Том 1",
        header_left="Глава 6 · Благословение и Проклятие",
    ))

    # ── Глава 7 ───────────────────────────────────────
    ch7_corrections = {
        **COMMON_CORRECTIONS,
        # Транслитерация: Ейхуд → Йихуд (יִחוּד)
        "Ейхуд": "Йихуд",
        # Footer: div → footer (clean_body удаляет только <footer>)
        '<div class="chap-footer">': '<footer class="chap-footer">',
    }
    chapters_to_publish.append(publish_chapter(
        src_path=HTML_SRC / "7.html",
        chapter_name="Глава 7",
        corrections=ch7_corrections,
        header_right="Книга 4 · Радикальное исцеление души · Том 1",
        header_left="Глава 7 · Мета-метод духовной психологии",
    ))

    # ── Глава 8 ───────────────────────────────────────
    ch8_corrections = {
        **COMMON_CORRECTIONS,
    }
    chapters_to_publish.append(publish_chapter(
        src_path=HTML_SRC / "8.html",
        chapter_name="Глава 8",
        corrections=ch8_corrections,
        header_right="Книга 4 · Радикальное исцеление души · Том 1",
        header_left="Глава 8 · Базовые практики мета-метода",
    ))

    # ── Глава 9 ───────────────────────────────────────
    ch9_corrections = {
        **COMMON_CORRECTIONS,
        # Латинский символ ú → кириллическое и
        "Ибн аль-Арабú": "Ибн аль-Араби",
        # Неверная перекрёстная ссылка: Гл.10 — страх, не прощение; прощение — Гл.11
        "Главы 10, которая посвящена прощению как центральной практике серии":
        "Главы 11, которая посвящена вине и прощению как центральной практике серии",
        # Нумерация: прыжок 9.6 → 9.9 (нет 9.7, 9.8)
        "Раздел 9.9": "Раздел 9.7",
    }
    chapters_to_publish.append(publish_chapter(
        src_path=HTML_SRC / "9.html",
        chapter_name="Глава 9",
        corrections=ch9_corrections,
        header_right="Книга 4 · Радикальное исцеление души · Том 1",
        header_left="Глава 9 · Мир как иллюзия",
    ))

    # ── Глава 10 ──────────────────────────────────────
    ch10_corrections = {
        **COMMON_CORRECTIONS,
        # Артефакт: эмодзи → символ ✦ для единообразия
        "💡 Ключевой смысловой акцент": "✦ Ключевой смысловой акцент",
        # Расширить название Книги 2 до полного
        'Книга 2 «Песнь Песней»': 'Книга 2 «Песнь Песней: Любовь как путь к Богу»',
    }
    chapters_to_publish.append(publish_chapter(
        src_path=HTML_SRC / "10.html",
        chapter_name="Глава 10",
        corrections=ch10_corrections,
        header_right="Книга 4 · Радикальное исцеление души · Том 1",
        header_left="Глава 10 · Страх как топливо и маяк",
    ))

    # ── Глава 11 (часть 1) ────────────────────────────
    ch11_corrections = {
        **COMMON_CORRECTIONS,
        # Унификация атрибуции Курса Чудес
        "Курс Чудес, Текст, гл. 17 (парафраз Урока 121)":
        "Курс Чудес, Урок 121 (парафраз)",
        # Удаление дублирующего Расширения 11.7а (оно есть в 11-2.html)
        '<div class="box-expansion">\n  <span class="lbl">Расширение 11.7а · Путь «блудного сына»</span>':
        '<!-- Расширение 11.7а перенесено в часть 2 -->\n<div style="display:none">',
    }
    chapters_to_publish.append(publish_chapter(
        src_path=HTML_SRC / "11.html",
        chapter_name="Глава 11 часть 1",
        corrections=ch11_corrections,
        header_right="Книга 4 · Радикальное исцеление души · Том 1",
        header_left="Глава 11 · Вина и стыд: цепи и исцеление",
    ))

    # ── Глава 11 (часть 2) ────────────────────────────
    ch11b_corrections = {
        **COMMON_CORRECTIONS,
        # Убираем неуместную сноску из эпиграфа Мф. 5:3
        '    <div class="enote">О методологическом статусе шкалы Хокинса, цитируемой в этой главе, — см. авторское примечание в Главе 12, раздел 12.3.</div>\n  </div>':
        '  </div>',
    }
    chapters_to_publish.append(publish_chapter(
        src_path=HTML_SRC / "11-2.html",
        chapter_name="Глава 11 часть 2",
        corrections=ch11b_corrections,
        header_right="Книга 4 · Радикальное исцеление души · Том 1",
        header_left="Глава 11 · Пути исцеления и радикальное прощение",
    ))

    # ── Глава 12 ──────────────────────────────────────
    ch12_corrections = {
        **COMMON_CORRECTIONS,
        # Грамматика: неправильный падеж в футере (творительный → родительный)
        "Д. В. Щедровицким «Введение в Ветхий Завет»":
        "Д. В. Щедровицкого «Введение в Ветхий Завет»",
        "Курсом Чудес,": "Курса Чудес,",
    }
    chapters_to_publish.append(publish_chapter(
        src_path=HTML_SRC / "12.html",
        chapter_name="Глава 12",
        corrections=ch12_corrections,
        header_right="Книга 4 · Радикальное исцеление души · Том 1",
        header_left="Глава 12 · Доминанта судьбы",
    ))

    # ── Глава 13 ──────────────────────────────────────
    ch13_corrections = {
        **COMMON_CORRECTIONS,
        # Грамматика: переключение лица (он → ты) в медитации
        "И когда он подходит — Голос.": "И когда ты подходишь — Голос.",
        # Неполное название на титульной странице
        "Моисей у Купины": "Моисей у Неопалимой Купины",
    }
    chapters_to_publish.append(publish_chapter(
        src_path=HTML_SRC / "13.html",
        chapter_name="Глава 13",
        corrections=ch13_corrections,
        header_right="Книга 4 · Радикальное исцеление души · Том 1",
        header_left="Глава 13 · Практикум: вне времени и пространства",
    ))

    generate_pdfs(chapters_to_publish)
