# =============================================================================
# HYDRA-UMC-SAFETY-ZONES - src/hydra_umc_safety_zones/finite.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Whether a number of a configuration file is finite, without a crash for an integer that does not fit in a float."""
from __future__ import annotations

import math


def is_finite(value: int | float) -> bool:
    """`math.isfinite`, except that an integer too large for a float (JSON allows any size) is not finite instead of raising OverflowError."""
    try:
        return math.isfinite(value)
    except OverflowError:
        return False
