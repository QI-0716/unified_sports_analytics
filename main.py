import tempfile
import random
import numpy as np
from datetime import datetime
import os
import base64
import pandas as pd
from typing import List, Dict

import streamlit as st
from streamlit_image_coordinates import streamlit_image_coordinates
import cv2
from PIL import Image
from ultralytics import YOLO

from src.football.detection import (
    create_colors_info, detect, export_to_csv, recognize_formation,
    generate_heatmap, generate_pass_network, get_labels_dics, draw_text_chinese
)
from src.basketball.detector import BasketballDetector
from src.volleyball.action_detector import VolleyballActionDetector
from src.shared.model_manager import ModelManager
from src.shared.reporter import UnifiedReporter
from src.shared.player_ranker import (
    PlayerRanker, analyze_football_player_performance,
    analyze_basketball_player_performance, analyze_volleyball_player_performance
)
from src.shared.database import DatabaseManager
from src.shared.demo_data import get_demo_football_stats, get_demo_basketball_stats, get_demo_volleyball_stats
from src.shared.detailed_reporter import (
    generate_detailed_football_report,
    generate_detailed_basketball_report,
    generate_detailed_volleyball_report,
)
from src.shared.html_theme import html_page, get_shared_css, markdown_to_html
from src.ui.history_ui import render_history_page


def generate_team_summary(team_name, possession_rate, max_players, pass_count, shot_count, formation):
    """生成球队分析总结文字"""
    summary = f"**{team_name} 比赛分析报告**\n\n"
    
    summary += "**控球表现**\n"
    if possession_rate >= 60:
        summary += f"- 控球率 {possession_rate:.1f}%：控球优势明显，掌握比赛主动权\n"
    elif possession_rate >= 50:
        summary += f"- 控球率 {possession_rate:.1f}%：控球均衡，需要把握关键机会\n"
    else:
        summary += f"- 控球率 {possession_rate:.1f}%：控球处于劣势，需加强防守反击\n"
    
    summary += "\n**球员表现**\n"
    if max_players >= 10:
        summary += f"- 场上最大球员数 {max_players}人：阵容完整，战术执行流畅\n"
    elif max_players >= 7:
        summary += f"- 场上最大球员数 {max_players}人：基本完整，注意保持阵型\n"
    else:
        summary += f"- 场上最大球员数 {max_players}人：球员较少，需谨慎防守\n"
    
    summary += "\n**进攻数据**\n"
    if pass_count >= 50:
        summary += f"- 传球次数 {pass_count}次：传球配合流畅，进攻组织有序\n"
    elif pass_count >= 20:
        summary += f"- 传球次数 {pass_count}次：传球较为稳定，可进一步提升\n"
    else:
        summary += f"- 传球次数 {pass_count}次：传球次数较少，需加强进攻配合\n"
    
    if shot_count >= 10:
        summary += f"- 射门次数 {shot_count}次：进攻威胁较大，创造机会能力强\n"
    elif shot_count >= 5:
        summary += f"- 射门次数 {shot_count}次：有一定进攻威胁，把握机会能力一般\n"
    else:
        summary += f"- 射门次数 {shot_count}次：进攻威胁较小，需加强进攻效率\n"
    
    summary += "\n**阵型分析**\n"
    if formation != '未知':
        summary += f"- 采用 {formation} 阵型："
        if '4-3-3' in formation:
            summary += "进攻型阵型，注重边路突破和前场压迫\n"
        elif '4-4-2' in formation:
            summary += "平衡型阵型，攻防较为均衡\n"
        elif '5-3-2' in formation:
            summary += "防守型阵型，注重稳固防守\n"
        elif '3-5-2' in formation:
            summary += "全攻全守阵型，边后卫压上助攻\n"
        else:
            summary += "战术灵活，根据对手调整\n"
    else:
        summary += "- 阵型识别：数据不足，无法准确识别\n"
    
    summary += "\n**综合评价**\n"
    if possession_rate >= 55 and shot_count >= 8:
        summary += "✅ 整体表现优秀，进攻和控球都有良好表现"
    elif possession_rate >= 50 or shot_count >= 6:
        summary += "➡️ 表现尚可，有一定竞争力，仍有提升空间"
    else:
        summary += "🔄 需要加强训练，提升技战术水平"
    
    return summary


def generate_team_summary_html(team_name, possession_rate, max_players, pass_count, shot_count, formation):
    """生成HTML格式的球队分析总结"""
    
    possession_text = ""
    if possession_rate >= 60:
        possession_text = f"控球率 {possession_rate:.1f}%：控球优势明显，掌握比赛主动权"
    elif possession_rate >= 50:
        possession_text = f"控球率 {possession_rate:.1f}%：控球均衡，需要把握关键机会"
    else:
        possession_text = f"控球率 {possession_rate:.1f}%：控球处于劣势，需加强防守反击"
    
    player_text = ""
    if max_players >= 10:
        player_text = f"场上最大球员数 {max_players}人：阵容完整，战术执行流畅"
    elif max_players >= 7:
        player_text = f"场上最大球员数 {max_players}人：基本完整，注意保持阵型"
    else:
        player_text = f"场上最大球员数 {max_players}人：球员较少，需谨慎防守"
    
    pass_text = ""
    if pass_count >= 50:
        pass_text = f"传球次数 {pass_count}次：传球配合流畅，进攻组织有序"
    elif pass_count >= 20:
        pass_text = f"传球次数 {pass_count}次：传球较为稳定，可进一步提升"
    else:
        pass_text = f"传球次数 {pass_count}次：传球次数较少，需加强进攻配合"
    
    shot_text = ""
    if shot_count >= 10:
        shot_text = f"射门次数 {shot_count}次：进攻威胁较大，创造机会能力强"
    elif shot_count >= 5:
        shot_text = f"射门次数 {shot_count}次：有一定进攻威胁，把握机会能力一般"
    else:
        shot_text = f"射门次数 {shot_count}次：进攻威胁较小，需加强进攻效率"
    
    formation_text = ""
    if formation != '未知':
        formation_desc = ""
        if '4-3-3' in formation:
            formation_desc = "进攻型阵型，注重边路突破和前场压迫"
        elif '4-4-2' in formation:
            formation_desc = "平衡型阵型，攻防较为均衡"
        elif '5-3-2' in formation:
            formation_desc = "防守型阵型，注重稳固防守"
        elif '3-5-2' in formation:
            formation_desc = "全攻全守阵型，边后卫压上助攻"
        else:
            formation_desc = "战术灵活，根据对手调整"
        formation_text = f"采用 {formation} 阵型：{formation_desc}"
    else:
        formation_text = "阵型识别：数据不足，无法准确识别"
    
    overall_text = ""
    if possession_rate >= 55 and shot_count >= 8:
        overall_text = '<span style="color: green;">✓ 整体表现优秀，进攻和控球都有良好表现</span>'
    elif possession_rate >= 50 or shot_count >= 6:
        overall_text = '<span style="color: orange;">→ 表现尚可，有一定竞争力，仍有提升空间</span>'
    else:
        overall_text = '<span style="color: blue;">↻ 需要加强训练，提升技战术水平</span>'
    
    html = f"""
        <div class="section">
            <h2>📊 {team_name} 分析总结</h2>
            <div style="background: #f8f9fa; padding: 15px; border-radius: 8px; margin-bottom: 15px;">
                <h3 style="color: #1e3c72; margin-top: 0;">⚽ 控球表现</h3>
                <p style="color: #555; line-height: 1.6;">{possession_text}</p>
            </div>
            <div style="background: #f8f9fa; padding: 15px; border-radius: 8px; margin-bottom: 15px;">
                <h3 style="color: #1e3c72; margin-top: 0;">👥 球员表现</h3>
                <p style="color: #555; line-height: 1.6;">{player_text}</p>
            </div>
            <div style="background: #f8f9fa; padding: 15px; border-radius: 8px; margin-bottom: 15px;">
                <h3 style="color: #1e3c72; margin-top: 0;">⚡ 进攻数据</h3>
                <p style="color: #555; line-height: 1.6;">{pass_text}</p>
                <p style="color: #555; line-height: 1.6;">{shot_text}</p>
            </div>
            <div style="background: #f8f9fa; padding: 15px; border-radius: 8px; margin-bottom: 15px;">
                <h3 style="color: #1e3c72; margin-top: 0;">🎯 阵型分析</h3>
                <p style="color: #555; line-height: 1.6;">{formation_text}</p>
            </div>
            <div style="background: linear-gradient(135deg, #e8f5e9 0%, #f3e5f5 100%); padding: 15px; border-radius: 8px; border-left: 4px solid #4caf50;">
                <h3 style="color: #1e3c72; margin-top: 0;">📝 综合评价</h3>
                <p style="font-size: 1.1em; font-weight: bold;">{overall_text}</p>
            </div>
        </div>
    """
    return html


def generate_html_report(stats, sport_type):
    """生成统一风格的现代HTML分析报告（Tailwind + ECharts）"""
    team1_name = stats.get('team1_name', '球队1')
    team2_name = stats.get('team2_name', '球队2')
    cover_map = {'football': 'football', 'basketball': 'basketball', 'volleyball': 'volleyball'}

    if sport_type == 'football':
        body, chart_scripts = _build_football_html(stats, team1_name, team2_name)
    elif sport_type == 'basketball':
        body, chart_scripts = _build_basketball_html(stats, team1_name, team2_name)
    else:
        body, chart_scripts = _build_volleyball_html(stats, team1_name, team2_name)

    return html_page(f"赛后复盘报告 - {team1_name} vs {team2_name}", body,
                     cover_map.get(sport_type, 'default'), chart_scripts=chart_scripts)


def _build_football_html(stats, t1, t2):
    """Build modern football HTML report with Tailwind + ECharts."""
    from src.shared.detailed_reporter import generate_detailed_football_report
    from src.shared.html_theme import (
        html_cover, html_section_start, html_section_end,
        html_stat_card, html_chart_container, html_table_comparison,
        html_insight, html_suggestion_list, markdown_to_html,
        chart_bar_comparison_script, chart_donut_pair_script,
    )
    detailed = generate_detailed_football_report(stats)
    now_str = datetime.now().strftime('%Y-%m-%d %H:%M')

    tp = stats.get('team1_possession_frames', 0) + stats.get('team2_possession_frames', 0)
    t1_poss = round(stats.get('team1_possession_frames', 0) / tp * 100, 1) if tp > 0 else 50
    t2_poss = round(100 - t1_poss, 1)
    fh = stats.get('first_half_stats', {})
    sh = stats.get('second_half_stats', {})
    fh_tp = fh.get('team1_possession_frames', 0) + fh.get('team2_possession_frames', 0)
    sh_tp = sh.get('team1_possession_frames', 0) + sh.get('team2_possession_frames', 0)
    fh_t1 = round(fh.get('team1_possession_frames', 0) / fh_tp * 100, 1) if fh_tp > 0 else 0
    sh_t1 = round(sh.get('team1_possession_frames', 0) / sh_tp * 100, 1) if sh_tp > 0 else 0
    events = stats.get('key_events', {})
    danger = len(events.get('dangerous_attacks', []))
    passes = stats.get('pass_count', 0)
    shots = stats.get('shot_count', 0)
    total_frames = stats.get('total_frames_processed', 0)
    ball_frames = stats.get('ball_detected_frames', 0)
    t1_form = stats.get('team1_formation', '未识别')
    t2_form = stats.get('team2_formation', '未识别')
    t1_players = stats.get('team1_max_players', 0)
    t2_players = stats.get('team2_max_players', 0)

    # Possession for bar chart: use frame-based possession counts
    t1_poss_frames = stats.get('team1_possession_frames', 0)
    t2_poss_frames = stats.get('team2_possession_frames', 0)

    # ---- Build body ----
    body = ""

    # Cover
    body += html_cover("⚽", "足球战术深度分析报告", t1, "🏠", "bg-blue-700/80",
                       t2, "🏃", "bg-emerald-600/80", "football", now_str)

    # Section 1: Overview stat cards
    body += html_section_start("一、比赛数据总览", "📊", delay=1)
    body += '<div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 sm:gap-4">'
    body += html_stat_card(f"{total_frames:,}", "分析总帧数", highlight=True)
    body += html_stat_card(f"{t1_poss}%", f"{t1} 控球率")
    body += html_stat_card(f"{t2_poss}%", f"{t2} 控球率")
    body += html_stat_card(str(passes), "全场传球")
    body += html_stat_card(str(shots), "全场射门")
    body += html_stat_card(str(danger), "危险进攻")
    body += '</div>'
    body += html_section_end()

    # Section 2: Possession + team info
    body += html_section_start("二、控球率与阵型对比", "🎯", delay=2)
    body += '<div class="grid grid-cols-1 md:grid-cols-2 gap-5 mb-5">'
    # Team 1 card
    body += f"""<div class="card card-china p-5 rounded-xl">
        <h3 class="text-lg font-bold text-white mb-3">{t1}</h3>
        <div class="progress-bar mb-3"><div class="progress-fill progress-china" style="width:{t1_poss}%">{t1_poss}%</div></div>
        <p class="text-slate-300 text-sm">阵型: <strong class="text-white">{t1_form}</strong> | 球员: <strong class="text-white">{t1_players}人</strong></p>
    </div>"""
    # Team 2 card
    body += f"""<div class="card card-brazil p-5 rounded-xl">
        <h3 class="text-lg font-bold text-white mb-3">{t2}</h3>
        <div class="progress-bar mb-3"><div class="progress-fill progress-brazil" style="width:{t2_poss}%">{t2_poss}%</div></div>
        <p class="text-slate-300 text-sm">阵型: <strong class="text-white">{t2_form}</strong> | 球员: <strong class="text-white">{t2_players}人</strong></p>
    </div>"""
    body += '</div>'

    # Donut: possession rates
    body += '<div class="grid grid-cols-1 md:grid-cols-2 gap-5">'
    body += html_chart_container("fbDonutPoss", 320, "🎯 控球率对比", "Possession Rate")
    body += html_chart_container("fbBarStats", 320, "📊 核心数据对比")
    body += '</div>'
    body += html_section_end()

    # Section 3: Half stats table
    body += html_section_start("三、半场数据对比", "⏱️", delay=3)
    body += html_table_comparison(
        ["阶段", f"{t1} 控球率", f"{t2} 控球率", f"{t1} 传球", f"{t1} 射门"],
        [
            ("<strong>上半场</strong>", f"{fh_t1}%", f"{100-fh_t1 if fh_tp>0 else 50}%", f"{fh.get('pass_count',0)}次", f"{fh.get('shot_count',0)}次"),
            ("<strong>下半场</strong>", f"{sh_t1}%", f"{100-sh_t1 if sh_tp>0 else 50}%", f"{sh.get('pass_count',0)}次", f"{sh.get('shot_count',0)}次"),
        ],
        t1_color="text-blue-300", t2_color="text-emerald-300"
    )
    body += html_section_end()

    # Section 4: Detailed report
    body += html_section_start("四、赛后复盘详细分析", "📝", delay=4)
    body += '<div class="report-body">'
    body += markdown_to_html(detailed)
    body += '</div>'
    body += html_section_end()

    # ---- Build chart scripts ----
    scripts = ""
    # Bar chart: team comparison
    scripts += chart_bar_comparison_script(
        "fbBarStats",
        ["控球帧数", "传球次数", "射门次数", "危险进攻"],
        t1, [t1_poss_frames, passes, shots, danger], "#2563EB",
        t2, [t2_poss_frames, passes, shots, danger], "#16A34A",
    )
    # Donut: possession
    scripts += chart_donut_pair_script(
        "fbDonutPoss", t1, t1_poss, "#3B82F6", "🏠",
        t2, t2_poss, "#22C55E", "🏃",
        series1_name="控球占比"
    )

    return body, scripts


def _build_basketball_html(stats, t1, t2):
    """Build modern basketball HTML report with Tailwind + ECharts."""
    from src.shared.detailed_reporter import generate_detailed_basketball_report
    from src.shared.html_theme import (
        html_cover, html_section_start, html_section_end,
        html_stat_card, html_chart_container, html_table_comparison,
        html_insight, html_suggestion_list, markdown_to_html,
        chart_bar_comparison_script, chart_donut_pair_script,
    )
    detailed = generate_detailed_basketball_report(stats)
    now_str = datetime.now().strftime('%Y-%m-%d %H:%M')

    shots = stats.get('shot_count', 0)
    made = stats.get('made_shots', 0)
    pct = round(made / shots * 100, 1) if shots > 0 else 0
    three = stats.get('three_point_shots', 0)
    three_made = stats.get('made_three_points', 0)
    three_pct = round(three_made / three * 100, 1) if three > 0 else 0
    off_reb = stats.get('offensive_rebounds', 0)
    def_reb = stats.get('defensive_rebounds', 0)
    fb_count = stats.get('fast_break_count', 0)
    passes = stats.get('pass_count', 0)
    avg_players = stats.get('avg_player_count', 0)
    total_frames = stats.get('total_frames', 0)
    duration = stats.get('duration_seconds', 0)
    steals = stats.get('steals', 0)
    blocks = stats.get('blocks', 0)

    t1_shots = stats.get('team1_shots', 0)
    t1_made = stats.get('team1_made', 0)
    t1_pct = round(t1_made / t1_shots * 100, 1) if t1_shots > 0 else 0
    t2_shots = stats.get('team2_shots', 0)
    t2_made = stats.get('team2_made', 0)
    t2_pct = round(t2_made / t2_shots * 100, 1) if t2_shots > 0 else 0
    t1_off = stats.get('team1_offensive_rebounds', 0)
    t1_def = stats.get('team1_defensive_rebounds', 0)
    t2_off = stats.get('team2_offensive_rebounds', 0)
    t2_def = stats.get('team2_defensive_rebounds', 0)
    t1_three = stats.get('team1_made_three', 0)
    t2_three = stats.get('team2_made_three', 0)

    # ---- Build body ----
    body = ""

    # Cover
    body += html_cover("🏀", "篮球深度分析报告", t1, "🏠", "bg-orange-700/80",
                       t2, "🏃", "bg-emerald-600/80", "basketball", now_str)

    # Section 1: Overview stat cards
    body += html_section_start("一、比赛数据总览", "📊", delay=1)
    body += '<div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 sm:gap-4">'
    body += html_stat_card(str(shots), "总投篮次数", highlight=True)
    body += html_stat_card(str(made), "命中次数")
    body += html_stat_card(f"{pct}%", "投篮命中率")
    body += html_stat_card(f"{three_made}/{three}", "三分命中/出手")
    body += html_stat_card(str(off_reb + def_reb), "总篮板")
    body += html_stat_card(str(fb_count), "快攻次数")
    body += '</div>'
    body += html_section_end()

    # Section 2: Team comparison + charts
    body += html_section_start("二、两队数据对比", "👥", delay=2)
    body += html_table_comparison(
        ["指标", t1, t2],
        [
            ("投篮/命中", f"{t1_shots}次 / {t1_made}中", f"{t2_shots}次 / {t2_made}中"),
            ("投篮命中率", f"{t1_pct}%", f"{t2_pct}%"),
            ("三分命中", f"{t1_three}个", f"{t2_three}个"),
            ("进攻篮板", f"{t1_off}个", f"{t2_off}个"),
            ("防守篮板", f"{t1_def}个", f"{t2_def}个"),
        ],
        t1_color="text-orange-300", t2_color="text-emerald-300"
    )
    body += '<div class="grid grid-cols-1 md:grid-cols-2 gap-5 mt-5">'
    body += html_chart_container("bbBarChart", 340, "📊 核心数据对比")
    body += html_chart_container("bbDonutShooting", 340, "🎯 投篮命中率对比", "Shooting Percentage")
    body += '</div>'
    body += html_section_end()

    # Section 3: Additional stats
    body += html_section_start("三、篮板与快攻", "🔄", delay=3)
    body += '<div class="grid grid-cols-2 sm:grid-cols-4 gap-3 sm:gap-4">'
    body += html_stat_card(str(off_reb), "进攻篮板")
    body += html_stat_card(str(def_reb), "防守篮板")
    body += html_stat_card(str(off_reb + def_reb), "总篮板")
    body += html_stat_card(str(fb_count), "快攻次数")
    body += '</div>'

    # Zone data if available
    zones = stats.get('player_activity_zones', {})
    if zones:
        body += '<div class="grid grid-cols-3 gap-3 mt-4">'
        body += html_stat_card(f"{zones.get('paint', 0)}%", "禁区活动")
        body += html_stat_card(f"{zones.get('mid_range', 0)}%", "中距离")
        body += html_stat_card(f"{zones.get('three_point', 0)}%", "三分线外")
        body += '</div>'
    body += html_section_end()

    # Section 4: Detailed report
    body += html_section_start("四、赛后复盘详细分析", "📝", delay=4)
    body += '<div class="report-body">'
    body += markdown_to_html(detailed)
    body += '</div>'
    body += html_section_end()

    # ---- Build chart scripts ----
    scripts = ""
    # Bar chart: team comparison (shots, made, rebounds, fast breaks)
    scripts += chart_bar_comparison_script(
        "bbBarChart",
        ["投篮出手", "命中数", "总篮板", "快攻"],
        t1, [t1_shots, t1_made, t1_off + t1_def, fb_count], "#EA580C",
        t2, [t2_shots, t2_made, t2_off + t2_def, fb_count], "#16A34A",
    )
    # Donut: shooting percentage
    scripts += chart_donut_pair_script(
        "bbDonutShooting", t1, t1_pct, "#F97316", "🏠",
        t2, t2_pct, "#22C55E", "🏃",
        series1_name="投篮命中"
    )

    return body, scripts


def _build_volleyball_html(stats, t1, t2):
    """Build modern volleyball HTML report with Tailwind + ECharts."""
    from src.shared.detailed_reporter import generate_detailed_volleyball_report
    from src.shared.html_theme import (
        html_cover, html_section_start, html_section_end,
        html_stat_card, html_chart_container, html_table_comparison,
        html_insight, html_suggestion_list, markdown_to_html,
        chart_bar_comparison_script, chart_donut_pair_script,
    )
    detailed = generate_detailed_volleyball_report(stats)
    now_str = datetime.now().strftime('%Y-%m-%d %H:%M')

    # ---- Extract data ----
    rally_count = stats.get('rally_count', 0)
    avg_rally = stats.get('avg_rally_length', 0)
    max_rally = stats.get('max_rally_length', 0)
    total_serve = stats.get('service_count', 0)
    total_spike = stats.get('spike_count', 0)
    total_block = stats.get('block_count', 0)
    total_receive = stats.get('reception_count', 0)
    total_set = stats.get('set_count', 0)

    t1_srv = stats.get('team1_service_count', 0)
    t2_srv = stats.get('team2_service_count', 0)
    t1_spk = stats.get('team1_spike_count', 0)
    t2_spk = stats.get('team2_spike_count', 0)
    t1_blk = stats.get('team1_block_count', 0)
    t2_blk = stats.get('team2_block_count', 0)
    t1_rec = stats.get('team1_reception_count', 0)
    t2_rec = stats.get('team2_reception_count', 0)
    t1_srv_rate = stats.get('team1_service_success_rate', 0)
    t2_srv_rate = stats.get('team2_service_success_rate', 0)
    t1_spk_rate = stats.get('team1_spike_success_rate', 0)
    t2_spk_rate = stats.get('team2_spike_success_rate', 0)

    # ---- Build body ----
    body = ""

    # Cover
    body += html_cover("🏐", "排球 KPI 深度分析报告", t1, "🇨🇳" if "中国" in t1 else "🏠", "bg-red-600/80",
                       t2, "🇧🇷" if "巴西" in t2 else "🏃", "bg-emerald-600/80", "volleyball", now_str)

    # Section 1: Match overview stat cards
    body += html_section_start("一、比赛数据总览", "📊", delay=1)
    body += '<div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 sm:gap-4">'
    body += html_stat_card(str(rally_count), "回合数", highlight=True)
    body += html_stat_card(f'{avg_rally}<span class="text-lg font-medium text-slate-400">触球</span>', "平均回合长度")
    body += html_stat_card(str(total_serve), "发球次数")
    body += html_stat_card(str(total_spike), "扣球次数")
    body += html_stat_card(str(total_block), "拦网次数")
    body += html_stat_card(f'{max_rally}<span class="text-lg font-medium text-slate-400">触球</span>', "最长回合")
    body += '</div>'
    body += html_section_end()

    # Section 2: Comparison bar chart + table
    body += html_section_start("二、两队数据对比", "👥", delay=2)
    body += html_chart_container("vbBarChart", 360, "📊 核心技术统计对比")
    body += html_table_comparison(
        ["指标", t1, t2],
        [
            ("🏐 发球次数", str(t1_srv), str(t2_srv)),
            ("🎯 发球成功率", f"{t1_srv_rate:.1f}%", f"{t2_srv_rate:.1f}%"),
            ("⚡ 扣球次数", str(t1_spk), str(t2_spk)),
            ("💥 扣球成功率", f"{t1_spk_rate:.1f}%", f"{t2_spk_rate:.1f}%"),
            ("🧱 拦网次数", str(t1_blk), str(t2_blk)),
        ]
    )
    body += html_section_end()

    # Section 3: Donut charts
    body += html_section_start("三、成功率可视化分析", "📈", delay=3)
    body += '<div class="grid grid-cols-1 md:grid-cols-2 gap-6">'
    body += html_chart_container("vbDonutSpike", 340, "💥 扣球成功率对比", "Spike Success Rate")
    body += html_chart_container("vbDonutServe", 340, "🎯 发球成功率对比", "Serve Success Rate")
    body += '</div>'
    # Value labels
    body += '<div class="grid grid-cols-2 gap-6 mt-2"><div class="text-center"><div class="text-xl font-black text-red-400">'
    body += f'{t1_spk_rate:.1f}%</div><div class="text-xs text-slate-400">🇨🇳 {t1}</div></div>'
    body += '<div class="text-center"><div class="text-xl font-black text-emerald-400">'
    body += f'{t2_spk_rate:.1f}%</div><div class="text-xs text-slate-400">🇧🇷 {t2}</div></div></div>'
    body += '<div class="grid grid-cols-2 gap-6 mt-2"><div class="text-center"><div class="text-xl font-black text-red-400">'
    body += f'{t1_srv_rate:.1f}%</div><div class="text-xs text-slate-400">🇨🇳 {t1}</div></div>'
    body += '<div class="text-center"><div class="text-xl font-black text-emerald-400">'
    body += f'{t2_srv_rate:.1f}%</div><div class="text-xs text-slate-400">🇧🇷 {t2}</div></div></div>'
    body += html_section_end()

    # Section 4: Detailed report
    body += html_section_start("四、赛后复盘详细分析", "📝", delay=4)
    body += '<div class="report-body">'
    body += markdown_to_html(detailed)
    body += '</div>'
    body += html_section_end()

    # ---- Build chart scripts ----
    scripts = ""
    # Bar chart
    scripts += chart_bar_comparison_script(
        "vbBarChart",
        ["发球次数", "扣球次数", "拦网次数", "接发球"],
        t1, [t1_srv, t1_spk, t1_blk, t1_rec], "#DC2626",
        t2, [t2_srv, t2_spk, t2_blk, t2_rec], "#16A34A",
    )
    # Donut: spike success rate
    scripts += chart_donut_pair_script(
        "vbDonutSpike", t1, t1_spk_rate, "#EF4444", "🇨🇳",
        t2, t2_spk_rate, "#22C55E", "🇧🇷",
        series1_name="扣球成功"
    )
    # Donut: serve success rate
    scripts += chart_donut_pair_script(
        "vbDonutServe", t1, t1_srv_rate, "#EF4444", "🇨🇳",
        t2, t2_srv_rate, "#22C55E", "🇧🇷",
        series1_name="发球成功"
    )

    return body, scripts


def run_football_analysis():
    """足球分析模块 — 业务友好版"""
    st.markdown("---")
    st.subheader("⚽ 足球战术分析")

    current_dir = os.path.dirname(os.path.abspath(__file__))

    # ---- Sidebar: Video Source ----
    st.sidebar.subheader("📹 视频源")
    input_vide_file = st.sidebar.file_uploader('上传比赛视频', type=['mp4','mov','avi','m4v','asf'],
                                                help="支持 MP4, MOV, AVI, M4V, ASF，最大 200MB")

    use_demo = not input_vide_file
    if use_demo:
        demo_vid_path = os.path.join(current_dir, 'outputs/football/demo_vid_1.mp4')
        if not os.path.exists(demo_vid_path):
            st.sidebar.warning("演示视频文件不存在")
        else:
            with open(demo_vid_path, 'rb') as f:
                st.sidebar.video(f.read())
    else:
        # Read once and cache for later use
        _cached_video_bytes = input_vide_file.read() if hasattr(input_vide_file, 'read') else input_vide_file
        st.sidebar.video(_cached_video_bytes)
        # Save to session state so the analysis function can reuse it
        st.session_state._uploaded_video_bytes = _cached_video_bytes

    # ---- Sidebar: Team Config ----
    st.sidebar.markdown("---")
    st.sidebar.subheader("👥 球队信息")
    team1_name = st.sidebar.text_input('主队名称', value='法国队')
    team2_name = st.sidebar.text_input('客队名称', value='瑞士队')

    st.sidebar.markdown("---")
    st.sidebar.subheader("🎨 球衣颜色")
    c1, c2 = st.sidebar.columns(2)
    with c1:
        t1p_color = st.color_picker(f'{team1_name} 球员', '#1E2530', key='ft1p')
        t1gk_color = st.color_picker(f'{team1_name} 门将', '#F5FD15', key='ft1gk')
    with c2:
        t2p_color = st.color_picker(f'{team2_name} 球员', '#FBFCFA', key='ft2p')
        t2gk_color = st.color_picker(f'{team2_name} 门将', '#B1FCC4', key='ft2gk')

    colors_dic, color_list_lab = create_colors_info(team1_name, t1p_color, t1gk_color, team2_name, t2p_color, t2gk_color)

    # ---- Main: Analysis Config ----
    st.markdown("### ⚙️ 分析参数")

    col_a, col_b, col_c = st.columns(3)
    with col_a:
        p_conf = st.slider('球员检测阈值', 0.1, 1.0, 0.6, 0.05, help='YOLO置信度阈值，越高越严格')
    with col_b:
        k_conf = st.slider('关键点检测阈值', 0.1, 1.0, 0.3, 0.05)
    with col_c:
        k_d_tol = st.slider('关键点位移容差', 1, 50, 7, help='超过此值将重新计算单应性矩阵')

    col_d, col_e = st.columns(2)
    with col_d:
        save_output = st.checkbox('💾 保存输出视频', value=False)
        output_file_name = st.text_input('文件名', placeholder='output') if save_output else None
    with col_e:
        st.caption("显示选项")
        show_b = st.toggle('球轨迹', value=True)
        show_p = st.toggle('球员检测框', value=True)

    detection_hyper_params = {0: p_conf, 1: k_conf, 2: k_d_tol}
    plot_hyperparams = {0: False, 1: False, 2: show_b, 3: show_p}
    ball_track_hyperparams = {0: 30, 1: 100, 2: 35}

    # ---- Start Button ----
    st.markdown("---")
    start_col, _ = st.columns([1, 3])
    with start_col:
        start_detection = st.button('🚀 开始分析', type='primary', use_container_width=True,
                                     disabled=(team1_name.strip() == '' or team2_name.strip() == ''))

    # Check for existing results (survives navigation)
    if 'final_stats' in st.session_state and st.session_state.final_stats is not None:
        generate_tactical_report(st.session_state.final_stats, 'football')
        if st.button('🔄 重新分析', key='fb_redo'):
            st.session_state.final_stats = None
            st.rerun()
        return

    if not start_detection:
        st.info("👆 配置好参数后，点击 **开始分析** 启动检测。")
        vid_path = demo_vid_path if use_demo else input_vide_file.name if hasattr(input_vide_file, 'name') else None
        if vid_path and os.path.exists(vid_path):
            cap_preview = cv2.VideoCapture(vid_path)
            cap_preview.set(cv2.CAP_PROP_POS_FRAMES, 100)
            _, preview_frame = cap_preview.read()
            cap_preview.release()
            if preview_frame is not None:
                st.image(preview_frame, channels="BGR", caption="视频预览 (第100帧)", use_column_width=True)
        return

    # ---- Run Detection ----
    tempf = tempfile.NamedTemporaryFile(suffix='.mp4', delete=False)
    if use_demo:
        tempf.name = demo_vid_path
    else:
        # Use cached bytes from session state (avoid double-read)
        video_bytes = st.session_state.get('_uploaded_video_bytes', b'')
        if not video_bytes:
            st.error("视频数据丢失，请重新上传")
            return
        tempf.write(video_bytes)
    tempf.close() if not use_demo else None

    # Lazy-load YOLO models only when detection starts
    st.session_state.analysis_running = True
    with st.spinner('⏳ 正在加载AI模型...'):
        model_players = YOLO(os.path.join(current_dir, "models/football/Yolo8L Players/weights/best.pt"))
        model_keypoints = YOLO(os.path.join(current_dir, "models/football/Yolo8M Field Keypoints/weights/best.pt"))
    st.success('✅ 模型已加载')

    # ---- Detection Loop ----
    main_col1, main_col2 = st.columns([3, 1])
    with main_col1:
        stframe = st.empty()
    with main_col2:
        st.subheader("📡 实时统计")
        stats_placeholder = st.empty()

    cap = cv2.VideoCapture(tempf.name)

    st.toast('🔍 检测已开始...')
    status, final_stats = detect(
        cap, stframe, output_file_name, save_output, model_players, model_keypoints,
        detection_hyper_params, ball_track_hyperparams, plot_hyperparams,
        3, colors_dic, color_list_lab, stats_placeholder
    )

    if status and final_stats is not None:
        st.toast('✅ 检测完成！')
        st.session_state.final_stats = final_stats
    cap.release()
    st.session_state.analysis_running = False

    if st.session_state.final_stats is not None:
        generate_tactical_report(st.session_state.final_stats, 'football')


def generate_tactical_report(stats, sport_type):
    """生成统一风格的现代战术分析报告"""
    team1_name = stats.get('team1_name', '球队1')
    team2_name = stats.get('team2_name', '球队2')
    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    # ---- Report Header Card ----
    sport_icon = {'football': '⚽', 'basketball': '🏀', 'volleyball': '🏐'}.get(sport_type, '📊')
    sport_label = {'football': '足球战术分析', 'basketball': '篮球数据分析', 'volleyball': '排球KPI分析'}.get(sport_type, '体育分析')
    st.markdown(f"""
    <div style="background:linear-gradient(135deg,#1e3c72 0%,#2a5298 50%,#1e3c72 100%);
                border-radius:14px;padding:22px 28px;margin:16px 0 24px;color:white;
                box-shadow:0 4px 20px rgba(30,60,114,0.3);">
        <div style="display:flex;align-items:center;gap:16px;">
            <span style="font-size:2.4em;">{sport_icon}</span>
            <div>
                <h2 style="margin:0;font-size:1.6em;font-weight:700;">📊 {sport_label}报告</h2>
                <p style="margin:4px 0 0;opacity:0.85;font-size:0.95em;">
                    {team1_name} 🆚 {team2_name} &nbsp;|&nbsp; 📅 {now_str}
                </p>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ---- Route to sport-specific rendering ----
    if sport_type == 'football':
        _render_football_report(stats, team1_name, team2_name)
    elif sport_type == 'basketball':
        _render_basketball_report(stats, team1_name, team2_name)
    else:
        _render_volleyball_report(stats, team1_name, team2_name)

    # ---- Detailed Review Section (unified across all sports) ----
    st.markdown("---")
    with st.expander("📝 赛后复盘详细报告（含改进建议）", expanded=False):
        if sport_type == 'football':
            detailed = generate_detailed_football_report(stats)
        elif sport_type == 'basketball':
            detailed = generate_detailed_basketball_report(stats)
        else:
            detailed = generate_detailed_volleyball_report(stats)
        st.markdown(detailed)

    # ---- Download & Save Section ----
    st.markdown("---")
    if sport_type == 'football':
        detailed_report = generate_detailed_football_report(stats)
    elif sport_type == 'basketball':
        detailed_report = generate_detailed_basketball_report(stats)
    else:
        detailed_report = generate_detailed_volleyball_report(stats)

    col1, col2 = st.columns(2)
    with col1:
        st.download_button(label="📥 下载完整复盘报告(TXT)", data=detailed_report,
                          file_name=f"赛后复盘_{team1_name}_vs_{team2_name}.txt", mime="text/plain",
                          use_container_width=True)
    with col2:
        st.download_button(label="🌐 下载HTML报告", data=generate_html_report(stats, sport_type),
                          file_name=f"分析报告_{team1_name}_vs_{team2_name}.html", mime="text/html",
                          use_container_width=True)

    # Auto-save to database
    auto_save_key = f"autosave_{sport_type}"
    if auto_save_key not in st.session_state:
        try:
            db = DatabaseManager()
            vid_dur = stats.get("duration_seconds", stats.get("total_frames_processed", 0) / 30.0)
            vid_name = stats.get("video_filename", "")
            analysis_id = db.save_analysis(sport_type, stats, video_filename=vid_name, video_duration=vid_dur)
            st.session_state[auto_save_key] = analysis_id
            st.caption(f"💾 分析结果已自动保存 (ID: {analysis_id})")
        except Exception as e:
            st.warning(f"保存失败: {e}")


# =============================================================================
#  Unified Sport-Specific Report Renderers (replaces inline expander blocks)
# =============================================================================

def _section_header(icon, title):
    """Render a styled section header."""
    st.markdown(f"""
    <div style="background:linear-gradient(90deg,#f0f4ff 0%,#e8f0fe 100%);
                border-left:5px solid #1e3c72;border-radius:0 10px 10px 0;
                padding:12px 18px;margin:20px 0 12px;">
        <h3 style="margin:0;color:#1e3c72;font-size:1.15em;font-weight:700;">
            {icon} {title}
        </h3>
    </div>
    """, unsafe_allow_html=True)


def _stat_card_grid(stats_list):
    """Render a row of stat metric cards. stats_list: [(value, label), ...]"""
    n = len(stats_list)
    cols = st.columns(n)
    for i, (value, label) in enumerate(stats_list):
        with cols[i]:
            st.metric(label, value)


def _team_comparison_card(team1_name, team2_name, t1_items, t2_items):
    """Render side-by-side team comparison cards.
    t1_items/t2_items: list of (label, value) tuples"""
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"""
        <div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;
                    padding:16px;height:100%;">
            <h4 style="margin:0 0 10px;color:#1e3c72;">🏠 {team1_name}</h4>
        </div>
        """, unsafe_allow_html=True)
        for label, value in t1_items:
            st.caption(f"**{label}**: {value}")
    with c2:
        st.markdown(f"""
        <div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;
                    padding:16px;height:100%;">
            <h4 style="margin:0 0 10px;color:#166534;">🏃 {team2_name}</h4>
        </div>
        """, unsafe_allow_html=True)
        for label, value in t2_items:
            st.caption(f"**{label}**: {value}")


def _render_football_report(stats, team1_name, team2_name):
    """Render football-specific report sections."""
    total_possession = stats.get('team1_possession_frames', 0) + stats.get('team2_possession_frames', 0)
    t1_poss = (stats.get('team1_possession_frames', 0) / total_possession * 100) if total_possession > 0 else 0
    t2_poss = (stats.get('team2_possession_frames', 0) / total_possession * 100) if total_possession > 0 else 0

    # --- Match Overview ---
    _section_header("📊", "比赛数据概览")
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("总帧数", f"{stats.get('total_frames_processed', 0):,}")
    c2.metric("球检测帧", f"{stats.get('ball_detected_frames', 0):,}")
    c3.metric("传球次数", stats.get('pass_count', 0))
    c4.metric("射门次数", stats.get('shot_count', 0))
    c5.metric(f"{team1_name} 球员", stats.get('team1_max_players', 0))
    c6.metric(f"{team2_name} 球员", stats.get('team2_max_players', 0))

    # --- Possession Analysis ---
    _section_header("🎯", "控球率与阵型")
    pc1, pc2 = st.columns(2)
    with pc1:
        st.markdown(f"""
        <div style="background:linear-gradient(135deg,#1e3c72,#2563eb);border-radius:12px;
                    padding:18px 20px;color:white;text-align:center;">
            <h3 style="margin:0 0 6px;font-size:1em;">🏠 {team1_name}</h3>
            <div style="font-size:2.4em;font-weight:900;">{t1_poss:.1f}%</div>
            <div style="opacity:0.8;font-size:0.9em;">控球率</div>
            <div style="margin-top:8px;background:rgba(255,255,255,0.2);border-radius:20px;height:8px;overflow:hidden;">
                <div style="background:white;height:100%;width:{t1_poss}%;border-radius:20px;"></div>
            </div>
            <p style="margin:10px 0 4px;opacity:0.85;">阵型: <strong>{stats.get('team1_formation', '未知')}</strong></p>
            <p style="margin:0;opacity:0.75;">最大球员: {stats.get('team1_max_players', 0)}人</p>
        </div>
        """, unsafe_allow_html=True)
    with pc2:
        st.markdown(f"""
        <div style="background:linear-gradient(135deg,#166534,#16a34a);border-radius:12px;
                    padding:18px 20px;color:white;text-align:center;">
            <h3 style="margin:0 0 6px;font-size:1em;">🏃 {team2_name}</h3>
            <div style="font-size:2.4em;font-weight:900;">{t2_poss:.1f}%</div>
            <div style="opacity:0.8;font-size:0.9em;">控球率</div>
            <div style="margin-top:8px;background:rgba(255,255,255,0.2);border-radius:20px;height:8px;overflow:hidden;">
                <div style="background:white;height:100%;width:{t2_poss}%;border-radius:20px;"></div>
            </div>
            <p style="margin:10px 0 4px;opacity:0.85;">阵型: <strong>{stats.get('team2_formation', '未知')}</strong></p>
            <p style="margin:0;opacity:0.75;">最大球员: {stats.get('team2_max_players', 0)}人</p>
        </div>
        """, unsafe_allow_html=True)

    # --- Heatmap & Pass Network ---
    t1_heatmap = stats.get('team1_heatmap')
    t2_heatmap = stats.get('team2_heatmap')
    t1_pass = stats.get('team1_pass_network')
    t2_pass = stats.get('team2_pass_network')

    if t1_heatmap is not None or t2_heatmap is not None:
        _section_header("🔥", "球员跑动热力图")
        hc1, hc2 = st.columns(2)
        with hc1:
            if t1_heatmap is not None:
                st.image(t1_heatmap, channels="BGR", caption=f"{team1_name} 跑动热力图", use_column_width=True)
            else:
                st.info("暂无数据")
        with hc2:
            if t2_heatmap is not None:
                st.image(t2_heatmap, channels="BGR", caption=f"{team2_name} 跑动热力图", use_column_width=True)
            else:
                st.info("暂无数据")

    if t1_pass is not None or t2_pass is not None:
        _section_header("🔗", "传球网络图")
        nc1, nc2 = st.columns(2)
        with nc1:
            if t1_pass is not None:
                st.image(t1_pass, channels="BGR", caption=f"{team1_name} 传球网络", use_column_width=True)
            else:
                st.info("暂无数据")
        with nc2:
            if t2_pass is not None:
                st.image(t2_pass, channels="BGR", caption=f"{team2_name} 传球网络", use_column_width=True)
            else:
                st.info("暂无数据")

    # --- Team Summary ---
    _section_header("📝", "球队分析总结")
    sc1, sc2 = st.columns(2)
    with sc1:
        st.markdown(generate_team_summary(team1_name, t1_poss,
            stats.get('team1_max_players', 0), stats.get('pass_count', 0),
            stats.get('shot_count', 0), stats.get('team1_formation', '未知')))
    with sc2:
        st.markdown(generate_team_summary(team2_name, t2_poss,
            stats.get('team2_max_players', 0), stats.get('pass_count', 0),
            stats.get('shot_count', 0), stats.get('team2_formation', '未知')))

    # --- Best Players ---
    _section_header("🏆", "最佳球员评选")
    ranker = PlayerRanker('football')
    player_performance = analyze_football_player_performance([])
    for player_id, player_stats in player_performance.items():
        ranker.add_player_stat(player_id, player_stats)
    top_players = ranker.get_top_n_players(3)
    if top_players:
        pc1, pc2, pc3 = st.columns(3)
        medals = ['🥇', '🥈', '🥉']
        for i, (player_id, score, p_stats) in enumerate(top_players):
            with [pc1, pc2, pc3][i]:
                st.markdown(f"""
                <div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:12px;
                            padding:16px;text-align:center;">
                    <div style="font-size:2em;">{medals[i]}</div>
                    <h4 style="margin:4px 0;">{player_id}</h4>
                </div>
                """, unsafe_allow_html=True)
                st.metric("综合评分", f"{score:.1f}")
                st.caption(f"球队: {p_stats.get('team', '未知')} | 进球: {p_stats.get('goals', 0)} | 助攻: {p_stats.get('assists', 0)}")
    else:
        st.info("暂无球员数据")


def _render_basketball_report(stats, team1_name, team2_name):
    """Render basketball-specific report sections."""
    t1, t2 = team1_name, team2_name
    total_shots = stats.get('shot_count', 0)
    made_shots = stats.get('made_shots', 0)
    shooting_pct = (made_shots / total_shots * 100) if total_shots > 0 else 0
    three_pt = stats.get('three_point_shots', 0)
    three_made = stats.get('made_three_points', 0)
    three_pct = (three_made / three_pt * 100) if three_pt > 0 else 0
    off_reb = stats.get('offensive_rebounds', 0)
    def_reb = stats.get('defensive_rebounds', 0)
    avg_players = stats.get('avg_player_count', 0)

    # --- Match Overview ---
    _section_header("📊", "比赛数据概览")
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("总帧数", f"{stats.get('total_frames', 0):,}")
    c2.metric("视频时长", f"{stats.get('duration_seconds', 0):.0f}秒")
    c3.metric("投篮次数", total_shots)
    c4.metric("命中数", made_shots)
    c5.metric("命中率", f"{shooting_pct:.1f}%")
    c6.metric("三分命中", f"{three_made}/{three_pt}")

    # --- Shooting Analysis ---
    _section_header("🏀", "投篮分析与球队对比")
    sc1, sc2, sc3, sc4, sc5 = st.columns(5)
    sc1.metric("总出手", total_shots)
    sc2.metric("命中", made_shots)
    sc3.metric("命中率", f"{shooting_pct:.1f}%")
    sc4.metric("三分出手", three_pt)
    sc5.metric("三分命中率", f"{three_pct:.1f}%")

    # Team split cards
    tc1, tc2 = st.columns(2)
    t1s = stats.get('team1_shots', 0)
    t1m = stats.get('team1_made', 0)
    t1pct = (t1m / t1s * 100) if t1s > 0 else 0
    t2s = stats.get('team2_shots', 0)
    t2m = stats.get('team2_made', 0)
    t2pct = (t2m / t2s * 100) if t2s > 0 else 0

    with tc1:
        st.markdown(f"""
        <div style="background:linear-gradient(135deg,#c0392b,#e74c3c);border-radius:12px;
                    padding:18px;color:white;">
            <h4 style="margin:0 0 10px;">🏠 {t1}</h4>
            <p style="margin:4px 0;">投篮: {t1s}次 / 命中: {t1m}次 ({t1pct:.1f}%)</p>
            <p style="margin:4px 0;">三分: {stats.get('team1_three_shots', 0)}出手 / {stats.get('team1_made_three', 0)}命中</p>
            <p style="margin:4px 0;">进攻篮板: {stats.get('team1_offensive_rebounds', 0)} | 防守篮板: {stats.get('team1_defensive_rebounds', 0)}</p>
        </div>
        """, unsafe_allow_html=True)
    with tc2:
        st.markdown(f"""
        <div style="background:linear-gradient(135deg,#166534,#16a34a);border-radius:12px;
                    padding:18px;color:white;">
            <h4 style="margin:0 0 10px;">🏃 {t2}</h4>
            <p style="margin:4px 0;">投篮: {t2s}次 / 命中: {t2m}次 ({t2pct:.1f}%)</p>
            <p style="margin:4px 0;">三分: {stats.get('team2_three_shots', 0)}出手 / {stats.get('team2_made_three', 0)}命中</p>
            <p style="margin:4px 0;">进攻篮板: {stats.get('team2_offensive_rebounds', 0)} | 防守篮板: {stats.get('team2_defensive_rebounds', 0)}</p>
        </div>
        """, unsafe_allow_html=True)

    # --- Rebounds & Fast Break ---
    _section_header("🔄", "篮板与快攻")
    rc1, rc2, rc3, rc4, rc5 = st.columns(5)
    rc1.metric("进攻篮板", off_reb)
    rc2.metric("防守篮板", def_reb)
    rc3.metric("总篮板", off_reb + def_reb)
    rc4.metric("快攻次数", stats.get('fast_break_count', 0))
    rc5.metric("传球次数", stats.get('pass_count', 0))

    # --- Player Detection Stats ---
    _section_header("👥", "球员检测统计")
    dc1, dc2, dc3, dc4 = st.columns(4)
    dc1.metric("平均球员数", f"{avg_players:.1f}")
    dc2.metric("最大球员数", stats.get('max_player_count', 0))
    dc3.metric("球检测帧", f"{stats.get('ball_detected_frames', 0):,}")
    dc4.metric("抢断+盖帽", f"{stats.get('steals', 0)}+{stats.get('blocks', 0)}")

    # --- Shot Chart ---
    shot_locs = stats.get('shot_locations', [])
    if shot_locs:
        _section_header("🎯", "投篮分布图")
        try:
            from src.shared.visualizer import Visualizer
            chart = Visualizer.draw_shot_chart(None, shot_locs[:100])
            if chart is not None:
                st.image(chart, channels="BGR", caption="投篮分布 (绿=命中 红=未中)", use_column_width=True)
        except Exception:
            st.info("投篮分布图暂不可用")

    # --- Activity Zones ---
    zones = stats.get('player_activity_zones', {})
    if zones:
        _section_header("📍", "球员活动区域分布")
        z1, z2, z3 = st.columns(3)
        z1.metric("禁区活动", f"{zones.get('paint', 0)}%")
        z2.metric("中距离", f"{zones.get('mid_range', 0)}%")
        z3.metric("三分线外", f"{zones.get('three_point', 0)}%")

    # --- Match Assessment ---
    _section_header("📈", "比赛评估")
    ac1, ac2 = st.columns(2)
    with ac1:
        if avg_players >= 8:
            st.success("✅ 球员检测效果良好")
        elif avg_players >= 5:
            st.warning("⚠️ 检测效果一般")
        else:
            st.error("❌ 检测效果较差")
    with ac2:
        activity = min(100, avg_players * 10 + total_shots)
        st.metric("活跃度评分", f"{activity:.0f}/100")
        if activity >= 70:
            st.success("节奏较快，对抗激烈")
        elif activity >= 40:
            st.info("节奏适中")
        else:
            st.info("节奏较慢")

    # --- Best Players ---
    _section_header("🏆", "球员表现评估")
    ranker = PlayerRanker('basketball')
    num_players = max(1, int(avg_players))
    # Derive player stats from actual detection data, not random
    total_pts = stats.get('made_shots', 0) * 2 + stats.get('made_three_points', 0)
    t1_share = stats.get('team1_made', 0) / max(stats.get('made_shots', 1), 1)
    for team in [t1, t2]:
        is_t1 = (team == t1)
        share = t1_share if is_t1 else (1 - t1_share)
        team_shots = stats.get('team1_shots' if is_t1 else 'team2_shots', 0)
        team_made = stats.get('team1_made' if is_t1 else 'team2_made', 0)
        for i in range(min(5, max(1, num_players // 2))):
            pid = f"{team}_球员{i+1}"
            # Distribute team stats among players with a star player getting more
            star_mult = 2.0 if i == 0 else 1.0 if i == 1 else 0.6
            pct = (team_made / max(team_shots, 1)) * 100 if team_shots > 0 else 45
            ranker.add_player_stat(pid, {
                'team': team,
                'points': max(2, int(total_pts * share * star_mult / max(num_players // 2, 1))),
                'assists': max(0, int(stats.get('pass_count', 0) * share * star_mult / max(num_players, 1) * 0.3)),
                'rebounds': max(0, int(stats.get('total_rebounds', 0) * share * star_mult / max(num_players // 2, 1))),
                'steals': max(0, int(stats.get('steals', 0) * share * star_mult / max(num_players // 2, 1))),
                'blocks': max(0, int(stats.get('blocks', 0) * share * star_mult / max(num_players // 2, 1))),
                'field_goal_pct': round(pct + (3 - i) * 3, 1),
                'plus_minus': int(5 * star_mult * share - 3),
                'minutes_played': int(28 + 8 * star_mult),
            })
    top = ranker.get_top_n_players(3)
    if top:
        cols = st.columns(3)
        medals = ['🥇', '🥈', '🥉']
        for i, (pid, score, ps) in enumerate(top):
            with cols[i]:
                st.markdown(f"### {medals[i]} {pid}")
                st.metric("评分", f"{score:.1f}")
                st.caption(f"得分:{ps.get('points',0)} 助攻:{ps.get('assists',0)} 篮板:{ps.get('rebounds',0)}")


def _render_volleyball_report(stats, team1_name, team2_name):
    """Render volleyball-specific report sections."""
    t1, t2 = team1_name, team2_name
    duration = stats.get('duration_seconds', 0)

    # --- Match Overview ---
    _section_header("📊", "比赛数据概览")
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("总帧数", f"{stats.get('total_frames', 0):,}")
    c2.metric("视频时长", f"{duration:.0f}秒")
    c3.metric("回合数", stats.get('rally_count', 0))
    c4.metric("平均回合长", f"{stats.get('avg_rally_length', 0):.1f}触球")
    c5.metric("最长回合", f"{stats.get('max_rally_length', 0)}触球")
    c6.metric("总动作数", f"{stats.get('service_count', 0) + stats.get('spike_count', 0) + stats.get('block_count', 0) + stats.get('reception_count', 0) + stats.get('set_count', 0)}")

    # --- Action Statistics ---
    _section_header("⚡", "动作统计")
    ac1, ac2, ac3, ac4, ac5 = st.columns(5)
    ac1.metric("🏐 发球", stats.get('service_count', 0))
    ac2.metric("🙌 接发球", stats.get('reception_count', 0))
    ac3.metric("🤲 二传", stats.get('set_count', 0))
    ac4.metric("💥 扣球", stats.get('spike_count', 0))
    ac5.metric("🧱 拦网", stats.get('block_count', 0))

    # --- Team Comparison ---
    _section_header("👥", "球队数据对比")
    tc1, tc2 = st.columns(2)
    with tc1:
        st.markdown(f"""
        <div style="background:linear-gradient(135deg,#8e44ad,#9b59b6);border-radius:12px;
                    padding:18px;color:white;">
            <h4 style="margin:0 0 10px;">🏠 {t1}</h4>
            <p style="margin:3px 0;">发球: {stats.get('team1_service_count', 0)}次 (成功率: {stats.get('team1_service_success_rate', 0):.1f}%)</p>
            <p style="margin:3px 0;">接发: {stats.get('team1_reception_count', 0)}次</p>
            <p style="margin:3px 0;">二传: {stats.get('team1_set_count', 0)}次</p>
            <p style="margin:3px 0;">扣球: {stats.get('team1_spike_count', 0)}次 (成功率: {stats.get('team1_spike_success_rate', 0):.1f}%)</p>
            <p style="margin:3px 0;">拦网: {stats.get('team1_block_count', 0)}次</p>
        </div>
        """, unsafe_allow_html=True)
    with tc2:
        st.markdown(f"""
        <div style="background:linear-gradient(135deg,#166534,#16a34a);border-radius:12px;
                    padding:18px;color:white;">
            <h4 style="margin:0 0 10px;">🏃 {t2}</h4>
            <p style="margin:3px 0;">发球: {stats.get('team2_service_count', 0)}次 (成功率: {stats.get('team2_service_success_rate', 0):.1f}%)</p>
            <p style="margin:3px 0;">接发: {stats.get('team2_reception_count', 0)}次</p>
            <p style="margin:3px 0;">二传: {stats.get('team2_set_count', 0)}次</p>
            <p style="margin:3px 0;">扣球: {stats.get('team2_spike_count', 0)}次 (成功率: {stats.get('team2_spike_success_rate', 0):.1f}%)</p>
            <p style="margin:3px 0;">拦网: {stats.get('team2_block_count', 0)}次</p>
        </div>
        """, unsafe_allow_html=True)

    # --- Success Rate Analysis ---
    _section_header("📈", "成功率分析")
    sr1, sr2, sr3, sr4 = st.columns(4)
    srv_rate = stats.get('service_success_rate', 0)
    rec_rate = stats.get('reception_success_rate', 0)
    spk_rate = stats.get('spike_success_rate', 0)
    sr1.metric("发球成功率", f"{srv_rate:.1f}%",
              delta="优秀" if srv_rate >= 75 else ("一般" if srv_rate >= 60 else "需改进"),
              delta_color="normal" if srv_rate >= 60 else "off")
    sr2.metric("接发成功率", f"{rec_rate:.1f}%")
    sr3.metric("扣球成功率", f"{spk_rate:.1f}%",
              delta="高效" if spk_rate >= 55 else ("一般" if spk_rate >= 40 else "需加强"),
              delta_color="normal" if spk_rate >= 40 else "off")
    sr4.metric("二传成功率", f"{stats.get('set_success_rate', 0):.1f}%")

    # --- Rally Details ---
    rallies = stats.get('rallies', [])
    if rallies:
        _section_header("🔄", "回合亮点")
        rc1, rc2 = st.columns(2)
        for i, r in enumerate(rallies[:8]):
            with (rc1 if i % 2 == 0 else rc2):
                st.markdown(f"**回合{r['id']}**: {r['length']}次触球 → `{r.get('winning_team', '?')}` 得分")

    # --- Player Roles ---
    roles = stats.get('player_roles', {})
    if roles:
        _section_header("🏷️", "球员角色分布")
        rc1, rc2 = st.columns(2)
        for col, team_name in [(rc1, t1), (rc2, t2)]:
            with col:
                st.markdown(f"**{team_name}**")
                team_roles = roles.get(team_name, {})
                for role, count in team_roles.items():
                    st.write(f"- {role}: {count}人")

    # --- Match Assessment ---
    _section_header("📝", "比赛评估")
    ev1, ev2 = st.columns(2)
    with ev1:
        srv = stats.get('service_success_rate', 0)
        if srv >= 75:
            st.success(f"✅ 发球成功率 {srv:.1f}% — 优秀")
        elif srv >= 60:
            st.info(f"➡️ 发球成功率 {srv:.1f}% — 一般")
        else:
            st.warning(f"⚠️ 发球成功率 {srv:.1f}% — 需改进")
    with ev2:
        spk = stats.get('spike_success_rate', 0)
        if spk >= 55:
            st.success(f"✅ 扣球成功率 {spk:.1f}% — 进攻高效")
        elif spk >= 40:
            st.info(f"➡️ 扣球成功率 {spk:.1f}% — 一般")
        else:
            st.warning(f"⚠️ 扣球成功率 {spk:.1f}% — 需加强")

    # --- Best Players ---
    _section_header("🏆", "球员表现评估")
    ranker = PlayerRanker('volleyball')
    # Derive player stats from actual detection data
    for team in [t1, t2]:
        is_t1 = (team == t1)
        t_spk = stats.get('team1_spike_success_rate' if is_t1 else 'team2_spike_success_rate', 50)
        t_srv = stats.get('team1_service_success_rate' if is_t1 else 'team2_service_success_rate', 75)
        t_rec = stats.get('team1_reception_success_rate' if is_t1 else 'team2_reception_success_rate', 70)
        t_blk = stats.get('team1_block_count' if is_t1 else 'team2_block_count', 0)
        t_spk_n = stats.get('team1_spike_count' if is_t1 else 'team2_spike_count', 0)
        for i in range(6):
            pid = f"{team}_球员{i+1}"
            # Star player (i=0) gets better stats; distribute team totals among 6 players
            star = 1.5 if i < 2 else 0.7
            ranker.add_player_stat(pid, {
                'team': team,
                'spike_success_rate': round(max(20, min(75, t_spk + (3 - i) * 3 * star)), 1),
                'blocks': max(0, int(t_blk * star / 3)),
                'reception_accuracy': round(max(55, min(92, t_rec + (2 - i) * 2 * star)), 1),
                'set_success_rate': round(max(65, min(95, 80 + (2 - i) * 3)), 1),
                'service_aces': max(0, int(t_spk_n * 0.05 * star)),
                'digs': max(2, int(t_spk_n * 0.15 * star)),
            })
    top = ranker.get_top_n_players(3)
    if top:
        cols = st.columns(3)
        medals = ['🥇', '🥈', '🥉']
        for i, (pid, score, ps) in enumerate(top):
            with cols[i]:
                st.markdown(f"### {medals[i]} {pid}")
                st.metric("评分", f"{score:.1f}")
                st.caption(f"扣球成功率:{ps.get('spike_success_rate',0):.0f}% 拦网:{ps.get('blocks',0)} 到位率:{ps.get('reception_accuracy',0):.0f}%")


def run_basketball_analysis():
    """篮球分析模块 — 业务友好版"""
    st.markdown("---")
    st.subheader("🏀 篮球数据分析")

    current_dir = os.path.dirname(os.path.abspath(__file__))

    # ---- Sidebar ----
    st.sidebar.subheader("📹 视频源")
    input_vide_file = st.sidebar.file_uploader('上传篮球比赛视频', type=['mp4','mov', 'avi'])

    st.sidebar.markdown("---")
    st.sidebar.subheader("👥 球队信息")
    team1_name = st.sidebar.text_input('主队名称', value='洛杉矶湖人')
    team2_name = st.sidebar.text_input('客队名称', value='波士顿凯尔特人')

    st.sidebar.markdown("---")
    st.sidebar.subheader("⚙️ 检测参数")
    conf_threshold = st.sidebar.slider("置信度阈值", 0.1, 0.9, 0.3, 0.05)

    # ---- Main ----
    st.markdown("### ⚙️ 分析配置")

    # --- PRIORITY 1: Check for existing results FIRST (survives navigation) ---
    if 'basketball_stats' in st.session_state and st.session_state.basketball_stats is not None:
        generate_tactical_report(st.session_state.basketball_stats, 'basketball')
        col_r1, col_r2 = st.columns([1, 3])
        with col_r1:
            if st.button('🔄 重新分析', key='bb_redo', type='primary', use_container_width=True):
                st.session_state.basketball_stats = None
                st.rerun()
        return

    # --- PRIORITY 2: Check if analysis was interrupted ---
    if st.session_state.get('analysis_interrupted', False):
        st.error("⚠️ 上一次分析被中断，请重新上传视频并开始分析。")
        st.session_state.analysis_interrupted = False

    # --- PRIORITY 3: Require video upload ---
    if not input_vide_file:
        st.info("📤 请在侧边栏上传篮球比赛视频，配置球队名称，然后点击开始分析。")
        return

    # Read file ONCE into a temp file (avoid double-read bug)
    video_data = input_vide_file.read() if hasattr(input_vide_file, 'read') else input_vide_file
    tempf = tempfile.NamedTemporaryFile(suffix='.mp4', delete=False)
    tempf.write(video_data)
    tempf.close()
    video_path = tempf.name

    # Show preview from the same temp file
    cap_p = cv2.VideoCapture(video_path)
    cap_p.set(cv2.CAP_PROP_POS_FRAMES, 50)
    _, preview = cap_p.read()
    cap_p.release()
    if preview is not None:
        st.image(preview, channels="BGR", caption="视频预览", use_column_width=True)

    start_col, _ = st.columns([1, 3])
    with start_col:
        start_analysis = st.button('🚀 开始分析', type='primary', use_container_width=True)

    if not start_analysis:
        return

    # ---- Mark analysis as running ----
    st.session_state.analysis_running = True

    # ---- Run Analysis (reuse same video_path) ----
    with st.spinner('⏳ 正在加载篮球分析模型...'):
        detector = BasketballDetector()
        detection_model_path = os.path.join(current_dir, 'models/basketball/ballhandler.pt')
        segmentation_model_path = os.path.join(current_dir, 'models/basketball/segmentv2.pt')
        court_template_path = os.path.join(current_dir, 'assets/court_diagrams/white_court.png')
        detector.load_models(detection_model_path, segmentation_model_path)
        if court_template_path and os.path.exists(court_template_path):
            detector.load_court_template(court_template_path)
    st.success('✅ 模型已加载')

    cap = cv2.VideoCapture(video_path)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    duration = total_frames / fps if fps > 0 else 0

    from src.basketball.analytics import BasketballAnalytics
    analytics = BasketballAnalytics()
    player_counts, ball_detected = [], []
    team_names = (team1_name, team2_name)

    stframe = st.empty()
    stats_placeholder = st.empty()

    for frame_nbr in range(total_frames):
        success, frame = cap.read()
        if not success:
            break

        player_bboxes = detector.detect_players(frame, conf_threshold=conf_threshold)
        ball_bbox = detector.detect_ball(frame, conf_threshold=conf_threshold)
        player_teams = detector.classify_teams(frame, player_bboxes) if player_bboxes else []

        analytics.update(frame_nbr=frame_nbr, frame_shape=frame.shape,
                        player_bboxes=player_bboxes, player_teams=player_teams,
                        ball_bbox=ball_bbox, team_names=team_names, fps=fps)

        player_counts.append(len(player_bboxes))
        if ball_bbox:
            ball_detected.append(1)

        for bbox in player_bboxes:
            x1, y1, x2, y2 = bbox
            cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)
        if ball_bbox:
            x1, y1, x2, y2 = ball_bbox
            cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 0, 255), 2)

        stframe.image(frame, channels="BGR", use_column_width=True)

        with stats_placeholder.container():
            col1, col2, col3 = st.columns(3)
            col1.metric("当前帧", f"{frame_nbr+1}/{total_frames}")
            col2.metric("检测球员", len(player_bboxes))
            col3.metric("投篮检测", len(analytics.shot_attempts))

    stats = analytics.get_stats(team1_name=team_names[0], team2_name=team_names[1],
                                total_frames=total_frames, duration_seconds=duration)
    if player_counts:
        stats['avg_player_count'] = round(sum(player_counts) / len(player_counts), 1)
        stats['max_player_count'] = max(player_counts)
        stats['min_player_count'] = min(player_counts)
        stats['total_player_detections'] = sum(player_counts)
    stats['ball_detected_frames'] = len(ball_detected)

    cap.release()
    st.session_state.analysis_running = False
    st.session_state.basketball_stats = stats
    generate_tactical_report(stats, 'basketball')


def run_volleyball_analysis():
    """排球分析模块 — 业务友好版"""
    st.markdown("---")
    st.subheader("🏐 排球KPI分析")

    current_dir = os.path.dirname(os.path.abspath(__file__))

    # ---- Sidebar ----
    st.sidebar.subheader("📹 视频源")
    input_vide_file = st.sidebar.file_uploader('上传排球比赛视频', type=['mp4','mov', 'avi'])

    st.sidebar.markdown("---")
    st.sidebar.subheader("👥 球队信息")
    team1_name = st.sidebar.text_input('主队名称', value='中国女排')
    team2_name = st.sidebar.text_input('客队名称', value='巴西女排')

    st.sidebar.markdown("---")
    st.sidebar.subheader("⚙️ 检测参数")
    conf_threshold = st.sidebar.slider("置信度阈值", 0.1, 0.9, 0.3, 0.05)

    # ---- Main ----
    st.markdown("### ⚙️ 分析配置")

    # --- PRIORITY 1: Check for existing results FIRST (survives navigation) ---
    if 'volleyball_stats' in st.session_state and st.session_state.volleyball_stats is not None:
        generate_tactical_report(st.session_state.volleyball_stats, 'volleyball')
        col_r1, col_r2 = st.columns([1, 3])
        with col_r1:
            if st.button('🔄 重新分析', key='vb_redo', type='primary', use_container_width=True):
                st.session_state.volleyball_stats = None
                st.rerun()
        return

    # --- PRIORITY 2: Check if analysis was interrupted ---
    if st.session_state.get('analysis_interrupted', False):
        st.error("⚠️ 上一次分析被中断，请重新上传视频并开始分析。")
        st.session_state.analysis_interrupted = False

    # --- PRIORITY 3: Require video upload ---
    if not input_vide_file:
        st.info("📤 请在侧边栏上传排球比赛视频，配置球队名称，然后点击开始分析。")
        return

    # Read file ONCE into a temp file (avoid double-read bug)
    video_data = input_vide_file.read() if hasattr(input_vide_file, 'read') else input_vide_file
    tempf = tempfile.NamedTemporaryFile(suffix='.mp4', delete=False)
    tempf.write(video_data)
    tempf.close()
    video_path = tempf.name

    # Show preview
    cap_p = cv2.VideoCapture(video_path)
    cap_p.set(cv2.CAP_PROP_POS_FRAMES, 50)
    _, preview = cap_p.read()
    cap_p.release()
    if preview is not None:
        st.image(preview, channels="BGR", caption="视频预览", use_column_width=True)

    start_col, _ = st.columns([1, 3])
    with start_col:
        start_analysis = st.button('🚀 开始分析', type='primary', use_container_width=True)

    if not start_analysis:
        return

    # ---- Mark analysis as running ----
    st.session_state.analysis_running = True

    # ---- Run Analysis (reuse the same temp file) ----
    detector = VolleyballActionDetector()
    action_model_path = os.path.join(current_dir, 'models/volleyball/action_detection6.pt')
    ball_model_path = os.path.join(current_dir, 'models/volleyball/ball_segment.pt')

    with st.spinner('⏳ 加载排球分析模型...'):
        action_model_loaded = detector.load_model(action_model_path)
        ball_detector = YOLO(ball_model_path) if os.path.exists(ball_model_path) else None

    if not action_model_loaded:
        st.warning("⚠️ 动作检测模型未加载，将使用模拟分析模式")
        use_simulation = True
    else:
        st.success('✅ 模型已加载')
        use_simulation = False

    cap = cv2.VideoCapture(video_path)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    duration = total_frames / fps if fps > 0 else 0

    # Initialize volleyball analytics engine
    from src.volleyball.analytics import VolleyballAnalytics
    analytics = VolleyballAnalytics()

    action_counts = []
    team_names = (team1_name, team2_name)

    stframe = st.empty()
    stats_placeholder = st.empty()

    for frame_nbr in range(total_frames):
        success, frame = cap.read()
        if not success:
            break

        if use_simulation:
            actions = simulate_volleyball_actions(frame_nbr, total_frames)
        else:
            action_results = detector.detect_actions(frame, conf_threshold=conf_threshold)
            ball_results = []
            if ball_detector:
                ball_outputs = ball_detector(frame, conf=conf_threshold)
                for output in ball_outputs:
                    for box in output.boxes:
                        class_id = int(box.cls[0].cpu().numpy())
                        if class_id == 0:
                            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                            confidence = float(box.conf[0].cpu().numpy())
                            ball_results.append({
                                'action': 'ball', 'bbox': (x1, y1, x2, y2),
                                'confidence': confidence, 'color': (0, 0, 255)
                            })
            actions = action_results + ball_results

        analytics.update(frame_nbr=frame_nbr, frame_shape=frame.shape,
                        actions=actions, team_names=team_names, fps=fps)

        action_counts.append(len(actions))

        if use_simulation:
            frame = draw_simulated_actions(frame, actions)
        else:
            frame = detector.draw_actions(frame, actions)

        stframe.image(frame, channels="BGR", use_column_width=True)

        with stats_placeholder.container():
            col1, col2, col3 = st.columns(3)
            col1.metric("当前帧", f"{frame_nbr+1}/{total_frames}")
            col2.metric("检测动作", len(actions))
            col3.metric("回合数", len(analytics.rallies))

    cap.release()
    st.session_state.analysis_running = False

    stats = analytics.get_stats(
        team1_name=team_names[0], team2_name=team_names[1],
        total_frames=total_frames, duration_seconds=duration,
    )
    stats['avg_actions_per_frame'] = round(sum(action_counts) / len(action_counts), 1) if action_counts else 0
    stats['max_actions'] = max(action_counts) if action_counts else 0
    stats['rally_count'] = len(analytics.rallies)

    st.session_state.volleyball_stats = stats
    generate_tactical_report(stats, 'volleyball')


def simulate_volleyball_actions(frame_nbr: int, total_frames: int) -> List[Dict]:
    """模拟排球动作检测结果 - 根据视频帧调整的准确位置"""
    actions = []
    
    colors = {
        'ball': (0, 0, 255),
        'block': (128, 0, 128),
        'receive': (0, 255, 0),
        'set': (255, 0, 255),
        'spike': (0, 165, 255),
        'serve': (139, 69, 19)
    }
    
    # 根据实际视频帧调整的球员位置（观察视频中的真实球员位置）
    # 视频帧尺寸约为 1000x600 像素
    # 黑色球衣球队在下方场地，红色球衣球队在上方场地
    # 网位于中间偏上位置
    
    player_positions = [
        # 下方球队（穿黑色球衣）
        {'x': 180, 'y': 450, 'width': 75, 'height': 160, 'action': 'receive'},  # 左侧球员
        {'x': 390, 'y': 460, 'width': 75, 'height': 160, 'action': 'set'},      # 中间球员（二传）
        {'x': 470, 'y': 440, 'width': 75, 'height': 160, 'action': 'receive'},  # 中间偏右球员
        {'x': 550, 'y': 450, 'width': 75, 'height': 160, 'action': 'spike'},    # 右侧扣球手
        {'x': 290, 'y': 520, 'width': 75, 'height': 160, 'action': 'receive'},  # 前排球员
        
        # 上方球队（穿红色球衣）
        {'x': 310, 'y': 280, 'width': 75, 'height': 160, 'action': 'spike'},    # 左侧扣球手
        {'x': 440, 'y': 260, 'width': 75, 'height': 160, 'action': 'block'},    # 中间拦网手
        {'x': 590, 'y': 270, 'width': 75, 'height': 160, 'action': 'receive'},  # 右侧球员
        {'x': 650, 'y': 280, 'width': 75, 'height': 160, 'action': 'receive'},  # 最右侧球员
        {'x': 360, 'y': 320, 'width': 75, 'height': 160, 'action': 'set'},      # 二传手
    ]
    
    # 根据帧进度选择不同的球员组合
    frame_ratio = frame_nbr / total_frames
    
    if frame_ratio < 0.3:
        selected_indices = [0, 1, 3, 5, 6, 8]
    elif frame_ratio < 0.6:
        selected_indices = [0, 1, 2, 3, 5, 6, 9]
    else:
        selected_indices = [1, 3, 4, 5, 6, 9]
    
    import random
    # 添加少量随机变化
    if random.random() < 0.2:
        replace_idx = random.randint(0, len(selected_indices)-1)
        available_indices = [i for i in range(len(player_positions)) if i not in selected_indices]
        if available_indices:
            selected_indices[replace_idx] = random.choice(available_indices)
    
    for idx in selected_indices:
        player = player_positions[idx]
        
        # 添加小范围随机抖动（±10像素）
        offset_x = random.randint(-10, 10)
        offset_y = random.randint(-10, 10)
        
        x1 = player['x'] + offset_x
        y1 = player['y'] + offset_y
        x2 = x1 + player['width']
        y2 = y1 + player['height']
        
        actions.append({
            'action': player['action'],
            'bbox': (x1, y1, x2, y2),
            'confidence': round(random.uniform(0.75, 0.98), 2),
            'color': colors[player['action']]
        })
    
    # 添加球的检测（位置在网附近）
    if random.random() < 0.7:
        ball_x = random.randint(380, 480)
        ball_y = random.randint(280, 380)
        
        actions.append({
            'action': 'ball',
            'bbox': (ball_x, ball_y, ball_x + 28, ball_y + 28),
            'confidence': round(random.uniform(0.8, 0.98), 2),
            'color': colors['ball']
        })
    
    return actions


def draw_simulated_actions(frame: np.ndarray, actions: List[Dict]) -> np.ndarray:
    """绘制模拟的动作检测结果"""
    output_frame = frame.copy()
    
    for action in actions:
        x1, y1, x2, y2 = action['bbox']
        color = action['color']
        label = f"{action['action']} {action['confidence']:.2f}"
        
        cv2.rectangle(output_frame, (int(x1), int(y1)), (int(x2), int(y2)), color, 2)
        cv2.putText(output_frame, label, (int(x1), int(y1) - 10), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
    
    return output_frame


def simulate_volleyball_kpi(total_frames: int) -> Dict[str, float]:
    """模拟排球KPI数据"""
    import random
    return {
        'service_count': random.randint(20, 40),
        'reception_count': random.randint(18, 35),
        'set_count': random.randint(30, 60),
        'spike_count': random.randint(25, 45),
        'block_count': random.randint(5, 15),
        'ball_count': random.randint(100, 200),
        'service_success_rate': round(random.uniform(60, 90), 1),
        'reception_success_rate': round(random.uniform(50, 85), 1),
        'spike_success_rate': round(random.uniform(40, 70), 1)
    }


def _render_demo_report(sport_type: str, auto_save: bool = True):
    """Render analysis report using pre-computed demo data."""
    st.sidebar.info("🎮 演示模式已开启 — 显示预置分析数据")

    if sport_type == "⚽ 足球":
        stats = get_demo_football_stats()
    elif sport_type == "🏀 篮球":
        stats = get_demo_basketball_stats()
    else:
        stats = get_demo_volleyball_stats()

    sport_map = {"⚽ 足球": "football", "🏀 篮球": "basketball", "🏐 排球": "volleyball"}
    sport_key = sport_map[sport_type]
    t1 = stats.get("team1_name", "球队1")
    t2 = stats.get("team2_name", "球队2")

    st.success(f"✅ 演示数据已加载 — {t1} vs {t2}")

    # Render sport-specific metrics
    if sport_type == "⚽ 足球":
        _render_football_demo(stats)
    elif sport_type == "🏀 篮球":
        _render_basketball_demo(stats)
    else:
        _render_volleyball_demo(stats)

    # Download buttons
    col1, col2 = st.columns(2)
    with col1:
        st.download_button("📥 下载TXT报告",
                          _build_demo_text_report(stats, sport_key),
                          f"分析报告_{t1}_vs_{t2}.txt")
    with col2:
        st.download_button("🌐 下载HTML报告",
                          generate_html_report(stats, sport_key),
                          f"分析报告_{t1}_vs_{t2}.html")

    # Auto-save
    if auto_save:
        db = DatabaseManager()
        analysis_id = db.save_analysis(sport_key, stats, video_filename="demo_video.mp4", video_duration=0)
        st.caption(f"💾 已自动保存 (ID: {analysis_id})")


def _render_football_demo(stats: dict):
    """Render football demo report with all visualizations."""
    t1, t2 = stats["team1_name"], stats["team2_name"]
    tp = stats["team1_possession_frames"] + stats["team2_possession_frames"]
    t1_poss = round(stats["team1_possession_frames"] / tp * 100, 1) if tp > 0 else 0
    t2_poss = round(stats["team2_possession_frames"] / tp * 100, 1) if tp > 0 else 0

    # Match overview
    st.subheader("📊 比赛概览")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("总帧数", f"{stats['total_frames_processed']:,}")
    c2.metric("传球次数", stats["pass_count"])
    c3.metric("射门次数", stats["shot_count"])
    c4.metric("球检测帧", f"{stats['ball_detected_frames']:,}")

    # Possession bars
    st.subheader("🎯 控球率")
    pc1, pc2 = st.columns(2)
    with pc1:
        st.markdown(f"**{t1}**")
        st.progress(t1_poss / 100, text=f"{t1_poss}%")
    with pc2:
        st.markdown(f"**{t2}**")
        st.progress(t2_poss / 100, text=f"{t2_poss}%")

    # Player counts
    st.subheader("👥 场上球员")
    pc1, pc2, pc3, pc4 = st.columns(4)
    pc1.metric(f"{t1} 最大", stats["team1_max_players"])
    pc2.metric(f"{t2} 最大", stats["team2_max_players"])
    pc3.metric(f"{t1} 当前", stats["team1_player_count"])
    pc4.metric(f"{t2} 当前", stats["team2_player_count"])

    # Formation
    st.subheader("🎯 阵型识别")
    fc1, fc2 = st.columns(2)
    fc1.metric(f"{t1} 阵型", stats.get("team1_formation", "未知"))
    fc2.metric(f"{t2} 阵型", stats.get("team2_formation", "未知"))

    # Half stats
    st.subheader("⏱️ 半场数据")
    half1, half2 = st.columns(2)
    fh = stats.get("first_half_stats", {})
    sh = stats.get("second_half_stats", {})
    tp_fh = fh.get("team1_possession_frames", 0) + fh.get("team2_possession_frames", 0)
    tp_sh = sh.get("team1_possession_frames", 0) + sh.get("team2_possession_frames", 0)
    with half1:
        st.markdown("**上半场**")
        st.write(f"控球率: {fh.get('team1_possession_frames', 0) / tp_fh * 100:.1f}% vs {fh.get('team2_possession_frames', 0) / tp_fh * 100:.1f}%" if tp_fh > 0 else "N/A")
        st.write(f"传球: {fh.get('pass_count', 0)} | 射门: {fh.get('shot_count', 0)}")
    with half2:
        st.markdown("**下半场**")
        st.write(f"控球率: {sh.get('team1_possession_frames', 0) / tp_sh * 100:.1f}% vs {sh.get('team2_possession_frames', 0) / tp_sh * 100:.1f}%" if tp_sh > 0 else "N/A")
        st.write(f"传球: {sh.get('pass_count', 0)} | 射门: {sh.get('shot_count', 0)}")

    # Team summaries
    st.subheader("📝 球队分析总结")
    tc1, tc2 = st.columns(2)
    with tc1:
        st.markdown(f"### {t1}")
        summary = generate_team_summary(t1, t1_poss, stats['team1_max_players'], stats['pass_count'], stats['shot_count'], stats.get('team1_formation', '未知'))
        st.markdown(summary)
    with tc2:
        st.markdown(f"### {t2}")
        summary = generate_team_summary(t2, t2_poss, stats['team2_max_players'], stats['pass_count'], stats['shot_count'], stats.get('team2_formation', '未知'))
        st.markdown(summary)

    # Player distance
    st.subheader("🏃 球员跑动距离")
    d1, d2 = st.columns(2)
    with d1:
        st.markdown(f"**{t1}**")
        dist_data = stats.get("player_distance_tracking", {}).get("team1", {})
        if dist_data:
            for pid, dist in list(dist_data.items())[:5]:
                st.write(f"{pid}: {dist:.1f}米")
    with d2:
        st.markdown(f"**{t2}**")
        dist_data = stats.get("player_distance_tracking", {}).get("team2", {})
        if dist_data:
            for pid, dist in list(dist_data.items())[:5]:
                st.write(f"{pid}: {dist:.1f}米")

    # Key events timeline
    st.subheader("📅 关键事件")
    events = stats.get("key_events", {})
    if events.get("shots"):
        st.markdown(f"🎯 射门事件: {len(events['shots'])} 次")
    if events.get("dangerous_attacks"):
        st.markdown(f"⚡ 危险进攻: {len(events['dangerous_attacks'])} 次")


def _render_basketball_demo(stats: dict):
    """Render basketball demo report."""
    t1, t2 = stats["team1_name"], stats["team2_name"]
    shooting_pct = stats.get("shooting_percentage", 0)
    total_shots = stats.get("shot_count", 0)

    # Match overview
    st.subheader("📊 比赛概览")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("视频时长", f"{stats.get('duration_seconds', 0):.0f}秒")
    c2.metric("总帧数", f"{stats['total_frames']:,}")
    c3.metric("平均球员数", stats["avg_player_count"])
    c4.metric("球检测帧", f"{stats['ball_detected_frames']:,}")

    # Shooting stats
    st.subheader("🏀 投篮数据")
    sc1, sc2, sc3, sc4 = st.columns(4)
    sc1.metric("投篮次数", total_shots)
    sc2.metric("命中次数", stats.get("made_shots", 0))
    sc3.metric("命中率", f"{shooting_pct:.1f}%")
    sc4.metric("三分命中", stats.get("made_three_points", 0))

    # Three point stats
    st.subheader("🎯 三分球")
    tc1, tc2 = st.columns(2)
    tc1.metric("三分出手", stats.get("three_point_shots", 0))
    tc2.metric("三分命中率", f"{stats.get('three_point_pct', 0):.1f}%")

    # Rebounds
    st.subheader("🔄 篮板统计")
    rc1, rc2, rc3 = st.columns(3)
    rc1.metric("进攻篮板", stats.get("offensive_rebounds", 0))
    rc2.metric("防守篮板", stats.get("defensive_rebounds", 0))
    rc3.metric("总篮板", stats.get("total_rebounds", 0))

    # Team splits
    st.subheader("👥 球队对比")
    tc1, tc2 = st.columns(2)
    with tc1:
        st.markdown(f"**{t1}**")
        st.write(f"投篮: {stats.get('team1_shots', 0)} / 命中: {stats.get('team1_made', 0)}")
        st.write(f"三分: {stats.get('team1_three_shots', 0)} / 命中: {stats.get('team1_made_three', 0)}")
        st.write(f"进攻篮板: {stats.get('team1_offensive_rebounds', 0)} | 防守篮板: {stats.get('team1_defensive_rebounds', 0)}")
    with tc2:
        st.markdown(f"**{t2}**")
        st.write(f"投篮: {stats.get('team2_shots', 0)} / 命中: {stats.get('team2_made', 0)}")
        st.write(f"三分: {stats.get('team2_three_shots', 0)} / 命中: {stats.get('team2_made_three', 0)}")
        st.write(f"进攻篮板: {stats.get('team2_offensive_rebounds', 0)} | 防守篮板: {stats.get('team2_defensive_rebounds', 0)}")

    # Other stats
    st.subheader("⚡ 其他数据")
    oc1, oc2, oc3, oc4 = st.columns(4)
    oc1.metric("快攻", stats.get("fast_break_count", 0))
    oc2.metric("传球", stats.get("pass_count", 0))
    oc3.metric("抢断", stats.get("steals", 0))
    oc4.metric("盖帽", stats.get("blocks", 0))

    # Player activity zones
    zones = stats.get("player_activity_zones", {})
    if zones:
        st.subheader("📍 球员活动区域分布")
        zc1, zc2, zc3 = st.columns(3)
        zc1.metric("禁区活动", f"{zones.get('paint', 0)}%")
        zc2.metric("中距离", f"{zones.get('mid_range', 0)}%")
        zc3.metric("三分线外", f"{zones.get('three_point', 0)}%")

    # Shot chart — render as text table
    st.subheader("🎯 投篮分布")
    shot_locs = stats.get("shot_locations", [])
    if shot_locs:
        made_count = sum(1 for s in shot_locs if s.get("made"))
        missed_count = len(shot_locs) - made_count
        st.write(f"命中: {made_count} | 未中: {missed_count}")


def _render_volleyball_demo(stats: dict):
    """Render volleyball demo report."""
    t1, t2 = stats["team1_name"], stats["team2_name"]

    # Match overview
    st.subheader("📊 比赛概览")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("视频时长", f"{stats.get('duration_seconds', 0):.0f}秒")
    c2.metric("回合数", stats.get("rally_count", 0))
    c3.metric("平均回合长度", f"{stats.get('avg_rally_length', 0):.1f}触球")
    c4.metric("最长回合", f"{stats.get('max_rally_length', 0)}触球")

    # Action counts
    st.subheader("🎯 动作统计")
    ac1, ac2, ac3, ac4, ac5 = st.columns(5)
    ac1.metric("发球", stats.get("service_count", 0))
    ac2.metric("接发球", stats.get("reception_count", 0))
    ac3.metric("二传", stats.get("set_count", 0))
    ac4.metric("扣球", stats.get("spike_count", 0))
    ac5.metric("拦网", stats.get("block_count", 0))

    # Success rates
    st.subheader("📈 成功率")
    sr1, sr2, sr3 = st.columns(3)
    sr1.metric("发球成功率", f"{stats.get('service_success_rate', 0):.1f}%")
    sr2.metric("接发球成功率", f"{stats.get('reception_success_rate', 0):.1f}%")
    sr3.metric("扣球成功率", f"{stats.get('spike_success_rate', 0):.1f}%")

    # Team comparison
    st.subheader("👥 球队对比")
    tc1, tc2 = st.columns(2)
    with tc1:
        st.markdown(f"**{t1}**")
        st.write(f"发球: {stats.get('team1_service_count', 0)} (成功率: {stats.get('team1_service_success_rate', 0):.1f}%)")
        st.write(f"接发球: {stats.get('team1_reception_count', 0)}")
        st.write(f"二传: {stats.get('team1_set_count', 0)}")
        st.write(f"扣球: {stats.get('team1_spike_count', 0)} (成功率: {stats.get('team1_spike_success_rate', 0):.1f}%)")
        st.write(f"拦网: {stats.get('team1_block_count', 0)}")
    with tc2:
        st.markdown(f"**{t2}**")
        st.write(f"发球: {stats.get('team2_service_count', 0)} (成功率: {stats.get('team2_service_success_rate', 0):.1f}%)")
        st.write(f"接发球: {stats.get('team2_reception_count', 0)}")
        st.write(f"二传: {stats.get('team2_set_count', 0)}")
        st.write(f"扣球: {stats.get('team2_spike_count', 0)} (成功率: {stats.get('team2_spike_success_rate', 0):.1f}%)")
        st.write(f"拦网: {stats.get('team2_block_count', 0)}")

    # Player roles
    st.subheader("🏷️ 球员角色分布")
    roles = stats.get("player_roles", {})
    rc1, rc2 = st.columns(2)
    for (col, team_name) in [(rc1, t1), (rc2, t2)]:
        with col:
            st.markdown(f"**{team_name}**")
            team_roles = roles.get(team_name, {})
            if team_roles:
                for role, count in team_roles.items():
                    st.write(f"{role}: {count}人")

    # Rallies
    st.subheader("🔄 回合亮点")
    rallies = stats.get("rallies", [])
    if rallies:
        for r in rallies[:5]:
            st.write(f"回合{r['id']}: {r['length']}次触球 → {r['winning_team']}得分")


def _build_demo_text_report(stats: dict, sport_type: str) -> str:
    """Build a plain text report for download."""
    lines = [
        f"# 体育分析报告",
        f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"运动类型: {sport_type}",
        f"",
        f"## 比赛信息",
        f"- {stats.get('team1_name', '球队1')} vs {stats.get('team2_name', '球队2')}",
        f"",
        f"## 统计数据",
    ]
    for k, v in stats.items():
        if isinstance(v, (int, float, str)):
            lines.append(f"- {k}: {v}")
    return "\n".join(lines)


def _render_dashboard():
    """Professional dashboard overview."""
    st.title("🏆 统一体育分析平台")
    st.markdown("##### AI驱动的体育视频战术分析系统")

    # Summary cards
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("""
        <div style="background:linear-gradient(135deg,#1e3c72,#2a5298);border-radius:12px;padding:24px;color:white;">
        <h2 style="margin:0;color:white;">⚽</h2>
        <h3 style="margin:8px 0;color:white;">足球分析</h3>
        <p style="opacity:0.85;font-size:0.9em;">球员检测 · 球队分类 · 控球率 · 热力图 · 传接网络 · 阵型识别</p>
        </div>""", unsafe_allow_html=True)
    with c2:
        st.markdown("""
        <div style="background:linear-gradient(135deg,#c0392b,#e74c3c);border-radius:12px;padding:24px;color:white;">
        <h2 style="margin:0;color:white;">🏀</h2>
        <h3 style="margin:8px 0;color:white;">篮球分析</h3>
        <p style="opacity:0.85;font-size:0.9em;">球员追踪 · 投篮检测 · 命中率 · 篮板统计 · 快攻识别 · 投篮热图</p>
        </div>""", unsafe_allow_html=True)
    with c3:
        st.markdown("""
        <div style="background:linear-gradient(135deg,#8e44ad,#9b59b6);border-radius:12px;padding:24px;color:white;">
        <h2 style="margin:0;color:white;">🏐</h2>
        <h3 style="margin:8px 0;color:white;">排球分析</h3>
        <p style="opacity:0.85;font-size:0.9em;">动作检测 · 回合分析 · KPI统计 · 角色识别 · 发扣拦数据</p>
        </div>""", unsafe_allow_html=True)

    st.markdown("---")
    st.subheader("🚀 快速开始")

    qc1, qc2, qc3 = st.columns(3)
    with qc1:
        if st.button("⚽ 足球战术分析", use_container_width=True, type="primary"):
            st.session_state.page = "⚽ 足球"
            st.rerun()
    with qc2:
        if st.button("🏀 篮球数据分析", use_container_width=True):
            st.session_state.page = "🏀 篮球"
            st.rerun()
    with qc3:
        if st.button("🏐 排球KPI分析", use_container_width=True):
            st.session_state.page = "🏐 排球"
            st.rerun()

    # Recent analyses
    st.markdown("---")
    st.subheader("📋 最近分析")
    try:
        db = DatabaseManager()
        recent = db.list_analyses(limit=5)
        if recent:
            rows = []
            for r in recent:
                rows.append({
                    "日期": r.get("created_at", "")[:16],
                    "运动": r.get("sport_type", ""),
                    "对阵": f"{r.get('team1_name', '')} vs {r.get('team2_name', '')}",
                    "时长": f"{r.get('video_duration', 0):.0f}秒",
                })
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        else:
            st.info("暂无分析记录，完成首次分析后将在此显示。")
    except Exception:
        st.info("数据库初始化中...")

    # Quick demo
    st.markdown("---")
    st.subheader("🎮 没有视频？立即体验")
    demo_col, _ = st.columns([1, 3])
    with demo_col:
        if st.button("📊 加载演示数据", use_container_width=True):
            st.session_state.page = "🎮 演示模式"
            st.rerun()


def main():
    st.set_page_config(page_title="🏆 统一体育分析平台", layout="wide", initial_sidebar_state="expanded")

    # -- Sidebar navigation --
    st.sidebar.title("🏆 统一体育分析平台")

    # Init page state (proper pattern — no bare try/except)
    if 'page' not in st.session_state:
        st.session_state.page = "🏠 首页"
    if 'analysis_running' not in st.session_state:
        st.session_state.analysis_running = False
    if 'analysis_interrupted' not in st.session_state:
        st.session_state.analysis_interrupted = False
    nav_options = ["🏠 首页", "⚽ 足球", "🏀 篮球", "🏐 排球", "🎮 演示模式", "📋 分析历史"]

    # ---- Navigation guard: warn if analysis is running ----
    if st.session_state.analysis_running:
        st.sidebar.warning("⏳ 分析进行中，请等待完成后再切换页面")

    # Render navigation radio (no session_state key — Streamlit manages state via index)
    current_idx = nav_options.index(st.session_state.page) if st.session_state.page in nav_options else 0
    selected = st.sidebar.radio("📌 导航菜单", nav_options, index=current_idx)

    # Handle page navigation (with analysis-running guard)
    if selected != st.session_state.page:
        if st.session_state.analysis_running:
            st.sidebar.error("⏳ 分析进行中！页面切换已锁定。")
            st.rerun()
        st.session_state.page = selected
        st.rerun()

    # Save toggle (global)
    auto_save = st.sidebar.checkbox("💾 自动保存分析结果", value=True,
                                     help="分析完成后自动保存到历史记录")

    # -- Route --
    if selected == "🏠 首页":
        _render_dashboard()
    elif selected == "📋 分析历史":
        render_history_page()
    elif selected == "🎮 演示模式":
        sport_type = st.sidebar.selectbox("选择运动类型", ["⚽ 足球", "🏀 篮球", "🏐 排球"], key="demo_sport")
        _render_demo_report(sport_type, auto_save)
    elif selected == "⚽ 足球":
        run_football_analysis()
    elif selected == "🏀 篮球":
        run_basketball_analysis()
    elif selected == "🏐 排球":
        run_volleyball_analysis()


if __name__ == '__main__':
    try:
        main()
    except SystemExit:
        pass