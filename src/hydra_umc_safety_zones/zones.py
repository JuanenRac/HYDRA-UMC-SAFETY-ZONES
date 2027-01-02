# =============================================================================
# HYDRA-UMC-SAFETY-ZONES - src/hydra_umc_safety_zones/zones.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0 - see LICENSE
# =============================================================================
"""Real Warning/Danger zone definitions, matching the two-level perimeter
model described in the README (slowdown vs stop)."""
from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
from typing import TYPE_CHECKING

from hydra_umc_safety_zones.calibration import ZoneCalibration
from hydra_umc_safety_zones.shapes import Volume
from hydra_umc_safety_zones.finite import is_finite

if TYPE_CHECKING:
    from hydra_umc_safety_zones.robot_body import RobotBodySettings


class ZoneLevel(str, Enum):
    """Ordered by severity: DANGER always outranks WARNING when a single
    object breaches zones of both levels at once (see `breach.py`)."""

    WARNING = "warning"
    DANGER = "danger"


@dataclass(frozen=True)
class Zone:
    """A single named Warning or Danger perimeter."""

    zone_id: str
    level: ZoneLevel
    volume: Volume
    # Optional K, T and C of this zone alone (the "separation" object of the zone in the zones file). None means the zone declares none
    # of them (or not all: `separation_missing` names what is empty); then the machine-wide figures of the ZoneSet apply, if any.
    separation: "SeparationModel | None" = None
    separation_missing: tuple[str, ...] = ()


@dataclass(frozen=True)
class ZoneSet:
    """A zone list bound to the calibration that produced it. `calibration`
    is `None` only for a zones file that never declared one at all (see
    config.py) - `safety_state.py` treats that exactly like an expired
    calibration, never like "no calibration needed"."""

    zones: tuple[Zone, ...]
    calibration: ZoneCalibration | None
    # Optional ISO 13855 / ISO 13857 separation-distance model (see SeparationModel); None keeps only the linear margin below.
    separation: "SeparationModel | None" = None
    # The switch and tuning of the robot body (robot_body.py); None is the same as off: a request that carries a body is refused.
    robot_body: "RobotBodySettings | None" = None
    # Which of K, T and C the machine-wide "separation" object leaves empty (all three when the file has none); there is no default value.
    separation_missing: tuple[str, ...] = ("approach_speed_mps", "total_stop_time_s", "intrusion_distance_m")
    # When true (zones file key "separation_required"), a zone whose separation distance is not evaluated makes a verdict that would be
    # READY INHIBITED. Off by default so that a zones file written before this existed keeps its verdicts.
    separation_required: bool = False


# First real, bounded implementation of a velocity-proportional safety
# envelope: a zone's own configured volume is the unconditional floor - it
# never gets smaller - and grows by an extra margin proportional to the
# real head/tool velocity the caller supplies (POST /check's own optional
# `toolVelocityMps`, see api.py/config.py). A moving tool can travel this
# extra margin before an operator/controller has a chance to react, so
# growing the envelope by (gain * speed), capped at a fixed maximum, is a
# conservative first cut - not a physically-derived stopping-distance
# model (that needs real deceleration/reaction-time data this project does
# not have yet), but real, bounded, and always fail-safe: unknown/omitted
# velocity leaves the static zone completely unchanged.
VELOCITY_MARGIN_GAIN_M_PER_MPS = 0.15
VELOCITY_MARGIN_MAX_M = 0.5


# Largest margin any model may ask for: a sanity bound so that a mistyped parameter cannot grow a zone without limit.
SEPARATION_MARGIN_MAX_M = 10.0


@dataclass(frozen=True)
class SeparationModel:
    """Separation distance in the form of ISO 13855: ``S = K * T + C``, plus the distance the tool itself still travels while the
    protective function reacts and the machine stops.

    Nothing here is assumed: every figure comes from the installation's own risk assessment (the standard gives K = 2.0 m/s for
    walking and 1.6 m/s for the reach of a hand, but which applies, the reaction and stopping times measured on the machine, and the
    intrusion distance C of ISO 13857 depend on the cell). The model is opt-in; the linear margin always stays as the conservative
    floor, so enabling the model can only grow a zone, never shrink it.

    - ``approach_speed_mps``  K: speed at which a person approaches.
    - ``total_stop_time_s``   T: reaction time of the detection plus the stopping time of the machine.
    - ``intrusion_distance_m`` C: distance a body part can reach towards the hazard before it is detected (ISO 13857).
    - ``tool_deceleration_mps2`` optional: when given, the tool also travels v^2 / (2 a) while it brakes.
    """

    approach_speed_mps: float
    total_stop_time_s: float
    intrusion_distance_m: float
    tool_deceleration_mps2: float | None = None

    def __post_init__(self) -> None:
        for name in ("approach_speed_mps", "total_stop_time_s", "intrusion_distance_m"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not is_finite(value) or value < 0:
                raise ValueError(f"separation.{name} must be a finite number that is not negative, got {value!r}")
        if self.approach_speed_mps == 0 and self.total_stop_time_s == 0 and self.intrusion_distance_m == 0:
            raise ValueError("a separation model with every figure at zero would protect nothing")
        deceleration = self.tool_deceleration_mps2
        if deceleration is not None and (
            isinstance(deceleration, bool) or not isinstance(deceleration, (int, float)) or not is_finite(deceleration) or deceleration <= 0
        ):
            raise ValueError(f"separation.tool_deceleration_mps2 must be a finite number above zero, got {deceleration!r}")

    def margin_m(self, tool_velocity_mps: float) -> float:
        """The distance, in meters, the zones must grow by for a tool moving at ``tool_velocity_mps`` (finite, not negative)."""
        if not is_finite(tool_velocity_mps) or tool_velocity_mps < 0:
            raise ValueError(f"tool_velocity_mps must be a finite number that is not negative, got {tool_velocity_mps!r}")
        return min(self.required_m(tool_velocity_mps), SEPARATION_MARGIN_MAX_M)

    def required_m(self, tool_velocity_mps: float) -> float:
        """The distance the figures ask for, without the ceiling the zones are grown with."""
        distance = self.approach_speed_mps * self.total_stop_time_s + self.intrusion_distance_m
        distance += tool_velocity_mps * self.total_stop_time_s
        if self.tool_deceleration_mps2 is not None:
            distance += tool_velocity_mps**2 / (2.0 * self.tool_deceleration_mps2)
        return distance


def parse_separation_model(data: object) -> SeparationModel:
    """Reads the optional ``"separation"`` object of a zones file: ``{"approach_speed_mps": K, "total_stop_time_s": T,
    "intrusion_distance_m": C}`` plus an optional ``"tool_deceleration_mps2"``. Anything else in it is refused."""
    if not isinstance(data, dict):
        raise ValueError("separation must be a JSON object")
    allowed = {"approach_speed_mps", "total_stop_time_s", "intrusion_distance_m", "tool_deceleration_mps2"}
    unknown = sorted(set(data) - allowed)
    if unknown:
        raise ValueError(f"separation has unknown field(s): {unknown}")
    missing = sorted({"approach_speed_mps", "total_stop_time_s", "intrusion_distance_m"} - set(data))
    if missing:
        raise ValueError(f"separation is missing field(s): {missing}")
    return SeparationModel(
        approach_speed_mps=data["approach_speed_mps"],
        total_stop_time_s=data["total_stop_time_s"],
        intrusion_distance_m=data["intrusion_distance_m"],
        tool_deceleration_mps2=data.get("tool_deceleration_mps2"),
    )


SEPARATION_REQUIRED_FIGURES = ("approach_speed_mps", "total_stop_time_s", "intrusion_distance_m")


def parse_separation_params(data: object) -> "tuple[SeparationModel | None, tuple[str, ...]]":
    """Reads a ``"separation"`` object whose figures may still be empty: K, T and C are configuration with NO default value.

    Returns ``(model, missing)``. ``model`` is a SeparationModel only when K, T and C are all present; otherwise it is ``None`` and
    ``missing`` names every figure that is absent or ``null`` (an absent object misses all three). A value that is present but wrong
    (negative, not finite, not a number, all three zero) is refused with ValueError, never read as empty.
    """
    if data is None:
        return None, SEPARATION_REQUIRED_FIGURES
    if not isinstance(data, dict):
        raise ValueError("separation must be a JSON object")
    allowed = set(SEPARATION_REQUIRED_FIGURES) | {"tool_deceleration_mps2"}
    unknown = sorted(set(data) - allowed)
    if unknown:
        raise ValueError(f"separation has unknown field(s): {unknown}")
    missing = tuple(name for name in SEPARATION_REQUIRED_FIGURES if data.get(name) is None)
    if missing:
        for name in SEPARATION_REQUIRED_FIGURES:
            value = data.get(name)
            if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not is_finite(value) or value < 0):
                raise ValueError(f"separation.{name} must be a finite number that is not negative, got {value!r}")
        return None, missing
    return parse_separation_model(data), ()


def velocity_margin_m(tool_velocity_mps: float) -> float:
    """The extra margin (in meters) a zone's own static volume grows by for
    a given non-negative tool velocity - linear in speed, capped at
    `VELOCITY_MARGIN_MAX_M` so a single bad/huge velocity reading can never
    grow a zone without bound.
    """
    # NaN fails every comparison: min(nan * gain, MAX) is NaN, which builds a box of NaN that contains nothing - every zone would be silently switched off.
    if not is_finite(tool_velocity_mps):
        raise ValueError(f"tool_velocity_mps must be a finite number, got {tool_velocity_mps!r}")
    if tool_velocity_mps < 0:
        raise ValueError("tool_velocity_mps must be non-negative")
    return min(tool_velocity_mps * VELOCITY_MARGIN_GAIN_M_PER_MPS, VELOCITY_MARGIN_MAX_M)


def scale_zones_for_velocity(
    zones: tuple[Zone, ...], tool_velocity_mps: float | None, separation: SeparationModel | None = None
) -> tuple[Zone, ...]:
    """Returns `zones` unchanged when `tool_velocity_mps` is `None` (the
    fail-safe default: a caller that never supplies a real velocity value
    gets exactly today's static behavior, byte-for-byte, not a smaller or
    differently-shaped envelope) or when the computed margin rounds down to
    0. Otherwise returns a new tuple of `Zone`s with the exact same
    `zone_id`/`level`, each one's `volume` grown by `velocity_margin_m()`
    via `AABB.expanded()` - which itself refuses to ever shrink a volume.
    """
    zones = tuple(zones)
    if tool_velocity_mps is None:
        if separation is None and all(z.separation is None for z in zones):
            return zones
        # the separation distance does not depend on the tool: with a model configured the zones grow even when no velocity is given
        tool_velocity_mps = 0.0
    linear = velocity_margin_m(tool_velocity_mps)
    grown = []
    for zone in zones:
        model = zone.separation if zone.separation is not None else separation
        margin = linear
        if model is not None:
            # the model can only grow the envelope: the linear margin stays as the floor
            margin = max(margin, model.margin_m(tool_velocity_mps))
        if margin <= 0:
            grown.append(zone)
        else:
            grown.append(replace(zone, volume=zone.volume.expanded(margin)))
    return tuple(grown)
