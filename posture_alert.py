#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Hệ thống cảnh báo tư thế ngồi sai
Sử dụng OpenCV + MediaPipe để phát hiện tư thế và cảnh báo bằng âm thanh
Phù hợp cho người khiếm thị và trẻ em
"""

import cv2
import mediapipe as mp
import numpy as np
import pygame
import time
import math
import json
import os
import pyttsx3
import threading
import tempfile
from gtts import gTTS
from PIL import Image, ImageDraw, ImageFont
from typing import Tuple, List, Optional

class TTSManager:
    """Quản lý Text-to-Speech cho cảnh báo bằng giọng AI tiếng Việt"""
    
    def __init__(self):
        """Khởi tạo TTS"""
        self.use_gtts = True  # Ưu tiên sử dụng gTTS cho tiếng Việt
        self.is_speaking = False
        self.speech_lock = threading.Lock()
        
        # Khởi tạo pygame mixer cho phát âm thanh
        try:
            pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
            print("✅ Pygame mixer đã khởi tạo thành công!")
        except Exception as e:
            print(f"❌ Lỗi khởi tạo pygame mixer: {e}")
        
        # Fallback: khởi tạo pyttsx3
        try:
            self.engine = pyttsx3.init()
            self.setup_voice()
            print("✅ TTS Engine đã khởi tạo thành công!")
        except Exception as e:
            print(f"⚠️ Lỗi khởi tạo pyttsx3: {e}")
            self.engine = None
        
        # Test giọng tiếng Việt với gTTS
        if self.use_gtts:
            print("🔊 Đang test giọng tiếng Việt với gTTS...")
            try:
                self.speak_gtts("Xin chào. Đây là hệ thống cảnh báo tư thế ngồi bằng tiếng Việt.")
                print("✅ Test giọng tiếng Việt thành công!")
            except Exception as e:
                print(f"⚠️ Test gTTS thất bại: {e}")
                print("🔄 Sẽ sử dụng pyttsx3 làm fallback")
                self.use_gtts = False
    
    def setup_voice(self):
        """Thiết lập giọng nói tiếng Việt"""
        if not self.engine:
            return
        
        try:
            # Lấy danh sách giọng có sẵn
            voices = self.engine.getProperty('voices')
            
            # Tìm giọng tiếng Việt hoặc giọng nữ tốt nhất
            vietnamese_voice = None
            female_voice = None
            zira_voice = None
            
            print("🔍 Đang tìm giọng tiếng Việt...")
            for voice in voices:
                voice_name = voice.name.lower()
                print(f"   - {voice.name}")
                
                # Ưu tiên giọng tiếng Việt
                if 'vietnamese' in voice_name or 'vi' in voice_name or 'viet' in voice_name:
                    vietnamese_voice = voice
                    print(f"✅ Tìm thấy giọng tiếng Việt: {voice.name}")
                    break
                # Giọng nữ Zira (thường phát âm tiếng Việt tốt)
                elif 'zira' in voice_name:
                    zira_voice = voice
                # Giọng nữ khác
                elif 'female' in voice_name or 'woman' in voice_name:
                    female_voice = voice
            
            # Chọn giọng tốt nhất (ưu tiên tiếng Việt, sau đó Zira, sau đó giọng nữ)
            selected_voice = vietnamese_voice or zira_voice or female_voice or voices[0] if voices else None
            
            if selected_voice:
                self.engine.setProperty('voice', selected_voice.id)
                print(f"🎤 Đã chọn giọng: {selected_voice.name}")
                
                # Thiết lập tốc độ chậm hơn để phát âm tiếng Việt rõ ràng
                self.engine.setProperty('rate', 120)  # Tốc độ nói chậm hơn
                self.engine.setProperty('volume', 0.9)  # Âm lượng cao hơn
                
                # Test phát âm tiếng Việt
                print("🔊 Đang test giọng tiếng Việt...")
                self.engine.say("Xin chào. Đây là hệ thống cảnh báo tư thế ngồi.")
                self.engine.runAndWait()
                print("✅ Test giọng thành công!")
            else:
                print("⚠️ Không tìm thấy giọng phù hợp")
            
        except Exception as e:
            print(f"⚠️ Không thể thiết lập giọng: {e}")
    
    def speak_async(self, text: str):
        """Phát giọng nói tiếng Việt bất đồng bộ"""
        def speak():
            try:
                with self.speech_lock:
                    if not self.is_speaking:
                        self.is_speaking = True
                        
                        # Ưu tiên sử dụng gTTS cho tiếng Việt
                        if self.use_gtts:
                            try:
                                self.speak_gtts(text)
                            except Exception as e:
                                print(f"⚠️ gTTS lỗi, chuyển sang pyttsx3: {e}")
                                self.speak_pyttsx3(text)
                        else:
                            self.speak_pyttsx3(text)
                        
                        self.is_speaking = False
            except Exception as e:
                print(f"❌ Lỗi phát giọng: {e}")
                self.is_speaking = False
        
        # Chạy trong thread riêng để không block UI
        thread = threading.Thread(target=speak, daemon=True)
        thread.start()
    
    def speak_gtts(self, text: str):
        """Phát giọng tiếng Việt bằng gTTS"""
        try:
            # Tạo file âm thanh tạm thời
            with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as tmp_file:
                temp_path = tmp_file.name
            
            # Tạo giọng nói tiếng Việt
            tts = gTTS(text=text, lang='vi', slow=False)
            tts.save(temp_path)
            
            # Phát âm thanh bằng pygame
            pygame.mixer.music.load(temp_path)
            pygame.mixer.music.play()
            
            # Chờ phát xong
            while pygame.mixer.music.get_busy():
                time.sleep(0.1)
            
            # Xóa file tạm
            try:
                os.unlink(temp_path)
            except:
                pass
                
        except Exception as e:
            print(f"❌ Lỗi gTTS: {e}")
            raise e
    
    def speak_pyttsx3(self, text: str):
        """Phát giọng bằng pyttsx3 (fallback)"""
        if self.engine:
            self.engine.say(text)
            self.engine.runAndWait()
    
    def speak_sync(self, text: str):
        """Phát giọng nói đồng bộ"""
        if not self.engine:
            return
        
        try:
            self.engine.say(text)
            self.engine.runAndWait()
        except Exception as e:
            print(f"❌ Lỗi phát giọng: {e}")
    
    def stop_speaking(self):
        """Dừng phát giọng"""
        try:
            # Dừng pygame mixer
            pygame.mixer.music.stop()
            
            # Dừng pyttsx3
            if self.engine:
                self.engine.stop()
            
            self.is_speaking = False
        except Exception as e:
            print(f"❌ Lỗi dừng giọng: {e}")

class PostureDetector:
    def __init__(self):
        """Khởi tạo detector tư thế"""
        # Khởi tạo MediaPipe
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            enable_segmentation=False,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        self.mp_drawing = mp.solutions.drawing_utils
        
        # Khởi tạo pygame cho âm thanh
        pygame.mixer.init()
        
        # Khởi tạo TTS Manager
        self.tts_manager = TTSManager()
        
        # Tải âm thanh cảnh báo
        try:
            # Tạo âm thanh cảnh báo đơn giản nếu không có file âm thanh
            self.alert_sound = self.create_beep_sound()
        except:
            self.alert_sound = None
        
        # Các ngưỡng để phát hiện tư thế sai (tăng ngưỡng để giảm cảnh báo sai)
        self.posture_thresholds = {
            'slouch_threshold': 0.25,  # Ngưỡng nghiêng người về phía trước (tăng từ 0.15)
            'lean_threshold': 0.15,     # Ngưỡng nghiêng sang trái/phải (tăng từ 0.1)
            'head_forward_threshold': 0.08,  # Ngưỡng đầu nghiêng về phía trước (tăng từ 0.05)
        }
        
        # Tải dữ liệu tư thế đã học
        self.learned_posture_data = self.load_learned_posture_data()
        if self.learned_posture_data:
            self.posture_thresholds = self.get_personalized_thresholds()
            print(f"✅ Đã tải tư thế cá nhân hóa cho: {self.learned_posture_data.get('user_name', 'Người dùng')}")
        
        # Biến theo dõi trạng thái
        self.last_alert_time = 0
        self.alert_cooldown = 8  # Thời gian chờ giữa các cảnh báo (tăng từ 3 lên 8 giây)
        self.bad_posture_count = 0
        self.good_posture_count = 0
        
    def create_beep_sound(self):
        """Tạo âm thanh beep đơn giản"""
        # Tạo âm thanh beep 440Hz trong 0.5 giây
        sample_rate = 22050
        duration = 0.5
        frequency = 440
        
        frames = int(duration * sample_rate)
        arr = np.zeros((frames, 2))
        
        for i in range(frames):
            arr[i][0] = np.sin(2 * np.pi * frequency * i / sample_rate) * 0.3
            arr[i][1] = arr[i][0]
        
        sound = pygame.sndarray.make_sound((arr * 32767).astype(np.int16))
        return sound
    
    def calculate_angle(self, point1: Tuple[float, float], 
                       point2: Tuple[float, float], 
                       point3: Tuple[float, float]) -> float:
        """Tính góc giữa 3 điểm"""
        # Chuyển đổi sang numpy arrays
        p1 = np.array(point1)
        p2 = np.array(point2)
        p3 = np.array(point3)
        
        # Tính vector
        v1 = p1 - p2
        v2 = p3 - p2
        
        # Tính góc
        cos_angle = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))
        cos_angle = np.clip(cos_angle, -1.0, 1.0)
        angle = np.arccos(cos_angle)
        
        return np.degrees(angle)
    
    def load_learned_posture_data(self) -> dict:
        """Tải dữ liệu tư thế đã học"""
        data_file = "posture_data.json"
        if os.path.exists(data_file):
            try:
                with open(data_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                return data
            except Exception as e:
                print(f"❌ Lỗi tải dữ liệu tư thế đã học: {e}")
        return {}
    
    def get_personalized_thresholds(self) -> dict:
        """Lấy ngưỡng cá nhân hóa dựa trên tư thế đã học"""
        if not self.learned_posture_data.get('average_posture'):
            return self.posture_thresholds
        
        avg = self.learned_posture_data['average_posture']
        
        # Tính ngưỡng dựa trên tư thế đã học
        personalized_thresholds = {}
        
        # Ngưỡng nghiêng người về phía trước
        if 'nose_shoulder_distance' in avg and 'shoulder_hip_distance' in avg:
            ratio = avg['nose_shoulder_distance'] / avg['shoulder_hip_distance']
            personalized_thresholds['slouch_threshold'] = max(0.1, ratio * 1.5)
        
        # Ngưỡng nghiêng sang trái/phải
        if 'shoulder_balance' in avg:
            personalized_thresholds['lean_threshold'] = max(0.05, avg['shoulder_balance'] * 2)
        
        # Ngưỡng đầu nghiêng về phía trước
        if 'head_forward' in avg:
            personalized_thresholds['head_forward_threshold'] = max(0.03, avg['head_forward'] * 1.5)
        
        return personalized_thresholds
    
    def draw_vietnamese_text(self, frame, text, position, font_size=24, color=(0, 255, 0)):
        """Vẽ text tiếng Việt lên frame bằng PIL"""
        try:
            # Chuyển đổi frame OpenCV sang PIL
            frame_pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(frame_pil)
            
            # Tìm font hỗ trợ tiếng Việt (thêm vài font phổ biến Windows)
            font_paths = [
                "C:/Windows/Fonts/ARIALUNI.TTF",
                "C:/Windows/Fonts/arial.ttf",
                "C:/Windows/Fonts/segoeui.ttf",
                "C:/Windows/Fonts/tahoma.ttf",
                "C:/Windows/Fonts/verdana.ttf",
                "C:/Windows/Fonts/calibri.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            ]
            
            font = None
            for font_path in font_paths:
                if os.path.exists(font_path):
                    try:
                        font = ImageFont.truetype(font_path, font_size)
                        break
                    except:
                        continue
            
            if font is None:
                # Fallback font
                font = ImageFont.load_default()
            
            # Convert color from BGR (used by OpenCV) to RGB for PIL if needed
            try:
                if isinstance(color, (tuple, list)) and len(color) >= 3:
                    rgb_color = (int(color[2]), int(color[1]), int(color[0]))
                else:
                    rgb_color = color
            except Exception:
                rgb_color = color

            # Vẽ text (dùng fill RGB)
            draw.text(position, str(text), font=font, fill=rgb_color)
            
            # Chuyển đổi lại sang OpenCV
            frame_cv = cv2.cvtColor(np.array(frame_pil), cv2.COLOR_RGB2BGR)
            return frame_cv
            
        except Exception as e:
            print(f"Lỗi vẽ text tiếng Việt: {e}")
            # Fallback: vẽ text tiếng Anh
            cv2.putText(frame, "Posture Alert", position, cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
            return frame
    
    def calculate_distance(self, point1: Tuple[float, float], 
                          point2: Tuple[float, float]) -> float:
        """Tính khoảng cách giữa 2 điểm"""
        return math.sqrt((point1[0] - point2[0])**2 + (point1[1] - point2[1])**2)
    
    def detect_posture(self, landmarks) -> dict:
        """Phát hiện tư thế dựa trên landmarks"""
        if not landmarks:
            return {'status': 'no_person', 'issues': []}
        
        issues = []
        
        try:
            # Lấy các điểm quan trọng
            nose = landmarks.landmark[self.mp_pose.PoseLandmark.NOSE]
            left_shoulder = landmarks.landmark[self.mp_pose.PoseLandmark.LEFT_SHOULDER]
            right_shoulder = landmarks.landmark[self.mp_pose.PoseLandmark.RIGHT_SHOULDER]
            left_hip = landmarks.landmark[self.mp_pose.PoseLandmark.LEFT_HIP]
            right_hip = landmarks.landmark[self.mp_pose.PoseLandmark.RIGHT_HIP]
            left_ear = landmarks.landmark[self.mp_pose.PoseLandmark.LEFT_EAR]
            right_ear = landmarks.landmark[self.mp_pose.PoseLandmark.RIGHT_EAR]
            
            # Tính điểm trung tâm
            shoulder_center = ((left_shoulder.x + right_shoulder.x) / 2, 
                             (left_shoulder.x + right_shoulder.y) / 2)
            hip_center = ((left_hip.x + right_hip.x) / 2, 
                         (left_hip.y + right_hip.y) / 2)
            ear_center = ((left_ear.x + right_ear.x) / 2, 
                         (left_ear.y + right_ear.y) / 2)
            
            # 1. Kiểm tra tư thế nghiêng về phía trước (slouching)
            shoulder_hip_distance = self.calculate_distance(shoulder_center, hip_center)
            nose_shoulder_distance = self.calculate_distance(
                (nose.x, nose.y), shoulder_center
            )
            
            if nose_shoulder_distance > shoulder_hip_distance * self.posture_thresholds['slouch_threshold']:
                issues.append('slouching')
            
            # 2. Kiểm tra nghiêng sang trái/phải
            shoulder_balance = abs(left_shoulder.y - right_shoulder.y)
            if shoulder_balance > self.posture_thresholds['lean_threshold']:
                if left_shoulder.y > right_shoulder.y:
                    issues.append('leaning_left')
                else:
                    issues.append('leaning_right')
            
            # 3. Kiểm tra đầu nghiêng về phía trước
            head_forward = abs(nose.y - ear_center[1])
            if head_forward > self.posture_thresholds['head_forward_threshold']:
                issues.append('head_forward')
            
            # 4. Kiểm tra vai không cân bằng
            shoulder_height_diff = abs(left_shoulder.y - right_shoulder.y)
            if shoulder_height_diff > 0.05:
                issues.append('uneven_shoulders')
            
            # Xác định trạng thái tổng thể
            if len(issues) == 0:
                status = 'good'
            elif len(issues) <= 2:
                status = 'fair'
            else:
                status = 'poor'
                
        except Exception as e:
            print(f"Lỗi trong phát hiện tư thế: {e}")
            return {'status': 'error', 'issues': []}
        
        return {
            'status': status,
            'issues': issues,
            'landmarks': landmarks
        }
    
    def play_alert(self, posture_result: dict = None):
        """Phát âm thanh cảnh báo bằng giọng AI"""
        current_time = time.time()
        
        # Kiểm tra cooldown
        if current_time - self.last_alert_time < self.alert_cooldown:
            return
        
        try:
            # Tạo thông báo bằng giọng AI tiếng Việt
            if posture_result and posture_result.get('issues'):
                issues = posture_result['issues']
                messages = {
                    'slouching': 'Vui lòng ngồi thẳng lưng, tựa vào ghế',
                    'leaning_left': 'Bạn đang nghiêng người sang trái, hãy ngồi thẳng',
                    'leaning_right': 'Bạn đang nghiêng người sang phải, hãy ngồi thẳng', 
                    'head_forward': 'Đầu bạn đang cúi về phía trước, hãy ngẩng đầu lên',
                    'uneven_shoulders': 'Vai bạn không cân bằng, hãy chỉnh lại cho thẳng'
                }
                
                issue_messages = [messages.get(issue, issue) for issue in issues]
                
                # Tạo câu cảnh báo tự nhiên hơn
                if len(issue_messages) == 1:
                    alert_text = f"Chú ý! {issue_messages[0]}."
                else:
                    alert_text = f"Chú ý! {' và '.join(issue_messages)}."
            else:
                alert_text = "Chú ý! Tư thế ngồi của bạn chưa đúng. Hãy ngồi thẳng lưng và tựa vào ghế."
            
            # Phát giọng AI cảnh báo
            if self.tts_manager:
                self.tts_manager.speak_async(alert_text)
            
            # Phát âm thanh beep kèm theo
            if self.alert_sound:
                self.alert_sound.play()
            
            print(f"🔔 CẢNH BÁO: {alert_text}")
            
        except Exception as e:
            print(f"Lỗi phát cảnh báo: {e}")
        
        self.last_alert_time = current_time
    
    def get_posture_message(self, posture_result: dict) -> str:
        """Tạo thông báo về tư thế"""
        if posture_result['status'] == 'no_person':
            return "Không phát hiện người"
        elif posture_result['status'] == 'error':
            return "Lỗi phát hiện"
        
        issues = posture_result['issues']
        if not issues:
            return "✅ Tư thế tốt!"
        
        messages = {
            'slouching': 'Ngồi thẳng lưng, tựa ghế',
            'leaning_left': 'Nghiêng sang trái',
            'leaning_right': 'Nghiêng sang phải', 
            'head_forward': 'Đầu cúi về phía trước',
            'uneven_shoulders': 'Vai không cân bằng'
        }
        
        issue_messages = [messages.get(issue, issue) for issue in issues]
        return f"⚠️ Điều chỉnh: {', '.join(issue_messages)}"
    
    def process_frame(self, frame):
        """Xử lý một frame video"""
        # Chuyển đổi BGR sang RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Phát hiện pose
        results = self.pose.process(rgb_frame)
        
        # Vẽ landmarks
        if results.pose_landmarks:
            self.mp_drawing.draw_landmarks(
                frame, results.pose_landmarks, self.mp_pose.POSE_CONNECTIONS
            )
        
        # Phát hiện tư thế
        posture_result = self.detect_posture(results.pose_landmarks)
        
        # Cập nhật bộ đếm
        if posture_result['status'] == 'good':
            self.good_posture_count += 1
            self.bad_posture_count = max(0, self.bad_posture_count - 1)
        elif posture_result['status'] in ['fair', 'poor']:
            self.bad_posture_count += 1
            self.good_posture_count = max(0, self.good_posture_count - 1)
        
        # Phát cảnh báo nếu cần (chỉ khi tư thế thực sự sai)
        if posture_result['status'] == 'poor' and self.bad_posture_count > 15:
            self.play_alert(posture_result)
            self.bad_posture_count = 0  # Reset counter sau khi cảnh báo
        elif posture_result['status'] == 'fair' and self.bad_posture_count > 25:
            self.play_alert(posture_result)
            self.bad_posture_count = 0  # Reset counter sau khi cảnh báo
        
        return frame, posture_result

def main():
    """Hàm chính"""
    print("🚀 Khởi động hệ thống cảnh báo tư thế ngồi...")
    print("Nhấn 'q' để thoát, 'r' để reset bộ đếm, 'l' để học tư thế mới")
    
    # Khởi tạo detector
    detector = PostureDetector()
    
    # Khởi tạo camera
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("❌ Không thể mở camera!")
        return
    
    # Thiết lập độ phân giải
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    print("✅ Camera đã sẵn sàng!")
    print("📋 Hướng dẫn:")
    print("   - Ngồi thẳng, vai cân bằng")
    print("   - Đầu giữ thẳng")
    print("   - Lưng tựa vào ghế")
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("❌ Không thể đọc frame từ camera!")
                break
            
            # Lật ngược camera để hiển thị đúng chiều
            frame = cv2.flip(frame, 1)
            
            # Xử lý frame
            processed_frame, posture_result = detector.process_frame(frame)
            
            # Hiển thị thông tin
            message = detector.get_posture_message(posture_result)
            
            # Vẽ thông tin tiếng Việt lên frame
            # Màu đỏ cho cảnh báo, xanh lá cho tư thế tốt
            text_color = (0, 0, 255) if posture_result['status'] in ['fair', 'poor'] else (0, 255, 0)
            processed_frame = detector.draw_vietnamese_text(processed_frame, message, (10, 30), 20, text_color)
            
            # Hiển thị trạng thái
            status_color = (0, 255, 0) if posture_result['status'] == 'good' else (0, 0, 255)
            status_text = f"Trạng thái: {posture_result['status']}"
            processed_frame = detector.draw_vietnamese_text(processed_frame, status_text, (10, 60), 18, status_color)
            
            # Hiển thị frame
            cv2.imshow('Posture Alert System', processed_frame)
            
            # Xử lý phím
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('r'):
                detector.bad_posture_count = 0
                detector.good_posture_count = 0
                print("🔄 Đã reset bộ đếm!")
            elif key == ord('l'):
                print("🎓 Chuyển sang chế độ học tư thế...")
                print("💡 Chạy: python posture_learning.py")
    
    except KeyboardInterrupt:
        print("\n⏹️ Dừng bởi người dùng")
    
    finally:
        # Giải phóng tài nguyên
        cap.release()
        cv2.destroyAllWindows()
        pygame.mixer.quit()
        
        # Dừng TTS nếu đang phát
        if detector.tts_manager:
            detector.tts_manager.stop_speaking()
        
        print("✅ Đã thoát chương trình!")

if __name__ == "__main__":
    main()
