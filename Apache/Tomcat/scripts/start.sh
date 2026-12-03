#!/usr/bin/env bash
set -euo pipefail

root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
if (($# < 1)); then
    echo "Usage: $0 CVE [--mode vulnerable|fixed] [--proxy URL]" >&2
    exit 2
fi
cve=$(printf '%s' "$1" | tr '[:lower:]' '[:upper:]'); shift
mode=vulnerable
proxy=
while (($#)); do
    case "$1" in
        --mode) (($# >= 2)) || { echo 'Missing mode' >&2; exit 2; }; mode=$2; shift 2 ;;
        --proxy) (($# >= 2)) || { echo 'Missing proxy URL' >&2; exit 2; }; proxy=$2; shift 2 ;;
        *) echo "Unknown option: $1" >&2; exit 2 ;;
    esac
done
case "$mode" in vulnerable|fixed) ;; *) echo "Invalid mode: $mode" >&2; exit 2 ;; esac
case_file="$root/cases/$cve/compose.yml"
[[ -f "$case_file" ]] || { echo "Unknown CVE: $cve" >&2; exit 2; }
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) default_python=python ;; *) default_python=python3 ;; esac
python_cmd=${PYTHON:-$default_python}
if [[ -n "$proxy" ]]; then
    "$python_cmd" "$root/scripts/prepare.py" "$cve" "$mode" --proxy "$proxy"
elif ! "$python_cmd" "$root/scripts/prepare.py" "$cve" "$mode"; then
    echo 'Direct download failed; retrying via http://127.0.0.1:10808' >&2
    "$python_cmd" "$root/scripts/prepare.py" "$cve" "$mode" --proxy http://127.0.0.1:10808
fi
docker compose -f "$case_file" --profile "$mode" up -d --build
docker compose -f "$case_file" ps
