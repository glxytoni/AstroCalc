"""Planar Sun-centred conics for a patched flyby, in AU and km/s.

Place the Sun at (0, 0) and the planet at (0, R). Local prograde points
left and inward points down, so a flyby velocity (u, v) becomes (-u, -v)
in Cartesian coordinates. Use R and the circular speed as natural units.
"""

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class SolarOrbit:
    radius: float
    speed: float
    eccentricity: float
    perihelion: float
    aphelion: float | None
    excess_speed: float | None
    # Dimensionless inverse semimajor axis, signed angular momentum,
    # direction of perihelion, and anomaly at the encounter.
    alpha: float
    h: float
    axis: tuple[float, float]
    encounter: float

    def point(self, anomaly):
        """Position in AU, parameterized in the direction of motion.

        Half-angle forms avoid subtracting two large nearly equal distances
        close to escape. The sign of h also handles retrograde trajectories.
        """
        if self.alpha > 0:
            offset = 2 * math.sin(anomaly / 2)**2 / self.alpha
            along = self.h * math.sin(anomaly) / math.sqrt(self.alpha)
        elif self.alpha < 0:
            offset = 2 * math.sinh(anomaly / 2)**2 / -self.alpha
            along = self.h * math.sinh(anomaly) / math.sqrt(-self.alpha)
        else:
            offset = anomaly**2 / 2
            along = self.h * anomaly
        x = self.perihelion - self.radius * offset
        y = self.radius * along
        ux, uy = self.axis
        return x * ux - y * uy, x * uy + y * ux

    def _anomaly_at(self, distance):
        """Positive anomaly at a given solar distance, capped at aphelion."""
        if self.aphelion is not None and distance >= self.aphelion:
            return math.pi
        z = max(0.0, distance - self.perihelion) / (self.radius * self.eccentricity)
        if self.alpha > 0:
            return 2 * math.asin(min(1.0, math.sqrt(z * self.alpha / 2)))
        if self.alpha < 0:
            return 2 * math.asinh(math.sqrt(z * -self.alpha / 2))
        return math.sqrt(2 * z)

    def arcs(self, direction, outer_radius, sun_radius):
        """Yield polylines from the encounter into the past (-1) or future (+1).

        Split closed paths at the opposite eccentric anomaly for styling.
        Stop at the solar surface, and never connect across a clipped arc.
        """
        start = self.encounter
        limit = self._anomaly_at(max(outer_radius, self.radius * 1.01))
        closed = self.alpha > 0
        end = start + direction * math.pi if closed else direction * limit
        if self.perihelion < sun_radius:
            impact = self._anomaly_at(sun_radius)
            if start * direction < 0:
                end = math.copysign(impact, start)
            elif closed:
                end = direction * (math.tau - impact)

        # A visible stretch may wrap through aphelion on a closed orbit.
        offsets = (0, direction * math.tau) if closed else (0,)
        if closed and limit == math.pi:
            # Keep the whole branch continuous through aphelion.
            offsets = (0,)
            limit = math.tau
        for center in offsets:
            low = max(min(start, end), center - limit)
            high = min(max(start, end), center + limit)
            if high <= low:
                continue
            a, b = (low, high) if direction > 0 else (high, low)
            steps = 240
            points = [self.point(a + (b - a) * i / steps) for i in range(steps + 1)]
            if a == start:
                points[0] = (0.0, self.radius)
            yield points


def solar_orbit(radius_au, planet_speed, velocity):
    """Turn a flyby's Sun-relative velocity into a conic at the planet."""
    speed = math.hypot(*velocity)
    h = velocity[0] / planet_speed
    radial = -velocity[1] / planet_speed
    alpha = 2 - (speed / planet_speed)**2
    if abs(alpha) < 1e-12:
        alpha = 0.0

    # e-vector = v × h / mu - r_hat. A circular orbit has no unique apsis.
    ex, ey = radial * h, (h - 1) * (h + 1)
    e = math.hypot(ex, ey)
    if e < 1e-13:
        e, alpha, axis, encounter = 0.0, 1.0, (0.0, 1.0), 0.0
    else:
        axis = (ex / e, ey / e)
        if alpha > 0:
            encounter = math.atan2(radial * math.sqrt(alpha), 1 - alpha)
        elif alpha < 0:
            encounter = math.asinh(radial * math.sqrt(-alpha) / e)
        else:
            encounter = radial

    perihelion = radius_au * h**2 / (1 + e)
    aphelion = radius_au * (1 + e) / alpha if alpha > 0 else None
    excess = planet_speed * math.sqrt(-alpha) if alpha < 0 else (0.0 if alpha == 0 else None)
    return SolarOrbit(radius_au, speed, e, perihelion, aphelion, excess, alpha, h, axis, encounter)
