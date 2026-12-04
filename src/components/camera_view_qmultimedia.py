from PySide6.QtWidgets import (QFormLayout, QLineEdit, QWidget, 
                               QVBoxLayout, 
                               QHBoxLayout, 
                               QLabel, 
                               QPushButton, 
                               QComboBox, 
                               QSizePolicy,)
from PySide6.QtGui import QFont, QIntValidator, QPixmap, QIcon, QPainter, QImage
from PySide6.QtCore import QEvent, Qt, QTimer, QElapsedTimer ,QDir, QUrl, QObject
from PySide6.QtMultimedia import QCamera, QMediaDevices, QMediaCaptureSession, QMediaRecorder, QMediaFormat, QImageCapture
from PySide6.QtMultimediaWidgets import QVideoWidget
from components.captures_list import CapturesList
from components.resource_path_helper import resource_path
from components.frame import FramePresets
from components.video_processor import VideoProcessor

import cv2, os
from time import strftime
import os
import threading
os.environ["QT_FFMPEG_ENCODING_HW_DEVICE_TYPES"] = ""

class CameraView(QWidget):
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super().__new__(cls, *args, **kwargs)
        return cls._instance
    
    def __init__(self):
        if hasattr(self, "initialized") and self.initialized:
            return
        super().__init__()
        self.initialized = True

        self.layout = QVBoxLayout()
        self.setLayout(self.layout)

        self.layout.setSpacing(0)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        # 1. Setup Media Capture Session
        self.session = QMediaCaptureSession(self)

        # 2. Setup Camera 
        self.camera = None

        # 3. Setup Video Preview Widget
        self.video_widget = QVideoWidget(self)
        self.session.setVideoOutput(self.video_widget)
        self.video_widget.setMinimumSize(0, 480)

        # 4. Setup Media Recorder
        self.recorder = QMediaRecorder(self)
        self.session.setRecorder(self.recorder)
        self.recorder.setVideoFrameRate(60)

        # Configure MP4 (H.264, no audio) output format
        media_format = QMediaFormat()
        media_format.setFileFormat(QMediaFormat.FileFormat.MPEG4)
        media_format.setVideoCodec(QMediaFormat.VideoCodec.H264)
        self.recorder.setMediaFormat(media_format)
        self.recorder.setQuality(QMediaRecorder.Quality.HighQuality)

        # # Connect recorder signals
        # self.recorder.errorOccurred.connect(self.on_error)

        # 2. Image Capture Setup
        self.image_capture = QImageCapture(self)
        self.image_capture.setFileFormat(QImageCapture.FileFormat.JPEG)
        self.image_capture.setQuality(QImageCapture.Quality.HighQuality)
        self.session.setImageCapture(self.image_capture)

        # Connect photo signals
        self.image_capture.imageSaved.connect(self.on_photo_saved)
        # self.image_capture.errorOccurred.connect(self.on_photo_error)

        # recording timer
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_timer_and_capture_img)
        self.elapsed_seconds = 0
        self.is_recording = False
        self.shots_count = 0

        self.toolbar()
        self.camera_buttons_init()
        self.bottom_settings()

        # status widget
        self.status_widget = QLabel()

        # self.layout.setContentsMargins(0,0,0,0)
        self.layout.addWidget(self.toolbar_widget)
        self.layout.addWidget(self.video_widget, stretch=1)
        self.layout.addWidget(self.camera_buttons_widget, alignment=Qt.AlignCenter)
        self.layout.addLayout(self.bottom_settings_layout)
        # self.layout.addWidget(self.status_widget)

        self.video_processor = VideoProcessor()
        self.current_video_path = ""

    def bottom_settings(self):
        self.bottom_settings_layout = QHBoxLayout()
        self.capture_interval_widget = QWidget()
        capture_interval_widget_layout = QHBoxLayout()
        self.capture_interval_widget.setLayout(capture_interval_widget_layout)
        self.capture_interval = QLineEdit()
        self.capture_interval.setValidator(QIntValidator(5, 60))
        self.capture_interval.setMaximumWidth(50)
        self.capture_interval.setText("10")
        capture_interval_lbl = QLabel("Capture Interval: ")
        capture_interval_widget_layout.addWidget(capture_interval_lbl)
        capture_interval_widget_layout.addWidget(self.capture_interval)
        capture_interval_widget_layout.addWidget(QLabel("seconds"))

        self.frame_presets = FramePresets()
        frames_count = len(self.frame_presets.getPresets())

        self.shots_count_lbl = QLabel("Shots: ")
        self.shots_count_widg = QLabel()

        if (frames_count == 0):
            self.shots_count_widg.setText("0")
        else:
            self.shots_count_widg.setText(str(self.frame_presets.getPlaceholderCount(self.frame_presets.getCurrentIndex())))
        
        self.bottom_settings_layout.addWidget(self.capture_interval_widget)
        self.bottom_settings_layout.addWidget(self.shots_count_lbl)
        self.bottom_settings_layout.addWidget(self.shots_count_widg)

    def get_available_cameras(self):
        self.available_cameras = QMediaDevices.videoInputs()
        list_cameras = []
        for camera in self.available_cameras:
            camera_id = camera.id().data().decode('utf-8') if camera.id().data() else ''
            cam_info = f'{camera.description()}'

            list_cameras.append(cam_info)
        
        return list_cameras

    def toolbar(self):
        self.toolbar_widget = QWidget()
        self.toolbar_widget_layout = QHBoxLayout()
        self.toolbar_widget_layout.setContentsMargins(0,0,0,10)
        self.toolbar_widget.setLayout(self.toolbar_widget_layout)

        # camera view lbl
        self.cam_view_lbl = QLabel("Camera View")
        self.cam_view_lbl_font = QFont("Poppins", 10, QFont.Weight.Bold)
        self.cam_view_lbl.setMargin(3)
        self.cam_view_lbl.setFont(self.cam_view_lbl_font)

        self.toolbar_widget_layout.addWidget(self.cam_view_lbl, alignment=Qt.AlignBottom)

        # detach icon btn
        self.detach_btn = QPushButton()
        self.detach_icon_img = QPixmap(resource_path("assets/icons/detach-icon.png"))
        self.detach_icon = QIcon(self.detach_icon_img)
        self.detach_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.detach_btn.clicked.connect(self.detach_cam)

        self.detach_btn.setIcon(self.detach_icon)
        self.detach_btn.setIconSize(self.detach_icon_img.size())
        self.detach_btn.setStyleSheet("width: 36; height: 36; margin-right: 10px; border-radius: 9px; background-color: #1fb141;")

        self.toolbar_widget_layout.addWidget(self.detach_btn, alignment=Qt.AlignRight)

        self.choose_camera_dropdown()
        # self.choose_res_dropdown()

    def detach_cam(self):
        from windows.camera_window import CameraWindow
        self.cam_window = CameraWindow()
        self.cam_window.show()


    def choose_camera_dropdown(self):
        # camera list dropdown
        self.camera_list = QComboBox()
        self.camera_list.setMinimumWidth(200)
        self.camera_list.setObjectName("cam_list")
        self.camera_list.addItems(self.get_available_cameras())
        self.camera_list.setFont(QFont("Poppins", 10, QFont.Weight.DemiBold))
        self.toolbar_widget_layout.addWidget(self.camera_list)
        self.camera_list.setStyleSheet("""
        
        QComboBox {
            padding-left: 10px;
            border-radius: 10px; 
            border: 3px solid #565b5e;
            height: 30px;
        }
        
        """)
        self.current_camera_index = self.camera_list.currentIndex()
        self.camera_list.currentIndexChanged.connect(self.change_camera)

        # intialize and turn on camera
        if self.available_cameras:
            self.change_camera(self.current_camera_index)
    
    def change_camera(self, index):
        # Release old camera safely
        if self.camera:
            self.camera.stop()

        device = self.available_cameras[index]
        self.camera = QCamera(device, self)

        self.session.setCamera(self.camera)
        self.camera.start()

        
    def camera_buttons_init(self):
        self.camera_buttons_widget = QWidget()
        layout = QHBoxLayout()
        self.camera_buttons_widget.setLayout(layout)

        self.camera_buttons_widget.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.take_pic_btn()
        self.record_vid_btn()

        layout.addWidget(self.take_pic_btn_widg)
        layout.addWidget(self.record_btn)

    def take_pic_btn(self):
        self.take_pic_btn_widg = QPushButton()
        self.take_pic_btn_widg.setCursor(Qt.CursorShape.PointingHandCursor)
        self.take_pic_btn_widg.setFixedWidth(53)
        self.take_pic_btn_widg.setFixedHeight(53)
        self.take_pic_pxmp = QPixmap(resource_path("assets/icons/camera_icon.png"))
        self.take_pic_icon = QIcon()
        self.take_pic_btn_widg.setIconSize(self.take_pic_pxmp.rect().size())
        self.take_pic_icon.addPixmap(self.take_pic_pxmp)
        self.take_pic_btn_widg.setIcon(self.take_pic_icon)
        self.take_pic_btn_widg.setStyleSheet("""
        QPushButton {
            border-radius: 25px; 
            background-color: #1fb141; 
        }
        QPushButton:hover {
            background-color: #0077b6; 
        }
        """)

        self.take_pic_btn_widg.clicked.connect(self.capture_image)

    def capture_image(self):
        if self.image_capture.isReadyForCapture:
            time_date = strftime('%Y%m%d-%H%M%S')
            dir = QDir.homePath() + f"/Pictures/FastPhotoCaptures"

            if not os.path.exists(dir):
                os.mkdir(dir)
            
            save_file = dir + f'/CAPTURED_{time_date}.jpg'
            self.image_capture.captureToFile(save_file)

    def on_photo_saved(self, capture_id, save_file):
        print("display "+ save_file)
        captures_list = CapturesList()
        captures_list.addPicture(save_file)

    def record_vid_btn(self):
        self.record_btn = QPushButton("Record and Auto Capture")
        self.record_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.record_btn.clicked.connect(self.record_vid)
        record_pxmp = QPixmap(resource_path("assets/icons/video-icon.png"))
        record_icon = QIcon()
        record_icon.addPixmap(record_pxmp)

        self.record_btn.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        record_btn_font = QFont("Poppins", 14, QFont.Weight.Bold)
        self.record_btn.setFont(record_btn_font)

        self.record_btn.setIcon(record_icon)
        self.record_btn.setIconSize(record_pxmp.rect().size())

        self.record_btn.setStyleSheet("""
        QPushButton {
            padding: 0 15 0 15;
            height: 53px;
            border-radius: 25px; 
            background-color: #1fb141; 
            color: white;
        }
        QPushButton:hover {
            background-color: #ff7b00; 
            color: white;
        }
        """)

    def record_vid(self):
        if not self.is_recording:
            self.elapsed_seconds = 0
            self.record_btn.setText("Recording: 0s")
            self.timer.start(1000) 
            self.record_btn.setStyleSheet("""
                QPushButton {
                    padding: 0 15 0 15;
                    height: 53px;
                    border-radius: 25px; 
                    background-color: #cd0b0b; 
                    color: white;
                }
                QPushButton:hover {
                    background-color: #ff7b00; 
                    color: white;
                }
                """)
            self.start_recording()
            self.camera_list.setEnabled(False)
            self.is_recording = True
            self.take_pic_btn_widg.setEnabled(False)
        else:
            self.timer.stop()
            self.record_btn.setText("Start Recording")
            self.stop_recording()
            self.camera_list.setEnabled(True)
            self.is_recording = False
            self.take_pic_btn_widg.setEnabled(True)
            self.record_btn.setStyleSheet("""
                QPushButton {
                    padding: 0 15 0 15;
                    height: 53px;
                    border-radius: 25px; 
                    background-color: #1fb141; 
                    color: white;
                }
                QPushButton:hover {
                    background-color: #ff7b00; 
                    color: white;
                }
                """)
            # process the video
            threading.Thread(
                target=self.video_processor.photoboothEffect,
                args=(self.current_video_path,),
                daemon=True
            ).start()
            

    def update_timer_and_capture_img(self):
        self.elapsed_seconds += 1
        self.record_btn.setText(f"Recording: {self.elapsed_seconds}s")

        # if elapsed seconds is
        reversed_count = (10 - self.elapsed_seconds % int(self.capture_interval.text()))
        self.status_widget.setText(str(reversed_count))
        # meaning: when the elapsed_seconds goes to %10 == 0, then capture
        if (reversed_count == 10 and self.elapsed_seconds != 0):
            self.capture_image() # captures image
            self.shots_count += 1

        if (self.shots_count == self.frame_presets.getPlaceholderCount(self.frame_presets.getCurrentIndex())):
            self.record_vid() # turns off the recording because is_recording is true
            
        # if (self.elapsed_seconds % int(self.capture_interval.text()) == 0):
        

    def start_recording(self):
        time_date = strftime('%Y%m%d-%H%M%S')
        dir = QDir.homePath() + f"/Pictures/FastPhotoCaptures"

        if not os.path.exists(dir):
            os.mkdir(dir)
        
        save_file = dir + f'/VIDEO_{time_date}.mp4'
        self.recorder.setOutputLocation(QUrl.fromLocalFile(save_file))
        self.recorder.record()

        self.current_video_path = save_file
    
    def stop_recording(self):
        self.status_widget.clear()
        self.recorder.stop()