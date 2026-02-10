"""웹 변환 서버 테스트"""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from comfy2py.web.server import app, _tasks


@pytest.fixture
def api_workflow_json(api_workflow_path) -> bytes:
    """API 형식 워크플로우 JSON 바이트"""
    return api_workflow_path.read_bytes()


@pytest.fixture
def standard_workflow_json(standard_workflow_path) -> bytes:
    """일반 형식 워크플로우 JSON 바이트"""
    return standard_workflow_path.read_bytes()


@pytest.mark.anyio
class TestWebServer:
    """웹 변환 서버 테스트"""

    async def _client(self):
        """테스트용 HTTP 클라이언트"""
        transport = ASGITransport(app=app)
        return AsyncClient(transport=transport, base_url="http://test")

    async def test_index_page(self):
        """메인 페이지 응답 확인"""
        async with await self._client() as client:
            response = await client.get("/")
            assert response.status_code == 200
            assert "comfy2py" in response.text.lower()

    async def test_convert_invalid_file(self):
        """잘못된 파일 업로드 시 오류 반환"""
        async with await self._client() as client:
            response = await client.post(
                "/api/convert",
                files={"workflow_file": ("test.txt", b"not json", "text/plain")},
                data={"app_name": "Test", "app_port": "8000", "include_advanced": "false"},
            )
            assert response.status_code == 400

    async def test_convert_workflow_returns_task_id(self, api_workflow_json):
        """워크플로우 변환 시 task_id가 반환되는지 확인"""
        import asyncio

        async with await self._client() as client:
            response = await client.post(
                "/api/convert",
                files={"workflow_file": ("test.json", api_workflow_json, "application/json")},
                data={"app_name": "Test App", "app_port": "8000", "include_advanced": "false"},
            )
            assert response.status_code == 200
            data = response.json()
            assert "task_id" in data
            assert len(data["task_id"]) > 0

            # 백그라운드 태스크 완료 대기 후 정리
            task_id = data["task_id"]
            for _ in range(60):
                if task_id in _tasks and _tasks[task_id]["status"] in ("completed", "error"):
                    break
                await asyncio.sleep(0.5)
            _tasks.pop(task_id, None)

    async def test_status_not_found(self):
        """존재하지 않는 작업 ID 조회 시 404 반환"""
        async with await self._client() as client:
            response = await client.get("/api/status/nonexistent-id")
            assert response.status_code == 404

    async def test_download_not_found(self):
        """존재하지 않는 작업 다운로드 시 404 반환"""
        async with await self._client() as client:
            response = await client.get("/api/download/nonexistent-id")
            assert response.status_code == 404

    async def test_cleanup_task(self):
        """작업 정리 API 테스트"""
        # 더미 작업 추가
        _tasks["test-cleanup"] = {
            "status": "completed",
            "progress": 100,
            "message": "완료",
            "zip_data": None,
            "filename": None,
            "error": None,
        }

        async with await self._client() as client:
            response = await client.delete("/api/task/test-cleanup")
            assert response.status_code == 200
            assert "test-cleanup" not in _tasks

    async def test_full_conversion_flow(self, api_workflow_json):
        """전체 변환 흐름 (업로드 → 상태 확인 → 다운로드) 통합 테스트"""
        async with await self._client() as client:
            # 1. 변환 시작
            response = await client.post(
                "/api/convert",
                files={"workflow_file": ("workflow.json", api_workflow_json, "application/json")},
                data={"app_name": "Integration Test", "app_port": "9000", "include_advanced": "false"},
            )
            assert response.status_code == 200
            task_id = response.json()["task_id"]

            # 2. 변환 완료 대기 (최대 30초)
            import asyncio
            for _ in range(60):
                status_resp = await client.get(f"/api/status/{task_id}")
                assert status_resp.status_code == 200
                status_data = status_resp.json()

                if status_data["status"] == "completed":
                    break
                elif status_data["status"] == "error":
                    pytest.fail(f"변환 오류: {status_data['message']}")

                await asyncio.sleep(0.5)
            else:
                pytest.fail("변환 시간 초과 (30초)")

            # 3. 다운로드
            download_resp = await client.get(f"/api/download/{task_id}")
            assert download_resp.status_code == 200
            assert download_resp.headers["content-type"] == "application/zip"
            assert len(download_resp.content) > 0

            # ZIP 내용 확인
            import zipfile
            import io
            with zipfile.ZipFile(io.BytesIO(download_resp.content)) as zf:
                names = zf.namelist()
                # ZIP에 주요 파일이 포함되는지 확인
                has_app = any("app.py" in n for n in names)
                has_executor = any("executor.py" in n for n in names)
                has_html = any("index.html" in n for n in names)
                has_install_sh = any("install.sh" in n for n in names)
                has_readme = any("README.md" in n for n in names)

                assert has_app, f"app.py가 ZIP에 없음: {names}"
                assert has_executor, f"executor.py가 ZIP에 없음: {names}"
                assert has_html, f"index.html이 ZIP에 없음: {names}"
                assert has_install_sh, f"install.sh가 ZIP에 없음: {names}"
                assert has_readme, f"README.md가 ZIP에 없음: {names}"

            # 4. 작업 정리
            cleanup_resp = await client.delete(f"/api/task/{task_id}")
            assert cleanup_resp.status_code == 200
