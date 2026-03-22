# Книги по психологии

Рабочее пространство для со-авторства и написания книг с помощью AI. Каждая книга — отдельная папка в `book/`. Внешние источники хранятся в `sources/`. Проект также является Obsidian-хранилищем.

## Необходимые инструменты

- **WSL (Windows Subsystem for Linux)** — открыть PowerShell от имени администратора и выполнить:
  ```powershell
  wsl --install
  ```
  После установки перезагрузить компьютер. Подробнее: [Установка WSL](https://learn.microsoft.com/ru-ru/windows/wsl/install)
- **Git** — [Установка Git для Windows](https://git-scm.com/downloads/win)
- **Node.js** — [Скачать Node.js](https://nodejs.org/)
- **Plannotator** — установка одной командой:
  ```bash
  curl -fsSL https://plannotator.ai/install.sh | bash
  ```

## Структура проекта

```
papa-book/
├── CLAUDE.md               # Инструкции для AI-ассистента
├── scripts/
│   └── convert-sources.sh  # Конвертация оригиналов в markdown
├── book/                   # Текст книги/реферата
│   ├── outline.md          # План
│   ├── chapters/           # Главы в формате .md
│   └── README.md           # Описание текущей работы
└── sources/
    ├── originals/          # Оригинальные файлы (pdf, docx, epub и т.д.)
    └── markdown/           # Markdown-версии источников
```

## Добавление нового источника

1. Скопировать оригинальный файл (pdf/docx/epub) в `sources/originals/`
2. Запустить конвертацию:
   ```bash
   ./scripts/convert-sources.sh
   ```

Скрипт находит файлы без соответствующего `.md` и конвертирует через `markitdown`.

Флаги:
- `--force` — переконвертировать все
- `--dry` — показать что будет сделано

## Рабочий процесс написания

1. Искать релевантные фрагменты в источниках (`sources/markdown/`)
2. Писать главы в `book/chapters/`, ссылаясь на источники
3. Каждая глава — отдельный `.md` файл с нумерацией: `01-intro.md`, `02-chapter.md` и т.д.
