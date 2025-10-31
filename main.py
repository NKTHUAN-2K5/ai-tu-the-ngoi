#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Main runner that starts posture monitoring, fatigue detector and chatbot AI together.
Run this to have synchronized features: camera posture alert GUI, fatigue checks, and voice/text chatbot.
"""

import threading
import time
import sys

from event_bus import EventBus, CHATBOT_REPLY_READY, FATIGUE_DETECTED, CHATBOT_ACTIVE, CHATBOT_INACTIVE
import os
import cv2
import mediapipe as mp
import numpy as np
import pygame

# Optional camera test integration: set SKIP_CAMERA_TEST=1 to skip
def _maybe_run_camera_test():
    try:
        if os.getenv('SKIP_CAMERA_TEST', '0') == '1':
            print("⏭️ Bỏ qua kiểm tra camera theo biến môi trường SKIP_CAMERA_TEST=1")
            return True
        print("🔎 Kiểm tra camera trước khi khởi động hệ thống...")
        ok = test_camera()
        if not ok:
            print("⚠️ Kiểm tra camera không thành công. Bạn có thể tiếp tục nhưng một số tính năng cần camera có thể không hoạt động.")
        return ok
    except Exception as e:
        print(f"⚠️ Không thể chạy test_camera: {e}")
        return False


def test_camera():
    """Kiểm tra camera (đã ghép từ test_camera.py)"""
    print("🔍 Kiểm tra camera...")
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Không thể mở camera!")
        print("💡 Thử các giải pháp sau:")
        print("   1. Kiểm tra camera có được kết nối không")
        print("   2. Đảm bảo không có ứng dụng khác đang sử dụng camera")
        print("   3. Thử thay đổi chỉ số camera (0, 1, 2...)")
        return False

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)

    print(f"✅ Camera hoạt động tốt!")
    print(f"   📐 Độ phân giải: {width}x{height}")
    print(f"   🎬 FPS: {fps}")

    ret, frame = cap.read()
    if ret:
        print("✅ Có thể đọc frame từ camera")
    else:
        print("❌ Không thể đọc frame từ camera")
        cap.release()
        return False

    cap.release()
    return True


def test_mediapipe():
    """Kiểm tra MediaPipe (đã ghép từ test_camera.py)"""
    print("\n🔍 Kiểm tra MediaPipe...")
    try:
        mp_pose = mp.solutions.pose
        pose = mp_pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )

        print("✅ MediaPipe khởi tạo thành công!")

        test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        rgb_frame = cv2.cvtColor(test_frame, cv2.COLOR_BGR2RGB)
        results = pose.process(rgb_frame)

        print("✅ MediaPipe xử lý frame thành công!")
        return True
    except Exception as e:
        print(f"❌ Lỗi MediaPipe: {e}")
        return False


def test_pygame():
    """Kiểm tra pygame (đã ghép từ test_camera.py)"""
    print("\n🔍 Kiểm tra pygame...")
    try:
        pygame.mixer.init()
        sample_rate = 22050
        duration = 0.1
        frequency = 440

        frames = int(duration * sample_rate)
        arr = np.zeros((frames, 2))
        for i in range(frames):
            arr[i][0] = np.sin(2 * np.pi * frequency * i / sample_rate) * 0.1
            arr[i][1] = arr[i][0]

        sound = pygame.sndarray.make_sound((arr * 32767).astype(np.int16))
        sound.play()

        print("✅ Pygame hoạt động tốt!")
        print("🔊 Đã phát âm thanh test")

        pygame.mixer.quit()
        return True
    except Exception as e:
        print(f"❌ Lỗi pygame: {e}")
        return False


def start_posture_alert(bus=None):
    try:
        import posture_alert
        # if posture_alert.main accepts a bus, pass it; otherwise call without
        try:
            posture_alert.main(bus)
        except TypeError:
            posture_alert.main()
    except Exception as e:
        print("❌ Lỗi khi khởi chạy posture_alert:", e)


def start_chatbot(bus: EventBus):
    try:
        from chatbot_ai import ChatbotAI
        bot = ChatbotAI(bus)
        # If microphone is available, run hotword voice loop. Otherwise fall back to
        # a simple console text-chat loop so the user can still interact.
        if getattr(bot, '_microphone', None) and getattr(bot, '_recognizer', None):
            bot.run_voice_hotword()
        else:
            print("⚠️ Không tìm thấy micro — sử dụng chế độ chat văn bản (gõ 'thoát' để dừng)")
            # signal chat active
            try:
                bus.publish(CHATBOT_ACTIVE, True)
            except Exception:
                pass
            try:
                while True:
                    try:
                        text = input("Bạn: ").strip()
                    except EOFError:
                        break
                    if not text:
                        continue
                    if text.lower() in ('thoát', 'exit', 'quit'):
                        break
                    reply = bot.ask(text)
                    print("🤖 AI:", reply)
            finally:
                try:
                    bus.publish(CHATBOT_INACTIVE, True)
                except Exception:
                    pass
    except Exception as e:
        print("❌ Lỗi khi khởi chạy ChatbotAI:", e)


def start_fatigue_loop(bus: EventBus):
    try:
        from fatigue_ai import FatigueAI
        ai = FatigueAI(bus)
        print("🤖 Fatigue AI background loop started")
        while True:
            ai.tick()
            time.sleep(1.0)
    except Exception as e:
        print("❌ Lỗi trong FatigueAI loop:", e)


def main():
    print("🚀 Khởi động hệ thống VisionMin: Posture + Fatigue + Chatbot")
    bus = EventBus()

    # Run camera test unless explicitly skipped
    _maybe_run_camera_test()

    # Subscribe to events for logging
    def on_chat(reply: str):
        print("🤖 CHATBOT:", reply)

    def on_fatigue(payload: dict):
        print("🟡 FATIGUE_DETECTED:", payload)

    bus.subscribe(CHATBOT_REPLY_READY, on_chat)
    bus.subscribe(FATIGUE_DETECTED, on_fatigue)

    # Start posture alert in a separate thread (it will open camera/window)
    t_posture = threading.Thread(target=start_posture_alert, args=(bus,), daemon=True)
    t_posture.start()

    # Start fatigue checker thread
    t_fatigue = threading.Thread(target=start_fatigue_loop, args=(bus,), daemon=True)
    t_fatigue.start()

    # Start chatbot in main thread (it blocks waiting for hotword); run it in a separate thread instead
    t_chat = threading.Thread(target=start_chatbot, args=(bus,), daemon=True)
    t_chat.start()

    try:
        # Keep main thread alive while background threads run
        while True:
            time.sleep(1.0)
    except KeyboardInterrupt:
        print("\n⏹️ Dừng hệ thống")
        sys.exit(0)


if __name__ == "__main__":
    main()
