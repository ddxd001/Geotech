from PyQt5.QtWidgets import (    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QPushButton, QLabel,    QComboBox, QTableWidget, QTableWidgetItem, QHeaderView, QSplitter,    QMessageBox, QFileDialog, QCheckBox, QLineEdit, QSpinBox, QDoubleSpinBox,    QFormLayout, QGridLayout, QDialog, QDialogButtonBox, QListWidget,    QListWidgetItem, QGraphicsView, QGraphicsScene, QTabWidget, QAction, QMenu,    QGraphicsRectItem, QGraphicsLineItem, QApplication)
from PyQt5.QtWidgets import QGraphicsItem
from PyQt5.QtCore import QEvent
from PyQt5.QtWidgets import QGraphicsSceneMouseEvent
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
import win32com
import win32com.client
import pythoncom

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

logger = logging.getLogger(__name__)

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
# 导入数据库管理器
from src.db.db_manager import DatabaseManager

# 从profile_module.py导入必要的类
from .profile_module import ProfileMapModule

class GenerateProfileModule(QWidget):
    """
    生成剖面图模块
    负责生成剖面图功能
    """
    def __init__(self, business_manager, parent=None):
        super().__init__(parent)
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
        
        # 初始化UI
        self.init_ui()
        
        # 加载数据
        self.load_profile_lines()
        
        # 连接信号
        self.connect_signals()
    
    def init_ui(self):
        """
        初始化UI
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
        仅包含剖面线选择功能，删除关联钻孔功能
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
        
        # 连接信号
        self.search_edit.textChanged.connect(self.on_search_text_changed)
        self.profile_list.itemSelectionChanged.connect(self.on_profile_selection_changed)
        
        return panel
    
    def create_right_panel(self):
        """
        创建右侧面板
        包含剖面图参数设置，将所有参数合并到一个设置组中
        """
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # 剖面图参数设置，将所有参数合并到一个组中
        settings_widget = QWidget()
        settings_layout = QVBoxLayout(settings_widget)
        
        # 合并后的设置组，不显示标题
        merged_group = QGroupBox()
        merged_layout = QVBoxLayout(merged_group)
        
        # 剖面线信息行
        info_layout = QGridLayout()
        
        # 长度和高度范围
        self.length_edit = QLineEdit()
        self.length_edit.setReadOnly(True)
        self.length_edit.setStyleSheet("background-color: #f0f0f0;")
        self.height_edit = QLineEdit()
        self.height_edit.setReadOnly(True)
        self.height_edit.setStyleSheet("background-color: #f0f0f0;")
        
        info_layout.addWidget(QLabel("长度 (m):"), 0, 0)
        info_layout.addWidget(self.length_edit, 0, 1)
        info_layout.addWidget(QLabel("高度范围 (m):"), 0, 2)
        info_layout.addWidget(self.height_edit, 0, 3)
        
        merged_layout.addLayout(info_layout)
        
        # 适合图框行
        frame_layout = QHBoxLayout()
        frame_layout.addWidget(QLabel("图框尺寸:"))
        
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
        
        merged_layout.addLayout(frame_layout)
        
        # 比例尺设置行
        scale_layout = QGridLayout()
        
        # 水平比例尺
        scale_layout.addWidget(QLabel("水平比例尺:"), 0, 0)
        self.horizontal_scale_combo = QComboBox()
        horizontal_scales = ["1:100", "1:200", "1:300", "1:400", "1:500", "1:1000", "1:5000"]
        self.horizontal_scale_combo.addItems(horizontal_scales)
        self.horizontal_scale_combo.setCurrentText("1:1000")
        scale_layout.addWidget(self.horizontal_scale_combo, 0, 1)
        
        # 垂直比例尺
        scale_layout.addWidget(QLabel("垂直比例尺:"), 0, 2)
        self.vertical_scale_combo = QComboBox()
        vertical_scales = ["1:50", "1:100", "1:150", "1:200", "1:300", "1:400", "1:500"]
        self.vertical_scale_combo.addItems(vertical_scales)
        self.vertical_scale_combo.setCurrentText("1:200")
        scale_layout.addWidget(self.vertical_scale_combo, 0, 3)
        
        merged_layout.addLayout(scale_layout)
        
        # 填充方式设置行
        fill_layout = QVBoxLayout()
        fill_layout.addWidget(QLabel("填充方式:"))
        
        # 创建单选按钮组
        from PyQt5.QtWidgets import QRadioButton, QButtonGroup
        self.fill_button_group = QButtonGroup()
        
        # 满填充选项
        self.full_fill_radio = QRadioButton("全填充")
        self.full_fill_radio.setChecked(True)  # 默认选择满填充
        self.fill_button_group.addButton(self.full_fill_radio, 0)
        fill_layout.addWidget(self.full_fill_radio)

        # 钻孔两侧填充选项
        self.drill_fill_radio = QRadioButton("钻孔两侧各填充50")
        self.fill_button_group.addButton(self.drill_fill_radio, 1)
        fill_layout.addWidget(self.drill_fill_radio)
        
        merged_layout.addLayout(fill_layout)
        
        settings_layout.addWidget(merged_group)
        
        # 直接添加设置控件到右侧面板，不使用选项卡
        layout.addWidget(settings_widget)
        
        return panel
    
    def create_bottom_buttons(self, main_layout):
        """
        创建底部按钮
        只保留在AUTO CAD中生成剖面图按钮，添加调试按钮
        """
        # 创建底部按钮布局
        bottom_layout = QHBoxLayout()
        
        # 在AUTO CAD中生成剖面图按钮
        self.generate_cad_btn = QPushButton("在AUTO CAD中生成剖面图")
        self.generate_cad_btn.clicked.connect(self.generate_cad_profile)
        bottom_layout.addWidget(self.generate_cad_btn)
        
        # 添加调试按钮
        self.debug_btn = QPushButton("调试数据库连接")
        self.debug_btn.clicked.connect(self.debug_database_connections)
        bottom_layout.addWidget(self.debug_btn)
        
        bottom_layout.addStretch()
        
        main_layout.addLayout(bottom_layout)
    
    def debug_database_connections(self):
        """
        调试数据库连接功能
        """
        try:
            selected_items = self.profile_list.selectedItems()
            if not selected_items:
                QMessageBox.warning(self, "警告", "请先选择剖面线")
                return
            
            profile_id = selected_items[0].data(Qt.UserRole)
            profile_info = self.get_profile_data(profile_id).get('profile_info', {})
            project_id = profile_info.get('project_id', 1)
            
            # 执行详细检查
            self.check_database_connection_data(profile_id, project_id)
            
            # 显示检查结果
            QMessageBox.information(self, "调试完成", "已执行数据库连接检查，请查看日志文件获取详细信息")
            
        except Exception as e:
            logger.error(f"调试数据库连接失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"调试失败: {str(e)}")
    
    def load_profile_lines(self):
        """
        加载剖面线数据
        """
        # 从数据库加载剖面线数据
        try:
            if self.business_manager and hasattr(self.business_manager, 'get_profile_lines'):
                profile_lines = self.business_manager.get_profile_lines(self.current_project_id)
                self.profile_list.clear()
                for line in profile_lines:
                    item = QListWidgetItem(f"{line['profile_name']}")
                    item.setData(Qt.UserRole, line['id'])
                    self.profile_list.addItem(item)
        except Exception as e:
            logger.error(f"加载剖面线数据失败: {str(e)}")
            QMessageBox.warning(self, "警告", f"加载剖面线数据失败: {str(e)}")
    
    def on_search_text_changed(self, text):
        """
        搜索框文本变化事件
        """
        # 过滤显示的剖面线
        for i in range(self.profile_list.count()):
            item = self.profile_list.item(i)
            item_text = item.text()
            if text.lower() in item_text.lower():
                item.setHidden(False)
            else:
                item.setHidden(True)
    
    def on_profile_selection_changed(self):
        """
        剖面线选择变化事件
        计算剖面图长度和高度，并显示到生成剖面图窗口的文本框
        按窗口比例尺计算图框大小，适配到最合适的图纸大小
        """
        selected_items = self.profile_list.selectedItems()
        if selected_items:
            profile_id = selected_items[0].data(Qt.UserRole)
            
            # 获取剖面线数据
            profile_data = self.get_profile_data(profile_id)
            if profile_data:
                drills = profile_data['drills']
                strata = profile_data['strata']
                
                # 计算剖面图长度
                if drills:
                    # 提取所有钻孔的坐标
                    x_coords = []
                    y_coords = []
                    for drill in drills:
                        if isinstance(drill, (list, tuple)):
                            # 钻孔数据是元组格式
                            x = float(drill[4]) if len(drill) > 4 else 0
                            y = float(drill[5]) if len(drill) > 5 else 0
                        else:
                            # 钻孔数据是字典格式
                            x = float(drill.get('x_coordinate', 0))
                            y = float(drill.get('y_coordinate', 0))
                        x_coords.append(x)
                        y_coords.append(y)
                    
                    # 计算剖面线长度（假设沿x轴方向）
                    length = max(x_coords) - min(x_coords)
                    self.length_edit.setText(f"{length:.2f}")
                
                # 计算剖面图高度
                max_elev = float('-inf')
                min_elev = float('inf')
                
                # 计算钻孔的高程范围
                for drill in drills:
                    if isinstance(drill, (list, tuple)):
                        elevation = float(drill[2]) if len(drill) > 2 else 0
                        final_depth = float(drill[3]) if len(drill) > 3 else 0
                    else:
                        elevation = float(drill.get('elevation', 0))
                        final_depth = float(drill.get('final_depth', 0))
                    
                    # 地面高程
                    max_elev = max(max_elev, elevation)
                    # 钻孔底部高程
                    min_elev = min(min_elev, elevation - final_depth)
                
                # 考虑地层数据的高程范围
                for stratum in strata:
                    if isinstance(stratum, (list, tuple)):
                        drill_id = stratum[0]
                        top_depth = float(stratum[3]) if len(stratum) > 3 else 0
                        bottom_depth = float(stratum[4]) if len(stratum) > 4 else 0
                    else:
                        drill_id = stratum.get('drill_id')
                        top_depth = float(stratum.get('top_depth', 0))
                        bottom_depth = float(stratum.get('bottom_depth', 0))
                    
                    # 找到对应的钻孔
                    drill_elev = 0
                    for drill in drills:
                        if isinstance(drill, (list, tuple)):
                            drill_id_in_drill = drill[0]
                            elevation = float(drill[2]) if len(drill) > 2 else 0
                        else:
                            drill_id_in_drill = drill.get('id')
                            elevation = float(drill.get('elevation', 0))
                        
                        if drill_id_in_drill == drill_id:
                            drill_elev = elevation
                            break
                    
                    # 计算地层的实际高程
                    top_elev = drill_elev - top_depth
                    bottom_elev = drill_elev - bottom_depth
                    
                    max_elev = max(max_elev, top_elev)
                    min_elev = min(min_elev, bottom_elev)
                
                # 计算高度（考虑一些余量）
                height = max_elev - min_elev
                self.height_edit.setText(f"{height:.2f}")
                
                # 按窗口比例尺计算图框大小
                # 获取当前选中的比例尺
                horizontal_scale_text = self.horizontal_scale_combo.currentText()
                vertical_scale_text = self.vertical_scale_combo.currentText()
                
                # 解析比例尺值（如 "1:1000" -> 1000）
                horizontal_scale = int(horizontal_scale_text.split(':')[1])
                vertical_scale = int(vertical_scale_text.split(':')[1])
                
                # 计算比例尺因子
                horizontal_scale_factor = 1000.0 / horizontal_scale  # 单位/米
                vertical_scale_factor = 1000.0 / vertical_scale  # 单位/米
                
                # 计算实际图纸尺寸（单位：毫米）
                actual_width_mm = length * horizontal_scale_factor
                actual_height_mm = height * vertical_scale_factor
                
                # 添加一些边距（例如10%）
                actual_width_mm *= 1.1
                actual_height_mm *= 1.1
                
                # 预定义的图框尺寸（宽*高，单位：毫米）
                frame_sizes = {
                    "A0 841*1189": (841, 1189),
                    "A0 1189*841": (1189, 841),
                    "A1 594*841": (594, 841),
                    "A1 841*594": (841, 594),
                    "A2 420*594": (420, 594),
                    "A2 594*420": (594, 420),
                    "A3 297*420": (297, 420),
                    "A3 420*297": (420, 297),
                    "A4 210*297": (210, 297),
                    "A4 297*210": (297, 210)
                }
                
                # 找到最合适的图框尺寸
                best_frame = None
                best_ratio = float('inf')
                
                for frame_name, (frame_width, frame_height) in frame_sizes.items():
                    # 计算图框与实际尺寸的比例
                    width_ratio = frame_width / actual_width_mm
                    height_ratio = frame_height / actual_height_mm
                    
                    # 找到能够容纳实际尺寸的最小图框
                    if width_ratio >= 1 and height_ratio >= 1:
                        # 计算综合比例，选择最接近1的
                        current_ratio = max(width_ratio, height_ratio)
                        if current_ratio < best_ratio:
                            best_ratio = current_ratio
                            best_frame = frame_name
                
                # 设置最合适的图框尺寸
                if best_frame:
                    self.frame_size_combo.setCurrentText(best_frame)
                else:
                    # 如果没有合适的预定义尺寸，使用自定义尺寸
                    self.frame_size_combo.setCurrentText("自定义尺寸")
                    self.custom_width_edit.setValue(actual_width_mm)
                    self.custom_height_edit.setValue(actual_height_mm)
        else:
            # 清空文本框
            self.length_edit.setText("")
            self.height_edit.setText("")
    
    def on_frame_size_changed(self, index):
        """
        图框尺寸选择变化事件处理
        
        Args:
            index: 选中项的索引
        """
        # 根据选中的图框尺寸显示或隐藏自定义尺寸输入
        frame_size = self.frame_size_combo.currentText()
        if frame_size == "自定义尺寸":
            self.custom_width_edit.show()
            self.custom_height_edit.show()
        else:
            self.custom_width_edit.hide()
            self.custom_height_edit.hide()
    
    def connect_signals(self):
        """
        连接信号
        """
        pass
    
    def generate_cad_profile(self):
        """
        在AutoCAD中生成剖面图
        """
        try:
            logger.info("开始在AutoCAD中生成剖面图")
            
            # 获取选中的剖面线
            selected_items = self.profile_list.selectedItems()
            if not selected_items:
                logger.warning("在AutoCAD中生成剖面图失败：未选中剖面线")
                QMessageBox.warning(self, "警告", "请先选择剖面线")
                return False
            
            profile_id = selected_items[0].data(Qt.UserRole)
            logger.info(f"开始在AutoCAD中生成剖面线ID为{profile_id}的剖面图")
            
            # 直接调用当前类的AutoCAD生成方法
            result = self._generate_cad_profile(profile_id)
            if result:
                QMessageBox.information(self, "成功", f"已在AutoCAD中生成剖面线ID为 {profile_id} 的剖面图")
                return True
            else:
                QMessageBox.warning(self, "警告", f"在AutoCAD中生成剖面线ID为 {profile_id} 的剖面图失败")
                return False
        except Exception as e:
            logger.error(f"在AutoCAD中生成剖面图失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
            QMessageBox.warning(self, "错误", f"在AutoCAD中生成剖面图失败: {str(e)}")
            return False
            
    def _generate_cad_profile(self, profile_id):
        """
        在AutoCAD中生成剖面图
        
        Returns:
            bool: 是否生成成功
        """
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
                
                # 在连接CAD后，将数据库中所有PAT文件的填充比例改为1
                logger.info("开始更新数据库中所有PAT文件的填充比例为1")
                try:
                    # 更新数据库中所有PAT文件的填充比例
                    update_query = """
                        UPDATE layer_classification 
                        SET pattern_scale = 1 
                        WHERE pattern_file IS NOT NULL AND pattern_file != ''
                    """
                    self.business_manager.db_manager.execute_query(update_query)
                    logger.info("成功更新数据库中所有PAT文件的填充比例为1")
                except Exception as e:
                    logger.error(f"更新PAT文件填充比例失败: {str(e)}")
                    # 这里不抛出异常，只记录日志，继续执行后续操作
                
                # 重新获取文档对象，确保其有效性
                try:
                    doc = acad.ActiveDocument
                    if not doc:
                        doc = acad.Documents.Add()
                        logger.info("重新创建了新的AutoCAD文档")
                    logger.info("成功获取有效的AutoCAD文档对象")
                except Exception as e:
                    logger.error(f"无法重新获取AutoCAD文档: {str(e)}")
                    raise Exception(f"无法重新获取AutoCAD文档: {str(e)}")
                
                # 访问ModelSpace
                try:
                    model = doc.ModelSpace
                    logger.info("成功获取AutoCAD ModelSpace")
                except AttributeError as e:
                    logger.error(f"无法访问ModelSpace属性: {str(e)}")
                    # 尝试使用另一种方式访问ModelSpace
                    try:
                        # 尝试使用Documents.Item(index).ModelSpace
                        model = acad.Documents.Item(0).ModelSpace
                        logger.info("通过Documents.Item(0).ModelSpace成功获取ModelSpace")
                    except Exception as e2:
                        logger.error(f"通过Documents.Item(0).ModelSpace访问也失败: {str(e2)}")
                        raise Exception(f"无法访问AutoCAD ModelSpace: {str(e)}")
                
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
                
                # 获取剖面线数据
                profile_data = self.get_profile_data(profile_id)
                if not profile_data:
                    QMessageBox.warning(self, "警告", "获取剖面线数据失败")
                    return False
                
                # 获取用户选择的图框尺寸
                frame_size = self.frame_size_combo.currentText()
                if frame_size == "自定义尺寸":
                    frame_width = self.custom_width_edit.value()
                    frame_height = self.custom_height_edit.value()
                else:
                    # 解析预定义图框尺寸，如 "A0 841*1189"
                    size_part = frame_size.split(" ")[1]
                    frame_width, frame_height = map(float, size_part.split("*"))
                
                # 将图框尺寸添加到profile_data中
                profile_data['frame_size'] = {
                    'width': frame_width,
                    'height': frame_height
                }
                
                # 调用draw_profile_directly方法绘制剖面图
                result = self.draw_profile_directly(doc, model, profile_data)
                if result:
                    return True
                else:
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
                SELECT profile_name, direction, horizontal_scale, vertical_scale, project_id, point_spacing 
                FROM profile_lines 
                WHERE id = ?
            """
            profile_result = self.business_manager.db_manager.execute_query(profile_query, (profile_id,))
            
            if not profile_result:
                logger.warning(f"未找到剖面线ID为{profile_id}的基本信息")
                return None
            
            # 确保profile_info是字典格式，包含project_id和point_spacing
            profile_info = {}
            if isinstance(profile_result[0], (list, tuple)):
                # 如果结果是列表/元组，转换为字典
                profile_info = {
                    'profile_name': profile_result[0][0],
                    'direction': profile_result[0][1],
                    'horizontal_scale': profile_result[0][2],
                    'vertical_scale': profile_result[0][3],
                    'project_id': profile_result[0][4] if len(profile_result[0]) > 4 else 1,
                    'point_spacing': profile_result[0][5] if len(profile_result[0]) > 5 else ''
                }
            else:
                # 如果结果已经是字典，直接使用
                profile_info = profile_result[0].copy()
                if 'project_id' not in profile_info:
                    profile_info['project_id'] = 1
                if 'point_spacing' not in profile_info:
                    profile_info['point_spacing'] = ''
            
            # 查询关联的钻孔ID列表（保留顺序）
            association_query = """
                SELECT drilling_point_id FROM profile_drilling_points 
                WHERE profile_id = ?
                ORDER BY id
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
                SELECT dp.id, dp.point_code, dp.elevation, dp.final_depth, dp.x_coordinate, dp.y_coordinate
                FROM drilling_points dp
                WHERE dp.id IN ({placeholders})
            """
            drills = self.business_manager.db_manager.execute_query(drill_query, drill_ids)
            
            # 查询地层数据
            stratum_query = f"""
                SELECT dp.id as drill_id, ds.stratum_name, ds.layer_name, ds.top_depth, ds.bottom_depth, ds.stratum_order 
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
    
    def load_stratum_connections_from_db(self, profile_id, project_id):
        """
        从数据库加载地层连线数据
        
        Args:
            profile_id: 剖面线ID
            project_id: 项目ID
            
        Returns:
            list: 地层连线数据列表
        """
        try:
            logger.info(f"开始从数据库加载地层连线数据: profile_id={profile_id}, project_id={project_id}")
            
            if not self.business_manager or not hasattr(self.business_manager, 'db_manager'):
                logger.error("业务管理器或db_manager未初始化")
                return []
            
            # 尝试多种可能的表名
            table_names = ['stratum_connections', 'profile_stratum_connections', 'geotech_connections']
            
            for table_name in table_names:
                try:
                    query = f"""
                        SELECT * FROM {table_name}
                        WHERE profile_id = ? AND project_id = ?
                        ORDER BY id
                    """
                    logger.info(f"尝试查询表: {table_name}, SQL: {query}")
                    
                    connections = self.business_manager.db_manager.execute_query(query, (profile_id, project_id))
                    
                    if connections:
                        logger.info(f"成功从表 {table_name} 加载到 {len(connections)} 条地层连线数据")
                        return connections
                    else:
                        logger.info(f"表 {table_name} 中没有找到匹配的地层连线数据")
                        
                except Exception as e:
                    logger.warning(f"查询表 {table_name} 失败: {str(e)}")
                    continue
            
            # 如果上述表都不存在，尝试查询所有表结构
            logger.info("尝试查询数据库中的所有表结构...")
            try:
                tables_query = "SELECT name FROM sqlite_master WHERE type='table'"
                tables = self.business_manager.db_manager.execute_query(tables_query)
                logger.info(f"数据库中的表: {[table['name'] for table in tables]}")
                
                # 查找包含connection关键词的表
                connection_tables = [table['name'] for table in tables if 'connection' in table['name'].lower()]
                logger.info(f"包含connection关键词的表: {connection_tables}")
                
                for table_name in connection_tables:
                    try:
                        # 查询表结构
                        table_info_query = f"PRAGMA table_info({table_name})"
                        table_info = self.business_manager.db_manager.execute_query(table_info_query)
                        columns = [col['name'] for col in table_info]
                        logger.info(f"表 {table_name} 的列: {columns}")
                        
                        # 检查是否包含必要的字段
                        required_columns = ['profile_id', 'stratum_id']
                        if all(col in columns for col in required_columns):
                            query = f"SELECT * FROM {table_name} WHERE profile_id = ?"
                            connections = self.business_manager.db_manager.execute_query(query, (profile_id,))
                            
                            if connections:
                                logger.info(f"从表 {table_name} 找到 {len(connections)} 条连线数据")
                                return connections
                                
                    except Exception as e:
                        logger.warning(f"查询表 {table_name} 失败: {str(e)}")
                        continue
                        
            except Exception as e:
                logger.error(f"查询数据库表结构失败: {str(e)}")
            
            logger.warning("未找到任何地层连线数据")
            return []
            
        except Exception as e:
            logger.error(f"加载地层连线数据失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
            return []
    
    def check_database_connection_data(self, profile_id, project_id):
        """
        检查数据库连接数据的详细状态
        
        Args:
            profile_id: 剖面线ID
            project_id: 项目ID
        """
        try:
            logger.info("=== 开始详细检查数据库连接数据 ===")
            
            if not self.business_manager or not hasattr(self.business_manager, 'db_manager'):
                logger.error("业务管理器或db_manager未初始化")
                return
            
            # 1. 检查数据库连接
            db_manager = self.business_manager.db_manager
            if not db_manager:
                logger.error("db_manager为空")
                return
                
            # 2. 检查所有表
            tables_query = "SELECT name FROM sqlite_master WHERE type='table'"
            tables = db_manager.execute_query(tables_query)
            logger.info(f"数据库中的所有表: {[table['name'] for table in tables]}")
            
            # 3. 特别检查可能包含连线数据的表
            potential_tables = ['stratum_connections', 'profile_stratum_connections',
                               'geotech_connections', 'stratum_lines', 'profile_lines_data']
            
            for table_name in potential_tables:
                if table_name in [table['name'] for table in tables]:
                    logger.info(f"检查表: {table_name}")
                    
                    # 检查表结构
                    try:
                        table_info_query = f"PRAGMA table_info({table_name})"
                        table_info = db_manager.execute_query(table_info_query)
                        logger.info(f"表 {table_name} 结构: {[col['name'] for col in table_info]}")
                        
                        # 检查数据
                        data_query = f"SELECT * FROM {table_name} LIMIT 5"
                        sample_data = db_manager.execute_query(data_query)
                        logger.info(f"表 {table_name} 示例数据: {sample_data}")
                        
                        # 检查特定剖面线的数据
                        if 'profile_id' in [col['name'] for col in table_info]:
                            specific_query = f"SELECT COUNT(*) as count FROM {table_name} WHERE profile_id = ?"
                            count_result = db_manager.execute_query(specific_query, (profile_id,))
                            logger.info(f"表 {table_name} 中剖面线 {profile_id} 的数据条数: {count_result}")
                            
                    except Exception as e:
                        logger.warning(f"检查表 {table_name} 失败: {str(e)}")
            
            logger.info("=== 数据库连接数据检查完成 ===")
            
        except Exception as e:
            logger.error(f"检查数据库连接数据失败: {str(e)}")
    
    def enhanced_get_profile_data(self, profile_id):
        """
        增强版的获取剖面线数据方法，包含详细的地层连线检查
        
        Args:
            profile_id: 剖面线ID
            
        Returns:
            dict: 增强的剖面线数据
        """
        try:
            logger.info(f"开始增强版获取剖面线数据: profile_id={profile_id}")
            
            # 首先调用原始方法
            profile_data = self.get_profile_data(profile_id)
            
            if not profile_data:
                logger.error("获取基本剖面线数据失败")
                return None
            
            # 获取项目ID
            profile_info = profile_data.get('profile_info', {})
            project_id = profile_info.get('project_id', 1)
            
            # 详细检查数据库连接数据
            self.check_database_connection_data(profile_id, project_id)
            
            # 加载地层连线数据
            stratum_connections = self.load_stratum_connections_from_db(profile_id, project_id)
            
            # 将连线数据添加到剖面线数据中
            profile_data['stratum_connections'] = stratum_connections
            logger.info(f"成功添加 {len(stratum_connections)} 条地层连线数据到剖面线数据中")
            
            return profile_data
            
        except Exception as e:
            logger.error(f"增强版获取剖面线数据失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
            return self.get_profile_data(profile_id)  # 回退到原始方法
            
    def validate_fill_boundary(self, stratum_id, connections, stratum_data):
        """
        验证填充边界是否符合要求
        每个填充边界须有两条线为stratum_connections数据表地层连线
        两条线中间地层为同一地层
        
        Args:
            stratum_id: 地层ID
            connections: 地层连线数据列表
            stratum_data: 地层数据
            
        Returns:
            bool: 是否符合填充要求
        """
        try:
            logger.info(f"开始验证填充边界: stratum_id={stratum_id}")
            
            # 统计与当前地层相关的连接数
            related_connections = []
            intermediate_strata = set()
            
            for conn in connections:
                # 检查连接是否与当前地层相关
                conn_stratum_id = None
                conn_stratum2_id = None
                
                if isinstance(conn, dict):
                    conn_stratum_id = conn.get('stratum_id')
                    conn_stratum2_id = conn.get('stratum2_id', conn_stratum_id)
                else:
                    # 元组格式，假设stratum_id在第5个位置，stratum2_id在第6个位置
                    if len(conn) > 5:
                        conn_stratum_id = conn[5]
                    if len(conn) > 6:
                        conn_stratum2_id = conn[6] or conn_stratum_id
                
                # 检查连接是否与当前地层相关
                if conn_stratum_id == stratum_id or conn_stratum2_id == stratum_id:
                    related_connections.append(conn)
                    
                    # 提取中间地层ID
                    if conn_stratum_id != stratum_id:
                        intermediate_strata.add(conn_stratum_id)
                    if conn_stratum2_id != stratum_id:
                        intermediate_strata.add(conn_stratum2_id)
            
            # 验证条件1：至少有两条相关连接
            if len(related_connections) < 2:
                logger.warning(f"填充边界验证失败: 地层 {stratum_id} 只有 {len(related_connections)} 条相关连接，至少需要2条")
                return False
            
            # 验证条件2：中间地层为同一地层
            if len(intermediate_strata) != 1:
                logger.warning(f"填充边界验证失败: 地层 {stratum_id} 的中间地层数量为 {len(intermediate_strata)}，必须为1个")
                return False
            
            logger.info(f"填充边界验证成功: 地层 {stratum_id} 有 {len(related_connections)} 条相关连接，中间地层为 {intermediate_strata.pop()}")
            return True
        except Exception as e:
            logger.error(f"验证填充边界失败: {str(e)}")
            return False
    
    def find_stratum_by_id(self, drill_id, stratum_id, stratum_order=1):
        """根据钻孔ID和地层ID查找地层数据"""
        try:
            # 尝试多种键格式
            possible_drill_keys = [drill_id, str(drill_id)]
            if isinstance(drill_id, str) and drill_id.isdigit():
                possible_drill_keys.append(int(drill_id))
            
            for drill_key in possible_drill_keys:
                if drill_key in self.stratum_dict:
                    drill_strata = self.stratum_dict[drill_key]
                    
                    # 优先精确匹配
                    if stratum_id in drill_strata:
                        stratum = drill_strata[stratum_id]
                        if stratum.get('stratum_order', 1) == stratum_order:
                            return stratum
                    
                    # 备用：搜索包含地层ID的键
                    for key, stratum in drill_strata.items():
                        if stratum_id in str(key) and stratum.get('stratum_order', 1) == stratum_order:
                            return stratum
            
            return None
        except Exception as e:
            logger.error(f"查找地层数据失败: drill_id={drill_id}, stratum_id={stratum_id}, error={str(e)}")
            return None
    
    def calculate_cad_coordinates(self, drill, stratum, min_elevation, margin, h_scale, v_scale):
        """统一计算CAD坐标"""
        try:
            x = drill['x']
            # 计算正确的比例尺因子：1000 / 比例尺值 单位/米
            v_scale_factor = 1000.0 / v_scale
            top_y = margin + (stratum['top_elev'] - min_elevation) * v_scale_factor
            bottom_y = margin + (stratum['bottom_elev'] - min_elevation) * v_scale_factor
            return x, top_y, bottom_y
        except KeyError as e:
            logger.error(f"计算坐标时缺少必要字段: {e}")
            return None, None, None
    
    def draw_stratum_connection(self, model, from_point, to_point, connection_type, stratum_id):
        """绘制地层连线"""
        try:
            if not all([from_point, to_point]):
                logger.error(f"绘制连线失败：起点或终点坐标无效")
                return False
            
            start_x, start_y, _ = from_point
            end_x, end_y, _ = to_point
            
            # 创建连线
            start_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [start_x, start_y, 0.0])
            end_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [end_x, end_y, 0.0])
            
            line = model.AddLine(start_point, end_point)
            line.Layer = "Geotech_DiCengLianXian"
            line.Color = 5  # 蓝色
            
            logger.info(f"成功绘制{connection_type}连线: {stratum_id}")
            return True
            
        except Exception as e:
            logger.error(f"绘制连线失败: {str(e)}")
            return False
    
    def draw_autocad_lines_from_connections(self, doc, model, connections, drill_dict, stratum_dict, scale_params, hatch_mapping):
        """
        根据保存的地层连接关系，在AutoCAD中绘制连线
        
        Args:
            doc: AutoCAD文档对象
            model: AutoCAD模型空间对象
            connections: 从数据库加载的连接数据
            drill_dict: 钻孔位置数据，格式为{drill_id: {'x': x, 'y': y, 'elevation': elevation}}
            stratum_dict: 地层数据，格式为{drill_id: {stratum_id: {'top_elev': top_elev, 'bottom_elev': bottom_elev}}}
            scale_params: 比例尺参数，包含水平和垂直比例尺
            hatch_mapping: 地层填充参数映射字典
        
        Returns:
            dict: 地层范围信息，包含每个地层的开始/结束位置和尖灭信息
        """
        # 初始化地层范围记录
        stratum_ranges = {}
        
        import win32com.client
        import pythoncom
        import math
        import os
        
        logger.info("=== 开始执行draw_autocad_lines_from_connections函数 ===")
        logger.info(f"共接收到 {len(connections)} 条连接数据")
        
        # 设置图层
        if "Geotech_DiCengLianXian" in [layer.Name for layer in doc.Layers]:
            doc.ActiveLayer = doc.Layers.Item("Geotech_DiCengLianXian")
        else:
            # 如果图层不存在，创建它
            layer = doc.Layers.Add("Geotech_DiCengLianXian")
            layer.Color = 8  # 深灰色
            doc.ActiveLayer = layer
        
        # 从scale_params中获取比例尺和其他参数
        h_scale = scale_params.get('h_scale', 1000)  # 水平比例尺默认1:1000
        v_scale = scale_params.get('v_scale', 200)  # 垂直比例尺默认1:200
        margin = scale_params.get('margin', 100)  # 边距默认100
        min_elevation = scale_params.get('min_elevation', 0)  # 最小高程
        
        # 计算正确的比例尺因子：1000 / 比例尺值 单位/米
        h_scale_factor = 1000.0 / h_scale
        v_scale_factor = 1000.0 / v_scale
        logger.info(f"正确的比例尺因子：水平={h_scale_factor} 单位/米，垂直={v_scale_factor} 单位/米")
        
        drawn_lines = 0
        skipped_lines = 0
        
        for conn in connections:
            logger.info(f"处理连接数据: {conn}")
            
            # 处理字典类型的结果
            if isinstance(conn, dict):
                project_id = conn.get('project_id')
                profile_id = conn.get('profile_id')
                stratum_id = conn.get('stratum_id')
                stratum2_id = conn.get('stratum2_id', stratum_id)  # 获取右侧地层ID
                # 使用实际保存的stratum_order和stratum_order2（层底深度），不使用默认值1
                stratum_order = conn.get('stratum_order')
                stratum_order2 = conn.get('stratum_order2')
                drill_from_id = conn.get('drill_from_id')
                drill_to_id = conn.get('drill_to_id')
                from_type = conn.get('from_type')
                to_type = conn.get('to_type')
                connection_type = conn.get('connection_type')
                is_auto = conn.get('is_auto', 0)
            else:
                # 处理元组类型的结果，确保索引正确
                # 查询语句返回的字段顺序：id, project_id, profile_id, stratum_order, stratum_order2, stratum_id, stratum2_id, drill_from_id, drill_to_id, from_type, to_type, connection_type, is_auto, created_at, updated_at
                try:
                    project_id = conn[1] if len(conn) > 1 else None
                    profile_id = conn[2] if len(conn) > 2 else None
                    stratum_order = conn[3] if len(conn) > 3 else None
                    stratum_order2 = conn[4] if len(conn) > 4 else None
                    stratum_id = conn[5] if len(conn) > 5 else None
                    stratum2_id = conn[6] if len(conn) > 6 else stratum_id  # 获取右侧地层ID
                    drill_from_id = conn[7] if len(conn) > 7 else None
                    drill_to_id = conn[8] if len(conn) > 8 else None
                    from_type = conn[9] if len(conn) > 9 else None
                    to_type = conn[10] if len(conn) > 10 else None
                    connection_type = conn[11] if len(conn) > 11 else None
                    is_auto = conn[12] if len(conn) > 12 else 0
                except IndexError as e:
                    logger.error(f"处理元组类型连接数据失败: {str(e)}, conn: {conn}")
                    skipped_lines += 1
                    continue
            
            # 确保必填字段存在，即使缺少也尝试绘制
            if not stratum_id:
                stratum_id = f"default_stratum_{connection_type}" if connection_type else "default_stratum"
                logger.warning(f"缺少stratum_id，使用默认值: {stratum_id}")
            
            if not drill_from_id:
                drill_from_id = f"default_drill_{connection_type}" if connection_type else "default_drill"
                logger.warning(f"缺少drill_from_id，使用默认值: {drill_from_id}")
            
            # 确保钻孔字典中存在默认钻孔
            if drill_from_id not in drill_dict:
                # 创建默认钻孔数据
                default_drill_x = 0
                default_drill_y = 0
                default_drill_elevation = min_elevation
                
                # 如果有其他钻孔，使用第一个钻孔的位置作为参考
                if drill_dict:
                    first_drill = next(iter(drill_dict.values()))
                    default_drill_x = first_drill['x'] + 100  # 向右偏移100单位
                    default_drill_y = first_drill['y']
                    default_drill_elevation = first_drill['elevation']
                
                # 添加默认钻孔到drill_dict
                drill_dict[drill_from_id] = {
                    'x': default_drill_x,
                    'y': default_drill_y,
                    'elevation': default_drill_elevation
                }
                logger.warning(f"添加默认钻孔数据: drill_from_id={drill_from_id}, x={default_drill_x}")
            
            # 确保to_drill也存在
            if drill_to_id and drill_to_id not in drill_dict:
                # 创建默认目标钻孔数据
                default_to_x = drill_dict[drill_from_id]['x'] + 50  # 向右偏移50单位
                default_to_y = drill_dict[drill_from_id]['y']
                default_to_elevation = drill_dict[drill_from_id]['elevation']
                
                # 添加默认目标钻孔到drill_dict
                drill_dict[drill_to_id] = {
                    'x': default_to_x,
                    'y': default_to_y,
                    'elevation': default_to_elevation
                }
                logger.warning(f"添加默认目标钻孔数据: drill_to_id={drill_to_id}, x={default_to_x}")
            
            # 确保钻孔存在，之前已经处理过默认钻孔，这里应该不会再出现问题
            # 但为了保险起见，再次检查并处理
            if drill_from_id not in drill_dict:
                # 这种情况应该不会发生，因为前面已经处理过
                logger.error(f"钻孔{drill_from_id}不存在，无法绘制连线")
                skipped_lines += 1
                continue
            
            # 确保to_drill也存在
            if drill_to_id and drill_to_id not in drill_dict:
                # 这种情况应该不会发生，因为前面已经处理过
                logger.error(f"目标钻孔{drill_to_id}不存在，无法绘制连线")
                skipped_lines += 1
                continue
            
            # 为validated_bottom_depth和validated_stratum_order2添加默认值处理，避免None值导致的问题
            validated_bottom_depth = stratum_order if stratum_order is not None else 0.0
            validated_stratum_order2 = stratum_order2 if stratum_order2 is not None else 0.0
            
            # 查找源地层和目标地层
            from_stratum = None
            to_stratum = None
            
            # 查找源地层，使用增强匹配逻辑
            drill_strata = list(stratum_dict.get(drill_from_id, {}).values())
            logger.info(f"在stratum_dict中查找源地层: drill_from_id={drill_from_id}, 可用地层数量: {len(drill_strata)}")
            
            logger.info(f"期望的stratum_id(地层名称-地层编号): {stratum_id}, 期望的bottom_depth(stratum_order): {validated_bottom_depth}")
            
            # 获取钻孔的地面高程
            drill_ground_elev = drill_dict.get(drill_from_id, {}).get('elevation', min_elevation)
            
            # 使用增强匹配逻辑查找最佳匹配地层
            from_stratum = None
            if drill_strata:
                # 提取地层名称（去掉编号部分）
                stratum_name_only = stratum_id.split('-')[0] if '-' in stratum_id else stratum_id
                
                # 使用增强匹配方法
                from_stratum = self.enhanced_stratum_matching(drill_strata, stratum_name_only, validated_bottom_depth)
                
                if from_stratum:
                    logger.info(f"左侧钻孔增强匹配成功: 地层名称={from_stratum.get('stratum_name')}, 层底深度={drill_ground_elev - from_stratum.get('bottom_elev')}, 期望深度={validated_bottom_depth}")
                else:
                    # 增强匹配失败，尝试旧逻辑作为后备
                    logger.warning("增强匹配失败，尝试旧逻辑作为后备")
                    # 遍历该钻孔的所有地层，尝试多种匹配方式
                    for stratum in drill_strata:
                        # 获取地层项的实际信息
                        item_stratum_name = stratum.get('stratum_name', '')
                        item_layer_name = stratum.get('layer_name', '')
                        item_bottom_elev = stratum.get('bottom_elev', min_elevation)
                        
                        # 构建完整的stratum_id格式：地层名称+“-”+地层编号
                        complete_stratum_id = f"{item_stratum_name}-{item_layer_name}"
                        
                        # 同时检查stratum_id和stratum_order匹配，但放宽条件
                        stratum_id_match = (complete_stratum_id == stratum_id or 
                                          stratum_id in complete_stratum_id or
                                          complete_stratum_id in stratum_id)
                        
                        # 计算该地层的相对深度（地面高程 - 地层底部高程）
                        item_bottom_depth = drill_ground_elev - item_bottom_elev
                        
                        # 严格深度匹配条件，误差改为0.1m
                        stratum_order_match = abs(item_bottom_depth - validated_bottom_depth) < 0.1
                        
                        # 匹配条件：满足任一条件即可匹配
                        if stratum_id_match or stratum_order_match:
                            logger.info(f"左侧钻孔旧逻辑匹配成功: stratum_id_match={stratum_id_match}, stratum_order_match={stratum_order_match}, complete_stratum_id={complete_stratum_id}")
                            from_stratum = stratum
                            break
            
            if not from_stratum:
                # 最后尝试直接使用第一个地层项作为后备
                if drill_strata:
                    from_stratum = drill_strata[0]
                    logger.warning(f"使用第一个地层项作为源地层后备: drill_from_id={drill_from_id}")
                else:
                    # 创建默认地层数据，确保即使没有地层数据也能尝试绘制
                    from_stratum = {
                        'top_elev': min_elevation,
                        'bottom_elev': min_elevation - 1.0,
                        'stratum_name': '默认地层',
                        'layer_name': '默认编号'
                    }
                    logger.warning(f"创建默认源地层: drill_from_id={drill_from_id}, stratum_id={stratum_id}")
            
            # 查找目标地层，使用增强匹配逻辑
            if drill_to_id:
                drill_strata2 = list(stratum_dict.get(drill_to_id, {}).values())
                logger.info(f"在stratum_dict中查找目标地层: drill_to_id={drill_to_id}, 可用地层数量: {len(drill_strata2)}")
                
                logger.info(f"期望的目标stratum2_id(地层名称-地层编号): {stratum2_id}, 期望的目标bottom_depth(stratum_order2): {validated_stratum_order2}")
                
                # 获取目标钻孔的地面高程
                to_drill_ground_elev = drill_dict.get(drill_to_id, {}).get('elevation', min_elevation)
                
                # 使用增强匹配逻辑查找最佳匹配地层
                to_stratum = None
                if drill_strata2:
                    # 提取地层名称（去掉编号部分）
                    stratum2_name_only = stratum2_id.split('-')[0] if '-' in stratum2_id else stratum2_id
                    
                    # 使用增强匹配方法
                    to_stratum = self.enhanced_stratum_matching(drill_strata2, stratum2_name_only, validated_stratum_order2)
                    
                    if to_stratum:
                        logger.info(f"右侧钻孔增强匹配成功: 地层名称={to_stratum.get('stratum_name')}, 层底深度={to_drill_ground_elev - to_stratum.get('bottom_elev')}, 期望深度={validated_stratum_order2}")
                    else:
                        # 增强匹配失败，尝试旧逻辑作为后备
                        logger.warning("增强匹配失败，尝试旧逻辑作为后备")
                        # 遍历该钻孔的所有地层，尝试多种匹配方式
                        for stratum in drill_strata2:
                            # 获取地层项的实际信息
                            item_stratum_name = stratum.get('stratum_name', '')
                            item_layer_name = stratum.get('layer_name', '')
                            item_bottom_elev = stratum.get('bottom_elev', min_elevation)
                            
                            # 构建完整的stratum_id格式：地层名称+“-”+地层编号
                            complete_stratum_id = f"{item_stratum_name}-{item_layer_name}"
                            
                            # 同时检查stratum2_id和stratum_order2匹配，但放宽条件
                            stratum2_id_match = (complete_stratum_id == stratum2_id or 
                                               stratum2_id in complete_stratum_id or
                                               complete_stratum_id in stratum2_id)
                            
                            # 计算该地层的相对深度（地面高程 - 地层底部高程）
                            item_bottom_depth = to_drill_ground_elev - item_bottom_elev
                            
                            # 严格深度匹配条件，误差改为0.1m
                            stratum_order2_match = abs(item_bottom_depth - validated_stratum_order2) < 0.1
                            
                            # 匹配条件：满足任一条件即可匹配
                            if stratum2_id_match or stratum_order2_match:
                                logger.info(f"右侧钻孔旧逻辑匹配成功: stratum2_id_match={stratum2_id_match}, stratum_order2_match={stratum_order2_match}, complete_stratum_id={complete_stratum_id}")
                                to_stratum = stratum
                                break
                
                if not to_stratum:
                    # 使用第一个地层项作为后备
                    if drill_strata2:
                        to_stratum = drill_strata2[0]
                        logger.warning(f"使用第一个地层项作为目标地层后备: drill_to_id={drill_to_id}")
                    else:
                        # 创建默认地层数据
                        to_stratum = {
                            'top_elev': min_elevation,
                            'bottom_elev': min_elevation - 1.0,
                            'stratum_name': '默认地层',
                            'layer_name': '默认编号'
                        }
                        logger.warning(f"创建默认目标地层: drill_to_id={drill_to_id}, stratum2_id={stratum2_id}")
            
            # 如果找到源地层，绘制连线
            if from_stratum:
                # 获取钻孔信息
                from_drill = drill_dict[drill_from_id]
                to_drill = drill_dict[drill_to_id] if drill_to_id else None
                
                # 计算地层矩形的中心X坐标（在AutoCAD中，钻孔位置就是地层矩形的中心X）
                from_x = from_drill['x']
                to_x = to_drill['x'] if to_drill else 0
                
                # 获取地层数据中的顶部和底部高程（使用匹配到的地层实际高程）
                # from_stratum和to_stratum是通过匹配逻辑找到的实际地层数据
                stratum_top = from_stratum.get('top_elev', min_elevation)
                stratum_bottom = from_stratum.get('bottom_elev', min_elevation)
                
                # 确保层顶标高大于层底标高
                if stratum_top <= stratum_bottom:
                    stratum_top, stratum_bottom = stratum_bottom, stratum_top
                    logger.warning(f"修正地层数据：层顶标高 {stratum_top}m 应该大于层底标高 {stratum_bottom}m")
                
                logger.info(f"使用匹配到的地层实际高程：顶部标高 {stratum_top}m，底部标高 {stratum_bottom}m")
                
                # 计算起点Y坐标 - 直接使用匹配到的地层实际高程
                if from_type == 'bottom':
                    # bottom类型：使用匹配到的地层实际底部高程
                    from_stratum_elev = stratum_bottom
                    from_y = margin + (from_stratum_elev - min_elevation) * v_scale_factor
                    logger.info(f"底部连接点：使用匹配到的地层实际底部高程 {from_stratum_elev}m，Y坐标 {from_y}")
                elif from_type == 'top':
                    # top类型：使用匹配到的地层实际顶部高程
                    from_stratum_elev = stratum_top
                    from_y = margin + (from_stratum_elev - min_elevation) * v_scale_factor
                    logger.info(f"顶部连接点：使用匹配到的地层实际顶部高程 {from_stratum_elev}m，Y坐标 {from_y}")
                else:  # 根据connection_type推断
                    if connection_type in ['bottom_to_top', 'bottom_to_bottom']:
                        # 推断为底部连接点，使用实际底部高程
                        from_stratum_elev = stratum_bottom
                        from_y = margin + (from_stratum_elev - min_elevation) * v_scale_factor
                        logger.info(f"推断底部连接点：使用匹配到的地层实际底部高程 {from_stratum_elev}m，Y坐标 {from_y}")
                    else:  # 默认使用top
                        # 推断为顶部连接点，使用实际顶部高程
                        from_stratum_elev = stratum_top
                        from_y = margin + (from_stratum_elev - min_elevation) * v_scale_factor
                        logger.info(f"推断顶部连接点：使用匹配到的地层实际顶部高程 {from_stratum_elev}m，Y坐标 {from_y}")
                
                # 计算用于尖灭点的顶部和底部Y坐标
                top_y = margin + (stratum_top - min_elevation) * v_scale_factor
                bottom_y = margin + (stratum_bottom - min_elevation) * v_scale_factor
                
                start_point = (from_x, from_y)
                
                if to_stratum:
                    # 右侧钻孔（终点）：使用匹配到的目标地层实际高程
                    to_stratum_top = to_stratum.get('top_elev', min_elevation)
                    to_stratum_bottom = to_stratum.get('bottom_elev', min_elevation)
                    
                    # 确保层顶标高大于层底标高
                    if to_stratum_top <= to_stratum_bottom:
                        to_stratum_top, to_stratum_bottom = to_stratum_bottom, to_stratum_top
                        logger.warning(f"修正目标地层数据：层顶标高 {to_stratum_top}m 应该大于层底标高 {to_stratum_bottom}m")
                    
                    logger.info(f"使用匹配到的目标地层实际高程：顶部标高 {to_stratum_top}m，底部标高 {to_stratum_bottom}m")
                    
                    # 计算终点Y坐标 - 直接使用匹配到的目标地层实际高程
                    if to_type == 'bottom':
                        # bottom类型：使用匹配到的目标地层实际底部高程
                        to_stratum_elev = to_stratum_bottom
                        to_y = margin + (to_stratum_elev - min_elevation) * v_scale_factor
                        logger.info(f"目标底部连接点：使用匹配到的目标地层实际底部高程 {to_stratum_elev}m，Y坐标 {to_y}")
                    elif to_type == 'top':
                        # top类型：使用匹配到的目标地层实际顶部高程
                        to_stratum_elev = to_stratum_top
                        to_y = margin + (to_stratum_elev - min_elevation) * v_scale_factor
                        logger.info(f"目标顶部连接点：使用匹配到的目标地层实际顶部高程 {to_stratum_elev}m，Y坐标 {to_y}")
                    else:  # 根据connection_type推断
                        if connection_type in ['top_to_bottom', 'bottom_to_bottom']:
                            # 推断为底部连接点，使用实际底部高程
                            to_stratum_elev = to_stratum_bottom
                            to_y = margin + (to_stratum_elev - min_elevation) * v_scale_factor
                            logger.info(f"推断目标底部连接点：使用匹配到的目标地层实际底部高程 {to_stratum_elev}m，Y坐标 {to_y}")
                        else:  # 默认使用top
                            # 推断为顶部连接点，使用实际顶部高程
                            to_stratum_elev = to_stratum_top
                            to_y = margin + (to_stratum_elev - min_elevation) * v_scale_factor
                            logger.info(f"推断目标顶部连接点：使用匹配到的目标地层实际顶部高程 {to_stratum_elev}m，Y坐标 {to_y}")
                    
                    end_point = (to_x, to_y)
                    
                    # 在AutoCAD中绘制连线
                    try:
                        start_point_variant = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [start_point[0], start_point[1], 0.0])
                        end_point_variant = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [end_point[0], end_point[1], 0.0])
                        
                        line = model.AddLine(start_point_variant, end_point_variant)
                        line.Layer = "Geotech_DiCengLianXian"
                        line.Color = 5  # 蓝色
                        drawn_lines += 1
                        logger.info(f"在AutoCAD中绘制了连线: {start_point} -> {end_point}")
                        
                        # 记录正常连接点信息 - 恢复原来的逻辑，确保普通地层区域能被正确填充
                        # 记录起点地层范围
                        start_stratum_key = f"{stratum_id}-{drill_from_id}"
                        if start_stratum_key not in stratum_ranges:
                            stratum_ranges[start_stratum_key] = {
                                'stratum_id': stratum_id,
                                'from_drill': drill_from_id,
                                'points': [],
                                'pinchout': None
                            }
                        stratum_ranges[start_stratum_key]['points'].append(start_point)
                        
                        # 记录终点地层范围
                        end_stratum_key = f"{stratum2_id}-{drill_to_id}"
                        if end_stratum_key not in stratum_ranges:
                            stratum_ranges[end_stratum_key] = {
                                'stratum_id': stratum2_id,
                                'from_drill': drill_to_id,
                                'points': [],
                                'pinchout': None
                            }
                        stratum_ranges[end_stratum_key]['points'].append(end_point)
                        
                        # 为普通地层创建完整的四边形边界 - 仅为top_to_top和bottom_to_bottom连接类型
                        if connection_type in ['top_to_top', 'bottom_to_bottom']:
                            # 创建完整的四边形边界，连接两个钻孔的顶部和底部
                            quad_stratum_key = f"{stratum_id}-{drill_from_id}-{drill_to_id}"
                            if quad_stratum_key not in stratum_ranges:
                                # 计算左侧地层的顶部和底部点
                                left_top_point = (from_x, top_y)
                                left_bottom_point = (from_x, bottom_y)
                                
                                # 计算右侧地层的顶部和底部点
                                right_top_y = margin + (to_stratum_top - min_elevation) * v_scale_factor
                                right_bottom_y = margin + (to_stratum_bottom - min_elevation) * v_scale_factor
                                right_top_point = (to_x, right_top_y)
                                right_bottom_point = (to_x, right_bottom_y)
                                
                                # 创建完整的四边形边界
                                quad_boundary_points = [
                                    left_top_point,      # 左上
                                    right_top_point,     # 右上
                                    right_bottom_point,  # 右下
                                    left_bottom_point,   # 左下
                                    left_top_point       # 闭合
                                ]
                                
                                stratum_ranges[quad_stratum_key] = {
                                    'stratum_id': stratum_id,
                                    'from_drill': drill_from_id,
                                    'to_drill': drill_to_id,
                                    'points': quad_boundary_points,
                                    'pinchout': None,
                                    'is_quadrilateral': True  # 标记为四边形区域
                                }
                    except Exception as e:
                        logger.error(f"在AutoCAD中绘制连线失败: {str(e)}")
                        skipped_lines += 1
                        continue
                
                elif connection_type in ['left_taper', 'bottom_to_left_taper', 'top_to_left_taper']:
                    # 左尖灭 - 从钻孔左侧向左边延伸
                    try:
                        logger.info(f"处理左尖灭连接: connection_type={connection_type}, drill_from_id={drill_from_id}")
                        
                        top_point = (from_x, top_y)
                        bottom_point = (from_x, bottom_y)
                        
                        # 计算尖灭点位置：位于相邻两个钻孔间距的一半处
                        # 找到当前钻孔左侧最近的钻孔
                        left_drills = []
                        for drill_id, drill in drill_dict.items():
                            if drill_id != drill_from_id and drill['x'] < from_x:
                                left_drills.append(drill)
                        
                        # 计算左尖灭点位置
                        if left_drills:
                            # 找到左侧最近的钻孔
                            left_drills.sort(key=lambda x: from_x - x['x'])  # 按距离排序
                            nearest_left_drill = left_drills[0]
                            # 计算间距的一半
                            half_distance = (from_x - nearest_left_drill['x']) / 2
                            left_x = from_x - half_distance
                        else:
                            # 如果没有左侧钻孔，使用默认值50
                            left_x = from_x - 50
                        
                        middle_y = (top_y + bottom_y) / 2
                        
                        logger.info(f"左尖灭点坐标: ({left_x}, {middle_y})")
                        logger.info(f"顶部点: {top_point}, 底部点: {bottom_point}")
                        
                        # 绘制左尖灭线：顶部到尖灭点
                        line1 = model.AddLine(
                            win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [top_point[0], top_point[1], 0.0]),
                            win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [left_x, middle_y, 0.0])
                        )
                        line1.Layer = "Geotech_DiCengLianXian"
                        line1.Color = 5  # 蓝色
                        drawn_lines += 1
                        
                        # 绘制左尖灭线：尖灭点到底部
                        line2 = model.AddLine(
                            win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [left_x, middle_y, 0.0]),
                            win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [bottom_point[0], bottom_point[1], 0.0])
                        )
                        line2.Layer = "Geotech_DiCengLianXian"
                        line2.Color = 5  # 蓝色
                        drawn_lines += 1
                        
                        logger.info(f"在AutoCAD中绘制了左尖灭线: {top_point} -> ({left_x}, {middle_y}) -> {bottom_point}")
                        
                        # 记录左尖灭点信息
                        stratum_key = f"{stratum_id}-{drill_from_id}"
                        if stratum_key not in stratum_ranges:
                            stratum_ranges[stratum_key] = {
                                'stratum_id': stratum_id,
                                'from_drill': drill_from_id,
                                'points': [],
                                'pinchout': 'left',
                                'pinchout_point': (left_x, middle_y)
                            }
                        stratum_ranges[stratum_key]['points'].extend([top_point, (left_x, middle_y), bottom_point])
                    except Exception as e:
                        logger.error(f"在AutoCAD中绘制左尖灭线失败: {str(e)}")
                        skipped_lines += 2
                        continue
                
                elif connection_type in ['right_taper', 'bottom_to_right_taper', 'top_to_right_taper']:
                    # 右尖灭 - 从钻孔右侧向右边延伸
                    try:
                        logger.info(f"处理右尖灭连接: connection_type={connection_type}, drill_from_id={drill_from_id}")
                        
                        top_point = (from_x, top_y)
                        bottom_point = (from_x, bottom_y)
                        
                        # 计算尖灭点位置：位于相邻两个钻孔间距的一半处
                        # 找到当前钻孔右侧最近的钻孔
                        right_drills = []
                        for drill_id, drill in drill_dict.items():
                            if drill_id != drill_from_id and drill['x'] > from_x:
                                right_drills.append(drill)
                        
                        # 计算右尖灭点位置
                        if right_drills:
                            # 找到右侧最近的钻孔
                            right_drills.sort(key=lambda x: x['x'] - from_x)  # 按距离排序
                            nearest_right_drill = right_drills[0]
                            # 计算间距的一半
                            half_distance = (nearest_right_drill['x'] - from_x) / 2
                            right_x = from_x + half_distance
                        else:
                            # 如果没有右侧钻孔，使用默认值50
                            right_x = from_x + 50
                        
                        middle_y = (top_y + bottom_y) / 2
                        
                        logger.info(f"右尖灭点坐标: ({right_x}, {middle_y})")
                        logger.info(f"顶部点: {top_point}, 底部点: {bottom_point}")
                        
                        # 绘制右尖灭线：顶部到尖灭点
                        line1 = model.AddLine(
                            win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [top_point[0], top_point[1], 0.0]),
                            win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [right_x, middle_y, 0.0])
                        )
                        line1.Layer = "Geotech_DiCengLianXian"
                        line1.Color = 5  # 蓝色
                        drawn_lines += 1
                        
                        # 绘制右尖灭线：尖灭点到底部
                        line2 = model.AddLine(
                            win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [right_x, middle_y, 0.0]),
                            win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [bottom_point[0], bottom_point[1], 0.0])
                        )
                        line2.Layer = "Geotech_DiCengLianXian"
                        line2.Color = 5  # 蓝色
                        drawn_lines += 1
                        
                        logger.info(f"在AutoCAD中绘制了右尖灭线: {top_point} -> ({right_x}, {middle_y}) -> {bottom_point}")
                        
                        # 记录右尖灭点信息
                        stratum_key = f"{stratum_id}-{drill_from_id}"
                        if stratum_key not in stratum_ranges:
                            stratum_ranges[stratum_key] = {
                                'stratum_id': stratum_id,
                                'from_drill': drill_from_id,
                                'points': [],
                                'pinchout': 'right',
                                'pinchout_point': (right_x, middle_y)
                            }
                        stratum_ranges[stratum_key]['points'].extend([top_point, (right_x, middle_y), bottom_point])
                    except Exception as e:
                        logger.error(f"在AutoCAD中绘制右尖灭线失败: {str(e)}")
                        skipped_lines += 2
                        continue
                else:
                    # 根据connection_type处理其他类型的连接
                    if connection_type:
                        logger.info(f"未处理的连接类型: {connection_type}，使用默认连接方式")
                        # 默认绘制一条线
                        try:
                            # 计算默认连接点的Y坐标，使用已经计算好的from_y作为起点
                            default_start_point = (from_x, from_y)
                            
                            # 如果没有to_drill，使用默认终点
                            if not to_drill:
                                default_end_point = (from_x + 50, from_y)
                            else:
                                # 计算终点的Y坐标，使用已经计算好的from_y作为参考
                                default_end_point = (to_x, from_y)
                            
                            line = model.AddLine(
                                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [default_start_point[0], default_start_point[1], 0.0]),
                                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [default_end_point[0], default_end_point[1], 0.0])
                            )
                            line.Layer = "Geotech_DiCengLianXian"
                            line.Color = 5  # 蓝色
                            drawn_lines += 1
                            logger.info(f"在AutoCAD中绘制了默认连线: {default_start_point} -> {default_end_point}")
                        except Exception as e:
                            logger.error(f"在AutoCAD中绘制默认连线失败: {str(e)}")
                            skipped_lines += 1
                            continue
                    else:
                        logger.warning(f"未指定连接类型，跳过此连线")
                        skipped_lines += 1
            else:
                skipped_lines += 1
        
        logger.info(f"完成绘制连线，共绘制 {drawn_lines} 条，跳过 {skipped_lines} 条")
        logger.info(f"记录了 {len(stratum_ranges)} 个地层范围信息")
        return stratum_ranges
    
    def fill_strata_with_pinchout(self, doc, model, stratum_ranges, drill_dict, hatch_mapping):
        """
        根据地层范围信息，填充带有尖灭的地层
        
        Args:
            doc: AutoCAD文档对象
            model: AutoCAD模型空间对象
            stratum_ranges: 地层范围信息，由draw_autocad_lines_from_connections返回
            drill_dict: 钻孔位置数据
            hatch_mapping: 地层填充参数映射字典
        
        Returns:
            bool: 是否填充成功
        """
        # 调用改进的填充函数
        return self.improved_fill_strata_with_pinchout(doc, model, stratum_ranges, drill_dict, hatch_mapping)
    
    def fix_triangle_pinchout_fill(self, doc, model, stratum_ranges, drill_dict, hatch_mapping):
        """
        修复三角形尖灭区域填充
        """
        logger.info("开始修复三角形尖灭区域填充")
        
        for stratum_key, range_info in stratum_ranges.items():
            if range_info.get('pinchout'):
                # 处理尖灭区域
                pinchout_type = range_info['pinchout']
                pinchout_point = range_info.get('pinchout_point')
                drill_id = range_info['from_drill']
                
                # 获取钻孔数据
                drill = drill_dict.get(drill_id)
                if not drill:
                    continue
                
                # 获取地层点
                points = range_info.get('points', [])
                if len(points) < 3:
                    logger.warning(f"尖灭区域点数量不足: {len(points)}")
                    continue
                
                # 正确构建三角形边界点
                triangle_points = self.build_triangle_points(pinchout_type, points, pinchout_point, drill)
                
                if triangle_points and self.validate_triangle_points(triangle_points):
                    # 应用填充
                    hatch_params = self.get_hatch_params_for_stratum(range_info['stratum_id'], hatch_mapping)
                    success = self.apply_hatch_to_stratum(doc, model, range_info['stratum_id'], triangle_points, hatch_params)
                    if success:
                        logger.info(f"成功填充尖灭区域: {stratum_key}")
                    else:
                        logger.warning(f"填充尖灭区域失败: {stratum_key}")
        
        logger.info("完成修复三角形尖灭区域填充")
    
    def build_triangle_points(self, pinchout_type, points, pinchout_point, drill):
        """
        构建三角形边界点
        """
        if not pinchout_point:
            return None
        
        # 分离钻孔点和尖灭点
        drill_points = [p for p in points if abs(p[0] - drill['x']) < 0.5]
        if len(drill_points) < 2:
            return None
        
        # 排序钻孔点（从上到下）
        drill_points.sort(key=lambda p: p[1], reverse=True)
        top_point = drill_points[0]
        bottom_point = drill_points[-1]
        
        # 构建三角形边界
        if pinchout_type in ['left_taper', 'left']:
            # 左尖灭：顶部点 -> 尖灭点 -> 底部点 -> 顶部点
            triangle_points = [top_point, pinchout_point, bottom_point, top_point]
        elif pinchout_type in ['right_taper', 'right']:
            # 右尖灭：顶部点 -> 尖灭点 -> 底部点 -> 顶部点
            triangle_points = [top_point, pinchout_point, bottom_point, top_point]
        else:
            return None
        
        return triangle_points
    
    def validate_triangle_points(self, points):
        """
        专门验证三角形边界点
        """
        if len(points) < 4:  # 需要4个点（包括闭合点）
            logger.warning(f"三角形边界点数量不足: {len(points)}")
            return False
        
        # 检查点是否重合
        unique_points = set()
        for point in points:
            if len(point) >= 2:
                rounded_point = (round(point[0], 6), round(point[1], 6))
                unique_points.add(rounded_point)
        
        if len(unique_points) < 3:  # 三角形至少需要3个不同点
            logger.warning("三角形边界点重合过多")
            return False
        
        # 计算三角形面积（使用鞋带公式）
        area = 0
        n = len(points) - 1  # 最后一个点是闭合点，不重复计算
        for i in range(n):
            j = (i + 1) % n
            if len(points[i]) >= 2 and len(points[j]) >= 2:
                area += points[i][0] * points[j][1]
                area -= points[j][0] * points[i][1]
        area = abs(area) / 2.0
        
        # 降低面积阈值，适应三角形区域
        if area < 0.01:  # 从0.1降低到0.01
            logger.warning(f"三角形区域面积过小: {area}")
            return False
        
        return True
    
    def get_connection_x(self, connection, drill_dict):
        """
        获取连线的X坐标，用于排序
        """
        from_drill = self.get_drill_from_connection(connection, drill_dict, 'from')
        if from_drill:
            return from_drill['x']
        return 0
    
    def build_stratum_boundary_with_connections(self, stratum_id, connections, drill_dict, stratum_dict):
        """
        使用stratum_connections中的连线数据构建地层边界
        
        Args:
            stratum_id: 地层ID
            connections: 地层连线数据
            drill_dict: 钻孔位置字典
            stratum_dict: 地层数据字典
            
        Returns:
            list: 地层边界点列表
        """
        logger.info(f"开始构建地层 {stratum_id} 的边界")
        
        # 筛选该地层相关的连线
        stratum_connections = [conn for conn in connections if conn.get('stratum_id') == stratum_id]
        
        if not stratum_connections:
            logger.warning(f"地层 {stratum_id} 没有找到连线数据")
            return None
        
        # 按钻孔位置排序连线
        stratum_connections.sort(key=lambda x: self.get_connection_x(x, drill_dict))
        
        boundary_points = []
        processed_drills = set()
        
        # 检查是否为第一层地层（最上层）
        is_first_stratum = False
        
        # 获取所有地层的order，判断当前地层是否为第一层
        all_orders = []
        for conn in connections:
            stratum_order = conn.get('stratum_order') or conn.get('stratum_order2')
            if stratum_order is not None:
                all_orders.append(stratum_order)
        
        if all_orders:
            # 层底深度越小，地层越靠上
            min_order = min(all_orders)
            current_orders = []
            for conn in stratum_connections:
                stratum_order = conn.get('stratum_order') or conn.get('stratum_order2')
                if stratum_order is not None:
                    current_orders.append(stratum_order)
            
            if current_orders and min(current_orders) == min_order:
                is_first_stratum = True
                logger.info(f"地层 {stratum_id} 是第一层地层，使用地表线作为上层线")
        
        # 构建上边界线
        if is_first_stratum:
            # 第一层地层，使用地表线（孔口连线）作为上层线
            # 获取所有钻孔的孔口位置，按x坐标排序
            top_points = []
            for drill_id, drill in drill_dict.items():
                top_points.append((drill['x'], drill['top_y']))
            # 按x坐标排序
            top_points.sort(key=lambda p: p[0])
        else:
            # 不是第一层，使用stratum_connections中的连线构建层顶线
            top_points = self.build_stratum_top_line(stratum_connections, drill_dict, stratum_dict)
        
        if top_points:
            boundary_points.extend(top_points)
        
        # 构建下边界线（层底连线）
        bottom_points = self.build_stratum_bottom_line(stratum_connections, drill_dict, stratum_dict)
        if bottom_points:
            # 下边界点需要反转顺序
            bottom_points.reverse()
            boundary_points.extend(bottom_points)
        
        # 确保边界闭合
        if boundary_points and boundary_points[0] != boundary_points[-1]:
            boundary_points.append(boundary_points[0])
        
        logger.info(f"地层 {stratum_id} 边界构建完成，共 {len(boundary_points)} 个点")
        return boundary_points

    def build_stratum_top_line(self, connections, drill_dict, stratum_dict):
        """构建地层层顶连线"""
        top_points = []
        
        for conn in connections:
            try:
                # 获取起点钻孔和地层
                from_drill = self.get_drill_from_connection(conn, drill_dict, 'from')
                from_stratum = self.get_stratum_from_connection(conn, stratum_dict, 'from')
                
                if from_drill and from_stratum:
                    # 根据连接类型确定层顶位置
                    if conn.get('from_type') == 'top' or conn.get('connection_type') in ['top_to_top', 'top_to_bottom']:
                        point = (from_drill['x'], from_stratum['top_y'])
                        top_points.append(point)
                
                # 获取终点钻孔和地层（如果是双边连接）
                if conn.get('drill_to_id'):
                    to_drill = self.get_drill_from_connection(conn, drill_dict, 'to')
                    to_stratum = self.get_stratum_from_connection(conn, stratum_dict, 'to')
                    
                    if to_drill and to_stratum:
                        if conn.get('to_type') == 'top' or conn.get('connection_type') in ['top_to_top', 'bottom_to_top']:
                            point = (to_drill['x'], to_stratum['top_y'])
                            top_points.append(point)
                            
            except Exception as e:
                logger.error(f"构建层顶连线失败: {str(e)}")
                continue
        
        # 按x坐标排序并去重
        if top_points:
            # 先排序
            top_points.sort(key=lambda p: p[0])
            # 去重
            unique_points = []
            for point in top_points:
                if not unique_points or point != unique_points[-1]:
                    unique_points.append(point)
            return unique_points
        return []

    def build_stratum_bottom_line(self, connections, drill_dict, stratum_dict):
        """构建地层层底连线"""
        bottom_points = []
        
        for conn in connections:
            try:
                # 获取起点钻孔和地层
                from_drill = self.get_drill_from_connection(conn, drill_dict, 'from')
                from_stratum = self.get_stratum_from_connection(conn, stratum_dict, 'from')
                
                if from_drill and from_stratum:
                    # 根据连接类型确定层底位置
                    if conn.get('from_type') == 'bottom' or conn.get('connection_type') in ['bottom_to_bottom', 'bottom_to_top']:
                        point = (from_drill['x'], from_stratum['bottom_y'])
                        bottom_points.append(point)
                
                # 获取终点钻孔和地层
                if conn.get('drill_to_id'):
                    to_drill = self.get_drill_from_connection(conn, drill_dict, 'to')
                    to_stratum = self.get_stratum_from_connection(conn, stratum_dict, 'to')
                    
                    if to_drill and to_stratum:
                        if conn.get('to_type') == 'bottom' or conn.get('connection_type') in ['bottom_to_bottom', 'top_to_bottom']:
                            point = (to_drill['x'], to_stratum['bottom_y'])
                            bottom_points.append(point)
                            
            except Exception as e:
                logger.error(f"构建层底连线失败: {str(e)}")
                continue
        
        # 按x坐标排序并去重
        if bottom_points:
            # 先排序
            bottom_points.sort(key=lambda p: p[0])
            # 去重
            unique_points = []
            for point in bottom_points:
                if not unique_points or point != unique_points[-1]:
                    unique_points.append(point)
            return unique_points
        return []

    def get_drill_from_connection(self, connection, drill_dict, position='from'):
        """
        从连线数据中获取钻孔信息
        
        Args:
            connection: 连线数据
            drill_dict: 钻孔字典
            position: 'from'或'to'
        """
        drill_id_key = f'drill_{position}_id'
        drill_id = connection.get(drill_id_key)
        
        if not drill_id:
            return None
        
        # 尝试多种键格式查找
        possible_keys = [drill_id, str(drill_id)]
        if isinstance(drill_id, str) and drill_id.isdigit():
            possible_keys.append(int(drill_id))
        
        for key in possible_keys:
            if key in drill_dict:
                return drill_dict[key]
        
        logger.warning(f"未找到钻孔: {drill_id}")
        return None

    def get_stratum_from_connection(self, connection, stratum_dict, position='from'):
        """
        从连线数据中获取地层信息
        
        Args:
            connection: 连线数据
            stratum_dict: 地层字典
            position: 'from'或'to'
        """
        drill_id_key = f'drill_{position}_id'
        drill_id = connection.get(drill_id_key)
        stratum_id = connection.get('stratum_id')
        
        if not drill_id or not stratum_id:
            return None
        
        # 尝试多种键格式查找钻孔
        possible_drill_keys = [drill_id, str(drill_id)]
        if isinstance(drill_id, str) and drill_id.isdigit():
            possible_drill_keys.append(int(drill_id))
        
        for drill_key in possible_drill_keys:
            if drill_key in stratum_dict:
                drill_strata = stratum_dict[drill_key]
                
                # 尝试多种地层键格式
                possible_stratum_keys = [stratum_id, str(stratum_id)]
                if isinstance(stratum_id, str) and '-' in stratum_id:
                    # 尝试分解地层名称
                    parts = stratum_id.split('-')
                    if len(parts) >= 2:
                        possible_stratum_keys.append(f"{parts[0]}-{parts[1]}")
                        possible_stratum_keys.append(parts[0])
                        possible_stratum_keys.append(parts[1])
                
                for stratum_key in possible_stratum_keys:
                    if stratum_key in drill_strata:
                        return drill_strata[stratum_key]
        
        logger.warning(f"未找到地层: drill_id={drill_id}, stratum_id={stratum_id}")
        return None

    def handle_pinchout_with_connections(self, stratum_id, connections, drill_dict, stratum_dict):
        """
        处理尖灭地层的填充边界
        
        Args:
            stratum_id: 地层ID
            connections: 尖灭连线数据
            drill_dict: 钻孔字典
            stratum_dict: 地层字典
        """
        pinchout_connections = [conn for conn in connections 
                              if conn.get('stratum_id') == stratum_id 
                              and conn.get('connection_type', '').endswith('taper')]
        
        if not pinchout_connections:
            return None
        
        boundary_points = []
        
        # 检查是否为第一层地层
        is_first_stratum = False
        # 获取所有地层的order，判断当前地层是否为第一层
        all_orders = []
        for conn in connections:
            stratum_order = conn.get('stratum_order') or conn.get('stratum_order2')
            if stratum_order is not None:
                all_orders.append(stratum_order)
        
        if all_orders:
            # 层底深度越小，地层越靠上
            min_order = min(all_orders)
            current_orders = []
            for conn in pinchout_connections:
                stratum_order = conn.get('stratum_order') or conn.get('stratum_order2')
                if stratum_order is not None:
                    current_orders.append(stratum_order)
            
            if current_orders and min(current_orders) == min_order:
                is_first_stratum = True
                logger.info(f"尖灭地层 {stratum_id} 是第一层地层，使用地表线作为上层线")
        
        for conn in pinchout_connections:
            try:
                # 获取尖灭起点
                from_drill = self.get_drill_from_connection(conn, drill_dict, 'from')
                from_stratum = self.get_stratum_from_connection(conn, stratum_dict, 'from')
                
                if not from_drill or not from_stratum:
                    continue
                
                # 计算尖灭点位置
                pinchout_point = self.calculate_pinchout_point(conn, from_drill, from_stratum, drill_dict)
                
                if pinchout_point:
                    if is_first_stratum:
                        # 第一层尖灭地层，使用地表线作为上层线
                        # 获取当前钻孔左侧和右侧的地表线点
                        surface_points = []
                        for drill_id, drill in drill_dict.items():
                            surface_points.append((drill['x'], drill['top_y']))
                        # 按x坐标排序
                        surface_points.sort(key=lambda p: p[0])
                        
                        # 找到当前钻孔在地表线中的位置
                        current_index = None
                        for i, (x, y) in enumerate(surface_points):
                            if abs(x - from_drill['x']) < 0.001:
                                current_index = i
                                break
                        
                        if current_index is not None:
                            # 获取当前钻孔到尖灭点之间的地表线段
                            # 构建多边形：地表线相关部分 + 尖灭点 + 层底线
                            polygon_points = []
                            
                            # 添加当前钻孔左侧的地表线点
                            for i in range(current_index + 1):
                                polygon_points.append(surface_points[i])
                            
                            # 添加尖灭点
                            polygon_points.append(pinchout_point)
                            
                            # 添加层底点（当前钻孔的层底）
                            bottom_point = (from_drill['x'], from_stratum['bottom_y'])
                            polygon_points.append(bottom_point)
                            
                            # 添加回当前钻孔的地表点，闭合多边形
                            polygon_points.append(surface_points[current_index])
                            
                            boundary_points.extend(polygon_points)
                    else:
                        # 非第一层尖灭地层，使用常规处理
                        top_point = (from_drill['x'], from_stratum['top_y'])
                        bottom_point = (from_drill['x'], from_stratum['bottom_y'])
                        
                        triangle_points = [top_point, pinchout_point, bottom_point, top_point]
                        boundary_points.extend(triangle_points)
                    
            except Exception as e:
                logger.error(f"处理尖灭失败: {str(e)}")
                import traceback
                logger.error(f"错误堆栈: {traceback.format_exc()}")
                continue
        
        return boundary_points

    def calculate_pinchout_point(self, connection, from_drill, from_stratum, drill_dict):
        """
        计算尖灭点位置
        """
        connection_type = connection.get('connection_type', '')
        drill_x = from_drill['x']
        
        # 查找相邻钻孔
        adjacent_drills = []
        for drill_id, drill in drill_dict.items():
            if drill_id != from_drill['id']:
                distance = abs(drill['x'] - drill_x)
                adjacent_drills.append((distance, drill))
        
        if not adjacent_drills:
            return None
        
        # 找到最近的钻孔
        adjacent_drills.sort(key=lambda x: x[0])
        nearest_drill = adjacent_drills[0][1]
        
        # 计算尖灭距离（相邻钻孔间距的1/3）
        drill_spacing = adjacent_drills[0][0]
        taper_distance = drill_spacing / 3
        
        # 确定尖灭方向
        if 'left' in connection_type:
            taper_x = drill_x - taper_distance
        else:  # right taper
            taper_x = drill_x + taper_distance
        
        # 计算尖灭点Y坐标（地层中心）
        top_y = from_stratum['top_y']
        bottom_y = from_stratum['bottom_y']
        taper_y = (top_y + bottom_y) / 2
        
        return (taper_x, taper_y)

    def segments_intersect(self, p1, p2, p3, p4):
        """
        检查两条线段是否相交
        
        Args:
            p1, p2: 第一条线段的两个端点
            p3, p4: 第二条线段的两个端点
        
        Returns:
            bool: 是否相交
        """
        def ccw(A, B, C):
            return (C[1] - A[1]) * (B[0] - A[0]) > (B[1] - A[1]) * (C[0] - A[0])
        
        return ((ccw(p1, p3, p4) != ccw(p2, p3, p4)) and (ccw(p1, p2, p3) != ccw(p1, p2, p4)))
    
    def check_self_intersection(self, points):
        """
        检查多边形是否自相交
        
        Args:
            points: 多边形顶点列表
        
        Returns:
            bool: 是否自相交
        """
        n = len(points)
        for i in range(n - 1):
            for j in range(i + 2, n - 1):
                if i == 0 and j == n - 2:
                    continue  # 跳过相邻顶点
                if self.segments_intersect(points[i], points[i+1], points[j], points[j+1]):
                    return True
        return False
    
    def validate_and_repair_boundary(self, boundary_points):
        """
        验证和修复边界点
        
        Args:
            boundary_points: 原始边界点
            
        Returns:
            list: 修复后的边界点
        """
        if not boundary_points or len(boundary_points) < 3:
            logger.warning("边界点数量不足，无法形成有效多边形")
            return None
        
        # 移除重复点
        unique_points = []
        for point in boundary_points:
            if point not in unique_points:
                unique_points.append(point)
        
        # 检查点数量
        if len(unique_points) < 3:
            logger.warning("边界点数量不足，无法形成有效多边形")
            return None
        
        # 检查边界是否自相交
        if self.check_self_intersection(unique_points):
            logger.warning("边界存在自相交，尝试修复")
            # 简单的修复方法：移除重复点后重新检查
            if self.check_self_intersection(unique_points):
                # 如果仍然自相交，返回None
                return None
        
        # 确保边界闭合
        if unique_points[0] != unique_points[-1]:
            unique_points.append(unique_points[0])
        
        return unique_points
    
    def build_drill_dict(self, drills):
        """
        构建钻孔字典
        """
        drill_dict = {}
        for drill in drills:
            drill_dict[drill['id']] = drill
        return drill_dict
    
    def build_stratum_dict(self, strata):
        """
        构建地层字典
        """
        stratum_dict = {}
        for stratum in strata:
            try:
                # 检查stratum是否为字典
                if not isinstance(stratum, dict):
                    logger.warning(f"地层数据不是字典类型: {stratum}")
                    continue
                    
                # 获取drill_id，支持不同的字段名
                if 'drill_id' in stratum:
                    drill_id = stratum['drill_id']
                elif 'drilling_point_id' in stratum:
                    drill_id = stratum['drilling_point_id']
                else:
                    logger.warning(f"地层数据缺少drill_id: {stratum}")
                    continue
                
                # 确保drill_id在字典中
                if drill_id not in stratum_dict:
                    stratum_dict[drill_id] = {}
                
                # 构建地层键，根据可用字段
                stratum_id_value = stratum.get('stratum_id')
                if stratum_id_value:
                    # 如果有stratum_id，优先使用
                    stratum_key = stratum_id_value
                else:
                    # 使用地层名称和层名称组合作为键
                    stratum_name = stratum.get('stratum_name', 'unknown_stratum')
                    layer_name = stratum.get('layer_name', '')
                    # 为了兼容connection数据中的stratum_id格式，我们需要构建相同格式的键
                    stratum_key = f"{stratum_name}-{layer_name}" if layer_name else stratum_name
                    
                    # 同时添加多种格式的键，提高匹配成功率
                    stratum_dict[drill_id][stratum_key] = stratum
                    if layer_name:
                        stratum_dict[drill_id][layer_name] = stratum
                    stratum_dict[drill_id][stratum_name] = stratum
                    # 添加不带空格的版本
                    stratum_dict[drill_id][stratum_key.strip()] = stratum
                
                # 始终添加以stratum_key为键的条目
                stratum_dict[drill_id][stratum_key] = stratum
                
            except Exception as e:
                logger.error(f"构建地层字典时出错: {str(e)}, 地层数据: {stratum}")
                import traceback
                logger.error(f"错误堆栈: {traceback.format_exc()}")
                continue
        return stratum_dict
    
    def fill_strata_with_connection_bounds(self, doc, model, profile_data, hatch_mapping, fill_mode=0):
        """
        使用stratum_connections连线数据作为边界进行地层填充
        
        Args:
            doc: AutoCAD文档对象
            model: AutoCAD模型空间对象
            profile_data: 剖面线数据
            hatch_mapping: 地层填充参数映射字典
            fill_mode: 填充方式，0=满填充，1=钻孔两侧填充
        """
        logger.info(f"开始使用连线边界进行地层填充，填充方式: {fill_mode}")
        
        # 获取必要的参数
        connections = profile_data.get('stratum_connections', [])
        drill_dict = self.build_drill_dict(profile_data.get('drills', []))
        stratum_dict = self.build_stratum_dict(profile_data.get('strata', []))
        
        if not connections:
            logger.warning("没有找到地层连线数据，使用默认填充方法")
            return self.default_stratum_filling(doc, model, profile_data, hatch_mapping)
        
        # 按地层分组连线
        stratum_groups = {}
        for conn in connections:
            stratum_id = conn.get('stratum_id')
            if stratum_id not in stratum_groups:
                stratum_groups[stratum_id] = []
            stratum_groups[stratum_id].append(conn)
        
        filled_count = 0
        
        for stratum_id, stratum_connections in stratum_groups.items():
            try:
                # 检查是否为尖灭地层
                has_pinchout = any('taper' in conn.get('connection_type', '') for conn in stratum_connections)
                
                if has_pinchout:
                    # 处理尖灭地层
                    boundary_points = self.handle_pinchout_with_connections(stratum_id, stratum_connections, drill_dict, stratum_dict)
                else:
                    # 根据填充方式选择不同的边界构建逻辑
                    if fill_mode == 0:  # 满填充条件
                        logger.info(f"地层 {stratum_id} 使用满填充方式")
                        # 全填充条件下使用stratum_connections连线作为上下边界，侧边为钻孔直线
                        boundary_points = self.build_straight_boundary_with_connections(stratum_id, stratum_connections, drill_dict, stratum_dict)
                    else:  # 钻孔两侧填充条件
                        logger.info(f"地层 {stratum_id} 使用钻孔两侧填充方式")
                        # 钻孔两侧各50个单位宽度填充
                        boundary_points = self.build_drill_side_fill_boundary(stratum_id, stratum_connections, drill_dict, stratum_dict)
                
                if boundary_points:
                    # 验证和修复边界
                    valid_boundary = self.validate_and_repair_boundary(boundary_points)
                    if valid_boundary:
                        # 获取填充参数
                        hatch_params = self.get_hatch_params_for_stratum(stratum_id, hatch_mapping)
                        
                        # 应用填充
                        success = self.apply_hatch_to_stratum(doc, model, stratum_id, valid_boundary, hatch_params)
                        if success:
                            filled_count += 1
                            logger.info(f"成功填充地层: {stratum_id}")
                        else:
                            logger.warning(f"填充地层失败: {stratum_id}")
                    else:
                        logger.warning(f"地层 {stratum_id} 边界无效，无法填充")
                else:
                    logger.warning(f"无法构建地层 {stratum_id} 的边界")
                    
            except Exception as e:
                logger.error(f"处理地层 {stratum_id} 填充时出错: {str(e)}")
                continue
        
        logger.info(f"地层填充完成，成功填充 {filled_count} 个地层")
        return filled_count > 0
    
    def build_straight_boundary_with_connections(self, stratum_id, connections, drill_dict, stratum_dict):
        """
        使用stratum_connections连线数据构建地层边界，侧边为钻孔直线
        
        Args:
            stratum_id: 地层ID
            connections: 地层连线数据
            drill_dict: 钻孔位置字典
            stratum_dict: 地层数据字典
            
        Returns:
            list: 地层边界点列表
        """
        logger.info(f"开始构建地层 {stratum_id} 的直线边界")
        
        # 筛选该地层相关的连线
        stratum_connections = [conn for conn in connections if conn.get('stratum_id') == stratum_id]
        
        if not stratum_connections:
            logger.warning(f"地层 {stratum_id} 没有找到连线数据")
            return None
        
        # 按钻孔位置排序连线
        stratum_connections.sort(key=lambda x: self.get_connection_x(x, drill_dict))
        
        boundary_points = []
        
        # 1. 构建层顶连线（使用stratum_connections）
        top_points = self.build_stratum_top_line(stratum_connections, drill_dict, stratum_dict)
        if not top_points:
            logger.warning(f"无法构建地层 {stratum_id} 的层顶连线")
            return None
        
        # 2. 构建层底连线（使用stratum_connections）
        bottom_points = self.build_stratum_bottom_line(stratum_connections, drill_dict, stratum_dict)
        if not bottom_points:
            logger.warning(f"无法构建地层 {stratum_id} 的层底连线")
            return None
        
        # 3. 确保钻孔顺序一致
        # 获取所有钻孔ID并按x坐标排序
        drill_ids = []
        for drill_id, drill in drill_dict.items():
            drill_ids.append((drill['x'], drill_id))
        drill_ids.sort()
        sorted_drill_ids = [drill_id for _, drill_id in drill_ids]
        
        # 4. 构建完整边界
        # 先添加层顶连线
        boundary_points.extend(top_points)
        
        # 5. 添加右侧钻孔的垂直线（从层底到层顶）
        if top_points and bottom_points:
            # 获取最右侧的钻孔
            rightmost_drill = drill_dict[sorted_drill_ids[-1]]
            right_x = rightmost_drill['x']
            
            # 找到最右侧的层底点
            rightmost_bottom = None
            for point in bottom_points:
                if abs(point[0] - right_x) < 0.01:  # 考虑浮点数精度
                    rightmost_bottom = point
                    break
            
            if not rightmost_bottom:
                # 如果没找到，使用最后一个层底点
                rightmost_bottom = bottom_points[-1]
            
            # 找到最右侧的层顶点
            rightmost_top = None
            for point in top_points:
                if abs(point[0] - right_x) < 0.01:  # 考虑浮点数精度
                    rightmost_top = point
                    break
            
            if not rightmost_top:
                # 如果没找到，使用最后一个层顶点
                rightmost_top = top_points[-1]
            
            # 添加右侧垂直线
            boundary_points.append((right_x, rightmost_bottom[1]))
        
        # 6. 添加层底连线（反转顺序，从右到左）
        bottom_points_reversed = bottom_points.copy()
        bottom_points_reversed.reverse()
        boundary_points.extend(bottom_points_reversed)
        
        # 7. 添加左侧钻孔的垂直线（从层底到层顶）
        if top_points and bottom_points:
            # 获取最左侧的钻孔
            leftmost_drill = drill_dict[sorted_drill_ids[0]]
            left_x = leftmost_drill['x']
            
            # 找到最左侧的层底点
            leftmost_bottom = None
            for point in bottom_points:
                if abs(point[0] - left_x) < 0.01:  # 考虑浮点数精度
                    leftmost_bottom = point
                    break
            
            if not leftmost_bottom:
                # 如果没找到，使用第一个层底点
                leftmost_bottom = bottom_points[0]
            
            # 找到最左侧的层顶点
            leftmost_top = None
            for point in top_points:
                if abs(point[0] - left_x) < 0.01:  # 考虑浮点数精度
                    leftmost_top = point
                    break
            
            if not leftmost_top:
                # 如果没找到，使用第一个层顶点
                leftmost_top = top_points[0]
            
            # 添加左侧垂直线
            boundary_points.append((left_x, leftmost_bottom[1]))
        
        # 8. 确保边界闭合
        if boundary_points and boundary_points[0] != boundary_points[-1]:
            boundary_points.append(boundary_points[0])
        
        logger.info(f"地层 {stratum_id} 直线边界构建完成，共 {len(boundary_points)} 个点")
        logger.info(f"边界点: {boundary_points}")
        return boundary_points
        
    def build_drill_side_fill_boundary(self, stratum_id, connections, drill_dict, stratum_dict):
        """
        构建钻孔两侧各50个单位宽度的填充边界
        
        Args:
            stratum_id: 地层ID
            connections: 地层连线数据
            drill_dict: 钻孔位置字典
            stratum_dict: 地层数据字典
            
        Returns:
            list: 地层边界点列表
        """
        logger.info(f"开始构建地层 {stratum_id} 的钻孔两侧填充边界")
        
        # 筛选该地层相关的连线
        stratum_connections = [conn for conn in connections if conn.get('stratum_id') == stratum_id]
        
        if not stratum_connections:
            logger.warning(f"地层 {stratum_id} 没有找到连线数据")
            return None
        
        # 按钻孔位置排序连线
        stratum_connections.sort(key=lambda x: self.get_connection_x(x, drill_dict))
        
        # 获取地层的层顶和层底点
        top_points = self.build_stratum_top_line(stratum_connections, drill_dict, stratum_dict)
        bottom_points = self.build_stratum_bottom_line(stratum_connections, drill_dict, stratum_dict)
        
        if not top_points or not bottom_points:
            logger.warning(f"无法构建地层 {stratum_id} 的层顶或层底点")
            return None
        
        # 构建钻孔两侧填充边界
        boundary_points = []
        
        # 获取所有钻孔ID并按x坐标排序
        drill_ids = []
        for drill_id, drill in drill_dict.items():
            drill_ids.append((drill['x'], drill_id))
        drill_ids.sort()
        sorted_drill_ids = [drill_id for _, drill_id in drill_ids]
        
        # 为每个钻孔创建50单位宽度的填充区域
        for drill_id in sorted_drill_ids:
            if drill_id not in drill_dict:
                continue
                
            drill = drill_dict[drill_id]
            drill_x = drill['x']
            
            # 钻孔两侧50单位宽度
            left_bound = drill_x - 50
            right_bound = drill_x + 50
            
            # 获取该钻孔中当前地层的顶底高程
            stratum_data = None
            if drill_id in stratum_dict:
                for stratum_info in stratum_dict[drill_id].values():
                    current_stratum_id = f"{stratum_info.get('stratum_name', '')}-{stratum_info.get('layer_name', '')}" if stratum_info.get('layer_name', '') else stratum_info.get('stratum_name', '')
                    if current_stratum_id == stratum_id:
                        stratum_data = stratum_info
                        break
            
            if not stratum_data:
                logger.warning(f"在钻孔 {drill_id} 中未找到地层 {stratum_id}")
                continue
            
            # 计算地层顶底Y坐标
            top_y = None
            bottom_y = None
            
            # 从顶底点列表中查找该钻孔的顶底点
            for point in top_points:
                if abs(point[0] - drill_x) < 0.01:  # 考虑浮点数精度
                    top_y = point[1]
                    break
            
            for point in bottom_points:
                if abs(point[0] - drill_x) < 0.01:  # 考虑浮点数精度
                    bottom_y = point[1]
                    break
            
            if top_y is None or bottom_y is None:
                logger.warning(f"无法找到钻孔 {drill_id} 中地层 {stratum_id} 的顶底点")
                continue
            
            # 构建该钻孔的填充边界
            drill_boundary = [
                (left_bound, top_y),
                (right_bound, top_y),
                (right_bound, bottom_y),
                (left_bound, bottom_y),
                (left_bound, top_y)  # 闭合
            ]
            
            # 将该钻孔的填充边界添加到总边界列表
            boundary_points.extend(drill_boundary)
        
        logger.info(f"地层 {stratum_id} 钻孔两侧填充边界构建完成，共 {len(boundary_points)} 个点")
        logger.info(f"边界点: {boundary_points}")
        return boundary_points
    
    def apply_drill_sides_fill(self, doc, model, drill_positions, all_strata_lines, hatch_mapping, 
                              horizontal_scale=1000, vertical_scale=200, top_margin=100, max_elevation=None):
        """
        实现钻孔两侧各50个单位宽度用所在层PAT文件填充
        要求：以钻孔线为中心，绘制高度为该层厚度（按垂直比例尺与剖面图垂直比例尺一致），宽度为100个cad单位的矩形，
        矩形用该层对应的PAT文件填充，然后隐藏或删除矩形。从钻孔顶部按地层编号，每个地层用同样的方法处理。
        
        Args:
            doc: AutoCAD文档对象
            model: AutoCAD模型空间对象
            drill_positions: 钻孔位置列表
            all_strata_lines: 所有钻孔的地层数据
            hatch_mapping: 地层填充参数映射字典
            horizontal_scale: 水平比例尺
            vertical_scale: 垂直比例尺，与剖面图垂直比例尺完全一致
            top_margin: 顶部边距
            max_elevation: 最大高程
            
        Returns:
            bool: 是否填充成功
        """
        logger.info(f"开始执行钻孔两侧填充，严格按用户要求：以钻孔线为中心，100cad单位宽度矩形填充，填充后隐藏/删除矩形")
        logger.info(f"使用的垂直比例尺与剖面图一致: 1:{vertical_scale}")
        
        import win32com.client
        import pythoncom
        import math
        
        filled_count = 0
        temporary_objects = []
        
        # 计算最大高程（如果未提供）
        if max_elevation is None:
            max_elevation = float('-inf')
            for drill in drill_positions:
                elevation = drill.get('elevation', 0)
                max_elevation = max(max_elevation, elevation)
        
        # 固定宽度为100个CAD单位（两侧各50）
        rect_width = 100.0  # 固定100个CAD单位宽度（两侧各50）
        half_width = rect_width / 2  # 每侧50个CAD单位
        
        # 垂直比例尺转换因子：1单位高程 = (vertical_scale / 100) CAD单位
        # 确保与剖面图垂直比例尺完全一致
        vertical_scale_factor = vertical_scale / 100
        logger.info(f"垂直比例尺转换因子: {vertical_scale_factor} CAD单位/高程单位")
        
        # 遍历每个钻孔
        for drill_idx, drill in enumerate(drill_positions):
            try:
                # 获取钻孔基本信息
                drill_x = drill['x']
                drill_code = drill.get('code', f"drill_{drill_idx}")
                
                # 获取该钻孔的地层数据
                if drill_idx < len(all_strata_lines):
                    drill_strata = all_strata_lines[drill_idx]
                    
                    # 按地层编号从顶部到底部排序（顶部地层先处理）
                    # 确保从钻孔顶部开始，按地层编号处理
                    sorted_strata = drill_strata
                    
                    # 遍历每个地层，从顶部到底部
                    for stratum in sorted_strata:
                        try:
                            # 获取地层的层顶和层底高程
                            top_elev = stratum['top_elevation']
                            bottom_elev = stratum['bottom_elevation']
                            
                            # 计算地层厚度（高程差）
                            stratum_thickness = top_elev - bottom_elev
                            if stratum_thickness <= 0:
                                logger.warning(f"钻孔 {drill_code} 地层 {stratum['layer_name']} 厚度为0或负数，跳过填充")
                                continue
                            
                            # 转换为CAD中的Y坐标（按垂直比例尺与剖面图垂直比例尺一致）
                            # AutoCAD中Y轴向上，所以使用(max_elevation - elevation)来计算
                            # 使用与剖面图完全一致的垂直比例尺
                            top_y = top_margin + (max_elevation - top_elev) * vertical_scale_factor
                            bottom_y = top_margin + (max_elevation - bottom_elev) * vertical_scale_factor
                            
                            # 计算矩形高度（CAD单位）
                            rect_height = bottom_y - top_y
                            logger.info(f"地层厚度: {stratum_thickness} 高程单位，转换为CAD高度: {rect_height} CAD单位")
                            
                            # 构建矩形边界：以钻孔线为中心，100个CAD单位宽度
                            left_x = drill_x - half_width
                            right_x = drill_x + half_width
                            
                            # 1. 创建矩形（用于填充边界）
                            logger.info(f"创建矩形边界：钻孔 {drill_code} 地层 {stratum['layer_name']}")
                            logger.info(f"矩形参数：中心({drill_x}, {(top_y+bottom_y)/2}), 宽度{rect_width}, 高度{rect_height} CAD单位")
                            
                            # 创建矩形的顶点列表
                            rect_vertices = [
                                left_x, top_y, 0.0,
                                right_x, top_y, 0.0,
                                right_x, bottom_y, 0.0,
                                left_x, bottom_y, 0.0,
                                left_x, top_y, 0.0
                            ]
                            
                            # 创建矩形多义线
                            rect_polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, rect_vertices)
                            rect_polyline = model.AddPolyline(rect_polyline_vertices)
                            
                            # 保存临时对象，以便后续隐藏或删除
                            temporary_objects.append(rect_polyline)
                            
                            # 2. 为矩形应用填充
                            logger.info(f"开始应用填充：钻孔 {drill_code} 地层 {stratum['layer_name']}")
                            
                            # 获取填充参数
                            hatch_params = self.get_hatch_parameters_for_stratum(stratum, hatch_mapping)
                            logger.info(f"获取到的填充参数: {hatch_params}")
                            
                            # 创建填充对象
                            hatch_type = 0  # Normal模式
                            pattern_name = hatch_params.get('pattern_name', 'ANSI31')
                            logger.info(f"使用填充图案: {pattern_name}")
                            
                            # 创建填充
                            hatch = model.AddHatch(hatch_type, pattern_name, False)  # 非关联填充
                            hatch.Layer = "Geotech_TianChong"  # 使用基础填充图层
                            hatch.Color = 3  # 设置为绿色，确保可见
                            hatch.PatternScale = hatch_params.get('scale', 1.0)
                            hatch.PatternAngle = hatch_params.get('angle', 0.0)
                            
                            # 添加填充边界
                            hatch.AppendOuterLoop([rect_polyline])
                            
                            # 评估填充
                            try:
                                hatch.Evaluate()
                                logger.info(f"填充评估成功")
                            except AttributeError:
                                logger.info(f"填充对象没有Evaluate方法，跳过评估")
                            except Exception as eval_e:
                                logger.warning(f"填充评估失败: {str(eval_e)}")
                            
                            # 保存填充对象，以便后续隐藏或删除
                            temporary_objects.append(hatch)
                            
                            # 3. 隐藏或删除临时矩形（保留填充效果）
                            # 先尝试隐藏矩形（更安全，便于调试）
                            try:
                                rect_polyline.Visible = False
                                logger.info(f"成功隐藏矩形，保留填充效果")
                            except Exception as hide_e:
                                logger.warning(f"隐藏矩形失败，尝试删除: {str(hide_e)}")
                                try:
                                    rect_polyline.Delete()
                                    logger.info(f"成功删除矩形，保留填充效果")
                                    # 从临时对象列表中移除已删除的对象
                                    if rect_polyline in temporary_objects:
                                        temporary_objects.remove(rect_polyline)
                                except Exception as del_e:
                                    logger.error(f"删除矩形失败: {str(del_e)}")
                            
                            filled_count += 1
                            logger.info(f"成功完成钻孔 {drill_code} 地层 {stratum['layer_name']} 的两侧填充")
                            
                        except Exception as e:
                            logger.error(f"处理钻孔 {drill_code} 的地层 {stratum.get('layer_name', '未知')} 填充失败: {str(e)}")
                            import traceback
                            logger.error(f"错误堆栈: {traceback.format_exc()}")
                            continue
            except Exception as e:
                logger.error(f"处理钻孔 {drill.get('code')} 填充失败: {str(e)}")
                import traceback
                logger.error(f"错误堆栈: {traceback.format_exc()}")
                continue
        
        logger.info(f"钻孔两侧填充完成，共成功填充 {filled_count} 个地层区域")
        logger.info(f"处理了 {len(temporary_objects)} 个临时对象")
        
        return filled_count > 0
        
    def calculate_stratum_y_coordinates(self, drill, stratum, min_elevation, top_margin, vertical_scale_factor):
        """
        计算地层的Y坐标
        
        Args:
            drill: 钻孔数据
            stratum: 地层数据
            min_elevation: 最小高程
            top_margin: 顶部边距
            vertical_scale_factor: 垂直比例尺因子
            
        Returns:
            tuple: (top_y, bottom_y, top_elev, bottom_elev) 地层顶部和底部的Y坐标及高程
        """
        top_elev = stratum.get('top_elevation', drill['elevation'] - stratum.get('top_depth', 0))
        bottom_elev = stratum.get('bottom_elevation', drill['elevation'] - stratum.get('bottom_depth', 0))
        
        top_y = top_margin + (top_elev - min_elevation) * vertical_scale_factor
        bottom_y = top_margin + (bottom_elev - min_elevation) * vertical_scale_factor
        
        return top_y, bottom_y, top_elev, bottom_elev
        
    def get_hatch_parameters_for_stratum(self, stratum, hatch_mapping):
        """
        根据地层类型获取填充参数
        
        Args:
            stratum: 地层数据
            hatch_mapping: 填充图案映射字典
            
        Returns:
            dict: 填充参数字典
        """
        import logging
        logger = logging.getLogger(__name__)
        
        stratum_name = stratum.get('stratum_name', '') 
        layer_name = stratum.get('layer_name', '') 
        full_name = stratum.get('full_name', f"{stratum_name}-{layer_name}")
        
        logger.info(f"为地层 {full_name} 查找填充参数，hatch_mapping包含 {len(hatch_mapping)} 个映射项")
        
        # 尝试多种匹配方式
        hatch_params = None
        
        # 1. 优先使用传入的hatch_mapping参数
        if full_name in hatch_mapping:
            hatch_params = hatch_mapping[full_name]
            logger.info(f"通过full_name={full_name}找到填充参数")
        elif layer_name in hatch_mapping:
            hatch_params = hatch_mapping[layer_name]
            logger.info(f"通过layer_name={layer_name}找到填充参数")
        elif stratum_name in hatch_mapping:
            hatch_params = hatch_mapping[stratum_name]
            logger.info(f"通过stratum_name={stratum_name}找到填充参数")
        else:
            # 2. 如果hatch_mapping中没有匹配，使用默认填充图案映射
            default_hatch_patterns = { 
                '填土': {'pattern_name': 'AR-SAND', 'scale': 0.5, 'angle': 0, 'color': 3}, 
                '粉质粘土': {'pattern_name': 'ANSI31', 'scale': 0.8, 'angle': 45, 'color': 2}, 
                '淤泥': {'pattern_name': 'ANSI37', 'scale': 0.6, 'angle': 0, 'color': 4}, 
                '细砂': {'pattern_name': 'AR-SAND', 'scale': 0.3, 'angle': 0, 'color': 5}, 
                '砾砂': {'pattern_name': 'GRAVEL', 'scale': 0.4, 'angle': 0, 'color': 6}, 
                '粗砂': {'pattern_name': 'AR-SAND', 'scale': 0.6, 'angle': 0, 'color': 1} 
            } 
            # 优先按地层名称匹配 
            for pattern_key, pattern_params in default_hatch_patterns.items(): 
                if pattern_key in stratum_name or pattern_key in layer_name: 
                    logger.info(f"为地层 {stratum_name}-{layer_name} 找到默认填充图案: {pattern_key}") 
                    hatch_params = pattern_params
                    break
        
        # 3. 如果仍然没有匹配，使用默认填充
        if not hatch_params:
            logger.warning(f"未找到地层 {full_name} 的填充图案，使用默认") 
            hatch_params = {'pattern_name': 'ANSI31', 'scale': 0.8, 'angle': 45, 'color': 7}
        
        # 确保hatch_params包含pattern_name字段
        if 'pattern_name' not in hatch_params:
            hatch_params['pattern_name'] = 'ANSI31'
        
        logger.info(f"最终使用的填充参数: {hatch_params}")
        return hatch_params
        
    def handle_pinchout_filling(self, doc, model, left_drill, right_drill, left_stratum, right_stratum, hatch_params, min_elevation, top_margin, vertical_scale_factor):
        """
        处理地层尖灭情况的填充
        
        Args:
            doc: AutoCAD文档对象
            model: AutoCAD模型空间对象
            left_drill: 左侧钻孔数据
            right_drill: 右侧钻孔数据
            left_stratum: 左侧地层数据
            right_stratum: 右侧地层数据
            hatch_params: 填充参数
            min_elevation: 最小高程
            top_margin: 顶部边距
            vertical_scale_factor: 垂直比例尺因子
            
        Returns:
            bool: 填充是否成功
        """
        try:
            # 计算左侧地层的Y坐标
            left_top_y, left_bottom_y = self.calculate_stratum_y_coordinates(
                left_drill, left_stratum, min_elevation, top_margin, vertical_scale_factor
            )
            
            # 计算右侧地层的Y坐标
            right_top_y, right_bottom_y = self.calculate_stratum_y_coordinates(
                right_drill, right_stratum, min_elevation, top_margin, vertical_scale_factor
            )
            
            # 构建填充边界
            boundary_points = []
            
            # 添加左侧边界点
            boundary_points.append((left_drill['x'], left_top_y))
            boundary_points.append((left_drill['x'], left_bottom_y))
            
            # 添加右侧边界点
            boundary_points.append((right_drill['x'], right_bottom_y))
            boundary_points.append((right_drill['x'], right_top_y))
            
            # 闭合边界
            boundary_points.append((left_drill['x'], left_top_y))
            
            # 应用填充
            return self.apply_hatch_to_stratum(doc, model, left_stratum['layer_name'], boundary_points, hatch_params)
        except Exception as e:
            logger.error(f"处理地层尖灭填充失败: {str(e)}")
            return False
        
    def enhanced_stratum_filling(self, doc, model, profile_data, drill_positions, all_strata_lines, 
                                hatch_mapping, min_elevation, top_margin, vertical_scale_factor): 
        """
        增强的地层填充功能，专门处理尖灭、缺层情况的填充
        严格遵循要求：每个填充区域的边界线只使用stratum_connections表中的连线，除了竖向线
        Args:
            doc: AutoCAD文档对象
            model: AutoCAD模型空间对象
            profile_data: 剖面数据
            drill_positions: 钻孔位置数据
            all_strata_lines: 所有地层线数据
            hatch_mapping: 填充图案映射
            min_elevation: 最小高程
            top_margin: 顶部边距
            vertical_scale_factor: 垂直比例因子
        """
        import logging 
        logger = logging.getLogger(__name__)
        logger.info("=== 开始执行增强地层填充功能，严格使用stratum_connections表中的连线 ===") 
        
        try:
            # 1. 获取地层连线数据
            stratum_connections = profile_data.get('stratum_connections', [])
            logger.info(f"获取到地层连线数据: {len(stratum_connections)} 条")
            
            if not stratum_connections:
                logger.warning("没有可用的地层连线数据，使用默认填充方法")
                return self.default_stratum_filling(doc, model, profile_data, hatch_mapping)
            
            # 2. 构建钻孔字典
            drill_dict = {}
            for drill in drill_positions:
                drill_id = drill.get('id', drill.get('code'))
                drill_dict[drill_id] = {
                    'x': drill['x'],
                    'elevation': drill.get('elevation', min_elevation),
                    'code': drill.get('code', drill_id)
                }
            
            # 3. 构建地层字典
            stratum_dict = {}
            for drill_idx, strata in enumerate(all_strata_lines):
                drill_id = drill_positions[drill_idx].get('id', drill_positions[drill_idx].get('code'))
                stratum_dict[drill_id] = {}
                for stratum in strata:
                    # 使用地层名称-地层编号作为唯一标识
                    stratum_key = f"{stratum.get('stratum_name', '')}-{stratum.get('layer_name', '')}"
                    stratum_dict[drill_id][stratum_key] = {
                        'stratum_name': stratum.get('stratum_name', ''),
                        'layer_name': stratum.get('layer_name', ''),
                        'top_elev': drill_dict[drill_id]['elevation'] - stratum.get('top_depth', 0),
                        'bottom_elev': drill_dict[drill_id]['elevation'] - stratum.get('bottom_depth', 0),
                        'top_depth': stratum.get('top_depth', 0),
                        'bottom_depth': stratum.get('bottom_depth', 0)
                    }
            
            # 4. 准备比例尺参数
            # 使用从UI组合框获取的实际比例尺值，而不是profile_data中的值或比例尺因子
            scale_params = {
                'h_scale': horizontal_scale,  # 使用从UI组合框获取的水平比例尺
                'v_scale': vertical_scale,    # 使用从UI组合框获取的垂直比例尺
                'margin': top_margin,
                'min_elevation': min_elevation
            }
            
            # 初始化普通地层填充成功计数
            normal_fill_count = 0
            
            # 1. 从stratum_connections构建填充边界 - 构建所有地层的填充边界
            logger.info("=== 从stratum_connections构建填充边界 ===")
            fill_boundaries = self.build_fill_boundaries_from_connections(
                stratum_connections, drill_dict, stratum_dict, scale_params
            )
            
            # 2. 处理构建好的填充边界
            logger.info("=== 处理构建好的填充边界 ===")
            for stratum_id, boundary_info in fill_boundaries.items():
                logger.info(f"处理地层 {stratum_id} 的填充边界")
                
                # 获取该地层的完整填充边界
                complete_boundaries = boundary_info.get('complete_boundaries', [])
                
                # 遍历所有完整的填充边界（四边形或三角形）
                for boundary_points in complete_boundaries:
                    logger.info(f"处理填充边界: {boundary_points}")
                    
                    # 查找对应的地层数据获取填充参数
                    stratum_data = None
                    for drill_strata in stratum_dict.values():
                        for key, data in drill_strata.items():
                            current_stratum_id = f"{data.get('stratum_name', '')}-{data.get('layer_name', '')}"
                            if current_stratum_id == stratum_id:
                                stratum_data = data
                                break
                        if stratum_data:
                            break
                    
                    if stratum_data:
                        # 获取填充参数
                        hatch_params = self.get_hatch_parameters_for_stratum(stratum_data, hatch_mapping)
                        
                        # 检查边界点是否有效（确保不是一条线）
                        if len(set(boundary_points)) >= 3:
                            fill_success = self.apply_hatch_to_stratum(doc, model, stratum_id, boundary_points, hatch_params)
                            if fill_success:
                                normal_fill_count += 1
                                logger.info(f"成功填充地层区域: {stratum_id}")
                            else:
                                logger.warning(f"填充地层区域失败: {stratum_id}")
                        else:
                            logger.warning(f"无效的边界点，跳过填充地层区域: {stratum_id}")
                    else:
                        logger.warning(f"未找到地层 {stratum_id} 的详细数据，无法填充")
            
            # 3. 使用数据库连线数据绘制地层连线（只绘制连线，不进行填充）
            logger.info("=== 调用draw_autocad_lines_from_connections，只绘制地层连线 ===")
            stratum_ranges = self.draw_autocad_lines_from_connections(
                doc, model, stratum_connections, drill_dict, stratum_dict, scale_params, hatch_mapping
            )
            
            logger.info(f"普通地层填充完成，共填充 {normal_fill_count} 个地层区域")
            
            # 综合填充结果
            success = normal_fill_count > 0
            
            if success:
                logger.info("地层填充完成，严格使用stratum_connections表中的连线")
            else:
                logger.warning("地层填充失败")
            
            return success
            
        except Exception as e:
            logger.error(f"增强地层填充失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
            return False
        
    def build_fill_boundaries_from_connections(self, stratum_connections, drill_dict, stratum_dict, scale_params):
        """
        从stratum_connections中查找地层的层顶连线和层底连线，并构建完整的填充边界
        按照多种情况考虑层顶线和层底线的查找：
        1. 当前地层为第一层时
           - 层顶线：地表线（相邻两个钻孔孔口连线）
           - 层底线：该层的bottom_to_bottom；或下一层的top_to_top；或下一层left_top和当前层right_bottom的top_to_bottom；或当前层left_bottom和下一层right_top的bottom_to_top
        2. 该层为第二层及以下层时
           - 层顶线：该层的top_to_top；或上一层的bottom_to_bottom；或上一层left_bottom和当前层right_top的bottom_to_top；或当前层left_top和上层right_bottom的top_to_bottom
           - 层底线：与第一层类似
        3. 最后一层
           - 层顶线：与第二层类似
           - 层底线：钻孔孔底连线或该层的bottom_to_bottom
        
        Args:
            stratum_connections: 地层连线数据
            drill_dict: 钻孔位置数据
            stratum_dict: 地层数据
            scale_params: 比例尺参数
            
        Returns:
            dict: 按地层ID分组的填充边界，包含层顶连线、层底连线和完整填充边界点
        """
        import logging
        import math
        logger = logging.getLogger(__name__)
        logger.info("=== 开始从stratum_connections构建填充边界 ===")
        
        # 初始化结果字典
        fill_boundaries = {}
        
        # 从scale_params中获取比例尺和其他参数
        v_scale = scale_params.get('v_scale', 200)  # 垂直比例尺默认1:200
        margin = scale_params.get('margin', 100)  # 边距默认100
        min_elevation = scale_params.get('min_elevation', 0)  # 最小高程
        
        # 计算正确的比例尺因子：1000 / 比例尺值 单位/米
        v_scale_factor = 1000.0 / v_scale
        logger.info(f"在build_fill_boundaries_from_connections中使用的垂直比例尺因子: {v_scale_factor} 单位/米")
        
        # 1. 预处理：按地层ID分组连接数据，并按钻孔位置排序
        connections_by_stratum = {}
        for conn in stratum_connections:
            if isinstance(conn, dict):
                stratum_id = conn.get('stratum_id')
                if stratum_id:
                    if stratum_id not in connections_by_stratum:
                        connections_by_stratum[stratum_id] = []
                    connections_by_stratum[stratum_id].append(conn)
        
        # 2. 确定地层顺序（按层底深度排序）
        stratum_order = []
        for stratum_id, conns in connections_by_stratum.items():
            # 计算该地层的平均层底深度
            avg_bottom_depth = 0
            count = 0
            for conn in conns:
                if isinstance(conn, dict):
                    bottom_depth = conn.get('stratum_order', 0)
                    if bottom_depth:
                        avg_bottom_depth += bottom_depth
                        count += 1
            if count > 0:
                avg_bottom_depth /= count
            stratum_order.append((stratum_id, avg_bottom_depth))
        
        # 按层底深度排序，从浅到深（第一层到最后一层）
        stratum_order.sort(key=lambda x: x[1])
        logger.info(f"地层顺序: {[item[0] for item in stratum_order]}")
        
        # 3. 处理每个地层
        for idx, (stratum_id, avg_bottom_depth) in enumerate(stratum_order):
            logger.info(f"处理地层 {stratum_id}，层底深度: {avg_bottom_depth}")
            
            # 初始化当前地层的填充边界
            fill_boundaries[stratum_id] = {
                'stratum_id': stratum_id,
                'top_connections': [],
                'bottom_connections': [],
                'complete_boundaries': []
            }
            
            # 3.1 查找该地层的所有连接
            conns = connections_by_stratum.get(stratum_id, [])
            
            # 3.2 确定当前地层的类型（第一层、中间层、最后一层）
            is_first = idx == 0
            is_last = idx == len(stratum_order) - 1
            
            # 3.3 处理相邻钻孔对
            # 按钻孔位置排序
            sorted_drills = sorted(drill_dict.items(), key=lambda x: x[1]['x'])
            
            # 处理每对相邻钻孔
            for i in range(len(sorted_drills) - 1):
                drill1_id, drill1 = sorted_drills[i]
                drill2_id, drill2 = sorted_drills[i + 1]
                
                logger.info(f"处理钻孔对: {drill1_id} -> {drill2_id}")
                
                # 获取两个钻孔的地层数据
                drill1_strata = list(stratum_dict.get(drill1_id, {}).values())
                drill2_strata = list(stratum_dict.get(drill2_id, {}).values())
                
                # 查找当前地层在两个钻孔中的数据
                strata1 = None
                strata2 = None
                
                # 使用严格的地层ID匹配，避免不同地层编号被合并
                for strata in drill1_strata:
                    # 构建完整的地层ID进行匹配
                    current_stratum_id = f"{strata.get('stratum_name', '')}-{strata.get('layer_name', '')}"
                    if current_stratum_id == stratum_id:
                        strata1 = strata
                        break
                
                for strata in drill2_strata:
                    # 构建完整的地层ID进行匹配
                    current_stratum_id = f"{strata.get('stratum_name', '')}-{strata.get('layer_name', '')}"
                    if current_stratum_id == stratum_id:
                        strata2 = strata
                        break
                
                if not strata1 or not strata2:
                    logger.warning(f"未找到地层 {stratum_id} 在钻孔 {drill1_id} 或 {drill2_id} 中的数据")
                    continue
                
                # 计算坐标
                from_x = drill1['x']
                to_x = drill2['x']
                
                # 获取地层的顶部和底部高程
                from_top_elev = strata1.get('top_elev', min_elevation)
                from_bottom_elev = strata1.get('bottom_elev', min_elevation)
                to_top_elev = strata2.get('top_elev', min_elevation)
                to_bottom_elev = strata2.get('bottom_elev', min_elevation)
                
                # 确保层顶标高大于层底标高
                if from_top_elev <= from_bottom_elev:
                    from_top_elev, from_bottom_elev = from_bottom_elev, from_top_elev
                if to_top_elev <= to_bottom_elev:
                    to_top_elev, to_bottom_elev = to_bottom_elev, to_top_elev
                
                # 计算Y坐标
                from_top_y = margin + (from_top_elev - min_elevation) * v_scale_factor
                from_bottom_y = margin + (from_bottom_elev - min_elevation) * v_scale_factor
                to_top_y = margin + (to_top_elev - min_elevation) * v_scale_factor
                to_bottom_y = margin + (to_bottom_elev - min_elevation) * v_scale_factor
                
                # 计算孔口Y坐标（地表线）
                drill1_orifice_y = margin + (drill1.get('elevation', min_elevation) - min_elevation) * v_scale_factor
                drill2_orifice_y = margin + (drill2.get('elevation', min_elevation) - min_elevation) * v_scale_factor
                
                # 计算孔底Y坐标
                drill1_bottom_y = margin + (min_elevation - min_elevation) * v_scale_factor  # 假设孔底为最小高程
                drill2_bottom_y = margin + (min_elevation - min_elevation) * v_scale_factor
                
                # 3.4 查找层顶线
                top_connections = []
                
                # 优先从stratum_connections中查找所有可能的层顶连线
                # 第一层特殊处理：层顶线为地表线
                if is_first:
                    # 查找是否有孔口连线（地表线）
                    surface_conn_found = False
                    for conn in stratum_connections:
                        if (conn.get('from_type') == 'surface' and conn.get('to_type') == 'surface') or conn.get('connection_type') == 'surface':
                            if conn.get('drill_from_id') == drill1_id and conn.get('drill_to_id') == drill2_id:
                                surface_conn_found = True
                                top_connection = [
                                    (from_x, drill1_orifice_y),
                                    (to_x, drill2_orifice_y)
                                ]
                                top_connections.append(top_connection)
                                logger.info(f"第一层，找到地表线作为层顶连线: {stratum_id}，钻孔 {drill1_id} -> {drill2_id}")
                                break
                    
                    # 如果没有找到孔口连线，创建地表线
                    if not surface_conn_found:
                        top_connection = [
                            (from_x, drill1_orifice_y),
                            (to_x, drill2_orifice_y)
                        ]
                        top_connections.append(top_connection)
                        logger.info(f"第一层，创建地表线作为层顶连线: {stratum_id}，钻孔 {drill1_id} -> {drill2_id}")
                else:
                    # 非第一层：按多种情况查找层顶线
                    prev_stratum_id = stratum_order[idx - 1][0]
                    prev_conns = connections_by_stratum.get(prev_stratum_id, [])
                    
                    # 情况1：查找该层的top_to_top连接
                    for conn in conns:
                        conn_from = conn.get('drill_from_id')
                        conn_to = conn.get('drill_to_id')
                        conn_type = conn.get('connection_type')
                        from_type = conn.get('from_type')
                        to_type = conn.get('to_type')
                        
                        if ((from_type == 'top' and to_type == 'top') or conn_type == 'top_to_top') and conn_from == drill1_id and conn_to == drill2_id:
                            top_connection = [
                                (from_x, from_top_y),
                                (to_x, to_top_y)
                            ]
                            top_connections.append(top_connection)
                            logger.info(f"添加top_to_top作为层顶连线: {stratum_id}，钻孔 {drill1_id} -> {drill2_id}")
                    
                    # 情况2：查找上一层的bottom_to_bottom连接作为当前层的层顶线
                    for conn in prev_conns:
                        conn_from = conn.get('drill_from_id')
                        conn_to = conn.get('drill_to_id')
                        conn_type = conn.get('connection_type')
                        from_type = conn.get('from_type')
                        to_type = conn.get('to_type')
                        
                        if ((from_type == 'bottom' and to_type == 'bottom') or conn_type == 'bottom_to_bottom') and conn_from == drill1_id and conn_to == drill2_id:
                            top_connection = [
                                (from_x, from_top_y),
                                (to_x, to_top_y)
                            ]
                            top_connections.append(top_connection)
                            logger.info(f"添加上一层bottom_to_bottom作为层顶连线: {stratum_id}，钻孔 {drill1_id} -> {drill2_id}")
                    
                    # 情况3：查找上一层left_bottom和当前层right_top的bottom_to_top连接
                    for conn in stratum_connections:
                        conn_from = conn.get('drill_from_id')
                        conn_to = conn.get('drill_to_id')
                        conn_type = conn.get('connection_type')
                        conn_stratum_id = conn.get('stratum_id')
                        
                        # 只使用与当前地层或上一层相关的连接
                        if conn_type == 'bottom_to_top' and conn_from == drill1_id and conn_to == drill2_id and conn_stratum_id in [stratum_id, prev_stratum_id]:
                            top_connection = [
                                (from_x, from_top_y),
                                (to_x, to_top_y)
                            ]
                            top_connections.append(top_connection)
                            logger.info(f"添加bottom_to_top作为层顶连线: {stratum_id}，钻孔 {drill1_id} -> {drill2_id}")
                    
                    # 情况4：查找当前层left_top和上层right_bottom的top_to_bottom连接
                    for conn in stratum_connections:
                        conn_from = conn.get('drill_from_id')
                        conn_to = conn.get('drill_to_id')
                        conn_type = conn.get('connection_type')
                        conn_stratum_id = conn.get('stratum_id')
                        
                        # 只使用与当前地层或上一层相关的连接
                        if conn_type == 'top_to_bottom' and conn_from == drill1_id and conn_to == drill2_id and conn_stratum_id in [stratum_id, prev_stratum_id]:
                            top_connection = [
                                (from_x, from_top_y),
                                (to_x, to_top_y)
                            ]
                            top_connections.append(top_connection)
                            logger.info(f"添加top_to_bottom作为层顶连线: {stratum_id}，钻孔 {drill1_id} -> {drill2_id}")
                
                # 3.5 查找层底线
                bottom_connections = []
                
                if is_last:
                    # 最后一层：层底线为钻孔孔底连线或该层的bottom_to_bottom
                    # 情况1：查找该层的bottom_to_bottom连接
                    for conn in conns:
                        conn_from = conn.get('drill_from_id')
                        conn_to = conn.get('drill_to_id')
                        conn_type = conn.get('connection_type')
                        from_type = conn.get('from_type')
                        to_type = conn.get('to_type')
                        
                        if ((from_type == 'bottom' and to_type == 'bottom') or conn_type == 'bottom_to_bottom') and conn_from == drill1_id and conn_to == drill2_id:
                            bottom_connection = [
                                (from_x, from_bottom_y),
                                (to_x, to_bottom_y)
                            ]
                            bottom_connections.append(bottom_connection)
                            logger.info(f"最后一层，添加bottom_to_bottom作为层底连线: {stratum_id}，钻孔 {drill1_id} -> {drill2_id}")
                    
                    # 情况2：查找钻孔孔底连线
                    bottom_conn_found = len(bottom_connections) > 0
                    if not bottom_conn_found:
                        # 查找是否有孔底连线
                        for conn in stratum_connections:
                            if (conn.get('from_type') == 'bottom' and conn.get('to_type') == 'bottom' and conn.get('stratum_id') is None) or conn.get('connection_type') == 'hole_bottom':
                                if conn.get('drill_from_id') == drill1_id and conn.get('drill_to_id') == drill2_id:
                                    bottom_connection = [
                                        (from_x, drill1_bottom_y),
                                        (to_x, drill2_bottom_y)
                                    ]
                                    bottom_connections.append(bottom_connection)
                                    bottom_conn_found = True
                                    logger.info(f"最后一层，找到孔底连线作为层底连线: {stratum_id}，钻孔 {drill1_id} -> {drill2_id}")
                                    break
                    
                    # 如果没有找到，创建孔底连线
                    if not bottom_conn_found:
                        bottom_connection = [
                            (from_x, drill1_bottom_y),
                            (to_x, drill2_bottom_y)
                        ]
                        bottom_connections.append(bottom_connection)
                        logger.info(f"最后一层，创建孔底连线作为层底连线: {stratum_id}，钻孔 {drill1_id} -> {drill2_id}")
                else:
                    # 非最后一层：按多种情况查找层底线
                    next_stratum_id = stratum_order[idx + 1][0]
                    next_conns = connections_by_stratum.get(next_stratum_id, [])
                    
                    # 情况1：查找该层的bottom_to_bottom连接
                    for conn in conns:
                        conn_from = conn.get('drill_from_id')
                        conn_to = conn.get('drill_to_id')
                        conn_type = conn.get('connection_type')
                        from_type = conn.get('from_type')
                        to_type = conn.get('to_type')
                        
                        if ((from_type == 'bottom' and to_type == 'bottom') or conn_type == 'bottom_to_bottom') and conn_from == drill1_id and conn_to == drill2_id:
                            bottom_connection = [
                                (from_x, from_bottom_y),
                                (to_x, to_bottom_y)
                            ]
                            bottom_connections.append(bottom_connection)
                            logger.info(f"添加bottom_to_bottom作为层底连线: {stratum_id}，钻孔 {drill1_id} -> {drill2_id}")
                    
                    # 情况2：查找下一层的top_to_top连接
                    for conn in next_conns:
                        conn_from = conn.get('drill_from_id')
                        conn_to = conn.get('drill_to_id')
                        conn_type = conn.get('connection_type')
                        from_type = conn.get('from_type')
                        to_type = conn.get('to_type')
                        
                        if ((from_type == 'top' and to_type == 'top') or conn_type == 'top_to_top') and conn_from == drill1_id and conn_to == drill2_id:
                            bottom_connection = [
                                (from_x, from_bottom_y),
                                (to_x, to_bottom_y)
                            ]
                            bottom_connections.append(bottom_connection)
                            logger.info(f"添加下一层top_to_top作为层底连线: {stratum_id}，钻孔 {drill1_id} -> {drill2_id}")
                    
                    # 情况3：查找下一层left_top和当前层right_bottom的top_to_bottom连接
                    for conn in stratum_connections:
                        conn_from = conn.get('drill_from_id')
                        conn_to = conn.get('drill_to_id')
                        conn_type = conn.get('connection_type')
                        conn_stratum_id = conn.get('stratum_id')
                        
                        # 只使用与当前地层或下一层相关的连接
                        if conn_type == 'top_to_bottom' and conn_from == drill1_id and conn_to == drill2_id and conn_stratum_id in [stratum_id, next_stratum_id]:
                            bottom_connection = [
                                (from_x, from_bottom_y),
                                (to_x, to_bottom_y)
                            ]
                            bottom_connections.append(bottom_connection)
                            logger.info(f"添加top_to_bottom作为层底连线: {stratum_id}，钻孔 {drill1_id} -> {drill2_id}")
                    
                    # 情况4：查找当前层left_bottom和下一层right_top的bottom_to_top连接
                    for conn in stratum_connections:
                        conn_from = conn.get('drill_from_id')
                        conn_to = conn.get('drill_to_id')
                        conn_type = conn.get('connection_type')
                        conn_stratum_id = conn.get('stratum_id')
                        
                        # 只使用与当前地层或下一层相关的连接
                        if conn_type == 'bottom_to_top' and conn_from == drill1_id and conn_to == drill2_id and conn_stratum_id in [stratum_id, next_stratum_id]:
                            bottom_connection = [
                                (from_x, from_bottom_y),
                                (to_x, to_bottom_y)
                            ]
                            bottom_connections.append(bottom_connection)
                            logger.info(f"添加bottom_to_top作为层底连线: {stratum_id}，钻孔 {drill1_id} -> {drill2_id}")
                
                # 确保至少有一个层顶连线和层底连线
                if not top_connections:
                    # 如果没有找到任何层顶连线，创建默认的top_to_top连线
                    top_connection = [
                        (from_x, from_top_y),
                        (to_x, to_top_y)
                    ]
                    top_connections.append(top_connection)
                    logger.info(f"创建默认top_to_top作为层顶连线: {stratum_id}，钻孔 {drill1_id} -> {drill2_id}")
                
                if not bottom_connections:
                    # 如果没有找到任何层底线，创建默认的bottom_to_bottom连线
                    bottom_connection = [
                        (from_x, from_bottom_y),
                        (to_x, to_bottom_y)
                    ]
                    bottom_connections.append(bottom_connection)
                    logger.info(f"创建默认bottom_to_bottom作为层底连线: {stratum_id}，钻孔 {drill1_id} -> {drill2_id}")
                
                # 3.6 处理层顶线和层底线，只使用同一地层的连接构建填充边界
                # 确保每个填充边界只包含同一地层的连接
                if top_connections and bottom_connections:
                    # 只使用第一个找到的层顶线和层底线构建填充边界
                    # 避免多个层顶线和层底线的组合导致不同层连到一起填充
                    top_conn = top_connections[0]
                    bottom_conn = bottom_connections[0]
                    
                    # 计算两条线段的交点
                    def line_intersection(p1, p2, p3, p4):
                        """计算两条线段的交点"""
                        x1, y1 = p1
                        x2, y2 = p2
                        x3, y3 = p3
                        x4, y4 = p4
                        
                        # 计算分母
                        denom = (y4 - y3) * (x2 - x1) - (x4 - x3) * (y2 - y1)
                        if denom == 0:
                            return None  # 平行或共线
                        
                        ua = ((x4 - x3) * (y1 - y3) - (y4 - y3) * (x1 - x3)) / denom
                        ub = ((x2 - x1) * (y1 - y3) - (y2 - y1) * (x1 - x3)) / denom
                        
                        # 检查交点是否在线段范围内
                        if 0 <= ua <= 1 and 0 <= ub <= 1:
                            x = x1 + ua * (x2 - x1)
                            y = y1 + ua * (y2 - y1)
                            return (x, y)
                        return None
                    
                    intersection = line_intersection(
                        top_conn[0], top_conn[1],
                        bottom_conn[0], bottom_conn[1]
                    )
                    
                    if intersection:
                        # 线段相交，形成三角形区域，直接填充
                        logger.info(f"层顶线和层底线相交，形成三角形区域: {stratum_id}，交点: {intersection}")
                        
                        # 确定三角形的三个点
                        # 分析交点位置和缺层情况
                        # 情况1：交点靠近左侧钻孔，左侧钻孔缺层
                        if abs(intersection[0] - from_x) < abs(intersection[0] - to_x):
                            triangle_points = [
                                top_conn[0],      # 左侧钻孔顶部点
                                top_conn[1],      # 右侧钻孔顶部点
                                intersection,     # 交点
                                top_conn[0]       # 闭合
                            ]
                            logger.info(f"左侧钻孔缺层，形成三角形区域: {stratum_id}")
                        else:
                            # 情况2：交点靠近右侧钻孔，右侧钻孔缺层
                            triangle_points = [
                                top_conn[0],      # 左侧钻孔顶部点
                                bottom_conn[0],   # 左侧钻孔底部点
                                intersection,     # 交点
                                top_conn[0]       # 闭合
                            ]
                            logger.info(f"右侧钻孔缺层，形成三角形区域: {stratum_id}")
                        # 情况3：左尖灭或右尖灭专门由handle_taper_stratum方法处理，在此不处理
                        
                        fill_boundaries[stratum_id]['complete_boundaries'].append(triangle_points)
                        logger.info(f"添加三角形填充区域: {stratum_id}，点: {triangle_points}")
                    else:
                        # 线段不相交，形成四边形区域
                        quad_boundary = [
                            top_conn[0],        # 左上
                            top_conn[1],        # 右上
                            bottom_conn[1],     # 右下
                            bottom_conn[0],     # 左下
                            top_conn[0]         # 闭合
                        ]
                        fill_boundaries[stratum_id]['complete_boundaries'].append(quad_boundary)
                        logger.info(f"添加四边形填充区域: {stratum_id}，点: {quad_boundary}")
                
                # 3.7 添加层顶连线和层底连线到结果
                fill_boundaries[stratum_id]['top_connections'].extend(top_connections)
                fill_boundaries[stratum_id]['bottom_connections'].extend(bottom_connections)
        
        logger.info(f"=== 填充边界构建完成，共处理 {len(fill_boundaries)} 个地层 ===")
        return fill_boundaries
    
    def handle_taper_stratum(self, doc, model, left_drill, right_drill, stratum, 
                            min_elevation, top_margin, vertical_scale_factor, hatch_mapping): 
        """
        处理尖灭地层，支持左右尖灭情况
        """
        logger = logging.getLogger(__name__)
        try: 
            stratum_name = stratum.get('stratum_name', '') 
            layer_name = stratum.get('layer_name', '') 
            logger.info(f"处理尖灭地层: {stratum_name}-{layer_name}") 
            
            # 计算尖灭点位置（钻孔间距的1/3处） 
            drill_spacing = abs(right_drill['x'] - left_drill['x']) 
            taper_distance = drill_spacing / 3 
            
            # 确定当前地层所在钻孔（假设当前地层在左侧钻孔）
            current_drill = left_drill
            opposite_drill = right_drill
            
            # 判断是左尖灭还是右尖灭
            # 如果当前地层在左侧钻孔，右侧没有匹配，就是右尖灭
            # 如果当前地层在右侧钻孔，左侧没有匹配，就是左尖灭
            # 这里假设调用者已经正确设置了左右钻孔
            
            # 计算地层坐标 
            top_y, bottom_y, _, _ = self.calculate_stratum_y_coordinates(
                current_drill, stratum, min_elevation, top_margin, vertical_scale_factor) 
            mid_y = (top_y + bottom_y) / 2 
            
            # 创建三角形填充区域
            # 右尖灭：从当前钻孔向右延伸
            # 左尖灭：从当前钻孔向左延伸
            
            # 确定尖灭点方向
            if opposite_drill['x'] > current_drill['x']:
                # 右尖灭
                taper_x = current_drill['x'] + taper_distance
            else:
                # 左尖灭
                taper_x = current_drill['x'] - taper_distance
            
            # 创建三角形填充区域
            boundary_points = [ 
                (current_drill['x'], top_y),     # 地层顶部 
                (taper_x, mid_y),                # 尖灭点 
                (current_drill['x'], bottom_y),  # 地层底部 
                (current_drill['x'], top_y)      # 闭合 
            ] 
            
            # 获取填充参数
            hatch_params = self.get_hatch_parameters_for_stratum(stratum, hatch_mapping)
            
            # 使用与普通地层相同的填充方法，避免低级API调用错误
            stratum_id = f"{stratum_name}-{layer_name}"
            success = self.apply_hatch_to_stratum(doc, model, stratum_id, boundary_points, hatch_params)
            
            if success:
                logger.info(f"成功处理尖灭地层: {stratum_name}-{layer_name}")
                return True
            else:
                logger.warning(f"填充尖灭区域失败: {stratum_name}-{layer_name}")
                return False
        except Exception as e: 
            logger.error(f"处理尖灭地层失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
            return False
            
    def identify_and_classify_strata(self, all_strata_lines):
        """
        识别和分类地层，特别处理重复地层和透镜体
        """
        logger = logging.getLogger(__name__)
        logger.info("开始识别和分类地层")
        
        classified_strata = {
            'regular': [],      # 常规地层
            'lens': [],         # 透镜体地层
            'repeated': [],     # 重复地层
            'taper': []         # 尖灭地层
        }
        
        # 统计每个地层类型的出现次数
        stratum_count = {}
        for drill_idx, drill_strata in enumerate(all_strata_lines):
            for stratum in drill_strata:
                stratum_name = stratum.get('stratum_name', '')
                layer_name = stratum.get('layer_name', '')
                composite_name = f"{stratum_name}-{layer_name}"
                
                # 统计出现次数
                if composite_name not in stratum_count:
                    stratum_count[composite_name] = 0
                stratum_count[composite_name] += 1
                
                # 识别透镜体地层（名称包含"-1"）
                if '-1' in stratum_name:
                    stratum['stratum_type'] = 'lens'
                    classified_strata['lens'].append({
                        'drill_idx': drill_idx,
                        'stratum': stratum,
                        'composite_name': composite_name
                    })
                    logger.info(f"识别到透镜体地层: {composite_name}")
                else:
                    stratum['stratum_type'] = 'regular'
                    classified_strata['regular'].append({
                        'drill_idx': drill_idx,
                        'stratum': stratum,
                        'composite_name': composite_name
                    })
        
        # 识别重复地层（在同一钻孔中出现多次）
        for composite_name, count in stratum_count.items():
            if count > 1 and '-1' not in composite_name:  # 排除透镜体
                # 查找该地层的所有出现
                for item in classified_strata['regular']:
                    if item['composite_name'] == composite_name:
                        item['stratum']['is_repeated'] = True
                        classified_strata['repeated'].append(item)
                        logger.info(f"识别到重复地层: {composite_name}，出现次数: {count}")
                
                # 从常规地层中移除重复地层
                classified_strata['regular'] = [item for item in classified_strata['regular']
                                             if item['composite_name'] != composite_name]
        
        logger.info(f"地层分类完成: 常规地层{len(classified_strata['regular'])}个, "
                 f"透镜体{len(classified_strata['lens'])}个, "
                 f"重复地层{len(classified_strata['repeated'])}个")
        return classified_strata
        
    def handle_repeated_strata(self, doc, model, classified_strata, drill_positions,
                             min_elevation, top_margin, vertical_scale_factor, hatch_mapping):
        """
        专门处理重复地层（如ZK2中的两个②粉质粘土）
        """
        logger = logging.getLogger(__name__)
        logger.info("开始处理重复地层")
        
        handled_count = 0
        
        # 按地层名称分组
        repeated_groups = {}
        for item in classified_strata['repeated']:
            # 实现重复地层处理逻辑
            stratum_key = item['stratum']['stratum_name']
            if stratum_key not in repeated_groups:
                repeated_groups[stratum_key] = []
            repeated_groups[stratum_key].append(item)
        
        # 处理每个重复地层组
        for stratum_key, items in repeated_groups.items():
            logger.info(f"处理重复地层组: {stratum_key}, 共 {len(items)} 个实例")
            # 这里可以添加具体的重复地层处理逻辑
            # 例如，为每个重复地层分配不同的填充图案或颜色
            handled_count += len(items)
        
        logger.info(f"重复地层处理完成，共处理 {handled_count} 个重复地层")
        return True

    def default_stratum_filling(self, doc, model, profile_data, hatch_mapping):
        """
        默认填充方法，当没有连线数据时使用
        """
        logger.info("使用默认地层填充方法")
        # 这里调用原有的填充逻辑
        # 1. 首先绘制地层连线
        connections = profile_data.get('stratum_connections', [])
        drill_dict = self.build_drill_dict(profile_data.get('drills', []))
        stratum_dict = self.build_stratum_dict(profile_data.get('strata', []))
        
        # 2. 生成地层范围
        scale_params = {
            'h_scale': profile_data.get('profile_info', {}).get('horizontal_scale', 1000),
            'v_scale': profile_data.get('profile_info', {}).get('vertical_scale', 200),
            'margin': 100,
            'min_elevation': min(drill.get('elevation', 0) for drill in drill_dict.values())
        }
        
        stratum_ranges = self.draw_autocad_lines_from_connections(doc, model, connections, drill_dict, stratum_dict, scale_params, hatch_mapping)
        
        # 3. 调用现有的填充函数
        if stratum_ranges:
            return self.fill_strata_with_pinchout(doc, model, stratum_ranges, drill_dict, hatch_mapping)
        
        return False
    
    def apply_hatch_to_triangle(self, doc, model, stratum_id, triangle_points, hatch_params):
        """
        专门为三角形区域应用填充
        """
        try:
            logger.info(f"开始填充三角形区域: {stratum_id}")
            
            # 确保边界点闭合
            if triangle_points[0] != triangle_points[-1]:
                triangle_points.append(triangle_points[0])
            
            # 使用统一的填充方法
            return self.apply_hatch_to_stratum(doc, model, stratum_id, triangle_points, hatch_params)
            
        except Exception as e:
            logger.error(f"填充三角形区域失败: {str(e)}")
            return False
    
    def identify_pinchout_strata(self, left_strata, right_strata): 
        """ 
        识别尖灭地层模式：当左侧或右侧钻孔的地层编号在另一侧出现两层相同地层编号的地层，
        且两层相同地层编号的地层中间存在左尖灭或右尖灭地层时
        
        Args: 
            left_strata: 左侧钻孔地层列表 
            right_strata: 右侧钻孔地层列表 
            
        Returns: 
            dict: 尖灭地层信息 
        """ 
        pinchout_info = { 
            'has_pinchout': False, 
            'main_stratum': None,      # 主层（如②层） 
            'sublayer': None,          # 子层（如②-1层） 
            'pinchout_type': 'left',   # 尖灭方向 
            'left_strata': left_strata, 
            'right_strata': right_strata 
        } 
        
        # 提取地层名称和层序 
        left_layers = self.extract_layer_sequence(left_strata) 
        right_layers = self.extract_layer_sequence(right_strata) 
        
        # 收集所有主层名称（不带子层后缀）
        main_layer_names = set()
        for layer in left_layers + right_layers:
            layer_name = layer['layer_name']
            if '-' in layer_name:
                main_layer_names.add(layer_name.split('-')[0])
            else:
                main_layer_names.add(layer_name)
        
        # 遍历所有主层，检查是否存在尖灭情况
        for main_layer_name in main_layer_names:
            # 查找左侧和右侧的主层
            left_main = self.find_layer_by_name(left_layers, main_layer_name)
            right_main = self.find_layer_by_name(right_layers, main_layer_name)
            
            if not left_main or not right_main:
                continue
            
            # 检查是否存在子层尖灭情况
            left_has_sublayer = self.find_sublayer(left_layers, main_layer_name) is not None
            right_has_sublayer = self.find_sublayer(right_layers, main_layer_name) is not None
            
            if left_has_sublayer != right_has_sublayer:
                # 检测到尖灭情况
                right_sublayer = self.find_sublayer(right_layers, main_layer_name)
                left_sublayer = self.find_sublayer(left_layers, main_layer_name)
                
                if right_sublayer and not left_sublayer:
                    # 右侧有子层，左侧没有，向左尖灭
                    pinchout_info.update({ 
                        'has_pinchout': True, 
                        'main_stratum': { 
                            'left': left_main, 
                            'right': right_main 
                        }, 
                        'sublayer': { 
                            'right': right_sublayer 
                        }, 
                        'pinchout_type': 'left'  # 右侧有子层，左侧没有，向左尖灭 
                    })
                    break
                elif left_sublayer and not right_sublayer:
                    # 左侧有子层，右侧没有，向右尖灭
                    pinchout_info.update({ 
                        'has_pinchout': True, 
                        'main_stratum': { 
                            'left': left_main, 
                            'right': right_main 
                        }, 
                        'sublayer': { 
                            'left': left_sublayer 
                        }, 
                        'pinchout_type': 'right'  # 左侧有子层，右侧没有，向右尖灭 
                    })
                    break
        
        return pinchout_info 

    def extract_layer_sequence(self, strata): 
        """ 
        提取地层层序信息 
        """ 
        layers = [] 
        for stratum in strata: 
            layer_info = { 
                'stratum': stratum, 
                'layer_name': stratum.get('layer_name', ''), 
                'sublayer': self.extract_sublayer_info(stratum), 
                'top_elev': stratum.get('top_elevation', 0), 
                'bottom_elev': stratum.get('bottom_elevation', 0), 
                'thickness': abs(stratum.get('top_elevation', 0) - stratum.get('bottom_elevation', 0)) 
            } 
            layers.append(layer_info) 
        
        # 按深度排序（从上到下） 
        layers.sort(key=lambda x: x['top_elev'], reverse=True) 
        return layers 

    def extract_sublayer_info(self, stratum): 
        """ 
        提取子层信息 
        """ 
        layer_name = stratum.get('layer_name', '') 
        if '-' in layer_name: 
            return layer_name 
        return None

    def find_layer_by_name(self, layers, layer_name): 
        """ 
        按名称查找地层 
        """ 
        for layer in layers: 
            if layer['layer_name'] == layer_name: 
                return layer 
        return None

    def find_sublayer(self, layers, main_layer_name): 
        """ 
        查找子层（如②-1层） 
        """ 
        for layer in layers: 
            layer_name = layer['layer_name'] 
            if layer_name.startswith(main_layer_name + '-'): 
                return layer 
        return None

    def calculate_complex_pinchout_boundary(self, left_drill, right_drill, pinchout_info, scale_params): 
        """ 
        计算复杂尖灭地层的填充边界（七边形） 
        
        Args: 
            left_drill: 左侧钻孔数据 
            right_drill: 右侧钻孔数据 
            pinchout_info: 尖灭地层信息 
            scale_params: 比例尺参数 
            
        Returns: 
            dict: 包含主层和子层边界信息 
        """ 
        boundary_info = { 
            'main_stratum_boundary': None,  # 主层②的边界 
            'sublayer_boundary': None       # 子层②-1的边界 
        } 
        
        if not pinchout_info['has_pinchout']: 
            return boundary_info 
        
        # 获取比例尺参数 
        margin = scale_params.get('margin', 100) 
        min_elevation = scale_params.get('min_elevation', 0) 
        v_scale = scale_params.get('v_scale', 1.0) 
        
        # 计算正确的比例尺因子：1000 / 比例尺值 单位/米
        v_scale_factor = 1000.0 / v_scale
        
        # 计算坐标转换 
        def elev_to_y(elevation): 
            return margin + (elevation - min_elevation) * v_scale_factor 
        
        left_x = left_drill['x'] 
        right_x = right_drill['x'] 
        
        # 获取地层数据 
        left_main = pinchout_info['main_stratum']['left'] 
        right_main = pinchout_info['main_stratum']['right'] 
        right_sublayer = pinchout_info['sublayer']['right'] 
        
        # 计算Y坐标 
        left_main_top_y = elev_to_y(left_main['top_elev']) 
        left_main_bottom_y = elev_to_y(left_main['bottom_elev']) 
        right_main_top_y = elev_to_y(right_main['top_elev']) 
        right_main_bottom_y = elev_to_y(right_main['bottom_elev']) 
        right_sublayer_top_y = elev_to_y(right_sublayer['top_elev']) 
        right_sublayer_bottom_y = elev_to_y(right_sublayer['bottom_elev']) 
        
        # 计算尖灭点位置（关键算法） 
        # 尖灭点位于两个钻孔之间，根据地层厚度比例确定 
        drill_distance = right_x - left_x 
        
        # 计算主层尖灭点（在左侧钻孔位置） 
        main_pinchout_x = left_x 
        main_pinchout_y = left_main_bottom_y  # 尖灭点与左侧主层底部齐平 
        
        # 计算子层尖灭点（在左侧钻孔位置） 
        sublayer_pinchout_x = left_x 
        sublayer_pinchout_y = left_main_bottom_y  # 子层尖灭点与主层尖灭点相同 
        
        logger.info(f"尖灭点计算: 主层尖灭点({main_pinchout_x:.2f}, {main_pinchout_y:.2f})") 
        logger.info(f"子层尖灭点({sublayer_pinchout_x:.2f}, {sublayer_pinchout_y:.2f})") 
        
        # 1. 计算主层②的填充边界（五边形） 
        main_boundary_points = self.calculate_main_stratum_boundary( 
            left_x, right_x, left_main_top_y, left_main_bottom_y, 
            right_main_top_y, right_main_bottom_y, right_sublayer_top_y, 
            main_pinchout_x, main_pinchout_y 
        ) 
        
        # 2. 计算子层②-1的填充边界（四边形） 
        sublayer_boundary_points = self.calculate_sublayer_boundary( 
            left_x, right_x, left_main_bottom_y, right_sublayer_top_y, 
            right_sublayer_bottom_y, sublayer_pinchout_x, sublayer_pinchout_y 
        ) 
        
        boundary_info.update({ 
            'main_stratum_boundary': main_boundary_points, 
            'sublayer_boundary': sublayer_boundary_points 
        }) 
        
        return boundary_info 

    def calculate_main_stratum_boundary(self, left_x, right_x, left_top_y, left_bottom_y, 
                                      right_top_y, right_bottom_y, right_sublayer_top_y, 
                                      pinchout_x, pinchout_y): 
        """ 
        计算主层的填充边界（五边形） 
        
        边界点顺序（顺时针）: 
        1. 左侧钻孔主层顶部 
        2. 右侧钻孔主层顶部 
        3. 右侧钻孔子层顶部（主层底部） 
        4. 尖灭点（左侧钻孔主层底部） 
        5. 回到左侧钻孔主层顶部 
        """ 
        points = [ 
            (left_x, left_top_y),           # 点1: 左侧主层顶部 
            (right_x, right_top_y),         # 点2: 右侧主层顶部 
            (right_x, right_sublayer_top_y), # 点3: 右侧子层顶部 
            (pinchout_x, pinchout_y),       # 点4: 尖灭点 
            (left_x, left_bottom_y),        # 点5: 左侧主层底部 
            (left_x, left_top_y)            # 点6: 闭合点 
        ] 
        
        logger.info(f"主层边界点: {points}") 
        return points 

    def calculate_sublayer_boundary(self, left_x, right_x, left_bottom_y, 
                                  right_sublayer_top_y, right_sublayer_bottom_y, 
                                  pinchout_x, pinchout_y): 
        """ 
        计算子层的填充边界（四边形） 
        
        边界点顺序（顺时针）: 
        1. 尖灭点（左侧钻孔主层底部） 
        2. 右侧钻孔子层顶部 
        3. 右侧钻孔子层底部 
        4. 回到尖灭点 
        """ 
        points = [ 
            (pinchout_x, pinchout_y),           # 点1: 尖灭点 
            (right_x, right_sublayer_top_y),    # 点2: 右侧子层顶部 
            (right_x, right_sublayer_bottom_y), # 点3: 右侧子层底部 
            (pinchout_x, pinchout_y)            # 点4: 闭合点 
        ] 
        
        logger.info(f"子层边界点: {points}") 
        return points 

    def calculate_complex_seven_sided_boundary(self, left_drill, right_drill, 
                                             left_main, right_main, sublayer, 
                                             scale_params): 
        """ 
        计算七边形复杂边界（主层和子层的组合区域） 
        支持左侧或右侧钻孔具有子层的情况，左右钻孔互换后仍能正常工作 
        
        七边形边界点顺序: 
        1. 左侧钻孔主层顶部 
        2. 右侧上层主层顶部 
        3. 右侧上层主层底部 
        4. 尖灭点 
        5. 右侧下层主层顶部 
        6. 右侧下层主层底部 
        7. 左侧主层底部 
        8. 闭合点（回到起点） 
        """ 
        margin = scale_params.get('margin', 100) 
        min_elevation = scale_params.get('min_elevation', 0) 
        v_scale = scale_params.get('v_scale', 1.0) 
        
        # 计算正确的比例尺因子：1000 / 比例尺值 单位/米
        v_scale_factor = 1000.0 / v_scale
        
        def elev_to_y(elevation): 
            return margin + (elevation - min_elevation) * v_scale_factor 
        
        left_x = left_drill['x'] 
        right_x = right_drill['x'] 
        
        # 计算所有必要的Y坐标，包括子层的顶部和底部 
        left_main_top_y = elev_to_y(left_main['top_elev']) 
        left_main_bottom_y = elev_to_y(left_main['bottom_elev']) 
        right_main_top_y = elev_to_y(right_main['top_elev']) 
        right_main_bottom_y = elev_to_y(right_main['bottom_elev']) 
        
        # 计算子层的顶部和底部Y坐标（无论子层在哪一侧） 
        sublayer_top_y = elev_to_y(sublayer['top_elev']) 
        sublayer_bottom_y = elev_to_y(sublayer['bottom_elev']) 
        
        # 确定子层位于哪一侧（通过比较钻孔ID） 
        sublayer_drill_id = sublayer['stratum'].get('drill_id') if 'stratum' in sublayer else None 
        is_sublayer_on_right = (sublayer_drill_id == right_drill.get('id')) 
        is_sublayer_on_left = (sublayer_drill_id == left_drill.get('id')) 
        
        # 根据子层位置调整尖灭点位置和边界点顺序 
        if is_sublayer_on_right: 
            # 子层在右侧，尖灭点在左侧 
            pinchout_x = left_x 
            pinchout_y = left_main_bottom_y 
            
            points = [ 
                (left_x, left_main_top_y),          # 点1: 左侧主层顶部 
                (right_x, right_main_top_y),        # 点2: 右侧上层主层顶部 
                (right_x, right_main_bottom_y),     # 点3: 右侧上层主层底部 
                (pinchout_x, pinchout_y),           # 点4: 尖灭点 
                (right_x, right_main_bottom_y),     # 点5: 右侧下层主层顶部（与上层底部相同） 
                (right_x, sublayer_bottom_y),       # 点6: 右侧下层主层底部 
                (left_x, left_main_bottom_y),       # 点7: 左侧主层底部 
                (left_x, left_main_top_y)           # 点8: 闭合点（回到起点） 
            ] 
        elif is_sublayer_on_left: 
            # 子层在左侧，尖灭点在右侧 
            pinchout_x = right_x 
            pinchout_y = right_main_bottom_y 
            
            points = [ 
                (right_x, right_main_top_y),        # 点1: 右侧主层顶部（原左侧） 
                (left_x, left_main_top_y),          # 点2: 左侧上层主层顶部（原右侧） 
                (left_x, left_main_bottom_y),       # 点3: 左侧上层主层底部（原右侧） 
                (pinchout_x, pinchout_y),           # 点4: 尖灭点 
                (left_x, left_main_bottom_y),       # 点5: 左侧下层主层顶部（与上层底部相同） 
                (left_x, sublayer_bottom_y),        # 点6: 左侧下层主层底部 
                (right_x, right_main_bottom_y),     # 点7: 右侧主层底部（原左侧） 
                (right_x, right_main_top_y)         # 点8: 闭合点（回到起点） 
            ] 
        else: 
            # 无法确定子层位置，使用默认逻辑（子层在右侧） 
            pinchout_x = left_x 
            pinchout_y = left_main_bottom_y 
            
            points = [ 
                (left_x, left_main_top_y),          # 点1: 左侧主层顶部 
                (right_x, right_main_top_y),        # 点2: 右侧上层主层顶部 
                (right_x, right_main_bottom_y),     # 点3: 右侧上层主层底部 
                (pinchout_x, pinchout_y),           # 点4: 尖灭点 
                (right_x, right_main_bottom_y),     # 点5: 右侧下层主层顶部（与上层底部相同） 
                (right_x, sublayer_bottom_y),       # 点6: 右侧下层主层底部 
                (left_x, left_main_bottom_y),       # 点7: 左侧主层底部 
                (left_x, left_main_top_y)           # 点8: 闭合点（回到起点） 
            ] 
        
        logger.info(f"七边形复杂边界点: {points}") 
        return points 

    def apply_complex_stratum_fill(self, doc, model, boundary_points, stratum_info, hatch_mapping): 
        """ 
        应用复杂地层填充 
        
        Args: 
            doc: AutoCAD文档对象 
            model: AutoCAD模型空间对象 
            boundary_points: 边界点列表 
            stratum_info: 地层信息 
            hatch_mapping: 填充映射字典 
        """ 
        try: 
            logger.info(f"开始应用复杂地层填充: {stratum_info.get('stratum_name', '未知地层')}") 
            
            # 验证边界点 
            if not boundary_points or len(boundary_points) < 3: 
                logger.warning("边界点数量不足，无法形成有效填充区域") 
                return False 
            
            # 确保边界闭合 
            if boundary_points[0] != boundary_points[-1]: 
                boundary_points.append(boundary_points[0]) 
            
            # 验证边界有效性 
            if not self.validate_complex_boundary(boundary_points): 
                logger.warning("复杂边界验证失败，尝试修复") 
                boundary_points = self.repair_complex_boundary(boundary_points) 
                if not boundary_points: 
                    return False 
            
            # 获取填充参数 
            stratum_name = stratum_info.get('stratum_name', '') 
            layer_name = stratum_info.get('layer_name', '') 
            full_name = f"{stratum_name}-{layer_name}" if layer_name else stratum_name 
            
            hatch_params = self.get_enhanced_hatch_params(full_name, hatch_mapping) 
            
            # 应用填充 
            success = self.apply_hatch_to_complex_boundary(doc, model, full_name, boundary_points, hatch_params) 
            
            if success: 
                logger.info(f"成功为复杂地层 {full_name} 应用填充") 
            else: 
                logger.warning(f"为复杂地层 {full_name} 应用填充失败") 
                
            return success 
            
        except Exception as e: 
            logger.error(f"应用复杂地层填充失败: {str(e)}") 
            import traceback 
            logger.error(f"错误堆栈: {traceback.format_exc()}") 
            return False 

    def validate_complex_boundary(self, points): 
        """ 
        验证复杂边界有效性 
        """ 
        if len(points) < 3: 
            return False 
        
        # 检查点是否重合 
        unique_points = set() 
        for point in points: 
            if len(point) >= 2: 
                rounded_point = (round(point[0], 6), round(point[1], 6)) 
                unique_points.add(rounded_point) 
        
        if len(unique_points) < 3: 
            logger.warning("边界点重合过多") 
            return False 
        
        # 检查边界是否自相交 
        if self.check_self_intersection(points): 
            logger.warning("边界存在自相交") 
            return False 
        
        # 计算多边形面积 
        area = self.calculate_polygon_area(points) 
        if area < 0.1:  # 面积阈值 
            logger.warning(f"边界区域面积过小: {area}") 
            return False 
        
        return True 

    def repair_complex_boundary(self, points): 
        """ 
        修复复杂边界 
        """ 
        if not points or len(points) < 3: 
            return None 
        
        repaired_points = [] 
        
        # 1. 移除重复点 
        for i, point in enumerate(points): 
            if i == 0 or point != points[i-1]: 
                repaired_points.append(point) 
        
        # 2. 确保边界闭合 
        if repaired_points and repaired_points[0] != repaired_points[-1]: 
            repaired_points.append(repaired_points[0]) 
        
        # 3. 检查点数量 
        if len(repaired_points) < 4:  # 至少需要3个不同点+闭合点 
            logger.warning("修复后边界点数量仍不足") 
            return None 
        
        return repaired_points 

    def get_enhanced_hatch_params(self, stratum_name, hatch_mapping): 
        """ 
        增强的填充参数获取 
        """ 
        # 尝试多种匹配方式 
        hatch_params = None 
        
        # 1. 精确匹配 
        if stratum_name in hatch_mapping: 
            hatch_params = hatch_mapping[stratum_name] 
            logger.info(f"通过精确匹配找到填充参数: {stratum_name}") 
        
        # 2. 地层名称匹配（去掉子层编号） 
        if not hatch_params and '-' in stratum_name: 
            base_name = stratum_name.split('-')[0] 
            if base_name in hatch_mapping: 
                hatch_params = hatch_mapping[base_name] 
                logger.info(f"通过地层名称匹配找到填充参数: {base_name}") 
        
        # 3. 关键字匹配 
        if not hatch_params: 
            for key, params in hatch_mapping.items(): 
                if key in stratum_name or stratum_name in key: 
                    hatch_params = params 
                    logger.info(f"通过关键字匹配找到填充参数: {key}") 
                    break 
        
        # 4. 使用默认参数 
        if not hatch_params: 
            logger.info(f"未找到地层 {stratum_name} 的填充参数，使用默认参数") 
            hatch_params = { 
                "pattern_name": "ANSI31",  # 默认使用ANSI31图案 
                "pattern_file": "", 
                "scale": 1.0, 
                "angle": 0.0, 
                "color": 3  # 绿色 
            } 
        
        return hatch_params 

    def apply_hatch_to_complex_boundary(self, doc, model, stratum_name, boundary_points, hatch_params): 
        """ 
        为复杂边界应用填充 
        """ 
        import win32com.client 
        import pythoncom 
        
        try: 
            logger.info(f"开始为复杂边界应用填充: {stratum_name}, 边界点数量: {len(boundary_points)}") 
            
            # 确保边界闭合 
            if boundary_points[0] != boundary_points[-1]: 
                boundary_points.append(boundary_points[0]) 
            
            # 创建临时多段线作为边界 
            vertices = [] 
            for point in boundary_points: 
                if len(point) >= 2: 
                    vertices.extend([point[0], point[1], 0.0]) 
            
            if len(vertices) < 9:  # 至少需要3个点（每个点3个坐标） 
                logger.warning("顶点数量不足，无法创建多段线") 
                return False 
            
            # 创建多段线边界 
            polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, vertices) 
            boundary_polyline = model.AddPolyline(polyline_vertices) 
            
            # 设置边界线属性 
            boundary_polyline.Layer = "Geotech_Temporary" 
            boundary_polyline.Color = 5  # 蓝色 
            boundary_polyline.Linetype = "CONTINUOUS" 
            
            # 创建填充 
            pattern_name = hatch_params.get('pattern_name', 'ANSI31') 
            scale = hatch_params.get('scale', 1.0) 
            angle = hatch_params.get('angle', 0.0) 
            color = hatch_params.get('color', 3) 
            
            # 使用非关联填充，更可靠 
            hatch = model.AddHatch(0, pattern_name, False)  # 0=Normal, 非关联填充 
            hatch.Layer = "Geotech_TianChong" 
            hatch.Color = color 
            hatch.PatternScale = scale 
            hatch.PatternAngle = angle 
            
            # 添加外边界 
            try: 
                # 将多段线转换为对象数组 
                outer_loop = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_DISPATCH, [boundary_polyline]) 
                hatch.AppendOuterLoop(outer_loop) 
            except Exception as e: 
                logger.warning(f"添加外边界失败，尝试备选方法: {str(e)}") 
                # 备选方法：使用VT_ARRAY 
                try: 
                    hatch.AppendOuterLoop([boundary_polyline]) 
                except Exception as e2: 
                    logger.error(f"备选方法也失败: {str(e2)}") 
                    # 清理临时对象 
                    boundary_polyline.Delete() 
                    return False 
            
            # 评估填充
            try:
                hatch.Evaluate()
            except AttributeError as e:
                # 非关联填充可能不需要Evaluate方法，或者方法名称不同
                logger.info(f"填充对象没有Evaluate方法，跳过评估: {e}")
            except Exception as e:
                logger.warning(f"评估填充失败: {e}，但继续执行") 
            
            # 删除临时多段线 
            boundary_polyline.Delete() 
            
            # 验证填充结果 
            try: 
                hatch_area = hatch.Area 
                if hatch_area > 0: 
                    logger.info(f"复杂边界填充成功，填充面积: {hatch_area}") 
                    return True 
                else: 
                    logger.warning("填充面积为零，填充可能无效") 
                    return False 
            except Exception as e: 
                logger.warning(f"无法获取填充面积，但填充已创建: {str(e)}") 
                return True 
                
        except Exception as e: 
            logger.error(f"复杂边界填充失败: {str(e)}") 
            import traceback 
            logger.error(f"错误堆栈: {traceback.format_exc()}") 
            return False

    def enhanced_draw_stratum_connections(self, doc, model, profile_data, hatch_mapping): 
         """ 
         增强的地层连线绘制主流程 
         """ 
         logger.info("开始执行增强的地层连线绘制") 
         
         # 获取必要的参数 
         drills = profile_data.get('drills', []) 
         strata = profile_data.get('strata', []) 
         connections = profile_data.get('stratum_connections', []) 
         
         if len(drills) < 2: 
             logger.warning("钻孔数量不足，无法绘制地层连线") 
             return False 
         
         # 按钻孔位置排序 
         drills.sort(key=lambda x: x['x']) 
         
         # 处理每个钻孔对 
         for i in range(len(drills) - 1): 
             left_drill = drills[i] 
             right_drill = drills[i + 1] 
              
             logger.info(f"处理钻孔对: {left_drill.get('code', '未知')} - {right_drill.get('code', '未知')}") 
              
             # 获取当前钻孔对的地层数据 
             left_strata = self.get_strata_for_drill(strata, left_drill['id']) 
             right_strata = self.get_strata_for_drill(strata, right_drill['id']) 
              
             if not left_strata or not right_strata: 
                 logger.warning(f"钻孔对 {left_drill.get('code')}-{right_drill.get('code')} 缺少地层数据") 
                 continue 
             
             # 识别尖灭模式 
             pinchout_info = self.identify_pinchout_strata(left_strata, right_strata) 
              
             if pinchout_info['has_pinchout']: 
                 # 处理尖灭地层 
                 self.handle_complex_pinchout_fill(doc, model, left_drill, right_drill, 
                                               pinchout_info, hatch_mapping) 
             else: 
                 # 正常地层连线 
                 self.handle_normal_stratum_fill(doc, model, left_drill, right_drill, 
                                               left_strata, right_strata, hatch_mapping) 
         
         logger.info("增强的地层连线绘制完成") 
         return True 
 
    def handle_complex_pinchout_fill(self, doc, model, left_drill, right_drill, 
                                   pinchout_info, hatch_mapping): 
         """ 
         处理复杂尖灭填充 
         """ 
         logger.info("开始处理复杂尖灭填充") 
         
         # 获取比例尺参数（从profile_data中获取或使用默认值） 
         scale_params = { 
             'margin': 100, 
             'min_elevation': min([d.get('elevation', 0) for d in [left_drill, right_drill]]) - 10, 
             'v_scale': 200  # 默认垂直比例尺 
         } 
         
         # 计算复杂尖灭边界 
         boundary_info = self.calculate_complex_pinchout_boundary(left_drill, right_drill, pinchout_info, scale_params) 
         
         # 从pinchout_info中获取实际的地层名称
         if pinchout_info['main_stratum']: 
             # 获取主层名称
             left_main_layer = pinchout_info['main_stratum']['left']
             main_layer_name = left_main_layer.get('layer_name', '未知层')
             
             # 填充主层
             if boundary_info['main_stratum_boundary']: 
                 main_stratum_info = { 
                     'stratum_name': main_layer_name, 
                     'layer_name': '', 
                     'full_name': main_layer_name 
                 } 
                 success = self.apply_complex_stratum_fill( 
                     doc, model, boundary_info['main_stratum_boundary'], 
                     main_stratum_info, hatch_mapping 
                 ) 
                 if success: 
                     logger.info(f"主层{main_layer_name}复杂填充成功") 
                 else: 
                     logger.warning(f"主层{main_layer_name}复杂填充失败") 
             
             # 填充子层
             if boundary_info['sublayer_boundary']: 
                 # 确定子层名称
                 sublayer_name = ''
                 if pinchout_info['pinchout_type'] == 'left' and pinchout_info['sublayer']['right']: 
                     sublayer_name = pinchout_info['sublayer']['right'].get('layer_name', f"{main_layer_name}-1")
                 elif pinchout_info['pinchout_type'] == 'right' and pinchout_info['sublayer']['left']: 
                     sublayer_name = pinchout_info['sublayer']['left'].get('layer_name', f"{main_layer_name}-1")
                 
                 sublayer_info = { 
                     'stratum_name': main_layer_name, 
                     'layer_name': sublayer_name.split('-')[-1] if '-' in sublayer_name else '1', 
                     'full_name': sublayer_name 
                 } 
                 success = self.apply_complex_stratum_fill( 
                     doc, model, boundary_info['sublayer_boundary'], 
                     sublayer_info, hatch_mapping 
                 ) 
                 if success: 
                     logger.info(f"子层{sublayer_name}复杂填充成功") 
                 else: 
                     logger.warning(f"子层{sublayer_name}复杂填充失败") 
         
         # 绘制地层连线 
         self.draw_complex_pinchout_lines(doc, model, left_drill, right_drill, 
                                         pinchout_info, scale_params) 

    def draw_complex_pinchout_lines(self, doc, model, left_drill, right_drill, 
                                   pinchout_info, scale_params): 
         """ 
         绘制复杂尖灭连线 
         """ 
         margin = scale_params.get('margin', 100) 
         min_elevation = scale_params.get('min_elevation', 0) 
         v_scale = scale_params.get('v_scale', 1.0) 
         # 计算正确的比例尺因子：1000 / 比例尺值 单位/米
         v_scale_factor = 1000.0 / v_scale 
         
         def elev_to_y(elevation): 
             return margin + (elevation - min_elevation) * v_scale_factor 
         
         left_x = left_drill['x'] 
         right_x = right_drill['x'] 
         
         left_main = pinchout_info['main_stratum']['left']['stratum'] 
         right_main = pinchout_info['main_stratum']['right']['stratum'] 
         right_sublayer = pinchout_info['sublayer']['right']['stratum'] 
         
         # 计算Y坐标 
         left_main_top_y = elev_to_y(left_main['top_elevation']) 
         left_main_bottom_y = elev_to_y(left_main['bottom_elevation']) 
         right_main_top_y = elev_to_y(right_main['top_elevation']) 
         right_sublayer_top_y = elev_to_y(right_sublayer['top_elevation']) 
         right_sublayer_bottom_y = elev_to_y(right_sublayer['bottom_elevation']) 
         
         # 绘制主层顶部连线 
         self.draw_stratum_line(doc, model, 
                               (left_x, left_main_top_y), 
                               (right_x, right_main_top_y), 
                               "主层顶部连线") 
         
         # 绘制主层底部连线（连接到子层顶部） 
         self.draw_stratum_line(doc, model, 
                               (left_x, left_main_bottom_y), 
                               (right_x, right_sublayer_top_y), 
                               "主层底部连线") 
         
         # 绘制子层底部连线（尖灭线） 
         self.draw_stratum_line(doc, model, 
                               (right_x, right_sublayer_bottom_y), 
                               (left_x, left_main_bottom_y), 
                               "子层尖灭线") 

    def draw_stratum_line(self, doc, model, start_point, end_point, line_type): 
         """ 
         绘制地层连线 
         """ 
         import win32com.client 
         import pythoncom 
         
         try: 
             # 创建起点和终点的VARIANT对象 
             start_variant = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, 
                                                 [start_point[0], start_point[1], 0.0]) 
             end_variant = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, 
                                               [end_point[0], end_point[1], 0.0]) 
             
             line = model.AddLine(start_variant, end_variant) 
             line.Layer = "Geotech_DiCengLianXian" 
             line.Color = 5  # 蓝色 
             line.Linetype = "CONTINUOUS" 
             
             logger.info(f"成功绘制{line_type}") 
             return True 
             
         except Exception as e: 
             logger.error(f"绘制{line_type}失败: {str(e)}") 
             import traceback 
             logger.error(f"错误堆栈: {traceback.format_exc()}") 
             return False

    def get_strata_for_drill(self, all_strata, drill_id): 
        """ 
        获取指定钻孔的地层列表 
        """ 
        return [s for s in all_strata if s.get('drill_id') == drill_id]

    def check_complex_pinchout_scenario(self, profile_data): 
        """ 
        检查是否存在复杂尖灭情况（如ZK2有②-1层而ZK1没有） 
        """ 
        drills = profile_data.get('drills', []) 
        strata = profile_data.get('strata', []) 
        
        if len(drills) < 2: 
            return False 
        
        # 检查每个钻孔对 
        for i in range(len(drills) - 1): 
            left_drill = drills[i] 
            right_drill = drills[i + 1] 
            
            left_strata = self.get_strata_for_drill(strata, left_drill['id']) 
            right_strata = self.get_strata_for_drill(strata, right_drill['id']) 
            
            if not left_strata or not right_strata: 
                continue 
            
            # 检查右侧钻孔是否有②-1层而左侧没有 
            has_right_sublayer = any('②-1' in s.get('layer_name', '') for s in right_strata) 
            has_left_sublayer = any('②-1' in s.get('layer_name', '') for s in left_strata) 
            
            if has_right_sublayer and not has_left_sublayer: 
                logger.info(f"检测到复杂尖灭情况: {left_drill.get('code')} 缺失②-1层，{right_drill.get('code')} 有②-1层") 
                return True 
        
        return False

    def standard_stratum_filling(self, doc, model, profile_data, hatch_mapping, fill_mode=0): 
        """ 
        标准地层填充方法（原有逻辑） 
        """ 
        logger.info(f"使用标准地层填充方法，填充方式: {fill_mode}") 
        # 调用原有的地层填充逻辑（这里使用已有的fill_strata_with_connection_bounds） 
        return self.fill_strata_with_connection_bounds(doc, model, profile_data, hatch_mapping, fill_mode)

    def handle_normal_stratum_fill(self, doc, model, left_drill, right_drill, 
                                 left_strata, right_strata, hatch_mapping): 
        """ 
        处理正常地层填充 
        """ 
        try: 
            logger.info("开始处理正常地层填充") 
            
            # 这里可以调用现有的正常地层填充逻辑 
            # 示例实现（需要根据实际情况调整） 
            
            logger.info("正常地层填充处理完成") 
            return True 
            
        except Exception as e: 
            logger.error(f"处理正常地层填充失败: {str(e)}") 
            import traceback 
            logger.error(f"错误堆栈: {traceback.format_exc()}") 
            return False

    def check_self_intersection(self, points): 
        """ 
        检查多边形是否自相交 
        """ 
        n = len(points) 
        for i in range(n - 1): 
            for j in range(i + 2, n - 1): 
                if i == 0 and j == n - 2: 
                    continue  # 跳过相邻顶点 
                if self.segments_intersect(points[i], points[i+1], points[j], points[j+1]): 
                    return True 
        return False

    def calculate_polygon_area(self, points): 
        """ 
        计算多边形面积 
        """ 
        n = len(points) 
        area = 0.0 
        for i in range(n): 
            j = (i + 1) % n 
            area += points[i][0] * points[j][1] 
            area -= points[j][0] * points[i][1] 
        return abs(area) / 2.0

    def prevent_duplicate_filling(self, stratum_ranges):
        """
        防止地层重复填充
        改进的去重逻辑，更准确地识别重复地层，同时不跳过有效的地层范围
        """
        # 使用集合记录已处理的地层-钻孔-范围组合
        processed_combinations = set()
        unique_stratum_ranges = {}
        
        # 统计去重前后的数量
        original_count = len(stratum_ranges)
        
        for stratum_key, range_info in stratum_ranges.items():
            # 创建唯一标识：地层ID + 起始钻孔ID + 结束钻孔ID + 点集合哈希 + 尖灭标记
            stratum_id = range_info.get('stratum_id')
            from_drill = range_info.get('from_drill')
            to_drill = range_info.get('to_drill', from_drill)  # 如果没有目标钻孔，使用起始钻孔
            points = range_info.get('points', [])
            pinchout = range_info.get('pinchout', '')  # 尖灭类型，用于区分不同类型的地层范围
            
            # 将点列表转换为元组并排序，然后计算哈希值，确保顺序不影响
            # 只使用点的坐标进行排序，忽略点的顺序
            sorted_points = tuple(sorted((round(p[0], 2), round(p[1], 2)) for p in points if len(p) >= 2))
            
            # 计算点集的中心点，用于更准确地识别重复范围
            if sorted_points:
                center_x = sum(p[0] for p in sorted_points) / len(sorted_points)
                center_y = sum(p[1] for p in sorted_points) / len(sorted_points)
                center_key = f"{round(center_x, 2)}-{round(center_y, 2)}"
            else:
                center_key = "0.0-0.0"
            
            # 使用更精确的唯一标识，增加中心点信息和尖灭标记
            combination_key = f"{stratum_id}-{from_drill}-{to_drill}-{center_key}-{pinchout}-{hash(sorted_points)}"
            
            if combination_key not in processed_combinations:
                processed_combinations.add(combination_key)
                unique_stratum_ranges[stratum_key] = range_info
            else:
                # 只记录警告，不影响主逻辑
                logger.debug(f"跳过重复的地层填充: {combination_key}")
        
        # 统计去重结果
        unique_count = len(unique_stratum_ranges)
        logger.info(f"防止重复填充：原始 {original_count} 个地层范围，去重后 {unique_count} 个，移除 {original_count - unique_count} 个重复范围")
        
        return unique_stratum_ranges
    
    def enhanced_stratum_matching(self, drill_strata, target_stratum_name, target_bottom_depth, target_stratum_order=None, tolerance=0.1): 
        """ 
        增强的地层匹配逻辑，同时考虑地层编号+地层名称和层底深度进行联合匹配
        改进的匹配逻辑，确保同一钻孔不同深度的相同名称地层能被正确区分
        
        Args: 
            drill_strata: 钻孔的地层列表 
            target_stratum_name: 目标地层名称（格式：地层编号-地层名称 或 地层名称） 
            target_bottom_depth: 目标层底深度 
            target_stratum_order: 目标地层序号（可选） 
            tolerance: 深度容差（米） 
        """ 
        matched_strata = [] 
        
        # 解析目标地层信息：分离地层编号和地层名称
        target_layer_number = None
        target_name_only = target_stratum_name
        
        if '-' in target_stratum_name:
            # 格式：地层编号-地层名称
            parts = target_stratum_name.split('-', 1)  # 只分割一次
            if len(parts) == 2:
                target_layer_number = parts[0].strip()
                target_name_only = parts[1].strip()
        
        logger.info(f"开始增强地层匹配: 目标地层编号={target_layer_number}, 目标地层名称={target_name_only}, 目标层底深度={target_bottom_depth}, 目标序号={target_stratum_order}")
        
        # 1. 精确匹配：同时满足地层编号+地层名称和层底深度
        for stratum in drill_strata: 
            # 获取地层的实际信息
            stratum_name = stratum.get('stratum_name', '')
            layer_name = stratum.get('layer_name', '')  # 地层编号
            full_name = stratum.get('full_name', f"{stratum_name}-{layer_name}")
            
            # 构建联合匹配标识：地层编号+地层名称
            actual_combined_id = f"{layer_name}-{stratum_name}" if layer_name else stratum_name
            
            # 联合匹配逻辑
            combined_match = False
            
            if target_layer_number:
                # 有地层编号，必须同时匹配地层编号和名称
                if layer_name == target_layer_number and stratum_name == target_name_only:
                    combined_match = True
            else:
                # 没有地层编号，只匹配地层名称
                combined_match = stratum_name == target_name_only
            
            if not combined_match: 
                continue 
            
            # 获取地层的实际深度和序号
            # 从地层数据中计算实际底部深度（地面高程 - 底部高程）
            actual_bottom_depth = stratum.get('bottom_depth', None)
            if actual_bottom_depth is None:
                # 如果没有直接的bottom_depth字段，使用top_elev和bottom_elev计算
                top_elev = stratum.get('top_elev', 0)
                bottom_elev = stratum.get('bottom_elev', 0)
                # 地层厚度作为深度差
                actual_bottom_depth = top_elev - bottom_elev
            
            actual_stratum_order = stratum.get('stratum_order', 1)
            
            # 深度匹配（考虑容差） 
            depth_match = abs(actual_bottom_depth - target_bottom_depth) <= tolerance
            
            # 序号匹配（如果提供了目标序号）
            order_match = True
            if target_stratum_order is not None:
                order_match = actual_stratum_order == target_stratum_order
            
            # 同时满足联合匹配和深度匹配，可选序号匹配
            if combined_match and depth_match and order_match: 
                matched_strata.append({ 
                    'stratum': stratum, 
                    'depth_diff': abs(actual_bottom_depth - target_bottom_depth),
                    'order_diff': abs(actual_stratum_order - target_stratum_order) if target_stratum_order is not None else 0,
                    'combined_id': actual_combined_id
                })
                logger.debug(f"匹配到地层: 联合标识={actual_combined_id}, 实际深度={actual_bottom_depth}, 实际序号={actual_stratum_order}")
        
        # 返回最佳匹配：优先考虑深度，然后是序号
        if matched_strata: 
            # 先按深度差异排序，再按序号差异排序，确保深度优先
            matched_strata.sort(key=lambda x: (x['depth_diff'], x['order_diff']))
            best_match = matched_strata[0]['stratum']
            logger.info(f"最佳匹配地层: 联合标识={matched_strata[0]['combined_id']}, 深度={best_match.get('bottom_depth', actual_bottom_depth)}, 序号={best_match.get('stratum_order')}")
            return best_match 
        
        # 2. 如果没有找到完全匹配，尝试按联合标识匹配（不考虑序号，使用较大容差）
        logger.debug("精确匹配失败，尝试按联合标识和深度匹配（放宽条件）")
        combined_matches = []
        
        for stratum in drill_strata:
            # 获取地层的实际信息
            stratum_name = stratum.get('stratum_name', '')
            layer_name = stratum.get('layer_name', '')  # 地层编号
            
            # 构建联合匹配标识：地层编号+地层名称
            actual_combined_id = f"{layer_name}-{stratum_name}" if layer_name else stratum_name
            
            # 联合匹配逻辑
            combined_match = False
            
            if target_layer_number:
                # 有地层编号，必须同时匹配地层编号和名称
                if layer_name == target_layer_number and stratum_name == target_name_only:
                    combined_match = True
            else:
                # 没有地层编号，只匹配地层名称
                combined_match = stratum_name == target_name_only
            
            if not combined_match:
                continue
            
            # 计算实际深度
            actual_bottom_depth = stratum.get('bottom_depth', None)
            if actual_bottom_depth is None:
                top_elev = stratum.get('top_elev', 0)
                bottom_elev = stratum.get('bottom_elev', 0)
                actual_bottom_depth = top_elev - bottom_elev
            
            # 深度匹配（使用较大的容差）
            if abs(actual_bottom_depth - target_bottom_depth) <= tolerance * 3:  # 使用三倍容差
                combined_matches.append({
                    'stratum': stratum,
                    'depth_diff': abs(actual_bottom_depth - target_bottom_depth),
                    'combined_id': actual_combined_id
                })
        
        if combined_matches:
            # 按深度差异排序
            combined_matches.sort(key=lambda x: x['depth_diff'])
            best_match = combined_matches[0]['stratum']
            logger.info(f"联合标识和深度匹配地层: 联合标识={combined_matches[0]['combined_id']}, 深度={best_match.get('bottom_depth', actual_bottom_depth)}")
            return best_match
        
        logger.warning(f"未找到匹配的地层: 目标地层编号={target_layer_number}, 目标地层名称={target_name_only}, 目标层底深度={target_bottom_depth}, 目标序号={target_stratum_order}")
        return None
    
    def handle_lens_filling(self, doc, model, lens, drill_dict, hatch_mapping):
        """
        处理透镜体填充，将透镜体作为一个整体填充
        """
        logger.info(f"开始处理透镜体填充: {lens.get('stratum_id')}")
        
        # 构建透镜体的连续边界
        boundary_points = self.construct_lens_boundary(lens, drill_dict)
        
        if not boundary_points or len(boundary_points) < 4:
            logger.warning(f"透镜体边界无效或点数量不足")
            return False
        
        # 验证边界有效性
        if not self.validate_boundary_points(boundary_points):
            logger.warning(f"透镜体边界无效")
            return False
        
        # 应用填充
        hatch_params = self.get_hatch_params_for_stratum(lens.get('stratum_id'), hatch_mapping)
        success = self.apply_hatch_to_stratum(doc, model, lens.get('stratum_id'), boundary_points, hatch_params)
        
        if success:
            logger.info(f"成功填充透镜体: {lens.get('stratum_id')}")
        else:
            logger.warning(f"填充透镜体失败: {lens.get('stratum_id')}")
        
        return success
    
    def identify_lens_patterns(self, stratum_data):
        """
        识别透镜体模式
        """
        logger.info("开始识别透镜体模式")
        lens_patterns = []
        
        if isinstance(stratum_data, dict):
            # 按地层ID分组
            stratum_groups = {}
            for stratum_key, data in stratum_data.items():
                stratum_id = data.get('stratum_id')
                if stratum_id not in stratum_groups:
                    stratum_groups[stratum_id] = []
                stratum_groups[stratum_id].append(data)
            
            # 识别连续的透镜体
            for stratum_id, strata_list in stratum_groups.items():
                if len(strata_list) < 3:
                    continue
                
                # 按钻孔位置排序
                strata_list.sort(key=lambda x: x.get('drill_x', 0) if isinstance(x, dict) else 0)
                
                # 简单的透镜体识别：检查是否有尖灭模式
                has_pinchout = False
                for stratum in strata_list:
                    if stratum.get('pinchout'):
                        has_pinchout = True
                        break
                
                if has_pinchout:
                    lens = {
                        'stratum_id': stratum_id,
                        'segments': strata_list,
                        'type': 'lens'
                    }
                    lens_patterns.append(lens)
        
        logger.info(f"识别到 {len(lens_patterns)} 个透镜体模式")
        return lens_patterns
    
    def construct_lens_boundary(self, lens, drill_dict):
        """
        构建透镜体的连续边界
        """
        segments = lens.get('segments', [])
        if len(segments) < 2:
            return None
        
        boundary_points = []
        
        # 获取所有点并按x坐标分组
        all_points = []
        drill_x_positions = []
        
        # 收集所有点和钻孔x位置
        for segment in segments:
            segment_points = segment.get('points', [])
            all_points.extend(segment_points)
            
            # 获取钻孔x位置
            from_drill_id = segment.get('from_drill')
            drill = drill_dict.get(from_drill_id)
            if drill:
                drill_x_positions.append(drill['x'])
            
            to_drill_id = segment.get('to_drill')
            if to_drill_id and to_drill_id != from_drill_id:
                to_drill = drill_dict.get(to_drill_id)
                if to_drill:
                    drill_x_positions.append(to_drill['x'])
        
        if not all_points:
            return None
        
        # 去重并排序钻孔x位置
        unique_drill_x = sorted(list(set(drill_x_positions)))
        if len(unique_drill_x) < 2:
            return None
        
        # 分离左侧和右侧边界点
        # 左侧边界：最左侧钻孔的点
        leftmost_x = unique_drill_x[0]
        left_points = [p for p in all_points if abs(p[0] - leftmost_x) < 0.5]
        
        # 右侧边界：最右侧钻孔的点
        rightmost_x = unique_drill_x[-1]
        right_points = [p for p in all_points if abs(p[0] - rightmost_x) < 0.5]
        
        # 中间点：除了最左和最右钻孔的点
        middle_points = [p for p in all_points if abs(p[0] - leftmost_x) >= 0.5 and abs(p[0] - rightmost_x) >= 0.5]
        
        if not left_points or not right_points:
            return None
        
        # 排序边界点
        left_points.sort(key=lambda p: p[1], reverse=True)  # 左边界从上到下
        right_points.sort(key=lambda p: p[1], reverse=True)  # 右边界从上到下
        
        # 构建连续边界
        boundary_points.extend(left_points)  # 左边界从上到下
        
        # 添加中间点，按x坐标从左到右，y坐标从下到上排序
        if middle_points:
            # 按x坐标排序，然后按y坐标排序
            sorted_middle = sorted(middle_points, key=lambda p: (p[0], p[1]))
            boundary_points.extend(sorted_middle)
        
        boundary_points.extend(right_points[::-1])  # 右边界从下到上
        boundary_points.append(left_points[0])  # 闭合
        
        return boundary_points
    
    def calculate_polygon_area(self, points):
        """
        使用鞋带公式计算多边形面积
        
        Args:
            points: 多边形顶点列表
            
        Returns:
            float: 多边形面积
        """
        if len(points) < 3:
            return 0.0
        
        area = 0.0
        n = len(points)
        
        for i in range(n - 1):  # 最后一点是闭合点，不重复计算
            x1, y1 = points[i][0], points[i][1]
            x2, y2 = points[i + 1][0], points[i + 1][1]
            area += (x1 * y2 - x2 * y1)
        
        return abs(area) / 2.0
    
    def fix_boundary_points(self, points):
        """
        修复有问题的边界点
        
        Args:
            points: 原始边界点
            
        Returns:
            list: 修复后的边界点
        """
        fixed_points = points.copy()
        
        # 1. 确保首尾闭合
        if fixed_points[0] != fixed_points[-1]:
            fixed_points.append(fixed_points[0])
        
        # 2. 移除重复点
        unique_points = []
        for point in fixed_points:
            if not unique_points or point != unique_points[-1]:
                unique_points.append(point)
        
        # 3. 确保至少有3个不重复的点
        if len(unique_points) < 3:
            logger.warning("修复后点数仍不足3个，无法形成有效多边形")
            return None
        
        # 如果修复后点数变化，重新闭合
        if unique_points[0] != unique_points[-1]:
            unique_points.append(unique_points[0])
        
        logger.info(f"边界点修复完成: {len(points)} -> {len(unique_points)}个点")
        return unique_points
    
    def validate_boundary_points(self, points, min_points=3, max_gap=100.0): 
        """ 
        统一验证边界点有效性 
        """ 
        if len(points) < min_points: 
            logger.warning(f"边界点数量不足: {len(points)} < {min_points}") 
            return False 
        
        # 检查点是否重合 
        unique_points = set() 
        for point in points: 
            if len(point) >= 2: 
                rounded_point = (round(point[0], 6), round(point[1], 6)) 
                unique_points.add(rounded_point) 
        
        if len(unique_points) < min_points: 
            logger.warning("边界点重合过多") 
            return False 
        
        # 检查点间距是否合理 
        for i in range(len(points) - 1): 
            p1 = points[i] 
            p2 = points[i+1] 
            if len(p1) >= 2 and len(p2) >= 2: 
                distance = math.sqrt((p2[0]-p1[0])**2 + (p2[1]-p1[1])**2) 
                if distance > max_gap: 
                    logger.warning(f"边界点间距过大: {distance}") 
                    return False 
        
        # 检查是否闭合 
        if points[0] != points[-1]: 
            logger.warning("边界点未闭合") 
            return False 
        
        # 计算面积验证（使用鞋带公式） 
        area = 0 
        n = len(points) 
        for i in range(n): 
            j = (i + 1) % n 
            if len(points[i]) >= 2 and len(points[j]) >= 2: 
                area += points[i][0] * points[j][1] 
                area -= points[j][0] * points[i][1] 
        area = abs(area) / 2.0 
        
        if area < 0.01: 
            logger.warning(f"边界区域面积过小: {area}") 
            return False 
        
        return True
    
    def calculate_complex_stratum_fill_area(self, left_drill, right_drill, left_strata, right_strata, stratum_name):
        """
        计算复杂地层的填充区域（七边形或多边形）
        处理一层地层在另一钻孔尖灭的情况
        
        Args:
            left_drill: 左侧钻孔数据
            right_drill: 右侧钻孔数据  
            left_strata: 左侧钻孔地层列表
            right_strata: 右侧钻孔地层列表
            stratum_name: 目标地层名称（如"②"或"②-1"）
            
        Returns:
            list: 多边形边界点列表
        """
        logger.info(f"开始计算复杂地层填充区域: {stratum_name}")
        
        # 1. 查找目标地层
        # 解析主层名称和子层编号
        main_stratum_name = stratum_name.split('-')[0] if '-' in stratum_name else stratum_name
        is_sublayer = '-' in stratum_name
        
        # 查找左侧目标地层
        left_target_stratum = None
        for stratum in left_strata:
            if stratum['name'] == main_stratum_name or stratum['name'] == stratum_name:
                left_target_stratum = stratum
                break
        
        # 查找右侧目标地层（主层和子层）
        right_target_stratum = None
        right_sublayer_stratum = None
        for stratum in right_strata:
            if stratum['name'] == main_stratum_name:
                right_target_stratum = stratum
            elif stratum['name'] == stratum_name:
                right_sublayer_stratum = stratum
        
        # 验证是否找到必要的地层
        if not left_target_stratum and not right_target_stratum:
            logger.warning(f"未找到目标地层 {stratum_name} 或主层 {main_stratum_name}")
            return None
        
        # 2. 计算关键点坐标
        left_x = left_drill['x']
        right_x = right_drill['x']
        
        # 初始化坐标变量
        left_top_y = left_target_stratum['top_y'] if left_target_stratum else 0
        left_bottom_y = left_target_stratum['bottom_y'] if left_target_stratum else 0
        right_main_top_y = right_target_stratum['top_y'] if right_target_stratum else 0
        right_main_bottom_y = right_target_stratum['bottom_y'] if right_target_stratum else 0
        right_sublayer_top_y = right_sublayer_stratum['top_y'] if right_sublayer_stratum else right_main_bottom_y
        right_sublayer_bottom_y = right_sublayer_stratum['bottom_y'] if right_sublayer_stratum else right_main_bottom_y
        
        logger.info(f"左侧{main_stratum_name}: 顶={left_top_y}, 底={left_bottom_y}")
        logger.info(f"右侧{main_stratum_name}: 顶={right_main_top_y}, 底={right_main_bottom_y}")
        if right_sublayer_stratum:
            logger.info(f"右侧{stratum_name}: 顶={right_sublayer_top_y}, 底={right_sublayer_bottom_y}")
        
        # 3. 计算尖灭点位置（关键算法）
        # 尖灭点位于左侧钻孔主层底部位置
        pinch_point_x = left_x
        pinch_point_y = left_bottom_y  # 尖灭点与左侧主层底部齐平
        
        # 4. 构建填充区域边界点
        # 点顺序：顺时针方向，确保区域闭合
        
        if not is_sublayer:  # 主层的填充区域
            boundary_points = [
                # 起点：左侧主层顶部
                (left_x, left_top_y),
                # 点2：右侧主层顶部
                (right_x, right_main_top_y),
                # 点3：右侧主层底部（与子层交界）
                (right_x, right_main_bottom_y),
                # 点4：尖灭点（左侧主层底部）
                (pinch_point_x, pinch_point_y),
                # 闭合点：回到起点
                (left_x, left_top_y)
            ]
            
            logger.info(f"主层{main_stratum_name}填充区域: 五边形，{len(boundary_points)}个点")
            
        else:  # 子层的填充区域
            # 多边形区域：包含尖灭形成的三角形区域
            boundary_points = [
                # 起点：尖灭点（左侧主层底部）
                (pinch_point_x, pinch_point_y),
                # 点2：右侧主层底部（子层顶部）
                (right_x, right_main_bottom_y),
                # 点3：右侧子层顶部
                (right_x, right_sublayer_top_y),
                # 点4：右侧子层底部
                (right_x, right_sublayer_bottom_y),
                # 点5：尖灭点（与起点重合，形成三角形闭合）
                (pinch_point_x, pinch_point_y)
            ]
            
            logger.info(f"子层{stratum_name}填充区域: 五边形（三角形区域），{len(boundary_points)}个点")
        
        # 5. 验证边界点有效性
        if not self.validate_boundary_points(boundary_points):
            logger.warning(f"边界点验证失败，尝试修复")
            # 尝试修复边界点
            boundary_points = self.fix_boundary_points(boundary_points)
        
        logger.info(f"复杂地层{stratum_name}填充区域计算完成，共{len(boundary_points)}个点")
        return boundary_points
    
    def find_sublayer_top(self, strata, layer_name, sublayer_number):
        """
        查找子层的顶部Y坐标
        
        Args:
            strata: 地层列表
            layer_name: 主层名称
            sublayer_number: 子层编号
            
        Returns:
            float: 子层顶部Y坐标，或None
        """
        for stratum in strata:
            if stratum.get('layer_name') == layer_name and stratum.get('sublayer') == sublayer_number:
                return stratum.get('top_y')
        return None
    
    def draw_main_stratum_connections(self, doc, model, left_drill, right_drill, left_strata, right_strata):
        """
        绘制主地层连线
        """
        # 查找主层②
        left_main_layer = None
        right_main_layer = None
        
        for stratum in left_strata:
            if stratum['layer_name'] == '②' and stratum.get('sublayer') is None:
                left_main_layer = stratum
                break
        
        for stratum in right_strata:
            if stratum['layer_name'] == '②' and stratum.get('sublayer') is None:
                right_main_layer = stratum
                break
        
        if not left_main_layer or not right_main_layer:
            logger.warning("未找到主层②数据，跳过主层连线")
            return
        
        # 绘制主层顶部连线
        top_line_points = [
            (left_drill['x'], left_main_layer['top_y']),
            (right_drill['x'], right_main_layer['top_y'])
        ]
        self.draw_polyline(doc, model, top_line_points, "Geotech_DiCengLianXian")
        
        # 绘制主层底部连线（连接到②-1层顶部）
        right_sublayer_top = self.find_sublayer_top(right_strata, '②', '1')
        if right_sublayer_top is not None:
            bottom_line_points = [
                (left_drill['x'], left_main_layer['bottom_y']),
                (right_drill['x'], right_sublayer_top)
            ]
        else:
            # 如果没有②-1层，直接连接主层底部
            bottom_line_points = [
                (left_drill['x'], left_main_layer['bottom_y']),
                (right_drill['x'], right_main_layer['bottom_y'])
            ]
        self.draw_polyline(doc, model, bottom_line_points, "Geotech_DiCengLianXian")
    
    def draw_sublayer_pinchout_connections(self, doc, model, left_drill, right_drill, left_strata, right_strata):
        """
        绘制子层尖灭连线
        """
        # 查找右侧子层②-1
        right_sublayer = None
        for stratum in right_strata:
            if stratum['layer_name'] == '②' and stratum.get('sublayer') == '1':
                right_sublayer = stratum
                break
        
        if not right_sublayer:
            logger.info("未找到右侧子层②-1，跳过子层尖灭连线")
            return
        
        # 左侧尖灭点（主层②底部）
        left_pinchout_point = None
        for stratum in left_strata:
            if stratum['layer_name'] == '②' and stratum.get('sublayer') is None:
                left_pinchout_point = (left_drill['x'], stratum['bottom_y'])
                break
        
        if left_pinchout_point:
            # 绘制子层底部连线（从右侧子层底部到左侧尖灭点）
            sublayer_bottom_line = [
                (right_drill['x'], right_sublayer['bottom_y']),
                left_pinchout_point
            ]
            self.draw_polyline(doc, model, sublayer_bottom_line, "Geotech_DiCengLianXian")
    
    def draw_complex_stratum_connections(self, doc, model, left_drill, right_drill, left_strata, right_strata):
        """
        绘制复杂地层连线（处理②-1层尖灭情况）
        """
        logger.info("开始绘制复杂地层连线")
        
        # 1. 首先绘制主层连线
        self.draw_main_stratum_connections(doc, model, left_drill, right_drill, left_strata, right_strata)
        
        # 2. 绘制子层尖灭连线
        self.draw_sublayer_pinchout_connections(doc, model, left_drill, right_drill, left_strata, right_strata)
        
        # 3. 应用填充
        self.apply_complex_stratum_fill(doc, model, left_drill, right_drill, left_strata, right_strata)
    
    def apply_complex_stratum_fill(self, doc, model, left_drill, right_drill, left_strata, right_strata):
        """
        应用复杂地层填充
        """
        logger.info("开始应用复杂地层填充")
        
        # 获取填充映射
        hatch_mapping = self.get_hatch_mapping()
        
        # 填充主层②
        main_boundary = self.calculate_complex_stratum_fill_area(left_drill, right_drill, left_strata, right_strata, '②')
        if main_boundary:
            # 查找主层②的stratum_id
            stratum_id = None
            for stratum in left_strata:
                if stratum['layer_name'] == '②' and stratum.get('sublayer') is None:
                    stratum_id = stratum.get('stratum_id')
                    break
            
            if stratum_id:
                hatch_params = self.get_hatch_params_for_stratum(stratum_id, hatch_mapping)
                if hatch_params:
                    self.apply_hatch_to_stratum(doc, model, stratum_id, main_boundary, hatch_params)
        
        # 填充子层②-1
        sublayer_boundary = self.calculate_complex_stratum_fill_area(left_drill, right_drill, left_strata, right_strata, '②-1')
        if sublayer_boundary:
            # 查找子层②-1的stratum_id
            stratum_id = None
            for stratum in right_strata:
                if stratum['layer_name'] == '②' and stratum.get('sublayer') == '1':
                    stratum_id = stratum.get('stratum_id')
                    break
            
            if stratum_id:
                hatch_params = self.get_hatch_params_for_stratum(stratum_id, hatch_mapping)
                if hatch_params:
                    self.apply_hatch_to_stratum(doc, model, stratum_id, sublayer_boundary, hatch_params)
    
    def enhanced_detect_pinchout_areas(self, stratum_ranges, drill_dict):
        """
        增强尖灭区域检测 - 不再过滤非尖灭区域，返回所有区域
        """
        # 返回所有区域，只对检测到的尖灭区域添加尖灭信息
        all_areas = stratum_ranges.copy()
        
        for stratum_key, range_info in all_areas.items():
            if not range_info.get('pinchout'):
                # 检测潜在的尖灭区域
                points = range_info.get('points', [])
                if len(points) >= 3:
                    # 分析点分布，检测三角形模式
                    if self.detect_triangle_pattern(points):
                        drill_id = range_info.get('from_drill')
                        drill = drill_dict.get(drill_id)
                        if drill:
                            # 推断尖灭类型和点
                            pinchout_info = self.infer_pinchout_info(points, drill)
                            if pinchout_info:
                                range_info.update(pinchout_info)
        
        return all_areas
    
    def detect_triangle_pattern(self, points):
        """
        检测三角形模式
        """
        if len(points) < 3:
            return False
        
        # 计算点的分布特征
        x_coords = [p[0] for p in points if len(p) >= 2]
        y_coords = [p[1] for p in points if len(p) >= 2]
        
        if len(x_coords) < 3 or len(y_coords) < 3:
            return False
        
        # 检查所有x值是否相同
        if all(x == x_coords[0] for x in x_coords):
            # 所有x值相同，无法形成三角形（这是一条垂直线）
            logger.info("所有x值相同，无法形成三角形")
            return False
        
        # 判断是否形成三角形（有一个点明显偏离直线）
        try:
            from scipy import stats
            if len(x_coords) > 2:
                slope, intercept, r_value, p_value, std_err = stats.linregress(x_coords, y_coords)
                # 如果拟合度较差，可能是三角形
                return r_value ** 2 < 0.9  # R平方值小于0.9
        except ImportError:
            # 没有scipy时，使用简单的距离判断
            # 计算每个点到直线的平均距离
            x0, y0 = x_coords[0], y_coords[0]
            x1, y1 = x_coords[-1], y_coords[-1]
            
            # 计算直线方程：Ax + By + C = 0
            A = y1 - y0
            B = x0 - x1
            C = x1 * y0 - x0 * y1
            
            total_distance = 0
            for x, y in zip(x_coords, y_coords):
                distance = abs(A * x + B * y + C) / ((A ** 2 + B ** 2) ** 0.5)
                total_distance += distance
            
            avg_distance = total_distance / len(x_coords)
            # 如果平均距离大于1，可能是三角形
            return avg_distance > 1
        
        return False
    
    def infer_pinchout_info(self, points, drill):
        """
        推断尖灭信息
        """
        if len(points) < 3:
            return None
        
        # 分离钻孔点和其他点
        drill_x = drill['x']
        drill_points = [p for p in points if abs(p[0] - drill_x) < 0.5]
        other_points = [p for p in points if abs(p[0] - drill_x) >= 0.5]
        
        if len(drill_points) < 2 or not other_points:
            return None
        
        # 排序钻孔点（从上到下）
        drill_points.sort(key=lambda p: p[1], reverse=True)
        
        # 计算尖灭点
        if other_points:
            # 找到最远的点作为尖灭点
            max_distance = 0
            pinchout_point = other_points[0]
            for p in other_points:
                distance = abs(p[0] - drill_x)
                if distance > max_distance:
                    max_distance = distance
                    pinchout_point = p
            
            # 推断尖灭类型
            if pinchout_point[0] < drill_x:
                pinchout_type = 'left'
            else:
                pinchout_type = 'right'
            
            return {
                'pinchout': pinchout_type,
                'pinchout_point': pinchout_point
            }
        
        return None
    
    def simple_triangle_hatch(self, doc, model, points, hatch_params):
        """
        简单的三角形填充方法
        """
        try:
            import win32com.client
            import pythoncom
            
            # 创建临时多段线边界
            vertices = []
            for point in points:
                vertices.extend([point[0], point[1], 0.0])
            
            # 使用地层指定的填充图案，使用非关联填充避免Evaluate方法依赖
            pattern_name = hatch_params.get('pattern_name', 'ANSI31')
            scale = hatch_params.get('scale', 1.0)
            angle = hatch_params.get('angle', 0.0)
            hatch = model.AddHatch(0, pattern_name, False)
            hatch.Layer = "Geotech_TianChong"
            hatch.Color = 3  # 绿色
            hatch.PatternScale = scale
            hatch.PatternAngle = angle
            
            # 创建边界多段线
            polyline = model.AddPolyline(
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, vertices)
            )
            
            # 添加边界
            hatch.AppendOuterLoop([polyline])
            try:
                hatch.Evaluate()
            except AttributeError as e:
                logger.info(f"填充对象没有Evaluate方法，跳过评估: {e}")
            except Exception as e:
                logger.warning(f"评估填充失败: {e}，但继续执行")
            
            # 删除临时多段线
            polyline.Delete()
            
            return True
            
        except Exception as e:
            logger.warning(f"简单三角形填充失败: {e}")
            return False
    
    def backup_triangle_hatch(self, doc, model, points, hatch_params):
        """
        备用三角形填充方法
        """
        try:
            import win32com.client
            import pythoncom
            
            # 直接使用三角形的三个点创建填充，使用非关联填充避免Evaluate方法依赖
            pattern_name = hatch_params.get('pattern_name', 'ANSI31')
            scale = hatch_params.get('scale', 1.0)
            angle = hatch_params.get('angle', 0.0)
            hatch = model.AddHatch(0, pattern_name, False)
            hatch.Layer = "Geotech_TianChong"
            hatch.Color = 3  # 绿色
            hatch.PatternScale = scale
            hatch.PatternAngle = angle
            
            # 创建三个单独的点来形成三角形
            # 使用AddPoint创建三个点
            AcadPoint = model.AddPoint
            point1 = AcadPoint(win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [points[0][0], points[0][1], 0.0]))
            point2 = AcadPoint(win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [points[1][0], points[1][1], 0.0]))
            point3 = AcadPoint(win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [points[2][0], points[2][1], 0.0]))
            
            # 创建三角形边界
            line1 = model.AddLine(
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [points[0][0], points[0][1], 0.0]),
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [points[1][0], points[1][1], 0.0])
            )
            line2 = model.AddLine(
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [points[1][0], points[1][1], 0.0]),
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [points[2][0], points[2][1], 0.0])
            )
            line3 = model.AddLine(
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [points[2][0], points[2][1], 0.0]),
                win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [points[0][0], points[0][1], 0.0])
            )
            
            # 添加边界
            hatch.AppendOuterLoop([line1, line2, line3])
            try:
                hatch.Evaluate()
            except AttributeError as e:
                # 非关联填充可能不需要Evaluate方法，或者方法名称不同
                logger.info(f"填充对象没有Evaluate方法，跳过评估: {e}")
            except Exception as e:
                logger.warning(f"评估填充失败: {e}，但继续执行")
            
            # 删除临时点和线
            point1.Delete()
            point2.Delete()
            point3.Delete()
            line1.Delete()
            line2.Delete()
            line3.Delete()
            
            return True
            
        except Exception as e:
            logger.warning(f"备用三角形填充失败: {e}")
            return False
    
    def apply_hatch_to_triangle(self, doc, model, stratum_id, triangle_points, hatch_params):
        """
        专门为三角形区域应用填充
        """
        try:
            logger.info(f"开始填充三角形区域: {stratum_id}")
            
            # 确保边界点闭合
            if triangle_points[0] != triangle_points[-1]:
                triangle_points.append(triangle_points[0])
            
            # 使用更简单的填充方法
            success = self.simple_triangle_hatch(doc, model, triangle_points, hatch_params)
            if not success:
                # 备用方法：使用多段线边界
                success = self.backup_triangle_hatch(doc, model, triangle_points, hatch_params)
            
            return success
            
        except Exception as e:
            logger.error(f"填充三角形区域失败: {str(e)}")
            return False
    
    def improved_fill_strata_with_pinchout(self, doc, model, stratum_ranges, drill_dict, hatch_mapping):
        """
        改进的地层填充主函数 - 双向匹配和填充检查
        """
        logger.info("开始执行改进的地层填充")
        
        # 1. 防止重复填充
        unique_ranges = self.prevent_duplicate_filling(stratum_ranges)
        logger.info(f"去重后剩余 {len(unique_ranges)} 个地层范围")
        
        # 2. 增强尖灭区域检测，但保留所有区域，不进行过滤
        # 只对检测到的尖灭区域添加尖灭信息，不对非尖灭区域进行过滤
        enhanced_ranges = unique_ranges.copy()
        for stratum_key, range_info in enhanced_ranges.items():
            if not range_info.get('pinchout'):
                # 检测潜在的尖灭区域
                points = range_info.get('points', [])
                if len(points) >= 3:
                    # 分析点分布，检测三角形模式
                    if self.detect_triangle_pattern(points):
                        drill_id = range_info.get('from_drill')
                        drill = drill_dict.get(drill_id)
                        if drill:
                            # 推断尖灭类型和点
                            pinchout_info = self.infer_pinchout_info(points, drill)
                            if pinchout_info:
                                range_info.update(pinchout_info)
        logger.info(f"增强检测后剩余 {len(enhanced_ranges)} 个地层范围（保留所有区域）")
        
        # 3. 实现双向匹配和填充检查逻辑
        return self.bidirectional_fill_strata(doc, model, enhanced_ranges, drill_dict, hatch_mapping)
    
    def bidirectional_fill_strata(self, doc, model, stratum_ranges, drill_dict, hatch_mapping):
        """
        双向地层填充：左侧和右侧钻孔同时从顶层到底部搜寻匹配
        对每个钻孔左侧和右侧地层是否已填充进行标记
        匹配到孔底后，从地表向下检查是否每一层都进行了填充
        改进的填充逻辑，确保所有区域都被填充，同时避免重复填充
        """
        logger.info("开始执行双向地层填充")
        
        # 按钻孔X坐标排序，获取钻孔序列
        sorted_drills = sorted(drill_dict.items(), key=lambda x: x[1]['x'])
        if len(sorted_drills) < 2:
            logger.warning("钻孔数量不足，无法进行双向匹配")
            return False
        
        # 初始化填充状态标记
        filled_strata = set()  # 已填充的地层范围键集合
        unfilled_reasons = {}  # 未填充原因记录
        drill_fill_status = {}
        
        # 为每个钻孔初始化填充状态
        for drill_id, drill in drill_dict.items():
            drill_fill_status[drill_id] = {
                'filled_strata': [],  # 已填充的地层，按从上到下顺序
                'left_filled': False,  # 左侧是否已填充
                'right_filled': False, # 右侧是否已填充
                'from_top': False,    # 是否已从顶层开始匹配
                'to_bottom': False,    # 是否已匹配到孔底
                'unfilled_areas': []   # 未填充区域列表
            }
        
        # 按地层顶部高度排序（从上到下）
        def get_top_height(range_info):
            points = range_info.get('points', [])
            if not points:
                return 0
            # 找到最高点
            return max(p[1] for p in points)
        
        # 1. 移除优先处理三角形填充的调用，避免将所有区域划分为三角形填充
        # 只在需要时处理尖灭和缺层区域，确保正常区域使用四边形填充
        logger.info("跳过优先三角形填充，按实际地层形状填充")
        
        # 3. 识别和处理透镜体
        logger.info("识别和处理透镜体")
        lens_patterns = self.identify_lens_patterns(stratum_ranges)
        lens_processed_keys = set()
        
        for lens in lens_patterns:
            if self.handle_lens_filling(doc, model, lens, drill_dict, hatch_mapping):
                # 标记透镜体相关地层为已填充
                for segment in lens['segments']:
                    segment_key = f"{segment.get('stratum_id')}-{segment.get('from_drill')}"
                    lens_processed_keys.add(segment_key)
        
        # 4. 同时从顶层到底部进行双向匹配和填充
        logger.info("开始从顶层到底部进行双向匹配")
        
        # 收集所有地层范围，并按从左到右、从上到下排序
        all_strata = []
        for stratum_key, range_info in stratum_ranges.items():
            all_strata.append((stratum_key, range_info))
        
        # 按地层顶部高度排序（从上到下）
        all_strata.sort(key=lambda x: get_top_height(x[1]), reverse=True)
        
        # 从顶层到底部依次填充
        for stratum_key, range_info in all_strata:
            # 跳过已处理的透镜体
            segment_key = f"{range_info.get('stratum_id')}-{range_info.get('from_drill')}"
            if segment_key in lens_processed_keys:
                filled_strata.add(stratum_key)
                continue
            
            if stratum_key in filled_strata:
                continue
            
            try:
                # 获取填充参数
                hatch_params = self.get_hatch_params_for_stratum(range_info.get('stratum_id'), hatch_mapping)
                
                # 检查是否为尖灭区域，尖灭区域也需要填充
                is_pinchout = range_info.get('pinchout')
                if is_pinchout:
                    logger.info(f"处理尖灭区域: {stratum_key}")
                
                # 普通地层填充
                points = range_info.get('points', [])
                if len(points) >= 3:
                    # 确保边界闭合
                    if points[0] != points[-1]:
                        points.append(points[0])
                    
                    # 验证边界有效性
                    if self.validate_boundary_points(points):
                        # 应用填充
                        success = self.apply_hatch_to_stratum(doc, model, range_info.get('stratum_id'), points, hatch_params)
                        if success:
                            filled_strata.add(stratum_key)
                            # 更新钻孔填充状态
                            from_drill = range_info.get('from_drill')
                            if from_drill and from_drill in drill_fill_status:
                                drill_fill_status[from_drill]['filled_strata'].append(stratum_key)
                        else:
                            # 记录填充失败原因
                            unfilled_reasons[stratum_key] = {
                                'reason': '填充操作失败',
                                'stratum_id': range_info.get('stratum_id'),
                                'from_drill': range_info.get('from_drill'),
                                'points_count': len(range_info.get('points', [])),
                                'top_height': get_top_height(range_info)
                            }
                    else:
                        # 记录边界验证失败原因
                        unfilled_reasons[stratum_key] = {
                            'reason': '边界验证失败',
                            'stratum_id': range_info.get('stratum_id'),
                            'from_drill': range_info.get('from_drill'),
                            'points_count': len(range_info.get('points', [])),
                            'top_height': get_top_height(range_info)
                        }
                else:
                    # 记录点数量不足原因
                    unfilled_reasons[stratum_key] = {
                        'reason': f'点数量不足 ({len(points)} < 3)',
                        'stratum_id': range_info.get('stratum_id'),
                        'from_drill': range_info.get('from_drill'),
                        'points_count': len(range_info.get('points', [])),
                        'top_height': get_top_height(range_info)
                    }
                
            except Exception as e:
                logger.error(f"填充地层 {stratum_key} 失败: {str(e)}")
                continue
        
        # 5. 标记是否已匹配到孔底
        logger.info("标记钻孔匹配状态")
        for drill_id, status in drill_fill_status.items():
            if status['filled_strata']:
                status['from_top'] = True
                # 简单判断：如果有多个地层已填充，认为已匹配到孔底
                if len(status['filled_strata']) > 1:
                    status['to_bottom'] = True
        
        # 6. 从地表向下检查是否每一层都进行了填充
        logger.info("从地表向下检查填充完整性")
        
        # 收集所有地层，并按从上到下排序
        all_strata_by_height = sorted(
            stratum_ranges.items(), 
            key=lambda x: get_top_height(x[1]), 
            reverse=True
        )
        
        # 检查每一层是否已填充
        for stratum_key, range_info in all_strata_by_height:
            if stratum_key not in filled_strata:
                logger.warning(f"发现未填充层: {stratum_key}")
                # 重新尝试填充
                try:
                    hatch_params = self.get_hatch_params_for_stratum(range_info.get('stratum_id'), hatch_mapping)
                    points = range_info.get('points', [])
                    if len(points) >= 3:
                        if points[0] != points[-1]:
                            points.append(points[0])
                        
                        # 降低边界验证要求，确保更多区域能被填充
                        try:
                            # 先尝试正常验证
                            if self.validate_boundary_points(points):
                                success = self.apply_hatch_to_stratum(doc, model, range_info.get('stratum_id'), points, hatch_params)
                                if success:
                                    filled_strata.add(stratum_key)
                                    logger.info(f"重新填充成功: {stratum_key}")
                        except Exception as e:
                            # 验证失败，尝试直接填充
                            logger.warning(f"边界验证失败，尝试直接填充: {stratum_key}")
                            success = self.apply_hatch_to_stratum(doc, model, range_info.get('stratum_id'), points, hatch_params)
                            if success:
                                filled_strata.add(stratum_key)
                                logger.info(f"直接填充成功: {stratum_key}")
                except Exception as e:
                    logger.error(f"重新填充地层 {stratum_key} 失败: {str(e)}")
        
        # 7. 最终检查：确保所有地层范围都被处理
        logger.info("执行最终填充检查")
        final_check_count = 0
        
        for stratum_key, range_info in stratum_ranges.items():
            if stratum_key not in filled_strata:
                logger.warning(f"最终检查发现未填充层: {stratum_key}")
                final_check_count += 1
                # 尝试使用更简单的填充方法
                try:
                    hatch_params = self.get_hatch_params_for_stratum(range_info.get('stratum_id'), hatch_mapping)
                    points = range_info.get('points', [])
                    if len(points) >= 3:
                        # 确保边界闭合
                        if points[0] != points[-1]:
                            points.append(points[0])
                        
                        # 直接应用填充，不进行严格验证
                        success = self.apply_hatch_to_stratum(doc, model, range_info.get('stratum_id'), points, hatch_params)
                        if success:
                            filled_strata.add(stratum_key)
                            logger.info(f"最终填充成功: {stratum_key}")
                except Exception as e:
                    logger.error(f"最终填充地层 {stratum_key} 失败: {str(e)}")
        
        if final_check_count > 0:
            logger.warning(f"最终检查发现 {final_check_count} 个未填充层")
        
        # 生成未填充区域报告
        logger.info(f"\n=== 地层填充完成报告 ===")
        logger.info(f"成功填充: {len(filled_strata)} 个地层区域")
        logger.info(f"未填充: {len(unfilled_reasons)} 个地层区域")
        
        if unfilled_reasons:
            logger.info("\n未填充区域详情:")
            for stratum_key, reason_info in unfilled_reasons.items():
                logger.info(f"- 地层: {stratum_key}")
                logger.info(f"  地层ID: {reason_info['stratum_id']}")
                logger.info(f"  来源钻孔: {reason_info['from_drill']}")
                logger.info(f"  未填充原因: {reason_info['reason']}")
                logger.info(f"  点数量: {reason_info['points_count']}")
                logger.info(f"  顶部高度: {reason_info['top_height']}")
        
        # 钻孔填充状态报告
        logger.info("\n=== 钻孔填充状态报告 ===")
        for drill_id, status in drill_fill_status.items():
            drill = drill_dict.get(drill_id)
            drill_code = drill.get('code') if drill else drill_id
            logger.info(f"- 钻孔: {drill_code}")
            logger.info(f"  已填充地层数量: {len(status['filled_strata'])}")
            logger.info(f"  从顶层开始匹配: {'是' if status['from_top'] else '否'}")
            logger.info(f"  匹配到孔底: {'是' if status['to_bottom'] else '否'}")
            if status['filled_strata']:
                logger.info(f"  已填充地层: {', '.join(status['filled_strata'])}")
        
        logger.info("\n双向地层填充执行完成")
        logger.info("====================")
        return len(filled_strata) > 0
    
    def fix_missing_stratum_triangles(self, doc, model, stratum_ranges, drill_dict, hatch_mapping):
        """
        修复缺层导致的三角形区域填充
        处理左侧钻孔缺层与右侧钻孔形成的三角形区域
        处理右侧钻孔缺层与左侧钻孔形成的三角形区域
        """
        logger.info("开始修复缺层导致的三角形区域填充")
        
        # 1. 按地层ID分组
        strata_by_id = {}
        for stratum_key, range_info in stratum_ranges.items():
            stratum_id = range_info.get('stratum_id')
            if stratum_id not in strata_by_id:
                strata_by_id[stratum_id] = []
            strata_by_id[stratum_id].append(range_info)
        
        # 2. 对每个地层，检查是否存在缺层情况
        for stratum_id, strata in strata_by_id.items():
            if len(strata) < 2:
                continue
            
            # 按钻孔X坐标排序
            strata.sort(key=lambda x: drill_dict.get(x.get('from_drill', '')).get('x', 0))
            
            # 检查相邻钻孔之间是否存在缺层
            for i in range(len(strata) - 1):
                left_range = strata[i]
                right_range = strata[i + 1]
                
                left_drill_id = left_range.get('from_drill')
                right_drill_id = right_range.get('from_drill')
                
                # 检查两个范围是否属于相邻钻孔
                left_drill = drill_dict.get(left_drill_id)
                right_drill = drill_dict.get(right_drill_id)
                
                if not left_drill or not right_drill:
                    continue
                
                # 检查是否存在缺层情况（通过比较点的数量和分布）
                left_points = left_range.get('points', [])
                right_points = right_range.get('points', [])
                
                # 构建缺层三角形区域
                self.build_missing_stratum_triangle(doc, model, left_range, right_range, left_points, right_points, 
                                                 left_drill, right_drill, stratum_id, hatch_mapping)
        
        logger.info("完成修复缺层导致的三角形区域填充")
    
    def build_missing_stratum_triangle(self, doc, model, left_range, right_range, left_points, right_points, 
                                     left_drill, right_drill, stratum_id, hatch_mapping):
        """
        构建缺层三角形区域
        处理左侧钻孔地层在右侧缺失和右侧钻孔地层在左侧缺失的情况，缺失层厚度视为0
        三角形的三个顶点为：
        - 当左侧钻孔缺层，右侧钻孔不缺层时：
          1. 右侧钻孔该层的层顶
          2. 右侧钻孔该层的层底
          3. 左侧钻孔中与该层名称相同的地层的上一层或下一层与左侧钻孔的交汇处
        - 当右侧钻孔缺层，左侧钻孔不缺层时，逻辑类似
        
        特别处理楔形（三角形）缺失区：当一个钻孔完全缺失某层，而另一钻孔有该层时
        例如：ZK1有A→B→C，ZK2有A→C，B层在ZK2缺失，形成楔形缺失区
        """
        logger.info(f"开始构建缺层三角形区域: stratum_id={stratum_id}")
        
        # 分离左右边界点
        left_boundary = []
        right_boundary = []
        
        for p in left_points:
            if abs(p[0] - left_drill['x']) < 0.5:
                left_boundary.append(p)
        
        for p in right_points:
            if abs(p[0] - right_drill['x']) < 0.5:
                right_boundary.append(p)
        
        if not left_boundary or not right_boundary:
            logger.warning("左边界或右边界为空，无法构建三角形")
            return
        
        # 排序边界点（从上到下）
        left_boundary.sort(key=lambda p: p[1], reverse=True)
        right_boundary.sort(key=lambda p: p[1], reverse=True)
        
        # 构建三角形边界
        triangle_points = []
        
        # 解析地层信息（不再需要，因为直接使用stratum_id获取填充参数）
        # stratum_name = stratum_id.split('-')[1] if '-' in stratum_id else stratum_id
        
        # 收集所有可用点
        all_left_points = left_points + left_boundary
        all_right_points = right_points + right_boundary
        
        # 情况1：左侧钻孔完全缺失该层，右侧钻孔有该层（楔形缺失区）
        if len(left_boundary) < 2 and len(right_boundary) >= 2:
            logger.info(f"处理左侧完全缺层情况: 地层ID={stratum_id}")
            
            # 右钻孔有完整地层，使用其顶部和底部点
            right_top = right_boundary[0]
            right_bottom = right_boundary[-1]
            
            logger.info(f"右侧钻孔层顶={right_top}, 层底={right_bottom}")
            
            # 寻找左侧钻孔中与该层相邻的层的实际交汇点
            # 1. 先查找所有左侧点中最接近右侧层顶和层底的点
            left_top_match = min(all_left_points, key=lambda p: abs(p[1] - right_top[1]))
            left_bottom_match = min(all_left_points, key=lambda p: abs(p[1] - right_bottom[1]))
            
            logger.info(f"左侧匹配点 - 顶={left_top_match}, 底={left_bottom_match}")
            
            # 2. 构建三角形，使用左侧钻孔位置和上一层底
            # 左侧钻孔缺层 → 右侧钻孔该层左尖灭
            # 尖灭点位于左侧钻孔的上一层底层底与左侧钻孔线处
            left_drill_x = left_drill['x']
            
            # 寻找左侧钻孔中实际的上一层底：
            # 1. 左边界点按高程降序排列（从上到下）
            # 2. 找到所有位于右侧层顶上方的点
            # 3. 取其中最接近右侧层顶的点作为上一层底
            # 4. 如果没有点在上方，使用最接近的点
            upper_candidates = [p for p in left_boundary if p[1] <= right_top[1]]
            if upper_candidates:
                # 找到最接近右侧层顶的点
                upper_layer_bottom = min(upper_candidates, key=lambda p: abs(p[1] - right_top[1]))
            else:
                # 如果没有点在上方，使用最接近的点
                upper_layer_bottom = min(left_boundary, key=lambda p: abs(p[1] - right_top[1]))
            
            # 构建左尖灭三角形：右侧层顶 → 右侧层底 → 左侧钻孔上一层底 → 右侧层顶
            triangle_points = [right_top, right_bottom, (left_drill_x, upper_layer_bottom[1]), right_top]
            logger.info(f"构建右侧钻孔左尖灭三角形: 右侧层顶={right_top}, 右侧层底={right_bottom}, 左侧钻孔上一层底={upper_layer_bottom}")
        
        # 情况2：右侧钻孔完全缺失该层，左侧钻孔有该层（楔形缺失区）
        elif len(right_boundary) < 2 and len(left_boundary) >= 2:
            logger.info(f"处理右侧完全缺层情况: 地层ID={stratum_id}")
            
            # 左钻孔有完整地层，使用其顶部和底部点
            left_top = left_boundary[0]
            left_bottom = left_boundary[-1]
            
            logger.info(f"左侧钻孔层顶={left_top}, 层底={left_bottom}")
            
            # 寻找右侧钻孔中与该层相邻的层的实际交汇点
            # 1. 先查找所有右侧点中最接近左侧层顶和层底的点
            right_top_match = min(all_right_points, key=lambda p: abs(p[1] - left_top[1]))
            right_bottom_match = min(all_right_points, key=lambda p: abs(p[1] - left_bottom[1]))
            
            logger.info(f"右侧匹配点 - 顶={right_top_match}, 底={right_bottom_match}")
            
            # 2. 构建三角形，使用右侧钻孔位置和上一层底
            # 右侧钻孔缺层 → 左侧钻孔该层右尖灭
            # 尖灭点位于右侧钻孔的上一层底层底与右侧钻孔线处
            right_drill_x = right_drill['x']
            
            # 寻找右侧钻孔中实际的上一层底：
            # 1. 右边界点按高程降序排列（从上到下）
            # 2. 找到所有位于左侧层顶上方的点
            # 3. 取其中最接近左侧层顶的点作为上一层底
            # 4. 如果没有点在上方，使用最接近的点
            upper_candidates = [p for p in right_boundary if p[1] <= left_top[1]]
            if upper_candidates:
                # 找到最接近左侧层顶的点
                upper_layer_bottom = min(upper_candidates, key=lambda p: abs(p[1] - left_top[1]))
            else:
                # 如果没有点在上方，使用最接近的点
                upper_layer_bottom = min(right_boundary, key=lambda p: abs(p[1] - left_top[1]))
            
            logger.info(f"右侧钻孔位置={right_drill_x}, 上一层底={upper_layer_bottom}")
            
            # 构建右尖灭三角形：左侧层顶 → 左侧层底 → 右侧钻孔上一层底 → 左侧层顶
            triangle_points = [left_top, left_bottom, (right_drill_x, upper_layer_bottom[1]), left_top]
            logger.info(f"构建左侧钻孔右尖灭三角形: 左侧层顶={left_top}, 左侧层底={left_bottom}, 右侧钻孔上一层底={upper_layer_bottom}")
        
        # 情况3：两侧都有部分地层，但存在缺层
        elif len(left_boundary) > 0 and len(right_boundary) > 0:
            logger.info(f"处理两侧部分缺层情况: 地层ID={stratum_id}")
            
            if len(left_boundary) == 2 and len(right_boundary) == 1:
                # 左侧完整，右侧只有一个点
                left_top, left_bottom = left_boundary
                right_point = right_boundary[0]
                
                # 寻找右侧的其他点
                right_other_points = [p for p in right_points if abs(p[0] - right_drill['x']) >= 0.5]
                if right_other_points:
                    right_second_point = right_other_points[0]
                    triangle_points = [left_top, right_point, right_second_point, left_top]
                    logger.info(f"构建两侧部分缺层三角形1: {triangle_points}")
            
            elif len(right_boundary) == 2 and len(left_boundary) == 1:
                # 右侧完整，左侧只有一个点
                right_top, right_bottom = right_boundary
                left_point = left_boundary[0]
                
                # 寻找左侧的其他点
                left_other_points = [p for p in left_points if abs(p[0] - left_drill['x']) >= 0.5]
                if left_other_points:
                    left_second_point = left_other_points[0]
                    triangle_points = [right_top, left_point, left_second_point, right_top]
                    logger.info(f"构建两侧部分缺层三角形2: {triangle_points}")
            
            else:
                # 其他部分缺层情况，尝试构建三角形
                logger.info(f"尝试构建通用三角形: 左边界点={len(left_boundary)}, 右边界点={len(right_boundary)}")
                
                # 找到最高点和最低点
                all_points = all_left_points + all_right_points
                top_point = max(all_points, key=lambda p: p[1])
                bottom_point = min(all_points, key=lambda p: p[1])
                
                # 找到中间点
                middle_point = None
                if len(all_points) >= 3:
                    # 计算中间Y坐标
                    middle_y = (top_point[1] + bottom_point[1]) / 2
                    # 找到最接近中间Y坐标的点
                    middle_point = min(all_points, key=lambda p: abs(p[1] - middle_y))
                
                if middle_point:
                    triangle_points = [top_point, bottom_point, middle_point, top_point]
                    logger.info(f"构建通用三角形: 顶={top_point}, 底={bottom_point}, 中={middle_point}")
        
        # 情况4：使用所有点构建三角形（兜底方案）
        if not triangle_points and len(all_left_points + all_right_points) >= 3:
            logger.info(f"使用所有点构建三角形: 地层ID={stratum_id}")
            all_points = all_left_points + all_right_points
            
            if len(all_points) >= 3:
                # 找到最高点、最低点和最中间的点
                top_point = max(all_points, key=lambda p: p[1])
                bottom_point = min(all_points, key=lambda p: p[1])
                
                # 计算水平方向的中间位置
                min_x = min(p[0] for p in all_points)
                max_x = max(p[0] for p in all_points)
                mid_x = (min_x + max_x) / 2
                
                # 找到水平中间位置附近的点
                mid_point = min(all_points, key=lambda p: abs(p[0] - mid_x))
                
                triangle_points = [top_point, bottom_point, mid_point, top_point]
                logger.info(f"构建兜底三角形: 顶={top_point}, 底={bottom_point}, 中间={mid_point}")
        
        # 确保三角形点数量正确
        if triangle_points and len(triangle_points) < 4:
            logger.warning(f"三角形点数量不足，添加闭合点: {triangle_points}")
            if triangle_points[0] != triangle_points[-1]:
                triangle_points.append(triangle_points[0])
        
        # 填充三角形区域
        if triangle_points and len(triangle_points) >= 4:
            logger.info(f"准备填充三角形区域: {triangle_points}")
            
            # 确保边界闭合
            if triangle_points[0] != triangle_points[-1]:
                triangle_points.append(triangle_points[0])
            
            # 直接填充，不进行严格验证（对于楔形缺失区，三角形可能不规则）
            try:
                # 获取填充参数
                hatch_params = self.get_hatch_params_for_stratum(stratum_id, hatch_mapping)
                # 应用填充
                success = self.apply_hatch_to_stratum(doc, model, stratum_id, triangle_points, hatch_params)
                if success:
                    logger.info(f"成功填充楔形缺失区三角形: {stratum_id}")
                else:
                    logger.warning(f"填充楔形缺失区三角形失败: {stratum_id}")
                    
                    # 尝试使用简单三角形填充方法
                    logger.info("尝试使用简单三角形填充方法")
                    success = self.simple_triangle_hatch(doc, model, triangle_points, hatch_params)
                    if success:
                        logger.info(f"使用简单方法成功填充楔形缺失区: {stratum_id}")
                    else:
                        logger.warning(f"所有方法填充楔形缺失区都失败: {stratum_id}")
            except Exception as e:
                logger.error(f"填充三角形区域异常: {e}")
                
                # 尝试使用备用填充方法
                try:
                    logger.info("尝试使用备用填充方法")
                    hatch_params = self.get_hatch_params_for_stratum(stratum_id, hatch_mapping)
                    success = self.simple_triangle_hatch(doc, model, triangle_points, hatch_params)
                    if success:
                        logger.info(f"备用方法成功填充楔形缺失区: {stratum_id}")
                except Exception as e2:
                    logger.error(f"备用填充方法也失败: {e2}")
        else:
            logger.warning(f"无法构建有效的三角形: 左侧边界点数量={len(left_boundary)}, 右侧边界点数量={len(right_boundary)}")
            
            # 最后尝试：直接使用所有点进行填充
            logger.info(f"最后尝试直接填充: 左侧点={len(all_left_points)}, 右侧点={len(all_right_points)}")
            all_points = all_left_points + all_right_points
            if len(all_points) >= 3:
                # 确保边界闭合
                if all_points[0] != all_points[-1]:
                    all_points.append(all_points[0])
                
                try:
                    # 获取填充参数
                    hatch_params = self.get_hatch_params_for_stratum(stratum_id, hatch_mapping)
                    # 应用填充
                    success = self.apply_hatch_to_stratum(doc, model, stratum_id, all_points, hatch_params)
                    if success:
                        logger.info(f"成功直接填充缺层区域: {stratum_id}")
                    else:
                        logger.warning(f"直接填充缺层区域失败: {stratum_id}")
                except Exception as e:
                    logger.error(f"直接填充异常: {e}")
    
    def get_hatch_params_for_stratum(self, stratum_id, hatch_mapping): 
         """ 
         获取地层填充参数 
         """ 
         # 直接使用stratum_id查找
         if stratum_id in hatch_mapping: 
             return hatch_mapping[stratum_id] 
         
         # 如果直接查找失败，尝试从stratum_id中提取layer_name
         try:
             # 处理格式1：地层名称-层编号，例如 "粉质粘土-1"
             if '-' in stratum_id:
                 parts = stratum_id.split('-')
                 if len(parts) >= 2:
                     # 提取层编号（第二部分）
                     layer_name = parts[1].strip()
                     if layer_name in hatch_mapping:
                         return hatch_mapping[layer_name]
                     
                     # 尝试使用地层名称（第一部分）查找
                     stratum_name = parts[0].strip()
                     if stratum_name in hatch_mapping:
                         return hatch_mapping[stratum_name]
             
             # 处理格式2：地层名称_层编号_深度，例如 "粉质粘土_1_10.50"
             elif '_' in stratum_id:
                 parts = stratum_id.split('_')
                 if len(parts) >= 3:
                     # 提取层编号（中间部分）
                     layer_name = parts[1]
                     if layer_name in hatch_mapping:
                         return hatch_mapping[layer_name]
                     
                     # 尝试使用地层名称（第一部分）查找
                     stratum_name = parts[0]
                     if stratum_name in hatch_mapping:
                         return hatch_mapping[stratum_name]
         except Exception as e:
             logger.warning(f"解析stratum_id失败: {str(e)}")
         
         # 默认填充参数 
         return { 
             "pattern_file": "", 
             "scale": 1.0, 
             "angle": 0.0 
         }
    
    def apply_hatch_to_stratum(self, doc, model, stratum_name, boundary_points, hatch_params, inner_boundaries=None):
        """
        为地层闭合区域应用花纹填充
        
        Args:
            doc: AutoCAD文档对象
            model: AutoCAD模型空间对象
            stratum_name: 地层名称
            boundary_points: 闭合区域的边界点列表
            hatch_params: 填充参数
            inner_boundaries: 内部边界点列表，用于定义填充区域内的孤岛（可选）
            
        Returns:
            bool: 是否填充成功
        """
        import win32com.client
        import pythoncom
        import traceback
        
        logger.info(f"=== 开始执行apply_hatch_to_stratum函数 ===")
        logger.info(f"地层名称: {stratum_name}")
        logger.info(f"边界点数量: {len(boundary_points)}")
        logger.info(f"内部边界数量: {len(inner_boundaries) if inner_boundaries else 0}")
        logger.info(f"填充参数: {hatch_params}")
        
        try:
            # 确保边界点是闭合的
            if boundary_points[0] != boundary_points[-1]:
                logger.warning(f"边界点不是闭合的，自动添加闭合点")
                boundary_points.append(boundary_points[0])
                logger.info(f"闭合后边界点数量: {len(boundary_points)}")
            
            # 根据hatch_params设置填充参数
            pattern_name = "ANSI31"  # 默认使用ANSI31图案，避免使用SOLID
            scale = hatch_params.get('scale', 1.0)
            angle = hatch_params.get('angle', 0.0)
            pattern_file = hatch_params.get('pattern_file')
            
            # 检查是否为耕土（topsoil）
            is_topsoil = False
            if stratum_name and ('耕土' in stratum_name or '耕' in stratum_name):
                is_topsoil = True
                logger.info(f"检测到耕土，使用特殊处理")
            
            # 优先使用hatch_params中的pattern_name和pattern_file
            if pattern_file and 'pattern_name' in hatch_params:
                pattern_name = hatch_params['pattern_name']
                logger.info(f"使用自定义图案填充: {pattern_name} (来自文件: {pattern_file})")
            elif is_topsoil:
                # 对于耕土，使用ANSI31图案
                pattern_name = "ANSI31"
                logger.info(f"对耕土使用ANSI31填充")
            else:
                # 对于非耕土且没有提供自定义填充的情况，使用不同的ANSI图案
                # 根据地层名称或ID生成唯一的图案，避免使用SOLID
                # 使用不同的ANSI图案以区分不同地层
                pattern_list = ["ANSI31", "ANSI32", "ANSI33", "ANSI34", "ANSI35", "ANSI36", "ANSI37", "ANSI38"]
                # 根据地层名称的哈希值选择图案，确保相同地层使用相同图案
                pattern_index = hash(stratum_name) % len(pattern_list)
                pattern_name = pattern_list[pattern_index]
                logger.info(f"使用唯一图案填充: {pattern_name}（非耕土，非SOLID）")
            
            # 创建多段线作为填充边界
            temporary_polylines = []
            
            # 转换外部边界点为VT_ARRAY | VT_R8类型
            outer_vertices = []
            for pt in boundary_points:
                outer_vertices.extend([pt[0], pt[1], 0.0])
            
            logger.info(f"外部边界顶点: {outer_vertices}")
            
            outer_polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, outer_vertices)
            outer_polyline = model.AddPolyline(outer_polyline_vertices)
            outer_polyline.Layer = "Geotech_Temporary"  # 将临时多段线放入临时图层
            outer_polyline.Color = 7  # 白色
            outer_polyline.Linetype = "CONTINUOUS"  # 实线
            temporary_polylines.append(outer_polyline)
            logger.info(f"创建外部边界多段线成功")
            
            # 创建内部边界多段线列表
            inner_polylines = []
            if inner_boundaries:
                logger.info(f"处理{len(inner_boundaries)}个内部边界")
                for inner_points in inner_boundaries:
                    # 确保内部边界点是闭合的
                    if inner_points[0] != inner_points[-1]:
                        inner_points.append(inner_points[0])
                    
                    inner_vertices = []
                    for pt in inner_points:
                        inner_vertices.extend([pt[0], pt[1], 0.0])
                    
                    inner_polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, inner_vertices)
                    inner_polyline = model.AddPolyline(inner_polyline_vertices)
                    inner_polyline.Layer = "Geotech_Temporary"  # 将临时多段线放入临时图层
                    inner_polyline.Color = 7  # 白色
                    inner_polyline.Linetype = "CONTINUOUS"  # 实线
                    inner_polylines.append(inner_polyline)
                    temporary_polylines.append(inner_polyline)
            
            # 使用最可靠的填充方式：非关联填充，Normal模式
            hatch_success = False
            hatch_type = 0  # Normal模式
            hatch_layer = "Geotech_TianChong"  # 使用基础填充图层
            
            logger.info(f"准备创建填充，填充类型: {hatch_type}，图案名称: {pattern_name}，图层: {hatch_layer}")
            
            # 创建填充对象
            hatch = model.AddHatch(hatch_type, pattern_name, False)  # 非关联填充，最可靠
            logger.info(f"创建填充对象成功")
            
            # 设置填充属性
            hatch.Layer = hatch_layer
            logger.info(f"设置填充图层成功: {hatch_layer}")
            
            # 显式设置填充颜色，确保可见
            hatch.Color = 3  # 使用绿色，确保可见
            logger.info(f"设置填充颜色成功: 绿色")
            
            hatch.PatternScale = scale
            logger.info(f"设置填充比例成功: {scale}")
            
            hatch.PatternAngle = angle
            logger.info(f"设置填充角度成功: {angle}")
            
            # 添加外部边界 - AppendOuterLoop需要接收对象数组
            logger.info(f"准备添加外部边界")
            try:
                # 将单个多段线转换为对象数组
                outer_loop = [outer_polyline]
                hatch.AppendOuterLoop(outer_loop)
                logger.info(f"添加外部边界成功")
            except Exception as e:
                logger.error(f"添加外部边界失败: {str(e)}")
                # 尝试另一种方式：将多段线转换为VT_ARRAY类型
                import pythoncom
                import win32com.client
                try:
                    outer_loop_array = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_DISPATCH, [outer_polyline])
                    hatch.AppendOuterLoop(outer_loop_array)
                    logger.info(f"使用VT_ARRAY方式添加外部边界成功")
                except Exception as e2:
                    logger.error(f"使用VT_ARRAY方式添加外部边界也失败: {str(e2)}")
                    raise
            
            # 添加内部边界（如果有）
            if inner_polylines:
                logger.info(f"准备添加{len(inner_polylines)}个内部边界")
                for inner_polyline in inner_polylines:
                    try:
                        # 将单个内部多段线转换为对象数组
                        inner_loop = [inner_polyline]
                        hatch.AppendInnerLoop(inner_loop)
                        logger.info(f"添加内部边界成功")
                    except Exception as e:
                        logger.error(f"添加内部边界失败: {str(e)}")
                        # 尝试另一种方式
                        try:
                            import pythoncom
                            import win32com.client
                            inner_loop_array = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_DISPATCH, [inner_polyline])
                            hatch.AppendInnerLoop(inner_loop_array)
                            logger.info(f"使用VT_ARRAY方式添加内部边界成功")
                        except Exception as e2:
                            logger.error(f"使用VT_ARRAY方式添加内部边界也失败: {str(e2)}")
                            raise
            
            # 评估填充，生成可见的填充图案
            logger.info(f"准备评估填充")
            try:
                hatch.Evaluate()
                logger.info(f"评估填充成功")
            except AttributeError as e:
                # 非关联填充可能不需要Evaluate方法，或者方法名称不同
                logger.info(f"填充对象没有Evaluate方法，跳过评估: {e}")
            except Exception as e:
                logger.warning(f"评估填充失败: {e}，但继续执行")
            
            # 检查填充是否可见
            hatch_visible = False
            try:
                hatch_visible = hatch.Visible
                logger.info(f"填充可见性: {hatch_visible}")
            except Exception as e:
                logger.warning(f"无法获取填充可见性: {str(e)}")
                # 即使无法获取可见性，也尝试继续，因为在某些情况下可能无法获取该属性
            
            # 额外的填充结果验证
            try:
                # 检查填充是否包含有效区域
                hatch_area = hatch.Area
                logger.info(f"填充区域大小: {hatch_area}")
                if hatch_area <= 0:
                    logger.warning(f"填充区域面积为0或负数，填充可能无效")
                    hatch_success = False
                else:
                    hatch_success = True
            except Exception as e:
                logger.warning(f"无法获取填充区域大小: {str(e)}")
                # 无法获取面积时，使用可见性作为判断依据
                hatch_success = hatch_visible
            
            if hatch_success:
                logger.info(f"成功为地层[{stratum_name}]创建填充图案")
                
                # 绘制地层编号和名称
                try:
                    # 计算地层区域的中心位置
                    if boundary_points:
                        # 计算所有点的平均x和y坐标
                        avg_x = sum(point[0] for point in boundary_points) / len(boundary_points)
                        avg_y = sum(point[1] for point in boundary_points) / len(boundary_points)
                        
                        # 绘制地层编号和名称
                        # 分解地层名称为编号和名称（格式：名称-编号，如：粉质粘土-②）
                        if '-' in stratum_name:
                            stratum_info = stratum_name.split('-')
                            if len(stratum_info) >= 2:
                                # 提取地层名称和编号
                                name_part = stratum_info[0]
                                code_part = '-'.join(stratum_info[1:])
                                
                                # 不再绘制地层编号和名称，只在相邻钻孔中间绘制
                                logger.info(f"跳过绘制地层编号和名称: {stratum_name}")
                        else:
                            # 不再绘制地层名称，只在相邻钻孔中间绘制
                            logger.info(f"跳过绘制地层名称: {stratum_name}")
                except Exception as text_e:
                    logger.error(f"绘制地层编号和名称失败: {str(text_e)}")
                    import traceback
                    logger.error(f"错误堆栈: {traceback.format_exc()}")
            else:
                logger.warning(f"地层[{stratum_name}]填充可能无效，可见性: {hatch_visible}")
            
            # 删除所有临时多段线
            try:
                for temp_polyline in temporary_polylines:
                    temp_polyline.Delete()
                logger.info(f"删除临时多段线成功")
            except Exception as del_e:
                logger.warning(f"删除临时多段线失败：{str(del_e)}")
                # 不影响填充结果，继续执行
            
            logger.info(f"=== apply_hatch_to_stratum函数执行完成 ===")
            return hatch_success
        except Exception as e:
            logger.error(f"=== apply_hatch_to_stratum函数执行失败 ===")
            logger.error(f"地层[{stratum_name}]填充失败：{str(e)}")
            import traceback
            logger.error(f"填充错误堆栈：{traceback.format_exc()}")
            
            # 清理临时多段线
            try:
                for temp_polyline in temporary_polylines:
                    temp_polyline.Delete()
                logger.info(f"删除临时多段线成功")
            except Exception as del_e:
                logger.warning(f"删除临时多段线失败：{str(del_e)}")
            
            return False
    
    def validate_fill_boundary(self, stratum_id, connections, stratum_data):
        """
        验证填充边界是否符合要求：
        1. 每个填充边界须有两条线为stratum_connections数据表地层连线
        2. 两条线中间地层为同一地层
        
        Args:
            stratum_id: 地层ID
            connections: 当前地层的所有连线
            stratum_data: 当前地层的所有钻孔地层数据
            
        Returns:
            bool: 验证是否通过
        """
        logger.info(f"=== 开始执行validate_fill_boundary函数 ===")
        logger.info(f"验证地层 {stratum_id} 的填充边界")
        
        # 检查是否有至少两条连线
        if len(connections) < 2:
            logger.warning(f"   验证失败：地层 {stratum_id} 只有 {len(connections)} 条连线，需要至少2条")
            return False
        
        # 检查所有连线是否连接的是同一地层
        stratum_names = set()
        layer_names = set()
        
        for connection in connections:
            # 获取连线两端的地层信息
            drill_from_id = connection.get('drill_from_id')
            drill_to_id = connection.get('drill_to_id')
            stratum2_id = connection.get('stratum2_id', stratum_id)
            
            # 检查两端地层是否一致
            if stratum2_id != stratum_id:
                logger.warning(f"   验证失败：连线 {connection.get('id')} 连接的地层不一致，stratum_id={stratum_id}, stratum2_id={stratum2_id}")
                return False
            
            # 检查两端钻孔的地层数据
            if drill_from_id in stratum_data and drill_to_id in stratum_data:
                from_stratum = stratum_data[drill_from_id]
                to_stratum = stratum_data[drill_to_id]
                
                stratum_names.add(from_stratum.get('stratum_name', ''))
                stratum_names.add(to_stratum.get('stratum_name', ''))
                
                layer_names.add(from_stratum.get('layer_name', ''))
                layer_names.add(to_stratum.get('layer_name', ''))
        
        # 检查所有连线是否属于同一地层
        if len(stratum_names) != 1:
            logger.warning(f"   验证失败：地层 {stratum_id} 包含多种地层名称 {stratum_names}")
            return False
        
        if len(layer_names) != 1:
            logger.warning(f"   验证失败：地层 {stratum_id} 包含多种层编号 {layer_names}")
            return False
        
        logger.info(f"   验证通过：地层 {stratum_id} 有 {len(connections)} 条连线，且中间地层为同一地层")
        logger.info(f"=== validate_fill_boundary函数执行成功 ===")
        return True

    def apply_hatch_to_stratum_fixed(self, doc, model, stratum_name, boundary_points, hatch_params):
        """
        修复版的填充函数，解决COM接口调用错误
        """
        import win32com.client
        import pythoncom
        import traceback
        
        logger.info(f"=== 开始修复版地层填充: {stratum_name} ===")
        logger.info(f"边界点数量: {len(boundary_points)}")
        
        try:
            # 1. 验证和修复边界点
            if not boundary_points or len(boundary_points) < 3:
                logger.error("边界点数量不足")
                return False
            
            # 确保边界闭合
            if boundary_points[0] != boundary_points[-1]:
                boundary_points.append(boundary_points[0])
            
            # 2. 获取填充参数
            pattern_name = hatch_params.get('pattern_name', 'ANSI31')
            scale = hatch_params.get('scale', 1.0)
            angle = hatch_params.get('angle', 0.0)
            
            logger.info(f"使用图案: {pattern_name}, 比例: {scale}, 角度: {angle}")
            
            # 3. 使用更可靠的方法创建填充
            success = self.create_hatch_reliable(doc, model, boundary_points, pattern_name, scale, angle, stratum_name)
            
            if success:
                logger.info(f"成功为地层 {stratum_name} 应用填充")
            else:
                logger.warning(f"为地层 {stratum_name} 应用填充失败，尝试备用方法")
                # 尝试备用方法
                success = self.create_hatch_fallback(doc, model, boundary_points, pattern_name, scale, angle, stratum_name)
            
            return success
            
        except Exception as e:
            logger.error(f"地层填充失败: {str(e)}")
            logger.error(f"错误堆栈: {traceback.format_exc()}")
            return False

    def create_hatch_reliable(self, doc, model, points, pattern_name, scale, angle, stratum_name):
        """
        可靠的填充创建方法
        """
        try:
            logger.info("使用可靠的填充创建方法")
            
            # 1. 首先创建多段线作为边界
            polyline = self.create_polyline_from_points(model, points)
            if not polyline:
                logger.error("创建多段线边界失败")
                return False
            
            # 2. 创建填充对象 - 使用正确的方法
            try:
                # 方法1: 使用AddHatch创建填充
                hatch = model.AddHatch(0, pattern_name, True)
            except Exception as e:
                logger.warning(f"方法1创建填充失败: {str(e)}，尝试方法2")
                try:
                    # 方法2: 使用Documents的AddHatch方法
                    hatch = doc.ModelSpace.AddHatch(0, pattern_name, True)
                except Exception as e2:
                    logger.error(f"方法2创建填充失败: {str(e2)}，尝试方法3")
                    try:
                        # 方法3: 使用SendCommand创建填充
                        return self.create_hatch_by_command(doc, points, pattern_name, scale, angle, stratum_name)
                    except Exception as e3:
                        logger.error(f"所有方法都失败: {str(e3)}")
                        return False
            
            # 3. 设置填充属性
            try:
                hatch.Layer = "Geotech_TianChong"
                hatch.Color = 3
                hatch.PatternScale = scale
                hatch.PatternAngle = angle
            except Exception as e:
                logger.warning(f"设置填充属性失败: {str(e)}")
            
            # 4. 添加边界 - 使用正确的方法
            try:
                # 方法1: 使用AppendOuterLoop的正确调用方式
                outer_loop = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_DISPATCH, [polyline])
                hatch.AppendOuterLoop(outer_loop)
                logger.info("成功添加外边界")
            except Exception as e:
                logger.warning(f"方法1添加边界失败: {str(e)}，尝试方法2")
                try:
                    # 方法2: 直接传递对象列表
                    hatch.AppendOuterLoop([polyline])
                    logger.info("方法2添加边界成功")
                except Exception as e2:
                    logger.warning(f"方法2添加边界失败: {str(e2)}，尝试方法3")
                    try:
                        # 方法3: 使用点数组直接创建边界
                        return self.create_hatch_with_points(model, points, pattern_name, scale, angle, stratum_name)
                    except Exception as e3:
                        logger.warning(f"方法3添加边界失败: {str(e3)}，尝试方法4 - 使用SendCommand")
                        try:
                            # 方法4: 使用SendCommand创建填充（最可靠的方法）
                            polyline.Delete()  # 删除临时多段线
                            return self.create_hatch_by_command(doc, points, pattern_name, scale, angle, stratum_name)
                        except Exception as e4:
                            logger.error(f"所有添加边界方法都失败: {str(e4)}")
                            polyline.Delete()
                            return False
            
            # 5. 评估填充 - 使用正确的方法
            try:
                # 方法1: 直接调用Evaluate
                hatch.Evaluate()
                logger.info("成功评估填充")
            except AttributeError:
                logger.warning("Evaluate方法不存在，尝试其他方法")
                try:
                    # 方法2: 尝试使用Update方法
                    hatch.Update()
                    logger.info("使用Update方法成功")
                except:
                    pass
            
            # 6. 验证填充结果
            try:
                area = hatch.Area
                if area > 0:
                    logger.info(f"填充成功，面积: {area}")
                    success = True
                else:
                    logger.warning("填充面积为零")
                    success = False
            except Exception as e:
                logger.warning(f"无法获取填充面积: {str(e)}")
                success = True  # 假设成功
            
            # 7. 删除临时多段线
            try:
                polyline.Delete()
            except Exception as e:
                logger.warning(f"删除临时多段线失败: {str(e)}")
            
            return success
            
        except Exception as e:
            logger.error(f"可靠的填充创建方法失败: {str(e)}")
            return False

    def create_polyline_from_points(self, model, points):
        """
        从点创建多段线
        """
        try:
            # 创建顶点数组
            vertices = []
            for point in points:
                if len(point) >= 2:
                    vertices.extend([point[0], point[1], 0.0])
            
            if len(vertices) < 9:  # 至少需要3个点
                logger.error("创建多段线顶点数量不足")
                return None
            
            # 创建多段线
            import win32com.client
            import pythoncom
            polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, vertices)
            polyline = model.AddPolyline(polyline_vertices)
            
            # 设置属性
            polyline.Layer = "Geotech_Temporary"
            polyline.Color = 7
            polyline.Linetype = "CONTINUOUS"
            
            logger.info("成功创建多段线边界")
            return polyline
        except Exception as e:
            logger.error(f"创建多段线失败: {str(e)}")
            return None

    def create_hatch_with_points(self, model, points, pattern_name, scale, angle, stratum_name):
        """
        使用点数组直接创建填充（不依赖多段线边界）
        """
        try:
            logger.info("使用点数组直接创建填充")
            
            # 将点转换为二维数组格式
            point_array = []
            for point in points:
                if len(point) >= 2:
                    point_array.append([point[0], point[1]])
            
            if len(point_array) < 3:
                logger.error("点数组数量不足")
                return False
            
            # 创建填充对象
            import win32com.client
            import pythoncom
            try:
                hatch = model.AddHatch(0, pattern_name, False)
            except Exception as e:
                logger.error(f"创建填充对象失败: {str(e)}")
                return False
            
            # 设置填充属性
            hatch.Layer = "Geotech_TianChong"
            hatch.Color = 3
            hatch.PatternScale = scale
            hatch.PatternAngle = angle
            
            # 使用点数组添加外环
            try:
                # 将点数组转换为COM可接受的格式
                outer_points = []
                for point in point_array:
                    outer_points.extend(point)
                
                outer_variant = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, outer_points)
                
                # 尝试AppendOuterLoop2，如果失败则回退到传统方法
                try:
                    hatch.AppendOuterLoop2(outer_variant)
                    logger.info("成功使用AppendOuterLoop2添加外环")
                except Exception as e:
                    logger.warning(f"AppendOuterLoop2失败: {str(e)}，尝试传统方法")
                    # 传统方法：创建临时多段线
                    # 确保顶点格式为 [x1,y1,z1,x2,y2,z2,...]
                    polyline_vertices = []
                    for i in range(0, len(outer_points), 2):
                        if i + 1 < len(outer_points):
                            polyline_vertices.extend([outer_points[i], outer_points[i+1], 0.0])
                    
                    if len(polyline_vertices) >= 9:  # 至少需要3个点
                        polyline_vertices_var = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, polyline_vertices)
                        polyline = model.AddPolyline(polyline_vertices_var)
                    else:
                        logger.error("无法从点数组创建有效的多段线顶点")
                        return False
                    hatch.AppendOuterLoop([polyline])
                    polyline.Delete()  # 删除临时多段线
                    logger.info("成功使用传统方法添加外环")
            except Exception as e:
                logger.error(f"使用点数组添加外环失败: {str(e)}")
                return False
            
            # 尝试评估
            try:
                hatch.Evaluate()
            except AttributeError as e:
                logger.info(f"填充对象没有Evaluate方法，跳过评估: {e}")
                try:
                    hatch.Update()
                    logger.info(f"使用Update方法成功")
                except Exception as e2:
                    logger.info(f"Update方法也失败: {e2}")
            except Exception as e:
                logger.warning(f"评估填充失败: {e}，但继续执行")
            
            return True
            
        except Exception as e:
            logger.error(f"使用点数组创建填充失败: {str(e)}")
            return False

    def create_hatch_by_command(self, doc, points, pattern_name, scale, angle, stratum_name):
        """
        使用SendCommand方法创建填充（最可靠的方法）
        """
        try:
            logger.info("使用SendCommand方法创建填充")
            
            # 构建边界点字符串
            point_strings = []
            for point in points:
                if len(point) >= 2:
                    point_strings.append(f"{point[0]},{point[1]}")
            
            if len(point_strings) < 3:
                logger.error("点数量不足")
                return False
            
            # 构建命令字符串
            points_str = " ".join(point_strings)
            command = f"_-HATCH P {pattern_name} S {scale} A {angle} {points_str} "
            
            try:
                # 发送命令
                doc.SendCommand(command)
                logger.info("成功发送填充命令")
                return True
            except Exception as e:
                logger.error(f"发送命令失败: {str(e)}")
                return False
                
        except Exception as e:
            logger.error(f"使用SendCommand创建填充失败: {str(e)}")
            return False

    def create_hatch_fallback(self, doc, model, points, pattern_name, scale, angle, stratum_name):
        """
        最终的备用填充方法
        """
        try:
            logger.info("使用最终备用填充方法")
            
            # 方法1: 尝试使用最简单的矩形填充
            if len(points) >= 4:
                # 提取边界框
                x_coords = [p[0] for p in points if len(p) >= 2]
                y_coords = [p[1] for p in points if len(p) >= 2]
                
                if x_coords and y_coords:
                    min_x, max_x = min(x_coords), max(x_coords)
                    min_y, max_y = min(y_coords), max(y_coords)
                    
                    # 创建简单矩形边界
                    rect_points = [
                        (min_x, max_y),
                        (max_x, max_y),
                        (max_x, min_y),
                        (min_x, min_y),
                        (min_x, max_y)
                    ]
                    
                    # 递归调用主方法
                    return self.create_hatch_reliable(doc, model, rect_points, pattern_name, scale, angle, stratum_name)
        
        # 方法2: 使用SOLID填充作为最后手段
            logger.info("尝试使用SOLID填充")
            import win32com.client
            import pythoncom
            try:
                # 创建SOLID填充
                hatch = model.AddHatch(0, "SOLID", False)
                hatch.Layer = "Geotech_TianChong"
                hatch.Color = 3
                
                # 创建临时边界
                polyline = self.create_polyline_from_points(model, points)
                if polyline:
                    try:
                        hatch.AppendOuterLoop([polyline])
                        polyline.Delete()
                        return True
                    except:
                        polyline.Delete()
                        return False
                return False
            except Exception as e:
                logger.error(f"SOLID填充也失败: {str(e)}")
                return False
                
        except Exception as e:
            logger.error(f"最终备用方法失败: {str(e)}")
            return False

    def fix_boundary_points_advanced(self, points):
        """
        高级边界点修复，解决所有可能的边界问题
        """
        import math
        if not points or len(points) < 3:
            logger.warning("边界点数量不足")
            return None
        
        fixed_points = []
        
        # 1. 移除无效点
        for point in points:
            if len(point) >= 2 and isinstance(point[0], (int, float)) and isinstance(point[1], (int, float)):
                # 确保点坐标是有限数字
                if math.isfinite(point[0]) and math.isfinite(point[1]):
                    fixed_points.append((float(point[0]), float(point[1])))
        
        if len(fixed_points) < 3:
            logger.warning("修复后点数量仍不足")
            return None
        
        # 2. 移除重复点（使用宽松的容差）
        unique_points = []
        tolerance = 0.1
        
        for point in fixed_points:
            is_duplicate = False
            for existing_point in unique_points:
                distance = math.sqrt((point[0]-existing_point[0])**2 + (point[1]-existing_point[1])**2)
                if distance < tolerance:
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                unique_points.append(point)
        
        if len(unique_points) < 3:
            logger.warning("去重后点数量不足")
            unique_points = fixed_points
        
        # 3. 确保多边形是逆时针方向（AutoCAD要求）
        if len(unique_points) >= 3:
            # 计算多边形面积判断方向
            area = 0
            n = len(unique_points)
            for i in range(n):
                j = (i + 1) % n
                area += unique_points[i][0] * unique_points[j][1]
                area -= unique_points[j][0] * unique_points[i][1]
            area = area / 2
            
            # 如果面积为负，说明是顺时针，需要反转
            if area < 0:
                unique_points.reverse()
                logger.info("反转边界点方向为逆时针")
        
        # 4. 确保闭合
        if unique_points[0] != unique_points[-1]:
            unique_points.append(unique_points[0])
            logger.info("添加闭合点")
        
        # 5. 简化边界点（如果点太多）
        if len(unique_points) > 50:
            logger.info(f"简化边界点: {len(unique_points)} -> 50")
            # 等间隔采样
            step = max(1, len(unique_points) // 50)
            unique_points = unique_points[::step]
            # 确保闭合
            if unique_points[0] != unique_points[-1]:
                unique_points.append(unique_points[0])
        
        logger.info(f"边界点修复完成: {len(points)} -> {len(unique_points)}")
        return unique_points

    def get_enhanced_hatch_params(self, stratum_name, hatch_mapping):
        """
        增强的填充参数获取，确保总是返回有效参数
        """
        # 尝试多种匹配方式
        hatch_params = None
        
        # 1. 精确匹配
        if stratum_name in hatch_mapping:
            hatch_params = hatch_mapping[stratum_name]
            logger.info(f"通过精确匹配找到填充参数: {stratum_name}")
        else:
            # 2. 部分匹配
            for key, params in hatch_mapping.items():
                if key in stratum_name or stratum_name in key:
                    hatch_params = params
                    logger.info(f"通过部分匹配找到填充参数: {key} -> {stratum_name}")
                    break
        
        # 3. 使用默认参数（确保总是有返回值）
        if not hatch_params:
            logger.info(f"使用默认填充参数: {stratum_name}")
            hatch_params = {
                "pattern_name": "ANSI31",
                "scale": 1.0,
                "angle": 0.0
            }
        
        # 确保pattern_name有效
        if not hatch_params.get('pattern_name'):
            hatch_params['pattern_name'] = "ANSI31"
        
        return hatch_params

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
        import traceback
        
        logger.info("开始执行draw_profile_directly函数")
        logger.info(f"profile_data内容: {profile_data}")
        logger.info(f"profile_data keys: {profile_data.keys()}")
        # 从profile_info中获取profile_id和project_id，而不是从顶层获取
        profile_info = profile_data.get('profile_info', {})
        profile_id = profile_info.get('profile_id') or profile_data.get('profile_id')
        project_id = profile_info.get('project_id') or profile_data.get('project_id', 1)
        logger.info(f"profile_id: {profile_id}")
        logger.info(f"project_id: {project_id}")
        logger.info(f"profile_info中的profile_id: {profile_info.get('profile_id')}")
        logger.info(f"profile_info中的project_id: {profile_info.get('project_id')}")
        
        # 修复后的数据库查询和处理逻辑
        try:
            logger.info("开始检查数据库地层连线数据...")
            
            # 使用增强版方法获取数据
            enhanced_profile_data = self.enhanced_get_profile_data(profile_id)
            if enhanced_profile_data:
                profile_data.update(enhanced_profile_data)
            
            # 获取地层连线数据
            stratum_connections = profile_data.get('stratum_connections', [])
            connection_data = stratum_connections
            initial_connection_data = stratum_connections.copy()
            
            logger.info(f"获取到地层连线数据: {len(connection_data)} 条")
            
        except Exception as e:
            logger.error(f"查询地层连线数据失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
            connection_data = []
            initial_connection_data = []
        
        # 简化检查逻辑
        use_database_connections = len(connection_data) > 0
        
        if use_database_connections:
            logger.info("=== 开始使用数据库连线数据绘制地层连线 ===")
        else:
            logger.info("没有可用的数据库连线数据，跳过数据库连线绘制")
        
        # 添加调试日志
        logger.info(f"connection_data类型: {type(connection_data)}")
        logger.info(f"connection_data长度: {len(connection_data)}")
        logger.info(f"connection_data内容: {connection_data}")
        
        if connection_data:
            logger.info("开始处理第一条连线数据:")
            first_conn = connection_data[0]
            logger.info(f"第一条连线: {first_conn}")
            logger.info(f"drill_from_id: {first_conn.get('drill_from_id')}")
            logger.info(f"drill_to_id: {first_conn.get('drill_to_id')}")
            logger.info(f"stratum_id: {first_conn.get('stratum_id')}")
        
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
            ("Geotech_Temporary", 7),       # 临时图层，白色，用于绘制临时元素
            ("Geotech_DiCengLianXian", 5)   # 地层连线图层，蓝色
        ]
        
        logger.info(f"开始创建图层，共{len(required_layers)}个图层")
        for layer_name, color in required_layers:
            ensure_layer_exists(doc, layer_name, color)
        
        # 确保临时图层可见，绘制完成后关闭
        temp_layer = doc.Layers.Item("Geotech_Temporary")
        temp_layer.LayerOn = True
        
        # 创建多种文字样式
        def create_text_styles(doc):
            try:
                text_styles = doc.TextStyles
                
                # 1. 地层代号样式（STRATIGRAPHIC_CODE）
                def create_stratigraphic_code_style():
                    """创建地层代号文字样式（如Q4al+pl、J2x）"""
                    style_name = "STRATIGRAPHIC_CODE"
                    if style_name in [s.Name for s in text_styles]:
                        logger.info(f"地层代号文字样式已存在: {style_name}")
                        return
                    try:
                        style = text_styles.Add(style_name)
                        # 字体：西文用ISO等线体（isocp.shx），中文用大字体（gbcbig.shx）
                        style.SetFont("isocp.shx", bigfont="gbcbig.shx")
                        style.TextSize = 2.8          # 字高2.8mm
                        style.XScale = 0.75          # 窄比例
                        style.ObliqueAngle = 0       # 直立
                        style.Color = 5              # 蓝色
                        style.Flags = 4              # 启用大字体
                        logger.info("成功创建地层代号文字样式: STRATIGRAPHIC_CODE")
                    except Exception as e:
                        logger.warning(f"创建地层代号文字样式失败: {str(e)}")
                
                # 2. 岩性描述样式（LITHOLOGY_DESC）
                def create_lithology_desc_style():
                    """创建岩性描述文字样式（多行详细说明）"""
                    style_name = "LITHOLOGY_DESC"
                    if style_name in [s.Name for s in text_styles]:
                        logger.info(f"岩性描述文字样式已存在: {style_name}")
                        return
                    try:
                        style = text_styles.Add(style_name)
                        # 字体：TTF仿宋（simfang.ttf，系统自带）
                        style.FontName = "simfang.ttf"
                        style.TextSize = 3.5          # 字高3.5mm
                        style.XScale = 0.9           # 稍宽比例
                        style.ObliqueAngle = 0       # 直立
                        style.Color = 7              # 白色
                        style.Flags = 0              # 无特殊标志
                        logger.info("成功创建岩性描述文字样式: LITHOLOGY_DESC")
                    except Exception as e:
                        logger.warning(f"创建岩性描述文字样式失败: {str(e)}")
                
                # 3. 产状标注样式（OCCURRENCE_DATA）
                def create_occurrence_data_style():
                    """创建产状要素标注样式（走向/倾向/倾角）"""
                    style_name = "OCCURRENCE_DATA"
                    if style_name in [s.Name for s in text_styles]:
                        logger.info(f"产状标注文字样式已存在: {style_name}")
                        return
                    try:
                        style = text_styles.Add(style_name)
                        # 字体：西文用罗马体（romans.shx），中文用大字体（gbcbig.shx）
                        style.SetFont("romans.shx", bigfont="gbcbig.shx")
                        style.TextSize = 3.0          # 字高3.0mm
                        style.XScale = 0.8           # 正常比例
                        style.ObliqueAngle = 15      # 15°斜体
                        style.Color = 1              # 红色
                        style.Flags = 4              # 启用大字体
                        logger.info("成功创建产状标注文字样式: OCCURRENCE_DATA")
                    except Exception as e:
                        logger.warning(f"创建产状标注文字样式失败: {str(e)}")
                
                # 4. 勘探点标注样式（EXPLORATION_POINT）
                def create_exploration_point_style():
                    """创建勘探点标注样式（钻孔/探坑编号+深度）"""
                    style_name = "EXPLORATION_POINT"
                    if style_name in [s.Name for s in text_styles]:
                        logger.info(f"勘探点标注文字样式已存在: {style_name}")
                        return
                    try:
                        style = text_styles.Add(style_name)
                        # 字体：TTF黑体（simhei.ttf）
                        style.FontName = "simhei.ttf"
                        style.TextSize = 4.0          # 字高4.0mm
                        style.XScale = 0.85          # 稍宽比例
                        style.ObliqueAngle = 0       # 直立
                        style.Color = 3              # 绿色
                        style.Flags = 0              # 无特殊标志
                        logger.info("成功创建勘探点标注文字样式: EXPLORATION_POINT")
                    except Exception as e:
                        logger.warning(f"创建勘探点标注文字样式失败: {str(e)}")
                
                # 5. 图例说明样式（LEGEND_NOTE）
                def create_legend_note_style():
                    """创建图例说明文字样式"""
                    style_name = "LEGEND_NOTE"
                    if style_name in [s.Name for s in text_styles]:
                        logger.info(f"图例说明文字样式已存在: {style_name}")
                        return
                    try:
                        style = text_styles.Add(style_name)
                        # 字体：txt.shx（通用）+ gbcbig.shx（中文）
                        style.SetFont("txt.shx", bigfont="gbcbig.shx")
                        style.TextSize = 2.5          # 小字高2.5mm
                        style.XScale = 0.7           # 窄比例
                        style.ObliqueAngle = 0       # 直立
                        style.Color = 7              # 白色
                        style.Flags = 4              # 启用大字体
                        logger.info("成功创建图例说明文字样式: LEGEND_NOTE")
                    except Exception as e:
                        logger.warning(f"创建图例说明文字样式失败: {str(e)}")
                
                # 6. 比例尺标注样式（SCALE_NOTE）
                def create_scale_note_style():
                    """创建比例尺标注样式"""
                    style_name = "SCALE_NOTE"
                    if style_name in [s.Name for s in text_styles]:
                        logger.info(f"比例尺标注文字样式已存在: {style_name}")
                        return
                    try:
                        style = text_styles.Add(style_name)
                        # 字体：isocp.shx + gbcbig.shx
                        style.SetFont("isocp.shx", bigfont="gbcbig.shx")
                        style.TextSize = 3.5          # 字高3.5mm
                        style.XScale = 0.8           # 正常比例
                        style.ObliqueAngle = 0       # 直立
                        style.Color = 7              # 白色
                        style.Flags = 4              # 启用大字体
                        logger.info("成功创建比例尺标注文字样式: SCALE_NOTE")
                    except Exception as e:
                        logger.warning(f"创建比例尺标注文字样式失败: {str(e)}")
                
                # 执行创建所有样式
                create_stratigraphic_code_style()
                create_lithology_desc_style()
                create_occurrence_data_style()
                create_exploration_point_style()
                create_legend_note_style()
                create_scale_note_style()
                
            except Exception as e:
                logger.error(f"创建文字样式失败: {str(e)}")
        
        # 调用创建文字样式函数
        logger.info("开始创建多种文字样式")
        create_text_styles(doc)
        
        # 设置默认文字样式为仿宋
        def create_default_song_style():
            try:
                text_styles = doc.TextStyles
                try:
                    style = text_styles.Add("仿宋")
                    style.FontName = "仿宋"
                    logger.info("成功创建默认仿宋文字样式")
                except Exception as font_error:
                    logger.warning(f"设置仿宋字体失败，使用默认字体: {str(font_error)}")
            except Exception as e:
                logger.error(f"创建默认仿宋文字样式失败: {str(e)}")
        
        try:
            doc.ActiveTextStyle = doc.TextStyles.Item("仿宋")
        except Exception as e:
            logger.warning(f"设置默认文字样式为仿宋失败，使用AutoCAD默认文字样式: {str(e)}")
            create_default_song_style()
        logger.info("文字样式创建完成")
        
        logger.info("字体样式和图层创建完成")
        
        # 1. 数据库读取，建立地层名称→填充参数映射
        def get_layer_hatch_mapping(db_path: str) -> dict:
            """
            从geot.db读取layer_classification表，返回映射字典：
            key=地层名称, value={pattern_file: 填充文件路径, scale: 比例, angle: 角度}
            """
            try:
                # 创建数据库管理器实例
                from src.db.db_manager import DatabaseManager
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
                    
                    # 构建映射字典，按图层名称映射
                    hatch_mapping = {}
                    for row in results:
                        layer_name = row['layer_name']
                        pattern_file = row['pattern_file']
                        # 处理默认值
                        scale = row['pattern_scale'] if row['pattern_scale'] is not None else 1
                        angle = row['pattern_angle'] if row['pattern_angle'] is not None else 0.0
                        
                        # 校验填充文件是否存在
                        if pattern_file and os.path.exists(pattern_file):
                            # 按图层名称映射，覆盖已有映射，确保最新数据生效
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
        logger.info(f"获取填充映射，数据库路径：{db_path}")
        hatch_mapping = get_layer_hatch_mapping(db_path)
        logger.info(f"获取到 {len(hatch_mapping)} 个地层填充映射")
        logger.info(f"填充映射内容：{hatch_mapping}")
        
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
                # 尝试加载PAT文件，添加更详细的错误处理
                try:
                    # 确保PAT文件存在
                    if os.path.exists(pattern_file):
                        doc.LoadHatchPatternFile(pattern_name, pattern_file)
                        logger.info(f"已加载PAT文件: {pattern_file} -> {pattern_name}")
                    else:
                        logger.warning(f"PAT文件不存在: {pattern_file}")
                except Exception as e:
                    logger.warning(f"加载PAT文件失败: {pattern_file}, 错误: {str(e)}")
                    # 这里不抛出异常，只记录日志，继续执行后续操作
            except Exception as e:
                logger.warning(f"处理PAT文件 {pattern_file} 失败: {str(e)}")
        
        logger.info(f"创建了 {len(pat_mapping)} 个PAT文件映射")
        
        # 更新hatch_mapping，添加pattern_name字段
        for layer_name, params in hatch_mapping.items():
            pattern_file = params['pattern_file']
            if pattern_file in pat_mapping:
                hatch_mapping[layer_name]['pattern_name'] = pat_mapping[pattern_file]
                logger.info(f"更新hatch_mapping: {layer_name} -> pattern_name={pat_mapping[pattern_file]}")
        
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
            'title': 'STRATIGRAPHIC_CODE',          # 标题
            'profile_code': 'STRATIGRAPHIC_CODE',    # 剖面编号
            'drill_code': 'EXPLORATION_POINT',       # 钻孔编号
            'elevation': 'EXPLORATION_POINT',        # 高程标注
            'legend': 'LEGEND_NOTE',                 # 说明文字
            'note': 'LITHOLOGY_DESC',                # 备注
            'depth': 'OCCURRENCE_DATA',              # 层底深度
            'stratum': 'STRATIGRAPHIC_CODE',         # 地层编号+名称
            'scale': 'SCALE_NOTE',                   # 比例尺标注
            'stratigraphic_code': 'STRATIGRAPHIC_CODE',  # 地层代号
            'lithology_desc': 'LITHOLOGY_DESC',        # 岩性描述
            'occurrence_data': 'OCCURRENCE_DATA',      # 产状标注
            'exploration_point': 'EXPLORATION_POINT',  # 勘探点标注
            'legend_note': 'LEGEND_NOTE',              # 图例说明
            'scale_note': 'SCALE_NOTE'                 # 比例尺标注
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
                    elevation = drill.get('elevation', 0.0)
                    all_strata_bottoms.append(elevation - depth_to)
        
        if not all_elevations or not all_strata_bottoms:
            logger.error("无法计算高程范围，缺少必要数据")
            return False
        
        # 计算最大和最小高程
        max_elevation = max(all_elevations) + 5.0  # 最大高程加5米
        min_elevation = min(all_strata_bottoms) - 5.0  # 最小高程减5米
        elevation_range = max_elevation - min_elevation
        
        # 2. 比例尺设置
        # 优先从UI组合框获取比例尺，否则使用profile_data中的值，最后使用默认值
        # 从UI组合框获取比例尺值
        ui_horizontal_scale = self.horizontal_scale_combo.currentText()
        ui_vertical_scale = self.vertical_scale_combo.currentText()
        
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
            # 优先使用UI组合框的值
            horizontal_scale = parse_scale(ui_horizontal_scale)
            vertical_scale = parse_scale(ui_vertical_scale)
        except (ValueError, TypeError) as e:
            logger.error(f"从UI组合框解析比例尺失败: {str(e)}")
            # 回退到从profile_data获取比例尺
            horizontal_scale = profile_info.get('horizontal_scale', 500.0)  # 1:500
            vertical_scale = profile_info.get('vertical_scale', 100.0)  # 1:100
            
            try:
                horizontal_scale = parse_scale(horizontal_scale)
                vertical_scale = parse_scale(vertical_scale)
            except (ValueError, TypeError) as e2:
                logger.error(f"从profile_data解析比例尺也失败: {str(e2)}")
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
        
        # Pre-calculate ruler_left_x for later use in annotation bar
        ruler_x = drill_start_x - cm_to_m(1.5) * scale_factor - 45 - 10  # 标尺位置，向左移动45+10个CAD单位，总共向左移动10个单位
        ruler_left_x = ruler_x - 2.5  # 立柱左边界，宽度为5个CAD单位
        
        # 计算每个钻孔的x位置（考虑实际间距）
        current_x = drill_start_x
        
        # 按照profile_drilling_points表中的顺序排序钻孔
        # 1. 创建钻孔ID到钻孔数据的映射
        drill_id_map = {}
        for drill in drills:
            drill_id = drill[0] if isinstance(drill, (list, tuple)) else drill.get('id')
            drill_id_map[drill_id] = drill
        
        # 2. 从profile_data中获取钻孔ID的顺序（即profile_drilling_points表中的顺序）
        # 这里我们假设profile_data中的drills顺序是按照关联表顺序返回的，
        # 如果不是，我们需要重新排序
        sorted_drills = []
        for drill in drills:
            drill_id = drill[0] if isinstance(drill, (list, tuple)) else drill.get('id')
            if drill_id in drill_id_map:
                sorted_drills.append(drill_id_map[drill_id])
        
        # 3. 解析point_spacing字段，计算钻孔间距
        drill_spacings = []
        point_spacing_str = profile_data['profile_info'].get('point_spacing', '')
        
        # 处理point_spacing字段
        if point_spacing_str:
            if ',' in point_spacing_str:
                # 多个间距值，逗号分隔
                spacing_values = [s.strip() for s in point_spacing_str.split(',') if s.strip()]
                spacing_values = [float(sp) for sp in spacing_values if sp]
                
                # 为每个钻孔对分配间距值
                for i in range(len(sorted_drills) - 1):
                    if i < len(spacing_values):
                        spacing = spacing_values[i]
                    else:
                        # 如果间距值不足，使用最后一个值
                        spacing = spacing_values[-1] if spacing_values else 0.0
                    
                    # 如果间距为0，使用实际坐标计算
                    if spacing <= 0:
                        drill1 = sorted_drills[i]
                        drill2 = sorted_drills[i+1]
                        drill1_x = drill1[4] if isinstance(drill1, (list, tuple)) else drill1.get('x_coordinate', 0.0)
                        drill2_x = drill2[4] if isinstance(drill2, (list, tuple)) else drill2.get('x_coordinate', 0.0)
                        spacing = abs(drill2_x - drill1_x)
                    
                    drill_spacings.append(spacing)
            else:
                # 单个间距值
                try:
                    spacing = float(point_spacing_str)
                    
                    # 为所有钻孔对分配相同的间距值
                    for i in range(len(sorted_drills) - 1):
                        if spacing <= 0:
                            # 如果间距为0，使用实际坐标计算
                            drill1 = sorted_drills[i]
                            drill2 = sorted_drills[i+1]
                            drill1_x = drill1[4] if isinstance(drill1, (list, tuple)) else drill1.get('x_coordinate', 0.0)
                            drill2_x = drill2[4] if isinstance(drill2, (list, tuple)) else drill2.get('x_coordinate', 0.0)
                            drill_spacing = abs(drill2_x - drill1_x)
                        else:
                            drill_spacing = spacing
                        drill_spacings.append(drill_spacing)
                except ValueError:
                    # 如果无法解析为数字，使用实际坐标计算
                    for i in range(len(sorted_drills) - 1):
                        drill1 = sorted_drills[i]
                        drill2 = sorted_drills[i+1]
                        drill1_x = drill1[4] if isinstance(drill1, (list, tuple)) else drill1.get('x_coordinate', 0.0)
                        drill2_x = drill2[4] if isinstance(drill2, (list, tuple)) else drill2.get('x_coordinate', 0.0)
                        spacing = abs(drill2_x - drill1_x)
                        drill_spacings.append(spacing)
        else:
            # point_spacing字段为空，使用实际坐标计算
            for i in range(len(sorted_drills) - 1):
                drill1 = sorted_drills[i]
                drill2 = sorted_drills[i+1]
                drill1_x = drill1[4] if isinstance(drill1, (list, tuple)) else drill1.get('x_coordinate', 0.0)
                drill2_x = drill2[4] if isinstance(drill2, (list, tuple)) else drill2.get('x_coordinate', 0.0)
                spacing = abs(drill2_x - drill1_x)
                drill_spacings.append(spacing)
        
        # 保存钻孔x位置，用于计算图框大小
        temp_drill_x = []
        
        for i, drill in enumerate(sorted_drills):
            # 获取钻孔数据
            if isinstance(drill, (list, tuple)):
                drill_id = drill[0]
                point_code = drill[1]
                elevation = drill[2]  # 字段顺序恢复正常
                final_depth = drill[3]
                x_coord = drill[4]
                y_coord = drill[5]
                point_type = '钻孔'  # 默认是钻孔
            else:
                drill_id = drill.get('id')
                point_code = drill.get('point_code')
                elevation = drill.get('elevation', 0.0)
                final_depth = drill.get('final_depth', 0.0)
                x_coord = drill.get('x_coordinate', 0.0)
                y_coord = drill.get('y_coordinate', 0.0)
                point_type = drill.get('point_type', '钻孔')
            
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
                'point_code': point_code,  # 同时保存为point_code字段，确保与数据库字段名一致
                'elevation': elevation,
                'final_depth': final_depth,
                'bottom_elevation': bottom_elevation,
                'top_y': top_y,
                'bottom_y': bottom_y,
                'point_type': point_type
            })
            
            # 处理地层数据
            point_strata = []
            drill_strata = [s for s in strata if (isinstance(s, (list, tuple)) and s[0] == drill_id) or (isinstance(s, dict) and s.get('drill_id') == drill_id)]
            
            # 初始化地层序号字典，处理同名地层
            stratum_order_dict = {}
            
            for stratum in drill_strata:
                if isinstance(stratum, (list, tuple)):
                    depth_from = stratum[3]  # top_depth
                    depth_to = stratum[4]    # bottom_depth
                    stratum_name = stratum[1]  # stratum_name
                    layer_name = stratum[2]    # layer_name
                    # 使用地层名称和层底深度组合作为stratum_id
                    stratum_id = f"{stratum_name}_{layer_name}_{depth_to:.2f}"
                else:
                    depth_from = stratum.get('top_depth', 0.0)
                    depth_to = stratum.get('bottom_depth', 0.0)
                    stratum_name = stratum.get('stratum_name', '')
                    layer_name = stratum.get('layer_name', '')
                    # 使用地层名称和层底深度组合作为stratum_id
                    stratum_id = f"{stratum_name}_{layer_name}_{depth_to:.2f}"
                
                # 为同名地层分配序号
                key = f"{stratum_name}_{layer_name}"
                if key not in stratum_order_dict:
                    stratum_order_dict[key] = 1
                else:
                    stratum_order_dict[key] += 1
                stratum_order = stratum_order_dict[key]
                
                # 计算层顶和层底高程
                top_elev = elevation - depth_from
                bottom_elev = elevation - depth_to
                
                # 计算Y坐标
                stratum_top_y = top_margin + (top_elev - min_elevation) * vertical_scale_factor
                stratum_bottom_y = top_margin + (bottom_elev - min_elevation) * vertical_scale_factor
                
                # 保存地层数据，添加连线状态字段
                point_strata.append({
                    'stratum_id': stratum_id,
                    'top_depth': depth_from,
                    'bottom_depth': depth_to,
                    'top_elevation': top_elev,
                    'bottom_elevation': bottom_elev,
                    'top_y': stratum_top_y,
                    'bottom_y': stratum_bottom_y,
                    'stratum_name': stratum_name,
                    'layer_name': layer_name,
                    'full_name': f"{stratum_name}-{layer_name}",
                    # 添加连线状态字段
                    'left_connected': False,
                    'right_connected': False,
                    # 添加地层序号，处理同名地层
                    'stratum_order': stratum_order_dict.get(f"{stratum_name}_{layer_name}", 1)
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
        
        # 保存原始地层数据副本，用于后续图案填充
        original_all_strata_lines = [strata.copy() for strata in all_strata_lines]
        logger.info(f"已保存原始地层数据副本，共 {len(original_all_strata_lines)} 个钻孔的地层数据")
        
        # 4.1.5 绘制地面线（连接所有钻孔孔口，线宽0.7，红色）
        logger.info("绘制地面线...")
        if len(drill_positions) >= 2:
            # 收集所有钻孔的顶部点，包括延伸点
            ground_vertices = []
            
            # 处理最左侧钻孔，向左延伸55单位
            leftmost_drill = drill_positions[0]
            left_extended_x = leftmost_drill['x'] - 55
            ground_vertices.extend([left_extended_x, leftmost_drill['top_y'], 0.0])
            
            # 添加中间钻孔的顶部点
            for drill in drill_positions:
                ground_vertices.extend([drill['x'], drill['top_y'], 0.0])
            
            # 处理最右侧钻孔，向右延伸55单位
            rightmost_drill = drill_positions[-1]
            right_extended_x = rightmost_drill['x'] + 55
            ground_vertices.extend([right_extended_x, rightmost_drill['top_y'], 0.0])
            
            # 创建地面线多义线
            ground_polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, ground_vertices)
            ground_polyline = model.AddPolyline(ground_polyline_vertices)
            
            # 设置颜色为红色
            ground_polyline.Color = 1  # 红色
            
            # 使用图层线宽，不再直接设置ConstantWidth
            try:
                ground_polyline.Layer = "Geotech_LineWidth_07"  # 0.7mm线宽
            except Exception as e:
                # 回退到原图层
                ground_polyline.Layer = "Geotech_DiMianXian"  # 地面线图层
                logger.warning(f"设置地面线图层失败: {str(e)}")
            
            logger.info("地面线绘制完成")
        
        # 4.1.6 绘制地层线延伸，最左侧和最右侧钻孔的地层线向两侧延伸55单位
        logger.info("绘制地层线延伸...")
        
        # 为最左侧钻孔的地层线向左延伸55单位
        if drill_positions:
            leftmost_drill = drill_positions[0]
            left_extended_x = leftmost_drill['x'] - 55
            
            # 获取最左侧钻孔的地层数据
            if all_strata_lines:
                left_drill_strata = all_strata_lines[0]
                
                for stratum in left_drill_strata:
                    # 绘制地层线延伸，从地层顶部到底部向左延伸55单位
                    try:
                        # 创建起点和终点的VARIANT对象
                        start_variant = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, 
                                                    [left_extended_x, stratum['top_y'], 0.0])
                        end_variant = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, 
                                                [left_extended_x, stratum['bottom_y'], 0.0])
                        
                        # 绘制延伸线
                        line = model.AddLine(start_variant, end_variant)
                        line.Layer = "Geotech_DiCengLianXian"
                        line.Color = 5  # 蓝色
                        line.Linetype = "CONTINUOUS"
                        
                        logger.info(f"成功绘制最左侧钻孔地层线延伸: {stratum['full_name']}")
                    except Exception as e:
                        logger.error(f"绘制最左侧钻孔地层线延伸失败: {str(e)}")
            
            # 为最右侧钻孔的地层线向右延伸55单位
            rightmost_drill = drill_positions[-1]
            right_extended_x = rightmost_drill['x'] + 55
            
            # 获取最右侧钻孔的地层数据
            if all_strata_lines and len(all_strata_lines) > 0:
                right_drill_strata = all_strata_lines[-1]
                
                for stratum in right_drill_strata:
                    # 绘制地层线延伸，从地层顶部到底部向右延伸55单位
                    try:
                        # 创建起点和终点的VARIANT对象
                        start_variant = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, 
                                                    [right_extended_x, stratum['top_y'], 0.0])
                        end_variant = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, 
                                                [right_extended_x, stratum['bottom_y'], 0.0])
                        
                        # 绘制延伸线
                        line = model.AddLine(start_variant, end_variant)
                        line.Layer = "Geotech_DiCengLianXian"
                        line.Color = 5  # 蓝色
                        line.Linetype = "CONTINUOUS"
                        
                        logger.info(f"成功绘制最右侧钻孔地层线延伸: {stratum['full_name']}")
                    except Exception as e:
                        logger.error(f"绘制最右侧钻孔地层线延伸失败: {str(e)}")
        
        logger.info("地层线延伸绘制完成")
        
        # 4.2 绘制钻孔垂直线（使用多义线，线宽0.7）
        for drill_idx, drill in enumerate(drill_positions):
            point_type = drill.get('point_type', '钻孔')
            
            if '探井' in point_type or '人工' in point_type:
                # 绘制人工探井
                logger.info(f"绘制人工探井: {drill['code']}")
                
                # 探井宽度（cm转换为CAD单位）
                well_width = cm_to_m(3.0) * scale_factor  # 探井宽度3cm
                half_width = well_width / 2
                
                # 探井左右边界
                left_x = drill['x'] - half_width
                right_x = drill['x'] + half_width
                
                # 绘制探井外框（绿色边框）
                well_vertices = [
                    left_x, drill['top_y'], 0.0,
                    right_x, drill['top_y'], 0.0,
                    right_x, drill['bottom_y'], 0.0,
                    left_x, drill['bottom_y'], 0.0,
                    left_x, drill['top_y'], 0.0
                ]
                well_polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, well_vertices)
                well_polyline = model.AddPolyline(well_polyline_vertices)
                well_polyline.Color = 3  # 绿色
                # 使用图层线宽，不再直接设置ConstantWidth
                try:
                    well_polyline.Layer = "Geotech_LineWidth_07"  # 0.7mm线宽
                except Exception as e:
                    # 回退到原图层
                    well_polyline.Layer = "Geotech_ZuanKong"  # 钻孔图层
                    logger.warning(f"设置探井线图层失败: {str(e)}")
                
                # 绘制探井顶部盖子（绿色矩形）
                lid_height = cm_to_m(1.0) * scale_factor  # 盖子高度1cm
                lid_vertices = [
                    left_x - cm_to_m(0.5) * scale_factor, drill['top_y'], 0.0,
                    right_x + cm_to_m(0.5) * scale_factor, drill['top_y'], 0.0,
                    right_x + cm_to_m(0.5) * scale_factor, drill['top_y'] + lid_height, 0.0,
                    left_x - cm_to_m(0.5) * scale_factor, drill['top_y'] + lid_height, 0.0,
                    left_x - cm_to_m(0.5) * scale_factor, drill['top_y'], 0.0
                ]
                lid_polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, lid_vertices)
                lid_polyline = model.AddPolyline(lid_polyline_vertices)
                lid_polyline.Color = 3  # 绿色
                # 使用图层线宽，不再直接设置ConstantWidth
                try:
                    lid_polyline.Layer = "Geotech_LineWidth_05"  # 0.5mm线宽
                except Exception as e:
                    # 回退到原图层
                    lid_polyline.Layer = "Geotech_ZuanKong"  # 钻孔图层
                    logger.warning(f"设置探井盖图层失败: {str(e)}")
                
                # 填充盖子（使用交叉线填充）
                try:
                    # 创建盖子填充
                    hatch = model.AddHatch(0, "ANSI31", True)  # 0=Normal, ANSI31=交叉线图案
                    hatch.Layer = "Geotech_ZuanKong"
                    hatch.PatternScale = 0.5
                    hatch.PatternAngle = 45
                    
                    # 添加外边界
                    hatch.AppendOuterLoop(lid_polyline)
                    try:
                        hatch.Evaluate()
                    except AttributeError as e:
                        logger.info(f"探井盖子填充对象没有Evaluate方法，跳过评估: {e}")
                    except Exception as e:
                        logger.warning(f"探井盖子评估填充失败: {e}")
                except Exception as e:
                    logger.warning(f"填充探井盖子失败: {str(e)}")
                
                # 绘制探井内部黑色填充
                inner_vertices = [
                    left_x + 0.1, drill['top_y'], 0.0,
                    right_x - 0.1, drill['top_y'], 0.0,
                    right_x - 0.1, drill['bottom_y'], 0.0,
                    left_x + 0.1, drill['bottom_y'], 0.0,
                    left_x + 0.1, drill['top_y'], 0.0
                ]
                inner_polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, inner_vertices)
                inner_polyline = model.AddPolyline(inner_polyline_vertices)
                inner_polyline.Color = 2  # 黄色
                # 使用图层线宽，不再直接设置ConstantWidth
                try:
                    inner_polyline.Layer = "Geotech_LineWidth_01"  # 0.1mm线宽
                except Exception as e:
                    # 回退到原图层
                    inner_polyline.Layer = "Geotech_ZuanKong"  # 钻孔图层
                    logger.warning(f"设置探井内部线图层失败: {str(e)}")
                
                # 填充内部为黑色
                try:
                    hatch = model.AddHatch(0, "SOLID", True)  # 0=Normal, SOLID=实体填充
                    hatch.Layer = "Geotech_ZuanKong"
                    hatch.Color = 0  # 黑色
                    hatch.AppendOuterLoop(inner_polyline)
                    hatch.Evaluate()
                except Exception as e:
                    logger.warning(f"填充探井内部失败: {str(e)}")
                
                # 绘制探井内部的垂直白色线条
                line_spacing = well_width / 10  # 10条垂直线条
                start_x = left_x + line_spacing
                
                for i in range(8):
                    line_x = start_x + i * line_spacing
                    line_start = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [line_x, drill['top_y'], 0])
                    line_end = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [line_x, drill['bottom_y'], 0])
                    v_line = model.AddLine(line_start, line_end)
                    v_line.Layer = "Geotech_ZuanKong"
                    v_line.Color = 7  # 白色
                    v_line.Linetype = "CONTINUOUS"  # 实线
            else:
                # 绘制普通钻孔垂直线（使用多义线，线宽0.7）
                # 多义线顶点：钻孔顶部和底部
                vertices = [
                    drill['x'], drill['top_y'], 0.0,
                    drill['x'], drill['bottom_y'], 0.0
                ]
                
                # 创建多义线
                polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, vertices)
                polyline = model.AddPolyline(polyline_vertices)
                
                # 设置图层和线宽
                polyline.Color = 3  # 绿色
                # 使用图层线宽，不再直接设置ConstantWidth
                try:
                    polyline.Layer = "Geotech_LineWidth_07"  # 0.7mm线宽
                except Exception as e:
                    # 回退到原图层
                    polyline.Layer = "Geotech_ZuanKong"  # 钻孔图层
                    logger.warning(f"设置钻孔线图层失败: {str(e)}")
            
            # 绘制钻孔编号（在上）
            code_text = drill['code']
            code_text_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [drill['x']-5, drill['top_y'] + 15, 0])
            # 设置当前文字样式为仿宋
            original_text_style = doc.ActiveTextStyle
            try:
                doc.ActiveTextStyle = doc.TextStyles.Item("Geotech_FangSong")
            except Exception as e:
                logger.warning(f"无法设置当前文字样式: {str(e)}")
            
            code_text_obj = model.AddText(code_text, code_text_pt, 6)  # 字体大小6毫米
            set_layer_and_style(code_text_obj, "Geotech_WenZi", text_style_map['drill_code'], 0.006)  # 设置图层和文字样式
            code_text_obj.Alignment = 0  # 取消对齐，按坐标标注
            
            # 恢复原始文字样式
            try:
                doc.ActiveTextStyle = original_text_style
            except Exception as e:
                logger.warning(f"无法恢复原始文字样式: {str(e)}")
            
            # 绘制直线，位于钻孔编号和孔口高程的中间
            # 钻孔编号在y=drill['top_y']+15，孔口高程在y=drill['top_y']+5，中间位置为(15+5)/2=10
            line_start = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [drill['x'] - 15, drill['top_y'] + 10, 0])
            line_end = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [drill['x'] + 15, drill['top_y'] + 10, 0])
            line = model.AddLine(line_start, line_end)
            line.Layer = "Geotech_WenZi"  # 文字图层
            # 注意：AutoCAD直线对象不支持ConstantWidth属性，移除线宽设置
            logger.info("AutoCAD直线对象不支持线宽设置，跳过线宽设置")
            
            # 绘制孔口高程（在下，红色）
            elevation_text = f"{drill['elevation']:.2f}m"
            elevation_text_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [drill['x']-5, drill['top_y'] + 5, 0])
            elevation_text_obj = model.AddText(elevation_text, elevation_text_pt, 6)  # 字体大小6毫米
            set_layer_and_style(elevation_text_obj, "Geotech_WenZi", text_style_map['elevation'], 0.006)  # 设置图层和文字样式
            elevation_text_obj.Color = 1  # 红色
            elevation_text_obj.Alignment = 0  # 取消对齐，按坐标标注
            
            # 计算0.3cm对应的CAD单位
            offset_x = drill['x'] + cm_to_m(0.3) * scale_factor  # 钻孔右侧0.3cm处
            
            # 获取当前钻孔的地层数据
            if drill_idx < len(all_strata_lines):
                strata = all_strata_lines[drill_idx]
                
                # 绘制各层层底埋深和层底标高（合并为一个标注）
                for stratum in strata:
                    # 计算文字位置
                    text_y = stratum['bottom_y']  # 层底Y坐标
                    
                    # 绘制层底深度及层底高程，格式：层底深度m(层底高程）
                    depth_elev_text = f"{stratum['bottom_depth']:.2f}m({stratum['bottom_elevation']:.2f})"
                    depth_elev_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [offset_x, text_y-3, 0])
                    depth_elev_text_obj = model.AddText(depth_elev_text, depth_elev_pt, 5)  # 字体大小5毫米
                    set_layer_and_style(depth_elev_text_obj, "Geotech_WenZi", text_style_map['depth'], 0.005)  # 设置图层和文字样式
                    depth_elev_text_obj.Alignment = 0  # 取消对齐，按坐标标注
                    
                    # 绘制地层编号和名称
                    # 从layer_name中提取地层信息
                    layer_name = stratum.get('layer_name', '')
                    if layer_name:
                        if '-' in layer_name:
                            # 分离地层名称和编号
                            name_part, code_part = layer_name.split('-', 1)
                            # 绘制地层名称（删除了地层编号标注）
                            name_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [offset_x, text_y-10, 0])
                            name_text_obj = model.AddText(name_part, name_pt, 5)  # 字体大小5毫米
                            set_layer_and_style(name_text_obj, "Geotech_WenZi", text_style_map['lithology_desc'], 0.005)  # 设置图层和文字样式
                            name_text_obj.Alignment = 0  # 取消对齐，按坐标标注
                        else:
                            # 只有名称没有编号的情况
                            name_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [offset_x, text_y-10, 0])
                            name_text_obj = model.AddText(layer_name, name_pt, 5)  # 字体大小5毫米
                            set_layer_and_style(name_text_obj, "Geotech_WenZi", text_style_map['lithology_desc'], 0.005)  # 设置图层和文字样式
                            name_text_obj.Alignment = 0  # 取消对齐，按坐标标注

        # 在相邻钻孔中间绘制地层编号和名称
        logger.info("在相邻钻孔中间绘制地层编号和名称...")
        
        # 遍历每对相邻钻孔
        for i in range(len(drill_positions) - 1):
            drill1 = drill_positions[i]
            drill2 = drill_positions[i + 1]
            
            # 计算相邻钻孔中间的x坐标
            mid_x = (drill1['x'] + drill2['x']) / 2
            
            # 获取两个钻孔的地层数据
            strata1 = all_strata_lines[i]
            strata2 = all_strata_lines[i + 1]
            
            # 遍历左侧钻孔的每个地层
            for stratum1 in strata1:
                # 查找右侧钻孔对应的地层
                # 从layer_name中提取地层信息
                layer_name1 = stratum1.get('layer_name', '')
                if not layer_name1:
                    continue
                
                # 尝试找到右侧钻孔中对应的地层
                corresponding_stratum = None
                for stratum2 in strata2:
                    layer_name2 = stratum2.get('layer_name', '')
                    if layer_name2 == layer_name1:
                        # 找到对应的地层
                        corresponding_stratum = stratum2
                        break
                
                if corresponding_stratum:
                    # 计算地层中间的y坐标（层底和层顶的中间位置）
                    # 左侧地层的中间y坐标
                    stratum1_mid_y = (stratum1['top_y'] + stratum1['bottom_y']) / 2
                    # 右侧地层的中间y坐标
                    stratum2_mid_y = (corresponding_stratum['top_y'] + corresponding_stratum['bottom_y']) / 2
                    # 取两个中间y坐标的平均值
                    mid_y = (stratum1_mid_y + stratum2_mid_y) / 2
                    
                    # 提取地层编号和名称
                    if '-' in layer_name1:
                        name_part, code_part = layer_name1.split('-', 1)
                        # 绘制地层编号+地层名称，格式：编号+名称
                        stratum_text = f"{code_part}{name_part}"
                    else:
                        # 只有名称没有编号的情况
                        stratum_text = layer_name1
                    
                    # 计算文字位置，在相邻钻孔中间
                    text_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [mid_x, mid_y, 0])
                    
                    # 设置当前文字样式为仿宋
                    original_text_style = doc.ActiveTextStyle
                    try:
                        doc.ActiveTextStyle = doc.TextStyles.Item("Geotech_FangSong")
                    except Exception as e:
                        logger.warning(f"无法设置当前文字样式: {str(e)}")
                    
                    # 绘制地层编号和名称
                    text_obj = model.AddText(stratum_text, text_pt, 5)  # 字体大小5毫米
                    set_layer_and_style(text_obj, "Geotech_WenZi", text_style_map['stratigraphic_code'], 0.005)  # 设置图层和文字样式
                    text_obj.Alignment = 0  # 取消对齐，按坐标标注
                    
                    # 恢复原始文字样式
                    try:
                        doc.ActiveTextStyle = original_text_style
                    except Exception as e:
                        logger.warning(f"无法恢复原始文字样式: {str(e)}")
        
        logger.info("相邻钻孔中间地层编号和名称绘制完成")
        
        # 创建图层并设置线宽
        logger.info("开始创建图层并设置线宽...")
        
        # 定义图层名称和对应的线宽
        layer_line_weights = {
            "Geotech_LineWidth_01": 0.1,  # 细线
            "Geotech_LineWidth_025": 0.25,  # 中细线
            "Geotech_LineWidth_04": 0.4,  # 中线
            "Geotech_LineWidth_05": 0.5,  # 中粗线
            "Geotech_LineWidth_07": 0.7   # 粗线
        }
        
        # 创建图层并设置线宽
        for layer_name, line_weight in layer_line_weights.items():
            try:
                # 检查图层是否已存在
                layer_exists = layer_name in [layer.Name for layer in doc.Layers]
                if not layer_exists:
                    # 创建新图层
                    layer = doc.Layers.Add(layer_name)
                    # 设置线宽 (注意：LineWeight属性使用整数值，1000 = 1.0 mm)
                    layer.LineWeight = int(line_weight * 1000)
                    logger.info(f"已创建图层 {layer_name}，线宽 {line_weight} mm")
                else:
                    logger.info(f"图层 {layer_name} 已存在，跳过创建")
            except Exception as e:
                logger.warning(f"创建图层 {layer_name} 失败: {str(e)}")
        
        logger.info("图层创建完成")
        
        # 创建文字样式
        logger.info("开始创建文字样式...")
        text_style_name = "Geotech_FangSong"
        try:
            # 检查文字样式是否已存在
            text_style_exists = text_style_name in [style.Name for style in doc.TextStyles]
            if not text_style_exists:
                # 创建仿宋文字样式
                text_style = doc.TextStyles.Add(text_style_name)
                text_style.FontName = "仿宋"
                text_style.BigFontName = ""
                text_style.TextSize = 5  # 默认字体大小5毫米
                logger.info(f"已创建文字样式 {text_style_name}，字体：仿宋")
            else:
                logger.info(f"文字样式 {text_style_name} 已存在，跳过创建")
            
            # 设置当前文字样式
            doc.ActiveTextStyle = doc.TextStyles.Item(text_style_name)
            logger.info(f"已将文字样式 {text_style_name} 设置为当前样式")
        except Exception as e:
            logger.warning(f"创建或设置文字样式失败: {str(e)}")
        
        logger.info("文字样式设置完成")
        
        # 6. 绘制底部标注栏
        logger.info("开始绘制底部标注栏...")
        
        # 修改：计算最小孔底高程
        min_bottom_elev = min([drill['elevation'] - drill['final_depth'] for drill in drill_positions])
        
        # 修改：标注栏向下移动至最小孔底高程往下10个cad单位处
        min_bottom_y = top_margin + (min_bottom_elev - min_elevation) * vertical_scale_factor - 10  # 10个CAD单位
        # 标注栏高度改为定值，不随比例尺变化
        table_top_y = min_bottom_y - 20  # 标注栏顶部，固定向下偏移20个CAD单位
        table_bottom_y = table_top_y - 40  # 标注栏底部，固定高度40个CAD单位
        
        # 修改：左侧延伸到标注字体左侧
        # 计算最大标注字体宽度
        max_text_width = 0
        # 估算刻度标注最大宽度
        elevation_step = 10.0  # 默认10米间隔
        if elevation_range < 50:
            elevation_step = 5.0  # 小于50米用5米间隔
        elif elevation_range < 20:
            elevation_step = 2.0  # 小于20米用2米间隔
        # 计算起始和结束高程（向上取整到elevation_step的倍数）
        start_elev = int(max_elevation / elevation_step) * elevation_step
        end_elev = int(min_elevation / elevation_step) * elevation_step
        # 计算最大标注宽度
        current_elev = start_elev
        while current_elev >= end_elev:
            elev_text = f"{current_elev:.0f}"
            # 估算字体宽度，每个字符约3个CAD单位
            text_width = len(elev_text) * 3
            if text_width > max_text_width:
                max_text_width = text_width
            current_elev -= elevation_step
        # 估算标题和坐标说明宽度
        title_text = "高程(m)"
        coord_text = "(黄海高程系)"
        title_width = len(title_text) * 3  # 估算标题宽度
        coord_width = len(coord_text) * 3  # 估算坐标说明宽度
        # 标注栏左侧延伸到最大宽度的左侧
        max_left_extension = max(max_text_width, title_width, coord_width)
        table_left_x = ruler_left_x - max_left_extension - 5  # 延伸到标注字体左侧，预留5个CAD单位间距
        table_right_x = drill_positions[-1]['x']  # 标注栏右边界
        
        # 更新高程立柱底部与标注栏连接
        ruler_bottom_y = table_top_y
        
        # 计算每个钻孔在标注栏中的位置
        table_columns = []
        for drill in drill_positions:
            table_columns.append({
                'x': drill['x'],
                'width': 30  # 每个钻孔列宽固定为30个CAD单位
            })
        
        # 绘制表格外框
        table_vertices = [
            table_left_x, table_top_y, 0.0,
            table_right_x, table_top_y, 0.0,
            table_right_x, table_bottom_y, 0.0,
            table_left_x, table_bottom_y, 0.0,
            table_left_x, table_top_y, 0.0
        ]
        table_polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, table_vertices)
        table_polyline = model.AddPolyline(table_polyline_vertices)
        table_polyline.Color = 1  # 红色
        # 使用图层线宽，不再直接设置ConstantWidth
        try:
            table_polyline.Layer = "Geotech_LineWidth_05"  # 0.5mm线宽
        except Exception as e:
            # 回退到原图层
            table_polyline.Layer = "Geotech_WenZi"
            logger.warning(f"设置标注栏表格线图层失败: {str(e)}")
        
        # 绘制水平分隔线
        row_height = (table_top_y - table_bottom_y) / 3  # 3行：孔深、孔口高程、钻孔间距
        
        for i in range(1, 4):
            line_y = table_top_y - i * row_height
            line_start = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [table_left_x, line_y, 0])
            line_end = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [table_right_x, line_y, 0])
            h_line = model.AddLine(line_start, line_end)
            h_line.Layer = "Geotech_WenZi"
            h_line.Color = 1  # 红色
        
        # 绘制垂直分隔线
        for col in table_columns:
            line_x = col['x']
            line_start = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [line_x, table_top_y, 0])
            line_end = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [line_x, table_bottom_y, 0])
            v_line = model.AddLine(line_start, line_end)
            v_line.Layer = "Geotech_WenZi"
            v_line.Color = 1  # 红色
        
        # 绘制表头
        headers = ["孔深 (m)", "地下水位 (m)", "钻孔间距 (m)"]
        for i, header in enumerate(headers):
            header_y = table_top_y - (i + 0.5) * row_height
            # 表头位置改为固定值，不随比例尺变化
            header_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [table_left_x - 20+20, header_y - 2, 0])
            header_obj = model.AddText(header, header_pt, 5)  # 字体大小5毫米
            header_obj.Layer = "Geotech_WenZi"
            header_obj.Color = 1  # 红色
        
        # 填充表格数据
        for col_idx, drill in enumerate(drill_positions):
            col_x = drill['x']
            
            # 孔深
            depth_text = f"{drill['final_depth']:.2f}"
            depth_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [col_x - 5, table_top_y - 0.5 * row_height - 2, 0])
            depth_obj = model.AddText(depth_text, depth_pt, 4)  # 字体大小4毫米
            depth_obj.Layer = "Geotech_WenZi"
            
            # 稳定水位
            # 检查drill字典中是否有地下水相关数据
            groundwater_elevation = drill.get('groundwater_elevation')
            if groundwater_elevation is None:
                # 尝试从depth_to计算
                if 'groundwater_depth' in drill:
                    groundwater_elevation = drill['elevation'] - drill['groundwater_depth']
                else:
                    groundwater_elevation = drill['elevation']  # 默认使用孔口高程
            
            elevation_text = f"{groundwater_elevation:.2f}"
            elevation_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [col_x - 5, table_top_y - 1.5 * row_height - 2, 0])
            elevation_obj = model.AddText(elevation_text, elevation_pt, 4)  # 字体大小4毫米
            elevation_obj.Layer = "Geotech_WenZi"
            
            # 钻孔间距（只在第二个及以后的钻孔绘制）
            if col_idx > 0:
                prev_drill = drill_positions[col_idx - 1]
                spacing = abs(drill['x'] - prev_drill['x']) / horizontal_scale_factor  # 转换为实际米数
                spacing_text = f"{spacing:.2f}"
                spacing_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [col_x - 5, table_top_y - 2.5 * row_height - 2, 0])
                spacing_obj = model.AddText(spacing_text, spacing_pt, 4)  # 字体大小4毫米
                spacing_obj.Layer = "Geotech_WenZi"
        
        logger.info("底部标注栏绘制完成")
        
        # 5. 绘制左侧立柱
        logger.info("开始绘制左侧立柱...")
        
        # 计算立柱位置
        ruler_x = drill_start_x - cm_to_m(1.5) * scale_factor - 45  # 标尺位置，向左移动45个CAD单位
        
        # 修改：高程立柱宽度设置为5个cad单位
        ruler_left_x = ruler_x - 2.5  # 立柱左边界
        ruler_right_x = ruler_x + 2.5  # 立柱右边界，宽度为5个CAD单位
        
        # 绘制立柱外框
        ruler_top_y = top_margin + (max_elevation - min_elevation) * vertical_scale_factor
        # 修改：高程立柱向下延伸至标注栏顶的位置
        ruler_bottom_y = table_top_y  # 立柱底部与标注栏顶部连接
        
        # 绘制立柱矩形边框
        ruler_vertices = [
            ruler_left_x, ruler_top_y, 0.0,
            ruler_right_x, ruler_top_y, 0.0,
            ruler_right_x, ruler_bottom_y, 0.0,
            ruler_left_x, ruler_bottom_y, 0.0,
            ruler_left_x, ruler_top_y, 0.0
        ]
        ruler_polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, ruler_vertices)
        ruler_polyline = model.AddPolyline(ruler_polyline_vertices)
        ruler_polyline.Color = 1  # 红色
        # 使用图层线宽，不再直接设置ConstantWidth
        try:
            ruler_polyline.Layer = "Geotech_LineWidth_05"  # 0.5mm线宽
        except Exception as e:
            # 回退到原图层
            ruler_polyline.Layer = "Geotech_ZhuZhiBiaoChi"  # 立柱标尺图层
            logger.warning(f"设置立柱标尺线图层失败: {str(e)}")
        
        # 绘制垂直刻度线和高程标注
        # 计算刻度间隔（根据高程范围动态调整）
        elevation_step = 10.0  # 默认10米间隔
        if elevation_range < 50:
            elevation_step = 5.0  # 小于50米用5米间隔
        elif elevation_range < 20:
            elevation_step = 2.0  # 小于20米用2米间隔
        
        # 计算起始和结束高程（向上取整到elevation_step的倍数）
        start_elev = int(max_elevation / elevation_step) * elevation_step
        end_elev = int(min_elevation / elevation_step) * elevation_step
        
        # 绘制刻度线和标注
        current_elev = start_elev
        while current_elev >= end_elev:
            # 计算Y坐标
            y_pos = top_margin + (current_elev - min_elevation) * vertical_scale_factor
            
            # 绘制垂直刻度线
            line_start = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [ruler_left_x, y_pos, 0])
            line_end = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [ruler_right_x, y_pos, 0])
            tick_line = model.AddLine(line_start, line_end)
            tick_line.Layer = "Geotech_ZhuZhiBiaoChi"
            tick_line.Color = 7  # 白色
            
            # 绘制高程标注
            elev_text = f"{current_elev:.0f}"
            text_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [ruler_left_x - cm_to_m(1.0) * scale_factor, y_pos - 2, 0])
            elev_text_obj = model.AddText(elev_text, text_pt, 5)  # 字体大小5毫米
            elev_text_obj.Layer = "Geotech_WenZi"
            elev_text_obj.Alignment = 0  # 左对齐
            
            # 下一个刻度
            current_elev -= elevation_step
        
        # 绘制立柱标题
        title_text = "高程 (m)"
        title_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [ruler_left_x - cm_to_m(2.5) * scale_factor, ruler_top_y + 10, 0])
        title_obj = model.AddText(title_text, title_pt, 6)  # 字体大小6毫米
        title_obj.Layer = "Geotech_WenZi"
        title_obj.Color = 1  # 红色
        
        # 绘制坐标系统说明
        coord_text = "(黄海高程系)"
        coord_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [ruler_left_x - cm_to_m(2.5) * scale_factor, ruler_top_y + 3, 0])
        coord_obj = model.AddText(coord_text, coord_pt, 5)  # 字体大小5毫米
        coord_obj.Layer = "Geotech_WenZi"
        coord_obj.Color = 1  # 红色
        
        logger.info("左侧立柱绘制完成")
        # 7. 绘制地层连线和填充   删除以后代码
        
        
        # 实现动态规划地层匹配函数
        def dynamic_programming_match(drill_strata1, drill_strata2):
            """
            使用动态规划算法匹配两个钻孔的地层
            
            Args:
                drill_strata1: 左侧钻孔的地层列表
                drill_strata2: 右侧钻孔的地层列表
                
            Returns:
                list: 匹配结果列表，每个元素是(s1, s2, action)三元组，
                      s1和s2是匹配的地层，action是'match'、's1_missing'或's2_missing'
            """
            logger.info("开始执行动态规划地层匹配")
            
            m = len(drill_strata1)
            n = len(drill_strata2)
            
            # 初始化DP表，用于存储匹配路径
            dp = [[0] * (n + 1) for _ in range(m + 1)]
            path = [[None] * (n + 1) for _ in range(m + 1)]
            
            # 定义匹配分数计算函数
            def calculate_score(s1, s2):
                """
                计算两个地层的匹配分数
                
                Args:
                    s1: 左侧地层
                    s2: 右侧地层
                    
                Returns:
                    float: 匹配分数，0-1之间
                """
                if not s1 or not s2:
                    return 0.0
                
                # 提取地层名称（去除序号）
                base_s1_name = s1['layer_name'].split('-')[0] if '-' in s1['layer_name'] else s1['layer_name']
                base_s2_name = s2['layer_name'].split('-')[0] if '-' in s2['layer_name'] else s2['layer_name']
                
                # 计算名称匹配分数
                name_score = 0.7 if base_s1_name == base_s2_name else 0
                
                # 计算层位匹配分数
                layer_score = 0.2 if s1['layer_name'] == s2['layer_name'] else 0
                
                # 计算顺序匹配分数
                next_s1_name = drill_strata1[drill_strata1.index(s1)+1]['layer_name'] if drill_strata1.index(s1)+1 < len(drill_strata1) else ""
                next_s2_name = drill_strata2[drill_strata2.index(s2)+1]['layer_name'] if drill_strata2.index(s2)+1 < len(drill_strata2) else ""
                next_base_s1_name = next_s1_name.split('-')[0] if '-' in next_s1_name else next_s1_name
                next_base_s2_name = next_s2_name.split('-')[0] if '-' in next_s2_name else next_s2_name
                order_score = 0.1 if next_base_s1_name == next_base_s2_name else 0
                
                total_score = name_score + layer_score + order_score
                logger.info(f"地层 {s1['layer_name']} 与 {s2['layer_name']} 匹配分数: {total_score:.2f}")
                return total_score
            
            # 初始化DP表的第一行和第一列
            for i in range(1, m + 1):
                dp[i][0] = dp[i-1][0] + 0.5  # 左侧地层缺失，惩罚0.5
                path[i][0] = (i-1, 0, 's1_missing')
            
            for j in range(1, n + 1):
                dp[0][j] = dp[0][j-1] + 0.5  # 右侧地层缺失，惩罚0.5
                path[0][j] = (0, j-1, 's2_missing')
            
            # 填充DP表
            for i in range(1, m + 1):
                for j in range(1, n + 1):
                    s1 = drill_strata1[i-1]
                    s2 = drill_strata2[j-1]
                    
                    # 计算三种可能的路径分数
                    match_score = dp[i-1][j-1] + calculate_score(s1, s2)
                    s1_missing_score = dp[i-1][j] + 0.5  # 左侧地层缺失，惩罚0.5
                    s2_missing_score = dp[i][j-1] + 0.5  # 右侧地层缺失，惩罚0.5
                    
                    # 选择最优路径
                    if match_score >= s1_missing_score and match_score >= s2_missing_score:
                        dp[i][j] = match_score
                        path[i][j] = (i-1, j-1, 'match')
                    elif s1_missing_score >= match_score and s1_missing_score >= s2_missing_score:
                        dp[i][j] = s1_missing_score
                        path[i][j] = (i-1, j, 's1_missing')
                    else:
                        dp[i][j] = s2_missing_score
                        path[i][j] = (i, j-1, 's2_missing')
            
            # 回溯路径，获取匹配结果
            result = []
            i, j = m, n
            
            while i > 0 or j > 0:
                if not path[i][j]:
                    break
                
                prev_i, prev_j, action = path[i][j]
                
                if action == 'match':
                    s1 = drill_strata1[i-1]
                    s2 = drill_strata2[j-1]
                    result.append((s1, s2, action))
                elif action == 's1_missing':
                    s1 = drill_strata1[i-1]
                    result.append((s1, None, action))
                elif action == 's2_missing':
                    s2 = drill_strata2[j-1]
                    result.append((None, s2, action))
                
                i, j = prev_i, prev_j
            
            # 反转结果，使其按照地层顺序排列
            result.reverse()
            
            logger.info(f"动态规划地层匹配完成，匹配结果数量: {len(result)}")
            return result
        
        # 实现处理单侧尖灭的函数
        def handle_unilateral_pinchout(doc, model, left_hole, right_hole, stratum, is_left_to_right, depth_sequence, min_elevation, top_margin, vertical_scale_factor, hatch_mapping):
            """
            处理单侧尖灭（左尖灭或右尖灭）
            
            Args:
                doc: AutoCAD文档对象
                model: AutoCAD模型空间对象
                left_hole: 左侧钻孔数据
                right_hole: 右侧钻孔数据
                stratum: 需要尖灭的地层数据
                is_left_to_right: 是否从左向右尖灭（True: 右侧地层在左侧缺失，向左尖灭；False: 左侧地层在右侧缺失，向右尖灭）
                depth_sequence: 深度序列
                min_elevation: 最小高程
                top_margin: 顶部边距
                vertical_scale_factor: 垂直缩放因子
                hatch_mapping: 填充映射
            """
            logger.info(f"开始处理单侧尖灭: 地层{stratum['stratum_name']}-{stratum['layer_name']}, 尖灭方向: {'左' if is_left_to_right else '右'}")
            
            # 计算钻孔间距
            drill_spacing = abs(right_hole['x'] - left_hole['x'])
            
            # 根据尖灭方向确定尖灭线的起点和终点钻孔
            if is_left_to_right:
                # 从右向左尖灭：右侧地层在左侧缺失
                start_hole = right_hole
                end_hole = left_hole
            else:
                # 从左向右尖灭：左侧地层在右侧缺失
                start_hole = left_hole
                end_hole = right_hole
            
            # 计算尖灭点位置（相邻钻孔间距1/3处）
            taper_distance = drill_spacing / 3
            
            if is_left_to_right:
                # 向左尖灭：尖灭点在右侧钻孔左侧1/3间距处
                taper_x = start_hole['x'] - taper_distance
            else:
                # 向右尖灭：尖灭点在左侧钻孔右侧1/3间距处
                taper_x = start_hole['x'] + taper_distance
            
            # 计算地层的层顶和层底Y坐标
            # 直接使用当前地层的层顶和层底高程，不考虑上下层土层
            top_y = top_margin + (stratum['top_elevation'] - min_elevation) * vertical_scale_factor
            bottom_y = top_margin + (stratum['bottom_elevation'] - min_elevation) * vertical_scale_factor
            
            # 计算尖灭点Y坐标，使两条直线相交于尖灭点
            taper_y = (top_y + bottom_y) / 2
            
            # 绘制尖灭线
            # 层顶到尖灭点的直线
            line1_vertices = [
                start_hole['x'], top_y, 0,
                taper_x, taper_y, 0
            ]
            line1 = model.AddPolyline(win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, line1_vertices))
            line1.Color = 5  # 蓝色
            line1.Linetype = "CONTINUOUS"  # 实线
            try:
                line1.Layer = "Geotech_DiCengLianXian"  # 地层连线图层
                logger.info(f"成功绘制{stratum['stratum_name']}-{stratum['layer_name']}层顶尖灭线")
            except Exception as e:
                logger.warning(f"设置尖灭线上侧图层失败: {str(e)}")
            
            # 层底到尖灭点的直线
            line2_vertices = [
                start_hole['x'], bottom_y, 0,
                taper_x, taper_y, 0
            ]
            line2 = model.AddPolyline(win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, line2_vertices))
            line2.Color = 5  # 蓝色
            line2.Linetype = "CONTINUOUS"  # 实线
            try:
                line2.Layer = "Geotech_DiCengLianXian"  # 地层连线图层
                logger.info(f"成功绘制{stratum['stratum_name']}-{stratum['layer_name']}层底尖灭线")
            except Exception as e:
                logger.warning(f"设置尖灭线下侧图层失败: {str(e)}")
            
            # 在尖灭线处理中添加填充逻辑
            # 计算填充边界点
            fill_points = [
                (start_hole['x'], top_y),
                (taper_x, taper_y),
                (start_hole['x'], bottom_y),
                (start_hole['x'], top_y)  # 闭合
            ]
            
            # 尝试获取填充参数
            hatch_params = None
            # 方式1：尝试使用layer_name匹配
            if stratum['layer_name'] in hatch_mapping:
                hatch_params = hatch_mapping[stratum['layer_name']]
                logger.info(f"通过layer_name={stratum['layer_name']}找到填充参数")
            
            # 方式2：尝试使用stratum_name匹配
            if not hatch_params and stratum['stratum_name'] in hatch_mapping:
                hatch_params = hatch_mapping[stratum['stratum_name']]
                logger.info(f"通过stratum_name={stratum['stratum_name']}找到填充参数")
            
            # 方式3：使用默认填充参数
            if not hatch_params:
                logger.info(f"未找到地层填充参数，使用默认填充参数")
                # 使用默认填充参数，确保每个地层都能被填充
                hatch_params = {
                    "pattern_file": "",  # 空字符串表示使用默认图案
                    "scale": 1.0,
                    "angle": 0.0
                }
            
            # 应用填充
            logger.info(f"准备调用apply_hatch_to_stratum函数，填充参数：{hatch_params}")
            try:
                success = self.apply_hatch_to_stratum(doc, model, stratum['layer_name'], fill_points, hatch_params)
                if success:
                    logger.info(f"成功为尖灭地层{stratum['stratum_name']}-{stratum['layer_name']}应用填充")
                else:
                    logger.warning(f"为尖灭地层{stratum['stratum_name']}-{stratum['layer_name']}应用填充失败")
            except Exception as e:
                logger.error(f"调用apply_hatch_to_stratum函数失败: {str(e)}")
                import traceback
                logger.error(f"填充错误堆栈：{traceback.format_exc()}")
        
        # 跳过重复的数据库查询，使用函数开头的查询结果
        logger.info("跳过重复的数据库查询，使用函数开头的查询结果")
        # 直接使用函数开头查询到的connection_data，不重新查询
        
        # 打印关键信息，确保能够追踪执行流程
        logger.info(f"=== 绘制地层连线和填充关键信息 ===")
        logger.info(f"connection_data内容: {connection_data}")
        logger.info(f"initial_connection_data内容: {initial_connection_data}")
        logger.info(f"是否有连线数据: {bool(connection_data or initial_connection_data)}")
        logger.info(f"connection_data长度: {len(connection_data)}")
        logger.info(f"initial_connection_data长度: {len(initial_connection_data)}")
        logger.info(f"drill_positions长度: {len(drill_positions)}")
        logger.info(f"all_strata_lines长度: {len(all_strata_lines)}")
        logger.info(f"hatch_mapping包含 {len(hatch_mapping)} 个填充映射")
        
        # 简化检查逻辑
        use_database_connections = len(connection_data) > 0
        if use_database_connections:
            logger.info("=== 开始使用数据库连线数据绘制地层连线 ===")
            logger.info(f"共找到 {len(connection_data)} 条数据库连线数据")
            
            # 构建钻孔位置快速查找字典
            drill_dict = {}
            for drill in drill_positions:
                # 同时使用数据库ID和钻孔编号作为键
                drill_dict[drill['id']] = drill
                if 'code' in drill:
                    drill_dict[drill['code']] = drill
                if 'point_code' in drill:
                    drill_dict[drill['point_code']] = drill
                # 支持字符串和整数类型的钻孔ID
                if isinstance(drill['id'], int):
                    drill_dict[str(drill['id'])] = drill
                else:
                    try:
                        drill_dict[int(drill['id'])] = drill
                    except (ValueError, TypeError):
                        pass
            
            # 构建地层快速查找字典
            stratum_dict = {}
            for drill_idx, drill in enumerate(drill_positions):
                # 使用多种键构建地层查找
                drill_id = drill['id']
                drill_code = drill.get('code') or drill.get('point_code') or str(drill_id)
                
                # 为钻孔添加多种键，确保能匹配数据库中的drill_from_id和drill_to_id
                drill_keys = [drill_id, drill_code, str(drill_id)]
                for key in drill_keys:
                    if key not in stratum_dict:
                        stratum_dict[key] = {}
                
                if drill_idx < len(all_strata_lines):
                    drill_strata = all_strata_lines[drill_idx]
                    # 获取钻孔的地面高程
                    ground_elevation = drill.get('ground_elevation', drill.get('elevation', 0))
                    
                    for stratum in drill_strata:
                        stratum_id = stratum['stratum_id']
                        layer_name = stratum['layer_name']
                        stratum_name = stratum['stratum_name']
                        
                        # 构建数据库中存储的stratum_id格式："地层名称-层名称"（如"粉质粘土-②"）
                        db_stratum_id = f"{stratum_name}-{layer_name}"
                        
                        # 计算bottom_depth：地面高程 - 底部高程
                        bottom_depth = ground_elevation - stratum['bottom_elevation']
                        top_depth = ground_elevation - stratum['top_elevation']
                        
                        # 构建地层信息字典，包含bottom_depth字段
                        stratum_info = {
                            'top_elev': stratum['top_elevation'],
                            'bottom_elev': stratum['bottom_elevation'],
                            'layer_name': layer_name,
                            'stratum_name': stratum_name,
                            'stratum_id': stratum_id,
                            'db_stratum_id': db_stratum_id,
                            'bottom_depth': bottom_depth,
                            'top_depth': top_depth
                        }
                        
                        # 为当前钻孔的所有可能键添加地层信息
                        # 使用多种键来确保匹配成功
                        for drill_key in drill_keys:
                            # 添加多种查找方式，确保能匹配数据库中的stratum_id
                            stratum_dict[drill_key][db_stratum_id] = stratum_info  # 使用数据库格式的stratum_id
                            stratum_dict[drill_key][stratum_id] = stratum_info    # 使用原有的stratum_id
                            stratum_dict[drill_key][layer_name] = stratum_info     # 使用层名称
                            stratum_dict[drill_key][stratum_name] = stratum_info   # 使用地层名称
                            stratum_dict[drill_key][f"{stratum_name}-{layer_name}"] = stratum_info  # 确保使用连字符格式
                            
                            # 确保支持带空格的stratum_id
                            stratum_dict[drill_key][db_stratum_id.strip()] = stratum_info
                            stratum_dict[drill_key][stratum_id.strip()] = stratum_info
                            stratum_dict[drill_key][layer_name.strip()] = stratum_info
                            stratum_dict[drill_key][stratum_name.strip()] = stratum_info
            
            # 构建比例尺参数
            scale_params = {
                'h_scale': horizontal_scale,  # 水平比例尺（原始值）
                'v_scale': vertical_scale,  # 垂直比例尺（原始值）
                'margin': top_margin,  # 边距
                'max_elevation': max_elevation,  # 最大高程
                'min_elevation': min_elevation,  # 最小高程
                'project_id': project_id,  # 添加project_id
                'profile_id': profile_id  # 添加profile_id
            }
            
            # 调用新函数，在CAD中使用同样的方法连接地层线
            logger.info("调用新函数draw_autocad_lines_from_connections绘制地层连线")
            stratum_ranges = self.draw_autocad_lines_from_connections(doc, model, connection_data, drill_dict, stratum_dict, scale_params, hatch_mapping)
            logger.info(f"获取到 {len(stratum_ranges)} 个地层范围信息")
            
            # 获取填充方式
            fill_mode = 0  # 默认满填充
            # 尝试获取填充方式设置
            try:
                # 从GenerateProfileModule实例获取填充方式设置
                if hasattr(self, 'fill_button_group'):
                    fill_mode = self.fill_button_group.checkedId()
            except Exception as e:
                logger.warning(f"获取填充方式失败，使用默认满填充: {str(e)}")
                fill_mode = 0
            
            # 保存填充方式为实例变量，供后续代码使用
            self.current_fill_mode = fill_mode
            
            # 根据填充方式选择不同的填充逻辑
            if fill_mode == 1:  # 钻孔两侧填充
                logger.info("选择钻孔两侧填充方式，跳过增强地层填充")
                # 直接使用钻孔两侧填充，传递实际的比例尺参数
                fill_success = self.apply_drill_sides_fill(
                    doc, model, drill_positions, all_strata_lines, hatch_mapping,
                    horizontal_scale=horizontal_scale,
                    vertical_scale=vertical_scale,
                    top_margin=top_margin,
                    max_elevation=max_elevation
                )
            else:  # 满填充
                logger.info("开始使用增强地层填充功能")
                # 调用增强的地层填充功能，处理尖灭、缺层情况
                success = self.enhanced_stratum_filling(
                    doc, model, profile_data, drill_positions, all_strata_lines, 
                    hatch_mapping, min_elevation, top_margin, vertical_scale_factor
                )
                
                if success:
                    logger.info("增强地层填充成功完成")
                    fill_success = True
                else:
                    logger.warning("增强地层填充过程中出现问题，尝试备用方案")
                    # 使用改进的地层填充方案 - 基于stratum_connections的连线数据
                    fill_success = self.fill_strata_with_connection_bounds(doc, model, profile_data, hatch_mapping, fill_mode)
                    
                    if fill_success:
                        logger.info("地层填充成功完成")
                    else:
                        logger.warning("地层填充过程中出现问题，尝试备用方案")
                        # 备用方案：使用默认的带尖灭填充方法
                        if stratum_ranges:
                            logger.info("调用fill_strata_with_pinchout方法处理带尖灭的地层填充")
                            self.fill_strata_with_pinchout(doc, model, stratum_ranges, drill_dict, hatch_mapping)
                            fill_success = True
            
            # 新函数已经完成了地层连线绘制，但是还需要执行后续的图案填充等步骤
            logger.info("新函数已完成地层连线绘制和填充，继续执行后续步骤")
            # 不再提前返回，继续执行后续步骤
            # return True
        else:
            # 尝试从数据库加载地层连线数据
            logger.info("尝试从数据库加载地层连线数据")
            try:
                # 获取profile_id
                profile_id = profile_info.get('profile_id') or profile_data.get('profile_id')
                if profile_id:
                    # 调用新函数加载地层连线数据，添加project_id参数
                    connections = self.load_stratum_connections_from_db(profile_id, project_id)
                    if connections:
                        logger.info(f"成功从数据库加载 {len(connections)} 条地层连线数据")
                        # 构建钻孔位置快速查找字典
                        drill_dict = {}
                        for drill in drill_positions:
                            # 同时使用数据库ID和钻孔编号作为键
                            drill_dict[drill['id']] = drill
                            if 'code' in drill:
                                drill_dict[drill['code']] = drill
                            if 'point_code' in drill:
                                drill_dict[drill['point_code']] = drill
                            # 支持字符串和整数类型的钻孔ID
                            if isinstance(drill['id'], int):
                                drill_dict[str(drill['id'])] = drill
                            else:
                                try:
                                    drill_dict[int(drill['id'])] = drill
                                except (ValueError, TypeError):
                                    pass
                        
                        # 构建地层快速查找字典
                        stratum_dict = {}
                        for drill_idx, drill in enumerate(drill_positions):
                            # 使用多种键构建地层查找
                            drill_id = drill['id']
                            drill_code = drill.get('code') or drill.get('point_code') or str(drill_id)
                            
                            # 为钻孔添加多种键，确保能匹配数据库中的drill_from_id和drill_to_id
                            drill_keys = [drill_id, drill_code, str(drill_id)]
                            for key in drill_keys:
                                if key not in stratum_dict:
                                    stratum_dict[key] = {}
                            
                            if drill_idx < len(all_strata_lines):
                                drill_strata = all_strata_lines[drill_idx]
                                # 获取钻孔的地面高程
                                ground_elevation = drill.get('ground_elevation', drill.get('elevation', 0))
                                
                                for stratum in drill_strata:
                                    stratum_id = stratum['stratum_id']
                                    layer_name = stratum['layer_name']
                                    stratum_name = stratum['stratum_name']
                                    
                                    # 构建数据库中存储的stratum_id格式："地层名称-层名称"（如"粉质粘土-②"）
                                    db_stratum_id = f"{stratum_name}-{layer_name}"
                                    
                                    # 计算bottom_depth：地面高程 - 底部高程
                                    bottom_depth = ground_elevation - stratum['bottom_elevation']
                                    top_depth = ground_elevation - stratum['top_elevation']
                                    
                                    # 构建地层信息字典，包含bottom_depth字段
                                    stratum_info = {
                                        'top_elev': stratum['top_elevation'],
                                        'bottom_elev': stratum['bottom_elevation'],
                                        'layer_name': layer_name,
                                        'stratum_name': stratum_name,
                                        'stratum_id': stratum_id,
                                        'db_stratum_id': db_stratum_id,
                                        'bottom_depth': bottom_depth,
                                        'top_depth': top_depth
                                    }
                                    
                                    # 为当前钻孔的所有可能键添加地层信息
                                    # 使用多种键来确保匹配成功
                                    for drill_key in drill_keys:
                                        # 添加多种查找方式，确保能匹配数据库中的stratum_id
                                        stratum_dict[drill_key][db_stratum_id] = stratum_info  # 使用数据库格式的stratum_id
                                        stratum_dict[drill_key][stratum_id] = stratum_info    # 使用原有的stratum_id
                                        stratum_dict[drill_key][layer_name] = stratum_info     # 使用层名称
                                        stratum_dict[drill_key][stratum_name] = stratum_info   # 使用地层名称
                                        stratum_dict[drill_key][f"{stratum_name}-{layer_name}"] = stratum_info  # 确保使用连字符格式
                                        
                                        # 确保支持带空格的stratum_id
                                        stratum_dict[drill_key][db_stratum_id.strip()] = stratum_info
                                        stratum_dict[drill_key][stratum_id.strip()] = stratum_info
                                        stratum_dict[drill_key][layer_name.strip()] = stratum_info
                                        stratum_dict[drill_key][stratum_name.strip()] = stratum_info
                        
                        # 构建比例尺参数
                        scale_params = {
                            'h_scale': horizontal_scale,  # 水平比例尺
                            'v_scale': vertical_scale,  # 垂直比例尺
                            'margin': top_margin,  # 边距
                            'max_elevation': max_elevation  # 最大高程
                        }
                        
                        # 调用新函数绘制地层连线
                        logger.info("调用新函数draw_autocad_lines_from_connections绘制地层连线")
                        stratum_ranges = self.draw_autocad_lines_from_connections(doc, model, connections, drill_dict, stratum_dict, scale_params, hatch_mapping)
                        logger.info(f"获取到 {len(stratum_ranges)} 个地层范围信息")
                        
                        # 获取填充方式
                        fill_mode = 0  # 默认满填充
                        # 尝试获取填充方式设置
                        try:
                            if hasattr(self, 'fill_button_group'):
                                fill_mode = self.fill_button_group.checkedId()
                        except Exception as e:
                            logger.warning(f"获取填充方式失败，使用默认满填充: {str(e)}")
                            fill_mode = 0
                        
                        # 保存填充方式为实例变量，供后续代码使用
                        self.current_fill_mode = fill_mode
                        
                        if fill_mode == 1:  # 钻孔两侧各50个单位宽度填充
                            logger.info("开始执行钻孔两侧填充")
                            # 调用钻孔两侧填充方法，传递实际的比例尺参数
                            fill_success = self.apply_drill_sides_fill(
                                doc, model, drill_positions, all_strata_lines, hatch_mapping,
                                horizontal_scale=horizontal_scale,
                                vertical_scale=vertical_scale,
                                top_margin=top_margin,
                                max_elevation=max_elevation
                            )
                            if fill_success:
                                logger.info("钻孔两侧填充成功完成")
                            else:
                                logger.warning("钻孔两侧填充失败，尝试使用连线边界填充")
                                # 备用方案：使用连线边界填充，传递正确的fill_mode参数
                                fill_success = self.fill_strata_with_connection_bounds(doc, model, profile_data, hatch_mapping, fill_mode)
                                
                                if fill_success:
                                    logger.info("地层填充成功完成")
                                else:
                                    logger.warning("地层填充过程中出现问题，尝试备用方案")
                                    # 备用方案：使用默认的带尖灭填充方法
                                    if stratum_ranges:
                                        logger.info("调用fill_strata_with_pinchout方法处理带尖灭的地层填充")
                                        self.fill_strata_with_pinchout(doc, model, stratum_ranges, drill_dict, hatch_mapping)
                                        
                                        # 新函数已经完成了地层连线绘制和填充，继续执行后续步骤
                                        logger.info("新函数已完成地层连线绘制和填充，继续执行后续步骤")  
                                        # 不再提前返回，继续执行后续步骤
                                        # return True
                        else:  # 满填充，全部地层进行填充
                            # 使用改进的地层填充方案 - 基于stratum_connections的连线数据
                            logger.info("开始使用连线边界进行地层填充")
                            fill_success = self.fill_strata_with_connection_bounds(doc, model, profile_data, hatch_mapping, fill_mode)
                            
                            if fill_success:
                                logger.info("地层填充成功完成")
                            else:
                                logger.warning("地层填充过程中出现问题，尝试备用方案")
                                # 备用方案：使用默认的带尖灭填充方法
                                if stratum_ranges:
                                    logger.info("调用fill_strata_with_pinchout方法处理带尖灭的地层填充")
                                    self.fill_strata_with_pinchout(doc, model, stratum_ranges, drill_dict, hatch_mapping)
                                    
                                    # 新函数已经完成了地层连线绘制和填充，继续执行后续步骤
                                    logger.info("新函数已完成地层连线绘制和填充，继续执行后续步骤")  
                                    # 不再提前返回，继续执行后续步骤
                                    # return True
                    else:
                        logger.info("数据库中没有找到该剖面线的地层连线数据")
                else:
                    logger.info("未获取到有效的profile_id，无法从数据库加载地层连线数据")
            except Exception as e:
                logger.error(f"加载地层连线数据失败: {str(e)}")
                import traceback
                logger.error(f"错误堆栈: {traceback.format_exc()}")
            
            # 原有连线绘制逻辑已删除，仅保留新的连线绘制逻辑
            logger.info("原有连线绘制逻辑已删除，仅保留新的连线绘制逻辑")
            # 继续执行后续步骤
            
            # 这里需要实现按照数据库连线数据绘制连线的逻辑
            # 首先需要将钻孔位置和地层数据与连线数据关联
            drill_dict = {}
            for drill in drill_positions:
                # 同时使用数据库ID和钻孔编号作为键
                drill_dict[drill['id']] = drill
                
                # 支持point_code字段（钻孔编号）
                if 'point_code' in drill:
                    drill_dict[drill['point_code']] = drill
                
                # 支持code字段（钻孔编号）
                if 'code' in drill:
                    drill_dict[drill['code']] = drill
                
                # 确保钻孔编号在drill_dict中
                drill_code = drill.get('code') or drill.get('point_code')
                if drill_code:
                    drill_dict[drill_code] = drill
                    logger.info(f"添加钻孔编号到drill_dict: {drill_code} -> drill_id: {drill['id']}")
                
                # 同时支持字符串和整数类型的钻孔ID
                if isinstance(drill['id'], int):
                    drill_dict[str(drill['id'])] = drill
                else:
                    try:
                        drill_dict[int(drill['id'])] = drill
                    except (ValueError, TypeError):
                        pass
            
            # 调试：打印drill_dict的键
            logger.info(f"drill_dict包含的键: {list(drill_dict.keys())}")
            
            # 构建地层快速查找字典，参考剖面图窗口的实现方式
            logger.info("构建地层快速查找字典...")
            stratum_dict = {}
            for drill_idx, drill in enumerate(drill_positions):
                # 使用钻孔编号作为键
                drill_code = drill.get('point_code') or drill.get('code') or str(drill['id'])
                stratum_dict[drill_code] = {}
                drill_strata = all_strata_lines[drill_idx]
                for stratum in drill_strata:
                    # 为每个地层ID、层名称、地层名称创建索引
                    stratum_dict[drill_code][stratum['stratum_id']] = stratum
                    stratum_dict[drill_code][stratum['layer_name']] = stratum
                    stratum_dict[drill_code][stratum['stratum_name']] = stratum
                    # 也可以添加复合键
                    composite_key = f"{stratum['stratum_name']}_{stratum['layer_name']}"
                    stratum_dict[drill_code][composite_key] = stratum
            logger.info(f"地层快速查找字典构建完成，包含 {len(stratum_dict)} 个钻孔的地层数据")
            
            # 绘制连线
            logger.info(f"开始遍历连线数据，共 {len(connection_data)} 条")
            for i, connection in enumerate(connection_data):
                try:
                    logger.info(f"处理连线 {i+1}/{len(connection_data)}")
                    logger.info(f"连线数据内容: {connection}")
                    
                    # 获取连线的起点和终点钻孔
                    drill_from_id = connection.get('drill_from_id')
                    drill_to_id = connection.get('drill_to_id')
                    
                    logger.info(f"处理连线：drill_from_id={drill_from_id}, drill_to_id={drill_to_id}, stratum_id={connection.get('stratum_id')}")
                    logger.info(f"drill_dict包含的键：{list(drill_dict.keys())}")
                    
                    if drill_from_id and drill_to_id:
                        # 双边连线
                        # 确保使用正确的类型查找，支持字符串和整数类型
                        drill_from = None
                        drill_to = None
                        
                        # 尝试直接查找
                        if drill_from_id in drill_dict:
                            drill_from = drill_dict[drill_from_id]
                        elif isinstance(drill_from_id, str):
                            # 尝试转换为整数查找
                            try:
                                drill_from = drill_dict[int(drill_from_id)]
                            except (ValueError, TypeError, KeyError):
                                pass
                        elif isinstance(drill_from_id, int):
                            # 尝试转换为字符串查找
                            try:
                                drill_from = drill_dict[str(drill_from_id)]
                            except (KeyError):
                                pass
                        
                        # 对drill_to_id执行相同的查找逻辑
                        if drill_to_id in drill_dict:
                            drill_to = drill_dict[drill_to_id]
                        elif isinstance(drill_to_id, str):
                            try:
                                drill_to = drill_dict[int(drill_to_id)]
                            except (ValueError, TypeError, KeyError):
                                pass
                        elif isinstance(drill_to_id, int):
                            try:
                                drill_to = drill_dict[str(drill_to_id)]
                            except (KeyError):
                                pass
                        
                        if drill_from and drill_to:
                            
                            # 根据from_type和to_type确定连线位置
                            from_type = connection.get('from_type', 'top')
                            to_type = connection.get('to_type', 'top')
                            
                            # 获取对应地层
                            stratum_id = connection.get('stratum_id')
                            
                            # 查找对应的地层
                            from_stratum = None
                            to_stratum = None
                            # 获取连线数据中的地层层序
                            stratum_order = connection.get('stratum_order', 1)
                            stratum_order2 = connection.get('stratum_order2', 1)  # 使用stratum_order2匹配右侧孔的层序
                            
                            # 遍历所有钻孔，查找匹配的地层
                            for drill_idx, drill in enumerate(drill_positions):
                                # 获取当前钻孔的所有地层
                                drill_strata = all_strata_lines[drill_idx]
                                
                                # 确保比较时类型一致
                                # 使用钻孔编号（point_code或code）而不是数据库ID进行匹配
                                current_drill_code = drill.get('point_code') or drill.get('code') or str(drill['id'])
                                drill_from_id_str = str(drill_from_id)
                                drill_to_id_str = str(drill_to_id)
                                
                                if current_drill_code == drill_from_id_str:
                                    # 查找起始钻孔的地层
                                    for stratum in drill_strata:
                                        # 只使用严格的精确匹配，与剖面图窗口保持一致
                                        if stratum['stratum_id'] == stratum_id:
                                            # 检查地层序号是否匹配（必须匹配）
                                            if stratum.get('stratum_order', 1) == stratum_order:
                                                from_stratum = stratum
                                                break
                                elif current_drill_code == drill_to_id_str:
                                    # 查找目标钻孔的地层
                                    for stratum in drill_strata:
                                        # 只使用严格的精确匹配，与剖面图窗口保持一致
                                        if stratum['stratum_id'] == stratum_id:
                                            # 检查地层序号是否匹配（必须匹配）
                                            # 对于目标钻孔，使用stratum_order2匹配右侧孔的层序，与draw_autocad_lines_from_connections逻辑一致
                                            if stratum.get('stratum_order', 1) == stratum_order2:
                                                to_stratum = stratum
                                                break
                                
                                if from_stratum and to_stratum:
                                    break
                            
                            # 移除模糊匹配逻辑，只使用严格的精确匹配，与剖面图窗口保持一致
                                                    
                            if from_stratum and to_stratum:
                                # 根据连接类型绘制连线，完全复制剖面图窗口逻辑
                                connection_type = connection.get('connection_type')
                                
                                logger.info(f"根据连接类型{connection_type}绘制连线")
                                
                                # 计算连线的起点和终点坐标
                                if connection_type in ['bottom_to_top']:
                                    # 连接第一个地层柱的层底和第二个地层柱的层顶
                                    from_y = from_stratum['bottom_y']
                                    to_y = to_stratum['top_y']
                                elif connection_type in ['top_to_bottom']:
                                    # 连接第一个地层柱的层顶和第二个地层柱的层底
                                    from_y = from_stratum['top_y']
                                    to_y = to_stratum['bottom_y']
                                elif connection_type in ['top_to_top']:
                                    # 连接第一个地层柱的层顶和第二个地层柱的层顶
                                    from_y = from_stratum['top_y']
                                    to_y = to_stratum['top_y']
                                elif connection_type in ['bottom_to_bottom']:
                                    # 连接第一个地层柱的层底和第二个地层柱的层底
                                    from_y = from_stratum['bottom_y']
                                    to_y = to_stratum['bottom_y']
                                else:
                                    # 默认使用from_type和to_type确定连线位置
                                    if from_type == 'top':
                                        from_y = from_stratum['top_y']
                                    else:
                                        from_y = from_stratum['bottom_y']
                                    
                                    if to_type == 'top':
                                        to_y = to_stratum['top_y']
                                    else:
                                        to_y = to_stratum['bottom_y']
                                
                                # 绘制连线 - 使用Polyline支持线宽
                                line_vertices = [
                                    drill_from['x'], from_y, 0,
                                    drill_to['x'], to_y, 0
                                ]
                                logger.info(f"绘制{connection_type}连线：从({drill_from['x']}, {from_y})到({drill_to['x']}, {to_y})")
                                stratum_line = model.AddPolyline(win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, line_vertices))
                                
                                # 设置连线的基本属性，确保可见
                                stratum_line.Color = 5  # 设置为蓝色，与剖面图窗口一致
                                stratum_line.Linetype = "CONTINUOUS"  # 实线
                                
                                # 尝试设置图层，失败后使用默认图层
                                try:
                                    stratum_line.Layer = "Geotech_DiCengLianXian"  # 地层连线图层
                                    logger.info("成功设置图层为Geotech_DiCengLianXian")
                                    # 线宽通过图层设置，不再直接设置
                                except Exception as e:
                                    logger.warning(f"设置地层连线图层失败，使用默认图层: {str(e)}")
                                
                                # 在连线中间添加编号标注
                                # 计算连线中点坐标
                                mid_x = (drill_from['x'] + drill_to['x']) / 2
                                mid_y = (from_y + to_y) / 2
                                
                                # 使用带圈数字作为编号，如①、②、③
                                # Python中可以使用Unicode编码表示带圈数字
                                circle_numbers = [
                                    '①', '②', '③', '④', '⑤', '⑥', '⑦', '⑧', '⑨', '⑩',
                                    '⑪', '⑫', '⑬', '⑭', '⑮', '⑯', '⑰', '⑱', '⑲', '⑳'
                                ]
                                # 超出20个的话，使用普通数字加括号
                                if i < len(circle_numbers):
                                    number_text = circle_numbers[i]
                                else:
                                    number_text = f'({i+1})'
                                
                                # 创建文本标注
                                text_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [mid_x, mid_y + 5, 0])  # 向上偏移5个单位，避免重叠
                                text = model.AddText(number_text, text_point, 5)  # 字体大小5毫米
                                
                                # 设置文本属性
                                text.Color = 1  # 红色，醒目
                                text.Layer = "Geotech_WenZi"  # 文字图层
                                text.Alignment = 0  # 左对齐，AutoCAD会自动居中
                                
                                logger.info(f"已在连线{number_text}中间添加编号标注")
                        else:
                            logger.warning(f"钻孔ID {drill_from_id}或{drill_to_id}未找到")
                    else:
                        # 尖灭线（只有drill_from_id，没有drill_to_id）
                        drill_from = None
                        
                        # 尝试直接查找
                        if drill_from_id in drill_dict:
                            drill_from = drill_dict[drill_from_id]
                        elif isinstance(drill_from_id, str):
                            # 尝试转换为整数查找
                            try:
                                drill_from = drill_dict[int(drill_from_id)]
                            except (ValueError, TypeError, KeyError):
                                pass
                        elif isinstance(drill_from_id, int):
                            # 尝试转换为字符串查找
                            try:
                                drill_from = drill_dict[str(drill_from_id)]
                            except (KeyError):
                                pass
                        
                        if drill_from:
                            connection_type = connection.get('connection_type')
                            
                            # 查找对应的地层
                            stratum_id = connection.get('stratum_id')
                            from_stratum = None
                            
                            for drill in drill_positions:
                                # 使用钻孔编号（point_code或code）匹配，而不是数据库ID
                                drill_code = drill.get('point_code') or drill.get('code') or str(drill['id'])
                                if drill_code == drill_from_id:
                                    drill_idx = drill_positions.index(drill)
                                    for stratum in all_strata_lines[drill_idx]:
                                        # 只使用严格的精确匹配，与剖面图窗口保持一致
                                        if stratum['stratum_id'] == stratum_id:
                                            # 检查地层序号是否匹配
                                            if 'stratum_order' in stratum and stratum['stratum_order'] != stratum_order:
                                                continue
                                            from_stratum = stratum
                                            break
                                    break
                            
                            if from_stratum:
                                # 绘制尖灭线
                                # 考虑上层土层和下层土层，而不是简单的图层
                                logger.info(f"开始绘制尖灭线，考虑上层和下层土层")
                                
                                # 获取当前地层在钻孔中的索引
                                drill_idx = drill_positions.index(drill_from)
                                current_strata = all_strata_lines[drill_idx]
                                stratum_idx = -1
                                
                                # 查找当前地层在列表中的索引
                                for i, s in enumerate(current_strata):
                                    if s == from_stratum:
                                        stratum_idx = i
                                        break
                                
                                # 绘制尖灭线
                                # 按该层层顶和层底分别绘制一条直线到左侧或右侧，相邻两个钻孔间距1/3相交
                                top_x = drill_from['x']
                                bottom_x = drill_from['x']
                                
                                # 直接使用当前地层的层顶，不考虑上层土层
                                top_y = from_stratum['top_y']
                                logger.info(f"使用当前地层的层顶 {top_y} 绘制尖灭线")
                                
                                # 直接使用当前地层的层底，不考虑下层土层
                                bottom_y = from_stratum['bottom_y']
                                logger.info(f"使用当前地层的层底 {bottom_y} 绘制尖灭线")
                                
                                # 计算相邻钻孔间距
                                adjacent_drill = None
                                min_distance = float('inf')
                                drill_spacing = 30  # 默认间距
                                
                                # 查找相邻钻孔
                                for drill in drill_positions:
                                    if drill['id'] != drill_from['id']:
                                        distance = abs(drill['x'] - drill_from['x'])
                                        if distance < min_distance:
                                            min_distance = distance
                                            adjacent_drill = drill
                                
                                # 使用找到的相邻钻孔间距，否则使用默认值
                                if adjacent_drill:
                                    drill_spacing = min_distance
                                
                                # 计算相交点位置（相邻钻孔间距的1/3）
                                intersection_distance = drill_spacing / 3
                                
                                if connection_type == 'left_taper':
                                    # 左尖灭 - 向左延伸1/3间距
                                    taper_x = drill_from['x'] - intersection_distance
                                    logger.info(f"绘制左尖灭线，相邻钻孔间距: {drill_spacing:.2f}, 延伸距离: {intersection_distance:.2f}")
                                else:
                                    # 右尖灭 - 向右延伸1/3间距
                                    taper_x = drill_from['x'] + intersection_distance
                                    logger.info(f"绘制右尖灭线，相邻钻孔间距: {drill_spacing:.2f}, 延伸距离: {intersection_distance:.2f}")
                                
                                # 绘制尖灭线 - 使用Polyline支持线宽
                                # 上侧边线
                                # 计算尖灭点Y坐标，使两条直线在1/3间距端点相交
                                taper_y = (top_y + bottom_y) / 2
                                
                                # 层顶到尖灭点的直线
                                line1_vertices = [
                                    top_x, top_y, 0,
                                    taper_x, taper_y, 0
                                ]
                                line1 = model.AddPolyline(win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, line1_vertices))
                                line1.Color = 5  # 蓝色，与剖面图窗口一致
                                line1.Linetype = "CONTINUOUS"  # 实线
                                # 直接设置为地层连线图层
                                try:
                                    line1.Layer = "Geotech_DiCengLianXian"  # 地层连线图层
                                    logger.info("成功设置尖灭线上侧图层为Geotech_DiCengLianXian")
                                except Exception as e:
                                    logger.warning(f"设置尖灭线上侧图层失败，使用默认图层: {str(e)}")
                                
                                # 层底到尖灭点的直线
                                line2_vertices = [
                                    bottom_x, bottom_y, 0,
                                    taper_x, taper_y, 0
                                ]
                                line2 = model.AddPolyline(win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, line2_vertices))
                                line2.Color = 5  # 蓝色，与剖面图窗口一致
                                line2.Linetype = "CONTINUOUS"  # 实线
                                # 直接设置为地层连线图层
                                try:
                                    line2.Layer = "Geotech_DiCengLianXian"  # 地层连线图层
                                    logger.info("成功设置尖灭线下侧图层为Geotech_DiCengLianXian")
                                except Exception as e:
                                    logger.warning(f"设置尖灭线下侧图层失败，使用默认图层: {str(e)}")
                except Exception as e:
                    logger.error(f"绘制地层连线失败: {str(e)}")
            
            logger.info("按照数据库连线数据绘制地层连线完成")
            
            # 检查填充方式，只有满填充时才执行后续的填充操作
            # 获取填充方式，确保变量可用
            fill_mode = getattr(self, 'current_fill_mode', 0)  # 默认满填充
            
            # 如果是钻孔两侧填充，跳过后续的填充操作
            if fill_mode == 1:
                logger.info("选择了钻孔两侧填充方式，跳过数据库连线数据的地层图案填充")
            else:
                logger.info("开始进行数据库连线数据的地层图案填充...")
                
                # 创建图层，用于分离主层和透镜体填充，防止覆盖
                try:
                    if "Geotech_ZhuCeng_TianChong" not in [layer.Name for layer in doc.Layers]:
                        zhu_ceng_layer = doc.Layers.Add("Geotech_ZhuCeng_TianChong")
                        zhu_ceng_layer.Color = 1  # 红色
                    if "Geotech_TouJingTi_TianChong" not in [layer.Name for layer in doc.Layers]:
                        tou_jing_ti_layer = doc.Layers.Add("Geotech_TouJingTi_TianChong")
                        tou_jing_ti_layer.Color = 2  # 黄色
                except Exception as e:
                    logger.warning(f"创建填充图层失败: {str(e)}")
                
                # 按照地层进行分组，收集每个地层的所有连线
                stratum_connections = {}
                for connection in connection_data:
                    stratum_id = connection.get('stratum_id')
                    if stratum_id not in stratum_connections:
                        stratum_connections[stratum_id] = []
                    stratum_connections[stratum_id].append(connection)
                
                # 为每个地层绘制填充
                for stratum_id, connections in stratum_connections.items():
                    logger.info(f"处理地层 {stratum_id} 的图案填充")
                    
                    # 查找所有相关的钻孔和地层数据
                    related_drills = set()
                    for connection in connections:
                        drill_from_id = connection.get('drill_from_id')
                        drill_to_id = connection.get('drill_to_id')
                        if drill_from_id:
                            related_drills.add(str(drill_from_id))
                        if drill_to_id:
                            related_drills.add(str(drill_to_id))
                
                # 将钻孔按x坐标排序，使用钻孔编号匹配，而不是数据库ID
                sorted_drills = []
                for drill in drill_positions:
                    # 获取钻孔编号（point_code或code）
                    drill_code = drill.get('point_code') or drill.get('code')
                    # 检查钻孔编号是否在related_drills中
                    if drill_code in related_drills:
                        sorted_drills.append(drill)
                # 按x坐标排序
                sorted_drills.sort(key=lambda x: x['x'])
                
                if len(sorted_drills) < 2:
                    logger.warning(f"地层 {stratum_id} 相关钻孔不足2个，跳过填充")
                    pass
                
                # 获取每个钻孔中对应的地层数据
                stratum_data = {}
                for drill_idx, drill in enumerate(drill_positions):
                    # 使用钻孔编号（point_code或code）作为键
                    drill_code = drill.get('point_code') or drill.get('code')
                    if drill_code in related_drills:
                        # 尝试从快速查找字典中获取地层
                        if drill_code in stratum_dict:
                            # 尝试直接匹配
                            if stratum_id in stratum_dict[drill_code]:
                                stratum_data[drill_code] = stratum_dict[drill_code][stratum_id]
                            else:
                                # 尝试更灵活的匹配
                                for s_id, stratum in stratum_dict[drill_code].items():
                                    if stratum_id in s_id or \
                                       stratum['layer_name'] in stratum_id or \
                                       stratum['stratum_name'] in stratum_id:
                                        stratum_data[drill_code] = stratum
                                        break
                        else:
                            # 传统查找方式作为备选
                            for stratum in all_strata_lines[drill_idx]:
                                # 尝试多种匹配方式
                                if (
                                    stratum['stratum_id'] == stratum_id or
                                    stratum['layer_name'] == stratum_id or
                                    stratum['stratum_name'] == stratum_id or
                                    f"{stratum['stratum_name']}-{stratum['layer_name']}" == stratum_id or
                                    stratum_id in stratum['stratum_id'] or
                                    stratum['layer_name'] in stratum_id
                                ):
                                    stratum_data[drill_code] = stratum
                                    break
                
                if len(stratum_data) < 2:
                    logger.warning(f"地层 {stratum_id} 相关地层数据不足2个，跳过填充")
                    pass
                
                # 计算闭合区域并填充
                try:
                    # 遍历相邻钻孔，绘制填充
                    for i in range(len(sorted_drills) - 1):
                        current_drill = sorted_drills[i]
                        next_drill = sorted_drills[i + 1]
                        
                        # 使用钻孔编号（point_code或code）作为键
                        current_drill_code = current_drill.get('point_code') or current_drill.get('code')
                        next_drill_code = next_drill.get('point_code') or next_drill.get('code')
                            
                        if current_drill_code in stratum_data and next_drill_code in stratum_data:
                            current_stratum = stratum_data[current_drill_code]
                            next_stratum = stratum_data[next_drill_code]
                            
                            # 获取填充方式
                            fill_mode = 0  # 默认满填充
                            # 尝试获取填充方式设置
                            try:
                                # 从ProfileMapModule实例获取填充方式设置
                                if hasattr(self, 'fill_button_group'):
                                    fill_mode = self.fill_button_group.checkedId()
                            except Exception as e:
                                logger.warning(f"获取填充方式失败，使用默认满填充: {str(e)}")
                                fill_mode = 0
                            
                            # 根据填充方式计算边界点
                            if fill_mode == 1:  # 钻孔两侧各50个单位宽度填充
                                logger.info(f"使用钻孔两侧填充方式，填充范围：钻孔两侧各50个单位")
                                
                                # 计算钻孔两侧边界
                                drill_center_x = current_drill['x']
                                next_drill_center_x = next_drill['x']
                                
                                # 左侧钻孔的左右边界
                                left_drill_left = drill_center_x - 50
                                left_drill_right = drill_center_x + 50
                                
                                # 右侧钻孔的左右边界
                                right_drill_left = next_drill_center_x - 50
                                right_drill_right = next_drill_center_x + 50
                                
                                # 构建边界点，只填充钻孔两侧50个单位范围
                                boundary_points = [
                                    # 左侧钻孔的左侧边界
                                    (left_drill_left, current_stratum['top_y']),
                                    (left_drill_right, current_stratum['top_y']),
                                    (right_drill_left, next_stratum['top_y']),
                                    (right_drill_left, next_stratum['bottom_y']),
                                    (left_drill_right, current_stratum['bottom_y']),
                                    (left_drill_left, current_stratum['bottom_y']),
                                    (left_drill_left, current_stratum['top_y'])  # 闭合
                                ]
                            else:  # 满填充，全部地层进行填充
                                logger.info(f"使用满填充方式，填充全部地层")
                                # 计算完整边界点
                                boundary_points = [
                                    (current_drill['x'], current_stratum['top_y']),
                                    (next_drill['x'], next_stratum['top_y']),
                                    (next_drill['x'], next_stratum['bottom_y']),
                                    (current_drill['x'], current_stratum['bottom_y']),
                                    (current_drill['x'], current_stratum['top_y'])  # 闭合
                                ]
                            
                            # 获取填充参数，添加更详细的日志
                            logger.info(f"   开始获取地层填充参数，地层ID：{stratum_id}")
                            logger.info(f"   当前stratum_data包含 {len(stratum_data)} 个钻孔地层数据")
                            logger.info(f"   当前hatch_mapping包含 {len(hatch_mapping)} 个映射项")
                            
                            # 尝试多种匹配方式获取填充参数
                            hatch_params = None
                            
                            # 方式1：尝试直接使用stratum_id匹配
                            if stratum_id in hatch_mapping:
                                hatch_params = hatch_mapping[stratum_id]
                                logger.info(f"   通过stratum_id={stratum_id}找到填充参数")
                            
                            # 方式2：尝试使用layer_name匹配
                            if not hatch_params:
                                for drill_code, stratum in stratum_data.items():
                                    if stratum['layer_name'] in hatch_mapping:
                                        hatch_params = hatch_mapping[stratum['layer_name']]
                                        logger.info(f"   通过layer_name={stratum['layer_name']}找到填充参数")
                                        break
                            
                            # 方式3：尝试使用stratum_name匹配
                            if not hatch_params:
                                for drill_code, stratum in stratum_data.items():
                                    if stratum['stratum_name'] in hatch_mapping:
                                        hatch_params = hatch_mapping[stratum['stratum_name']]
                                        logger.info(f"   通过stratum_name={stratum['stratum_name']}找到填充参数")
                                        break
                            
                            # 方式4：如果没有找到填充参数，使用默认填充参数
                            if not hatch_params:
                                logger.info(f"   未找到地层 {stratum_id} 的填充参数，使用默认填充参数")
                                # 使用默认填充参数，确保每个地层都能被填充
                                hatch_params = {
                                    "pattern_file": "",  # 空字符串表示使用默认图案
                                    "scale": 1.0,
                                    "angle": 0.0
                                }
                            
                            # 调用填充函数前进行验证
                            logger.info(f"   准备调用apply_hatch_to_stratum函数，填充参数：{hatch_params}")
                            logger.info(f"   当前地层：{stratum_id}")
                            logger.info(f"   当前钻孔：{current_drill_code} -> {next_drill_code}")
                            logger.info(f"   当前地层数据：{current_stratum}")
                            logger.info(f"   下一个地层数据：{next_stratum}")
                            logger.info(f"   边界点：{boundary_points}")
                            
                            # 执行填充边界验证
                            if self.validate_fill_boundary(stratum_id, connections, stratum_data):
                                try:
                                    success = self.apply_hatch_to_stratum(doc, model, stratum_id, boundary_points, hatch_params)
                                    if success:
                                        logger.info(f"   成功为地层 {stratum_id} 应用填充")
                                    else:
                                        logger.warning(f"   为地层 {stratum_id} 应用填充失败")
                                except Exception as e:
                                    logger.error(f"   调用apply_hatch_to_stratum函数失败: {str(e)}")
                                    import traceback
                                    logger.error(f"   填充错误堆栈：{traceback.format_exc()}")
                            else:
                                logger.warning(f"   跳过填充：地层 {stratum_id} 未通过边界验证")
                            
                            # 确保即使填充失败，也能继续处理下一个地层
                except Exception as e:
                    logger.error(f"处理地层 {stratum_id} 填充时出错: {str(e)}", exc_info=True)
            
            logger.info("数据库连线数据的地层图案填充完成")
            logger.info("=== 数据库连线处理流程完成 ===")
            logger.info(f"connection_data内容: {connection_data}")
            logger.info(f"initial_connection_data内容: {initial_connection_data}")


            # 数据库连线处理完成，跳过原方法绘制的地层连线逻辑
            # 但继续执行图案填充和其他逻辑
            logger.info("跳过原方法的地层连线绘制，但继续执行所有地层的图案填充")

        logger.info(f"=== 检查是否跳过原方法绘制 ===")
        logger.info(f"是否有数据库连线数据: {bool(connection_data or initial_connection_data)}")
        logger.info(f"原方法绘制循环将{'' if (connection_data or initial_connection_data) else '不'}被跳过")
        
        # 使用增强的地层填充功能处理所有地层
        logger.info("开始执行增强地层填充功能")
        # 确保所有地层都有正确的坐标数据
        for drill_idx, drill in enumerate(drill_positions):
            if drill_idx < len(all_strata_lines):
                drill_strata = all_strata_lines[drill_idx]
                for stratum in drill_strata:
                    # 计算每个地层的CAD坐标
                    top_y, bottom_y, top_elev, bottom_elev = self.calculate_stratum_y_coordinates(
                        drill, stratum, min_elevation, top_margin, vertical_scale_factor
                    )
                    # 更新地层数据
                    stratum.update({
                        'top_y': top_y,
                        'bottom_y': bottom_y,
                        'top_elevation': top_elev,
                        'bottom_elevation': bottom_elev
                    })
        
        # 调用增强填充功能
        success = self.enhanced_stratum_filling(
            doc, model, profile_data, drill_positions, all_strata_lines,
            hatch_mapping, min_elevation, top_margin, vertical_scale_factor
        )
        
        if success:
            logger.info("地层填充完成")
        else:
            logger.error("地层填充失败")
        
        # 绘制剖面图标题
        logger.info("开始绘制剖面图标题...")
        logger.info(f"ruler_right_x: {ruler_right_x}, drill_positions[-1]['x']: {drill_positions[-1]['x']}")
        logger.info(f"ruler_top_y: {ruler_top_y}")
        profile_title = profile_info.get('profile_title', '工程地质剖面图')
        title_x = (ruler_right_x + drill_positions[-1]['x']) / 2  # 标题居中
        title_y = ruler_top_y + 30  # 标题在立柱上方
        logger.info(f"title_x: {title_x}, title_y: {title_y}")
        title_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [title_x, title_y, 0])
        try:
            title_obj = model.AddText(profile_title, title_pt, 12)  # 字体大小12毫米，确保醒目
            title_obj.Layer = "Geotech_WenZi"
            title_obj.Color = 1  # 红色，确保醒目
            
            logger.info("剖面图标题绘制成功")
        except Exception as e:
            logger.error(f"绘制剖面图标题失败: {str(e)}")
            import traceback
            logger.error(f"绘制标题错误堆栈：{traceback.format_exc()}")
        
        # 绘制比例尺
        logger.info("开始绘制比例尺...")
        scale_x = drill_positions[-1]['x'] - cm_to_m(10.0) * scale_factor  # 比例尺在右侧
        scale_y = table_top_y - cm_to_m(1.0) * scale_factor  # 比例尺在标注栏下方
        logger.info(f"scale_x: {scale_x}, scale_y: {scale_y}")
        # 绘制比例尺线段
        # 为起点和终点分别创建VARIANT对象
        start_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [scale_x, scale_y, 0.0])
        end_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [scale_x + cm_to_m(5.0) * scale_factor, scale_y, 0.0])  # 5cm长度表示实际水平比例尺
        try:
            scale_line = model.AddLine(start_point, end_point)
            scale_line.Layer = "Geotech_WenZi"
            scale_line.Color = 1  # 红色，确保醒目
            logger.info("比例尺线段绘制成功")
            
            # 绘制比例尺标注
            scale_text = f"1:{int(horizontal_scale)}"
            scale_text_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [scale_x + cm_to_m(2.5) * scale_factor, scale_y - 10, 0])
            scale_text_obj = model.AddText(scale_text, scale_text_pt, 6)  # 字体大小6毫米
            scale_text_obj.Layer = "Geotech_WenZi"
            scale_text_obj.Color = 1  # 红色，确保醒目
            # scale_text_obj.Alignment = 1  # 居中对齐
            logger.info("比例尺标注绘制成功")
        except Exception as e:
            logger.error(f"绘制比例尺失败: {str(e)}")
            import traceback
            logger.error(f"绘制比例尺错误堆栈：{traceback.format_exc()}")
        
        # 绘制剖面线标注
        logger.info("开始绘制剖面线标注...")
        logger.info(f"drill_positions: {drill_positions}")
        for i, drill in enumerate(drill_positions):
            # 在每个钻孔上方添加剖面线标注
            if i == 0:
                label_text = "剖面起点"
            elif i == len(drill_positions) - 1:
                label_text = "剖面终点"
            else:
                label_text = f"钻孔{drill['code']}"
            label_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [drill['x'], drill['top_y'] + 25, 0])
            try:
                label_obj = model.AddText(label_text, label_pt, 6)  # 字体大小6毫米
                label_obj.Layer = "Geotech_WenZi"
                label_obj.Color = 1  # 红色，确保醒目
                #label_obj.Alignment = 1  # 居中对齐
                logger.info(f"钻孔{i+1}剖面线标注绘制成功: {label_text}")
            except Exception as e:
                logger.error(f"绘制钻孔{i+1}剖面线标注失败: {str(e)}")
                import traceback
                logger.error(f"绘制剖面线标注错误堆栈：{traceback.format_exc()}")
        
        # 绘制图例
        logger.info("开始绘制图例...")
        legend_x = drill_positions[-1]['x'] + cm_to_m(5.0) * scale_factor  # 图例在右侧钻孔右侧
        legend_y = ruler_top_y - cm_to_m(5.0) * scale_factor  # 图例在立柱上方偏下位置
        logger.info(f"legend_x: {legend_x}, legend_y: {legend_y}")
        legend_title = "图例"
        legend_title_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [legend_x, legend_y, 0])
        try:
            legend_title_obj = model.AddText(legend_title, legend_title_pt, 8)  # 字体大小8毫米，确保醒目
            legend_title_obj.Layer = "Geotech_WenZi"
            legend_title_obj.Color = 1  # 红色，确保醒目
            logger.info("图例标题绘制成功")
        except Exception as e:
            logger.error(f"绘制图例标题失败: {str(e)}")
            import traceback
            logger.error(f"绘制图例标题错误堆栈：{traceback.format_exc()}")
        
        # 绘制图例内容
        legend_item_y = legend_y - 15  # 图例项起始位置
        legend_item_height = 12  # 每个图例项高度
        
        # 收集所有唯一的地层名称
        unique_strata = set()
        for strata in all_strata_lines:
            for stratum in strata:
                unique_strata.add(stratum['full_name'])
        logger.info(f"图例包含 {len(unique_strata)} 个地层")
        
        # 绘制每个图例项
        for i, stratum_name in enumerate(unique_strata):
            item_y = legend_item_y - i * legend_item_height
            logger.info(f"绘制图例项 {i+1}: {stratum_name}, 位置: ({legend_x}, {item_y})")
            
            # 绘制图例矩形
            legend_rect_vertices = [
                legend_x, item_y, 0.0,
                legend_x + 20, item_y, 0.0,
                legend_x + 20, item_y - 10, 0.0,
                legend_x, item_y - 10, 0.0,
                legend_x, item_y, 0.0
            ]
            try:
                # 为AddPolyline方法创建VARIANT对象
                variant_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, legend_rect_vertices)
                legend_rect = model.AddPolyline(variant_vertices)
                legend_rect.Layer = "Geotech_WenZi"
                legend_rect.Color = 1  # 红色边框，确保醒目
                logger.info(f"图例矩形绘制成功")
            except Exception as e:
                logger.error(f"绘制图例矩形失败: {str(e)}")
                import traceback
                logger.error(f"绘制图例矩形错误堆栈：{traceback.format_exc()}")
                # 继续执行，不中断程序
            
            # 绘制地层名称
            stratum_text_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [legend_x + 25, item_y - 5, 0])
            try:
                stratum_text_obj = model.AddText(stratum_name, stratum_text_pt, 6)  # 字体大小6毫米
                stratum_text_obj.Layer = "Geotech_WenZi"
                stratum_text_obj.Color = 1  # 红色，确保醒目
                logger.info(f"地层名称 {stratum_name} 绘制成功")
            except Exception as e:
                logger.error(f"绘制地层名称 {stratum_name} 失败: {str(e)}")
                import traceback
                logger.error(f"绘制地层名称错误堆栈：{traceback.format_exc()}")
        
        # 绘制责任栏
        logger.info("开始绘制责任栏...")
        try:
            # 责任栏位置：在比例尺下方
            responsibility_x = drill_positions[-1]['x'] - 200  # 责任栏在右侧，固定20厘米宽度
            responsibility_y = table_bottom_y - 20  # 责任栏在标注栏下方，固定2厘米间距
            
            # 绘制责任栏外框
            responsibility_vertices = [
                responsibility_x, responsibility_y, 0.0,
                responsibility_x + 200, responsibility_y, 0.0,  # 固定20厘米宽度
                responsibility_x + 200, responsibility_y - 50, 0.0,  # 固定5厘米高度
                responsibility_x, responsibility_y - 50, 0.0,
                responsibility_x, responsibility_y, 0.0
            ]
            responsibility_variant = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, responsibility_vertices)
            responsibility_rect = model.AddPolyline(responsibility_variant)
            responsibility_rect.Layer = "Geotech_WenZi"
            responsibility_rect.Color = 1  # 红色边框
            
            # 绘制责任栏内容
            responsibility_texts = [
                "设计: ",
                "审核: ",
                "日期: ",
                "比例尺: 1:{}".format(int(horizontal_scale))
            ]
            
            for i, text in enumerate(responsibility_texts):
                text_y = responsibility_y - (i + 1) * 10  # 固定1厘米行高
                text_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [responsibility_x + 10, text_y, 0])  # 固定1厘米左边距
                text_obj = model.AddText(text, text_pt, 5)  # 字体大小5毫米
                text_obj.Layer = "Geotech_WenZi"
                text_obj.Color = 1  # 红色
            
            logger.info("责任栏绘制成功")
        except Exception as e:
            logger.error(f"绘制责任栏失败: {str(e)}")
            import traceback
            logger.error(f"绘制责任栏错误堆栈：{traceback.format_exc()}")
        
        # 绘制图框
        try:
            logger.info("开始绘制图框")
            
            # 从profile_data中获取图框尺寸
            frame_size = profile_data.get('frame_size')
            if frame_size:
                frame_width = frame_size.get('width')
                frame_height = frame_size.get('height')
                
                # 计算剖面图的真实中心点
                if drill_positions:
                    # 计算水平范围：地面线延伸了55单位到最左侧和最右侧
                    leftmost_drill = drill_positions[0]
                    rightmost_drill = drill_positions[-1]
                    left_extended_x = leftmost_drill['x'] - 55
                    right_extended_x = rightmost_drill['x'] + 55
                    
                    # 计算垂直范围：从高程立柱顶部到标注栏底部
                    # ruler_top_y 和 table_bottom_y 在前面代码中已经计算
                    center_x = (left_extended_x + right_extended_x) / 2
                    center_y = (ruler_top_y + table_bottom_y) / 2
                    
                    logger.info(f"剖面图中心点：({center_x}, {center_y})")
                else:
                    # 备用方案，使用默认中心点
                    center_x = 0
                    center_y = 0
                    logger.info("使用默认中心点绘制图框")
                
                # 计算第一个矩形（外框）的坐标
                outer_left = center_x - frame_width / 2
                outer_bottom = center_y - frame_height / 2
                outer_right = center_x + frame_width / 2
                outer_top = center_y + frame_height / 2
                
                # 计算第二个矩形的坐标
                # 左侧与外框间距20mm，顶、底、右侧与外框间距5mm
                second_left = outer_left + 20
                second_right = outer_right - 5
                second_top = outer_top - 5
                second_bottom = outer_bottom + 5
                
                # 计算第三个矩形的坐标
                # 比第二个矩形小3mm（每个边都向内缩3mm）
                third_left = second_left + 3
                third_right = second_right - 3
                third_top = second_top - 3
                third_bottom = second_bottom + 3
                
                # 设置线宽（CAD中LineWeight单位是mm）
                line_width_01 = 0.1  # 第一个和第二个矩形的线宽
                line_width_1 = 1.0    # 第三个矩形的线宽
                
                # 绘制第一个矩形（外框）
                logger.info(f"绘制第一个矩形（外框）: 左上角({outer_left}, {outer_top}), 右下角({outer_right}, {outer_bottom}), 线宽{line_width_01}mm")
                outer_points = [
                    outer_left, outer_bottom, 0,
                    outer_right, outer_bottom, 0,
                    outer_right, outer_top, 0,
                    outer_left, outer_top, 0,
                    outer_left, outer_bottom, 0
                ]
                outer_variant = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, outer_points)
                outer_polyline = model.AddPolyline(outer_variant)
                outer_polyline.Layer = "Geotech_TuKuang"  # 图框图层
                outer_polyline.Color = 1  # 红色
                outer_polyline.LineWeight = line_width_01
                
                # 绘制第二个矩形
                logger.info(f"绘制第二个矩形: 左上角({second_left}, {second_top}), 右下角({second_right}, {second_bottom}), 线宽{line_width_01}mm")
                second_points = [
                    second_left, second_bottom, 0,
                    second_right, second_bottom, 0,
                    second_right, second_top, 0,
                    second_left, second_top, 0,
                    second_left, second_bottom, 0
                ]
                second_variant = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, second_points)
                second_polyline = model.AddPolyline(second_variant)
                second_polyline.Layer = "Geotech_TuKuang"  # 图框图层
                second_polyline.Color = 1  # 红色
                second_polyline.LineWeight = line_width_01
                
                # 绘制第三个矩形
                logger.info(f"绘制第三个矩形: 左上角({third_left}, {third_top}), 右下角({third_right}, {third_bottom}), 线宽{line_width_1}mm")
                third_points = [
                    third_left, third_bottom, 0,
                    third_right, third_bottom, 0,
                    third_right, third_top, 0,
                    third_left, third_top, 0,
                    third_left, third_bottom, 0
                ]
                third_variant = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, third_points)
                third_polyline = model.AddPolyline(third_variant)
                third_polyline.Layer = "Geotech_TuKuang"  # 图框图层
                third_polyline.Color = 1  # 红色
                third_polyline.LineWeight = line_width_1
                
                logger.info("图框绘制完成")
            else:
                logger.warning("未获取到图框尺寸，跳过绘制图框")
        except Exception as e:
            logger.error(f"绘制图框失败: {str(e)}")
            import traceback
            logger.error(f"绘制图框错误堆栈：{traceback.format_exc()}")
        
        # 方法结尾，确保返回True
        logger.info("draw_profile_directly方法执行完成")
        return True
 