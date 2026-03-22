#!/usr/bin/env python3
"""Семантический поиск по проиндексированным источникам (numpy-хранилище).

Поддерживает поиск по конкретной коллекции (--collection) или по всем сразу.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

PROJECT_ROOT = Path(__file__).resolve().parent.parent
INDEX_DIR = PROJECT_ROOT / ".vectorindex"
MODEL_NAME = "Qwen/Qwen3-Embedding-0.6B"


def load_collection(col_dir: Path) -> tuple[list[dict], np.ndarray] | None:
    emb_file = col_dir / "embeddings.npy"
    meta_file = col_dir / "metadata.json"
    if not emb_file.exists() or not meta_file.exists():
        return None
    embeddings = np.load(emb_file)
    metadata = json.loads(meta_file.read_text(encoding="utf-8"))
    return metadata, embeddings


def main():
    parser = argparse.ArgumentParser(description="Поиск по источникам книг")
    parser.add_argument("query", nargs="?", help="Поисковый запрос")
    parser.add_argument("--top-k", type=int, default=5, help="Количество результатов (по умолчанию 5)")
    parser.add_argument("--collection", "-c", type=str, default=None,
                        help="Искать только в этой коллекции")
    parser.add_argument("--list", action="store_true", help="Показать доступные коллекции и выйти")
    args = parser.parse_args()

    if not INDEX_DIR.exists():
        print("Индекс не найден. Сначала запустите: python scripts/ingest-sources.py")
        sys.exit(1)

    # Собираем коллекции
    collections = {}
    for d in sorted(INDEX_DIR.iterdir()):
        if d.is_dir():
            data = load_collection(d)
            if data:
                collections[d.name] = data

    if not collections:
        print("Нет коллекций. Запустите: python scripts/ingest-sources.py")
        sys.exit(1)

    if args.list:
        print("Доступные коллекции:")
        for name, (meta, _) in collections.items():
            print(f"  {name}: {len(meta)} чанков")
        return

    if not args.query:
        parser.print_help()
        sys.exit(1)

    # Загрузка модели и генерация эмбеддинга запроса
    model = SentenceTransformer(MODEL_NAME)
    query_embedding = model.encode([args.query], normalize_embeddings=True)[0]

    # Определяем в каких коллекциях искать
    if args.collection:
        if args.collection not in collections:
            print(f"Коллекция '{args.collection}' не найдена. Доступные: {', '.join(sorted(collections))}")
            sys.exit(1)
        target = {args.collection: collections[args.collection]}
    else:
        target = collections

    # Поиск: cosine similarity = dot product (вектора нормализованы)
    all_results = []
    for col_name, (metadata, embeddings) in target.items():
        scores = embeddings @ query_embedding  # (N,)
        top_indices = np.argsort(scores)[::-1][:args.top_k]

        for idx in top_indices:
            all_results.append({
                "collection": col_name,
                "text": metadata[idx]["text"],
                "source": metadata[idx]["source"],
                "chunk_index": metadata[idx].get("chunk_index", "?"),
                "score": float(scores[idx]),
            })

    # Сортируем по релевантности и берём top-k
    all_results.sort(key=lambda x: x["score"], reverse=True)
    top_results = all_results[:args.top_k]

    if not top_results:
        print("Ничего не найдено.")
        return

    print(f"## Результаты поиска: «{args.query}»\n")

    for i, r in enumerate(top_results, 1):
        print(f"### {i}. [{r['collection']}] {r['source']} (чанк {r['chunk_index']}, score: {r['score']:.3f})\n")
        print(r["text"])
        print("\n---\n")


if __name__ == "__main__":
    main()
