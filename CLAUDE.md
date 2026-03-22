# Проект: Книги по психологии

## Описание
Рабочее пространство для со-авторства и написания книг. Каждая книга -- отдельная папка в `book/`. Внешние источники хранятся в `sources/`. Проект также является Obsidian-хранилищем.

## Начало сессии
В начале каждой сессии проверь `git status`. Если есть незакоммиченные изменения -- предложи пользователю сделать коммит предыдущей работы, прежде чем продолжать.

## Пользователь
Твой пользователь не программист (хотя имеет инженерный бекграунд).

## Структура проекта

```
project/
├── CLAUDE.md                  # Этот файл
├── inbox/                     # Сюда кладём новые книги для обработки
├── scripts/
│   ├── process-inbox.py       # Полный пайплайн: inbox -> markdown -> индекс
│   ├── ingest-sources.py      # Индексация в векторную БД (numpy)
│   ├── search-sources.py      # Семантический поиск по источникам
│   └── convert-sources.sh     # Конвертация оригиналов в markdown (legacy)
├── book/                      # Текст книги/реферата
│   ├── outline.md             # План
│   ├── chapters/              # Главы в формате .md
│   └── README.md              # Описание текущей работы
├── sources/
│   ├── originals/             # Оригинальные файлы (pdf, docx, epub и т.д.)
│   └── markdown/              # Markdown-версии источников (по папкам-коллекциям)
└── .vectorindex/              # Numpy-эмбеддинги для поиска (gitignored)
```

## Добавление нового источника (рекомендуемый способ)

1. Положить книгу (PDF, DOCX, EPUB) в `inbox/`
2. Запустить обработку: `python scripts/process-inbox.py` или скилл `/process-books`

Скрипт автоматически:
- Конвертирует в markdown (markitdown, fallback pypdfium2 для PDF)
- Разобьёт на главы (по паттернам: Глава N, Chapter N, Урок N и т.д.)
- Сохранит главы в `sources/markdown/<slug-книги>/`
- Переместит оригинал в `sources/originals/`
- Запустит индексацию в векторную БД

Флаги: `--dry` (показать что будет), `--no-index` (без индексации), `--keep` (не перемещать оригинал).

### Ручная конвертация (fallback)

Если автоматика не справилась с PDF -- конвертировать через `pypdfium2`:
```python
import pypdfium2 as pdfium
pdf = pdfium.PdfDocument('sources/originals/file.pdf')
for page in pdf:
    print(page.get_textpage().get_text_range())
```
Затем оформить результат в markdown и сохранить в `sources/markdown/`.

## Векторный поиск по источникам

Хранилище: numpy-эмбеддинги (`.vectorindex/`). Модель: Qwen3-Embedding-0.6B (локально).

**Индексация** (после добавления новых источников):
```bash
python scripts/ingest-sources.py          # только новые/изменённые файлы
python scripts/ingest-sources.py --force   # полная переиндексация
python scripts/ingest-sources.py --only general  # только одну коллекцию
```

**Поиск** (или используй скилл `/search`):
```bash
python scripts/search-sources.py "запрос" --top-k 7
python scripts/search-sources.py --list    # показать коллекции
```

Зависимости: `pip install sentence-transformers numpy torch markitdown pypdfium2`.

Бинарные файлы разумного объема (<=20MB) могут храниться в гит. Добавляем в .gitignore только если объем совсем неадекватный.

## Рабочий процесс написания

1. Искать релевантные фрагменты в источниках -- через векторный поиск (`/search`) или напрямую в `sources/markdown/`
2. Писать главы в `book/chapters/`, ссылаясь на источники
3. Каждая глава -- отдельный `.md` файл с нумерацией: `01-intro.md`, `02-chapter.md` и т.д.

## Проактивность
Если в процессе работы ты обнаружил улучшения процесса, создал полезные скрипты или инструменты -- предложи обновить этот файл. Держи CLAUDE.md актуальным и лаконичным (до 200-250 строк).
