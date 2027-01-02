#!/bin/sh
set -eu
cd "$(dirname "$0")"
if command -v python3 >/dev/null 2>&1 && ! python3 -c 'import tkinter' 2>/dev/null; then
    echo 'Tkinter manquant / missing. Debian, Ubuntu, Kubuntu: sudo apt install python3-tk'
    echo 'Fedora: sudo dnf install python3-tkinter; Arch: sudo pacman -S tk'
    exit 1
fi
exec sh Lancer-TuxAdvisor.sh --gui "$@"
