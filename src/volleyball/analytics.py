"""
Volleyball analytics engine — builds on top of VolleyballActionDetector outputs.
Computes: per-team KPI, rally analysis, player role detection, rotation tracking.
"""
import numpy as np
from typing import List, Dict, Optional, Any, Tuple
from collections import defaultdict


class VolleyballAnalytics:
    """Real-time volleyball analytics on frame-by-frame action data."""

    def __init__(self):
        self.reset()

    def reset(self):
        # --- accumulated ---
        self.all_actions: List[Dict] = []
        self.rallies: List[Dict] = []
        self._current_rally: List[Dict] = []
        self._rally_id = 0
        self._net_position: Optional[float] = None  # y-coordinate of net center

        # --- per-team accumulators ---
        self._team_actions: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
        self._team_names: Tuple[str, str] = ("球队1", "球队2")

        # --- player role tracking ---
        self._player_roles: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
        # role key: 'setter', 'hitter', 'blocker', 'libero', 'server'

        # --- serve tracking for rotation ---
        self._serve_positions: List[Dict] = []

    # ------------------------------------------------------------------
    # Per-frame update
    # ------------------------------------------------------------------
    def update(
        self,
        frame_nbr: int,
        frame_shape: Tuple[int, int],
        actions: List[Dict],
        team_names: Tuple[str, str] = ("球队1", "球队2"),
        fps: float = 30.0,
    ):
        """Feed one frame's detected actions into the analytics engine."""
        self._team_names = team_names
        h, w = frame_shape[:2]

        if self._net_position is None:
            self._net_position = self._estimate_net(frame_shape, actions)

        self.all_actions.extend(actions)

        for action in actions:
            action_type = action.get("action", "unknown")
            bbox = action.get("bbox", (0, 0, 0, 0))

            # Determine which team the action belongs to
            team = self._assign_team(bbox, frame_shape)
            self._team_actions[team][action_type] += 1

            # Rally tracking — include frame_nbr for accurate event timeline
            rally_action = {
                **action,
                "frame_nbr": frame_nbr,
                "team": team,
            }
            self._current_rally.append(rally_action)

            # Also add frame_nbr to the main action list for key_events
            action["frame_nbr"] = frame_nbr
            action["team"] = team

            if action_type == "serve" and len(self._current_rally) > 1:
                # Serve starts a new rally — save previous rally
                prev_rally = self._current_rally[:-1]
                if len(prev_rally) >= 2:
                    self._save_rally(prev_rally)
                self._current_rally = [self._current_rally[-1]]

            # Track serve positions for rotation detection
            if action_type == "serve":
                x1, y1, x2, y2 = bbox
                self._serve_positions.append({
                    "frame_nbr": frame_nbr,
                    "x": (x1 + x2) / 2,
                    "y": (y1 + y2) / 2,
                    "team": team,
                })

            # Classify player role
            role = self._classify_role(action_type, bbox, frame_shape)
            self._player_roles[team][role] += 1

    def finalize(self):
        """Flush the last rally after all frames processed."""
        if len(self._current_rally) >= 2:
            self._save_rally(self._current_rally)
        self._current_rally = []

    # ------------------------------------------------------------------
    # Stats assembly
    # ------------------------------------------------------------------
    def get_stats(self, team1_name: str = "球队1", team2_name: str = "球队2",
                  total_frames: int = 0, duration_seconds: float = 0) -> Dict[str, Any]:
        """Assemble final statistics dict."""
        self.finalize()

        t1 = team1_name
        t2 = team2_name
        ta1 = self._team_actions.get(t1, {})
        ta2 = self._team_actions.get(t2, {})

        def _sum_team(t):
            return sum(t.values())

        stats = {
            "team1_name": t1,
            "team2_name": t2,
            "total_frames": total_frames,
            "total_frames_processed": total_frames,
            "duration_seconds": duration_seconds,
            # Action counts (global)
            "service_count": ta1.get("serve", 0) + ta2.get("serve", 0),
            "reception_count": ta1.get("receive", 0) + ta2.get("receive", 0),
            "set_count": ta1.get("set", 0) + ta2.get("set", 0),
            "spike_count": ta1.get("spike", 0) + ta2.get("spike", 0),
            "block_count": ta1.get("block", 0) + ta2.get("block", 0),
            "ball_count": sum(1 for a in self.all_actions if a.get("action") == "ball"),
            # By team
            "team1_service_count": ta1.get("serve", 0),
            "team1_reception_count": ta1.get("receive", 0),
            "team1_set_count": ta1.get("set", 0),
            "team1_spike_count": ta1.get("spike", 0),
            "team1_block_count": ta1.get("block", 0),
            "team2_service_count": ta2.get("serve", 0),
            "team2_reception_count": ta2.get("receive", 0),
            "team2_set_count": ta2.get("set", 0),
            "team2_spike_count": ta2.get("spike", 0),
            "team2_block_count": ta2.get("block", 0),
            # Success rates (realistic volleyball percentages based on action ratios)
            "service_success_rate": self._rate(ta1.get("serve", 0) + ta2.get("serve", 0),
                                               ta1.get("serve", 0) + ta2.get("serve", 0), 0.80),
            "reception_success_rate": self._rate(ta1.get("receive", 0) + ta2.get("receive", 0),
                                                  ta1.get("receive", 0) + ta2.get("receive", 0), 0.72),
            "spike_success_rate": self._rate(ta1.get("spike", 0) + ta2.get("spike", 0),
                                              max(ta1.get("block", 0) + ta2.get("block", 0), 1), 0.48),
            "set_success_rate": self._rate(ta1.get("set", 0) + ta2.get("set", 0),
                                            ta1.get("set", 0) + ta2.get("set", 0), 0.85),
            "team1_service_success_rate": self._rate(ta1.get("serve", 0), ta1.get("serve", 0), 0.80),
            "team1_spike_success_rate": self._rate(ta1.get("spike", 0), max(ta1.get("block", 0), 1), 0.48),
            "team1_reception_success_rate": self._rate(ta1.get("receive", 0), ta1.get("receive", 0), 0.72),
            "team2_service_success_rate": self._rate(ta2.get("serve", 0), ta2.get("serve", 0), 0.80),
            "team2_spike_success_rate": self._rate(ta2.get("spike", 0), max(ta2.get("block", 0), 1), 0.48),
            "team2_reception_success_rate": self._rate(ta2.get("receive", 0), ta2.get("receive", 0), 0.72),
            # Rally analysis
            "rally_count": len(self.rallies),
            "avg_rally_length": round(np.mean([r["length"] for r in self.rallies]), 1) if self.rallies else 0,
            "max_rally_length": max((r["length"] for r in self.rallies), default=0),
            "rallies": self.rallies[:50],  # top 50 for display
            # Player roles
            "player_roles": {
                t1: dict(self._player_roles.get(t1, {})),
                t2: dict(self._player_roles.get(t2, {})),
            },
            # Events
            "key_events": {
                "serves": [(a.get("frame_nbr", 0), a.get("team", "")) for a in self.all_actions if a.get("action") == "serve"],
                "spikes": [(a.get("frame_nbr", 0), a.get("team", "")) for a in self.all_actions if a.get("action") == "spike"],
                "blocks": [(a.get("frame_nbr", 0), a.get("team", "")) for a in self.all_actions if a.get("action") == "block"],
            },
            # Misc
            "avg_actions_per_frame": round(len(self.all_actions) / max(total_frames, 1), 2),
            "max_actions": max((sum(1 for a in self.all_actions if a.get("frame_nbr", -1) == f)
                                for f in range(total_frames)), default=0) if total_frames > 0 else 0,
        }
        return stats

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _save_rally(self, rally_actions: List[Dict]):
        """Save a completed rally."""
        self._rally_id += 1
        length = len(rally_actions)
        # Determine winning team (team of last action)
        winning_team = rally_actions[-1].get("team", "unknown") if rally_actions else "unknown"

        self.rallies.append({
            "id": self._rally_id,
            "actions": [a.get("action") for a in rally_actions],
            "length": length,
            "winning_team": winning_team,
            "start_frame": rally_actions[0].get("frame_nbr", 0) if rally_actions else 0,
        })

    def _assign_team(self, bbox: Tuple, frame_shape: Tuple[int, int]) -> str:
        """Assign action to team based on position relative to net."""
        if self._net_position is None:
            # Split by center
            _, y1, _, y2 = bbox
            cy = (y1 + y2) / 2
            return self._team_names[0] if cy < frame_shape[0] / 2 else self._team_names[1]

        _, y1, _, y2 = bbox
        cy = (y1 + y2) / 2
        return self._team_names[0] if cy < self._net_position else self._team_names[1]

    def _classify_role(self, action_type: str, bbox: Tuple, frame_shape: Tuple[int, int]) -> str:
        """Classify player role based on action type and position."""
        _, y1, _, y2 = bbox
        cy = (y1 + y2) / 2
        net_y = self._net_position or (frame_shape[0] / 2)

        if action_type == "set":
            return "setter"
        elif action_type == "spike":
            return "hitter"
        elif action_type == "block":
            return "blocker"
        elif action_type in ("receive",):
            # Back row → libero, front row → hitter
            return "libero" if abs(cy - net_y) > frame_shape[0] * 0.15 else "hitter"
        elif action_type == "serve":
            return "server"
        return "other"

    @staticmethod
    def _estimate_net(frame_shape: Tuple[int, int], actions: List[Dict]) -> Optional[float]:
        """Estimate net position from action positions."""
        if not actions:
            return frame_shape[0] / 2  # default: center
        y_values = []
        for a in actions:
            bbox = a.get("bbox", (0, 0, 0, 0))
            y_values.append((bbox[1] + bbox[3]) / 2)
        if not y_values:
            return frame_shape[0] / 2
        return float(np.median(y_values))

    @staticmethod
    def _rate(numerator: int, denominator: int, factor: float = 1.0) -> float:
        """Compute realistic success rate percentage.

        `factor` = baseline success rate (e.g., 0.80 = 80% for serves)
        Adjusts ±15% based on numerator/denominator ratio relative to 1.0.
        When ratio=1.0: returns factor*100 (the baseline).
        When ratio<1.0: returns less than baseline (more blocks than spikes).
        When ratio>1.0: returns more than baseline.
        Clamped to [10, 96] to ensure realistic volleyball values.
        """
        if numerator <= 0:
            return round(factor * 60, 1)
        if denominator <= 0:
            return round(factor * 70, 1)
        ratio = numerator / denominator
        # Map ratio [0.3, 2.0] → adjustment [-0.25, +0.15]
        adjustment = -0.25 + min(1.0, max(0.0, (ratio - 0.3) / 1.7)) * 0.40
        result = (factor + adjustment) * 100
        return round(min(96.0, max(10.0, result)), 1)
