# AstroCalc project context

[Start here](CLAUDE.md) · [Workflow](WORKFLOW.md) · [Roadmap](ROADMAP.md)

## Which AstroCalc is this?

This guide describes the [packaged prototype](https://github.com/glxytoni/AstroCalc/commit/d590457ecffd1e42e34668a0bcc99fc4f37e9472) that followed the [0.4.1 launcher](https://github.com/glxytoni/AstroCalc/commit/3f1f117a93d9cd55714108ae0463cc6f5f6c6d8a). The earlier revision used root-level `aclib.py` and `gravity_assist.py`. Their replacements live under `astrocalc_tools/`. Use the old commit for historical comparisons. The prototype has no newly assigned release number. The source snapshot arrived without intermediate Git commits, so a patch count cannot be reconstructed from the import.

The goal is a single desktop toolkit that lets users change a physical quantity and see how a result or diagram responds. Calculators should remain useful for numerical work even when a visualization would be misleading. Parallax is a good example of an intentionally numerical result.

## Entry points and state

- [ACmain.py](../ACmain.py) creates the Tk root. `build_dashboard(root, settings_path=...)` loads preferences, applies the theme and scale, builds the notebook, and registers tools. `open_tab` owns the title, close button and content frame. Mode selectors can use the optional header.
- Dashboard categories and the Tools menu group the same tools slightly differently. Keep one registered command per calculator. The tab title is also its key in the open-tab map and recent history. A title change affects stored recents, descriptions and icons.
- Selecting an existing tab retains its widgets and inputs. Closing destroys the tab. Restart launches the same script with the same interpreter. Calculator inputs are session state.
- [Dashboard](../astrocalc_tools/ui/dashboard.py) manages categories, descriptions, icon mapping and the three most recently used calculator titles. Object Browser and Settings have separate launch paths. Disabled WIP menu items do not count as calculators.

## Calculator map

Paths below are relative to [astrocalc_tools/](../astrocalc_tools/). There are 14 active calculator tabs in four dashboard categories. Twelve use the newer UI. The older two still receive the global theme.

| Calculator | Read first | Behavior worth preserving |
| --- | --- | --- |
| Relativistic Kinetic Energy | `physics/relativity.py`, `kinetic.py`, `kinetic_plot.py` | Compare classical and relativistic kinetic energy. The precision slider resolves speeds approaching c. Linear/Log changes the energy scale. Use the stable formula at small v. |
| Mass-Energy Calculator | `physics/mass_energy.py`, `mass_energy_tab.py`, `mass_energy_results.py`, `mass_energy_plot.py` | Three modes, shared particle state and a separate conversion state. The original imports remain available from `physics/relativity.py`. |
| Photon Energy / Spectrum | `physics/photons.py`, `core/spectrum.py` | Vacuum wavelength enters in metres. The shared classifier takes nanometres. Preserve energy, momentum, period, frequency, region and conversions. Older single-input form. |
| Schwarzschild Radius | `physics/black_holes.py` | Radius for a non-rotating, uncharged object. The current form takes kg and reports nm, m, km and solar radii. Older conversion form. |
| Hohmann Transfer | `orbital/hohmann.py` | Ideal transfer between circular orbits. Check both outward and inward transfers and the signs of the burns. |
| Orbit Visualizer | `orbital/orbits.py` | Orbit geometry and plotted trajectory share the central body. Reference circles indicate catalogue distances. |
| Roche Limit | `orbital/roche.py`, `roche_presets.py`, `roche_plot.py` | Primary radius and density, secondary density from a material, example body or custom value. Preserve the grouped picker. |
| Rocket DeltaV | `rockets/calculator.py`, `stage_editor.py`, `staging.py`, `results.py` | Keep stage inputs separate from the computed burn phases. Results use a snapshot of the calculated setup. |
| Gravity Assist | `orbital/gravity_assist.py`, `solar_orbits.py`, `solar_orbit_plot.py` | One calculated encounter drives planet-centred and heliocentric plots. Each view has its own camera. |
| Stellar Magnitude | `stellar/magnitude.py`, `magnitude_inputs.py`, `photometry.py`, `magnitude_plot.py` | Distance modulus and luminosity modes. The comparison shares exposure between two sources. |
| Stellar Spectrum | `stellar/spectrum.py`, `spectrum_plot.py`, `blackbody_color.py` | Blackbody curve, peak wavelength, bands and a display colour estimate. Keep wavelength positions physical when the axis changes. |
| Parallax Distance | `stellar/parallax.py` | Distance, units and explanation. Tiny angles are hard to depict to scale. |
| Stellar Constant | `stellar/irradiance.py`, `irradiance_plot.py` | Isotropic irradiance, catalogue sources, planetary distances, scaled W/m² and logarithmic plot. |
| Redshift Distance | `cosmology/redshift.py` | Astropy Planck15 and SciPy. Distinguish distances and lookback time. Keep the central observer marker simple. |

## Interaction and model decisions

### Relativity

- The particle modes use **total** energy, including rest energy. Switching direction should transfer the current state without re-parsing a rounded display value. Forward plots put velocity on x and energy on y. The inverse swaps axes and shades energies below rest energy.
- Mass → Energy uses `E = ηmc²`. The user enters percent, so divide by 100 once. Presets cover coal, fission, hydrogen fusion and ideal annihilation. Annihilation includes both reactants. For the other nuclear presets, values are approximations.
- Coal is based on 25.8 MJ per kilogram of fuel, excluding atmospheric oxygen from the input. Its mass equivalent is tiny. Selecting Coal activates the 0–10⁻⁷% scale. Preserve the exponent in both the field and the result. For larger efficiencies, precision uses a one-percentage-point window, clamped to 0–100% and fixed during a drag.
- Both energy calculators use `TYPE_IA_ENERGY_J` in `core/constants.py`. One Type Ia comparison represents 1.5 × 10⁴⁴ J, an illustrative scale. The displayed energy equivalents are comparisons, not predictions of electrical output or observed supernova light.

### Orbits and staging

- Gravity Assist treats the incoming angle as the velocity direction. Zero follows the planet's motion. A text edit keeps the last valid diagram visible. Calculate & Draw or Enter commits the fields. The angle slider gives a live preview against the last calculated inputs.
- Keep the detached window plot-only. Swap views should retain the window position and the camera belonging to each plot. A change to the flyby must update both views. The heliocentric model uses a circular planetary orbit and an instantaneous encounter.
- Rocket DeltaV enters payload once. Each stage contains its own fueled and empty mass. Upper stages, payload and strap-ons are accounted for separately. The stage editor order is burn order. Stage 1 may have concurrent core and booster burn, followed by core alone.
- `rockets/engines.py`, `presets.py`, `blend.py` and `boosters.py` separate reference data and input controls. Preserve custom Isp, condition selection, suggested vacuum ranges, per-phase initial TWR and burn time. Missing thrust may leave timing and TWR unavailable. The calculator reports ideal Δv.

### Light, colour and distance

- Stellar Magnitude uses the [Bessell V response](https://doi.org/10.1086/132749) with a solar reference and blackbody approximation for the luminosity comparison. An empty temperature assumes the Sun. Extinction is omitted. Reference planet brightnesses are fixed examples.
- Auto exposure follows the brighter source. Manual adjustment freezes a reference. Eye uses a fixed dark-sky approximation with a faint point around +6 mag at 0 EV. Changing comparison objects should leave the same star's apparent brightness stable in Eye mode. Display clipping and illustrative glows do not change the flux ratio.
- The CIE observer data, the spectrum graph and the visual magnitude calculation serve different purposes. Preserve the CIE credit and license in `stellar/blackbody_color.py`. Band definitions are in `core/spectrum.py`. Lower boundaries are inclusive, so 400 nm is visible and 700 nm is infrared.

## Catalogue and persistence

| Area | Source and invariant |
| --- | --- |
| Built-in records | `catalogue/models.py` defines optional property groups. `stars.py` and `solar_system.py` contain the records. Keep sources, caveats and photo credits in `references.py`. Unknown properties stay absent. |
| Identity and relationships | `catalogue/objects.py` checks unique positive IDs, existing parents and acyclic parent chains. IDs survive renames and reordering. Never reuse a retired ID. The Sun is 1 and Earth is 11. Types and parent links drive the two browser views. |
| Eligibility | `catalogue/presets.py` selects usable records per model. Check positive finite values, parent, radius, density and GM as appropriate. Prefer measured GM and use G × mass as fallback. Compact objects can be luminous while excluded from classical orbit presets. |
| Online searches | `catalogue/browser.py` controls user interaction. `catalogue/online/jpl.py` handles NASA/JPL SBDB parsing, retrieval and SQLite persistence. Typing filters local records. Explicit search sends a query. Save and Refresh use the separate snapshot store and SPK identifiers. Preserve the distinction between retrieval date and orbital epoch. |
| Shared resources | `assets/__init__.py` resolves package assets. Keep the icon strip, Phobos image, CIE table and SRB preset CSV with the package. Verify data provenance before adding third-party material. |

Preferences live in `%LOCALAPPDATA%\AstroCalcToolkit` on Windows and under the XDG configuration directory or `~/.config` on other systems. `core/preferences.py` controls defaults, validation and geometry. `settings.json`, `settings.recent.sqlite3` and `jpl.sqlite3` belong to the user. Separate working copies can share that state. See the [workflow](WORKFLOW.md) for isolation.
