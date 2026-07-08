"""
Centralized HTML theme — generates reports IDENTICAL to the static masterpiece.
Every class name, HTML structure, CSS rule matches the upgrade template exactly.
"""
import re
from datetime import datetime


# ======================================================================
#  CSS — exact copy of the static upgrade template
# ======================================================================
_STATIC_CSS = """<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');

    :root {
        --china-primary: #DC2626;
        --china-light: #EF4444;
        --china-dark: #991B1B;
        --brazil-primary: #16A34A;
        --brazil-light: #22C55E;
        --brazil-gold: #EAB308;
    }

    * { margin: 0; padding: 0; box-sizing: border-box; }

    html { scroll-behavior: smooth; }

    body {
        font-family: 'Inter', 'Microsoft YaHei', 'PingFang SC', 'Helvetica Neue', system-ui, sans-serif;
        background: linear-gradient(180deg, #020617 0%, #0f172a 30%, #0a0f1e 100%);
        color: #e2e8f0; line-height: 1.8;
        -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale;
        min-height: 100vh; overflow-x: hidden;
    }

    body::before {
        content: ''; position: fixed; inset: 0;
        background:
            radial-gradient(ellipse 80% 50% at 20% 0%, rgba(220,38,38,0.06) 0%, transparent 50%),
            radial-gradient(ellipse 60% 40% at 80% 100%, rgba(22,163,74,0.05) 0%, transparent 50%),
            radial-gradient(ellipse 40% 60% at 50% 50%, rgba(59,130,246,0.03) 0%, transparent 60%);
        pointer-events: none; z-index: 0;
    }

    .content-wrapper { position: relative; z-index: 1; }

    .cover-gradient {
        background: linear-gradient(135deg,
            #7f1d1d 0%, #991b1b 15%, #dc2626 30%,
            #1e293b 48%, #0f172a 52%,
            #166534 70%, #15803d 85%, #14532d 100%);
        background-size: 200% 200%; animation: coverShift 10s ease infinite;
    }
    @keyframes coverShift {
        0%, 100% { background-position: 0% 50%; }
        25% { background-position: 50% 30%; }
        50% { background-position: 100% 50%; }
        75% { background-position: 50% 70%; }
    }

    .cover-overlay {
        background:
            radial-gradient(ellipse at 25% 20%, rgba(239,68,68,0.3) 0%, transparent 60%),
            radial-gradient(ellipse at 75% 80%, rgba(34,197,94,0.25) 0%, transparent 60%),
            radial-gradient(ellipse at 50% 50%, rgba(255,255,255,0.05) 0%, transparent 70%);
    }

    .card {
        background: linear-gradient(180deg, rgba(30,41,59,0.8) 0%, rgba(15,23,42,0.9) 100%);
        border: 1px solid rgba(51,65,85,0.5); border-radius: 1rem;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    .card:hover {
        border-color: rgba(71,85,105,0.8);
        box-shadow: 0 20px 40px -12px rgba(0,0,0,0.5);
        transform: translateY(-2px);
    }
    .card-china  { border-left: 3px solid var(--china-primary); }
    .card-brazil { border-left: 3px solid var(--brazil-primary); }

    .stat-card {
        background: linear-gradient(135deg, rgba(30,41,59,0.7) 0%, rgba(15,23,42,0.85) 100%);
        border: 1px solid rgba(51,65,85,0.4); border-radius: 0.875rem;
        padding: 1.5rem 1rem; text-align: center;
        transition: all 0.3s ease; position: relative; overflow: hidden;
    }
    .stat-card::after {
        content: ''; position: absolute; bottom: 0; left: 0; right: 0; height: 3px;
        background: linear-gradient(90deg, transparent, rgba(59,130,246,0.5), transparent);
        transform: scaleX(0); transition: transform 0.3s ease;
    }
    .stat-card:hover { transform: translateY(-4px); box-shadow: 0 16px 32px -8px rgba(0,0,0,0.5); border-color: rgba(71,85,105,0.6); }
    .stat-card:hover::after { transform: scaleX(1); }
    .stat-card-highlight {
        background: linear-gradient(135deg, rgba(37,99,235,0.25) 0%, rgba(124,58,237,0.2) 100%);
        border-color: rgba(59,130,246,0.5);
    }

    .section-divider {
        height: 1px;
        background: linear-gradient(90deg, transparent, rgba(71,85,105,0.5), transparent);
        margin: 1.5rem 0;
    }

    .progress-bar { height: 2rem; background: rgba(30,41,59,0.8); border-radius: 1rem; overflow: hidden; position: relative; }
    .progress-fill { height: 100%; border-radius: 1rem; display: flex; align-items: center; justify-content: flex-end; padding-right: 1rem; font-weight: 700; font-size: 0.875rem; transition: width 1.8s cubic-bezier(0.4, 0, 0.2, 1); }
    .progress-china  { background: linear-gradient(90deg, #991b1b, #dc2626, #ef4444); box-shadow: 0 0 20px rgba(220,38,38,0.3); }
    .progress-brazil { background: linear-gradient(90deg, #166534, #16a34a, #22c55e); box-shadow: 0 0 20px rgba(22,163,74,0.3); }

    .insight { border-radius: 0 0.75rem 0.75rem 0; padding: 1rem 1.25rem; margin: 0.75rem 0; font-size: 0.9375rem; line-height: 1.7; }
    .insight-good { border-left: 4px solid #22c55e; background: rgba(34,197,94,0.08); }
    .insight-warn { border-left: 4px solid #eab308; background: rgba(234,179,8,0.08); }
    .insight-bad  { border-left: 4px solid #ef4444; background: rgba(239,68,68,0.08); }

    .suggestion-list li {
        padding: 0.875rem 1.25rem; margin: 0.5rem 0;
        background: rgba(30,41,59,0.4); border-radius: 0.625rem;
        border-left: 3px solid #3b82f6; transition: all 0.2s ease;
    }
    .suggestion-list li:hover { background: rgba(30,41,59,0.7); border-left-color: #60a5fa; transform: translateX(4px); }

    .report-body h2 { font-size: 1.35rem; font-weight: 800; color: #fff; margin: 2rem 0 0.875rem; padding-bottom: 0.5rem; border-bottom: 1px solid rgba(51,65,85,0.5); }
    .report-body h3 { font-size: 1.1rem; font-weight: 700; color: #93c5fd; margin: 1.5rem 0 0.75rem; }
    .report-body h4 { font-size: 1rem; font-weight: 600; color: #cbd5e1; margin: 1rem 0 0.5rem; }
    .report-body p  { color: #cbd5e1; font-size: 0.97rem; margin: 0.625rem 0; line-height: 1.85; }
    .report-body strong { color: #fff; font-weight: 700; }
    .report-body em     { color: #94a3b8; font-style: italic; }
    .report-body blockquote { border-left: 3px solid #3b82f6; padding: 0.75rem 1.25rem; margin: 1rem 0; background: rgba(59,130,246,0.06); border-radius: 0 0.5rem 0.5rem 0; color: #cbd5e1; }
    .report-body table { width: 100%; border-collapse: collapse; margin: 1rem 0; }
    .report-body th    { background: rgba(30,41,59,0.8); color: #93c5fd; padding: 0.75rem 1rem; font-weight: 700; text-align: left; font-size: 0.875rem; text-transform: uppercase; letter-spacing: 0.05em; white-space: nowrap; }
    .report-body td    { padding: 0.75rem 1rem; border-bottom: 1px solid rgba(51,65,85,0.4); color: #e2e8f0; font-size: 0.9375rem; }
    .report-body tr:last-child td { border-bottom: none; }
    .report-body tr:nth-child(even) td { background: rgba(30,41,59,0.3); }
    .report-body .divider { border: none; border-top: 1px solid rgba(51,65,85,0.4); margin: 1.5rem 0; }

    .tag { display: inline-block; padding: 0.25rem 0.75rem; border-radius: 1rem; font-size: 0.75rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; }
    .tag-good { background: rgba(34,197,94,0.2); color: #4ade80; border: 1px solid rgba(34,197,94,0.3); }
    .tag-ok   { background: rgba(234,179,8,0.2); color: #facc15; border: 1px solid rgba(234,179,8,0.3); }
    .tag-bad  { background: rgba(239,68,68,0.2); color: #f87171; border: 1px solid rgba(239,68,68,0.3); }

    .chart-container { width: 100%; min-height: 400px; }

    ::-webkit-scrollbar { width: 8px; }
    ::-webkit-scrollbar-track { background: #0f172a; }
    ::-webkit-scrollbar-thumb { background: #334155; border-radius: 4px; }
    ::-webkit-scrollbar-thumb:hover { background: #475569; }

    @keyframes fadeInUp {
        from { opacity: 0; transform: translateY(30px); }
        to   { opacity: 1; transform: translateY(0); }
    }
    .animate-in { animation: fadeInUp 0.6s ease-out forwards; }
    .delay-100 { animation-delay: 0.1s; opacity: 0; }
    .delay-200 { animation-delay: 0.2s; opacity: 0; }
    .delay-300 { animation-delay: 0.3s; opacity: 0; }
    .delay-400 { animation-delay: 0.4s; opacity: 0; }
    .delay-500 { animation-delay: 0.5s; opacity: 0; }

    @media print {
        body { background: #fff; color: #1a1a2e; }
        .card, .stat-card { background: #fff; border: 1px solid #ddd; box-shadow: none; break-inside: avoid; }
        .card:hover, .stat-card:hover { transform: none; }
        .cover-gradient { animation: none; }
        .chart-container { break-inside: avoid; }
    }
</style>"""


# ======================================================================
#  TAILWIND CONFIG — exact copy of static template
# ======================================================================
_TAILWIND = """<script src="https://cdn.tailwindcss.com"></script>
<script>
    tailwind.config = {
        theme: {
            extend: {
                colors: {
                    china: { 50:'#fef2f2',100:'#fee2e2',200:'#fecaca',300:'#fca5a5',400:'#f87171',500:'#ef4444',600:'#dc2626',700:'#b91c1c',800:'#991b1b',900:'#7f1d1d' },
                    brazil: { 50:'#f0fdf4',100:'#dcfce7',200:'#bbf7d0',300:'#86efac',400:'#4ade80',500:'#22c55e',600:'#16a34a',700:'#15803d',800:'#166534',900:'#14532d' },
                    surface: { 50:'#f8fafc',100:'#f1f5f9',200:'#e2e8f0',300:'#cbd5e1',400:'#94a3b8',500:'#64748b',600:'#475569',700:'#334155',800:'#1e293b',850:'#172033',900:'#0f172a',950:'#020617' }
                },
                fontFamily: { sans: ['\"Inter\"','\"Microsoft YaHei\"','\"PingFang SC\"','\"Helvetica Neue\"','system-ui','sans-serif'] },
                animation: { 'pulse-slow': 'pulse 4s cubic-bezier(0.4, 0, 0.6, 1) infinite' },
            }
        }
    }
</script>"""

_ECHARTS = '<script src="https://cdn.jsdelivr.net/npm/echarts@5.5.0/dist/echarts.min.js"></script>'


# ======================================================================
#  HTML HELPERS — output matches static template exactly
# ======================================================================

def html_page(title: str, body_content: str, cover_class: str = "default", chart_scripts: str = "") -> str:
    """Full page wrapper — identical structure to the static upgrade template.
    (cover_class kept for backward compatibility; no longer used since all covers use .cover-gradient)"""
    year = datetime.now().year
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    {_TAILWIND}
    {_ECHARTS}
    {_STATIC_CSS}
</head>
<body class="min-h-screen">
<div class="content-wrapper max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 pb-16">
{body_content}
    <div class="animate-in delay-500 text-center py-8 border-t border-slate-800/50 mt-4">
        <p class="text-slate-500 text-sm">本报告由 AI 体育分析引擎自动生成 | 基于 YOLOv8 深度学习视频检测</p>
        <p class="text-slate-600 text-xs mt-1">Unified Sports Analytics Platform &copy; {year}</p>
    </div>
</div>
{chart_scripts}
</body>
</html>"""


def _delay_class(n: int) -> str:
    """Map 1-5 to delay-100 through delay-500 (matches static template)."""
    return {1: 'delay-100', 2: 'delay-200', 3: 'delay-300', 4: 'delay-400', 5: 'delay-500'}.get(n, '')


def html_section_start(title: str, icon: str = "", delay: int = 0) -> str:
    """Opening tags for a card section — matches static template structure."""
    d = _delay_class(delay)
    return f"""<div class="animate-in {d}">
        <div class="card p-6 sm:p-8 mb-6">
            <h2 class="text-xl sm:text-2xl font-extrabold text-white mb-6 pb-3 border-b border-slate-700/50 flex items-center gap-3">
                <span class="text-2xl">{icon}</span> {title}
            </h2>"""


def html_section_end() -> str:
    return "        </div>\n    </div>"


def html_stat_card(value: str, label: str, highlight: bool = False, span_cols: bool = False) -> str:
    """Generate a stat card matching the static template exactly."""
    cls = 'stat-card stat-card-highlight' if highlight else 'stat-card'
    if span_cols:
        cls += ' col-span-2 sm:col-span-1'
    return f"""<div class="{cls}">
                    <div class="text-4xl sm:text-5xl font-black text-white mb-1">{value}</div>
                    <div class="text-sm text-blue-300/80 font-semibold uppercase tracking-wider">{label}</div>
                </div>"""


def html_chart_container(chart_id: str, height: int = 360, title: str = "", subtitle: str = "") -> str:
    """Generate an ECharts container matching static template."""
    t = f'<h3 class="text-lg font-bold text-white mb-2 text-center">{title}</h3>\n' if title else ''
    s = f'<p class="text-sm text-slate-400 text-center mb-3">{subtitle}</p>\n' if subtitle else ''
    return f"""<div class="bg-slate-900/50 rounded-xl p-4 mb-6">
                {t}{s}<div id="{chart_id}" class="chart-container" style="height: {height}px;"></div>
            </div>"""


def html_table_comparison(headers: list, rows: list, t1_color: str = "text-red-400", t2_color: str = "text-emerald-400") -> str:
    """Styled comparison table matching static template."""
    h = ""
    for i, x in enumerate(headers):
        align = "text-center" if i > 0 else "text-left"
        h += f'<th class="bg-slate-800 text-blue-300 px-5 py-3.5 {align} font-bold text-sm uppercase tracking-wider whitespace-nowrap">{x}</th>'
    body = ""
    for row in rows:
        body += f"""<tr class="hover:bg-slate-800/30 transition-colors">
                            <td class="px-5 py-3.5 border-b border-slate-700/50 font-semibold text-white">{row[0]}</td>
                            <td class="px-5 py-3.5 border-b border-slate-700/50 text-center {t1_color} font-bold">{row[1]}</td>
                            <td class="px-5 py-3.5 border-b border-slate-700/50 text-center {t2_color} font-bold">{row[2]}</td>
                        </tr>"""
    return f"""<div class="overflow-x-auto rounded-xl border border-slate-700/50">
                <table class="w-full border-collapse">
                    <thead><tr>{h}</tr></thead>
                    <tbody>{body}</tbody>
                </table>
            </div>"""


def html_insight(text: str, level: str = "good") -> str:
    return f'<div class="insight insight-{level}"><strong>💡 分析洞察：</strong>{text}</div>'


def html_suggestion_list(items: list) -> str:
    lis = "".join(f'<li>{item}</li>' for item in items)
    return f'<ul class="suggestion-list" style="list-style:none; padding:0;">{lis}</ul>'


def html_team_card_custom(team: str, flag: str, color: str, border_class: str, content: str) -> str:
    return f"""<div class="{border_class} card p-4 rounded-lg">
                        <h3 style="color:{color}; margin-top:0;">{flag} {team}</h3>
                        {content}
                    </div>"""


# ======================================================================
#  COVER — matches static template exactly
# ======================================================================

def html_cover(sport_emoji: str, title: str, t1_name: str, t1_flag: str, t1_color_bg: str,
               t2_name: str, t2_flag: str, t2_color_bg: str, cover_css_class: str = "default",
               date_str: str = None) -> str:
    """Cover section matching the static upgrade template exactly.
    (cover_css_class is kept for backward compatibility; all covers now use .cover-gradient)"""
    if date_str is None:
        date_str = datetime.now().strftime('%Y-%m-%d %H:%M')
    return f"""<div class="cover-gradient relative rounded-2xl overflow-hidden my-8 shadow-2xl shadow-red-900/20">
        <div class="cover-overlay absolute inset-0"></div>
        <div class="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-red-500 via-amber-400 to-emerald-500"></div>
        <div class="absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r from-emerald-500 via-amber-400 to-red-500"></div>
        <div class="relative z-10 text-center py-16 px-6 sm:py-20 sm:px-10">
            <div class="inline-block mb-6">
                <div class="text-6xl sm:text-7xl drop-shadow-2xl animate-pulse-slow">{sport_emoji}</div>
            </div>
            <h1 class="text-3xl sm:text-4xl md:text-5xl lg:text-6xl font-black text-white mb-3 tracking-tight drop-shadow-xl">{title}</h1>
            <div class="flex items-center justify-center gap-3 sm:gap-6 my-6">
                <div class="flex items-center gap-3 {t1_color_bg} backdrop-blur-sm rounded-xl px-5 py-3 shadow-lg">
                    <span class="text-2xl">{t1_flag}</span>
                    <span class="text-xl sm:text-2xl font-bold text-white">{t1_name}</span>
                </div>
                <div class="flex flex-col items-center">
                    <span class="text-3xl sm:text-4xl font-black text-white/80 drop-shadow-lg">VS</span>
                </div>
                <div class="flex items-center gap-3 {t2_color_bg} backdrop-blur-sm rounded-xl px-5 py-3 shadow-lg">
                    <span class="text-2xl">{t2_flag}</span>
                    <span class="text-xl sm:text-2xl font-bold text-white">{t2_name}</span>
                </div>
            </div>
            <p class="text-white/50 text-sm sm:text-base uppercase tracking-[0.15em] mt-4">{date_str} &nbsp;|&nbsp; AI 体育分析引擎</p>
        </div>
    </div>"""


# ======================================================================
#  ECHARTS SCRIPTS — exact copy of static template
# ======================================================================

def chart_bar_comparison_script(chart_id: str, categories: list,
                                 series1_name: str, series1_data: list, series1_color: str,
                                 series2_name: str, series2_data: list, series2_color: str) -> str:
    """ECharts horizontal bar chart — identical to static template."""
    import json
    return f"""
<script>
(function() {{
    var dom = document.getElementById('{chart_id}');
    if (!dom) return;
    var chart = echarts.init(dom);
    var tc = '#94a3b8', tcb = '#e2e8f0', ac = '#334155', sc = '#1e293b';
    var option = {{
        tooltip: {{
            trigger:'axis', axisPointer:{{type:'shadow'}},
            backgroundColor:'rgba(15,23,42,0.95)', borderColor:'#334155',
            textStyle:{{color:'#e2e8f0',fontSize:13}},
            formatter:function(p){{
                var s='<strong>'+p[0].name+'</strong><br/>';
                p.forEach(function(x){{ s+='<span style=\"display:inline-block;width:10px;height:10px;border-radius:50%;background:'+x.color+';margin-right:6px;\"></span>'+x.seriesName+': <strong>'+x.value+'</strong><br/>'; }});
                return s;
            }}
        }},
        legend: {{ data:[{json.dumps(series1_name, ensure_ascii=False)},{json.dumps(series2_name, ensure_ascii=False)}], bottom:0, textStyle:{{color:tcb,fontSize:13}}, itemGap:30 }},
        grid: {{ left:'3%',right:'8%',top:'8%',bottom:'14%',containLabel:true }},
        xAxis: {{ type:'value', axisLine:{{lineStyle:{{color:ac}}}}, axisTick:{{show:false}}, axisLabel:{{color:tc,fontSize:12}}, splitLine:{{lineStyle:{{color:sc,type:'dashed'}}}}, name:'次数', nameTextStyle:{{color:tc,fontSize:12}}, minInterval:1 }},
        yAxis: {{ type:'category', data:{json.dumps(categories, ensure_ascii=False)}, axisLine:{{lineStyle:{{color:ac}}}}, axisTick:{{show:false}}, axisLabel:{{color:tcb,fontSize:13,fontWeight:'bold'}}, inverse:true }},
        series: [
            {{ name:{json.dumps(series1_name, ensure_ascii=False)}, type:'bar', data:{json.dumps(series1_data)},
               itemStyle: {{ borderRadius:[0,6,6,0], color:new echarts.graphic.LinearGradient(0,0,1,0,[ {{offset:0,color:'{series1_color}'}},{{offset:1,color:'#F87171'}} ]) }},
               label: {{ show:true,position:'right',color:'#FCA5A5',fontSize:12,fontWeight:'bold', formatter:function(p){{return p.value>0?p.value:'';}} }},
               barMaxWidth:36,
               emphasis: {{ itemStyle: {{ color:new echarts.graphic.LinearGradient(0,0,1,0,[ {{offset:0,color:'#B91C1C'}},{{offset:1,color:'#EF4444'}} ]) }} }}
            }},
            {{ name:{json.dumps(series2_name, ensure_ascii=False)}, type:'bar', data:{json.dumps(series2_data)},
               itemStyle: {{ borderRadius:[0,6,6,0], color:new echarts.graphic.LinearGradient(0,0,1,0,[ {{offset:0,color:'{series2_color}'}},{{offset:1,color:'#4ADE80'}} ]) }},
               label: {{ show:true,position:'right',color:'#86EFAC',fontSize:12,fontWeight:'bold', formatter:function(p){{return p.value>0?p.value:'';}} }},
               barMaxWidth:36,
               emphasis: {{ itemStyle: {{ color:new echarts.graphic.LinearGradient(0,0,1,0,[ {{offset:0,color:'#15803D'}},{{offset:1,color:'#22C55E'}} ]) }} }}
            }}
        ]
    }};
    chart.setOption(option);
    window.addEventListener('resize',function(){{chart.resize();}});
}})();
</script>"""


def chart_donut_pair_script(chart_id: str,
                             t1_name: str, t1_value: float, t1_color: str, t1_flag: str,
                             t2_name: str, t2_value: float, t2_color: str, t2_flag: str,
                             series1_name: str = "成功", series0_name: str = "未成功") -> str:
    """ECharts paired donut chart — identical to static template."""
    import json
    t1r = round(100.0 - t1_value, 1)
    t2r = round(100.0 - t2_value, 1)
    return f"""
<script>
(function() {{
    var dom = document.getElementById('{chart_id}');
    if (!dom) return;
    var chart = echarts.init(dom);
    var tcb = '#e2e8f0';
    var option = {{
        tooltip: {{ trigger:'item', backgroundColor:'rgba(15,23,42,0.95)', borderColor:'#334155', textStyle:{{color:'#e2e8f0',fontSize:13}}, formatter:'{{b}}: <strong>{{c}}%</strong>' }},
        legend: {{ bottom:0, textStyle:{{color:tcb,fontSize:12}}, itemGap:24 }},
        series: [
            {{ name:{json.dumps(t1_name, ensure_ascii=False)}, type:'pie', radius:['50%','72%'], center:['28%','48%'], avoidLabelOverlap:false,
               itemStyle:{{borderRadius:6,borderColor:'#0f172a',borderWidth:3}},
               label:{{show:true,position:'center',formatter:'{t1_value}%',fontSize:22,fontWeight:'bold',color:'#FCA5A5'}},
               emphasis:{{label:{{fontSize:26,fontWeight:'bold'}},scaleSize:8}},
               data:[ {{value:{t1_value},name:{json.dumps(series1_name, ensure_ascii=False)},itemStyle:{{color:'{t1_color}'}}}}, {{value:{t1r},name:{json.dumps(series0_name, ensure_ascii=False)},itemStyle:{{color:'#1e293b'}}}} ]
            }},
            {{ name:{json.dumps(t2_name, ensure_ascii=False)}, type:'pie', radius:['50%','72%'], center:['72%','48%'], avoidLabelOverlap:false,
               itemStyle:{{borderRadius:6,borderColor:'#0f172a',borderWidth:3}},
               label:{{show:true,position:'center',formatter:'{t2_value}%',fontSize:22,fontWeight:'bold',color:'#86EFAC'}},
               emphasis:{{label:{{fontSize:26,fontWeight:'bold'}},scaleSize:8}},
               data:[ {{value:{t2_value},name:{json.dumps(series1_name, ensure_ascii=False)},itemStyle:{{color:'{t2_color}'}}}}, {{value:{t2r},name:{json.dumps(series0_name, ensure_ascii=False)},itemStyle:{{color:'#1e293b'}}}} ]
            }}
        ],
        graphic: [
            {{type:'text',left:'21%',top:'28%',style:{{text:'{t1_flag}',fontSize:18,fontWeight:'bold'}}}},
            {{type:'text',left:'65%',top:'28%',style:{{text:'{t2_flag}',fontSize:18,fontWeight:'bold'}}}}
        ]
    }};
    chart.setOption(option);
    window.addEventListener('resize',function(){{chart.resize();}});
}})();
</script>"""


# ======================================================================
#  MARKDOWN → HTML (report-body compatible)
# ======================================================================

def markdown_to_html(md: str) -> str:
    """Convert markdown to HTML using report-body classes."""
    lines = md.split('\n')
    out = []
    in_table, in_list = False, False
    table_rows = []

    for line in lines:
        s = line.strip()
        if s in ('---', '***'):
            if in_table:
                out.append(_build_table(table_rows)); table_rows = []; in_table = False
            if in_list:
                out.append('</ul>'); in_list = False
            out.append('<hr class="divider">')
            continue
        if s.startswith('|') and s.endswith('|'):
            cells = [c.strip() for c in s.strip('|').split('|')]
            if not in_table: in_table = True; table_rows = []
            if all(re.match(r'^[-:]+$', c) for c in cells): continue
            table_rows.append(cells); continue
        elif in_table and not s.startswith('|'):
            out.append(_build_table(table_rows)); table_rows = []; in_table = False
        if re.match(r'^(\d+\.\s|-\s)', s):
            if not in_list:
                out.append('<ul class="suggestion-list" style="list-style:none;padding:0;">'); in_list = True
            content = re.sub(r'^(\d+\.\s|-\s)', '', s)
            out.append(f'<li>{_inline(content)}</li>'); continue
        elif in_list and not re.match(r'^(\d+\.\s|-\s)', s):
            out.append('</ul>'); in_list = False
        if s.startswith('# '): out.append(f'<h2>{_inline(s[2:])}</h2>')
        elif s.startswith('## '): out.append(f'<h3>{_inline(s[3:])}</h3>')
        elif s.startswith('### '): out.append(f'<h4 style="font-size:1rem;font-weight:600;color:#cbd5e1;margin:1rem 0 0.5rem;">{_inline(s[4:])}</h4>')
        elif s.startswith('> '): out.append(f'<blockquote>{_inline(s[2:])}</blockquote>')
        elif s == '': out.append('')
        else: out.append(f'<p>{_inline(s)}</p>')
    if in_table: out.append(_build_table(table_rows))
    if in_list: out.append('</ul>')
    return '\n'.join(out)


def _build_table(rows: list) -> str:
    if not rows or len(rows) < 1: return ''
    header, body_rows = rows[0], rows[1:] if len(rows) > 1 else []
    h = '<div class="overflow-x-auto rounded-lg border border-slate-700/40"><table>\n<thead><tr>'
    for cell in header: h += f'<th>{_inline(cell)}</th>'
    h += '</tr></thead>\n<tbody>'
    for row in body_rows:
        h += '<tr>'
        for cell in row: h += f'<td>{_inline(cell)}</td>'
        h += '</tr>'
    h += '</tbody></table></div>'
    return h


def _inline(text: str) -> str:
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'\*(.+?)\*', r'<em>\1</em>', text)
    text = re.sub(r'`(.+?)`', r'<code style="background:#1e293b;padding:2px 8px;border-radius:4px;font-size:0.9em;color:#e879f9;">\1</code>', text)
    return text


# ======================================================================
#  LEGACY
# ======================================================================
def get_shared_css() -> str:
    return ""
