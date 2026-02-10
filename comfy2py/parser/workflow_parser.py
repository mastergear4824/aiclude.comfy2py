"""ComfyUI 워크플로우 JSON 파싱 - API 형식과 일반 형식 모두 지원"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from comfy2py.models.workflow import Node, NodeInput, Workflow


class WorkflowParseError(Exception):
    """워크플로우 파싱 중 발생하는 오류"""


class WorkflowParser:
    """ComfyUI 워크플로우 JSON을 파싱하여 Workflow 모델로 변환"""

    def parse_file(self, filepath: Path) -> Workflow:
        """JSON 파일을 읽어 Workflow 객체 반환"""
        if not filepath.exists():
            raise WorkflowParseError(f"파일을 찾을 수 없습니다: {filepath}")

        try:
            with open(filepath, encoding="utf-8") as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            raise WorkflowParseError(f"유효하지 않은 JSON 파일입니다: {e}") from e

        name = filepath.stem.replace("_", " ").replace("-", " ").title()
        return self.parse_json(data, name=name)

    def parse_json(self, data: dict[str, Any], name: str = "ComfyUI Workflow") -> Workflow:
        """JSON dict를 Workflow 객체로 변환"""
        if not isinstance(data, dict):
            raise WorkflowParseError("워크플로우 JSON은 딕셔너리여야 합니다")

        # 형식 감지 및 변환
        format_type = self._detect_format(data)
        if format_type == "api":
            api_data = data
        elif format_type == "standard":
            api_data = self._convert_standard_to_api(data)
        else:
            raise WorkflowParseError(
                "인식할 수 없는 워크플로우 형식입니다. "
                "ComfyUI API 형식 또는 일반 워크플로우 형식이 필요합니다."
            )

        workflow = self._parse_api_format(api_data, name)
        workflow.source_json = api_data
        self._validate_workflow(workflow)
        return workflow

    def _detect_format(self, data: dict[str, Any]) -> str:
        """워크플로우 JSON 형식 감지 ('api' 또는 'standard')"""
        # API 형식: 최상위 키가 숫자 문자열이고, 값에 class_type이 있음
        if all(
            isinstance(v, dict) and "class_type" in v
            for k, v in data.items()
            if k not in ("_meta", "version", "extra")
        ) and any(k.isdigit() for k in data):
            return "api"

        # 일반 형식: nodes 배열과 links 배열이 있음
        if "nodes" in data and isinstance(data.get("nodes"), list):
            return "standard"

        # API 형식이지만 키가 숫자가 아닐 수도 있음 (일부 커스텀 내보내기)
        if any(
            isinstance(v, dict) and "class_type" in v
            for v in data.values()
            if isinstance(v, dict)
        ):
            return "api"

        return "unknown"

    def _parse_api_format(self, data: dict[str, Any], name: str) -> Workflow:
        """API 형식 JSON을 파싱"""
        nodes: dict[str, Node] = {}

        for node_id, node_data in data.items():
            if not isinstance(node_data, dict) or "class_type" not in node_data:
                continue
            node = self._parse_node(str(node_id), node_data)
            nodes[str(node_id)] = node

        return Workflow(nodes=nodes, name=name)

    def _parse_node(self, node_id: str, node_data: dict[str, Any]) -> Node:
        """단일 노드 JSON을 Node 객체로 변환"""
        class_type = node_data["class_type"]
        raw_inputs = node_data.get("inputs", {})
        meta = node_data.get("_meta", {})

        inputs: list[NodeInput] = []
        for input_name, value in raw_inputs.items():
            node_input = self._parse_input(input_name, value)
            inputs.append(node_input)

        return Node(
            node_id=node_id,
            class_type=class_type,
            inputs=inputs,
            meta=meta,
        )

    def _parse_input(self, name: str, value: Any) -> NodeInput:
        """입력값이 리터럴인지 노드 참조인지 판별하여 NodeInput 반환

        노드 참조 형식: [node_id_string, output_index_int]
        예: ["4", 0] -> 노드 4의 0번째 출력 참조
        """
        if (
            isinstance(value, list)
            and len(value) == 2
            and isinstance(value[0], str)
            and isinstance(value[1], int)
        ):
            return NodeInput(
                name=name,
                value=value,
                is_link=True,
                linked_node_id=value[0],
                linked_output_index=value[1],
            )
        return NodeInput(name=name, value=value, is_link=False)

    def _convert_standard_to_api(self, data: dict[str, Any]) -> dict[str, Any]:
        """일반 워크플로우 형식을 API 형식으로 변환

        일반 형식 구조:
        - nodes: [{id, type, pos, size, widgets_values, inputs, outputs, ...}]
        - links: [[link_id, src_node_id, src_slot, dst_node_id, dst_slot, type_str]]
        """
        nodes_array = data.get("nodes", [])
        links_array = data.get("links", [])

        # 링크 인덱스: link_id -> (src_node_id, src_slot)
        link_map: dict[int, tuple[int, int]] = {}
        for link in links_array:
            if isinstance(link, list) and len(link) >= 5:
                link_id = link[0]
                src_node_id = link[1]
                src_slot = link[2]
                link_map[link_id] = (src_node_id, src_slot)

        api_format: dict[str, Any] = {}

        for node in nodes_array:
            if not isinstance(node, dict):
                continue

            node_id = str(node.get("id", ""))
            node_type = node.get("type", "")
            if not node_id or not node_type:
                continue

            # 위젯 값(widgets_values)과 입력 연결(inputs) 수집
            inputs_dict: dict[str, Any] = {}

            # 1. 입력 연결 처리 (node["inputs"] = [{name, type, link}, ...])
            node_inputs = node.get("inputs", [])
            linked_input_names: set[str] = set()

            for inp in node_inputs:
                if not isinstance(inp, dict):
                    continue
                inp_name = inp.get("name", "")
                link_id = inp.get("link")
                if inp_name and link_id is not None and link_id in link_map:
                    src_node_id, src_slot = link_map[link_id]
                    inputs_dict[inp_name] = [str(src_node_id), src_slot]
                    linked_input_names.add(inp_name)

            # 2. 위젯 값 처리 (widgets_values는 위치 기반 배열)
            widgets_values = node.get("widgets_values", [])
            if isinstance(widgets_values, list) and widgets_values:
                # 위젯 순서를 결정하기 위해 알려진 노드 정보 활용
                widget_names = self._get_widget_names_for_node(
                    node_type, linked_input_names
                )
                for idx, val in enumerate(widgets_values):
                    if idx < len(widget_names):
                        w_name = widget_names[idx]
                        if w_name not in linked_input_names:
                            inputs_dict[w_name] = val

            # 메타 정보
            meta = {}
            title = node.get("title")
            if title:
                meta["title"] = title

            api_format[node_id] = {
                "class_type": node_type,
                "inputs": inputs_dict,
            }
            if meta:
                api_format[node_id]["_meta"] = meta

        return api_format

    def _get_widget_names_for_node(
        self, node_type: str, linked_names: set[str]
    ) -> list[str]:
        """노드 타입에 따른 위젯(리터럴 입력) 이름 순서 반환

        일반 형식에서 widgets_values는 위치 기반이므로, 각 위치에 해당하는
        입력 이름을 알아야 한다. 알려진 노드는 레지스트리에서 조회하고,
        모르는 노드는 빈 목록을 반환한다.
        """
        # 알려진 노드의 위젯 순서 (ComfyUI 소스 기반)
        widget_order: dict[str, list[str]] = {
            "KSampler": [
                "seed", "control_after_generate", "steps", "cfg",
                "sampler_name", "scheduler", "denoise",
            ],
            "KSamplerAdvanced": [
                "add_noise", "noise_seed", "control_after_generate",
                "steps", "cfg", "sampler_name", "scheduler",
                "start_at_step", "end_at_step", "return_with_leftover_noise",
            ],
            "CheckpointLoaderSimple": ["ckpt_name"],
            "CLIPTextEncode": ["text"],
            "EmptyLatentImage": ["width", "height", "batch_size"],
            "SaveImage": ["filename_prefix"],
            "LoadImage": ["image", "upload"],
            "LoraLoader": ["lora_name", "strength_model", "strength_clip"],
            "VAELoader": ["vae_name"],
            "ControlNetLoader": ["control_net_name"],
            "ControlNetApplyAdvanced": ["strength", "start_percent", "end_percent"],
            "CLIPSetLastLayer": ["stop_at_clip_layer"],
            "LatentUpscale": ["upscale_method", "width", "height", "crop"],
        }
        return widget_order.get(node_type, [])

    def _validate_workflow(self, workflow: Workflow) -> None:
        """워크플로우 유효성 검증"""
        if not workflow.nodes:
            raise WorkflowParseError("워크플로우에 노드가 없습니다")

        # 참조 무결성 확인: 모든 노드 참조가 존재하는 노드를 가리키는지
        for node_id, node in workflow.nodes.items():
            for inp in node.linked_inputs:
                if inp.linked_node_id not in workflow.nodes:
                    raise WorkflowParseError(
                        f"노드 {node_id}({node.class_type})의 입력 '{inp.name}'이 "
                        f"존재하지 않는 노드 {inp.linked_node_id}를 참조합니다"
                    )

        # 순환 의존성 검사 (위상 정렬 결과 확인)
        order = workflow.execution_order
        if len(order) != len(workflow.nodes):
            raise WorkflowParseError(
                "워크플로우에 순환 의존성(cycle)이 있습니다. "
                f"노드 수: {len(workflow.nodes)}, 정렬 결과: {len(order)}"
            )
