"""
Unified Sports Analytics Platform
整合足球、篮球、排球三大球类分析功能
"""

from .shared.video_processor import VideoProcessor
from .shared.model_manager import ModelManager
from .shared.visualizer import Visualizer
from .shared.reporter import UnifiedReporter
from .football.detection import (
    detect, create_colors_info, export_to_csv, 
    recognize_formation, generate_heatmap, generate_pass_network
)
from .basketball.detector import BasketballDetector
from .volleyball.action_detector import VolleyballActionDetector

__version__ = "1.0.0"
__all__ = [
    'VideoProcessor',
    'ModelManager',
    'Visualizer',
    'UnifiedReporter',
    'detect',
    'create_colors_info',
    'export_to_csv',
    'recognize_formation',
    'generate_heatmap',
    'generate_pass_network',
    'BasketballDetector',
    'VolleyballActionDetector'
]