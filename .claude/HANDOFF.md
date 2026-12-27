# AstroCalc shared handoff

For Claude Code and Codex. Read this first and refresh it after significant changes or when pausing work. Keep the current state here and longer-term proposals in the [roadmap](ROADMAP.md).

## Current state

- The user reviewed and approved AstroCalc 0.5.3 (AC_0.5.3). The Black Hole Calculator replaces Schwarzschild Radius, completing UI 3.0 for all 14 calculators.
- ACmain.py and the dashboard register the renamed tool. The Tk-independent model stays in physics/black_holes.py. The interface and diagram live in black_hole_tab.py and black_hole_plot.py.
- black_hole_units.py selects light-seconds, light-minutes, AU, light-days and ly. Both views and results pair those with compact metric equivalents. Precise metres remain in expanded conversions.
- Geometry is static. Log scale opens with tides collapsed. All four markers change mass. Expanding Tidal forces adds the red marker with cubic mass scaling. Body length and acceleration threshold stay fixed. Dragged mass uses editable scientific notation below 0.001 or at and above 1e6, with full precision retained internally. Shift and Ctrl + Shift reduce sensitivity by factors of 100 and 1,000. The last selected marker controls the inspector.

## Decisions to preserve

- Discuss code changes first and wait for explicit approval. A mockup request ends at the preview. For UI work show the actual UI and wait for explicit push approval. Include review adjustments in the same release. Push other completed patches and verify the remote tip.
- Keep dark mode as the default. Use shared UI components, support light mode and scaling down to 75%, and keep the main answer visible on a laptop.
- Gravity Assist retains the last valid plot through text edits. Enter or Calculate & Draw commits the fields. The angle slider previews live. Preserve each plot's camera when swapping the plot-only popout.
- Catalogue IDs remain stable. Group by type or parent in the browser. Keep user-saved JPL snapshots separate from built-in records.

## Checks and open issues

- Windows Python 3.14 passed all 19 automated tests including Tk-blocked imports. GUI checks exercised all 14 Calculate actions, Settings, Object Browser, reopen, both themes, 75/100/150%, all presets, mass units, validation, zoom and precision drags. Verified all four drags change mass at fixed tidal settings, including Shift and Ctrl + Shift. Recalculating retains unrounded mass. Verified all four inspectors at 900 × 700 and the 50-billion-solar-mass example. Fixed variable plot width during drag and unit rounding below 1 km. No confirmed open regression. Online JPL, cross-platform behaviour and exhaustive input coverage remain unverified.

## Next step

UI 3.0 is complete. No further changes have been approved.

[Project context](PROJECT_CONTEXT.md) · [Workflow](WORKFLOW.md) · [Roadmap](ROADMAP.md)
