#!/usr/bin/env bash
set -euo pipefail
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) ;; *) echo 'Host mode currently requires Windows and Git Bash.' >&2; exit 1 ;; esac
if (($# < 1)); then echo "Usage: $0 CVE [--mode vulnerable|fixed|both] [--proxy URL]" >&2; exit 2; fi
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cve=$(printf '%s' "$1" | tr '[:lower:]' '[:upper:]'); shift
mode=both
proxy=
while (($#)); do
    case "$1" in
        --mode) (($# >= 2)) || { echo 'Missing mode' >&2; exit 2; }; mode=$2; shift 2 ;;
        --proxy) (($# >= 2)) || { echo 'Missing proxy URL' >&2; exit 2; }; proxy=$2; shift 2 ;;
        *) echo "Unknown option: $1" >&2; exit 2 ;;
    esac
done
case "$mode" in vulnerable|fixed|both) ;; *) echo "Invalid mode: $mode" >&2; exit 2 ;; esac
[[ -f "$root/cases/$cve/case.json" ]] || { echo "Unknown CVE: $cve" >&2; exit 2; }
python_cmd=${PYTHON:-python}
if [[ "$mode" == both ]]; then modes=(vulnerable fixed); else modes=("$mode"); fi
for current in "${modes[@]}"; do
    if [[ -n "$proxy" ]]; then
        "$python_cmd" "$root/scripts/prepare.py" "$cve" "$current" --proxy "$proxy"
    elif ! "$python_cmd" "$root/scripts/prepare.py" "$cve" "$current"; then
        echo 'Direct download failed; retrying via http://127.0.0.1:10808' >&2
        "$python_cmd" "$root/scripts/prepare.py" "$cve" "$current" --proxy http://127.0.0.1:10808
    fi
done
"$python_cmd" "$root/scripts/host_lab.py" start "$cve" "$mode"
