#!/usr/bin/env bash
# One-time setup: creates a Python virtual environment and installs requirements.txt.
# Usage:  bash setup.sh                       (environment goes in ~/plaque-env)
#         bash setup.sh --venv-dir ~/envs     (environment goes in ~/envs/plaque-env)
set -e
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
venv_dir="$HOME"

usage() { echo "Usage: bash setup.sh [--venv-dir DIR]"; echo "  --venv-dir DIR   parent folder for the plaque-env environment (default: ~)"; }
while [ $# -gt 0 ]; do
    case "$1" in
        -d|--venv-dir)  [ -n "$2" ] || { usage; exit 1; }; venv_dir="$2"; shift 2 ;;
        --venv-dir=*)   venv_dir="${1#*=}"; shift ;;
        -h|--help)   usage; exit 0 ;;
        *)           echo "Unknown option: $1"; usage; exit 1 ;;
    esac
done
venv_dir="${venv_dir/#\~/$HOME}"
venv_dir="${venv_dir%/}"
if [ ! -d "$venv_dir" ]; then
    echo "Creating folder $venv_dir ..."
    mkdir -p "$venv_dir"
fi
venv="$venv_dir/plaque-env"

if ! command -v python >/dev/null 2>&1; then
    echo "Python not found. Install it with:  sudo pacman -S --needed python"
    exit 1
fi

if [ ! -d "$venv" ]; then
    echo "Creating virtual environment in $venv ..."
    python -m venv "$venv"
else
    echo "Using existing virtual environment in $venv"
fi

"$venv/bin/python" -m pip install --upgrade pip
if ! "$venv/bin/python" -m pip install -r "$here/requirements.txt"; then
    echo
    echo "Install failed. If the error mentions building a wheel, run:"
    echo "  sudo pacman -S --needed base-devel cmake"
    echo "then run this script again."
    exit 1
fi

echo
echo "Setup complete. To use the generator:"
echo "  source $venv/bin/activate"
echo "  python $here/build_sign.py --text \"Your Ward\" --dest ~/Documents/Plaques"
