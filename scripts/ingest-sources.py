#!/usr/bin/env python3
"""Индексация markdown-источников в numpy-хранилище для векторного поиска.

Каждая подпапка sources/markdown/ — отдельная коллекция.
Файлы в корне sources/markdown/ попадают в коллекцию 'general'.
"""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

# Пути
PROJECT_ROOT = Path(__file__).resolve().parent.parent
SOURCES_DIR = PROJECT_ROOT / "sources" / "markdown"
INDEX_DIR = PROJECT_ROOT / ".vectorindex"
HASHES_FILE = INDEX_DIR / "_file_hashes.json"

# Параметры чанкинга
CHUNK_SIZE = 800       # символов
CHUNK_OVERLAP = 200    # символов перехлёста

# Модель
MODEL_NAME = "Qwen/Qwen3-Embedding-0.6B"

# Файлы, исключённые из индексации по умолчанию
DEFAULT_EXCLUDES = [
    "voina-i-mir.md",
    "КУРС ЧУДЕС - 31 ГЛАВ.md",
]

BATCH_SIZE = 64


def compute_file_hash(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def load_saved_hashes() -> dict:
    if HASHES_FILE.exists():
        return json.loads(HASHES_FILE.read_text(encoding="utf-8"))
    return {}


def save_hashes(hashes: dict):
    HASHES_FILE.parent.mkdir(parents=True, exist_ok=True)
    HASHES_FILE.write_text(json.dumps(hashes, ensure_ascii=False, indent=2), encoding="utf-8")


def chunk_text(text: str, source_file: str) -> list[dict]:
    """Разбивает текст на чанки с перехлёстом."""
    chunks = []
    text = text.replace("\r\n", "\n")

    pos = 0
    idx = 0
    while pos < len(text):
        end = pos + CHUNK_SIZE
        chunk_text_slice = text[pos:end]

        if end < len(text):
            last_para = chunk_text_slice.rfind("\n\n")
            if last_para > CHUNK_SIZE // 2:
                end = pos + last_para + 2
                chunk_text_slice = text[pos:end]
            else:
                last_dot = chunk_text_slice.rfind(". ")
                if last_dot > CHUNK_SIZE // 2:
                    end = pos + last_dot + 2
                    chunk_text_slice = text[pos:end]

        chunk_text_slice = chunk_text_slice.strip()
        if chunk_text_slice:
            chunks.append({
                "id": f"{source_file}::chunk_{idx}",
                "text": chunk_text_slice,
                "source": source_file,
                "chunk_index": idx,
                "char_offset": pos,
            })
            idx += 1

        pos = end - CHUNK_OVERLAP
        if pos <= (end - CHUNK_SIZE):
            pos = end

    return chunks


def is_excluded(path: Path, extra_excludes: list[str] | None = None) -> bool:
    name = path.name.lower()
    for excl in DEFAULT_EXCLUDES:
        if excl.lower() in name:
            return True
    if extra_excludes:
        for excl in extra_excludes:
            if excl.lower() in name:
                return True
    return False


def get_collection_name(filepath: Path) -> str:
    """Определяет имя коллекции по расположению файла."""
    rel = filepath.relative_to(SOURCES_DIR)
    if len(rel.parts) > 1:
        return rel.parts[0]
    return "general"


def group_files_by_collection(files: list[Path]) -> dict[str, list[Path]]:
    groups: dict[str, list[Path]] = {}
    for f in files:
        col_name = get_collection_name(f)
        groups.setdefault(col_name, []).append(f)
    return groups


def save_collection(col_name: str, chunks: list[dict], embeddings: np.ndarray):
    """Сохраняет коллекцию на диск: embeddings.npy + metadata.json"""
    col_dir = INDEX_DIR / col_name
    col_dir.mkdir(parents=True, exist_ok=True)

    np.save(col_dir / "embeddings.npy", embeddings)

    metadata = []
    for c in chunks:
        metadata.append({
            "id": c["id"],
            "text": c["text"],
            "source": c["source"],
            "chunk_index": c["chunk_index"],
            "char_offset": c["char_offset"],
        })

    (col_dir / "metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False), encoding="utf-8"
    )


def load_collection(col_name: str) -> tuple[list[dict], np.ndarray] | None:
    """Загружает коллекцию с диска."""
    col_dir = INDEX_DIR / col_name
    emb_file = col_dir / "embeddings.npy"
    meta_file = col_dir / "metadata.json"

    if not emb_file.exists() or not meta_file.exists():
        return None

    embeddings = np.load(emb_file)
    metadata = json.loads(meta_file.read_text(encoding="utf-8"))
    return metadata, embeddings


def main():
    parser = argparse.ArgumentParser(description="Индексация источников (numpy-хранилище)")
    parser.add_argument("--force", action="store_true", help="Переиндексировать все файлы")
    parser.add_argument("--exclude", nargs="*", default=None, help="Файлы для исключения (подстроки)")
    parser.add_argument("--only", type=str, default=None, help="Индексировать только эту коллекцию")
    args = parser.parse_args()

    if not SOURCES_DIR.exists():
        print(f"Директория источников не найдена: {SOURCES_DIR}")
        sys.exit(1)

    # Находим и фильтруем файлы
    all_files = sorted(SOURCES_DIR.rglob("*.md"))
    excluded = [f for f in all_files if is_excluded(f, args.exclude)]
    files = [f for f in all_files if not is_excluded(f, args.exclude)]

    if excluded:
        print(f"Исключено: {', '.join(f.name for f in excluded)}")

    groups = group_files_by_collection(files)

    if args.only:
        if args.only in groups:
            groups = {args.only: groups[args.only]}
        else:
            print(f"Коллекция '{args.only}' не найдена. Доступные: {', '.join(sorted(groups))}")
            sys.exit(1)

    print(f"Найдено {len(files)} файлов в {len(groups)} коллекциях:")
    for name, grp in sorted(groups.items()):
        print(f"  {name}: {len(grp)} файлов")

    # Загружаем модель
    print(f"\nЗагрузка модели {MODEL_NAME}...")
    model = SentenceTransformer(MODEL_NAME)

    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    saved_hashes = {} if args.force else load_saved_hashes()
    current_hashes = dict(saved_hashes)
    grand_total = 0

    for col_name, col_files in sorted(groups.items()):
        # Проверяем, нужна ли переиндексация
        needs_reindex = False
        for f in col_files:
            rel = str(f.relative_to(SOURCES_DIR))
            h = compute_file_hash(f)
            current_hashes[rel] = h
            if args.force or h != saved_hashes.get(rel):
                needs_reindex = True

        if not needs_reindex:
            existing = load_collection(col_name)
            count = len(existing[0]) if existing else 0
            print(f"\n  [{col_name}] все {len(col_files)} файлов актуальны ({count} чанков)")
            grand_total += count
            continue

        print(f"\n  [{col_name}] индексация {len(col_files)} файлов...")

        # Чанкинг всех файлов коллекции
        all_chunks = []
        for i, fpath in enumerate(col_files, 1):
            rel = str(fpath.relative_to(SOURCES_DIR))
            text = fpath.read_text(encoding="utf-8")
            chunks = chunk_text(text, rel)
            print(f"    [{i}/{len(col_files)}] {fpath.name} ({len(chunks)} чанков)")
            all_chunks.extend(chunks)

        if not all_chunks:
            print(f"    [{col_name}] нет чанков")
            continue

        # Эмбеддинги батчами
        print(f"    Генерация эмбеддингов для {len(all_chunks)} чанков...")
        sys.stdout.flush()

        all_embeddings = []
        texts = [c["text"] for c in all_chunks]
        for batch_start in range(0, len(texts), BATCH_SIZE):
            batch = texts[batch_start : batch_start + BATCH_SIZE]
            embs = model.encode(batch, show_progress_bar=False, normalize_embeddings=True)
            all_embeddings.append(embs)
            done = min(batch_start + BATCH_SIZE, len(texts))
            print(f"      {done}/{len(texts)}", flush=True)

        embeddings_matrix = np.vstack(all_embeddings)

        # Сохраняем
        save_collection(col_name, all_chunks, embeddings_matrix)
        print(f"    [{col_name}]: {len(all_chunks)} чанков сохранено")
        grand_total += len(all_chunks)

    save_hashes(current_hashes)
    print(f"\nГотово! Всего: {grand_total} чанков.")

    # Список коллекций
    print("\nКоллекции:")
    for d in sorted(INDEX_DIR.iterdir()):
        if d.is_dir() and (d / "embeddings.npy").exists():
            meta = json.loads((d / "metadata.json").read_text(encoding="utf-8"))
            print(f"  {d.name}: {len(meta)} чанков")


if __name__ == "__main__":
    main()
