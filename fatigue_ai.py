#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fatigue AI (nhận diện mệt mỏi) - phiên bản cập nhật với phát hiện giọng nói
"""

import time
from dataclasses import dataclass
from typing import Optional
import threading
import speech_recognition as sr
from tts_manager import TTSManager
import random

from config import FATIGUE
from event_bus import EventBus, FATIGUE_DETECTED, CHATBOT_ACTIVE, CHATBOT_INACTIVE


@dataclass
class FatigueState:
    last_interaction_ts: float
    session_start_ts: float
    head_down_start_ts: Optional[float] = None
    last_voice_detect_ts: float = 0.0


class FatigueAI:
    def __init__(self, bus: EventBus) -> None:
        self.bus = bus
        now = time.time()
        self.state = FatigueState(
            last_interaction_ts=now,
            session_start_ts=now,
            head_down_start_ts=None,
            last_voice_detect_ts=now
        )
        
        # Khởi tạo speech recognition
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        self.tts = TTSManager()
        # Pause voice detection while chatbot is active to avoid microphone conflicts
        self.paused = False
        try:
            self.bus.subscribe(CHATBOT_ACTIVE, self._on_chat_active)
            self.bus.subscribe(CHATBOT_INACTIVE, self._on_chat_inactive)
        except Exception:
            # bus may be None in some standalone runs
            pass
        
        # Khởi động voice detection trong thread riêng
        self.voice_thread = threading.Thread(target=self._voice_detection_loop, daemon=True)
        self.voice_thread.start()

    def notify_interaction(self) -> None:
        self.state.last_interaction_ts = time.time()

    def notify_head_down(self, is_head_down: bool) -> None:
        if is_head_down and self.state.head_down_start_ts is None:
            self.state.head_down_start_ts = time.time()
        elif not is_head_down:
            self.state.head_down_start_ts = None

    def _on_chat_active(self, _payload) -> None:
        """Pause voice-based fatigue detection when chatbot is active."""
        print("🔕 Tạm dừng phát hiện giọng mệt mỏi (chat đang hoạt động)")
        self.paused = True

    def _on_chat_inactive(self, _payload) -> None:
        """Resume voice-based fatigue detection when chatbot is inactive."""
        print("🔔 Tiếp tục phát hiện giọng mệt mỏi (chat đã ngưng)")
        # reset ambient calibration when resuming
        try:
            with self.microphone as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=1.0)
        except Exception:
            pass
        self.paused = False
            
    def _voice_detection_loop(self) -> None:
        """Voice detection loop runs in a separate thread"""
        print("🎤 Đang khởi động phát hiện giọng nói mệt mỏi...")
        
        # Thiết lập các thông số cho recognizer
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.energy_threshold = 2000  # Điều chỉnh độ nhạy
        self.recognizer.pause_threshold = 0.5    # Giảm thời gian chờ giữa các từ
        
        print("👂 Đang lắng nghe biểu hiện mệt mỏi...")
        
        # Điều chỉnh độ ồn ban đầu
        with self.microphone as source:
            print("🎤 Điều chỉnh độ ồn môi trường...")
            self.recognizer.adjust_for_ambient_noise(source, duration=2.0)
            print("✅ Đã điều chỉnh xong, bắt đầu nghe...")
        
        while True:
            try:
                # If paused (chat active), skip listening to avoid mic contention
                if getattr(self, 'paused', False):
                    time.sleep(0.5)
                    continue

                # Check cooldown
                now = time.time()
                if now - self.state.last_voice_detect_ts < FATIGUE.voice_detect_cooldown_seconds:
                    time.sleep(0.5)
                    continue
                    
                with self.microphone as source:
                    print("👂 Đang lắng nghe...")
                    # Lắng nghe với timeout tăng để giảm lỗi timeout khi môi trường ồn
                    audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=6)
                
                try:
                    # Nhận dạng với thêm context để cải thiện độ chính xác
                    text = self.recognizer.recognize_google(
                        audio, 
                        language='vi-VN',
                        show_all=False  # Chỉ lấy kết quả tốt nhất
                    ).lower().strip()
                    
                    if text:
                        print(f"🎤 Nghe được: \"{text}\"")
                        
                        # Kiểm tra các cụm từ mệt mỏi
                        for phrase in FATIGUE.fatigue_phrases:
                            if phrase.lower() in text:
                                print(f"🔔 Phát hiện biểu hiện mệt mỏi: \"{text}\"")
                                print("💬 Đang chuẩn bị phản hồi động viên...")
                                self._emit_fatigue(reason="voice_fatigue", text=text)
                                self.state.last_voice_detect_ts = now
                                break
                            
                except sr.UnknownValueError:
                    pass  # Speech not understood
                except sr.RequestError:
                    pass  # API error
                    
            except Exception as e:
                print(f"⚠️ Lỗi phát hiện giọng nói: {e}")
                time.sleep(1.0)

    def tick(self) -> None:
        now = time.time()

        # Điều kiện 1: Không tương tác >= N phút
        minutes_no_interaction = (now - self.state.last_interaction_ts) / 60.0
        if minutes_no_interaction >= FATIGUE.no_interaction_minutes_threshold:
            self._emit_fatigue(reason="no_interaction")
            self.state.last_interaction_ts = now

        # Điều kiện 2: Cúi đầu/khom lưng kéo dài >= N phút
        if self.state.head_down_start_ts is not None:
            minutes_head_down = (now - self.state.head_down_start_ts) / 60.0
            if minutes_head_down >= FATIGUE.head_down_minutes_threshold:
                self._emit_fatigue(reason="head_down_long")
                self.state.head_down_start_ts = None

        # Điều kiện 3: Học liên tục >= M phút
        minutes_continuous = (now - self.state.session_start_ts) / 60.0
        if minutes_continuous >= FATIGUE.continuous_study_minutes_threshold:
            self._emit_fatigue(reason="long_session")
            self.state.session_start_ts = now

    def _emit_fatigue(self, reason: str, text: str = "") -> None:
        payload = {
            "reason": reason,
            "suggest_rest_min": FATIGUE.rest_suggestion_minutes_min,
            "suggest_rest_max": FATIGUE.rest_suggestion_minutes_max,
        }
        
        # Thêm thông tin về text được phát hiện nếu là voice_fatigue
        if reason == "voice_fatigue":
            payload["detected_text"] = text
            # Phát thông điệp động viên với các câu ngẫu nhiên
            responses = [
                "Em thấy bạn đang mệt. Nghỉ ngơi một chút nhé!",
                "Bạn nên nghỉ ngơi vài phút để lấy lại tinh thần.",
                "Hãy đứng dậy, vận động nhẹ và uống một ly nước nhé!",
                "Sức khỏe là quan trọng nhất. Hãy nghỉ ngơi để có thêm năng lượng!",
                "Nghỉ ngơi vài phút sẽ giúp bạn học tập hiệu quả hơn đấy!"
            ]
            encouragement = random.choice(responses)
            print(f"🗣️ AI động viên: {encouragement}")
            
            # Phát âm thông điệp động viên
            self.tts.speak(encouragement, block=True)  # Đợi phát âm xong
            
        self.bus.publish(FATIGUE_DETECTED, payload)


def main():
    bus = EventBus()

    def on_fatigue(payload):
        print("🟡 FATIGUE_DETECTED:", payload)
        if payload.get("reason") == "voice_fatigue":
            print(f"📢 Phát hiện giọng nói mệt mỏi: {payload.get('detected_text')}")

    bus.subscribe(FATIGUE_DETECTED, on_fatigue)
    ai = FatigueAI(bus)

    print("🤖 Fatigue AI đang chạy (nhấn Ctrl+C để thoát)...")
    print("👂 Đang lắng nghe dấu hiệu mệt mỏi qua giọng nói...")
    try:
        while True:
            ai.tick()
            time.sleep(1.0)
    except KeyboardInterrupt:
        print("\n⏹️ Dừng Fatigue AI")


if __name__ == "__main__":
    main()


