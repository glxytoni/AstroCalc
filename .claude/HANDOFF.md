# AstroCalc shared handoff

For Claude Code and Codex. Read this first and refresh it after significant changes or when pausing work. Keep the current state here and longer-term proposals in the [roadmap](ROADMAP.md).

## Current state

- AC_0.5 marks the packaged baseline at a305354. AstroCalc 0.5.2 defers GUI imports in nine calculator modules, preserves direct numerical imports and moves photon marker math to core/spectrum.py. The launcher reads the package version. Run ACmain.py from the repository root.
- 13 of 14 calculators use UI 3.0. Photon Energy / Spectrum now has Photon properties and Photon flux. Both use the last calculated vacuum wavelength. Text edits commit on Enter or Calculate. Spectrum clicks and drags update live. Non-visible colours are illustrative.
- Photon flux assumes constant monochromatic power. The three plots show photon count over time and rate versus wavelength or power. The original photon_energy and photon_results interfaces remain available.

## Decisions to preserve

- Discuss code changes first and wait for explicit approval. A mockup request ends at the preview. Push each approved patch to GitHub and verify the remote tip.
- Keep dark mode as the default. Use shared UI components, support light mode and scaling down to 75%, and keep the main answer visible on a laptop.
- Gravity Assist retains the last valid plot through text edits. Enter or Calculate & Draw commits the fields. The angle slider previews live. Preserve each plot's camera when swapping the plot-only popout.
- Catalogue IDs remain stable. Group by type or parent in the browser. Keep user-saved JPL snapshots separate from built-in records.

## Checks and open issues

- All 76 Python files compiled and all 12 tests passed on Windows with Python 3.14. Run python -B -m unittest discover -s tests. The suite repeats numerical and photon tests in a fresh interpreter with tkinter and _tkinter blocked.
- Opened all 14 calculators and invoked their Calculate buttons, opened Settings and Object Browser, and reopened the photon tab. Photon checks included both modes, all seven bands, invalid input, plots, dark/light, 75/100/150% and 900 × 700. No known unresolved regression. Cross-platform behavior, online JPL and exhaustive UI coverage remain unverified.

## Next step

No further change is approved. If continuing UI 3.0, propose a Schwarzschild Radius mockup.

[Project context](PROJECT_CONTEXT.md) · [Workflow](WORKFLOW.md) · [Roadmap](ROADMAP.md)
