#!/usr/bin/env zsh
# Build one plaque STL for every unit listed in a units file.
#
# Usage:  zsh build_stake.zsh [options] [-- extra build_sign.py options]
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
# e.g.  zsh build_stake.zsh -- --no-cap-highlight --width 185

emulate -L zsh
setopt err_return no_unset pipe_fail extended_glob

here=${0:A:h}
units=$here/usage/PowderSprings.txt
dest=$here/usage/Plaques/PowderSprings-Stake
venv_dir=$HOME
venv_dir_given=0
venv_path=""
stake=""
threemf=""
settings_from=()
extra=()

_abs() {   # make a path absolute relative to the current folder, expanding ~
    local p=${1/#\~/$HOME}
    [[ $p == /* ]] && print -r -- $p || print -r -- $PWD/${p#./}
}
_usage() { sed -n '2,20p' $here/build_stake.zsh | sed -E 's/^# ?//'; }

while (( $# )); do
    case $1 in
        -u|--units)     units=$(_abs $2); shift 2 ;;
        --units=*)      units=$(_abs ${1#*=}); shift ;;
        -d|--dest)      dest=$(_abs $2); shift 2 ;;
        --dest=*)       dest=$(_abs ${1#*=}); shift ;;
        --venv)         venv_path=$(_abs $2); shift 2 ;;
        --venv=*)       venv_path=$(_abs ${1#*=}); shift ;;
        --venv-dir)     venv_dir=$(_abs $2); venv_dir_given=1; shift 2 ;;
        --venv-dir=*)   venv_dir=$(_abs ${1#*=}); venv_dir_given=1; shift ;;
        --settings-from)    settings_from=(--settings-from "$(_abs $2)"); shift 2 ;;
        --settings-from=*)  settings_from=(--settings-from "$(_abs ${1#*=})"); shift ;;
        --3mf)          threemf=$(_abs $2); shift 2 ;;
        --3mf=*)        threemf=$(_abs ${1#*=}); shift ;;
        -s|--stake)     stake=$2; shift 2 ;;
        --stake=*)      stake=${1#*=}; shift ;;
        -h|--help)      _usage; return 0 2>/dev/null || exit 0 ;;
        --)             shift; extra=("$@"); break ;;
        *)              print -u2 "Unknown option: $1  (try --help)"; exit 1 ;;
    esac
done

# which Python: --venv, else --venv-dir, else the active environment, else ~/plaque-env
venv=${venv_dir%/}/plaque-env
if [[ -n $venv_path ]]; then
    venv=${venv_path%/}
elif (( ! venv_dir_given )) && [[ -n ${VIRTUAL_ENV:-} && -x $VIRTUAL_ENV/bin/python ]]; then
    venv=$VIRTUAL_ENV
fi
python=$venv/bin/python
if [[ ! -x $python ]]; then
    print "No Python environment found at $venv"
    print "Either activate your environment first (source PATH/plaque-env/bin/activate),"
    print "pass --venv with the environment folder, or create one with:  bash setup.sh"
    exit 1
fi
if [[ ! -f $units ]]; then
    print "Unit list not found: $units"
    exit 1
fi

# read the list, skipping blank lines and # comments, trimming spaces
list=()
while IFS= read -r line || [[ -n $line ]]; do
    line=${${line##[[:space:]]#}%%[[:space:]]#}
    [[ -z $line || $line == \#* ]] && continue
    list+=("$line")
done < $units
if (( ${#list} == 0 )); then
    print "No units in $units"
    exit 1
fi

print "Python: $python"
print "Units:  $units  (${#list} units)"
print "Output: $dest"
print

built=0
failed=()
stls=()
for unit in $list; do
    text=$unit
    [[ -n $stake ]] && text="$unit|$stake"
    print "Building: $unit"
    if saved=$($python $here/build_sign.py --text "$text" --dest "$dest" "${extra[@]}" | sed -n 's/^saved: //p') && [[ -n $saved ]]; then
        (( built++ )) || true
        stls+=("$saved")
    else
        print "FAILED: $unit"
        failed+=("$unit")
    fi
done

print
print "Built $built of ${#list} plaques in $dest"
if [[ -n $threemf ]] && (( ${#stls} )); then
    print
    $python $here/make_3mf.py --out "$threemf" "${settings_from[@]}" "${stls[@]}" || failed+=("(3MF project)")
fi
if (( ${#failed} )); then
    print "Failed:"
    printf '  %s\n' "${failed[@]}"
    exit 1
fi
