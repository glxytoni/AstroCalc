# AstroCalc Toolkit | Claude Code guide

AstroCalc is a Python/Tkinter desktop application for exploring astronomy, relativity and spaceflight. Start in the directory containing `ACmain.py`, `requirements.txt` and `astrocalc_tools/`. Use the checked-out files as the source of truth.

Read [the shared handoff](HANDOFF.md) at the start of a work session. After significant changes, update it in the same change set, including when pausing unfinished work. Record what changed, decisions, checks run, unresolved issues and the next step. Keep it concise, replace stale status, and distinguish confirmed bugs from unverified reports. Leave out secrets and personal paths.

## Working agreement

- **Discuss code changes briefly and wait for an explicit go-ahead before writing or editing code.** A design question, a request to investigate, a mockup request or praise for a design is a discussion step. “Go ahead” or “do it” authorizes the agreed scope. If that approval is already present, proceed.
- For a UI change, show the proposed layout and interactions first. When asked for a mockup, produce a visual preview and stop there. Treat its numbers and curves as illustrations to verify independently.
- Keep the implementation focused. Reuse shared components, keep numerical functions callable independently of the UI and avoid unrelated cleanup. Discuss broad reorganizations and backups separately.
- Communicate concisely. Name the affected calculator, what changed, what was actually checked and any limitations. Distinguish local edits, commits and published changes.
- If work resumes after an interruption, check the last approved request, working tree and actual files before continuing. A roadmap entry alone is not authorization.

## Read as needed

| Task | Guide |
| --- | --- |
| Understand the application, units, data ownership or an existing feature | [Project context](PROJECT_CONTEXT.md) |
| Run the app, change a tab, validate a result or prepare a handoff | [Development workflow](WORKFLOW.md) |
| Identify what remains and which ideas still need a decision | [Roadmap](ROADMAP.md) |
| Look up a user interaction or fresh installation | [User guide](../README.md) |

## Start here

1. Check the current branch and local edits if working in Git. Older revisions use a flat `aclib.py`. The current application is the `astrocalc_tools` package.
2. Follow the calculator's registration in [ACmain.py](../ACmain.py) to its tab builder. Look at a recently updated sibling before introducing a new pattern.
3. Launch with `python .\ACmain.py` from the project root using an environment with Tk and the pinned dependencies. For a fresh setup, follow the workflow.
4. Preserve a compact, readable layout at laptop resolutions. Dark is the default. Support light mode, live scaling, and scrolling. Keep the primary result close to the inputs.
5. Check a representative calculation and the interactions touched. Use isolated preferences for automated GUI checks. Never commit user settings, JPL caches, virtual environments, backups, logs or credentials.

The current milestone is completing UI 3.0. Photon Energy / Spectrum and Schwarzschild Radius are the two remaining calculator migrations. Confirm the current state in the launcher before planning the next change.
