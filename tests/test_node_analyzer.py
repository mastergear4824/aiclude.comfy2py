"""노드 분석기 테스트"""

from __future__ import annotations

import pytest

from comfy2py.models.parameter import ParameterCategory, ParameterType
from comfy2py.parser.node_analyzer import NodeAnalyzer
from comfy2py.parser.workflow_parser import WorkflowParser


class TestParameterExtraction:
    """파라미터 추출 테스트"""

    def setup_method(self):
        self.parser = WorkflowParser()
        self.analyzer = NodeAnalyzer()

    def test_extract_parameters_from_api_workflow(self, api_workflow_path):
        """API 형식 워크플로우에서 파라미터 추출"""
        workflow = self.parser.parse_file(api_workflow_path)
        parameters = self.analyzer.analyze(workflow)

        # 리터럴 입력만 추출되어야 함 (노드 참조는 제외)
        assert len(parameters) > 0

        # 파라미터 이름 확인
        api_names = {p.api_name for p in parameters}
        assert "node3_seed" in api_names
        assert "node3_steps" in api_names
        assert "node3_cfg" in api_names
        assert "node6_text" in api_names  # 긍정 프롬프트
        assert "node7_text" in api_names  # 부정 프롬프트

    def test_linked_inputs_excluded(self, api_workflow_path):
        """노드 참조 입력이 파라미터에서 제외되는지 확인"""
        workflow = self.parser.parse_file(api_workflow_path)
        parameters = self.analyzer.analyze(workflow)

        api_names = {p.api_name for p in parameters}
        # 이것들은 노드 참조이므로 제외되어야 함
        assert "node3_model" not in api_names
        assert "node3_positive" not in api_names
        assert "node3_negative" not in api_names

    def test_parameter_types(self, api_workflow_path):
        """파라미터 타입이 올바르게 감지되는지 확인"""
        workflow = self.parser.parse_file(api_workflow_path)
        parameters = self.analyzer.analyze(workflow)

        params_by_name = {p.api_name: p for p in parameters}

        assert params_by_name["node3_seed"].param_type == ParameterType.INTEGER
        assert params_by_name["node3_cfg"].param_type == ParameterType.FLOAT
        assert params_by_name["node3_sampler_name"].param_type == ParameterType.CHOICE
        assert params_by_name["node6_text"].param_type == ParameterType.TEXT_MULTILINE

    def test_parameter_categories(self, api_workflow_path):
        """파라미터 카테고리가 올바르게 분류되는지 확인"""
        workflow = self.parser.parse_file(api_workflow_path)
        parameters = self.analyzer.analyze(workflow)

        params_by_name = {p.api_name: p for p in parameters}

        assert params_by_name["node3_seed"].category == ParameterCategory.PRIMARY
        assert params_by_name["node6_text"].category == ParameterCategory.PRIMARY
        assert params_by_name["node3_steps"].category == ParameterCategory.SECONDARY
        assert params_by_name["node3_cfg"].category == ParameterCategory.SECONDARY

    def test_parameter_sorting(self, api_workflow_path):
        """파라미터가 카테고리 우선순위로 정렬되는지 확인"""
        workflow = self.parser.parse_file(api_workflow_path)
        parameters = self.analyzer.analyze(workflow)

        categories = [p.category for p in parameters]

        # PRIMARY가 먼저, 그 다음 SECONDARY, 마지막으로 ADVANCED
        saw_secondary = False
        saw_advanced = False
        for cat in categories:
            if cat == ParameterCategory.SECONDARY:
                saw_secondary = True
            if cat == ParameterCategory.ADVANCED:
                saw_advanced = True
            if cat == ParameterCategory.PRIMARY:
                assert not saw_secondary, "PRIMARY가 SECONDARY 뒤에 있음"
                assert not saw_advanced, "PRIMARY가 ADVANCED 뒤에 있음"
            if cat == ParameterCategory.SECONDARY:
                assert not saw_advanced, "SECONDARY가 ADVANCED 뒤에 있음"

    def test_exclude_advanced_parameters(self, api_workflow_path):
        """include_advanced=False일 때 ADVANCED 파라미터 제외"""
        workflow = self.parser.parse_file(api_workflow_path)
        params_all = self.analyzer.analyze(workflow, include_advanced=True)
        params_no_adv = self.analyzer.analyze(workflow, include_advanced=False)

        advanced_count = sum(
            1 for p in params_all if p.category == ParameterCategory.ADVANCED
        )
        if advanced_count > 0:
            assert len(params_no_adv) < len(params_all)

    def test_control_after_generate_excluded(self):
        """control_after_generate 같은 내부 입력이 제외되는지 확인"""
        parser = WorkflowParser()
        workflow = parser.parse_json({
            "1": {
                "class_type": "KSampler",
                "inputs": {
                    "seed": 42,
                    "control_after_generate": "randomize",
                    "steps": 20,
                    "cfg": 7.0,
                    "sampler_name": "euler",
                    "scheduler": "normal",
                    "denoise": 1.0,
                },
            }
        })

        parameters = self.analyzer.analyze(workflow)
        api_names = {p.api_name for p in parameters}
        assert "node1_control_after_generate" not in api_names


class TestParameterGrouping:
    """파라미터 그룹핑 테스트"""

    def setup_method(self):
        self.parser = WorkflowParser()
        self.analyzer = NodeAnalyzer()

    def test_group_parameters(self, api_workflow_path):
        """파라미터가 올바르게 그룹화되는지 확인"""
        workflow = self.parser.parse_file(api_workflow_path)
        parameters = self.analyzer.analyze(workflow)
        groups = self.analyzer.group_parameters(parameters)

        # 적어도 하나의 그룹이 있어야 함
        assert len(groups) > 0

        # 각 그룹에 파라미터가 있어야 함
        for group_name, group_params in groups.items():
            assert len(group_params) > 0
            assert isinstance(group_name, str)

    def test_display_names(self, api_workflow_path):
        """표시 이름이 올바르게 생성되는지 확인"""
        workflow = self.parser.parse_file(api_workflow_path)
        parameters = self.analyzer.analyze(workflow)

        # 모든 파라미터에 표시 이름이 있어야 함
        for param in parameters:
            assert param.display_name
            assert len(param.display_name) > 0
