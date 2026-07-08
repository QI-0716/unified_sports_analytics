"""
Analysis history browser for Unified Sports Analytics.
Displays past analyses, allows viewing reports, deleting, and searching.
"""
import streamlit as st
import pandas as pd
import json
import os
from datetime import datetime

from src.shared.database import DatabaseManager


def render_history_page():
    """Render the analysis history browser page."""
    st.title("📋 分析历史记录")
    st.markdown("浏览和管理所有的体育分析记录。")

    db = DatabaseManager()
    total = db.get_total_count()

    if total == 0:
        st.info("📭 暂无分析记录。请先在主页完成一次分析后再来查看。")
        return

    # -- Search bar --
    col_search, col_filter = st.columns([3, 1])
    with col_search:
        query = st.text_input("🔍 搜索球队名称", placeholder="输入球队名搜索...", key="history_search")
    with col_filter:
        sport_filter = st.selectbox("运动类型", ["全部", "⚽ 足球", "🏀 篮球", "🏐 排球"], key="history_sport")

    # -- Fetch analyses --
    sport_map = {"⚽ 足球": "football", "🏀 篮球": "basketball", "🏐 排球": "volleyball", "全部": None}
    sport_type = sport_map.get(sport_filter)

    if query:
        analyses = db.search_analyses(query)
        if sport_type:
            analyses = [a for a in analyses if a.get("sport_type") == sport_type]
    else:
        analyses = db.list_analyses(sport_type=sport_type)

    st.markdown(f"共找到 **{len(analyses)}** 条记录")

    if not analyses:
        return

    # -- Build a table --
    rows = []
    for a in analyses:
        stats = a.get("stats", {})
        sport = a.get("sport_type", "")
        row = {
            "ID": a["id"],
            "日期": a.get("created_at", "")[:16],
            "运动": {"football": "⚽", "basketball": "🏀", "volleyball": "🏐"}.get(sport, sport),
            "主队": a.get("team1_name", ""),
            "客队": a.get("team2_name", ""),
            "时长(秒)": round(a.get("video_duration", 0), 0),
        }
        if sport == "football":
            tp = stats.get("team1_possession_frames", 0) + stats.get("team2_possession_frames", 0)
            row["控球率"] = f"{stats.get('team1_possession_frames', 0) / tp * 100:.0f}% vs {stats.get('team2_possession_frames', 0) / tp * 100:.0f}%" if tp > 0 else "N/A"
            row["传球"] = stats.get("pass_count", 0)
            row["射门"] = stats.get("shot_count", 0)
        elif sport == "basketball":
            row["投篮"] = stats.get("shot_count", 0)
            row["命中"] = stats.get("made_shots", 0)
            row["篮板"] = stats.get("total_rebounds", 0)
        elif sport == "volleyball":
            row["回合"] = stats.get("rally_count", 0)
            row["扣球"] = stats.get("spike_count", 0)
            row["拦网"] = stats.get("block_count", 0)
        rows.append(row)

    df = pd.DataFrame(rows)

    # -- Selection and actions --
    st.dataframe(df, use_container_width=True, hide_index=True, height=min(400, 35 * len(rows) + 38))

    col1, col2, col3 = st.columns(3)
    selected_id = st.selectbox("选择记录查看详情", [a["id"] for a in analyses], format_func=lambda x: f"{x[:8]}... — {next((a['team1_name'] + ' vs ' + a['team2_name'] for a in analyses if a['id'] == x), '')}")

    if selected_id:
        analysis = db.get_analysis(selected_id)
        if analysis:
            with st.expander("📊 查看完整报告", expanded=True):
                _render_analysis_detail(analysis)

            btn_col1, btn_col2, btn_col3 = st.columns(3)
            with btn_col1:
                if st.button("🗑️ 删除此记录", key="delete_btn", type="secondary"):
                    db.delete_analysis(selected_id)
                    st.success("已删除！刷新页面即可看到更新。")
                    st.rerun()
            with btn_col2:
                stats_json = json.dumps(analysis.get("stats", {}), ensure_ascii=False, default=str, indent=2)
                st.download_button("📥 导出JSON", stats_json, f"analysis_{selected_id}.json", "application/json")
            with btn_col3:
                html = _build_detail_html(analysis)
                st.download_button("📄 导出HTML报告", html, f"report_{selected_id}.html", "text/html")

    # -- Comparison section --
    st.markdown("---")
    st.subheader("⚖️ 比赛对比")
    compare_ids = st.multiselect("选择2-4场比赛进行对比", [a["id"] for a in analyses], key="compare_select", max_selections=4)

    if len(compare_ids) >= 2:
        comparisons = db.compare_analyses(compare_ids)
        if comparisons:
            st.markdown("### 对比结果")
            comp_df = pd.DataFrame(comparisons)
            st.dataframe(comp_df, use_container_width=True, hide_index=True)


def _render_analysis_detail(analysis: dict):
    """Render a single analysis in expanded view."""
    stats = analysis.get("stats", {})
    sport = analysis.get("sport_type", "")

    st.markdown(f"""
    **{analysis['team1_name']}** vs **{analysis['team2_name']}**
    📅 {analysis.get('created_at', '')} | 📹 {analysis.get('video_duration', 0):.0f}秒
    """)

    if sport == "football":
        tp = stats.get("team1_possession_frames", 0) + stats.get("team2_possession_frames", 0)
        t1_poss = round(stats.get("team1_possession_frames", 0) / tp * 100, 1) if tp > 0 else 0
        t2_poss = round(stats.get("team2_possession_frames", 0) / tp * 100, 1) if tp > 0 else 0

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("总帧数", stats.get("total_frames_processed", 0))
        m2.metric("传球", stats.get("pass_count", 0))
        m3.metric("射门", stats.get("shot_count", 0))
        m4.metric("球检测帧", stats.get("ball_detected_frames", 0))

        st.markdown(f"**控球率:** {analysis['team1_name']} {t1_poss}% | {analysis['team2_name']} {t2_poss}%")
        st.markdown(f"**阵型:** {analysis['team1_name']} `{stats.get('team1_formation', '未知')}` | {analysis['team2_name']} `{stats.get('team2_formation', '未知')}`")

    elif sport == "basketball":
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("投篮", stats.get("shot_count", 0))
        m2.metric("命中", stats.get("made_shots", 0))
        m3.metric("命中率", f"{stats.get('shooting_percentage', 0):.1f}%")
        m4.metric("篮板", stats.get("total_rebounds", 0))

    elif sport == "volleyball":
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("回合数", stats.get("rally_count", 0))
        m2.metric("发球", stats.get("service_count", 0))
        m3.metric("扣球", stats.get("spike_count", 0))
        m4.metric("拦网", stats.get("block_count", 0))

    st.markdown(f"**成功率:** 发球 {stats.get('service_success_rate', 0):.1f}% | 扣球 {stats.get('spike_success_rate', 0):.1f}%")


def _build_detail_html(analysis: dict) -> str:
    """Build a modern Tailwind-styled HTML export of the analysis."""
    from src.shared.html_theme import html_page, html_cover, html_section_start, html_section_end, html_stat_card

    stats = analysis.get("stats", {})
    sport = analysis.get("sport_type", "football")
    emoji = {"football": "⚽", "basketball": "🏀", "volleyball": "🏐"}.get(sport, "📊")
    t1 = analysis.get("team1_name", "球队1")
    t2 = analysis.get("team2_name", "球队2")
    created = analysis.get('created_at', '')
    duration = analysis.get('video_duration', 0)

    # Build stat cards
    simple_stats = [(k, v) for k, v in stats.items() if isinstance(v, (int, float, str)) and not isinstance(v, str) or (isinstance(v, str) and len(v) < 50)]
    cards_html = ""
    for k, v in simple_stats[:12]:
        if isinstance(v, float):
            display = f"{v:.2f}"
        else:
            display = str(v)
        cards_html += html_stat_card(display, k)

    # Build table rows
    stat_rows = ""
    for k, v in stats.items():
        if isinstance(v, (dict, list)):
            continue
        if isinstance(v, float):
            v = f"{v:.2f}"
        stat_rows += f"""<tr class="hover:bg-slate-800/30 transition-colors">
            <td class="px-4 py-2.5 border-b border-slate-700/40 font-semibold text-white">{k}</td>
            <td class="px-4 py-2.5 border-b border-slate-700/40 text-slate-300">{v}</td>
        </tr>"""

    body = html_cover(emoji, f"{t1} vs {t2}", t1, "🏠", "bg-blue-700/80",
                      t2, "🏃", "bg-emerald-600/80", sport, created[:16])
    body += f'<p class="text-center text-slate-400 text-sm -mt-4 mb-6">视频时长: {duration:.0f}秒</p>'

    body += html_section_start("📋 统计数据")
    if cards_html:
        body += f'<div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3 mb-5">{cards_html}</div>'
    body += f"""<div class="overflow-x-auto rounded-xl border border-slate-700/50">
        <table class="w-full border-collapse">
            <thead><tr>
                <th class="bg-slate-800 text-blue-300 px-4 py-3 text-left font-bold text-xs uppercase tracking-wider">指标</th>
                <th class="bg-slate-800 text-blue-300 px-4 py-3 text-left font-bold text-xs uppercase tracking-wider">数值</th>
            </tr></thead>
            <tbody>{stat_rows}</tbody>
        </table>
    </div>"""
    body += html_section_end()

    return html_page(f"{t1} vs {t2} — 分析报告", body, sport)
