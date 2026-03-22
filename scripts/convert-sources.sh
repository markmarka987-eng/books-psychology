#!/usr/bin/env bash
# Конвертирует оригинальные источники (pdf, docx, epub, pptx, xlsx, html)
# из sources/originals/ в markdown в sources/
# Использует markitdown: https://github.com/microsoft/markitdown
#
# Структура:
#   sources/originals/books/some-book.pdf  →  sources/books/some-book.md
#   sources/originals/articles/paper.docx  →  sources/articles/paper.md
#
# Использование:
#   ./scripts/convert-sources.sh          # конвертировать только новые
#   ./scripts/convert-sources.sh --force  # переконвертировать все
#   ./scripts/convert-sources.sh --dry    # показать что будет сделано

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ORIGINALS_DIR="$REPO_ROOT/sources/originals"
OUTPUT_DIR="$REPO_ROOT/sources/markdown"

EXTENSIONS="pdf|docx|doc|epub|pptx|xlsx|xls|html|htm|rtf"

FORCE=false
DRY_RUN=false

for arg in "$@"; do
  case "$arg" in
    --force) FORCE=true ;;
    --dry)   DRY_RUN=true ;;
    *)       echo "Unknown option: $arg"; exit 1 ;;
  esac
done

if ! command -v markitdown &>/dev/null; then
  echo "Error: markitdown not found. Install: pipx install markitdown"
  exit 1
fi

converted=0
skipped=0
failed=0

while IFS= read -r -d '' src_file; do
  # Относительный путь от originals/: books/some-book.pdf
  rel_path="${src_file#"$ORIGINALS_DIR/"}"
  # Путь для markdown: sources/books/some-book.md
  md_path="$OUTPUT_DIR/${rel_path%.*}.md"

  if [[ "$FORCE" == false && -f "$md_path" ]]; then
    skipped=$((skipped + 1))
    continue
  fi

  if [[ "$DRY_RUN" == true ]]; then
    echo "[dry] $rel_path → ${md_path#"$OUTPUT_DIR/"}"
    converted=$((converted + 1))
    continue
  fi

  mkdir -p "$(dirname "$md_path")"
  echo -n "Converting: $rel_path ... "

  if markitdown "$src_file" > "$md_path" 2>/dev/null; then
    echo "ok"
    converted=$((converted + 1))
  else
    echo "FAILED"
    rm -f "$md_path"
    failed=$((failed + 1))
  fi
done < <(find "$ORIGINALS_DIR" -type f | grep -iE "\.($EXTENSIONS)$" | sort -z | tr '\n' '\0')

echo ""
echo "Done: $converted converted, $skipped skipped, $failed failed"

if [[ "$converted" -gt 0 && "$DRY_RUN" == false ]]; then
  echo ""
  echo "Run qmd update to reindex:"
  echo "  nvm use 24 && qmd update && qmd embed"
fi
