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
#   --3mf FILE        also pack the plaques into an OrcaSlicer project, 2 per plate,
#                     with the filament changes set (see make_3mf.py --help)
#   --settings-from PROJECT.3mf   with --3mf: reuse the printer/process/filament settings
#                     from a project you saved in Orca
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

argparse 'h/help' 'u/units=' 'd/dest=' 'venv=' 'venv-dir=' 's/stake=' '3mf=' 'settings-from=' -- $argv
or begin
    echo "Run  fish build_stake.fish --help  for usage."
    exit 1
end
if set -q _flag_help
    sed -n '2,20p' (status filename) | string replace -r '^# ?' ''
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
set -l stls
for unit in $list
    set -l text $unit
    set -q _flag_stake; and set text "$unit|$_flag_stake"
    echo "Building: $unit"
    set -l saved ($python $here/build_sign.py --text "$text" --dest $dest $extra | string replace -rf '^saved: ' '')
    if test $pipestatus[1] -eq 0; and test -n "$saved"
        set built (math $built + 1)
        set -a stls $saved
    else
        echo "FAILED: $unit"
        set -a failed $unit
    end
end

echo
echo "Built $built of "(count $list)" plaques in $dest"
if set -q _flag_3mf; and test (count $stls) -gt 0
    echo
    set -l mk_opts
    set -q _flag_settings_from; and set mk_opts --settings-from (_abs $_flag_settings_from $PWD)
    $python $here/make_3mf.py --out (_abs $_flag_3mf $PWD) $mk_opts $stls
    or set -a failed "(3MF project)"
end
if test (count $failed) -gt 0
    echo "Failed:"
    printf '  %s\n' $failed
    exit 1
end
