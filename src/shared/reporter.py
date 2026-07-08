"""
UnifiedReporter — generates downloadable HTML reports using the shared Tailwind + ECharts theme.
All three sports share the same modern visual layout for consistency.
"""
import os
import json
import pandas as pd
from datetime import datetime
from typing import Dict, Any, Optional

from .html_theme import (
    html_page, html_cover, html_section_start, html_section_end,
    html_stat_card, html_table_comparison, html_chart_container,
    chart_bar_comparison_script, chart_donut_pair_script,
)


class UnifiedReporter:
    def __init__(self):
        pass

    def generate_report(self, sport_type: str, stats: Dict[str, Any],
                       output_dir: str = 'outputs') -> str:
        """Generate a modern themed HTML report and save to disk."""
        if sport_type not in ('football', 'basketball', 'volleyball'):
            return ""

        t1 = stats.get('team1_name', '球队1')
        t2 = stats.get('team2_name', '球队2')
        now = datetime.now().strftime('%Y-%m-%d %H:%M')

        body, chart_scripts = self._build_body(sport_type, stats, t1, t2, now)
        html = html_page(f"赛后复盘报告 - {t1} vs {t2}", body, sport_type,
                        chart_scripts=chart_scripts)

        os.makedirs(output_dir, exist_ok=True)
        filename = f"{sport_type}_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        filepath = os.path.join(output_dir, filename)

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html)
        return filepath

    def _build_body(self, sport_type: str, stats: dict, t1: str, t2: str, now: str):
        emoji = {'football': '⚽', 'basketball': '🏀', 'volleyball': '🏐'}
        titles = {
            'football': '足球战术深度分析报告',
            'basketball': '篮球深度分析报告',
            'volleyball': '排球KPI深度分析报告',
        }
        e = emoji.get(sport_type, '📊')
        title = titles.get(sport_type, '体育分析报告')

        # Cover
        cover_html = html_cover(e, title, t1, "🏠", "bg-blue-700/80",
                               t2, "🏃", "bg-emerald-600/80", sport_type, now)

        if sport_type == 'football':
            stats_html, scripts = self._football_stats(stats, t1, t2)
        elif sport_type == 'basketball':
            stats_html, scripts = self._basketball_stats(stats, t1, t2)
        else:
            stats_html, scripts = self._volleyball_stats(stats, t1, t2)

        return cover_html + stats_html, scripts

    # ---- Football ----
    def _football_stats(self, s, t1, t2):
        tp = s.get('team1_possession_frames', 0) + s.get('team2_possession_frames', 0)
        t1_poss = round(s.get('team1_possession_frames', 0) / tp * 100, 1) if tp > 0 else 50
        t2_poss = round(100 - t1_poss, 1)
        t1_poss_frames = s.get('team1_possession_frames', 0)
        t2_poss_frames = s.get('team2_possession_frames', 0)
        passes = s.get('pass_count', 0)
        shots = s.get('shot_count', 0)

        body = html_section_start("📊 比赛数据总览")
        body += '<div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 sm:gap-4">'
        body += html_stat_card(f"{s.get('total_frames_processed', 0):,}", "分析总帧数", highlight=True)
        body += html_stat_card(f"{t1_poss}%", f"{t1} 控球率")
        body += html_stat_card(f"{t2_poss}%", f"{t2} 控球率")
        body += html_stat_card(str(passes), "全场传球")
        body += html_stat_card(str(shots), "全场射门")
        body += html_stat_card(f"{s.get('team1_formation', '?')} vs {s.get('team2_formation', '?')}", "阵型对比")
        body += '</div>'
        body += html_section_end()

        body += html_section_start("🎯 控球率")
        body += f"""<div class="grid grid-cols-1 md:grid-cols-2 gap-5">
            <div class="card card-china p-5 rounded-xl">
                <h3 class="text-lg font-bold text-white mb-3">{t1}</h3>
                <div class="progress-bar mb-2"><div class="progress-fill progress-china" style="width:{t1_poss}%">{t1_poss}%</div></div>
            </div>
            <div class="card card-brazil p-5 rounded-xl">
                <h3 class="text-lg font-bold text-white mb-3">{t2}</h3>
                <div class="progress-bar mb-2"><div class="progress-fill progress-brazil" style="width:{t2_poss}%">{t2_poss}%</div></div>
            </div>
        </div>"""
        body += html_section_end()

        # Raw data table
        body += html_section_start("📋 完整数据")
        raw_rows = ""
        for k, v in s.items():
            if isinstance(v, (dict, list)):
                continue
            raw_rows += f"""<tr class="hover:bg-slate-800/30"><td class="px-4 py-2.5 border-b border-slate-700/40 font-semibold text-white">{k}</td>
                <td class="px-4 py-2.5 border-b border-slate-700/40 text-slate-300">{v}</td></tr>"""
        body += f"""<div class="overflow-x-auto rounded-xl border border-slate-700/50"><table class="w-full border-collapse">
            <thead><tr><th class="bg-slate-800 text-blue-300 px-4 py-3 text-left font-bold text-xs uppercase">指标</th>
            <th class="bg-slate-800 text-blue-300 px-4 py-3 text-left font-bold text-xs uppercase">数值</th></tr></thead>
            <tbody>{raw_rows}</tbody></table></div>"""
        body += html_section_end()

        # Charts
        scripts = chart_bar_comparison_script(
            "repFbBar", ["控球帧数", "传球次数", "射门次数"],
            t1, [t1_poss_frames, passes, shots], "#2563EB",
            t2, [t2_poss_frames, passes, shots], "#16A34A",
        )
        scripts += chart_donut_pair_script(
            "repFbDonut", t1, t1_poss, "#3B82F6", "🏠",
            t2, t2_poss, "#22C55E", "🏃", series1_name="控球占比"
        )
        body += html_section_start("📊 数据可视化")
        body += '<div class="grid grid-cols-1 md:grid-cols-2 gap-5">'
        body += html_chart_container("repFbBar", 340, "核心数据对比")
        body += html_chart_container("repFbDonut", 340, "控球率对比")
        body += '</div>'
        body += html_section_end()

        return body, scripts

    # ---- Basketball ----
    def _basketball_stats(self, s, t1, t2):
        shots = s.get('shot_count', 0)
        made = s.get('made_shots', 0)
        pct = round(made / shots * 100, 1) if shots > 0 else 0
        t1_shots = s.get('team1_shots', 0)
        t1_made = s.get('team1_made', 0)
        t1_pct = round(t1_made / t1_shots * 100, 1) if t1_shots > 0 else 0
        t2_shots = s.get('team2_shots', 0)
        t2_made = s.get('team2_made', 0)
        t2_pct = round(t2_made / t2_shots * 100, 1) if t2_shots > 0 else 0
        t1_off = s.get('team1_offensive_rebounds', 0)
        t1_def = s.get('team1_defensive_rebounds', 0)
        t2_off = s.get('team2_offensive_rebounds', 0)
        t2_def = s.get('team2_defensive_rebounds', 0)

        body = html_section_start("📊 比赛数据总览")
        body += '<div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 sm:gap-4">'
        body += html_stat_card(str(shots), "总投篮", highlight=True)
        body += html_stat_card(str(made), "命中数")
        body += html_stat_card(f"{pct}%", "命中率")
        body += html_stat_card(str(s.get('three_point_shots', 0)), "三分出手")
        body += html_stat_card(str(s.get('offensive_rebounds', 0) + s.get('defensive_rebounds', 0)), "总篮板")
        body += html_stat_card(str(s.get('fast_break_count', 0)), "快攻")
        body += '</div>'
        body += html_section_end()

        body += html_section_start("👥 球队对比")
        body += html_table_comparison(
            ["指标", t1, t2],
            [
                ("投篮/命中", f"{t1_shots}/{t1_made}", f"{t2_shots}/{t2_made}"),
                ("投篮命中率", f"{t1_pct}%", f"{t2_pct}%"),
                ("三分命中", str(s.get('team1_made_three', 0)), str(s.get('team2_made_three', 0))),
                ("进攻篮板", str(t1_off), str(t2_off)),
                ("防守篮板", str(t1_def), str(t2_def)),
            ],
            t1_color="text-orange-300", t2_color="text-emerald-300"
        )
        body += html_section_end()

        # Raw data table
        body += html_section_start("📋 完整数据")
        raw_rows = ""
        for k, v in s.items():
            if isinstance(v, (dict, list)):
                continue
            raw_rows += f"""<tr class="hover:bg-slate-800/30"><td class="px-4 py-2.5 border-b border-slate-700/40 font-semibold text-white">{k}</td>
                <td class="px-4 py-2.5 border-b border-slate-700/40 text-slate-300">{v}</td></tr>"""
        body += f"""<div class="overflow-x-auto rounded-xl border border-slate-700/50"><table class="w-full border-collapse">
            <thead><tr><th class="bg-slate-800 text-blue-300 px-4 py-3 text-left font-bold text-xs uppercase">指标</th>
            <th class="bg-slate-800 text-blue-300 px-4 py-3 text-left font-bold text-xs uppercase">数值</th></tr></thead>
            <tbody>{raw_rows}</tbody></table></div>"""
        body += html_section_end()

        # Charts
        scripts = chart_bar_comparison_script(
            "repBbBar", ["投篮出手", "命中数", "总篮板", "快攻"],
            t1, [t1_shots, t1_made, t1_off + t1_def, s.get('fast_break_count', 0)], "#EA580C",
            t2, [t2_shots, t2_made, t2_off + t2_def, s.get('fast_break_count', 0)], "#16A34A",
        )
        scripts += chart_donut_pair_script(
            "repBbDonut", t1, t1_pct, "#F97316", "🏠",
            t2, t2_pct, "#22C55E", "🏃", series1_name="投篮命中"
        )
        body += html_section_start("📊 数据可视化")
        body += '<div class="grid grid-cols-1 md:grid-cols-2 gap-5">'
        body += html_chart_container("repBbBar", 340, "核心数据对比")
        body += html_chart_container("repBbDonut", 340, "投篮命中率对比")
        body += '</div>'
        body += html_section_end()

        return body, scripts

    # ---- Volleyball ----
    def _volleyball_stats(self, s, t1, t2):
        t1_srv = s.get('team1_service_count', 0)
        t2_srv = s.get('team2_service_count', 0)
        t1_spk = s.get('team1_spike_count', 0)
        t2_spk = s.get('team2_spike_count', 0)
        t1_blk = s.get('team1_block_count', 0)
        t2_blk = s.get('team2_block_count', 0)
        t1_srv_rate = s.get('team1_service_success_rate', 0)
        t2_srv_rate = s.get('team2_service_success_rate', 0)
        t1_spk_rate = s.get('team1_spike_success_rate', 0)
        t2_spk_rate = s.get('team2_spike_success_rate', 0)

        body = html_section_start("📊 比赛数据总览")
        body += '<div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 sm:gap-4">'
        body += html_stat_card(str(s.get('rally_count', 0)), "回合数", highlight=True)
        body += html_stat_card(str(s.get('service_count', 0)), "发球")
        body += html_stat_card(str(s.get('spike_count', 0)), "扣球")
        body += html_stat_card(str(s.get('block_count', 0)), "拦网")
        body += html_stat_card(f'{s.get("avg_rally_length", 0)}触球', "平均回合")
        body += html_stat_card(f'{s.get("max_rally_length", 0)}触球', "最长回合")
        body += '</div>'
        body += html_section_end()

        body += html_section_start("👥 球队对比")
        body += html_table_comparison(
            ["指标", t1, t2],
            [
                ("发球次数", str(t1_srv), str(t2_srv)),
                ("发球成功率", f"{t1_srv_rate:.1f}%", f"{t2_srv_rate:.1f}%"),
                ("扣球次数", str(t1_spk), str(t2_spk)),
                ("扣球成功率", f"{t1_spk_rate:.1f}%", f"{t2_spk_rate:.1f}%"),
                ("拦网", str(t1_blk), str(t2_blk)),
            ]
        )
        body += html_section_end()

        # Raw data table
        body += html_section_start("📋 完整数据")
        raw_rows = ""
        for k, v in s.items():
            if isinstance(v, (dict, list)):
                continue
            raw_rows += f"""<tr class="hover:bg-slate-800/30"><td class="px-4 py-2.5 border-b border-slate-700/40 font-semibold text-white">{k}</td>
                <td class="px-4 py-2.5 border-b border-slate-700/40 text-slate-300">{v}</td></tr>"""
        body += f"""<div class="overflow-x-auto rounded-xl border border-slate-700/50"><table class="w-full border-collapse">
            <thead><tr><th class="bg-slate-800 text-blue-300 px-4 py-3 text-left font-bold text-xs uppercase">指标</th>
            <th class="bg-slate-800 text-blue-300 px-4 py-3 text-left font-bold text-xs uppercase">数值</th></tr></thead>
            <tbody>{raw_rows}</tbody></table></div>"""
        body += html_section_end()

        # Charts
        scripts = chart_bar_comparison_script(
            "repVbBar", ["发球次数", "扣球次数", "拦网次数"],
            t1, [t1_srv, t1_spk, t1_blk], "#DC2626",
            t2, [t2_srv, t2_spk, t2_blk], "#16A34A",
        )
        scripts += chart_donut_pair_script(
            "repVbDonut", t1, t1_spk_rate, "#EF4444", "🏠",
            t2, t2_spk_rate, "#22C55E", "🏃", series1_name="扣球成功"
        )
        body += html_section_start("📊 数据可视化")
        body += '<div class="grid grid-cols-1 md:grid-cols-2 gap-5">'
        body += html_chart_container("repVbBar", 340, "核心数据对比")
        body += html_chart_container("repVbDonut", 340, "扣球成功率对比")
        body += '</div>'
        body += html_section_end()

        return body, scripts

    def export_to_csv(self, stats: Dict[str, Any], output_dir: str = 'outputs') -> list:
        os.makedirs(output_dir, exist_ok=True)
        csv_files = []
        stats_df = pd.DataFrame(list(stats.items()), columns=['统计项', '数值'])
        stats_path = os.path.join(output_dir, 'stats.csv')
        stats_df.to_csv(stats_path, index=False, encoding='utf-8-sig')
        csv_files.append(('统计数据', stats_path))
        return csv_files
