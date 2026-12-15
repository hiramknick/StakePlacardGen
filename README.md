# Rejoice in Christ Plaque Generator

Builds a print-ready STL of the *Rejoice in Christ* plaque (manuscript lettering, illuminated "R", temple in an arch) with your own Ward/Unit text underneath the scripture reference.

## 1. One-time setup: Python virtual environment

CachyOS (like other Arch-based systems) blocks `pip` from installing packages system-wide, so the generator runs from its own virtual environment. This keeps all its libraries in one folder and doesn't touch the system Python.

### fish (CachyOS default shell)

```fish
# Make sure Python is installed (does nothing if it already is)
sudo pacman -S --needed python

# Create the virtual environment
python -m venv ~/Projects/StakePlacardGen/plaque-env

# Activate it (note the .fish script)
source ~/Projects/StakePlacardGen/plaque-env/bin/activate.fish

# Install the libraries the generator needs
pip install shapely trimesh svgelements manifold3d mapbox_earcut uharfbuzz fonttools numpy
```

### bash / zsh

```bash
sudo pacman -S --needed python
python -m venv ~/Projects/StakePlacardGen/plaque-env
source ~/Projects/StakePlacardGen/plaque-env/bin/activate
pip install shapely trimesh svgelements manifold3d mapbox_earcut uharfbuzz fonttools numpy
```

When the environment is active, your prompt shows `(plaque-env)`.

### If the `pip install` step fails

An error about compiling or building a wheel means one of the libraries has no ready-made package for your Python version. Install the build tools, then run the `pip install` line again:

```fish
sudo pacman -S --needed base-devel cmake
```

## 2. Every time: activate and build

```fish
source ~/Projects/StakePlacardGen/plaque-env/bin/activate.fish      # bash/zsh: source ~/Projects/StakePlacardGen/plaque-env/bin/activate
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

## 4. Printing

- **Size:** 195 × 115 × 4 mm. Two fit stacked on a Qidi Q1 Pro (245 mm bed) with room beside them for the purge tower.
- **Colour changes (0.2 mm layers):**

  | Height | Parts | Suggested colour |
  |---|---|---|
  | 0 – 3.0 mm | Base | White / cream |
  | 3.0 – 3.6 mm | Lettering, lattice, temple lines, border | Black |
  | 3.6 – 4.0 mm | Illuminated R, red C, capitals in your text, diamonds, angel, door | Gold / red |

- **Mounting holes:** two 4.5 mm holes with 9 mm countersinks in the top corners, for #6 or M4 flat-head screws. Print face-up as exported.
- **Materials:** ASA for the base and black, with ASA or ABS for the highlight colour, all bond well together. Don't mix PLA or PETG with ASA/ABS on the same plaque.

## Files

| File | Purpose |
|---|---|
| `build_sign.py` | The generator (run this) |
| `manuscript_b.py` | Lays out the manuscript text panel |
| `textgeom.py`, `geomlib.py`, `layouts.py` | Text and SVG geometry helpers |
| `temple.svg` | Temple artwork |
| `fonts/` | UnifrakturCook, Pirata One, Montserrat (SIL Open Font License) |
