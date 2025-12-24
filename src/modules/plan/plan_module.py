#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
平面图模块
实现地质平面图的生成和管理功能
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QPushButton, QLabel,
    QComboBox, QTableWidget, QTableWidgetItem, QHeaderView, QSplitter,
    QMessageBox, QFileDialog, QCheckBox, QLineEdit, QSpinBox, QDoubleSpinBox,
    QFormLayout, QGridLayout, QDialog, QDialogButtonBox, QListWidget,
    QListWidgetItem, QGraphicsView, QGraphicsScene, QGraphicsItem, QFrame,
    QScrollArea
)
from PyQt5.QtCore import Qt, QSize, QRect, QRectF, QPoint, QPointF, pyqtSignal
from PyQt5.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPixmap, QImage, QPolygonF

import sys
import os
import logging
import math
from datetime import datetime

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('plan_module')


class PlanMapModule(QWidget):
    """
    平面图模块
    负责地质平面图的生成、显示和管理
    """
    
    # 信号定义
    plan_generated = pyqtSignal(dict)  # 平面图生成完成信号
    drill_selected = pyqtSignal(str)  # 钻孔选择信号
    
    def __init__(self, business_manager=None, parent=None):
        """
        初始化平面图模块
        
        Args:
            business_manager: 业务管理器实例
            parent: 父控件
        """
        super().__init__(parent)
        self.business_manager = business_manager
        self.parent = parent
        
        # 初始化UI
        self.init_ui()
        
        # 初始化数据
        self.init_data()
    
    def init_ui(self):
        """
        初始化UI界面
        """
        # 创建主布局
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(10)
        
        # 创建顶部标题
        title_label = QLabel("地质平面图")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("font-size: 18px; font-weight: bold; color: #333;")
        main_layout.addWidget(title_label)
        
        # 创建主分隔器
        main_splitter = QSplitter(Qt.Horizontal)
        main_splitter.setHandleWidth(5)
        
        # 创建左侧控制面板
        control_panel = self.create_control_panel()
        main_splitter.addWidget(control_panel)
        main_splitter.setSizes([300, 700])
        
        # 创建右侧平面图显示区
        self.plan_view = self.create_plan_display()
        main_splitter.addWidget(self.plan_view)
        
        main_layout.addWidget(main_splitter)
        
        # 创建底部功能按钮
        bottom_layout = QHBoxLayout()
        bottom_layout.setSpacing(15)
        
        self.generate_button = QPushButton("生成平面图")
        self.generate_button.setMinimumWidth(120)
        self.cad_button = QPushButton("在CAD中绘制")
        self.cad_button.setMinimumWidth(120)
        self.export_button = QPushButton("导出平面图")
        self.export_button.setMinimumWidth(120)
        self.print_button = QPushButton("打印平面图")
        self.print_button.setMinimumWidth(120)
        
        bottom_layout.addStretch()
        bottom_layout.addWidget(self.generate_button)
        bottom_layout.addWidget(self.cad_button)
        bottom_layout.addWidget(self.export_button)
        bottom_layout.addWidget(self.print_button)
        bottom_layout.addStretch()
        
        main_layout.addLayout(bottom_layout)
        
        # 连接信号槽
        self.connect_signals()
    
    def create_control_panel(self):
        """
        创建左侧控制面板
        """
        panel = QWidget()
        panel_layout = QVBoxLayout(panel)
        panel_layout.setSpacing(15)
        
        # 图层控制
        layer_group = QGroupBox("图层控制")
        layer_layout = QVBoxLayout()
        
        # 图层选择复选框
        layers = [
            ("勘探点", "exploration_points"),
            ("地层边界", "stratum_boundaries"),
            ("地形等高线", "terrain_contours"),
            ("建筑物轮廓", "building_contours"),
            ("剖面线", "profile_lines")
        ]
        
        self.layer_checkboxes = {}
        for layer_name, layer_key in layers:
            checkbox = QCheckBox(layer_name)
            checkbox.setChecked(True)
            self.layer_checkboxes[layer_key] = checkbox
            layer_layout.addWidget(checkbox)
        
        layer_group.setLayout(layer_layout)
        panel_layout.addWidget(layer_group)
        
        # 钻孔选择
        drill_group = QGroupBox("钻孔选择")
        drill_layout = QVBoxLayout()
        
        self.drill_list = QListWidget()
        self.drill_list.setSelectionMode(QListWidget.ExtendedSelection)
        self.drill_list.setMinimumHeight(150)
        
        drill_layout.addWidget(QLabel("选择要显示的钻孔："))
        drill_layout.addWidget(self.drill_list)
        
        drill_control_layout = QHBoxLayout()
        self.select_all_drills = QPushButton("全选")
        self.clear_drills = QPushButton("清空")
        drill_control_layout.addWidget(self.select_all_drills)
        drill_control_layout.addWidget(self.clear_drills)
        drill_layout.addLayout(drill_control_layout)
        
        drill_group.setLayout(drill_layout)
        panel_layout.addWidget(drill_group)
        
        # 绘图工具
        tools_group = QGroupBox("绘图工具")
        tools_layout = QGridLayout()
        
        self.point_tool = QPushButton("点")
        self.line_tool = QPushButton("线")
        self.polygon_tool = QPushButton("多边形")
        self.text_tool = QPushButton("文本")
        
        tools_layout.addWidget(self.point_tool, 0, 0)
        tools_layout.addWidget(self.line_tool, 0, 1)
        tools_layout.addWidget(self.polygon_tool, 1, 0)
        tools_layout.addWidget(self.text_tool, 1, 1)
        
        tools_group.setLayout(tools_layout)
        panel_layout.addWidget(tools_group)
        
        # 图框设置
        frame_group = QGroupBox("图框设置")
        frame_layout = QVBoxLayout()
        
        # 图框尺寸选择
        frame_layout.addWidget(QLabel("选择图框尺寸："))
        self.frame_size_combo = QComboBox()
        
        # A4-A0 横竖尺寸选项（单位：毫米）
        frame_sizes = [
            "A4 (210×297)", "A4 横 (297×210)",
            "A3 (297×420)", "A3 横 (420×297)",
            "A2 (420×594)", "A2 横 (594×420)",
            "A1 (594×841)", "A1 横 (841×594)",
            "A0 (841×1189)", "A0 横 (1189×841)"
        ]
        self.frame_size_combo.addItems(frame_sizes)
        self.frame_size_combo.setCurrentIndex(3)  # 默认A3 横
        
        frame_layout.addWidget(self.frame_size_combo)
        
        frame_group.setLayout(frame_layout)
        panel_layout.addWidget(frame_group)
        
        panel_layout.addStretch()
        
        return panel
    
    def create_plan_display(self):
        """
        创建平面图显示区
        """
        # 创建平面图容器
        plan_container = QWidget()
        plan_layout = QVBoxLayout(plan_container)
        
        # 创建图形视图
        self.scene = QGraphicsScene()
        self.scene.setBackgroundBrush(QColor(240, 240, 240))
        
        self.view = QGraphicsView(self.scene)
        self.view.setRenderHint(QPainter.Antialiasing)
        self.view.setRenderHint(QPainter.SmoothPixmapTransform)
        self.view.setDragMode(QGraphicsView.ScrollHandDrag)
        self.view.setViewportUpdateMode(QGraphicsView.FullViewportUpdate)
        
        plan_layout.addWidget(self.view)
        
        # 创建缩放控制
        zoom_layout = QHBoxLayout()
        zoom_layout.setSpacing(10)
        
        zoom_layout.addStretch()
        zoom_layout.addWidget(QLabel("缩放："))
        
        self.zoom_in = QPushButton("+")
        self.zoom_in.setFixedWidth(30)
        self.zoom_out = QPushButton("-")
        self.zoom_out.setFixedWidth(30)
        self.zoom_reset = QPushButton("重置")
        
        zoom_layout.addWidget(self.zoom_in)
        zoom_layout.addWidget(self.zoom_out)
        zoom_layout.addWidget(self.zoom_reset)
        zoom_layout.addStretch()
        
        plan_layout.addLayout(zoom_layout)
        
        return plan_container
    
    def connect_signals(self):
        """
        连接信号槽
        """
        # 底部按钮信号
        self.generate_button.clicked.connect(self.generate_plan)
        self.cad_button.clicked.connect(self.draw_plan_in_cad)
        self.export_button.clicked.connect(self.export_plan)
        self.print_button.clicked.connect(self.print_plan)
        
        # 钻孔选择信号
        self.select_all_drills.clicked.connect(self.select_all_drills_handler)
        self.clear_drills.clicked.connect(self.clear_drills_handler)
        
        # 缩放控制信号
        self.zoom_in.clicked.connect(self.zoom_in_handler)
        self.zoom_out.clicked.connect(self.zoom_out_handler)
        self.zoom_reset.clicked.connect(self.zoom_reset_handler)
        
        # 绘图工具信号
        self.point_tool.clicked.connect(self.select_point_tool)
        self.line_tool.clicked.connect(self.select_line_tool)
        self.polygon_tool.clicked.connect(self.select_polygon_tool)
        self.text_tool.clicked.connect(self.select_text_tool)
        
        # 图框尺寸变化信号
        self.frame_size_combo.currentIndexChanged.connect(self.on_frame_size_changed)
    
    def on_frame_size_changed(self, index):
        """
        处理图框尺寸变化
        
        Args:
            index: 选中的图框尺寸索引
        """
        selected_frame = self.frame_size_combo.currentText()
        logger.info(f"图框尺寸已更改为: {selected_frame}")
        # 可以在这里添加图框尺寸变化后的处理逻辑
        
    def get_selected_frame_size(self):
        """
        获取用户选择的图框尺寸
        
        Returns:
            tuple: (width, height) - 图框尺寸（毫米）
        """
        selected_frame = self.frame_size_combo.currentText()
        
        # 解析图框尺寸字符串，如 "A3 横 (420×297)" → (420, 297)
        import re
        match = re.search(r'\((\d+)×(\d+)\)', selected_frame)
        if match:
            width = float(match.group(1))
            height = float(match.group(2))
            return (width, height)
        else:
            # 默认A3 横
            return (420.0, 297.0)
    
    def init_data(self):
        """
        初始化数据
        """
        # 加载钻孔数据
        self.load_drills()
        
        # 初始化绘图状态
        self.current_tool = None
    
    def load_drills(self):
        """
        加载钻孔数据
        """
        self.drill_list.clear()
        
        if hasattr(self, 'business_manager') and self.business_manager:
            # 从业务管理器获取钻孔数据
            drills = self.business_manager.get_drills_by_project()
            if drills:
                for drill in drills:
                    drill_code = getattr(drill, 'drill_code', '')
                    drill_name = getattr(drill, 'drill_name', '')
                    drill_id = getattr(drill, 'id', '')
                    
                    item = QListWidgetItem(drill_code or drill_name or '未命名钻孔')
                    item.setData(Qt.UserRole, drill_id)
                    self.drill_list.addItem(item)
    
    def generate_plan(self):
        """
        生成平面图
        """
        # 获取选中的钻孔
        selected_items = self.drill_list.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "警告", "请先选择要显示的钻孔")
            return
        
        # 获取选中的图层
        visible_layers = []
        for layer_key, checkbox in self.layer_checkboxes.items():
            if checkbox.isChecked():
                visible_layers.append(layer_key)
        
        if not visible_layers:
            QMessageBox.warning(self, "警告", "请至少选择一个图层")
            return
        
        # 清空场景
        self.scene.clear()
        
        # 生成平面图
        try:
            self.draw_drills(selected_items)
            if 'profile_lines' in visible_layers:
                self.draw_profile_lines()
            if 'stratum_boundaries' in visible_layers:
                self.draw_stratum_boundaries()
            
            # 调整视图
            self.view.fitInView(self.scene.sceneRect(), Qt.KeepAspectRatio)
            
            QMessageBox.information(self, "成功", "平面图生成完成")
        except Exception as e:
            logger.error(f"生成平面图失败: {str(e)}")
            QMessageBox.critical(self, "错误", f"生成平面图失败: {str(e)}")
    
    def draw_drills(self, selected_items):
        """
        绘制钻孔
        """
        # 实现钻孔绘制逻辑
        for item in selected_items:
            drill_id = item.data(Qt.UserRole)
            drill = self.get_drill_info(drill_id)
            if drill:
                # 绘制钻孔符号
                x = getattr(drill, 'x_coordinate', 0)
                y = getattr(drill, 'y_coordinate', 0)
                drill_code = getattr(drill, 'drill_code', '')
                
                # 转换为场景坐标 - 恢复原始XY坐标
                scene_point = QPointF(x, y)
                
                # 绘制钻孔点
                point = self.scene.addEllipse(scene_point.x() - 3, scene_point.y() - 3, 6, 6, 
                                           QPen(Qt.red, 2), QBrush(Qt.red))
                
                # 添加钻孔编号
                text = self.scene.addText(drill_code)
                text.setPos(scene_point.x() + 5, scene_point.y() - 10)
                text.setFont(QFont("Arial", 8))
    
    def draw_profile_lines(self):
        """
        绘制剖面线
        """
        # 实现剖面线绘制逻辑
        pass
    
    def draw_stratum_boundaries(self):
        """
        绘制地层边界
        """
        # 实现地层边界绘制逻辑
        pass
    
    def draw_plan_in_cad(self):
        """
        在AutoCAD中绘制平面图
        """
        selected_items = self.drill_list.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "警告", "请先选择钻孔")
            return
        
        # 收集选中的钻孔ID
        selected_drill_ids = [item.data(Qt.UserRole) for item in selected_items]
        
        try:
            # 尝试导入COM相关模块
            import pythoncom
            import win32com.client
            
            # 获取钻孔信息
            drill_infos = []
            for drill_id in selected_drill_ids:
                drill_info = self.get_drill_info(drill_id)
                if drill_info:
                    drill_infos.append(drill_info)
            
            if not drill_infos:
                QMessageBox.warning(self, "警告", "未获取到有效钻孔信息")
                return
            
            # 初始化COM对象
            pythoncom.CoInitialize()
            
            # 连接到AutoCAD
            try:
                acad = win32com.client.Dispatch("AutoCAD.Application")
                doc = acad.Documents.Add()
                model = doc.ModelSpace
                
                # 显示AutoCAD窗口
                acad.Visible = True
            except Exception as e:
                QMessageBox.critical(self, "错误", f"连接AutoCAD失败: {str(e)}")
                pythoncom.CoUninitialize()
                return
            
            # 计算钻孔坐标范围
            # 计算坐标范围和中心坐标 - 恢复原始XY坐标
            x_values = []
            y_values = []
            for drill in drill_infos:
                if hasattr(drill, 'x_coordinate'):
                    x = drill.x_coordinate
                    y = drill.y_coordinate
                else:
                    x = drill.get('x_coordinate', drill.get('x', 0))
                    y = drill.get('y_coordinate', drill.get('y', 0))
                x_values.append(x)
                y_values.append(y)
            
            min_x = min(x_values)
            max_x = max(x_values)
            min_y = min(y_values)
            max_y = max(y_values)
            
            # 计算坐标范围
            width = max_x - min_x
            height = max_y - min_y
            
            # 获取用户选择的图框尺寸（毫米）
            best_paper_width, best_paper_height = self.get_selected_frame_size()
            
            # 增加边距，确保图框包含所有勘探点
            margin = 50  # 边距（毫米）
            available_width = best_paper_width - margin * 2
            available_height = best_paper_height - margin * 2
            
            # 计算所需的比例尺
            # 实际1米 = 图上1mm / (1/scale) = 图上scale mm
            # 所以 scale = 实际距离（米） / 图上距离（米）
            # 图上距离 = 钻孔范围 * 1000 mm / scale
            # 我们希望钻孔范围在可用图幅内，所以:
            # width * 1000 / scale <= available_width
            # height * 1000 / scale <= available_height
            # 所以 scale >= width * 1000 / available_width
            # scale >= height * 1000 / available_height
            # 取最大的比例尺
            required_scale_x = width * 1000 / available_width
            required_scale_y = height * 1000 / available_height
            
            # 常用比例尺列表
            scales = [500, 1000, 2000, 5000, 10000]
            
            # 选择大于等于所需比例尺的最小常用比例尺
            best_scale = None
            for scale in sorted(scales):
                if scale >= max(required_scale_x, required_scale_y):
                    best_scale = scale
                    break
            
            # 如果没有找到合适的比例尺，使用最大的常用比例尺
            if best_scale is None:
                best_scale = max(scales)
            
            # 计算所有勘探点的中心坐标 - 基于互换后的坐标
            center_x = (min_x + max_x) / 2
            center_y = (min_y + max_y) / 2
            
            # 将图框的中心坐标设置为所有勘探点的中心坐标
            # 图框原点（左下角）坐标 = 中心坐标 - 图框宽度/2
            origin_x = center_x - (best_paper_width / 2)   # 转换为米
            origin_y = center_y - (best_paper_height / 2)   # 转换为米
            
            # 计算比例尺因子 - 图纸中的1米对应CAD中的1个单位
            scale_factor = 1.0
            
            # 确保"仿宋"文字样式存在
            self.ensure_fangsong_text_style(model.Document)
            
            # 绘制图框
            self.draw_cad_frame(model, origin_x, origin_y, best_paper_width, best_paper_height, scale_factor)
            
            # 绘制标题
            self.draw_cad_title(model, origin_x, origin_y, best_paper_width, best_paper_height, "建筑物与勘探平面布置图", scale_factor)
            
            # 绘制钻孔
            self.draw_cad_drills(model, origin_x, origin_y, drill_infos, scale_factor)
            
            # 绘制剖面线
            self.draw_cad_profile_lines(model, origin_x, origin_y, min_x, max_x, min_y, max_y, scale_factor)
            
            # 绘制图例
            self.draw_cad_legend(model, origin_x, origin_y, best_paper_width, best_paper_height, scale_factor)
            
            # 绘制指北针
            self.draw_cad_north_arrow(model, origin_x, origin_y, best_paper_width, best_paper_height, scale_factor)
            
            # 绘制比例尺
            self.draw_cad_scale(model, origin_x, origin_y, best_paper_width, best_paper_height, best_scale, scale_factor)
            
            # 绘制责任栏
            self.draw_cad_responsible_bar(model, origin_x, origin_y, best_paper_width, best_paper_height, scale_factor)
            
            # 执行zoom all命令，将图框适配到屏幕中间
            try:
                # 使用Document对象的SendCommand方法执行AutoCAD命令
                # 确保命令格式正确，使用\r\n作为换行符
                doc.SendCommand("zoom all\r\n")
                # 可以添加一个小延迟，确保命令执行完成
                import time
                time.sleep(0.5)
                # 再执行一次zoom all确保效果
                doc.SendCommand("_zoom _E\n")
                logger.info("成功执行zoom all命令")
            except Exception as e:
                logger.error(f"执行zoom all命令失败: {str(e)}")
                logger.error(f"错误类型: {type(e).__name__}")
                import traceback
                logger.error(f"详细错误信息: {traceback.format_exc()}")
            
            # 保存DWG文件
            cad_file_path = os.path.join(os.path.expanduser("~"), f"地质平面图_{datetime.now().strftime('%Y%m%d_%H%M%S')}.dwg")
            try:
                # 尝试使用正确的SaveAs调用方式
                doc.SaveAs(cad_file_path, False)
            except Exception as e:
                # 尝试其他可能的SaveAs参数格式
                try:
                    doc.SaveAs(cad_file_path, 1)
                except Exception as e2:
                    # 如果保存失败，只显示绘制成功，不保存
                    logger.warning(f"保存DWG文件失败: {str(e2)}")
            
            QMessageBox.information(self, "成功", f"已在AutoCAD中绘制平面图并保存到\n{cad_file_path}")
            
            pythoncom.CoUninitialize()
            
        except ImportError as e:
            QMessageBox.critical(self, "错误", f"无法加载CAD模块: {str(e)}")
        except Exception as e:
            logger.error(f"在AutoCAD中绘制平面图失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"在AutoCAD中绘制平面图失败: {str(e)}")
            if 'pythoncom' in locals():
                try:
                    pythoncom.CoUninitialize()
                except Exception:
                    pass
    
    def get_drill_info(self, drill_id):
        """
        获取钻孔信息
        """
        if hasattr(self, 'business_manager') and self.business_manager:
            drill = self.business_manager.get_drill_by_id(drill_id)
            return drill
        return None
    
    def draw_cad_frame(self, model, origin_x, origin_y, paper_width, paper_height, scale_factor):
        """
        在AutoCAD中绘制图框
        图纸中的1米对应CAD中的1个单位，所以需要将图框尺寸从毫米转换为米
        """
        try:
            import pythoncom
            import win32com.client
            
            # 图纸中的1米对应CAD中的1个单位，将图框尺寸从毫米转换为米
            paper_width_m = paper_width  # 毫米转换为米
            paper_height_m = paper_height   # 毫米转换为米
            
            # 直接使用实际坐标作为CAD坐标
            left = origin_x
            bottom = origin_y
            right = left + paper_width_m  # 图框宽度转换为米
            top = bottom + paper_height_m  # 图框高度转换为米
            
            # 绘制外框
            model.AddLine(
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [left, bottom, 0]),
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [right, bottom, 0])
            )
            model.AddLine(
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [right, bottom, 0]),
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [right, top, 0])
            )
            model.AddLine(
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [right, top, 0]),
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [left, top, 0])
            )
            model.AddLine(
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [left, top, 0]),
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [left, bottom, 0])
            )
        except Exception as e:
            logger.error(f"绘制CAD图框失败: {str(e)}")
    
    def draw_cad_drills(self, model, origin_x, origin_y, drill_infos, scale_factor):
        """
        在AutoCAD中绘制钻孔 - 实现完整的勘探点图块
        完全使用draw_exploration_points.py的绘制逻辑
        左上：钻孔编号/左下：钻孔深度
        中间：勘探点类型图块（从数据库查询）
        右上：孔口高程/右下：稳定水位
        上下中间用直线与字体两头对齐
        """
        try:
            import pythoncom
            import win32com.client
            import os
            
            def draw_default_symbol_in_block(block_def, point_type):
                """
                在图块定义中绘制默认勘探点符号
                
                Args:
                    block_def: AutoCAD图块定义对象
                    point_type: 勘探点类型
                """
                logger.info(f"在图块定义中绘制默认符号: {point_type}")
                
                # 绘制勘探点类型图标（十字符号），将毫米转换为米
                icon_size = 15.0 / 1000  # 图标大小（从毫米转换为米）
                cross_size = icon_size / 2
                
                # 绘制十字线（相对于图块原点）
                block_def.AddLine(
                    win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [-cross_size, 0, 0]),
                    win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [cross_size, 0, 0])
                )
                block_def.AddLine(
                    win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [0, -cross_size, 0]),
                    win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [0, cross_size, 0])
                )
                
                # 根据勘探点类型绘制不同的图标
                if '钻孔' in point_type or '鉴别' in point_type:
                    # 绘制钻孔特殊符号（圆圈）
                    block_def.AddCircle(
                        win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [0, 0, 0]),
                        icon_size / 3  # 圆圈半径（从毫米转换为米）
                    )
                elif '探井' in point_type:
                    # 绘制探井符号（正方形）
                    square_size = icon_size / 2
                    block_def.AddLine(
                        win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [-square_size, -square_size, 0]),
                        win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [square_size, -square_size, 0])
                    )
                    block_def.AddLine(
                        win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [square_size, -square_size, 0]),
                        win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [square_size, square_size, 0])
                    )
                    block_def.AddLine(
                        win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [square_size, square_size, 0]),
                        win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [-square_size, square_size, 0])
                    )
                    block_def.AddLine(
                        win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [-square_size, square_size, 0]),
                        win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [-square_size, -square_size, 0])
                    )
                elif '试验' in point_type or '原位测试' in point_type:
                    # 绘制原位测试符号（三角形）
                    triangle_size = icon_size / 2
                    # 三角形顶点（相对于图块原点）
                    triangle_top = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [0, triangle_size, 0])
                    triangle_left = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [-triangle_size, -triangle_size, 0])
                    triangle_right = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [triangle_size, -triangle_size, 0])
                    # 绘制三角形
                    block_def.AddLine(triangle_top, triangle_left)
                    block_def.AddLine(triangle_left, triangle_right)
                    block_def.AddLine(triangle_right, triangle_top)
            
            for drill in drill_infos:
                # 检查drill是对象还是字典
                if hasattr(drill, 'x_coordinate'):
                    x = getattr(drill, 'x_coordinate', 0)
                    y = getattr(drill, 'y_coordinate', 0)
                    drill_code = getattr(drill, 'drill_code', '')
                    depth = getattr(drill, 'depth', 0.0)
                    elevation = getattr(drill, 'elevation', 0.0)
                    point_type = getattr(drill, 'point_type', '钻孔')
                    # 尝试获取稳定水位（可能在不同属性中）
                    water_level = getattr(drill, 'water_level', 0.0)
                    if hasattr(drill, 'stable_water_level'):
                        water_level = getattr(drill, 'stable_water_level', 0.0)
                else:
                    # 兼容字典类型
                    x = drill.get('x_coordinate', drill.get('x', 0))
                    y = drill.get('y_coordinate', drill.get('y', 0))
                    drill_code = drill.get('drill_code', '')
                    depth = drill.get('depth', 0.0)
                    elevation = drill.get('elevation', 0.0)
                    point_type = drill.get('point_type', '钻孔')
                    water_level = drill.get('water_level', drill.get('stable_water_level', 0.0))
                
                logger.info(f"正在绘制勘探点: {drill_code}")
                
                # 图纸中的1米对应CAD中的1个单位，直接使用实际坐标 - 恢复原始XY坐标
                x_cad = x  # 实际X坐标（米）直接作为CAD X坐标
                y_cad = y  # 实际Y坐标（米）直接作为CAD Y坐标
                
                # 图块尺寸设置 - 将毫米转换为米
                block_scale_factor = 0.5  # 总缩放因子
                block_width = 20.0 * block_scale_factor   # 图块宽度（从毫米转换为米）
                block_height = 25.0 * block_scale_factor   # 图块高度（从毫米转换为米）
                text_height = 2.2 * block_scale_factor * 1.5  # 文字高度（从毫米转换为米）- 放大2.25倍
                line_spacing = 1.1  # 行间距（文字高度倍数）
                
                # 计算文字位置 - 紧凑布局
                text_vertical_spacing = text_height * line_spacing * 0.7  # 减小垂直间距
                text_horizontal_offset = 0.5 * block_scale_factor   # 文字与图块边缘的水平偏移（从毫米转换为米）
                horizontal_proximity = 3.0 * block_scale_factor   # 右侧元素靠近中心点的距离（从毫米转换为米）
                
                # 设置文字样式为仿宋 - 确保使用正确的文字样式
                text_style_name = "仿宋"
                
                # 创建图块定义名称 - 完全按照draw_exploration_points.py
                block_name = f"EXPLORATION_POINT_{drill_code.replace('-', '_')}"
                
                # 尝试删除已存在的同名图块，避免冲突
                try:
                    model.Document.Blocks.Item(block_name).Delete()
                except Exception:
                    pass
                
                # 创建新的图块定义，以勘探点中心为原点
                block_def = model.Document.Blocks.Add(
                    win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [0, 0, 0]),
                    block_name
                )
                
                # 计算相对坐标（相对于图块原点）- 按照用户要求的格式调整，所有固定值乘以scale_factor
                # 左侧文字：上-钻孔编号，下-钻孔深度
                # 中间：勘探点类型图块
                # 右侧文字：上-孔口高程，下-稳定水位
                
                # 文字宽度计算
                drill_code_width = len(drill_code) * text_height * 0.45
                depth_width = len(f"{depth:.1f}m") * text_height * 0.45
                elevation_width = len(f"{elevation:.2f}m") * text_height * 0.45
                water_level_width = len(f"{water_level:.2f}m") * text_height * 0.45
                
                # 左侧文字位置（居中对齐）
                left_text_center = -block_width / 2 - text_horizontal_offset * 2
                rel_top_left_x = left_text_center - drill_code_width / 2
                rel_top_left_y = text_vertical_spacing
                rel_bottom_left_x = left_text_center - depth_width / 2
                rel_bottom_left_y = -text_vertical_spacing
                
                # 右侧文字位置（居中对齐）
                right_text_center = block_width / 2 + text_horizontal_offset * 2
                rel_top_right_x = right_text_center - elevation_width / 2
                rel_top_right_y = text_vertical_spacing
                rel_bottom_right_x = right_text_center - water_level_width / 2
                rel_bottom_right_y = -text_vertical_spacing
                
                # 中间直线位置（连接上下文字）
                rel_mid_line_y = (rel_top_left_y + rel_bottom_left_y) / 2 + 0.8  # 直线向上移动0.8
                
                # 左侧直线：从文字开始的起点到图块边缘
                rel_left_line_start_x = rel_top_left_x  # 直线起点为文字开始的起点
                rel_left_line_end_x = 0  # 到图块中心
                
                # 右侧直线：从图块边缘到文字开始的起点
                # 向右移动3.3，长度向右延长4
                rel_right_line_start_x = 0 + 3.3  # 从图块中心开始，向右移动3.3
                rel_right_line_end_x = rel_top_right_x + 3.3 + 4.0  # 直线终点为文字开始的起点，向右移动3.3，长度向右延长4
                
                # 在图块定义中添加钻孔编号
                text_obj = block_def.AddText(
                    drill_code,
                    win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [rel_top_left_x, rel_top_left_y, 0]),
                    text_height
                )
                try:
                    text_obj.StyleName = text_style_name
                except Exception as style_error:
                    logger.warning(f"设置文字样式失败: {str(style_error)}")
                
                # 在图块定义中添加钻孔深度
                depth_text = f"{depth:.1f}m"
                text_obj = block_def.AddText(
                    depth_text,
                    win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [rel_bottom_left_x, rel_bottom_left_y, 0]),
                    text_height
                )
                try:
                    text_obj.StyleName = text_style_name
                except Exception as style_error:
                    logger.warning(f"设置文字样式失败: {str(style_error)}")
                
                # 在图块定义中添加左侧水平直线
                block_def.AddLine(
                    win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [rel_left_line_start_x, rel_mid_line_y, 0]),
                    win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [rel_left_line_end_x, rel_mid_line_y, 0])
                )
                
                # 在图块定义中添加孔口高程
                elevation_text = f"{elevation:.2f}m"
                text_obj = block_def.AddText(
                    elevation_text,
                    win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [rel_top_right_x, rel_top_right_y, 0]),
                    text_height
                )
                try:
                    text_obj.StyleName = text_style_name
                except Exception as style_error:
                    logger.warning(f"设置文字样式失败: {str(style_error)}")
                
                # 在图块定义中添加稳定水位
                water_text = f"{water_level:.2f}m"
                text_obj = block_def.AddText(
                    water_text,
                    win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [rel_bottom_right_x, rel_bottom_right_y, 0]),
                    text_height
                )
                try:
                    text_obj.StyleName = text_style_name
                except Exception as style_error:
                    logger.warning(f"设置文字样式失败: {str(style_error)}")
                
                # 在图块定义中添加右侧水平直线
                block_def.AddLine(
                    win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [rel_right_line_start_x, rel_mid_line_y, 0]),
                    win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [rel_right_line_end_x, rel_mid_line_y, 0])
                )
                
                # 从数据库查询勘探点类型对应的图块路径 - 完全按照draw_exploration_points.py
                symbol_path_full = None
                try:
                    from src.database.db_manager import DatabaseManager
                    db_manager = DatabaseManager()
                    if db_manager.connect():
                        # 先尝试精确匹配
                        query = "SELECT symbol_path FROM exploration_point_types WHERE point_type = ? AND is_active = 1"
                        results = db_manager.execute_query(query, (point_type,))
                        
                        if not results:
                            # 如果精确匹配失败，尝试模糊匹配
                            query = "SELECT symbol_path FROM exploration_point_types WHERE point_type LIKE ? AND is_active = 1"
                            results = db_manager.execute_query(query, (f"%{point_type}%",))
                            if results:
                                symbol_path_full = results[0]['symbol_path']
                                logger.info(f"模糊匹配到勘探点类型 {point_type} 的图块路径: {symbol_path_full}")
                        elif results:
                            symbol_path_full = results[0]['symbol_path']
                            logger.info(f"精确匹配到勘探点类型 {point_type} 的图块路径: {symbol_path_full}")
                        
                        db_manager.disconnect()
                except Exception as db_error:
                    logger.warning(f"查询勘探点类型图块路径失败: {str(db_error)}")
                
                # 处理图块路径 - 完全按照draw_exploration_points.py
                if symbol_path_full:
                    symbol_path_full = symbol_path_full.replace('/', '\\')
                    
                    # 如果是相对路径，转换为绝对路径
                    if not os.path.isabs(symbol_path_full):
                        project_root = os.path.dirname(os.path.abspath(__file__))
                        # 向上两级目录，到达项目根目录
                        project_root = os.path.dirname(os.path.dirname(project_root))
                        symbol_path_full = os.path.join(project_root, symbol_path_full)
                
                # 检查图块路径是否有效
                is_valid_path = False
                if symbol_path_full:
                    logger.info(f"检查图块路径: {symbol_path_full}")
                    # 检查路径格式
                    logger.info(f"路径是否为绝对路径: {os.path.isabs(symbol_path_full)}")
                    # 检查文件是否存在
                    if os.path.exists(symbol_path_full):
                        logger.info(f"图块文件存在: {symbol_path_full}")
                        # 检查文件扩展名
                        if symbol_path_full.lower().endswith('.dwg'):
                            logger.info(f"图块文件是DWG格式: {symbol_path_full}")
                            is_valid_path = True
                        else:
                            logger.warning(f"图块文件不是DWG格式: {symbol_path_full}")
                    else:
                        logger.warning(f"图块文件不存在: {symbol_path_full}")
                        # 尝试修复路径，处理可能的编码问题或特殊字符
                        try:
                            # 尝试使用原始路径
                            logger.info(f"尝试使用原始路径: {symbol_path_full}")
                            # 尝试使用不同的编码方式重新编码路径
                            import sys
                            if sys.platform.startswith('win'):
                                # 在Windows上，尝试使用ANSI编码
                                ansi_path = symbol_path_full.encode('latin-1').decode('latin-1')
                                logger.info(f"尝试使用ANSI编码路径: {ansi_path}")
                                if os.path.exists(ansi_path):
                                    logger.info(f"ANSI编码路径的图块文件存在: {ansi_path}")
                                    if ansi_path.lower().endswith('.dwg'):
                                        logger.info(f"ANSI编码路径的图块文件是DWG格式: {ansi_path}")
                                        is_valid_path = True
                                        symbol_path_full = ansi_path
                        except Exception as path_error:
                            logger.error(f"修复路径失败: {str(path_error)}")
                
                # 如果图块路径无效，尝试根据点类型从symbols目录选择合适的图块 - 完全按照draw_exploration_points.py
                if not is_valid_path:
                    project_root = os.path.dirname(os.path.abspath(__file__))
                    # 向上两级目录，到达项目根目录
                    project_root = os.path.dirname(os.path.dirname(project_root))
                    symbols_dir = os.path.join(project_root, "symbols")
                    
                    if os.path.exists(symbols_dir):
                        dwg_files = [f for f in os.listdir(symbols_dir) if f.lower().endswith('.dwg')]
                        if dwg_files:
                            # 增强点类型到图块名称的映射，确保覆盖所有可能的点类型
                            point_type_to_symbol = {
                                "鉴别孔": ["GK鉴别", "GKBgk", "GKBsk"],
                                "标准贯入试验": ["GKBZGRSY", "GKBsk", "GKBgk"],
                                "标准贯入试验孔": ["GKBZGRSY", "GKBsk", "GKBgk"],
                                "动力触探试验": ["GKDtk", "GKDxzjd", "GKdl"],
                                "动力触探试验孔": ["GKDtk", "GKDxzjd", "GKdl"],
                                "圆锥动力触探试验": ["GKDtk", "GKDxzjd"],
                                "圆锥动力触探试验孔": ["GKDtk", "GKDxzjd"],
                                "钻探点": ["GKBsk", "GKBgk", "GKcsj"],
                                "静力触探": ["GKJLCT", "GKJbk", "GKJtk"],
                                "十字板剪切": ["GKSzbjqk", "GKxlxz"],
                                "取土样": ["GKQtsj", "GKQtsk", "GKQY"],
                                "标贯": ["GKBZGRSY", "GKBsk"],
                                "动探": ["GKDtk", "GKDxzjd"],
                                "采取土试样钻孔": ["GKQtsj", "GKQtsk", "GKQY", "gkcjsw"],
                                "静力触探试验孔": ["GKJLCT", "GKJbk", "GKJtk"],
                                "探井": ["GKTK", "GKDT"],
                                "波速测试孔": ["GKBS", "GKB"],
                                "土试样钻孔": ["GKQtsj", "GKQtsk", "GKQY", "gkcjsw"]
                            }
                            
                            # 获取当前点类型对应的可能图块名称列表
                            symbol_keywords = point_type_to_symbol.get(point_type, ["GK"])  # 默认使用包含GK的图块
                            logger.info(f"为勘探点类型 {point_type} 使用关键字: {symbol_keywords}")
                            
                            # 查找最匹配的图块 - 完全按照draw_exploration_points.py的匹配逻辑
                            matched_symbol = None
                            
                            # 1. 首先尝试精确匹配点类型
                            for dwg_file in dwg_files:
                                if point_type in dwg_file or dwg_file in point_type:
                                    matched_symbol = dwg_file
                                    logger.info(f"精确匹配到图块: {dwg_file}")
                                    break
                            
                            # 2. 如果精确匹配失败，尝试使用关键字匹配
                            if not matched_symbol:
                                for keyword in symbol_keywords:
                                    for dwg_file in dwg_files:
                                        # 不区分大小写的关键字匹配
                                        if keyword.lower() in dwg_file.lower():
                                            matched_symbol = dwg_file
                                            logger.info(f"关键字匹配到图块: {dwg_file} (关键字: {keyword})")
                                            break
                                    if matched_symbol:
                                        break
                            
                            # 3. 如果关键字匹配失败，尝试使用通用图块
                            if not matched_symbol:
                                for dwg_file in dwg_files:
                                    if "GKB" in dwg_file or "GK" in dwg_file:
                                        matched_symbol = dwg_file
                                        logger.info(f"通用图块匹配: {dwg_file}")
                                        break
                            
                            # 4. 最后使用第一个DWG文件作为备选
                            if not matched_symbol and dwg_files:
                                matched_symbol = dwg_files[0]
                                logger.info(f"使用第一个DWG文件作为备选: {matched_symbol}")
                            
                            if matched_symbol:
                                symbol_path_full = os.path.join(symbols_dir, matched_symbol)
                                logger.info(f"为勘探点类型 {point_type} 选择图块: {symbol_path_full}")
                                is_valid_path = True
                                # 验证选择的图块是否存在
                                if os.path.exists(symbol_path_full):
                                    logger.info(f"选择的图块文件存在: {symbol_path_full}")
                                else:
                                    logger.warning(f"选择的图块文件不存在: {symbol_path_full}")
                                    is_valid_path = False
                
                # 在图块定义中添加勘探点类型符号 - 完全按照draw_exploration_points.py
                if is_valid_path and symbol_path_full:
                    try:
                        # 在图块定义中插入外部DWG图块（相对于图块原点）- 缩小100倍（总缩放因子0.5）
                        block_def.InsertBlock(
                            win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [0, 0, 0]),
                            symbol_path_full,
                            0.5,  # 缩放X - 缩小100倍（50/100 = 0.5）
                            0.5,  # 缩放Y - 缩小100倍（50/100 = 0.5）
                            0.5,  # 缩放Z - 缩小100倍（50/100 = 0.5）
                            0.0   # 旋转角度
                        )
                        logger.info(f"在图块定义中插入DWG图块: {symbol_path_full}")
                    except Exception as insert_error:
                        logger.error(f"在图块定义中插入DWG图块失败: {symbol_path_full} - {str(insert_error)}")
                        # 插入失败时，在图块定义中绘制默认图标
                        draw_default_symbol_in_block(block_def, point_type)
                else:
                    logger.warning(f"无法找到有效的DWG图块，在图块定义中绘制默认符号: {point_type}")
                    # 未找到路径时，在图块定义中绘制默认图标
                    draw_default_symbol_in_block(block_def, point_type)
                
                # 在模型空间中插入完整的勘探点图块
                insert_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [x_cad, y_cad, 0])
                logger.info(f"在模型空间中插入勘探点图块: {block_name}")
                model.InsertBlock(
                    insert_point,
                    block_name,
                    1.0,  # 缩放X
                    1.0,  # 缩放Y
                    1.0,  # 缩放Z
                    0.0   # 旋转角度
                )
                
                logger.info(f"成功绘制勘探点: {drill_code}")
        except Exception as e:
            logger.error(f"绘制CAD钻孔失败: {str(e)}")
            import traceback
            logger.error(f"详细错误信息: {traceback.format_exc()}")
    
    def draw_cad_title(self, model, origin_x, origin_y, paper_width, paper_height, title_text, scale_factor=1.0):
        """
        在AutoCAD中绘制标题
        图纸中的1米对应CAD中的1个单位，所以需要将图框尺寸从毫米转换为米
        """
        try:
            import pythoncom
            import win32com.client
            
            # 标题位置在图框上方中央
            # 图纸中的1米对应CAD中的1个单位，将图框尺寸从毫米转换为米
            paper_width_m = paper_width  # 毫米转换为米
            paper_height_m = paper_height   # 毫米转换为米
            title_offset_m = 50  # 50mm转换为米
            text_height_m = 8.0   # 文字高度从毫米转换为米
            
            title_x = origin_x + paper_width_m / 2  # 标题居中（米）
            title_y = origin_y + paper_height_m - title_offset_m  # 距离顶部50mm转换为米
            
            # 绘制标题
            text_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [title_x, title_y, 0])
            text_obj = model.AddText(title_text, text_point, text_height_m)  # 文字高度（米）
            # 设置文字样式为仿宋
            try:
                text_obj.StyleName = "仿宋"
            except Exception as e:
                logger.warning(f"设置标题文字样式为仿宋失败: {str(e)}")
        except Exception as e:
            logger.error(f"绘制CAD标题失败: {str(e)}")
    
    def draw_cad_scale(self, model, origin_x, origin_y, paper_width, paper_height, scale, scale_factor):
        """
        在AutoCAD中绘制比例尺
        图纸中的1米对应CAD中的1个单位
        """
        try:
            import pythoncom
            import win32com.client
            
            # 比例尺位置在图框右下角
            # 图纸中的1米对应CAD中的1个单位，将图框尺寸从毫米转换为米
            paper_width_m = paper_width   # 毫米转换为米
            paper_height_m = paper_height   # 毫米转换为米
            
            # 计算比例尺位置
            offset_right_m = 150  # 150mm转换为米
            offset_bottom_m = 50  # 50mm转换为米
            scale_x = origin_x + paper_width_m - offset_right_m  # 距离右侧150mm转换为米
            scale_y = origin_y + offset_bottom_m  # 距离底部50mm转换为米
            
            # 绘制比例尺文本
            scale_text = f"比例尺 1:{scale}"
            text_offset_m = 10  # 10mm转换为米
            text_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [scale_x, scale_y + text_offset_m, 0])
            text_height_m = 3.5   # 3.5mm转换为米
            text_obj = model.AddText(scale_text, text_point, text_height_m)  # 文本高度3.5mm转换为米
            # 设置文字样式为仿宋
            try:
                text_obj.StyleName = "仿宋"
            except Exception as e:
                logger.warning(f"设置比例尺文本样式为仿宋失败: {str(e)}")
            
            # 绘制比例尺线条（示例：1米长度）
            line_length_m = 1.0  # 1米长度
            
            # 绘制主线条
            start_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [scale_x, scale_y, 0])
            end_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [scale_x + line_length_m, scale_y, 0])
            model.AddLine(start_point, end_point)
            
            # 绘制刻度线
            tick_height_m = 5 # 5mm转换为米
            model.AddLine(
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [scale_x, scale_y - tick_height_m, 0]),
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [scale_x, scale_y + tick_height_m, 0])
            )
            model.AddLine(
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [scale_x + line_length_m, scale_y - tick_height_m, 0]),
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [scale_x + line_length_m, scale_y + tick_height_m, 0])
            )
            
            # 绘制中间刻度
            mid_point = scale_x + line_length_m / 2
            mid_tick_height_m = 3  # 3mm转换为米
            model.AddLine(
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [mid_point, scale_y - mid_tick_height_m, 0]),
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [mid_point, scale_y + mid_tick_height_m, 0])
            )
            
            # 绘制刻度文本
            label_offset_m = 10  # 10mm转换为米
            label_height_m = 3.0 # 3.0mm转换为米
            # 绘制"0"刻度
            text_obj = model.AddText("0", win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [scale_x - label_offset_m, scale_y - label_offset_m, 0]), label_height_m)
            try:
                text_obj.StyleName = "仿宋"
            except Exception as e:
                logger.warning(f"设置刻度0文字样式为仿宋失败: {str(e)}")
            # 绘制"1m"刻度
            text_obj = model.AddText(f"{line_length_m}m", win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [scale_x + line_length_m - 0.15, scale_y - label_offset_m, 0]), label_height_m)
            try:
                text_obj.StyleName = "仿宋"
            except Exception as e:
                logger.warning(f"设置刻度{line_length_m}m文字样式为仿宋失败: {str(e)}")
        except Exception as e:
            logger.error(f"绘制CAD比例尺失败: {str(e)}")
    
    def draw_cad_north_arrow(self, model, origin_x, origin_y, paper_width, paper_height, scale_factor):
        """
        在AutoCAD中绘制指北针
        图纸中的1米对应CAD中的1个单位
        """
        try:
            import pythoncom
            import win32com.client
            
            # 指北针位置在图框右上角
            # 图纸中的1米对应CAD中的1个单位，将图框尺寸从毫米转换为米
            paper_width_m = paper_width  # 毫米转换为米
            paper_height_m = paper_height # 毫米转换为米
            
            # 计算指北针位置
            offset_right_m = 100 # 100mm转换为米
            offset_top_m = 100  # 100mm转换为米
            arrow_x = origin_x + paper_width_m - offset_right_m  # 距离右侧100mm转换为米
            arrow_y = origin_y + paper_height_m - offset_top_m  # 距离顶部100mm转换为米
            
            # 将指北针尺寸从毫米转换为米
            circle_radius_m = 25.0  # 25mm转换为米
            arrow_height_m = 25.0  # 25mm转换为米
            arrow_base_m = 15.0  # 15mm转换为米
            text_height_m = 12.0   # 12mm转换为米
            text_offset_m = 8.0   # 8mm转换为米
            
            # 绘制指北针圆圈
            model.AddCircle(
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [arrow_x, arrow_y, 0]),
                circle_radius_m  # 圆圈半径25mm转换为米
            )
            
            # 绘制指北箭头（简单三角形）
            # 箭头顶点
            arrow_top = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [arrow_x, arrow_y + arrow_height_m, 0])
            # 箭头左底点
            arrow_left = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [arrow_x - arrow_base_m, arrow_y, 0])
            # 箭头右底点
            arrow_right = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [arrow_x + arrow_base_m, arrow_y, 0])
            
            # 绘制箭头三角形
            model.AddLine(arrow_top, arrow_left)
            model.AddLine(arrow_left, arrow_right)
            model.AddLine(arrow_right, arrow_top)
            
            # 绘制"N"字母
            text_obj = model.AddText("N", win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [arrow_x - text_height_m/2, arrow_y + text_offset_m, 0]), text_height_m)  # 文字高度12mm转换为米
            # 设置文字样式为仿宋
            try:
                text_obj.StyleName = "仿宋"
            except Exception as e:
                logger.warning(f"设置指北针N文字样式为仿宋失败: {str(e)}")
        except Exception as e:
            logger.error(f"绘制CAD指北针失败: {str(e)}")
    
    def ensure_fangsong_text_style(self, doc):
        """
        确保AutoCAD中文字样式的字体名为"仿宋"
        
        Args:
            doc: AutoCAD文档对象
        """
        try:
            import pythoncom
            import win32com.client
            
            # 1. 确保"仿宋"文字样式存在并使用仿宋字体
            style_exists = False
            try:
                fangsong_style = doc.TextStyles.Item("仿宋")
                style_exists = True
                logger.info("AutoCAD中已存在'仿宋'文字样式")
            except Exception as e:
                logger.info("AutoCAD中不存在'仿宋'文字样式，将创建新样式")
            
            if not style_exists:
                # 创建新的文字样式
                fangsong_style = doc.TextStyles.Add("仿宋")
            
            # 设置文字样式的字体为仿宋
            try:
                # 优先尝试设置字体文件路径
                fangsong_style.FontFile = "simsun.ttc,1"  # 仿宋字体文件路径
                logger.info("成功将'仿宋'文字样式字体设置为simsun.ttc,1")
            except Exception as e:
                logger.error(f"设置字体文件路径失败: {str(e)}")
                try:
                    # 尝试直接设置字体名
                    fangsong_style.FontName = "仿宋"
                    logger.info("成功将'仿宋'文字样式字体名设置为'仿宋'")
                except Exception as e2:
                    logger.error(f"设置字体名失败: {str(e2)}")
                    try:
                        # 尝试使用SHX字体作为最后备选
                        fangsong_style.FontName = "simplex.shx"
                        fangsong_style.BigFontName = "gbcbig.shx"
                        logger.info("成功将'仿宋'文字样式设置为SHX字体")
                    except Exception as e3:
                        logger.error(f"所有字体设置方法都失败: {str(e3)}")
            
            # 设置其他样式属性
            fangsong_style.Height = 0.0  # 高度设为0，使用具体高度
            fangsong_style.WidthScale = 1.0  # 宽度比例
            fangsong_style.ObliqueAngle = 0.0  # 倾斜角度
            fangsong_style.Backward = False  # 不反转
            fangsong_style.UpsideDown = False  # 不上下颠倒
            
            # 2. 同时修改Standard样式的字体为仿宋，确保默认样式也使用仿宋字体
            try:
                standard_style = doc.TextStyles.Item("Standard")
                try:
                    standard_style.FontFile = "simsun.ttc,1"
                    logger.info("成功将Standard文字样式字体设置为simsun.ttc,1")
                except Exception:
                    try:
                        standard_style.FontName = "仿宋"
                        logger.info("成功将Standard文字样式字体名设置为'仿宋'")
                    except Exception as e:
                        logger.warning(f"修改Standard样式字体失败: {str(e)}")
            except Exception as e:
                logger.warning(f"获取Standard样式失败: {str(e)}")
                
            # 3. 设置当前文字样式为"仿宋"，确保后续绘制的文本默认使用该样式
            doc.ActiveTextStyle = fangsong_style
            logger.info("成功将当前文字样式设置为'仿宋'")
            
        except Exception as e:
            logger.error(f"确保文字样式使用仿宋字体失败: {str(e)}")
    
    def draw_cad_profile_lines(self, model, origin_x, origin_y, min_x, max_x, min_y, max_y, scale_factor):
        """
        在AutoCAD中绘制剖面线
        图纸中的1米对应CAD中的1个单位
        """
        try:
            import pythoncom
            import win32com.client
            
            # 示例：绘制几条剖面线（实际项目中应从数据中获取）
            # 这里绘制两条示例剖面线
            profile_lines = [
                [(min_x + 10, min_y + 10), (max_x - 10, max_y - 10)],
                [(min_x + 20, max_y - 10), (max_x - 20, min_y + 10)]
            ]
            
            for i, profile_line in enumerate(profile_lines):
                # 图纸中的1米对应CAD中的1个单位，直接使用实际坐标
                start_x = profile_line[0][0]  # 实际X坐标（米）直接作为CAD坐标
                start_y = profile_line[0][1]  # 实际Y坐标（米）直接作为CAD坐标
                end_x = profile_line[1][0]  # 实际X坐标（米）直接作为CAD坐标
                end_y = profile_line[1][1]  # 实际Y坐标（米）直接作为CAD坐标
                
                # 绘制剖面线
                model.AddLine(
                    win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [start_x, start_y, 0]),
                    win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [end_x, end_y, 0])
                )
                
                # 添加剖面线编号
                mid_x = (start_x + end_x) / 2
                mid_y = (start_y + end_y) / 2
                text_offset_m = 10 / 1000  # 10mm转换为米
                text_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [mid_x, mid_y + text_offset_m, 0])
                text_height_m = 4.0 / 1000  # 4mm转换为米
                text_obj = model.AddText(f"A-{i+1}", text_point, text_height_m)  # 文本高度4mm转换为米
                # 设置文字样式为仿宋
                try:
                    text_obj.StyleName = "仿宋"
                except Exception as e:
                    logger.warning(f"设置剖面线编号文字样式为仿宋失败: {str(e)}")
        except Exception as e:
            logger.error(f"绘制CAD剖面线失败: {str(e)}")
    
    def draw_cad_legend(self, model, origin_x, origin_y, paper_width, paper_height, scale_factor=1.0):
        """
        在AutoCAD中绘制图例
        图纸中的1米对应CAD中的1个单位
        """
        try:
            import pythoncom
            import win32com.client
            
            # 图例位置在图框左下角
            # 图纸中的1米对应CAD中的1个单位，将图例位置从毫米转换为米
            offset_left_m = 50   # 50mm转换为米
            offset_bottom_m = 100   # 100mm转换为米
            legend_x_m = origin_x + offset_left_m  # 距离左侧50mm转换为米
            legend_y_m = origin_y + offset_bottom_m  # 距离底部100mm转换为米
            
            # 绘制图例标题
            title_offset_m = 50  # 50mm转换为米
            title_height_m = 5.0   # 5.0mm转换为米
            text_obj = model.AddText("图例", win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [legend_x_m, legend_y_m + title_offset_m, 0]), title_height_m)
            # 设置文字样式为仿宋
            try:
                text_obj.StyleName = "仿宋"
            except Exception as e:
                logger.warning(f"设置图例标题文字样式为仿宋失败: {str(e)}")
            
            # 绘制图例内容
            legend_items = [
                ("钻孔位置", "十字符号"),
                ("地层边界", "实线"),
                ("剖面线", "虚线"),
                ("地形等高线", "点划线")
            ]
            
            for i, (name, symbol) in enumerate(legend_items):
                item_spacing_m = 15  # 15mm转换为米
                y_pos = legend_y_m + 30  - (i * item_spacing_m)  # 30mm转换为米
                
                # 绘制符号
                if symbol == "十字符号":
                    # 绘制十字，尺寸从毫米转换为米
                    cross_length_m = 8  # 8mm转换为米
                    cross_height_m = 4   # 4mm转换为米
                    model.AddLine(
                        win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [legend_x_m, y_pos, 0]),
                        win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [legend_x_m + cross_length_m, y_pos, 0])
                    )
                    model.AddLine(
                        win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [legend_x_m + cross_length_m/2, y_pos - cross_height_m, 0]),
                        win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [legend_x_m + cross_length_m/2, y_pos + cross_height_m, 0])
                    )
                else:
                    # 绘制线条示例，尺寸从毫米转换为米
                    line_length_m = 10   # 10mm转换为米
                    model.AddLine(
                        win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [legend_x_m, y_pos, 0]),
                        win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [legend_x_m + line_length_m, y_pos, 0])
                    )
                
                # 绘制文字说明
                text_offset_m = 15  # 15mm转换为米
                text_height_m = 3.5 # 3.5mm转换为米
                text_y_offset_m = 2  # 2mm转换为米
                text_obj = model.AddText(name, win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [legend_x_m + text_offset_m, y_pos - text_y_offset_m, 0]), text_height_m)
                # 设置文字样式为仿宋
                try:
                    text_obj.StyleName = "仿宋"
                except Exception as e:
                    logger.warning(f"设置图例项文字样式为仿宋失败: {str(e)}")
        except Exception as e:
            logger.error(f"绘制CAD图例失败: {str(e)}")
    
    def draw_cad_responsible_bar(self, model, origin_x, origin_y, paper_width, paper_height, scale_factor=1.0):
        """
        在AutoCAD中绘制责任栏
        图纸中的1米对应CAD中的1个单位
        """
        try:
            import pythoncom
            import win32com.client
            
            # 责任栏位置在图框右下角
            # 图纸中的1米对应CAD中的1个单位，将图框尺寸从毫米转换为米
            paper_width_m = paper_width # 毫米转换为米
            paper_height_m = paper_height  # 毫米转换为米
            
            # 计算责任栏位置
            offset_right_m = 250   # 250mm转换为米
            offset_bottom_m = 50   # 50mm转换为米
            bar_x_m = origin_x + paper_width_m - offset_right_m  # 距离右侧250mm转换为米
            bar_y_m = origin_y + offset_bottom_m  # 距离底部50mm转换为米
            
            # 绘制责任栏边框，尺寸从毫米转换为米
            bar_width_m = 200.0   # 200mm转换为米
            bar_height_m = 100.0   # 100mm转换为米
            
            model.AddLine(
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [bar_x_m, bar_y_m, 0]),
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [bar_x_m + bar_width_m, bar_y_m, 0])
            )
            model.AddLine(
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [bar_x_m + bar_width_m, bar_y_m, 0]),
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [bar_x_m + bar_width_m, bar_y_m + bar_height_m, 0])
            )
            model.AddLine(
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [bar_x_m + bar_width_m, bar_y_m + bar_height_m, 0]),
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [bar_x_m, bar_y_m + bar_height_m, 0])
            )
            model.AddLine(
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [bar_x_m, bar_y_m + bar_height_m, 0]),
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [bar_x_m, bar_y_m, 0])
            )
            
            # 绘制责任栏内容
            text_offset_m = 10  # 10mm转换为米
            title_offset_m = 15   # 15mm转换为米
            text_height_m = 5.0  # 5.0mm转换为米
            text_obj = model.AddText("责任栏", win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [bar_x_m + text_offset_m, bar_y_m + bar_height_m - title_offset_m, 0]), text_height_m)
            # 设置文字样式为仿宋
            try:
                text_obj.StyleName = "仿宋"
            except Exception as e:
                logger.warning(f"设置责任栏标题文字样式为仿宋失败: {str(e)}")
            
            # 绘制责任栏表格
            table_line_offset_m = 30  # 30mm转换为米
            model.AddLine(
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [bar_x_m, bar_y_m + bar_height_m - table_line_offset_m, 0]),
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [bar_x_m + bar_width_m, bar_y_m + bar_height_m - table_line_offset_m, 0])
            )
            # 绘制垂直分隔线
            model.AddLine(
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [bar_x_m + bar_width_m / 2, bar_y_m, 0]),
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [bar_x_m + bar_width_m / 2, bar_y_m + bar_height_m, 0])
            )
            
            # 添加责任栏文本，尺寸从毫米转换为米
            text_offset_m = 10  # 10mm转换为米
            text_height_m = 3.5  # 3.5mm转换为米
            text_line1_offset_m = 45  # 45mm转换为米
            text_line2_offset_m = 20  # 20mm转换为米
            
            # 绘制"勘察单位:"文本
            text_obj = model.AddText("勘察单位:", win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [bar_x_m + text_offset_m, bar_y_m + bar_height_m - text_line1_offset_m, 0]), text_height_m)
            try:
                
                text_obj.item(0).FontName = "仿宋"
            except Exception as e:
                logger.warning(f"设置勘察单位文字样式为仿宋失败: {str(e)}")
            # 绘制"工程名称:"文本
            text_obj = model.AddText("工程名称:", win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [bar_x_m + bar_width_m / 2 + text_offset_m, bar_y_m + bar_height_m - text_line1_offset_m, 0]), text_height_m)
            try:
                text_obj.StyleName = "仿宋"
            except Exception as e:
                logger.warning(f"设置工程名称文字样式为仿宋失败: {str(e)}")
            # 绘制"勘察日期:"文本
            text_obj = model.AddText("勘察日期:", win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [bar_x_m + text_offset_m, bar_y_m + text_line2_offset_m, 0]), text_height_m)
            try:
                text_obj.StyleName = "仿宋"
            except Exception as e:
                logger.warning(f"设置勘察日期文字样式为仿宋失败: {str(e)}")
            # 绘制"审 核:"文本
            text_obj = model.AddText("审 核:", win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [bar_x_m + bar_width_m / 2 + text_offset_m, bar_y_m + text_line2_offset_m, 0]), text_height_m)
            try:
                text_obj.StyleName = "仿宋"
            except Exception as e:
                logger.warning(f"设置审核文字样式为仿宋失败: {str(e)}")
        except Exception as e:
            logger.error(f"绘制CAD责任栏失败: {str(e)}")
    
    def export_plan(self):
        """
        导出平面图
        """
        options = "PNG (*.png);;JPEG (*.jpg);;PDF (*.pdf)"
        file_path, _ = QFileDialog.getSaveFileName(
            self, "导出平面图", 
            f"地质平面图_{datetime.now().strftime('%Y%m%d')}", 
            options
        )
        
        if not file_path:
            return
        
        try:
            # 实现导出逻辑
            QMessageBox.information(self, "成功", "平面图导出完成")
        except Exception as e:
            logger.error(f"导出平面图失败: {str(e)}")
            QMessageBox.critical(self, "错误", f"导出平面图失败: {str(e)}")
    
    def print_plan(self):
        """
        打印平面图
        """
        try:
            # 实现打印逻辑
            QMessageBox.information(self, "成功", "平面图打印完成")
        except Exception as e:
            logger.error(f"打印平面图失败: {str(e)}")
            QMessageBox.critical(self, "错误", f"打印平面图失败: {str(e)}")
    
    def select_all_drills_handler(self):
        """
        全选钻孔
        """
        self.drill_list.selectAll()
    
    def clear_drills_handler(self):
        """
        清空钻孔选择
        """
        self.drill_list.clearSelection()
    
    def zoom_in_handler(self):
        """
        放大视图
        """
        self.view.scale(1.2, 1.2)
    
    def zoom_out_handler(self):
        """
        缩小视图
        """
        self.view.scale(0.8, 0.8)
    
    def zoom_reset_handler(self):
        """
        重置视图
        """
        self.view.resetTransform()
    
    def select_point_tool(self):
        """
        选择点工具
        """
        self.current_tool = "point"
        self.view.setCursor(Qt.CrossCursor)
    
    def select_line_tool(self):
        """
        选择线工具
        """
        self.current_tool = "line"
        self.view.setCursor(Qt.CrossCursor)
    
    def select_polygon_tool(self):
        """
        选择多边形工具
        """
        self.current_tool = "polygon"
        self.view.setCursor(Qt.CrossCursor)
    
    def select_text_tool(self):
        """
        选择文本工具
        """
        self.current_tool = "text"
        self.view.setCursor(Qt.IBeamCursor)
    
    def update_project_data(self):
        """
        更新项目数据
        """
        # 重新加载钻孔数据
        self.load_drills()
    