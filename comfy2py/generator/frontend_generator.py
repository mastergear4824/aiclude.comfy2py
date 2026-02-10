"""HTML/CSS/JS 웹 UI 코드 생성기"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import jinja2

from comfy2py.models.parameter import Parameter, ParameterCategory
from comfy2py.parser.node_analyzer import NodeAnalyzer


class FrontendGenerator:
    """웹 프론트엔드(HTML/CSS/JS)를 Jinja2 템플릿으로 생성"""

    def __init__(self, config: Any):
        self.config = config
        self.env = jinja2.Environment(
            loader=jinja2.FileSystemLoader(
                str(Path(__file__).parent.parent / "templates" / "frontend")
            ),
            trim_blocks=True,
            lstrip_blocks=True,
            keep_trailing_newline=True,
        )

    def generate(
        self,
        parameters: list[Parameter],
        output_dir: Path,
    ) -> None:
        """모든 프론트엔드 파일 생성"""
        static_dir = output_dir / "static"
        static_dir.mkdir(parents=True, exist_ok=True)

        context = self._build_context(parameters)

        self._render_template("index.html.j2", static_dir / "index.html", context)
        self._render_template("style.css.j2", static_dir / "style.css", context)
        self._render_template("app.js.j2", static_dir / "app.js", context)

    def _build_context(self, parameters: list[Parameter]) -> dict[str, Any]:
        """프론트엔드 렌더링 컨텍스트"""
        # 파라미터 필터링
        filtered = parameters
        if not self.config.include_advanced:
            filtered = [
                p for p in parameters
                if p.category != ParameterCategory.ADVANCED
            ]

        # 파라미터 그룹핑
        analyzer = NodeAnalyzer()
        parameter_groups = analyzer.group_parameters(filtered)

        return {
            "app_name": self.config.app_name,
            "parameters": filtered,
            "parameter_groups": parameter_groups,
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
