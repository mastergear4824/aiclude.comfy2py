"""프로젝트 생성 오케스트레이터 - 전체 변환 과정을 조율"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from comfy2py.generator.backend_generator import BackendGenerator
from comfy2py.generator.config_generator import ConfigGenerator
from comfy2py.generator.frontend_generator import FrontendGenerator
from comfy2py.models.parameter import Parameter
from comfy2py.models.workflow import Workflow


@dataclass
class GeneratorConfig:
    """코드 생성기 설정"""

    output_dir: Path
    app_name: str = "ComfyUI App"
    app_port: int = 8000
    include_advanced: bool = True


class ProjectGenerator:
    """프로젝트 생성 전체 과정을 조율하는 오케스트레이터"""

    def __init__(self, config: GeneratorConfig):
        self.config = config
        self.backend_gen = BackendGenerator(config)
        self.frontend_gen = FrontendGenerator(config)
        self.config_gen = ConfigGenerator(config)

    def generate(
        self, workflow: Workflow, parameters: list[Parameter]
    ) -> Path:
        """워크플로우와 파라미터로부터 전체 프로젝트 생성

        Args:
            workflow: 파싱된 ComfyUI 워크플로우
            parameters: 추출된 사용자 설정 가능 파라미터 목록

        Returns:
            생성된 프로젝트 디렉토리 경로
        """
        output_dir = self.config.output_dir

        # 1. 출력 디렉토리 구조 생성
        self._create_directory_structure(output_dir)

        # 2. 백엔드 코드 생성
        self.backend_gen.generate(workflow, parameters, output_dir)

        # 3. 프론트엔드 코드 생성
        self.frontend_gen.generate(parameters, output_dir)

        # 4. 설정 파일 생성 (requirements.txt, 실행/설치 스크립트, README, workflow.json 등)
        self.config_gen.generate(workflow, parameters, output_dir)

        return output_dir

    def _create_directory_structure(self, output_dir: Path) -> None:
        """출력 디렉토리 구조 생성"""
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "static").mkdir(exist_ok=True)
        (output_dir / "output").mkdir(exist_ok=True)
