# AstroCalc Toolkit 0.5.3

AstroCalc is a Python desktop app with 14 calculators, a searchable Object Browser and a tabbed dashboard. Open a calculator from the Dashboard or the Tools menu. Selecting an open tool returns to its existing inputs. Closing a tab or restarting discards its inputs.

## Run on Windows

From the project folder in PowerShell, use your existing environment if it already has the dependencies.

```powershell
python .\ACmain.py
```

For the original AstroCalc environment on this computer, the equivalent command is

```powershell
& "$HOME\PycharmProjects\AstroCalc\.venv\Scripts\python.exe" .\ACmain.py
```

### Fresh setup or PyCharm

Extract the ZIP first. Keep `ACmain.py`, `requirements.txt` and the complete `astrocalc_tools` folder together. Images and data tables load relative to the package. Old backups and the original virtual environment can stay behind.

Use a Python installation with Tkinter. This build was checked with Python 3.14 on Windows. The following commands create a separate environment and run the app without activating the environment in PowerShell.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
.\.venv\Scripts\python.exe .\ACmain.py
```

In PyCharm, open the folder containing `ACmain.py`, select `.venv\Scripts\python.exe` as the interpreter and run `ACmain.py`. If Tkinter is missing, enable Tcl/Tk in the Python installation. The Redshift Distance module imports Astropy and SciPy when the app starts.

## Using the toolkit

| Dashboard category | Calculators |
| --- | --- |
| Physics & Relativity | Relativistic Kinetic Energy, Mass-Energy Calculator, Photon Energy / Spectrum, Black Hole Calculator |
| Orbits & Spaceflight | Hohmann Transfer, Orbit Visualizer, Roche Limit, Rocket DeltaV, Gravity Assist |
| Stellar Astronomy | Stellar Magnitude, Stellar Spectrum, Parallax Distance, Stellar Constant |
| Cosmology | Redshift Distance |

**Object Browser** lets you search by name and browse by object type or orbital system. Expand the sources and notes for context on estimated properties.

**Relativistic Kinetic Energy** starts at 1 kg and 0.9c. Drag the velocity slider or type a value to compare relativistic and classical kinetic energy. Unit changes preserve the physical value. Precision mode spreads out speeds near light speed. Each eighth of the slider reduces the remaining gap to c by a factor of ten. The chart adapts its horizontal range to the selected speed in this mode. Linear and Log switch the energy axis. Show details includes all conversions.

**Mass-Energy Calculator** shares one particle between Velocity → Energy and Energy → Velocity. The latter takes total energy, including rest energy. Switch Linear / Log to expand the energy axis. Mass → Energy uses the initial mass and a conversion efficiency. Coal uses 25.8 MJ/kg of bituminous coal ([IPCC, table 1.2](https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/2_Volume2/V2_1_Ch1_Introduction.pdf)), with the input mass measured as fuel alone. Selecting Coal activates a 0–10⁻⁷% precision range with a live energy-per-kilogram readout. Fission and hydrogen fusion are approximate examples. Annihilation includes both reactants. For larger efficiencies, precision mode fixes a one-percentage-point window around the selected efficiency while dragging. Type Ia equivalents use the same illustrative 1.5 × 10⁴⁴ J per explosion as Relativistic Kinetic Energy.

**Black Hole Calculator** models a non-rotating, uncharged black hole. A catalogue preset supplies only its mass. Enter at least 2.2 × 10⁻⁸ kg, then use Calculate or Enter. Large radii show light-seconds, light-minutes, AU, light-days or light-years with a smaller metric equivalent underneath. Mkm, Gkm, Tkm and Pkm mean a million, billion, trillion and quadrillion kilometres respectively. Expand Conversions and formulas for metres. Geometry shows the event horizon, photon sphere and innermost stable circular orbit (ISCO) in the ratio 1 to 1.5 to 3.

- In Log scale, click a marker for details. Drag any marker to change mass. Dragging uses editable scientific notation below 0.001 or at 1,000,000 and above in the selected mass unit. Calculations retain full precision. Hold Shift for 100× finer movement or Ctrl + Shift for 1,000×. Scroll to zoom and double-click to fit the chart again.
- Expand Tidal forces to add the radius where the approximate radial acceleration difference across a short body reaches a chosen threshold. Dragging the red marker changes mass while keeping the body length and threshold fixed. Doubling the tidal radius requires eight times the mass. Collapse the panel to hide that marker and refit the scale. This is an illustrative estimate, valid when body length is small compared with the radius.

**Photon Energy / Spectrum** shares the last calculated wavelength between two modes. Choose units, then press Enter or Calculate to apply edits. Invalid entries leave the last valid result on screen. Expand Conversions and formulas for additional units and equations.

- **Photon properties** accepts vacuum wavelength, frequency or energy. Select a band in the overview or drag the marker for live results. The overview is schematic. The expanded axis is linear for visible light and logarithmic elsewhere. Non-visible colours are illustrative.
- **Photon flux** assumes a constant monochromatic source. Enter optical power and duration to find the emission rate in photons/s, expected photon count and total emitted energy. The plot selector switches between count over time, flux versus wavelength and flux versus power. At 500 nm, 1 mW for 10 s emits about 2.51706 × 10¹⁶ photons and 10 mJ.

**Stellar Magnitude — Luminosity mode.** Choose a catalogue star or enter total luminosity in W or L☉, distance in parsecs or light-years, and optionally temperature (blank uses 5,772 K). AstroCalc estimates visual magnitude by integrating a blackbody spectrum through the [Bessell V passband](https://doi.org/10.1086/132749), relative to the Sun at absolute V magnitude +4.83. Real spectra and extinction can change the result. Compare with a fixed sky reference, the nearest listed object in magnitude, a naked-eye threshold or a custom magnitude. The ratio is the star’s visual flux divided by the reference flux. Reset restores the 10,000 L☉ example at 10 pc against Venus.

**Stellar Magnitude — Magnitude mode.** Compare the same star at 10 pc and at the entered distance. Changes update after a short pause. Enter or Calculate updates immediately. Reset restores the +4 mag, 100 pc example. Auto meters the brighter star. Dragging Exposure locks that reference, with each additional EV doubling both stars’ linear intensity before display clipping. NumPy renders a simulated star profile. Its glow and colour are illustrative. No extinction correction is applied.

**Plots.** On Hohmann Transfer, Orbit Visualizer, Gravity Assist and Roche Limit, use the wheel over the plot to zoom around the pointer. Drag to pan and use the Fit button to reframe. Elsewhere the wheel scrolls the page. Gravity Assist updates live when you drag the incoming angle. The angle describes velocity, with 0° along the planet's motion. Fit flyby shows the full drawn path at 50% of the default zoom.

**Gravity Assist.** Switch between **Planet-centred** and **Solar orbits** above the plot. Both use the same flyby. Editing fields keeps the last valid flyby visible and marks the results **Inputs changed**. Dragging the slider updates only the angle immediately, using the other values from the last successful calculation. **Calculate & Draw** or Enter recalculates and reframes the embedded plots.

**Pop out solar orbits** or **Pop out planet view** opens the other plot in a resizable window. Use **⇄ Swap views** or select the other view tab to exchange plots. Each plot keeps its zoom and centre. Double-click the detached plot to refit it or press Escape to close it.

The solar view places the planet above the Sun, travelling left. The cyan trajectory approaches the encounter and the orange trajectory leaves it. Dashed segments extend those orbits. The comparison table gives Sun-relative speeds at the encounter, perihelion and aphelion distances from the Sun, and solar excess speeds for unbound orbits. Reference rings show orbital distances only. The model assumes a circular planetary orbit, an instantaneous change of Sun-relative velocity and two-body motion on either side.

**Fit encounter** frames the planet's orbit. **Fit orbits** includes complete bound orbits and a finite section of escape paths. The selected framing remains fixed while dragging. For a solar escape example, choose Jupiter, 8 km/s, 130°, 1,000 km altitude and Clockwise.

**Stellar Constant.** Choose a source and distance or enter custom values. Planet buttons fill in a reference distance. Try the Sun at 1 AU for roughly 1.36 kW/m². The plot uses logarithmic axes. Show details gives additional units and notations.

### Rocket DeltaV

1. Enter payload once. Each stage's fueled and empty mass includes its own engines and excludes payload, boosters and all other stages. Stage 1 burns first.
2. Use **Stage preset** on each card or enter your own values. For Saturn V, choose S-IC, S-II, then **+ Add stage** and S-IVB. The menu follows the stage's position in the sequence.
3. For engines with both sea-level and vacuum data, choose **Conditions → Estimated ascent** to reveal the blend slider. A stage preset with a suggested range also selects the blend and sets its guide marks. The blend is a fixed estimate throughout the burn.
4. Use **Engine details → Override Isp** to keep a preset's thrust while entering a custom specific impulse. With a custom engine, thrust is the total for the stage. Without thrust, Δv is available but burn time and TWR are unavailable.
5. On Stage 1, **+ Add strap-on boosters** opens a separate preset picker. Enter per-booster values and set the quantity. Boosters ignite with the core and separate at burnout. The model requires core thrust and assumes the boosters burn out no later than the core.
6. Select **Calculate Δv** after edits. The segmented bar shows ideal Δv by burn phase. **Initial TWR** uses Earth gravity and the stack mass at the beginning of each phase. For an ascent blend, liftoff uses sea-level core thrust plus any average booster thrust. The core-only row uses the remaining mass after separation. A dash means thrust is unavailable. The Earth liftoff check flags a liftoff ratio below 1 in red.

Open **Show details** for individual burn times and model assumptions. The ideal total excludes gravity, drag and steering losses.

## Online small-body search

In Object Browser, type a name or designation (e.g. Apophis or 1P) and click **Search JPL online** or press Enter. Typing alone searches locally. Online searches send the query to NASA/JPL's Small-Body Database. **Save to catalogue** stores the snapshot in `jpl.sqlite3` beside settings.json. Find saved entries under **Saved · JPL** or under the Sun in **By system**. **Refresh data** updates that saved copy by SPK ID. Built-in data and calculator presets remain unchanged. The retrieval date is separate from the orbital epoch. Only available measurements are shown.

## Settings and saved data

Open **Settings** from the Dashboard or **Tools → Settings…**. Dark is the default. Choose **Light** or **Follow system** to change it. Follow system tracks the Windows app theme and falls back to Dark when unavailable. Preview a UI scale from 75% to 150%, choose default details visibility and select a launch mode. The window can remember its last size, start maximized or use 900 × 700. **Apply** saves changes and updates open tabs. **Restore defaults** previews the defaults until you apply them.

On Windows the per-user folder is `%LOCALAPPDATA%\AstroCalcToolkit`. On other platforms it is `AstroCalcToolkit` under `$XDG_CONFIG_HOME` or `~/.config`.

| File | Contents |
| --- | --- |
| `settings.json` | Theme, scale, window preferences and default details visibility |
| `settings.recent.sqlite3` | The three most recently used calculator titles, with no inputs or results |

**Tools → Restart program** relaunches the current copy using the same interpreter. Copies running under the same user share the saved preferences and recent list.

## Where to make a change

[ACmain.py](ACmain.py) registers tools, builds the menu and manages tab lifetimes. All paths in this table are relative to [astrocalc_tools](astrocalc_tools/).

| Folder | Responsibilities |
| --- | --- |
| `core/` | Physical constants, conversions, formatting, wavelength bands and preferences |
| `ui/` | Dashboard, settings, theme, forms, widgets, scrolling and plot controls |
| `catalogue/` | Object records, references, preset selection and browser |
| `physics/` | Relativity, photon properties and Schwarzschild radius |
| `orbital/` | Orbit and transfer calculations, flybys and Roche limits |
| `rockets/` | Stage editor, propulsion data, staging and results |
| `stellar/` | Magnitude, parallax, blackbody colour, spectrum and irradiance |
| `cosmology/` | Planck15 distances, lookback time and diagram |
| `assets/` | Dashboard icons, images, CIE observer data and booster presets |

### Adding a calculator

- Put the numerical function and tab builder in the appropriate subject package. Keep units explicit. Register the builder in `ACmain.py` for the dashboard and Tools menu, then add its description in `ui/dashboard.py`.
- Use `ui/scrolling.py` for the page and wheel routing, `ui/theme.py` for styled sections and `ui/appearance.py` for scaled fonts and responsive layouts. `ui/widgets.py` supplies quantity fields, validation, feedback and expandable details. `ui/forms.py` handles common single-input and conversion layouts.
- Use `ui/plots.py` for resize callbacks and `PlotCamera` for interactive diagrams. Supply the fitted origin and pixels per unit. Keep plot-specific drawing and scientific scales with the calculator. Exclude an interactive canvas from page scrolling so the wheel zooms only over that canvas.

### Rocket modules

`rockets/calculator.py` coordinates the tab. `stage_editor.py` owns one stage's controls and selection state. `engines.py` contains engine references, `presets.py` holds complete stages and loads `assets/data/srb_presets.csv`, and `blend.py` and `boosters.py` handle their respective controls. The numerical model lives in `staging.py`. `results.py` uses a snapshot of stage settings to render the chart, phase rows and details.

### Calling calculations directly

The numerical functions work without Tkinter. Import them from their subject modules. The desktop launcher, tab builders and plots still require Tkinter. Install the scientific dependencies in requirements.txt for the full set of calculations. The old flat `aclib` module has been retired. From a Python prompt in the project folder, try

```python
from astrocalc_tools.physics.photons import photon_energy
from astrocalc_tools.stellar.irradiance import stellar_irradiance

energy_joules, energy_ev = photon_energy(500e-9)  # wavelength in metres
flux = stellar_irradiance(1, "L☉", 1, "AU")       # W/m²
print(round(energy_ev, 2), round(flux))          # 2.48 1361
```

### Editing the catalogue

Keep each positive numeric object ID permanent. Add luminous sources to `catalogue/stars.py`
and planets, satellites or small bodies to `catalogue/solar_system.py`. Record types and
category names live in `catalogue/models.py`. Put source links, notes and photo credits in
`catalogue/references.py`. The Sun has ID 1. Set a satellite’s `central_object_id` to its
parent’s ID. `catalogue/objects.py` checks IDs and parent chains when loading the catalogue.

### Calculator presets

`catalogue/presets.py` selects compatible records for each calculator. Supply a mean radius
and either a measured GM or mass for Orbit Visualizer and Hohmann Transfer.
The calculators use GM in m³/s² when supplied and fall back to G × mass.
The reference circles show catalogued planets or moons at their semimajor axes.
These are ideal two-body models. They do not check whether a real orbit is stable.

Roche Limit uses bulk density for both bodies and also requires the primary's
radius. Material presets remain in `orbital/roche_presets.py`. Gravity Assist
uses Sun-orbiting planets with a positive semimajor axis, radius and gravity.
Stellar Constant uses luminous records and the same solar planetary distances,
with Earth fixed to its 1 AU reference. For long names, provide a unique
`short_name` for calculator menus. `color` sets the plot colour.

### Shared conventions

`core/constants.py` holds the physical constants and `core/units.py` defines the distance
scale using a Julian year and the astronomical unit. Photon Energy and Stellar Spectrum
use the same approximate wavelength bands from `core/spectrum.py`. Each band includes
its lower limit and excludes its upper limit, so 400 nm is visible and 700 nm is infrared.
