import cv2
import os
import numpy as np
from typing import Optional, Tuple, List


class VideoProcessor:
    def __init__(self):
        self.cap = None
        self.writer = None
    
    def open_video(self, video_path: str) -> bool:
        """打开视频文件"""
        if not os.path.exists(video_path):
            return False
        self.cap = cv2.VideoCapture(video_path)
        return self.cap.isOpened()
    
    def get_video_info(self) -> dict:
        """获取视频信息"""
        if not self.cap:
            return {}
        return {
            'width': int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            'height': int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            'fps': int(self.cap.get(cv2.CAP_PROP_FPS)),
            'total_frames': int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        }
    
    def read_frame(self) -> Tuple[bool, Optional[np.ndarray]]:
        """读取一帧"""
        if not self.cap:
            return False, None
        return self.cap.read()
    
    def set_frame_position(self, frame_nbr: int) -> bool:
        """设置帧位置"""
        if not self.cap:
            return False
        return self.cap.set(cv2.CAP_PROP_POS_FRAMES, frame_nbr)
    
    def open_writer(self, output_path: str, fps: int, width: int, height: int) -> bool:
        """打开视频写入器"""
        try:
            codec = cv2.VideoWriter_fourcc(*'mp4v')
            self.writer = cv2.VideoWriter(output_path, codec, fps, (width, height))
            return True
        except Exception:
            return False
    
    def write_frame(self, frame: np.ndarray) -> bool:
        """写入一帧"""
        if not self.writer:
            return False
        self.writer.write(frame)
        return True
    
    def release(self):
        """释放资源"""
        if self.cap:
            self.cap.release()
            self.cap = None
        if self.writer:
            self.writer.release()
            self.writer = None
    
    @staticmethod
    def resize_frame(frame: np.ndarray, target_width: int = None, target_height: int = None) -> np.ndarray:
        """调整帧大小"""
        if target_width is None and target_height is None:
            return frame
        
        h, w = frame.shape[:2]
        if target_width is not None and target_height is not None:
            return cv2.resize(frame, (target_width, target_height))
        elif target_width is not None:
            ratio = target_width / w
            return cv2.resize(frame, (target_width, int(h * ratio)))
        else:
            ratio = target_height / h
            return cv2.resize(frame, (int(w * ratio), target_height))
    
    @staticmethod
    def frame_to_rgb(frame: np.ndarray) -> np.ndarray:
        """转换为RGB格式"""
        return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    
    @staticmethod
    def frame_to_bgr(frame: np.ndarray) -> np.ndarray:
        """转换为BGR格式"""
        return cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
