# Rejoice in Christ Plaque Generator

Builds a print-ready STL of the *Rejoice in Christ* plaque (manuscript lettering, illuminated "R", temple in an arch) with your own Ward/Unit text underneath the scripture reference.

## 1. One-time setup: Python virtual environment

CachyOS (like other Arch-based systems) blocks `pip` from installing packages system-wide, so the generator runs from its own virtual environment. This keeps all its libraries in one folder and doesn't touch the system Python. The libraries are listed in `requirements.txt`, and a setup script creates the environment and installs them for you.

From inside the `rejoice_plaque` folder:

```fish
# fish (CachyOS default shell)
fish setup.fish
```

```bash
# bash / zsh
bash setup.sh
```

The script:
1. checks that Python is installed (if not: `sudo pacman -S --needed python`),
2. creates the environment as `plaque-env` inside `~`, or inside the folder you give with `--venv-dir`,
3. upgrades `pip` and runs `pip install -r requirements.txt`.

It's safe to run again. It reuses the existing environment and brings the libraries up to date.

### Choosing where the environment goes: `--venv-dir`

| Option | What it does |
|---|---|
| `--venv-dir DIR` (or `-d DIR`) | Parent folder for the environment. It's created as `DIR/plaque-env`; `DIR` is created if it doesn't exist. Default: your home folder, giving `~/plaque-env`. |
| `--help` (or `-h`) | Show usage. |

```fish
fish setup.fish --venv-dir ~/envs      # creates ~/envs/plaque-env
bash setup.sh --venv-dir ~/envs        # same, from bash/zsh
```

If you use a different folder, activate that environment when you build (see section 2). The script prints the exact `source` command when it finishes.

### Doing it by hand

```fish
python -m venv ~/plaque-env
source ~/plaque-env/bin/activate.fish      # bash/zsh: source ~/plaque-env/bin/activate
pip install -r requirements.txt
```

### If the install fails

An error about compiling or building a wheel means one of the libraries has no ready-made package for your Python version. Install the build tools, then run the setup script again:

```fish
sudo pacman -S --needed base-devel cmake
```

## 2. Every time: activate and build

Activate the environment (if you used `--venv-dir`, swap `~` for that folder), then build:

```fish
source ~/plaque-env/bin/activate.fish      # bash/zsh: source ~/plaque-env/bin/activate
cd ~/path/to/rejoice_plaque
python build_sign.py --text "Your Ward|Your Stake" --dest ~/Documents/Plaques
```

That saves `~/Documents/Plaques/Your Ward - Your Stake.stl`.

When you're done, type `deactivate` to leave the environment (or just close the terminal).

## 3. Options

| Option | What it does |
|---|---|
| `--text "Line one\|Line two"` | Ward/Unit text under the scripture reference. `\|` starts a new line; `""` leaves it off. Also used as the file name. |
| `--dest FOLDER` | Where to save the STL (default: current folder; created if missing). |
| `--name FILE` | Use a different file name instead of one built from `--text`. |
| `--text-height 8` | Maximum letter height of the custom text in mm (default: same size as the Philippians line). |
| `--no-cap-highlight` | Print the custom text all in black. By default its capital letters print in the 3rd colour, like the "C" in *Christ*. |
| `--text-red` | Print all of the custom text in the 3rd colour. |
| `--width 195` | Plaque width in mm. The default 195 leaves ~40 mm of a 245 mm bed for a purge tower. |

The temple artwork (`temple.svg`) next to the script is used automatically; to use a different SVG, pass its path before the options.

### Examples

```fish
python build_sign.py --text "Riverside 1st Ward" --dest ~/Documents/Plaques
python build_sign.py --text "Elders Quorum|Est. 2026" --dest ~/Documents/Plaques
python build_sign.py --text "Sample Ward" --no-cap-highlight --dest ~/Documents/Plaques
```

## 4. Building plaques for every unit in a stake

Put the units in a text file, then run a stake script. Each unit becomes its own STL, named after its text.

### Quick way: the stake scripts

`build_stake.fish` (fish) and `build_stake.zsh` (zsh) loop over a unit list for you. They use the environment you name with `--venv`; otherwise the one that is currently active; otherwise `~/plaque-env`. The first line they print shows which Python they picked.

```fish
fish build_stake.fish          # fish
zsh build_stake.zsh            # zsh
```

With no options they read `./usage/PowderSprings.txt` and save to `./usage/Plaques/PowderSprings-Stake/`, both inside the `rejoice_plaque` folder. Create `usage/PowderSprings.txt` with one unit per line (see the unit list format below).

| Option | What it does |
|---|---|
| `--units FILE` (or `-u`) | Unit list to read (default `./usage/PowderSprings.txt`) |
| `--dest DIR` (or `-d`) | Folder for the STLs, created if missing (default `./usage/Plaques/PowderSprings-Stake`) |
| `--venv PATH` | The virtual environment folder itself, e.g. `~/Projects/venv_home/plaque-env` |
| `--venv-dir DIR` | Parent folder that contains `plaque-env` (default: the active environment, otherwise `~`) |
| `--stake "NAME"` (or `-s`) | Add NAME as a line under every unit |
| `--3mf FILE` | Also pack all the plaques into one OrcaSlicer project, 2 per plate, with the filament changes set (see section 6) |
| `--settings-from PROJECT.3mf` | With `--3mf`: reuse the printer/process/filament settings from a project you saved in Orca |
| `-- …` | Anything after `--` is passed to `build_sign.py` for every plaque |
| `--help` (or `-h`) | Show usage |

The default paths are relative to the `rejoice_plaque` folder, so the scripts work from anywhere. Paths you pass are relative to the folder you run the command from.

```fish
# Use a specific virtual environment
fish build_stake.fish --venv ~/Projects/venv_home/plaque-env

# Add the stake name under each unit
fish build_stake.fish --stake "Powder Springs Stake"

# Another stake's list and output folder
fish build_stake.fish --units ./usage/Marietta.txt --dest ./usage/Plaques/Marietta-Stake

# Pass build options through to every plaque
zsh build_stake.zsh -- --no-cap-highlight --width 185
```

The script prints `Building: …` for each unit and a summary at the end. A unit that fails prints `FAILED: …`, the rest still build, and the failures are listed again at the end (the script then exits with an error code).

### Doing the loop by hand

### The unit list

One unit per line (`units.example.txt` is a sample to copy):

```text
# One unit per line. Blank lines and lines starting with # are skipped.
# Use | to put a unit's text on two lines.
Riverside 1st Ward
Riverside 2nd Ward
Oak Hill Ward
Maple Creek Branch
Riverside YSA Ward|Young Single Adults
```

### fish

```fish
source ~/plaque-env/bin/activate.fish
cd ~/path/to/rejoice_plaque

for unit in (string match -rv '^\s*(#|$)' < units.txt)
    echo "Building: $unit"
    python build_sign.py --text "$unit" --dest ~/Documents/Plaques/Riverside-Stake
    or echo "FAILED: $unit"
end
```

### bash / zsh

```bash
source ~/plaque-env/bin/activate
cd ~/path/to/rejoice_plaque

while IFS= read -r unit || [ -n "$unit" ]; do
    [[ -z "${unit// }" || "$unit" =~ ^[[:space:]]*# ]] && continue
    echo "Building: $unit"
    python build_sign.py --text "$unit" --dest ~/Documents/Plaques/Riverside-Stake \
        || echo "FAILED: $unit"
done < units.txt
```

### Adding the stake name as a second line

Set the stake once and add it to each unit's text with `|`:

```fish
set stake "Riverside Stake"
for unit in (string match -rv '^\s*(#|$)' < units.txt)
    python build_sign.py --text "$unit|$stake" --dest ~/Documents/Plaques/Riverside-Stake
end
```

In bash, use `stake="Riverside Stake"` and `--text "$unit|$stake"` in the loop above. Each file is then named like `Riverside 1st Ward - Riverside Stake.stl`.

### Tips

- Any other option works inside the loop too, e.g. add `--no-cap-highlight` or `--width 185` to the `python` line.
- Each plaque takes a few seconds to build; a stake of 10–12 units finishes in well under a minute.
- A unit that fails (for example, a typo that breaks the text) prints `FAILED:` and the loop carries on with the rest.
- Units with a `|` in the list *and* the stake line become three-line plaques; the text shrinks to fit, so keep extra lines short.

## 5. Printing

- **Size:** 195 × 115 × 4 mm. Two fit stacked on a Qidi Q1 Pro (245 mm bed) with room beside them for the purge tower.
- **Colour changes (0.2 mm layers):**

  | Height | Parts | Suggested colour |
  |---|---|---|
  | 0 – 3.0 mm | Base | White / cream |
  | 3.0 – 3.6 mm | Lettering, lattice, temple lines, border | Black |
  | 3.6 – 4.0 mm | Illuminated R, red C, capitals in your text, diamonds, angel, door | Gold / red |

- **Mounting holes:** two 4.5 mm holes with 9 mm countersinks in the top corners, for #6 or M4 flat-head screws. Print face-up as exported.
- **Materials:** ASA for the base and black, with ASA or ABS for the highlight colour, all bond well together. Don't mix PLA or PETG with ASA/ABS on the same plaque.

## 6. OrcaSlicer project with the filament changes set (3MF)

`make_3mf.py` packs plaque STLs into one OrcaSlicer project file: two plaques per plate, a prime tower beside them, and the two filament changes already placed on every plate. Open it, check the plates, and slice all.

### From the stake script

```fish
fish build_stake.fish --venv ~/Projects/venv_home/plaque-env \
    --dest ./usage/Plaques/PowderSprings --3mf ./usage/Plaques/PowderSprings.3mf
```

The plaques go onto plates in the order of your unit list.

### On its own

```fish
python make_3mf.py --from-dir ./usage/Plaques/PowderSprings --out ./usage/Plaques/PowderSprings.3mf
python make_3mf.py --out two.3mf "Riverside 1st Ward.stl" "Oak Hill Ward.stl"
```

### What's in the project

| Setting | Value |
|---|---|
| Printer | Qidi Q1 Pro 0.4 nozzle, saved in the project as **"Qidi Q1 Pro 0.4 nozzle - manual swap"** |
| Process | 0.20mm Standard @Qidi Q1 Pro |
| Filaments | 1 White ABS, 2 Black ABS, 3 Gold ABS (Generic ABS @Qidi Q1 Pro profile) |
| Change to filament 2 | at **3.2 mm**, the first layer above the base |
| Change to filament 3 | at **3.8 mm**, the first layer above the black |
| At each change | the printer runs `PAUSE`; swap the spool from the printer screen, then resume. It purges into the prime tower and carries on. |
| Brim | 3 mm outer brim on each plaque (the brims of the two plaques on a plate touch; snap them apart after printing) |
| Layout | two plaques stacked on the left, prime tower on the right, clear of the Q1 Pro's excluded strip at the back |

The printer copy only changes two settings from Orca's Q1 Pro profile: **Manual filament change** is on, and the **Change filament G-code** is `PAUSE`. With manual filament change on, Orca writes the tool numbers as comments, so the Q1 Pro never sees a `T1`/`T2` command it doesn't understand.

### Options

| Option | What it does |
|---|---|
| `--out FILE` | Where to save the .3mf (required) |
| `--from-dir DIR` | Use every .stl in DIR, sorted by name |
| `--per-plate N` | Plaques per plate (default 2) |
| `--change-gcode "M600"` | G-code at each filament change (default `PAUSE`; use `M600` if your printer has an M600 macro) |
| `--brim MM` | Brim width (default 3; `0` for no brim) |
| `--tower X,Y` | Prime tower position on every plate (default `206.4,159.6`, right of the plaques) |
| `--settings-from PROJECT.3mf` | Copy all settings (your printer preset, process, filaments and colours) from a project you saved in Orca. Only the plate count and tower position change. |
| `--colors "#FFFFFF,#1A1A1A,#D4AF37"` | Preview colours for filaments 1–3 |
| `--filament-names "White ABS,Black ABS,Gold ABS"` | Labels for filaments 1–3 |
| `--base-top 3.0` / `--black-top 3.6` / `--layer 0.2` | Heights the changes are worked out from; only change these if you change the plaque's layer heights |

### First time you open it

- If Orca asks whether to load the project's settings, choose to **load them**; the plates and filament changes come with the settings.
- In the Preview tab after slicing, the layer slider shows the two filament-change markers on each plate.
- If you switch to your own printer preset after opening, Orca moves the prime tower back to its default spot (X 165, Y 200), which overlaps the top plaque. Either move it on each plate, or save the project once with your preset and build later stakes with `--settings-from` so the project opens with your preset and the tower already in place.

### Reusing your own Orca setup

Set up one project the way you like it in Orca (your printer preset, filament colours, flush settings), save it, then point later builds at it:

```fish
fish build_stake.fish --dest ./usage/Plaques/NextStake --3mf ./usage/Plaques/NextStake.3mf \
    --settings-from ./usage/Plaques/PowderSprings.3mf
```

### Make sure the printer stops for the swap

For a manual swap the **printer** settings need, under *Printer settings → Multimaterial*: **Single extruder multi-material** on, **Manual filament change** on, and under *Machine G-code → Change filament G-code*: `PAUSE` (or `M600` if your printer has that macro). The generator prints a warning if the settings it uses don't have this, because Orca would otherwise send `T1`/`T2` tool commands and not stop for you.

## Files

| File | Purpose |
|---|---|
| `build_sign.py` | The generator (run this) |
| `requirements.txt` | Python libraries the generator needs |
| `setup.fish`, `setup.sh` | One-time environment setup scripts |
| `build_stake.fish`, `build_stake.zsh` | Build every unit in a unit list |
| `make_3mf.py` | Pack plaques into an OrcaSlicer project with the filament changes set |
| `orca/q1pro_base.json` | Orca's Q1 Pro printer, process and ABS filament settings used for the project |
| `units.example.txt` | Sample unit list for building a whole stake |
| `manuscript_b.py` | Lays out the manuscript text panel |
| `textgeom.py`, `geomlib.py`, `layouts.py` | Text and SVG geometry helpers |
| `temple.svg` | Temple artwork |
| `fonts/` | UnifrakturCook, Pirata One, Montserrat (SIL Open Font License) |
