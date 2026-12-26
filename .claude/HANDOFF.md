# AstroCalc shared handoff

For Claude Code and Codex. Read this first and refresh it after significant changes or when pausing work. Keep the current state here and longer-term proposals in the [roadmap](ROADMAP.md).

## Current state

- The [application baseline](https://github.com/glxytoni/AstroCalc/commit/d590457ecffd1e42e34668a0bcc99fc4f37e9472) replaced the flat 0.4.1 layout with the packaged prototype. No new release number was assigned. Launch [ACmain.py](../ACmain.py) from the project root.
- All 14 calculators are available. Twelve use UI 3.0. Photon Energy / Spectrum and Schwarzschild Radius still use older forms with global theming. Orbit Analysis and Stellar Distance Estimation are disabled placeholders.
- Recent physics work includes the Mass-Energy Calculator's three modes, precision controls, Type Ia comparison and Coal preset. One kilogram of coal corresponds to 25.8 MJ in this model.
- The latest documentation change establishes this shared handoff and maintenance instructions for both agents. No calculator change is in progress.

## Decisions to preserve

- Discuss code changes first and wait for explicit approval. A mockup request ends at the preview.
- Keep dark mode as the default. Use shared UI components, support light mode and scaling down to 75%, and keep the main answer visible on a laptop.
- Gravity Assist retains the last valid plot through text edits. Enter or Calculate & Draw commits the fields. The angle slider previews live. Preserve each plot's camera when swapping the plot-only popout.
- Catalogue IDs remain stable. Group by type or parent in the browser. Keep user-saved JPL snapshots separate from built-in records.

## Checks and open issues

- At the application import, 71 Python files compiled and all 14 calculators, Settings and Object Browser opened in a clean copy. Reference checks passed for a 500 nm photon, a solar-mass Schwarzschild radius, coal conversion and solar irradiance at 1 AU. See the [workflow](WORKFLOW.md) for commands.
- No confirmed unresolved bug was recorded at handoff. Previous reports of blank tabs, slow Dashboard redraws and plots clearing during edits are regression checks. Their behavior was not exhaustively retested in the import smoke check.
- Full interaction coverage, online JPL search and cross-platform behavior remain unverified. The snapshot has no checked-in automated test suite.

## Next step

No implementation is approved yet. If continuing UI 3.0, propose a Photon Energy / Spectrum mockup first, then consider Schwarzschild Radius. Confirm priorities with the user. For an interrupted task, replace this section with the approved scope, affected files, last successful check and next concrete action.

[Project context](PROJECT_CONTEXT.md) · [Workflow](WORKFLOW.md) · [Roadmap](ROADMAP.md)
