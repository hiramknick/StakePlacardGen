#!/usr/bin/env fish
# Build one plaque STL for every unit listed in a units file.
#
# Usage:  fish build_stake.fish [options] [-- extra build_sign.py options]
#
#   --units FILE      unit list, one per line        (default: ./usage/PowderSprings.txt)
#   --dest DIR        where to save the STLs         (default: ./usage/Plaques/PowderSprings-Stake)
#   --venv PATH       the virtual environment folder itself, e.g. ~/Projects/venv_home/plaque-env
#   --venv-dir DIR    parent folder of plaque-env    (default: the active environment, else ~)
#   --stake "NAME"    add NAME as a line under every unit
#   -h, --help        show this help
#
# Default paths are relative to this script's folder; paths you pass are relative
# to where you run the command. Anything after -- goes straight to build_sign.py,
# e.g.  fish build_stake.fish -- --no-cap-highlight --width 185

set -l here (dirname (realpath (status filename)))

# split off pass-through options after --
set -l extra
set -l idx (contains -i -- -- $argv)
if test -n "$idx"
    set extra $argv[(math $idx + 1)..-1]
    if test $idx -gt 1
        set argv $argv[1..(math $idx - 1)]
    else
        set argv
    end
end

argparse 'h/help' 'u/units=' 'd/dest=' 'venv=' 'venv-dir=' 's/stake=' -- $argv
or begin
    echo "Run  fish build_stake.fish --help  for usage."
    exit 1
end
if set -q _flag_help
    sed -n '2,16p' (status filename) | string replace -r '^# ?' ''
    exit 0
end

function _abs --argument-names p base
    set p (string replace -r '^~' $HOME -- $p)
    if string match -q -- '/*' $p
        echo $p
    else
        echo $base/(string replace -r '^\./' '' -- $p)
    end
end

set -l units $here/usage/PowderSprings.txt
set -l dest $here/usage/Plaques/PowderSprings-Stake
set -l venv_dir $HOME
set -q _flag_units; and set units (_abs $_flag_units $PWD)
set -q _flag_dest; and set dest (_abs $_flag_dest $PWD)
set -q _flag_venv_dir; and set venv_dir (_abs $_flag_venv_dir $PWD)
# which Python: --venv, else --venv-dir, else the active environment, else ~/plaque-env
set -l venv (string trim -r -c / -- $venv_dir)/plaque-env
if set -q _flag_venv
    set venv (string trim -r -c / -- (_abs $_flag_venv $PWD))
else if not set -q _flag_venv_dir; and set -q VIRTUAL_ENV; and test -x "$VIRTUAL_ENV/bin/python"
    set venv $VIRTUAL_ENV
end
set -l python $venv/bin/python

if not test -x $python
    echo "No Python environment found at $venv"
    echo "Either activate your environment first (source PATH/plaque-env/bin/activate.fish),"
    echo "pass --venv with the environment folder, or create one with:  fish setup.fish"
    exit 1
end
if not test -f $units
    echo "Unit list not found: $units"
    exit 1
end

set -l list (string match -rv '^\s*(#|$)' < $units | string trim)
if test (count $list) -eq 0
    echo "No units in $units"
    exit 1
end

echo "Python: $python"
echo "Units:  $units  ("(count $list)" units)"
echo "Output: $dest"
echo

set -l built 0
set -l failed
for unit in $list
    set -l text $unit
    set -q _flag_stake; and set text "$unit|$_flag_stake"
    echo "Building: $unit"
    if $python $here/build_sign.py --text "$text" --dest $dest $extra >/dev/null
        set built (math $built + 1)
    else
        echo "FAILED: $unit"
        set -a failed $unit
    end
end

echo
echo "Built $built of "(count $list)" plaques in $dest"
if test (count $failed) -gt 0
    echo "Failed:"
    printf '  %s\n' $failed
    exit 1
end
