"""프로젝트 생성기 통합 테스트"""

from __future__ import annotations

import py_compile
from pathlib import Path

import pytest

from comfy2py.generator.project_generator import GeneratorConfig, ProjectGenerator
from comfy2py.parser.node_analyzer import NodeAnalyzer
from comfy2py.parser.workflow_parser import WorkflowParser


class TestProjectGeneration:
    """전체 프로젝트 생성 통합 테스트"""

    def setup_method(self):
        self.parser = WorkflowParser()
        self.analyzer = NodeAnalyzer()

    def _generate_project(self, workflow_path: Path, output_dir: Path) -> Path:
        """테스트용 프로젝트 생성 헬퍼"""
        workflow = self.parser.parse_file(workflow_path)
        parameters = self.analyzer.analyze(workflow)

        config = GeneratorConfig(
            output_dir=output_dir,
            app_name="Test App",
            app_port=8000,
            include_advanced=True,
        )

        generator = ProjectGenerator(config)
        return generator.generate(workflow, parameters)

    def test_all_files_generated(self, api_workflow_path, tmp_path):
        """모든 필요한 파일이 생성되는지 확인"""
        output_dir = tmp_path / "test_project"
        self._generate_project(api_workflow_path, output_dir)

        # 백엔드 파일
        assert (output_dir / "app.py").exists()
        assert (output_dir / "executor.py").exists()
        assert (output_dir / "models.py").exists()
        assert (output_dir / "config.py").exists()

        # 프론트엔드 파일
        assert (output_dir / "static" / "index.html").exists()
        assert (output_dir / "static" / "style.css").exists()
        assert (output_dir / "static" / "app.js").exists()

        # 설정 파일
        assert (output_dir / "requirements.txt").exists()
        assert (output_dir / "workflow.json").exists()
        assert (output_dir / ".env.example").exists()
        assert (output_dir / "run.sh").exists()
        assert (output_dir / "run.bat").exists()

        # 설치 스크립트
        assert (output_dir / "install.sh").exists()
        assert (output_dir / "install.bat").exists()

        # README 문서
        assert (output_dir / "README.md").exists()

        # 출력 디렉토리
        assert (output_dir / "output").is_dir()

    def test_python_files_valid_syntax(self, api_workflow_path, tmp_path):
        """생성된 Python 파일이 문법적으로 유효한지 확인"""
        output_dir = tmp_path / "test_project"
        self._generate_project(api_workflow_path, output_dir)

        # 모든 Python 파일 문법 검증
        for py_file in ["models.py", "config.py"]:
            path = output_dir / py_file
            try:
                py_compile.compile(str(path), doraise=True)
            except py_compile.PyCompileError as e:
                pytest.fail(f"{py_file} 문법 오류: {e}")

    def test_requirements_contains_packages(self, api_workflow_path, tmp_path):
        """requirements.txt에 필수 패키지가 포함되는지 확인"""
        output_dir = tmp_path / "test_project"
        self._generate_project(api_workflow_path, output_dir)

        requirements = (output_dir / "requirements.txt").read_text()
        assert "fastapi" in requirements
        assert "uvicorn" in requirements
        assert "pydantic" in requirements

    def test_workflow_json_copied(self, api_workflow_path, tmp_path):
        """원본 워크플로우 JSON이 올바르게 복사되는지 확인"""
        import json

        output_dir = tmp_path / "test_project"
        self._generate_project(api_workflow_path, output_dir)

        workflow_json = json.loads(
            (output_dir / "workflow.json").read_text(encoding="utf-8")
        )
        assert "3" in workflow_json  # KSampler 노드
        assert workflow_json["3"]["class_type"] == "KSampler"

    def test_env_example_contains_comfyui_path(self, api_workflow_path, tmp_path):
        """env.example에 COMFYUI_PATH가 포함되는지 확인"""
        output_dir = tmp_path / "test_project"
        self._generate_project(api_workflow_path, output_dir)

        env_content = (output_dir / ".env.example").read_text()
        assert "COMFYUI_PATH" in env_content

    def test_html_contains_form_elements(self, api_workflow_path, tmp_path):
        """HTML에 폼 요소가 포함되는지 확인"""
        output_dir = tmp_path / "test_project"
        self._generate_project(api_workflow_path, output_dir)

        html = (output_dir / "static" / "index.html").read_text(encoding="utf-8")
        assert "<form" in html
        assert "generate-form" in html
        assert "node3_seed" in html  # 시드 파라미터
        assert "node6_text" in html  # 프롬프트 파라미터

    def test_run_sh_executable(self, api_workflow_path, tmp_path):
        """run.sh 파일이 실행 가능한 권한을 가지는지 확인"""
        import os

        output_dir = tmp_path / "test_project"
        self._generate_project(api_workflow_path, output_dir)

        run_sh = output_dir / "run.sh"
        assert os.access(str(run_sh), os.X_OK)

    def test_install_sh_executable(self, api_workflow_path, tmp_path):
        """install.sh 파일이 실행 가능한 권한을 가지는지 확인"""
        import os

        output_dir = tmp_path / "test_project"
        self._generate_project(api_workflow_path, output_dir)

        install_sh = output_dir / "install.sh"
        assert os.access(str(install_sh), os.X_OK)

    def test_readme_contains_app_info(self, api_workflow_path, tmp_path):
        """README에 앱 이름과 API 정보가 포함되는지 확인"""
        output_dir = tmp_path / "test_project"
        self._generate_project(api_workflow_path, output_dir)

        readme = (output_dir / "README.md").read_text(encoding="utf-8")
        assert "Test App" in readme
        assert "COMFYUI_PATH" in readme
        assert "/api/generate" in readme

    def test_install_scripts_contain_uv(self, api_workflow_path, tmp_path):
        """설치 스크립트에 uv 관련 내용이 포함되는지 확인"""
        output_dir = tmp_path / "test_project"
        self._generate_project(api_workflow_path, output_dir)

        install_sh = (output_dir / "install.sh").read_text(encoding="utf-8")
        assert "uv" in install_sh

        install_bat = (output_dir / "install.bat").read_text(encoding="utf-8")
        assert "uv" in install_bat

    def test_standard_format_workflow(self, standard_workflow_path, tmp_path):
        """일반 형식 워크플로우에서도 프로젝트가 생성되는지 확인"""
        output_dir = tmp_path / "test_project_standard"
        self._generate_project(standard_workflow_path, output_dir)

        assert (output_dir / "app.py").exists()
        assert (output_dir / "static" / "index.html").exists()

    def test_app_name_in_output(self, api_workflow_path, tmp_path):
        """앱 이름이 생성된 파일에 반영되는지 확인"""
        output_dir = tmp_path / "test_project"
        self._generate_project(api_workflow_path, output_dir)

        html = (output_dir / "static" / "index.html").read_text(encoding="utf-8")
        assert "Test App" in html

    def test_js_contains_parameter_collection(self, api_workflow_path, tmp_path):
        """JavaScript에 파라미터 수집 코드가 포함되는지 확인"""
        output_dir = tmp_path / "test_project"
        self._generate_project(api_workflow_path, output_dir)

        js = (output_dir / "static" / "app.js").read_text(encoding="utf-8")
        assert "node3_seed" in js
        assert "collectFormValues" in js
        assert "/api/generate" in js
