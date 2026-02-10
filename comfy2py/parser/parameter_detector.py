"""파라미터 타입 및 카테고리 감지 로직

3단계 감지 전략:
1. 노드 레지스트리에서 정확한 정보 조회
2. 입력 이름 패턴 기반 휴리스틱
3. 값 타입 기반 폴백(fallback)
"""

from __future__ import annotations

from typing import Any

from comfy2py.models.parameter import ParameterCategory, ParameterType
from comfy2py.node_registry.known_nodes import NodeRegistry


class ParameterDetector:
    """파라미터 타입 및 카테고리 감지"""

    def __init__(self, registry: NodeRegistry):
        self.registry = registry

    def detect_type(
        self, node_class: str, input_name: str, value: Any
    ) -> ParameterType:
        """입력값의 파라미터 타입 결정 (3단계 전략)"""
        # 1단계: 노드 레지스트리에서 정확한 정보 조회
        registry_type = self.registry.get_input_type(node_class, input_name)
        if registry_type is not None:
            return registry_type

        # 2단계: 입력 이름 패턴 기반 휴리스틱
        pattern_type = self._detect_by_name_pattern(input_name, value)
        if pattern_type is not None:
            return pattern_type

        # 3단계: 값 타입 기반 폴백
        return self._detect_by_value_type(value)

    def detect_category(
        self, node_class: str, input_name: str
    ) -> ParameterCategory:
        """파라미터의 노출 카테고리 결정"""
        # PRIMARY: 프롬프트, 시드 - 항상 사용자가 바꾸는 값
        primary_inputs = {
            ("CLIPTextEncode", "text"),
            ("KSampler", "seed"),
            ("KSamplerAdvanced", "noise_seed"),
        }
        if (node_class, input_name) in primary_inputs:
            return ParameterCategory.PRIMARY

        # SECONDARY: steps, cfg, 크기, 샘플러 등 - 자주 바꾸는 값
        secondary_inputs = {
            ("KSampler", "steps"),
            ("KSampler", "cfg"),
            ("KSampler", "sampler_name"),
            ("KSampler", "scheduler"),
            ("KSampler", "denoise"),
            ("KSamplerAdvanced", "steps"),
            ("KSamplerAdvanced", "cfg"),
            ("KSamplerAdvanced", "sampler_name"),
            ("KSamplerAdvanced", "scheduler"),
            ("EmptyLatentImage", "width"),
            ("EmptyLatentImage", "height"),
            ("LoraLoader", "strength_model"),
            ("LoraLoader", "strength_clip"),
            ("ControlNetApplyAdvanced", "strength"),
        }
        if (node_class, input_name) in secondary_inputs:
            return ParameterCategory.SECONDARY

        # 이름 패턴 기반 카테고리 추론
        if input_name in ("text", "prompt", "positive", "negative"):
            return ParameterCategory.PRIMARY
        if input_name in ("seed", "noise_seed"):
            return ParameterCategory.PRIMARY
        if input_name in ("steps", "cfg", "denoise", "width", "height"):
            return ParameterCategory.SECONDARY

        # ADVANCED: 나머지
        return ParameterCategory.ADVANCED

    def detect_constraints(
        self, node_class: str, input_name: str, value: Any
    ) -> dict[str, Any]:
        """min/max/step/choices 등 제약 조건 감지"""
        # 레지스트리에서 조회
        constraints = self.registry.get_input_constraints(node_class, input_name)
        if constraints:
            return constraints

        # 휴리스틱 기반 제약 (알려지지 않은 노드용)
        return self._detect_constraints_by_pattern(input_name, value)

    def _detect_by_name_pattern(
        self, input_name: str, value: Any
    ) -> ParameterType | None:
        """입력 이름 패턴 기반 타입 감지"""
        # 텍스트 프롬프트 관련
        if input_name in ("text", "prompt", "positive", "negative", "string"):
            return ParameterType.TEXT_MULTILINE

        # 시드 관련
        if input_name in ("seed", "noise_seed"):
            return ParameterType.INTEGER

        # 파일명 관련
        if input_name.endswith("_name") and isinstance(value, str):
            return ParameterType.FILENAME

        # 이미지 관련
        if input_name in ("image",) and isinstance(value, str):
            return ParameterType.IMAGE_UPLOAD

        # 활성화/비활성화 관련
        if isinstance(value, str) and value in ("enable", "disable"):
            return ParameterType.CHOICE

        return None

    def _detect_by_value_type(self, value: Any) -> ParameterType:
        """값 타입 기반 폴백 감지"""
        if isinstance(value, bool):
            return ParameterType.BOOLEAN
        if isinstance(value, int):
            return ParameterType.INTEGER
        if isinstance(value, float):
            return ParameterType.FLOAT
        if isinstance(value, str):
            if len(value) > 50:
                return ParameterType.TEXT_MULTILINE
            return ParameterType.TEXT
        return ParameterType.TEXT

    def _detect_constraints_by_pattern(
        self, input_name: str, value: Any
    ) -> dict[str, Any]:
        """입력 이름 패턴 기반 제약 조건 추론"""
        if input_name in ("seed", "noise_seed"):
            return {"min": 0, "max": 2**53 - 1, "step": 1}
        if input_name == "steps":
            return {"min": 1, "max": 10000, "step": 1}
        if input_name == "cfg":
            return {"min": 0.0, "max": 100.0, "step": 0.1}
        if input_name == "denoise":
            return {"min": 0.0, "max": 1.0, "step": 0.01}
        if input_name in ("width", "height"):
            return {"min": 16, "max": 16384, "step": 8}
        if input_name == "batch_size":
            return {"min": 1, "max": 4096, "step": 1}

        # 값이 0~1 사이 float이면 비율 파라미터로 추정
        if isinstance(value, float) and 0.0 <= value <= 1.0:
            return {"min": 0.0, "max": 1.0, "step": 0.01}

        return {}
