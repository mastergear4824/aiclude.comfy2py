"""FastAPI 백엔드 코드 생성기"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import jinja2

from comfy2py.models.parameter import Parameter, ParameterCategory
from comfy2py.models.workflow import Workflow


class BackendGenerator:
    """FastAPI 백엔드 코드를 Jinja2 템플릿으로 생성"""

    def __init__(self, config: Any):
        self.config = config
        self.env = jinja2.Environment(
            loader=jinja2.FileSystemLoader(
                str(Path(__file__).parent.parent / "templates" / "backend")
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
        """모든 백엔드 파일 생성"""
        context = self._build_context(workflow, parameters)

        self._render_template("app.py.j2", output_dir / "app.py", context)
        self._render_template("executor.py.j2", output_dir / "executor.py", context)
        self._render_template("models.py.j2", output_dir / "models.py", context)
        self._render_template("config.py.j2", output_dir / "config.py", context)

    def _build_context(
        self, workflow: Workflow, parameters: list[Parameter]
    ) -> dict[str, Any]:
        """템플릿 렌더링에 필요한 컨텍스트 데이터 구성"""
        # 파라미터 필터링
        filtered = parameters
        if not self.config.include_advanced:
            filtered = [
                p for p in parameters
                if p.category != ParameterCategory.ADVANCED
            ]

        return {
            "app_name": self.config.app_name,
            "app_port": self.config.app_port,
            "parameters": filtered,
            "workflow_json": json.dumps(workflow.source_json, ensure_ascii=False, indent=2),
            "execution_order": repr(workflow.execution_order),
            "has_image_upload": any(
                p.param_type.value == "image_upload" for p in filtered
            ),
        }

    def _render_template(
        self, template_name: str, output_path: Path, context: dict[str, Any]
    ) -> None:
        """Jinja2 템플릿 렌더링 후 파일 출력"""
        template = self.env.get_template(template_name)
        content = template.render(**context)
        output_path.write_text(content, encoding="utf-8")
