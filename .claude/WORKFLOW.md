# AstroCalc development workflow

[Start here](CLAUDE.md) · [Project context](PROJECT_CONTEXT.md) · [Roadmap](ROADMAP.md)

## 1. Establish the baseline

Work from the directory containing [ACmain.py](../ACmain.py). In a Git checkout, run `git status --short --branch` and `git log -3 --oneline`. Identify existing work before editing. A copied project folder can contain a newer prototype than a clone. Compare files or commits if there is any doubt. Keep other working copies untouched unless the user requests a sync.

For code changes, first give a short proposal covering the current behavior, the change, how it fits the framework and any important trade-off. Wait for explicit approval. For a mockup, agree on the interactions as well as the appearance. When approval covers a whole change, carry it through to verification. Ask again if a materially different feature or scope becomes necessary.

## 2. Run on Windows

The [requirements](../requirements.txt) target the tested Windows setup with Python 3.14 and Tk. Use an existing suitable interpreter or create an environment from the project root in PowerShell.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
.\.venv\Scripts\python.exe -m tkinter
.\.venv\Scripts\python.exe .\ACmain.py
```

Close the small Tk demonstration window before the last command runs. Tk comes with the Python distribution on this setup. If imports fail, check which interpreter the IDE or terminal actually uses. The package contains its own assets. Preserve the directory structure when copying or packaging.

**Isolate GUI experiments.** The same user can run several copies that share preferences, recents and saved JPL objects. For a disposable Windows session, run the following in a fresh PowerShell window and close that shell afterwards. The temporary directory stays available for inspection.

```powershell
$profilePath = Join-Path ([System.IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $profilePath | Out-Null
$env:LOCALAPPDATA = $profilePath
.\.venv\Scripts\python.exe .\ACmain.py
```

On other platforms use an existing writable temporary directory for `XDG_CONFIG_HOME`. In a GUI harness, `build_dashboard(root, settings_path=...)` isolates preferences and recents. Also set the profile environment before importing the application when opening Object Browser. Its JPL store resolves the default path independently.

## 3. Make the smallest coherent change

### Numerical behavior

1. Trace the registration to the builder, calculation, units, formatting and references. Run one known case before editing. Record the input units and the expected value.
2. Keep numerical APIs importable without Tkinter. Load GUI dependencies inside tab builders or in separate UI modules. Name quantities with units when ambiguity is possible. Convert once at the model boundary and keep full precision until display. Review `core/constants.py`, `core/units.py`, `core/formatting.py` and `core/spectrum.py` before adding constants, factors, prefixes or bands.
3. Validate finite values and physical domains. Distinguish an incomplete edit from an invalid submitted value. Keep the last valid diagram visible during partial edits and make stale results clear. Use the calculator's established update policy. Gravity Assist has explicit submission for text and a live angle slider.
4. For extreme values, check precision loss, overflow and small nonzero values rounded to zero. Test a boundary and a typical case. A unit change or a round trip between modes must preserve the physical value where the tool promises that behavior.

### UI 3.0

Use [Parallax](../astrocalc_tools/stellar/parallax.py) for a compact numerical tool, [Stellar Constant](../astrocalc_tools/stellar/irradiance.py) for a live graph and [Mass-Energy](../astrocalc_tools/physics/mass_energy_tab.py) for modes. Modules below live in [ui/](../astrocalc_tools/ui/).

| Concern | Existing pattern |
| --- | --- |
| Registration | Use `themed_tool` in the launcher. Pass `with_header=True` only for builders that accept `header=`. Check category placement, Tools menu, dashboard description, icon and recent history. Keep existing titles stable. |
| Page and sections | Get `viewport, page` from `scrolling.themed_page(root)`. Use `theme.calculator_section` and its result variant. Put the key answer close to the inputs. Keep longer explanations in collapsible details. |
| Inputs | Look in `widgets.py` for `quantity_field`, `read_number`, `FieldError` and `filled_scale`. Give simultaneously visible sliders distinct style names. Reuse `grouped_picker.GroupedPicker` for grouped presets. Keep custom values editable. |
| Layout | Use `appearance.app_font`, `pixels`, `responsive_grid`, `bind_width` and `bind_split_view(viewport, left, right, stack_below=...)` as appropriate. Stack columns before controls clip. Keep the default result visible at laptop size. |
| Appearance | Use palette roles via `theme.colors`, `theme.tint` and `theme.on_change`. Redraw canvas items when theme or size changes. Keep physical data colours consistent with the legend. Check contrast and focus in both themes. |
| Plots and scrolling | Set an explicit numeric canvas height before resize logic. Tk defaults can be physical lengths such as `7c`. See `plots.bind_plot_resize` and `PlotCamera`. Use `bind_page_scroll(viewport, exclude=canvas)` for a zoomable plot and route zoom to the canvas. Plain diagrams should allow normal scrolling. |
| State and cleanup | Use `DetailsButton.ready(live=True)` where live edits should retain expanded details. Guard reciprocal slider and text updates. Cancel pending callbacks, remove persistent traces and close dependent windows on destruction. Keep event handlers specific to their owning tab. |

### Catalogue and external data

- Check [models](../astrocalc_tools/catalogue/models.py) and [existing records](../astrocalc_tools/catalogue/objects.py). Assign a unique positive ID, choose the correct category and parent, and fill only supported properties. Record units, reference plane, epoch, uncertainty and provenance where relevant. Keep long notes and credits in [references](../astrocalc_tools/catalogue/references.py).
- Verify the record in both browser trees, search, parent navigation and any relevant preset filters. Check behavior with a missing optional property. A body can be visible in the browser without qualifying for a specific calculation.
- For online changes, separate parsing from network access. Prefer sample responses for routine checks. Exercise no match, ambiguity, timeout, malformed data and offline reopening of saved objects when relevant. Avoid a network request on every keystroke. Keep Tk updates on its UI thread.

## 4. Verify proportionately

Run the numerical tests, including the fresh interpreter check with Tkinter blocked, with `python -B -m unittest discover -s tests`. Use focused checks and describe their scope. The following PowerShell block checks four reference values and can run without opening the GUI. A reference change needs a physical explanation.

```powershell
@'
from math import isclose
from astrocalc_tools.core.constants import SOLAR_MASS_KG
from astrocalc_tools.physics.black_holes import schwarzschild_radius_m
from astrocalc_tools.physics.mass_energy import COAL_PERCENT, mass_conversion
from astrocalc_tools.physics.photons import photon_energy
from astrocalc_tools.stellar.irradiance import stellar_irradiance

joules, ev = photon_energy(500e-9)
assert isclose(joules, 3.972892e-19, rel_tol=1e-6)
assert isclose(ev, 2.479684, rel_tol=1e-6)
assert isclose(schwarzschild_radius_m(SOLAR_MASS_KG), 2953.384, rel_tol=1e-6)
assert isclose(mass_conversion(1, COAL_PERCENT).energy, 25.8e6)
assert isclose(float(stellar_irradiance(1, "L\u2609", 1, "AU")), 1361.17, rel_tol=1e-5)
print("Reference checks passed")
'@ | .\.venv\Scripts\python.exe -B -
```

For a single tab, open it from the dashboard, change a value, try an incomplete input, submit, expand details, reset if available, then close and reopen. Check keyboard operation and the specific interactions changed. For shared UI or launcher edits, broaden the check.

- Open Gravity Assist, then a calculator using the older form. Switch back. Confirm the page and diagram remain populated. Return to Dashboard several times and watch for redraw delays.
- Check dark and light, 75%, 100% and 150%, and a compact 900 × 700 window. Verify wheel scrolling over inputs, plot zoom, scaling while tabs are open and absence of clipped buttons. Check Tk callback errors in the console.
- When touching settings, restart with the isolated profile. Verify theme, window choice, scale and recents. When touching assets, launch from a clean copy containing only distributable files.

## 5. Finish or hand off

Review the diff, including untracked files. In Git use `git diff --check`, `git diff --stat` and `git diff --cached`. Stage intentional paths only. Keep backups, virtual environments, caches, downloaded objects and private settings out of commits. Update the user guide and relevant Claude notes when behavior or file locations change.

Push completed patches to GitHub. For UI changes, show the user the actual interface first and wait for explicit approval to push. Keep review adjustments in the same version. Check the target repository and branch first, preserve remote changes and verify the resulting branch tip. Report the commit and any checks skipped. For an interrupted task, leave a short handoff with the approved scope, completed files, outstanding work, last verification and next concrete action.
