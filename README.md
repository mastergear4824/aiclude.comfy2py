# comfy2py

ComfyUI 워크플로우 JSON 파일을 독립 실행 가능한 **Python + FastAPI + Web UI** 프로젝트로 변환하는 CLI 도구입니다.

## 주요 기능

- **워크플로우 변환** - ComfyUI 워크플로우 JSON을 완전한 Python 프로젝트로 변환
- **두 가지 JSON 형식 지원** - API 형식(`{"node_id": {...}}`)과 일반 형식(`{"nodes": [...], "links": [...]}`) 자동 감지
- **독립 실행** - ComfyUI 노드를 직접 import하여 실행 (서버 프록시 방식 아님)
- **자동 파라미터 감지** - 프롬프트, 시드, 스텝 수 등 사용자 조정 가능한 파라미터를 자동으로 UI에 노출
- **웹 변환기** - 브라우저에서 워크플로우를 업로드하고 변환 결과를 ZIP으로 다운로드
- **크로스 플랫폼** - Linux, macOS, Windows용 uv 기반 설치 스크립트 생성

## 설치

```bash
# pip
pip install -e .

# 또는 uv
uv pip install -e .
```

### 개발 환경

```bash
pip install -e ".[dev]"
```

## 사용법

### CLI 변환

```bash
# 기본 사용법
comfy2py convert workflow_api.json -o ./my_app

# 옵션 지정
comfy2py convert workflow.json -o ./my_app -n "내 이미지 생성기" --port 9000

# 고급 파라미터 포함
comfy2py convert workflow.json -o ./my_app --include-advanced
```

### 웹 변환기

브라우저에서 워크플로우를 업로드하고 변환할 수 있는 웹 서버를 실행합니다.

```bash
comfy2py serve --port 5000
```

`http://localhost:5000`에 접속하여:
1. ComfyUI 워크플로우 JSON 파일을 드래그앤드롭으로 업로드
2. 앱 이름, 포트 등 옵션 설정
3. 변환 버튼 클릭 후 진행률 확인
4. 완료되면 ZIP 파일로 다운로드

## 생성되는 프로젝트 구조

변환 결과물은 다음과 같은 구조를 가집니다:

```
my_app/
├── app.py              # FastAPI 서버 (메인 진입점)
├── executor.py         # ComfyUI 노드 실행 엔진
├── models.py           # Pydantic 요청/응답 모델
├── config.py           # 환경 변수 설정
├── static/
│   ├── index.html      # 웹 UI
│   ├── style.css       # 스타일시트
│   └── app.js          # 클라이언트 JavaScript
├── output/             # 생성 이미지 저장 디렉토리
├── workflow.json       # 원본 워크플로우
├── requirements.txt    # Python 의존성
├── .env.example        # 환경 변수 예시
├── install.sh          # Linux/macOS 설치 스크립트 (uv)
├── install.bat         # Windows 설치 스크립트 (uv)
├── run.sh              # Linux/macOS 실행 스크립트
├── run.bat             # Windows 실행 스크립트
└── README.md           # 프로젝트 문서
```

### 생성된 프로젝트 실행

```bash
cd my_app

# 1. 설치 (uv 자동 설치 포함)
bash install.sh          # Linux/macOS
# 또는
install.bat              # Windows

# 2. 환경 설정
cp .env.example .env
# .env 파일에서 COMFYUI_PATH를 ComfyUI 설치 경로로 설정

# 3. 실행
bash run.sh              # Linux/macOS
# 또는
run.bat                  # Windows
```

## 아키텍처

```
comfy2py/
├── models/             # 데이터 모델 (Workflow, Node, Parameter)
├── parser/             # JSON 파싱 및 파라미터 분석
│   ├── workflow_parser.py      # 워크플로우 JSON 파싱 (API/일반 형식)
│   ├── node_analyzer.py        # 노드별 파라미터 추출 및 그룹화
│   └── parameter_detector.py   # 3단계 파라미터 타입/카테고리 감지
├── generator/          # Jinja2 기반 코드 생성
│   ├── project_generator.py    # 오케스트레이터
│   ├── backend_generator.py    # 백엔드 코드 생성
│   ├── frontend_generator.py   # 프론트엔드 코드 생성
│   └── config_generator.py     # 설정/스크립트 파일 생성
├── node_registry/      # 빌트인 ComfyUI 노드 메타데이터
├── templates/          # Jinja2 템플릿 (14개)
└── web/                # 웹 변환기 서버 (FastAPI)
```

### 파라미터 감지 전략

사용자 조정 가능한 파라미터를 자동으로 감지하는 3단계 전략:

1. **레지스트리 조회** - 15개 이상의 빌트인 노드 메타데이터에서 타입/제약 조건 조회
2. **이름 패턴 매칭** - 입력 이름 패턴으로 타입 추론 (예: `seed` → 정수, `prompt` → 여러 줄 텍스트)
3. **값 타입 폴백** - 실제 값의 Python 타입으로 최종 추론

파라미터 카테고리:
- **PRIMARY** - 프롬프트, 시드 (항상 표시)
- **SECONDARY** - 스텝 수, CFG, 이미지 크기 (기본 표시)
- **ADVANCED** - 나머지 (선택적 표시)

## 지원 노드

레지스트리에 메타데이터가 등록된 빌트인 노드:

| 노드 | 설명 |
|------|------|
| KSampler | 샘플러 (steps, cfg, seed 등) |
| CheckpointLoaderSimple | 체크포인트 로더 |
| CLIPTextEncode | 텍스트 → CLIP 인코딩 |
| EmptyLatentImage | 빈 잠재 이미지 (width, height) |
| VAEDecode / VAEEncode | VAE 디코더/인코더 |
| SaveImage / PreviewImage | 이미지 저장/미리보기 |
| LoadImage | 이미지 로드 |
| LoraLoader | LoRA 로더 |
| ControlNetApply | ControlNet 적용 |
| CLIPSetLastLayer | CLIP 레이어 설정 |

미등록 노드도 이름 패턴과 값 타입으로 파라미터를 자동 감지합니다.

## 테스트

```bash
# 전체 테스트
pytest tests/ -v

# 커버리지 포함
pytest tests/ --cov=comfy2py
```

## 요구 사항

- Python >= 3.10
- 생성된 프로젝트 실행 시: ComfyUI 설치 필요

## 라이선스

[Apache License 2.0](LICENSE)
