# AstroCalc roadmap

[Start here](CLAUDE.md) · [Project context](PROJECT_CONTEXT.md) · [Workflow](WORKFLOW.md)

This is a planning document. **No proposed item is approved for implementation by its presence here.** Start by asking what the user wants to tackle, or continue an explicitly approved task. Check the [launcher](../ACmain.py) and current files before relying on this snapshot.

## Baseline at the prototype import

The [application snapshot](https://github.com/glxytoni/AstroCalc/commit/d590457ecffd1e42e34668a0bcc99fc4f37e9472) includes 14 active calculators. Twelve use the newer UI. The count excludes Dashboard, Settings, Object Browser and disabled menu entries. The old flat library has already been split into packages. Plan future work against the current files rather than historical phase numbers.

| Area | Present in the snapshot | Remaining older calculator forms |
| --- | --- | --- |
| Physics & Relativity | Relativistic Kinetic Energy and Mass-Energy Calculator, including precision controls, energy comparisons and the Coal preset | Photon Energy / Spectrum and Schwarzschild Radius |
| Orbits & Spaceflight | Hohmann Transfer, Orbit Visualizer, Roche Limit, Rocket DeltaV and Gravity Assist with swappable plots | None |
| Stellar Astronomy | Stellar Magnitude with Eye exposure, Stellar Spectrum, Parallax Distance and Stellar Constant | None |
| Cosmology | Redshift Distance | None |
| Shared application | Dashboard, recents, themes, scaling, window preferences, restart, scrolling and reusable controls | Review Settings separately if requested |
| Catalogue | 22 built-in records, type and system browsing, object details, calculator presets and opt-in JPL small-body search with local snapshots | Expand coverage as data becomes available |

## Suggested next milestone | Complete UI 3.0

Proposed order only. Photon Energy has a direct connection to the existing spectrum scale. Schwarzschild Radius is a compact numerical conversion. Each can ship independently. Agree on a mockup and the update behavior before coding either.

### 1. Photon Energy / Spectrum

**User goal.** Enter a wavelength in familiar units and immediately understand its energy and spectral region.

- Start with [photons.py](../astrocalc_tools/physics/photons.py), [the shared spectrum classifier](../astrocalc_tools/core/spectrum.py) and the existing Stellar Spectrum graph. Preserve the `photon_energy` metre input and the details available from `photon_results`.
- Mock up a compact quantity field with units, prominent energy in eV and J, secondary momentum and period, and a disclosure for frequency, conversions and formulae. A small logarithmic band strip with a wavelength marker is an option if it improves orientation.
- Decide whether to retain a single wavelength input or add a frequency mode later. Choose an explicit or live update policy. The UI migration can stand alone.
- Verify 500 nm, 0.5 µm and 5 × 10⁻⁷ m yield about 2.47968 eV. Check just below, at and above 400 nm and 700 nm. Make sure field conversion and band labels agree. Exercise incomplete exponents, zero, negative and extreme inputs. Preserve momentum precision at long wavelengths.

### 2. Schwarzschild Radius

**User goal.** See the scale of the radius for a mass without manually converting astronomical masses to kilograms.

- Begin with [black_holes.py](../astrocalc_tools/physics/black_holes.py) and the layout in [Parallax Distance](../astrocalc_tools/stellar/parallax.py). Preserve `schwarzschild_radius_m`, the existing conversions and the non-rotating, uncharged model description.
- Propose a compact kg / solar mass selector, a primary result with an appropriate unit and expandable conversions. A catalogue mass shortcut could follow. Clearly label it as the theoretical radius corresponding to the chosen mass. Choosing a star or planet does not make it a black hole.
- The current form enforces a 2.2 × 10⁻⁸ kg minimum. Treat this as a UI constraint. Discuss any change separately. Agree whether a diagram conveys anything beyond the numerical result.
- Verify one solar mass gives roughly 2.953 km, doubling mass doubles the radius, and switching units preserves the result. Check the existing minimum, a value just below it, nonfinite values and empty edits.

### Completion criteria

Both calculators open through Dashboard and Tools, reuse an existing tab, support keyboard submission and retain access to their original outputs. The primary answer is easy to find on a 1080p laptop. Verify narrow layouts, both themes, scaling and scrolling using the [workflow](WORKFLOW.md). After the last migration, inventory imports of [forms.py](../astrocalc_tools/ui/forms.py) before proposing any cleanup. Other consumers and compatibility imports may remain.

## Later options requiring a decision

| Candidate | First question to settle | Useful completion check |
| --- | --- | --- |
| Settings polish | Which controls need the newer layout or clearer explanations? | Existing saved preferences load, preview works where supported and restart keeps the selected options. |
| Catalogue expansion | Which bodies or missing properties would unlock useful comparisons? | Every addition has stable identity, units, source notes and correct preset eligibility. Distinguish built-in objects from saved JPL snapshots. |
| Saved custom engine profiles | Which existing engine fields should persist, and how should custom names coexist with presets? | A saved profile reopens correctly, edits preserve built-in data and deleting a custom profile leaves a usable selection. |
| Orbit Analysis | How would this differ from Orbit Visualizer? | Define inputs and a worked example before enabling the placeholder. |
| Stellar Distance Estimation | Which method would complement Parallax and Stellar Magnitude? | Specify assumptions, uncertainties and a reference example before enabling the placeholder. |
| Release preparation | Is the intended distribution a Python checkout or a packaged Windows app? | Start from a clean directory, verify assets and dependencies, launch all tabs and agree on a release number and notes. |

## Keeping this roadmap useful

Move an item into the baseline when it is implemented and verified. Update the count, relevant guide links and user-facing README together. Record unresolved decisions with the affected calculator. For shared UI work, revisit tab switching, dashboard redraw cost, plot zoom versus page scrolling, and stale callbacks after closing tabs. Reserve a broad refactor for a specific recurring problem and discuss its scope first.
