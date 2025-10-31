# 🚨 Hệ Thống Cảnh Báo Tư Thế Ngồi Sai

Hệ thống phát hiện tư thế ngồi sai và cảnh báo bằng âm thanh, đặc biệt hữu ích cho người khiếm thị và trẻ em. Sử dụng OpenCV và MediaPipe để phát hiện pose trong thời gian thực.

## ✨ Tính Năng

- 🔍 **Phát hiện tư thế trong thời gian thực** sử dụng MediaPipe
- 🔊 **Cảnh báo bằng âm thanh** khi phát hiện tư thế sai
- 📊 **Theo dõi liên tục** và chỉ cảnh báo khi tư thế sai kéo dài
- 🎯 **Phát hiện các vấn đề phổ biến**:
  - Ngồi nghiêng về phía trước (slouching)
  - Nghiêng sang trái/phải
  - Đầu nghiêng về phía trước
  - Vai không cân bằng
- 💻 **Tương thích** với laptop và Raspberry Pi có camera

## 🧩 Các module trong VisionMin.AI

| Module | Mục tiêu chính | Đầu vào (Input) | Cách nhận diện | Đầu ra (Output) | Ghi chú/Không làm |
|---|---|---|---|---|---|
| AI giám sát tư thế (Posture AI) | Nhận diện tư thế đúng/sai | Camera + landmarks (cổ, vai, lưng, hông) | MediaPipe/YOLOv8, góc cúi đầu, lệch vai, cong lưng | Cảnh báo tư thế: rung/âm thanh + nhật ký | Không đánh giá mệt mỏi hay động viên |
| AI nhận diện mệt mỏi (Fatigue AI) | Nhận biết mệt mỏi/giảm tập trung | Camera + hành vi + thời gian học | Cúi đầu/khom lưng kéo dài >5’, rời bàn/không tương tác >5’, học liên tục >50’ | Thông điệp động viên, nhắc nghỉ, gợi ý mini game tư duy, rung/LED nhịp nhẹ | Không cảnh báo sai tư thế cơ bản |
| AI Chatbot (Gemini AI) | Hỏi đáp học tập | Mic (STT) + text | STT → gửi Gemini → TTS tiếng Việt | Trả lời bằng giọng nói TTS | Không giám sát tư thế/mệt mỏi |

Nguyên tắc tránh trùng lặp:
- Posture AI: chỉ hình ảnh/landmarks → cảnh báo tư thế.
- Fatigue AI: hình ảnh + hành vi + thời gian → động viên/nhắc nghỉ/mini game.
- Chatbot AI: mic → STT → Gemini → TTS → trả lời học tập.

## 🛠️ Cài Đặt

### Yêu Cầu Hệ Thống
- Python 3.7+
- Camera (webcam hoặc USB camera)
- Hệ điều hành: Windows, macOS, Linux

### Cài Đặt Thư Viện

1. **Clone hoặc tải project**
```bash
git clone <repository-url>
cd posture-alert-system
```

2. **Tạo virtual environment (khuyến nghị)**
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

3. **Cài đặt dependencies**
```bash
pip install -r requirements.txt
```

### Biến môi trường (Gemini API key)

Đặt khoá trước khi chạy Chatbot AI:

- Windows PowerShell:
```bash
$env:GEMINI_API_KEY="<your_key>"
```
- macOS/Linux:
```bash
export GEMINI_API_KEY="<your_key>"
```

## 🚀 Sử Dụng

### 1. Kiểm Tra Hệ Thống
Chạy script kiểm tra trước khi sử dụng:
```bash
python test_camera.py
```

### 2. Chạy Hệ Thống Chính
```bash
python posture_alert.py
```

### 4. Chạy Fatigue AI (nhận diện mệt mỏi)
```bash
python fatigue_ai.py
```

### 5. Chạy Chatbot AI (Gemini, TTS tiếng Việt)
```bash
python chatbot_ai.py
```
Nói "MỞ CHAT AI" để kích hoạt. Sau lời chào, đặt câu hỏi bằng tiếng Việt qua mic. Nói "thoát" để kết thúc phiên.

### 3. Điều Khiển
- **`q`**: Thoát chương trình
- **`r`**: Reset bộ đếm cảnh báo

## 📋 Hướng Dẫn Tư Thế Đúng

### Tư Thế Ngồi Tốt:
- ✅ **Lưng thẳng**, tựa vào ghế
- ✅ **Vai cân bằng**, không nghiêng trái/phải
- ✅ **Đầu giữ thẳng**, không nghiêng về phía trước
- ✅ **Chân đặt trên sàn**, vuông góc với mặt đất
- ✅ **Khoảng cách mắt-màn hình** 50-70cm

### Tư Thế Cần Tránh:
- ❌ Ngồi nghiêng về phía trước
- ❌ Nghiêng sang một bên
- ❌ Đầu cúi xuống quá thấp
- ❌ Vai không cân bằng

## ⚙️ Cấu Hình

Bạn có thể điều chỉnh các ngưỡng phát hiện trong file `posture_alert.py`:

```python
self.posture_thresholds = {
    'slouch_threshold': 0.15,      # Ngưỡng nghiêng người về phía trước
    'lean_threshold': 0.1,         # Ngưỡng nghiêng sang trái/phải
    'head_forward_threshold': 0.05, # Ngưỡng đầu nghiêng về phía trước
}
```

### Các Tham Số Khác:
- `alert_cooldown`: Thời gian chờ giữa các cảnh báo (mặc định: 3 giây)
- `min_detection_confidence`: Độ tin cậy tối thiểu để phát hiện pose
- `min_tracking_confidence`: Độ tin cậy tối thiểu để theo dõi pose

## 🔧 Khắc Phục Sự Cố

### Camera Không Hoạt Động
```bash
# Kiểm tra camera có sẵn
python test_camera.py

# Thử thay đổi chỉ số camera trong code
cap = cv2.VideoCapture(1)  # Thay vì 0
```

### Lỗi MediaPipe
```bash
# Cài đặt lại MediaPipe
pip uninstall mediapipe
pip install mediapipe==0.10.7
```

### Lỗi Pygame
```bash
# Cài đặt lại pygame
pip uninstall pygame
pip install pygame==2.5.2
```

### Hiệu Suất Thấp
- Giảm độ phân giải camera
- Giảm `model_complexity` trong MediaPipe
- Tăng `min_detection_confidence`

## 📱 Sử Dụng Trên Raspberry Pi

### Cài Đặt Camera
```bash
# Kích hoạt camera
sudo raspi-config
# Chọn Interface Options > Camera > Enable

# Kiểm tra camera
raspistill -o test.jpg
```

### Tối Ưu Hiệu Suất
```python
# Trong posture_alert.py, thay đổi:
self.pose = self.mp_pose.Pose(
    static_image_mode=False,
    model_complexity=0,  # Giảm từ 1 xuống 0
    enable_segmentation=False,
    min_detection_confidence=0.8,  # Tăng từ 0.7
    min_tracking_confidence=0.6    # Tăng từ 0.5
)
```

## 🎯 Ứng Dụng Thực Tế

### Cho Người Khiếm Thị
- Cảnh báo bằng âm thanh khi tư thế sai
- Thông báo bằng giọng nói (có thể mở rộng)
- Hướng dẫn điều chỉnh tư thế

### Cho Trẻ Em
- Giáo dục tư thế ngồi đúng
- Tạo thói quen tốt từ nhỏ
- Giảm nguy cơ cong vẹo cột sống

### Cho Văn Phòng
- Nhắc nhở nhân viên giữ tư thế tốt
- Giảm đau lưng, cổ, vai
- Tăng năng suất làm việc

## 🔮 Mở Rộng Tương Lai

- [ ] **Thông báo bằng giọng nói** (Text-to-Speech)
- [ ] **Ghi nhận thống kê** tư thế theo thời gian
- [ ] **Cảnh báo qua email/SMS** cho phụ huynh
- [ ] **Tích hợp IoT** với đèn LED cảnh báo
- [ ] **Mobile app** để theo dõi từ xa
- [ ] **Machine Learning** để cá nhân hóa ngưỡng phát hiện
 - [ ] **STT tiếng Việt** để kích hoạt Chatbot bằng giọng nói

## 📄 Giấy Phép

Dự án này được phát hành dưới giấy phép MIT. Xem file `LICENSE` để biết thêm chi tiết.

## 🤝 Đóng Góp

Mọi đóng góp đều được chào đón! Vui lòng:
1. Fork project
2. Tạo feature branch
3. Commit changes
4. Push to branch
5. Tạo Pull Request

## 📞 Hỗ Trợ

Nếu gặp vấn đề, vui lòng:
- Tạo issue trên GitHub
- Kiểm tra phần Khắc Phục Sự Cố
- Chạy `test_camera.py` để kiểm tra hệ thống

---

**Lưu ý**: Hệ thống này chỉ mang tính chất hỗ trợ và không thay thế cho việc tư vấn y tế chuyên nghiệp.
