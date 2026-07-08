"""
SQLite persistence layer for Unified Sports Analytics.
Stores analysis results for history browsing, comparison, and export.
"""
import os
import json
import sqlite3
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any


class DatabaseManager:
    """Manages analysis history with SQLite storage."""

    def __init__(self, db_path: str = None):
        if db_path is None:
            home = os.path.expanduser("~")
            db_dir = os.path.join(home, ".unified_sports_analytics")
            os.makedirs(db_dir, exist_ok=True)
            db_path = os.path.join(db_dir, "history.db")
        self.db_path = db_path
        self._init_db()

    def _get_conn(self):
        return sqlite3.connect(self.db_path)

    def _init_db(self):
        with self._get_conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS analyses (
                    id TEXT PRIMARY KEY,
                    sport_type TEXT NOT NULL,
                    team1_name TEXT DEFAULT '球队1',
                    team2_name TEXT DEFAULT '球队2',
                    stats_json TEXT NOT NULL,
                    video_filename TEXT DEFAULT '',
                    video_duration REAL DEFAULT 0,
                    thumbnail_base64 TEXT DEFAULT '',
                    tags TEXT DEFAULT '',
                    created_at TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    analysis_id TEXT NOT NULL,
                    frame_nbr INTEGER NOT NULL,
                    event_type TEXT NOT NULL,
                    team TEXT DEFAULT '',
                    details_json TEXT DEFAULT '{}',
                    timestamp_sec REAL DEFAULT 0,
                    FOREIGN KEY (analysis_id) REFERENCES analyses(id) ON DELETE CASCADE
                )
            """)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.commit()

    # ---------------- CRUD ----------------

    def save_analysis(
        self,
        sport_type: str,
        stats: Dict[str, Any],
        video_filename: str = "",
        video_duration: float = 0,
        tags: str = "",
        thumbnail_base64: str = "",
    ) -> str:
        """Save an analysis and return its ID."""
        analysis_id = uuid.uuid4().hex[:12]
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Ensure all numpy types are converted to native Python types
        clean_stats = self._sanitize(stats)

        with self._get_conn() as conn:
            conn.execute(
                """INSERT INTO analyses
                   (id, sport_type, team1_name, team2_name, stats_json,
                    video_filename, video_duration, thumbnail_base64, tags, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    analysis_id,
                    sport_type,
                    clean_stats.get("team1_name", "球队1"),
                    clean_stats.get("team2_name", "球队2"),
                    json.dumps(clean_stats, ensure_ascii=False, default=str),
                    video_filename,
                    video_duration,
                    thumbnail_base64,
                    tags,
                    now,
                ),
            )
            conn.commit()
        return analysis_id

    def get_analysis(self, analysis_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a single analysis by ID."""
        with self._get_conn() as conn:
            row = conn.execute(
                "SELECT * FROM analyses WHERE id = ?", (analysis_id,)
            ).fetchone()
        if row is None:
            return None
        return self._row_to_dict(row)

    def list_analyses(
        self, sport_type: str = None, limit: int = 50, offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List recent analyses, optionally filtered by sport type."""
        with self._get_conn() as conn:
            if sport_type:
                rows = conn.execute(
                    "SELECT * FROM analyses WHERE sport_type = ? ORDER BY created_at DESC LIMIT ? OFFSET ?",
                    (sport_type, limit, offset),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM analyses ORDER BY created_at DESC LIMIT ? OFFSET ?",
                    (limit, offset),
                ).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def delete_analysis(self, analysis_id: str) -> bool:
        """Delete an analysis and its events."""
        with self._get_conn() as conn:
            conn.execute("DELETE FROM events WHERE analysis_id = ?", (analysis_id,))
            conn.execute("DELETE FROM analyses WHERE id = ?", (analysis_id,))
            conn.commit()
        return True

    def get_total_count(self, sport_type: str = None) -> int:
        with self._get_conn() as conn:
            if sport_type:
                row = conn.execute(
                    "SELECT COUNT(*) FROM analyses WHERE sport_type = ?", (sport_type,)
                ).fetchone()
            else:
                row = conn.execute("SELECT COUNT(*) FROM analyses").fetchone()
        return row[0] if row else 0

    def search_analyses(self, query: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Search analyses by team name."""
        with self._get_conn() as conn:
            q = f"%{query}%"
            rows = conn.execute(
                """SELECT * FROM analyses
                   WHERE team1_name LIKE ? OR team2_name LIKE ? OR tags LIKE ?
                   ORDER BY created_at DESC LIMIT ?""",
                (q, q, q, limit),
            ).fetchall()
        return [self._row_to_dict(r) for r in rows]

    # ---------------- Events ----------------

    def save_events(self, analysis_id: str, events: List[Dict[str, Any]]):
        """Batch insert events for an analysis."""
        with self._get_conn() as conn:
            conn.execute("DELETE FROM events WHERE analysis_id = ?", (analysis_id,))
            rows = [
                (
                    analysis_id,
                    e.get("frame_nbr", 0),
                    e.get("event_type", "unknown"),
                    e.get("team", ""),
                    json.dumps(e.get("details", {}), ensure_ascii=False, default=str),
                    e.get("timestamp_sec", 0),
                )
                for e in events
            ]
            conn.executemany(
                "INSERT INTO events (analysis_id, frame_nbr, event_type, team, details_json, timestamp_sec) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                rows,
            )
            conn.commit()

    def get_events(self, analysis_id: str) -> List[Dict[str, Any]]:
        with self._get_conn() as conn:
            rows = conn.execute(
                "SELECT * FROM events WHERE analysis_id = ? ORDER BY frame_nbr",
                (analysis_id,),
            ).fetchall()
        return [
            {
                "frame_nbr": r[2],
                "event_type": r[3],
                "team": r[4],
                "details": json.loads(r[5]) if r[5] else {},
                "timestamp_sec": r[6],
            }
            for r in rows
        ]

    # ---------------- Comparison ----------------

    def compare_analyses(self, ids: List[str]) -> List[Dict[str, Any]]:
        """Return summary data for side-by-side comparison."""
        results = []
        for aid in ids:
            analysis = self.get_analysis(aid)
            if analysis:
                stats = analysis.get("stats", {})
                sport = analysis.get("sport_type", "")
                summary = {
                    "id": analysis["id"],
                    "sport_type": sport,
                    "team1_name": analysis["team1_name"],
                    "team2_name": analysis["team2_name"],
                    "created_at": analysis["created_at"],
                    "video_duration": analysis["video_duration"],
                }
                if sport == "football":
                    total_poss = stats.get("team1_possession_frames", 0) + stats.get(
                        "team2_possession_frames", 0
                    )
                    summary["team1_possession"] = round(
                        (stats.get("team1_possession_frames", 0) / total_poss * 100)
                        if total_poss > 0
                        else 0,
                        1,
                    )
                    summary["team2_possession"] = round(
                        (stats.get("team2_possession_frames", 0) / total_poss * 100)
                        if total_poss > 0
                        else 0,
                        1,
                    )
                    summary["pass_count"] = stats.get("pass_count", 0)
                    summary["shot_count"] = stats.get("shot_count", 0)
                    summary["formation1"] = stats.get("team1_formation", "未知")
                    summary["formation2"] = stats.get("team2_formation", "未知")
                elif sport == "basketball":
                    summary["shot_count"] = stats.get("shot_count", 0)
                    summary["made_shots"] = stats.get("made_shots", 0)
                    summary["shooting_pct"] = round(
                        (stats.get("made_shots", 0) / stats.get("shot_count", 1) * 100)
                        if stats.get("shot_count", 0) > 0
                        else 0,
                        1,
                    )
                    summary["offensive_rebounds"] = stats.get("offensive_rebounds", 0)
                    summary["defensive_rebounds"] = stats.get("defensive_rebounds", 0)
                elif sport == "volleyball":
                    summary["service_count"] = stats.get("service_count", 0)
                    summary["spike_count"] = stats.get("spike_count", 0)
                    summary["block_count"] = stats.get("block_count", 0)
                    summary["rally_count"] = stats.get("rally_count", 0)
                results.append(summary)
        return results

    # ---------------- Helpers ----------------

    def _row_to_dict(self, row) -> Dict[str, Any]:
        cols = [
            "id", "sport_type", "team1_name", "team2_name", "stats_json",
            "video_filename", "video_duration", "thumbnail_base64", "tags", "created_at",
        ]
        d = dict(zip(cols, row))
        try:
            d["stats"] = json.loads(d.pop("stats_json", "{}"))
        except (json.JSONDecodeError, TypeError):
            d["stats"] = {}
        return d

    @staticmethod
    def _sanitize(obj: Any) -> Any:
        """Recursively convert numpy types to native Python for JSON serialization."""
        import numpy as np

        if isinstance(obj, (np.integer,)):
            return int(obj)
        elif isinstance(obj, (np.floating,)):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, dict):
            return {k: DatabaseManager._sanitize(v) for k, v in obj.items()}
        elif isinstance(obj, (list, tuple)):
            return [DatabaseManager._sanitize(i) for i in obj]
        return obj
