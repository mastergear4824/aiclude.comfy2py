"""ComfyUI 워크플로우 내부 표현 모델"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class NodeInput:
    """노드의 개별 입력값"""

    name: str
    value: Any
    is_link: bool
    linked_node_id: str | None = None
    linked_output_index: int | None = None


@dataclass
class Node:
    """워크플로우의 단일 노드"""

    node_id: str
    class_type: str
    inputs: list[NodeInput] = field(default_factory=list)
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def title(self) -> str:
        """UI 표시용 제목 (_meta에서 가져오거나 class_type 사용)"""
        return self.meta.get("title", self.class_type)

    @property
    def literal_inputs(self) -> list[NodeInput]:
        """리터럴 값 입력만 반환 (사용자 설정 가능 후보)"""
        return [inp for inp in self.inputs if not inp.is_link]

    @property
    def linked_inputs(self) -> list[NodeInput]:
        """노드 참조 입력만 반환 (DAG 엣지)"""
        return [inp for inp in self.inputs if inp.is_link]


# 출력 노드로 간주되는 class_type 목록
OUTPUT_NODE_TYPES = frozenset({
    "SaveImage",
    "PreviewImage",
    "SaveAnimatedWEBP",
    "SaveAnimatedPNG",
    "SaveLatent",
})


@dataclass
class Workflow:
    """파싱된 ComfyUI 워크플로우 전체"""

    nodes: dict[str, Node] = field(default_factory=dict)
    source_json: dict[str, Any] = field(default_factory=dict)
    name: str = "ComfyUI Workflow"

    @property
    def execution_order(self) -> list[str]:
        """위상 정렬(topological sort)된 실행 순서 (노드 ID 목록)"""
        # 인접 리스트 구성
        in_degree: dict[str, int] = {nid: 0 for nid in self.nodes}
        adjacency: dict[str, list[str]] = {nid: [] for nid in self.nodes}

        for nid, node in self.nodes.items():
            for inp in node.linked_inputs:
                src = inp.linked_node_id
                if src and src in self.nodes:
                    adjacency[src].append(nid)
                    in_degree[nid] += 1

        # Kahn 알고리즘
        queue = sorted([nid for nid, deg in in_degree.items() if deg == 0])
        order: list[str] = []

        while queue:
            current = queue.pop(0)
            order.append(current)
            for neighbor in sorted(adjacency[current]):
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        return order

    @property
    def output_nodes(self) -> list[Node]:
        """출력 노드 목록 (SaveImage, PreviewImage 등)"""
        return [
            node for node in self.nodes.values()
            if node.class_type in OUTPUT_NODE_TYPES
        ]

    def get_node_dependencies(self, node_id: str) -> list[str]:
        """특정 노드가 의존하는 노드 ID 목록 반환"""
        node = self.nodes.get(node_id)
        if not node:
            return []
        return [
            inp.linked_node_id
            for inp in node.linked_inputs
            if inp.linked_node_id and inp.linked_node_id in self.nodes
        ]
