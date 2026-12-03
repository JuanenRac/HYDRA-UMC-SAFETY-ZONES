# =============================================================================
# HYDRA-UMC-SAFETY-ZONES - src/hydra_umc_safety_zones/geometry.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0 - see LICENSE
# =============================================================================
"""Real 3D geometry primitives: points and axis-aligned bounding volumes.

Deliberately hardware-independent: everything here operates on plain
(x, y, z) floats, regardless of whether they came from a real Hailo-8
spatial segmentation pipeline or a test fixture. The Hailo-8 dependency
this project's README describes lives entirely upstream, in how those
coordinates get produced - not in whether a point is inside a box.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from hydra_umc_safety_zones.finite import is_finite


@dataclass(frozen=True)
class Point3D:
    """A point in the robot cell's shared 3D workspace frame, in meters.

    Every coordinate must be a finite number. A NaN coordinate makes every comparison false: a zone corner that is NaN would silently switch the zone off (`contains()` is always False),
    and an object whose position is NaN would never be inside any zone. Both are refused here, so a library caller that builds a point directly is as safe as the JSON edge (`config.py`).
    """

    x: float
    y: float
    z: float

    def __post_init__(self) -> None:
        if not all(is_finite(value) for value in (self.x, self.y, self.z)):
            raise ValueError(f"a point needs finite coordinates, got ({self.x!r}, {self.y!r}, {self.z!r})")


@dataclass(frozen=True)
class AABB:
    """An axis-aligned bounding box: the simplest volume that can represent
    a real Warning/Danger perimeter without needing a full mesh or convex
    hull. `min_corner` and `max_corner` are opposite corners; which corner
    is "min" per axis is resolved in `__post_init__` so callers never have
    to get the ordering right themselves.
    """

    min_corner: Point3D
    max_corner: Point3D

    def __post_init__(self) -> None:
        lo = Point3D(
            min(self.min_corner.x, self.max_corner.x),
            min(self.min_corner.y, self.max_corner.y),
            min(self.min_corner.z, self.max_corner.z),
        )
        hi = Point3D(
            max(self.min_corner.x, self.max_corner.x),
            max(self.min_corner.y, self.max_corner.y),
            max(self.min_corner.z, self.max_corner.z),
        )
        object.__setattr__(self, "min_corner", lo)
        object.__setattr__(self, "max_corner", hi)

    def contains(self, point: Point3D) -> bool:
        """Inclusive on every axis: a point exactly on the boundary counts
        as inside. For a safety perimeter, treating the edge as "in" is the
        conservative choice - it can only cause an earlier breach report,
        never a missed one.
        """
        return (
            self.min_corner.x <= point.x <= self.max_corner.x
            and self.min_corner.y <= point.y <= self.max_corner.y
            and self.min_corner.z <= point.z <= self.max_corner.z
        )

    def distance_to(self, point: Point3D) -> float:
        """The distance in meters from `point` to this box (0 when the point is inside or on the boundary)."""
        dx = max(self.min_corner.x - point.x, 0.0, point.x - self.max_corner.x)
        dy = max(self.min_corner.y - point.y, 0.0, point.y - self.max_corner.y)
        dz = max(self.min_corner.z - point.z, 0.0, point.z - self.max_corner.z)
        return math.sqrt(dx * dx + dy * dy + dz * dz)

    def intersects_sphere(self, center: Point3D, radius: float) -> bool:
        """Does a sphere of `radius` meters around `center` touch this box? Inclusive, like `contains()`: touching counts. `radius=0` is exactly `contains(center)`."""
        if not is_finite(radius) or radius < 0:
            raise ValueError(f"radius must be a finite, non-negative number, got {radius!r}")
        return self.distance_to(center) <= radius

    def bounding_box(self) -> "AABB":
        """The smallest axis-aligned box that contains this volume: itself. Shapes that are not boxes (see shapes.py) answer the same question."""
        return self

    def expanded(self, margin: float) -> "AABB":
        """A new box grown outward by `margin` meters on every axis, same
        center as this one. `margin` must be >= 0 - this can only ever grow
        a volume, never shrink it, matching the fail-safe requirement that
        a dynamically-scaled safety envelope must never end up smaller than
        the static zone it started from (see zones.py's own
        `scale_zones_for_velocity`, the one real caller of this today).
        `margin=0` returns an equivalent box, unchanged in extent.
        """
        if not is_finite(margin):
            raise ValueError(f"margin must be a finite number, got {margin!r} - a NaN margin would build a box that contains nothing")
        if margin < 0:
            raise ValueError("margin must be non-negative - a safety envelope can only grow, never shrink")
        return AABB(
            Point3D(self.min_corner.x - margin, self.min_corner.y - margin, self.min_corner.z - margin),
            Point3D(self.max_corner.x + margin, self.max_corner.y + margin, self.max_corner.z + margin),
        )
