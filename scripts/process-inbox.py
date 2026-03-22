#!/usr/bin/env python3
"""Пайплайн обработки новых книг: inbox -> markdown chapters -> vector index.

Процесс:
1. Сканирует inbox/ на наличие файлов (PDF, DOCX, EPUB и т.д.)
2. Конвертирует в markdown (markitdown, fallback pypdfium2 для PDF)
3. Автоматически разбивает на главы
4. Сохраняет в sources/markdown/<slug>/
5. Перемещает оригинал в sources/originals/
6. Запускает индексацию
"""

import argparse
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
INBOX_DIR = PROJECT_ROOT / "inbox"
SOURCES_DIR = PROJECT_ROOT / "sources" / "markdown"
ORIGINALS_DIR = PROJECT_ROOT / "sources" / "originals"

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".doc", ".epub", ".pptx", ".xlsx", ".xls", ".html", ".htm", ".rtf"}

# Паттерны для определения начала главы
CHAPTER_PATTERNS = [
    # Markdown заголовки с "Глава"
    re.compile(r'^#{1,2}\s+[Гг]лава\s+\d+', re.MULTILINE),
    # "Глава N" в начале строки (без markdown #)
    re.compile(r'^[Гг][Лл][Аа][Вв][Аа]\s+(\d+|[IVXLCDM]+)', re.MULTILINE),
    # "Chapter N"
    re.compile(r'^#{0,2}\s*[Cc]hapter\s+\d+', re.MULTILINE),
    # "Урок N" / "Часть N"
    re.compile(r'^#{0,2}\s*[Уу]рок\s+\d+', re.MULTILINE),
    re.compile(r'^#{0,2}\s*[Чч]асть\s+\d+', re.MULTILINE),
    # Numbered headers: "# 1.", "## 2."
    re.compile(r'^#{1,2}\s+\d+\.', re.MULTILINE),
]

_TRANSLIT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ж": "zh",
    "з": "z", "и": "i", "й": "j", "к": "k", "л": "l", "м": "m", "н": "n",
    "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f",
    "х": "h", "ц": "c", "ч": "ch", "ш": "sh", "щ": "sch", "ъ": "", "ы": "y",
    "ь": "", "э": "e", "ю": "yu", "я": "ya", "ё": "yo",
}


def transliterate(text: str) -> str:
    result = []
    for ch in text:
        low = ch.lower()
        if low in _TRANSLIT:
            result.append(_TRANSLIT[low])
        else:
            result.append(ch.lower())
    return "".join(result)


def make_slug(name: str) -> str:
    """Создает slug из имени файла для папки."""
    # Убираем расширение
    name = Path(name).stem
    # Транслитерация
    slug = transliterate(name)
    # Заменяем не-буквы на дефис
    slug = re.sub(r'[^a-z0-9]+', '-', slug)
    slug = slug.strip('-')
    # Ограничиваем длину
    if len(slug) > 60:
        slug = slug[:60].rstrip('-')
    return slug or "unknown"


def make_chapter_slug(title: str) -> str:
    """Создает slug из заголовка главы."""
    slug = transliterate(title.strip())
    slug = re.sub(r'[^a-z0-9]+', '-', slug)
    slug = slug.strip('-')
    if len(slug) > 50:
        slug = slug[:50].rstrip('-')
    return slug or "untitled"


def convert_with_markitdown(filepath: Path) -> str | None:
    """Конвертирует файл через markitdown."""
    try:
        from markitdown import MarkItDown

        mid = MarkItDown()
        result = mid.convert(str(filepath))
        text = result.text_content
        if text and len(text.strip()) > 100:
            return text
        return None
    except Exception as e:
        print(f"    markitdown error: {e}")
        return None


def convert_pdf_with_pypdfium(filepath: Path) -> str | None:
    """Fallback конвертация PDF через pypdfium2."""
    try:
        import pypdfium2 as pdfium

        pdf = pdfium.PdfDocument(str(filepath))
        pages = []
        for page in pdf:
            tp = page.get_textpage()
            text = tp.get_text_range()
            pages.append(text)
            tp.close()
            page.close()
        pdf.close()

        full_text = "\n\n---\n\n".join(pages)
        if len(full_text.strip()) > 100:
            return full_text
        return None
    except Exception as e:
        print(f"    pypdfium2 error: {e}")
        return None


def convert_file(filepath: Path) -> str | None:
    """Конвертирует файл в markdown."""
    print(f"  Конвертация: {filepath.name}")

    # Сначала markitdown
    text = convert_with_markitdown(filepath)
    if text:
        print(f"    OK (markitdown, {len(text)} символов)")
        return text

    # Fallback для PDF
    if filepath.suffix.lower() == ".pdf":
        print("    markitdown не справился, пробуем pypdfium2...")
        text = convert_pdf_with_pypdfium(filepath)
        if text:
            print(f"    OK (pypdfium2, {len(text)} символов)")
            return text

    print("    ОШИБКА: не удалось конвертировать")
    return None


def detect_chapters(text: str) -> list[tuple[str, str]]:
    """Автоматическое определение глав в тексте.

    Returns:
        list of (title, content) tuples
    """
    # Пробуем каждый паттерн, выбираем тот, что даёт больше совпадений
    best_pattern = None
    best_matches = []

    for pattern in CHAPTER_PATTERNS:
        matches = list(pattern.finditer(text))
        if len(matches) >= 2 and len(matches) > len(best_matches):
            best_pattern = pattern
            best_matches = matches

    if not best_matches:
        # Не нашли глав — возвращаем весь текст
        return [("full-text", text)]

    chapters = []
    for i, match in enumerate(best_matches):
        start = match.start()
        end = best_matches[i + 1].start() if i + 1 < len(best_matches) else len(text)

        title_line = match.group(0).strip()
        # Убираем markdown # из заголовка
        title_clean = re.sub(r'^#+\s*', '', title_line).strip()
        content = text[start:end].strip()

        chapters.append((title_clean, content))

    # Проверяем, есть ли текст перед первой главой (предисловие)
    first_start = best_matches[0].start()
    preface = text[:first_start].strip()
    if preface and len(preface) > 200:
        chapters.insert(0, ("predislovie", preface))

    return chapters


def save_chapters(chapters: list[tuple[str, str]], output_dir: Path) -> int:
    """Сохраняет главы в папку."""
    output_dir.mkdir(parents=True, exist_ok=True)

    for i, (title, content) in enumerate(chapters):
        num = f"{i:02d}"
        slug = make_chapter_slug(title)
        filename = f"{num}-{slug}.md"
        filepath = output_dir / filename

        filepath.write_text(content, encoding="utf-8")
        print(f"    {filename} ({len(content)} символов)")

    return len(chapters)


def process_file(filepath: Path, dry: bool = False, keep: bool = False) -> bool:
    """Обрабатывает один файл из inbox."""
    print(f"\n{'='*60}")
    print(f"Файл: {filepath.name}")
    print(f"{'='*60}")

    slug = make_slug(filepath.name)
    output_dir = SOURCES_DIR / slug
    originals_dest = ORIGINALS_DIR / filepath.name

    # Проверяем, не обработан ли уже
    if output_dir.exists() and any(output_dir.iterdir()):
        print(f"  Папка {output_dir.relative_to(PROJECT_ROOT)} уже существует. Пропускаем.")
        return False

    if dry:
        print(f"  [DRY] Slug: {slug}")
        print(f"  [DRY] Выход: {output_dir.relative_to(PROJECT_ROOT)}/")
        print(f"  [DRY] Оригинал -> {originals_dest.relative_to(PROJECT_ROOT)}")
        return True

    # Конвертация
    text = convert_file(filepath)
    if not text:
        return False

    # Разбиение на главы
    chapters = detect_chapters(text)
    print(f"  Найдено глав: {len(chapters)}")

    # Сохранение
    print(f"  Сохранение в {output_dir.relative_to(PROJECT_ROOT)}/:")
    count = save_chapters(chapters, output_dir)

    # Перемещение оригинала
    if not keep:
        ORIGINALS_DIR.mkdir(parents=True, exist_ok=True)
        if originals_dest.exists():
            # Если файл уже есть, добавляем суффикс
            stem = originals_dest.stem
            suffix = originals_dest.suffix
            counter = 1
            while originals_dest.exists():
                originals_dest = ORIGINALS_DIR / f"{stem}_{counter}{suffix}"
                counter += 1
        shutil.move(str(filepath), str(originals_dest))
        print(f"  Оригинал перемещен в {originals_dest.relative_to(PROJECT_ROOT)}")

    return True


def process_folder(folder: Path, dry: bool = False, keep: bool = False) -> bool:
    """Обрабатывает папку с главами из inbox (каждый файл = отдельная глава)."""
    print(f"\n{'='*60}")
    print(f"Папка: {folder.name}")
    print(f"{'='*60}")

    slug = make_slug(folder.name)
    output_dir = SOURCES_DIR / slug
    originals_dest = ORIGINALS_DIR / folder.name

    # Проверяем, не обработана ли уже
    if output_dir.exists() and any(output_dir.iterdir()):
        print(f"  Папка {output_dir.relative_to(PROJECT_ROOT)} уже существует. Пропускаем.")
        return False

    # Собираем файлы-главы
    chapter_files = sorted(
        f for f in folder.iterdir()
        if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
    )
    if not chapter_files:
        print(f"  Нет поддерживаемых файлов в папке. Пропускаем.")
        return False

    print(f"  Файлов-глав: {len(chapter_files)}")
    for cf in chapter_files:
        print(f"    - {cf.name}")

    if dry:
        print(f"  [DRY] Slug: {slug}")
        print(f"  [DRY] Выход: {output_dir.relative_to(PROJECT_ROOT)}/")
        print(f"  [DRY] Оригинал -> {originals_dest.relative_to(PROJECT_ROOT)}")
        return True

    output_dir.mkdir(parents=True, exist_ok=True)
    total_chapters = 0

    for i, cf in enumerate(chapter_files):
        text = convert_file(cf)
        if not text:
            print(f"    ПРОПУСК: не удалось конвертировать {cf.name}")
            continue

        num = f"{i:02d}"
        slug_ch = make_chapter_slug(cf.stem)
        filename = f"{num}-{slug_ch}.md"
        filepath = output_dir / filename
        filepath.write_text(text, encoding="utf-8")
        print(f"    {filename} ({len(text)} символов)")
        total_chapters += 1

    print(f"  Сохранено глав: {total_chapters}")

    # Перемещение оригинальной папки
    if not keep:
        ORIGINALS_DIR.mkdir(parents=True, exist_ok=True)
        dest = originals_dest
        if dest.exists():
            counter = 1
            while dest.exists():
                dest = ORIGINALS_DIR / f"{folder.name}_{counter}"
                counter += 1
        shutil.move(str(folder), str(dest))
        print(f"  Оригинал перемещен в {dest.relative_to(PROJECT_ROOT)}")

    return True


def main():
    parser = argparse.ArgumentParser(description="Обработка книг из inbox")
    parser.add_argument("--dry", action="store_true",
                        help="Показать что будет сделано, без изменений")
    parser.add_argument("--no-index", action="store_true",
                        help="Не запускать индексацию после обработки")
    parser.add_argument("--keep", action="store_true",
                        help="Не перемещать оригинал из inbox")
    args = parser.parse_args()

    if not INBOX_DIR.exists():
        INBOX_DIR.mkdir(parents=True)
        print(f"Создана папка inbox/. Положите туда книги для обработки.")
        return

    # Ищем файлы и папки
    files = []
    folders = []
    for f in sorted(INBOX_DIR.iterdir()):
        if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS:
            files.append(f)
        elif f.is_dir() and not f.name.startswith('.'):
            folders.append(f)

    if not files and not folders:
        print("inbox/ пуста. Положите туда книги (PDF, DOCX, EPUB...).")
        return

    if files:
        print(f"Найдено файлов в inbox: {len(files)}")
        for f in files:
            print(f"  - {f.name} ({f.stat().st_size / 1024 / 1024:.1f} MB)")
    if folders:
        print(f"Найдено папок с главами: {len(folders)}")
        for d in folders:
            n = sum(1 for f in d.iterdir() if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS)
            print(f"  - {d.name}/ ({n} файлов)")

    # Обработка
    processed = 0
    for f in files:
        if process_file(f, dry=args.dry, keep=args.keep):
            processed += 1
    for d in folders:
        if process_folder(d, dry=args.dry, keep=args.keep):
            processed += 1

    if args.dry:
        print(f"\n[DRY] Будет обработано: {processed} файлов")
        return

    print(f"\nОбработано файлов: {processed}")

    # Индексация
    if processed > 0 and not args.no_index:
        print("\nЗапуск индексации...")
        ingest_script = PROJECT_ROOT / "scripts" / "ingest-sources.py"
        subprocess.run(
            [sys.executable, "-u", str(ingest_script)],
            cwd=str(PROJECT_ROOT),
        )


if __name__ == "__main__":
    main()
