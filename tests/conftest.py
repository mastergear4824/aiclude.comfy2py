"""pytest 공통 fixture"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def fixtures_dir() -> Path:
    """테스트 fixture 디렉토리 경로"""
    return FIXTURES_DIR


@pytest.fixture
def api_workflow_path() -> Path:
    """API 형식 워크플로우 JSON 경로"""
    return FIXTURES_DIR / "simple_txt2img_api.json"


@pytest.fixture
def standard_workflow_path() -> Path:
    """일반 형식 워크플로우 JSON 경로"""
    return FIXTURES_DIR / "simple_txt2img.json"


@pytest.fixture
def api_workflow_data() -> dict:
    """API 형식 워크플로우 JSON 데이터"""
    path = FIXTURES_DIR / "simple_txt2img_api.json"
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def standard_workflow_data() -> dict:
    """일반 형식 워크플로우 JSON 데이터"""
    path = FIXTURES_DIR / "simple_txt2img.json"
    with open(path, encoding="utf-8") as f:
        return json.load(f)
