"""사용자 설정 가능한 워크플로우 파라미터 모델"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class ParameterType(Enum):
    """파라미터 UI 위젯 타입"""

    TEXT = "text"
    TEXT_MULTILINE = "text_multiline"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    CHOICE = "choice"
    IMAGE_UPLOAD = "image_upload"
    FILENAME = "filename"


class ParameterCategory(Enum):
    """파라미터 노출 카테고리 - UI에서 그룹핑 및 표시 우선순위 결정"""

    PRIMARY = "primary"
    SECONDARY = "secondary"
    ADVANCED = "advanced"


@dataclass
class Parameter:
    """사용자 설정 가능한 워크플로우 파라미터"""

    node_id: str
    node_class: str
    node_title: str
    input_name: str
    param_type: ParameterType
    category: ParameterCategory
    default_value: Any
    display_name: str
    description: str = ""
    group_name: str = ""

    # 숫자 타입 제약
    min_value: float | None = None
    max_value: float | None = None
    step: float | None = None

    # 선택 타입 옵션
    choices: list[str] = field(default_factory=list)

    @property
    def api_name(self) -> str:
        """API 파라미터 이름 (고유성 보장을 위해 node_id + input_name 조합)"""
        return f"node{self.node_id}_{self.input_name}"

    @property
    def python_type(self) -> str:
        """Pydantic 모델용 Python 타입 문자열"""
        type_map = {
            ParameterType.TEXT: "str",
            ParameterType.TEXT_MULTILINE: "str",
            ParameterType.INTEGER: "int",
            ParameterType.FLOAT: "float",
            ParameterType.BOOLEAN: "bool",
            ParameterType.CHOICE: "str",
            ParameterType.IMAGE_UPLOAD: "str",
            ParameterType.FILENAME: "str",
        }
        return type_map[self.param_type]

    @property
    def default_value_repr(self) -> str:
        """Python 코드에서 사용할 기본값 표현"""
        if isinstance(self.default_value, str):
            return repr(self.default_value)
        if isinstance(self.default_value, bool):
            return repr(self.default_value)
        return str(self.default_value)
