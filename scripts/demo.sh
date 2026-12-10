#!/usr/bin/env bash
# One minute demo against the live onyx-1 realm. No key, no wallet, free reads only.
# 1. verify a file from this repo (true), 2. change one byte in a temp copy (false), 3. read the totals.
set -euo pipefail
cd "$(dirname "$0")/.."
subject=g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql
task=review:aegis-attest-onyx-1
file=docs/review_onyx_1552732.md
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT

echo "1. The file as attested:"
uv run -q aegis-attest verify --file "$file" --subject "$subject" --task "$task"

echo "2. The same file with one byte appended:"
cp "$file" "$tmp" && printf 'x' >> "$tmp"
uv run -q aegis-attest verify --file "$tmp" --subject "$subject" --task "$task"

echo "3. Ledger totals:"
uv run -q aegis-attest summary
