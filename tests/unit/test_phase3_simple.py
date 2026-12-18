#!/usr/bin/env python3
"""Small, deterministic checks of the optional desktop precision components."""

from datetime import datetime, timezone
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
INSTANT = datetime(2023, 6, 21, 12, tzinfo=timezone.utc)


def test_phase3_imports():
    """An unavailable optional component must cause this desktop test to fail."""
    from astronomy.precision import (
        get_phase3_status, list_available_features, AdvancedAtmosphericModel,
        AtmosphericConditions, RefractionModel, InputValidator, ValidationLevel,
        AccuracyAssessment,
    )

    assert get_phase3_status()
    assert list_available_features()['Phase 3 (Advanced Features)']
    for cls in (AdvancedAtmosphericModel, AtmosphericConditions, RefractionModel,
                InputValidator, ValidationLevel, AccuracyAssessment):
        assert isinstance(cls, type)


def test_atmospheric_modeling():
    from astronomy.precision import (
        AdvancedAtmosphericModel, AtmosphericConditions, RefractionModel,
    )

    model = AdvancedAtmosphericModel()
    conditions = AtmosphericConditions(15.0, 1013.25, 50.0, 550.0)
    altitude = math.radians(30)
    refraction = model.calculate_refraction(altitude, conditions, RefractionModel.BENNETT)
    air_mass = model.calculate_air_mass(altitude, include_refraction=True, conditions=conditions)
    # Basic range and unit checks at 30 degrees under near-standard conditions.
    assert 95 < math.degrees(refraction) * 3600 < 115
    assert math.isclose(air_mass, 1 / math.sin(altitude), rel_tol=0.01)


def test_validation_system():
    from astronomy.precision import InputValidator, ValidationLevel, AccuracyAssessment

    validator = InputValidator(ValidationLevel.NORMAL)
    assert validator.validate_datetime(INSTANT) == INSTANT
    assert math.isclose(validator.validate_angle(math.pi / 4, 'test_angle'), math.pi / 4)
    estimate = AccuracyAssessment.estimate_sun_position_accuracy(INSTANT, 'high')
    # This tests the estimator's arithmetic, not the actual ephemeris accuracy.
    for key in ('ra_accuracy_arcsec', 'dec_accuracy_arcsec'):
        assert math.isclose(estimate[key], estimate['base_accuracy'] + estimate['time_degradation'])
        assert 0 < estimate[key] < math.inf


def test_basic_benchmarking():
    from astronomy.precision import PerformanceBenchmark, calculate_high_precision_sun_position

    result = PerformanceBenchmark().benchmark_function(
        calculate_high_precision_sun_position, INSTANT, iterations=5)
    assert result['iterations'] == 5
    assert result['success_rate'] == 1
    assert 0 <= result['min'] <= result['mean'] <= result['max'] < math.inf


if __name__ == '__main__':
    for check in (test_phase3_imports, test_atmospheric_modeling,
                  test_validation_system, test_basic_benchmarking):
        check()
        print(f'{check.__name__} passed')
