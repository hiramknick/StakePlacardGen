#!/usr/bin/env bash
# One-time setup: creates a Python virtual environment and installs requirements.txt.
# Usage:  bash setup.sh            (environment goes in ~/plaque-env)
#         bash setup.sh ~/my-env   (or choose another location)
set -e
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
venv="${1:-$HOME/plaque-env}"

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
