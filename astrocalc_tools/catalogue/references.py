"""Object notes, data sources and image credits keyed by permanent ID."""

from typing import NamedTuple

from .models import SUN_ID


# Luminosity sources and notes, keyed by permanent object ID.
LUMINOSITY_REFERENCES = {
    1: (  # Sun
        "https://doi.org/10.3847/0004-6256/152/2/41",
        "Nominal solar bolometric luminosity (IAU 2015 Resolution B3).",
    ),
    2: (  # Proxima Centauri
        "https://doi.org/10.1051/0004-6361/201730582",
        "Bolometric luminosity from the integrated stellar spectrum.",
    ),
    3: (  # Sirius A
        "https://arxiv.org/abs/1010.3790",
        "Bolometric luminosity of the primary component.",
    ),
    4: (  # Polaris Aa
        "https://www.aspbooks.org/publications/529/072.pdf",
        "Representative luminosity of the pulsating component, from log10(L/L☉) = 3.38.",
    ),
    5: (  # Betelgeuse
        "https://doi.org/10.1088/0004-6256/135/4/1430",
        "Distance-dependent bolometric estimate adopting 197 pc.",
    ),
    6: (  # R136a1
        "https://academic.oup.com/mnras/article/499/2/1918/5905414",
        "Stellar atmosphere estimate for the individual WN5h star.",
    ),
    7: (  # RX J1856.5−3754
        "https://academic.oup.com/mnras/article/429/4/3517/1020347",
        "Thermal luminosity seen from afar. The preset uses the logarithmic midpoint "
        "of the published model range, log10(L in erg/s) = 31.4 to 32.5.",
    ),
    8: (  # 3C 273
        "https://www.aanda.org/articles/aa/pdf/2005/21/aa1206-04.pdf",
        "Approximate bolometric luminosity (10⁴⁷ erg/s). The disk and jet emit directionally.",
    ),
}

# Solar radius follows IAU B3. For gravity use the individual body GM entries in
# JPL NAIF gm_de440.tpc (Sun 10, Mercury 199 through Pluto 999, Moon 301,
# Phobos 401 and Io 501). Multiply by 10^9 to convert km³/s² to m³/s².
# Moon, Phobos, Io: JPL satellite GM, mean radii, densities and mean elements;
# satellite masses rounded from GM / G (G = 6.67430e-11 SI).
# Pluto: JPL dwarf-planet physical parameters. Rounded heliocentric elements
# from NASA's Pluto Fact Sheet (J2000).
# Bennu: OSIRIS-REx measured mean diameter, mass, density and rotation.
# 67P: Rosetta-era nucleus properties. Radius is volume-equivalent;
# rotation is pre-perihelion and changes with outgassing.
# https://archives.esac.esa.int/psa/ftp/INTERNATIONAL-ROSETTA-MISSION/SHAPE/RO-C-MULTI-5-67P-SHAPE-V2.0/DOCUMENT/EAICD.PDF
# https://archives.esac.esa.int/psa/ftp/pub/mirror/INTERNATIONAL-ROSETTA-MISSION/ROSINA/RO-C-ROSINA-3-ESC2-V2.0/DOCUMENT/TH1_DFMS_MH.PDF
#
# Planet sources and notes (IDs 9–16):
# Mean diameter uses the volumetric mean radius. Negative rotation periods are retrograde.
# Table 1, epoch J2000 values only. Earth's orbit describes the Earth–Moon barycentre;
# its physical properties describe Earth alone. Signed angles follow the published fit.

# Notes and property/evolution references for the six stellar profiles, by permanent ID.
STELLAR_REFERENCES = {
    1: ("The radius and effective temperature use IAU nominal values.",
        (("NASA · Sun facts", "https://science.nasa.gov/sun/facts/"),)),
    2: ("Age assumes membership in the Alpha Centauri system. The lifetime and helium remnant are low-mass model predictions.",
        (("Kervella et al. · Mass and radius", "https://doi.org/10.1051/0004-6361/201629930"),
         ("Turbet et al. · Adopted temperature and age", "https://www.aanda.org/articles/aa/pdf/2016/12/aa29577-16.pdf"),
         ("Laughlin et al. · Low-mass stellar evolution", "https://doi.org/10.1086/304125"))),
    3: ("The remaining time is a rough comparison with a two-solar-mass evolutionary track. The age and fate refer to Sirius A.",
        (("Bond et al. · Dynamical mass and age", "https://arxiv.org/abs/1703.10625"),
         ("Ekström et al. · Stellar lifetimes", "https://doi.org/10.1051/0004-6361/201117751"))),
    4: ("The radius and temperature are representative values across a pulsation cycle. Different evolutionary crossings and a possible past merger complicate the age and remaining lifetime.",
        (("Evans et al. · Dynamical mass and radius", "https://arxiv.org/abs/2407.09641"),
         ("Usenko et al. · Temperature", "https://academic.oup.com/mnras/article/362/4/1219/988736"),
         ("Neilson et al. · Age and evolution", "https://www.aspbooks.org/publications/529/072.pdf"))),
    5: ("Radius and temperature follow the 197 pc reference used for this catalogue's luminosity. The representative present mass comes from a separate model range of 16.5–19 solar masses. The collapse timescale depends on the core's burning stage.",
        (("Dolan et al. · Radius, temperature and age", "https://doi.org/10.3847/0004-637X/819/1/7"),
         ("Joyce et al. · Present mass and evolutionary stage", "https://doi.org/10.3847/1538-4357/abb8db"))),
    6: ("The mass is the present evolutionary mass and the radius is the effective atmospheric radius. Gravity excludes radiative acceleration. The remaining time is an order-of-magnitude comparison with a 2.5–3 million year total lifetime. Wind losses strongly affect the final core.",
        (("Bestenlehner et al. · Table 1", "https://academic.oup.com/mnras/article/499/2/1918/5905414"),
         ("Crowther · Lifetime and possible fates", "https://pacrowther.sites.sheffield.ac.uk/r136a1-faqs"))),
}


class Photo(NamedTuple):
    filename: str
    credit: str
    url: str


PHOTOS = {
    19: Photo("phobos.png", "Photo · NASA/JPL-Caltech/University of Arizona",
              "https://science.nasa.gov/resource/martian-moon-phobos/"),
}

_GM_SOURCE = ("JPL · Gravitational parameters", "https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/gm_de440.tpc")
_GM_IDS = {SUN_ID, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20}
_PLANET_PROPERTIES = ("JPL · Physical parameters", "https://ssd.jpl.nasa.gov/planets/phys_par.html")
_DENSITY_BY_KIND = {
    "Planet": _PLANET_PROPERTIES,
    "Dwarf planet": _PLANET_PROPERTIES,
    "Moon": ("JPL · Satellite properties", "https://ssd.jpl.nasa.gov/sats/phys_par/"),
}
_DENSITY_BY_ID = {
    SUN_ID: ("NASA · Sun fact sheet", "https://nssdc.gsfc.nasa.gov/planetary/factsheet/sunfact.html"),
    21: ("OSIRIS-REx · Asteroid bulk density", "https://pmc.ncbi.nlm.nih.gov/articles/PMC7323631/"),
    22: ("Rosetta · Nucleus bulk density", "https://doi.org/10.1038/nature16535"),
}
_KIND_LINKS = {
    "Planet": (("JPL · Approximate orbital elements", "https://ssd.jpl.nasa.gov/planets/approx_pos.html"),),
    "Moon": (("JPL · Satellite orbits", "https://ssd.jpl.nasa.gov/sats/elem/"),),
}
_OBJECT_NOTES = {
    7: ("Mass and radius are model estimates from the 4P fit in Table 1. The 68% intervals "
        "are 1.01–1.91 M☉ and 11.71–13.05 km. The Hubble parallax gives 123 pc (+11/−15). "
        "Gravity uses the Newtonian approximation GM/R². Density uses a spherical volume."),
    8: ("The central black hole mass estimate uses log₁₀(M/M☉) = 8.55 (+0.21/−0.15). "
        "The Schwarzschild radius assumes zero spin and charge. The luminous disk and jet "
        "extend beyond that scale."),
    19: "Phobos rotates once per orbit around Mars. Both periods are sidereal.",
    20: "Io rotates once per orbit around Jupiter. Both periods are sidereal.",
}
_OBJECT_LINKS = {
    7: (("Mass and radius · Table 1", "https://arxiv.org/pdf/2403.04023#page=5"),
        ("X-ray pulsations and spin", "https://arxiv.org/abs/2209.03874"),
        ("Hubble parallax", "https://arxiv.org/abs/1008.1709")),
    8: (("Li et al. · Black hole mass and redshift", "https://arxiv.org/pdf/2502.18856"),),
    19: (("NASA · Phobos periods", "https://nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html"),),
    20: (("NASA · Io periods", "https://nssdc.gsfc.nasa.gov/planetary/factsheet/joviansatfact.html"),),
    18: (("NASA · Pluto orbit", "https://nssdc.gsfc.nasa.gov/planetary/factsheet/plutofact.html"),),
    21: (("OSIRIS-REx · Bennu", "https://doi.org/10.1038/s41586-019-1033-6"),
         ("Bennu orbit", "https://doi.org/10.1111/maps.12353")),
    22: (("Rosetta-era orbit", "https://astro.troja.mff.cuni.cz/davok/papers/67p_shape_AJ2018.pdf"),),
}


def density_reference(obj):
    """Return the physical-property citation used in both Roche Limit and the browser."""
    return _DENSITY_BY_ID.get(obj.object_id, _DENSITY_BY_KIND.get(obj.kind))


def references_for(obj):
    """Return descriptive notes and labelled links for the selected object."""
    notes, links = [], []
    if obj.luminosity:
        notes.append(obj.luminosity.note)
        links.append(("Luminosity reference", obj.luminosity.source_url))
    if obj.object_id in _OBJECT_NOTES:
        notes.append(_OBJECT_NOTES[obj.object_id])
    if obj.object_id in STELLAR_REFERENCES:
        note, sources = STELLAR_REFERENCES[obj.object_id]
        if obj.physical and obj.physical.surface_gravity_m_s2 is not None:
            note = "Gravity is calculated at the adopted radius using GM/R². " + note
        notes.append(note)
        links.extend(sources)
    source = density_reference(obj)
    if source:
        links.append(source)
    if obj.object_id in _GM_IDS:
        links.append(_GM_SOURCE)
    links.extend(_KIND_LINKS.get(obj.kind, ()))
    links.extend(_OBJECT_LINKS.get(obj.object_id, ()))
    photo = PHOTOS.get(obj.object_id)
    if photo:
        links.append((photo.credit, photo.url))
    return notes, links
