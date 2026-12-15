#!/usr/bin/env fish
# One-time setup: creates a Python virtual environment and installs requirements.txt.
# Usage:  fish setup.fish                       (environment goes in ~/plaque-env)
#         fish setup.fish --venv-dir ~/envs     (environment goes in ~/envs/plaque-env)

set -l here (dirname (realpath (status filename)))

argparse 'h/help' 'd/venv-dir=' -- $argv
or begin
    echo "Usage: fish setup.fish [--venv-dir DIR]"
    exit 1
end
if set -q _flag_help
    echo "Usage: fish setup.fish [--venv-dir DIR]"
    echo "  --venv-dir DIR   parent folder for the plaque-env environment (default: ~)"
    exit 0
end

set -l venv_dir $HOME
if set -q _flag_venv_dir
    set venv_dir (string replace -r '^~' $HOME -- $_flag_venv_dir)
end
set venv_dir (string trim -r -c / -- $venv_dir)
if not test -d $venv_dir
    echo "Creating folder $venv_dir ..."
    mkdir -p $venv_dir; or exit 1
end
set -l venv $venv_dir/plaque-env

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
