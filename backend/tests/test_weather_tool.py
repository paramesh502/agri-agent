"""Tests for weather tool spray advisory logic."""
import pytest
from app.tools.weather_tool import _spray_advisory


def test_spray_safe_no_rain():
    items = [
        {"rain": {}, "wind": {"speed": 5}, "main": {"humidity": 60}, "dt_txt": "2024-01-01 09:00:00"},
        {"rain": {}, "wind": {"speed": 4}, "main": {"humidity": 55}, "dt_txt": "2024-01-01 12:00:00"},
    ]
    result = _spray_advisory(items)
    assert "SAFE" in result


def test_spray_not_safe_rain():
    items = [
        {"rain": {"3h": 2.0}, "wind": {"speed": 5}, "main": {"humidity": 80}, "dt_txt": "2024-01-01 09:00:00"},
    ]
    result = _spray_advisory(items)
    assert "NOT_SAFE" in result
    assert "Rain" in result


def test_spray_not_safe_high_wind():
    items = [
        {"rain": {}, "wind": {"speed": 20}, "main": {"humidity": 60}, "dt_txt": "2024-01-01 09:00:00"},
    ]
    result = _spray_advisory(items)
    assert "NOT_SAFE" in result
    assert "wind" in result.lower()


def test_spray_caution_high_humidity():
    items = [
        {"rain": {}, "wind": {"speed": 3}, "main": {"humidity": 95}, "dt_txt": "2024-01-01 09:00:00"},
    ]
    result = _spray_advisory(items)
    assert "CAUTION" in result


def test_spray_empty_forecast():
    result = _spray_advisory([])
    assert "SAFE" in result
