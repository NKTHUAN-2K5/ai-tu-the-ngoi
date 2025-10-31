#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Chatbot AI (Gemini)
Chế độ 1: Hotword bằng tiếng Việt qua mic ("MỞ CHAT AI") + STT + TTS
Chế độ 2: Dòng lệnh văn bản (fallback nếu không có mic/STT)
"""

import os
import sys
from typing import Optional
import time
from dotenv import load_dotenv

from config import CHATBOT
from event_bus import EventBus, CHATBOT_REPLY_READY, CHATBOT_ACTIVE, CHATBOT_INACTIVE
from tts_manager import TTSManager
# ✅ CHỖ DÁN API KEY GEMINI TRỰC TIẾP (KHÔNG KHUYẾN NGHỊ COMMIT)
API_KEY_HARDCODE = "AIzaSyBgOpOtka5GrlbllLfqECXOHY65jNqQwp4"  # <-- DÁN KEY TẠI ĐÂY

# Load environment from .env (if present)
load_dotenv()

# Default model to a known-working model from your account
DEFAULT_GEMINI_MODEL = os.getenv("GEMINI_MODEL", "models/gemini-2.5-flash")


def load_gemini_client():
    """Initialize google.generativeai and pick a supported model.

    Returns (genai_module, selected_model_name) or (None, None) on failure.
    Selection priority for API key: GEMINI_API_KEY env -> CHATBOT.gemini_api_key -> API_KEY_HARDCODE.
    Selection priority for model: GEMINI_MODEL env -> DEFAULT_GEMINI_MODEL -> best-effort pick from list_models().
    """
    try:
        import google.generativeai as genai  # type: ignore

        api_key = os.getenv("GEMINI_API_KEY") or getattr(CHATBOT, "gemini_api_key", None) or API_KEY_HARDCODE
        if not api_key:
            print("❌ Không tìm thấy API key")
            return (None, None)

        print("🔄 Đang khởi tạo Gemini client...")
        genai.configure(api_key=api_key)

        # Try to discover models when available
        selected_model = None
        env_model = os.getenv("GEMINI_MODEL")
        try:
            if hasattr(genai, "list_models"):
                models = genai.list_models()
                names = []
                for m in models:
                    name = getattr(m, "name", None) or (m.get("name") if isinstance(m, dict) else None)
                    if name:
                        names.append(name)
                print(f"📋 Models available: {names}")

                # Prefer environment-specified model if present
                if env_model and env_model in names:
                    selected_model = env_model
                elif DEFAULT_GEMINI_MODEL in names:
                    selected_model = DEFAULT_GEMINI_MODEL
                else:
                    # pick first reasonable-looking model
                    for n in names:
                        if "gemini" in n.lower():
                            selected_model = n
                            break
        except Exception as e:
            print(f"⚠️ list_models() failed: {e}")

        # final fallbacks
        if not selected_model:
            selected_model = env_model or DEFAULT_GEMINI_MODEL

        print(f"🤖 Selected Gemini model: {selected_model}")

        # configure defaults (best-effort)
        try:
            genai.configure(generation_config={"temperature": 0.7, "top_p": 0.8, "top_k": 40})
        except Exception:
            pass

        return (genai, selected_model)
    except Exception as e:
        print(f"❌ Lỗi khởi tạo Gemini client: {e}")
        return (None, None)


class ChatbotAI:
    def __init__(self, bus: EventBus) -> None:
        self.bus = bus
        # load_gemini_client now returns (genai_module, selected_model_name)
        self.genai, self.genai_model = load_gemini_client()
        self.tts = TTSManager()
        # Ensure we greet the user with TTS only once (female voice preferred in TTSManager)
        self._has_greeted = False
        # STT (tùy chọn)
        try:
            import speech_recognition as sr  # type: ignore
            self._sr = sr
            self._recognizer = sr.Recognizer()
            mic_index_env = os.getenv("MIC_INDEX")
            if mic_index_env is not None and mic_index_env.isdigit():
                self._microphone = sr.Microphone(device_index=int(mic_index_env))
                print(f"🎙️ Sử dụng microphone index: {mic_index_env}")
            else:
                self._microphone = sr.Microphone()
            print("✅ STT đã sẵn sàng. Nói \"MỞ CHAT AI\" để kích hoạt.")
            if os.getenv("CHATBOT_LIST_MICS") == "1":
                print("📋 Danh sách microphone khả dụng:")
                for i, name in enumerate(sr.Microphone.list_microphone_names() or []):
                    print(f"   [{i}] {name}")
        except Exception:
            self._sr = None
            self._recognizer = None
            self._microphone = None

    def ask(self, prompt: str) -> str:
        # Nếu không có client thì trả về thông báo lỗi
        if not self.genai:
            reply = "❌ Chưa kết nối được Gemini API. Vui lòng kiểm tra API key và kết nối mạng."
            self.bus.publish(CHATBOT_REPLY_READY, reply)
            return reply

        genai = self.genai
        model_name = self.genai_model or os.getenv("GEMINI_MODEL") or DEFAULT_GEMINI_MODEL

        # Build a short context prompt (no markdown)
        from datetime import datetime
        now = datetime.now()
        context = (
            f"Bạn là VisionMin, một trợ lý AI thân thiện. Hôm nay là ngày {now.day}/{now.month}/{now.year}. "
            f"Trả lời ngắn gọn, rõ ràng, bằng tiếng Việt, không dùng markdown.\nNgười dùng: {prompt}\nVisionMin:"
        )

        last_exception = None

        # 1) Try GenerativeModel.generate_content (preferred)
        try:
            if hasattr(genai, "GenerativeModel"):
                try:
                    gm = genai.GenerativeModel(model_name)
                    if hasattr(gm, "generate_content"):
                        res = gm.generate_content(context)
                        # extract text
                        if hasattr(res, "text") and res.text:
                            reply = res.text.strip()
                        elif isinstance(res, str):
                            reply = res.strip()
                        else:
                            reply = None
                        if reply:
                            self.bus.publish(CHATBOT_REPLY_READY, reply)
                            return reply
                except Exception as e:
                    last_exception = e

            # 2) Try module-level functions
            for fn in ("generate_text", "generate", "predict", "text"):
                if hasattr(genai, fn):
                    func = getattr(genai, fn)
                    call_forms = [
                        {"model": model_name, "prompt": context},
                        {"model": model_name, "input": context},
                        {"prompt": context},
                        {"input": context},
                    ]
                    for args in call_forms:
                        try:
                            res = func(**args)
                            # normalize response
                            reply = None
                            if isinstance(res, str):
                                reply = res.strip()
                            elif hasattr(res, "text") and getattr(res, "text"):
                                reply = getattr(res, "text").strip()
                            elif isinstance(res, dict):
                                # try common shapes
                                if "candidates" in res and res["candidates"]:
                                    c0 = res["candidates"][0]
                                    if isinstance(c0, dict):
                                        reply = c0.get("content") or c0.get("text")
                                    elif isinstance(c0, str):
                                        reply = c0
                                if not reply and "output" in res:
                                    out = res["output"]
                                    if isinstance(out, list) and out:
                                        o0 = out[0]
                                        if isinstance(o0, dict):
                                            reply = o0.get("content") or o0.get("text")
                                        elif isinstance(o0, str):
                                            reply = o0
                                if not reply and "text" in res:
                                    reply = res.get("text")
                                if not reply and "result" in res:
                                    reply = str(res.get("result"))

                            if reply:
                                reply = reply.strip()
                                self.bus.publish(CHATBOT_REPLY_READY, reply)
                                return reply
                        except Exception as e:
                            last_exception = e
                            continue

        except Exception as e:
            last_exception = e

        err_msg = "Không thể tạo nội dung bằng Gemini (kiểm tra model/phiên bản thư viện)."
        if last_exception:
            err_msg += f" Chi tiết: {last_exception}"
        self.bus.publish(CHATBOT_REPLY_READY, err_msg)
        return err_msg

    def speak(self, text: str) -> None:
        """Speak a text reply using centralized TTS manager.

        We intentionally avoid using a non-existent speak_async helper. The
        centralized TTSManager exposes speak(text, block=...). Use non-blocking
        speak by default so the chatbot loop isn't blocked.
        """
        try:
            # non-blocking by default
            self.tts.speak(text, block=False)
        except Exception:
            # fallback to blocking speak if non-blocking failed
            try:
                self.tts.speak(text, block=True)
            except Exception:
                # Last-resort: ignore TTS errors (reply already published)
                pass

    # ===== Voice mode =====
    def _stt_once(self, timeout: float = 10.0, phrase_time_limit: float = 10.0) -> str:
        if not self._recognizer or not self._microphone:
            return ""
        try:
            with self._microphone as source:
                print("🎤 Điều chỉnh độ ồn môi trường...")
                self._recognizer.adjust_for_ambient_noise(source, duration=1.0)
                print("👂 Sẵn sàng nghe...")
                audio = self._recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
            
            text = self._recognizer.recognize_google(audio, language='vi-VN')
            return text.strip()
        except self._sr.WaitTimeoutError:
            print("⏰ Hết thời gian chờ. Vui lòng nói lại...")
            return ""
        except self._sr.UnknownValueError:
            print("❌ Không nhận dạng được giọng nói. Vui lòng nói rõ hơn...")
            return ""
        except Exception as e:
            print(f"❌ Lỗi: {str(e)}")
            return ""

    def run_voice_hotword(self) -> None:
        if not (self._recognizer and self._microphone):
            print("⚠️ Không tìm thấy micro. Vui lòng kiểm tra lại thiết bị micro của bạn.")
            return

        hotwords = [
            "mở chat ai", "mo chat ai", "mở chát ai", "mở chatbot",
            "mo chatbot", "visionmin mở chat", "mở chát", "mở chat",
            "mở ai", "hey vision", "bắt đầu", "start"
        ]
        print("🎤 Nói \"MỞ CHAT AI\" để kích hoạt. Nói \"thoát\" để kết thúc phiên.")
        try:
            while True:
                heard_raw = self._stt_once(timeout=7.0, phrase_time_limit=4.0)
                heard = heard_raw.lower()
                if heard_raw:
                    print(f"👂 Nghe: {heard_raw}")
                if not heard:
                    continue
                if any(hw in heard for hw in hotwords):
                    # signal other components (posture) that chat is active
                    try:
                        self.bus.publish(CHATBOT_ACTIVE, True)
                    except Exception:
                        pass
                    # Greet only once to avoid repeated greetings; TTSManager prefers female voice for fallback
                    try:
                        if not getattr(self, '_has_greeted', False):
                            # non-blocking greeting
                            self.tts.speak("VisionMin xin chào bạn", block=False)
                            self._has_greeted = True
                    except Exception:
                        pass
                    self._conversation_loop()
                    # conversation ended -> inform others
                    try:
                        self.bus.publish(CHATBOT_INACTIVE, True)
                    except Exception:
                        pass
                if heard in ("thoát", "ket thuc", "kết thúc", "tạm biệt"):
                    break
        except KeyboardInterrupt:
            pass

    def _conversation_loop(self) -> None:
        print("\n🎙️ Đang lắng nghe... (nói 'thoát' để kết thúc)")
        print("💡 Mẹo: Nói rõ ràng và chờ 1-2 giây sau khi nói xong")
        while True:
            print("\n👂 Đang lắng nghe...")
            text = self._stt_once()
            if not text:
                print("❌ Không nghe rõ. Vui lòng nói lại...")
                continue
            
            print("🗣️ Bạn nói:", text)
            
            if any(word in text.lower() for word in ["thoát", "kết thúc", "dừng", "tạm biệt"]):
                print("👋 Tạm biệt!")
                self.speak("Tạm biệt bạn!")
                break
                
            response = self.ask(text)
            if response:
                print("\n🤖 AI trả lời:", response)
                self.speak(response)
            
            print("\n(Nói câu tiếp theo hoặc 'thoát' để kết thúc)")


def main():
    bus = EventBus()

    def on_reply(text: str):
        print("🤖 Chatbot:", text)

    bus.subscribe(CHATBOT_REPLY_READY, on_reply)
    bot = ChatbotAI(bus)

    if not (os.getenv("GEMINI_API_KEY") or API_KEY_HARDCODE or CHATBOT.gemini_api_key):
        print("⚠️ Chưa có GEMINI_API_KEY. Vui lòng set biến môi trường hoặc dán key vào API_KEY_HARDCODE.")

    # Debug output: show which key/model will be used (masked)
    used_key = os.getenv("GEMINI_API_KEY") or CHATBOT.gemini_api_key or API_KEY_HARDCODE
    if used_key:
        try:
            print(f"🔑 GEMINI key in use: {used_key[:8]}...")
        except Exception:
            print("🔑 GEMINI key in use: (masked)")
    print(f"🧭 GEMINI model in use: {os.getenv('GEMINI_MODEL') or DEFAULT_GEMINI_MODEL}")

    bot.run_voice_hotword()


if __name__ == "__main__":
    main()