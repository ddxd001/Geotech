#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
CAD图表生成工具类
实现平面图、剖面图、柱状图等CAD图表的生成功能
"""

import os
import sqlite3
import logging
import math
from typing import List, Dict, Tuple, Any, Optional
from datetime import datetime

logger = logging.getLogger('cad_generator')



class CADGenerator:
    """CAD图表生成工具类"""
    
    def __init__(self, business_manager=None):
        """
        初始化CAD生成器
        
        Args:
            business_manager: 业务管理器实例
        """
        self.business_manager = business_manager
        # 初始化数据库路径
        if business_manager and hasattr(business_manager, 'db_path'):
            self.db_path = business_manager.db_path
        else:
            # 默认数据库路径
            self.db_path = os.path.join(os.path.dirname(__file__), '../../data', 'geotech.db')

        
    def draw_in_autocad(self, cad_commands: List[str]) -> bool:
        """
        在AutoCAD中实时绘制CAD指令
        
        Args:
            cad_commands: CAD指令列表
            
        Returns:
            bool: 是否绘制成功
        """
        try:
            # 连接到AutoCAD
            import win32com.client
            import pythoncom
            
            # 设置COM线程模型
            pythoncom.CoInitialize()
            
            try:
                # 尝试获取正在运行的AutoCAD实例
                acad = win32com.client.GetActiveObject("AutoCAD.Application")
                logger.info("成功连接到正在运行的AutoCAD实例")
            except Exception as e:
                logger.error(f"无法获取正在运行的AutoCAD实例: {str(e)}")
                # 尝试启动AutoCAD
                acad = win32com.client.DispatchEx("AutoCAD.Application")
                logger.info("成功启动AutoCAD实例")
            
            # 确保AutoCAD可见
            acad.Visible = True
            
            # 获取当前文档或创建新文档
            try:
                if acad.Documents.Count == 0:
                    doc = acad.Documents.Add()
                    logger.info("创建了新的AutoCAD文档")
                else:
                    doc = acad.ActiveDocument
                    logger.info("获取了当前AutoCAD文档")
            except Exception as e:
                logger.error(f"无法获取或创建AutoCAD文档: {str(e)}")
                raise Exception(f"无法获取或创建AutoCAD文档: {str(e)}")
            
            # 在绘制前设置CAD图层和文字样式
            logger.info("开始设置CAD图层和文字样式...")
            self.set_cad_layers(doc)
            self.set_cad_text_styles(doc)
            logger.info("CAD图层和文字样式设置完成")
            
            # 获取模型空间
            model_space = doc.ModelSpace
            
            # 执行CAD指令
            for command in cad_commands:
                try:
                    # 简化指令，只处理基本绘图指令
                    if command.startswith("LINE"):
                        # 处理LINE指令
                        parts = command.split()
                        if len(parts) >= 5:
                            x1, y1, x2, y2 = float(parts[1]), float(parts[2]), float(parts[3]), float(parts[4])
                            line = model_space.AddLine((x1, y1), (x2, y2))
                            # 设置图层
                            try:
                                line.Layer = "轮廓线"
                            except Exception as e:
                                logger.warning(f"设置线条图层失败: {str(e)}")
                    elif command.startswith("CIRCLE"):
                        # 处理CIRCLE指令
                        parts = command.split()
                        if len(parts) >= 4:
                            x, y, radius = float(parts[1]), float(parts[2]), float(parts[3])
                            circle = model_space.AddCircle((x, y), radius)
                            # 设置图层
                            try:
                                circle.Layer = "勘探点"
                            except Exception as e:
                                logger.warning(f"设置圆形图层失败: {str(e)}")
                    elif command.startswith("TEXT"):
                        # 处理TEXT指令
                        try:
                            # 正确解析TEXT指令格式: TEXT x,y text_content [ALIGNMENT]
                            # 先分离指令名称和参数
                            command_parts = command[5:].strip()
                            
                            # 查找第一个空格，分离坐标部分和文字内容
                            coord_end = command_parts.find(' ')
                            if coord_end == -1:
                                continue
                            
                            # 解析坐标
                            coord_str = command_parts[:coord_end].strip()
                            x_str, y_str = coord_str.split(',')
                            x, y = float(x_str), float(y_str)
                            
                            # 解析文字内容（包括可能的对齐方式）
                            text_content = command_parts[coord_end:].strip()
                            
                            # 处理对齐方式（如果有）
                            alignment = 0  # 默认左对齐
                            if text_content.upper().endswith(' LEFT'):
                                text_content = text_content[:-5].strip()
                                alignment = 0  # 左对齐
                            elif text_content.upper().endswith(' CENTER'):
                                text_content = text_content[:-7].strip()
                                alignment = 1  # 居中对齐
                            elif text_content.upper().endswith(' RIGHT'):
                                text_content = text_content[:-6].strip()
                                alignment = 2  # 右对齐
                            
                            # 去除单引号
                            text_content = text_content.strip("'")
                            
                            # 根据文字内容设置不同的图层和文字样式
                            text_obj = model_space.AddText(text_content, (x, y), 2.5)  # 2.5为文字高度
                            try:
                                # 设置图层
                                text_obj.Layer = "PUB_TEXT"
                                # 设置文字样式
                                text_obj.StyleName = "STANDARD"
                                # 设置对齐方式
                                text_obj.Alignment = alignment
                            except Exception as e:
                                logger.warning(f"设置文字属性失败: {str(e)}")
                        except Exception as e:
                            logger.error(f"解析TEXT指令失败: {command}, 错误: {str(e)}")
                            continue
                    elif command.startswith("RECTANGLE"):
                        # 处理RECTANGLE指令
                        parts = command.split()
                        if len(parts) >= 5:
                            x1, y1, x2, y2 = float(parts[1]), float(parts[2]), float(parts[3]), float(parts[4])
                            rect = model_space.AddRectangle((x1, y1), (x2, y2))
                            # 设置图层
                            try:
                                rect.Layer = "轮廓线"
                            except Exception as e:
                                logger.warning(f"设置矩形图层失败: {str(e)}")
                except Exception as e:
                    logger.error(f"执行CAD指令失败: {command}, 错误: {str(e)}")
                    continue
            
            # 更新视图
            doc.Application.Update()
            
            # 释放COM资源
            pythoncom.CoUninitialize()
            
            logger.info(f"成功在AutoCAD中绘制了{len(cad_commands)}条CAD指令")
            return True
        except Exception as e:
            logger.error(f"在AutoCAD中绘制失败: {str(e)}")
            return False
    
    def generate_drilling_plan_map(self, drilling_points: List[Dict], 
                                 scale: str = "1:1000", 
                                 include_coordinates: bool = True,
                                 include_elevation: bool = True,
                                 profile_lines: Optional[List[Dict]] = None) -> Dict[str, Any]:
        """
        生成勘探点平面布置图
        
        Args:
            drilling_points: 勘探点数据列表
            scale: 比例尺
            include_coordinates: 是否包含坐标标注
            include_elevation: 是否包含高程标注
            profile_lines: 剖面线数据列表，每个字典包含points和code字段
            
        Returns:
            包含CAD绘图指令的字典
        """
        try:
            # 计算图幅范围
            x_coords = [p.get('x_coordinate', 0) for p in drilling_points if p.get('x_coordinate')]
            y_coords = [p.get('y_coordinate', 0) for p in drilling_points if p.get('y_coordinate')]
            
            if not x_coords or not y_coords:
                logger.warning("缺少有效的坐标数据")
                return {}
            
            min_x, max_x = min(x_coords), max(x_coords)
            min_y, max_y = min(y_coords), max(y_coords)
            
            # 根据比例尺计算图幅尺寸
            scale_factor = self._get_scale_factor(scale)
            width = (max_x - min_x) * scale_factor
            height = (max_y - min_y) * scale_factor
            
            # 生成CAD绘图指令
            cad_commands = []
            
            # 1. 设置图层
            cad_commands.extend(self._setup_layers())
            
            # 2. 绘制图框和标题
            cad_commands.extend(self._draw_title_block("勘探点平面布置图", scale, width, height))
            
            # 3. 绘制坐标网格
            cad_commands.extend(self._draw_coordinate_grid(min_x, max_x, min_y, max_y, scale_factor))
            
            # 4. 绘制勘探点
            for point in drilling_points:
                cad_commands.extend(self._draw_drilling_point(point, min_x, min_y, scale_factor, 
                                                           include_coordinates, include_elevation))
            
            # 5. 绘制图例
            cad_commands.extend(self._draw_legend(drilling_points, width, height))
            
            # 6. 绘制剖面线
            if profile_lines:
                cad_commands.extend(self._draw_profile_lines(profile_lines, min_x, min_y, scale_factor, width, height))
            
            # 7. 绘制建筑物和基础设施
            cad_commands.extend(self._draw_infrastructure(width, height))
            
            # 8. 绘制指北针
            cad_commands.extend(self._draw_compass(width, height))
            
            return {
                'cad_commands': cad_commands,
                'width': width,
                'height': height,
                'scale': scale,
                'point_count': len(drilling_points),
                'profile_line_count': len(profile_lines) if profile_lines else 0
            }
            
        except Exception as e:
            logger.error(f"生成勘探点平面布置图失败: {str(e)}")
            return {}
    
    def generate_geological_profile(self, profile_data: Dict[str, Any],
                                 horizontal_scale: str = "1:500",
                                 vertical_scale: str = "1:200",
                                 include_lens: bool = True,
                                 include_test_data: bool = True) -> Dict[str, Any]:
        """
        生成工程地质剖面图
        
        Args:
            profile_data: 剖面数据
            horizontal_scale: 水平比例尺
            vertical_scale: 垂直比例尺
            include_lens: 是否包含透镜体标注
            include_test_data: 是否包含原位测试数据
            
        Returns:
            包含CAD绘图指令的字典
        """
        try:
            # 提取剖面数据
            profile_line = profile_data.get('profile_line', {})
            strata_data = profile_data.get('strata_data', [])
            test_data = profile_data.get('test_data', [])
            
            # 获取勘探点详细信息
            drilling_points = profile_line.get('drilling_points', [])
            profile_code = profile_line.get('profile_code', '')
            
            # 计算比例尺因子
            h_scale_value = float(horizontal_scale.split(':')[1])
            v_scale_value = float(vertical_scale.split(':')[1])
            
            # 生成CAD绘图指令
            cad_commands = []
            
            # 1. 设置图层 - 使用与set_cad_layers一致的图层定义
            cad_commands.extend([
                "-LAYER NEW Geotech_PouXian COLOR 7 Geotech_PouXian LINEWEIGHT -3 Geotech_PouXian",
                "-LAYER NEW Geotech_SPouXian COLOR 7 Geotech_SPouXian LINETYPE DASHDOT Geotech_SPouXian LINEWEIGHT -3 Geotech_SPouXian",
                "-LAYER NEW Geotech_PouMian COLOR 7 Geotech_PouMian LINEWEIGHT -3 Geotech_PouMian",
                "-LAYER NEW Geotech_ZuanKong COLOR 7 Geotech_ZuanKong LINEWEIGHT -3 Geotech_ZuanKong",
                "-LAYER NEW Geotech_BiaoGuan COLOR 7 Geotech_BiaoGuan LINETYPE DASHED Geotech_BiaoGuan LINEWEIGHT -3 Geotech_BiaoGuan",
                "-LAYER NEW Geotech_QuYang COLOR 7 Geotech_QuYang LINETYPE DASHED Geotech_QuYang LINEWEIGHT -3 Geotech_QuYang",
                "-LAYER NEW Geotech_ShiZiBan COLOR 7 Geotech_ShiZiBan LINETYPE DASHDOT Geotech_ShiZiBan LINEWEIGHT -3 Geotech_ShiZiBan",
                "-LAYER NEW 轮廓线 COLOR 7 轮廓线 LINEWEIGHT 0.3 轮廓线",
                "-LAYER NEW 勘探点 COLOR 7 勘探点 LINEWEIGHT 0.3 勘探点",
                "-LAYER NEW 标注 COLOR 7 标注 LINEWEIGHT 0.3 标注",
                "-LAYER NEW 文字 COLOR 7 文字 LINEWEIGHT 0.3 文字",
                "-LAYER NEW 剖面线 COLOR 7 剖面线 LINEWEIGHT 0.3 剖面线",
                "-LAYER NEW 地层线 COLOR 7 地层线 LINEWEIGHT 0.3 地层线",
                "-LAYER NEW 填充 COLOR 7 填充 LINEWEIGHT 0.3 填充",
                "-LAYER NEW 图例 COLOR 7 图例 LINEWEIGHT 0.3 图例",
                "-LAYER NEW 责任栏 COLOR 7 责任栏 LINEWEIGHT 0.3 责任栏"
            ])
            
            # 2. 计算剖面图实际长度和高度
            # 固定的剖面图内容尺寸
            profile_content_width = 260.0  # 剖面图主体内容宽度
            profile_content_height = 220.0  # 剖面图主体内容高度
            
            # 根据用户要求调整图框大小
            # 图框宽度 = 剖面图长度 + 3cm (30mm)
            # 图框高度 = 剖面图高度 + 5cm (50mm)
            width = profile_content_width + 30.0
            height = profile_content_height + 50.0
            
            # 3. 绘制图框
            cad_commands.append(f"RECTANGLE 0,0 {width},{height}")
            
            # 3. 绘制标题和比例尺
            # 工程名称 - 使用更大的字体，更靠上的位置
            cad_commands.append(f"TEXT {width/2},{height-30} '工程地质剖面图' CENTER")
            # 剖面编号 - 更靠近标题
            cad_commands.append(f"TEXT {width/2},{height-45} '{profile_code}' CENTER")
            # 比例尺 - 位置调整到标题右侧
            cad_commands.append(f"TEXT {width-120},{height-40} '比例尺: 水平 {horizontal_scale} 垂直 {vertical_scale}' RIGHT")
            
            # 4. 绘制图例
            # 使用新的图例绘制方法，生成剖面图图例
            cad_commands.extend(self._draw_legend(is_profile=True))
            
            # 5. 绘制钻孔和剖面线
            if drilling_points:
                # 固定的剖面图主体内容尺寸
                total_width = 260.0  # 剖面图主体宽度
                drawing_height = 220.0  # 剖面图主体高度
                
                # 计算居中位置
                center_x = width / 2
                center_y = height / 2
                
                # 计算钻孔起始x位置 - 居中
                start_x = center_x - total_width / 2
                # 计算y轴原点（底部高程对应的y坐标） - 居中
                y_origin = center_y - drawing_height / 2
                
                # 计算每个钻孔的x位置（等间距排列）
                if len(drilling_points) > 1:
                    spacing = total_width / (len(drilling_points) - 1)
                else:
                    spacing = 0.0
                # 计算最高和最低高程
                max_elevation = max([p.get('elevation', 0.0) for p in drilling_points])
                min_elevation = min([p.get('elevation', 0.0) - p.get('final_depth', 0.0) for p in drilling_points])
                
                # 调整高程范围，确保有足够的上下空间
                top_elevation = max_elevation + 5.0
                bottom_elevation = min_elevation - 5.0
                
                # 计算垂直方向的绘图范围
                elevation_range = top_elevation - bottom_elevation
                y_scale = drawing_height / elevation_range
                
                # 计算y坐标的转换函数
                def elevation_to_y(elevation):
                    return y_origin + (top_elevation - elevation) * y_scale
                
                # 绘制红色立柱标尺
                # 左侧立柱
                left_ruler_x = 30.0
                cad_commands.append(f"LINE {left_ruler_x},{y_origin} {left_ruler_x},{y_origin+drawing_height}")
                # 右侧立柱
                right_ruler_x = start_x + total_width + 50.0
                cad_commands.append(f"LINE {right_ruler_x},{y_origin} {right_ruler_x},{y_origin+drawing_height}")
                
                # 绘制高程标注
                # 高程标注标题
                cad_commands.append(f"TEXT {left_ruler_x-40},{y_origin+drawing_height+10} '高程 (m)' RIGHT")
                cad_commands.append(f"TEXT {left_ruler_x-40},{y_origin+drawing_height} '（黄海高程系）' RIGHT")
                
                # 计算高程标注间隔
                if elevation_range > 50:
                    elevation_step = 10.0
                elif elevation_range > 20:
                    elevation_step = 5.0
                else:
                    elevation_step = 2.0
                
                # 计算起始高程（向上取整到elevation_step的倍数）
                start_elev = int(top_elevation / elevation_step) * elevation_step
                
                # 绘制高程线和标注
                for elevation in [start_elev - i * elevation_step for i in range(int((start_elev - bottom_elevation) / elevation_step) + 2)]:
                    y = elevation_to_y(elevation)
                    if y < y_origin - 10 or y > y_origin + drawing_height + 10:
                        continue
                    
                    # 绘制高程线
                    cad_commands.append(f"LINE {left_ruler_x},{y} {right_ruler_x},{y}")
                    # 左侧高程标注
                    cad_commands.append(f"TEXT {left_ruler_x-10},{y} '{elevation:.2f}' RIGHT")
                    # 右侧高程标注
                    cad_commands.append(f"TEXT {right_ruler_x+10},{y} '{elevation:.2f}' LEFT")
                
                # 绘制钻孔和孔口高程
                for i, point in enumerate(drilling_points):
                    # 钻孔x位置
                    x = start_x + i * spacing
                    # 孔口高程
                    elevation = point.get('elevation', 0.0)
                    # 终孔深度
                    final_depth = point.get('final_depth', 0.0)
                    # 孔底高程
                    bottom_elevation = elevation - final_depth
                    # 钻孔编号
                    point_code = point.get('point_code', '')
                    # 稳定地下水位
                    water_level = point.get('water_level', None) or point.get('stable_water_level', None)
                    
                    # 计算y坐标
                    top_y = elevation_to_y(elevation)
                    bottom_y = elevation_to_y(bottom_elevation)
                    
                    # 绘制钻孔竖线
                    # 设置线宽为0.8mm
                    cad_commands.append(f"LWEIGHT 0.8")
                    cad_commands.append(f"LINE {x},{top_y} {x},{bottom_y}")
                    # 重置线宽
                    cad_commands.append(f"LWEIGHT")
                    
                    # 绘制中间水平直线（连接左右标注）
                    mid_y = (top_y + bottom_y) / 2
                    cad_commands.append(f"LINE {x-10},{mid_y} {x+10},{mid_y}")
                    
                    # 绘制钻孔编号
                    cad_commands.append(f"TEXT {x},{top_y+20} '{point_code}' CENTER")
                    
                    # 绘制孔口高程
                    cad_commands.append(f"TEXT {x-20},{top_y+5} '{elevation:.2f}' RIGHT")
                    
                    # 绘制终孔深度
                    cad_commands.append(f"TEXT {x+20},{bottom_y-5} '{final_depth:.2f}' LEFT")
                    
                    # 绘制稳定地下水位
                    if water_level is not None and water_level > 0:
                        water_elevation = elevation - water_level
                        water_y = elevation_to_y(water_elevation)
                        # 绘制水位线
                        cad_commands.append(f"LINE {x-15},{water_y} {x+15},{water_y}")
                        # 绘制水位标注
                        cad_commands.append(f"TEXT {x+20},{water_y-5} '{water_level:.2f}' LEFT")
            
            # 6. 绘制地层界线和填充
            # 遍历每个地层，绘制地层界线和填充
            for stratum in strata_data:
                stratum_code = stratum.get('stratum_code', '')
                stratum_name = stratum.get('stratum_name', '')
                
                # 计算地层在每个钻孔中的深度
                stratum_depths = []
                for i, point in enumerate(drilling_points):
                    x = start_x + i * spacing
                    # 查找该钻孔中该地层的深度
                    strata_data_in_point = point.get('strata_data', [])
                    for s in strata_data_in_point:
                        if s.get('stratum_code') == stratum_code:
                            top_elevation = s.get('top_elevation', 0.0)
                            bottom_elevation = s.get('bottom_elevation', 0.0)
                            stratum_depths.append({
                                'x': x,
                                'top_elevation': top_elevation,
                                'bottom_elevation': bottom_elevation
                            })
                            break
                
                # 绘制地层界线
                if stratum_depths:
                    # 绘制顶部界线
                    top_points = []
                    bottom_points = []
                    
                    for depth in stratum_depths:
                        x = depth['x']
                        # 顶部y坐标
                        top_y = elevation_to_y(depth['top_elevation'])
                        # 底部y坐标
                        bottom_y = elevation_to_y(depth['bottom_elevation'])
                        top_points.append((x, top_y))
                        bottom_points.append((x, bottom_y))
                    
                    # 绘制顶部地层线
                    for i in range(len(top_points) - 1):
                        x1, y1 = top_points[i]
                        x2, y2 = top_points[i+1]
                        cad_commands.append(f"LINE {x1},{y1} {x2},{y2}")
                    
                    # 绘制底部地层线
                    for i in range(len(bottom_points) - 1):
                        x1, y1 = bottom_points[i]
                        x2, y2 = bottom_points[i+1]
                        cad_commands.append(f"LINE {x1},{y1} {x2},{y2}")
                    
                    # 绘制左侧和右侧连接线（封闭地层区域）
                    if top_points and bottom_points:
                        # 左侧连接线
                        cad_commands.append(f"LINE {top_points[0][0]},{top_points[0][1]} {bottom_points[0][0]},{bottom_points[0][1]}")
                        # 右侧连接线
                        cad_commands.append(f"LINE {top_points[-1][0]},{top_points[-1][1]} {bottom_points[-1][0]},{bottom_points[-1][1]}")
                    
                    # 根据地层名称从layer_classification表获取pattern_file
                    pattern_file = None
                    try:
                        conn = sqlite3.connect(self.db_path)
                        cursor = conn.cursor()
                        cursor.execute('''
                            SELECT pattern_file 
                            FROM layer_classification 
                            WHERE layer_name = ?
                        ''', (stratum_name,))
                        result = cursor.fetchone()
                        if result and result[0]:
                            pattern_file = result[0]
                        conn.close()
                    except Exception as e:
                        logger.error(f"查询layer_classification表失败: {str(e)}")
                    
                    # 如果找到pattern_file，使用PAT文件中的填充图案
                    if pattern_file and os.path.exists(pattern_file):
                        try:
                            # 解析PAT文件
                            patterns = self.parse_pat_file(pattern_file)
                            if patterns:
                                # 简单起见，我们只使用第一个图案
                                pattern_name = next(iter(patterns.keys()))
                                pattern_definition = patterns[pattern_name]
                                
                                # 绘制PAT图案
                                for i in range(len(top_points) - 1):
                                    x1, y1 = top_points[i]
                                    x2, y2 = top_points[i+1]
                                    bottom_x1, bottom_y1 = bottom_points[i]
                                    bottom_x2, bottom_y2 = bottom_points[i+1]
                                    
                                    # 计算区域尺寸
                                    region_width = x2 - x1
                                    region_height = bottom_y1 - y1
                                    
                                    # 绘制图案
                                    for line_def in pattern_definition:
                                        parts = line_def.strip().split()
                                        if len(parts) < 4:
                                            continue
                                        
                                        try:
                                            # 解析角度、起点坐标、增量坐标
                                            angle = float(parts[0])
                                            x_offset = float(parts[1])
                                            y_offset = float(parts[2])
                                            delta_x = float(parts[3])
                                            delta_y = float(parts[4]) if len(parts) > 4 else 0
                                            
                                            # 计算绘制步数
                                            steps = max(int(region_width / abs(delta_x)), int(region_height / abs(delta_y))) + 2
                                            
                                            # 绘制多条线
                                            for step in range(steps):
                                                # 计算起点和终点
                                                start_x = x1 + (x_offset + step * delta_x) * 0.1  # 缩放因子
                                                start_y = y1 + (y_offset + step * delta_y) * 0.1  # 缩放因子
                                                end_x = start_x + delta_x * 2 * 0.1  # 延长线
                                                end_y = start_y + delta_y * 2 * 0.1  # 延长线
                                                
                                                # 确保线在区域内
                                                if (start_x >= x1 and start_x <= x2) or (end_x >= x1 and end_x <= x2):
                                                    cad_commands.append(f"LINE {start_x},{start_y} {end_x},{end_y}")
                                        except Exception as e:
                                            logger.warning(f"解析图案定义行失败: {str(e)}")
                        except Exception as e:
                            logger.error(f"使用PAT文件填充失败: {str(e)}")
                            # 失败时回退到默认填充
                            pattern_file = None
                    
                    # 如果没有pattern_file或使用失败，使用默认填充图案
                    if not pattern_file:
                        if stratum_name in ['杂填土', '素填土', '人工填土']:
                            # 绘制斜线填充
                            for i in range(len(top_points) - 1):
                                x1, y1 = top_points[i]
                                x2, y2 = top_points[i+1]
                                bottom_x1, bottom_y1 = bottom_points[i]
                                bottom_x2, bottom_y2 = bottom_points[i+1]
                                
                                for j in range(10):
                                    t_x = x1 + (x2 - x1) * (j / 10)
                                    t_y = y1 + (y2 - y1) * (j / 10)
                                    b_x = bottom_x1 + (bottom_x2 - bottom_x1) * (j / 10)
                                    b_y = bottom_y1 + (bottom_y2 - bottom_y1) * (j / 10)
                                    cad_commands.append(f"LINE {t_x},{t_y} {b_x},{b_y}")
                        elif stratum_name in ['粉砂', '细砂', '中砂', '粗砂']:
                            # 绘制点状填充
                            for i in range(len(top_points) - 1):
                                x1, y1 = top_points[i]
                                x2, y2 = top_points[i+1]
                                bottom_y = min(bottom_points[i][1], bottom_points[i+1][1])
                                
                                for j in range(20):
                                    x = x1 + (x2 - x1) * (j / 20)
                                    y = y1 + (bottom_y - y1) * 0.5
                                    cad_commands.append(f"CIRCLE {x},{y} 1")
                        elif stratum_name in ['粉质粘土', '粘土']:
                            # 绘制交叉斜线填充
                            for i in range(len(top_points) - 1):
                                x1, y1 = top_points[i]
                                x2, y2 = top_points[i+1]
                                bottom_x1, bottom_y1 = bottom_points[i]
                                bottom_x2, bottom_y2 = bottom_points[i+1]
                                
                                for j in range(8):
                                    # 正向斜线
                                    t_x = x1 + (x2 - x1) * (j / 8)
                                    t_y = y1 + (y2 - y1) * (j / 8)
                                    b_x = bottom_x1 + (bottom_x2 - bottom_x1) * (j / 8)
                                    b_y = bottom_y1 + (bottom_y2 - bottom_y1) * (j / 8)
                                    cad_commands.append(f"LINE {t_x},{t_y} {b_x},{b_y}")
                                    # 反向斜线
                                    t_x = x2 - (x2 - x1) * (j / 8)
                                    t_y = y2 - (y2 - y1) * (j / 8)
                                    b_x = bottom_x2 - (bottom_x2 - bottom_x1) * (j / 8)
                                    b_y = bottom_y2 - (bottom_y2 - bottom_y1) * (j / 8)
                                    cad_commands.append(f"LINE {t_x},{t_y} {b_x},{b_y}")
                        elif stratum_name in ['圆砾', '卵石']:
                            # 绘制粗颗粒土填充图案
                            for i in range(len(top_points) - 1):
                                x1, y1 = top_points[i]
                                x2, y2 = top_points[i+1]
                                bottom_y = min(bottom_points[i][1], bottom_points[i+1][1])
                                
                                for j in range(10):
                                    x = x1 + (x2 - x1) * (j / 10)
                                    y = y1 + (bottom_y - y1) * 0.5
                                    cad_commands.append(f"CIRCLE {x},{y} 2")
                    
                    # 标注地层代号和名称
                    if stratum_depths:
                        mid_x = stratum_depths[len(stratum_depths)//2]['x']
                        mid_y = (stratum_depths[len(stratum_depths)//2]['top_elevation'] + 
                                 stratum_depths[len(stratum_depths)//2]['bottom_elevation']) / 2
                        mid_y = elevation_to_y(mid_y)
                        # 绘制地层编号
                        cad_commands.append(f"TEXT {mid_x},{mid_y} '{stratum_code}' CENTER")
                        # 绘制地层名称，位置在编号下方
                        cad_commands.append(f"TEXT {mid_x},{mid_y-5} '{stratum_name}' CENTER")
            
            # 7. 绘制原位测试数据
            if include_test_data and test_data:
                for test in test_data:
                    test_type = test.get('test_type', '')
                    depth = test.get('depth', 0.0)
                    value = test.get('value', 0.0)
                    point_code = test.get('point_code', '')
                    
                    # 查找钻孔位置
                    for i, point in enumerate(drilling_points):
                        if point.get('point_code') == point_code:
                            x = start_x + i * spacing
                            # 计算y坐标
                            elevation = point.get('elevation', 0.0) - depth
                            y = elevation_to_y(elevation)
                            
                            # 使用新的方法绘制测试点符号
                            test_commands = self._draw_profile_point(
                                point,
                                x + 5,  # 偏移5单位，避免与钻孔线重叠
                                y,
                                test_type,
                                value
                            )
                            cad_commands.extend(test_commands)
                            break
                    else:
                        continue
            
            # 8. 绘制剖面图底部标注栏
            # 标注栏位置和尺寸
            label_bar_x1 = 20
            label_bar_y1 = 20
            label_bar_x2 = width - 20
            label_bar_y2 = y_origin - 20
            
            # 绘制标注栏边框
            cad_commands.append(f"RECTANGLE {label_bar_x1},{label_bar_y1} {label_bar_x2},{label_bar_y2}")
            
            # 绘制分隔线
            # 垂直分隔线
            div1_x = label_bar_x1 + 100
            div2_x = label_bar_x2 - 200
            div3_x = label_bar_x2 - 100
            cad_commands.append(f"LINE {div1_x},{label_bar_y1} {div1_x},{label_bar_y2}")
            cad_commands.append(f"LINE {div2_x},{label_bar_y1} {div2_x},{label_bar_y2}")
            cad_commands.append(f"LINE {div3_x},{label_bar_y1} {div3_x},{label_bar_y2}")
            
            # 水平分隔线
            div_y = (label_bar_y1 + label_bar_y2) / 2
            cad_commands.append(f"LINE {label_bar_x1},{div_y} {label_bar_x2},{div_y}")
            
            # 填充标注内容
            # 工程名称
            cad_commands.append(f"TEXT {label_bar_x1+5},{label_bar_y2-15} '工程名称' LEFT")
            cad_commands.append(f"TEXT {label_bar_x1+5},{div_y-15} '勘探单位' LEFT")
            # 剖面编号
            cad_commands.append(f"TEXT {div1_x+5},{label_bar_y2-15} '剖面编号' LEFT")
            cad_commands.append(f"TEXT {div1_x+5},{div_y-15} '编制日期' LEFT")
            # 比例尺
            cad_commands.append(f"TEXT {div2_x+5},{label_bar_y2-15} '比例尺' LEFT")
            cad_commands.append(f"TEXT {div2_x+5},{div_y-15} '水平 {horizontal_scale} 垂直 {vertical_scale}' LEFT")
            # 编制人和审核人
            cad_commands.append(f"TEXT {div3_x+5},{label_bar_y2-15} '编制人' LEFT")
            cad_commands.append(f"TEXT {div3_x+5},{div_y-15} '审核人' LEFT")
            
            return {
                'cad_commands': cad_commands,
                'horizontal_scale': horizontal_scale,
                'vertical_scale': vertical_scale,
                'strata_count': len(strata_data),
                'test_count': len(test_data),
                'width': width,
                'height': height
            }
            
        except Exception as e:
            logger.error(f"生成工程地质剖面图失败: {str(e)}")
            return {}
    
    def generate_borehole_columnar_from_template(self, borehole_data: Dict[str, Any],
                                 scale: str = "1:100") -> bool:
        """
        基于模板生成钻孔柱状图
        
        Args:
            borehole_data: 钻孔数据
            scale: 比例尺
            
        Returns:
            bool: 是否生成成功
        """
        try:
            # 连接到AutoCAD
            import win32com.client
            import pythoncom
            
            # 设置COM线程模型
            pythoncom.CoInitialize()
            
            try:
                # 尝试获取正在运行的AutoCAD实例
                acad = win32com.client.GetActiveObject("AutoCAD.Application")
                logger.info("成功连接到正在运行的AutoCAD实例")
            except Exception as e:
                logger.error(f"无法获取正在运行的AutoCAD实例: {str(e)}")
                # 尝试启动AutoCAD
                acad = win32com.client.DispatchEx("AutoCAD.Application")
                logger.info("成功启动AutoCAD实例")
            
            # 确保AutoCAD可见
            acad.Visible = True
            
            # 获取当前文档或创建新文档
            try:
                if acad.Documents.Count == 0:
                    doc = acad.Documents.Add()
                    logger.info("创建了新的AutoCAD文档")
                else:
                    doc = acad.ActiveDocument
                    logger.info("获取了当前AutoCAD文档")
            except Exception as e:
                logger.error(f"无法获取或创建AutoCAD文档: {str(e)}")
                raise Exception(f"无法获取或创建AutoCAD文档: {str(e)}")
            
            # 在绘制前设置CAD图层和文字样式
            logger.info("开始设置CAD图层和文字样式...")
            self.set_cad_layers(doc)
            self.set_cad_text_styles(doc)
            logger.info("CAD图层和文字样式设置完成")
            
            # 获取模型空间
            model_space = doc.ModelSpace
            
            # 提取钻孔数据
            borehole_info = borehole_data.get('borehole_info', {})
            strata_data = borehole_data.get('strata_data', [])
            drill_code = borehole_info.get('drill_code', 'ZK-001')
            total_depth = borehole_info.get('total_depth', 30.0)
            
            # 模板参数
            COLUMN_WIDTH = 8.341232265188715  # 从模板中提取的列宽
            START_X = 0.0
            START_Y = 27.0
            END_Y = -185.0
            SCALE = 100  # 1:100比例尺
            
            # 绘制标题
            try:
                title_text = model_space.AddText(f"钻孔柱状图 - {drill_code}", (46.124366561630865, START_Y+10), 3.5)
                title_text.Layer = "ZZT_TC"
                title_text.StyleName = "BODYTITLE"
                title_text.Alignment = 0  # 居中对齐
            except Exception as e:
                logger.warning(f"绘制标题失败: {str(e)}")
            
            # 绘制比例尺
            try:
                scale_text = model_space.AddText("1:100", (48.331461588774516, START_Y-5), 1.4171760427951814)
                scale_text.Layer = "ZZT_TC"
                scale_text.StyleName = "BODYTITLE"
            except Exception as e:
                logger.warning(f"绘制比例尺失败: {str(e)}")
            
            # 绘制表头
            column_headers = [
                "地层编号", "时代成因", "层底高程(m)", "层底深度(m)", 
                "分层厚度(m)", "柱状图", "岩土名称及其特征", 
                "取样", "标贯击数(击)", "容许承载力", "极限侧阻力", "稳定水位"
            ]
            
            # 根据模板设置列宽和位置
            column_positions = [
                (0.0, 8.341232265188715),      # 地层编号
                (8.341232265188715, 16.68246453037743),  # 时代成因
                (16.68246453037743, 25.023696795566146),  # 层底高程
                (25.023696795566146, 33.36492906075486),  # 层底深度
                (33.36492906075486, 41.706161325943576),  # 分层厚度
                (41.706161325943576, 58.388625856321006),  # 柱状图
                (58.388625856321006, 105.09952972330541),  # 岩土描述
                (105.09952972330541, 117.61137812108848),  # 取样
                (117.61137812108848, 130.12322651887155),  # 标贯击数
                (130.12322651887155, 146.805691049249),  # 容许承载力
                (146.805691049249, 163.48815557962644),  # 极限侧阻力
                (163.48815557962644, 176.00000397740948)   # 稳定水位
            ]
            
            # 绘制表头
            for i, (header, (start_x, end_x)) in enumerate(zip(column_headers, column_positions)):
                try:
                    # 绘制表头文字
                    mid_x = (start_x + end_x) / 2
                    header_text = model_space.AddText(header, (mid_x, START_Y), 2.700000047683716)
                    header_text.Layer = "ZZT_TC"
                    header_text.StyleName = "BODYTITLE"
                    header_text.Alignment = 0  # 居中对齐
                except Exception as e:
                    logger.warning(f"绘制表头 {header} 失败: {str(e)}")
            
            # 绘制垂直线分隔
            for i, (start_x, end_x) in enumerate(column_positions):
                try:
                    # 绘制垂直线
                    line = model_space.AddLine((start_x, START_Y), (start_x, END_Y))
                    line.Layer = "ZZT_TC"
                except Exception as e:
                    logger.warning(f"绘制垂直线 {i} 失败: {str(e)}")
            
            # 绘制最后一条垂直线
            try:
                last_line = model_space.AddLine((176.00000397740948, START_Y), (176.00000397740948, END_Y))
                last_line.Layer = "ZZT_TC"
            except Exception as e:
                logger.warning(f"绘制最后一条垂直线失败: {str(e)}")
            
            # 绘制地层
            current_depth = 0.0
            for stratum in strata_data:
                top_depth = stratum.get('top_depth', current_depth)
                bottom_depth = stratum.get('bottom_depth', current_depth + 1.0)
                stratum_code = stratum.get('stratum_code', '')
                stratum_name = stratum.get('stratum_name', '')
                epoch = stratum.get('epoch', '')
                genesis = stratum.get('genesis', '')
                description = stratum.get('description', '')
                
                # 计算地层在CAD中的位置
                stratum_height = (bottom_depth - top_depth) * SCALE / 1000.0  # 转换为CAD单位
                stratum_y = START_Y - top_depth * SCALE / 1000.0
                
                # 绘制地层线
                try:
                    # 绘制层顶线
                    top_line = model_space.AddLine((START_X, stratum_y), (176.00000397740948, stratum_y))
                    top_line.Layer = "ZZT_TC"
                    
                    # 绘制层底线
                    bottom_line = model_space.AddLine((START_X, stratum_y - stratum_height), (176.00000397740948, stratum_y - stratum_height))
                    bottom_line.Layer = "ZZT_TC"
                except Exception as e:
                    logger.warning(f"绘制地层线失败: {str(e)}")
                
                # 填充地层
                try:
                    # 创建填充边界
                    points = [
                        (41.706161325943576, stratum_y),
                        (58.388625856321006, stratum_y),
                        (58.388625856321006, stratum_y - stratum_height),
                        (41.706161325943576, stratum_y - stratum_height),
                        (41.706161325943576, stratum_y)
                    ]
                    
                    # 创建多段线
                    polyline = model_space.AddLightWeightPolyline(points)
                    polyline.Layer = "ZZT_TC"
                    polyline.Closed = True
                    
                    # 创建填充
                    hatch = model_space.AddHatch(0, "ANSI31", True)
                    hatch.Layer = "ZZT_TC"
                    hatch.AppendOuterLoop(polyline)
                    hatch.Evaluate()
                except Exception as e:
                    logger.warning(f"绘制地层填充失败: {str(e)}")
                
                # 标注地层信息
                try:
                    # 地层编号
                    code_text = model_space.AddText(stratum_code, (4.170616132594358, stratum_y - stratum_height / 2), 2.5)
                    code_text.Layer = "ZZT_TC"
                    code_text.StyleName = "BODYCONTENT"
                    code_text.Alignment = 0  # 居中对齐
                    
                    # 时代成因
                    epoch_text = model_space.AddText(f"{epoch}{genesis}", (12.51184839778307, stratum_y - stratum_height / 2), 2.5)
                    epoch_text.Layer = "ZZT_TC"
                    epoch_text.StyleName = "BODYCONTENT"
                    epoch_text.Alignment = 0  # 居中对齐
                    
                    # 层底高程（假设孔口高程为2153.220）
                    elevation = 2153.220 - bottom_depth
                    elevation_text = model_space.AddText(f"{elevation:.3f}", (20.85308315820617, stratum_y - stratum_height / 2), 2.0999999046325684)
                    elevation_text.Layer = "ZZT_TC"
                    elevation_text.StyleName = "BODYCONTENT"
                    elevation_text.Alignment = 0  # 居中对齐
                    
                    # 层底深度
                    depth_text = model_space.AddText(f"{bottom_depth:.2f}", (29.1942839281604, stratum_y - stratum_height / 2), 2.0999999046325684)
                    depth_text.Layer = "ZZT_TC"
                    depth_text.StyleName = "BODYCONTENT"
                    depth_text.Alignment = 0  # 居中对齐
                    
                    # 分层厚度
                    thickness = bottom_depth - top_depth
                    thickness_text = model_space.AddText(f"{thickness:.2f}", (37.53551619334912, stratum_y - stratum_height / 2), 2.0999999046325684)
                    thickness_text.Layer = "ZZT_TC"
                    thickness_text.StyleName = "BODYCONTENT"
                    thickness_text.Alignment = 0  # 居中对齐
                    
                    # 岩土描述
                    desc_text = model_space.AddText(description, (83.0, stratum_y - stratum_height / 2), 2.5)
                    desc_text.Layer = "ZZT_TC"
                    desc_text.StyleName = "BODYCONTENT"
                except Exception as e:
                    logger.warning(f"标注地层信息失败: {str(e)}")
                
                current_depth = bottom_depth
            
            # 绘制钻孔深度
            try:
                depth_text = model_space.AddText(f"孔深: {total_depth:.2f}m", (176.00000397740948+5, END_Y+10), 2.5)
                depth_text.Layer = "ZZT_TC"
                depth_text.StyleName = "BODYCONTENT"
            except Exception as e:
                logger.warning(f"绘制钻孔深度失败: {str(e)}")
            
            # 更新视图
            doc.Application.Update()
            
            # 释放COM资源
            pythoncom.CoUninitialize()
            
            logger.info(f"成功生成钻孔柱状图: {drill_code}")
            return True
            
        except Exception as e:
            logger.error(f"生成钻孔柱状图失败: {str(e)}")
            return False
    
    def _get_scale_factor(self, scale: str) -> float:
        """获取比例尺因子"""
        try:
            # 解析比例尺字符串，如"1:1000"
            parts = scale.split(':')
            if len(parts) == 2:
                denominator = float(parts[1])
                # 比例尺因子 = 1000.0 / 比例尺分母
                # 例如：1:200比例尺，因子为1000/200=5.0，实际1.5米=CAD中7.5单位
                return 1000.0 / denominator
        except:
            pass
        return 1.0  # 默认比例
    
    def _get_page_size(self, page_size: str) -> Tuple[float, float]:
        """获取图幅尺寸（毫米）"""
        sizes = {
            "A4竖向": (210, 297),
            "A4横向": (297, 210),
            "A3竖向": (297, 420),
            "A3横向": (420, 297)
        }
        return sizes.get(page_size, (210, 297))  # 默认A4竖向
    
    def parse_pat_file(self, pat_file_path):
        """
        解析 PAT 文件，提取图案定义
        
        Args:
            pat_file_path: PAT 文件路径
            
        Returns:
            dict: 图案定义字典，格式为 {pattern_name: pattern_definition}
        """
        patterns = {}
        try:
            with open(pat_file_path, 'r') as f:
                content = f.read()
                
            # 按行解析 PAT 文件
            lines = content.strip().split('\n')
            current_pattern = None
            current_definition = []
            
            for line in lines:
                line = line.strip()
                if not line or line.startswith(';'):
                    continue
                
                # 图案名称行以 * 开头
                if line.startswith('*'):
                    # 保存之前的图案
                    if current_pattern:
                        patterns[current_pattern] = current_definition
                    
                    # 解析新图案名称
                    pattern_info = line[1:].split(',', 1)
                    if len(pattern_info) >= 1:
                        current_pattern = pattern_info[0].strip()
                        current_definition = []
                elif current_pattern:
                    # 解析图案定义行
                    current_definition.append(line)
            
            # 保存最后一个图案
            if current_pattern:
                patterns[current_pattern] = current_definition
                
        except Exception as e:
            logger.error(f"解析 PAT 文件失败: {str(e)}")
        
        return patterns
    
    def set_cad_layers(self, doc):
        """
        根据嵌入的图层数据设置AutoCAD图层
        
        Args:
            doc: AutoCAD文档对象
        """
        import logging
        
        # 直接嵌入图层数据，包含剖面图所需图层
        layers_data = [
            {
                "Name": "0",
                "Color": 7,
                "LineWeight": -3,
                "Linetype": "Continuous",
                "PlotStyleName": "Color_7",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_PouXian",
                "Color": 7,
                "LineWeight": -3,
                "Linetype": "Continuous",
                "PlotStyleName": "Color_7",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_SPouXian",
                "Color": 7,
                "LineWeight": -3,
                "Linetype": "DASHDOT",
                "PlotStyleName": "Color_7",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_PouMian",
                "Color": 7,
                "LineWeight": -3,
                "Linetype": "Continuous",
                "PlotStyleName": "Color_7",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_ZuanKong",
                "Color": 7,
                "LineWeight": -3,
                "Linetype": "Continuous",
                "PlotStyleName": "Color_7",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_BiaoGuan",
                "Color": 7,
                "LineWeight": -3,
                "Linetype": "DASHED",
                "PlotStyleName": "Color_7",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_QuYang",
                "Color": 7,
                "LineWeight": -3,
                "Linetype": "DASHED",
                "PlotStyleName": "Color_7",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_ShiZiBan",
                "Color": 7,
                "LineWeight": -3,
                "Linetype": "DASHDOT",
                "PlotStyleName": "Color_7",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_Hatch",
                "Color": 7,
                "LineWeight": -3,
                "Linetype": "Continuous",
                "PlotStyleName": "Color_7",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_ShuiWei",
                "Color": 7,
                "LineWeight": -3,
                "Linetype": "HIDDEN",
                "PlotStyleName": "Color_7",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_WenZi",
                "Color": 7,
                "LineWeight": -3,
                "Linetype": "Continuous",
                "PlotStyleName": "Color_7",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_TuLi",
                "Color": 7,
                "LineWeight": -3,
                "Linetype": "Continuous",
                "PlotStyleName": "Color_7",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_DiMianXian",
                "Color": 7,
                "LineWeight": -3,
                "Linetype": "Continuous",
                "PlotStyleName": "Color_7",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_JingTan",
                "Color": 7,
                "LineWeight": -3,
                "Linetype": "DASHDOT",
                "PlotStyleName": "Color_7",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_DongTan",
                "Color": 7,
                "LineWeight": -3,
                "Linetype": "DASHDOTX2",
                "PlotStyleName": "Color_7",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_TuKuang",
                "Color": 7,
                "LineWeight": -3,
                "Linetype": "Continuous",
                "PlotStyleName": "Color_7",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_TLTuKuang",
                "Color": 7,
                "LineWeight": -3,
                "Linetype": "Continuous",
                "PlotStyleName": "Color_7",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_Temp",
                "Color": 6,
                "LineWeight": -3,
                "Linetype": "DASHED",
                "PlotStyleName": "Color_6",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_QingJiao",
                "Color": 7,
                "LineWeight": -3,
                "Linetype": "DASHDOT",
                "PlotStyleName": "Color_7",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_TCBH",
                "Color": 7,
                "LineWeight": -3,
                "Linetype": "Continuous",
                "PlotStyleName": "Color_7",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_FHFH",
                "Color": 7,
                "LineWeight": -3,
                "Linetype": "HIDDEN",
                "PlotStyleName": "Color_7",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_SDYX",
                "Color": 7,
                "LineWeight": -3,
                "Linetype": "DASHED",
                "PlotStyleName": "Color_7",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_WXP",
                "Color": 1,
                "LineWeight": -3,
                "Linetype": "Continuous",
                "PlotStyleName": "Color_1",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_Grid",
                "Color": 7,
                "LineWeight": -3,
                "Linetype": "HIDDEN",
                "PlotStyleName": "Color_7",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_FengHuaDai",
                "Color": 7,
                "LineWeight": -3,
                "Linetype": "DASHED",
                "PlotStyleName": "Color_7",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_DiZhiTuXing",
                "Color": 7,
                "LineWeight": -3,
                "Linetype": "DASHDOT",
                "PlotStyleName": "Color_7",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            },
            {
                "Name": "Geotech_Explan",
                "Color": 7,
                "LineWeight": -3,
                "Linetype": "Continuous",
                "PlotStyleName": "Color_7",
                "On": None,
                "Frozen": None,
                "Locked": None,
                "Plottable": True
            }
        ]
        
        try:
            # 遍历图层数据，创建或修改图层
            for layer_data in layers_data:
                # 检查图层是否已存在
                layer_name = layer_data["Name"]
                try:
                    # 尝试获取图层
                    layer = doc.Layers.Item(layer_name)
                    logger.info(f"图层 {layer_name} 已存在，更新其属性")
                except Exception:
                    # 图层不存在，创建新图层
                    layer = doc.Layers.Add(layer_name)
                    logger.info(f"创建新图层: {layer_name}")
                
                # 设置图层属性
                # 设置颜色
                if "Color" in layer_data:
                    layer.Color = layer_data["Color"]
                # 设置线宽
                if "LineWeight" in layer_data:
                    layer.LineWeight = layer_data["LineWeight"]
                # 设置线型
                if "Linetype" in layer_data:
                    linetype = layer_data["Linetype"]
                    # 确保线型已加载
                    if linetype != "ByLayer" and linetype != "ByBlock" and linetype != "Continuous":
                        # 检查线型是否已加载
                        linetype_found = False
                        for linetype_obj in doc.Linetypes:
                            if linetype_obj.Name == linetype:
                                linetype_found = True
                                break
                        # 如果线型未加载，尝试从ACAD.LIN文件加载
                        if not linetype_found:
                            try:
                                doc.Linetypes.Load(linetype, "acad.lin")
                                logger.info(f"加载线型: {linetype}")
                            except Exception as e:
                                logger.warning(f"无法加载线型 {linetype}: {str(e)}")
                                continue
                    # 设置图层线型
                    layer.Linetype = linetype
        except Exception as e:
            logger.error(f"设置CAD图层失败: {str(e)}")
    
    def set_cad_text_styles(self, doc):
        """
        设置AutoCAD文字样式
        
        Args:
            doc: AutoCAD文档对象
        """
        try:
            # 定义需要的文字样式
            text_styles = [
                {
                    "Name": "Geotech_FONT",
                    "FontFile": "simhei.shx",
                    "BigFontFile": "gbcbig.shx",
                    "Height": 0.0,
                    "Width": 0.8
                }
            ]
            
            for style_data in text_styles:
                style_name = style_data["Name"]
                try:
                    # 尝试获取文字样式
                    style = doc.TextStyles.Item(style_name)
                    logger.info(f"文字样式 {style_name} 已存在，更新其属性")
                except Exception:
                    # 文字样式不存在，创建新样式
                    style = doc.TextStyles.Add(style_name)
                    logger.info(f"创建新文字样式: {style_name}")
                
                # 设置文字样式属性
                if "FontFile" in style_data:
                    style.FontFile = style_data["FontFile"]
                if "BigFontFile" in style_data:
                    style.BigFontFile = style_data["BigFontFile"]
                if "Height" in style_data:
                    style.Height = style_data["Height"]
                if "Width" in style_data:
                    style.Width = style_data["Width"]
        except Exception as e:
            logger.error(f"设置CAD文字样式失败: {str(e)}")
    
    def _setup_layers(self) -> List[str]:
        """
        设置CAD图层
        
        Returns:
            List[str]: CAD图层设置指令
        """
        # 简化图层设置，只创建必要的图层
        layers = [
            "轮廓线",
            "勘探点",
            "标注",
            "文字",
            "剖面线",
            "地层线",
            "填充",
            "图例",
            "责任栏"
        ]
        
        commands = []
        for layer in layers:
            commands.append(f"-LAYER NEW {layer} COLOR 7 {layer} LINEWEIGHT 0.3 {layer}")
        
        return commands
    
    def _draw_title_block(self, title: str, scale: str, width: float, height: float) -> List[str]:
        """
        绘制图框和标题
        
        Args:
            title: 图名
            scale: 比例尺
            width: 图幅宽度
            height: 图幅高度
            
        Returns:
            List[str]: CAD绘图指令
        """
        commands = []
        
        # 绘制图框
        commands.append(f"RECTANGLE 0,0 {width},{height}")
        
        # 绘制标题
        commands.append(f"TEXT {width/2},{height-20} '{title}' CENTER")
        
        # 绘制比例尺
        commands.append(f"TEXT {width-100},{height-30} '比例尺: {scale}' RIGHT")
        
        return commands
    
    def _draw_coordinate_grid(self, min_x: float, max_x: float, min_y: float, max_y: float, scale_factor: float) -> List[str]:
        """
        绘制坐标网格
        
        Args:
            min_x: 最小x坐标
            max_x: 最大x坐标
            min_y: 最小y坐标
            max_y: 最大y坐标
            scale_factor: 比例尺因子
            
        Returns:
            List[str]: CAD绘图指令
        """
        commands = []
        
        # 简化坐标网格绘制，实际项目中应根据需要调整
        return commands
    
    def _draw_drilling_point(self, point: Dict, min_x: float, min_y: float, scale_factor: float, 
                          include_coordinates: bool, include_elevation: bool) -> List[str]:
        """
        绘制勘探点
        
        Args:
            point: 勘探点数据
            min_x: 最小x坐标
            min_y: 最小y坐标
            scale_factor: 比例尺因子
            include_coordinates: 是否包含坐标标注
            include_elevation: 是否包含高程标注
            
        Returns:
            List[str]: CAD指令列表
        """
        commands = []
        return commands
    
    def _draw_legend(self, *args, **kwargs) -> List[str]:
        """
        绘制图例
        
        Args:
            args: 可变参数
            kwargs: 关键字参数
            
        Returns:
            List[str]: CAD指令列表
        """
        commands = []
        return commands
    
    def _draw_profile_point(self, point: Dict, x: float, y: float, test_type: str, value: float) -> List[str]:
        """
        绘制剖面图测试点
        
        Args:
            point: 勘探点数据
            x: x坐标
            y: y坐标
            test_type: 测试类型
            value: 测试值
            
        Returns:
            List[str]: CAD指令列表
        """
        commands = []
        # 绘制测试点符号（简单的十字符号）
        commands.append(f"LINE {x-2},{y} {x+2},{y}")
        commands.append(f"LINE {x},{y-2} {x},{y+2}")
        # 绘制测试值
        commands.append(f"TEXT {x+5},{y} '{test_type}: {value}' LEFT")
        return commands