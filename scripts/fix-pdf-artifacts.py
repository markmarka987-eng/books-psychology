#!/usr/bin/env python3
"""
Fix PDF extraction artifacts in markdown files.

Artifacts handled:
1. Doubled letters in headers (every char doubled): ММааррккк -> Марк
2. Doubled commas: ,, -> ,
3. Footer lines: "Призвание и путь целителя Школа Духовной Психологии"
4. Standalone page numbers (1-4 digit numbers on their own line)
5. Duplicate consecutive non-blank lines
6. Repeated title block at file start
7. Excessive --- separators (collapse multiple into one)
"""

import re
import sys
import os
from pathlib import Path


def fix_doubled_letters(text: str) -> str:
    """
    Fix words where every character is doubled.
    E.g. "ММааррккк" -> "Марк"

    Detection: a "word" (sequence of word chars) where it can be split into
    pairs of identical characters (length is even, char[0]==char[1], char[2]==char[3], etc.)
    Minimum length 4 (i.e. at least 2 original chars) to avoid false positives.
    """
    def is_fully_doubled(word: str) -> bool:
        if len(word) < 4 or len(word) % 2 != 0:
            return False
        for i in range(0, len(word), 2):
            if word[i] != word[i + 1]:
                return False
        return True

    def undouble(word: str) -> str:
        return ''.join(word[i] for i in range(0, len(word), 2))

    # Process each word-like token, preserving non-word chars
    def replace_word(m):
        w = m.group(0)
        if is_fully_doubled(w):
            return undouble(w)
        return w

    return re.sub(r'[\w\u0400-\u04FF]+', replace_word, text)


def fix_doubled_commas(text: str) -> str:
    """Replace ,, with ,"""
    return text.replace(',,', ',')


def remove_footer_lines(text: str) -> str:
    """Remove the repeating PDF footer line (standalone or inline with special chars)."""
    lines = text.split('\n')
    result = []
    footer = 'Призвание и путь целителя Школа Духовной Психологии'
    for line in lines:
        stripped = line.strip()
        if stripped == footer:
            continue
        # Handle inline footer merged with text (e.g. "разде\uFFFEПризвание и путь...")
        if footer in line:
            line = line.replace(footer, '')
            # Also clean up replacement characters left behind
            line = line.replace('\uFFFE', '')
            line = line.rstrip()
        result.append(line)
    return '\n'.join(result)


def remove_standalone_page_numbers(text: str) -> str:
    """Remove lines that contain only a page number (1-4 digits)."""
    lines = text.split('\n')
    result = []
    for line in lines:
        stripped = line.strip()
        if re.match(r'^\d{1,4}$', stripped):
            continue
        result.append(line)
    return '\n'.join(result)


def remove_duplicate_consecutive_lines(text: str) -> str:
    """Remove duplicate consecutive non-blank lines."""
    lines = text.split('\n')
    result = []
    prev = None
    for line in lines:
        stripped = line.strip()
        if stripped == '':
            result.append(line)
            prev = None
            continue
        if stripped == prev:
            continue
        result.append(line)
        prev = stripped
    return '\n'.join(result)


def collapse_separators(text: str) -> str:
    """Collapse multiple consecutive --- separators (possibly with blank lines between) into one."""
    # Pattern: ---\n\n---  or ---\n---  repeated
    text = re.sub(r'(\n---\s*\n)(\s*---\s*\n)+', r'\1', text)
    return text


def collapse_blank_lines(text: str) -> str:
    """Collapse 3+ consecutive blank lines into 2."""
    return re.sub(r'\n{4,}', '\n\n\n', text)


def remove_title_block_duplicate(text: str) -> str:
    """
    Remove the duplicated title block at the start of files:
    'Призвание / и путь целителя' appearing twice in a row (with possible blank lines).
    """
    text = re.sub(
        r'(Призвание\s*\n+\s*и путь целителя)\s*\n+\s*Призвание\s*\n+\s*и путь целителя',
        r'\1',
        text
    )
    return text


def process_file(filepath: str, dry_run: bool = False) -> dict:
    """Process a single file and return stats."""
    with open(filepath, 'r', encoding='utf-8') as f:
        original = f.read()

    text = original

    # Apply fixes in order
    text = fix_doubled_letters(text)
    text = fix_doubled_commas(text)
    text = remove_footer_lines(text)
    text = remove_standalone_page_numbers(text)
    text = remove_duplicate_consecutive_lines(text)
    text = remove_title_block_duplicate(text)
    text = collapse_separators(text)
    text = collapse_blank_lines(text)

    # Strip trailing whitespace
    text = text.rstrip() + '\n'

    changed = text != original
    stats = {
        'file': os.path.basename(filepath),
        'changed': changed,
        'orig_lines': original.count('\n'),
        'new_lines': text.count('\n'),
        'removed_lines': original.count('\n') - text.count('\n'),
    }

    if changed and not dry_run:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(text)

    return stats


def main():
    if len(sys.argv) < 2:
        print("Usage: python fix-pdf-artifacts.py <directory> [--dry]")
        sys.exit(1)

    directory = sys.argv[1]
    dry_run = '--dry' in sys.argv

    if dry_run:
        print("=== DRY RUN (no files will be modified) ===\n")

    md_files = sorted(Path(directory).glob('*.md'))
    if not md_files:
        print(f"No .md files found in {directory}")
        sys.exit(1)

    print(f"Processing {len(md_files)} files in {directory}\n")

    total_removed = 0
    for filepath in md_files:
        stats = process_file(str(filepath), dry_run=dry_run)
        status = "CHANGED" if stats['changed'] else "no change"
        print(f"  {stats['file']}: {status} ({stats['removed_lines']} lines removed, "
              f"{stats['orig_lines']} -> {stats['new_lines']})")
        total_removed += stats['removed_lines']

    print(f"\nTotal lines removed: {total_removed}")
    if dry_run:
        print("\n(Dry run — no files were modified)")


if __name__ == '__main__':
    main()
