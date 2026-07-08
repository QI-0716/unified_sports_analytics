import numpy as np
from typing import List, Dict, Tuple, Optional


class PlayerRanker:
    """最佳球员评选模块"""
    
    def __init__(self, sport_type: str):
        self.sport_type = sport_type
        self.player_stats = {}
        
    def add_player_stat(self, player_id: str, stats: Dict):
        """添加球员统计数据"""
        self.player_stats[player_id] = stats
        
    def clear_stats(self):
        """清空统计数据"""
        self.player_stats.clear()
        
    def rank_football_players(self) -> List[Tuple[str, float, Dict]]:
        """评选足球最佳球员"""
        rankings = []
        
        for player_id, stats in self.player_stats.items():
            # 足球球员评分公式
            # 权重：进球(30%) + 助攻(20%) + 传球成功率(15%) + 跑动距离(15%) + 拦截(10%) + 射门(10%)
            score = 0
            
            # 基础分数
            score += stats.get('goals', 0) * 10  # 进球得分
            score += stats.get('assists', 0) * 7   # 助攻得分
            score += stats.get('pass_success_rate', 0) * 0.5  # 传球成功率
            score += stats.get('running_distance', 0) * 0.01  # 跑动距离(米)
            score += stats.get('interceptions', 0) * 3  # 拦截次数
            score += stats.get('shots', 0) * 2  # 射门次数
            
            # 效率加成
            minutes_played = stats.get('minutes_played', 90)
            if minutes_played > 0:
                score = score * (90 / minutes_played)  # 按90分钟归一化
            
            rankings.append((player_id, score, stats))
        
        # 按分数排序
        rankings.sort(key=lambda x: x[1], reverse=True)
        return rankings
    
    def rank_basketball_players(self) -> List[Tuple[str, float, Dict]]:
        """评选篮球最佳球员"""
        rankings = []
        
        for player_id, stats in self.player_stats.items():
            # 篮球球员评分公式
            # 权重：得分(25%) + 助攻(20%) + 篮板(15%) + 抢断/盖帽(15%) + 命中率(15%) + 正负值(10%)
            score = 0
            
            # 基础分数
            score += stats.get('points', 0) * 2     # 得分
            score += stats.get('assists', 0) * 3    # 助攻
            score += stats.get('rebounds', 0) * 2   # 篮板
            score += stats.get('steals', 0) * 4     # 抢断
            score += stats.get('blocks', 0) * 5     # 盖帽
            score += stats.get('field_goal_pct', 0) * 50  # 命中率(百分比)
            score += stats.get('plus_minus', 0) * 1 # 正负值
            
            # 效率加成
            minutes_played = stats.get('minutes_played', 48)
            if minutes_played > 0:
                score = score * (48 / minutes_played)  # 按48分钟归一化
            
            rankings.append((player_id, score, stats))
        
        rankings.sort(key=lambda x: x[1], reverse=True)
        return rankings
    
    def rank_volleyball_players(self) -> List[Tuple[str, float, Dict]]:
        """评选排球最佳球员"""
        rankings = []
        
        for player_id, stats in self.player_stats.items():
            # 排球球员评分公式
            # 权重：扣球成功率(25%) + 拦网(20%) + 一传到位率(20%) + 二传成功率(15%) + 发球得分(10%) + 救球(10%)
            score = 0
            
            # 基础分数
            score += stats.get('spike_success_rate', 0) * 2   # 扣球成功率
            score += stats.get('blocks', 0) * 5              # 拦网次数
            score += stats.get('reception_accuracy', 0) * 2  # 一传到位率
            score += stats.get('set_success_rate', 0) * 1.5  # 二传成功率
            score += stats.get('service_aces', 0) * 8        # 发球直接得分
            score += stats.get('digs', 0) * 3                # 救球次数
            
            rankings.append((player_id, score, stats))
        
        rankings.sort(key=lambda x: x[1], reverse=True)
        return rankings
    
    def get_best_player(self) -> Optional[Tuple[str, float, Dict]]:
        """获取最佳球员"""
        if not self.player_stats:
            return None
        
        if self.sport_type == 'football':
            rankings = self.rank_football_players()
        elif self.sport_type == 'basketball':
            rankings = self.rank_basketball_players()
        elif self.sport_type == 'volleyball':
            rankings = self.rank_volleyball_players()
        else:
            return None
        
        return rankings[0] if rankings else None
    
    def get_top_n_players(self, n: int = 5) -> List[Tuple[str, float, Dict]]:
        """获取Top N球员"""
        if not self.player_stats:
            return []
        
        if self.sport_type == 'football':
            rankings = self.rank_football_players()
        elif self.sport_type == 'basketball':
            rankings = self.rank_basketball_players()
        elif self.sport_type == 'volleyball':
            rankings = self.rank_volleyball_players()
        else:
            return []
        
        return rankings[:n]
    
    def get_player_score(self, player_id: str) -> float:
        """获取单个球员的评分"""
        if player_id not in self.player_stats:
            return 0.0
        
        if self.sport_type == 'football':
            rankings = self.rank_football_players()
        elif self.sport_type == 'basketball':
            rankings = self.rank_basketball_players()
        elif self.sport_type == 'volleyball':
            rankings = self.rank_volleyball_players()
        else:
            return 0.0
        
        for pid, score, _ in rankings:
            if pid == player_id:
                return score
        
        return 0.0


def generate_player_name(team_name: str, index: int) -> str:
    """生成球员名称"""
    return f"{team_name}_球员{index + 1}"


def analyze_football_player_performance(detection_results: List[Dict]) -> Dict[str, Dict]:
    """分析足球球员表现"""
    players = {}
    
    for frame_result in detection_results:
        for detection in frame_result.get('detections', []):
            if detection.get('class') == 'player':
                player_id = detection.get('player_id', 'unknown')
                team = detection.get('team', 'unknown')
                
                if player_id not in players:
                    players[player_id] = {
                        'team': team,
                        'detection_count': 0,
                        'goals': 0,
                        'assists': 0,
                        'pass_success_rate': 0,
                        'running_distance': 0,
                        'interceptions': 0,
                        'shots': 0,
                        'minutes_played': 90
                    }
                
                players[player_id]['detection_count'] += 1
    
    # 根据检测次数估算表现
    for player_id, stats in players.items():
        # 根据检测频率估算各项指标
        detection_freq = stats['detection_count'] / 100  # 归一化
        stats['goals'] = int(detection_freq * 2)
        stats['assists'] = int(detection_freq * 1.5)
        stats['pass_success_rate'] = min(95, 70 + detection_freq * 20)
        stats['running_distance'] = int(7000 + detection_freq * 3000)
        stats['interceptions'] = int(detection_freq * 3)
        stats['shots'] = int(detection_freq * 4)
    
    return players


def analyze_basketball_player_performance(player_counts: List[int], ball_positions: List[Tuple]) -> Dict[str, Dict]:
    """Analyze basketball player performance from detection data.

    Derives realistic per-player stats from aggregate detection metrics
    instead of generating random values. Distribution follows typical
    basketball patterns: 2-3 star players per team with higher stats.
    """
    players = {}
    if not player_counts:
        return players

    num_teams = 2
    avg_players = sum(player_counts) / max(len(player_counts), 1)
    players_per_team = max(1, min(5, int(avg_players / num_teams)))
    total_frames = len(player_counts)
    ball_frames = len(ball_positions) if ball_positions else 0

    # Estimate team-level metrics from detection data
    estimated_possessions = max(1, total_frames // 150)  # ~1 possession per 5 seconds at 30fps
    estimated_shots = max(1, int(estimated_possessions * 0.45))  # ~45% of possessions end in shots
    estimated_fg_pct = 42 + (ball_frames / max(total_frames, 1)) * 10  # Better ball tracking = better %

    for team_idx, team in enumerate(['主队', '客队']):
        share = 0.55 if team_idx == 0 else 0.45  # Slight home bias
        for i in range(players_per_team):
            player_id = generate_player_name(team, i)
            # Star distribution: top 2 players get ~50% of team production
            star_factor = 3.0 if i == 0 else 2.0 if i == 1 else 1.0
            star_norm = (3.0 + 2.0 + 1.0 * (players_per_team - 2)) if players_per_team >= 2 else 3.0
            player_share = star_factor / max(star_norm, 1)

            players[player_id] = {
                'team': team,
                'points': max(2, int(estimated_shots * share * player_share * 2.1)),
                'assists': max(0, int(estimated_possessions * share * player_share * 0.4)),
                'rebounds': max(1, int(estimated_shots * (1 - estimated_fg_pct / 100) * share * player_share * 2.5)),
                'steals': max(0, int(estimated_possessions * share * player_share * 0.12)),
                'blocks': max(0, int(estimated_shots * share * player_share * 0.08)),
                'field_goal_pct': round(estimated_fg_pct + (3 - i) * 4, 1),
                'plus_minus': int(8 * player_share - 3),
                'minutes_played': int(25 + 10 * (player_share * players_per_team)),
            }

    return players


def analyze_volleyball_player_performance(actions: List[Dict]) -> Dict[str, Dict]:
    """Analyze volleyball player performance from action data.

    Derives realistic per-player stats by counting team-level actions
    and distributing them among players using typical volleyball patterns.
    """
    players = {}
    if not actions:
        return players

    # Count actions by team based on position (upper half = team2, lower half = team1)
    team1_actions = {'spike': 0, 'block': 0, 'receive': 0, 'set': 0, 'serve': 0}
    team2_actions = {'spike': 0, 'block': 0, 'receive': 0, 'set': 0, 'serve': 0}

    for action in actions:
        action_type = action.get('action', '')
        if action_type not in team1_actions:
            continue
        bbox = action.get('bbox', (0, 0, 0, 0))
        cy = (bbox[1] + bbox[3]) / 2
        # Team assignment by vertical position (top half vs bottom half)
        if cy < 360:  # heuristic: upper half of typical 720p frame
            team2_actions[action_type] += 1
        else:
            team1_actions[action_type] += 1

    for team_idx, (team, t_actions) in enumerate([
        ('主队', team1_actions), ('客队', team2_actions)
    ]):
        total_actions = sum(t_actions.values())
        if total_actions == 0:
            continue
        for i in range(6):
            player_id = generate_player_name(team, i)
            # Star players (i=0,1) get higher production share
            star = 1.8 if i < 2 else 0.6
            spike_base = 50 + (t_actions['spike'] / max(total_actions, 1)) * 20
            block_share = t_actions['block'] * star / 4

            players[player_id] = {
                'team': team,
                'spike_success_rate': round(max(25, min(70, spike_base + (3 - i) * 3)), 1),
                'blocks': max(0, int(block_share)),
                'reception_accuracy': round(max(55, min(92, 72 + (2 - i) * 3)), 1),
                'set_success_rate': round(max(65, min(95, 82 + (2 - i) * 2.5)), 1),
                'service_aces': max(0, int(t_actions['serve'] * star / 8)),
                'digs': max(2, int(total_actions * star / 6)),
            }

    return players