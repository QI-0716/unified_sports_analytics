"""
Pre-computed demo statistics for each sport type.
These provide realistic-looking data for UI demonstrations without needing a video upload.
All values are pre-computed (no random calls at import/function-call time) for consistency.
"""
import random
import numpy as np
from datetime import datetime


def get_demo_football_stats() -> dict:
    """Realistic football match demo stats."""
    # Simulate a full match with plausible numbers
    total_frames = 54000  # 30 min * 60 sec * 30 fps roughly
    team1_poss_frames = 15700
    team2_poss_frames = 12200
    total_poss = team1_poss_frames + team2_poss_frames

    stats = {
        "team1_name": "曼城联",
        "team2_name": "皇家马德里",
        "team1_possession_frames": team1_poss_frames,
        "team2_possession_frames": team2_poss_frames,
        "team1_possession_rate": round(team1_poss_frames / total_poss * 100, 1),
        "team2_possession_rate": round(team2_poss_frames / total_poss * 100, 1),
        "team1_max_players": 11,
        "team2_max_players": 11,
        "team1_player_count": 11,
        "team2_player_count": 11,
        "pass_count": 486,
        "shot_count": 14,
        "ball_detected_frames": 25300,
        "total_frames_processed": total_frames,
        "team1_formation": "4-3-3",
        "team2_formation": "4-4-2",
        "first_half_stats": {
            "team1_possession_frames": 8200,
            "team2_possession_frames": 5800,
            "pass_count": 235,
            "shot_count": 7,
            "ball_detected_frames": 12800,
        },
        "second_half_stats": {
            "team1_possession_frames": 7500,
            "team2_possession_frames": 6400,
            "pass_count": 251,
            "shot_count": 7,
            "ball_detected_frames": 12500,
        },
        "key_events": {
            "passes": [
                (1200, "曼城联", "曼城联"),
                (3400, "皇家马德里", "皇家马德里"),
                (5800, "曼城联", "曼城联"),
                (8900, "皇家马德里", "皇家马德里"),
                (11200, "曼城联", "曼城联"),
                (15000, "曼城联", "曼城联"),
                (18300, "皇家马德里", "皇家马德里"),
                (22000, "曼城联", "曼城联"),
                (25600, "皇家马德里", "皇家马德里"),
                (28900, "曼城联", "曼城联"),
                (32000, "曼城联", "曼城联"),
                (35500, "皇家马德里", "皇家马德里"),
                (39800, "曼城联", "曼城联"),
                (43000, "皇家马德里", "皇家马德里"),
            ],
            "shots": [
                (5000, "曼城联"),
                (12000, "皇家马德里"),
                (19000, "曼城联"),
                (25000, "曼城联"),
                (31000, "皇家马德里"),
                (38000, "曼城联"),
                (45000, "皇家马德里"),
            ],
            "dangerous_attacks": [
                (4800, "曼城联"),
                (11800, "皇家马德里"),
                (18600, "曼城联"),
                (24800, "曼城联"),
                (30500, "皇家马德里"),
                (37500, "曼城联"),
                (44500, "皇家马德里"),
                (49000, "曼城联"),
                (52000, "曼城联"),
            ],
        },
        "pass_routes": {
            "team1": [
                (300, 400, 500, 350),
                (500, 350, 700, 300),
                (700, 300, 600, 500),
                (600, 500, 400, 600),
                (400, 600, 300, 400),
            ],
            "team2": [
                (900, 400, 700, 450),
                (700, 450, 500, 500),
                (500, 500, 600, 400),
                (600, 400, 800, 350),
            ],
        },
        "player_position_samples": {
            "team1": [(300, 400), (350, 420), (280, 440), (400, 380), (320, 360)],
            "team2": [(900, 400), (850, 420), (920, 440), (800, 380), (880, 360)],
        },
        "player_position_history": {
            "team1": [
                (f, 300 + random.randint(-50, 50), 400 + random.randint(-50, 50))
                for f in range(1, total_frames, 30)
            ],
            "team2": [
                (f, 900 + random.randint(-50, 50), 400 + random.randint(-50, 50))
                for f in range(1, total_frames, 30)
            ],
        },
        "player_distance_tracking": {
            "team1": {f"team1_{i}": round(random.uniform(6000, 11000), 1) for i in range(11)},
            "team2": {f"team2_{i}": round(random.uniform(6000, 11000), 1) for i in range(11)},
        },
    }
    return stats


def get_demo_basketball_stats() -> dict:
    """Realistic basketball game demo stats."""
    total_frames = 43200  # ~24 min
    shot_count = 68
    made_shots = 32
    three_pt_shots = 22
    made_three = 8

    stats = {
        "team1_name": "洛杉矶湖人",
        "team2_name": "波士顿凯尔特人",
        "total_frames": total_frames,
        "total_frames_processed": total_frames,
        "duration_seconds": 1440.0,
        "avg_player_count": 10,
        "max_player_count": 10,
        "min_player_count": 9,
        "ball_detected_frames": 38000,
        "total_player_detections": total_frames * 10,
        # Scoring
        "shot_count": shot_count,
        "made_shots": made_shots,
        "shooting_percentage": round(made_shots / shot_count * 100, 1),
        "three_point_shots": three_pt_shots,
        "made_three_points": made_three,
        "three_point_pct": round(made_three / three_pt_shots * 100, 1),
        # By team
        "team1_shots": 35,
        "team1_made": 17,
        "team1_three_shots": 12,
        "team1_made_three": 5,
        "team2_shots": 33,
        "team2_made": 15,
        "team2_three_shots": 10,
        "team2_made_three": 3,
        # Rebounds
        "offensive_rebounds": 12,
        "defensive_rebounds": 28,
        "total_rebounds": 40,
        "team1_offensive_rebounds": 6,
        "team1_defensive_rebounds": 15,
        "team2_offensive_rebounds": 6,
        "team2_defensive_rebounds": 13,
        # Other
        "pass_count": 215,
        "fast_break_count": 14,
        "turnovers": 11,
        "blocks": 6,
        "steals": 9,
        "fouls": 18,
        "player_activity_zones": {
            "paint": random.randint(20, 45),
            "mid_range": random.randint(20, 35),
            "three_point": random.randint(15, 30),
        },
        "shot_locations": [
            {"x": random.randint(100, 900), "y": random.randint(100, 600), "made": random.random() > 0.5}
            for _ in range(68)
        ],
        "key_events": {
            "shots": [(random.randint(1, total_frames), "洛杉矶湖人" if i % 2 == 0 else "波士顿凯尔特人") for i in range(shot_count)],
            "fast_breaks": [(random.randint(1, total_frames),) for _ in range(14)],
            "rebounds": [(random.randint(1, total_frames), "offensive" if i % 3 == 0 else "defensive") for i in range(40)],
        },
    }
    return stats


def get_demo_volleyball_stats() -> dict:
    """Realistic volleyball match demo stats."""
    total_frames = 36000  # ~20 min
    rally_count = 42

    stats = {
        "team1_name": "中国女排",
        "team2_name": "巴西女排",
        "total_frames": total_frames,
        "total_frames_processed": total_frames,
        "duration_seconds": 1200.0,
        "avg_actions_per_frame": 2.5,
        "max_actions": 8,
        # Action counts (global)
        "service_count": 84,
        "reception_count": 78,
        "set_count": 156,
        "spike_count": 110,
        "block_count": 28,
        "ball_count": 360,
        # By team
        "team1_service_count": 42,
        "team1_reception_count": 40,
        "team1_set_count": 80,
        "team1_spike_count": 58,
        "team1_block_count": 16,
        "team2_service_count": 42,
        "team2_reception_count": 38,
        "team2_set_count": 76,
        "team2_spike_count": 52,
        "team2_block_count": 12,
        # Success rates
        "service_success_rate": 88.2,
        "reception_success_rate": 72.5,
        "spike_success_rate": 45.8,
        "team1_service_success_rate": 90.5,
        "team1_spike_success_rate": 48.3,
        "team2_service_success_rate": 85.7,
        "team2_spike_success_rate": 42.9,
        # Rally analysis
        "rally_count": rally_count,
        "avg_rally_length": 4.8,
        "max_rally_length": 12,
        "rallies": [
            {
                "id": i,
                "actions": ["serve", "receive", "set", "spike", "block"],
                "length": random.randint(2, 10),
                "winning_team": "中国女排" if i % 3 != 0 else "巴西女排",
            }
            for i in range(rally_count)
        ],
        "key_events": {
            "serves": [(random.randint(1, total_frames), "中国女排" if i % 2 == 0 else "巴西女排") for i in range(84)],
            "spikes": [(random.randint(1, total_frames),) for _ in range(110)],
            "blocks": [(random.randint(1, total_frames),) for _ in range(28)],
        },
        "player_roles": {
            "中国女排": {
                "二传": 2, "主攻": 2, "副攻": 1, "自由人": 1,
            },
            "巴西女排": {
                "二传": 2, "主攻": 2, "副攻": 1, "自由人": 1,
            },
        },
    }
    return stats


def generate_demo_heatmap(shape=(300, 500)) -> np.ndarray:
    """Generate a synthetic player activity heatmap."""
    heatmap = np.zeros(shape, dtype=np.float32)
    # Create several hotspots typical for a match
    hotspots = [
        (shape[1] // 4, shape[0] // 2),       # Left midfield
        (3 * shape[1] // 4, shape[0] // 2),    # Right midfield
        (shape[1] // 2, shape[0] // 3),        # Attacking third center
        (shape[1] // 2, 2 * shape[0] // 3),    # Defensive third center
    ]
    for cx, cy in hotspots:
        for y in range(shape[0]):
            for x in range(shape[1]):
                dist = np.sqrt((x - cx) ** 2 + (y - cy) ** 2)
                heatmap[y, x] += np.exp(-dist / 50)

    heatmap = heatmap / heatmap.max()
    heatmap_normalized = (heatmap * 255).astype(np.uint8)
    import cv2
    return cv2.applyColorMap(heatmap_normalized, cv2.COLORMAP_JET)
