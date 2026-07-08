"""
Score tracker widget for manual and semi-automatic scorekeeping.
Provides a Streamlit-integrated scoreboard that can be incremented manually
or respond to detected game events.
"""
import streamlit as st
from typing import Dict, Tuple, Optional, List
from enum import Enum


class SportPeriod(Enum):
    FOOTBALL_HALF = ("上半场", "下半场")
    BASKETBALL_QUARTER = ("第一节", "第二节", "第三节", "第四节")
    VOLLEYBALL_SET = ("第一局", "第二局", "第三局", "第四局", "第五局")


class ScoreTracker:
    """Scoreboard widget for manual and semi-auto scoring."""

    def __init__(self, sport_type: str, team1_name: str = "球队1", team2_name: str = "球队2"):
        self.sport_type = sport_type
        self.team1_name = team1_name
        self.team2_name = team2_name

        # Session state keys
        self._key_t1_score = f"score_t1_{sport_type}"
        self._key_t2_score = f"score_t2_{sport_type}"
        self._key_period = f"score_period_{sport_type}"
        self._key_history = f"score_history_{sport_type}"
        self._key_auto = f"score_auto_{sport_type}"

        self._init_state()

    def _init_state(self):
        if self._key_t1_score not in st.session_state:
            st.session_state[self._key_t1_score] = 0
        if self._key_t2_score not in st.session_state:
            st.session_state[self._key_t2_score] = 0
        if self._key_period not in st.session_state:
            st.session_state[self._key_period] = 0
        if self._key_history not in st.session_state:
            st.session_state[self._key_history] = []
        if self._key_auto not in st.session_state:
            st.session_state[self._key_auto] = False

    # --- Public API ---

    @property
    def score(self) -> Tuple[int, int]:
        return (st.session_state[self._key_t1_score], st.session_state[self._key_t2_score])

    @property
    def period(self) -> int:
        return st.session_state[self._key_period]

    def add_score(self, team: str, points: int = 1):
        """Add points to a team (called from detection logic)."""
        if team == self.team1_name:
            st.session_state[self._key_t1_score] += points
        elif team == self.team2_name:
            st.session_state[self._key_t2_score] += points
        st.session_state[self._key_history].append(
            {"team": team, "points": points, "period": self.period}
        )

    def undo(self):
        """Undo the last scoring action."""
        if st.session_state[self._key_history]:
            last = st.session_state[self._key_history].pop()
            if last["team"] == self.team1_name:
                st.session_state[self._key_t1_score] -= last["points"]
            elif last["team"] == self.team2_name:
                st.session_state[self._key_t2_score] -= last["points"]

    def reset(self):
        st.session_state[self._key_t1_score] = 0
        st.session_state[self._key_t2_score] = 0
        st.session_state[self._key_period] = 0
        st.session_state[self._key_history] = []

    # --- UI Rendering ---

    def render(self):
        """Render the scoreboard widget in a Streamlit sidebar or container."""
        sport_periods = {
            "football": ("上半场", "下半场"),
            "basketball": ("第一节", "第二节", "第三节", "第四节"),
            "volleyball": ("第一局", "第二局", "第三局", "第四局", "第五局"),
        }
        periods = sport_periods.get(self.sport_type, ("第1节", "第2节"))

        with st.container():
            st.markdown("### 🏆 记分板")

            # Period selector
            period_idx = st.session_state[self._key_period]
            period_label = periods[min(period_idx, len(periods) - 1)]
            st.markdown(f"**⏱️ {period_label}**")

            pc1, pc2 = st.columns(2)
            with pc1:
                if st.button("◀ 上一节", key=f"period_prev_{self.sport_type}"):
                    st.session_state[self._key_period] = max(0, period_idx - 1)
                    st.rerun()
            with pc2:
                if st.button("下一节 ▶", key=f"period_next_{self.sport_type}"):
                    st.session_state[self._key_period] = min(len(periods) - 1, period_idx + 1)
                    st.rerun()

            # Score display
            sc1, sc_mid, sc2 = st.columns([2, 1, 2])
            with sc1:
                st.markdown(f"<h1 style='text-align:center;color:#1e3c72;'>"
                           f"{st.session_state[self._key_t1_score]}</h1>",
                           unsafe_allow_html=True)
                st.markdown(f"<p style='text-align:center;font-weight:bold;'>{self.team1_name}</p>",
                           unsafe_allow_html=True)
            with sc_mid:
                st.markdown("<h3 style='text-align:center;'>VS</h3>", unsafe_allow_html=True)
            with sc2:
                st.markdown(f"<h1 style='text-align:center;color:#c0392b;'>"
                           f"{st.session_state[self._key_t2_score]}</h1>",
                           unsafe_allow_html=True)
                st.markdown(f"<p style='text-align:center;font-weight:bold;'>{self.team2_name}</p>",
                           unsafe_allow_html=True)

            # Manual score buttons
            st.markdown("**手动调整**")
            mc1, mc2 = st.columns(2)
            with mc1:
                col_a, col_b = st.columns(2)
                with col_a:
                    if st.button(f"+1 {self.team1_name[:2]}", key=f"t1_p1_{self.sport_type}"):
                        self.add_score(self.team1_name, 1)
                        st.rerun()
                with col_b:
                    if st.button(f"+2", key=f"t1_p2_{self.sport_type}"):
                        self.add_score(self.team1_name, 2)
                        st.rerun()
                if self.sport_type == "basketball":
                    if st.button(f"+3 (三分)", key=f"t1_p3_{self.sport_type}"):
                        self.add_score(self.team1_name, 3)
                        st.rerun()
            with mc2:
                col_a, col_b = st.columns(2)
                with col_a:
                    if st.button(f"+1 {self.team2_name[:2]}", key=f"t2_p1_{self.sport_type}"):
                        self.add_score(self.team2_name, 1)
                        st.rerun()
                with col_b:
                    if st.button(f"+2", key=f"t2_p2_{self.sport_type}"):
                        self.add_score(self.team2_name, 2)
                        st.rerun()
                if self.sport_type == "basketball":
                    if st.button(f"+3 (三分)", key=f"t2_p3_{self.sport_type}"):
                        self.add_score(self.team2_name, 3)
                        st.rerun()

            # Undo & Reset
            uc1, uc2 = st.columns(2)
            with uc1:
                if st.button("↩ 撤销", key=f"undo_{self.sport_type}"):
                    self.undo()
                    st.rerun()
            with uc2:
                if st.button("🔄 归零", key=f"reset_{self.sport_type}"):
                    self.reset()
                    st.rerun()
