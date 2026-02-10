"""프로젝트 설정 파일 생성기 (requirements.txt, 실행 스크립트, 설치 스크립트, README 등)"""

from __future__ import annotations

import json
import stat
from pathlib import Path
from typing import Any

import jinja2

from comfy2py.models.parameter import Parameter
from comfy2py.models.workflow import Workflow


class ConfigGenerator:
    """프로젝트 설정 파일을 Jinja2 템플릿으로 생성"""

    def __init__(self, config: Any):
        self.config = config
        self.env = jinja2.Environment(
            loader=jinja2.FileSystemLoader(
                str(Path(__file__).parent.parent / "templates" / "project")
            ),
            trim_blocks=True,
            lstrip_blocks=True,
            keep_trailing_newline=True,
        )

    def generate(
        self,
        workflow: Workflow,
        parameters: list[Parameter],
        output_dir: Path,
    ) -> None:
        """모든 프로젝트 설정 파일 생성"""
        context = self._build_context(parameters)

        # 설정 파일 생성
        self._render_template("requirements.txt.j2", output_dir / "requirements.txt", context)
        self._render_template("env.example.j2", output_dir / ".env.example", context)

        # 실행 스크립트 생성
        run_sh = output_dir / "run.sh"
        self._render_template("run.sh.j2", run_sh, context)
        run_sh.chmod(run_sh.stat().st_mode | stat.S_IEXEC)

        self._render_template("run.bat.j2", output_dir / "run.bat", context)

        # 설치 스크립트 생성
        install_sh = output_dir / "install.sh"
        self._render_template("install.sh.j2", install_sh, context)
        install_sh.chmod(install_sh.stat().st_mode | stat.S_IEXEC)

        self._render_template("install.bat.j2", output_dir / "install.bat", context)

        # README 문서 생성
        self._render_template("readme.md.j2", output_dir / "README.md", context)

        # 원본 워크플로우 JSON 복사
        workflow_path = output_dir / "workflow.json"
        workflow_path.write_text(
            json.dumps(workflow.source_json, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _build_context(self, parameters: list[Parameter]) -> dict[str, Any]:
        """설정 파일 렌더링 컨텍스트"""
        app_name = self.config.app_name
        # 디렉토리 이름: 소문자 + 밑줄 형식
        app_name_dir = app_name.strip().lower().replace(" ", "_").replace("-", "_")
        app_name_dir = "".join(c for c in app_name_dir if c.isalnum() or c == "_")
        app_name_dir = app_name_dir or "comfy2py_project"

        return {
            "app_name": app_name,
            "app_name_dir": app_name_dir,
            "app_port": self.config.app_port,
            "parameters": parameters,
        }

    def _render_template(
        self, template_name: str, output_path: Path, context: dict[str, Any]
    ) -> None:
        """Jinja2 템플릿 렌더링 후 파일 출력"""
        template = self.env.get_template(template_name)
        content = template.render(**context)
        output_path.write_text(content, encoding="utf-8")
