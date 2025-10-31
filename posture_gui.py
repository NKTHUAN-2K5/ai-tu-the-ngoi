#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Giao diện đẹp cho hệ thống cảnh báo tư thế ngồi
Sử dụng tkinter với thiết kế hiện đại và thân thiện
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import cv2
from PIL import Image, ImageTk
import threading
import time
import json
import os
from posture_alert import PostureDetector, TTSManager

class ModernPostureGUI:
    def __init__(self):
        """Khởi tạo giao diện hiện đại"""
        self.root = tk.Tk()
        self.setup_window()
        self.setup_styles()
        self.setup_variables()
        self.setup_widgets()
        self.setup_layout()
        
        # Khởi tạo detector
        self.detector = None
        self.camera = None
        self.is_running = False
        self.current_frame = None
        
        # Thread cho camera
        self.camera_thread = None
        
        print("🎨 Giao diện hiện đại đã khởi tạo!")
    
    def setup_window(self):
        """Thiết lập cửa sổ chính"""
        self.root.title("🚨 Hệ Thống Cảnh Báo Tư Thế Ngồi - AI Assistant")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 700)
        
        # Thiết lập icon (nếu có)
        try:
            self.root.iconbitmap("icon.ico")
        except:
            pass
        
        # Thiết lập màu nền
        self.root.configure(bg='#2c3e50')
        
        # Center window
        self.center_window()
    
    def center_window(self):
        """Căn giữa cửa sổ"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def setup_styles(self):
        """Thiết lập style hiện đại"""
        self.style = ttk.Style()
        
        # Thiết lập theme
        self.style.theme_use('clam')
        
        # Custom styles
        self.style.configure('Title.TLabel', 
                            font=('Arial', 24, 'bold'),
                            foreground='#ecf0f1',
                            background='#2c3e50')
        
        self.style.configure('Subtitle.TLabel',
                            font=('Arial', 14, 'bold'),
                            foreground='#3498db',
                            background='#2c3e50')
        
        self.style.configure('Info.TLabel',
                            font=('Arial', 12),
                            foreground='#bdc3c7',
                            background='#2c3e50')
        
        self.style.configure('Status.TLabel',
                            font=('Arial', 16, 'bold'),
                            foreground='#27ae60',
                            background='#2c3e50')
        
        self.style.configure('Warning.TLabel',
                            font=('Arial', 16, 'bold'),
                            foreground='#e74c3c',
                            background='#2c3e50')
        
        self.style.configure('Modern.TButton',
                            font=('Arial', 12, 'bold'),
                            padding=(20, 10))
        
        self.style.configure('Camera.TFrame',
                            background='#34495e',
                            relief='raised',
                            borderwidth=2)
    
    def setup_variables(self):
        """Thiết lập biến"""
        self.status_var = tk.StringVar(value="⏸️ Chưa khởi động")
        self.posture_var = tk.StringVar(value="Chưa phát hiện")
        self.issues_var = tk.StringVar(value="")
        self.count_good_var = tk.StringVar(value="0")
        self.count_bad_var = tk.StringVar(value="0")
        self.user_name_var = tk.StringVar(value="Người dùng")
        
        # Biến cho settings
        self.sensitivity_var = tk.DoubleVar(value=0.7)
        self.alert_cooldown_var = tk.IntVar(value=3)
        self.use_tts_var = tk.BooleanVar(value=True)
        self.use_beep_var = tk.BooleanVar(value=True)
    
    def setup_widgets(self):
        """Tạo các widget"""
        # Main container
        self.main_frame = ttk.Frame(self.root, style='Camera.TFrame')
        
        # Header
        self.header_frame = ttk.Frame(self.main_frame)
        self.title_label = ttk.Label(self.header_frame, 
                                   text="🚨 Hệ Thống Cảnh Báo Tư Thế Ngồi",
                                   style='Title.TLabel')
        self.subtitle_label = ttk.Label(self.header_frame,
                                      text="AI Assistant - Phát hiện và cảnh báo tư thế ngồi sai",
                                      style='Subtitle.TLabel')
        
        # Camera section
        self.camera_frame = ttk.LabelFrame(self.main_frame, 
                                          text="📷 Camera View", 
                                          padding=10)
        self.camera_label = ttk.Label(self.camera_frame, 
                                    text="Camera sẽ hiển thị ở đây",
                                    font=('Arial', 14),
                                    background='#34495e',
                                    foreground='#ecf0f1')
        
        # Control panel
        self.control_frame = ttk.LabelFrame(self.main_frame,
                                          text="🎮 Điều Khiển",
                                          padding=10)
        
        # Start/Stop button
        self.start_button = ttk.Button(self.control_frame,
                                      text="▶️ Bắt Đầu",
                                      command=self.start_detection,
                                      style='Modern.TButton')
        
        self.stop_button = ttk.Button(self.control_frame,
                                     text="⏹️ Dừng",
                                     command=self.stop_detection,
                                     style='Modern.TButton',
                                     state='disabled')
        
        # Settings button
        self.settings_button = ttk.Button(self.control_frame,
                                         text="⚙️ Cài Đặt",
                                         command=self.open_settings,
                                         style='Modern.TButton')
        
        # Learning button
        self.learning_button = ttk.Button(self.control_frame,
                                         text="🎓 Học Tư Thế",
                                         command=self.open_learning,
                                         style='Modern.TButton')
        
        # Status panel
        self.status_frame = ttk.LabelFrame(self.main_frame,
                                          text="📊 Trạng Thái",
                                          padding=10)
        
        # Status labels
        self.status_label = ttk.Label(self.status_frame,
                                     textvariable=self.status_var,
                                     style='Status.TLabel')
        
        self.posture_label = ttk.Label(self.status_frame,
                                      textvariable=self.posture_var,
                                      style='Info.TLabel')
        
        self.issues_label = ttk.Label(self.status_frame,
                                     textvariable=self.issues_var,
                                     style='Warning.TLabel')
        
        # Statistics
        self.stats_frame = ttk.LabelFrame(self.main_frame,
                                         text="📈 Thống Kê",
                                         padding=10)
        
        self.good_count_label = ttk.Label(self.stats_frame,
                                         text="Tư thế tốt:",
                                         style='Info.TLabel')
        self.good_count_value = ttk.Label(self.stats_frame,
                                         textvariable=self.count_good_var,
                                         style='Status.TLabel')
        
        self.bad_count_label = ttk.Label(self.stats_frame,
                                        text="Tư thế sai:",
                                        style='Info.TLabel')
        self.bad_count_value = ttk.Label(self.stats_frame,
                                        textvariable=self.count_bad_var,
                                        style='Warning.TLabel')
        
        # Reset button
        self.reset_button = ttk.Button(self.stats_frame,
                                      text="🔄 Reset",
                                      command=self.reset_stats,
                                      style='Modern.TButton')
        
        # Progress bar
        self.progress_frame = ttk.Frame(self.main_frame)
        self.progress_label = ttk.Label(self.progress_frame,
                                       text="Tiến độ phát hiện:",
                                       style='Info.TLabel')
        self.progress_bar = ttk.Progressbar(self.progress_frame,
                                          mode='indeterminate')
    
    def setup_layout(self):
        """Thiết lập layout"""
        # Main frame
        self.main_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Header
        self.header_frame.pack(fill='x', pady=(0, 20))
        self.title_label.pack()
        self.subtitle_label.pack(pady=(5, 0))
        
        # Main content area
        content_frame = ttk.Frame(self.main_frame)
        content_frame.pack(fill='both', expand=True)
        
        # Left side - Camera
        left_frame = ttk.Frame(content_frame)
        left_frame.pack(side='left', fill='both', expand=True, padx=(0, 10))
        
        self.camera_frame.pack(fill='both', expand=True)
        self.camera_label.pack(expand=True)
        
        # Right side - Controls and Status
        right_frame = ttk.Frame(content_frame)
        right_frame.pack(side='right', fill='y', padx=(10, 0))
        
        # Control panel
        self.control_frame.pack(fill='x', pady=(0, 10))
        self.start_button.pack(fill='x', pady=2)
        self.stop_button.pack(fill='x', pady=2)
        self.settings_button.pack(fill='x', pady=2)
        self.learning_button.pack(fill='x', pady=2)
        
        # Status panel
        self.status_frame.pack(fill='x', pady=(0, 10))
        self.status_label.pack(pady=2)
        self.posture_label.pack(pady=2)
        self.issues_label.pack(pady=2)
        
        # Statistics panel
        self.stats_frame.pack(fill='x', pady=(0, 10))
        
        # Good count
        good_frame = ttk.Frame(self.stats_frame)
        good_frame.pack(fill='x', pady=2)
        self.good_count_label.pack(side='left')
        self.good_count_value.pack(side='right')
        
        # Bad count
        bad_frame = ttk.Frame(self.stats_frame)
        bad_frame.pack(fill='x', pady=2)
        self.bad_count_label.pack(side='left')
        self.bad_count_value.pack(side='right')
        
        self.reset_button.pack(fill='x', pady=(10, 0))
        
        # Progress bar
        self.progress_frame.pack(fill='x', pady=(10, 0))
        self.progress_label.pack(anchor='w')
        self.progress_bar.pack(fill='x', pady=(5, 0))
    
    def start_detection(self):
        """Bắt đầu phát hiện tư thế"""
        try:
            # Khởi tạo detector
            self.detector = PostureDetector()
            
            # Khởi tạo camera
            self.camera = cv2.VideoCapture(0)
            
            if not self.camera.isOpened():
                messagebox.showerror("Lỗi", "Không thể mở camera!")
                return
            
            # Thiết lập camera
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            
            # Cập nhật UI
            self.start_button.config(state='disabled')
            self.stop_button.config(state='normal')
            self.status_var.set("🟢 Đang phát hiện...")
            self.progress_bar.start()
            
            # Bắt đầu thread camera
            self.is_running = True
            self.camera_thread = threading.Thread(target=self.camera_loop, daemon=True)
            self.camera_thread.start()
            
            print("✅ Đã bắt đầu phát hiện tư thế!")
            
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể khởi động: {e}")
    
    def stop_detection(self):
        """Dừng phát hiện tư thế"""
        self.is_running = False
        
        # Đợi thread kết thúc
        if self.camera_thread:
            self.camera_thread.join(timeout=1)
        
        # Giải phóng camera
        if self.camera:
            self.camera.release()
            self.camera = None
        
        # Cập nhật UI
        self.start_button.config(state='normal')
        self.stop_button.config(state='disabled')
        self.status_var.set("⏸️ Đã dừng")
        self.progress_bar.stop()
        
        # Reset camera display
        self.camera_label.config(text="Camera đã dừng")
        
        print("⏹️ Đã dừng phát hiện tư thế!")
    
    def camera_loop(self):
        """Vòng lặp camera"""
        while self.is_running:
            try:
                ret, frame = self.camera.read()
                if not ret:
                    break
                
                # Xử lý frame
                processed_frame, posture_result = self.detector.process_frame(frame)
                
                # Cập nhật UI trong main thread
                self.root.after(0, self.update_ui, processed_frame, posture_result)
                
                time.sleep(0.03)  # ~30 FPS
                
            except Exception as e:
                print(f"Lỗi camera loop: {e}")
                break
    
    def update_ui(self, frame, posture_result):
        """Cập nhật giao diện"""
        try:
            # Cập nhật camera display
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            frame_pil = Image.fromarray(frame_rgb)
            frame_tk = ImageTk.PhotoImage(frame_pil)
            
            self.camera_label.config(image=frame_tk, text="")
            self.camera_label.image = frame_tk  # Keep reference
            
            # Cập nhật trạng thái
            status = posture_result['status']
            if status == 'good':
                self.status_var.set("✅ Tư thế tốt")
                self.posture_var.set("Tư thế ngồi đúng chuẩn")
                self.issues_var.set("")
            elif status == 'fair':
                self.status_var.set("⚠️ Tư thế khá")
                self.posture_var.set("Tư thế cần cải thiện")
                self.issues_var.set("Một số điểm cần điều chỉnh")
            elif status == 'poor':
                self.status_var.set("❌ Tư thế sai")
                self.posture_var.set("Tư thế ngồi không đúng")
                issues = posture_result['issues']
                if issues:
                    issue_text = ", ".join(issues)
                    self.issues_var.set(f"Cần điều chỉnh: {issue_text}")
            else:
                self.status_var.set("❓ Không phát hiện")
                self.posture_var.set("Không phát hiện người")
                self.issues_var.set("Vui lòng ngồi trong khung hình")
            
            # Cập nhật thống kê
            self.count_good_var.set(str(self.detector.good_posture_count))
            self.count_bad_var.set(str(self.detector.bad_posture_count))
            
        except Exception as e:
            print(f"Lỗi cập nhật UI: {e}")
    
    def reset_stats(self):
        """Reset thống kê"""
        if self.detector:
            self.detector.good_posture_count = 0
            self.detector.bad_posture_count = 0
            self.count_good_var.set("0")
            self.count_bad_var.set("0")
            print("🔄 Đã reset thống kê!")
    
    def open_settings(self):
        """Mở cửa sổ cài đặt"""
        settings_window = tk.Toplevel(self.root)
        settings_window.title("⚙️ Cài Đặt")
        settings_window.geometry("400x300")
        settings_window.configure(bg='#2c3e50')
        
        # Center settings window
        settings_window.transient(self.root)
        settings_window.grab_set()
        
        # Settings content
        ttk.Label(settings_window, text="Cài Đặt Hệ Thống", 
                 style='Title.TLabel').pack(pady=20)
        
        # Sensitivity
        ttk.Label(settings_window, text="Độ nhạy phát hiện:", 
                 style='Info.TLabel').pack(pady=5)
        sensitivity_scale = ttk.Scale(settings_window, 
                                    from_=0.1, to=1.0,
                                    variable=self.sensitivity_var,
                                    orient='horizontal')
        sensitivity_scale.pack(fill='x', padx=20, pady=5)
        
        # Alert cooldown
        ttk.Label(settings_window, text="Thời gian chờ cảnh báo (giây):", 
                 style='Info.TLabel').pack(pady=5)
        cooldown_scale = ttk.Scale(settings_window,
                                 from_=1, to=10,
                                 variable=self.alert_cooldown_var,
                                 orient='horizontal')
        cooldown_scale.pack(fill='x', padx=20, pady=5)
        
        # TTS option
        tts_check = ttk.Checkbutton(settings_window,
                                   text="Sử dụng giọng nói AI",
                                   variable=self.use_tts_var)
        tts_check.pack(pady=10)
        
        # Beep option
        beep_check = ttk.Checkbutton(settings_window,
                                    text="Sử dụng âm thanh beep",
                                    variable=self.use_beep_var)
        beep_check.pack(pady=10)
        
        # Save button
        save_button = ttk.Button(settings_window,
                               text="💾 Lưu Cài Đặt",
                               command=lambda: self.save_settings(settings_window),
                               style='Modern.TButton')
        save_button.pack(pady=20)
    
    def save_settings(self, window):
        """Lưu cài đặt"""
        # Cập nhật detector settings
        if self.detector:
            self.detector.alert_cooldown = self.alert_cooldown_var.get()
            self.detector.pose.min_detection_confidence = self.sensitivity_var.get()
        
        # Lưu vào file
        settings = {
            'sensitivity': self.sensitivity_var.get(),
            'alert_cooldown': self.alert_cooldown_var.get(),
            'use_tts': self.use_tts_var.get(),
            'use_beep': self.use_beep_var.get()
        }
        
        try:
            with open('settings.json', 'w') as f:
                json.dump(settings, f)
            messagebox.showinfo("Thành công", "Đã lưu cài đặt!")
            window.destroy()
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể lưu cài đặt: {e}")
    
    def open_learning(self):
        """Mở chế độ học tư thế"""
        result = messagebox.askyesno("Học Tư Thế", 
                                   "Bạn có muốn mở chế độ học tư thế?\n"
                                   "Chương trình sẽ thoát và mở posture_learning.py")
        
        if result:
            self.root.quit()
            import subprocess
            subprocess.Popen(['python', 'posture_learning.py'])
    
    def load_settings(self):
        """Tải cài đặt từ file"""
        try:
            if os.path.exists('settings.json'):
                with open('settings.json', 'r') as f:
                    settings = json.load(f)
                
                self.sensitivity_var.set(settings.get('sensitivity', 0.7))
                self.alert_cooldown_var.set(settings.get('alert_cooldown', 3))
                self.use_tts_var.set(settings.get('use_tts', True))
                self.use_beep_var.set(settings.get('use_beep', True))
                
                print("✅ Đã tải cài đặt!")
        except Exception as e:
            print(f"❌ Lỗi tải cài đặt: {e}")
    
    def on_closing(self):
        """Xử lý khi đóng cửa sổ"""
        if self.is_running:
            self.stop_detection()
        
        # Dừng TTS nếu có
        if self.detector and self.detector.tts_manager:
            self.detector.tts_manager.stop_speaking()
        
        self.root.destroy()
    
    def run(self):
        """Chạy ứng dụng"""
        # Tải cài đặt
        self.load_settings()
        
        # Thiết lập handler đóng cửa sổ
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # Chạy main loop
        self.root.mainloop()

def main():
    """Hàm chính"""
    print("🎨 Khởi động giao diện hiện đại...")
    
    try:
        app = ModernPostureGUI()
        app.run()
    except Exception as e:
        print(f"❌ Lỗi khởi động giao diện: {e}")
        messagebox.showerror("Lỗi", f"Không thể khởi động giao diện: {e}")

if __name__ == "__main__":
    main()
