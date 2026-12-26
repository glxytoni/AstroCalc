"""On-demand JPL Small-Body Database lookups and explicitly saved snapshots."""
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
import json
from math import isfinite, pi, sqrt
from pathlib import Path
import sqlite3
from threading import Lock
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

from ..models import CelestialObject, PhysicalProperties, OrbitalElements
from ...core.constants import G

_ENDPOINT = "https://ssd-api.jpl.nasa.gov/sbdb.api"
_serial = Lock()


@dataclass(frozen=True)
class Record:
    body: CelestialObject
    spk: str
    retrieved: str
    payload: dict
    extra: tuple

    @property
    def url(self):
        return _ENDPOINT + "?" + urlencode({"spk": self.spk, "phys-par": 1, "full-prec": 1})


def parse(data, retrieved):
    if not isinstance(data, dict):
        raise ValueError("Invalid JPL response.")
    if data.get("list"):
        choices = ", ".join(str(item.get("pdes") or item.get("name")) for item in data["list"][:5])
        raise ValueError(f"Multiple matches. Try a designation such as {choices}.")
    obj = data.get("object") or {}
    orbit = data.get("orbit") or {}
    spk = str(obj.get("spkid", ""))
    if not spk.isdecimal() or not obj.get("fullname") or not orbit.get("elements"):
        raise ValueError(data.get("message") or "No orbit found. Try a name or designation.")
    physical = {p["name"]: p.get("value") for p in data.get("phys_par") or []}
    elements = {p["name"]: p.get("value") for p in orbit["elements"]}

    def number(key, source=physical):
        try:
            value = float(source.get(key))
        except (ValueError, TypeError):
            return None
        return value if isfinite(value) else None

    def element(key):
        return number(key, elements)

    gm, diameter = number("GM"), number("diameter")
    mu = gm * 1e9 if gm and gm > 0 else None
    radius = diameter / 2 if diameter and diameter > 0 else None
    phys = PhysicalProperties(mean_radius_km=radius, bulk_density_g_cm3=number("density"), gm_m3_s2=mu)
    epoch = orbit.get("epoch")
    elements_record = OrbitalElements(
        semimajor_axis_au=element("a"), eccentricity=element("e"), inclination_deg=element("i"),
        longitude_of_ascending_node_deg=element("om"), reference_plane="JPL SBDB · J2000 ecliptic",
        epoch=f"JD {epoch} TDB" if epoch else None)
    kind = "Comet" if obj.get("kind", "").startswith("c") else "Asteroid"
    if obj.get("des") in ("1", "136108", "136199", "136472"):
        kind = "Dwarf planet"
    # Separate namespace from the built-in IDs, stable across saves and refreshes.
    body = CelestialObject(10**12 + int(spk), obj["fullname"].strip(), kind,
                           physical=phys, orbit=elements_record, short_name=obj.get("shortname"))
    extra = [
        ("Orbit class", (obj.get("orbit_class") or {}).get("name"), ""),
        ("Perihelion", element("q"), "AU"), ("Aphelion", element("ad"), "AU"),
        ("Argument of perihelion", element("w"), "°"), ("Mean anomaly", element("ma"), "°"),
        ("Orbital period", element("per"), "days"), ("Rotation period", number("rot_per"), "h"),
        ("Geometric albedo", number("albedo"), ""), ("Absolute magnitude H", number("H"), "mag"),
    ]
    if mu:
        extra.append(("Mass from GM", mu / G, "kg"))
        if radius:
            extra.extend([("Surface gravity (spherical)", phys.surface_gravity_m_s2, "m/s²"),
                          ("Escape speed (spherical)", sqrt(2 * mu / phys.mean_radius_m), "m/s")])
            if phys.bulk_density_g_cm3 is None:
                extra.append(("Density (spherical)", mu / G / (4 * pi / 3 * phys.mean_radius_m**3) / 1000, "g/cm³"))
    return Record(body, spk, retrieved, data, tuple(extra))


def fetch(query, *, refresh=False):
    params = {"spk" if refresh else "sstr": query, "phys-par": 1, "full-prec": 1}
    with _serial:
        try:
            response = urlopen(_ENDPOINT + "?" + urlencode(params), timeout=12)
        except HTTPError as exc:
            if exc.code not in (300, 400, 404):
                raise
            response = exc
        with response:
            try:
                data = json.loads(response.read(4_000_000))
            except ValueError:
                raise ValueError("JPL returned an unreadable response. Try again later.") from None
    record = parse(data, datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"))
    if refresh and record.spk != query:
        raise ValueError("JPL returned a different object. Saved data kept.")
    return record


def save(path: Path, record):
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=1)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS objects (spk TEXT PRIMARY KEY, retrieved TEXT, payload TEXT)")
        db.execute("INSERT OR REPLACE INTO objects VALUES (?, ?, ?)",
                   (record.spk, record.retrieved, json.dumps(record.payload)))


def load(path: Path):
    records = {}
    if path.exists():
        with closing(sqlite3.connect(path, timeout=1)) as db:
            for stamp, raw in db.execute("SELECT retrieved, payload FROM objects ORDER BY spk"):
                record = parse(json.loads(raw), stamp)
                records[record.body.object_id] = record
    return records
