/**
 * comfy2py 웹 변환기 - 클라이언트 JavaScript
 */

document.addEventListener("DOMContentLoaded", () => {
    // DOM 요소
    const dropZone = document.getElementById("drop-zone");
    const fileInput = document.getElementById("file-input");
    const fileInfo = document.getElementById("file-info");
    const fileName = document.getElementById("file-name");
    const fileSize = document.getElementById("file-size");
    const removeFileBtn = document.getElementById("remove-file");

    const uploadSection = document.getElementById("upload-section");
    const optionsSection = document.getElementById("options-section");
    const progressSection = document.getElementById("progress-section");
    const downloadSection = document.getElementById("download-section");
    const errorSection = document.getElementById("error-section");

    const convertBtn = document.getElementById("convert-btn");
    const downloadBtn = document.getElementById("download-btn");
    const resetBtn = document.getElementById("reset-btn");
    const retryBtn = document.getElementById("retry-btn");

    const progressFill = document.getElementById("progress-fill");
    const progressPercent = document.getElementById("progress-percent");
    const progressMessage = document.getElementById("progress-message");
    const stepList = document.getElementById("step-list");
    const downloadFilename = document.getElementById("download-filename");
    const errorMessage = document.getElementById("error-message");

    let selectedFile = null;
    let currentTaskId = null;
    let pollInterval = null;

    // 파일 드래그 앤 드롭
    dropZone.addEventListener("click", () => fileInput.click());

    dropZone.addEventListener("dragover", (e) => {
        e.preventDefault();
        dropZone.classList.add("drag-over");
    });

    dropZone.addEventListener("dragleave", () => {
        dropZone.classList.remove("drag-over");
    });

    dropZone.addEventListener("drop", (e) => {
        e.preventDefault();
        dropZone.classList.remove("drag-over");
        const files = e.dataTransfer.files;
        if (files.length > 0) handleFileSelect(files[0]);
    });

    fileInput.addEventListener("change", (e) => {
        if (e.target.files.length > 0) handleFileSelect(e.target.files[0]);
    });

    removeFileBtn.addEventListener("click", () => {
        selectedFile = null;
        fileInput.value = "";
        fileInfo.style.display = "none";
        dropZone.style.display = "block";
        optionsSection.style.display = "none";
    });

    // 변환 시작
    convertBtn.addEventListener("click", startConversion);

    // 다운로드
    downloadBtn.addEventListener("click", () => {
        if (currentTaskId) {
            window.location.href = `/api/download/${currentTaskId}`;
        }
    });

    // 리셋
    resetBtn.addEventListener("click", resetAll);
    retryBtn.addEventListener("click", resetAll);

    /**
     * 파일 선택 처리
     */
    function handleFileSelect(file) {
        if (!file.name.endsWith(".json")) {
            showError("JSON 파일만 지원합니다.");
            return;
        }

        if (file.size > 10 * 1024 * 1024) {
            showError("파일 크기가 10MB를 초과합니다.");
            return;
        }

        selectedFile = file;
        fileName.textContent = file.name;
        fileSize.textContent = formatFileSize(file.size);
        fileInfo.style.display = "flex";
        dropZone.style.display = "none";
        optionsSection.style.display = "block";

        // 앱 이름 자동 추천
        const appNameInput = document.getElementById("app-name");
        if (!appNameInput.value) {
            const stem = file.name.replace(/\.json$/, "");
            appNameInput.placeholder = stem.replace(/[_-]/g, " ").replace(/\b\w/g, c => c.toUpperCase());
        }
    }

    /**
     * 변환 시작
     */
    async function startConversion() {
        if (!selectedFile) return;

        // UI 상태 변경
        convertBtn.disabled = true;
        progressSection.style.display = "block";
        errorSection.style.display = "none";
        downloadSection.style.display = "none";
        resetStepList();
        updateProgress(5, "업로드 중...");

        // FormData 구성
        const formData = new FormData();
        formData.append("workflow_file", selectedFile);
        formData.append("app_name", document.getElementById("app-name").value);
        formData.append("app_port", document.getElementById("app-port").value);
        formData.append("include_advanced", document.getElementById("include-advanced").checked);

        try {
            const response = await fetch("/api/convert", {
                method: "POST",
                body: formData,
            });

            if (!response.ok) {
                const data = await response.json().catch(() => ({}));
                throw new Error(data.detail || `서버 오류: ${response.status}`);
            }

            const data = await response.json();
            currentTaskId = data.task_id;

            // 진행 상황 폴링 시작
            startPolling();

        } catch (error) {
            showError(error.message);
            convertBtn.disabled = false;
        }
    }

    /**
     * 진행 상황 폴링
     */
    function startPolling() {
        if (pollInterval) clearInterval(pollInterval);

        pollInterval = setInterval(async () => {
            if (!currentTaskId) return;

            try {
                const response = await fetch(`/api/status/${currentTaskId}`);
                if (!response.ok) return;

                const data = await response.json();
                updateProgress(data.progress, data.message);
                updateStepList(data.progress);

                if (data.status === "completed") {
                    stopPolling();
                    showDownload(data.filename);
                } else if (data.status === "error") {
                    stopPolling();
                    showError(data.message || "변환 중 오류가 발생했습니다");
                }
            } catch (e) {
                // 네트워크 오류 시 계속 시도
            }
        }, 500);
    }

    function stopPolling() {
        if (pollInterval) {
            clearInterval(pollInterval);
            pollInterval = null;
        }
    }

    /**
     * 진행률 업데이트
     */
    function updateProgress(percent, message) {
        progressFill.style.width = percent + "%";
        progressPercent.textContent = percent + "%";
        if (message) progressMessage.textContent = message;
    }

    /**
     * 단계 목록 업데이트
     */
    function updateStepList(progress) {
        const steps = stepList.querySelectorAll(".step-item");
        const thresholds = [10, 30, 50, 80];

        steps.forEach((step, idx) => {
            const icon = step.querySelector(".step-icon");
            if (progress >= thresholds[idx] + 20) {
                step.className = "step-item done";
                icon.textContent = "✓";
                icon.className = "step-icon done";
            } else if (progress >= thresholds[idx]) {
                step.className = "step-item active";
                icon.textContent = "◉";
                icon.className = "step-icon active";
            } else {
                step.className = "step-item";
                icon.textContent = "○";
                icon.className = "step-icon pending";
            }
        });
    }

    function resetStepList() {
        const steps = stepList.querySelectorAll(".step-item");
        steps.forEach((step) => {
            step.className = "step-item";
            const icon = step.querySelector(".step-icon");
            icon.textContent = "○";
            icon.className = "step-icon pending";
        });
    }

    /**
     * 다운로드 화면 표시
     */
    function showDownload(filename) {
        progressSection.style.display = "none";
        downloadSection.style.display = "block";
        downloadFilename.textContent = filename || "project.zip";
        convertBtn.disabled = false;
    }

    /**
     * 에러 표시
     */
    function showError(message) {
        progressSection.style.display = "none";
        downloadSection.style.display = "none";
        errorSection.style.display = "block";
        errorMessage.textContent = message;
        convertBtn.disabled = false;
    }

    /**
     * 전체 리셋
     */
    function resetAll() {
        // 이전 작업 정리
        if (currentTaskId) {
            fetch(`/api/task/${currentTaskId}`, { method: "DELETE" }).catch(() => {});
            currentTaskId = null;
        }
        stopPolling();

        selectedFile = null;
        fileInput.value = "";
        fileInfo.style.display = "none";
        dropZone.style.display = "block";
        optionsSection.style.display = "none";
        progressSection.style.display = "none";
        downloadSection.style.display = "none";
        errorSection.style.display = "none";
        convertBtn.disabled = false;
        document.getElementById("app-name").value = "";
        updateProgress(0, "준비 중...");
        resetStepList();
    }

    /**
     * 파일 크기 포맷
     */
    function formatFileSize(bytes) {
        if (bytes < 1024) return bytes + " B";
        if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
        return (bytes / (1024 * 1024)).toFixed(1) + " MB";
    }
});
