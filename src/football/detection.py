# 导入库
import numpy as np
import pandas as pd
import streamlit as st


import cv2
import skimage
from PIL import Image, ImageColor, ImageDraw, ImageFont
from ultralytics import YOLO
from sklearn.metrics import mean_squared_error

import os
import json
import yaml
import time
from scipy.ndimage import gaussian_filter


def generate_heatmap(player_positions, tac_map_shape, team_color_bgr):
    """生成球员跑动热力图"""
    if len(player_positions) == 0:
        return None
    
    # 创建热力图数组
    heatmap = np.zeros((tac_map_shape[0], tac_map_shape[1]), dtype=np.float32)
    
    # 统计每个位置的球员出现次数
    for _, x, y in player_positions:
        ix, iy = int(x), int(y)
        if 0 <= ix < tac_map_shape[1] and 0 <= iy < tac_map_shape[0]:
            heatmap[iy, ix] += 1
    
    # 如果没有有效数据，返回None
    if heatmap.max() == 0:
        return None
    
    # 归一化到0-1范围
    heatmap = heatmap / heatmap.max()
    
    # 使用较小的sigma值，避免过度模糊
    heatmap = gaussian_filter(heatmap, sigma=8)
    
    # 再次归一化
    heatmap = heatmap / heatmap.max()
    
    # 转换为0-255范围
    heatmap_normalized = (heatmap * 255).astype(np.uint8)
    
    # 应用颜色映射
    heatmap_colored = cv2.applyColorMap(heatmap_normalized, cv2.COLORMAP_JET)
    
    return heatmap_colored


def recognize_formation(player_positions, num_players):
    """根据球员位置识别阵型
    
    参数:
        player_positions: 球员位置列表 [(x, y), ...]
        num_players: 球员数量
    返回:
        阵型名称字符串
    """
    if len(player_positions) < num_players or num_players == 0:
        return "未知"
    
    # 计算球员的平均位置
    avg_x = np.mean([p[0] for p in player_positions])
    avg_y = np.mean([p[1] for p in player_positions])
    
    # 将球员按Y坐标（垂直位置）分组
    # 战术地图通常：Y小=进攻方向，Y大=防守方向
    sorted_by_y = sorted(player_positions, key=lambda p: p[1])
    
    # 根据球员数量识别阵型
    if num_players >= 10:
        # 常见阵型识别
        if num_players == 11:
            # 简单根据位置分布识别4-3-3, 4-4-2, 3-5-2等
            # 将场地分为几个区域
            min_y = min([p[1] for p in player_positions])
            max_y = max([p[1] for p in player_positions])
            y_range = max_y - min_y if max_y - min_y > 0 else 1
            
            # 分成4条线：门将、后卫、中场、前锋
            lines = {
                'defenders': [],  # 防守线（Y最大）
                'midfielders': [],  # 中场线
                'forwards': []  # 前锋线（Y最小）
            }
            
            for p in player_positions:
                relative_y = (p[1] - min_y) / y_range
                if relative_y > 0.7:
                    lines['defenders'].append(p)
                elif relative_y > 0.3:
                    lines['midfielders'].append(p)
                else:
                    lines['forwards'].append(p)
            
            defender_count = len(lines['defenders'])
            midfielder_count = len(lines['midfielders'])
            forward_count = len(lines['forwards'])
            
            # 根据人数比例识别阵型
            if forward_count >= 3 and midfielder_count >= 3:
                return f"{defender_count}-{midfielder_count}-{forward_count}"
            elif forward_count == 2:
                return f"{defender_count}-{midfielder_count}-{forward_count}"
            else:
                return f"{defender_count}-{midfielder_count}-{forward_count}"
    
    return f"{num_players}人阵型"


def generate_pass_network(pass_routes, tac_map_shape, team_color_bgr):
    """生成传球网络图
    
    参数:
        pass_routes: 传球路线列表 [(from_x, from_y, to_x, to_y), ...]
        tac_map_shape: 战术地图形状
        team_color_bgr: 球队颜色
    返回:
        传球网络图图像
    """
    if len(pass_routes) == 0:
        return None
    
    # 创建空白战术地图
    network_map = np.ones((tac_map_shape[0], tac_map_shape[1], 3), dtype=np.uint8) * 255
    
    # 绘制传球路线
    for route in pass_routes:
        from_x, from_y, to_x, to_y = route
        # 绘制线条（根据传球次数调整透明度）
        cv2.line(network_map, (int(from_x), int(from_y)), (int(to_x), int(to_y)), team_color_bgr, 2)
        # 绘制起点和终点
        cv2.circle(network_map, (int(from_x), int(from_y)), 5, team_color_bgr, -1)
        cv2.circle(network_map, (int(to_x), int(to_y)), 5, team_color_bgr, -1)
    
    # 统计每个位置的传球次数
    point_counts = {}
    for route in pass_routes:
        from_x, from_y = int(route[0]), int(route[1])
        key = (from_x, from_y)
        point_counts[key] = point_counts.get(key, 0) + 1
    
    # 绘制热点（传球密集位置）
    max_count = max(point_counts.values()) if point_counts else 1
    for (x, y), count in point_counts.items():
        alpha = count / max_count
        radius = int(10 + 20 * alpha)
        cv2.circle(network_map, (x, y), radius, team_color_bgr, -1)
    
    return network_map


def export_to_csv(stats, player_position_history, output_path):
    """导出数据到CSV文件"""
    csv_files = []
    
    # 导出比赛统计
    stats_df = pd.DataFrame({
        '统计项': [
            stats['team1_name'] + ' 控球帧数',
            stats['team2_name'] + ' 控球帧数',
            stats['team1_name'] + ' 最大球员数',
            stats['team2_name'] + ' 最大球员数',
            '传球次数',
            '射门次数',
            '球检测帧数',
            '总处理帧数'
        ],
        '数值': [
            stats['team1_possession_frames'],
            stats['team2_possession_frames'],
            stats['team1_max_players'],
            stats['team2_max_players'],
            stats['pass_count'],
            stats['shot_count'],
            stats['ball_detected_frames'],
            stats['total_frames_processed']
        ]
    })
    stats_path = os.path.join(output_path, '比赛统计.csv')
    stats_df.to_csv(stats_path, index=False, encoding='utf-8-sig')
    csv_files.append(('比赛统计', stats_path))
    
    # 导出控球率
    total_possession = stats['team1_possession_frames'] + stats['team2_possession_frames']
    possession_df = pd.DataFrame({
        '球队': [stats['team1_name'], stats['team2_name']],
        '控球帧数': [stats['team1_possession_frames'], stats['team2_possession_frames']],
        '控球率(%)': [
            (stats['team1_possession_frames'] / total_possession * 100) if total_possession > 0 else 0,
            (stats['team2_possession_frames'] / total_possession * 100) if total_possession > 0 else 0
        ]
    })
    possession_path = os.path.join(output_path, '控球率统计.csv')
    possession_df.to_csv(possession_path, index=False, encoding='utf-8-sig')
    csv_files.append(('控球率统计', possession_path))
    
    # 导出球员位置追踪数据
    all_positions = []
    for frame_nbr, x, y in player_position_history['team1']:
        all_positions.append({
            '帧号': frame_nbr,
            '球队': stats['team1_name'],
            'X坐标': x,
            'Y坐标': y
        })
    for frame_nbr, x, y in player_position_history['team2']:
        all_positions.append({
            '帧号': frame_nbr,
            '球队': stats['team2_name'],
            'X坐标': x,
            'Y坐标': y
        })
    
    if all_positions:
        positions_df = pd.DataFrame(all_positions)
        positions_path = os.path.join(output_path, '球员位置追踪.csv')
        positions_df.to_csv(positions_path, index=False, encoding='utf-8-sig')
        csv_files.append(('球员位置追踪', positions_path))
    
    return csv_files

def get_labels_dics():
    # 获取战术地图关键点位置字典
    current_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    json_path = os.path.join(current_dir, 'assets', 'pitch map labels position.json')
    with open(json_path, 'r', encoding='utf-8') as f:
        keypoints_map_pos = json.load(f)

    # 获取足球场地关键点数字到字母的映射
    yaml_path = os.path.join(current_dir, 'assets', 'config pitch dataset.yaml')
    with open(yaml_path, 'r', encoding='utf-8') as file:
        classes_names_dic = yaml.safe_load(file)
    classes_names_dic = classes_names_dic['names']

    # 获取球员检测标签映射
    yaml_path = os.path.join(current_dir, 'assets', 'config players dataset.yaml')
    with open(yaml_path, 'r', encoding='utf-8') as file:
        labels_dic = yaml.safe_load(file)
    labels_dic = labels_dic['names']
    return keypoints_map_pos, classes_names_dic, labels_dic

def get_chinese_font(font_size=20):
    chinese_fonts = [
        "simhei.ttf", "simkai.ttf", "simsun.ttc", "simsun.ttf",
        "msyh.ttc", "msyh.ttf", "msyhbd.ttc", "msyhbd.ttf",
        "mingliu.ttc", "mingliu.ttf", "kaiu.ttf",
        "STHeiti Medium", "STKaiti", "STSong",
        "NotoSansCJK", "NotoSerifCJK"
    ]
    
    import os
    font_paths = [
        "C:/Windows/Fonts/",
        "C:/Windows/Fonts/TrueType/",
        os.path.expanduser("~/.fonts/"),
        "/usr/share/fonts/",
        "/Library/Fonts/",
        "/System/Library/Fonts/"
    ]
    
    for font_name in chinese_fonts:
        for font_path in font_paths:
            full_path = os.path.join(font_path, font_name)
            if os.path.exists(full_path):
                try:
                    return ImageFont.truetype(full_path, font_size, encoding="utf-8")
                except:
                    continue
            else:
                try:
                    return ImageFont.truetype(font_name, font_size, encoding="utf-8")
                except:
                    continue
    
    return ImageFont.load_default()

def draw_text_chinese(img, text, pos, color, font_size=20):
    img_pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(img_pil)
    font = get_chinese_font(font_size)
    draw.text(pos, text, fill=tuple(color[::-1]), font=font)
    return cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)

def create_colors_info(team1_name, team1_p_color, team1_gk_color, team2_name, team2_p_color, team2_gk_color):
    team1_p_color_rgb = ImageColor.getcolor(team1_p_color, "RGB")
    team1_gk_color_rgb = ImageColor.getcolor(team1_gk_color, "RGB")
    team2_p_color_rgb = ImageColor.getcolor(team2_p_color, "RGB")
    team2_gk_color_rgb = ImageColor.getcolor(team2_gk_color, "RGB")

    colors_dic = {
        team1_name:[team1_p_color_rgb, team1_gk_color_rgb],
        team2_name:[team2_p_color_rgb, team2_gk_color_rgb]
    }
    colors_list = colors_dic[team1_name]+colors_dic[team2_name] # 定义用于球员球队预测的颜色列表
    color_list_lab = [skimage.color.rgb2lab([i/255 for i in c]) for c in colors_list] # 将颜色列表转换到L*a*b*色彩空间
    return colors_dic, color_list_lab

def generate_file_name():
    current_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    outputs_dir = os.path.join(current_dir, 'outputs', 'football')
    os.makedirs(outputs_dir, exist_ok=True)
    list_video_files = os.listdir(outputs_dir)
    idx = 0
    while True:
        idx +=1
        output_file_name = f'detect_{idx}'
        if output_file_name+'.mp4' not in list_video_files:
            break
    return output_file_name

def detect(cap, stframe, output_file_name, save_output, model_players, model_keypoints,
            hyper_params, ball_track_hyperparams, plot_hyperparams, num_pal_colors, colors_dic, color_list_lab, stats_placeholder=None):

    show_k = plot_hyperparams[0]
    show_pal = plot_hyperparams[1]
    show_b = plot_hyperparams[2]
    show_p = plot_hyperparams[3]

    p_conf = hyper_params[0]
    k_conf = hyper_params[1]
    k_d_tol = hyper_params[2]

    nbr_frames_no_ball_thresh = ball_track_hyperparams[0]
    ball_track_dist_thresh = ball_track_hyperparams[1]
    max_track_length = ball_track_hyperparams[2]

    nbr_team_colors = len(list(colors_dic.values())[0])

    if (output_file_name is not None) and (len(output_file_name)==0):
        output_file_name = generate_file_name()

    # 读取战术地图图像
    current_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    tac_map_path = os.path.join(current_dir, 'assets', 'tactical_maps', 'football_pitch.jpg')
    tac_map = cv2.imread(tac_map_path)
    if tac_map is None:
        st.error(f"无法读取战术地图文件: {tac_map_path}")
        return False
    tac_width = tac_map.shape[0]
    tac_height = tac_map.shape[1]
    
    # 创建输出视频写入器
    if save_output:
        width  = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)) + tac_width
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) + tac_height
        outputs_dir = os.path.join(current_dir, 'outputs', 'football')
        output = cv2.VideoWriter(os.path.join(outputs_dir, f'{output_file_name}.mp4'), cv2.VideoWriter_fourcc(*'mp4v'), 30.0, (width, height))

    # 创建进度条
    tot_nbr_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    st_prog_bar = st.progress(0, text='检测开始。')

    keypoints_map_pos, classes_names_dic, labels_dic = get_labels_dics()

    # 设置记录上一帧处理时间的变量
    prev_frame_time = 0
    # 设置记录当前帧处理时间的变量
    new_frame_time = 0
    
    # 存储球轨迹历史
    ball_track_history = {'src':[],
                          'dst':[]
    }
    
    # 球员位置追踪数据（用于热力图和跑动距离）
    player_position_history = {
        'team1': [],  # [(frame_nbr, x, y), ...]
        'team2': []
    }
    
    # 球员跑动距离追踪（假设每帧间隔1/30秒，战术地图比例1米=10像素）
    player_distance_tracking = {
        'team1': {},  # {player_id: total_distance}
        'team2': {}
    }
    player_id_counter = {'team1': 0, 'team2': 0}
    prev_player_positions = {}  # {player_id: (prev_x, prev_y)}
    
    # 关键事件记录
    key_events = {
        'passes': [],      # [(frame_nbr, from_team, to_team), ...]
        'shots': [],       # [(frame_nbr, team), ...]
        'dangerous_attacks': []  # [(frame_nbr, team), ...]
    }
    
    # 传球路线数据（用于传球网络图）
    pass_routes = {
        'team1': [],  # [(from_x, from_y, to_x, to_y), ...]
        'team2': []
    }
    
    # 球员位置样本（用于阵型识别）
    player_position_samples = {
        'team1': [],  # [(x, y), ...] 比赛中的样本位置
        'team2': []
    }
    
    # 半场统计
    first_half_frames = tot_nbr_frames // 2 if tot_nbr_frames > 0 else 0
    stats_first_half = {
        'team1_possession_frames': 0,
        'team2_possession_frames': 0,
        'pass_count': 0,
        'shot_count': 0,
        'ball_detected_frames': 0
    }
    stats_second_half = {
        'team1_possession_frames': 0,
        'team2_possession_frames': 0,
        'pass_count': 0,
        'shot_count': 0,
        'ball_detected_frames': 0
    }

    nbr_frames_no_ball = 0
    detected_ball_src_pos = None
    detected_labels_prev = []
    detected_labels_src_pts_prev = []
    
    # 统计数据初始化
    team_names = list(colors_dic.keys())
    stats = {
        'team1_name': team_names[0],
        'team2_name': team_names[1],
        'team1_possession_frames': 0,
        'team2_possession_frames': 0,
        'team1_player_count': 0,
        'team2_player_count': 0,
        'team1_max_players': 0,  # 检测到的最大球员数
        'team2_max_players': 0,
        'pass_count': 0,
        'shot_count': 0,
        'ball_detected_frames': 0,
        'total_frames_processed': 0
    }
    
    # 控球状态追踪
    prev_ball_owner = None
    pass_distance_threshold = 30  # 传球距离阈值（像素）
    prev_ball_pos = None
    shot_threshold = 150  # 球门区域阈值（像素）


    # 遍历输入视频帧
    for frame_nbr in range(1, tot_nbr_frames+1):

        # 更新进度条
        percent_complete = int(frame_nbr/(tot_nbr_frames)*100)
        st_prog_bar.progress(percent_complete, text=f"检测进行中 ({percent_complete}%)")

        # 从视频中读取一帧
        success, frame = cap.read()

        # 为每个新帧重置战术地图图像
        tac_map_copy = tac_map.copy()

        if nbr_frames_no_ball>nbr_frames_no_ball_thresh:
            ball_track_history['dst'] = []
            ball_track_history['src'] = []

        if success:

            #################### 第一部分 ####################
            # 目标检测与坐标变换 #
            ################################################

            # 在帧上运行YOLOv8球员检测推理
            results_players = model_players(frame, conf=p_conf)
            # 在帧上运行YOLOv8场地关键点检测推理
            results_keypoints = model_keypoints(frame, conf=k_conf)
            


            ## 提取检测信息
            bboxes_p = results_players[0].boxes.xyxy.cpu().numpy()                          # 检测到的球员、裁判和球的边界框 (x,y,x,y)
            bboxes_p_c = results_players[0].boxes.xywh.cpu().numpy()                        # 检测到的球员、裁判和球的边界框 (x,y,w,h)
            labels_p = list(results_players[0].boxes.cls.cpu().numpy())                     # 检测到的球员、裁判和球的标签列表
            confs_p = list(results_players[0].boxes.conf.cpu().numpy())                     # 检测到的球员、裁判和球的置信度
            
            bboxes_k = results_keypoints[0].boxes.xyxy.cpu().numpy()                        # 检测到的场地关键点边界框 (x,y,x,y)
            bboxes_k_c = results_keypoints[0].boxes.xywh.cpu().numpy()                      # 检测到的场地关键点边界框 (x,y,w,h)
            labels_k = list(results_keypoints[0].boxes.cls.cpu().numpy())                   # 检测到的场地关键点标签列表

            

            # 将检测到的数字标签转换为字母标签
            detected_labels = [classes_names_dic[i] for i in labels_k]

            # 提取当前帧上检测到的场地关键点坐标
            detected_labels_src_pts = np.array([list(np.round(bboxes_k_c[i][:2]).astype(int)) for i in range(bboxes_k_c.shape[0])])

            # 获取检测到的场地关键点在战术地图上的坐标
            detected_labels_dst_pts = np.array([keypoints_map_pos[i] for i in detected_labels])


            ## 当检测到超过4个关键点时计算单应性变换矩阵
            if len(detected_labels) > 3:
                # 第一帧总是计算单应性矩阵
                if frame_nbr > 1:
                    # 确定前一帧和当前帧之间共同检测到的场地关键点
                    common_labels = set(detected_labels_prev) & set(detected_labels)
                    # 当至少检测到4个共同关键点时，确定它们平均位移是否超过某个容差水平
                    if len(common_labels) > 3:
                        common_label_idx_prev = [detected_labels_prev.index(i) for i in common_labels]   # 获取前一帧共同检测关键点的标签索引
                        common_label_idx_curr = [detected_labels.index(i) for i in common_labels]        # 获取当前帧共同检测关键点的标签索引
                        coor_common_label_prev = detected_labels_src_pts_prev[common_label_idx_prev]     # 获取前一帧共同检测关键点的坐标
                        coor_common_label_curr = detected_labels_src_pts[common_label_idx_curr]          # 获取当前帧共同检测关键点的坐标
                        coor_error = mean_squared_error(coor_common_label_prev, coor_common_label_curr)  # 计算前一帧和当前帧共同关键点坐标之间的误差
                        update_homography = coor_error > k_d_tol                                         # 检查误差是否超过预定义容差水平
                    else:
                        update_homography = True                                                         
                else:
                    update_homography = True

                if  update_homography:
                    homog, mask = cv2.findHomography(detected_labels_src_pts,                   # 计算单应性矩阵
                                                detected_labels_dst_pts)                  
            if 'homog' in locals():
                detected_labels_prev = detected_labels.copy()                               # 保存当前检测的关键点标签供下一帧使用
                detected_labels_src_pts_prev = detected_labels_src_pts.copy()               # 保存当前检测的关键点坐标供下一帧使用

                bboxes_p_c_0 = bboxes_p_c[[i==0 for i in labels_p],:]                       # 获取检测到的球员边界框信息 (x,y,w,h) (标签0)
                bboxes_p_c_2 = bboxes_p_c[[i==2 for i in labels_p],:]                       # 获取检测到的球边界框信息 (x,y,w,h) (标签2)

                # 获取检测到的球员在帧上的坐标 (x_center, y_center+h/2)
                detected_ppos_src_pts = bboxes_p_c_0[:,:2]  + np.array([[0]*bboxes_p_c_0.shape[0], bboxes_p_c_0[:,3]/2]).transpose()
                # 获取第一个检测到的球的坐标 (x_center, y_center)
                detected_ball_src_pos = bboxes_p_c_2[0,:2] if bboxes_p_c_2.shape[0]>0 else None

                if detected_ball_src_pos is None:
                    nbr_frames_no_ball+=1
                else: 
                    nbr_frames_no_ball=0

                # 使用计算的单应性矩阵将球员坐标从帧平面转换到战术地图平面
                pred_dst_pts = []                                                           # 初始化球员战术地图坐标列表
                for pt in detected_ppos_src_pts:                                            # 遍历球员帧坐标
                    pt = np.append(np.array(pt), np.array([1]), axis=0)                     # 转换为齐次坐标
                    dest_point = np.matmul(homog, np.transpose(pt))                              # 应用单应性变换
                    dest_point = dest_point/dest_point[2]                                   # 恢复为2D坐标
                    pred_dst_pts.append(list(np.transpose(dest_point)[:2]))                 # 更新球员战术地图坐标列表
                pred_dst_pts = np.array(pred_dst_pts)

                # 使用计算的单应性矩阵将球坐标从帧平面转换到战术地图平面
                if detected_ball_src_pos is not None:
                    pt = np.append(np.array(detected_ball_src_pos), np.array([1]), axis=0)
                    dest_point = np.matmul(homog, np.transpose(pt))
                    dest_point = dest_point/dest_point[2]
                    detected_ball_dst_pos = np.transpose(dest_point)

                    # 追踪球历史轨迹
                    if show_b:
                        if len(ball_track_history['src'])>0 :
                            if np.linalg.norm(detected_ball_src_pos-ball_track_history['src'][-1])<ball_track_dist_thresh:
                                ball_track_history['src'].append((int(detected_ball_src_pos[0]), int(detected_ball_src_pos[1])))
                                ball_track_history['dst'].append((int(detected_ball_dst_pos[0]), int(detected_ball_dst_pos[1])))
                            else:
                                ball_track_history['src']=[(int(detected_ball_src_pos[0]), int(detected_ball_src_pos[1]))]
                                ball_track_history['dst']=[(int(detected_ball_dst_pos[0]), int(detected_ball_dst_pos[1]))]
                        else:
                            ball_track_history['src'].append((int(detected_ball_src_pos[0]), int(detected_ball_src_pos[1])))
                            ball_track_history['dst'].append((int(detected_ball_dst_pos[0]), int(detected_ball_dst_pos[1])))
                    
                if len(ball_track_history) > max_track_length:
                    ball_track_history['src'].pop(0)
                    ball_track_history['dst'].pop(0)

                
            ######### 第二部分 ########## 
            # 球员球队预测 #
            ###########################

            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)                                      # 将帧转换为RGB
            obj_palette_list = []                                                                   # 初始化球员颜色调色板列表
            palette_interval = (0,num_pal_colors)                                                   # 从主色调色板中提取的颜色区间（第1到第5种颜色）

            ## 遍历检测到的球员（标签0）并根据定义的区间提取主色调色板
            for i, j in enumerate(list(results_players[0].boxes.cls.cpu().numpy())):
                if int(j) == 0:
                    bbox = results_players[0].boxes.xyxy.cpu().numpy()[i,:]                         # 获取边界框信息 (x,y,x,y)
                    obj_img = frame_rgb[int(bbox[1]):int(bbox[3]), int(bbox[0]):int(bbox[2])]       # 从帧中裁剪边界框区域
                    obj_img_w, obj_img_h = obj_img.shape[1], obj_img.shape[0]
                    center_filter_x1 = np.max([(obj_img_w//2)-(obj_img_w//5), 1])
                    center_filter_x2 = (obj_img_w//2)+(obj_img_w//5)
                    center_filter_y1 = np.max([(obj_img_h//3)-(obj_img_h//5), 1])
                    center_filter_y2 = (obj_img_h//3)+(obj_img_h//5)
                    center_filter = obj_img[center_filter_y1:center_filter_y2, 
                                            center_filter_x1:center_filter_x2]
                    obj_pil_img = Image.fromarray(np.uint8(center_filter))                          # 转换为pillow图像
                    reduced = obj_pil_img.convert("P", palette=Image.Palette.WEB)                   # 转换为网络调色板（216种颜色）
                    palette = reduced.getpalette()                                                  # 获取调色板为 [r,g,b,r,g,b,...]
                    palette = [palette[3*n:3*n+3] for n in range(256)]                              # 每3个一组分组 = [[r,g,b],[r,g,b],...]
                    color_count = [(n, palette[m]) for n,m in reduced.getcolors()]                  # 创建调色板颜色及其频率列表
                    RGB_df = pd.DataFrame(color_count, columns = ['cnt', 'RGB']).sort_values(       # 根据定义的调色板区间创建数据帧
                                        by = 'cnt', ascending = False).iloc[
                                            palette_interval[0]:palette_interval[1],:]
                    palette = list(RGB_df.RGB)                                                      # 将调色板转换为列表（加快处理速度）
                    
                    # 更新检测到的球员颜色调色板列表
                    obj_palette_list.append(palette)
            
            ## 计算每个检测到的球员颜色调色板中的每种颜色与预定义球队颜色之间的距离
            players_distance_features = []
            # 遍历检测到的球员提取的颜色调色板
            for palette in obj_palette_list:
                palette_distance = []
                palette_lab = [skimage.color.rgb2lab([i/255 for i in color]) for color in palette]  # 将颜色转换到L*a*b*空间
                # 遍历调色板中的颜色
                for color in palette_lab:
                    distance_list = []
                    # 遍历预定义的球队颜色列表
                    for c in color_list_lab:
                        #distance = np.linalg.norm([i/255 - j/255 for i,j in zip(color,c)])
                        distance = skimage.color.deltaE_cie76(color, c)                             # 在Lab颜色空间中计算欧几里得距离
                        distance_list.append(distance)                                              # 更新当前颜色的距离列表
                    palette_distance.append(distance_list)                                          # 更新当前调色板的距离列表
                players_distance_features.append(palette_distance)                                  # 更新距离特征列表

            ## 根据距离特征预测检测到的球员所属球队
            players_teams_list = []
            # 遍历球员距离特征
            for distance_feats in players_distance_features:
                vote_list=[]
                # 遍历每种颜色的距离
                for dist_list in distance_feats:
                    team_idx = dist_list.index(min(dist_list))//nbr_team_colors                     # 根据最小距离为当前颜色分配球队索引
                    vote_list.append(team_idx)                                                      # 用当前颜色的球队预测更新投票列表
                players_teams_list.append(max(vote_list, key=vote_list.count))                      # 通过投票计数预测当前球员所属球队


            #################### 统计数据更新 #####################
            # 统计每队球员数量（使用最大检测数作为估计）
            team1_count = players_teams_list.count(0)
            team2_count = players_teams_list.count(1)
            
            # 追踪球员位置（用于热力图和跑动距离）
            if 'homog' in locals():
                for idx, team_idx in enumerate(players_teams_list):
                    if idx < len(pred_dst_pts):
                        pos_x, pos_y = pred_dst_pts[idx]
                        team_key = 'team1' if team_idx == 0 else 'team2'
                        
                        # 记录位置用于热力图
                        player_position_history[team_key].append((frame_nbr, pos_x, pos_y))
                        
                        # 收集球员位置样本用于阵型识别（每10帧采样一次）
                        if frame_nbr % 10 == 0:
                            player_position_samples[team_key].append((pos_x, pos_y))
                        
                        # 简单的球员ID分配（基于位置距离）
                        player_id = None
                        for pid, (prev_x, prev_y) in prev_player_positions.items():
                            if pid.startswith(team_key):
                                dist = np.linalg.norm(np.array([pos_x, pos_y]) - np.array([prev_x, prev_y]))
                                if dist < 50:  # 如果距离小于50像素，认为是同一个球员
                                    player_id = pid
                                    break
                        
                        if player_id is None:
                            # 新球员，分配新ID
                            player_id = f"{team_key}_{player_id_counter[team_key]}"
                            player_id_counter[team_key] += 1
                            player_distance_tracking[team_key][player_id] = 0.0
                        
                        # 计算跑动距离（战术地图比例：1米=10像素）
                        if player_id in prev_player_positions:
                            prev_x, prev_y = prev_player_positions[player_id]
                            distance_pixels = np.linalg.norm(np.array([pos_x, pos_y]) - np.array([prev_x, prev_y]))
                            distance_meters = distance_pixels / 10.0  # 转换为米
                            player_distance_tracking[team_key][player_id] += distance_meters
                        
                        # 更新上一帧位置
                        prev_player_positions[player_id] = (pos_x, pos_y)
            
            # 更新当前帧球员数
            stats['team1_player_count'] = team1_count
            stats['team2_player_count'] = team2_count
            
            # 更新最大球员数（用于更稳定的球队人数估计）
            if team1_count > stats['team1_max_players']:
                stats['team1_max_players'] = team1_count
            if team2_count > stats['team2_max_players']:
                stats['team2_max_players'] = team2_count
            
            # 统计控球率（基于球与最近球员的距离判断）
            current_ball_owner = None
            if detected_ball_src_pos is not None and len(players_teams_list) > 0 and 'homog' in locals():
                stats['ball_detected_frames'] += 1
                # 计算球到每个球员的距离
                min_dist = float('inf')
                for idx, team_idx in enumerate(players_teams_list):
                    if idx < len(pred_dst_pts):
                        player_pos = pred_dst_pts[idx]
                        dist = np.linalg.norm(detected_ball_src_pos - detected_ppos_src_pts[idx])
                        if dist < min_dist:
                            min_dist = dist
                            current_ball_owner = team_idx
                
                # 更新控球帧计数
                if current_ball_owner == 0:
                    stats['team1_possession_frames'] += 1
                elif current_ball_owner == 1:
                    stats['team2_possession_frames'] += 1
                
                # 检测传球（球位置突然变化且换队）
                if prev_ball_pos is not None and current_ball_owner != prev_ball_owner:
                    dist_change = np.linalg.norm(detected_ball_src_pos - prev_ball_pos)
                    if dist_change > pass_distance_threshold:
                        stats['pass_count'] += 1
                        # 记录传球事件
                        from_team = stats['team1_name'] if prev_ball_owner == 0 else stats['team2_name']
                        to_team = stats['team1_name'] if current_ball_owner == 0 else stats['team2_name']
                        key_events['passes'].append((frame_nbr, from_team, to_team))
                        # 记录传球路线（用于传球网络图）
                        if detected_ball_dst_pos is not None:
                            team_key = 'team1' if prev_ball_owner == 0 else 'team2'
                            # 使用球的战术地图位置作为传球起止点
                            from_pos = detected_ball_dst_pos
                            # 简化：假设传球目的地在对方球员位置
                            to_pos = detected_ball_dst_pos  # 实际应该根据接球队员位置确定
                            pass_routes[team_key].append((from_pos[0], from_pos[1], to_pos[0], to_pos[1]))
                
                # 检测射门（球向球门方向快速移动）
                if prev_ball_pos is not None:
                    dist_change = np.linalg.norm(detected_ball_src_pos - prev_ball_pos)
                    if dist_change > shot_threshold:
                        stats['shot_count'] += 1
                        # 记录射门事件
                        shooting_team = stats['team1_name'] if current_ball_owner == 0 else stats['team2_name']
                        key_events['shots'].append((frame_nbr, shooting_team))
                
                # 检测危险进攻（球进入禁区区域）
                if detected_ball_dst_pos is not None and current_ball_owner is not None:
                    # 假设禁区区域在战术地图的特定位置（简化判断）
                    # 禁区区域：X坐标在200-400或600-800之间，Y坐标在100-300之间
                    ball_x, ball_y = detected_ball_dst_pos[0], detected_ball_dst_pos[1]
                    in_penalty_area = (200 < ball_x < 400 or 600 < ball_x < 800) and 100 < ball_y < 300
                    if in_penalty_area and current_ball_owner is not None:
                        attacking_team = stats['team1_name'] if current_ball_owner == 0 else stats['team2_name']
                        # 避免重复记录同一帧的危险进攻
                        if not key_events['dangerous_attacks'] or key_events['dangerous_attacks'][-1][0] != frame_nbr:
                            key_events['dangerous_attacks'].append((frame_nbr, attacking_team))
                
                prev_ball_pos = detected_ball_src_pos.copy()
                prev_ball_owner = current_ball_owner
                
                # 更新半场统计
                if frame_nbr <= first_half_frames:
                    stats_first_half['ball_detected_frames'] += 1 if detected_ball_src_pos is not None else 0
                    if current_ball_owner == 0:
                        stats_first_half['team1_possession_frames'] += 1
                    elif current_ball_owner == 1:
                        stats_first_half['team2_possession_frames'] += 1
                else:
                    stats_second_half['ball_detected_frames'] += 1 if detected_ball_src_pos is not None else 0
                    if current_ball_owner == 0:
                        stats_second_half['team1_possession_frames'] += 1
                    elif current_ball_owner == 1:
                        stats_second_half['team2_possession_frames'] += 1
            
            stats['total_frames_processed'] = frame_nbr
            
            # 计算控球率
            total_possession = stats['team1_possession_frames'] + stats['team2_possession_frames']
            team1_possession_rate = (stats['team1_possession_frames'] / total_possession * 100) if total_possession > 0 else 0
            team2_possession_rate = (stats['team2_possession_frames'] / total_possession * 100) if total_possession > 0 else 0


            #################### 第三部分 #####################
            # 添加标注的帧与战术地图 #
            #################################################
            
            ball_color_bgr = (0,0,255)                                                                          # 战术地图上球标注的颜色（BGR）
            j=0                                                                                                 # 初始化检测到的球员计数器
            palette_box_size = 10                                                                               # 设置显示的颜色框大小（像素）
            annotated_frame = frame                                                                             # 创建标注帧

            # 遍历球员检测模型检测到的所有对象
            for i in range(bboxes_p.shape[0]):
                conf = confs_p[i]                                                                               # 获取当前检测对象的置信度
                if labels_p[i]==0:                                                                              # 显示检测到的球员标注（标签0）
                    
                    # 显示每个检测到的球员的提取颜色调色板
                    if show_pal:
                        palette = obj_palette_list[j]                                                           # 获取检测到的球员的颜色调色板
                        for k, c in enumerate(palette):
                            c_bgr = c[::-1]                                                                     # 将颜色转换为BGR
                            annotated_frame = cv2.rectangle(annotated_frame, (int(bboxes_p[i,2])+3,             # 在帧上添加颜色调色板标注
                                                                    int(bboxes_p[i,1])+k*palette_box_size),
                                                                    (int(bboxes_p[i,2])+palette_box_size,
                                                                    int(bboxes_p[i,1])+(palette_box_size)*(k+1)),
                                                                    c_bgr, -1)
                    
                    team_name = list(colors_dic.keys())[players_teams_list[j]]                                  # 获取检测到的球员球队预测
                    color_rgb = colors_dic[team_name][0]                                                        # 获取检测到的球员球队颜色
                    color_bgr = color_rgb[::-1]                                                                 # 将颜色转换为bgr
                    if show_p:
                        annotated_frame = cv2.rectangle(annotated_frame, (int(bboxes_p[i,0]), int(bboxes_p[i,1])),  # 添加带球队颜色的边界框标注
                                                        (int(bboxes_p[i,2]), int(bboxes_p[i,3])), color_bgr, 1)
                        
                        annotated_frame = draw_text_chinese(annotated_frame, team_name + f" {conf:.2f}",                  # 添加球队名称标注
                                    (int(bboxes_p[i,0]), int(bboxes_p[i,1])-15), color_bgr, font_size=16)
                    
                    # 如果检测到超过3个场地关键点，添加战术地图球员位置颜色编码标注
                    if 'homog' in locals():
                        tac_map_copy = cv2.circle(tac_map_copy, (int(pred_dst_pts[j][0]),int(pred_dst_pts[j][1])),
                                            radius=5, color=color_bgr, thickness=-1)
                        tac_map_copy = cv2.circle(tac_map_copy, (int(pred_dst_pts[j][0]),int(pred_dst_pts[j][1])),
                                            radius=5, color=(0,0,0), thickness=1)

                    j+=1                                                                                        # 更新球员计数器
                else:                                                                                           # 显示其他检测的标注（标签1、2）
                    annotated_frame = cv2.rectangle(annotated_frame, (int(bboxes_p[i,0]), int(bboxes_p[i,1])),  # 添加白色边界框标注
                                                    (int(bboxes_p[i,2]), int(bboxes_p[i,3])), (255,255,255), 1)
                    annotated_frame = draw_text_chinese(annotated_frame, labels_dic[labels_p[i]] + f" {conf:.2f}",    # 添加白色标签文本标注
                                (int(bboxes_p[i,0]), int(bboxes_p[i,1])-15), (255,255,255), font_size=16)

                    # 如果检测到球，添加战术地图球位置标注
                    if detected_ball_src_pos is not None and 'homog' in locals():
                        tac_map_copy = cv2.circle(tac_map_copy, (int(detected_ball_dst_pos[0]), 
                                                    int(detected_ball_dst_pos[1])), radius=5, 
                                                    color=ball_color_bgr, thickness=3)
            if show_k:
                for i in range(bboxes_k.shape[0]):
                    annotated_frame = cv2.rectangle(annotated_frame, (int(bboxes_k[i,0]), int(bboxes_k[i,1])),  # 添加关键点边界框标注
                                                (int(bboxes_k[i,2]), int(bboxes_k[i,3])), (0,0,0), 1)
            # 绘制轨迹
            if len(ball_track_history['src'])>0:
                points = np.hstack(ball_track_history['dst']).astype(np.int32).reshape((-1, 1, 2))
                tac_map_copy = cv2.polylines(tac_map_copy, [points], isClosed=False, color=(0, 0, 100), thickness=2)

            
            # 将标注帧和战术地图合并到一张图像中，用彩色边框分隔
            border_color = [255,255,255]                                                                        # 设置边框颜色（BGR）
            annotated_frame=cv2.copyMakeBorder(annotated_frame, 40, 10, 10, 10,                                 # 为标注帧添加边框
                                                cv2.BORDER_CONSTANT, value=border_color)
            tac_map_copy = cv2.copyMakeBorder(tac_map_copy, 70, 50, 10, 10, cv2.BORDER_CONSTANT,                # 为战术地图添加边框
                                            value=border_color)      
            tac_map_copy = cv2.resize(tac_map_copy, (tac_map_copy.shape[1], annotated_frame.shape[0]))          # 调整战术地图大小
            final_img = cv2.hconcat((annotated_frame, tac_map_copy))                                            # 拼接两张图像
            ## 添加信息标注
            cv2.putText(final_img, "Tactical Map", (1370, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0,0,0), 2)

            new_frame_time = time.time()                                                                        # 获取完成当前帧处理后的时间
            fps = 1/(new_frame_time-prev_frame_time)                                                            # 计算FPS为1/(帧处理时长)
            prev_frame_time = new_frame_time                                                                    # 保存当前时间供下一帧使用
            final_img = draw_text_chinese(final_img, "FPS: " + str(int(fps)), (20, 25), (0,0,0), font_size=24)
            
            # 更新统计面板
            if stats_placeholder is not None:
                with stats_placeholder.container():
                    # 第一行：帧率
                    st.metric("帧率 (FPS)", f"{int(fps)}")
                    st.markdown("---")
                    
                    # 第二行：控球率（紧凑布局）
                    st.subheader("控球率")
                    col1, col2 = st.columns(2)
                    with col1:
                        st.metric(stats['team1_name'], f"{team1_possession_rate:.1f}%")
                    with col2:
                        st.metric(stats['team2_name'], f"{team2_possession_rate:.1f}%")
                    
                    # 第三行：场上球员（紧凑布局，无分割线）
                    st.subheader("场上球员")
                    st.caption("（基于检测到的最大球员数估计）")
                    col3, col4 = st.columns(2)
                    with col3:
                        st.metric(stats['team1_name'], stats['team1_max_players'])
                    with col4:
                        st.metric(stats['team2_name'], stats['team2_max_players'])
                    
                    # 第四行：当前帧检测（紧凑布局，无分割线）
                    st.subheader("当前帧检测")
                    st.caption("（当前帧实际检测到的球员数）")
                    col5, col6 = st.columns(2)
                    with col5:
                        st.metric(stats['team1_name'], stats['team1_player_count'])
                    with col6:
                        st.metric(stats['team2_name'], stats['team2_player_count'])
                    
                    st.markdown("---")
                    
                    # 第五行：比赛数据（并排显示）
                    st.subheader("比赛数据")
                    col7, col8 = st.columns(2)
                    with col7:
                        st.metric("传球次数", stats['pass_count'])
                    with col8:
                        st.metric("射门次数", stats['shot_count'])
            
            # 显示标注帧
            stframe.image(final_img, channels="BGR")
            #cv2.imshow("YOLOv8 Inference", frame)
            if save_output:
                output.write(cv2.resize(final_img, (width, height)))


    # 添加球员位置追踪数据到统计信息
    stats['player_position_history'] = player_position_history
    
    # 添加跑动距离数据
    stats['player_distance_tracking'] = player_distance_tracking
    
    # 添加关键事件数据
    stats['key_events'] = key_events
    
    # 添加传球路线数据（用于传球网络图）
    stats['pass_routes'] = pass_routes
    
    # 添加球员位置样本（用于阵型识别）
    stats['player_position_samples'] = player_position_samples
    
    # 添加半场统计数据
    stats['first_half_stats'] = stats_first_half
    stats['second_half_stats'] = stats_second_half
    
    # 生成热力图
    team1_color_bgr = (255, 0, 0)  # 蓝色
    team2_color_bgr = (0, 0, 255)  # 红色
    stats['team1_heatmap'] = generate_heatmap(player_position_history['team1'], tac_map.shape, team1_color_bgr)
    stats['team2_heatmap'] = generate_heatmap(player_position_history['team2'], tac_map.shape, team2_color_bgr)
    
    # 生成阵型识别
    if len(player_position_samples['team1']) > 0:
        team1_avg_positions = player_position_samples['team1']
        team1_num_players = stats['team1_max_players'] if stats['team1_max_players'] > 0 else 11
        stats['team1_formation'] = recognize_formation(team1_avg_positions, team1_num_players)
    else:
        stats['team1_formation'] = "未知"
    
    if len(player_position_samples['team2']) > 0:
        team2_avg_positions = player_position_samples['team2']
        team2_num_players = stats['team2_max_players'] if stats['team2_max_players'] > 0 else 11
        stats['team2_formation'] = recognize_formation(team2_avg_positions, team2_num_players)
    else:
        stats['team2_formation'] = "未知"
    
    # 生成传球网络图
    stats['team1_pass_network'] = generate_pass_network(pass_routes['team1'], tac_map.shape, team1_color_bgr)
    stats['team2_pass_network'] = generate_pass_network(pass_routes['team2'], tac_map.shape, team2_color_bgr)
    
    # 移除进度条并返回统计数据       
    st_prog_bar.empty()
    return True, stats
        
    


    