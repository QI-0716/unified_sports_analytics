"""
Basketball analytics engine — builds on top of BasketballDetector outputs.
Computes: shot detection, possession tracking, rebounds, fast breaks, player zones.
"""
import numpy as np
import cv2
from typing import List, Tuple, Dict, Optional, Any
from collections import defaultdict


class BasketballAnalytics:
    """Real-time basketball analytics on frame-by-frame detection data."""

    # Court zone definitions (ratio-based for flexibility)
    PAINT_DIST = 0.15       # paint area ~15% of court width
    THREE_PT_DIST = 0.35    # three-point line ~35% of court width from baseline

    def __init__(self):
        # --- accumulated stats ---
        self.reset()

    def reset(self):
        self.shot_attempts: List[Dict] = []        # detected shots
        self.possessions: List[Dict] = []           # possession changes
        self.rebounds: List[Dict] = []              # rebounds detected
        self.fast_breaks: List[Dict] = []           # fast breaks
        self.turnovers: int = 0
        self.fouls: int = 0

        # --- per-team accumulators ---
        self.team_stats: Dict[str, Dict] = defaultdict(lambda: {
            "shots": 0, "made": 0, "three_pt_shots": 0, "three_pt_made": 0,
            "off_rebounds": 0, "def_rebounds": 0, "fast_break_pts": 0,
            "paint_pts": 0, "mid_range_pts": 0, "blocks": 0, "steals": 0,
            "player_zones": defaultdict(lambda: {"paint": 0, "mid_range": 0, "three_point": 0}),
        })

        # --- frame-by-frame trackers ---
        self._prev_ball_pos: Optional[Tuple[float, float]] = None
        self._ball_trajectory: List[Tuple[float, float, int]] = []  # (x, y, frame_nbr)
        self._current_possession: Optional[str] = None  # team name
        self._possession_start_frame: int = 0
        self._shot_in_progress: bool = False
        self._shot_start_frame: int = 0
        self._last_shot_team: Optional[str] = None
        self._prev_player_positions: Dict[str, Tuple[float, float]] = {}  # player_id -> (x, y)
        self._hoop_estimated: Optional[Tuple[float, float]] = None
        self._ball_detected_count: int = 0
        self._player_count_history: List[int] = []  # per-frame player counts
        self._total_frames_processed: int = 0

    # ------------------------------------------------------------------
    # Per-frame update
    # ------------------------------------------------------------------
    def update(
        self,
        frame_nbr: int,
        frame_shape: Tuple[int, int],
        player_bboxes: List[Tuple[float, float, float, float]],
        player_teams: List[int],           # 0 = team1, 1 = team2
        ball_bbox: Optional[Tuple[float, float, float, float]],
        team_names: Tuple[str, str] = ("球队1", "球队2"),
        homography: Optional[np.ndarray] = None,
        fps: float = 30.0,
    ):
        """Feed one frame's detections into the analytics engine."""

        team1_name, team2_name = team_names
        h, w = frame_shape[:2]
        self._total_frames_processed += 1

        # Track actual player counts and ball detection
        self._player_count_history.append(len(player_bboxes))
        if ball_bbox is not None:
            self._ball_detected_count += 1

        if self._hoop_estimated is None:
            self._hoop_estimated = self._estimate_hoop(frame_shape)

        ball_center = None
        if ball_bbox is not None:
            bx1, by1, bx2, by2 = ball_bbox
            ball_center = ((bx1 + bx2) / 2, (by1 + by2) / 2)

        # --- Shot detection ---
        if ball_center is not None:
            self._ball_trajectory.append((ball_center[0], ball_center[1], frame_nbr))
            # Keep last 90 frames max (~3 seconds)
            if len(self._ball_trajectory) > 90:
                self._ball_trajectory.pop(0)

            self._detect_shot(frame_nbr, ball_center, player_bboxes, player_teams, team_names)

        # --- Possession tracking ---
        self._track_possession(frame_nbr, ball_center, player_bboxes, player_teams, team_names, fps)

        # --- Player zone tracking ---
        self._track_player_zones(player_bboxes, player_teams, team_names, frame_shape)

        # --- Rebound detection ---
        self._detect_rebounds(frame_nbr, ball_center, player_bboxes, player_teams, team_names)

        self._prev_ball_pos = ball_center

        # --- Blocks / Steals estimation ---
        self._detect_defensive_events(frame_nbr, ball_center, player_bboxes, player_teams, team_names)

    # ------------------------------------------------------------------
    # Shot Detection
    # ------------------------------------------------------------------
    def _detect_shot(self, frame_nbr: int, ball_center: Tuple[float, float],
                     player_bboxes: List, player_teams: List[int],
                     team_names: Tuple[str, str]):
        """Detect shot attempts via ball trajectory analysis."""
        if len(self._ball_trajectory) < 5:
            return

        recent = self._ball_trajectory[-10:]
        y_values = [p[1] for p in recent]

        # Ball moving upward (y decreasing) rapidly → possible shot
        if len(recent) >= 5:
            dy_start = y_values[-1] - y_values[-5]
            # Upward motion with speed
            if dy_start < -8 and not self._shot_in_progress:
                self._shot_in_progress = True
                self._shot_start_frame = frame_nbr
                # Determine which team is shooting
                self._last_shot_team = self._get_closest_team(ball_center, player_bboxes, player_teams, team_names)

        # Shot resolution: ball reaches apex or significant time passes
        if self._shot_in_progress:
            frames_since = frame_nbr - self._shot_start_frame
            if frames_since > 30:  # ~1 second max
                self._resolve_shot(frame_nbr, ball_center, team_names)

    def _resolve_shot(self, frame_nbr: int, ball_center: Tuple[float, float],
                      team_names: Tuple[str, str]):
        """Determine if the shot was made or missed."""
        hoop = self._hoop_estimated
        if hoop is None:
            self._shot_in_progress = False
            return

        bx, by = ball_center
        hx, hy = hoop
        dist_to_hoop = np.sqrt((bx - hx) ** 2 + (by - hy) ** 2)

        # Classify shot zone
        court_w = 940  # standard court px width estimate
        shot_dist = np.sqrt((bx - hx) ** 2 + (by - hy) ** 2)
        zone = "three_point" if shot_dist > court_w * 0.35 else ("paint" if shot_dist < court_w * 0.1 else "mid_range")

        # A ball near the hoop after a shot → likely made
        made = dist_to_hoop < 80

        shot = {
            "frame_nbr": frame_nbr,
            "team": self._last_shot_team or team_names[0],
            "made": made,
            "zone": zone,
            "position": (int(bx), int(by)),
        }
        self.shot_attempts.append(shot)

        team = shot["team"]
        self.team_stats[team]["shots"] += 1
        if made:
            self.team_stats[team]["made"] += 1
        if zone == "three_point":
            self.team_stats[team]["three_pt_shots"] += 1
            if made:
                self.team_stats[team]["three_pt_made"] += 1
        elif zone == "paint":
            if made:
                self.team_stats[team]["paint_pts"] += 2
        elif zone == "mid_range":
            if made:
                self.team_stats[team]["mid_range_pts"] += 2

        self._shot_in_progress = False

    # ------------------------------------------------------------------
    # Possession Tracking
    # ------------------------------------------------------------------
    def _track_possession(self, frame_nbr: int, ball_center, player_bboxes, player_teams, team_names, fps):
        """Track which team has possession."""
        if ball_center is None:
            return

        closest_team = self._get_closest_team(ball_center, player_bboxes, player_teams, team_names)
        if closest_team is None:
            return

        if self._current_possession != closest_team:
            if self._current_possession is not None:
                # Fast break check: ball moved from backcourt to frontcourt quickly
                if self._prev_ball_pos is not None:
                    bx, by = ball_center
                    px, py = self._prev_ball_pos
                    dist = np.sqrt((bx - px) ** 2 + (by - py) ** 2)
                    frames_since_change = frame_nbr - self._possession_start_frame
                    time_since = frames_since_change / fps if fps > 0 else 1
                    if time_since < 4 and dist > 200:
                        fb = {"frame_nbr": frame_nbr, "team": closest_team, "duration_sec": time_since}
                        self.fast_breaks.append(fb)

            self._current_possession = closest_team
            self._possession_start_frame = frame_nbr
            if len(self.possessions) < 500:
                self.possessions.append({
                    "frame_nbr": frame_nbr,
                    "team": closest_team,
                })

    # ------------------------------------------------------------------
    # Player Zone Tracking
    # ------------------------------------------------------------------
    def _track_player_zones(self, player_bboxes, player_teams, team_names, frame_shape):
        """Track which court zones players occupy."""
        h, w = frame_shape[:2]
        center_x = w / 2

        for bbox, team_idx in zip(player_bboxes, player_teams):
            x1, y1, x2, y2 = bbox
            px = (x1 + x2) / 2
            py = (y1 + y2) / 2

            dist_from_center = abs(px - center_x) / center_x

            team = team_names[team_idx] if team_idx < len(team_names) else team_names[0]
            if dist_from_center < self.PAINT_DIST:
                zone = "paint"
            elif dist_from_center < self.THREE_PT_DIST:
                zone = "mid_range"
            else:
                zone = "three_point"

            self.team_stats[team]["player_zones"][str(len(self.team_stats[team]["player_zones"]))][zone] += 1

    # ------------------------------------------------------------------
    # Rebound Detection
    # ------------------------------------------------------------------
    def _detect_rebounds(self, frame_nbr: int, ball_center, player_bboxes, player_teams, team_names):
        """Detect rebounds after missed shots."""
        if ball_center is None or not self.shot_attempts:
            return

        last_shot = self.shot_attempts[-1]
        if last_shot["made"]:
            return

        frames_after = frame_nbr - last_shot["frame_nbr"]
        if not (5 < frames_after < 40):
            return

        shooting_team = last_shot["team"]
        rebound_team = self._get_closest_team(ball_center, player_bboxes, player_teams, team_names)
        if rebound_team is None:
            return

        # Avoid double-counting same rebound
        if self.rebounds and self.rebounds[-1].get("frame_nbr", 0) > frame_nbr - 20:
            return

        reb_type = "offensive" if rebound_team == shooting_team else "defensive"
        self.rebounds.append({
            "frame_nbr": frame_nbr,
            "team": rebound_team,
            "type": reb_type,
        })
        if reb_type == "offensive":
            self.team_stats[rebound_team]["off_rebounds"] += 1
        else:
            self.team_stats[rebound_team]["def_rebounds"] += 1

    # ------------------------------------------------------------------
    # Final stats assembly
    # ------------------------------------------------------------------
    def get_stats(self, team1_name: str = "球队1", team2_name: str = "球队2",
                  total_frames: int = 0, duration_seconds: float = 0) -> Dict[str, Any]:
        """Assemble final statistics dict for reporting."""
        shot_count = len(self.shot_attempts)
        made_shots = sum(1 for s in self.shot_attempts if s["made"])
        three_pt = [s for s in self.shot_attempts if s.get("zone") == "three_point"]
        three_pt_made = sum(1 for s in three_pt if s["made"])

        # Per team break-downs
        t1 = self.team_stats.get(team1_name, {})
        t2 = self.team_stats.get(team2_name, {})

        def _sum_zone(team_dict, zone):
            zones = team_dict.get("player_zones", {})
            return sum(z.get(zone, 0) for z in zones.values())

        stats = {
            "team1_name": team1_name,
            "team2_name": team2_name,
            # General — computed from actual tracking, not placeholders
            "total_frames": total_frames,
            "total_frames_processed": self._total_frames_processed or total_frames,
            "duration_seconds": duration_seconds,
            "avg_player_count": round(sum(self._player_count_history) / max(len(self._player_count_history), 1), 1),
            "max_player_count": max(self._player_count_history) if self._player_count_history else 0,
            "min_player_count": min(self._player_count_history) if self._player_count_history else 0,
            "ball_detected_frames": self._ball_detected_count,
            "total_player_detections": sum(self._player_count_history),
            # Shooting
            "shot_count": shot_count,
            "made_shots": made_shots,
            "shooting_percentage": round(made_shots / shot_count * 100, 1) if shot_count > 0 else 0,
            "three_point_shots": len(three_pt),
            "made_three_points": three_pt_made,
            "three_point_pct": round(three_pt_made / len(three_pt) * 100, 1) if three_pt else 0,
            # By team
            "team1_shots": t1.get("shots", 0),
            "team1_made": t1.get("made", 0),
            "team1_three_shots": t1.get("three_pt_shots", 0),
            "team1_made_three": t1.get("three_pt_made", 0),
            "team2_shots": t2.get("shots", 0),
            "team2_made": t2.get("made", 0),
            "team2_three_shots": t2.get("three_pt_shots", 0),
            "team2_made_three": t2.get("three_pt_made", 0),
            # Rebounds
            "offensive_rebounds": sum(r["type"] == "offensive" for r in self.rebounds),
            "defensive_rebounds": sum(r["type"] == "defensive" for r in self.rebounds),
            "total_rebounds": len(self.rebounds),
            "team1_offensive_rebounds": t1.get("off_rebounds", 0),
            "team1_defensive_rebounds": t1.get("def_rebounds", 0),
            "team2_offensive_rebounds": t2.get("off_rebounds", 0),
            "team2_defensive_rebounds": t2.get("def_rebounds", 0),
            # Other — computed from tracking
            "pass_count": len(self.possessions),
            "fast_break_count": len(self.fast_breaks),
            "turnovers": self.turnovers,
            "blocks": t1.get("blocks", 0) + t2.get("blocks", 0),
            "steals": t1.get("steals", 0) + t2.get("steals", 0),
            "fouls": self.fouls,
            # Per-team fast breaks (count by team attribution)
            "team1_fast_breaks": sum(1 for fb in self.fast_breaks if fb.get("team") == team1_name),
            "team2_fast_breaks": sum(1 for fb in self.fast_breaks if fb.get("team") == team2_name),
            # Player activity zones
            "player_activity_zones": {
                "paint": _sum_zone(t1, "paint") + _sum_zone(t2, "paint"),
                "mid_range": _sum_zone(t1, "mid_range") + _sum_zone(t2, "mid_range"),
                "three_point": _sum_zone(t1, "three_point") + _sum_zone(t2, "three_point"),
            },
            # Shot locations for chart
            "shot_locations": [
                {"x": s["position"][0], "y": s["position"][1], "made": s["made"], "zone": s.get("zone", "mid_range")}
                for s in self.shot_attempts
            ],
            "key_events": {
                "shots": [(s["frame_nbr"], s["team"]) for s in self.shot_attempts],
                "fast_breaks": [(f["frame_nbr"], f["team"]) for f in self.fast_breaks],
                "rebounds": [(r["frame_nbr"], r["type"]) for r in self.rebounds],
            },
        }
        return stats

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _get_closest_team(self, point: Tuple[float, float], player_bboxes: List,
                          player_teams: List[int], team_names: Tuple[str, str]) -> Optional[str]:
        """Return the team name of the player closest to the given point."""
        px, py = point
        min_dist = float("inf")
        closest_team_idx = None

        for bbox, team_idx in zip(player_bboxes, player_teams):
            x1, y1, x2, y2 = bbox
            cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
            dist = np.sqrt((px - cx) ** 2 + (py - cy) ** 2)
            if dist < min_dist:
                min_dist = dist
                closest_team_idx = team_idx

        if closest_team_idx is None:
            return None
        return team_names[closest_team_idx] if closest_team_idx < len(team_names) else team_names[0]

    def _detect_defensive_events(self, frame_nbr: int, ball_center, player_bboxes, player_teams, team_names):
        """Estimate blocks and steals from defensive proximity to ball/shooter.

        Block: defender within 60px of ball during shot resolution.
        Steal: possession change when ball is near opponent players (not during shot)."""
        if ball_center is None or not player_bboxes:
            return

        bx, by = ball_center

        # Blocks: check during active shot attempt
        if self._shot_in_progress and self._last_shot_team:
            for bbox, team_idx in zip(player_bboxes, player_teams):
                team = team_names[team_idx] if team_idx < len(team_names) else team_names[0]
                if team == self._last_shot_team:
                    continue  # same team player
                x1, y1, x2, y2 = bbox
                cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
                dist = np.sqrt((bx - cx) ** 2 + (by - cy) ** 2)
                if dist < 60:
                    self.team_stats[team]["blocks"] += 1
                    break  # count once per frame

        # Steals: possession disruption near opponent
        if self._current_possession:
            opp_team = team_names[1] if self._current_possession == team_names[0] else team_names[0]
            for bbox, team_idx in zip(player_bboxes, player_teams):
                team = team_names[team_idx] if team_idx < len(team_names) else team_names[0]
                if team != opp_team:
                    continue
                x1, y1, x2, y2 = bbox
                cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
                dist = np.sqrt((bx - cx) ** 2 + (by - cy) ** 2)
                # Close defender to ball without shot = potential steal
                if dist < 40:
                    self.team_stats[team]["steals"] += 1
                    break

    @staticmethod
    def _estimate_hoop(frame_shape: Tuple[int, int]) -> Tuple[float, float]:
        """Estimate hoop position — top-center of the frame."""
        h, w = frame_shape[:2]
        return (w / 2, h * 0.2)

    @staticmethod
    def _circle_difference(bbox: Tuple[float, float, float, float]) -> float:
        """Compute how close a bbox is to a circle (1 = perfect circle)."""
        x1, y1, x2, y2 = bbox
        w = x2 - x1
        h = y2 - y1
        if max(w, h) == 0:
            return 0.0
        return min(w, h) / max(w, h)
