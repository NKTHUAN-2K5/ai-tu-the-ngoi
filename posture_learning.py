#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Hệ thống học tư thế từ người dùng
Cho phép AI học tư thế chuẩn của bạn để cảnh báo chính xác hơn
"""

import cv2
import mediapipe as mp
import numpy as np
import json
import os
import time
from typing import Dict, List, Tuple
from posture_alert import PostureDetector

class PostureLearning:
    def __init__(self):
        """Khởi tạo hệ thống học tư thế"""
        self.detector = PostureDetector()
        self.data_file = "posture_data.json"
        self.posture_data = self.load_posture_data()
        
        # Trạng thái học
        self.learning_mode = False
        self.sample_count = 0
        self.max_samples = 30  # Số mẫu để học
        self.samples = []
        
        print("🧠 Hệ thống học tư thế đã sẵn sàng!")
        
    def load_posture_data(self) -> Dict:
        """Tải dữ liệu tư thế đã học"""
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                print(f"✅ Đã tải {len(data.get('samples', []))} mẫu tư thế từ file")
                return data
            except Exception as e:
                print(f"❌ Lỗi tải dữ liệu: {e}")
        
        return {
            'samples': [],
            'user_name': '',
            'learned_date': '',
            'average_posture': {}
        }
    
    def save_posture_data(self):
        """Lưu dữ liệu tư thế đã học"""
        try:
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(self.posture_data, f, ensure_ascii=False, indent=2)
            print(f"✅ Đã lưu {len(self.posture_data['samples'])} mẫu tư thế")
        except Exception as e:
            print(f"❌ Lỗi lưu dữ liệu: {e}")
    
    def extract_posture_features(self, landmarks) -> Dict:
        """Trích xuất đặc trưng tư thế từ landmarks"""
        if not landmarks:
            return {}
        
        try:
            # Lấy các điểm quan trọng
            nose = landmarks.landmark[self.detector.mp_pose.PoseLandmark.NOSE]
            left_shoulder = landmarks.landmark[self.detector.mp_pose.PoseLandmark.LEFT_SHOULDER]
            right_shoulder = landmarks.landmark[self.detector.mp_pose.PoseLandmark.RIGHT_SHOULDER]
            left_hip = landmarks.landmark[self.detector.mp_pose.PoseLandmark.LEFT_HIP]
            right_hip = landmarks.landmark[self.detector.mp_pose.PoseLandmark.RIGHT_HIP]
            left_ear = landmarks.landmark[self.detector.mp_pose.PoseLandmark.LEFT_EAR]
            right_ear = landmarks.landmark[self.detector.mp_pose.PoseLandmark.RIGHT_EAR]
            
            # Tính các đặc trưng
            features = {
                'nose_position': {'x': nose.x, 'y': nose.y},
                'shoulder_center': {
                    'x': (left_shoulder.x + right_shoulder.x) / 2,
                    'y': (left_shoulder.y + right_shoulder.y) / 2
                },
                'hip_center': {
                    'x': (left_hip.x + right_hip.x) / 2,
                    'y': (left_hip.y + right_hip.y) / 2
                },
                'ear_center': {
                    'x': (left_ear.x + right_ear.x) / 2,
                    'y': (left_ear.y + right_ear.y) / 2
                },
                'shoulder_balance': abs(left_shoulder.y - right_shoulder.y),
                'hip_balance': abs(left_hip.y - right_hip.y),
                'head_forward': abs(nose.y - ((left_ear.y + right_ear.y) / 2)),
                'shoulder_hip_distance': self.detector.calculate_distance(
                    ((left_shoulder.x + right_shoulder.x) / 2, (left_shoulder.y + right_shoulder.y) / 2),
                    ((left_hip.x + right_hip.x) / 2, (left_hip.y + right_hip.y) / 2)
                ),
                'nose_shoulder_distance': self.detector.calculate_distance(
                    (nose.x, nose.y),
                    ((left_shoulder.x + right_shoulder.x) / 2, (left_shoulder.y + right_shoulder.y) / 2)
                )
            }
            
            return features
            
        except Exception as e:
            print(f"❌ Lỗi trích xuất đặc trưng: {e}")
            return {}
    
    def start_learning(self, user_name: str = ""):
        """Bắt đầu quá trình học tư thế"""
        print(f"\n🎓 Bắt đầu học tư thế cho: {user_name or 'Người dùng'}")
        print("📋 Hướng dẫn:")
        print("   1. Ngồi ở tư thế CHUẨN mà bạn muốn AI học")
        print("   2. Giữ nguyên tư thế trong 30 giây")
        print("   3. Nhấn 's' để bắt đầu học")
        print("   4. Nhấn 'q' để thoát")
        
        self.learning_mode = True
        self.sample_count = 0
        self.samples = []
        self.posture_data['user_name'] = user_name
        self.posture_data['learned_date'] = time.strftime("%Y-%m-%d %H:%M:%S")
    
    def add_sample(self, landmarks):
        """Thêm mẫu tư thế để học"""
        if not self.learning_mode:
            return False
        
        features = self.extract_posture_features(landmarks)
        if features:
            self.samples.append(features)
            self.sample_count += 1
            
            print(f"📊 Đã học mẫu {self.sample_count}/{self.max_samples}")
            
            if self.sample_count >= self.max_samples:
                self.finish_learning()
                return True
        
        return False
    
    def finish_learning(self):
        """Hoàn thành quá trình học"""
        if not self.samples:
            print("❌ Không có mẫu nào để học!")
            return
        
        # Tính toán tư thế trung bình
        average_posture = self.calculate_average_posture()
        
        # Lưu dữ liệu
        self.posture_data['samples'] = self.samples
        self.posture_data['average_posture'] = average_posture
        
        self.save_posture_data()
        
        print(f"\n🎉 Hoàn thành học tư thế!")
        print(f"📊 Đã học {len(self.samples)} mẫu")
        print(f"📈 Tư thế trung bình đã được tính toán")
        print(f"💾 Dữ liệu đã được lưu vào {self.data_file}")
        
        self.learning_mode = False
    
    def calculate_average_posture(self) -> Dict:
        """Tính toán tư thế trung bình từ các mẫu"""
        if not self.samples:
            return {}
        
        # Khởi tạo dictionary để tính trung bình
        avg_features = {}
        
        # Tính trung bình cho từng đặc trưng
        for key in self.samples[0].keys():
            if isinstance(self.samples[0][key], dict):
                # Đối với dictionary (position)
                avg_features[key] = {}
                for sub_key in self.samples[0][key].keys():
                    values = [sample[key][sub_key] for sample in self.samples]
                    avg_features[key][sub_key] = sum(values) / len(values)
            else:
                # Đối với số
                values = [sample[key] for sample in self.samples]
                avg_features[key] = sum(values) / len(values)
        
        return avg_features
    
    def get_personalized_thresholds(self) -> Dict:
        """Lấy ngưỡng cá nhân hóa dựa trên tư thế đã học"""
        if not self.posture_data.get('average_posture'):
            return self.detector.posture_thresholds
        
        avg = self.posture_data['average_posture']
        
        # Tính ngưỡng dựa trên độ lệch chuẩn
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
    
    def process_frame(self, frame):
        """Xử lý frame trong chế độ học"""
        # Chuyển đổi BGR sang RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Phát hiện pose
        results = self.detector.pose.process(rgb_frame)
        
        # Vẽ landmarks
        if results.pose_landmarks:
            self.detector.mp_drawing.draw_landmarks(
                frame, results.pose_landmarks, self.detector.mp_pose.POSE_CONNECTIONS
            )
        
        # Thêm mẫu nếu đang học
        if self.learning_mode:
            self.add_sample(results.pose_landmarks)
        
        return frame, results.pose_landmarks

def main():
    """Hàm chính cho chế độ học tư thế"""
    print("🧠 Hệ thống học tư thế AI")
    print("=" * 50)
    
    # Khởi tạo hệ thống học
    learner = PostureLearning()
    
    # Nhập tên người dùng
    user_name = input("👤 Nhập tên của bạn (hoặc Enter để bỏ qua): ").strip()
    
    # Khởi tạo camera
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("❌ Không thể mở camera!")
        return
    
    # Thiết lập độ phân giải
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    print("\n🎯 Hướng dẫn sử dụng:")
    print("   's' - Bắt đầu học tư thế")
    print("   'q' - Thoát chương trình")
    print("   'r' - Xem lại dữ liệu đã học")
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("❌ Không thể đọc frame từ camera!")
                break
            
            # Xử lý frame
            processed_frame, landmarks = learner.process_frame(frame)
            
            # Hiển thị trạng thái
            if learner.learning_mode:
                status_text = f"🎓 Đang học: {learner.sample_count}/{learner.max_samples}"
                color = (0, 255, 255)  # Vàng
            else:
                status_text = "⏸️ Chế độ chờ - Nhấn 's' để bắt đầu học"
                color = (0, 255, 0)  # Xanh lá
            
            cv2.putText(processed_frame, status_text, (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
            
            # Hiển thị hướng dẫn
            if learner.learning_mode:
                cv2.putText(processed_frame, "Giữ nguyên tư thế chuẩn!", (10, 60), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
            
            # Hiển thị frame
            cv2.imshow('Posture Learning System', processed_frame)
            
            # Xử lý phím
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('s') and not learner.learning_mode:
                learner.start_learning(user_name)
            elif key == ord('r'):
                if learner.posture_data.get('samples'):
                    print(f"\n📊 Dữ liệu đã học:")
                    print(f"   👤 Người dùng: {learner.posture_data.get('user_name', 'N/A')}")
                    print(f"   📅 Ngày học: {learner.posture_data.get('learned_date', 'N/A')}")
                    print(f"   📈 Số mẫu: {len(learner.posture_data['samples'])}")
                    
                    if learner.posture_data.get('average_posture'):
                        avg = learner.posture_data['average_posture']
                        print(f"   📏 Tư thế trung bình:")
                        print(f"      - Cân bằng vai: {avg.get('shoulder_balance', 0):.4f}")
                        print(f"      - Đầu nghiêng: {avg.get('head_forward', 0):.4f}")
                        print(f"      - Khoảng cách vai-hông: {avg.get('shoulder_hip_distance', 0):.4f}")
                else:
                    print("❌ Chưa có dữ liệu học nào!")
    
    except KeyboardInterrupt:
        print("\n⏹️ Dừng bởi người dùng")
    
    finally:
        # Giải phóng tài nguyên
        cap.release()
        cv2.destroyAllWindows()
        print("✅ Đã thoát chương trình học tư thế!")

if __name__ == "__main__":
    main()
