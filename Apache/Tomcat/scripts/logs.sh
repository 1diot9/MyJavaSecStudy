#!/usr/bin/env bash
set -euo pipefail
if (($# != 1)); then echo "Usage: $0 CVE" >&2; exit 2; fi
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cve=$(printf '%s' "$1" | tr '[:lower:]' '[:upper:]')
case_file="$root/cases/$cve/compose.yml"
[[ -f "$case_file" ]] || { echo "Unknown CVE: $cve" >&2; exit 2; }
docker compose -f "$case_file" --profile vulnerable --profile fixed logs --tail 100 -f
