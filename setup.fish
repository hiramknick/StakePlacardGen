#!/usr/bin/env fish
# One-time setup: creates a Python virtual environment and installs requirements.txt.
# Usage:  fish setup.fish            (environment goes in ~/plaque-env)
#         fish setup.fish ~/my-env   (or choose another location)

set -l here (dirname (realpath (status filename)))
set -l venv ~/plaque-env
if test (count $argv) -ge 1
    set venv $argv[1]
end

if not command -q python
    echo "Python not found. Install it with:  sudo pacman -S --needed python"
    exit 1
end

if not test -d $venv
    echo "Creating virtual environment in $venv ..."
    python -m venv $venv; or exit 1
else
    echo "Using existing virtual environment in $venv"
end

$venv/bin/python -m pip install --upgrade pip
if not $venv/bin/python -m pip install -r $here/requirements.txt
    echo
    echo "Install failed. If the error mentions building a wheel, run:"
    echo "  sudo pacman -S --needed base-devel cmake"
    echo "then run this script again."
    exit 1
end

echo
echo "Setup complete. To use the generator:"
echo "  source $venv/bin/activate.fish"
echo "  python $here/build_sign.py --text \"Your Ward\" --dest ~/Documents/Plaques"
