"""워크플로우 노드 분석 및 사용자 설정 가능 파라미터 추출"""

from __future__ import annotations

from comfy2py.models.parameter import Parameter, ParameterCategory, ParameterType
from comfy2py.models.workflow import Node, NodeInput, Workflow
from comfy2py.node_registry.known_nodes import NodeRegistry
from comfy2py.parser.parameter_detector import ParameterDetector

# 일반적으로 사용자가 설정하지 않는 내부 입력 이름
SKIP_INPUT_NAMES = frozenset({
    "control_after_generate",
    "upload",
})


class NodeAnalyzer:
    """워크플로우 노드를 분석하여 사용자 설정 가능 파라미터를 추출"""

    def __init__(
        self,
        detector: ParameterDetector | None = None,
        registry: NodeRegistry | None = None,
    ):
        self.registry = registry or NodeRegistry()
        self.detector = detector or ParameterDetector(self.registry)

    def analyze(
        self,
        workflow: Workflow,
        include_advanced: bool = True,
    ) -> list[Parameter]:
        """워크플로우의 모든 노드에서 파라미터 추출"""
        parameters: list[Parameter] = []

        for node_id in workflow.execution_order:
            node = workflow.nodes[node_id]
            for node_input in node.literal_inputs:
                if node_input.name in SKIP_INPUT_NAMES:
                    continue
                param = self._extract_parameter(node, node_input)
                if param is not None:
                    if include_advanced or param.category != ParameterCategory.ADVANCED:
                        parameters.append(param)

        return self._sort_parameters(parameters)

    def _extract_parameter(
        self, node: Node, node_input: NodeInput
    ) -> Parameter | None:
        """단일 입력값에서 Parameter 객체 생성"""
        # 타입 감지
        param_type = self.detector.detect_type(
            node.class_type, node_input.name, node_input.value
        )

        # 카테고리 감지
        category = self.detector.detect_category(
            node.class_type, node_input.name
        )

        # 제약 조건 감지
        constraints = self.detector.detect_constraints(
            node.class_type, node_input.name, node_input.value
        )

        # 설명 조회
        description = self.registry.get_input_description(
            node.class_type, node_input.name
        )

        # 표시 이름 생성
        display_name = self._generate_display_name(node, node_input.name)

        # 그룹 이름 결정
        group_name = self._determine_group(node)

        return Parameter(
            node_id=node.node_id,
            node_class=node.class_type,
            node_title=node.title,
            input_name=node_input.name,
            param_type=param_type,
            category=category,
            default_value=node_input.value,
            display_name=display_name,
            description=description,
            group_name=group_name,
            min_value=constraints.get("min"),
            max_value=constraints.get("max"),
            step=constraints.get("step"),
            choices=constraints.get("choices", []),
        )

    def _sort_parameters(self, params: list[Parameter]) -> list[Parameter]:
        """파라미터를 카테고리 우선순위로 정렬 (PRIMARY > SECONDARY > ADVANCED)"""
        category_order = {
            ParameterCategory.PRIMARY: 0,
            ParameterCategory.SECONDARY: 1,
            ParameterCategory.ADVANCED: 2,
        }
        return sorted(params, key=lambda p: category_order.get(p.category, 3))

    def _generate_display_name(self, node: Node, input_name: str) -> str:
        """사람이 읽기 쉬운 표시 이름 생성"""
        # 잘 알려진 조합에 대한 직접 매핑
        known_names: dict[tuple[str, str], str] = {
            ("CLIPTextEncode", "text"): f"프롬프트 ({node.title})",
            ("KSampler", "seed"): "시드 (Seed)",
            ("KSampler", "steps"): "단계 수 (Steps)",
            ("KSampler", "cfg"): "CFG 스케일",
            ("KSampler", "sampler_name"): "샘플러",
            ("KSampler", "scheduler"): "스케줄러",
            ("KSampler", "denoise"): "디노이징 강도",
            ("KSamplerAdvanced", "noise_seed"): "시드 (Seed)",
            ("KSamplerAdvanced", "steps"): "단계 수 (Steps)",
            ("KSamplerAdvanced", "cfg"): "CFG 스케일",
            ("KSamplerAdvanced", "sampler_name"): "샘플러",
            ("KSamplerAdvanced", "scheduler"): "스케줄러",
            ("EmptyLatentImage", "width"): "이미지 너비",
            ("EmptyLatentImage", "height"): "이미지 높이",
            ("EmptyLatentImage", "batch_size"): "배치 크기",
            ("CheckpointLoaderSimple", "ckpt_name"): "체크포인트 모델",
            ("LoraLoader", "lora_name"): "LoRA 모델",
            ("LoraLoader", "strength_model"): "LoRA 모델 강도",
            ("LoraLoader", "strength_clip"): "LoRA CLIP 강도",
            ("SaveImage", "filename_prefix"): "파일명 접두사",
            ("LoadImage", "image"): "입력 이미지",
        }

        key = (node.class_type, input_name)
        if key in known_names:
            return known_names[key]

        # 노드 타이틀 + 입력 이름 조합
        readable_name = input_name.replace("_", " ").title()
        if node.title != node.class_type:
            return f"{node.title} - {readable_name}"
        return readable_name

    def _determine_group(self, node: Node) -> str:
        """노드를 UI 그룹으로 분류"""
        group_map: dict[str, str] = {
            "KSampler": "샘플러 설정",
            "KSamplerAdvanced": "샘플러 설정",
            "CLIPTextEncode": "프롬프트",
            "EmptyLatentImage": "이미지 크기",
            "CheckpointLoaderSimple": "모델 로더",
            "LoraLoader": "모델 로더",
            "ControlNetLoader": "모델 로더",
            "ControlNetApplyAdvanced": "ControlNet",
            "VAELoader": "모델 로더",
            "SaveImage": "출력 설정",
            "LoadImage": "입력 이미지",
            "CLIPSetLastLayer": "고급 설정",
            "LatentUpscale": "업스케일",
        }

        if node.class_type in group_map:
            return group_map[node.class_type]

        # 알려지지 않은 노드: 카테고리 기반 또는 타이틀 사용
        node_category = self.registry.get_node_category(node.class_type)
        if node_category != "unknown":
            category_group_map = {
                "sampling": "샘플러 설정",
                "conditioning": "조건 설정",
                "latent": "잠재 공간",
                "loaders": "모델 로더",
                "output": "출력 설정",
            }
            return category_group_map.get(node_category, node.title)

        return node.title

    def group_parameters(
        self, parameters: list[Parameter]
    ) -> dict[str, list[Parameter]]:
        """파라미터를 그룹별로 분류하여 반환"""
        groups: dict[str, list[Parameter]] = {}
        for param in parameters:
            group = param.group_name or "기타"
            if group not in groups:
                groups[group] = []
            groups[group].append(param)
        return groups
