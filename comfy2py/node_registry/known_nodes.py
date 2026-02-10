"""ComfyUI 빌트인 노드 메타데이터 레지스트리

알려진 노드의 입력 타입, 제약 조건, FUNCTION 이름 등을 관리한다.
변환 시 ComfyUI 서버 없이도 정확한 파라미터 정보를 제공하기 위해 사용된다.
"""

from __future__ import annotations

from typing import Any

from comfy2py.models.parameter import ParameterType


class NodeRegistry:
    """알려진 ComfyUI 노드 타입 메타데이터 레지스트리"""

    # 빌트인 노드 정보
    # 구조: {class_type: {"function": str, "category": str, "inputs": {input_name: {...}}}}
    KNOWN_NODES: dict[str, dict[str, Any]] = {
        "KSampler": {
            "function": "sample",
            "category": "sampling",
            "output_types": ["LATENT"],
            "inputs": {
                "seed": {
                    "type": ParameterType.INTEGER,
                    "min": 0,
                    "max": 2**53 - 1,
                    "step": 1,
                    "description": "노이즈 시드값 (동일 시드 = 동일 결과)",
                },
                "steps": {
                    "type": ParameterType.INTEGER,
                    "min": 1,
                    "max": 10000,
                    "step": 1,
                    "description": "디노이징 단계 수",
                },
                "cfg": {
                    "type": ParameterType.FLOAT,
                    "min": 0.0,
                    "max": 100.0,
                    "step": 0.1,
                    "description": "프롬프트 가이던스 강도 (CFG Scale)",
                },
                "sampler_name": {
                    "type": ParameterType.CHOICE,
                    "choices": [
                        "euler", "euler_cfg_pp", "euler_ancestral",
                        "euler_ancestral_cfg_pp", "heun", "heunpp2",
                        "dpm_2", "dpm_2_ancestral", "lms", "dpm_fast",
                        "dpm_adaptive", "dpmpp_2s_ancestral", "dpmpp_sde",
                        "dpmpp_sde_gpu", "dpmpp_2m", "dpmpp_2m_sde",
                        "dpmpp_2m_sde_gpu", "dpmpp_3m_sde",
                        "dpmpp_3m_sde_gpu", "ddpm", "lcm", "ipndm",
                        "ipndm_v", "deis", "uni_pc", "uni_pc_bh2",
                    ],
                    "description": "샘플링 알고리즘",
                },
                "scheduler": {
                    "type": ParameterType.CHOICE,
                    "choices": [
                        "normal", "karras", "exponential", "sgm_uniform",
                        "simple", "ddim_uniform", "beta",
                    ],
                    "description": "노이즈 스케줄러",
                },
                "denoise": {
                    "type": ParameterType.FLOAT,
                    "min": 0.0,
                    "max": 1.0,
                    "step": 0.01,
                    "description": "디노이징 강도 (1.0=완전 생성, 낮을수록 원본 유지)",
                },
            },
        },
        "KSamplerAdvanced": {
            "function": "sample",
            "category": "sampling",
            "output_types": ["LATENT"],
            "inputs": {
                "add_noise": {
                    "type": ParameterType.CHOICE,
                    "choices": ["enable", "disable"],
                    "description": "노이즈 추가 여부",
                },
                "noise_seed": {
                    "type": ParameterType.INTEGER,
                    "min": 0,
                    "max": 2**53 - 1,
                    "step": 1,
                    "description": "노이즈 시드값",
                },
                "steps": {
                    "type": ParameterType.INTEGER,
                    "min": 1,
                    "max": 10000,
                    "step": 1,
                    "description": "디노이징 단계 수",
                },
                "cfg": {
                    "type": ParameterType.FLOAT,
                    "min": 0.0,
                    "max": 100.0,
                    "step": 0.1,
                    "description": "프롬프트 가이던스 강도 (CFG Scale)",
                },
                "sampler_name": {
                    "type": ParameterType.CHOICE,
                    "choices": [
                        "euler", "euler_cfg_pp", "euler_ancestral",
                        "euler_ancestral_cfg_pp", "heun", "heunpp2",
                        "dpm_2", "dpm_2_ancestral", "lms", "dpm_fast",
                        "dpm_adaptive", "dpmpp_2s_ancestral", "dpmpp_sde",
                        "dpmpp_sde_gpu", "dpmpp_2m", "dpmpp_2m_sde",
                        "dpmpp_2m_sde_gpu", "dpmpp_3m_sde",
                        "dpmpp_3m_sde_gpu", "ddpm", "lcm", "ipndm",
                        "ipndm_v", "deis", "uni_pc", "uni_pc_bh2",
                    ],
                    "description": "샘플링 알고리즘",
                },
                "scheduler": {
                    "type": ParameterType.CHOICE,
                    "choices": [
                        "normal", "karras", "exponential", "sgm_uniform",
                        "simple", "ddim_uniform", "beta",
                    ],
                    "description": "노이즈 스케줄러",
                },
                "start_at_step": {
                    "type": ParameterType.INTEGER,
                    "min": 0,
                    "max": 10000,
                    "step": 1,
                    "description": "시작 단계",
                },
                "end_at_step": {
                    "type": ParameterType.INTEGER,
                    "min": 0,
                    "max": 10000,
                    "step": 1,
                    "description": "종료 단계",
                },
                "return_with_leftover_noise": {
                    "type": ParameterType.CHOICE,
                    "choices": ["disable", "enable"],
                    "description": "잔여 노이즈 반환 여부",
                },
            },
        },
        "CheckpointLoaderSimple": {
            "function": "load_checkpoint",
            "category": "loaders",
            "output_types": ["MODEL", "CLIP", "VAE"],
            "inputs": {
                "ckpt_name": {
                    "type": ParameterType.FILENAME,
                    "description": "체크포인트 모델 파일명",
                },
            },
        },
        "CLIPTextEncode": {
            "function": "encode",
            "category": "conditioning",
            "output_types": ["CONDITIONING"],
            "inputs": {
                "text": {
                    "type": ParameterType.TEXT_MULTILINE,
                    "description": "텍스트 프롬프트",
                },
            },
        },
        "EmptyLatentImage": {
            "function": "generate",
            "category": "latent",
            "output_types": ["LATENT"],
            "inputs": {
                "width": {
                    "type": ParameterType.INTEGER,
                    "min": 16,
                    "max": 16384,
                    "step": 8,
                    "description": "이미지 너비 (픽셀)",
                },
                "height": {
                    "type": ParameterType.INTEGER,
                    "min": 16,
                    "max": 16384,
                    "step": 8,
                    "description": "이미지 높이 (픽셀)",
                },
                "batch_size": {
                    "type": ParameterType.INTEGER,
                    "min": 1,
                    "max": 4096,
                    "step": 1,
                    "description": "배치 크기",
                },
            },
        },
        "VAEDecode": {
            "function": "decode",
            "category": "latent",
            "output_types": ["IMAGE"],
            "inputs": {},
        },
        "VAEEncode": {
            "function": "encode",
            "category": "latent",
            "output_types": ["LATENT"],
            "inputs": {},
        },
        "SaveImage": {
            "function": "save_images",
            "category": "output",
            "output_types": [],
            "inputs": {
                "filename_prefix": {
                    "type": ParameterType.TEXT,
                    "description": "저장 파일명 접두사",
                },
            },
        },
        "PreviewImage": {
            "function": "save_images",
            "category": "output",
            "output_types": [],
            "inputs": {},
        },
        "LoadImage": {
            "function": "load_image",
            "category": "loaders",
            "output_types": ["IMAGE", "MASK"],
            "inputs": {
                "image": {
                    "type": ParameterType.IMAGE_UPLOAD,
                    "description": "입력 이미지",
                },
            },
        },
        "LoraLoader": {
            "function": "load_lora",
            "category": "loaders",
            "output_types": ["MODEL", "CLIP"],
            "inputs": {
                "lora_name": {
                    "type": ParameterType.FILENAME,
                    "description": "LoRA 모델 파일명",
                },
                "strength_model": {
                    "type": ParameterType.FLOAT,
                    "min": -20.0,
                    "max": 20.0,
                    "step": 0.01,
                    "description": "모델에 대한 LoRA 강도",
                },
                "strength_clip": {
                    "type": ParameterType.FLOAT,
                    "min": -20.0,
                    "max": 20.0,
                    "step": 0.01,
                    "description": "CLIP에 대한 LoRA 강도",
                },
            },
        },
        "ControlNetLoader": {
            "function": "load_controlnet",
            "category": "loaders",
            "output_types": ["CONTROL_NET"],
            "inputs": {
                "control_net_name": {
                    "type": ParameterType.FILENAME,
                    "description": "ControlNet 모델 파일명",
                },
            },
        },
        "ControlNetApplyAdvanced": {
            "function": "apply_controlnet",
            "category": "conditioning",
            "output_types": ["CONDITIONING", "CONDITIONING"],
            "inputs": {
                "strength": {
                    "type": ParameterType.FLOAT,
                    "min": 0.0,
                    "max": 10.0,
                    "step": 0.01,
                    "description": "ControlNet 적용 강도",
                },
                "start_percent": {
                    "type": ParameterType.FLOAT,
                    "min": 0.0,
                    "max": 1.0,
                    "step": 0.001,
                    "description": "적용 시작 비율",
                },
                "end_percent": {
                    "type": ParameterType.FLOAT,
                    "min": 0.0,
                    "max": 1.0,
                    "step": 0.001,
                    "description": "적용 종료 비율",
                },
            },
        },
        "CLIPSetLastLayer": {
            "function": "set_last_layer",
            "category": "conditioning",
            "output_types": ["CLIP"],
            "inputs": {
                "stop_at_clip_layer": {
                    "type": ParameterType.INTEGER,
                    "min": -24,
                    "max": -1,
                    "step": 1,
                    "description": "CLIP 레이어 중단 위치",
                },
            },
        },
        "VAELoader": {
            "function": "load_vae",
            "category": "loaders",
            "output_types": ["VAE"],
            "inputs": {
                "vae_name": {
                    "type": ParameterType.FILENAME,
                    "description": "VAE 모델 파일명",
                },
            },
        },
        "LatentUpscale": {
            "function": "upscale",
            "category": "latent",
            "output_types": ["LATENT"],
            "inputs": {
                "upscale_method": {
                    "type": ParameterType.CHOICE,
                    "choices": ["nearest-exact", "bilinear", "area", "bicubic", "bislerp"],
                    "description": "업스케일 보간 방법",
                },
                "width": {
                    "type": ParameterType.INTEGER,
                    "min": 0,
                    "max": 16384,
                    "step": 8,
                    "description": "업스케일 너비",
                },
                "height": {
                    "type": ParameterType.INTEGER,
                    "min": 0,
                    "max": 16384,
                    "step": 8,
                    "description": "업스케일 높이",
                },
                "crop": {
                    "type": ParameterType.CHOICE,
                    "choices": ["disabled", "center"],
                    "description": "크롭 방법",
                },
            },
        },
    }

    # 노드 class_type에서 import 경로 매핑
    # ComfyUI 기본 노드는 대부분 nodes 모듈에서 import
    NODE_IMPORT_MAP: dict[str, str] = {
        "KSampler": "nodes",
        "KSamplerAdvanced": "nodes",
        "CheckpointLoaderSimple": "nodes",
        "CLIPTextEncode": "nodes",
        "EmptyLatentImage": "nodes",
        "VAEDecode": "nodes",
        "VAEEncode": "nodes",
        "SaveImage": "nodes",
        "PreviewImage": "nodes",
        "LoadImage": "nodes",
        "LoraLoader": "nodes",
        "ControlNetLoader": "nodes",
        "ControlNetApplyAdvanced": "nodes",
        "CLIPSetLastLayer": "nodes",
        "VAELoader": "nodes",
        "LatentUpscale": "nodes",
    }

    def get_input_type(self, node_class: str, input_name: str) -> ParameterType | None:
        """노드/입력 조합에 대한 등록된 타입 반환"""
        node_info = self.KNOWN_NODES.get(node_class)
        if not node_info:
            return None
        input_info = node_info.get("inputs", {}).get(input_name)
        if not input_info:
            return None
        return input_info.get("type")

    def get_input_constraints(self, node_class: str, input_name: str) -> dict[str, Any]:
        """min/max/step/choices 등 제약 조건 반환"""
        node_info = self.KNOWN_NODES.get(node_class)
        if not node_info:
            return {}
        input_info = node_info.get("inputs", {}).get(input_name)
        if not input_info:
            return {}

        constraints: dict[str, Any] = {}
        for key in ("min", "max", "step", "choices"):
            if key in input_info:
                constraints[key] = input_info[key]
        return constraints

    def get_input_description(self, node_class: str, input_name: str) -> str:
        """입력 필드 설명 반환"""
        node_info = self.KNOWN_NODES.get(node_class)
        if not node_info:
            return ""
        input_info = node_info.get("inputs", {}).get(input_name)
        if not input_info:
            return ""
        return input_info.get("description", "")

    def get_function_name(self, node_class: str) -> str:
        """노드의 FUNCTION 이름 반환 (실행 시 호출할 메서드명)"""
        node_info = self.KNOWN_NODES.get(node_class)
        if not node_info:
            return "execute"
        return node_info.get("function", "execute")

    def get_output_types(self, node_class: str) -> list[str]:
        """노드의 출력 타입 목록 반환"""
        node_info = self.KNOWN_NODES.get(node_class)
        if not node_info:
            return []
        return node_info.get("output_types", [])

    def get_import_module(self, node_class: str) -> str:
        """노드 클래스의 import 모듈 경로 반환"""
        return self.NODE_IMPORT_MAP.get(node_class, "nodes")

    def is_known_node(self, node_class: str) -> bool:
        """알려진 노드인지 확인"""
        return node_class in self.KNOWN_NODES

    def get_node_category(self, node_class: str) -> str:
        """노드 카테고리 반환"""
        node_info = self.KNOWN_NODES.get(node_class)
        if not node_info:
            return "unknown"
        return node_info.get("category", "unknown")
