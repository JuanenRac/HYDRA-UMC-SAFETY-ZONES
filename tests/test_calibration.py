# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
from datetime import date

import pytest

from hydra_umc_safety_zones.calibration import (
    CalibrationError,
    ZoneCalibration,
    calibration_age_days,
    is_calibration_expired,
    parse_calibration,
)


def test_parse_calibration_valid():
    cal = parse_calibration(
        {"version": "cal-1", "source": "manual", "calibrated_at": "2026-08-01", "max_age_days": 30}
    )
    assert cal.version == "cal-1"
    assert cal.source == "manual"
    assert cal.calibrated_at == date(2026, 8, 1)
    assert cal.max_age_days == 30


@pytest.mark.parametrize(
    "data",
    [
        {"source": "manual", "calibrated_at": "2026-08-01", "max_age_days": 30},
        {"version": "cal-1", "calibrated_at": "2026-08-01", "max_age_days": 30},
        {"version": "cal-1", "source": "manual", "max_age_days": 30},
        {"version": "cal-1", "source": "manual", "calibrated_at": "2026-08-01"},
        {"version": "", "source": "manual", "calibrated_at": "2026-08-01", "max_age_days": 30},
        {"version": "cal-1", "source": "", "calibrated_at": "2026-08-01", "max_age_days": 30},
    ],
)
def test_parse_calibration_missing_or_empty_field_raises(data):
    with pytest.raises(CalibrationError):
        parse_calibration(data)


def test_parse_calibration_bad_date_raises():
    with pytest.raises(CalibrationError):
        parse_calibration(
            {"version": "cal-1", "source": "manual", "calibrated_at": "not-a-date", "max_age_days": 30}
        )


def test_parse_calibration_bad_max_age_raises():
    with pytest.raises(CalibrationError):
        parse_calibration(
            {"version": "cal-1", "source": "manual", "calibrated_at": "2026-08-01", "max_age_days": "soon"}
        )


# (P2):
# int(True) == 1 and int(1.5) == 1 both used to sail through the old
# `int(data["max_age_days"])` conversion as if they were genuinely valid
# positive integers.
@pytest.mark.parametrize("bad_max_age", [True, False, 1.5, 0, -5])
def test_parse_calibration_rejects_bool_fraction_zero_and_negative_max_age(bad_max_age):
    with pytest.raises(CalibrationError):
        parse_calibration(
            {
                "version": "cal-1",
                "source": "manual",
                "calibrated_at": "2026-08-01",
                "max_age_days": bad_max_age,
            }
        )


def test_parse_calibration_still_accepts_a_real_valid_max_age():
    # A real, valid calibration with a real reference date must keep
    # working - the fix above must not become over-strict.
    cal = parse_calibration(
        {"version": "cal-1", "source": "manual", "calibrated_at": "2026-08-01", "max_age_days": 30}
    )
    assert cal.max_age_days == 30
    assert not is_calibration_expired(cal, date(2026, 8, 15))
    assert is_calibration_expired(cal, date(2026, 12, 1))


def test_zone_calibration_rejects_non_positive_max_age():
    with pytest.raises(CalibrationError):
        ZoneCalibration(version="v", source="s", calibrated_at=date(2026, 1, 1), max_age_days=0)
    with pytest.raises(CalibrationError):
        ZoneCalibration(version="v", source="s", calibrated_at=date(2026, 1, 1), max_age_days=-5)


def test_calibration_age_days_real_arithmetic():
    cal = ZoneCalibration(version="v", source="s", calibrated_at=date(2026, 1, 1), max_age_days=30)
    assert calibration_age_days(cal, date(2026, 1, 1)) == 0
    assert calibration_age_days(cal, date(2026, 1, 31)) == 30
    assert calibration_age_days(cal, date(2025, 12, 31)) == -1


def test_is_calibration_expired_boundary_at_exactly_max_age_is_still_valid():
    """Prueba de limites: max_age_days is inclusive - a calibration exactly
    that many days old is still trusted, one day older is not."""
    cal = ZoneCalibration(version="v", source="s", calibrated_at=date(2026, 1, 1), max_age_days=30)
    assert not is_calibration_expired(cal, date(2026, 1, 31))  # exactly 30 days old
    assert is_calibration_expired(cal, date(2026, 2, 1))  # 31 days old


def test_is_calibration_expired_future_calibrated_at_is_treated_as_invalid():
    """A calibration dated in the future (clock skew, bad data entry) must
    fail safe just like an expired one - never treated as extra-fresh."""
    cal = ZoneCalibration(version="v", source="s", calibrated_at=date(2026, 6, 1), max_age_days=30)
    assert is_calibration_expired(cal, date(2026, 5, 1))


def test_calibrated_by_is_optional_and_kept_when_given():
    base = {"version": "cal-1", "source": "manual", "calibrated_at": "2026-08-01", "max_age_days": 30}
    assert parse_calibration(base).calibrated_by is None
    assert parse_calibration({**base, "calibrated_by": "A. Operator"}).calibrated_by == "A. Operator"


@pytest.mark.parametrize("bad", ["", "   ", 7, ["x"]])
def test_calibrated_by_when_given_must_be_a_non_empty_string(bad):
    data = {"version": "cal-1", "source": "manual", "calibrated_at": "2026-08-01", "max_age_days": 30, "calibrated_by": bad}
    with pytest.raises(CalibrationError):
        parse_calibration(data)

