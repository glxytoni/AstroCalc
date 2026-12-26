"""Ideal sequential staging and simultaneous core/booster burns. No UI dependencies."""

import math

from ..core.constants import STANDARD_GRAVITY_M_S2


def boosted_first_stage(core, core_input, boosters):
    """Split the first-stage burn at simultaneous booster burnout and casing separation."""
    count = boosters["count"]
    wet, dry, isp, time = (boosters[k] for k in ("wet_t", "dry_t", "isp", "burn_time"))
    if type(count) is not int or count < 1:
        raise ValueError("Booster quantity must be a positive whole number.")
    if not all(math.isfinite(v) and v > 0 for v in (wet, dry, isp, time)) or wet <= dry:
        raise ValueError("Each booster needs positive masses, Isp and burn time, with fueled mass above empty mass.")
    if core["burn_time"] is None:
        raise ValueError("Enter Stage 1 core thrust in Engine details to calculate the shared burn.")
    if time > core["burn_time"] and not math.isclose(time, core["burn_time"], rel_tol=1e-12):
        raise ValueError(f"Boosters must burn out by core burnout ({core['burn_time']:.2f} s).")
    time = min(time, core["burn_time"])
    booster_propellant = count * (wet - dry)
    casing_mass = count * dry
    booster_flow = booster_propellant / time  # tonnes / second
    booster_thrust = booster_flow * STANDARD_GRAVITY_M_S2 * isp  # kN
    core_flow = core["mass_flow"] / 1000
    combined_thrust = core_input["thrust_kn"] + booster_thrust
    remaining_time = core["burn_time"] - time
    remaining_fuel = core_flow * remaining_time
    after_drop = core["final_mass_t"] + remaining_fuel
    before_drop = after_drop + casing_mass
    launch_mass = core["initial_mass_t"] + count * wet
    burned = core_flow * time + booster_propellant
    combined_dv = combined_thrust / (core_flow + booster_flow) * math.log1p(burned / before_drop)
    solo_dv = STANDARD_GRAVITY_M_S2 * core_input["isp"] * math.log1p(remaining_fuel / core["final_mass_t"])
    start_twr = combined_thrust / launch_mass / STANDARD_GRAVITY_M_S2
    if not all(math.isfinite(v) for v in (launch_mass, before_drop, combined_dv, solo_dv, start_twr, combined_thrust)):
        raise ValueError("Booster values exceed the supported numerical range.")
    phases = [("Core + boosters", combined_dv, time)]
    if remaining_time > 0:
        phases.append(("Core alone", solo_dv, remaining_time))
    return dict(core, delta_v=combined_dv + solo_dv, initial_mass_t=launch_mass,
                mass_ratio=launch_mass / core["final_mass_t"], start_twr=start_twr,
                end_twr=core["end_twr"] if remaining_time else combined_thrust / before_drop / STANDARD_GRAVITY_M_S2,
                propellant_t=core["propellant_t"] + booster_propellant, mass_flow=None,
                phases=phases, booster_count=count, booster_isp=isp,
                booster_thrust_kn=booster_thrust, casing_mass_t=casing_mass,
                separation_mass_t=after_drop, before_drop_t=before_drop,
                combined_thrust_kn=combined_thrust, combined_propellant_t=burned,
                combined_isp=combined_thrust / (core_flow + booster_flow) / STANDARD_GRAVITY_M_S2,
                remaining_propellant_t=remaining_fuel,
                core_only_twr=core_input["thrust_kn"] / after_drop / STANDARD_GRAVITY_M_S2 if remaining_time else None)


def calculate_rocket_stages(stages, payload_t=0.0, *, boosters=None, sea_level_thrust_kn=None):
    """Ideal sequential staging; masses in tonnes, thrust in kN, Isp in seconds.

    Stage 1 burns first. Each stage's masses exclude payload and other stages.
    Spent dry mass is discarded before the next stage; payload is retained.
    Optional Stage 1 boosters use count, wet_t and dry_t per motor, isp in
    seconds, and burn_time in seconds from ignition to casing separation.
    For an ascent blend, supply the core's sea-level thrust separately for
    the liftoff check. Burn times and stage TWR still use the blended thrust.
    """
    if not math.isfinite(payload_t) or payload_t < 0:
        raise ValueError("Payload must be finite and at least zero.")
    if not stages:
        raise ValueError("Add at least one stage.")
    clean = []
    for index, stage in enumerate(stages, 1):
        wet, dry, isp = (stage[key] for key in ("wet_t", "dry_t", "isp"))
        thrust = stage.get("thrust_kn")
        if not all(math.isfinite(v) and v > 0 for v in (wet, dry, isp)):
            raise ValueError(f"Stage {index}: wet mass, dry mass and Isp must be finite and positive.")
        if dry >= wet:
            raise ValueError(f"Stage {index}: dry mass must be less than wet mass.")
        if thrust is not None and (not math.isfinite(thrust) or thrust <= 0):
            raise ValueError(f"Stage {index}: thrust must be positive, or left blank.")
        clean.append(dict(wet_t=wet, dry_t=dry, isp=isp, thrust_kn=thrust))
    results = []
    mass_above = payload_t
    for index in range(len(clean) - 1, -1, -1):
        stage = clean[index]
        wet, dry, isp = (stage[key] for key in ("wet_t", "dry_t", "isp"))
        m0, mf = wet + mass_above, dry + mass_above
        propellant = wet - dry
        exhaust_velocity = isp * STANDARD_GRAVITY_M_S2
        delta_v = exhaust_velocity * math.log1p(propellant / mf)
        burn_time = start_twr = end_twr = mass_flow = None
        if stage["thrust_kn"] is not None:
            thrust = stage["thrust_kn"]
            # kN / tonnes is m/s²; keep these units to avoid unnecessary scaling.
            start_twr = (thrust / m0) / STANDARD_GRAVITY_M_S2
            end_twr = (thrust / mf) / STANDARD_GRAVITY_M_S2
            mass_flow = (thrust / exhaust_velocity) * 1000
            burn_time = (propellant / thrust) * exhaust_velocity
        values = (m0, mf, delta_v, mass_flow, burn_time, start_twr, end_twr)
        if any(v is not None and not math.isfinite(v) for v in values):
            raise ValueError(f"Stage {index+1}: values exceed the supported numerical range.")
        results.append(dict(
            index=index+1, delta_v=delta_v, propellant_t=propellant,
            initial_mass_t=m0, final_mass_t=mf, mass_ratio=m0/mf,
            burn_time=burn_time, start_twr=start_twr, end_twr=end_twr,
            mass_flow=mass_flow, thrust_kn=stage["thrust_kn"], isp=isp,
        ))
        mass_above = m0
    results.reverse()
    if boosters is not None:
        results[0] = boosted_first_stage(results[0], clean[0], boosters)
        mass_above = results[0]["initial_mass_t"]
    total_delta_v = math.fsum(stage["delta_v"] for stage in results)
    total_burn_time = (math.fsum(stage["burn_time"] for stage in results)
                       if all(stage["burn_time"] is not None for stage in results) else None)
    if not math.isfinite(total_delta_v) or (total_burn_time is not None and not math.isfinite(total_burn_time)):
        raise ValueError("Totals exceed the supported numerical range.")
    launch_twr = results[0]["start_twr"]
    if sea_level_thrust_kn is not None:
        if not math.isfinite(sea_level_thrust_kn) or sea_level_thrust_kn <= 0:
            raise ValueError("Sea-level core thrust must be positive and finite.")
        launch_thrust = sea_level_thrust_kn + results[0].get("booster_thrust_kn", 0)
        launch_twr = launch_thrust / mass_above / STANDARD_GRAVITY_M_S2
    return dict(
        stages=results, total_delta_v=total_delta_v, total_burn_time=total_burn_time,
        launch_mass_t=mass_above, payload_t=payload_t, launch_twr=launch_twr,
    )
