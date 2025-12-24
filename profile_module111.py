#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
剖面图模块
实现地质剖面图的生成和管理功能
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QPushButton, QLabel,
    QComboBox, QTableWidget, QTableWidgetItem, QHeaderView, QSplitter,
    QMessageBox, QFileDialog, QCheckBox, QLineEdit, QSpinBox, QDoubleSpinBox,
    QFormLayout, QGridLayout, QDialog, QDialogButtonBox, QListWidget,
    QListWidgetItem, QGraphicsView, QGraphicsScene, QTabWidget
)
from PyQt5.QtCore import Qt, QSize, QRect, QRectF, QPoint, QPointF, pyqtSignal
from PyQt5.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPixmap, QImage, QPolygonF, QTextOption

import sys
import os
import logging
import math
from datetime import datetime
from dataclasses import dataclass
from typing import List, Optional, Dict
import numpy as np
from scipy.interpolate import interp1d

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
# 导入数据库管理器
from src.db.db_manager import DatabaseManager

# 1. 地层单元类（单个地层/夹层/透镜体）
@dataclass
class StratigraphicUnit:
    unit_id: str  # 地层ID（如"S1-黏土"）
    lithology: str  # 岩性（如"黏土"、"砂透镜体"）
    top_depth: float  # 顶深度（m，从地表往下为正）
    bottom_depth: float  # 底深度（m）
    is_main: bool  # 是否为主要地层（True/False）
    is_lens: bool  # 是否为透镜体（True/False）
    control_holes: List[str]  # 控制钻孔ID（如["H1", "H2"]）
    top_elevation: float = 0.0  # 顶标高（m）
    bottom_elevation: float = 0.0  # 底标高（m）

# 2. 钻孔类（单个钻孔的所有数据）
@dataclass
class Borehole:
    hole_id: str  # 钻孔ID（如"H1"）
    x_coord: float  # 剖面图上的横坐标（m，简化为水平距离）
    ground_elevation: float  # 地面标高（m，用于转换深度→标高）
    units: List[StratigraphicUnit]  # 该钻孔的所有地层单元
    final_depth: float  # 终孔深度（m）

# 3. 剖面图配置类（存储绘图/算法参数）
@dataclass
class SectionConfig:
    main_unit_thickness: float = 1.0  # 主要地层厚度阈值（m）
    lens_hole_count: int = 3  # 透镜体最大控制钻孔数
    dip_tolerance: float = 5.0  # 地层倾角容忍度（°，超过则报警）
    dash_pattern: tuple = (5, 3)  # 推测界面的虚线样式

# 模块 1：数据预处理（确保数据有效性）
def preprocess_boreholes(boreholes: List[Borehole]) -> List[Borehole]:
    """
    预处理钻孔数据，排除异常值并标准化深度格式
    
    Args:
        boreholes: 钻孔列表
        
    Returns:
        处理后的钻孔列表
    """
    processed = []
    for hole in boreholes:
        # 1. 排除顶深≥底深的异常地层
        valid_units = [u for u in hole.units if u.bottom_depth > u.top_depth]
        # 2. 按深度升序排序（从地表到地下）
        valid_units.sort(key=lambda x: x.top_depth)
        # 3. 补充钻孔标高转换（深度→标高：elevation = ground_elevation - depth）
        for unit in valid_units:
            unit.top_elevation = hole.ground_elevation - unit.top_depth
            unit.bottom_elevation = hole.ground_elevation - unit.bottom_depth
        # 4. 替换处理后的地层
        processed.append(Borehole(
            hole_id=hole.hole_id,
            x_coord=hole.x_coord,
            ground_elevation=hole.ground_elevation,
            units=valid_units,
            final_depth=hole.final_depth
        ))
    return processed

# 模块 2：地层分类（区分主要地层 / 夹层 / 透镜体）
def classify_stratigraphic_units(boreholes: List[Borehole], config: SectionConfig) -> Dict[str, List[StratigraphicUnit]]:
    """
    按规则自动分类地层，为后续连线提供依据
    
    Args:
        boreholes: 钻孔列表
        config: 剖面图配置
        
    Returns:
        分类后的地层字典,包含main, interlayer, lens三类
    """
    unit_dict: Dict[str, List[StratigraphicUnit]] = {}  # key: 地层ID，value: 所有钻孔的该地层
    
    # 1. 收集所有地层单元，按地层ID分组
    for hole in boreholes:
        for unit in hole.units:
            if unit.unit_id not in unit_dict:
                unit_dict[unit.unit_id] = []
            unit_dict[unit.unit_id].append(unit)
    
    # 2. 分类：主要地层/夹层/透镜体
    result = {"main": [], "interlayer": [], "lens": []}
    for unit_id, units in unit_dict.items():
        # 计算该地层在各钻孔的平均厚度
        avg_thickness = sum(u.bottom_depth - u.top_depth for u in units) / len(units)
        # 统计控制钻孔数
        hole_count = len(set(u.control_holes[0] for u in units))
        
        # 规则1：主要地层（厚度≥阈值，控制钻孔数多）
        if avg_thickness >= config.main_unit_thickness and hole_count >= 3:
            for u in units:
                u.is_main = True
                u.is_lens = False
            result["main"].extend(units)
        # 规则2：透镜体（控制钻孔数≤阈值，岩性与上下层差异大）
        elif hole_count <= config.lens_hole_count and "透镜体" in units[0].lithology:
            for u in units:
                u.is_main = False
                u.is_lens = True
            result["lens"].extend(units)
        # 规则3：夹层（其余情况）
        else:
            for u in units:
                u.is_main = False
                u.is_lens = False
            result["interlayer"].extend(units)
    
    return result

# 模块：剖面合理性验证
def verify_section合理性(boreholes: List[Borehole], unit_classification: Dict[str, List[StratigraphicUnit]], config: SectionConfig) -> List[str]:
    """
    验证连线合理性：倾角一致性、接触关系
    
    Args:
        boreholes: 钻孔列表
        unit_classification: 分类后的地层字典
        config: 剖面图配置
        
    Returns:
        错误信息列表
    """
    errors = []
    main_units = set(u.unit_id for u in unit_classification["main"])
    
    for unit_id in main_units:
        unit_list = [u for u in unit_classification["main"] if u.unit_id == unit_id]
        x_coords = [next(h.x_coord for h in boreholes if h.hole_id == u.control_holes[0]) for u in unit_list]
        top_elevs = [u.top_elevation for u in unit_list]
        
        # 计算地层倾角（arctan(Δelev/Δx)）
        for i in range(1, len(x_coords)):
            dx = x_coords[i] - x_coords[i-1]
            dy = top_elevs[i] - top_elevs[i-1]
            dip = np.degrees(np.arctan(abs(dy/dx))) if dx != 0 else 0
            if dip > config.dip_tolerance:
                errors.append(f"地层{unit_id}在钻孔{unit_list[i-1].control_holes[0]}-{unit_list[i].control_holes[0]}倾角{int(dip)}°，超过容忍度")
    
    return errors

# 场景 1：缺层地层的连线实现
# 步骤 1：缺层类型自动判断
def judge_missing_type(
    main_unit: str,  # 目标缺层的地层ID
    unit_dict: Dict[str, List[StratigraphicUnit]],
    boreholes: List[Borehole],
    config: SectionConfig
) -> str:
    """
    判断缺层类型：regional（区域性）/local（局部）/false（假缺失）
    
    Args:
        main_unit: 目标地层ID
        unit_dict: 地层字典
        boreholes: 钻孔列表
        config: 剖面图配置
        
    Returns:
        缺层类型字符串
    """
    # 1. 统计钻遇该地层的钻孔比例
    total_holes = len(boreholes)
    hit_holes = len(set(u.control_holes[0] for u in unit_dict.get(main_unit, [])))
    hit_ratio = hit_holes / total_holes if total_holes > 0 else 0
    
    # 2. 区域性缺失（钻遇比例<30%，符合区域规律）
    if hit_ratio < 0.3:
        return "regional"
    
    # 3. 假缺失（未钻遇钻孔的终孔标高 > 该地层顶界平均标高）
    unit_list = unit_dict.get(main_unit, [])
    if not unit_list:
        return "local"
    avg_top_elevation = sum(u.top_elevation for u in unit_list) / len(unit_list)
    false_missing = True
    for hole in boreholes:
        hole_id = hole.hole_id
        # 检查该钻孔是否未钻遇目标地层
        if not any(u.unit_id == main_unit for u in hole.units):
            # 计算钻孔终孔标高
            final_elevation = hole.ground_elevation - hole.final_depth
            # 若终孔标高 > 地层顶界平均标高→未揭穿（假缺失）
            if final_elevation <= avg_top_elevation:
                false_missing = False
                break
    if false_missing:
        return "false"
    
    # 4. 局部缺失（其余情况）
    return "local"

# 步骤 2：缺层连线算法实现
def connect_missing_unit(
    scene,  # QGraphicsScene对象
    main_unit: str,
    unit_dict: Dict[str, List[StratigraphicUnit]],
    boreholes: List[Borehole],
    config: SectionConfig,
    margin: float,
    h_scale: float,
    v_scale: float,
    max_elevation: float
):
    """
    绘制缺层地层的连线
    
    Args:
        scene: QGraphicsScene对象，用于绘制
        main_unit: 目标地层ID
        unit_dict: 地层字典
        boreholes: 钻孔列表
        config: 剖面图配置
        margin: 边距
        h_scale: 水平缩放比例
        v_scale: 垂直缩放比例
        max_elevation: 最大高程
    """
    missing_type = judge_missing_type(main_unit, unit_dict, boreholes, config)
    unit_list = unit_dict.get(main_unit, [])
    if not unit_list:
        return
    
    # 1. 提取钻遇该地层的钻孔坐标和顶底标高
    hit_holes = []
    x_coords = []
    top_elevations = []
    bottom_elevations = []
    for u in unit_list:
        hole_id = u.control_holes[0]
        hole = next(h for h in boreholes if h.hole_id == hole_id)
        hit_holes.append(hole)
        x_coords.append(hole.x_coord)
        top_elevations.append(u.top_elevation)
        bottom_elevations.append(u.bottom_elevation)
    
    # 2. 拟合地层趋势线（用线性插值/趋势面拟合）
    # 按横坐标排序（确保连线顺序正确）
    sorted_indices = np.argsort(x_coords)
    x_sorted = np.array(x_coords)[sorted_indices]
    top_sorted = np.array(top_elevations)[sorted_indices]
    bottom_sorted = np.array(bottom_elevations)[sorted_indices]
    
    # 3. 分类型连线
    if missing_type == "regional":
        # 区域性缺失：实测钻孔实线连接，缺层段断连+标注
        # 绘制顶界实线
        for i in range(len(x_sorted) - 1):
            x1 = margin + x_sorted[i] * h_scale
            y1 = margin + (max_elevation - top_sorted[i]) * v_scale
            x2 = margin + x_sorted[i+1] * h_scale
            y2 = margin + (max_elevation - top_sorted[i+1]) * v_scale
            scene.addLine(x1, y1, x2, y2, QPen(QColor(0, 0, 0), 2))
        # 绘制底界实线
        for i in range(len(x_sorted) - 1):
            x1 = margin + x_sorted[i] * h_scale
            y1 = margin + (max_elevation - bottom_sorted[i]) * v_scale
            x2 = margin + x_sorted[i+1] * h_scale
            y2 = margin + (max_elevation - bottom_sorted[i+1]) * v_scale
            scene.addLine(x1, y1, x2, y2, QPen(QColor(0, 0, 0), 2))
        # 在缺层钻孔位置标注
        for hole in boreholes:
            if not any(u.unit_id == main_unit for u in hole.units):
                x = margin + hole.x_coord * h_scale
                y = margin + (max_elevation - (hole.ground_elevation - 1)) * v_scale
                text = scene.addText(f"[{main_unit}]缺失")
                text.setPos(x - text.boundingRect().width()/2, y)
                text.setFont(QFont("SimHei", 8))
    
    elif missing_type == "local":
        # 局部缺失：趋势线拟合+虚线延伸
        # 生成全剖面横坐标范围（覆盖所有钻孔）
        all_x = np.array([h.x_coord for h in boreholes])
        x_range = np.linspace(all_x.min(), all_x.max(), 100)  # 加密点确保平滑
        # 顶底界趋势插值
        top_interp = interp1d(x_sorted, top_sorted, kind='linear', fill_value='extrapolate')
        bottom_interp = interp1d(x_sorted, bottom_sorted, kind='linear', fill_value='extrapolate')
        # 绘制实测段实线
        for i in range(len(x_sorted) - 1):
            x1 = margin + x_sorted[i] * h_scale
            y1 = margin + (max_elevation - top_sorted[i]) * v_scale
            x2 = margin + x_sorted[i+1] * h_scale
            y2 = margin + (max_elevation - top_sorted[i+1]) * v_scale
            scene.addLine(x1, y1, x2, y2, QPen(QColor(0, 0, 0), 2))
            x1 = margin + x_sorted[i] * h_scale
            y1 = margin + (max_elevation - bottom_sorted[i]) * v_scale
            x2 = margin + x_sorted[i+1] * h_scale
            y2 = margin + (max_elevation - bottom_sorted[i+1]) * v_scale
            scene.addLine(x1, y1, x2, y2, QPen(QColor(0, 0, 0), 2))
        # 绘制推测段虚线
        dashed_pen = QPen(QColor(0, 0, 0), 1.5)
        dashed_pen.setDashPattern(config.dash_pattern)
        # 绘制顶界虚线
        prev_x = margin + x_range[0] * h_scale
        prev_y = margin + (max_elevation - top_interp(x_range[0])) * v_scale
        for i in range(1, len(x_range)):
            curr_x = margin + x_range[i] * h_scale
            curr_y = margin + (max_elevation - top_interp(x_range[i])) * v_scale
            scene.addLine(prev_x, prev_y, curr_x, curr_y, dashed_pen)
            prev_x, prev_y = curr_x, curr_y
        # 绘制底界虚线
        prev_x = margin + x_range[0] * h_scale
        prev_y = margin + (max_elevation - bottom_interp(x_range[0])) * v_scale
        for i in range(1, len(x_range)):
            curr_x = margin + x_range[i] * h_scale
            curr_y = margin + (max_elevation - bottom_interp(x_range[i])) * v_scale
            scene.addLine(prev_x, prev_y, curr_x, curr_y, dashed_pen)
            prev_x, prev_y = curr_x, curr_y
    
    elif missing_type == "false":
        # 假缺失：虚线延伸至推测深度
        top_interp = interp1d(x_sorted, top_sorted, kind='linear', fill_value='extrapolate')
        bottom_interp = interp1d(x_sorted, bottom_sorted, kind='linear', fill_value='extrapolate')
        dashed_pen = QPen(QColor(0, 0, 0), 1.5)
        dashed_pen.setDashPattern(config.dash_pattern)
        # 对未钻遇的钻孔，绘制虚线延伸
        for hole in boreholes:
            if not any(u.unit_id == main_unit for u in hole.units):
                x = hole.x_coord
                top_pred = top_interp(x)
                bottom_pred = bottom_interp(x)
                # 从相邻实测点延伸至推测位置
                for i in range(len(x_sorted) - 1):
                    if (x_sorted[i] <= x <= x_sorted[i+1]) or (x_sorted[i+1] <= x <= x_sorted[i]):
                        # 顶界虚线
                        x1 = margin + x_sorted[i] * h_scale
                        y1 = margin + (max_elevation - top_sorted[i]) * v_scale
                        x2 = margin + x * h_scale
                        y2 = margin + (max_elevation - top_pred) * v_scale
                        scene.addLine(x1, y1, x2, y2, dashed_pen)
                        # 底界虚线
                        x1 = margin + x_sorted[i] * h_scale
                        y1 = margin + (max_elevation - bottom_sorted[i]) * v_scale
                        x2 = margin + x * h_scale
                        y2 = margin + (max_elevation - bottom_pred) * v_scale
                        scene.addLine(x1, y1, x2, y2, dashed_pen)
                        # 标注未揭穿
                        text = scene.addText("未揭穿")
                        text.setPos(x2 - text.boundingRect().width()/2, y2 + 5)
                        text.setFont(QFont("SimHei", 8))

# 场景 2：透镜体的连线实现
# 步骤 1：贝塞尔曲线生成（模拟透镜体弧形）
def bezier_curve(points: List[np.ndarray], num_points: int = 100) -> np.ndarray:
    """
    生成贝塞尔曲线
    
    Args:
        points: 控制点列表（至少2个）
        num_points: 生成的曲线上的点数量
        
    Returns:
        生成的曲线点坐标数组，shape (num_points, 2)
    """
    n = len(points) - 1
    t = np.linspace(0, 1, num_points)
    curve = np.zeros((num_points, 2))  # (x, elevation)
    
    for i, ti in enumerate(t):
        # 贝塞尔公式：B(t) = ΣC(n,k)*t^k*(1-t)^(n-k)*P_k
        for k in range(n+1):
            comb = np.math.comb(n, k)
            curve[i] += comb * (ti**k) * ((1-ti)**(n-k)) * points[k]
    return curve

# 步骤 2：透镜体连线算法
def connect_lens_unit(
    scene,  # QGraphicsScene对象
    lens_unit: str,
    unit_dict: Dict[str, List[StratigraphicUnit]],
    boreholes: List[Borehole],
    config: SectionConfig,
    margin: float,
    h_scale: float,
    v_scale: float,
    max_elevation: float
):
    """
    绘制透镜体的弧形连线
    
    Args:
        scene: QGraphicsScene对象，用于绘制
        lens_unit: 透镜体地层ID
        unit_dict: 地层字典
        boreholes: 钻孔列表
        config: 剖面图配置
        margin: 边距
        h_scale: 水平缩放比例
        v_scale: 垂直缩放比例
        max_elevation: 最大高程
    """
    lens_list = [u for u in unit_dict.get(lens_unit, []) if u.is_lens]
    if len(lens_list) < 2:
        return  # 至少2个钻孔控制才绘制
    
    # 1. 提取透镜体控制钻孔的顶底坐标（x, elevation）
    top_points = []
    bottom_points = []
    for u in lens_list:
        hole_id = u.control_holes[0]
        hole = next(h for h in boreholes if h.hole_id == hole_id)
        top_points.append(np.array([hole.x_coord, u.top_elevation]))
        bottom_points.append(np.array([hole.x_coord, u.bottom_elevation]))
    
    # 2. 排序（按x坐标从左到右）
    top_points.sort(key=lambda p: p[0])
    bottom_points.sort(key=lambda p: p[0])
    
    # 3. 添加收尖控制点（让透镜体自然变薄消失）
    # 顶界收尖：左右各添加一个靠近上下伏地层的点
    left_top_taper = np.array([top_points[0][0] - 5, top_points[0][1] + (top_points[1][1] - top_points[0][1])/2])
    right_top_taper = np.array([top_points[-1][0] + 5, top_points[-1][1] + (top_points[-2][1] - top_points[-1][1])/2])
    top_control_points = [left_top_taper] + top_points + [right_top_taper]
    
    # 底界收尖：同理
    left_bottom_taper = np.array([bottom_points[0][0] - 5, bottom_points[0][1] - (bottom_points[0][1] - bottom_points[1][1])/2])
    right_bottom_taper = np.array([bottom_points[-1][0] + 5, bottom_points[-1][1] - (bottom_points[-2][1] - bottom_points[-1][1])/2])
    bottom_control_points = [left_bottom_taper] + bottom_points + [right_bottom_taper]
    
    # 4. 生成贝塞尔曲线
    top_curve = bezier_curve(top_control_points)
    bottom_curve = bezier_curve(bottom_control_points)
    
    # 5. 绘制（弧形实线+岩性填充）
    lens_pen = QPen(QColor(165, 42, 42), 1.5)  # 棕色实线
    
    # 绘制顶界曲线
    prev_x = margin + top_curve[0][0] * h_scale
    prev_y = margin + (max_elevation - top_curve[0][1]) * v_scale
    for i in range(1, len(top_curve)):
        curr_x = margin + top_curve[i][0] * h_scale
        curr_y = margin + (max_elevation - top_curve[i][1]) * v_scale
        scene.addLine(prev_x, prev_y, curr_x, curr_y, lens_pen)
        prev_x, prev_y = curr_x, curr_y
    
    # 绘制底界曲线
    prev_x = margin + bottom_curve[0][0] * h_scale
    prev_y = margin + (max_elevation - bottom_curve[0][1]) * v_scale
    for i in range(1, len(bottom_curve)):
        curr_x = margin + bottom_curve[i][0] * h_scale
        curr_y = margin + (max_elevation - bottom_curve[i][1]) * v_scale
        scene.addLine(prev_x, prev_y, curr_x, curr_y, lens_pen)
        prev_x, prev_y = curr_x, curr_y
    
    # 填充透镜体范围
    # 生成填充多边形的点
    fill_points = []
    for i in range(len(top_curve)):
        x = margin + top_curve[i][0] * h_scale
        y = margin + (max_elevation - top_curve[i][1]) * v_scale
        fill_points.append(QPointF(x, y))
    for i in range(len(bottom_curve)-1, -1, -1):
        x = margin + bottom_curve[i][0] * h_scale
        y = margin + (max_elevation - bottom_curve[i][1]) * v_scale
        fill_points.append(QPointF(x, y))
    
    # 创建多边形并填充
    polygon = QPolygonF(fill_points)
    scene.addPolygon(polygon, QPen(), QBrush(QColor(244, 164, 96, 76)))  # 砂棕色，透明度0.3
    
    # 标注
    mid_x = (top_points[0][0] + top_points[-1][0])/2
    mid_elev = (top_points[0][1] + bottom_points[-1][1])/2
    text_x = margin + mid_x * h_scale
    text_y = margin + (max_elevation - mid_elev) * v_scale
    text = scene.addText(lens_unit, QFont("SimHei", 9))
    text.setPos(text_x - text.boundingRect().width()/2, text_y)
    text.setDefaultTextColor(QColor(165, 42, 42))

# 场景 3：夹层较多的连线实现
def connect_interlayers(
    scene,  # QGraphicsScene对象
    interlayer_unit: str,
    unit_dict: Dict[str, List[StratigraphicUnit]],
    boreholes: List[Borehole],
    config: SectionConfig,
    margin: float,
    h_scale: float,
    v_scale: float,
    max_elevation: float
):
    """
    绘制夹层连线（区分局部/连续夹层）
    
    Args:
        scene: QGraphicsScene对象，用于绘制
        interlayer_unit: 夹层地层ID
        unit_dict: 地层字典
        boreholes: 钻孔列表
        config: 剖面图配置
        margin: 边距
        h_scale: 水平缩放比例
        v_scale: 垂直缩放比例
        max_elevation: 最大高程
    """
    interlayer_list = [u for u in unit_dict.get(interlayer_unit, []) if not u.is_main and not u.is_lens]
    if not interlayer_list:
        return
    
    # 1. 提取夹层的控制钻孔和坐标
    hole_coords = {}  # key: 钻孔ID，value: (x, top_elev, bottom_elev)
    for u in interlayer_list:
        hole_id = u.control_holes[0]
        hole = next(h for h in boreholes if h.hole_id == hole_id)
        hole_coords[hole_id] = (hole.x_coord, u.top_elevation, u.bottom_elevation)
    
    # 2. 判断夹层连续性（相邻钻孔是否都有该夹层）
    sorted_holes = sorted(hole_coords.items(), key=lambda x: x[1][0])  # 按x排序
    is_continuous = True
    for i in range(1, len(sorted_holes)):
        prev_x = sorted_holes[i-1][1][0]
        curr_x = sorted_holes[i][1][0]
        # 若相邻钻孔间距>10m（可配置），视为不连续
        if curr_x - prev_x > 10:
            is_continuous = False
            break
    
    # 3. 连续夹层：细实线连线
    interlayer_pen = QPen(QColor(169, 169, 169), 1)  # 深灰色细实线
    if is_continuous and len(sorted_holes) >= 2:
        x_list = [h[1][0] for h in sorted_holes]
        top_elev_list = [h[1][1] for h in sorted_holes]
        bottom_elev_list = [h[1][2] for h in sorted_holes]
        
        # 绘制顶界细实线
        prev_x = margin + x_list[0] * h_scale
        prev_y = margin + (max_elevation - top_elev_list[0]) * v_scale
        for i in range(1, len(x_list)):
            curr_x = margin + x_list[i] * h_scale
            curr_y = margin + (max_elevation - top_elev_list[i]) * v_scale
            scene.addLine(prev_x, prev_y, curr_x, curr_y, interlayer_pen)
            prev_x, prev_y = curr_x, curr_y
        
        # 绘制底界细实线
        prev_x = margin + x_list[0] * h_scale
        prev_y = margin + (max_elevation - bottom_elev_list[0]) * v_scale
        for i in range(1, len(x_list)):
            curr_x = margin + x_list[i] * h_scale
            curr_y = margin + (max_elevation - bottom_elev_list[i]) * v_scale
            scene.addLine(prev_x, prev_y, curr_x, curr_y, interlayer_pen)
            prev_x, prev_y = curr_x, curr_y
        
        # 标注合并后的夹层厚度
        avg_thickness = sum([h[1][2] - h[1][1] for h in sorted_holes]) / len(sorted_holes)
        mid_x = (x_list[0] + x_list[-1])/2
        mid_elev = (top_elev_list[0] + bottom_elev_list[-1])/2
        text_x = margin + mid_x * h_scale
        text_y = margin + (max_elevation - mid_elev) * v_scale
        text = scene.addText(f"{interlayer_unit}\n(平均{avg_thickness:.1f}m)", QFont("SimHei", 7))
        text.setPos(text_x - text.boundingRect().width()/2, text_y)
        text.setDefaultTextColor(QColor(169, 169, 169))
    
    # 4. 局部夹层：仅在钻孔中标注，不连线
    else:
        for hole_id, (x, top_elev, bottom_elev) in hole_coords.items():
            # 绘制钻孔中的夹层线段
            x1 = margin + x * h_scale
            y1 = margin + (max_elevation - top_elev) * v_scale
            y2 = margin + (max_elevation - bottom_elev) * v_scale
            scene.addLine(x1, y1, x1, y2, interlayer_pen)
            # 标注厚度
            text_x = x1 + 5
            text_y = margin + (max_elevation - (top_elev + bottom_elev)/2) * v_scale
            thickness = bottom_elev - top_elev
            text = scene.addText(f"{interlayer_unit}\n({thickness:.1f}m)", QFont("SimHei", 7))
            text.setPos(text_x, text_y)
            text.setDefaultTextColor(QColor(169, 169, 169))

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('profile_module')


class ProfileMapModule(QWidget):
    """
    剖面图模块
    负责地质剖面图的生成和管理功能
    """
    
    # 信号定义
    profile_generated = pyqtSignal(dict)  # 剖面图生成完成信号
    drill_selected = pyqtSignal(str)  # 钻孔选择信号
    
    def __init__(self, business_manager=None, parent=None):
        """
        初始化剖面图模块
        
        Args:
            business_manager: 业务管理器实例
            parent: 父控件
        """
        super().__init__(parent)
        
        # 业务管理器
        self.business_manager = business_manager
        self.parent = parent
        
        # 当前项目ID
        self.current_project_id = None
        if business_manager:
            if hasattr(business_manager, 'get_current_project_id'):
                self.current_project_id = business_manager.get_current_project_id()
            elif hasattr(business_manager, 'get_current_project'):
                current_project = business_manager.get_current_project()
                if current_project and hasattr(current_project, 'id'):
                    self.current_project_id = current_project.id
            elif hasattr(business_manager, 'current_project_id'):
                self.current_project_id = business_manager.current_project_id
        
        # 文字样式设置数据存储
        self.text_styles_settings = {
            "标题": {"FontName": "仿宋", "Height":15.0, "WidthScale": 0.7, "ObliqueAngle": 0.0, "Color": 0},
            "层底深度": {"FontName": "仿宋", "Height": 8.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "高程系统": {"FontName": "仿宋", "Height": 6.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "两侧标尺": {"FontName": "仿宋", "Height": 6.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "孔口标注": {"FontName": "仿宋", "Height": 8.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "稳定水位": {"FontName": "仿宋", "Height": 8.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "取样编号": {"FontName": "仿宋", "Height": 8.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "标注栏-动探曲线": {"FontName": "仿宋", "Height": 8.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "土层名称": {"FontName": "仿宋", "Height": 8.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "土层编号": {"FontName": "仿宋", "Height": 8.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "时代岩性": {"FontName": "仿宋", "Height": 8.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "剖线方向": {"FontName": "仿宋", "Height": 8.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "标注栏-第一列": {"FontName": "仿宋", "Height": 8.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "标注栏-孔深": {"FontName": "仿宋", "Height": 8.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "标注栏-孔口高程": {"FontName": "仿宋", "Height": 8.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "标注栏-钻孔间距": {"FontName": "仿宋", "Height": 8.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "图例": {"FontName": "仿宋", "Height": 10.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0}
        }
        
        # 初始化UI
        self.init_ui()
        
        # 初始化数据
        self.init_data()
        
        # 加载剖面线数据
        self.load_profile_lines()
        
        # 连接信号槽
        self.connect_signals()
        
        # 连接文字样式相关的信号槽
        self.connect_text_style_signals()
    
    def init_ui(self):
        """
        初始化UI界面
        """
        # 主布局
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)
        
        # 水平分隔器
        splitter = QSplitter(Qt.Horizontal)
        splitter.setHandleWidth(10)
        
        # 创建左侧面板
        left_panel = self.create_left_panel()
        splitter.addWidget(left_panel)
        
        # 创建右侧面板
        right_panel = self.create_right_panel()
        splitter.addWidget(right_panel)
        
        # 设置分隔器比例
        splitter.setSizes([250, 750])
        
        main_layout.addWidget(splitter)
        
        # 创建底部按钮
        self.create_bottom_buttons(main_layout)
    
    def create_left_panel(self):
        """
        创建左侧面板
        包含剖面线选择和设置功能
        """
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # 剖面线选择组
        profile_group = QGroupBox("剖面线选择")
        profile_layout = QVBoxLayout(profile_group)
        
        # 搜索框
        search_layout = QHBoxLayout()
        search_label = QLabel("搜索:")
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("输入剖面线编号搜索")
        search_layout.addWidget(search_label)
        search_layout.addWidget(self.search_edit)
        profile_layout.addLayout(search_layout)
        
        # 剖面线列表
        self.profile_list = QListWidget()
        self.profile_list.setSelectionMode(QListWidget.SingleSelection)
        profile_layout.addWidget(self.profile_list)
        
        layout.addWidget(profile_group)
        
        # 关联钻孔组
        drill_group = QGroupBox("关联钻孔")
        drill_layout = QVBoxLayout(drill_group)
        
        # 钻孔表格
        self.drill_table = QTableWidget()
        self.drill_table.setColumnCount(5)
        self.drill_table.setHorizontalHeaderLabels([
            "钻孔编号", "X坐标", "Y坐标", "孔口高程", "深度(m)"
        ])
        self.drill_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        drill_layout.addWidget(self.drill_table)
        
        layout.addWidget(drill_group)
        
        # 连接信号
        self.search_edit.textChanged.connect(self.on_search_text_changed)
        self.profile_list.itemSelectionChanged.connect(self.on_profile_selection_changed)
        
        return panel
    
    def create_right_panel(self):
        """
        创建右侧面板
        包含剖面图绘图区和参数设置
        """
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # 选项卡控件
        self.tab_widget = QTabWidget()
        
        # 剖面图绘图区
        graphics_view = QGraphicsView()
        self.graphics_scene = QGraphicsScene()
        graphics_view.setScene(self.graphics_scene)
        graphics_view.setRenderHint(QPainter.Antialiasing)
        graphics_view.setRenderHint(QPainter.SmoothPixmapTransform)
        graphics_view.setDragMode(QGraphicsView.ScrollHandDrag)
        graphics_view.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        graphics_view.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        graphics_view.setMinimumSize(600, 400)
        self.tab_widget.addTab(graphics_view, "剖面图绘图区")
        
        # 剖面图参数设置
        settings_widget = QWidget()
        settings_layout = QVBoxLayout(settings_widget)
        
        # 剖面信息与设置
        info_group = QGroupBox("剖面线信息")
        info_layout = QFormLayout(info_group)
        
        # 长度和高度范围
        self.length_edit = QLineEdit()
        self.length_edit.setReadOnly(True)
        self.length_edit.setStyleSheet("background-color: #f0f0f0;")
        self.height_edit = QLineEdit()
        self.height_edit.setReadOnly(True)
        self.height_edit.setStyleSheet("background-color: #f0f0f0;")
        
        info_layout.addRow(QLabel("长度 (m):"), self.length_edit)
        info_layout.addRow(QLabel("高度范围 (m):"), self.height_edit)
        
        settings_layout.addWidget(info_group)
        
        # 适合图框
        frame_group = QGroupBox("适合图框")
        frame_layout = QHBoxLayout(frame_group)
        
        self.frame_size_combo = QComboBox()
        frame_sizes = [
            "A0 841*1189", "A0 1189*841", "A1 594*841", "A1 841*594",
            "A2 420*594", "A2 594*420", "A3 297*420", "A3 420*297",
            "A4 210*297", "A4 297*210", "自定义尺寸"
        ]
        self.frame_size_combo.addItems(frame_sizes)
        frame_layout.addWidget(self.frame_size_combo)
        
        # 自定义尺寸输入
        self.custom_width_edit = QDoubleSpinBox()
        self.custom_width_edit.setRange(100, 2000)
        self.custom_width_edit.setSingleStep(10)
        self.custom_width_edit.setValue(1189)
        self.custom_width_edit.hide()
        self.custom_height_edit = QDoubleSpinBox()
        self.custom_height_edit.setRange(100, 2000)
        self.custom_height_edit.setSingleStep(10)
        self.custom_height_edit.setValue(841)
        self.custom_height_edit.hide()
        
        frame_layout.addWidget(QLabel("长 (mm):"))
        frame_layout.addWidget(self.custom_width_edit)
        frame_layout.addWidget(QLabel("宽 (mm):"))
        frame_layout.addWidget(self.custom_height_edit)
        
        # 连接信号
        self.frame_size_combo.currentIndexChanged.connect(self.on_frame_size_changed)
        
        settings_layout.addWidget(frame_group)
        
        # 比例尺设置
        scale_group = QGroupBox("比例尺设置")
        scale_layout = QGridLayout(scale_group)
        
        # 水平比例尺
        scale_layout.addWidget(QLabel("水平比例尺:"), 0, 0)
        self.horizontal_scale_combo = QComboBox()
        horizontal_scales = ["1:100", "1:200", "1:300", "1:400", "1:500", "1:1000", "1:5000"]
        self.horizontal_scale_combo.addItems(horizontal_scales)
        self.horizontal_scale_combo.setCurrentText("1:1000")
        scale_layout.addWidget(self.horizontal_scale_combo, 0, 1)
        
        # 垂直比例尺
        scale_layout.addWidget(QLabel("垂直比例尺:"), 1, 0)
        self.vertical_scale_combo = QComboBox()
        vertical_scales = ["1:50", "1:100", "1:150", "1:200", "1:300", "1:400", "1:500"]
        self.vertical_scale_combo.addItems(vertical_scales)
        self.vertical_scale_combo.setCurrentText("1:200")
        scale_layout.addWidget(self.vertical_scale_combo, 1, 1)
        
        settings_layout.addWidget(scale_group)
        
        # 文字样式设置
        text_style_group = QGroupBox("文字样式设置")
        text_style_layout = QGridLayout(text_style_group)
        
        # 文字样式列表
        text_style_layout.addWidget(QLabel("文字样式:"), 0, 0)
        self.text_style_combo = QComboBox()
        text_styles = [
            "标题", "层底深度", "高程系统", "两侧标尺", "孔口标注", "稳定水位", "取样编号",
            "标注栏-动探曲线", "土层名称", "土层编号", "时代岩性", "剖线方向", "标注栏-第一列",
            "标注栏-孔深", "标注栏-孔口高程", "标注栏-钻孔间距", "图例"
        ]
        self.text_style_combo.addItems(text_styles)
        text_style_layout.addWidget(self.text_style_combo, 0, 1)
        
        # 字体名称
        text_style_layout.addWidget(QLabel("字体名称:"), 1, 0)
        self.font_name_combo = QComboBox()
        fonts = ["宋体", "黑体", "楷体", "仿宋", "Arial", "Times New Roman"]
        self.font_name_combo.addItems(fonts)
        self.font_name_combo.setCurrentText("宋体")
        text_style_layout.addWidget(self.font_name_combo, 1, 1)
        
        # 文字高度
        text_style_layout.addWidget(QLabel("文字高度:"), 2, 0)
        self.text_height_spin = QDoubleSpinBox()
        self.text_height_spin.setRange(1, 100)
        self.text_height_spin.setValue(4)
        text_style_layout.addWidget(self.text_height_spin, 2, 1)
        
        # 宽度比例
        text_style_layout.addWidget(QLabel("宽度比例:"), 3, 0)
        self.width_scale_spin = QDoubleSpinBox()
        self.width_scale_spin.setRange(0.1, 3.0)
        self.width_scale_spin.setValue(1.0)
        text_style_layout.addWidget(self.width_scale_spin, 3, 1)
        
        # 倾斜角度
        text_style_layout.addWidget(QLabel("倾斜角度:"), 4, 0)
        self.oblique_angle_spin = QDoubleSpinBox()
        self.oblique_angle_spin.setRange(-85, 85)
        self.oblique_angle_spin.setValue(0)
        text_style_layout.addWidget(self.oblique_angle_spin, 4, 1)
        
        # 文字颜色
        text_style_layout.addWidget(QLabel("文字颜色:"), 5, 0)
        self.text_color_combo = QComboBox()
        colors = ["黑色", "红色", "黄色", "绿色", "青色", "蓝色", "洋红色"]
        self.text_color_combo.addItems(colors)
        text_style_layout.addWidget(self.text_color_combo, 5, 1)
        
        # 应用文字样式按钮
        self.apply_text_style_btn = QPushButton("应用文字样式")
        text_style_layout.addWidget(self.apply_text_style_btn, 6, 0, 1, 2)
        
        settings_layout.addWidget(text_style_group)
        
        # 添加参数设置选项卡
        self.tab_widget.addTab(settings_widget, "剖面信息与设置")
        
        layout.addWidget(self.tab_widget)
        
        return panel
    
    def create_bottom_buttons(self, layout):
        """
        创建底部操作按钮
        """
        button_layout = QHBoxLayout()
        
        # 生成剖面图按钮
        self.generate_profile_btn = QPushButton("生成剖面图")
        self.generate_profile_btn.setStyleSheet("background-color: #4CAF50; color: white;")
        self.generate_profile_btn.clicked.connect(self.generate_profile)
        
        # 导出按钮
        self.export_btn = QPushButton("导出")
        self.export_btn.clicked.connect(self.export_profile)
        
        # 刷新按钮
        self.refresh_btn = QPushButton("刷新")
        self.refresh_btn.clicked.connect(self.load_profile_lines)
        
        # 在AutoCAD中生成按钮
        self.cad_profile_btn = QPushButton("在AUTO CAD中生成剖面图")
        self.cad_profile_btn.clicked.connect(self.generate_cad_profile)
        
        button_layout.addWidget(self.generate_profile_btn)
        button_layout.addWidget(self.export_btn)
        button_layout.addWidget(self.refresh_btn)
        button_layout.addWidget(self.cad_profile_btn)
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
    
    def load_profile_lines(self):
        """
        加载剖面线数据
        """
        try:
            # 清空列表
            self.profile_list.clear()
            
            if not self.business_manager:
                self.profile_list.addItem("未连接到业务管理器")
                return
            
            # 重新获取当前项目ID，确保使用最新的项目设置
            self.current_project_id = None
            if hasattr(self.business_manager, 'get_current_project_id'):
                self.current_project_id = self.business_manager.get_current_project_id()
            elif hasattr(self.business_manager, 'get_current_project'):
                current_project = self.business_manager.get_current_project()
                if current_project:
                    if isinstance(current_project, dict):
                        self.current_project_id = current_project.get('id')
                    elif hasattr(current_project, 'id'):
                        self.current_project_id = current_project.id
            elif hasattr(self.business_manager, 'current_project_id'):
                self.current_project_id = self.business_manager.current_project_id
            
            if not self.current_project_id:
                logger.warning("未获取到当前项目ID")
                return
            
            # 获取剖面线数据
            profiles = []
            
            # 尝试多种方式获取剖面线数据
            if hasattr(self.business_manager, 'get_all_profiles'):
                profiles = self.business_manager.get_all_profiles()
            elif hasattr(self.business_manager, 'db_manager') and hasattr(self.business_manager.db_manager, 'execute_query'):
                # 使用正确的表名profile_lines
                query = """
                    SELECT id, profile_name, direction, created_at 
                    FROM profile_lines 
                    WHERE project_id = ? 
                    ORDER BY profile_name
                """
                profiles = self.business_manager.db_manager.execute_query(query, (self.current_project_id,))
            
            if profiles:
                for profile in profiles:
                    # 处理不同格式的返回数据
                    if isinstance(profile, dict):
                        profile_id = profile.get('id')
                        # 支持不同的字段名
                        profile_code = profile.get('profile_name', '') or profile.get('profile_code', '')
                        direction = profile.get('direction', '') or profile.get('profile_direction', '')
                        # 转换方向为字符串显示
                        if isinstance(direction, (int, float)):
                            direction = f"{direction}°"
                    else:  # tuple or list
                        profile_id = profile[0]
                        profile_code = profile[1]
                        direction = profile[2]
                        # 转换方向为字符串显示
                        if direction is not None and isinstance(direction, (int, float)):
                            direction = f"{direction}°"
                    
                    item = QListWidgetItem(f"{profile_code} ({direction})")
                    item.setData(Qt.UserRole, profile_id)
                    self.profile_list.addItem(item)
                
                logger.info(f"加载了 {len(profiles)} 条剖面线")
        except Exception as e:
            logger.error(f"加载剖面线数据失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
    
    def connect_text_style_signals(self):
        """
        连接文字样式相关的信号槽
        """
        try:
            # 文字样式组合框当前索引变化信号
            self.text_style_combo.currentIndexChanged.connect(self.update_text_style_preview)
            
            # 应用文字样式按钮点击信号
            self.apply_text_style_btn.clicked.connect(self.apply_text_style)
            
            logger.info("文字样式信号槽连接成功")
            
        except Exception as e:
            logger.error(f"连接文字样式信号槽失败: {str(e)}")
    
    def update_text_style_preview(self):
        """
        更新文字样式预览
        """
        try:
            # 获取当前选中的文字样式
            selected_style = self.text_style_combo.currentText()
            
            # 从文字样式设置中获取对应的样式配置
            style_config = self.text_styles_settings.get(selected_style, {})
            
            # 更新字体名称
            font_name = style_config.get("FontName", "宋体")
            self.font_name_combo.setCurrentText(font_name)
            
            # 更新文字高度
            height = style_config.get("Height", 4.0)
            self.text_height_spin.setValue(height)
            
            # 更新宽度比例
            width_scale = style_config.get("WidthScale", 1.0)
            self.width_scale_spin.setValue(width_scale)
            
            # 更新倾斜角度
            oblique_angle = style_config.get("ObliqueAngle", 0.0)
            self.oblique_angle_spin.setValue(oblique_angle)
            
            # 更新文字颜色
            color_index = style_config.get("Color", 0)
            self.text_color_combo.setCurrentIndex(color_index)
            
            logger.info(f"更新文字样式预览成功: {selected_style}")
        except Exception as e:
            logger.error(f"更新文字样式预览失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
    
    def apply_text_style(self):
        """
        应用文字样式
        """
        try:
            # 获取当前选中的文字样式
            selected_style = self.text_style_combo.currentText()
            
            # 获取UI上设置的样式值
            font_name = self.font_name_combo.currentText()
            height = self.text_height_spin.value()
            width_scale = self.width_scale_spin.value()
            oblique_angle = self.oblique_angle_spin.value()
            color_index = self.text_color_combo.currentIndex()
            
            # 更新文字样式设置
            self.text_styles_settings[selected_style] = {
                "FontName": font_name,
                "Height": height,
                "WidthScale": width_scale,
                "ObliqueAngle": oblique_angle,
                "Color": color_index
            }
            
            logger.info(f"应用文字样式成功: {selected_style}")
            
            # 可以添加成功提示
            # QMessageBox.information(self, "成功", f"文字样式'{selected_style}'已应用")
        except Exception as e:
            logger.error(f"应用文字样式失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
    
    def on_frame_size_changed(self, index):
        """
        图框尺寸选择变化事件处理
        
        Args:
            index: 选中项的索引
        """
        selected_size = self.frame_size_combo.currentText()
        if selected_size == "自定义尺寸":
            self.custom_width_edit.show()
            self.custom_height_edit.show()
        else:
            self.custom_width_edit.hide()
            self.custom_height_edit.hide()
    
    def on_search_text_changed(self, text):
        """
        搜索框文本变化事件处理
        
        Args:
            text: 搜索文本
        """
        search_text = text.lower()
        for i in range(self.profile_list.count()):
            item = self.profile_list.item(i)
            if search_text in item.text().lower():
                item.setHidden(False)
            else:
                item.setHidden(True)
    
    def on_profile_selection_changed(self):
        """
        剖面线选择变化事件处理
        """
        try:
            selected_items = self.profile_list.selectedItems()
            if selected_items:
                profile_id = selected_items[0].data(Qt.UserRole)
                logger.info(f"选择了剖面线ID: {profile_id}")
                
                # 加载关联的钻孔数据
                self.load_profile_drills(profile_id)
                
                # 计算并显示剖面线长度和高度范围
                length = self.calculate_profile_length(profile_id)
                min_elevation, max_elevation, height_range = self.calculate_profile_height_range(profile_id)
                
                self.length_edit.setText(f"{length:.2f} m")
                self.height_edit.setText(f"{min_elevation:.2f} m 至 {max_elevation:.2f} m")
        except Exception as e:
            logger.error(f"处理剖面线选择变化失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
    
    def calculate_profile_length(self, profile_id):
        """
        计算剖面线长度（单位：米）
        
        Args:
            profile_id: 剖面线ID
            
        Returns:
            float: 剖面线长度（米）
        """
        try:
            if not self.business_manager or not hasattr(self.business_manager, 'db_manager'):
                return 0.0
            
            # 1. 首先尝试从profile_lines表获取point_spacing字段
            query = """
                SELECT point_spacing FROM profile_lines 
                WHERE id = ?
            """
            result = self.business_manager.db_manager.execute_query(
                query, (profile_id,)
            )
            
            if result:
                row = result[0]
                # 处理字典类型的结果
                if isinstance(row, dict):
                    point_spacing_str = row.get('point_spacing', '')
                # 处理元组类型的结果
                else:
                    point_spacing_str = row[0] if row else ''
                
                if point_spacing_str:
                    total_length = 0.0
                    # 处理点间距字符串
                    if ',' in point_spacing_str:
                        # 新格式：逗号分隔的多个间距值
                        spacing_values = [s.strip() for s in point_spacing_str.split(',') if s.strip()]
                        for spacing_str in spacing_values:
                            try:
                                spacing = float(spacing_str)
                                total_length += spacing
                            except (ValueError, TypeError) as e:
                                logger.warning(f"点间距转换为数值失败: {str(e)}")
                                continue
                    else:
                        # 旧格式：单个数值（用于所有间距）
                        try:
                            spacing = float(point_spacing_str)
                            # 查询关联的勘探点数量，计算间距总和
                            count_query = """
                                SELECT COUNT(*) FROM profile_drilling_points 
                                WHERE profile_id = ?
                            """
                            count_result = self.business_manager.db_manager.execute_query(
                                count_query, (profile_id,)
                            )
                            if count_result:
                                # 处理字典类型的结果
                                count_row = count_result[0]
                                if isinstance(count_row, dict):
                                    point_count = count_row.get('COUNT(*)', 0)
                                else:
                                    point_count = count_row[0] if count_row else 0
                                # 间距数量 = 点数量 - 1
                                spacing_count = max(0, point_count - 1)
                                total_length = spacing * spacing_count
                        except (ValueError, TypeError) as e:
                            logger.warning(f"点间距转换为数值失败: {str(e)}")
                    
                    if total_length > 0:
                        return round(total_length, 2)
            
            # 2. 如果point_spacing字段为空或无法计算，使用关联勘探点坐标计算
            query = """
                SELECT dp.x_coordinate, dp.y_coordinate 
                FROM profile_drilling_points pdp
                JOIN drilling_points dp ON pdp.drilling_point_id = dp.id
                WHERE pdp.profile_id = ?
                ORDER BY pdp.order_index
            """
            result = self.business_manager.db_manager.execute_query(
                query, (profile_id,)
            )
            
            if not result or len(result) < 2:
                return 0.0
            
            # 计算相邻勘探点之间的距离之和
            total_length = 0.0
            import math
            
            for i in range(len(result) - 1):
                # 获取当前点和下一个点的坐标
                current_row = result[i]
                next_row = result[i+1]
                
                # 处理字典类型的结果
                if isinstance(current_row, dict):
                    x1 = float(current_row.get('x_coordinate', 0.0)) if current_row.get('x_coordinate') is not None else 0.0
                    y1 = float(current_row.get('y_coordinate', 0.0)) if current_row.get('y_coordinate') is not None else 0.0
                else:
                    x1 = float(current_row[0]) if current_row[0] is not None else 0.0
                    y1 = float(current_row[1]) if current_row[1] is not None else 0.0
                
                # 处理字典类型的结果
                if isinstance(next_row, dict):
                    x2 = float(next_row.get('x_coordinate', 0.0)) if next_row.get('x_coordinate') is not None else 0.0
                    y2 = float(next_row.get('y_coordinate', 0.0)) if next_row.get('y_coordinate') is not None else 0.0
                else:
                    x2 = float(next_row[0]) if next_row[0] is not None else 0.0
                    y2 = float(next_row[1]) if next_row[1] is not None else 0.0
                
                # 计算两点之间的距离
                distance = math.sqrt((x2 - x1)**2 + (y2 - y1)**2)
                total_length += distance
            
            return round(total_length, 2)
        except Exception as e:
            logger.error(f"计算剖面线长度失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
            return 0.0
    
    def calculate_profile_height_range(self, profile_id):
        """
        计算剖面线高度范围（单位：米）
        
        Args:
            profile_id: 剖面线ID
            
        Returns:
            tuple: (min_elevation, max_elevation, height_range)
        """
        try:
            if not self.business_manager or not hasattr(self.business_manager, 'db_manager'):
                return (0.0, 0.0, 0.0)
            
            # 查询关联的钻孔ID列表
            association_query = """
                SELECT drilling_point_id FROM profile_drilling_points 
                WHERE profile_id = ?
            """
            association_result = self.business_manager.db_manager.execute_query(
                association_query, (profile_id,)
            )
            
            if not association_result:
                return (0.0, 0.0, 0.0)
            
            # 提取钻孔ID列表
            drill_ids = []
            for row in association_result:
                # 处理字典类型的结果
                if isinstance(row, dict):
                    drill_id = row.get('drilling_point_id')
                # 处理元组类型的结果
                else:
                    drill_id = row[0] if row else None
                
                if drill_id is not None:
                    drill_ids.append(drill_id)
            
            if not drill_ids:
                return (0.0, 0.0, 0.0)
            
            # 查询钻孔的高程数据
            placeholders = ','.join(['?'] * len(drill_ids))
            drill_query = f"""
                SELECT elevation, final_depth FROM drilling_points 
                WHERE id IN ({placeholders})
            """
            drills = self.business_manager.db_manager.execute_query(drill_query, drill_ids)
            
            if not drills:
                return (0.0, 0.0, 0.0)
            
            # 计算孔口高程最大值和孔底高程最小值
            max_hole_elevation = -float('inf')  # 孔口高程最大值
            min_bottom_elevation = float('inf')  # 孔底高程最小值
            
            for drill in drills:
                # 处理字典类型的结果
                if isinstance(drill, dict):
                    elevation = float(drill.get('elevation', 0.0)) if drill.get('elevation') is not None else 0.0
                    final_depth = float(drill.get('final_depth', 0.0)) if drill.get('final_depth') is not None else 0.0
                # 处理元组类型的结果
                else:
                    elevation = float(drill[0]) if drill[0] is not None else 0.0
                    final_depth = float(drill[1]) if drill[1] is not None else 0.0
                
                # 计算孔底高程
                bottom_elevation = elevation - final_depth
                
                # 更新孔口高程最大值
                if elevation > max_hole_elevation:
                    max_hole_elevation = elevation
                
                # 更新孔底高程最小值
                if bottom_elevation < min_bottom_elevation:
                    min_bottom_elevation = bottom_elevation
            
            # 确保至少有一个有效值
            if max_hole_elevation == -float('inf'):
                max_hole_elevation = 0.0
            if min_bottom_elevation == float('inf'):
                min_bottom_elevation = 0.0
            
            # 计算剖面高度
            height_range = max_hole_elevation - min_bottom_elevation
            
            return (round(min_bottom_elevation, 2), round(max_hole_elevation, 2), round(height_range, 2))
        except Exception as e:
            logger.error(f"计算剖面线高度范围失败: {str(e)}")
            return (0.0, 0.0, 0.0)
    
    def calculate_suitable_frame_size(self, length, height_range):
        """
        根据比例尺计算适合的图框大小（单位：毫米）
        
        Args:
            length: 剖面线长度（米）
            height_range: 高度范围（米）
            
        Returns:
            tuple: (width, height) - 适合的图框大小（毫米）
        """
        try:
            # 获取当前比例尺
            horizontal_scale_text = self.horizontal_scale_combo.currentText()
            vertical_scale_text = self.vertical_scale_combo.currentText()
            
            # 解析比例尺字符串，如 "1 : 1000" → 1000
            try:
                horizontal_scale = float(horizontal_scale_text.split(':')[1].strip())
                vertical_scale = float(vertical_scale_text.split(':')[1].strip())
            except (IndexError, ValueError) as e:
                logger.error(f"解析比例尺字符串失败: {str(e)}")
                horizontal_scale = 1000
                vertical_scale = 200
            
            # 确保length和height_range是数值类型
            try:
                length = float(length)
                height_range = float(height_range)
            except (ValueError, TypeError) as e:
                logger.error(f"长度或高度范围转换为数值类型失败: {str(e)}")
                return (600.0, 400.0)
            
            # 确保比例尺是数值类型
            try:
                horizontal_scale = float(horizontal_scale)
                vertical_scale = float(vertical_scale)
            except (ValueError, TypeError) as e:
                logger.error(f"比例尺转换为数值类型失败: {str(e)}")
                return (600.0, 400.0)
            
            # 确保比例尺不为零
            if horizontal_scale <= 0 or vertical_scale <= 0:
                logger.error(f"比例尺值无效: 水平={horizontal_scale}, 垂直={vertical_scale}")
                return (600.0, 400.0)
            
            # 计算图框尺寸（米转换为毫米，考虑比例尺）
            # 公式：图上长度 = 实际长度 / 比例尺
            # 实际长度（米）转换为图上长度（毫米）：图上长度 = (实际长度 * 1000) / 比例尺
            width = (length * 1000) / horizontal_scale
            height = (height_range * 1000) / vertical_scale
            
            # 添加边距（20%）
            width *= 1.2
            height *= 1.2
            
            # 确保图框尺寸合理（至少A4纸280x190毫米，最大1200x800毫米）
            width = max(280, min(1200, round(width, 1)))
            height = max(190, min(800, round(height, 1)))
            
            return (width, height)
        except Exception as e:
            logger.error(f"计算适合图框大小失败: {str(e)}")
            return (600.0, 400.0)
    
    def load_profile_drills(self, profile_id):
        """
        加载剖面线关联的钻孔数据
        """
        try:
            # 清空表格
            self.drill_table.setRowCount(0)
            
            if not self.business_manager:
                logger.error("业务管理器未初始化")
                return
            
            if not hasattr(self.business_manager, 'db_manager'):
                logger.error("业务管理器缺少db_manager属性")
                return
            
            db_manager = self.business_manager.db_manager
            if not hasattr(db_manager, 'execute_query'):
                logger.error("db_manager缺少execute_query方法")
                return
            
            # 移除当前项目ID的检查，因为它对于加载剖面线关联的钻孔数据并不是必须的
            
            # 查询关联的钻孔ID列表（使用正确的表名profile_drilling_points）
            association_query = """
                SELECT drilling_point_id FROM profile_drilling_points 
                WHERE profile_id = ?
            """
            
            logger.info(f"执行关联查询: {association_query}，参数: {profile_id}")
            association_result = db_manager.execute_query(association_query, (profile_id,))
            
            logger.info(f"关联查询结果类型: {type(association_result)}, 结果: {association_result}")
            
            # 确保结果是列表类型
            if not isinstance(association_result, list):
                logger.warning(f"关联查询返回非列表类型: {type(association_result)}, 结果: {association_result}")
                return
            
            if not association_result:
                logger.info(f"剖面线{profile_id}未关联任何钻孔")
                return
            
            # 提取钻孔ID列表
            drill_ids = []
            for row in association_result:
                if isinstance(row, dict):
                    drill_ids.append(row.get('drilling_point_id'))
                elif isinstance(row, (list, tuple)):
                    drill_ids.append(row[0])
                else:
                    logger.warning(f"关联查询结果行类型错误: {type(row)}, 行数据: {row}")
            
            # 过滤掉None值
            drill_ids = [drill_id for drill_id in drill_ids if drill_id is not None]
            
            if not drill_ids:
                logger.info(f"未得到有效的钻孔ID列表")
                return
            
            logger.info(f"提取到的钻孔ID列表: {drill_ids}")
            
            # 查询钻孔数据
            placeholders = ','.join(['?'] * len(drill_ids))
            drill_query = f"""
                SELECT point_code, x_coordinate, y_coordinate, elevation, final_depth 
                FROM drilling_points 
                WHERE id IN ({placeholders})
                ORDER BY point_code
            """
            
            logger.info(f"执行钻孔查询: {drill_query}，参数: {drill_ids}")
            drills = db_manager.execute_query(drill_query, drill_ids)
            
            logger.info(f"钻孔查询结果类型: {type(drills)}, 结果: {drills}")
            
            # 确保结果是列表类型
            if not isinstance(drills, list):
                logger.warning(f"钻孔查询返回非列表类型: {type(drills)}, 结果: {drills}")
                return
            
            if not drills:
                logger.info(f"未找到ID在{drill_ids}中的钻孔数据")
                return
            
            # 填充表格
            self.drill_table.setRowCount(len(drills))
            for row, drill in enumerate(drills):
                try:
                    if isinstance(drill, dict):
                        drill_code = drill.get('point_code', '')
                        x_coord = drill.get('x_coordinate', '')
                        y_coord = drill.get('y_coordinate', '')
                        elevation = drill.get('elevation', '')
                        final_depth = drill.get('final_depth', '')
                    elif isinstance(drill, (list, tuple)):
                        drill_code = drill[0] if len(drill) > 0 else ''
                        x_coord = drill[1] if len(drill) > 1 else ''
                        y_coord = drill[2] if len(drill) > 2 else ''
                        elevation = drill[3] if len(drill) > 3 else ''
                        final_depth = drill[4] if len(drill) > 4 else ''
                    else:
                        logger.warning(f"钻孔数据类型错误: {type(drill)}, 数据: {drill}")
                        continue
                    
                    # 设置表格数据
                    self.drill_table.setItem(row, 0, QTableWidgetItem(str(drill_code)))
                    self.drill_table.setItem(row, 1, QTableWidgetItem(str(x_coord)))
                    self.drill_table.setItem(row, 2, QTableWidgetItem(str(y_coord)))
                    self.drill_table.setItem(row, 3, QTableWidgetItem(str(elevation)))
                    self.drill_table.setItem(row, 4, QTableWidgetItem(str(final_depth)))
                except Exception as e:
                    logger.error(f"填充表格行{row}失败: {str(e)}")
                    continue
            
            logger.info(f"成功加载了 {len(drills)} 个钻孔数据")
        except Exception as e:
            logger.error(f"加载剖面线关联的钻孔数据失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
    
    def generate_profile(self):
        """
        生成剖面图
        """
        try:
            logger.info("开始生成剖面图")
            
            # 获取选中的剖面线
            selected_items = self.profile_list.selectedItems()
            if not selected_items:
                logger.warning("生成剖面图失败：未选中剖面线")
                QMessageBox.warning(self, "警告", "请先选择剖面线")
                return False
            
            profile_id = selected_items[0].data(Qt.UserRole)
            logger.info(f"开始生成剖面线ID为{profile_id}的剖面图")
            
            # 调用draw_profile方法绘制剖面图
            self.draw_profile(profile_id)
            
            QMessageBox.information(self, "成功", f"已生成剖面线ID为 {profile_id} 的剖面图")
            
            # 发送信号
            self.profile_generated.emit({
                'profile_id': profile_id,
                'timestamp': datetime.now().isoformat()
            })
            
            logger.info("剖面图生成成功")
            return True
        except Exception as e:
            logger.error(f"生成剖面图失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
            QMessageBox.warning(self, "错误", f"生成剖面图失败: {str(e)}")
            return False
    
    def draw_profile(self, profile_id, length=None, min_elevation=None, max_elevation=None):
        """
        在绘图区绘制剖面图
        
        Args:
            profile_id: 剖面线ID
            length: 剖面线长度（米）
            min_elevation: 最低高程（米）
            max_elevation: 最高高程（米）
        """
        try:
            logger.info(f"开始绘制剖面线ID为{profile_id}的剖面图")
            
            # 如果没有提供参数，自动计算
            if length is None:
                length = self.calculate_profile_length(profile_id)
            if min_elevation is None or max_elevation is None:
                min_elevation, max_elevation, _ = self.calculate_profile_height_range(profile_id)
            
            # 清空绘图区
            self.graphics_scene.clear()
            
            # 获取当前比例尺
            horizontal_scale_text = self.horizontal_scale_combo.currentText()
            vertical_scale_text = self.vertical_scale_combo.currentText()
            
            # 解析比例尺字符串，如 "1 : 1000" → 1000
            try:
                horizontal_scale = float(horizontal_scale_text.split(':')[1].strip())
                vertical_scale = float(vertical_scale_text.split(':')[1].strip())
            except (IndexError, ValueError) as e:
                logger.error(f"解析比例尺字符串失败: {str(e)}")
                horizontal_scale = 1000
                vertical_scale = 200
            
            # 计算绘图区域大小
            scene_width = 1200
            scene_height = 900
            
            # 设置场景大小
            self.graphics_scene.setSceneRect(0, 0, scene_width, scene_height)
            
            # 边距
            margin = 120
            
            # 可用绘图区域
            draw_width = scene_width - 2 * margin
            draw_height = scene_height - 2 * margin
            
            # 确保length是数值类型
            try:
                length = float(length)
            except (ValueError, TypeError) as e:
                logger.error(f"长度转换为数值类型失败: {str(e)}")
                length = 1.0  # 最小长度
            
            # 确保max_elevation和min_elevation是数值类型
            try:
                max_elevation = float(max_elevation)
                min_elevation = float(min_elevation)
            except (ValueError, TypeError) as e:
                logger.error(f"高程转换为数值类型失败: {str(e)}")
                max_elevation = 10.0  # 默认最大高程
                min_elevation = 0.0   # 默认最小高程
            
            # 确保长度和高度范围不为零，避免除以零错误
            if length <= 0:
                length = 1.0  # 最小长度
            if max_elevation <= min_elevation:
                height_range = 1.0  # 最小高度范围
            else:
                height_range = max_elevation - min_elevation
            
            # 水平缩放比例：米 -> 像素
            h_scale = draw_width / length
            
            # 垂直缩放比例：米 -> 像素
            v_scale = draw_height / height_range
            
            # 1. 绘制图框
            frame_pen = QPen(QColor(0, 0, 0), 1)
            frame_rect = QRectF(margin, margin, draw_width, draw_height)
            self.graphics_scene.addRect(frame_rect, frame_pen)
            
            # 2. 添加标题
            title_font = QFont("SimHei", 16, QFont.Bold)
            title = "工程地质剖面图"
            title_item = self.graphics_scene.addText(title, title_font)
            title_rect = title_item.boundingRect()
            title_x = scene_width / 2 - title_rect.width() / 2
            title_y = margin / 2 - title_rect.height() / 2
            title_item.setPos(title_x, title_y)
            
            # 添加剖面编号
            profile_code = f"2 - 2'"
            code_font = QFont("SimHei", 14)
            code_item = self.graphics_scene.addText(profile_code, code_font)
            code_rect = code_item.boundingRect()
            code_item.setPos(scene_width / 2 - code_rect.width() / 2, title_y + title_rect.height() + 5)
            
            # 添加比例尺和日期
            info_font = QFont("SimHei", 10)
            scale_text = f"比例尺 1:{horizontal_scale}"
            scale_item = self.graphics_scene.addText(scale_text, info_font)
            scale_item.setPos(scene_width - margin - 100, title_y + title_rect.height() + 5)
            
            date_text = f"日期 {datetime.now().strftime('%Y-%m-%d')}"
            date_item = self.graphics_scene.addText(date_text, info_font)
            date_item.setPos(scene_width - margin - 100, title_y + title_rect.height() + 20)
            
            # 3. 绘制水平和垂直网格线
            axis_pen = QPen(QColor(0, 0, 0), 0.5, Qt.DashLine)
            
            # 计算高程刻度间隔
            elevation_interval = 5.0  # 5米间隔
            num_elevation_ticks = int((max_elevation - min_elevation) / elevation_interval) + 1
            
            # 绘制垂直网格线和高程刻度
            elevation_values = []
            for i in range(num_elevation_ticks):
                tick_elevation = min_elevation + elevation_interval * i
                elevation_values.append(tick_elevation)
                tick_y = margin + (max_elevation - tick_elevation) * v_scale
                
                # 绘制垂直网格线
                self.graphics_scene.addLine(
                    margin, tick_y, 
                    margin + draw_width, tick_y, 
                    axis_pen
                )
                
                # 绘制高程刻度标签
                tick_font = QFont("SimHei", 9)
                tick_text = self.graphics_scene.addText(f"{tick_elevation:.1f}", tick_font)
                tick_text.setPos(margin - 50, tick_y - 7)
                tick_text.setDefaultTextColor(QColor(0, 0, 0))
            
            # 4. 绘制钻孔
            # 获取钻孔数据
            drill_query = """
                SELECT dp.point_code, dp.x_coordinate, dp.y_coordinate, dp.elevation, dp.final_depth
                FROM drilling_points dp
                JOIN profile_drilling_points pdp ON dp.id = pdp.drilling_point_id
                WHERE pdp.profile_id = ?
                ORDER BY dp.x_coordinate
            """
            drills = self.business_manager.db_manager.execute_query(drill_query, (profile_id,))
            
            # 5. 绘制地层数据
            # 获取地层数据
            stratum_query = """
                SELECT dp.point_code, ds.stratum_name, ds.layer_name, ds.top_depth, ds.bottom_depth
                FROM drilling_strata ds
                JOIN drilling_points dp ON ds.drilling_point_id = dp.id
                JOIN profile_drilling_points pdp ON dp.id = pdp.drilling_point_id
                WHERE pdp.profile_id = ?
            """
            strata = self.business_manager.db_manager.execute_query(stratum_query, (profile_id,))
            
            # 6. 处理地层数据，构建钻孔和地层对象
            boreholes = []
            drill_positions = []
            drill_codes = []
            drill_elevations = []
            
            for drill in drills:
                drill_code = drill[0] if isinstance(drill, (list, tuple)) else drill.get('point_code')
                x_coord = drill[1] if isinstance(drill, (list, tuple)) else drill.get('x_coordinate')
                y_coord = drill[2] if isinstance(drill, (list, tuple)) else drill.get('y_coordinate')
                elevation = drill[3] if isinstance(drill, (list, tuple)) else drill.get('elevation')
                final_depth = drill[4] if isinstance(drill, (list, tuple)) else drill.get('final_depth')
                
                # 保存钻孔位置信息用于绘制水平网格线
                drill_positions.append(margin + x_coord * h_scale)
                drill_codes.append(drill_code)
                drill_elevations.append(elevation)
                
                # 获取该钻孔的地层数据
                drill_strata = [s for s in strata if (isinstance(s, (list, tuple)) and s[0] == drill_code) or (isinstance(s, dict) and s.get('point_code') == drill_code)]
                
                units = []
                for s in drill_strata:
                    stratum_name = s[1] if isinstance(s, (list, tuple)) else s.get('stratum_name')
                    layer_name = s[2] if isinstance(s, (list, tuple)) else s.get('layer_name')
                    depth_from = s[3] if isinstance(s, (list, tuple)) else s.get('top_depth')
                    depth_to = s[4] if isinstance(s, (list, tuple)) else s.get('bottom_depth')
                    
                    # 创建地层单元
                    unit_id = f"{stratum_name}-{layer_name}"
                    lithology = layer_name
                    is_main = True
                    is_lens = "透镜体" in layer_name
                    control_holes = [drill_code]
                    
                    unit = StratigraphicUnit(
                        unit_id=unit_id,
                        lithology=lithology,
                        top_depth=depth_from,
                        bottom_depth=depth_to,
                        is_main=is_main,
                        is_lens=is_lens,
                        control_holes=control_holes,
                        top_elevation=elevation - depth_from,
                        bottom_elevation=elevation - depth_to
                    )
                    units.append(unit)
                
                # 创建钻孔对象
                borehole = Borehole(
                    hole_id=drill_code,
                    x_coord=x_coord,
                    ground_elevation=elevation,
                    units=units,
                    final_depth=final_depth
                )
                boreholes.append(borehole)
            
            # 绘制水平网格线（钻孔位置）
            for drill_x in drill_positions:
                self.graphics_scene.addLine(
                    drill_x, margin, 
                    drill_x, margin + draw_height, 
                    axis_pen
                )
            
            # 绘制钻孔编号
            for i, (drill_x, drill_code, elevation) in enumerate(zip(drill_positions, drill_codes, drill_elevations)):
                # 绘制钻孔垂直线
                hole_pen = QPen(QColor(0, 0, 0), 1.5)
                hole_y1 = margin + (max_elevation - elevation) * v_scale
                hole_y2 = margin + (max_elevation - (elevation - drills[i][4])) * v_scale if isinstance(drills[i], (list, tuple)) else margin + (max_elevation - (elevation - drills[i].get('final_depth', 0))) * v_scale
                self.graphics_scene.addLine(drill_x, hole_y1, drill_x, hole_y2, hole_pen)
                
                # 绘制钻孔编号
                code_font = QFont("SimHei", 9)
                code_item = self.graphics_scene.addText(drill_code, code_font)
                code_item.setPos(drill_x - code_item.boundingRect().width()/2, hole_y1 - 20)
                code_item.setDefaultTextColor(QColor(0, 0, 0))
                
                # 绘制孔口高程
                elevation_font = QFont("SimHei", 8)
                elevation_item = self.graphics_scene.addText(f"{elevation:.2f}m", elevation_font)
                elevation_item.setPos(drill_x + 5, hole_y1 - 20)
                elevation_item.setDefaultTextColor(QColor(0, 0, 0))
            
            # 7. 预处理钻孔数据
            processed_boreholes = preprocess_boreholes(boreholes)
            
            # 8. 分类地层
            config = SectionConfig()
            unit_classification = classify_stratigraphic_units(processed_boreholes, config)
            
            # 9. 绘制地层连线
            # 首先绘制主要地层
            for unit in unit_classification["main"]:
                unit_dict = {unit.unit_id: [unit]}
                connect_missing_unit(
                    self.graphics_scene,
                    unit.unit_id,
                    unit_dict,
                    processed_boreholes,
                    config,
                    margin,
                    h_scale,
                    v_scale,
                    max_elevation
                )
            
            # 然后绘制透镜体
            for unit in unit_classification["lens"]:
                unit_dict = {unit.unit_id: [unit]}
                connect_lens_unit(
                    self.graphics_scene,
                    unit.unit_id,
                    unit_dict,
                    processed_boreholes,
                    config,
                    margin,
                    h_scale,
                    v_scale,
                    max_elevation
                )
            
            # 最后绘制夹层
            for unit in unit_classification["interlayer"]:
                unit_dict = {unit.unit_id: [unit]}
                connect_interlayers(
                    self.graphics_scene,
                    unit.unit_id,
                    unit_dict,
                    processed_boreholes,
                    config,
                    margin,
                    h_scale,
                    v_scale,
                    max_elevation
                )
            
            logger.info("剖面图绘制成功")
        except Exception as e:
            logger.error(f"绘制剖面图失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
            QMessageBox.warning(self, "错误", f"绘制剖面图失败: {str(e)}")
    
    def init_data(self):
        """
        初始化数据
        """
        try:
            logger.info("初始化剖面图模块数据")
            
            # 这里可以添加数据初始化逻辑
            
            logger.info("剖面图模块数据初始化完成")
        except Exception as e:
            logger.error(f"初始化数据失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
    
    def connect_signals(self):
        """
        连接信号槽
        """
        try:
            logger.info("连接剖面图模块信号槽")
            
            # 这里可以添加信号连接逻辑
            
            logger.info("剖面图模块信号槽连接完成")
        except Exception as e:
            logger.error(f"连接信号槽失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
    
    def export_profile(self):
        """
        导出剖面图
        
        Returns:
            bool: 是否导出成功
        """
        selected_items = self.profile_list.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "警告", "请先选择剖面线")
            return False
        
        selected_item = selected_items[0]
        profile_id = selected_item.data(Qt.UserRole)
        
        try:
            logger.info(f"导出剖面线ID为{profile_id}的剖面图")
            
            # 这里可以添加导出逻辑，例如保存为图片或PDF
            
            QMessageBox.information(self, "成功", f"剖面图导出成功")
            return True
        except Exception as e:
            logger.error(f"导出剖面图失败: {str(e)}")
            QMessageBox.critical(self, "错误", f"导出剖面图失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
            return False
    
    def generate_cad_profile(self):
        """
        在AutoCAD中生成剖面图
        
        Returns:
            bool: 是否生成成功
        """
        selected_items = self.profile_list.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "警告", "请先选择剖面线")
            return False
        
        selected_item = selected_items[0]
        profile_id = selected_item.data(Qt.UserRole)
        
        try:
            logger.info(f"开始生成剖面线ID为{profile_id}的CAD剖面图")
            
            # 尝试导入COM相关模块
            try:
                import win32com.client
                import pythoncom
                
                # 初始化COM
                pythoncom.CoInitialize()
                
                # 连接到AutoCAD
                logger.info("连接到AutoCAD")
                # 使用基本的Dispatch方法连接AutoCAD，这是最可靠的方法
                try:
                    # 首先尝试直接连接AutoCAD
                    acad = win32com.client.Dispatch("AutoCAD.Application")
                    logger.info("成功连接到AutoCAD实例")
                except Exception as e:
                    logger.error(f"无法连接到AutoCAD: {str(e)}")
                    raise Exception(f"无法连接到AutoCAD: {str(e)}")
                
                # 确保AutoCAD可见（添加异常处理，某些版本中Visible属性可能是只读的）
                try:
                    acad.Visible = True
                    logger.info("成功设置AutoCAD可见")
                except Exception as e:
                    logger.info(f"无法设置AutoCAD可见，程序将继续执行: {str(e)}")
                
                # 获取当前文档
                try:
                    doc = acad.ActiveDocument
                    if not doc:
                        # 如果没有活动文档，创建一个新文档
                        doc = acad.Documents.Add()
                        logger.info("创建了新的AutoCAD文档")
                except Exception as e:
                    logger.error(f"无法获取或创建AutoCAD文档: {str(e)}")
                    raise Exception(f"无法获取或创建AutoCAD文档: {str(e)}")
                
                # 在连接CAD后，将数据库中所有PAT文件的填充比例改为0.2
                logger.info("开始更新数据库中所有PAT文件的填充比例为0.2")
                try:
                    # 更新数据库中所有PAT文件的填充比例
                    update_query = """
                        UPDATE layer_classification 
                        SET pattern_scale = 0.2 
                        WHERE pattern_file IS NOT NULL AND pattern_file != ''
                    """
                    self.business_manager.db_manager.execute_query(update_query)
                    logger.info("成功更新数据库中所有PAT文件的填充比例为0.2")
                except Exception as e:
                    logger.error(f"更新PAT文件填充比例失败: {str(e)}")
                    # 这里不抛出异常，只记录日志，继续执行后续操作
                
                # 在连接CAD后，将数据库中所有PAT文件的目录添加到AutoCAD支持路径并加载PAT文件
                logger.info("开始将PAT文件目录添加到AutoCAD支持路径并加载PAT文件")
                try:
                    # 查询数据库中所有PAT文件
                    query = """
                        SELECT DISTINCT pattern_file 
                        FROM layer_classification 
                        WHERE pattern_file IS NOT NULL AND pattern_file != ''
                    """
                    pat_files = self.business_manager.db_manager.execute_query(query)
                    
                    # 已添加的支持路径集合，避免重复添加
                    added_support_paths = set()
                    
                    # 提取PAT文件中的填充图案名称
                    def extract_pattern_name(pattern_file):
                        """
                        从PAT文件中提取填充图案名称
                        """
                        try:
                            # 尝试使用多种编码读取文件
                            encodings = ['gbk', 'utf-8', 'gb2312', 'ansi']
                            first_line = None
                            
                            for encoding in encodings:
                                try:
                                    with open(pattern_file, 'r', encoding=encoding) as f:
                                        first_line = f.readline().strip()
                                    break
                                except UnicodeDecodeError:
                                    continue
                            
                            if first_line and first_line.startswith('*'):
                                # 解析第一行：*填充花纹名称，中文名称
                                pattern_info = first_line[1:]  # 去掉*号
                                if ',' in pattern_info:
                                    # 只取逗号前的部分作为填充样式名称
                                    pattern_name = pattern_info.split(',')[0].strip()
                                else:
                                    # 如果没有逗号，使用整个内容
                                    pattern_name = pattern_info.strip()
                            else:
                                # 如果第一行不是预期格式，使用文件名作为填充样式名称
                                pattern_name = os.path.splitext(os.path.basename(pattern_file))[0]
                            
                            return pattern_name
                        except Exception as e:
                            logger.warning(f"读取PAT文件 {pattern_file} 第一行失败，使用文件名作为填充名称: {str(e)}")
                            return os.path.splitext(os.path.basename(pattern_file))[0]
                    
                    for pat_info in pat_files:
                        pattern_file = pat_info['pattern_file']
                        
                        # 检查PAT文件是否存在
                        if os.path.exists(pattern_file):
                            # 提取PAT文件目录
                            pat_dir = os.path.dirname(pattern_file)
                            
                            # 将PAT目录添加到AutoCAD支持路径
                            if pat_dir not in added_support_paths:
                                try:
                                    # 获取当前支持路径
                                    current_support_path = acad.Preferences.Files.SupportPath
                                    # 检查目录是否已在支持路径中
                                    if pat_dir not in current_support_path:
                                        # 添加目录到支持路径
                                        acad.Preferences.Files.SupportPath += f";{pat_dir}"
                                        added_support_paths.add(pat_dir)
                                        logger.info(f"已将PAT目录添加到AutoCAD支持路径: {pat_dir}")
                                    else:
                                        logger.info(f"PAT目录已在AutoCAD支持路径中: {pat_dir}")
                                        added_support_paths.add(pat_dir)
                                except Exception as e:
                                    logger.warning(f"无法添加PAT目录到AutoCAD支持路径: {str(e)}")
                            
                            # 提取填充图案名称
                            pattern_name = extract_pattern_name(pattern_file)
                            
                            # 加载PAT文件到AutoCAD
                            try:
                                # 直接尝试加载填充样式文件
                                # 如果样式已存在，LoadHatchPatternFile会自动跳过
                                doc.LoadHatchPatternFile(pattern_name, pattern_file)
                                logger.info(f"成功加载PAT文件到AutoCAD: {pattern_file} -> {pattern_name}")
                            except Exception as e:
                                logger.warning(f"加载PAT文件到AutoCAD失败: {pattern_file}, 错误: {str(e)}")
                        else:
                            logger.warning(f"PAT文件不存在: {pattern_file}")
                    
                    logger.info("完成将PAT文件目录添加到AutoCAD支持路径并加载PAT文件")
                except Exception as e:
                    logger.error(f"处理PAT文件目录时失败: {str(e)}")
                    # 这里不抛出异常，只记录日志，继续执行后续操作
                
                model = doc.ModelSpace
                
                # 获取剖面线数据
                profile_data = self.get_profile_data(profile_id)
                if not profile_data:
                    QMessageBox.warning(self, "警告", "获取剖面线数据失败")
                    return False
                
                # 调用draw_profile_directly方法绘制剖面图
                result = self.draw_profile_directly(doc, model, profile_data)
                if result:
                    QMessageBox.information(self, "成功", "CAD剖面图生成成功")
                    return True
                else:
                    QMessageBox.warning(self, "警告", "CAD剖面图生成失败")
                    return False
                
            except ImportError as com_e:
                logger.error(f"无法导入COM相关模块: {str(com_e)}")
                QMessageBox.warning(self, "错误", "无法导入COM相关模块，可能未安装pywin32")
                return False
            except Exception as cad_e:
                logger.error(f"AutoCAD操作失败: {str(cad_e)}")
                import traceback
                logger.error(f"AutoCAD操作错误堆栈: {traceback.format_exc()}")
                QMessageBox.warning(self, "错误", f"AutoCAD操作失败: {str(cad_e)}")
                return False
            finally:
                # 释放COM资源
                pythoncom.CoUninitialize()
        
        except Exception as e:
            logger.error(f"生成CAD剖面图失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
            QMessageBox.critical(self, "错误", f"生成CAD剖面图失败: {str(e)}")
            return False
    
    def get_profile_data(self, profile_id):
        """
        获取剖面线数据
        
        Args:
            profile_id: 剖面线ID
            
        Returns:
            dict: 剖面线数据
        """
        try:
            logger.info(f"获取剖面线ID为{profile_id}的数据")
            
            if not self.business_manager or not hasattr(self.business_manager, 'db_manager'):
                logger.error("业务管理器或db_manager未初始化")
                return None
            
            # 查询剖面线基本信息
            profile_query = """
                SELECT profile_name, direction, horizontal_scale, vertical_scale 
                FROM profile_lines 
                WHERE id = ?
            """
            profile_result = self.business_manager.db_manager.execute_query(profile_query, (profile_id,))
            
            if not profile_result:
                logger.warning(f"未找到剖面线ID为{profile_id}的基本信息")
                return None
            
            profile_info = profile_result[0]
            
            # 查询关联的钻孔ID列表
            association_query = """
                SELECT drilling_point_id FROM profile_drilling_points 
                WHERE profile_id = ?
            """
            association_result = self.business_manager.db_manager.execute_query(association_query, (profile_id,))
            
            if not association_result:
                logger.warning(f"剖面线ID为{profile_id}未关联任何钻孔")
                return None
            
            # 提取钻孔ID列表
            drill_ids = []
            for row in association_result:
                if isinstance(row, (list, tuple)):
                    drill_ids.append(row[0])
                elif isinstance(row, dict):
                    drill_ids.append(row.get('drilling_point_id'))
            
            if not drill_ids:
                logger.warning(f"未提取到有效的钻孔ID列表")
                return None
            
            # 查询钻孔数据
            placeholders = ','.join(['?'] * len(drill_ids))
            drill_query = f"""
                SELECT id, point_code, elevation, final_depth, x_coordinate, y_coordinate 
                FROM drilling_points 
                WHERE id IN ({placeholders})
            """
            drills = self.business_manager.db_manager.execute_query(drill_query, drill_ids)
            
            # 查询地层数据
            stratum_query = f"""
                SELECT dp.id as drill_id, ds.stratum_name, ds.layer_name, ds.top_depth, ds.bottom_depth 
                FROM drilling_strata ds 
                JOIN drilling_points dp ON ds.drilling_point_id = dp.id 
                WHERE dp.id IN ({placeholders})
            """
            strata = self.business_manager.db_manager.execute_query(stratum_query, drill_ids)
            
            # 组织数据
            profile_data = {
                'profile_id': profile_id,
                'profile_info': profile_info,
                'drills': drills,
                'strata': strata
            }
            
            return profile_data
        except Exception as e:
            logger.error(f"获取剖面线数据失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
            return None
    
    def draw_profile_directly(self, doc, model, profile_data):
        """
        直接使用AutoCAD COM API绘制剖面图，根据模板规范
        
        Args:
            doc: AutoCAD文档对象
            model: AutoCAD模型空间对象
            profile_data: 剖面线数据
        """
        import win32com.client
        import pythoncom
        import math
        import sqlite3
        import os
        
        logger.info("开始执行draw_profile_directly函数")
        
        # 检查model对象是否有效
        if not model:
            logger.error("draw_profile_directly: model对象为None，无法绘制剖面图")
            return False
        
        # 检查doc对象是否有效
        if not doc:
            logger.error("draw_profile_directly: doc对象为None，无法绘制剖面图")
            return False
        
        logger.info("开始创建字体样式和图层")
        
        # 添加图层检查和创建函数
        def ensure_layer_exists(doc, layer_name, color=7):
            """
            创建图层，如果图层已存在则忽略
            
            Args:
                doc: AutoCAD文档对象
                layer_name: 图层名称
                color: 图层颜色（默认7为白色）
            """
            try:
                # 获取图层集合
                layers = doc.Layers
                
                # 检查图层是否存在
                layer_exists = False
                try:
                    layer = layers.Item(layer_name)
                    layer_exists = True
                except Exception:
                    layer_exists = False
                
                if not layer_exists:
                    # 创建新图层
                    layer = layers.Add(layer_name)
                    layer.Color = color
                    logger.info(f"成功创建图层: {layer_name}")
                    return True
                else:
                    # 图层已存在，设置颜色
                    layer = layers.Item(layer_name)
                    layer.Color = color
                    logger.info(f"图层{layer_name}已存在，设置颜色成功")
                    return True
            except Exception as e:
                logger.error(f"处理图层{layer_name}失败: {str(e)}")
                return False
        
        # 创建所有需要的图层
        required_layers = [
            ("Geotech_ZuanKong", 1),       # 钻孔图层，红色
            ("Geotech_WenZi", 7),          # 文字图层，白色
            ("Geotech_PouMian", 3),        # 地层图层，绿色
            ("Geotech_ZhuZhiBiaoChi", 5),  # 立柱标尺图层，蓝色
            ("Geotech_TianChong", 6),      # 填充图层，洋红色
            ("Geotech_TuKuang", 1),       # 图框图层，红色
            ("Geotech_BeiJiaoZhiShi", 2),  # 北角指示图层，黄色
            ("Geotech_BianJieXian", 7),    # 边界线图层，白色
            ("Geotech_DiMianXian", 1),      # 地面线图层，红色
            ("Geotech_PouMianBiaoZhuLan", 7),  # 剖面图标注栏图层，白色
            ("Geotech_Temporary", 7)        # 临时图层，白色，用于绘制临时元素
        ]
        
        logger.info(f"开始创建图层，共{len(required_layers)}个图层")
        for layer_name, color in required_layers:
            ensure_layer_exists(doc, layer_name, color)
        
        # 确保临时图层可见，绘制完成后关闭
        temp_layer = doc.Layers.Item("Geotech_Temporary")
        temp_layer.On = True
        
        # 创建仿宋文字样式
        def create_song_font_style(doc):
            try:
                text_styles = doc.TextStyles
                # 检查仿宋样式是否存在
                style_exists = False
                try:
                    style = text_styles.Item("仿宋")
                    style_exists = True
                except Exception:
                    style_exists = False
                
                if not style_exists:
                    # 创建新的文字样式
                    style = text_styles.Add("仿宋")
                    style.FontName = "仿宋"
                    style.Height = 0.0
                    logger.info("成功创建仿宋文字样式")
                else:
                    logger.info("仿宋文字样式已存在")
                return True
            except Exception as e:
                logger.error(f"创建仿宋文字样式失败: {str(e)}")
                return False
        
        # 创建仿宋文字样式
        logger.info("开始创建仿宋文字样式")
        create_song_font_style(doc)
        
        # 设置当前文字样式为仿宋
        logger.info("开始设置当前文字样式为仿宋")
        original_text_style = doc.ActiveTextStyle
        doc.ActiveTextStyle = doc.TextStyles.Item("仿宋")
        
        logger.info("字体样式和图层创建完成")
        
        # 1. 数据库读取，建立地层名称→填充参数映射
        def get_layer_hatch_mapping(db_path: str) -> dict:
            """
            从geot.db读取layer_classification表，返回映射字典：
            key=地层名称, value={pattern_file: 填充文件路径, scale: 比例, angle: 角度}
            """
            try:
                # 创建数据库管理器实例
                db_manager = DatabaseManager(db_path)
                
                # 连接数据库
                if db_manager.connect():
                    # 查询表数据
                    query_sql = """
                        SELECT layer_name, pattern_file, pattern_scale, pattern_angle
                        FROM layer_classification
                        WHERE pattern_file IS NOT NULL AND pattern_file != ''
                    """
                    results = db_manager.execute_query(query_sql)
                    
                    # 构建映射字典
                    hatch_mapping = {}
                    for row in results:
                        layer_name = row['layer_name']
                        pattern_file = row['pattern_file']
                        # 处理默认值
                        scale = row['pattern_scale'] if row['pattern_scale'] is not None else 0.2
                        angle = row['pattern_angle'] if row['pattern_angle'] is not None else 0.0
                        
                        # 校验填充文件是否存在
                        if pattern_file and os.path.exists(pattern_file):
                            hatch_mapping[layer_name] = {
                                "pattern_file": pattern_file,
                                "scale": scale,
                                "angle": angle
                            }
                    
                    # 断开数据库连接
                    db_manager.disconnect()
                    return hatch_mapping
                else:
                    logger.error("数据库连接失败")
                    return {}
            except Exception as e:
                logger.error(f"数据库读取失败：{str(e)}")
                return {}
        
        # 调用get_layer_hatch_mapping函数，获取地层名称到填充参数的映射
        # 获取数据库路径
        db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "data", "geot.db")
        hatch_mapping = get_layer_hatch_mapping(db_path)
        logger.info(f"获取到 {len(hatch_mapping)} 个地层填充映射")
        
        # 确保PAT文件已加载到AutoCAD
        # 提取所有需要的PAT文件
        required_pat_files = set()
        for mapping in hatch_mapping.values():
            pattern_file = mapping['pattern_file']
            if os.path.exists(pattern_file):
                required_pat_files.add(pattern_file)
        
        # 提取PAT文件中的填充图案名称
        def extract_pattern_name(pattern_file):
            """
            从PAT文件中提取填充图案名称
            """
            try:
                # 尝试使用多种编码读取文件
                encodings = ['gbk', 'utf-8', 'gb2312', 'ansi']
                first_line = None
                
                for encoding in encodings:
                    try:
                        with open(pattern_file, 'r', encoding=encoding) as f:
                            first_line = f.readline().strip()
                        break
                    except UnicodeDecodeError:
                        continue
                
                if first_line and first_line.startswith('*'):
                    # 解析第一行：*填充花纹名称，中文名称
                    pattern_info = first_line[1:]  # 去掉*号
                    if ',' in pattern_info:
                        # 只取逗号前的部分作为填充样式名称
                        pattern_name = pattern_info.split(',')[0].strip()
                    else:
                        # 如果没有逗号，使用整个内容
                        pattern_name = pattern_info.strip()
                else:
                    # 如果第一行不是预期格式，使用文件名作为填充样式名称
                    pattern_name = os.path.splitext(os.path.basename(pattern_file))[0]
                
                return pattern_name
            except Exception as e:
                logger.warning(f"读取PAT文件 {pattern_file} 第一行失败，使用文件名作为填充名称: {str(e)}")
                return os.path.splitext(os.path.basename(pattern_file))[0]
        
        # 创建PAT文件映射：pattern_file -> pattern_name，类似于import_pat_to_cad.py中的pat_mapping
        pat_mapping = {}
        
        # 加载所有需要的PAT文件并创建映射
        for pattern_file in required_pat_files:
            try:
                pattern_name = extract_pattern_name(pattern_file)
                # 保存映射关系
                pat_mapping[pattern_file] = pattern_name
                # 尝试加载PAT文件
                doc.LoadHatchPatternFile(pattern_name, pattern_file)
                logger.info(f"已加载PAT文件: {pattern_file} -> {pattern_name}")
            except Exception as e:
                logger.warning(f"加载PAT文件失败: {pattern_file}, 错误: {str(e)}")
                # 这里不抛出异常，只记录日志，继续执行后续操作
        
        logger.info(f"创建了 {len(pat_mapping)} 个PAT文件映射")
        
        # 2. 获取闭合区域填充边界
        def get_stratum_boundary_points(current_stratum, next_stratum, current_drill, next_drill):
            """
            获取地层闭合区域的边界点
            
            Args:
                current_stratum: 当前钻孔的地层数据
                next_stratum: 下一个钻孔的地层数据
                current_drill: 当前钻孔数据
                next_drill: 下一个钻孔数据
                
            Returns:
                list: 闭合区域的边界点列表
            """
            boundary_points = []
            
            # 当前钻孔的地层顶部和底部点
            current_top_pt = (current_drill['x'], current_stratum['top_y'])
            current_bottom_pt = (current_drill['x'], current_stratum['bottom_y'])
            
            # 下一个钻孔的地层顶部和底部点
            next_top_pt = (next_drill['x'], next_stratum['top_y'])
            next_bottom_pt = (next_drill['x'], next_stratum['bottom_y'])
            
            # 构建闭合区域
            boundary_points.extend([
                current_top_pt,
                next_top_pt,
                next_bottom_pt,
                current_bottom_pt,
                current_top_pt  # 闭合
            ])
            
            return boundary_points
        
        # 3. 应用花纹填充
        def apply_hatch_to_stratum(doc, model, stratum_name, boundary_points, hatch_params):
            """
            为地层闭合区域应用花纹填充
            
            Args:
                doc: AutoCAD文档对象
                model: AutoCAD模型空间对象
                stratum_name: 地层名称
                boundary_points: 闭合区域的边界点列表
                hatch_params: 填充参数
                
            Returns:
                bool: 是否填充成功
            """
            try:
                pattern_file = hatch_params["pattern_file"]
                # 使用hatch_params中的scale值，默认1.0（根据需求修改为1）
                scale = hatch_params["scale"] if hatch_params["scale"] is not None else 1.0
                angle = hatch_params["angle"] if hatch_params["angle"] is not None else 0.0
                
                # 解析.pat文件第一行，提取填充花纹名称
                pattern_name = os.path.splitext(os.path.basename(pattern_file))[0]
                try:
                    # 读取.pat文件第一行，获取填充花纹名称
                    # 尝试使用多种编码读取文件，确保能正确处理中文名称
                    encodings = ['gbk', 'utf-8', 'gb2312', 'ansi']
                    first_line = None
                    
                    for encoding in encodings:
                        try:
                            with open(pattern_file, 'r', encoding=encoding) as f:
                                first_line = f.readline().strip()
                            break
                        except UnicodeDecodeError:
                            continue
                    
                    if first_line and first_line.startswith('*'):
                        # 解析第一行：*填充花纹名称，中文名称
                        # 提取*后面的内容，然后分割出填充花纹名称（英文）
                        # 例如：*ANSI31, 交叉线
                        # 提取出：ANSI31
                        pattern_info = first_line[1:]  # 去掉*号
                        if ',' in pattern_info:
                            # 只取逗号前的部分作为填充样式名称
                            pattern_name = pattern_info.split(',')[0].strip()
                        else:
                            # 如果没有逗号，使用整个内容
                            pattern_name = pattern_info.strip()
                    logger.info(f"解析PAT文件 {pattern_file} 得到填充图案名称: {pattern_name}")
                except Exception as e:
                    logger.warning(f"读取.pat文件第一行失败，使用文件名作为填充名称: {str(e)}")
                
                # 确保PAT文件已加载到AutoCAD
                try:
                    doc.LoadHatchPatternFile(pattern_name, pattern_file)
                    logger.info(f"成功加载PAT文件到AutoCAD: {pattern_file} -> {pattern_name}")
                except Exception as e:
                    logger.warning(f"加载PAT文件到AutoCAD失败: {pattern_file}, 错误: {str(e)}")
                    # 不抛出异常，继续尝试创建填充，AutoCAD可能已经从支持路径中找到该图案
                
                # 创建多段线作为填充边界
                # 转换边界点为VT_ARRAY | VT_R8类型
                vertices = []
                for pt in boundary_points:
                    vertices.extend([pt[0], pt[1], 0.0])
                
                polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, vertices)
                polyline = model.AddPolyline(polyline_vertices)
                polyline.Layer = "Geotech_Temporary"  # 将临时多段线放入临时图层
                
                # 使用正确的填充创建方法，确保填充可见
                hatch_success = False
                
                # 方法1：创建关联填充，直接传递多段线对象
                try:
                    hatch = model.AddHatch(0, pattern_name, True)
                    hatch.Layer = "Geotech_TianChong"  # 使用填充图层
                    hatch.PatternScale = scale
                    hatch.PatternAngle = angle
                    
                    # 使用AppendOuterLoop方法添加边界
                    hatch.AppendOuterLoop(polyline)
                    
                    # 评估填充，生成可见的填充图案
                    hatch.Evaluate()
                    
                    logger.info(f"成功为地层[{stratum_name}]创建关联填充图案: {pattern_name}")
                    hatch_success = True
                except Exception as e1:
                    logger.warning(f"填充方式1失败，尝试方式2: {str(e1)}")
                    
                    # 方法2：使用非关联填充
                    try:
                        hatch = model.AddHatch(0, pattern_name, False)
                        hatch.Layer = "Geotech_TianChong"
                        hatch.PatternScale = scale
                        hatch.PatternAngle = angle
                        hatch.AppendOuterLoop(polyline)
                        hatch.Evaluate()
                        logger.info(f"使用非关联填充成功为地层[{stratum_name}]创建填充图案")
                        hatch_success = True
                    except Exception as e2:
                        logger.warning(f"填充方式2失败，尝试方式3: {str(e2)}")
                        
                        # 方法3：使用VARIANT包装的对象数组
                        try:
                            variant_array = win32com.client.VARIANT(
                                pythoncom.VT_ARRAY | pythoncom.VT_DISPATCH, 
                                [polyline]
                            )
                            hatch = model.AddHatch(0, pattern_name, True)
                            hatch.Layer = "Geotech_TianChong"
                            hatch.PatternScale = scale
                            hatch.PatternAngle = angle
                            hatch.AppendOuterLoop(variant_array)
                            hatch.Evaluate()
                            logger.info(f"使用VARIANT数组成功为地层[{stratum_name}]创建填充图案")
                            hatch_success = True
                        except Exception as e3:
                            logger.warning(f"填充方式3失败，尝试方式4: {str(e3)}")
                            
                            # 方法4：使用内置填充图案作为回退
                            try:
                                hatch = model.AddHatch(0, "ANSI31", False)
                                hatch.PatternScale = 1.0  # 根据需求修改为1
                                hatch.PatternAngle = angle
                                hatch.Layer = "Geotech_TianChong"  # 填充图层
                                hatch.AppendOuterLoop(polyline)
                                hatch.Evaluate()
                                logger.info(f"使用内置填充图案ANSI31成功为地层[{stratum_name}]创建填充图案")
                                hatch_success = True
                            except Exception as e4:
                                logger.error(f"所有填充方式都失败：{str(e4)}")
                                # 保留边界多段线，不删除
                                polyline.Layer = "Geotech_Temporary"  # 将失败的填充边界放入临时图层
                                return False
                
                if hatch_success:
                    # 删除临时多段线
                    try:
                        polyline.Delete()
                    except Exception as del_e:
                        logger.warning(f"删除临时多段线失败：{str(del_e)}")
                
                return hatch_success
            except Exception as e:
                logger.error(f"地层[{stratum_name}]填充失败：{str(e)}")
                import traceback
                logger.error(f"填充错误堆栈：{traceback.format_exc()}")
                return False
        
        # 设置CAD图层和文字样式
        logger.info("开始设置CAD图层和文字样式...")
        
        # 图层映射
        layer_map = {
            'frame': 'Geotech_TuKuang',           # 图框
            'profile': 'Geotech_PouMian',         # 剖面主体
            'drill_hole': 'Geotech_ZuanKong',     # 钻孔
            'stratum': 'Geotech_PouMian',         # 地层
            'ruler': 'Geotech_ZhuZhiBiaoChi',     # 立柱标尺
            'text': 'Geotech_WenZi',              # 文字
            'hatch': 'Geotech_TianChong',         # 填充
            'north_arrow': 'Geotech_BeiJiaoZhiShi',# 北角指示
            'boundary': 'Geotech_BianJieXian',     # 边界线
            'ground_line': 'Geotech_DiMianXian'    # 地面线
        }
        
        # 文字样式映射
        text_style_map = {
            'title': '标题',                       # 标题
            'profile_code': '标题',                 # 剖面编号
            'drill_code': '孔口标注',              # 钻孔编号
            'elevation': '孔口标注',              # 高程标注
            'legend': '图例',                     # 说明文字
            'note': '标注栏-第一列',              # 备注
            'depth': '层底深度',                  # 层底深度
            'stratum': '土层名称',                 # 地层编号+名称
            'scale': '标注栏-第一列'              # 比例尺标注
        }
        
        # 水平偏移量，用于文本定位
        horizontal_offset = 0.01  # 1cm偏移量
        
        # 转换单位（1cm=0.01米）
        def cm_to_m(cm):
            return cm / 100
        
        def m_to_cm(m):
            return m * 100
        
        # 设置当前图层和文字样式的辅助函数
        def set_layer_and_style(entity, layer_name, text_style=None, text_height=0.01):
            """
            设置实体的图层和文字样式
            
            Args:
                entity: AutoCAD实体对象
                layer_name: 图层名称
                text_style: 文字样式名称（仅对文字对象有效）
                text_height: 文字高度（米）
            """
            if entity:
                # 设置图层
                try:
                    entity.Layer = layer_name
                except Exception as e:
                    logger.warning(f"设置实体图层为 {layer_name} 失败: {str(e)}")
                
                # 设置文字样式（仅对文字对象有效）
                if text_style and hasattr(entity, 'StyleName'):
                    try:
                        entity.StyleName = text_style
                    except Exception as e:
                        logger.warning(f"设置文字样式为 {text_style} 失败: {str(e)}")
                
                # 应用用户设置的文字样式属性
                if text_style and hasattr(entity, 'StyleName'):
                    # 从文字样式设置中获取当前样式的设置
                    style_settings = self.text_styles_settings.get(text_style, {})
                    
                    # 设置文字高度
                    if hasattr(entity, 'Height'):
                        try:
                            # 使用用户设置的高度，否则使用默认text_height
                            height = style_settings.get("Height", text_height)
                            entity.Height = height
                        except Exception as e:
                            logger.warning(f"设置文字高度失败: {str(e)}")
                    
                    # 设置文字宽度比例
                    if hasattr(entity, 'WidthScale'):
                        try:
                            width_scale = style_settings.get("WidthScale")
                            if width_scale is not None:
                                entity.WidthScale = width_scale
                        except Exception as e:
                            logger.warning(f"设置文字宽度比例失败: {str(e)}")
                    
                    # 设置文字倾斜角度
                    if hasattr(entity, 'ObliqueAngle'):
                        try:
                            oblique_angle = style_settings.get("ObliqueAngle")
                            if oblique_angle is not None:
                                entity.ObliqueAngle = oblique_angle
                        except Exception as e:
                            logger.warning(f"设置文字倾斜角度失败: {str(e)}")
                    
                    # 设置文字颜色
                    if hasattr(entity, 'Color'):
                        try:
                            color = style_settings.get("Color")
                            if color is not None:
                                entity.Color = color
                        except Exception as e:
                            logger.warning(f"设置文字颜色失败: {str(e)}")
        
        # 获取剖面数据
        profile_info = profile_data.get('profile_info', {})
        drills = profile_data.get('drills', [])
        strata = profile_data.get('strata', [])
        
        if not drills:
            # 当没有钻孔点时，显示提示信息
            try:
                text_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [10, 200, 0])
                text = model.AddText("没有找到钻孔点数据", text_pt, 8)  # 字体大小8毫米
                text.Alignment = 0  # 取消对齐，按坐标标注
    
            except Exception as e:
                logger.error(f"绘制无钻孔点提示信息失败: {str(e)}")
            return False
        
        # 1. 计算高程范围
        # 获取所有钻孔的孔口高程
        all_elevations = []
        for drill in drills:
            if isinstance(drill, (list, tuple)):
                all_elevations.append(drill[4])  # elevation
            else:
                all_elevations.append(drill.get('elevation', 0.0))
        
        # 获取所有地层的底部高程
        all_strata_bottoms = []
        for stratum in strata:
            if isinstance(stratum, (list, tuple)):
                depth_from = stratum[3]  # depth_from
                depth_to = stratum[4]    # depth_to
                drill_id = stratum[0]    # drill_id
                # 查找对应的钻孔高程
                drill = next((d for d in drills if (isinstance(d, (list, tuple)) and d[0] == drill_id) or (isinstance(d, dict) and d.get('id') == drill_id)), None)
                if drill:
                    elevation = drill[4] if isinstance(drill, (list, tuple)) else drill.get('elevation', 0.0)
                    all_strata_bottoms.append(elevation - depth_to)
            else:
                depth_to = stratum.get('depth_to', 0.0)
                drill_id = stratum.get('drill_id', 0)
                drill = next((d for d in drills if (isinstance(d, (list, tuple)) and d[0] == drill_id) or (isinstance(d, dict) and d.get('id') == drill_id)), None)
                if drill:
                    elevation = drill[4] if isinstance(drill, (list, tuple)) else drill.get('elevation', 0.0)
                    all_strata_bottoms.append(elevation - depth_to)
        
        if not all_elevations or not all_strata_bottoms:
            logger.error("无法计算高程范围，缺少必要数据")
            return False
        
        # 计算最大和最小高程
        max_elevation = max(all_elevations) + 5.0  # 最大高程加5米
        min_elevation = min(all_strata_bottoms) - 5.0  # 最小高程减5米
        elevation_range = max_elevation - min_elevation
        
        # 2. 比例尺设置
        # 从profile_data获取比例尺，否则使用默认值
        horizontal_scale = profile_info.get('horizontal_scale', 500.0)  # 1:500
        vertical_scale = profile_info.get('vertical_scale', 100.0)  # 1:100
        
        # 解析比例尺，如果是字符串格式（如"1:500"或"1 : 500"）
        def parse_scale(scale_value):
            if isinstance(scale_value, str):
                # 处理各种格式："1:500", "1 : 500", "500"
                scale_value = scale_value.strip()
                if ':' in scale_value:
                    # 从"1:500"或"1 : 500"中提取数值
                    scale_value = scale_value.split(':')[1].strip()
                return float(scale_value)
            return float(scale_value)
        
        # 确保比例尺是数值类型，避免字符串除法错误
        try:
            horizontal_scale = parse_scale(horizontal_scale)
            vertical_scale = parse_scale(vertical_scale)
        except (ValueError, TypeError) as e:
            logger.error(f"比例尺转换为数值类型失败: {str(e)}")
            # 使用默认值
            horizontal_scale = 500.0
            vertical_scale = 100.0
        
        logger.info(f"使用的比例尺：水平={horizontal_scale}，垂直={vertical_scale}")
        
        # 根据比例尺计算比例尺因子
        # 公式：CAD单位 = 实际长度（米） * 比例尺因子
        # 对于1:200比例尺，实际1米 = CAD中5个单位
        # 比例尺因子 = 1000 / 比例尺 （因为1米=1000毫米，比例尺是毫米:毫米）
        horizontal_scale_factor = 1000.0 / horizontal_scale  # 单位/米
        vertical_scale_factor = 1000.0 / vertical_scale  # 单位/米
        
        logger.info(f"使用的比例尺因子：水平={horizontal_scale_factor} 单位/米，垂直={vertical_scale_factor} 单位/米")
        
        # 3. 计算钻孔位置
        drill_positions = []  # 存储钻孔位置和数据
        all_strata_lines = []  # 存储所有地层线数据
        
        # 设置绘图参数（米），根据水平比例尺调整
        # 基础边距（cm）
        base_left_margin = 3.0  # 左侧边距3.0cm
        base_right_margin = 2.0  # 右侧边距2.0cm
        base_top_margin = 3.0  # 上侧边距3.0cm
        base_bottom_margin = 2.5  # 下侧边距2.5cm
        
        # 根据水平比例尺调整边距
        scale_factor = horizontal_scale_factor / 0.01  # 0.01是1cm=0.01米的转换因子
        left_margin = cm_to_m(base_left_margin) * scale_factor  # 左侧边距
        right_margin = cm_to_m(base_right_margin) * scale_factor  # 右侧边距
        top_margin = cm_to_m(base_top_margin) * scale_factor  # 上侧边距
        bottom_margin = cm_to_m(base_bottom_margin) * scale_factor  # 下侧边距
        
        # 钻孔起始位置
        drill_start_x = left_margin + cm_to_m(1.5) * scale_factor  # 最左侧钻孔左面1.5cm处是标尺
        
        # 计算每个钻孔的x位置（考虑实际间距）
        current_x = drill_start_x
        
        # 按x坐标排序钻孔
        def get_drill_x(drill):
            if isinstance(drill, (list, tuple)):
                return drill[2]  # x_coordinate
            return drill.get('x_coordinate', 0.0)
        
        sorted_drills = sorted(drills, key=get_drill_x)
        
        # 计算钻孔间的实际间距
        drill_spacings = []
        for i in range(len(sorted_drills) - 1):
            drill1_x = get_drill_x(sorted_drills[i])
            drill2_x = get_drill_x(sorted_drills[i+1])
            spacing = abs(drill2_x - drill1_x)
            drill_spacings.append(spacing)
        
        # 保存钻孔x位置，用于计算图框大小
        temp_drill_x = []
        
        for i, drill in enumerate(sorted_drills):
            # 获取钻孔数据
            if isinstance(drill, (list, tuple)):
                drill_id = drill[0]
                point_code = drill[1]
                x_coord = drill[2]
                y_coord = drill[3]
                elevation = drill[4]
                final_depth = drill[5]
            else:
                drill_id = drill.get('id')
                point_code = drill.get('point_code')
                x_coord = drill.get('x_coordinate', 0.0)
                y_coord = drill.get('y_coordinate', 0.0)
                elevation = drill.get('elevation', 0.0)
                final_depth = drill.get('final_depth', 0.0)
            
            bottom_elevation = elevation - final_depth  # 孔底高程
            
            # 计算Y坐标
            # 修改Y坐标计算逻辑，确保高程越高位置越靠上
            top_y = top_margin + (elevation - min_elevation) * vertical_scale_factor
            bottom_y = top_margin + (bottom_elevation - min_elevation) * vertical_scale_factor
            
            # 保存钻孔x位置，用于计算图框大小
            temp_drill_x.append(current_x)
            
            # 保存钻孔位置和数据
            drill_positions.append({
                'x': current_x,
                'id': drill_id,
                'code': point_code,
                'elevation': elevation,
                'final_depth': final_depth,
                'bottom_elevation': bottom_elevation,
                'top_y': top_y,
                'bottom_y': bottom_y
            })
            
            # 处理地层数据
            point_strata = []
            drill_strata = [s for s in strata if (isinstance(s, (list, tuple)) and s[0] == point_code) or (isinstance(s, dict) and s.get('drill_id') == drill_id)]
            
            for stratum in drill_strata:
                if isinstance(stratum, (list, tuple)):
                    depth_from = stratum[3]  # top_depth
                    depth_to = stratum[4]    # bottom_depth
                    stratum_name = stratum[1]  # stratum_name
                    layer_name = stratum[2]    # layer_name
                else:
                    depth_from = stratum.get('top_depth', 0.0)
                    depth_to = stratum.get('bottom_depth', 0.0)
                    stratum_name = stratum.get('stratum_name', '')
                    layer_name = stratum.get('layer_name', '')
                
                # 计算层顶和层底高程
                top_elev = elevation - depth_from
                bottom_elev = elevation - depth_to
                
                # 计算Y坐标
                stratum_top_y = top_margin + (top_elev - min_elevation) * vertical_scale_factor
                stratum_bottom_y = top_margin + (bottom_elev - min_elevation) * vertical_scale_factor
                
                # 保存地层数据
                point_strata.append({
                    'top_depth': depth_from,
                    'bottom_depth': depth_to,
                    'top_elevation': top_elev,
                    'bottom_elevation': bottom_elev,
                    'top_y': stratum_top_y,
                    'bottom_y': stratum_bottom_y,
                    'stratum_name': stratum_name,
                    'layer_name': layer_name,
                    'full_name': f"{stratum_name}-{layer_name}"
                })
            
            all_strata_lines.append(point_strata)
            
            # 计算下一个钻孔的x位置（考虑勘探点间距）
            if i < len(drill_spacings):
                # 使用实际勘探点间距乘以水平比例尺
                actual_spacing = drill_spacings[i]  # 实际间距（米）
                cad_spacing = actual_spacing * horizontal_scale_factor  # CAD单位（米）
                current_x += cad_spacing
            else:
                # 默认间距，根据比例尺调整
                current_x += cm_to_m(4.0) * scale_factor
        
        # 4.1 为每个钻孔中的同名地层添加出现序号
        logger.info("开始为同名地层添加出现序号...")
        
        # 为每个钻孔中的同名地层添加出现序号
        for drill_idx, strata in enumerate(all_strata_lines):
            # 统计每个地层名称在当前钻孔中的出现次数
            stratum_counts = {}
            for stratum in strata:
                stratum_name = stratum['stratum_name']
                if stratum_name not in stratum_counts:
                    stratum_counts[stratum_name] = 0
                stratum_counts[stratum_name] += 1
            
            # 对于出现多次的地层，添加序号
            current_occurrences = {}
            for stratum in strata:
                stratum_name = stratum['stratum_name']
                layer_name = stratum['layer_name']
                
                if stratum_name not in current_occurrences:
                    current_occurrences[stratum_name] = 0
                current_occurrences[stratum_name] += 1
                
                occurrence = current_occurrences[stratum_name]
                
                # 如果该地层在当前钻孔中出现多次，添加序号
                if stratum_counts[stratum_name] > 1:
                    stratum['stratum_name_with_occurrence'] = f"{stratum_name}-{occurrence}"
                    stratum['full_name_with_occurrence'] = f"{stratum_name}-{occurrence}-{layer_name}"
                else:
                    stratum['stratum_name_with_occurrence'] = stratum_name
                    stratum['full_name_with_occurrence'] = stratum['full_name']
            
            # 更新地层线数据
            all_strata_lines[drill_idx] = strata
        
        logger.info("同名地层出现序号添加完成")
        
        # 4.2 绘制钻孔垂直线（使用多义线，线宽0.7）
        for drill_idx, drill in enumerate(drill_positions):
            # 创建钻孔垂直线（使用多义线）
            # 多义线顶点：钻孔顶部和底部
            vertices = [
                drill['x'], drill['top_y'], 0.0,
                drill['x'], drill['bottom_y'], 0.0
            ]
            
            # 创建多义线
            polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, vertices)
            polyline = model.AddPolyline(polyline_vertices)
            
            # 设置图层
            polyline.Layer = "Geotech_ZuanKong"  # 钻孔图层
            
            # 设置线宽为0.7
            polyline.ConstantWidth = 0.7
            
            # 绘制钻孔编号
            text_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [drill['x'], drill['top_y'] + 6, 0])
            text = model.AddText(drill['code'], text_pt, 6)  # 字体大小6毫米
            text.Layer = "Geotech_WenZi"  # 文字图层
            text.Alignment = 0  # 取消对齐，按坐标标注

            
            # 绘制孔口高程
            elevation_text = f"{drill['elevation']:.2f}m"
            elevation_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [drill['x'] + 6, drill['top_y'], 0])
            elevation_text_obj = model.AddText(elevation_text, elevation_pt, 6)  # 字体大小6毫米
            elevation_text_obj.Layer = "Geotech_WenZi"  # 文字图层
            elevation_text_obj.Alignment = 0  # 取消对齐，按坐标标注
            
            # 计算0.3cm对应的CAD单位
            offset_x = drill['x'] + cm_to_m(0.3) * scale_factor  # 钻孔右侧0.3cm处
            
            # 获取当前钻孔的地层数据
            if drill_idx < len(all_strata_lines):
                strata = all_strata_lines[drill_idx]
                
                # 绘制各层层底埋深和层底标高
                for stratum in strata:
                    # 计算文字位置
                    text_y = stratum['bottom_y']  # 层底Y坐标
                    
                    # 绘制层底埋深
                    depth_text = f"{stratum['bottom_depth']:.2f}m"
                    depth_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [offset_x, text_y + 2, 0])
                    depth_text_obj = model.AddText(depth_text, depth_pt, 5)  # 字体大小5毫米
                    depth_text_obj.Layer = "Geotech_WenZi"  # 文字图层
                    depth_text_obj.Alignment = 0  # 取消对齐，按坐标标注
                    
                    # 绘制层底标高
                    elev_text = f"{stratum['bottom_elevation']:.2f}m"
                    elev_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [offset_x, text_y - 4, 0])
                    elev_text_obj = model.AddText(elev_text, elev_pt, 5)  # 字体大小5毫米
                    elev_text_obj.Layer = "Geotech_WenZi"  # 文字图层
                    elev_text_obj.Alignment = 0  # 取消对齐，按坐标标注

        
        # 5. 绘制地层连线
        logger.info("开始绘制地层连线...")
        
        # 5.1 实现颜色映射函数，为不同出现的同名地层分配不同颜色
        def get_stratum_color(stratum_name, occurrence):
            """
            为不同出现的同名地层分配不同颜色
            
            Args:
                stratum_name: 地层名称
                occurrence: 出现序号
                
            Returns:
                int: AutoCAD颜色索引
            """
            # 基础颜色列表
            base_colors = [1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20]
            
            # 使用哈希函数为地层名称生成一致的基础颜色
            name_hash = hash(stratum_name) % len(base_colors)
            base_color = base_colors[name_hash]
            
            # 根据出现序号调整颜色
            color_offset = occurrence - 1
            final_color = (base_color + color_offset) % 255
            
            # 确保颜色不为0（黑色）
            if final_color == 0:
                final_color = 255
            
            return final_color
        
        # 5.1 实现动态规划算法用于地层对比和匹配
        def dynamic_stratum_matching(drill_strata1, drill_strata2):
            """
            使用动态规划算法匹配两个钻孔之间的地层
            
            Args:
                drill_strata1: 第一个钻孔的地层列表
                drill_strata2: 第二个钻孔的地层列表
                
            Returns:
                list: 匹配结果，每个元素是 (stratum1_idx, stratum2_idx) 或 (-1, idx) 或 (idx, -1)
            """
            m = len(drill_strata1)
            n = len(drill_strata2)
            
            # 创建动态规划表
            dp = [[0] * (n + 1) for _ in range(m + 1)]
            
            # 初始化边界条件
            for i in range(m + 1):
                dp[i][0] = i
            for j in range(n + 1):
                dp[0][j] = j
            
            # 计算匹配分数矩阵
            scores = [[0] * n for _ in range(m)]
            for i in range(m):
                for j in range(n):
                    s1 = drill_strata1[i]
                    s2 = drill_strata2[j]
                    
                    # 提取地层名称和出现序号
                    s1_name = s1['stratum_name']
                    s2_name = s2['stratum_name']
                    
                    # 从带序号的地层名称中提取基础名称和出现序号
                    if '-' in s1_name and s1_name.split('-')[-1].isdigit():
                        base_s1_name = '-'.join(s1_name.split('-')[:-1])
                        s1_occurrence = int(s1_name.split('-')[-1])
                    else:
                        base_s1_name = s1_name
                        s1_occurrence = 1
                    
                    if '-' in s2_name and s2_name.split('-')[-1].isdigit():
                        base_s2_name = '-'.join(s2_name.split('-')[:-1])
                        s2_occurrence = int(s2_name.split('-')[-1])
                    else:
                        base_s2_name = s2_name
                        s2_occurrence = 1
                    
                    # 1. 地层基础名称匹配分数 - 提高权重，确保地层名称匹配优先
                    name_score = 0
                    if base_s1_name == base_s2_name:
                        name_score = 0.7  # 基础名称匹配得0.7分（提高权重）
                    
                    # 2. 地层出现序号匹配分数 - 降低权重
                    occurrence_score = 0
                    if s1_occurrence == s2_occurrence:
                        occurrence_score = 0.15  # 出现序号匹配得0.15分（降低权重）
                    
                    # 3. 地层厚度匹配分数（厚度差异越小，分数越高）
                    thickness1 = s1['bottom_depth'] - s1['top_depth']
                    thickness2 = s2['bottom_depth'] - s2['top_depth']
                    thickness_diff = abs(thickness1 - thickness2)
                    # 厚度差异分数，差异越小分数越高，最高0.1分
                    thickness_score = max(0, 1.0 - thickness_diff / max(thickness1, thickness2, 0.1)) * 0.1
                    
                    # 4. 地层位置匹配分数（层底高程差异越小，分数越高）
                    elev_diff = abs(s1['bottom_elevation'] - s2['bottom_elevation'])
                    # 高程差异分数，差异越小分数越高，最高0.15分
                    elev_score = max(0, 1.0 - elev_diff / 5.0) * 0.15  # 高程匹配权重提高，差异容忍度降低到5米
                    
                    # 5. 地层顺序匹配分数 - 新增，确保地层上下顺序一致
                    order_score = 0
                    # 检查地层在钻孔中的相对位置是否合理
                    if i < len(drill_strata1) - 1 and j < len(drill_strata2) - 1:
                        # 下一个地层也匹配
                        next_s1 = drill_strata1[i+1]
                        next_s2 = drill_strata2[j+1]
                        if base_s1_name == base_s2_name and next_s1['stratum_name'] == next_s2['stratum_name']:
                            order_score = 0.1  # 相邻地层也匹配，增加顺序分数
                    
                    # 综合分数，总分1.1
                    scores[i][j] = name_score + occurrence_score + thickness_score + elev_score + order_score
                    
                    # 添加额外约束：如果地层名称不匹配，确保分数足够低，避免错误匹配
                    if base_s1_name != base_s2_name:
                        # 地层名称不匹配时，分数最高不超过0.3，确保不会优先匹配错误名称的地层
                        scores[i][j] = min(scores[i][j], 0.3)
            
            # 填充动态规划表
            for i in range(1, m + 1):
                for j in range(1, n + 1):
                    # 匹配、插入或删除的成本
                    match_cost = 1 - scores[i-1][j-1]
                    insert_cost = 1.0  # 插入一个地层的成本
                    delete_cost = 1.0  # 删除一个地层的成本
                    
                    dp[i][j] = min(
                        dp[i-1][j-1] + match_cost,  # 匹配
                        dp[i][j-1] + insert_cost,   # 插入
                        dp[i-1][j] + delete_cost    # 删除
                    )
            
            # 回溯找到最佳匹配路径
            matches = []
            i, j = m, n
            while i > 0 or j > 0:
                if i > 0 and j > 0:
                    match_cost = 1 - scores[i-1][j-1]
                    if dp[i][j] == dp[i-1][j-1] + match_cost:
                        # 匹配
                        matches.append((i-1, j-1))
                        i -= 1
                        j -= 1
                        continue
                
                if j > 0 and dp[i][j] == dp[i][j-1] + 1.0:
                    # 插入（第二个钻孔有额外地层）
                    matches.append((-1, j-1))
                    j -= 1
                    continue
                
                if i > 0 and dp[i][j] == dp[i-1][j] + 1.0:
                    # 删除（第一个钻孔有额外地层）
                    matches.append((i-1, -1))
                    i -= 1
                    continue
                
                # 默认情况
                if i > 0 and j > 0:
                    matches.append((i-1, j-1))
                    i -= 1
                    j -= 1
                elif i > 0:
                    matches.append((i-1, -1))
                    i -= 1
                else:
                    matches.append((-1, j-1))
                    j -= 1
            
            # 反转匹配结果，从顶部到底部
            matches.reverse()
            return matches
        
        # 5.2 遍历相邻钻孔，使用动态规划匹配地层
        matched_strata = []
        for drill_idx in range(len(all_strata_lines) - 1):
            # 获取当前和下一个钻孔的地层
            drill1_strata = all_strata_lines[drill_idx]
            drill2_strata = all_strata_lines[drill_idx + 1]
            
            # 使用动态规划匹配地层
            matches = dynamic_stratum_matching(drill1_strata, drill2_strata)
            
            # 保存匹配结果
            matched_strata.append({
                'drill1_idx': drill_idx,
                'drill2_idx': drill_idx + 1,
                'matches': matches,
                'drill1_strata': drill1_strata,
                'drill2_strata': drill2_strata
            })
        
        # 5.3 按地层名称和出现序号分组，用于绘制相同地层的完整连线
        stratum_groups = {}
        for i, strata in enumerate(all_strata_lines):
            for stratum in strata:
                full_name = stratum['full_name_with_occurrence']
                if full_name not in stratum_groups:
                    stratum_groups[full_name] = []
                stratum_groups[full_name].append((i, stratum))
        
        # 5.4 使用动态规划结果绘制地层连线
        logger.info("开始使用动态规划结果绘制地层连线...")
        
        # 5.4.1 绘制相邻钻孔间的地层连线
        for match_data in matched_strata:
            drill1_idx = match_data['drill1_idx']
            drill2_idx = match_data['drill2_idx']
            matches = match_data['matches']
            drill1_strata = match_data['drill1_strata']
            drill2_strata = match_data['drill2_strata']
            
            drill1 = drill_positions[drill1_idx]
            drill2 = drill_positions[drill2_idx]
            
            logger.info(f"处理钻孔{drill1_idx}和{drill2_idx}之间的地层匹配")
            
            for match in matches:
                s1_idx, s2_idx = match
                
                if s1_idx != -1 and s2_idx != -1:
                        # 正常匹配：连接两个地层
                        s1 = drill1_strata[s1_idx]
                        s2 = drill2_strata[s2_idx]
                        
                        # 提取出现序号和基础地层名称
                        s1_name = s1['stratum_name']
                        s2_name = s2['stratum_name']
                        
                        # 从带序号的地层名称中提取基础名称和出现序号
                        if '-' in s1_name and s1_name.split('-')[-1].isdigit():
                            base_s1_name = '-'.join(s1_name.split('-')[:-1])
                            s1_occurrence = int(s1_name.split('-')[-1])
                        else:
                            base_s1_name = s1_name
                            s1_occurrence = 1
                        
                        if '-' in s2_name and s2_name.split('-')[-1].isdigit():
                            base_s2_name = '-'.join(s2_name.split('-')[:-1])
                            s2_occurrence = int(s2_name.split('-')[-1])
                        else:
                            base_s2_name = s2_name
                            s2_occurrence = 1
                        
                        # 确定颜色
                        stratum_color = get_stratum_color(base_s1_name, s1_occurrence)
                        
                        # 检查是否为夹层
                        is_interlayer = "夹层" in s1['stratum_name'] or "夹" in s1['stratum_name']
                        
                        # 检查是否为透镜体
                        is_lens = "透镜体" in s1['stratum_name']
                        
                        if is_lens:
                            # 透镜体处理：使用贝塞尔曲线
                            logger.info(f"处理透镜体匹配：{s1['stratum_name']}")
                            
                            # 顶部贝塞尔曲线
                            top_pt1 = (drill1['x'], s1['top_y'])
                            top_pt2 = (drill2['x'], s2['top_y'])
                            mid_x = (top_pt1[0] + top_pt2[0]) / 2
                            mid_y = min(top_pt1[1], top_pt2[1]) - 0.1
                            
                            top_line = model.AddLine(
                                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [top_pt1[0], top_pt1[1], 0]),
                                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [top_pt2[0], top_pt2[1], 0])
                            )
                            top_line.Layer = "Geotech_PouMian"  # 地层图层
                            top_line.Linetype = "Bylayer"
                            top_line.Color = stratum_color
                            
                            # 底部贝塞尔曲线
                            bottom_pt1 = (drill1['x'], s1['bottom_y'])
                            bottom_pt2 = (drill2['x'], s2['bottom_y'])
                            mid_x = (bottom_pt1[0] + bottom_pt2[0]) / 2
                            mid_y = max(bottom_pt1[1], bottom_pt2[1]) + 0.1
                            
                            bottom_line = model.AddLine(
                                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [bottom_pt1[0], bottom_pt1[1], 0]),
                                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [bottom_pt2[0], bottom_pt2[1], 0])
                            )
                            bottom_line.Layer = "Geotech_PouMian"  # 地层图层
                            bottom_line.Linetype = "Bylayer"
                            bottom_line.Color = stratum_color
                        else:
                            # 普通地层或夹层处理
                            line_weight = 0.1 if is_interlayer else 0.25
                            
                            # 绘制顶部连线
                            top_line = model.AddLine(
                                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [drill1['x'], s1['top_y'], 0]),
                                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [drill2['x'], s2['top_y'], 0])
                            )
                            top_line.Layer = "Geotech_PouMian"  # 地层图层
                            top_line.LineWeight = line_weight
                            top_line.Color = stratum_color
                            
                            # 绘制底部连线
                            bottom_line = model.AddLine(
                                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [drill1['x'], s1['bottom_y'], 0]),
                                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [drill2['x'], s2['bottom_y'], 0])
                            )
                            bottom_line.Layer = "Geotech_PouMian"  # 地层图层
                            bottom_line.LineWeight = line_weight
                            bottom_line.Color = stratum_color
                        
                        # 绘制地层填充
                        if not is_interlayer:
                            try:
                                # 创建填充区域的顶点
                                hatch_points = [
                                    (drill1['x'], s1['top_y']),
                                    (drill2['x'], s2['top_y']),
                                    (drill2['x'], s2['bottom_y']),
                                    (drill1['x'], s1['bottom_y']),
                                    (drill1['x'], s1['top_y'])  # 闭合
                                ]
                                
                                # 从hatch_mapping字典中获取填充参数，先尝试使用stratum_name，再尝试使用layer_name
                                hatch_params = hatch_mapping.get(s1['stratum_name'], None)
                                
                                if not hatch_params:
                                    # 如果使用stratum_name没找到，尝试使用layer_name
                                    hatch_params = hatch_mapping.get(s1['layer_name'], None)
                                
                                if hatch_params:
                                    # 调用apply_hatch_to_stratum函数，应用花纹填充
                                    apply_hatch_to_stratum(doc, model, s1['stratum_name'], hatch_points, hatch_params)
                                else:
                                    # 如果没有找到对应的填充参数，尝试使用通用填充
                                    logger.warning(f"未找到地层{s1['layer_name']}的填充参数，尝试使用通用填充")
                                    # 使用与import_pat_to_cad.py相同的方式创建填充
                                    try:
                                        # 创建多段线作为填充边界
                                        vertices = []
                                        for pt in hatch_points:
                                            vertices.extend([pt[0], pt[1], 0.0])
                                        
                                        polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, vertices)
                                        polyline = model.AddPolyline(polyline_vertices)
                                        
                                        # 尝试使用数据库中第一个可用的自定义填充图案
                                        if pat_mapping:
                                            # 使用第一个可用的自定义填充图案
                                            first_pattern_name = next(iter(pat_mapping.values()))
                                            hatch = model.AddHatch(0, first_pattern_name, False)
                                            hatch.PatternScale = 1.0  # 根据需求修改为1
                                            hatch.PatternAngle = 0
                                            hatch.Layer = "Geotech_TianChong"  # 填充图层
                                            
                                            # 使用VARIANT包装的对象数组调用AppendOuterLoop
                                            variant_array = win32com.client.VARIANT(
                                                pythoncom.VT_ARRAY | pythoncom.VT_DISPATCH, 
                                                [polyline]
                                            )
                                            hatch.AppendOuterLoop(variant_array)
                                            hatch.Evaluate()
                                            logger.info(f"使用通用自定义填充图案{first_pattern_name}成功为地层[{s1['stratum_name']}]创建填充")
                                        else:
                                            # 如果没有可用的自定义填充，使用默认填充
                                            hatch = model.AddHatch(0, "ANSI31", False)
                                            hatch.PatternScale = 1.0  # 根据需求修改为1
                                            hatch.PatternAngle = 0
                                            hatch.Layer = "Geotech_TianChong"  # 填充图层
                                            
                                            # 使用VARIANT包装的对象数组调用AppendOuterLoop
                                            variant_array = win32com.client.VARIANT(
                                                pythoncom.VT_ARRAY | pythoncom.VT_DISPATCH, 
                                                [polyline]
                                            )
                                            hatch.AppendOuterLoop(variant_array)
                                            hatch.Evaluate()
                                            logger.info(f"使用默认填充图案ANSI31成功为地层[{s1['stratum_name']}]创建填充")
                                        
                                        # 删除临时多段线
                                        polyline.Delete()
                                    except Exception as e:
                                        logger.error(f"通用填充失败：{str(e)}")
                                        # 保留边界多段线，不删除
                                        polyline.Layer = "Geotech_PouMian"
                            except Exception as e:
                                logger.error(f"地层填充失败：{str(e)}")
                        
                        # 添加地层标注
                        try:
                            # 计算标注位置：地层中间位置
                            mid_x = (drill1['x'] + drill2['x']) / 2
                            mid_y = (s1['top_y'] + s1['bottom_y']) / 2
                            
                            # 标注文字：地层名称和出现序号
                            label_text = f"{s1['stratum_name_with_occurrence']}"
                            
                            # 计算文字大小：6mm
                            text_size = cm_to_m(0.6) * scale_factor  # 6mm文字大小
                            
                            # 添加文字标注
                            text_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [mid_x, mid_y, 0])
                            text = model.AddText(label_text, text_pt, text_size)
                            text.Layer = "Geotech_WenZi"  # 文字图层
                            text.Alignment = 0  # 取消对齐，按坐标标注
                            text.Color = stratum_color  # 使用与地层相同的颜色
                        except Exception as e:
                            logger.error(f"添加地层标注失败：{str(e)}")
                elif s1_idx != -1 and s2_idx == -1:
                    # 地层尖灭：第一个钻孔有地层，第二个钻孔没有
                    s1 = drill1_strata[s1_idx]
                    logger.info(f"处理地层尖灭：{s1['stratum_name']}在钻孔{drill2_idx}消失")
                    
                    # 提取出现序号和基础地层名称
                    s1_name = s1['stratum_name']
                    if '-' in s1_name and s1_name.split('-')[-1].isdigit():
                        base_s1_name = '-'.join(s1_name.split('-')[:-1])
                        s1_occurrence = int(s1_name.split('-')[-1])
                    else:
                        base_s1_name = s1_name
                        s1_occurrence = 1
                    
                    # 确定颜色
                    stratum_color = get_stratum_color(base_s1_name, s1_occurrence)
                    
                    # 计算相邻钻孔中间的水平位置
                    drill1_x = drill1['x']
                    drill2_x = drill2['x']
                    
                    # 水平方向：相邻钻孔中间坐标
                    mid_x = (drill1_x + drill2_x) / 2
                    
                    # 获取当前地层的上下层信息（来自drill1）
                    # 上层：当前地层在drill1中的上一个地层
                    upper_layer = drill1_strata[s1_idx - 1] if s1_idx > 0 else None
                    # 下层：当前地层在drill1中的下一个地层
                    lower_layer = drill1_strata[s1_idx + 1] if s1_idx < len(drill1_strata) - 1 else None
                    
                    # 增强：检查地层是否真的需要尖灭，还是动态规划匹配错误
                    # 1. 检查下层地层是否在第二个钻孔中存在
                    need_extinction = True
                    if lower_layer:
                        # 检查下层地层是否在第二个钻孔中存在
                        lower_base_name = lower_layer['stratum_name']
                        if '-' in lower_base_name and lower_base_name.split('-')[-1].isdigit():
                            lower_base_name = '-'.join(lower_base_name.split('-')[:-1])
                        
                        # 检查第二个钻孔中是否存在下层地层
                        lower_in_drill2 = any(
                            s2['stratum_name'].split('-')[0] == lower_base_name 
                            for s2 in drill2_strata
                        )
                        
                        # 2. 检查上层地层是否在第二个钻孔中存在
                        upper_in_drill2 = False
                        if upper_layer:
                            upper_base_name = upper_layer['stratum_name']
                            if '-' in upper_base_name and upper_base_name.split('-')[-1].isdigit():
                                upper_base_name = '-'.join(upper_base_name.split('-')[:-1])
                            
                            upper_in_drill2 = any(
                                s2['stratum_name'].split('-')[0] == upper_base_name 
                                for s2 in drill2_strata
                            )
                        
                        # 3. 智能判断：如果上层和下层都在第二个钻孔中存在，但当前层不存在，说明是真尖灭
                        # 否则可能是匹配错误，需要重新检查
                        if upper_in_drill2 and lower_in_drill2:
                            logger.info(f"地层{s1['stratum_name']}确认需要尖灭：上层和下层都在钻孔{drill2_idx}存在")
                        else:
                            # 可能是匹配错误，尝试调整匹配逻辑
                            logger.warning(f"地层{s1['stratum_name']}可能不需要尖灭：上层或下层不在钻孔{drill2_idx}中同时存在")
                            # 检查是否是动态规划匹配错误，比如上层地层被错误匹配
                            need_extinction = True  # 暂时保留尖灭，但记录警告
                    
                    if need_extinction:
                        # 判断是否为中间尖灭情况：该层上层和下层为同一层
                        is_middle_extinction = False
                        if upper_layer and lower_layer:
                            # 提取上层和下层的基础名称
                            upper_name = upper_layer['stratum_name']
                            lower_name = lower_layer['stratum_name']
                            
                            # 从带序号的地层名称中提取基础名称
                            def get_base_name(name):
                                if '-' in name and name.split('-')[-1].isdigit():
                                    return '-'.join(name.split('-')[:-1])
                                return name
                            
                            upper_base_name = get_base_name(upper_name)
                            lower_base_name = get_base_name(lower_name)
                            
                            # 判断是否为中间尖灭
                            is_middle_extinction = (upper_base_name == lower_base_name)
                        
                        logger.info(f"地层{s1['stratum_name']}尖灭类型：{'中间尖灭' if is_middle_extinction else '普通尖灭'}")
                        
                        # 绘制尖灭线：根据尖灭类型实现
                        if is_middle_extinction:
                            # 中间尖灭情况：该层上层和下层为同一层
                            # 连接该层层顶线和层底线右侧与钻孔地层线位置起，
                            # 与该层层中水平线与相邻钻孔垂直中线相交处连接
                            
                            # 计算层中水平线
                            layer_mid_y = (s1['top_y'] + s1['bottom_y']) / 2
                            
                            # 中间尖灭连接点：相邻钻孔垂直中线与层中水平线的交点
                            mid_extinction_point = (mid_x, layer_mid_y)
                            
                            try:
                                # 顶部尖灭线：从当前钻孔地层顶部连接到中间尖灭点
                                top_line = model.AddLine(
                                    win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [drill1['x'], s1['top_y'], 0]),
                                    win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [mid_extinction_point[0], mid_extinction_point[1], 0])
                                )
                                
                                if top_line:
                                    top_line.Layer = "Geotech_PouMian"  # 地层图层
                                    try:
                                        top_line.Linetype = "ACAD_ISO02W100"  # 虚线
                                    except Exception as e:
                                        logger.warning(f"设置顶部尖灭线线型失败：{str(e)}")
                                    top_line.Color = stratum_color
                            except Exception as e:
                                logger.error(f"创建中间尖灭顶部线失败：{str(e)}")
                            
                            try:
                                # 底部尖灭线：从当前钻孔地层底部连接到中间尖灭点
                                bottom_line = model.AddLine(
                                    win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [drill1['x'], s1['bottom_y'], 0]),
                                    win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [mid_extinction_point[0], mid_extinction_point[1], 0])
                                )
                                
                                if bottom_line:
                                    bottom_line.Layer = "Geotech_PouMian"  # 地层图层
                                    try:
                                        bottom_line.Linetype = "ACAD_ISO02W100"  # 虚线
                                    except Exception as e:
                                        logger.warning(f"设置底部尖灭线线型失败：{str(e)}")
                                    bottom_line.Color = stratum_color
                            except Exception as e:
                                logger.error(f"创建中间尖灭底部线失败：{str(e)}")
                        else:
                            # 普通尖灭情况：支持连续多层一次尖灭
                            # 改进：根据地层在钻孔中的位置，采用更合理的尖灭方式
                            # 例如，较深地层的尖灭线应该向下收敛，较浅地层向上收敛
                            
                            try:
                                # 改进：顶部尖灭线从当前钻孔地层顶部向右下方收敛
                                # 计算收敛角度，根据地层深度调整
                                convergence_angle = math.radians(30)  # 默认30度收敛角
                                
                                # 底部尖灭线从当前钻孔地层底部向右上方收敛
                                bottom_convergence_y = s1['bottom_y'] + (mid_x - drill1['x']) * math.tan(convergence_angle)
                                bottom_extinction_point = (mid_x, bottom_convergence_y)
                                
                                # 顶部尖灭线从当前钻孔地层顶部向右下方收敛
                                top_convergence_y = s1['top_y'] - (mid_x - drill1['x']) * math.tan(convergence_angle)
                                top_extinction_point = (mid_x, top_convergence_y)
                                
                                # 绘制底部尖灭线
                                bottom_line = model.AddLine(
                                    win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [drill1['x'], s1['bottom_y'], 0]),
                                    win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [bottom_extinction_point[0], bottom_extinction_point[1], 0])
                                )
                                
                                if bottom_line:
                                    bottom_line.Layer = "Geotech_PouMian"  # 地层图层
                                    try:
                                        bottom_line.Linetype = "ACAD_ISO02W100"  # 虚线
                                    except Exception as e:
                                        logger.warning(f"设置底部尖灭线线型失败：{str(e)}")
                                    bottom_line.Color = stratum_color
                            except Exception as e:
                                logger.error(f"创建改进的普通尖灭底部线失败：{str(e)}")
                                # 回退到原始方式
                                try:
                                    # 底部尖灭线：从当前钻孔地层底部连接到相邻钻孔中间的当前层底位置
                                    bottom_extinction_point = (mid_x, s1['bottom_y'])
                                    
                                    bottom_line = model.AddLine(
                                        win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [drill1['x'], s1['bottom_y'], 0]),
                                        win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [bottom_extinction_point[0], bottom_extinction_point[1], 0])
                                    )
                                    
                                    if bottom_line:
                                        bottom_line.Layer = "Geotech_PouMian"  # 地层图层
                                        try:
                                            bottom_line.Linetype = "ACAD_ISO02W100"  # 虚线
                                        except Exception as e:
                                            logger.warning(f"设置底部尖灭线线型失败：{str(e)}")
                                        bottom_line.Color = stratum_color
                                except Exception as fallback_e:
                                    logger.error(f"创建回退普通尖灭底部线失败：{str(fallback_e)}")
                        
                        try:
                            # 绘制地层填充，只填充实际存在的区域
                            # 创建填充区域的顶点
                            hatch_points = [
                                (drill1['x'], s1['top_y']),
                                (mid_x, s1['top_y']),
                                (mid_x, s1['bottom_y']),
                                (drill1['x'], s1['bottom_y']),
                                (drill1['x'], s1['top_y'])  # 闭合
                            ]
                            
                            # 从hatch_mapping字典中获取填充参数
                            hatch_params = hatch_mapping.get(s1['stratum_name'], None)
                            if not hatch_params:
                                hatch_params = hatch_mapping.get(s1['layer_name'], None)
                            
                            if hatch_params:
                                # 调用apply_hatch_to_stratum函数，应用花纹填充
                                apply_hatch_to_stratum(doc, model, s1['stratum_name'], hatch_points, hatch_params)
                            else:
                                logger.warning(f"未找到尖灭地层{s1['layer_name']}的填充参数")
                        except Exception as e:
                            logger.error(f"尖灭地层填充失败：{str(e)}")
                elif s1_idx == -1 and s2_idx != -1:
                    # 地层分叉：第一个钻孔没有地层，第二个钻孔有
                    s2 = drill2_strata[s2_idx]
                    logger.info(f"处理地层分叉：{s2['stratum_name']}在钻孔{drill2_idx}出现")
                    
                    # 提取出现序号和基础地层名称
                    s2_name = s2['stratum_name']
                    if '-' in s2_name and s2_name.split('-')[-1].isdigit():
                        base_s2_name = '-'.join(s2_name.split('-')[:-1])
                        s2_occurrence = int(s2_name.split('-')[-1])
                    else:
                        base_s2_name = s2_name
                        s2_occurrence = 1
                    
                    # 确定颜色
                    stratum_color = get_stratum_color(base_s2_name, s2_occurrence)
                    
                    # 绘制分叉线：从内部向地层边界发散
                    divergence_angle = math.tan(45 * math.pi / 180)  # 45度角
                    divergence_length = 2.0  # 分叉线长度
                    
                    # 顶部分叉线
                    top_x1 = drill2['x'] - divergence_length
                    top_y1 = s2['top_y'] - divergence_length * divergence_angle
                    
                    # 顶部分叉线
                    try:
                        top_line = model.AddLine(
                            win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [top_x1, top_y1, 0]),
                            win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [drill2['x'], s2['top_y'], 0])
                        )
                        # 只在对象有效时设置属性
                        if top_line:
                            top_line.Layer = "Geotech_PouMian"  # 地层图层
                            try:
                                top_line.Linetype = "ACAD_ISO02W100"  # 虚线
                            except Exception as e:
                                logger.warning(f"设置顶部分叉线线型失败：{str(e)}")
                            top_line.Color = stratum_color
                    except Exception as e:
                        logger.error(f"创建顶部分叉线失败：{str(e)}")
                    
                    # 底部分叉线
                    bottom_x1 = drill2['x'] - divergence_length
                    bottom_y1 = s2['bottom_y'] + divergence_length * divergence_angle
                    
                    try:
                        bottom_line = model.AddLine(
                            win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [bottom_x1, bottom_y1, 0]),
                            win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [drill2['x'], s2['bottom_y'], 0])
                        )
                        # 只在对象有效时设置属性
                        if bottom_line:
                            bottom_line.Layer = "Geotech_PouMian"  # 地层图层
                            try:
                                bottom_line.Linetype = "ACAD_ISO02W100"  # 虚线
                            except Exception as e:
                                logger.warning(f"设置底部分叉线线型失败：{str(e)}")
                            bottom_line.Color = stratum_color
                    except Exception as e:
                        logger.error(f"创建底部分叉线失败：{str(e)}")
                    
                    # 连接分叉线的起点
                    try:
                        connection_line = model.AddLine(
                            win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [top_x1, top_y1, 0]),
                            win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [bottom_x1, bottom_y1, 0])
                        )
                        # 只在对象有效时设置属性
                        if connection_line:
                            connection_line.Layer = "Geotech_PouMian"  # 地层图层
                            try:
                                connection_line.Linetype = "ACAD_ISO02W100"  # 虚线
                            except Exception as e:
                                logger.warning(f"设置连接分叉线线型失败：{str(e)}")
                            connection_line.Color = stratum_color
                    except Exception as e:
                        logger.error(f"创建连接分叉线失败：{str(e)}")
        
        # 5.4.2 按地层名称和出现序号分组，只添加识别标记，不重复绘制地层线
        logger.info("开始为多次出现的同名地层添加识别标记...")
        
        for stratum_name, stratum_list in stratum_groups.items():
            # 按钻孔索引排序
            stratum_list.sort(key=lambda x: x[0])
            
            # 检查是否为透镜体
            is_lens = "透镜体" in stratum_name
            
            if is_lens:
                continue  # 透镜体已在动态匹配中处理
            
            # 提取出现序号和基础地层名称
            occurrence = 1
            base_stratum_name = stratum_name
            
            if '-' in stratum_name:
                parts = stratum_name.split('-')
                # 寻找出现序号的位置，确保只接受阿拉伯数字
                occurrence_idx = None
                for i in range(len(parts)-1, -1, -1):
                    part = parts[i]
                    # 只接受纯阿拉伯数字
                    if part.isdigit() and all(c in '0123456789' for c in part):
                        occurrence_idx = i
                        break
                
                if occurrence_idx is not None:
                    base_stratum_name = '-'.join(parts[:occurrence_idx])
                    try:
                        occurrence = int(parts[occurrence_idx])
                    except ValueError:
                        # 如果转换失败，使用默认值1
                        occurrence = 1
                        logger.warning(f"无法将 '{parts[occurrence_idx]}' 转换为整数，使用默认出现序号1")
            
            # 确定颜色
            stratum_color = get_stratum_color(base_stratum_name, occurrence)
            
            # 只为多次出现的同名地层添加额外的识别标记
            if len(stratum_list) >= 2 and occurrence > 1:
                for i in range(len(stratum_list) - 1):
                    current_idx, current_stratum = stratum_list[i]
                    next_idx, next_stratum = stratum_list[i+1]
                    
                    current_drill = drill_positions[current_idx]
                    next_drill = drill_positions[next_idx]
                    
                    # 在连线上添加小标记，便于区分不同出现的同名地层
                    mid_x = (current_drill['x'] + next_drill['x']) / 2
                    mid_y = (current_stratum['top_y'] + current_stratum['bottom_y']) / 2
                    
                    # 绘制小圆圈标记
                    circle_center = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [mid_x, mid_y, 0])
                    circle = model.AddCircle(circle_center, 0.5)  # 半径0.5
                    circle.Layer = "Geotech_PouMian"  # 地层图层
                    circle.Color = stratum_color
                    circle.LineWeight = 0.25
        
        # 6. 绘制地面线（使用多义线，线宽0.7）
        logger.info("开始绘制地面线...")
        
        # 提取所有钻孔的地面点
        ground_points = []
        for drill in drill_positions:
            ground_points.append((drill['x'], drill['top_y']))
        
        # 绘制地面线（使用多义线）
        if len(ground_points) >= 2:
            # 准备多义线顶点
            vertices = []
            for pt in ground_points:
                vertices.extend([pt[0], pt[1], 0.0])
            
            # 创建多义线
            polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, vertices)
            polyline = model.AddPolyline(polyline_vertices)
            
            # 设置图层
            polyline.Layer = "Geotech_DiMianXian"  # 地面线图层
            
            # 设置线宽为0.7
            polyline.ConstantWidth = 0.7
        
        # 7. 绘制标尺
        logger.info("开始绘制标尺...")
        
        # 左侧标尺
        logger.info(f"计算标尺位置：left_margin={left_margin}, scale_factor={scale_factor}")
        ruler_x = left_margin + cm_to_m(0.5) * scale_factor  # 左侧0.5cm处
        logger.info(f"标尺位置：ruler_x={ruler_x}")
        ruler_top = top_margin
        ruler_bottom = top_margin + elevation_range * vertical_scale_factor
        
        # 绘制标尺主线条
        ruler_start = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [ruler_x, ruler_top, 0])
        ruler_end = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [ruler_x, ruler_bottom, 0])
        ruler_line = model.AddLine(ruler_start, ruler_end)
        ruler_line.Layer = "Geotech_ZhuZhiBiaoChi"  # 立柱标尺图层
        ruler_line.LineWeight = 0.25
        
        # 绘制标尺外框
        logger.info(f"绘制标尺外框：ruler_x={ruler_x}, ruler_top={ruler_top}, ruler_bottom={ruler_bottom}")
        # 标尺宽度：5mm
        ruler_width = cm_to_m(0.5) * scale_factor  # 5mm宽度
        
        # 绘制标尺矩形外框
        rect_pts = [
            (ruler_x, ruler_top),
            (ruler_x + ruler_width, ruler_top),
            (ruler_x + ruler_width, ruler_bottom),
            (ruler_x, ruler_bottom),
            (ruler_x, ruler_top)
        ]
        for i in range(len(rect_pts) - 1):
            pt1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [rect_pts[i][0], rect_pts[i][1], 0])
            pt2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [rect_pts[i+1][0], rect_pts[i+1][1], 0])
            rect_line = model.AddLine(pt1, pt2)
            rect_line.Layer = "Geotech_ZhuZhiBiaoChi"  # 立柱标尺图层
            rect_line.LineWeight = 0.15
        
        # 绘制高程刻度
        elevation_step = 5.0  # 5米一个刻度
        logger.info(f"绘制高程刻度：min_elevation={min_elevation}, max_elevation={max_elevation}, elevation_step={elevation_step}")
        
        # 刻度线长度：3mm
        tick_length = cm_to_m(0.3) * scale_factor  # 3mm长度
        
        # 计算文字大小：5mm
        text_size = cm_to_m(0.5) * scale_factor  # 5mm文字大小
        
        # 计算文字偏移：2mm
        text_offset = cm_to_m(0.2) * scale_factor  # 2mm偏移
        
        for elev in range(int(min_elevation), int(max_elevation) + 1, int(elevation_step)):
            y_pos = top_margin + (elev - min_elevation) * vertical_scale_factor
            logger.info(f"绘制刻度：elev={elev}, y_pos={y_pos}")
            
            # 绘制刻度线
            tick_start = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [ruler_x, y_pos, 0])
            tick_end = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [ruler_x + tick_length, y_pos, 0])
            tick_line = model.AddLine(tick_start, tick_end)
            tick_line.Layer = "Geotech_ZhuZhiBiaoChi"  # 立柱标尺图层
            tick_line.LineWeight = 0.15
            
            # 绘制高程数字
            elev_text = f"{elev}.00"
            text_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [ruler_x - text_offset, y_pos - text_size / 2, 0])
            text = model.AddText(elev_text, text_pt, text_size)
            text.Layer = "Geotech_WenZi"  # 文字图层
            text.Alignment = 0  # 取消对齐，按坐标标注
            
        # 在标尺顶部添加"高程（m）"标识
        elevation_label = "高程（m）"
        label_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [ruler_x - text_offset, ruler_top - text_size, 0])
        label = model.AddText(elevation_label, label_pt, text_size)
        label.Layer = "Geotech_WenZi"  # 文字图层
        label.Alignment = 0  # 取消对齐，按坐标标注
        
        logger.info("标尺绘制完成")
        
        # 计算剖面图总长度
        if temp_drill_x:
            cad_length = max(temp_drill_x) - min(temp_drill_x) + 2 * cm_to_m(1.5) * scale_factor  # 加上左右边距
        else:
            cad_length = 0
        
        # 9. 绘制剖面图标注栏
        logger.info("开始绘制剖面图标注栏...")
        
        # 计算标注栏参数
        # 高度：0.5cm
        annotation_bar_height = cm_to_m(0.5) * scale_factor  # 0.5cm高度
        # 长度：剖面图场地长度 + 5cm
        annotation_bar_length = cad_length + cm_to_m(5.0) * scale_factor  # 场地长度+5cm
        # X坐标：比立柱标尺坐标靠左5cm
        annotation_bar_x = ruler_x - cm_to_m(5.0) * scale_factor  # 靠左5cm
        # Y坐标：顶面紧靠立柱标尺底
        annotation_bar_y = ruler_bottom
        
        logger.info(f"标注栏参数：height={annotation_bar_height}, length={annotation_bar_length}, x={annotation_bar_x}, y={annotation_bar_y}")
        
        # 绘制标注栏矩形
        annotation_pts = [
            (annotation_bar_x, annotation_bar_y),
            (annotation_bar_x + annotation_bar_length, annotation_bar_y),
            (annotation_bar_x + annotation_bar_length, annotation_bar_y - annotation_bar_height),
            (annotation_bar_x, annotation_bar_y - annotation_bar_height),
            (annotation_bar_x, annotation_bar_y)
        ]
        
        for i in range(len(annotation_pts) - 1):
            pt1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [annotation_pts[i][0], annotation_pts[i][1], 0])
            pt2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [annotation_pts[i+1][0], annotation_pts[i+1][1], 0])
            annotation_line = model.AddLine(pt1, pt2)
            annotation_line.Layer = "Geotech_PouMianBiaoZhuLan"  # 剖面图标注栏图层
            annotation_line.LineWeight = 0.15
        
        logger.info("剖面图标注栏绘制完成")
        
        
        # 10. 绘制图名和比例尺
        logger.info("开始绘制图名和比例尺...")
        
        # 比例尺
        scale_text = f"比例尺 1:{int(horizontal_scale)}"
        scale_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [left_margin + cad_length / 2, ruler_bottom + 5, 0])
        scale = model.AddText(scale_text, scale_pt, 8)  # 字体大小8毫米
        scale.Layer = "Geotech_WenZi"  # 文字图层
        scale.Alignment = 0  # 取消对齐，按坐标标注

        # 图名绘制到比例尺以上0.5cm处
        title_text = f"工程地质剖面图 - {profile_info.get('profile_name', '')}"
        # 计算0.5cm对应的CAD单位
        title_offset = cm_to_m(0.5) * scale_factor
        # 标题Y坐标 = 比例尺Y坐标 + 0.5cm偏移量
        title_y = ruler_bottom + 5 + title_offset
        title_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [left_margin + cad_length / 2, title_y, 0])
        title = model.AddText(title_text, title_pt, 8)  # 字体大小8毫米
        title.Layer = "Geotech_WenZi"  # 文字图层
        title.Alignment = 0  # 取消对齐，按坐标标注
        
        
        # 9. 绘制图例
        logger.info("开始绘制图例...")
        
        # 图例位置
        legend_x = left_margin
        legend_y = ruler_bottom + 0.15
        legend_item_height = 0.03
        
        # 图例标题
        legend_title = model.AddText("图例", win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [legend_x, legend_y, 0]), 8)  # 字体大小8毫米
        legend_title.Layer = "Geotech_WenZi"  # 文字图层
        legend_title.Alignment = 0  # 取消对齐，按坐标标注
        
        legend_y -= 10  # 调整图例项间距
        
        # 添加图例项
        legend_items = [
            ("地层线", "Geotech_PouMian", "实线"),
            ("钻孔", "Geotech_ZuanKong", "实线"),
            ("地面线", "Geotech_DiMianXian", "加粗实线"),
            ("填充", "Geotech_TianChong", "ANSI31"),
            ("缺层趋势线", "Geotech_PouMian", "虚线")
        ]
        
        for text, layer, linetype in legend_items:
            # 绘制图例线
            legend_line_start = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [legend_x, legend_y, 0])
            legend_line_end = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [legend_x + 10, legend_y, 0])
            legend_line = model.AddLine(legend_line_start, legend_line_end)
            legend_line.Layer = layer
            
            # 绘制文字
            legend_item_text = model.AddText(text, win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [legend_x + 15, legend_y - 3, 0]), 6)  # 字体大小6毫米
            legend_item_text.Layer = "Geotech_WenZi"  # 文字图层
            legend_item_text.Alignment = 0  # 取消对齐，按坐标标注

            legend_y -= 10  # 调整图例项间距
        
        # 恢复原始文字样式，添加错误处理
        try:
            if hasattr(doc, 'ActiveTextStyle') and original_text_style:
                doc.ActiveTextStyle = original_text_style
        except Exception as e:
            logger.warning(f"恢复原始文字样式失败：{str(e)}")
        
        # 关闭临时图层的可见性
        try:
            temp_layer = doc.Layers.Item("Geotech_Temporary")
            temp_layer.On = False
            logger.info("已关闭临时图层可见性")
        except Exception as e:
            logger.warning(f"关闭临时图层可见性失败：{str(e)}")
        
        logger.info("AutoCAD直接绘制剖面图完成")
        return True