"""Tests for farmer memory extraction and persistence."""
import pytest
import re
from unittest.mock import AsyncMock, MagicMock, patch


# Test the regex extraction logic directly (no DB needed)
from app.memory.farmer_memory import CROP_PATTERNS, AREA_PATTERN, LOCATION_PATTERN


def test_crop_pattern_tomato():
    assert CROP_PATTERNS.search("I grow tomatoes on my farm")


def test_crop_pattern_case_insensitive():
    assert CROP_PATTERNS.search("I grow TOMATO and Rice")


def test_crop_pattern_multiple():
    matches = CROP_PATTERNS.findall("I grow tomatoes and wheat on 5 acres")
    assert "tomatoes" in [m.lower() for m in matches] or any("tomato" in m.lower() for m in matches)
    assert any("wheat" in m.lower() for m in matches)


def test_area_pattern_acres():
    m = AREA_PATTERN.search("I have 2.5 acres of land")
    assert m is not None
    assert float(m.group(1)) == 2.5


def test_area_pattern_hectare():
    m = AREA_PATTERN.search("farming on 3 hectares")
    assert m is not None
    assert float(m.group(1)) == 3.0


def test_area_pattern_no_match():
    assert AREA_PATTERN.search("I grow tomatoes") is None


def test_location_pattern():
    m = LOCATION_PATTERN.search("I am from Pune district")
    assert m is not None


def test_crop_pattern_no_match():
    assert not CROP_PATTERNS.search("What is the weather today?")
