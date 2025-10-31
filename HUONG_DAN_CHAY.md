# 🚀 Hướng Dẫn Chạy Hệ Thống Cảnh Báo Tư Thế Ngồi

## 📋 Yêu Cầu Hệ Thống

- **Python**: 3.7+ (khuyến nghị 3.9+)
- **Camera**: Webcam hoặc USB camera
- **RAM**: Tối thiểu 4GB (khuyến nghị 8GB+)
- **OS**: Windows 10/11, macOS, Linux (Ubuntu 18.04+)

## 🔧 Cài Đặt

### 1. Clone hoặc tải project
```bash
git clone <repository-url>
cd CANH-BAO-TU-THE-NGOI
```

### 2. Tạo virtual environment (khuyến nghị)
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Cài đặt dependencies
```bash
pip install -r requirements.txt
```

### 4. Kiểm tra hệ thống
```bash
python test_camera.py
```

## 🎯 Cách Chạy

### Phương pháp 1: Chạy trực tiếp
```bash
python posture_alert.py
```

### Phương pháp 2: Sử dụng menu chính
```bash
python main.py
```

### Phương pháp 3: Học tư thế cá nhân
```bash
python posture_learning.py
```

### Phương pháp 4: Fatigue AI (nhận diện mệt mỏi)
```bash
python fatigue_ai.py
```

### Phương pháp 5: Chatbot AI (Gemini + TTS tiếng Việt)
```bash
# Trước tiên đặt biến môi trường (ví dụ PowerShell):
$env:GEMINI_API_KEY="<your_key>"

python chatbot_ai.py
```
Sau khi chạy, nói "MỞ CHAT AI" để kích hoạt, hệ thống sẽ nói "VisionMin xin chào bạn" và chờ câu hỏi qua mic. Nói "thoát" để đóng phiên.

## ⌨️ Điều Khiển

| Phím | Chức năng |
|------|-----------|
| `q` | Thoát chương trình |
| `r` | Reset bộ đếm cảnh báo |
| `l` | Chuyển sang chế độ học tư thế |

## 🎛️ Cài Đặt Nâng Cao

### Điều chỉnh ngưỡng phát hiện
Sửa file `posture_alert.py`:
```python
self.posture_thresholds = {
    'slouch_threshold': 0.25,      # Ngưỡng nghiêng người
    'lean_threshold': 0.15,        # Ngưỡng nghiêng trái/phải
    'head_forward_threshold': 0.08, # Ngưỡng đầu cúi
}
```

### Điều chỉnh thời gian cảnh báo
```python
self.alert_cooldown = 8  # Giây giữa các cảnh báo
```

## 🔧 Khắc Phục Sự Cố

### Camera không hoạt động
```bash
# Kiểm tra camera
python test_camera.py

# Thử camera khác
# Sửa trong code: cv2.VideoCapture(1) thay vì cv2.VideoCapture(0)
```

### Lỗi MediaPipe
```bash
pip uninstall mediapipe
pip install mediapipe==0.10.7
```

### Lỗi pygame
```bash
pip uninstall pygame
pip install pygame==2.5.2
```

### Lỗi hiển thị tiếng Việt
```bash
# Cài đặt font tiếng Việt
# Windows: Đã có sẵn Arial, Calibri
# Linux: sudo apt-get install fonts-liberation
```

## 📱 Sử Dụng Trên Raspberry Pi

### Cài đặt camera
```bash
sudo raspi-config
# Chọn Interface Options > Camera > Enable
```

### Tối ưu hiệu suất
```python
# Trong posture_alert.py
self.pose = self.mp_pose.Pose(
    model_complexity=0,  # Giảm từ 1 xuống 0
    min_detection_confidence=0.8,
    min_tracking_confidence=0.6
)
```

## 🎯 Tính Năng Chính

- ✅ **Phát hiện tư thế thời gian thực** với MediaPipe
- 🔊 **Cảnh báo bằng giọng AI tiếng Việt** (gTTS + pyttsx3)
- 📊 **Hiển thị trạng thái** với chữ tiếng Việt rõ ràng
- 🎓 **Học tư thế cá nhân** để cá nhân hóa cảnh báo
- 📷 **Camera lật ngược** để hiển thị đúng chiều
- 🎨 **Giao diện đẹp** với màu sắc phân biệt
- 🧩 **Module hoá**: Posture AI / Fatigue AI / Chatbot AI

## 🧩 Bảng So Sánh Module (tránh trùng lặp)

| Module | Mục tiêu chính | Đầu vào (Input) | Cách nhận diện | Đầu ra (Output) | Ghi chú/Không làm |
|---|---|---|---|---|---|
| Posture AI | Nhận diện tư thế đúng/sai | Camera + landmarks | MediaPipe/YOLOv8, góc cúi đầu, lệch vai, cong lưng | Cảnh báo tư thế: rung/âm thanh + nhật ký | Không đánh giá mệt mỏi hay động viên |
| Fatigue AI | Nhận biết mệt mỏi/giảm tập trung | Camera + hành vi + thời gian học | Cúi đầu/khom lưng >5’, rời bàn/không tương tác >5’, học liên tục >50’ | Thông điệp động viên, nhắc nghỉ, gợi ý mini game tư duy, rung/LED nhịp nhẹ | Không cảnh báo sai tư thế cơ bản |
| Chatbot AI | Hỏi đáp học tập | Mic (STT) + text | STT → Gemini → TTS | Trả lời bằng giọng nói TTS | Không giám sát tư thế/mệt mỏi |

Nguyên tắc:
- Posture AI → cảnh báo tư thế (rung/âm thanh) + log.
- Fatigue AI → động viên/nhắc nghỉ/mini game.
- Chatbot AI → hỏi đáp học tập qua TTS.

### Thiết lập GEMINI_API_KEY
- Windows PowerShell: `$env:GEMINI_API_KEY="<your_key>"`
- macOS/Linux: `export GEMINI_API_KEY="<your_key>"`

## 📊 Thống Kê Hệ Thống

- **FPS**: ~30 FPS trên laptop, ~15 FPS trên Raspberry Pi
- **RAM**: ~200MB khi chạy
- **CPU**: ~30% trên laptop, ~60% trên Raspberry Pi
- **Độ trễ**: <100ms từ phát hiện đến cảnh báo

## 🔮 Mở Rộng Tương Lai

- [ ] **Mobile app** để theo dõi từ xa
- [ ] **IoT integration** với đèn LED cảnh báo
- [ ] **Machine Learning** để cải thiện độ chính xác
- [ ] **Cloud sync** để đồng bộ dữ liệu
- [ ] **Multi-user support** cho gia đình/văn phòng

## 📞 Hỗ Trợ

Nếu gặp vấn đề:
1. Chạy `python test_camera.py` để kiểm tra
2. Kiểm tra log trong terminal
3. Thử restart camera hoặc máy tính
4. Cài đặt lại dependencies nếu cần

---

**Lưu ý**: Hệ thống này chỉ mang tính chất hỗ trợ và không thay thế cho việc tư vấn y tế chuyên nghiệp.
