"""comfy2py CLI 인터페이스

사용법:
    python -m comfy2py <workflow.json> -o <output_dir> [옵션]

예시:
    python -m comfy2py workflow_api.json -o ./my_app
    python -m comfy2py workflow.json -o ./my_app -n "내 이미지 생성기" --port 9000
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from comfy2py import __version__
from comfy2py.generator.project_generator import GeneratorConfig, ProjectGenerator
from comfy2py.parser.node_analyzer import NodeAnalyzer
from comfy2py.parser.workflow_parser import WorkflowParseError, WorkflowParser


def create_parser() -> argparse.ArgumentParser:
    """CLI 인자 파서 생성"""
    parser = argparse.ArgumentParser(
        prog="comfy2py",
        description="ComfyUI 워크플로우를 Python + REST API + Web UI 프로젝트로 변환",
        epilog="예시: python -m comfy2py workflow_api.json -o ./my_app",
    )

    parser.add_argument(
        "workflow",
        type=Path,
        help="ComfyUI 워크플로우 JSON 파일 경로 (API 형식 또는 일반 형식)",
    )

    parser.add_argument(
        "-o", "--output",
        type=Path,
        required=True,
        help="생성할 프로젝트 출력 디렉토리",
    )

    parser.add_argument(
        "-n", "--name",
        type=str,
        default=None,
        help="애플리케이션 이름 (기본값: 워크플로우 파일명 기반)",
    )

    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="생성된 앱의 기본 포트 (기본값: 8000)",
    )

    parser.add_argument(
        "--include-advanced",
        action="store_true",
        default=False,
        help="고급(Advanced) 파라미터도 UI에 포함 (기본: 제외)",
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"comfy2py {__version__}",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI 메인 진입점

    Returns:
        종료 코드 (0=성공, 1=실패)
    """
    parser = create_parser()
    args = parser.parse_args(argv)

    # 워크플로우 파일 존재 확인
    workflow_path: Path = args.workflow
    if not workflow_path.exists():
        print(f"오류: 워크플로우 파일을 찾을 수 없습니다: {workflow_path}", file=sys.stderr)
        return 1

    # 출력 디렉토리 확인
    output_dir: Path = args.output
    if output_dir.exists() and any(output_dir.iterdir()):
        print(f"경고: 출력 디렉토리가 이미 존재하며 비어있지 않습니다: {output_dir}")
        print("기존 파일이 덮어씌워질 수 있습니다.")

    # 앱 이름 결정
    app_name = args.name
    if not app_name:
        app_name = workflow_path.stem.replace("_", " ").replace("-", " ").title()

    print(f"comfy2py v{__version__}")
    print(f"워크플로우: {workflow_path}")
    print(f"출력 디렉토리: {output_dir}")
    print(f"앱 이름: {app_name}")
    print()

    # 1. 워크플로우 파싱
    print("[1/3] 워크플로우 파싱 중...")
    try:
        wf_parser = WorkflowParser()
        workflow = wf_parser.parse_file(workflow_path)
        print(f"  노드 {len(workflow.nodes)}개 발견")
        print(f"  출력 노드: {len(workflow.output_nodes)}개")
    except WorkflowParseError as e:
        print(f"오류: 워크플로우 파싱 실패 - {e}", file=sys.stderr)
        return 1

    # 2. 파라미터 분석
    print("[2/3] 파라미터 분석 중...")
    analyzer = NodeAnalyzer()
    parameters = analyzer.analyze(workflow, include_advanced=args.include_advanced)
    groups = analyzer.group_parameters(parameters)

    print(f"  파라미터 {len(parameters)}개 추출")
    for group_name, group_params in groups.items():
        print(f"    {group_name}: {len(group_params)}개")

    # 3. 프로젝트 생성
    print("[3/3] 프로젝트 생성 중...")
    gen_config = GeneratorConfig(
        output_dir=output_dir,
        app_name=app_name,
        app_port=args.port,
        include_advanced=args.include_advanced,
    )

    generator = ProjectGenerator(gen_config)
    result_dir = generator.generate(workflow, parameters)

    # 완료 메시지
    print()
    print("프로젝트 생성 완료!")
    print(f"  위치: {result_dir}")
    print()
    print("사용 방법:")
    print(f"  1. cd {result_dir}")
    print(f"  2. cp .env.example .env")
    print(f"  3. .env 파일에서 COMFYUI_PATH를 설정")
    print(f"  4. pip install -r requirements.txt")
    print(f"  5. python app.py  또는  bash run.sh")
    print(f"  6. 브라우저에서 http://localhost:{args.port} 접속")

    return 0
