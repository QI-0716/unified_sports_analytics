# 🏅 统一体育分析平台 (Unified Sports Analytics Platform)

> 基于深度学习的多运动项目视频智能分析平台 ，支持足球⚽、篮球🏀、排球🏐三大运动的自动检测、战术分析与可视化报告生成。

---

## 📋 目录

- [项目简介](#项目简介)
- [核心功能](#核心功能)
- [技术架构](#技术架构)
- [项目结构](#项目结构)
- [环境要求](#环境要求)
- [安装与运行](#安装与运行)
- [使用指南](#使用指南)
- [模型说明](#模型说明)
- [数据库设计](#数据库设计)
- [报告系统](#报告系统)
- [开发说明](#开发说明)

---

## 项目简介

统一体育分析平台是一个集成了**计算机视觉**与**深度学习**的体育视频分析工具。平台采用 YOLOv8 系列模型进行球员检测、场地关键点识别、动作分类等任务，支持对足球、篮球和排球比赛视频进行全流程自动化分析。

**设计理念**：将三种运动项目的分析能力统一到一个平台中 ，共享底层模型管理、视频处理、数据持久化和报告生成基础设施，降低维护成本，提升开发效率。

### 适用场景

- 🎓 **体育科研**：比赛数据自动采集与统计分析
- 📊 **教练分析**：战术复盘、球员表现评估
- 🏫 **体育教学**：动作示范与技术讲解
- 📺 **媒体制作**：自动生成比赛数据报告

---

## 核心功能

### 三大运动项目支持

| 运动 | 检测能力 | 分析维度 |
|------|---------|---------|
| ⚽ **足球** | 球员检测、裁判检测、足球追踪、场地关键点(28点)、球队分类 | 控球率分析、传球网络、热力图、阵型识别(4-3-3/4-4-2等)、进攻方向、球门事件 |
| 🏀 **篮球** | 球员检测、篮球追踪、球场分割、篮筐位置估计 | 投篮分析(命中/打铁/区域)、控球追踪、快攻检测、篮板统计、防守事件(封盖/抢断)、球员区域热区 |
| 🏐 **排球** | 6类动作检测(发球/接球/二传/扣球/拦网/球的轨迹)、角色分类 | 回合分析、技术动作成功率、球员角色统计(二传/主攻/副攻/自由人/发球员)、得分归因 |

### 通用功能

- 📹 **视频上传分析**：支持 MP4/AVI/MOV 等主流格式
- 🎨 **实时预览**：逐帧分析过程可视化展示
- 📈 **交互式报告**：Streamlit 应用内查看详细分析结果
- 📄 **HTML 报告导出**：基于 Tailwind CSS + ECharts 的精美离线报告
- 📝 **详细文字报告**：中文赛后战术分析文本
- 💾 **数据持久化**：自动保存至 SQLite 数据库，支持历史回溯
- 🔍 **历史记录管理**：搜索、筛选、对比分析历史记录
- 🎭 **演示模式**：无需上传视频即可体验完整分析流程

---

## 技术架构

```
┌─────────────────────────────────────────────────────┐
│                  main.py (Streamlit)                 │
│  ┌──────────┬──────────┬──────────┬──────────────┐  │
│  │ Dashboard│ Football │Basketball│  Volleyball  │  │
│  │ 仪表盘   │ 足球分析  │ 篮球分析  │  排球分析     │  │
│  └────┬─────┴────┬─────┴────┬─────┴──────┬───────┘  │
└───────┼──────────┼──────────┼────────────┼──────────┘
        │          │          │            │
┌───────┼──────────┼──────────┼────────────┼──────────┐
│       ▼          ▼          ▼            ▼          │
│  ┌────────┐ ┌────────┐ ┌────────┐ ┌──────────┐     │
│  │Football│ │Basket- │ │Volley- │ │  Shared   │     │
│  │detect  │ │ball    │ │ball    │ │  Modules  │     │
│  │.py     │ │detector│ │action  │ │           │     │
│  │        │ │+analyt │ │detect  │ │ • model   │     │
│  │        │ │ics     │ │+analyt │ │   manager │     │
│  │        │ │        │ │ics     │ │ • video   │     │
│  └────────┘ └────────┘ └────────┘ │   processor│     │
│                                   │ • database │     │
│          src/ 模块层               │ • reporter │     │
│                                   │ • html_    │     │
│                                   │   theme    │     │
│                                   │ • visual-  │     │
│                                   │   izer     │     │
│                                   │ • player   │     │
│                                   │   ranker   │     │
│                                   │ • score    │     │
│                                   │   tracker  │     │
│                                   │ • demo_data│     │
│                                   └───────────┘     │
└────────────────────────────────────────────────────┘
        │
┌───────▼──────────────────────────────────────────┐
│              YOLOv8 Models (Ultralytics)           │
│  ┌──────────────┐ ┌──────────────┐ ┌───────────┐  │
│  │ Player Detect│ │ Keypoint Det.│ │ Action Det.│  │
│  │ (YOLOv8l)    │ │ (YOLOv8m)   │ │ (YOLOv8n) │  │
│  └──────────────┘ └──────────────┘ └───────────┘  │
│  ┌──────────────┐ ┌──────────────┐                │
│  │ Court Segment│ │ Ball Det.    │                │
│  │ (custom)     │ │ (custom)     │                │
│  └──────────────┘ └──────────────┘                │
└──────────────────────────────────────────────────┘
        │
┌───────▼──────────────────────────────────────────┐
│              SQLite Database (WAL)                 │
│        analyses table + events table              │
└──────────────────────────────────────────────────┘
```

### 技术栈

| 类别 | 技术 | 版本 |
|------|------|------|
| **语言** | Python | ≥3.9 |
| **Web框架** | Streamlit | 1.32.0 |
| **深度学习** | Ultralytics YOLOv8 | 8.1.0 |
| **计算机视觉** | OpenCV | 4.9.0 |
| **图像处理** | scikit-image / Pillow | 0.22.0 / 10.2.0 |
| **数据处理** | Pandas / NumPy | 2.2.1 / 1.26.4 |
| **机器学习** | scikit-learn (KMeans) | 1.4.1 |
| **图表可视化** | ECharts (CDN) | 5.5.0 |
| **CSS框架** | Tailwind CSS (CDN) | 3.x |
| **数据库** | SQLite3 | 内置 |
| **序列化** | PyYAML / JSON | 6.0.1 |

---

## 项目结构

```
unified_sports_analytics/
│
├── main.py                              # 🚀 主入口 - Streamlit 应用 (2097行)
├── requirements.txt                     # 📦 Python 依赖清单
├── README.md                            # 📖 项目说明文档
│
├── assets/                              # 🗂️ 静态资源
│   ├── config pitch dataset.yaml        # 足球场地关键点数据集配置 (28类)
│   ├── config players dataset.yaml      # 球员检测数据集配置 (3类)
│   ├── pitch map labels position.json   # 战术地图关键点坐标映射
│   ├── court_diagrams/                  # 篮球场模板图
│   │   ├── black_court.png / .svg
│   │   └── white_court.png / .svg
│   └── tactical_maps/                   # 足球战术底图
│       └── football_pitch.jpg
│
├── models/                              # 🧠 预训练模型权重
│   ├── football/
│   │   ├── Yolo8L Players/              # 球员检测模型 (YOLOv8l)
│   │   │   ├── weights/best.pt          # 最佳权重
│   │   │   ├── args.yaml                # 训练参数
│   │   │   └── ...                      # 训练指标图表
│   │   └── Yolo8M Field Keypoints/      # 场地关键点检测 (YOLOv8m)
│   │       ├── weights/best.pt
│   │       ├── args.yaml
│   │       └── ...
│   ├── basketball/
│   │   ├── ballhandler.pt               # 球员+球检测
│   │   ├── bpdv1.pt                     # 球员检测 v1
│   │   ├── segmentv1.pt                 # 球场分割 v1
│   │   └── segmentv2.pt                 # 球场分割 v2
│   └── volleyball/
│       ├── action_detection6.pt         # 6类动作检测
│       ├── ball_segment.pt              # 球分割
│       ├── yolov8n-pose.pt              # 姿态估计
│       └── yolov8n.pt                   # 通用检测
│
├── outputs/                             # 📤 分析输出目录
│   ├── football/
│   ├── basketball/
│   └── volleyball/
│
└── src/                                 # 📁 核心源码
    ├── __init__.py
    ├── football/
    │   └── detection.py                 # 足球检测引擎
    ├── basketball/
    │   ├── detector.py                  # 篮球检测器
    │   └── analytics.py                 # 篮球分析引擎
    ├── volleyball/
    │   ├── action_detector.py           # 排球动作检测器
    │   └── analytics.py                 # 排球分析引擎
    ├── shared/
    │   ├── model_manager.py             # 统一模型管理器
    │   ├── video_processor.py           # 视频I/O处理器
    │   ├── database.py                  # SQLite 数据库管理
    │   ├── reporter.py                  # HTML 报告生成器
    │   ├── detailed_reporter.py         # Markdown 文字报告
    │   ├── html_theme.py                # 共享主题与样式
    │   ├── visualizer.py                # 可视化绘制工具
    │   ├── player_ranker.py             # 球员评分系统
    │   ├── score_tracker.py             # 实时记分板
    │   └── demo_data.py                 # 演示数据集
    └── ui/
        └── history_ui.py                # 历史记录界面
```

---

## 环境要求

- **操作系统**：Windows / Linux / macOS
- **Python**：3.9 及以上版本
- **内存**：建议 ≥ 8GB（模型推理需要较大内存）
- **GPU**（可选）：支持 CUDA 的 NVIDIA GPU 可大幅提升推理速度

---

## 安装与运行

### 1. 克隆或下载项目

```bash
cd unified_sports_analytics
```

### 2. 创建虚拟环境（推荐）

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/macOS
source venv/bin/activate
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

**依赖清单**：

```
streamlit==1.32.0
streamlit-image-coordinates==0.1.4
ultralytics==8.1.0
opencv-python==4.9.0.80
numpy==1.26.4
pandas==2.2.1
scikit-learn==1.4.1
scikit-image==0.22.0
Pillow==10.2.0
PyYAML==6.0.1
```

### 4. 启动应用

```bash
streamlit run main.py
```

应用将在浏览器中自动打开，默认地址为 `http://localhost:8501`。

---

## 使用指南

### 导航结构

应用通过左侧边栏进行导航，包含以下页面：

| 页面 | 功能 |
|------|------|
| 🏠 **首页仪表盘** | 功能概览、快速入口 |
| ⚽ **足球分析** | 上传足球视频，进行全流程分析 |
| 🏀 **篮球分析** | 上传篮球视频，进行全流程分析 |
| 🏐 **排球分析** | 上传排球视频，进行全流程分析 |
| 🎭 **演示模式** | 使用预置数据体验分析功能 |
| 📋 **历史记录** | 浏览、搜索、对比历史分析 |

### 分析流程

1. **选择运动项目** → 进入对应的分析页面
2. **上传视频文件** → 支持 MP4/AVI/MOV 格式
3. **配置参数**：
   - 球队名称（中文）
   - 球衣颜色
   - 检测置信度阈值
   - 分析帧率（跳帧设置）
4. **开始分析** → 实时预览检测结果
5. **查看报告** → 分析完成后自动显示交互式报告
6. **导出结果**：
   - 📄 HTML 报告（含 ECharts 图表）
   - 📝 详细文字报告（中文战术分析）
   - 📊 CSV 数据导出

### 演示模式

如果不想上传视频，可以使用**演示模式**：
- 使用预置的真实比赛统计数据
- 完整展示所有分析维度和报告格式
- 涵盖足球、篮球、排球三种运动

### 历史记录管理

- 支持按运动类型、队名搜索
- 分页浏览历史分析
- 查看详细分析结果
- 多场次对比分析（2-4场）
- 导出 JSON / HTML

---

## 模型说明

### 足球模型

| 模型 | 架构 | 用途 | 输出类别 |
|------|------|------|---------|
| `Yolo8L Players` | YOLOv8l | 球员/裁判/足球检测 | 3类：球员、裁判、球 |
| `Yolo8M Field Keypoints` | YOLOv8m | 足球场关键点检测 | 28类关键点（禁区线、中圈、角球弧等） |

**关键点分类**：包含球门线、六码线、十八码线、中圈、角球弧等足球场地标线的28个关键位置点。

**核心算法**：
- **球队分类**：基于球衣颜色的 Lab 色彩空间聚类 + 最近邻分类
- **场地映射**：通过关键点计算单应性矩阵，将球员位置映射至战术俯视图
- **阵型识别**：基于球员位置分布的中路/边路密度分析
- **传球网络**：基于球的轨迹变化检测传球事件

### 篮球模型

| 模型 | 用途 |
|------|------|
| `ballhandler.pt` | 球员与篮球联合检测 |
| `bpdv1.pt` | 篮球球员检测 v1 |
| `segmentv1.pt` | 篮球场地区域分割 v1 |
| `segmentv2.pt` | 篮球场地区域分割 v2（当前使用） |

**核心算法**：
- **投篮检测**：球的向上运动轨迹分析 → 顶点判定 → 区域分类
- **控球追踪**：基于最近邻的球员-球距离分析
- **快攻检测**：控球权转换后的快速推进判定
- **区域划分**：禁区/中距离/三分线区域分类

### 排球模型

| 模型 | 用途 |
|------|------|
| `action_detection6.pt` | 6类技术动作检测 |
| `ball_segment.pt` | 排球分割检测 |
| `yolov8n-pose.pt` | 球员姿态估计 |
| `yolov8n.pt` | 通用目标检测（备用） |

**动作分类（6类）**：

| 类别 | 中文 | 说明 |
|------|------|------|
| `ball` | 球 | 排球位置 |
| `block` | 拦网 | 防守拦网动作 |
| `receive` | 接球 | 一传/防守起球 |
| `set` | 二传 | 组织进攻传球 |
| `spike` | 扣球 | 进攻扣杀 |
| `serve` | 发球 | 发球动作 |

**核心算法**：
- **回合提取**：以发球为边界划分比赛回合
- **角色分类**：基于球员场上位置分布的角色推断
- **成功率计算**：基于检测置信度的加权成功率

---

## 数据库设计

数据库文件位置：`~/.unified_sports_analytics/history.db`

采用 SQLite3 数据库，WAL 日志模式，包含两张核心表：

### `analyses` 表

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | INTEGER PK | 自增主键 |
| `sport_type` | TEXT | 运动类型: football/basketball/volleyball |
| `team1_name` | TEXT | 主队名称 |
| `team2_name` | TEXT | 客队名称 |
| `stats_json` | TEXT | 完整统计数据 (JSON) |
| `video_path` | TEXT | 原始视频路径 |
| `video_duration` | REAL | 视频时长(秒) |
| `total_frames` | INTEGER | 总分析帧数 |
| `created_at` | TEXT | 创建时间戳 |

### `events` 表

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | INTEGER PK | 自增主键 |
| `analysis_id` | INTEGER FK | 关联 analyses.id |
| `frame_idx` | INTEGER | 帧序号 |
| `event_type` | TEXT | 事件类型 |
| `event_data` | TEXT | 事件详情 (JSON) |

---

## 报告系统

### 应用内报告（Streamlit）

分析完成后在 Web 界面中直接展示：
- 关键指标卡片（控球率、射门数、传球成功率等）
- 战术热力图
- 传球网络图
- 事件时间线

### HTML 导出报告

基于 Tailwind CSS + ECharts 生成的独立 HTML 文件：
- 🎨 深色渐变主题，专业运动风格
- 📊 交互式 ECharts 图表（柱状图、环形图）
- 📱 响应式卡片布局
- 🌐 CDN 依赖（Tailwind CSS, ECharts, Inter 字体），单文件即可分享

### 详细文字报告

中文 Markdown 格式的战术分析文本，包含：
- 比赛概述
- 控球分析
- 进攻分析
- 防守分析
- 战术建议

---

## 开发说明

### 核心设计模式

- **模型管理器（ModelManager）**：单例模式，统一管理所有 ML 模型的加载/卸载/获取，避免重复加载
- **策略模式**：各运动项目的检测和分析模块遵循统一接口，便于扩展新运动
- **分层报告**：应用内 Streamlit 报告 + HTML 导出报告 + 文字报告 三层递进

### 扩展新运动项目

1. 在 `src/<sport>/` 下创建 `detector.py` 和 `analytics.py`
2. 在 `models/<sport>/` 下放置模型权重
3. 在 `src/shared/model_manager.py` 中注册模型路径
4. 在 `main.py` 中添加分析页面和报告渲染函数
5. 在 `src/shared/demo_data.py` 中添加演示数据
6. 在 `src/shared/reporter.py` 和 `detailed_reporter.py` 中添加报告逻辑

### 代码规范

- 使用 Python 类型注解
- 中文注释和文档字符串
- 遵循现有模块的接口约定
- 共享功能放入 `src/shared/`

---

## 许可证

本项目仅用于学术研究和个人学习目的。

---

## 联系方式

如有问题或建议，欢迎通过 Issue 反馈。

---

*最后更新：2026年6月*
