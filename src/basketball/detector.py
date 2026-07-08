import cv2
import numpy as np
from ultralytics import YOLO
from sklearn.cluster import KMeans
from typing import List, Tuple, Dict, Optional


class BasketballDetector:
    def __init__(self):
        self.detection_model = None
        self.segmentation_model = None
        self.court_template = None
        self.team_colors = {
            'team1': (255, 0, 0),
            'team2': (0, 0, 255)
        }
        self.frame_count = 0
        self.player_count_history = []
        self.ball_detected_count = 0
    
    def load_models(self, detection_model_path: str = None, segmentation_model_path: str = None):
        """加载模型"""
        if detection_model_path:
            self.detection_model = YOLO(detection_model_path)
        if segmentation_model_path:
            self.segmentation_model = YOLO(segmentation_model_path)
    
    def load_court_template(self, template_path: str):
        """加载球场模板"""
        self.court_template = cv2.imread(template_path)
    
    def detect_players(self, frame: np.ndarray, conf_threshold: float = 0.3) -> List[Tuple]:
        """检测球员位置 - 降低阈值提高检测率"""
        if not self.detection_model:
            return []
        
        results = self.detection_model(frame, conf=conf_threshold, iou=0.45)
        bboxes = []

        # Read actual class names from model to find "person"
        model_names = self.detection_model.names if hasattr(self.detection_model, 'names') else {}
        person_ids = {cid for cid, name in model_names.items()
                      if 'person' in str(name).lower()}

        for result in results:
            for box in result.boxes:
                cls = int(box.cls)
                # Accept person class if model names are available; fall back to 0
                if person_ids and cls not in person_ids:
                    continue
                if not person_ids and cls != 0:
                    continue
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                width = x2 - x1
                height = y2 - y1
                # Adaptive size filter (wider range for different camera setups)
                if 30 < width < 300 and 60 < height < 500:
                    bboxes.append((x1, y1, x2, y2))

        return bboxes
    
    def detect_ball(self, frame: np.ndarray, conf_threshold: float = 0.3) -> Optional[Tuple]:
        """检测球位置 - 降低阈值"""
        if not self.detection_model:
            return None
        
        results = self.detection_model(frame, conf=conf_threshold)

        # Read actual class names to find ball class (e.g., COCO class 32)
        model_names = self.detection_model.names if hasattr(self.detection_model, 'names') else {}
        ball_ids = {cid for cid, name in model_names.items()
                    if any(kw in str(name).lower() for kw in ['ball', 'sports'])}

        for result in results:
            for box in result.boxes:
                cls = int(box.cls)
                # Accept ball class from model names; fall back to extended range
                if ball_ids and cls not in ball_ids:
                    continue
                if not ball_ids and cls not in [32, 0, 1, 2, 3, 4, 5, 6, 7]:
                    continue
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                width = x2 - x1
                height = y2 - y1
                # Ball is small; adaptive size range for different cameras
                if 5 < width < 100 and 5 < height < 100:
                    return (x1, y1, x2, y2)

        return None
    
    def get_model_info(self):
        """获取模型信息"""
        if self.detection_model:
            return {
                'names': self.detection_model.names,
                'num_classes': len(self.detection_model.names)
            }
        return None
    
    def segment_court(self, frame: np.ndarray) -> np.ndarray:
        """分割球场区域"""
        if not self.segmentation_model:
            return frame
        
        results = self.segmentation_model.predict(frame, task='segment')
        mask = np.zeros(frame.shape[:2], dtype=np.uint8)
        
        for result in results:
            if result.masks is not None:
                for mask_data in result.masks.data:
                    mask[mask_data.cpu().numpy() > 0.5] = 255
        
        return mask
    
    def compute_homography(self, frame: np.ndarray) -> Optional[np.ndarray]:
        """计算透视变换矩阵"""
        if not self.segmentation_model or not self.court_template:
            return None
        
        mask = self.segment_court(frame)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        if len(contours) == 0:
            return None
        
        largest_contour = max(contours, key=cv2.contourArea)
        approx = cv2.approxPolyDP(largest_contour, 0.02 * cv2.arcLength(largest_contour, True), True)
        
        if len(approx) != 4:
            return None
        
        src_points = approx.reshape(4, 2).astype(np.float32)
        dst_points = np.array([[0, 0], [self.court_template.shape[1], 0],
                              [self.court_template.shape[1], self.court_template.shape[0]],
                              [0, self.court_template.shape[0]]], dtype=np.float32)
        
        homography, _ = cv2.findHomography(src_points, dst_points)
        return homography
    
    def classify_teams(self, frame: np.ndarray, player_bboxes: List[Tuple]) -> List[int]:
        """根据颜色分类球队"""
        classifications = []
        
        for bbox in player_bboxes:
            x1, y1, x2, y2 = bbox
            player_region = frame[int(y1):int(y2), int(x1):int(x2)]
            
            if player_region.size == 0:
                classifications.append(0)
                continue
            
            player_region_rgb = cv2.cvtColor(player_region, cv2.COLOR_BGR2RGB)
            pixels = player_region_rgb.reshape(-1, 3)
            
            try:
                kmeans = KMeans(n_clusters=2)
                kmeans.fit(pixels)
                dominant_color = kmeans.cluster_centers_[0]
                
                dist1 = np.linalg.norm(dominant_color - np.array([255, 0, 0]))
                dist2 = np.linalg.norm(dominant_color - np.array([0, 0, 255]))
                
                classifications.append(0 if dist1 < dist2 else 1)
            except:
                classifications.append(0)
        
        return classifications
    
    def generate_birds_eye_view(self, frame: np.ndarray) -> Optional[np.ndarray]:
        """生成鸟瞰图"""
        homography = self.compute_homography(frame)
        
        if homography is None or self.court_template is None:
            return None
        
        warped = cv2.warpPerspective(frame, homography, 
                                    (self.court_template.shape[1], self.court_template.shape[0]))
        return warped
    
    def analyze_shot_points(self, player_positions: List[Tuple], ball_positions: List[Tuple]) -> List[Tuple]:
        """分析投篮热点"""
        shot_locations = []

        for i, (player_pos, ball_pos) in enumerate(zip(player_positions, ball_positions)):
            if ball_pos and player_pos:
                player_center = ((player_pos[0] + player_pos[2]) / 2, (player_pos[1] + player_pos[3]) / 2)
                ball_center = ((ball_pos[0] + ball_pos[2]) / 2, (ball_pos[1] + ball_pos[3]) / 2)

                dist = np.linalg.norm(np.array(player_center) - np.array(ball_center))

                if dist < 50:
                    shot_locations.append((i, player_center))

        return shot_locations

    def estimate_hoop_position(self, frame_shape: Tuple[int, int]) -> Tuple[float, float]:
        """Estimate hoop position using court segmentation or heuristics."""
        h, w = frame_shape[:2]
        # In most basketball camera setups, the hoop is near center-top of the frame
        # Default heuristic: top 20%, center horizontal
        return (w * 0.5, h * 0.15)

    def get_court_zones(self, frame_shape: Tuple[int, int]) -> Dict[str, Tuple]:
        """Return approximate court zone boundaries for the frame.

        Returns dict with keys: 'paint_center', 'three_point_left', 'three_point_right',
        'three_point_top', 'mid_range_left', 'mid_range_right'
        Values: (x1, y1, x2, y2) tuples
        """
        h, w = frame_shape[:2]
        return {
            'paint': (int(w * 0.35), int(h * 0.05), int(w * 0.65), int(h * 0.40)),
            'three_point_left': (int(w * 0.05), int(h * 0.05), int(w * 0.35), int(h * 0.50)),
            'three_point_right': (int(w * 0.65), int(h * 0.05), int(w * 0.95), int(h * 0.50)),
            'mid_range_left': (int(w * 0.05), int(h * 0.05), int(w * 0.50), int(h * 0.45)),
            'mid_range_right': (int(w * 0.50), int(h * 0.05), int(w * 0.95), int(h * 0.45)),
        }

    def track_players_iou(self, prev_bboxes: List[Tuple], curr_bboxes: List[Tuple],
                          iou_threshold: float = 0.3) -> Dict[int, int]:
        """Simple IoU-based player tracking between consecutive frames.

        Returns: {prev_idx: curr_idx} mapping
        """
        if not prev_bboxes or not curr_bboxes:
            return {}

        mapping = {}
        used_curr = set()

        for pi, pb in enumerate(prev_bboxes):
            best_iou = iou_threshold
            best_ci = None
            for ci, cb in enumerate(curr_bboxes):
                if ci in used_curr:
                    continue
                iou = self._iou(pb, cb)
                if iou > best_iou:
                    best_iou = iou
                    best_ci = ci
            if best_ci is not None:
                mapping[pi] = best_ci
                used_curr.add(best_ci)

        return mapping

    @staticmethod
    def _iou(bbox_a: Tuple, bbox_b: Tuple) -> float:
        """Intersection over Union for two bounding boxes."""
        xa = max(bbox_a[0], bbox_b[0])
        ya = max(bbox_a[1], bbox_b[1])
        xb = min(bbox_a[2], bbox_b[2])
        yb = min(bbox_a[3], bbox_b[3])
        inter = max(0, xb - xa) * max(0, yb - ya)
        area_a = (bbox_a[2] - bbox_a[0]) * (bbox_a[3] - bbox_a[1])
        area_b = (bbox_b[2] - bbox_b[0]) * (bbox_b[3] - bbox_b[1])
        union = area_a + area_b - inter
        return inter / union if union > 0 else 0
