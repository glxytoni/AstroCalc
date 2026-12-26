"""Physical constants and reference values shared by AstroCalc."""

# SI definitions and CODATA 2022, https://physics.nist.gov/cuu/Constants/Table/allascii.txt
G = 6.67430e-11                 # m³/(kg·s²)
LIGHT_SPEED_M_S = 299_792_458
PLANCK_J_S = 6.62607015e-34
BOLTZMANN_J_K = 1.380649e-23
JOULES_PER_EV = 1.602176634e-19
STANDARD_GRAVITY_M_S2 = 9.80665
SECOND_RADIATION_NM_K = PLANCK_J_S * LIGHT_SPEED_M_S / BOLTZMANN_J_K * 1e9
# Positive root of x = 5(1 - exp(-x)) for the wavelength form of Planck's law.
WIEN_PEAK_X = 4.965114231744276
WIEN_NM_K = SECOND_RADIATION_NM_K / WIEN_PEAK_X

# IAU nominal luminosity and radius, https://doi.org/10.3847/0004-6256/152/2/41
SOLAR_LUMINOSITY_W = 3.828e26
SOLAR_RADIUS_KM = 695_700
SOLAR_MASS_KG = 1.9885e30       # Adopted catalogue mass, not a nominal constant.
EARTH_RADIUS_M = 6.378e6        # Reference radius for Roche-limit conversions.

# Approximate comparison scale used by the energy calculators.
TYPE_IA_ENERGY_J = 1.5e44
