#!/bin/sh
# Copy to a private temporary directory: also works from many noexec USB mounts.
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
bits=$(getconf LONG_BIT 2>/dev/null || echo unknown)
case "$(uname -m):$bits" in
    x86_64:64|amd64:64) target=Linux-x64 ;;
    x86_64:32|i?86:32) target=Linux-x86 ;;
    *) echo "Architecture non incluse / Unsupported architecture: $(uname -m) ($bits)" >&2; exit 1 ;;
esac
binary="$root/$target/TuxAdvisor"
if [ ! -f "$binary" ]; then
    echo "Exécutable absent / Missing executable: $binary" >&2
    exit 1
fi
temp=$(mktemp -d "${TMPDIR:-/tmp}/tuxadvisor.XXXXXXXX")
trap 'rm -rf -- "$temp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
cp -- "$binary" "$temp/TuxAdvisor"
chmod 700 "$temp/TuxAdvisor"
export TUXADVISOR_PORTABLE_ROOT="$root"
if "$temp/TuxAdvisor" "$@"; then
    exit 0
else
    result=$?
    echo "Échec de lancement / Launch failed ($result)." >&2
    echo "Voir / See README-Portable.md (glibc >= 2.36, écran / display, TMPDIR exécutable)." >&2
    exit "$result"
fi
