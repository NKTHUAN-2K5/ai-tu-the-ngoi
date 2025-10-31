#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script kiểm tra camera và MediaPipe
Chạy script này trước để đảm bảo camera hoạt động tốt
"""

import cv2
import mediapipe as mp
import numpy as np

def test_camera():
    """Kiểm tra camera"""
    print("🔍 Kiểm tra camera...")
    
    # Thử mở camera
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("❌ Không thể mở camera!")
        print("💡 Thử các giải pháp sau:")
        print("   1. Kiểm tra camera có được kết nối không")
        print("   2. Đảm bảo không có ứng dụng khác đang sử dụng camera")
        print("   3. Thử thay đổi chỉ số camera (0, 1, 2...)")
        return False
    
    # Lấy thông tin camera
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    
    print(f"✅ Camera hoạt động tốt!")
    print(f"   📐 Độ phân giải: {width}x{height}")
    print(f"   🎬 FPS: {fps}")
    
    # Thử đọc một frame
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
    """Kiểm tra MediaPipe"""
    print("\n🔍 Kiểm tra MediaPipe...")
    
    try:
        # Khởi tạo MediaPipe
        mp_pose = mp.solutions.pose
        pose = mp_pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        
        print("✅ MediaPipe khởi tạo thành công!")
        
        # Tạo frame test đơn giản
        test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        
        # Xử lý frame test
        rgb_frame = cv2.cvtColor(test_frame, cv2.COLOR_BGR2RGB)
        results = pose.process(rgb_frame)
        
        print("✅ MediaPipe xử lý frame thành công!")
        
        return True
        
    except Exception as e:
        print(f"❌ Lỗi MediaPipe: {e}")
        return False

def test_pygame():
    """Kiểm tra pygame"""
    print("\n🔍 Kiểm tra pygame...")
    
    try:
        import pygame
        pygame.mixer.init()
        
        # Tạo âm thanh test đơn giản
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

def main():
    """Hàm chính kiểm tra"""
    print("🚀 Bắt đầu kiểm tra hệ thống...")
    print("=" * 50)
    
    # Kiểm tra camera
    camera_ok = test_camera()
    
    # Kiểm tra MediaPipe
    mediapipe_ok = test_mediapipe()
    
    # Kiểm tra pygame
    pygame_ok = test_pygame()
    
    print("\n" + "=" * 50)
    print("📊 KẾT QUẢ KIỂM TRA:")
    print(f"   📷 Camera: {'✅ OK' if camera_ok else '❌ LỖI'}")
    print(f"   🤖 MediaPipe: {'✅ OK' if mediapipe_ok else '❌ LỖI'}")
    print(f"   🔊 Pygame: {'✅ OK' if pygame_ok else '❌ LỖI'}")
    
    if camera_ok and mediapipe_ok and pygame_ok:
        print("\n🎉 Tất cả thành phần hoạt động tốt!")
        print("💡 Bạn có thể chạy posture_alert.py để bắt đầu sử dụng")
    else:
        print("\n⚠️ Có lỗi xảy ra. Vui lòng kiểm tra lại:")
        if not camera_ok:
            print("   - Kiểm tra kết nối camera")
        if not mediapipe_ok:
            print("   - Cài đặt lại MediaPipe: pip install mediapipe")
        if not pygame_ok:
            print("   - Cài đặt lại pygame: pip install pygame")

if __name__ == "__main__":
    main()
