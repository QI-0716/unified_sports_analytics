"""
Comprehensive sports analysis reporter — generates professional-grade post-match
reports with multi-section detailed analysis, tactical breakdowns, team performance
comparisons, and actionable improvement recommendations.
"""
from datetime import datetime
from typing import Dict, Any


# ======================================================================
#  FOOTBALL — Comprehensive Post-Match Report
# ======================================================================
def generate_detailed_football_report(stats: Dict[str, Any]) -> str:
    t1 = stats.get('team1_name', '主队')
    t2 = stats.get('team2_name', '客队')
    total = stats.get('total_frames_processed', 0)
    tp = stats.get('team1_possession_frames', 0) + stats.get('team2_possession_frames', 0)
    t1_poss = round(stats.get('team1_possession_frames', 0) / tp * 100, 1) if tp > 0 else 50
    t2_poss = round(100 - t1_poss, 1)
    passes = stats.get('pass_count', 0)
    shots = stats.get('shot_count', 0)
    t1_form = stats.get('team1_formation', '未识别')
    t2_form = stats.get('team2_formation', '未识别')
    ball_frames = stats.get('ball_detected_frames', 0)
    t1_players = stats.get('team1_max_players', 0)
    t2_players = stats.get('team2_max_players', 0)

    fh = stats.get('first_half_stats', {})
    sh = stats.get('second_half_stats', {})
    fh_t1p = fh.get('team1_possession_frames', 0)
    fh_t2p = fh.get('team2_possession_frames', 0)
    fh_tp = fh_t1p + fh_t2p
    sh_t1p = sh.get('team1_possession_frames', 0)
    sh_t2p = sh.get('team2_possession_frames', 0)
    sh_tp = sh_t1p + sh_t2p
    fh_t1_rate = round(fh_t1p / fh_tp * 100, 1) if fh_tp > 0 else 50
    sh_t1_rate = round(sh_t1p / sh_tp * 100, 1) if sh_tp > 0 else 50
    fh_pass = fh.get('pass_count', 0)
    sh_pass = sh.get('pass_count', 0)
    fh_shot = fh.get('shot_count', 0)
    sh_shot = sh.get('shot_count', 0)

    events = stats.get('key_events', {})
    shot_events = len(events.get('shots', []))
    danger = len(events.get('dangerous_attacks', []))

    # Ball detection rate
    ball_rate = round(ball_frames / total * 100, 1) if total > 0 else 0

    # ---- EXECUTIVE SUMMARY ----
    if t1_poss >= 58:
        summary = f"{t1}在本场比赛中展现出明显控球优势（{t1_poss}%），整体控制比赛节奏；{t2}采取较为务实的防守反击策略，控球率{t2_poss}%。"
    elif t1_poss >= 52:
        summary = f"两队控球率接近（{t1} {t1_poss}% vs {t2} {t2_poss}%），中场争夺激烈，比赛节奏紧凑。"
    else:
        summary = f"{t2}控球占优（{t2_poss}%），{t1}在控球率上处于劣势（{t1_poss}%），需要加强中场控制。"
    if passes >= 400:
        summary += f" 全场比赛传球{passes}次，配合流畅，技术含量较高。"
    if shots >= 12:
        summary += f" 射门{shots}次创造出{shot_events}次威胁，进攻端活跃。"
    if danger >= 8:
        summary += f" {danger}次危险进攻表明双方都创造了可观的得分机会。"

    # ---- POSSESSION DEPTH ----
    if t1_poss >= 60:
        poss_level = "显著优势"
        poss_detail = f"{t1}在中场的控制力明显强于{t2}，控球率高出{t1_poss - t2_poss:.0f}个百分点。这种控球优势通常转化为更多的进攻组织机会和更少的防守压力。"
    elif t1_poss >= 53:
        poss_level = "略微优势"
        poss_detail = f"{t1}控球率略有领先（{t1_poss}% vs {t2_poss}%），差距不大，双方在中场的争夺十分激烈。"
    elif t1_poss >= 47:
        poss_level = "基本持平"
        poss_detail = f"两队控球率几乎持平，中场势均力敌。这种情况下，把握关键机会的能力尤为重要。"
    else:
        poss_level = "处于劣势"
        poss_detail = f"{t1}在控球方面处于劣势（{t1_poss}% vs {t2_poss}%），需要更多地依靠防守反击和定位球创造机会。"

    # Half-by-half change
    if abs(fh_t1_rate - sh_t1_rate) >= 8:
        if sh_t1_rate > fh_t1_rate:
            half_change = f"值得注意的是，{t1}在下半场的控球率从上半场的{fh_t1_rate}%提升至{sh_t1_rate}%，提高了{sh_t1_rate - fh_t1_rate:.0f}个百分点，表明中场休息时的战术调整起到了积极作用。"
        else:
            half_change = f"值得注意的是，{t1}在下半场的控球率从上半场的{fh_t1_rate}%下降至{sh_t1_rate}%，降低了{fh_t1_rate - sh_t1_rate:.0f}个百分点，可能存在体能下降或对手战术调整的影响。"
    elif abs(fh_t1_rate - sh_t1_rate) >= 4:
        half_change = f"上下半场控球率变化较小（{fh_t1_rate}%→{sh_t1_rate}%），{t1}整体发挥较为稳定。"
    else:
        half_change = f"上下半场控球率基本稳定（{fh_t1_rate}%→{sh_t1_rate}%），两队均保持了较为一致的比赛节奏。"

    # ---- ATTACKING ----
    if passes >= 500:
        pass_level = "优秀"
        pass_detail = f"全场{passes}次传球的进攻组织十分流畅，反映出球队良好的传球默契和战术执行力。高传球次数往往意味着球队能够有效控制比赛节奏。"
    elif passes >= 250:
        pass_level = "良好"
        pass_detail = f"全场{passes}次传球表现稳健，球队的进攻组织基本有序，但仍有提升空间，特别是在进攻三区的关键传球上。"
    else:
        pass_level = "待提升"
        pass_detail = f"全场{passes}次传球相对偏少，反映出球队可能在传控配合上存在不足，需要加强中场衔接和传跑默契。"

    if shots >= 15:
        shot_level = "火力充足"
        shot_detail = f"全场{shots}次射门显示出强大的进攻火力，平均每{total // max(shots, 1)}帧就有一次射门尝试。{'其中' + str(shot_events) + '次射门构成直接威胁。' if shot_events > 0 else ''}"
    elif shots >= 8:
        shot_level = "中等"
        shot_detail = f"全场{shots}次射门进攻威胁适中。射门转化率和射门质量是决定比赛结果的关键因素。"
    else:
        shot_level = "不足"
        shot_detail = f"全场仅{shots}次射门，进攻威胁明显不足。前场创造力和最后一传的精准度亟需提升。"

    # ---- FORMATION ----
    form_detail = ""
    if t1_form != '未识别':
        form_detail += f"\n\n**{t1}** 采用「**{t1_form}**」阵型。"
        if '4-3-3' in t1_form:
            form_detail += " 4-3-3是典型的进攻型阵型，依靠两名边锋拉开宽度、中场三人组控制中路，适合高位压迫和快速边路突破。"
        elif '4-4-2' in t1_form:
            form_detail += " 4-4-2是平衡型阵型，双前锋配置提供直接的进攻威胁，四条线保持紧凑，攻防转换稳定。"
        elif '3-5-2' in t1_form:
            form_detail += " 3-5-2强调中场人数优势（五中场），两名边翼卫承担攻防双重职责，适合掌控中场节奏。"
        elif '5-3-2' in t1_form:
            form_detail += " 5-3-2偏向防守稳固，五后卫提供充足的防守覆盖，通过快速反击制造威胁。"
        elif '4-2-3-1' in t1_form:
            form_detail += " 4-2-3-1攻守兼备，双后腰保护防线，前腰组织进攻，边路内切制造杀机。"
    if t2_form != '未识别':
        form_detail += f"\n\n**{t2}** 采用「**{t2_form}**」阵型。"
        if '4-3-3' in t2_form:
            form_detail += " 4-3-3进攻型打法，边锋速度和突破能力是其战术核心。"
        elif '4-4-2' in t2_form:
            form_detail += " 4-4-2经典阵型，注重两翼传中和双前锋配合。"
        elif '3-5-2' in t2_form:
            form_detail += " 3-5-2通过中场人数优势控制比赛，边翼卫的往返能力至关重要。"
        elif '5-3-2' in t2_form:
            form_detail += " 5-3-2以稳固防守为基础，反击效率是得分关键。"
        elif '4-2-3-1' in t2_form:
            form_detail += " 4-2-3-1现代足球常用阵型，灵活多变，中场创造力丰富。"
    if not form_detail:
        form_detail = "\n\n阵型数据未能充分识别，建议提供更清晰的全景视频以提高阵型检测准确率。"

    # ---- PLAYER PERFORMANCE ----
    dist_data = stats.get('player_distance_tracking', {})
    t1_dist = dist_data.get('team1', {})
    t2_dist = dist_data.get('team2', {})
    t1_total_dist = sum(t1_dist.values()) if t1_dist else 0
    t2_total_dist = sum(t2_dist.values()) if t2_dist else 0

    player_insight = ""
    if t1_total_dist > 0:
        t1_avg = t1_total_dist / max(len(t1_dist), 1)
        player_insight += f"\n\n**{t1}** 全队跑动约{t1_total_dist:.0f}米，人均约{t1_avg:.0f}米。"
        if t1_avg > 9000:
            player_insight += f" 跑动量充足，球员场上积极性高，覆盖面积大。"
        elif t1_avg > 7000:
            player_insight += f" 跑动量处于正常范围，体能分配合理。"
        else:
            player_insight += f" 跑动量偏低，可能在无球跑动和回防参与度方面存在不足。"
    if t2_total_dist > 0:
        t2_avg = t2_total_dist / max(len(t2_dist), 1)
        player_insight += f"\n\n**{t2}** 全队跑动约{t2_total_dist:.0f}米，人均约{t2_avg:.0f}米。"
        if t2_avg > 9000:
            player_insight += f" 跑动量充足，球员场上积极性高。"
        elif t2_avg > 7000:
            player_insight += f" 跑动量正常。"
        else:
            player_insight += f" 跑动量偏低，建议加强体能训练。"

    # ---- BALL DETECTION ----
    ball_insight = f"AI球检测覆盖率{ball_rate}%"
    if ball_rate >= 70:
        ball_insight += "（良好），球追踪数据可靠性高。"
    elif ball_rate >= 40:
        ball_insight += "（中等），部分帧中球检测缺失，可能是由于球速过快或遮挡。"
    else:
        ball_insight += "（偏低），建议提高视频质量或调整检测参数以获得更好的球追踪效果。"

    # ============ SUGGESTIONS ============
    t1_suggs = []
    t2_suggs = []

    if t1_poss < 48:
        t1_suggs.append("**控球提升**：加强中场球员的站位和传接球训练，提高控球率；考虑在比赛中采用更紧凑的阵型来保护球权")
    if shots < 10:
        t1_suggs.append("**进攻创造力**：加强前场三区的渗透传球和边路突破，提高射门次数和质量；可考虑增加前锋的跑位变化")
    if fh_t1_rate > sh_t1_rate + 5:
        t1_suggs.append("**体能管理**：下半场控球率明显下降，建议加强体能储备和轮换策略，确保比赛后段的竞争力")
    if danger >= 6:
        t1_suggs.append("**防守专注度**：对手创造了{danger}次危险进攻，防线需提高警觉性，特别是在定位球防守和禁区前沿的保护上")
    if passes < 300:
        t1_suggs.append("**传球质量**：传球次数偏少，需加强传跑配合训练，提高团队默契度和传球成功率")

    if t2_poss < 48:
        t2_suggs.append("**控球提升**：加强中场球员的站位和传接球训练，提高控球率")
    if shots < 10:
        t2_suggs.append("**进攻创造力**：加强前场进攻组织，增加射门尝试，改善射门选择和质量")
    if sh_t1_rate > fh_t1_rate + 5:
        t2_suggs.append("**下半场应对**：对手下半场控球提升，需要加强对对手战术调整的应变能力")
    if passes < 300:
        t2_suggs.append("**传球质量**：传球次数偏少，需加强传跑配合训练")

    t1_suggs = t1_suggs or ["**保持优势**：当前整体表现较为均衡，继续保持训练强度和战术执行力，重点打磨细节"]
    t2_suggs = t2_suggs or ["**保持优势**：当前整体表现较为均衡，继续保持训练强度和战术执行力，重点打磨细节"]

    # ---- BUILD REPORT ----
    report = f"""# ⚽ 足球战术深度分析 — 赛后复盘报告

> **{t1} vs {t2}** | 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}

---

## 一、📋 执行摘要

{summary}

---

## 二、📊 比赛数据总览

| 指标 | {t1} | {t2} | 全场合计 |
|------|------|------|----------|
| 控球率 | **{t1_poss}%** | **{t2_poss}%** | 100% |
| 场上球员 | {t1_players}人 | {t2_players}人 | {t1_players + t2_players}人 |
| 阵型 | {t1_form} | {t2_form} | — |

| 全局指标 | 数值 | 说明 |
|----------|------|------|
| 分析总帧数 | {total:,} | 视频总帧数 |
| 球检测覆盖率 | {ball_rate}% | AI球追踪有效帧占比 |
| 全场传球 | {passes}次 | 两队合计 |
| 全场射门 | {shots}次 | 两队合计 |
| 危险进攻 | {danger}次 | 进入禁区的威胁进攻 |

---

## 三、🎯 控球率深度分析

**控球评估：{poss_level}**

{poss_detail}

### 半场对比

| 半场 | {t1} 控球率 | {t2} 控球率 | {t1} 传球 | {t1} 射门 |
|------|-------------|-------------|-----------|-----------|
| 上半场 | {fh_t1_rate}% | {100 - fh_t1_rate if fh_tp > 0 else 50}% | {fh_pass}次 | {fh_shot}次 |
| 下半场 | {sh_t1_rate}% | {100 - sh_t1_rate if sh_tp > 0 else 50}% | {sh_pass}次 | {sh_shot}次 |

{half_change}

---

## 四、⚡ 进攻表现分析

### 传球组织（{pass_level}）

{pass_detail}

### 射门威胁（{shot_level}）

{shot_detail}

---

## 五、🏟️ 阵型与战术分析
{form_detail}

---

## 六、🏃 球员跑动分析
{player_insight if player_insight else chr(10) + '球员跑动数据暂无，建议使用支持全景视角的视频以获得完整的球员追踪数据。'}

---

## 七、📡 数据质量说明

{ball_insight}

---

## 八、📝 针对性改进建议

### 🏠 {t1}

{chr(10).join(f'{i+1}. {s}' for i, s in enumerate(t1_suggs))}

### 🏃 {t2}

{chr(10).join(f'{i+1}. {s}' for i, s in enumerate(t2_suggs))}

---

## 九、🏋️ 训练重点建议

基于本场比赛的数据分析，建议在接下来的训练中重点关注：

- **传球与控球**：{'增加小组传控训练，提升传球成功率和控球稳定性。' if passes < 400 else '保持现有传球训练强度，进一步打磨前场关键传球。'}
- **射门终结**：{'增加射门训练比重，特别是禁区内一脚触球射门和头球攻门。' if shots < 15 else '保持射门训练水平，重点提高射门精准度和射门选择。'}
- **体能储备**：{'加强高强度间歇训练，确保全场比赛都能保持较高竞技水平。' if abs(fh_t1_rate - sh_t1_rate) >= 8 else '维持现有体能训练计划。'}
- **战术演练**：针对性地演练不同阵型下的攻防转换，提高球队战术灵活性。
- **定位球**：加强角球和任意球战术演练，定位球往往是打破僵局的重要手段。

---
*本报告由 AI 体育分析引擎自动生成 | 数据基于YOLOv8视频检测 | 供教练团队赛后复盘参考*
"""
    return report


# ======================================================================
#  BASKETBALL — Comprehensive Post-Match Report
# ======================================================================
def generate_detailed_basketball_report(stats: Dict[str, Any]) -> str:
    t1 = stats.get('team1_name', '主队')
    t2 = stats.get('team2_name', '客队')
    total_shots = stats.get('shot_count', 0)
    made = stats.get('made_shots', 0)
    pct = round(made / total_shots * 100, 1) if total_shots > 0 else 0
    three_pt = stats.get('three_point_shots', 0)
    three_made = stats.get('made_three_points', 0)
    three_pct = round(three_made / three_pt * 100, 1) if three_pt > 0 else 0
    off_reb = stats.get('offensive_rebounds', 0)
    def_reb = stats.get('defensive_rebounds', 0)
    fb = stats.get('fast_break_count', 0)
    passes = stats.get('pass_count', 0)
    avg_players = stats.get('avg_player_count', 0)
    zones = stats.get('player_activity_zones', {})
    total_frames = stats.get('total_frames', 0)
    duration = stats.get('duration_seconds', 0)

    t1_shots = stats.get('team1_shots', 0)
    t1_made = stats.get('team1_made', 0)
    t1_pct = round(t1_made / t1_shots * 100, 1) if t1_shots > 0 else 0
    t2_shots = stats.get('team2_shots', 0)
    t2_made = stats.get('team2_made', 0)
    t2_pct = round(t2_made / t2_shots * 100, 1) if t2_shots > 0 else 0

    # === EXECUTIVE SUMMARY ===
    summary = f"{t1}与{t2}的比赛中，双方合计出手{total_shots}次，总命中率{pct}%。"
    if pct >= 48:
        summary += " 整体投篮效率较高，比赛观赏性强。"
    elif pct >= 38:
        summary += " 投篮效率处于正常水平。"
    else:
        summary += " 投篮效率偏低，防守强度较大。"
    if t1_pct > t2_pct + 5:
        summary += f" {t1}投篮效率明显优于{t2}（{t1_pct}% vs {t2_pct}%），在进攻端占据上风。"
    elif t2_pct > t1_pct + 5:
        summary += f" {t2}投篮效率优于{t1}（{t2_pct}% vs {t1_pct}%），进攻端表现更出色。"
    else:
        summary += f" 两队投篮效率接近（{t1} {t1_pct}% vs {t2} {t2_pct}%），比赛胶着。"

    # === SHOOTING ANALYSIS ===
    shot_detail = f"全场{total_shots}次投篮出手，命中{made}球，整体命中率**{pct}%**。"
    if pct >= 50:
        shot_detail += "\n\n投篮效率**出色**——超过半数的出手转化为得分，表明球队的投篮选择和出手质量都处于高水平。"
    elif pct >= 40:
        shot_detail += "\n\n投篮效率**正常**——处于职业比赛的典型范围内，但仍有通过优化出手选择来提升的空间。"
    else:
        shot_detail += "\n\n投篮效率**偏低**——需要审视出手选择、投篮节奏和对手防守压力的应对策略。"

    three_detail = f"三分球{three_pt}投{three_made}中，命中率**{three_pct}%**。"
    if three_pct >= 38:
        three_detail += " 外线投射极具威胁，三分球是重要的得分武器。对手需要扩大防守范围来限制三分出手。"
    elif three_pct >= 30:
        three_detail += " 三分命中率处于正常范围，可以继续保持外线投射信心。"
    elif three_pt > 0:
        three_detail += " 三分命中率偏低，建议优化三分出手选择，更多利用突破和内线进攻。"
    else:
        three_detail += " 本场比赛三分出手较少。"

    # === REBOUNDING ===
    total_reb = off_reb + def_reb
    reb_detail = f"全场篮板**{total_reb}**个（进攻**{off_reb}**/防守**{def_reb}**）。"
    if off_reb >= 12:
        reb_detail += "\n\n进攻篮板**侵略性极强**——{off_reb}个进攻篮板为球队创造了宝贵的二次进攻机会，体现了球员的冲抢意识和拼搏精神。"
    elif off_reb >= 7:
        reb_detail += "\n\n进攻篮板**表现良好**——能够有效争抢前场篮板延长进攻回合。"
    else:
        reb_detail += "\n\n进攻篮板**有待加强**——进攻篮板偏少意味着二次进攻机会不足，建议加强冲抢训练。"
    if def_reb >= 25:
        reb_detail += "\n\n防守篮板**保护出色**——有效限制了对手的二次进攻机会，防守端的篮板意识值得肯定。"
    elif def_reb >= 15:
        reb_detail += "\n\n防守篮板**表现正常**——大部分防守篮板得到保护。"
    else:
        reb_detail += "\n\n防守篮板**需要改善**——对手可能获得了较多的二次进攻机会。"

    # === FAST BREAK ===
    fb_detail = f"全场快攻**{fb}**次。"
    if fb >= 12:
        fb_detail += " 快攻转换效率出色，防守反击是球队的重要得分手段。快速的守转攻不仅能直接得分，还能打乱对手的防守部署。"
    elif fb >= 6:
        fb_detail += " 快攻次数适中，建议把握更多转换进攻机会，利用对手回防不及时的时间窗口。"
    else:
        fb_detail += " 快攻次数偏少，球队可能过于依赖阵地进攻。建议提升防守反击意识和推进速度。"

    # === PLAYER ZONES ===
    zone_text = ""
    if zones:
        paint = zones.get('paint', 0)
        mid = zones.get('mid_range', 0)
        three_z = zones.get('three_point', 0)
        zone_text = f"球员活动区域分布——禁区**{paint}%** | 中距离**{mid}%** | 三分线外**{three_z}%**。"
        if paint > 40:
            zone_text += "\n\n球队进攻**偏向内线**，禁区是主要得分区域。这种打法命中率通常较高，但也更容易遭遇包夹防守。"
        elif three_z > mid:
            zone_text += "\n\n球队进攻**偏向外线**，注重三分投射和空间拉开。外线为主的打法可以拉开防守，为突破创造空间。"
        else:
            zone_text += "\n\n进攻区域分布**较为均衡**，内线和外线都有威胁，防守方难以针对性布防。"

    # === SUGGESTIONS ===
    t1_suggs = []
    t2_suggs = []
    if t1_pct < 40:
        t1_suggs.append("**投篮效率**：加强投篮基本功训练，优化出手选择和投篮节奏")
    if stats.get('team1_offensive_rebounds', 0) < 5:
        t1_suggs.append("**进攻篮板**：增强冲抢意识，通过进攻篮板创造更多得分机会")
    if fb < 8:
        t1_suggs.append("**快攻转换**：提升防守反击的推进速度，增加快攻得分占比")
    if t2_pct < 40:
        t2_suggs.append("**投篮效率**：加强投篮基本功训练，优化出手选择")
    if stats.get('team2_offensive_rebounds', 0) < 5:
        t2_suggs.append("**进攻篮板**：增强冲抢意识")
    if fb < 8:
        t2_suggs.append("**快攻转换**：提升反击速度")
    t1_suggs = t1_suggs or ["**保持状态**：整体表现良好，继续保持训练强度和比赛专注度"]
    t2_suggs = t2_suggs or ["**保持状态**：整体表现良好，继续保持训练强度和比赛专注度"]

    report = f"""# 🏀 篮球深度分析 — 赛后复盘报告

> **{t1} vs {t2}** | 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}

---

## 一、📋 执行摘要

{summary}

---

## 二、📊 比赛数据总览

| 指标 | {t1} | {t2} |
|------|------|------|
| 投篮/命中 | {t1_shots}次 / {t1_made}中 | {t2_shots}次 / {t2_made}中 |
| 投篮命中率 | **{t1_pct}%** | **{t2_pct}%** |
| 进攻篮板 | {stats.get('team1_offensive_rebounds', 0)}个 | {stats.get('team2_offensive_rebounds', 0)}个 |
| 防守篮板 | {stats.get('team1_defensive_rebounds', 0)}个 | {stats.get('team2_defensive_rebounds', 0)}个 |

| 全局指标 | 数值 |
|----------|------|
| 总投篮 | {total_shots}次（命中{made}次，{pct}%） |
| 三分球 | {three_pt}投{three_made}中（{three_pct}%） |
| 总篮板 | {total_reb}个 |
| 快攻 | {fb}次 |
| 传球 | {passes}次 |

---

## 三、🎯 投篮效率深度分析

{shot_detail}

### 三分球分析

{three_detail}

---

## 四、🔄 篮板球分析

{reb_detail}

---

## 五、⚡ 快攻分析

{fb_detail}

---

## 六、📍 球员活动区域分析

{zone_text if zone_text else '暂无区域分布数据。'}

---

## 七、📝 针对性改进建议

### 🏠 {t1}

{chr(10).join(f'{i+1}. {s}' for i, s in enumerate(t1_suggs))}

### 🏃 {t2}

{chr(10).join(f'{i+1}. {s}' for i, s in enumerate(t2_suggs))}

---

## 八、🏋️ 训练重点

- **投篮训练**：{'增加不同位置的投篮练习，特别是比赛节奏下的快速出手。' if pct < 45 else '保持投篮手感，加强对抗下的投篮稳定性。'}
- **篮板训练**：{'加强卡位和冲抢篮板的专项训练。' if off_reb < 10 else '继续保持篮板球优势。'}
- **快攻演练**：{'增加守转攻的快速推进练习，提高一传速度和前场跑位。' if fb < 10 else '保持快攻效率。'}
- **体能储备**：篮球比赛节奏快，高强度间歇训练有助于保持全场竞技水平。
- **联防破解**：针对区域联防进行专门的传球和跑位演练，提高破联防效率。

---
*本报告由 AI 体育分析引擎自动生成 | 数据基于YOLOv8视频检测 | 供教练团队赛后复盘参考*
"""
    return report


# ======================================================================
#  VOLLEYBALL — Comprehensive Post-Match Report
# ======================================================================
def generate_detailed_volleyball_report(stats: Dict[str, Any]) -> str:
    t1 = stats.get('team1_name', '主队')
    t2 = stats.get('team2_name', '客队')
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

    # === EXECUTIVE SUMMARY ===
    summary = f"本场比赛共进行了**{rally_count}**个回合，平均每回合**{avg_rally}**次触球。"
    if avg_rally >= 5:
        summary += " 回合拉锯激烈，双方防守能力均较强，多回合对抗频繁，比赛观赏性高。"
    elif avg_rally >= 3:
        summary += " 回合长度适中，攻防转换节奏正常。"
    else:
        summary += " 回合较短，发球和扣球的直接得分效率较高，比赛节奏快。"
    if total_spike > total_block * 3:
        summary += f" 扣球得分是主要得分方式，拦网相对较少。"
    elif total_block >= 15:
        summary += f" 拦网发挥了重要作用，有效限制了对手的进攻效率。"
    if t1_spk_rate > t2_spk_rate + 8:
        summary += f" {t1}扣球成功率更高（{t1_spk_rate:.1f}% vs {t2_spk_rate:.1f}%），进攻端占优。"
    elif t2_spk_rate > t1_spk_rate + 8:
        summary += f" {t2}扣球成功率更高（{t2_spk_rate:.1f}% vs {t1_spk_rate:.1f}%），进攻端占优。"
    else:
        summary += f" 两队扣球成功率接近（{t1_spk_rate:.1f}% vs {t2_spk_rate:.1f}%），进攻效率相当。"

    # === SERVE ANALYSIS ===
    serve_detail = f"全场发球**{total_serve}**次。"
    if t1_srv_rate >= 85:
        serve_detail += f"\n\n**{t1}** 发球成功率**{t1_srv_rate:.1f}%**——**优秀**。发球稳定性高，直接失误少，能够持续给对手施加接发球压力。"
    elif t1_srv_rate >= 70:
        serve_detail += f"\n\n**{t1}** 发球成功率**{t1_srv_rate:.1f}%**——**正常**。发球基本稳定，有一定提升空间。"
    else:
        serve_detail += f"\n\n**{t1}** 发球成功率**{t1_srv_rate:.1f}%**——**偏低**。发球失误偏多，可能直接送分，需要加强发球训练。"
    if t2_srv_rate >= 85:
        serve_detail += f"\n\n**{t2}** 发球成功率**{t2_srv_rate:.1f}%**——**优秀**。发球稳定性高。"
    elif t2_srv_rate >= 70:
        serve_detail += f"\n\n**{t2}** 发球成功率**{t2_srv_rate:.1f}%**——**正常**。"
    else:
        serve_detail += f"\n\n**{t2}** 发球成功率**{t2_srv_rate:.1f}%**——**偏低**。需加强发球训练。"

    # === SPIKE ANALYSIS ===
    spike_detail = f"全场扣球**{total_spike}**次，拦网**{total_block}**次。"
    spike_eff = round((total_spike - total_block) / max(total_spike, 1) * 100, 1)
    if spike_eff >= 60:
        spike_detail += f"\n\n扣球净效率约**{spike_eff}%**——**出色**。大部分扣球能够突破拦网形成有效进攻。"
    elif spike_eff >= 45:
        spike_detail += f"\n\n扣球净效率约**{spike_eff}%**——**正常**。进攻效率处于合理范围。"
    else:
        spike_detail += f"\n\n扣球净效率约**{spike_eff}%**——**偏低**。对手拦网有效限制了扣球效果，需要增加扣球线路变化。"

    # === TEAM COMPARISON ===
    team_comp = f"""
| 指标 | {t1} | {t2} |
|------|------|------|
| 发球次数 | {t1_srv} | {t2_srv} |
| 发球成功率 | **{t1_srv_rate:.1f}%** | **{t2_srv_rate:.1f}%** |
| 接发球 | {t1_rec} | {t2_rec} |
| 扣球次数 | {t1_spk} | {t2_spk} |
| 扣球成功率 | **{t1_spk_rate:.1f}%** | **{t2_spk_rate:.1f}%** |
| 拦网次数 | {t1_blk} | {t2_blk} |
"""

    # === SUGGESTIONS ===
    t1_suggs = []
    t2_suggs = []
    if t1_srv_rate < 75:
        t1_suggs.append("**发球稳定性**：减少发球失误，增加发球落点变化，提高发球得分率")
    if t1_spk_rate < 45:
        t1_suggs.append("**扣球效率**：增加扣球线路变化（直线、斜线、吊球），提高突破拦网的能力")
    if t1_blk < 8:
        t1_suggs.append("**拦网**：加强拦网预判训练和对对方主要攻击手的针对性布防")
    t1_suggs = t1_suggs or ["**保持状态**：各项指标表现均衡，继续保持训练强度和战术执行力"]

    if t2_srv_rate < 75:
        t2_suggs.append("**发球稳定性**：减少发球失误，增加发球落点变化")
    if t2_spk_rate < 45:
        t2_suggs.append("**扣球效率**：增加扣球线路变化，提高突破拦网能力")
    if t2_blk < 8:
        t2_suggs.append("**拦网**：加强拦网预判和起跳时机训练")
    t2_suggs = t2_suggs or ["**保持状态**：各项指标表现均衡，继续保持训练强度和战术执行力"]

    report = f"""# 🏐 排球KPI深度分析 — 赛后复盘报告

> **{t1} vs {t2}** | 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}

---

## 一、📋 执行摘要

{summary}

---

## 二、📊 比赛数据总览

| 指标 | 数值 | 说明 |
|------|------|------|
| 回合数 | **{rally_count}** | 全场完整回合数 |
| 平均回合长度 | **{avg_rally}触球** | 每回合平均触球次数 |
| 最长回合 | **{max_rally}触球** | 单回合最多触球 |
| 发球 | {total_serve}次 | 两队合计 |
| 接发球 | {total_receive}次 | 两队合计 |
| 二传 | {total_set}次 | 两队合计 |
| 扣球 | {total_spike}次 | 两队合计 |
| 拦网 | {total_block}次 | 两队合计 |

---

## 三、👥 两队数据详细对比
{team_comp}

---

## 四、🎾 发球分析

{serve_detail}

---

## 五、⚡ 扣球与进攻分析

{spike_detail}

---

## 六、🔄 回合与节奏分析

全场**{rally_count}**个回合，平均每回合**{avg_rally}**次触球，最长回合达**{max_rally}**次触球。

{'多回合拉锯战频繁出现，说明双方防守韧性较强。在这种情况下，体能分配和关键分的把握尤为重要。' if avg_rally >= 5 else '回合较短，得分效率较高。建议在保持进攻效率的同时，加强防守韧性以应对多回合拉锯。'}

{'最长回合达' + str(max_rally) + '次触球，体现了双方在关键分上的顽强拼搏精神。' if max_rally >= 10 else ''}

---

## 七、📝 针对性改进建议

### 🏠 {t1}

{chr(10).join(f'{i+1}. {s}' for i, s in enumerate(t1_suggs))}

### 🏃 {t2}

{chr(10).join(f'{i+1}. {s}' for i, s in enumerate(t2_suggs))}

---

## 八、🏋️ 训练重点建议

- **发球训练**：{'重点加强发球稳定性和落点控制，减少直接失误。' if t1_srv_rate < 80 or t2_srv_rate < 80 else '保持发球手感，增加发球落点变化。'}
- **扣球训练**：{'加强扣球线路变化和打手出界技巧，提高突破拦网的成功率。' if t1_spk_rate < 50 or t2_spk_rate < 50 else '保持扣球手感，练习不同节奏的扣球。'}
- **拦网训练**：加强双人拦网配合和起跳时机训练，提高拦网成功率。
- **接发球训练**：提升一传到位率，为二传组织进攻创造良好条件。
- **体能训练**：排球比赛跳跃频繁，加强下肢力量和爆发力训练。
- **战术演练**：针对不同对手设计发球和拦防战术，提高整体战术执行力。

---
*本报告由 AI 体育分析引擎自动生成 | 数据基于YOLOv8视频检测 | 供教练团队赛后复盘参考*
"""
    return report
