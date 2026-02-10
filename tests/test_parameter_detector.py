"""파라미터 감지기 테스트"""

from __future__ import annotations

import pytest

from comfy2py.models.parameter import ParameterCategory, ParameterType
from comfy2py.node_registry.known_nodes import NodeRegistry
from comfy2py.parser.parameter_detector import ParameterDetector


class TestTypeDetection:
    """파라미터 타입 감지 테스트"""

    def setup_method(self):
        self.registry = NodeRegistry()
        self.detector = ParameterDetector(self.registry)

    def test_known_node_type_from_registry(self):
        """레지스트리에 등록된 노드의 타입이 올바르게 반환되는지"""
        assert self.detector.detect_type("KSampler", "seed", 42) == ParameterType.INTEGER
        assert self.detector.detect_type("KSampler", "cfg", 7.0) == ParameterType.FLOAT
        assert self.detector.detect_type("KSampler", "sampler_name", "euler") == ParameterType.CHOICE
        assert self.detector.detect_type("CLIPTextEncode", "text", "hello") == ParameterType.TEXT_MULTILINE
        assert self.detector.detect_type("CheckpointLoaderSimple", "ckpt_name", "model.ckpt") == ParameterType.FILENAME
        assert self.detector.detect_type("LoadImage", "image", "input.png") == ParameterType.IMAGE_UPLOAD

    def test_unknown_node_name_pattern(self):
        """알려지지 않은 노드에서 이름 패턴 기반 감지"""
        assert self.detector.detect_type("CustomNode", "text", "hello") == ParameterType.TEXT_MULTILINE
        assert self.detector.detect_type("CustomNode", "seed", 42) == ParameterType.INTEGER
        assert self.detector.detect_type("CustomNode", "model_name", "test") == ParameterType.FILENAME

    def test_unknown_node_value_type_fallback(self):
        """이름 패턴도 매칭되지 않을 때 값 타입 기반 폴백"""
        assert self.detector.detect_type("CustomNode", "custom_int", 42) == ParameterType.INTEGER
        assert self.detector.detect_type("CustomNode", "custom_float", 3.14) == ParameterType.FLOAT
        assert self.detector.detect_type("CustomNode", "custom_bool", True) == ParameterType.BOOLEAN
        assert self.detector.detect_type("CustomNode", "custom_str", "short") == ParameterType.TEXT

    def test_long_string_detected_as_multiline(self):
        """긴 문자열이 TEXT_MULTILINE으로 감지"""
        long_text = "x" * 60
        assert self.detector.detect_type("CustomNode", "data", long_text) == ParameterType.TEXT_MULTILINE

    def test_enable_disable_detected_as_choice(self):
        """enable/disable 값이 CHOICE로 감지"""
        assert self.detector.detect_type("CustomNode", "toggle", "enable") == ParameterType.CHOICE
        assert self.detector.detect_type("CustomNode", "toggle", "disable") == ParameterType.CHOICE


class TestCategoryDetection:
    """파라미터 카테고리 감지 테스트"""

    def setup_method(self):
        self.registry = NodeRegistry()
        self.detector = ParameterDetector(self.registry)

    def test_primary_parameters(self):
        """PRIMARY 파라미터가 올바르게 분류"""
        assert self.detector.detect_category("CLIPTextEncode", "text") == ParameterCategory.PRIMARY
        assert self.detector.detect_category("KSampler", "seed") == ParameterCategory.PRIMARY
        assert self.detector.detect_category("KSamplerAdvanced", "noise_seed") == ParameterCategory.PRIMARY

    def test_secondary_parameters(self):
        """SECONDARY 파라미터가 올바르게 분류"""
        assert self.detector.detect_category("KSampler", "steps") == ParameterCategory.SECONDARY
        assert self.detector.detect_category("KSampler", "cfg") == ParameterCategory.SECONDARY
        assert self.detector.detect_category("EmptyLatentImage", "width") == ParameterCategory.SECONDARY
        assert self.detector.detect_category("EmptyLatentImage", "height") == ParameterCategory.SECONDARY

    def test_advanced_parameters(self):
        """ADVANCED 파라미터가 올바르게 분류"""
        assert self.detector.detect_category("SaveImage", "filename_prefix") == ParameterCategory.ADVANCED
        assert self.detector.detect_category("EmptyLatentImage", "batch_size") == ParameterCategory.ADVANCED

    def test_unknown_node_category_by_pattern(self):
        """알려지지 않은 노드에서 이름 패턴 기반 카테고리"""
        assert self.detector.detect_category("Custom", "text") == ParameterCategory.PRIMARY
        assert self.detector.detect_category("Custom", "seed") == ParameterCategory.PRIMARY
        assert self.detector.detect_category("Custom", "steps") == ParameterCategory.SECONDARY
        assert self.detector.detect_category("Custom", "unknown_param") == ParameterCategory.ADVANCED


class TestConstraintDetection:
    """제약 조건 감지 테스트"""

    def setup_method(self):
        self.registry = NodeRegistry()
        self.detector = ParameterDetector(self.registry)

    def test_known_node_constraints(self):
        """레지스트리에 등록된 노드의 제약 조건"""
        constraints = self.detector.detect_constraints("KSampler", "steps", 20)
        assert constraints["min"] == 1
        assert constraints["max"] == 10000
        assert constraints["step"] == 1

    def test_known_choice_constraints(self):
        """선택형 파라미터의 choices 반환"""
        constraints = self.detector.detect_constraints("KSampler", "sampler_name", "euler")
        assert "choices" in constraints
        assert "euler" in constraints["choices"]

    def test_unknown_node_heuristic_constraints(self):
        """알려지지 않은 노드의 휴리스틱 기반 제약 조건"""
        constraints = self.detector.detect_constraints("Custom", "seed", 42)
        assert constraints["min"] == 0
        assert constraints["step"] == 1

    def test_ratio_float_constraints(self):
        """0~1 사이 float 값에 대한 자동 제약 추론"""
        constraints = self.detector.detect_constraints("Custom", "alpha", 0.5)
        assert constraints["min"] == 0.0
        assert constraints["max"] == 1.0
