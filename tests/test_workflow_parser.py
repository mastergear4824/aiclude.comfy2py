"""워크플로우 파서 테스트"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from comfy2py.parser.workflow_parser import WorkflowParseError, WorkflowParser


class TestFormatDetection:
    """워크플로우 형식 감지 테스트"""

    def setup_method(self):
        self.parser = WorkflowParser()

    def test_detect_api_format(self, api_workflow_data):
        """API 형식 JSON을 올바르게 감지하는지 확인"""
        assert self.parser._detect_format(api_workflow_data) == "api"

    def test_detect_standard_format(self, standard_workflow_data):
        """일반 형식 JSON을 올바르게 감지하는지 확인"""
        assert self.parser._detect_format(standard_workflow_data) == "standard"

    def test_detect_unknown_format(self):
        """인식할 수 없는 형식에 대해 'unknown' 반환"""
        assert self.parser._detect_format({"random": "data"}) == "unknown"

    def test_detect_empty_dict(self):
        """빈 딕셔너리 처리"""
        assert self.parser._detect_format({}) == "unknown"


class TestApiFormatParsing:
    """API 형식 워크플로우 파싱 테스트"""

    def setup_method(self):
        self.parser = WorkflowParser()

    def test_parse_api_workflow(self, api_workflow_path):
        """API 형식 워크플로우 파일 파싱"""
        workflow = self.parser.parse_file(api_workflow_path)
        assert len(workflow.nodes) == 7  # 7개 노드
        assert "3" in workflow.nodes  # KSampler
        assert "4" in workflow.nodes  # CheckpointLoaderSimple

    def test_node_class_types(self, api_workflow_path):
        """노드 class_type이 올바르게 파싱되는지 확인"""
        workflow = self.parser.parse_file(api_workflow_path)
        assert workflow.nodes["3"].class_type == "KSampler"
        assert workflow.nodes["4"].class_type == "CheckpointLoaderSimple"
        assert workflow.nodes["6"].class_type == "CLIPTextEncode"
        assert workflow.nodes["9"].class_type == "SaveImage"

    def test_node_inputs_classification(self, api_workflow_path):
        """입력값이 리터럴/참조로 올바르게 분류되는지 확인"""
        workflow = self.parser.parse_file(api_workflow_path)

        # KSampler: 6개 리터럴, 4개 참조
        ksampler = workflow.nodes["3"]
        literal_names = {inp.name for inp in ksampler.literal_inputs}
        linked_names = {inp.name for inp in ksampler.linked_inputs}

        assert "seed" in literal_names
        assert "steps" in literal_names
        assert "cfg" in literal_names
        assert "sampler_name" in literal_names
        assert "scheduler" in literal_names
        assert "denoise" in literal_names
        assert "model" in linked_names
        assert "positive" in linked_names
        assert "negative" in linked_names
        assert "latent_image" in linked_names

    def test_node_reference_detection(self, api_workflow_data):
        """노드 참조가 올바르게 감지되는지 확인"""
        workflow = self.parser.parse_json(api_workflow_data)
        ksampler = workflow.nodes["3"]

        # model 입력이 노드 4의 0번 출력을 참조하는지 확인
        model_input = next(
            inp for inp in ksampler.inputs if inp.name == "model"
        )
        assert model_input.is_link is True
        assert model_input.linked_node_id == "4"
        assert model_input.linked_output_index == 0

    def test_literal_value_not_misdetected_as_reference(self):
        """리터럴 리스트가 노드 참조로 오인되지 않는지 확인"""
        parser = WorkflowParser()

        # [512, 512]는 첫 번째 원소가 int이므로 리터럴
        node_input = parser._parse_input("size", [512, 512])
        assert node_input.is_link is False

        # ["text", "another"]는 두 번째 원소가 str이므로 리터럴
        node_input = parser._parse_input("data", ["text", "another"])
        assert node_input.is_link is False

        # ["4", 0]은 노드 참조
        node_input = parser._parse_input("model", ["4", 0])
        assert node_input.is_link is True

    def test_meta_title(self, api_workflow_path):
        """_meta.title이 올바르게 파싱되는지 확인"""
        workflow = self.parser.parse_file(api_workflow_path)
        assert workflow.nodes["6"].title == "Positive Prompt"
        assert workflow.nodes["7"].title == "Negative Prompt"

    def test_output_nodes(self, api_workflow_path):
        """출력 노드가 올바르게 식별되는지 확인"""
        workflow = self.parser.parse_file(api_workflow_path)
        output_nodes = workflow.output_nodes
        assert len(output_nodes) == 1
        assert output_nodes[0].class_type == "SaveImage"

    def test_execution_order(self, api_workflow_path):
        """위상 정렬 실행 순서가 올바른지 확인"""
        workflow = self.parser.parse_file(api_workflow_path)
        order = workflow.execution_order

        # 모든 노드가 포함되어야 함
        assert len(order) == 7

        # 의존성 순서: CheckpointLoader < CLIPTextEncode < KSampler < VAEDecode < SaveImage
        idx = {nid: i for i, nid in enumerate(order)}
        assert idx["4"] < idx["6"]  # Checkpoint < CLIPTextEncode(positive)
        assert idx["4"] < idx["7"]  # Checkpoint < CLIPTextEncode(negative)
        assert idx["4"] < idx["3"]  # Checkpoint < KSampler
        assert idx["5"] < idx["3"]  # EmptyLatent < KSampler
        assert idx["6"] < idx["3"]  # CLIPTextEncode(pos) < KSampler
        assert idx["7"] < idx["3"]  # CLIPTextEncode(neg) < KSampler
        assert idx["3"] < idx["8"]  # KSampler < VAEDecode
        assert idx["8"] < idx["9"]  # VAEDecode < SaveImage


class TestStandardFormatParsing:
    """일반 형식 워크플로우 파싱 테스트"""

    def setup_method(self):
        self.parser = WorkflowParser()

    def test_parse_standard_workflow(self, standard_workflow_path):
        """일반 형식 워크플로우 파일 파싱"""
        workflow = self.parser.parse_file(standard_workflow_path)
        assert len(workflow.nodes) == 7

    def test_standard_to_api_conversion(self, standard_workflow_path):
        """일반 형식 → API 형식 변환이 올바르게 되는지 확인"""
        workflow = self.parser.parse_file(standard_workflow_path)

        # KSampler 노드의 리터럴 입력값 확인
        ksampler = workflow.nodes["3"]
        literal_values = {inp.name: inp.value for inp in ksampler.literal_inputs}

        assert literal_values.get("seed") == 156680208700286
        assert literal_values.get("steps") == 20
        assert literal_values.get("cfg") == 7.0
        assert literal_values.get("sampler_name") == "euler"

    def test_standard_links_converted(self, standard_workflow_path):
        """일반 형식의 link가 올바르게 노드 참조로 변환되는지 확인"""
        workflow = self.parser.parse_file(standard_workflow_path)

        # KSampler의 model 입력이 노드 4를 참조해야 함
        ksampler = workflow.nodes["3"]
        model_input = next(
            (inp for inp in ksampler.inputs if inp.name == "model"), None
        )
        assert model_input is not None
        assert model_input.is_link is True
        assert model_input.linked_node_id == "4"


class TestValidation:
    """워크플로우 유효성 검증 테스트"""

    def setup_method(self):
        self.parser = WorkflowParser()

    def test_empty_workflow_raises_error(self):
        """빈 워크플로우에서 오류 발생"""
        with pytest.raises(WorkflowParseError, match="인식할 수 없는"):
            self.parser.parse_json({})

    def test_invalid_json_file(self, tmp_path):
        """유효하지 않은 JSON 파일에서 오류 발생"""
        bad_file = tmp_path / "bad.json"
        bad_file.write_text("not json")
        with pytest.raises(WorkflowParseError, match="유효하지 않은 JSON"):
            self.parser.parse_file(bad_file)

    def test_missing_file(self, tmp_path):
        """존재하지 않는 파일에서 오류 발생"""
        with pytest.raises(WorkflowParseError, match="파일을 찾을 수 없습니다"):
            self.parser.parse_file(tmp_path / "nonexistent.json")

    def test_broken_reference_raises_error(self):
        """존재하지 않는 노드 참조에서 오류 발생"""
        data = {
            "1": {
                "class_type": "KSampler",
                "inputs": {
                    "model": ["999", 0],  # 존재하지 않는 노드 참조
                    "seed": 42,
                },
            }
        }
        with pytest.raises(WorkflowParseError, match="존재하지 않는 노드"):
            self.parser.parse_json(data)

    def test_cycle_detection(self):
        """순환 의존성 감지"""
        data = {
            "1": {
                "class_type": "NodeA",
                "inputs": {"input": ["2", 0]},
            },
            "2": {
                "class_type": "NodeB",
                "inputs": {"input": ["1", 0]},
            },
        }
        with pytest.raises(WorkflowParseError, match="순환 의존성"):
            self.parser.parse_json(data)
