#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Cấu hình hệ thống VisionMin.AI (Posture/Fatigue/Chatbot)
"""

import os
from dataclasses import dataclass, field
from typing import Optional, List
import pathlib

# ------------------ CẤU HÌNH POSTURE ------------------
@dataclass(frozen=True)
class PostureConfig:
    slouch_threshold: float = 0.25
    lean_threshold: float = 0.15
    head_forward_threshold: float = 0.08
    alert_cooldown_seconds: int = 8

# ------------------ CẤU HÌNH FATIGUE ------------------
@dataclass(frozen=True)
class FatigueConfig:
    head_down_minutes_threshold: int = 5
    no_interaction_minutes_threshold: int = 5
    continuous_study_minutes_threshold: int = 50
    rest_suggestion_minutes_min: int = 2
    rest_suggestion_minutes_max: int = 5
    
    # Cấu hình phát hiện mệt mỏi qua giọng nói
    fatigue_phrases: List[str] = field(default_factory=lambda: [
        "haizz", "mệt quá", "tôi mệt quá", 
        "mệt rồi", "mệt thật", "mệt quá đi"
    ])
    voice_detect_cooldown_seconds: int = 30  # Thời gian chờ giữa các lần phát hiện

# ------------------ CẤU HÌNH CHATBOT ------------------
@dataclass(frozen=True)
class ChatbotConfig:
    # ✅ CHỖ DÁN API KEY GEMINI TRỰC TIẾP (KHÔNG KHUYẾN NGHỊ COMMIT)
    GEMINI_API_KEY_OVERRIDE: str = "AIzaSyBgOpOtka5GrlbllLfqECXOHY65jNqQwp4"  # <-- DÁN KEY TẠI ĐÂY

    gemini_api_key: str = ""
    tts_language: str = "vi"  # Ngôn ngữ cho Text-to-Speech

# ------------------ HÀM ĐỌC KEY ------------------
def _load_key_from_env_file() -> Optional[str]:
    """Đọc khóa từ file 'env' dạng GEMINI_API_KEY="..." nếu tồn tại."""
    try:
        env_path = pathlib.Path("env")
        if not env_path.exists():
            return None
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("GEMINI_API_KEY="):
                value = line.split("=", 1)[1].strip().strip('"')
                return value or None
    except Exception:
        return None
    return None

def _resolve_gemini_key(override: str) -> str:
    """Ưu tiên lấy key theo thứ tự: Biến môi trường > Override > File env."""
    return os.getenv("GEMINI_API_KEY") or override or (_load_key_from_env_file() or "")

# ------------------ KHỞI TẠO ------------------
POSTURE = PostureConfig()
FATIGUE = FatigueConfig()

_override = ChatbotConfig.GEMINI_API_KEY_OVERRIDE
CHATBOT = ChatbotConfig(
    GEMINI_API_KEY_OVERRIDE=_override,
    gemini_api_key=_resolve_gemini_key(_override),
)