import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from typing import List, Tuple, Dict, Optional


class Visualizer:
    @staticmethod
    def draw_bboxes(frame: np.ndarray, bboxes: List[Tuple], labels: List[str] = None, 
                    colors: List[Tuple] = None, confidences: List[float] = None) -> np.ndarray:
        """绘制边界框"""
        output_frame = frame.copy()
        
        if colors is None:
            colors = [(0, 255, 0)] * len(bboxes)
        
        for i, bbox in enumerate(bboxes):
            x1, y1, x2, y2 = bbox
            color = colors[i]
            cv2.rectangle(output_frame, (int(x1), int(y1)), (int(x2), int(y2)), color, 2)
            
            if labels:
                label = labels[i]
                if confidences:
                    label = f"{label} {confidences[i]:.2f}"
                
                Visualizer.draw_text(output_frame, label, (int(x1), int(y1) - 10), color)
        
        return output_frame
    
    @staticmethod
    def draw_text(frame: np.ndarray, text: str, pos: Tuple[int, int], color: Tuple[int, int, int], 
                  font_size: int = 16) -> np.ndarray:
        """绘制文本（支持中文）"""
        try:
            img_pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(img_pil)
            
            font_paths = [
                "C:/Windows/Fonts/simhei.ttf",
                "C:/Windows/Fonts/msyh.ttc",
                "C:/Windows/Fonts/simsun.ttc"
            ]
            
            font = None
            for font_path in font_paths:
                if os.path.exists(font_path):
                    try:
                        font = ImageFont.truetype(font_path, font_size, encoding="utf-8")
                        break
                    except:
                        continue
            
            if font is None:
                font = ImageFont.load_default()
            
            draw.text(pos, text, fill=tuple(color[::-1]), font=font)
            return cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
        except:
            cv2.putText(frame, text, pos, cv2.FONT_HERSHEY_SIMPLEX, font_size / 20, color, 2)
            return frame
    
    @staticmethod
    def draw_heatmap(player_positions: List[Tuple], map_shape: Tuple[int, int], 
                     color_bgr: Tuple[int, int, int] = (0, 0, 255)) -> Optional[np.ndarray]:
        """生成热力图"""
        if not player_positions:
            return None
        
        heatmap = np.zeros((map_shape[0], map_shape[1]), dtype=np.float32)
        
        for _, x, y in player_positions:
            ix, iy = int(x), int(y)
            if 0 <= ix < map_shape[1] and 0 <= iy < map_shape[0]:
                heatmap[iy, ix] += 1
        
        if heatmap.max() == 0:
            return None
        
        heatmap = heatmap / heatmap.max()
        heatmap = cv2.GaussianBlur(heatmap, (15, 15), 8)
        heatmap = heatmap / heatmap.max()
        
        heatmap_normalized = (heatmap * 255).astype(np.uint8)
        heatmap_colored = cv2.applyColorMap(heatmap_normalized, cv2.COLORMAP_JET)
        
        return heatmap_colored
    
    @staticmethod
    def draw_tactical_map(tactical_map: np.ndarray, player_positions: Dict[str, List[Tuple]], 
                          ball_position: Optional[Tuple] = None, 
                          team_colors: Dict[str, Tuple] = None) -> np.ndarray:
        """绘制战术地图"""
        output_map = tactical_map.copy()
        
        if team_colors is None:
            team_colors = {
                'team1': (255, 0, 0),
                'team2': (0, 0, 255)
            }
        
        for team, positions in player_positions.items():
            color = team_colors.get(team, (255, 255, 255))
            for _, x, y in positions[-20:]:  # 只显示最近20个位置
                cv2.circle(output_map, (int(x), int(y)), 5, color, -1)
                cv2.circle(output_map, (int(x), int(y)), 6, (0, 0, 0), 1)
        
        if ball_position:
            cv2.circle(output_map, (int(ball_position[0]), int(ball_position[1])), 
                       8, (0, 0, 255), -1)
            cv2.circle(output_map, (int(ball_position[0]), int(ball_position[1])), 
                       10, (0, 0, 0), 2)
        
        return output_map
    
    @staticmethod
    def draw_trajectory(frame: np.ndarray, trajectory: List[Tuple], 
                        color: Tuple[int, int, int] = (0, 0, 255), 
                        thickness: int = 2) -> np.ndarray:
        """绘制轨迹"""
        if len(trajectory) < 2:
            return frame
        
        output_frame = frame.copy()
        points = np.array(trajectory, dtype=np.int32).reshape((-1, 1, 2))
        cv2.polylines(output_frame, [points], isClosed=False, color=color, thickness=thickness)
        
        return output_frame
    
    @staticmethod
    def draw_stats(frame: np.ndarray, stats: Dict[str, str], 
                   position: Tuple[int, int] = (10, 10), 
                   font_size: int = 14) -> np.ndarray:
        """绘制统计信息"""
        output_frame = frame.copy()
        y_offset = 0
        
        for key, value in stats.items():
            text = f"{key}: {value}"
            cv2.putText(output_frame, text, (position[0], position[1] + y_offset), 
                       cv2.FONT_HERSHEY_SIMPLEX, font_size / 20, (255, 255, 255), 2)
            y_offset += 30
        
        return output_frame

    @staticmethod
    def draw_shot_chart(court_bg: np.ndarray, shot_locations: List[Dict],
                        court_size: Tuple[int, int] = (940, 500)) -> Optional[np.ndarray]:
        """Draw a basketball shot chart with made/missed markers.

        shot_locations: list of dicts with keys 'x', 'y', 'made' (bool)
        Returns BGR image
        """
        if not shot_locations:
            return None

        # Create a clean court canvas
        if court_bg is not None:
            canvas = cv2.resize(court_bg, court_size)
        else:
            canvas = np.ones((court_size[1], court_size[0], 3), dtype=np.uint8) * 240

        for shot in shot_locations:
            x = int(shot.get("x", 0))
            y = int(shot.get("y", 0))
            made = shot.get("made", False)
            color = (0, 255, 0) if made else (0, 0, 255)  # green=made, red=missed
            marker = cv2.MARKER_CROSS if made else cv2.MARKER_TILTED_CROSS
            cv2.drawMarker(canvas, (x % court_size[0], y % court_size[1]),
                          color, markerType=marker, markerSize=10, thickness=2)

        # Add legend
        cv2.putText(canvas, "O=命中  X=未中", (10, court_size[1] - 10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
        return canvas

    @staticmethod
    def draw_event_timeline_html(events: Dict[str, List], total_frames: int,
                                 sport_type: str = "football") -> str:
        """Generate an HTML event timeline visualization.

        events: dict with keys like 'shots', 'passes', 'serves', 'spikes', 'blocks'
                Each value is a list of (frame_nbr, ...) tuples
        Returns: HTML string for use in st.markdown(..., unsafe_allow_html=True)
        """
        if not events or total_frames <= 0:
            return "<p style='color:#999'>暂无事件数据</p>"

        event_colors = {
            "passes": "#4CAF50",
            "shots": "#F44336",
            "dangerous_attacks": "#FF9800",
            "serves": "#9C27B0",
            "spikes": "#FF5722",
            "blocks": "#3F51B5",
            "fast_breaks": "#00BCD4",
            "rebounds": "#795548",
            "receives": "#8BC34A",
            "sets": "#FFEB3B",
        }

        # Build a simple inline SVG timeline
        width = 800
        height = 80
        margin = 40

        svg_parts = [f'<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg">']
        svg_parts.append(f'<rect width="{width}" height="{height}" fill="#f5f5f5" rx="5"/>')

        # Base line
        svg_parts.append(f'<line x1="{margin}" y1="{height/2}" x2="{width-margin}" y2="{height/2}" stroke="#ccc" stroke-width="2"/>')

        # Event markers
        y_offset = 0
        for event_type, evt_list in events.items():
            color = event_colors.get(event_type, "#999")
            for evt in evt_list[:200]:  # cap at 200 markers
                frame_nbr = evt[0] if isinstance(evt, tuple) else evt
                x = margin + (frame_nbr / total_frames) * (width - 2 * margin)
                y = height / 2 + y_offset * 12
                svg_parts.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="4" fill="{color}" opacity="0.8">'
                                f'<title>{event_type} @ frame {frame_nbr}</title></circle>')
            y_offset = (y_offset + 1) % 3

        svg_parts.append('</svg>')

        # Legend
        legend_parts = ["<div style='margin-top:8px;'>"]
        for etype, color in event_colors.items():
            if etype in events:
                legend_parts.append(
                    f'<span style="display:inline-block;margin-right:12px;">'
                    f'<span style="display:inline-block;width:12px;height:12px;background:{color};'
                    f'border-radius:50%;margin-right:4px;"></span>{etype}'
                    f'</span>')
        legend_parts.append("</div>")

        return "".join(svg_parts) + "\n" + "".join(legend_parts)

    @staticmethod
    def draw_volleyball_court(court_size: Tuple[int, int] = (600, 400),
                              actions: List[Dict] = None) -> np.ndarray:
        """Draw a simplified volleyball court with action heatmap overlay."""
        canvas = np.ones((court_size[1], court_size[0], 3), dtype=np.uint8) * 240

        w, h = court_size
        # Court outline
        cv2.rectangle(canvas, (20, 20), (w - 20, h - 20), (0, 0, 0), 2)
        # Net (center line)
        cv2.line(canvas, (20, h // 2), (w - 20, h // 2), (128, 0, 128), 2)
        # Attack lines
        cv2.line(canvas, (20, h // 4), (w - 20, h // 4), (0, 0, 0), 1, cv2.LINE_DASH)
        cv2.line(canvas, (20, 3 * h // 4), (w - 20, 3 * h // 4), (0, 0, 0), 1, cv2.LINE_DASH)

        # Label zones
        cv2.putText(canvas, "进攻区", (w // 2 - 30, h // 8), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
        cv2.putText(canvas, "防守区", (w // 2 - 30, 3 * h // 8), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
        cv2.putText(canvas, "防守区", (w // 2 - 30, 5 * h // 8), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
        cv2.putText(canvas, "进攻区", (w // 2 - 30, 7 * h // 8), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)

        # Plot actions if provided
        if actions:
            for action in actions:
                bbox = action.get("bbox", None)
                action_type = action.get("action", "unknown")
                if bbox:
                    x = int((bbox[0] + bbox[2]) / 2 * w / 800)  # scale to court
                    y = int((bbox[1] + bbox[3]) / 2 * h / 600)
                    color_map = {
                        "serve": (255, 0, 255), "spike": (0, 165, 255),
                        "block": (128, 0, 128), "receive": (0, 255, 0),
                        "set": (255, 255, 0), "ball": (0, 0, 255),
                    }
                    color = color_map.get(action_type, (100, 100, 100))
                    cv2.circle(canvas, (min(max(x, 25), w - 25), min(max(y, 25), h - 25)),
                              4, color, -1)

        return canvas

import os
