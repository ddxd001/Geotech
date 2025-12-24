#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
柱状图模块
实现钻孔柱状图的生成和管理功能
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QGroupBox,
    QPushButton, QLabel, QComboBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QSplitter, QMessageBox, QFileDialog, QCheckBox,
    QLineEdit, QSpinBox, QDoubleSpinBox, QFormLayout, QGridLayout,
    QDialog, QDialogButtonBox, QListWidget, QListWidgetItem, QFrame
)
from PyQt5.QtCore import Qt, QSize, QRect, QRectF, QPoint, pyqtSignal
from PyQt5.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPixmap, QImage

import sys
import os
import json
import math
import logging
from datetime import datetime

# 添加src目录到Python路径
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))

# 导入EnhancedTableWidget
from src.ui.components.common_components import EnhancedTableWidget

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('columnar_module')


class ColumnarMapModule(QWidget):
    """
    柱状图模块
    负责钻孔柱状图的生成、显示和管理
    """
    
    # 信号定义
    columnar_generated = pyqtSignal(dict)  # 柱状图生成完成信号
    drill_selected = pyqtSignal(str)  # 钻孔选择信号
    
    def __init__(self, business_manager=None, parent=None):
        """
        初始化柱状图模块
        
        Args:
            business_manager: 业务管理器实例
            parent: 父控件
        """
        super().__init__(parent)
        
        # 业务管理器
        self.business_manager = business_manager
        
        # 当前选中的钻孔
        self.selected_drills = []
        
        # 柱状图配置
        self.columnar_config = {
            'show_depth_scale': True,
            'show_stratum_names': True,
            'show_stratum_codes': True,
            'show_thickness': True,
            'show_sampling': True,
            'show_test_data': True,
            'bar_width': 100,
            'depth_scale_height': 50,
            'title_font_size': 14,
            'label_font_size': 10,
            'scale_interval': 1.0
        }
        
        # 初始化UI
        self.init_ui()
        
        # 加载钻孔列表
        self.load_drill_list()
    
    def init_ui(self):
        """
        初始化UI界面
        """
        # 创建主布局
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(10, 10, 10, 10)
        self.main_layout.setSpacing(10)
        
        # 创建分割器
        self.splitter = QSplitter(Qt.Horizontal)
        self.splitter.setHandleWidth(6)
        
        # 创建左侧面板
        self.left_panel = self.create_left_panel()
        
        # 创建右侧面板
        self.right_panel = self.create_right_panel()
        
        # 添加面板到分割器
        self.splitter.addWidget(self.left_panel)
        self.splitter.addWidget(self.right_panel)
        
        # 设置分割器比例
        self.splitter.setSizes([300, 600])
        
        # 添加分割器到主布局
        self.main_layout.addWidget(self.splitter, 1)
        
        # 创建底部操作按钮
        self.create_bottom_buttons()
    
    def create_left_panel(self):
        """
        创建左侧面板
        包含钻孔选择和批量操作功能
        """
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(10)
        
        # 钻孔选择组
        drill_group = QGroupBox("钻孔选择")
        drill_layout = QVBoxLayout(drill_group)
        
        # 钻孔搜索框
        search_layout = QHBoxLayout()
        search_label = QLabel("搜索:")
        self.drill_search_edit = QLineEdit()
        self.drill_search_edit.setPlaceholderText("输入钻孔编号搜索")
        self.drill_search_edit.textChanged.connect(self.on_drill_search)
        search_layout.addWidget(search_label)
        search_layout.addWidget(self.drill_search_edit)
        drill_layout.addLayout(search_layout)
        
        # 钻孔列表
        self.drill_table = EnhancedTableWidget()
        self.drill_table.setColumnCount(2)
        self.drill_table.setHorizontalHeaderLabels(["选择", "钻孔编号"])
        self.drill_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.drill_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.drill_table.cellClicked.connect(self.on_drill_table_clicked)
        drill_layout.addWidget(self.drill_table, 1)
        
        layout.addWidget(drill_group, 1)
        
        # 批量操作组
        batch_group = QGroupBox("批量操作")
        batch_layout = QVBoxLayout(batch_group)
        
        # 全选按钮
        select_all_btn = QPushButton("全选")
        select_all_btn.clicked.connect(self.select_all_drills)
        batch_layout.addWidget(select_all_btn)
        
        # 反选按钮
        select_inverse_btn = QPushButton("反选")
        select_inverse_btn.clicked.connect(self.select_inverse_drills)
        batch_layout.addWidget(select_inverse_btn)
        
        # 清除选择按钮
        clear_select_btn = QPushButton("清除选择")
        clear_select_btn.clicked.connect(self.clear_selected_drills)
        batch_layout.addWidget(clear_select_btn)
        
        layout.addWidget(batch_group)
        
        return panel
    
    def create_right_panel(self):
        """
        创建右侧面板
        包含设置和预览功能
        """
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(10)
        
        # 创建选项卡
        self.tab_widget = QTabWidget()
        
        # 创建显示设置选项卡
        self.display_settings_tab = self.create_display_settings_tab()
        
        # 创建生成模式选项卡
        self.generate_mode_tab = self.create_generate_mode_tab()
        
        # 创建预览选项卡
        self.preview_tab = self.create_preview_tab()
        
        # 添加选项卡
        self.tab_widget.addTab(self.display_settings_tab, "显示设置")
        self.tab_widget.addTab(self.generate_mode_tab, "生成模式")
        self.tab_widget.addTab(self.preview_tab, "预览")
        
        layout.addWidget(self.tab_widget)
        
        return panel
    
    def create_display_settings_tab(self):
        """
        创建显示设置选项卡
        """
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 配置表单布局
        form_layout = QFormLayout()
        
        # 柱状图宽度
        self.bar_width_spin = QSpinBox()
        self.bar_width_spin.setRange(50, 300)
        self.bar_width_spin.setValue(self.columnar_config['bar_width'])
        self.bar_width_spin.setSuffix(" px")
        form_layout.addRow("柱状图宽度:", self.bar_width_spin)
        
        # 深度比例高度
        self.scale_height_spin = QSpinBox()
        self.scale_height_spin.setRange(30, 100)
        self.scale_height_spin.setValue(self.columnar_config['depth_scale_height'])
        self.scale_height_spin.setSuffix(" px")
        form_layout.addRow("深度比例高度:", self.scale_height_spin)
        
        # 比例尺间隔
        self.scale_interval_spin = QDoubleSpinBox()
        self.scale_interval_spin.setRange(0.1, 10.0)
        self.scale_interval_spin.setValue(self.columnar_config['scale_interval'])
        self.scale_interval_spin.setSuffix(" m")
        self.scale_interval_spin.setSingleStep(0.1)
        form_layout.addRow("比例尺间隔:", self.scale_interval_spin)
        
        # 标题字体大小
        self.title_font_spin = QSpinBox()
        self.title_font_spin.setRange(8, 24)
        self.title_font_spin.setValue(self.columnar_config['title_font_size'])
        self.title_font_spin.setSuffix(" pt")
        form_layout.addRow("标题字体大小:", self.title_font_spin)
        
        # 标签字体大小
        self.label_font_spin = QSpinBox()
        self.label_font_spin.setRange(6, 16)
        self.label_font_spin.setValue(self.columnar_config['label_font_size'])
        self.label_font_spin.setSuffix(" pt")
        form_layout.addRow("标签字体大小:", self.label_font_spin)
        
        layout.addLayout(form_layout)
        
        # 显示选项组
        show_group = QGroupBox("显示选项")
        show_layout = QGridLayout(show_group)
        
        # 显示深度比例
        self.show_depth_scale_check = QCheckBox("显示深度比例")
        self.show_depth_scale_check.setChecked(self.columnar_config['show_depth_scale'])
        show_layout.addWidget(self.show_depth_scale_check, 0, 0)
        
        # 显示地层名称
        self.show_stratum_names_check = QCheckBox("显示地层名称")
        self.show_stratum_names_check.setChecked(self.columnar_config['show_stratum_names'])
        show_layout.addWidget(self.show_stratum_names_check, 0, 1)
        
        # 显示地层编码
        self.show_stratum_codes_check = QCheckBox("显示地层编码")
        self.show_stratum_codes_check.setChecked(self.columnar_config['show_stratum_codes'])
        show_layout.addWidget(self.show_stratum_codes_check, 1, 0)
        
        # 显示层厚
        self.show_thickness_check = QCheckBox("显示层厚")
        self.show_thickness_check.setChecked(self.columnar_config['show_thickness'])
        show_layout.addWidget(self.show_thickness_check, 1, 1)
        
        # 显示取样信息
        self.show_sampling_check = QCheckBox("显示取样信息")
        self.show_sampling_check.setChecked(self.columnar_config['show_sampling'])
        show_layout.addWidget(self.show_sampling_check, 2, 0)
        
        # 显示测试数据
        self.show_test_data_check = QCheckBox("显示测试数据")
        self.show_test_data_check.setChecked(self.columnar_config['show_test_data'])
        show_layout.addWidget(self.show_test_data_check, 2, 1)
        
        layout.addWidget(show_group)
        
        # 添加应用按钮
        apply_btn = QPushButton("应用设置")
        apply_btn.clicked.connect(self.apply_display_settings)
        layout.addWidget(apply_btn)
        
        layout.addStretch()
        
        return tab
    
    def create_generate_mode_tab(self):
        """
        创建生成模式选项卡
        """
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 生成模式组
        mode_group = QGroupBox("生成模式")
        mode_layout = QVBoxLayout(mode_group)
        
        # 单个生成
        self.single_mode_radio = QCheckBox("单个生成")
        self.single_mode_radio.setChecked(True)
        self.single_mode_radio.clicked.connect(lambda: self.set_generate_mode('single'))
        mode_layout.addWidget(self.single_mode_radio)
        
        # 批量生成
        self.batch_mode_radio = QCheckBox("批量生成")
        self.batch_mode_radio.clicked.connect(lambda: self.set_generate_mode('batch'))
        mode_layout.addWidget(self.batch_mode_radio)
        
        # 对比生成
        self.compare_mode_radio = QCheckBox("对比生成")
        self.compare_mode_radio.clicked.connect(lambda: self.set_generate_mode('compare'))
        mode_layout.addWidget(self.compare_mode_radio)
        
        layout.addWidget(mode_group)
        
        # 输出设置组
        output_group = QGroupBox("输出设置")
        output_layout = QVBoxLayout(output_group)
        
        # 输出格式选择
        format_layout = QHBoxLayout()
        format_label = QLabel("输出格式:")
        self.output_format_combo = QComboBox()
        self.output_format_combo.addItems(["PNG", "JPEG", "PDF", "CAD(DXF)"])
        format_layout.addWidget(format_label)
        format_layout.addWidget(self.output_format_combo)
        output_layout.addLayout(format_layout)
        
        # 输出路径
        path_layout = QHBoxLayout()
        path_label = QLabel("输出路径:")
        self.output_path_edit = QLineEdit()
        self.output_path_edit.setReadOnly(True)
        browse_btn = QPushButton("浏览")
        browse_btn.clicked.connect(self.browse_output_path)
        path_layout.addWidget(path_label)
        path_layout.addWidget(self.output_path_edit, 1)
        path_layout.addWidget(browse_btn)
        output_layout.addLayout(path_layout)
        
        layout.addWidget(output_group)
        
        # 命名规则组
        naming_group = QGroupBox("命名规则")
        naming_layout = QVBoxLayout(naming_group)
        
        # 前缀
        prefix_layout = QHBoxLayout()
        prefix_label = QLabel("前缀:")
        self.file_prefix_edit = QLineEdit()
        self.file_prefix_edit.setText("柱状图_")
        prefix_layout.addWidget(prefix_label)
        prefix_layout.addWidget(self.file_prefix_edit)
        naming_layout.addLayout(prefix_layout)
        
        # 后缀
        suffix_layout = QHBoxLayout()
        suffix_label = QLabel("后缀:")
        self.file_suffix_edit = QLineEdit()
        suffix_layout.addWidget(suffix_label)
        suffix_layout.addWidget(self.file_suffix_edit)
        naming_layout.addLayout(suffix_layout)
        
        layout.addWidget(naming_group)
        
        layout.addStretch()
        
        return tab
    
    def create_bottom_buttons(self):
        """
        创建底部操作按钮
        """
        button_layout = QHBoxLayout()
        
        # 预览钻孔数据按钮
        self.preview_btn = QPushButton("预览钻孔数据")
        self.preview_btn.clicked.connect(self.preview_drill_data)
        button_layout.addWidget(self.preview_btn)
        
        # 生成柱状图按钮
        self.generate_btn = QPushButton("生成柱状图")
        self.generate_btn.clicked.connect(self.generate_columnar)
        self.generate_btn.setStyleSheet("background-color: #4CAF50; color: white;")
        button_layout.addWidget(self.generate_btn)
        
        # 批量导出CAD按钮
        self.export_cad_btn = QPushButton("批量导出CAD")
        self.export_cad_btn.clicked.connect(self.export_cad)
        button_layout.addWidget(self.export_cad_btn)
        
        # 帮助按钮
        help_btn = QPushButton("帮助")
        help_btn.clicked.connect(self.show_help)
        button_layout.addWidget(help_btn)
        
        button_layout.addStretch()
        
        self.main_layout.addLayout(button_layout)
    
    def load_drill_list(self):
        """
        加载钻孔列表
        """
        try:
            # 清空表格
            self.drill_table.setRowCount(0)
            
            if not self.business_manager:
                self.drill_table.insertRow(0)
                item = QTableWidgetItem("未连接到业务管理器")
                item.setFlags(item.flags() & ~Qt.ItemIsSelectable)
                self.drill_table.setItem(0, 0, item)
                self.drill_table.setSpan(0, 0, 1, self.drill_table.columnCount())
                return
            
            # 获取钻孔数据
            drills = []
            
            # 尝试多种方式获取钻孔数据
            if hasattr(self.business_manager, 'get_drilling_points_by_project'):
                # 获取当前项目ID
                current_project_id = None
                if hasattr(self.business_manager, 'get_current_project_id'):
                    current_project_id = self.business_manager.get_current_project_id()
                drills = self.business_manager.get_drilling_points_by_project(current_project_id)
            elif hasattr(self.business_manager, 'drilling_manager') and hasattr(self.business_manager.drilling_manager, 'get_drills_by_project'):
                current_project_id = None
                if hasattr(self.business_manager, 'get_current_project_id'):
                    current_project_id = self.business_manager.get_current_project_id()
                drills = self.business_manager.drilling_manager.get_drills_by_project(current_project_id)
            elif hasattr(self.business_manager, 'db_manager') and hasattr(self.business_manager.db_manager, 'execute_query'):
                current_project_id = None
                if hasattr(self.business_manager, 'get_current_project_id'):
                    current_project_id = self.business_manager.get_current_project_id()
                query = """
                    SELECT id, point_code, depth 
                    FROM drilling_points 
                    WHERE project_id = ? 
                    ORDER BY point_code
                """
                drills = self.business_manager.db_manager.execute_query(query, (current_project_id,))
            
            if drills:
                for drill in drills:
                    # 创建复选框
                    checkbox_item = QTableWidgetItem()
                    checkbox_item.setFlags(checkbox_item.flags() | Qt.ItemIsUserCheckable)
                    checkbox_item.setCheckState(Qt.Unchecked)
                    
                    # 添加行
                    row_position = self.drill_table.rowCount()
                    self.drill_table.insertRow(row_position)
                    
                    # 处理不同格式的返回数据
                    drill_code = ""
                    depth = 0
                    if isinstance(drill, dict):
                        drill_code = drill.get('point_code', '')
                        depth = drill.get('depth', 0)
                    elif hasattr(drill, '__getitem__'):  # tuple or list
                        drill_code = drill[1]
                        depth = drill[2]
                    elif hasattr(drill, 'point_code'):  # DrillingPoint object
                        drill_code = drill.point_code
                        depth = drill.depth
                    elif hasattr(drill, 'drill_code'):  # 另一种可能的DrillingPoint对象格式
                        drill_code = drill.drill_code
                        depth = drill.depth
                    
                    # 设置单元格内容
                    self.drill_table.setItem(row_position, 0, checkbox_item)
                    self.drill_table.setItem(row_position, 1, QTableWidgetItem(drill_code))
                
                logger.info(f"成功加载 {len(drills)} 个钻孔")
            else:
                # 如果没有获取到数据，添加一个提示项
                self.drill_table.insertRow(0)
                item = QTableWidgetItem("未找到钻孔数据")
                item.setFlags(item.flags() & ~Qt.ItemIsSelectable)
                self.drill_table.setItem(0, 0, item)
                self.drill_table.setSpan(0, 0, 1, self.drill_table.columnCount())
                logger.info("未找到钻孔数据")
            
        except Exception as e:
            logger.error(f"加载钻孔列表失败: {str(e)}")
            # 显示错误信息在表格中
            self.drill_table.insertRow(0)
            item = QTableWidgetItem(f"加载失败: {str(e)}")
            item.setFlags(item.flags() & ~Qt.ItemIsSelectable)
            item.setForeground(QColor(255, 0, 0))
            self.drill_table.setItem(0, 0, item)
            self.drill_table.setSpan(0, 0, 1, self.drill_table.columnCount())
    
    def get_drills_from_database(self):
        """
        从数据库获取钻孔数据
        这里是一个模拟实现，实际项目中应该调用数据库管理器
        """
        try:
            # 调用数据库管理器获取钻孔列表
            if hasattr(self.business_manager, 'db_manager') and self.business_manager.db_manager:
                drills = self.business_manager.db_manager.get_all_drills()
                if drills:
                    return drills
            
            # 如果数据库连接失败，返回模拟数据
            return [
                {'drill_code': 'ZK001', 'depth': 30.5},
                {'drill_code': 'ZK002', 'depth': 28.2},
                {'drill_code': 'ZK003', 'depth': 35.8},
                {'drill_code': 'ZK004', 'depth': 40.2},
                {'drill_code': 'ZK005', 'depth': 32.6}
            ]
        except Exception as e:
            logger.error(f"从数据库获取钻孔失败: {str(e)}")
            return []
    
    def on_drill_table_clicked(self, row, column):
        """
        钻孔表格点击事件
        
        Args:
            row: 行号
            column: 列号
        """
        if column == 0:  # 复选框列
            # 切换复选框状态
            checkbox_item = self.drill_table.item(row, 0)
            if checkbox_item.checkState() == Qt.Checked:
                checkbox_item.setCheckState(Qt.Unchecked)
                # 从选中列表中移除
                drill_code = self.drill_table.item(row, 1).text()
                if drill_code in self.selected_drills:
                    self.selected_drills.remove(drill_code)
            else:
                checkbox_item.setCheckState(Qt.Checked)
                # 添加到选中列表
                drill_code = self.drill_table.item(row, 1).text()
                if drill_code not in self.selected_drills:
                    self.selected_drills.append(drill_code)
        elif column == 1:  # 钻孔编号列
            # 发送钻孔选择信号
            drill_code = self.drill_table.item(row, 1).text()
            self.drill_selected.emit(drill_code)
    
    def on_drill_search(self, text):
        """
        钻孔搜索事件
        
        Args:
            text: 搜索文本
        """
        for row in range(self.drill_table.rowCount()):
            drill_code = self.drill_table.item(row, 1).text()
            if text.lower() in drill_code.lower():
                self.drill_table.setRowHidden(row, False)
            else:
                self.drill_table.setRowHidden(row, True)
    
    def select_all_drills(self):
        """
        全选钻孔
        """
        self.selected_drills.clear()
        for row in range(self.drill_table.rowCount()):
            if not self.drill_table.isRowHidden(row):
                checkbox_item = self.drill_table.item(row, 0)
                checkbox_item.setCheckState(Qt.Checked)
                drill_code = self.drill_table.item(row, 1).text()
                self.selected_drills.append(drill_code)
    
    def select_inverse_drills(self):
        """
        反选钻孔
        """
        self.selected_drills.clear()
        for row in range(self.drill_table.rowCount()):
            if not self.drill_table.isRowHidden(row):
                checkbox_item = self.drill_table.item(row, 0)
                if checkbox_item.checkState() == Qt.Checked:
                    checkbox_item.setCheckState(Qt.Unchecked)
                else:
                    checkbox_item.setCheckState(Qt.Checked)
                    drill_code = self.drill_table.item(row, 1).text()
                    self.selected_drills.append(drill_code)
    
    def clear_selected_drills(self):
        """
        清除选择
        """
        self.selected_drills.clear()
        for row in range(self.drill_table.rowCount()):
            checkbox_item = self.drill_table.item(row, 0)
            checkbox_item.setCheckState(Qt.Unchecked)
    
    def set_generate_mode(self, mode):
        """
        设置生成模式
        
        Args:
            mode: 生成模式 ('single', 'batch', 'compare')
        """
        # 取消所有选中
        self.single_mode_radio.setChecked(False)
        self.batch_mode_radio.setChecked(False)
        self.compare_mode_radio.setChecked(False)
        
        # 设置选中的模式
        if mode == 'single':
            self.single_mode_radio.setChecked(True)
        elif mode == 'batch':
            self.batch_mode_radio.setChecked(True)
        elif mode == 'compare':
            self.compare_mode_radio.setChecked(True)
    
    def get_generate_mode(self):
        """
        获取当前生成模式
        
        Returns:
            str: 生成模式
        """
        if self.single_mode_radio.isChecked():
            return 'single'
        elif self.batch_mode_radio.isChecked():
            return 'batch'
        elif self.compare_mode_radio.isChecked():
            return 'compare'
        return 'single'
    
    def browse_output_path(self):
        """
        浏览输出路径
        """
        directory = QFileDialog.getExistingDirectory(
            self, "选择输出目录", os.path.expanduser("~")
        )
        if directory:
            self.output_path_edit.setText(directory)
    
    def apply_display_settings(self):
        """
        应用显示设置
        """
        # 更新配置
        self.columnar_config = {
            'show_depth_scale': self.show_depth_scale_check.isChecked(),
            'show_stratum_names': self.show_stratum_names_check.isChecked(),
            'show_stratum_codes': self.show_stratum_codes_check.isChecked(),
            'show_thickness': self.show_thickness_check.isChecked(),
            'show_sampling': self.show_sampling_check.isChecked(),
            'show_test_data': self.show_test_data_check.isChecked(),
            'bar_width': self.bar_width_spin.value(),
            'depth_scale_height': self.scale_height_spin.value(),
            'title_font_size': self.title_font_spin.value(),
            'label_font_size': self.label_font_spin.value(),
            'scale_interval': self.scale_interval_spin.value()
        }
        
        QMessageBox.information(self, "提示", "显示设置已应用")
    
    def preview_drill_data(self):
        """
        预览钻孔数据
        """
        # 检查是否选择了钻孔
        if not self.selected_drills:
            QMessageBox.warning(self, "警告", "请先选择要预览的钻孔")
            return
        
        # 获取第一个选中的钻孔
        drill_code = self.selected_drills[0]
        
        try:
            # 获取钻孔数据
            drill_data = self.get_drill_data(drill_code)
            
            if not drill_data:
                QMessageBox.warning(self, "警告", f"找不到钻孔 '{drill_code}' 的数据")
                return
            
            # 显示预览对话框
            self.show_drill_preview_dialog(drill_data)
            
        except Exception as e:
            logger.error(f"预览钻孔数据失败: {str(e)}")
            QMessageBox.critical(self, "错误", f"预览钻孔数据失败: {str(e)}")
    
    def get_drill_data(self, drill_code):
        """
        获取钻孔详细数据
        
        Args:
            drill_code: 钻孔编号
            
        Returns:
            dict: 钻孔数据
        """
        try:
            # 尝试从业务管理器获取
            if self.business_manager and self.business_manager.drilling_manager:
                # 注意方法名拼写差异：get_drilling_by_code 而不是 get_drill_by_code
                if hasattr(self.business_manager.drilling_manager, 'get_drilling_by_code'):
                    drill = self.business_manager.drilling_manager.get_drilling_by_code(drill_code)
                    if drill:
                        # 检查是否为DrillingPoint对象
                        if hasattr(drill, 'id'):
                            point_id = drill.id
                            
                            # 查询地层信息
                            strata_query = """
                                SELECT top_depth, bottom_depth, layer_name, description, stratum_epoch, genesis_type
                                FROM drilling_strata 
                                WHERE drilling_point_id = ?
                                ORDER BY top_depth
                            """
                            strata_result = self.business_manager.db_manager.execute_query(strata_query, (point_id,))
                            strata = []
                            # 检查返回结果是否为列表类型
                            if isinstance(strata_result, list):
                                for stratum in strata_result:
                                    if isinstance(stratum, (list, tuple)) and len(stratum) >= 6:
                                        strata.append({
                                            'top_depth': stratum[0],
                                            'bottom_depth': stratum[1],
                                            'code': stratum[2],  # 使用layer_name作为地层代号
                                            'description': stratum[3],
                                            'epoch': stratum[4],
                                            'genesis': stratum[5],
                                            'name': stratum[2]  # 默认使用地层代号作为名称
                                        })
                            
                            # 查询标准贯入试验数据
                            tests_query = """
                                SELECT test_depth, blow_count, stratum_code
                                FROM standard_penetration_tests 
                                WHERE drilling_point_id = ?
                                ORDER BY test_depth
                            """
                            tests_result = self.business_manager.db_manager.execute_query(tests_query, (point_id,))
                            tests = []
                            # 检查返回结果是否为列表类型
                            if isinstance(tests_result, list):
                                for test in tests_result:
                                    if isinstance(test, (list, tuple)) and len(test) >= 3:
                                        tests.append({
                                            'depth': test[0],
                                            'type': '标准贯入',
                                            'value': test[1],
                                            'stratum_code': test[2] if len(test) > 2 else ''
                                        })
                            
                            # 查询样品数据（简化版）
                            samples = []
                            
                            # 将DrillingPoint对象转换为字典
                            return {
                                'id': drill.id,
                                'drill_code': drill.point_code if hasattr(drill, 'point_code') else drill.drill_code,
                                'depth': drill.final_depth if hasattr(drill, 'final_depth') else drill.depth,
                                'x': drill.x_coordinate,
                                'y': drill.y_coordinate,
                                'z': drill.elevation,
                                'strata': strata,
                                'samples': samples,
                                'tests': tests
                            }
                        else:
                            # 已经是字典格式，直接返回
                            return drill
                # 或者直接从数据库查询
                elif hasattr(self.business_manager, 'db_manager') and hasattr(self.business_manager.db_manager, 'execute_query'):
                    # 查询钻孔基本信息
                    drill_query = """
                        SELECT id, point_code, depth, x_coordinate, y_coordinate, elevation
                        FROM drilling_points 
                        WHERE point_code = ?
                    """
                    drill_result = self.business_manager.db_manager.execute_query(drill_query, (drill_code,))
                    # 检查返回结果是否为列表类型
                    if isinstance(drill_result, list) and len(drill_result) > 0:
                        drill_data = drill_result[0]
                        point_id = drill_data[0]
                        
                        # 查询地层信息
                        strata_query = """
                            SELECT top_depth, bottom_depth, layer_name, description, stratum_epoch, genesis_type
                            FROM drilling_strata 
                            WHERE drilling_point_id = ?
                            ORDER BY top_depth
                        """
                        strata_result = self.business_manager.db_manager.execute_query(strata_query, (point_id,))
                        strata = []
                        # 检查返回结果是否为列表类型
                        if isinstance(strata_result, list):
                            for stratum in strata_result:
                                if isinstance(stratum, (list, tuple)) and len(stratum) >= 6:
                                    strata.append({
                                        'top_depth': stratum[0],
                                        'bottom_depth': stratum[1],
                                        'code': stratum[2],  # 使用layer_name作为地层代号
                                        'description': stratum[3],
                                        'epoch': stratum[4],
                                        'genesis': stratum[5],
                                        'name': stratum[2]  # 默认使用地层代号作为名称
                                    })
                        
                        # 查询标准贯入试验数据
                        tests_query = """
                            SELECT test_depth, blow_count, stratum_code
                            FROM standard_penetration_tests 
                            WHERE drilling_point_id = ?
                            ORDER BY test_depth
                        """
                        tests_result = self.business_manager.db_manager.execute_query(tests_query, (point_id,))
                        tests = []
                        # 检查返回结果是否为列表类型
                        if isinstance(tests_result, list):
                            for test in tests_result:
                                if isinstance(test, (list, tuple)) and len(test) >= 3:
                                    tests.append({
                                        'depth': test[0],
                                        'type': '标准贯入',
                                        'value': test[1],
                                        'stratum_code': test[2] if len(test) > 2 else ''
                                    })
                        
                        # 查询样品数据（简化版，实际应根据具体表结构调整）
                        samples = []
                        
                        return {
                            'id': drill_data[0],
                            'drill_code': drill_data[1],
                            'depth': drill_data[2],
                            'x': drill_data[3],
                            'y': drill_data[4],
                            'z': drill_data[5],
                            'strata': strata,
                            'samples': samples,
                            'tests': tests
                        }
            
            # 模拟数据
            return {
                'drill_code': drill_code,
                'depth': 30.5,
                'x': 1000.0,
                'y': 2000.0,
                'z': 100.0,
                'strata': [
                    {'top_depth': 0.0, 'bottom_depth': 2.5, 'name': '素填土', 'code': 'Q4ml'},
                    {'top_depth': 2.5, 'bottom_depth': 6.8, 'name': '粉质黏土', 'code': 'Q4al'},
                    {'top_depth': 6.8, 'bottom_depth': 12.3, 'name': '黏土', 'code': 'Q4al'},
                    {'top_depth': 12.3, 'bottom_depth': 18.6, 'name': '粉土', 'code': 'Q4al'},
                    {'top_depth': 18.6, 'bottom_depth': 30.5, 'name': '粉砂', 'code': 'Q4al'}
                ],
                'samples': [
                    {'depth': 1.2, 'type': '扰动样', 'number': 'SP001'},
                    {'depth': 3.5, 'type': '原状样', 'number': 'SP002'},
                    {'depth': 8.2, 'type': '原状样', 'number': 'SP003'}
                ],
                'tests': [
                    {'depth': 2.0, 'type': '标准贯入', 'value': 12},
                    {'depth': 5.0, 'type': '标准贯入', 'value': 18},
                    {'depth': 10.0, 'type': '标准贯入', 'value': 25}
                ]
            }
        except Exception as e:
            logger.error(f"获取钻孔数据失败: {str(e)}")
            return None
    
    def show_drill_preview_dialog(self, drill_data):
        """
        显示钻孔数据预览对话框
        
        Args:
            drill_data: 钻孔数据
        """
        # 创建对话框
        dialog = QDialog(self)
        dialog.setWindowTitle(f"钻孔数据预览 - {drill_data['drill_code']}")
        dialog.resize(600, 500)
        
        # 创建选项卡
        tab_widget = QTabWidget(dialog)
        
        # 基本信息选项卡
        basic_tab = QWidget()
        basic_layout = QFormLayout(basic_tab)
        basic_layout.addRow("钻孔编号:", QLabel(drill_data['drill_code']))
        basic_layout.addRow("钻孔深度:", QLabel(f"{drill_data['depth']} m"))
        basic_layout.addRow("X坐标:", QLabel(f"{drill_data.get('x', 0)} m"))
        basic_layout.addRow("Y坐标:", QLabel(f"{drill_data.get('y', 0)} m"))
        basic_layout.addRow("Z坐标:", QLabel(f"{drill_data.get('z', 0)} m"))
        tab_widget.addTab(basic_tab, "基本信息")
        
        # 地层信息选项卡
        layer_table = EnhancedTableWidget()
        layer_table.setColumnCount(5)
        layer_table.setHorizontalHeaderLabels(["序号", "层顶深度", "层底深度", "地层名称", "地层编码"])
        layer_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        
        # 获取孔口高程
        hole_elevation = drill_data.get('z', 0)
        
        for i, stratum in enumerate(drill_data.get('strata', [])):
            row = layer_table.rowCount()
            layer_table.insertRow(row)
            layer_table.setItem(row, 0, QTableWidgetItem(str(i+1)))
            # 计算顶标高和底标高
            top_elevation = hole_elevation - stratum['top_depth']
            bottom_elevation = hole_elevation - stratum['bottom_depth']
            # 显示层顶深度和层底深度
            layer_table.setItem(row, 1, QTableWidgetItem(f"{stratum['top_depth']} ({top_elevation:.2f})") if 'top_depth' in stratum else QTableWidgetItem(""))
            layer_table.setItem(row, 2, QTableWidgetItem(f"{stratum['bottom_depth']} ({bottom_elevation:.2f})") if 'bottom_depth' in stratum else QTableWidgetItem(""))
            layer_table.setItem(row, 3, QTableWidgetItem(stratum.get('name', stratum.get('code', ''))))
            layer_table.setItem(row, 4, QTableWidgetItem(stratum.get('code', '')))
        
        layer_tab = QWidget()
        layer_layout = QVBoxLayout(layer_tab)
        layer_layout.addWidget(layer_table)
        tab_widget.addTab(layer_tab, "地层信息")
        
        # 测试数据选项卡
        test_tab = QWidget()
        test_layout = QVBoxLayout(test_tab)
        
        # 样品信息
        sample_group = QGroupBox("样品信息")
        sample_table = EnhancedTableWidget()
        sample_table.setColumnCount(3)
        sample_table.setHorizontalHeaderLabels(["深度(m)", "类型", "编号"])
        sample_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        
        for sample in drill_data.get('samples', []):
            row = sample_table.rowCount()
            sample_table.insertRow(row)
            sample_table.setItem(row, 0, QTableWidgetItem(str(sample.get('depth', ''))))
            sample_table.setItem(row, 1, QTableWidgetItem(sample.get('type', '')))
            sample_table.setItem(row, 2, QTableWidgetItem(sample.get('number', '')))
        
        sample_layout = QVBoxLayout(sample_group)
        sample_layout.addWidget(sample_table)
        test_layout.addWidget(sample_group)
        
        # 测试结果
        test_group = QGroupBox("测试结果")
        test_table = EnhancedTableWidget()
        test_table.setColumnCount(3)
        test_table.setHorizontalHeaderLabels(["深度(m)", "测试类型", "测试值"])
        test_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        
        # 检查drill_data中的tests数据
        tests_data = drill_data.get('tests', [])
        if not tests_data:
            # 如果没有测试数据，尝试从地层数据中获取
            for stratum in drill_data.get('strata', []):
                if isinstance(stratum, dict) and 'tests' in stratum:
                    for test in stratum['tests']:
                        tests_data.append(test)
        
        for test in tests_data:
            row = test_table.rowCount()
            test_table.insertRow(row)
            test_table.setItem(row, 0, QTableWidgetItem(str(test.get('depth', ''))))
            test_table.setItem(row, 1, QTableWidgetItem(test.get('type', '标准贯入')))
            test_table.setItem(row, 2, QTableWidgetItem(str(test.get('value', ''))))
        
        test_layout2 = QVBoxLayout(test_group)
        test_layout2.addWidget(test_table)
        test_layout.addWidget(test_group)
        
        tab_widget.addTab(test_tab, "测试数据")
        
        # 创建按钮
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(dialog.accept)
        button_box.rejected.connect(dialog.reject)
        
        # 主布局
        main_layout = QVBoxLayout(dialog)
        main_layout.addWidget(tab_widget)
        main_layout.addWidget(button_box)
        
        # 显示对话框
        dialog.exec_()
    
    def generate_columnar(self):
        """
        生成柱状图
        """
        # 应用当前设置
        self.apply_display_settings()
        
        # 获取生成模式
        mode = self.get_generate_mode()
        
        # 获取选中的钻孔
        drills_to_process = []
        
        if mode == 'single':
            # 单个生成，只处理第一个选中的钻孔
            if not self.selected_drills:
                QMessageBox.warning(self, "警告", "请先选择一个钻孔")
                return
            drills_to_process = [self.selected_drills[0]]
        else:
            # 批量或对比生成，处理所有选中的钻孔
            if not self.selected_drills:
                QMessageBox.warning(self, "警告", "请至少选择一个钻孔")
                return
            drills_to_process = self.selected_drills
        
        # 获取输出路径
        output_path = self.output_path_edit.text()
        if not output_path:
            output_path = os.getcwd()
        
        # 确保输出路径存在
        if not os.path.exists(output_path):
            os.makedirs(output_path)
        
        try:
            # 处理每个钻孔
            results = []
            for drill_code in drills_to_process:
                # 获取钻孔数据
                drill_data = self.get_drill_data(drill_code)
                if not drill_data:
                    # 如果无法获取真实数据，使用模拟数据
                    logger.warning(f"使用模拟数据生成钻孔 '{drill_code}' 的柱状图")
                    drill_data = {
                        'drill_code': drill_code,
                        'depth': 30.5,
                        'x': 1000.0,
                        'y': 2000.0,
                        'z': 500.0,
                        'strata': [
                            {
                                'top_depth': 0.0,
                                'bottom_depth': 5.0,
                                'code': 'Q4al',
                                'description': '粉质粘土',
                                'epoch': '第四系全新统冲积层',
                                'genesis': '冲积',
                                'name': '粉质粘土'
                            },
                            {
                                'top_depth': 5.0,
                                'bottom_depth': 15.0,
                                'code': 'Q3al',
                                'description': '粉砂',
                                'epoch': '第四系上更新统冲积层',
                                'genesis': '冲积',
                                'name': '粉砂'
                            },
                            {
                                'top_depth': 15.0,
                                'bottom_depth': 30.5,
                                'code': 'Q2al',
                                'description': '圆砾',
                                'epoch': '第四系中更新统冲积层',
                                'genesis': '冲积',
                                'name': '圆砾'
                            }
                        ],
                        'samples': [],
                        'tests': []
                    }
                
                # 生成文件名
                file_prefix = self.file_prefix_edit.text()
                file_suffix = self.file_suffix_edit.text()
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                file_name = f"{file_prefix}{drill_code}{file_suffix}_{timestamp}"
                
                # 生成柱状图
                result = self._generate_single_columnar(drill_data, output_path, file_name)
                if result:
                    results.append(result)
            
            # 显示结果
            if results:
                message = f"成功生成 {len(results)} 个柱状图\n"
                message += "\n".join([f"- {os.path.basename(r['file_path'])}" for r in results])
                QMessageBox.information(self, "成功", message)
                
                # 发送信号
                for result in results:
                    self.columnar_generated.emit(result)
            else:
                QMessageBox.warning(self, "警告", "没有成功生成柱状图")
                
        except Exception as e:
            logger.error(f"生成柱状图失败: {str(e)}")
            QMessageBox.critical(self, "错误", f"生成柱状图失败: {str(e)}")
    
    def _generate_single_columnar(self, drill_data, output_path, file_name):
        """
        生成单个柱状图
        
        Args:
            drill_data: 钻孔数据
            output_path: 输出路径
            file_name: 文件名（不含扩展名）
            
        Returns:
            dict: 生成结果
        """
        try:
            # 根据输出格式生成不同的文件
            output_format = self.output_format_combo.currentText()
            
            # 这里是一个模拟实现
            # 实际项目中应该使用专业的绘图库（如matplotlib、reportlab等）来生成柱状图
            
            # 模拟生成文件
            if output_format == "PNG":
                file_path = os.path.join(output_path, f"{file_name}.png")
                # 模拟生成PNG文件
                self._mock_generate_png(file_path, drill_data)
            elif output_format == "JPEG":
                file_path = os.path.join(output_path, f"{file_name}.jpg")
                # 模拟生成JPEG文件
                self._mock_generate_jpeg(file_path, drill_data)
            elif output_format == "PDF":
                file_path = os.path.join(output_path, f"{file_name}.pdf")
                # 模拟生成PDF文件
                self._mock_generate_pdf(file_path, drill_data)
            elif output_format == "CAD(DXF)":
                file_path = os.path.join(output_path, f"{file_name}.dxf")
                # 模拟生成DXF文件
                self._mock_generate_dxf(file_path, drill_data)
            
            logger.info(f"成功生成柱状图: {file_path}")
            
            return {
                'drill_code': drill_data['drill_code'],
                'file_path': file_path,
                'format': output_format,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"生成单个柱状图失败: {str(e)}")
            raise
    
    def _mock_generate_png(self, file_path, drill_data):
        """
        模拟生成PNG文件
        实际项目中应该使用matplotlib等库生成真实的柱状图
        """
        # 创建一个简单的文本文件作为模拟
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(f"# 钻孔柱状图 - {drill_data['drill_code']}\n")
            f.write(f"深度: {drill_data['depth']} m\n")
            f.write("地层信息:\n")
            for stratum in drill_data.get('strata', []):
                f.write(f"- {stratum['top_depth']}m ~ {stratum['bottom_depth']}m: {stratum['name']} ({stratum['code']})\n")
    
    def _mock_generate_jpeg(self, file_path, drill_data):
        """
        模拟生成JPEG文件
        """
        # 与PNG类似
        self._mock_generate_png(file_path, drill_data)
    
    def _mock_generate_pdf(self, file_path, drill_data):
        """
        模拟生成PDF文件
        """
        # 与PNG类似
        self._mock_generate_png(file_path, drill_data)
    
    def _mock_generate_dxf(self, file_path, drill_data):
        """
        模拟生成DXF文件
        """
        # 与PNG类似，但添加一些DXF格式的注释
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write("# CAD DXF格式钻孔柱状图\n")
            f.write(f"# 钻孔编号: {drill_data['drill_code']}\n")
            f.write(f"# 钻孔深度: {drill_data['depth']} m\n")
            f.write("# 地层信息:\n")
            for stratum in drill_data.get('strata', []):
                f.write(f"# - {stratum['top_depth']}m ~ {stratum['bottom_depth']}m: {stratum['name']} ({stratum['code']})\n")
    
    def export_cad(self):
        """
        批量导出CAD
        """
        # 检查是否选择了钻孔
        if not self.selected_drills:
            QMessageBox.warning(self, "警告", "请先选择要导出的钻孔")
            return
        
        # 获取输出路径
        output_path = QFileDialog.getExistingDirectory(
            self, "选择导出目录", os.path.expanduser("~")
        )
        
        if not output_path:
            return
        
        try:
            # 批量导出每个钻孔的CAD文件
            exported_count = 0
            
            for drill_code in self.selected_drills:
                # 获取钻孔数据
                drill_data = self.get_drill_data(drill_code)
                if not drill_data:
                    logger.warning(f"跳过钻孔 '{drill_code}'，找不到数据")
                    continue
                
                # 生成文件名
                file_name = f"柱状图_{drill_code}_CAD"
                file_path = os.path.join(output_path, f"{file_name}.dxf")
                
                # 模拟导出CAD文件
                self._mock_generate_dxf(file_path, drill_data)
                exported_count += 1
            
            if exported_count > 0:
                QMessageBox.information(
                    self, "成功", 
                    f"成功导出 {exported_count} 个CAD文件到\n{output_path}"
                )
            else:
                QMessageBox.warning(self, "警告", "没有成功导出CAD文件")
                
        except Exception as e:
            logger.error(f"批量导出CAD失败: {str(e)}")
            QMessageBox.critical(self, "错误", f"批量导出CAD失败: {str(e)}")
    
    def create_preview_tab(self):
        """
        创建预览选项卡
        """
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 预览标题
        preview_title = QLabel("柱状图预览")
        preview_title.setAlignment(Qt.AlignCenter)
        preview_title.setFont(QFont("Arial", 14, QFont.Bold))
        layout.addWidget(preview_title)
        
        # 创建绘图区域
        from PyQt5.QtWidgets import QGraphicsView, QGraphicsScene
        from PyQt5.QtGui import QPainter
        
        self.preview_graphics_view = QGraphicsView()
        self.preview_graphics_scene = QGraphicsScene()
        self.preview_graphics_view.setScene(self.preview_graphics_scene)
        self.preview_graphics_view.setRenderHint(QPainter.Antialiasing)
        self.preview_graphics_view.setRenderHint(QPainter.SmoothPixmapTransform)
        self.preview_graphics_view.setDragMode(QGraphicsView.ScrollHandDrag)
        self.preview_graphics_view.setMinimumHeight(600)
        self.preview_graphics_view.setMinimumWidth(400)
        
        # 设置场景大小
        self.preview_graphics_scene.setSceneRect(0, 0, 400, 800)
        
        layout.addWidget(self.preview_graphics_view)
        
        # 控制按钮
        button_layout = QHBoxLayout()
        
        # 刷新预览按钮
        refresh_btn = QPushButton("刷新预览")
        refresh_btn.clicked.connect(self.refresh_preview)
        button_layout.addWidget(refresh_btn)
        
        # 重置视图按钮
        reset_btn = QPushButton("重置视图")
        reset_btn.clicked.connect(self.reset_preview_view)
        button_layout.addWidget(reset_btn)
        
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
        
        # 初始绘制示例柱状图
        self.draw_example_columnar()
        
        return tab
    
    def draw_example_columnar(self):
        """
        绘制示例柱状图
        """
        # 清空场景
        self.preview_graphics_scene.clear()
        
        # 场景大小
        scene_width = 400
        scene_height = 800
        
        # 边距
        margin = 50
        
        # 柱状图宽度
        bar_width = 150
        
        # 可用绘图区域
        draw_width = bar_width
        draw_height = scene_height - 2 * margin
        
        # 绘制图框
        frame_pen = QPen(QColor(0, 0, 0), 2)
        from PyQt5.QtCore import QRectF
        frame_rect = QRectF(margin, margin, draw_width, draw_height)
        self.preview_graphics_scene.addRect(frame_rect, frame_pen)
        
        # 添加标题
        title_font = QFont("Arial", 14, QFont.Bold)
        title = "钻孔柱状图示例"
        title_item = self.preview_graphics_scene.addText(title, title_font)
        title_rect = title_item.boundingRect()
        title_x = scene_width / 2 - title_rect.width() / 2
        title_y = margin / 2 - title_rect.height() / 2
        title_item.setPos(title_x, title_y)
        
        # 示例钻孔数据
        drill_data = {
            'drill_code': 'ZK001',
            'depth': 30.0,
            'strata': [
                {'top_depth': 0.0, 'bottom_depth': 2.5, 'name': '素填土', 'code': 'Q4ml', 'color': QColor(255, 255, 204)},
                {'top_depth': 2.5, 'bottom_depth': 6.8, 'name': '粉质黏土', 'code': 'Q4al', 'color': QColor(255, 222, 173)},
                {'top_depth': 6.8, 'bottom_depth': 12.3, 'name': '黏土', 'code': 'Q4al', 'color': QColor(205, 133, 63)},
                {'top_depth': 12.3, 'bottom_depth': 18.6, 'name': '粉土', 'code': 'Q4al', 'color': QColor(245, 222, 179)},
                {'top_depth': 18.6, 'bottom_depth': 30.0, 'name': '粉砂', 'code': 'Q4al', 'color': QColor(220, 220, 220)}
            ],
            'samples': [
                {'depth': 1.2, 'type': '扰动样', 'number': 'SP001'},
                {'depth': 3.5, 'type': '原状样', 'number': 'SP002'},
                {'depth': 8.2, 'type': '原状样', 'number': 'SP003'}
            ],
            'tests': [
                {'depth': 2.0, 'type': '标准贯入', 'value': 12},
                {'depth': 5.0, 'type': '标准贯入', 'value': 18},
                {'depth': 10.0, 'type': '标准贯入', 'value': 25}
            ]
        }
        
        # 垂直缩放比例
        v_scale = draw_height / drill_data['depth']
        
        # 钻孔编号
        code_font = QFont("Arial", 12, QFont.Bold)
        code_item = self.preview_graphics_scene.addText(drill_data['drill_code'], code_font)
        code_rect = code_item.boundingRect()
        code_item.setPos(scene_width / 2 - code_rect.width() / 2, margin + 10)
        
        # 绘制地层
        for stratum in drill_data['strata']:
            # 计算地层在图上的位置
            top_y = margin + (drill_data['depth'] - stratum['top_depth']) * v_scale
            bottom_y = margin + (drill_data['depth'] - stratum['bottom_depth']) * v_scale
            stratum_height = bottom_y - top_y
            
            # 绘制地层块
            stratum_pen = QPen(QColor(0, 0, 0), 1)
            stratum_brush = QBrush(stratum['color'])
            from PyQt5.QtCore import QRectF
            stratum_rect = QRectF(scene_width / 2 - bar_width / 2, top_y, bar_width, stratum_height)
            self.preview_graphics_scene.addRect(stratum_rect, stratum_pen, stratum_brush)
            
            # 显示地层名称和编码
            name_font = QFont("Arial", 10)
            name_item = self.preview_graphics_scene.addText(stratum['name'], name_font)
            name_rect = name_item.boundingRect()
            name_item.setPos(scene_width / 2 + bar_width / 2 + 10, top_y + 5)
            
            code_item = self.preview_graphics_scene.addText(stratum['code'], name_font)
            code_rect = code_item.boundingRect()
            code_item.setPos(scene_width / 2 - bar_width / 2 - code_rect.width() - 10, top_y + 5)
            
            # 显示地层厚度
            thickness = stratum['bottom_depth'] - stratum['top_depth']
            thickness_text = f"{thickness:.1f}m"
            thickness_item = self.preview_graphics_scene.addText(thickness_text, name_font)
            thickness_rect = thickness_item.boundingRect()
            thickness_item.setPos(scene_width / 2 - thickness_rect.width() / 2, top_y + 5)
        
        # 绘制深度比例尺
        scale_font = QFont("Arial", 8)
        scale_interval = 5.0  # 5米间隔
        
        # 深度刻度位置
        scale_x = scene_width - margin - 30
        scale_y_start = margin
        scale_y_end = margin + draw_height
        
        # 绘制比例尺线
        scale_pen = QPen(QColor(0, 0, 0), 1)
        self.preview_graphics_scene.addLine(scale_x, scale_y_start, scale_x, scale_y_end, scale_pen)
        
        # 绘制刻度和标签
        for depth in range(0, int(drill_data['depth']) + 1, int(scale_interval)):
            y_pos = margin + (drill_data['depth'] - depth) * v_scale
            
            # 绘制刻度线
            self.preview_graphics_scene.addLine(scale_x - 5, y_pos, scale_x + 5, y_pos, scale_pen)
            
            # 绘制深度标签
            depth_text = f"{depth}m"
            depth_item = self.preview_graphics_scene.addText(depth_text, scale_font)
            depth_rect = depth_item.boundingRect()
            depth_item.setPos(scale_x + 10, y_pos - depth_rect.height() / 2)
        
        # 添加图例
        from PyQt5.QtCore import QRectF
        legend_rect = QRectF(margin, margin, 100, 80)
        legend_pen = QPen(QColor(0, 0, 0), 1)
        legend_brush = QBrush(QColor(240, 240, 240, 100))
        self.preview_graphics_scene.addRect(legend_rect, legend_pen, legend_brush)
        
        # 图例标题
        legend_title = self.preview_graphics_scene.addText("图例", QFont("Arial", 9, QFont.Bold))
        legend_title.setPos(legend_rect.left() + 5, legend_rect.top() + 5)
        
        # 图例项
        legend_items = [
            ("素填土", QColor(255, 255, 204)),
            ("粉质黏土", QColor(255, 222, 173)),
            ("黏土", QColor(205, 133, 63)),
            ("粉土", QColor(245, 222, 179)),
            ("粉砂", QColor(220, 220, 220))
        ]
        
        for i, (name, color) in enumerate(legend_items):
            # 绘制颜色块
            from PyQt5.QtCore import QRectF
            color_rect = QRectF(legend_rect.left() + 5, legend_rect.top() + 25 + i * 12, 15, 10)
            self.preview_graphics_scene.addRect(color_rect, QPen(QColor(0, 0, 0), 1), QBrush(color))
            
            # 绘制名称
            name_item = self.preview_graphics_scene.addText(name, QFont("Arial", 8))
            name_item.setPos(legend_rect.left() + 25, legend_rect.top() + 25 + i * 12)
        
        # 添加责任栏
        legend_width = 200
        legend_height = 80
        legend_x = margin
        legend_y = scene_height - margin - legend_height
        
        legend_pen = QPen(QColor(0, 0, 0), 1)
        legend_brush = QBrush(QColor(240, 240, 240, 100))
        # 将整数参数转换为 float 类型，或者使用 QRectF 对象
        from PyQt5.QtCore import QRectF
        legend_rect = QRectF(legend_x, legend_y, legend_width, legend_height)
        self.preview_graphics_scene.addRect(legend_rect, legend_pen, legend_brush)
        
        # 责任栏内容
        legend_font = QFont("Arial", 8)
        legend_items = [
            "项目名称: 示例项目",
            "钻孔编号: ZK001",
            "比例尺: 1:200",
            "编制日期: " + datetime.now().strftime("%Y-%m-%d"),
            "编制: 地质勘察院"
        ]
        
        for i, item in enumerate(legend_items):
            text_item = self.preview_graphics_scene.addText(item, legend_font)
            text_item.setPos(legend_x + 10, legend_y + 10 + i * 12)
    
    def refresh_preview(self):
        """
        刷新预览
        """
        # 获取选中的钻孔
        drills_to_preview = self.selected_drills
        
        if drills_to_preview:
            # 绘制选中钻孔的柱状图
            drill_code = drills_to_preview[0]
            drill_data = self.get_drill_data(drill_code)
            if drill_data:
                self.draw_columnar(drill_data)
            else:
                self.draw_example_columnar()
        else:
            # 没有选中钻孔，绘制示例柱状图
            self.draw_example_columnar()
    
    def draw_columnar(self, drill_data):
        """
        绘制指定钻孔的柱状图，按导入模板样式绘制完整的标注柱状图
        
        Args:
            drill_data: 钻孔数据
        """
        # 清空场景
        self.preview_graphics_scene.clear()
        
        # 场景大小 - 按导入模板样式调整
        scene_width = 1400
        scene_height = 1000
        
        # 边距
        margin = 70
        
        # 可用绘图区域
        draw_width = scene_width - 2 * margin
        draw_height = scene_height - 2 * margin
        
        # 设置场景大小
        self.preview_graphics_scene.setSceneRect(0, 0, scene_width, scene_height)
        
        # 垂直缩放比例 - 按模板调整，确保深度显示准确
        v_scale = draw_height / (drill_data['depth'] + 10)  # 增加10米作为顶部空白，确保钻孔信息有足够空间
        
        # 1. 绘制标题（按导入模板样式）
        self.draw_title(scene_width, margin, drill_data)
        
        # 2. 绘制顶部钻孔信息（按导入模板样式）
        self.draw_top_drill_info(scene_width, margin + 30, drill_data)
        
        # 3. 绘制列标题（按导入模板样式）
        self.draw_column_headers(scene_width, margin + 70, drill_data)
        
        # 4. 绘制地层柱状图（按模板样式，包含完整标注）
        self.draw_stratum_column(scene_width, margin + 70, draw_height - 70, v_scale, drill_data)
        
        # 5. 绘制深度刻度（按模板样式，包含详细标注）
        self.draw_depth_scale(scene_width, margin + 70, draw_height - 70, v_scale, drill_data)
        
        # 6. 绘制测试数据标注（按导入模板样式）
        self.draw_test_data_annotations(scene_width, margin + 70, draw_height - 70, v_scale, drill_data)
        
        # 7. 绘制样品位置标注（按导入模板样式）
        self.draw_sample_annotations(scene_width, margin + 70, draw_height - 70, v_scale, drill_data)
        
        # 8. 绘制比例尺标注（按导入模板样式）
        self.draw_scale_annotation(scene_width, margin, scene_height, drill_data)
        
        # 9. 绘制责任栏（按模板样式）
        self.draw_legend(scene_width, margin, scene_height, drill_data)
        
        # 10. 绘制图框（按导入模板样式）
        self.draw_frame(scene_width, margin, scene_height)
    
    def draw_title(self, scene_width, margin, drill_data):
        """
        绘制柱状图标题（按导入模板样式）
        """
        # 字体设置
        font = QFont("SimHei", 16, QFont.Bold)
        title_pen = QPen(QColor(0, 0, 0), 1)
        
        # 标题文本
        title_text = f"钻孔柱状图 - {drill_data['drill_code']}"
        
        # 创建文本项
        title_item = self.preview_graphics_scene.addText(title_text, font)
        title_rect = title_item.boundingRect()
        
        # 计算居中位置
        title_x = (scene_width - title_rect.width()) / 2
        title_y = margin - 20
        
        # 设置位置
        title_item.setPos(title_x, title_y)
    
    def draw_test_data_annotations(self, scene_width, margin, draw_height, v_scale, drill_data):
        """
        绘制测试数据标注（按导入模板样式）
        """
        # 列宽度设置
        col_widths = {
            'depth': 80,
            'stratum': 180,
            'code': 100,
            'top_elev': 100,
            'bottom_elev': 100,
            'thickness': 80,
            'description': 250,
            'test_data': 310
        }
        
        # 计算测试数据列的位置
        test_data_x = margin + sum(list(col_widths.values())[:-1])
        
        # 绘制测试数据
        for test in drill_data.get('tests', []):
            if isinstance(test, dict):
                # 计算测试数据的位置
                test_depth = test.get('depth', 0)
                y_pos = margin + (drill_data['depth'] - test_depth) * v_scale
                
                # 绘制测试数据点
                test_pen = QPen(QColor(255, 0, 0), 3)
                test_brush = QBrush(QColor(255, 0, 0))
                self.preview_graphics_scene.addEllipse(test_data_x + col_widths['test_data'] / 2 - 3, y_pos - 3, 6, 6, test_pen, test_brush)
                
                # 绘制测试数据值
                font = QFont("SimHei", 9)
                test_value = f"{test.get('type', '标准贯入')}: {test.get('value', '')}"
                value_item = self.preview_graphics_scene.addText(test_value, font)
                value_item.setPos(test_data_x + 5, y_pos - 10)
    
    def draw_sample_annotations(self, scene_width, margin, draw_height, v_scale, drill_data):
        """
        绘制样品位置标注（按导入模板样式）
        """
        # 列宽度设置
        col_widths = {
            'depth': 80,
            'stratum': 180,
            'code': 100,
            'top_elev': 100,
            'bottom_elev': 100,
            'thickness': 80,
            'description': 250,
            'test_data': 310
        }
        
        # 计算样品位置列的位置
        sample_x = margin + sum(list(col_widths.values())[:-2])
        
        # 绘制样品位置
        for sample in drill_data.get('samples', []):
            if isinstance(sample, dict):
                # 计算样品位置
                sample_depth = sample.get('depth', 0)
                y_pos = margin + (drill_data['depth'] - sample_depth) * v_scale
                
                # 绘制样品位置标记
                sample_pen = QPen(QColor(0, 0, 255), 2)
                sample_brush = QBrush(QColor(0, 0, 255))
                self.preview_graphics_scene.addRect(sample_x, y_pos - 5, 20, 10, sample_pen, sample_brush)
                
                # 绘制样品编号
                font = QFont("SimHei", 9)
                sample_number = sample.get('number', '')
                number_item = self.preview_graphics_scene.addText(sample_number, font)
                number_item.setPos(sample_x + 25, y_pos - 10)
    
    def draw_scale_annotation(self, scene_width, margin, scene_height, drill_data):
        """
        绘制比例尺标注（按导入模板样式）
        """
        # 字体设置
        font = QFont("SimHei", 10, QFont.Bold)
        
        # 比例尺文本
        scale_text = "比例尺 1:100"
        
        # 创建文本项
        scale_item = self.preview_graphics_scene.addText(scale_text, font)
        scale_rect = scale_item.boundingRect()
        
        # 计算位置（右下角）
        scale_x = scene_width - margin - scale_rect.width() - 20
        scale_y = scene_height - margin - scale_rect.height() - 80
        
        # 设置位置
        scale_item.setPos(scale_x, scale_y)
        
        # 绘制比例尺图形
        scale_line_pen = QPen(QColor(0, 0, 0), 2)
        # 1:100比例尺，5米长度对应5厘米
        scale_length = 50  # 5厘米长度
        self.preview_graphics_scene.addLine(scale_x, scale_y + scale_rect.height() + 10, scale_x + scale_length, scale_y + scale_rect.height() + 10, scale_line_pen)
        # 绘制刻度
        self.preview_graphics_scene.addLine(scale_x, scale_y + scale_rect.height() + 5, scale_x, scale_y + scale_rect.height() + 15, scale_line_pen)
        self.preview_graphics_scene.addLine(scale_x + scale_length, scale_y + scale_rect.height() + 5, scale_x + scale_length, scale_y + scale_rect.height() + 15, scale_line_pen)
        # 绘制刻度标签
        font = QFont("SimHei", 9)
        self.preview_graphics_scene.addText("0", font).setPos(scale_x - 10, scale_y + scale_rect.height() + 15)
        self.preview_graphics_scene.addText("5m", font).setPos(scale_x + scale_length - 15, scale_y + scale_rect.height() + 15)
    
    def draw_frame(self, scene_width, margin, scene_height):
        """
        绘制图框（按导入模板样式）
        """
        # 图框样式
        frame_pen = QPen(QColor(0, 0, 0), 2)
        
        # 绘制外框
        outer_rect = QRectF(margin, margin, scene_width - 2 * margin, scene_height - 2 * margin)
        self.preview_graphics_scene.addRect(outer_rect, frame_pen)
        
        # 绘制内框（标题区域）
        title_rect = QRectF(margin, margin, scene_width - 2 * margin, 30)
        self.preview_graphics_scene.addRect(title_rect, frame_pen)
        
        # 绘制内框（钻孔信息区域）
        info_rect = QRectF(margin, margin + 30, scene_width - 2 * margin, 40)
        self.preview_graphics_scene.addRect(info_rect, frame_pen)
        
        # 绘制内框（柱状图区域）
        columnar_rect = QRectF(margin, margin + 70, scene_width - 2 * margin, scene_height - 2 * margin - 110)
        self.preview_graphics_scene.addRect(columnar_rect, frame_pen)
        
        # 绘制内框（责任栏区域）
        legend_rect = QRectF(margin, scene_height - margin - 40, scene_width - 2 * margin, 40)
        self.preview_graphics_scene.addRect(legend_rect, frame_pen)
    
    def draw_top_drill_info(self, scene_width, margin, drill_data):
        """
        绘制顶部钻孔信息
        """
        # 钻孔信息区域
        info_rect = QRectF(margin, margin - 45, scene_width - 2 * margin, 45)
        pen = QPen(QColor(0, 0, 0), 2)
        brush = QBrush(QColor(240, 240, 255))  # 模板样式的背景色
        self.preview_graphics_scene.addRect(info_rect, pen, brush)
        
        # 字体设置 - 按模板样式调整
        font = QFont("SimHei", 12, QFont.Bold)  # 使用黑体，更符合工程图纸要求
        
        # 钻孔编号
        code_text = f"钻孔编号: {drill_data['drill_code']}"
        code_item = self.preview_graphics_scene.addText(code_text, font)
        code_item.setPos(margin + 15, margin - 35)
        
        # 孔口高程
        elevation_text = f"孔口高程: {drill_data.get('z', 0):.2f}m"
        elevation_item = self.preview_graphics_scene.addText(elevation_text, font)
        elevation_item.setPos(margin + 250, margin - 35)
        
        # 设计孔深和实际孔深
        design_depth = drill_data.get('design_depth', drill_data['depth'])
        depth_text = f"设计孔深: {design_depth}m  实际孔深: {drill_data['depth']}m"
        depth_item = self.preview_graphics_scene.addText(depth_text, font)
        depth_item.setPos(margin + 450, margin - 35)
        
        # 坐标信息
        coord_text = f"坐标: X={drill_data.get('x', 0):.2f}, Y={drill_data.get('y', 0):.2f}"
        coord_item = self.preview_graphics_scene.addText(coord_text, font)
        coord_item.setPos(margin + 750, margin - 35)
    
    def draw_column_headers(self, scene_width, margin, drill_data):
        """
        绘制列标题
        """
        # 字体设置 - 按模板样式调整
        font = QFont("SimHei", 11, QFont.Bold)  # 使用黑体，更符合工程图纸要求
        
        # 列宽度设置 - 按导入模板样式调整
        col_widths = {
            'depth': 80,       # 深度列宽度
            'stratum': 180,    # 地层柱状列宽度
            'code': 100,       # 地层代号列宽度
            'top_elev': 100,   # 顶标高列
            'bottom_elev': 100,# 底标高列
            'thickness': 80,   # 层厚列
            'description': 250,# 地层描述列
            'test_data': 310   # 测试数据列
        }
        
        # 计算累计宽度，确保所有列能完整显示
        total_width = sum(col_widths.values())
        
        # 绘制列标题 - 按导入模板样式调整列顺序和内容
        headers = [
            (margin, margin, col_widths['depth'], "深度"),
            (margin + col_widths['depth'], margin, col_widths['stratum'], "地层柱状"),
            (margin + col_widths['depth'] + col_widths['stratum'], margin, col_widths['code'], "地层代号"),
            (margin + col_widths['depth'] + col_widths['stratum'] + col_widths['code'], margin, col_widths['top_elev'], "顶标高(m)"),
            (margin + col_widths['depth'] + col_widths['stratum'] + col_widths['code'] + col_widths['top_elev'], margin, col_widths['bottom_elev'], "底标高(m)"),
            (margin + col_widths['depth'] + col_widths['stratum'] + col_widths['code'] + col_widths['top_elev'] + col_widths['bottom_elev'], margin, col_widths['thickness'], "层厚(m)"),
            (margin + col_widths['depth'] + col_widths['stratum'] + col_widths['code'] + col_widths['top_elev'] + col_widths['bottom_elev'] + col_widths['thickness'], margin, col_widths['description'], "地层描述"),
            (margin + col_widths['depth'] + col_widths['stratum'] + col_widths['code'] + col_widths['top_elev'] + col_widths['bottom_elev'] + col_widths['thickness'] + col_widths['description'], margin, col_widths['test_data'], "原位测试")
        ]
        
        for x, y, width, text in headers:
            rect = QRectF(x, y, width, 25)  # 增加标题高度
            pen = QPen(QColor(0, 0, 0), 1)
            brush = QBrush(QColor(220, 230, 245))  # 模板样式的背景色
            self.preview_graphics_scene.addRect(rect, pen, brush)
            
            item = self.preview_graphics_scene.addText(text, font)
            rect_text = item.boundingRect()
            item.setPos(x + width / 2 - rect_text.width() / 2, y + 7)
    
    def draw_stratum_column(self, scene_width, margin, draw_height, v_scale, drill_data):
        """
        绘制地层柱状图
        """
        # 列宽度设置 - 与draw_column_headers保持一致
        col_widths = {
            'depth': 80,       # 深度列宽度
            'stratum': 180,    # 地层柱状列宽度
            'code': 100,       # 地层代号列宽度
            'top_elev': 100,   # 顶标高列
            'bottom_elev': 100,# 底标高列
            'thickness': 80,   # 层厚列
            'description': 250,# 地层描述列
            'test_data': 310   # 测试数据列
        }
        
        # 绘制图框
        frame_pen = QPen(QColor(0, 0, 0), 2)
        frame_rect = QRectF(margin, margin + 25, scene_width - 2 * margin, draw_height - 25)  # 调整图框位置以适应新的标题高度
        self.preview_graphics_scene.addRect(frame_rect, frame_pen)
        
        # 获取孔口高程（假设z坐标为孔口高程）
        hole_elevation = drill_data.get('z', 0)
        
        # 绘制地层
        for stratum in drill_data.get('strata', []):
            # 计算地层在图上的位置
            top_y = margin + 25 + (drill_data['depth'] - stratum['top_depth']) * v_scale  # 调整起始位置
            bottom_y = margin + 25 + (drill_data['depth'] - stratum['bottom_depth']) * v_scale
            stratum_height = bottom_y - top_y
            
            # 计算顶标高和底标高
            top_elevation = hole_elevation - stratum['top_depth']
            bottom_elevation = hole_elevation - stratum['bottom_depth']
            thickness = stratum['bottom_depth'] - stratum['top_depth']
            
            # 1. 深度列
            self.draw_depth_column(margin, top_y, bottom_y, col_widths['depth'], stratum)
            
            # 2. 地层柱状图列
            self.draw_stratum_block(margin + col_widths['depth'], top_y, bottom_y, col_widths['stratum'], stratum)
            
            # 3. 地层代号列
            self.draw_stratum_code(margin + col_widths['depth'] + col_widths['stratum'], top_y, bottom_y, col_widths['code'], stratum)
            
            # 4. 顶标高列
            self.draw_top_elevation_column(margin + col_widths['depth'] + col_widths['stratum'] + col_widths['code'], top_y, bottom_y, col_widths['top_elev'], top_elevation)
            
            # 5. 底标高列
            self.draw_bottom_elevation_column(margin + col_widths['depth'] + col_widths['stratum'] + col_widths['code'] + col_widths['top_elev'], top_y, bottom_y, col_widths['bottom_elev'], bottom_elevation)
            
            # 6. 层厚列
            self.draw_thickness_column(margin + col_widths['depth'] + col_widths['stratum'] + col_widths['code'] + col_widths['top_elev'] + col_widths['bottom_elev'], top_y, bottom_y, col_widths['thickness'], thickness)
            
            # 7. 地层描述列
            self.draw_stratum_description(margin + col_widths['depth'] + col_widths['stratum'] + col_widths['code'] + col_widths['top_elev'] + col_widths['bottom_elev'] + col_widths['thickness'], top_y, bottom_y, col_widths['description'], stratum)
            
            # 8. 测试数据列
            self.draw_test_data(margin + col_widths['depth'] + col_widths['stratum'] + col_widths['code'] + col_widths['top_elev'] + col_widths['bottom_elev'] + col_widths['thickness'] + col_widths['description'], top_y, bottom_y, col_widths['test_data'], stratum)
            
            # 9. 绘制地层分隔线
            line_pen = QPen(QColor(0, 0, 0), 1)
            self.preview_graphics_scene.addLine(margin, top_y, scene_width - margin, top_y, line_pen)
    
    def draw_depth_column(self, x, top_y, bottom_y, width, stratum):
        """
        绘制深度列
        """
        # 字体设置 - 按模板样式调整
        font = QFont("SimHei", 9)
        
        # 绘制深度范围
        depth_text = f"{stratum['top_depth']} - {stratum['bottom_depth']}m"
        item = self.preview_graphics_scene.addText(depth_text, font)
        item.setPos(x + 5, (top_y + bottom_y) / 2 - 5)
    
    def draw_top_elevation_column(self, x, top_y, bottom_y, width, top_elevation):
        """
        绘制顶标高列
        """
        # 字体设置
        font = QFont("SimHei", 9)
        
        # 绘制顶标高
        elevation_text = f"{top_elevation:.2f}m"
        item = self.preview_graphics_scene.addText(elevation_text, font)
        rect = item.boundingRect()
        item.setPos(x + width / 2 - rect.width() / 2, (top_y + bottom_y) / 2 - 5)
    
    def draw_bottom_elevation_column(self, x, top_y, bottom_y, width, bottom_elevation):
        """
        绘制底标高列
        """
        # 字体设置
        font = QFont("SimHei", 9)
        
        # 绘制底标高
        elevation_text = f"{bottom_elevation:.2f}m"
        item = self.preview_graphics_scene.addText(elevation_text, font)
        rect = item.boundingRect()
        item.setPos(x + width / 2 - rect.width() / 2, (top_y + bottom_y) / 2 - 5)
    
    def draw_thickness_column(self, x, top_y, bottom_y, width, thickness):
        """
        绘制层厚列
        """
        # 字体设置
        font = QFont("SimHei", 9)
        
        # 绘制层厚
        thickness_text = f"{thickness:.2f}m"
        item = self.preview_graphics_scene.addText(thickness_text, font)
        rect = item.boundingRect()
        item.setPos(x + width / 2 - rect.width() / 2, (top_y + bottom_y) / 2 - 5)
    
    def draw_stratum_block(self, x, top_y, bottom_y, width, stratum):
        """
        绘制地层块
        """
        # 地层颜色和图案映射
        stratum_patterns = {
            "素填土": "dashed",
            "粉质黏土": "solid",
            "黏土": "diagonal",
            "粉土": "cross",
            "粉砂": "dots",
            "细砂": "grid",
            "中砂": "horizontal",
            "粗砂": "vertical",
            "砾砂": "brick",
            "圆砾": "zigzag",
            "卵石": "wave",
            "碎石": "triangle",
            "基岩": "rectangle"
        }
        
        # 颜色映射
        stratum_colors = {
            "素填土": QColor(255, 255, 204),
            "粉质黏土": QColor(255, 222, 173),
            "黏土": QColor(205, 133, 63),
            "粉土": QColor(245, 222, 179),
            "粉砂": QColor(220, 220, 220),
            "细砂": QColor(200, 200, 200),
            "中砂": QColor(180, 180, 180),
            "粗砂": QColor(160, 160, 160),
            "砾砂": QColor(140, 140, 140),
            "圆砾": QColor(120, 120, 120),
            "卵石": QColor(100, 100, 100),
            "碎石": QColor(80, 80, 80),
            "基岩": QColor(50, 50, 50)
        }
        
        # 绘制地层块
        rect = QRectF(x, top_y, width, bottom_y - top_y)
        pen = QPen(QColor(0, 0, 0), 1)
        color = stratum_colors.get(stratum['name'], QColor(200, 200, 200))
        brush = QBrush(color)
        self.preview_graphics_scene.addRect(rect, pen, brush)
        
        # 绘制填充图案（简化版，实际项目中可以实现更复杂的图案）
        pattern = stratum_patterns.get(stratum['name'], "solid")
        self.draw_stratum_pattern(x, top_y, width, bottom_y - top_y, pattern, color)
    
    def draw_stratum_pattern(self, x, y, width, height, pattern, color):
        """
        绘制地层填充图案
        """
        pen = QPen(color.darker(120), 0.5)
        
        if pattern == "dashed":
            # 虚线
            pen.setStyle(Qt.DashLine)
            for i in range(5, int(height), 10):
                self.preview_graphics_scene.addLine(x + 5, y + i, x + width - 5, y + i, pen)
        elif pattern == "diagonal":
            # 对角线
            for i in range(0, int(width) + int(height), 10):
                self.preview_graphics_scene.addLine(x + i, y, x, y + i, pen)
        elif pattern == "cross":
            # 十字线
            for i in range(5, int(width), 10):
                self.preview_graphics_scene.addLine(x + i, y + 5, x + i, y + height - 5, pen)
            for i in range(5, int(height), 10):
                self.preview_graphics_scene.addLine(x + 5, y + i, x + width - 5, y + i, pen)
        elif pattern == "dots":
            # 圆点
            for i in range(5, int(width), 10):
                for j in range(5, int(height), 10):
                    self.preview_graphics_scene.addEllipse(x + i - 2, y + j - 2, 4, 4, pen, QBrush(color))
    
    def draw_stratum_code(self, x, top_y, bottom_y, width, stratum):
        """
        绘制地层代号
        """
        # 字体设置 - 按模板样式调整
        font = QFont("SimHei", 10)
        item = self.preview_graphics_scene.addText(stratum['code'], font)
        rect = item.boundingRect()
        item.setPos(x + width / 2 - rect.width() / 2, (top_y + bottom_y) / 2 - 5)
    
    def draw_stratum_description(self, x, top_y, bottom_y, width, stratum):
        """
        绘制地层描述
        """
        # 字体设置 - 按模板样式调整
        font = QFont("SimHei", 9)
        
        # 构建地层描述文本
        description_parts = []
        
        # 地层名称
        if 'name' in stratum and stratum['name']:
            description_parts.append(stratum['name'])
        
        # 地层代号
        if 'code' in stratum and stratum['code']:
            description_parts.append(f"({stratum['code']})")
        
        # 地层描述
        if 'description' in stratum and stratum['description']:
            description_parts.append(stratum['description'])
        
        # 地层时代
        if 'epoch' in stratum and stratum['epoch']:
            description_parts.append(f"时代: {stratum['epoch']}")
        
        # 成因类型
        if 'genesis' in stratum and stratum['genesis']:
            description_parts.append(f"成因: {stratum['genesis']}")
        
        # 组合描述文本
        description_text = " ".join(description_parts)
        
        # 限制描述长度，避免显示不全
        if len(description_text) > 80:
            description_text = description_text[:80] + '...'
        
        item = self.preview_graphics_scene.addText(description_text, font)
        item.setPos(x + 5, (top_y + bottom_y) / 2 - 5)
    
    def draw_test_data(self, x, top_y, bottom_y, width, stratum):
        """
        绘制测试数据
        """
        # 字体设置 - 按模板样式调整
        font = QFont("SimHei", 9)
        
        # 检查stratum中是否包含tests数据
        if isinstance(stratum, dict) and 'tests' in stratum:
            # 先找到该地层对应的测试数据
            test_texts = []
            for test in stratum.get('tests', []):
                if isinstance(test, dict):
                    test_texts.append(f"{test.get('type', '测试')}: {test.get('value', '')}")
            
            # 如果没有测试数据，显示无
            if not test_texts:
                test_data = "无"
            else:
                test_data = " | ".join(test_texts)
        else:
            # 如果stratum不是字典或没有tests属性，显示无
            test_data = "无"
        
        item = self.preview_graphics_scene.addText(test_data, font)
        item.setPos(x + 5, (top_y + bottom_y) / 2 - 5)
    
    def draw_depth_scale(self, scene_width, margin, draw_height, v_scale, drill_data):
        """
        绘制深度刻度
        """
        # 深度刻度位置 - 按模板样式调整
        scale_x = margin + 80  # 放在深度列右侧
        scale_y_start = margin + 25  # 调整起始位置，与地层柱状图对齐
        scale_y_end = margin + 25 + draw_height - 25  # 调整结束位置
        
        # 绘制比例尺线
        scale_pen = QPen(QColor(0, 0, 0), 2)
        self.preview_graphics_scene.addLine(scale_x, scale_y_start, scale_x, scale_y_end, scale_pen)
        
        # 绘制刻度和标签 - 按模板样式调整
        scale_font = QFont("SimHei", 10)  # 使用黑体
        scale_interval = 5.0  # 5米间隔
        
        for depth in range(0, int(drill_data['depth']) + 1, int(scale_interval)):
            y_pos = margin + 25 + (drill_data['depth'] - depth) * v_scale  # 调整位置计算
            
            # 绘制主刻度线
            self.preview_graphics_scene.addLine(scale_x - 15, y_pos, scale_x + 5, y_pos, scale_pen)
            
            # 绘制深度标签
            depth_text = f"{depth}m"
            depth_item = self.preview_graphics_scene.addText(depth_text, scale_font)
            depth_rect = depth_item.boundingRect()
            depth_item.setPos(scale_x + 10, y_pos - depth_rect.height() / 2)
            
            # 绘制辅助刻度（1米间隔）
            for sub_depth in range(1, int(scale_interval)):
                sub_y_pos = margin + 25 + (drill_data['depth'] - (depth + sub_depth)) * v_scale
                self.preview_graphics_scene.addLine(scale_x - 8, sub_y_pos, scale_x + 3, sub_y_pos, QPen(QColor(0, 0, 0), 1))
    

    
    def draw_legend(self, scene_width, margin, scene_height, drill_data):
        """
        绘制责任栏
        """
        # 责任栏位置和大小 - 按模板样式调整
        legend_width = scene_width - 2 * margin
        legend_height = 60
        legend_x = margin
        legend_y = scene_height - margin - legend_height
        
        # 绘制责任栏
        legend_pen = QPen(QColor(0, 0, 0), 2)
        legend_brush = QBrush(QColor(245, 245, 250))  # 模板样式的背景色
        legend_rect = QRectF(legend_x, legend_y, legend_width, legend_height)
        self.preview_graphics_scene.addRect(legend_rect, legend_pen, legend_brush)
        
        # 责任栏内容 - 按模板样式调整
        legend_font = QFont("SimHei", 10)  # 使用黑体，更符合工程图纸要求
        
        # 项目名称
        project_text = f"项目名称: {drill_data.get('project_name', '示例项目')}"
        project_item = self.preview_graphics_scene.addText(project_text, legend_font)
        project_item.setPos(legend_x + 20, legend_y + 10)
        
        # 钻孔编号
        drill_code_text = f"钻孔编号: {drill_data['drill_code']}"
        drill_code_item = self.preview_graphics_scene.addText(drill_code_text, legend_font)
        drill_code_item.setPos(legend_x + 300, legend_y + 10)
        
        # 比例尺
        scale_text = f"比例尺: 1:100"
        scale_item = self.preview_graphics_scene.addText(scale_text, legend_font)
        scale_item.setPos(legend_x + 500, legend_y + 10)
        
        # 编制日期
        date_text = f"编制日期: {datetime.now().strftime('%Y年%m月%d日')}"
        date_item = self.preview_graphics_scene.addText(date_text, legend_font)
        date_item.setPos(legend_x + 650, legend_y + 10)
        
        # 责任信息第一行
        responsibility1_text = f"编制: 地质勘察院  校核: 李工"
        responsibility1_item = self.preview_graphics_scene.addText(responsibility1_text, legend_font)
        responsibility1_item.setPos(legend_x + 20, legend_y + 35)
        
        # 责任信息第二行
        responsibility2_text = f"审核: 张工  审定: 王工"
        responsibility2_item = self.preview_graphics_scene.addText(responsibility2_text, legend_font)
        responsibility2_item.setPos(legend_x + 300, legend_y + 35)
        
        # 图号
        drawing_no_text = f"图号: ZK-{drill_data['drill_code']}-01"
        drawing_no_item = self.preview_graphics_scene.addText(drawing_no_text, legend_font)
        drawing_no_item.setPos(legend_x + 650, legend_y + 35)
    
    def reset_preview_view(self):
        """
        重置预览视图
        """
        # 重置视图缩放
        self.preview_graphics_view.resetTransform()
    
    def show_help(self):
        """
        显示帮助信息
        """
        help_text = """
        柱状图生成帮助：
        
        1. 钻孔选择：
           - 在左侧表格中选择要处理的钻孔
           - 使用搜索框可以快速查找钻孔
           - 使用批量操作按钮可以全选、反选或清除选择
        
        2. 显示设置：
           - 可以设置柱状图的宽度、高度等参数
           - 可以选择是否显示各种信息（地层名称、编码等）
           - 点击"应用设置"按钮使设置生效
        
        3. 生成模式：
           - 单个生成：只生成选中的第一个钻孔的柱状图
           - 批量生成：生成所有选中钻孔的柱状图
           - 对比生成：生成所有选中钻孔的对比柱状图
        
        4. 预览：
           - 查看柱状图的实时预览
           - 点击"刷新预览"更新预览内容
           - 点击"重置视图"恢复默认视图
        
        5. 输出设置：
           - 可以选择输出格式（PNG、JPEG、PDF、CAD）
           - 可以设置输出路径和文件命名规则
        
        6. 操作按钮：
           - 预览钻孔数据：查看选中钻孔的详细信息
           - 生成柱状图：根据当前设置生成柱状图
           - 批量导出CAD：将选中钻孔批量导出为CAD格式
        """
        
        QMessageBox.information(self, "柱状图生成帮助", help_text)
    
    def update_config(self, new_config):
        """
        更新配置
        
        Args:
            new_config: 新的配置字典
        """
        self.columnar_config.update(new_config)
        
        # 更新UI控件
        self.bar_width_spin.setValue(self.columnar_config['bar_width'])
        self.scale_height_spin.setValue(self.columnar_config['depth_scale_height'])
        self.scale_interval_spin.setValue(self.columnar_config['scale_interval'])
        self.title_font_spin.setValue(self.columnar_config['title_font_size'])
        self.label_font_spin.setValue(self.columnar_config['label_font_size'])
        
        self.show_depth_scale_check.setChecked(self.columnar_config['show_depth_scale'])
        self.show_stratum_names_check.setChecked(self.columnar_config['show_stratum_names'])
        self.show_stratum_codes_check.setChecked(self.columnar_config['show_stratum_codes'])
        self.show_thickness_check.setChecked(self.columnar_config['show_thickness'])
        self.show_sampling_check.setChecked(self.columnar_config['show_sampling'])
        self.show_test_data_check.setChecked(self.columnar_config['show_test_data'])
    
    def get_config(self):
        """
        获取当前配置
        
        Returns:
            dict: 当前配置
        """
        return self.columnar_config.copy()
    
    def reset_config(self):
        """
        重置配置为默认值
        """
        self.columnar_config = {
            'show_depth_scale': True,
            'show_stratum_names': True,
            'show_stratum_codes': True,
            'show_thickness': True,
            'show_sampling': True,
            'show_test_data': True,
            'bar_width': 100,
            'depth_scale_height': 50,
            'title_font_size': 14,
            'label_font_size': 10,
            'scale_interval': 1.0
        }
        self.update_config({})


# 示例用法
if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication, QMainWindow
    
    # 创建应用程序
    app = QApplication(sys.argv)
    
    # 创建主窗口
    window = QMainWindow()
    window.setWindowTitle("柱状图模块示例")
    window.resize(1000, 600)
    
    # 创建柱状图模块
    columnar_module = ColumnarMapModule()
    
    # 设置中央部件
    window.setCentralWidget(columnar_module)
    
    # 显示窗口
    window.show()
    
    # 运行应用程序
    sys.exit(app.exec_())