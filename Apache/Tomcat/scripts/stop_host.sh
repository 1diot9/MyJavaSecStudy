#!/usr/bin/env bash
set -euo pipefail
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) ;; *) echo 'Host mode currently requires Windows and Git Bash.' >&2; exit 1 ;; esac
if (($# < 1)); then echo "Usage: $0 CVE [--mode vulnerable|fixed|both]" >&2; exit 2; fi
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cve=$(printf '%s' "$1" | tr '[:lower:]' '[:upper:]'); shift
mode=both
while (($#)); do
    case "$1" in
        --mode) (($# >= 2)) || { echo 'Missing mode' >&2; exit 2; }; mode=$2; shift 2 ;;
        *) echo "Unknown option: $1" >&2; exit 2 ;;
    esac
done
case "$mode" in vulnerable|fixed|both) ;; *) echo "Invalid mode: $mode" >&2; exit 2 ;; esac
"${PYTHON:-python}" "$root/scripts/host_lab.py" stop "$cve" "$mode"
