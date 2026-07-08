import os
from ultralytics import YOLO
from typing import Dict, Optional, Any


class ModelManager:
    def __init__(self):
        self.models: Dict[str, Any] = {}
        self.sport_models = {
            'football': ['yolov8l_players', 'yolov8m_keypoints'],
            'basketball': ['yolov8n_ballhandler', 'yolov8n_segment'],
            'volleyball': ['yolov8n_actions']
        }
        
        self.model_paths = {
            'yolov8l_players': 'models/football/Yolo8L Players/weights/best.pt',
            'yolov8m_keypoints': 'models/football/Yolo8M Field Keypoints/weights/best.pt',
            'yolov8n_ballhandler': 'models/basketball/ballhandler.pt',
            'yolov8n_segment': 'models/basketball/segmentv2.pt',
            'yolov8n_actions': 'models/volleyball/action_detection6.pt'
        }
    
    def load_model(self, model_name: str) -> bool:
        """加载单个模型"""
        if model_name in self.models:
            return True
        
        if model_name not in self.model_paths:
            return False
        
        model_path = self.model_paths[model_name]
        full_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), model_path)
        
        if not os.path.exists(full_path):
            return False
        
        try:
            self.models[model_name] = YOLO(full_path)
            return True
        except Exception:
            return False
    
    def load_models(self, sport_type: str) -> bool:
        """加载指定运动类型的所有模型"""
        if sport_type not in self.sport_models:
            return False
        
        success = True
        for model_name in self.sport_models[sport_type]:
            if not self.load_model(model_name):
                success = False
        
        return success
    
    def get_model(self, model_name: str) -> Optional[YOLO]:
        """获取已加载的模型"""
        return self.models.get(model_name)
    
    def unload_model(self, model_name: str):
        """卸载单个模型"""
        if model_name in self.models:
            del self.models[model_name]
    
    def unload_models(self, sport_type: str):
        """卸载指定运动类型的所有模型"""
        if sport_type not in self.sport_models:
            return
        
        for model_name in self.sport_models[sport_type]:
            self.unload_model(model_name)
    
    def clear_all(self):
        """清空所有模型"""
        self.models.clear()
    
    def is_model_loaded(self, model_name: str) -> bool:
        """检查模型是否已加载"""
        return model_name in self.models
