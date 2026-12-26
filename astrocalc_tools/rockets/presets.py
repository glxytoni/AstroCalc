"""Stage-local masses in tonnes and the matching installed engine complement."""

import csv
from typing import NamedTuple

from ..assets import DATA


class BlendGuide(NamedTuple):
    vehicle: str
    low: int
    suggested: int
    high: int


class StagePreset(NamedTuple):
    position: int
    name: str
    wet_t: float
    dry_t: float
    engine: str
    count: int
    blend: BlendGuide | None = None


STAGE_PRESETS = (
    # Nominal Apollo 11 configuration. Separate interstages and instrument unit excluded.
    # https://science.nasa.gov/wp-content/uploads/2023/09/Apollo_11.pdf
    StagePreset(1, "Saturn V · S-IC", 2278.25, 130.97, "F-1", 5, BlendGuide("Saturn V S-IC", 60, 65, 70)),
    StagePreset(2, "Saturn V · S-II", 480.43, 36.25, "J-2", 5),
    StagePreset(3, "Saturn V · S-IVB", 118.17, 11.34, "J-2", 1),
    # Artemis I. Add four 3.515 t RS-25s to NASA's engine-free core masses.
    # https://www.nasa.gov/wp-content/uploads/2022/03/sls-reference-guide-2022-v2-508-0.pdf
    StagePreset(1, "SLS · Artemis I core", 1102, 99.4, "RS-25", 4, BlendGuide("SLS core", 85, 90, 95)),
    StagePreset(2, "SLS · Artemis I ICPS", 32.7, 3.7, "RL10B-2", 1),
    # Falcon 9 model masses, Tables 2.16–2.17. Recovery reserves are not deducted.
    # https://ir-api.ua.edu/api/core/bitstreams/cafcf02b-b6e7-47d8-a41b-24b1ba12a154/content
    StagePreset(1, "Falcon 9 · First stage (estimate)", 433.1, 22.2, "Merlin 1D", 9, BlendGuide("Falcon 9", 60, 70, 75)),
    StagePreset(2, "Falcon 9 · Second stage (estimate)", 111.5, 4.0, "Merlin Vacuum", 1),
    # Atlas V 400-series, single-engine Centaur, figure 1.4.1-3.
    # https://www.ulalaunch.com/docs/default-source/rockets/atlasvusersguide2010.pdf
    StagePreset(1, "Atlas V · Common Core Booster", 305.143, 21.054, "RD-180", 1, BlendGuide("Atlas V 401", 70, 75, 80)),
    StagePreset(2, "Atlas V · Centaur III", 23.073, 2.243, "RL10A-4-2", 1),
    # Representative CBC mass with the upgraded RS-68A. DCSS reference masses, tables 8–9.
    # https://ntrs.nasa.gov/api/citations/20060004772/downloads/20060004772.pdf
    # https://www.faa.gov/about/office_org/headquarters_offices/ast/media/2018_ast_compendium.pdf
    # https://bulletin.incas.ro/files/onel__chelaru__vol_12_iss_3.pdf
    StagePreset(1, "Delta IV · Common Booster Core", 226.4, 26.76, "RS-68A", 1, BlendGuide("Delta IV Medium+", 80, 85, 90)),
    StagePreset(2, "Delta IV · DCSS (4 m)", 24.17, 2.85, "RL10B-2", 1),
    StagePreset(2, "Delta IV · DCSS (5 m)", 30.71, 3.49, "RL10B-2", 1),
)


def load_booster_presets():
    """Read the researched per-booster values directly from the prototype catalog."""
    catalog = DATA / "srb_presets.csv"
    with catalog.open(newline="", encoding="utf-8-sig") as stream:
        return {
            f"{row['vehicle']} · {row['booster']}": {
                "wet_t": row["wet_mass_t"], "dry_t": row["dry_mass_t"],
                "isp": row["vacuum_isp_s"], "burn_time": row["burn_time_s"],
            }
            for row in csv.DictReader(stream)
        }
