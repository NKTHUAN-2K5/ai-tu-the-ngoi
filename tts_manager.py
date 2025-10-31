#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TTS Manager mới với hỗ trợ blocking và non-blocking
"""

import pygame
import time
import threading
import tempfile
from gtts import gTTS
import os
try:
    import pyttsx3
except Exception:
    pyttsx3 = None

class TTSManager:
    """Quản lý Text-to-Speech cho cảnh báo bằng giọng AI tiếng Việt"""
    
    def __init__(self):
        """Khởi tạo TTS"""
        self.use_gtts = True  # Ưu tiên sử dụng gTTS cho tiếng Việt
        self.is_speaking = False
        self.speech_lock = threading.Lock()
        
        # Khởi tạo pygame mixer cho phát âm thanh nếu chưa được khởi tạo
        if not pygame.mixer.get_init():
            try:
                pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
                print("✅ Pygame mixer đã khởi tạo thành công!")
            except Exception as e:
                print(f"❌ Lỗi khởi tạo pygame mixer: {e}")
        
        # Thêm các thuộc tính để tránh lặp lại
        self.last_spoken_text = None
        self.last_spoken_time = 0
        self.duplicate_suppression_seconds = 5
        
        # Do not auto-speak on init (avoids duplicate greetings).
        print("🔊 TTS Manager khởi tạo (gTTS primary).")

    def ensure_engine(self):
        """Lazy-init pyttsx3 engine and prefer a female/Unicode voice when available."""
        if not pyttsx3:
            return None
        if getattr(self, '_engine', None):
            return self._engine
        try:
            engine = pyttsx3.init()
            # try to pick a female or Unicode-capable voice
            voices = engine.getProperty('voices') or []
            selected = None
            for v in voices:
                name = (getattr(v, 'name', '') or '').lower()
                if 'female' in name or 'zira' in name or 'victoria' in name or 'anna' in name:
                    selected = v
                    break
            if not selected and voices:
                # fallback: prefer voices with vi or unicode in id/name
                for v in voices:
                    key = (getattr(v, 'id', '') + getattr(v, 'name', '')).lower()
                    if 'vi' in key or 'vietnam' in key or 'unicode' in key:
                        selected = v
                        break
            if selected:
                engine.setProperty('voice', selected.id)
            engine.setProperty('rate', 150)
            engine.setProperty('volume', 0.9)
            self._engine = engine
            return engine
        except Exception:
            self._engine = None
            return None

    def speak(self, text: str, block: bool = False):
        """Phát giọng nói với tùy chọn chờ hoàn thành"""
        if block:
            self._speak_internal(text)
        else:
            thread = threading.Thread(target=self._speak_internal, args=(text,))
            thread.daemon = True
            thread.start()

    def _speak_internal(self, text: str):
        """Xử lý phát âm nội bộ"""
        try:
            with self.speech_lock:
                # Kiểm tra trùng lặp
                now = time.time()
                if text == self.last_spoken_text and (now - self.last_spoken_time < self.duplicate_suppression_seconds):
                    return

                # Dừng phát âm hiện tại nếu có
                try:
                    pygame.mixer.music.stop()
                except:
                    pass

                # Lưu trạng thái
                self.last_spoken_text = text
                self.last_spoken_time = now
                self.is_speaking = True

                # Tạo và phát âm thanh (ghi file vào thư mục tạm riêng để tránh xung đột với Windows)
                temp_dir = os.path.join(tempfile.gettempdir(), "visionmin_tts")
                try:
                    os.makedirs(temp_dir, exist_ok=True)
                except Exception:
                    pass

                temp_filename = os.path.join(temp_dir, f"tts_{int(time.time()*1000)}.mp3")
                try:
                    # Tạo file audio
                    tts = gTTS(text=text, lang='vi', slow=False)
                    tts.save(temp_filename)

                    # Đợi file thực sự được ghi ra và có kích thước > 0
                    start_wait = time.time()
                    while (not os.path.exists(temp_filename) or os.path.getsize(temp_filename) == 0) and time.time() - start_wait < 6:
                        time.sleep(0.1)

                    if not os.path.exists(temp_filename) or os.path.getsize(temp_filename) == 0:
                        raise Exception(f"Không tạo được file âm thanh: {temp_filename}")

                    # Phát âm thanh
                    try:
                        pygame.mixer.music.load(temp_filename)
                        pygame.mixer.music.play()
                    except Exception as e:
                        raise Exception(f"Không thể phát file âm thanh: {e}")

                    # Nếu là blocking, đợi phát âm xong
                    while pygame.mixer.music.get_busy():
                        pygame.time.Clock().tick(10)
                except Exception as e:
                    # If gTTS/pygame playback fails, try local pyttsx3 fallback
                    engine = self.ensure_engine()
                    if engine:
                        try:
                            engine.say(text)
                            engine.runAndWait()
                        except Exception:
                            raise
                    else:
                        raise
                finally:
                    # Dọn dẹp file tạm
                    try:
                        if os.path.exists(temp_filename):
                            os.unlink(temp_filename)
                    except Exception:
                        pass
                            
        except Exception as e:
            print(f"❌ Lỗi phát âm: {e}")
        finally:
            self.is_speaking = False
    
    def stop_speaking(self):
        """Dừng mọi phát âm đang diễn ra (safely)."""
        try:
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass
        except Exception:
            pass

    # Compatibility helper for older code that called `speak_async`
    def speak_async(self, text: str):
        """Backward-compatible alias to non-blocking speak."""
        self.speak(text, block=False)