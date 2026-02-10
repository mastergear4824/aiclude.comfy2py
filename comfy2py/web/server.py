"""comfy2py 웹 변환 서버

ComfyUI 워크플로우 JSON 파일을 업로드하면 Python + FastAPI + Web UI
프로젝트로 변환하여 ZIP 파일로 다운로드할 수 있는 웹 인터페이스.
"""

from __future__ import annotations

import asyncio
import io
import logging
import shutil
import tempfile
import uuid
import zipfile
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from comfy2py import __version__
from comfy2py.generator.project_generator import GeneratorConfig, ProjectGenerator
from comfy2py.parser.node_analyzer import NodeAnalyzer
from comfy2py.parser.workflow_parser import WorkflowParseError, WorkflowParser

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="comfy2py",
    description="ComfyUI 워크플로우 → Python 프로젝트 변환기",
    version=__version__,
)

# 정적 파일 서빙
STATIC_DIR = Path(__file__).parent / "static"
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# 변환 작업 상태 저장소
_tasks: dict[str, dict[str, Any]] = {}


@app.get("/", response_class=HTMLResponse)
async def index():
    """메인 페이지"""
    index_path = STATIC_DIR / "index.html"
    return index_path.read_text(encoding="utf-8")


@app.post("/api/convert")
async def convert_workflow(
    workflow_file: UploadFile = File(...),
    app_name: str = Form(""),
    app_port: int = Form(8000),
    include_advanced: bool = Form(False),
):
    """워크플로우 파일을 업로드하고 변환 작업을 시작

    Returns:
        task_id: 변환 작업 ID (진행 상황 조회 및 다운로드에 사용)
    """
    # 파일 유효성 확인
    if not workflow_file.filename:
        raise HTTPException(status_code=400, detail="파일이 제공되지 않았습니다")

    if not workflow_file.filename.endswith(".json"):
        raise HTTPException(status_code=400, detail="JSON 파일만 지원합니다")

    # 파일 내용 읽기
    try:
        content = await workflow_file.read()
        if len(content) > 10 * 1024 * 1024:  # 10MB 제한
            raise HTTPException(status_code=400, detail="파일 크기가 10MB를 초과합니다")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"파일 읽기 실패: {e}") from e

    # 앱 이름 결정
    if not app_name.strip():
        stem = Path(workflow_file.filename).stem
        app_name = stem.replace("_", " ").replace("-", " ").title()

    # 작업 ID 생성
    task_id = str(uuid.uuid4())
    _tasks[task_id] = {
        "status": "processing",
        "progress": 0,
        "message": "변환 준비 중...",
        "zip_data": None,
        "filename": None,
        "error": None,
    }

    # 백그라운드에서 변환 실행
    asyncio.create_task(
        _run_conversion(task_id, content, app_name, app_port, include_advanced)
    )

    return {"task_id": task_id}


async def _run_conversion(
    task_id: str,
    file_content: bytes,
    app_name: str,
    app_port: int,
    include_advanced: bool,
) -> None:
    """백그라운드에서 변환 실행"""
    task = _tasks[task_id]

    try:
        # 1단계: 워크플로우 파싱
        task.update(progress=10, message="[1/4] 워크플로우 파싱 중...")
        parser = WorkflowParser()

        import json
        try:
            data = json.loads(file_content.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            raise WorkflowParseError(f"유효하지 않은 JSON 파일: {e}") from e

        workflow = await asyncio.get_event_loop().run_in_executor(
            None, parser.parse_json, data, app_name
        )

        # 2단계: 파라미터 분석
        task.update(progress=30, message="[2/4] 파라미터 분석 중...")
        analyzer = NodeAnalyzer()
        parameters = await asyncio.get_event_loop().run_in_executor(
            None, analyzer.analyze, workflow, include_advanced
        )

        # 3단계: 프로젝트 생성
        task.update(progress=50, message="[3/4] 프로젝트 코드 생성 중...")
        with tempfile.TemporaryDirectory() as tmpdir:
            output_dir = Path(tmpdir) / _sanitize_dirname(app_name)

            config = GeneratorConfig(
                output_dir=output_dir,
                app_name=app_name,
                app_port=app_port,
                include_advanced=include_advanced,
            )

            generator = ProjectGenerator(config)
            await asyncio.get_event_loop().run_in_executor(
                None, generator.generate, workflow, parameters
            )

            # 4단계: ZIP 패키징
            task.update(progress=80, message="[4/4] ZIP 파일 생성 중...")
            zip_buffer = io.BytesIO()
            zip_filename = f"{_sanitize_dirname(app_name)}.zip"
            folder_name = _sanitize_dirname(app_name)

            with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
                for file_path in sorted(output_dir.rglob("*")):
                    if file_path.is_file():
                        arcname = f"{folder_name}/{file_path.relative_to(output_dir)}"
                        zf.write(file_path, arcname)

            zip_buffer.seek(0)

            task.update(
                status="completed",
                progress=100,
                message="변환 완료! 다운로드 준비됨",
                zip_data=zip_buffer.getvalue(),
                filename=zip_filename,
            )
            logger.info(f"변환 완료: {task_id} ({zip_filename})")

    except WorkflowParseError as e:
        task.update(status="error", progress=0, message=str(e), error=str(e))
        logger.error(f"변환 오류: {task_id} - {e}")
    except Exception as e:
        task.update(
            status="error",
            progress=0,
            message=f"변환 중 오류 발생: {e}",
            error=str(e),
        )
        logger.error(f"변환 오류: {task_id} - {e}", exc_info=True)


@app.get("/api/status/{task_id}")
async def get_task_status(task_id: str):
    """변환 작업 진행 상황 조회"""
    task = _tasks.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="작업을 찾을 수 없습니다")

    return {
        "status": task["status"],
        "progress": task["progress"],
        "message": task["message"],
        "error": task["error"],
        "has_download": task["zip_data"] is not None,
        "filename": task["filename"],
    }


@app.get("/api/download/{task_id}")
async def download_result(task_id: str):
    """변환 결과 ZIP 파일 다운로드"""
    task = _tasks.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="작업을 찾을 수 없습니다")

    if task["status"] != "completed" or task["zip_data"] is None:
        raise HTTPException(status_code=400, detail="다운로드할 파일이 없습니다")

    zip_data = task["zip_data"]
    filename = task["filename"] or "comfy2py_project.zip"

    return StreamingResponse(
        io.BytesIO(zip_data),
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Length": str(len(zip_data)),
        },
    )


@app.delete("/api/task/{task_id}")
async def cleanup_task(task_id: str):
    """완료된 작업 정리 (메모리 해제)"""
    if task_id in _tasks:
        del _tasks[task_id]
    return {"ok": True}


def _sanitize_dirname(name: str) -> str:
    """디렉토리 이름으로 사용할 수 있도록 정리"""
    safe = name.strip().lower()
    safe = safe.replace(" ", "_").replace("-", "_")
    # 영문/숫자/밑줄만 허용
    safe = "".join(c for c in safe if c.isalnum() or c == "_")
    return safe or "comfy2py_project"


def run_server(host: str = "0.0.0.0", port: int = 5000) -> None:
    """웹 서버 실행"""
    import uvicorn
    uvicorn.run(app, host=host, port=port)
