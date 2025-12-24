# -*- coding: utf-8 -*-
"""
地层管理模块
负责处理地层数据的输入、编辑和管理功能，包括项目标准地层表、地层数据的CRUD操作等
"""
import logging
import json
import os
import sys

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QGroupBox, QLabel, 
    QPushButton, QTableWidget, QTableWidgetItem, QComboBox, QLineEdit, 
    QTextEdit, QHeaderView, QGridLayout, QMessageBox, QFileDialog,
    QSpinBox, QDoubleSpinBox, QSplitter, QFrame, QDialog, QDialogButtonBox
)
from PyQt5.QtCore import Qt, pyqtSignal, QSortFilterProxyModel
from PyQt5.QtGui import QColor, QFont

# 设置日志
logger = logging.getLogger(__name__)


class LayerManagerModule(QWidget):
    """
    地层管理模块
    提供地层数据的管理功能
    """
    
    # 信号定义
    layer_data_updated = pyqtSignal(dict)  # 地层数据更新信号
    standard_layer_updated = pyqtSignal(dict)  # 标准地层表更新信号
    
    def __init__(self, business_manager=None, parent=None):
        """
        初始化地层管理模块
        
        Args:
            business_manager: 业务管理器实例
            parent: 父窗口
        """
        super().__init__(parent)
        self.business_manager = business_manager
        self.parent = parent
        
        # 初始化数据
        self.project_id = None  # 当前项目ID
        self.standard_layers = []  # 标准地层表
        self.current_drill_layers = []  # 当前钻孔的地层数据
        
        # 初始化UI
        self.init_ui()
    
    def init_ui(self):
        """
        初始化用户界面
        """
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 项目选择区域
        project_layout = QHBoxLayout()
        project_label = QLabel("项目：")
        self.project_combo = QComboBox()
        self.refresh_project_btn = QPushButton("刷新")
        self.refresh_project_btn.clicked.connect(self.refresh_projects)
        
        project_layout.addWidget(project_label)
        project_layout.addWidget(self.project_combo)
        project_layout.addWidget(self.refresh_project_btn)
        project_layout.addStretch()
        
        main_layout.addLayout(project_layout)
        
        # 标签页
        self.tabs = QTabWidget()
        
        # 标准地层表标签页
        self.standard_layers_widget = QWidget()
        self.init_standard_layers_tab()
        self.tabs.addTab(self.standard_layers_widget, "标准地层表")
        
        # 地层数据管理标签页
        self.layer_data_widget = QWidget()
        self.init_layer_data_tab()
        self.tabs.addTab(self.layer_data_widget, "地层数据管理")
        
        main_layout.addWidget(self.tabs)
        
        # 初始化项目列表
        self.refresh_projects()
    
    def init_standard_layers_tab(self):
        """
        初始化标准地层表标签页
        """
        # 主布局
        layout = QVBoxLayout(self.standard_layers_widget)
        
        # 操作按钮区域
        button_layout = QHBoxLayout()
        self.add_layer_btn = QPushButton("添加地层")
        self.add_layer_btn.clicked.connect(self.add_standard_layer)
        
        self.edit_layer_btn = QPushButton("编辑地层")
        self.edit_layer_btn.clicked.connect(self.edit_standard_layer)
        self.edit_layer_btn.setEnabled(False)
        
        self.delete_layer_btn = QPushButton("删除地层")
        self.delete_layer_btn.clicked.connect(self.delete_standard_layer)
        self.delete_layer_btn.setEnabled(False)
        
        self.import_btn = QPushButton("导入")
        self.import_btn.clicked.connect(self.import_standard_layers)
        
        self.export_btn = QPushButton("导出")
        self.export_btn.clicked.connect(self.export_standard_layers)
        
        button_layout.addWidget(self.add_layer_btn)
        button_layout.addWidget(self.edit_layer_btn)
        button_layout.addWidget(self.delete_layer_btn)
        button_layout.addStretch()
        button_layout.addWidget(self.import_btn)
        button_layout.addWidget(self.export_btn)
        
        layout.addLayout(button_layout)
        
        # 搜索和筛选区域
        search_layout = QHBoxLayout()
        search_label = QLabel("搜索地层：")
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("输入地层名称、代号等关键词")
        self.search_edit.textChanged.connect(self.filter_standard_layers)
        
        search_layout.addWidget(search_label)
        search_layout.addWidget(self.search_edit)
        
        layout.addLayout(search_layout)
        
        # 标准地层表格
        self.standard_layers_table = QTableWidget()
        self.standard_layers_table.setColumnCount(7)
        self.standard_layers_table.setHorizontalHeaderLabels([
            "层号", "地层名称", "地层代号", "地层描述", "颜色代码", "压缩模量", "承载力特征值"
        ])
        
        # 设置表格属性
        self.standard_layers_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.standard_layers_table.setAlternatingRowColors(True)
        self.standard_layers_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.standard_layers_table.cellClicked.connect(self.on_standard_layer_selected)
        
        layout.addWidget(self.standard_layers_table)
    
    def init_layer_data_tab(self):
        """
        初始化地层数据管理标签页
        """
        # 主布局
        layout = QVBoxLayout(self.layer_data_widget)
        
        # 钻孔选择区域
        drill_layout = QHBoxLayout()
        drill_label = QLabel("钻孔：")
        self.drill_combo = QComboBox()
        self.refresh_drills_btn = QPushButton("刷新")
        self.refresh_drills_btn.clicked.connect(self.refresh_drills)
        
        drill_layout.addWidget(drill_label)
        drill_layout.addWidget(self.drill_combo)
        drill_layout.addWidget(self.refresh_drills_btn)
        drill_layout.addStretch()
        
        layout.addLayout(drill_layout)
        
        # 分割器
        splitter = QSplitter(Qt.Vertical)
        
        # 地层数据表格区域
        table_group = QGroupBox("钻孔地层数据")
        table_layout = QVBoxLayout(table_group)
        
        # 操作按钮
        layer_op_layout = QHBoxLayout()
        self.add_drill_layer_btn = QPushButton("添加地层")
        self.add_drill_layer_btn.clicked.connect(self.add_drill_layer)
        
        self.edit_drill_layer_btn = QPushButton("编辑地层")
        self.edit_drill_layer_btn.clicked.connect(self.edit_drill_layer)
        self.edit_drill_layer_btn.setEnabled(False)
        
        self.delete_drill_layer_btn = QPushButton("删除地层")
        self.delete_drill_layer_btn.clicked.connect(self.delete_drill_layer)
        self.delete_drill_layer_btn.setEnabled(False)
        
        self.from_standard_btn = QPushButton("从标准地层导入")
        self.from_standard_btn.clicked.connect(self.from_standard_layers)
        
        layer_op_layout.addWidget(self.add_drill_layer_btn)
        layer_op_layout.addWidget(self.edit_drill_layer_btn)
        layer_op_layout.addWidget(self.delete_drill_layer_btn)
        layer_op_layout.addWidget(self.from_standard_btn)
        layer_op_layout.addStretch()
        
        table_layout.addLayout(layer_op_layout)
        
        # 地层数据表格
        self.drill_layers_table = QTableWidget()
        self.drill_layers_table.setColumnCount(7)
        self.drill_layers_table.setHorizontalHeaderLabels([
            "层号", "层底深度(m)", "层厚(m)", "地层名称", "地层代号", "描述", "备注"
        ])
        
        # 设置表格属性
        self.drill_layers_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.drill_layers_table.setAlternatingRowColors(True)
        self.drill_layers_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.drill_layers_table.cellClicked.connect(self.on_drill_layer_selected)
        
        table_layout.addWidget(self.drill_layers_table)
        
        # 地质描述编辑区域
        desc_group = QGroupBox("详细地质描述")
        desc_layout = QVBoxLayout(desc_group)
        
        self.desc_text_edit = QTextEdit()
        self.desc_text_edit.setPlaceholderText("输入详细的地质描述...")
        
        desc_layout.addWidget(self.desc_text_edit)
        
        # 保存按钮
        save_layout = QHBoxLayout()
        self.save_desc_btn = QPushButton("保存描述")
        self.save_desc_btn.clicked.connect(self.save_description)
        
        save_layout.addWidget(self.save_desc_btn)
        save_layout.addStretch()
        
        desc_layout.addLayout(save_layout)
        
        # 添加到分割器
        splitter.addWidget(table_group)
        splitter.addWidget(desc_group)
        
        # 设置分割器比例
        splitter.setSizes([600, 300])
        
        layout.addWidget(splitter)
        
        # 连接钻孔选择信号
        self.drill_combo.currentIndexChanged.connect(self.on_drill_changed)
    
    def refresh_projects(self):
        """
        刷新项目列表
        """
        try:
            # 清空现有项目
            self.project_combo.clear()
            
            # 从业务管理器获取项目列表
            projects = []
            if self.business_manager:
                projects = self.business_manager.get_projects()
            else:
                # 使用模拟数据
                projects = [
                    {"id": "1", "name": "工程项目A", "code": "PROJ-A"},
                    {"id": "2", "name": "工程项目B", "code": "PROJ-B"},
                    {"id": "3", "name": "工程项目C", "code": "PROJ-C"}
                ]
            
            # 添加项目到下拉列表
            for project in projects:
                self.project_combo.addItem(
                    f"{project['name']} ({project['code']})", 
                    project['id']
                )
            
            # 如果有项目，选择第一个
            if self.project_combo.count() > 0:
                self.project_combo.setCurrentIndex(0)
                self.on_project_changed(0)
                
        except Exception as e:
            logger.error(f"刷新项目列表失败: {str(e)}")
            QMessageBox.warning(self, "警告", f"刷新项目失败: {str(e)}")
    
    def on_project_changed(self, index):
        """
        项目变更事件处理
        
        Args:
            index: 选中的索引
        """
        if index >= 0:
            self.project_id = self.project_combo.itemData(index)
            
            # 加载标准地层表
            self.load_standard_layers()
            
            # 刷新钻孔列表
            self.refresh_drills()
    
    def refresh_drills(self):
        """
        刷新钻孔列表
        """
        if not self.project_id:
            return
        
        try:
            # 清空现有钻孔
            self.drill_combo.clear()
            
            # 从业务管理器获取钻孔列表
            drills = []
            if self.business_manager:
                drills = self.business_manager.get_project_drills(self.project_id)
            else:
                # 使用模拟数据
                drills = [
                    {"id": "1", "drill_code": "ZK001", "x": 1000.0, "y": 500.0, "depth": 30.0},
                    {"id": "2", "drill_code": "ZK002", "x": 1200.0, "y": 550.0, "depth": 25.0},
                    {"id": "3", "drill_code": "ZK003", "x": 950.0, "y": 600.0, "depth": 40.0}
                ]
            
            # 添加钻孔到下拉列表
            for drill in drills:
                self.drill_combo.addItem(
                    f"{drill['drill_code']} (深度:{drill['depth']}m)", 
                    drill['id']
                )
            
            # 如果有钻孔，选择第一个
            if self.drill_combo.count() > 0:
                self.drill_combo.setCurrentIndex(0)
                self.on_drill_changed(0)
                
        except Exception as e:
            logger.error(f"刷新钻孔列表失败: {str(e)}")
            QMessageBox.warning(self, "警告", f"刷新钻孔失败: {str(e)}")
    
    def on_drill_changed(self, index):
        '''钻孔变更事件处理'''
        '''Args: index: 选中的索引'''
        if index >= 0:
            drill_id = self.drill_combo.itemData(index)
            self.load_drill_layers(drill_id)
    
    def load_standard_layers(self):
        """
        加载标准地层表
        """
        try:
            # 从业务管理器获取标准地层表
            if self.business_manager:
                self.standard_layers = self.business_manager.get_standard_layers(self.project_id)
            else:
                # 使用模拟数据
                self.standard_layers = [
                    {"id": "1", "layer_no": "1", "name": "素填土", "code": "Qml", 
                     "description": "人工堆积，稍密，湿", "color_code": "#FF0000", 
                     "compression_modulus": 3.5, "bearing_capacity": 80},
                    {"id": "2", "layer_no": "2", "name": "粉质黏土", "code": "Q4al", 
                     "description": "第四系全新统冲积，可塑，饱和", "color_code": "#00FF00", 
                     "compression_modulus": 6.0, "bearing_capacity": 120},
                    {"id": "3", "layer_no": "3", "name": "粉土", "code": "Q4al", 
                     "description": "第四系全新统冲积，稍密，湿", "color_code": "#0000FF", 
                     "compression_modulus": 8.0, "bearing_capacity": 150},
                    {"id": "4", "layer_no": "4", "name": "细砂", "code": "Q4al", 
                     "description": "第四系全新统冲积，中密，饱和", "color_code": "#FFFF00", 
                     "compression_modulus": 12.0, "bearing_capacity": 200},
                    {"id": "5", "layer_no": "5", "name": "中砂", "code": "Q3al", 
                     "description": "第四系上更新统冲积，密实，饱和", "color_code": "#FF00FF", 
                     "compression_modulus": 18.0, "bearing_capacity": 300}
                ]
            
            # 更新表格
            self.update_standard_layers_table()
            
        except Exception as e:
            logger.error(f"加载标准地层表失败: {str(e)}")
            QMessageBox.warning(self, "警告", f"加载标准地层表失败: {str(e)}")
    
    def update_standard_layers_table(self):
        """
        更新标准地层表格
        """
        # 清空表格
        self.standard_layers_table.setRowCount(0)
        
        # 添加数据行
        for layer in self.standard_layers:
            row_position = self.standard_layers_table.rowCount()
            self.standard_layers_table.insertRow(row_position)
            
            # 设置单元格数据
            self.standard_layers_table.setItem(row_position, 0, 
                QTableWidgetItem(layer.get("layer_no", "")))
            self.standard_layers_table.setItem(row_position, 1, 
                QTableWidgetItem(layer.get("name", "")))
            self.standard_layers_table.setItem(row_position, 2, 
                QTableWidgetItem(layer.get("code", "")))
            self.standard_layers_table.setItem(row_position, 3, 
                QTableWidgetItem(layer.get("description", "")))
            
            # 设置颜色单元格
            color_item = QTableWidgetItem(layer.get("color_code", "#FFFFFF"))
            color_item.setBackground(QColor(layer.get("color_code", "#FFFFFF")))
            self.standard_layers_table.setItem(row_position, 4, color_item)
            
            self.standard_layers_table.setItem(row_position, 5, 
                QTableWidgetItem(str(layer.get("compression_modulus", ""))))
            self.standard_layers_table.setItem(row_position, 6, 
                QTableWidgetItem(str(layer.get("bearing_capacity", ""))))
    
    def load_drill_layers(self, drill_id):
        """
        加载钻孔地层数据
        
        Args:
            drill_id: 钻孔ID
        """
        try:
            # 从业务管理器获取钻孔地层数据
            if self.business_manager:
                self.current_drill_layers = self.business_manager.get_drill_strata(drill_id)
            else:
                # 使用模拟数据
                # 根据不同钻孔返回不同的地层数据
                if drill_id == "1":
                    self.current_drill_layers = [
                        {"id": "101", "drill_id": "1", "layer_no": "1", "top_depth": 0.0, 
                         "bottom_depth": 2.0, "thickness": 2.0, "name": "素填土", "code": "Qml", 
                         "description": "稍密，湿", "remark": ""},
                        {"id": "102", "drill_id": "1", "layer_no": "2", "top_depth": 2.0, 
                         "bottom_depth": 5.0, "thickness": 3.0, "name": "粉质黏土", "code": "Q4al", 
                         "description": "可塑，饱和", "remark": "含少量粉砂"},
                        {"id": "103", "drill_id": "1", "layer_no": "3", "top_depth": 5.0, 
                         "bottom_depth": 8.0, "thickness": 3.0, "name": "粉土", "code": "Q4al", 
                         "description": "稍密，湿", "remark": ""},
                        {"id": "104", "drill_id": "1", "layer_no": "4", "top_depth": 8.0, 
                         "bottom_depth": 12.0, "thickness": 4.0, "name": "细砂", "code": "Q4al", 
                         "description": "中密，饱和", "remark": "局部含粉质黏土透镜体"}
                    ]
                elif drill_id == "2":
                    self.current_drill_layers = [
                        {"id": "201", "drill_id": "2", "layer_no": "1", "top_depth": 0.0, 
                         "bottom_depth": 1.5, "thickness": 1.5, "name": "素填土", "code": "Qml", 
                         "description": "稍密，湿", "remark": ""},
                        {"id": "202", "drill_id": "2", "layer_no": "2", "top_depth": 1.5, 
                         "bottom_depth": 4.5, "thickness": 3.0, "name": "粉质黏土", "code": "Q4al", 
                         "description": "软塑，饱和", "remark": "压缩性较高"},
                        {"id": "203", "drill_id": "2", "layer_no": "4", "top_depth": 4.5, 
                         "bottom_depth": 9.0, "thickness": 4.5, "name": "细砂", "code": "Q4al", 
                         "description": "中密，饱和", "remark": "局部含砾石"}
                    ]
                else:  # drill_id == "3"
                    self.current_drill_layers = [
                        {"id": "301", "drill_id": "3", "layer_no": "1", "top_depth": 0.0, 
                         "bottom_depth": 3.0, "thickness": 3.0, "name": "素填土", "code": "Qml", 
                         "description": "稍密，湿", "remark": ""},
                        {"id": "302", "drill_id": "3", "layer_no": "2", "top_depth": 3.0, 
                         "bottom_depth": 7.0, "thickness": 4.0, "name": "粉质黏土", "code": "Q4al", 
                         "description": "可塑，饱和", "remark": ""},
                        {"id": "303", "drill_id": "3", "layer_no": "3", "top_depth": 7.0, 
                         "bottom_depth": 11.0, "thickness": 4.0, "name": "粉土", "code": "Q4al", 
                         "description": "中密，湿", "remark": ""},
                        {"id": "304", "drill_id": "3", "layer_no": "4", "top_depth": 11.0, 
                         "bottom_depth": 15.0, "thickness": 4.0, "name": "细砂", "code": "Q4al", 
                         "description": "中密，饱和", "remark": ""},
                        {"id": "305", "drill_id": "3", "layer_no": "5", "top_depth": 15.0, 
                         "bottom_depth": 20.0, "thickness": 5.0, "name": "中砂", "code": "Q3al", 
                         "description": "密实，饱和", "remark": "含少量卵石"}
                    ]
            
            # 更新表格
            self.update_drill_layers_table()
            
            # 清空描述文本框
            self.desc_text_edit.clear()
            
        except Exception as e:
            logger.error(f"加载钻孔地层数据失败: {str(e)}")
            QMessageBox.warning(self, "警告", f"加载钻孔地层数据失败: {str(e)}")
    
    def update_drill_layers_table(self):
        """
        更新钻孔地层表格
        """
        # 清空表格
        self.drill_layers_table.setRowCount(0)
        
        # 添加数据行
        for layer in self.current_drill_layers:
            row_position = self.drill_layers_table.rowCount()
            self.drill_layers_table.insertRow(row_position)
            
            # 设置单元格数据
            self.drill_layers_table.setItem(row_position, 0, 
                QTableWidgetItem(layer.get("layer_no", "")))
            self.drill_layers_table.setItem(row_position, 1, 
                QTableWidgetItem(str(layer.get("bottom_depth", ""))))
            self.drill_layers_table.setItem(row_position, 2, 
                QTableWidgetItem(str(layer.get("thickness", ""))))
            self.drill_layers_table.setItem(row_position, 3, 
                QTableWidgetItem(layer.get("name", "")))
            self.drill_layers_table.setItem(row_position, 4, 
                QTableWidgetItem(layer.get("code", "")))
            self.drill_layers_table.setItem(row_position, 5, 
                QTableWidgetItem(layer.get("description", "")))
            self.drill_layers_table.setItem(row_position, 6, 
                QTableWidgetItem(layer.get("remark", "")))
    
    def on_standard_layer_selected(self, row, column):
        """
        标准地层选中事件处理
        
        Args:
            row: 行索引
            column: 列索引
        """
        # 启用编辑和删除按钮
        self.edit_layer_btn.setEnabled(True)
        self.delete_layer_btn.setEnabled(True)
    
    def on_drill_layer_selected(self, row, column):
        """
        钻孔地层选中事件处理
        
        Args:
            row: 行索引
            column: 列索引
        """
        # 启用编辑和删除按钮
        self.edit_drill_layer_btn.setEnabled(True)
        self.delete_drill_layer_btn.setEnabled(True)
        
        # 更新详细描述
        if 0 <= row < len(self.current_drill_layers):
            layer = self.current_drill_layers[row]
            # 这里可以从数据库获取更详细的描述，暂时使用description
            self.desc_text_edit.setPlainText(layer.get("description", ""))
    
    def filter_standard_layers(self, text):
        """
        筛选标准地层
        
        Args:
            text: 搜索文本
        """
        # 清空表格
        self.standard_layers_table.setRowCount(0)
        
        # 筛选并添加符合条件的数据
        for layer in self.standard_layers:
            # 检查是否包含搜索文本
            if text.lower() in (
                str(layer.get("layer_no", "")).lower() or
                str(layer.get("name", "")).lower() or
                str(layer.get("code", "")).lower() or
                str(layer.get("description", "")).lower()
            ):
                row_position = self.standard_layers_table.rowCount()
                self.standard_layers_table.insertRow(row_position)
                
                # 设置单元格数据（与update_standard_layers_table相同）
                self.standard_layers_table.setItem(row_position, 0, 
                    QTableWidgetItem(layer.get("layer_no", "")))
                self.standard_layers_table.setItem(row_position, 1, 
                    QTableWidgetItem(layer.get("name", "")))
                self.standard_layers_table.setItem(row_position, 2, 
                    QTableWidgetItem(layer.get("code", "")))
                self.standard_layers_table.setItem(row_position, 3, 
                    QTableWidgetItem(layer.get("description", "")))
                
                # 设置颜色单元格
                color_item = QTableWidgetItem(layer.get("color_code", "#FFFFFF"))
                color_item.setBackground(QColor(layer.get("color_code", "#FFFFFF")))
                self.standard_layers_table.setItem(row_position, 4, color_item)
                
                self.standard_layers_table.setItem(row_position, 5, 
                    QTableWidgetItem(str(layer.get("compression_modulus", ""))))
                self.standard_layers_table.setItem(row_position, 6, 
                    QTableWidgetItem(str(layer.get("bearing_capacity", ""))))
    
    def add_standard_layer(self):
        """
        添加标准地层
        """
        # 打开添加标准地层对话框
        dialog = StandardLayerDialog(self)
        
        if dialog.exec_() == QDialog.Accepted:
            # 获取对话框中的数据
            layer_data = dialog.get_layer_data()
            
            # 生成新ID
            new_id = str(len(self.standard_layers) + 1)
            while any(layer.get("id") == new_id for layer in self.standard_layers):
                new_id = str(int(new_id) + 1)
            
            layer_data["id"] = new_id
            
            # 添加到标准地层列表
            self.standard_layers.append(layer_data)
            
            # 更新表格
            self.update_standard_layers_table()
            
            # 保存到数据库
            self.save_standard_layers()
            
            # 发出更新信号
            self.standard_layer_updated.emit(layer_data)
    
    def edit_standard_layer(self):
        """
        编辑标准地层
        """
        # 获取选中的行
        selected_rows = self.standard_layers_table.selectionModel().selectedRows()
        
        if not selected_rows:
            QMessageBox.warning(self, "警告", "请先选择一个地层")
            return
        
        row = selected_rows[0].row()
        
        # 获取选中的地层数据
        if 0 <= row < len(self.standard_layers):
            layer_data = self.standard_layers[row].copy()
            
            # 打开编辑标准地层对话框
            dialog = StandardLayerDialog(self, layer_data)
            
            if dialog.exec_() == QDialog.Accepted:
                # 获取对话框中的数据
                new_data = dialog.get_layer_data()
                
                # 更新地层数据
                self.standard_layers[row].update(new_data)
                
                # 更新表格
                self.update_standard_layers_table()
                
                # 保存到数据库
                self.save_standard_layers()
                
                # 发出更新信号
                self.standard_layer_updated.emit(self.standard_layers[row])
    
    def delete_standard_layer(self):
        """
        删除标准地层
        """
        # 获取选中的行
        selected_rows = self.standard_layers_table.selectionModel().selectedRows()
        
        if not selected_rows:
            QMessageBox.warning(self, "警告", "请先选择一个地层")
            return
        
        row = selected_rows[0].row()
        
        # 确认删除
        reply = QMessageBox.question(
            self, "确认删除", "确定要删除选中的标准地层吗？\n此操作可能影响已使用该地层的钻孔数据。",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # 删除地层数据
            layer_id = self.standard_layers[row].get("id")
            del self.standard_layers[row]
            
            # 更新表格
            self.standard_layers_table.removeRow(row)
            
            # 保存到数据库
            self.save_standard_layers()
            
            # 禁用按钮
            self.edit_layer_btn.setEnabled(False)
            self.delete_layer_btn.setEnabled(False)
    
    def save_standard_layers(self):
        """
        保存标准地层表
        """
        try:
            # 保存到数据库
            if self.business_manager:
                for layer in self.standard_layers:
                    self.business_manager.save_standard_layer(self.project_id, layer)
            else:
                # 模拟保存
                logger.info("标准地层表已更新")
                
                # 可以保存到临时文件作为演示
                with open(f"standard_layers_{self.project_id}.json", "w", encoding="utf-8") as f:
                    json.dump(self.standard_layers, f, ensure_ascii=False, indent=2)
                    
        except Exception as e:
            logger.error(f"保存标准地层表失败: {str(e)}")
            QMessageBox.warning(self, "警告", f"保存标准地层表失败: {str(e)}")
    
    def import_standard_layers(self):
        """
        导入标准地层表
        """
        try:
            # 打开文件选择对话框
            file_path, _ = QFileDialog.getOpenFileName(
                self, "导入标准地层表", "", "JSON文件 (*.json);;Excel文件 (*.xlsx);;CSV文件 (*.csv)"
            )
            
            if not file_path:
                return
            
            # 根据文件类型进行导入
            if file_path.endswith(".json"):
                with open(file_path, "r", encoding="utf-8") as f:
                    imported_layers = json.load(f)
            else:
                # 对于Excel和CSV文件，这里应该使用相应的库进行处理
                # 例如pandas库
                QMessageBox.warning(self, "警告", "暂不支持Excel和CSV格式的导入")
                return
            
            # 确认导入
            reply = QMessageBox.question(
                self, "确认导入", f"将导入 {len(imported_layers)} 个标准地层，是否覆盖现有数据？",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                # 更新标准地层表
                self.standard_layers = imported_layers
                
                # 生成新的ID以避免冲突
                for i, layer in enumerate(self.standard_layers):
                    layer["id"] = str(i + 1)
                
                # 更新表格
                self.update_standard_layers_table()
                
                # 保存到数据库
                self.save_standard_layers()
                
                QMessageBox.information(self, "成功", f"已导入 {len(imported_layers)} 个标准地层")
                
        except Exception as e:
            logger.error(f"导入标准地层表失败: {str(e)}")
            QMessageBox.warning(self, "警告", f"导入标准地层表失败: {str(e)}")
    
    def export_standard_layers(self):
        """
        导出标准地层表
        """
        try:
            # 打开文件保存对话框
            file_path, _ = QFileDialog.getSaveFileName(
                self, "导出标准地层表", "standard_layers.json", "JSON文件 (*.json);;Excel文件 (*.xlsx);;CSV文件 (*.csv)"
            )
            
            if not file_path:
                return
            
            # 根据文件类型进行导出
            if file_path.endswith(".json"):
                with open(file_path, "w", encoding="utf-8") as f:
                    json.dump(self.standard_layers, f, ensure_ascii=False, indent=2)
            else:
                # 对于Excel和CSV文件，这里应该使用相应的库进行处理
                QMessageBox.warning(self, "警告", "暂不支持Excel和CSV格式的导出")
                return
            
            QMessageBox.information(self, "成功", f"已导出 {len(self.standard_layers)} 个标准地层到 {file_path}")
            
        except Exception as e:
            logger.error(f"导出标准地层表失败: {str(e)}")
            QMessageBox.warning(self, "警告", f"导出标准地层表失败: {str(e)}")
    
    def add_drill_layer(self):
        """
        添加钻孔地层
        """
        # 检查是否选择了钻孔
        if self.drill_combo.currentIndex() < 0:
            QMessageBox.warning(self, "警告", "请先选择一个钻孔")
            return
        
        # 获取当前钻孔ID
        drill_id = self.drill_combo.currentData()
        
        # 打开添加钻孔地层对话框
        dialog = DrillLayerDialog(self, drill_id, self.current_drill_layers, self.standard_layers)
        
        if dialog.exec_() == QDialog.Accepted:
            # 获取对话框中的数据
            layer_data = dialog.get_layer_data()
            
            # 生成新ID
            new_id = f"{drill_id}_{len(self.current_drill_layers) + 1}"
            while any(layer.get("id") == new_id for layer in self.current_drill_layers):
                new_id = f"{drill_id}_{int(new_id.split('_')[-1]) + 1}"
            
            layer_data["id"] = new_id
            layer_data["drill_id"] = drill_id
            
            # 计算顶深和厚度
            if not self.current_drill_layers:
                layer_data["top_depth"] = 0.0
            else:
                # 按层底深度排序
                sorted_layers = sorted(self.current_drill_layers, key=lambda x: x.get("bottom_depth", 0))
                layer_data["top_depth"] = sorted_layers[-1].get("bottom_depth", 0.0)
            
            layer_data["thickness"] = layer_data["bottom_depth"] - layer_data["top_depth"]
            
            # 添加到地层列表
            self.current_drill_layers.append(layer_data)
            
            # 更新表格
            self.update_drill_layers_table()
            
            # 保存到数据库
            self.save_drill_layers()
            
            # 发出更新信号
            self.layer_data_updated.emit(layer_data)
    
    def edit_drill_layer(self):
        """
        编辑钻孔地层
        """
        # 获取选中的行
        selected_rows = self.drill_layers_table.selectionModel().selectedRows()
        
        if not selected_rows:
            QMessageBox.warning(self, "警告", "请先选择一个地层")
            return
        
        row = selected_rows[0].row()
        
        # 获取选中的地层数据
        if 0 <= row < len(self.current_drill_layers):
            layer_data = self.current_drill_layers[row].copy()
            
            # 打开编辑钻孔地层对话框
            dialog = DrillLayerDialog(self, layer_data["drill_id"], 
                                     self.current_drill_layers, self.standard_layers, layer_data)
            
            if dialog.exec_() == QDialog.Accepted:
                # 获取对话框中的数据
                new_data = dialog.get_layer_data()
                
                # 更新地层数据
                old_bottom_depth = self.current_drill_layers[row].get("bottom_depth")
                new_bottom_depth = new_data.get("bottom_depth")
                
                self.current_drill_layers[row].update(new_data)
                
                # 如果层底深度发生变化，需要重新计算后续地层的顶深和厚度
                if new_bottom_depth != old_bottom_depth:
                    for i in range(row + 1, len(self.current_drill_layers)):
                        self.current_drill_layers[i]["top_depth"] = self.current_drill_layers[i-1].get("bottom_depth")
                        self.current_drill_layers[i]["thickness"] = (
                            self.current_drill_layers[i].get("bottom_depth") - 
                            self.current_drill_layers[i].get("top_depth")
                        )
                
                # 更新表格
                self.update_drill_layers_table()
                
                # 保存到数据库
                self.save_drill_layers()
                
                # 发出更新信号
                self.layer_data_updated.emit(self.current_drill_layers[row])
    
    def delete_drill_layer(self):
        """
        删除钻孔地层
        """
        # 获取选中的行
        selected_rows = self.drill_layers_table.selectionModel().selectedRows()
        
        if not selected_rows:
            QMessageBox.warning(self, "警告", "请先选择一个地层")
            return
        
        row = selected_rows[0].row()
        
        # 确认删除
        reply = QMessageBox.question(
            self, "确认删除", "确定要删除选中的地层吗？",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # 删除地层数据
            del self.current_drill_layers[row]
            
            # 更新后续地层的顶深和厚度
            for i in range(row, len(self.current_drill_layers)):
                if i == 0:
                    self.current_drill_layers[i]["top_depth"] = 0.0
                else:
                    self.current_drill_layers[i]["top_depth"] = self.current_drill_layers[i-1].get("bottom_depth")
                
                self.current_drill_layers[i]["thickness"] = (
                    self.current_drill_layers[i].get("bottom_depth") - 
                    self.current_drill_layers[i].get("top_depth")
                )
            
            # 更新表格
            self.drill_layers_table.removeRow(row)
            
            # 保存到数据库
            self.save_drill_layers()
            
            # 禁用按钮
            self.edit_drill_layer_btn.setEnabled(False)
            self.delete_drill_layer_btn.setEnabled(False)
            
            # 清空描述文本框
            self.desc_text_edit.clear()
    
    def from_standard_layers(self):
        """
        从标准地层导入
        """
        # 检查是否有标准地层
        if not self.standard_layers:
            QMessageBox.warning(self, "警告", "没有可用的标准地层")
            return
        
        # 检查是否选择了钻孔
        if self.drill_combo.currentIndex() < 0:
            QMessageBox.warning(self, "警告", "请先选择一个钻孔")
            return
        
        # 获取当前钻孔ID
        drill_id = self.drill_combo.currentData()
        
        # 打开标准地层选择对话框
        dialog = StandardLayerSelectionDialog(self, self.standard_layers)
        
        if dialog.exec_() == QDialog.Accepted:
            # 获取选中的标准地层
            selected_layers = dialog.get_selected_layers()
            
            # 从选中的标准地层创建钻孔地层
            added_count = 0
            for standard_layer in selected_layers:
                # 检查是否已存在相同的地层
                layer_exists = False
                for existing_layer in self.current_drill_layers:
                    if existing_layer.get("name") == standard_layer.get("name") and \
                       existing_layer.get("code") == standard_layer.get("code"):
                        layer_exists = True
                        break
                
                if not layer_exists:
                    # 创建新的钻孔地层数据
                    layer_data = {
                        "drill_id": drill_id,
                        "layer_no": standard_layer.get("layer_no"),
                        "name": standard_layer.get("name"),
                        "code": standard_layer.get("code"),
                        "description": standard_layer.get("description", ""),
                        "remark": ""
                    }
                    
                    # 生成新ID
                    new_id = f"{drill_id}_{len(self.current_drill_layers) + 1}"
                    while any(layer.get("id") == new_id for layer in self.current_drill_layers):
                        new_id = f"{drill_id}_{int(new_id.split('_')[-1]) + 1}"
                    
                    layer_data["id"] = new_id
                    
                    # 计算顶深和底深
                    if not self.current_drill_layers:
                        layer_data["top_depth"] = 0.0
                        layer_data["bottom_depth"] = 2.0  # 默认厚度
                    else:
                        # 按层底深度排序
                        sorted_layers = sorted(self.current_drill_layers, key=lambda x: x.get("bottom_depth", 0))
                        layer_data["top_depth"] = sorted_layers[-1].get("bottom_depth", 0.0)
                        layer_data["bottom_depth"] = layer_data["top_depth"] + 2.0  # 默认厚度
                    
                    layer_data["thickness"] = layer_data["bottom_depth"] - layer_data["top_depth"]
                    
                    # 添加到地层列表
                    self.current_drill_layers.append(layer_data)
                    added_count += 1
            
            # 更新表格
            self.update_drill_layers_table()
            
            # 保存到数据库
            self.save_drill_layers()
            
            QMessageBox.information(self, "成功", f"已从标准地层导入 {added_count} 个地层")
    
    def save_drill_layers(self):
        """
        保存钻孔地层数据
        """
        try:
            # 保存到数据库
            if self.business_manager:
                drill_id = self.drill_combo.currentData()
                for layer in self.current_drill_layers:
                    self.business_manager.save_drill_stratum(drill_id, layer)
            else:
                # 模拟保存
                logger.info("钻孔地层数据已更新")
                
                # 可以保存到临时文件作为演示
                drill_id = self.drill_combo.currentData()
                with open(f"drill_layers_{drill_id}.json", "w", encoding="utf-8") as f:
                    json.dump(self.current_drill_layers, f, ensure_ascii=False, indent=2)
                    
        except Exception as e:
            logger.error(f"保存钻孔地层数据失败: {str(e)}")
            QMessageBox.warning(self, "警告", f"保存钻孔地层数据失败: {str(e)}")
    
    def save_description(self):
        """
        保存详细描述
        """
        # 获取选中的行
        selected_rows = self.drill_layers_table.selectionModel().selectedRows()
        
        if not selected_rows:
            QMessageBox.warning(self, "警告", "请先选择一个地层")
            return
        
        row = selected_rows[0].row()
        
        # 更新描述
        if 0 <= row < len(self.current_drill_layers):
            self.current_drill_layers[row]["description"] = self.desc_text_edit.toPlainText()
            
            # 更新表格
            self.drill_layers_table.setItem(row, 5, 
                QTableWidgetItem(self.desc_text_edit.toPlainText()))
            
            # 保存到数据库
            self.save_drill_layers()
            
            QMessageBox.information(self, "成功", "描述已保存")


class StandardLayerDialog(QDialog):
    """
    标准地层对话框
    用于添加或编辑标准地层
    """
    def __init__(self, parent=None, layer_data=None):
        """
        初始化对话框
        
        Args:
            parent: 父窗口
            layer_data: 地层数据（编辑模式时使用）
        """
        super().__init__(parent)
        self.layer_data = layer_data if layer_data else {}
        
        self.setWindowTitle("编辑标准地层" if layer_data else "添加标准地层")
        self.resize(500, 400)
        
        self.init_ui()
    
    def init_ui(self):
        """
        初始化用户界面
        """
        # 主布局
        layout = QVBoxLayout(self)
        
        # 表单区域
        form_layout = QGridLayout()
        
        # 层号
        form_layout.addWidget(QLabel("层号："), 0, 0)
        self.layer_no_edit = QLineEdit(self.layer_data.get("layer_no", ""))
        form_layout.addWidget(self.layer_no_edit, 0, 1)
        
        # 地层名称
        form_layout.addWidget(QLabel("地层名称："), 1, 0)
        self.name_edit = QLineEdit(self.layer_data.get("name", ""))
        self.name_edit.setPlaceholderText("例如：素填土")
        form_layout.addWidget(self.name_edit, 1, 1)
        
        # 地层代号
        form_layout.addWidget(QLabel("地层代号："), 2, 0)
        self.code_edit = QLineEdit(self.layer_data.get("code", ""))
        self.code_edit.setPlaceholderText("例如：Qml")
        form_layout.addWidget(self.code_edit, 2, 1)
        
        # 地层描述
        form_layout.addWidget(QLabel("地层描述："), 3, 0)
        self.description_edit = QTextEdit(self.layer_data.get("description", ""))
        self.description_edit.setPlaceholderText("输入地层的详细描述...")
        self.description_edit.setMaximumHeight(100)
        form_layout.addWidget(self.description_edit, 3, 1)
        
        # 颜色代码
        form_layout.addWidget(QLabel("颜色代码："), 4, 0)
        self.color_code_edit = QLineEdit(self.layer_data.get("color_code", "#FFFFFF"))
        self.color_code_edit.setPlaceholderText("例如：#FF0000")
        form_layout.addWidget(self.color_code_edit, 4, 1)
        
        # 压缩模量
        form_layout.addWidget(QLabel("压缩模量(MPa)："), 5, 0)
        self.compression_modulus_spin = QDoubleSpinBox()
        self.compression_modulus_spin.setRange(0.1, 100.0)
        self.compression_modulus_spin.setSingleStep(0.1)
        self.compression_modulus_spin.setValue(self.layer_data.get("compression_modulus", 1.0))
        form_layout.addWidget(self.compression_modulus_spin, 5, 1)
        
        # 承载力特征值
        form_layout.addWidget(QLabel("承载力特征值(kPa)："), 6, 0)
        self.bearing_capacity_spin = QDoubleSpinBox()
        self.bearing_capacity_spin.setRange(10, 2000)
        self.bearing_capacity_spin.setSingleStep(10)
        self.bearing_capacity_spin.setValue(self.layer_data.get("bearing_capacity", 100))
        form_layout.addWidget(self.bearing_capacity_spin, 6, 1)
        
        # 添加表单到主布局
        layout.addLayout(form_layout)
        
        # 按钮区域
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel, Qt.Horizontal, self)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        
        layout.addWidget(buttons)
    
    def get_layer_data(self):
        """
        获取地层数据
        
        Returns:
            dict: 地层数据
        """
        return {
            "layer_no": self.layer_no_edit.text(),
            "name": self.name_edit.text(),
            "code": self.code_edit.text(),
            "description": self.description_edit.toPlainText(),
            "color_code": self.color_code_edit.text(),
            "compression_modulus": self.compression_modulus_spin.value(),
            "bearing_capacity": self.bearing_capacity_spin.value()
        }


class DrillLayerDialog(QDialog):
    """
    钻孔地层对话框
    用于添加或编辑钻孔地层
    """
    def __init__(self, parent=None, drill_id=None, existing_layers=None, 
                 standard_layers=None, layer_data=None):
        """
        初始化对话框
        
        Args:
            parent: 父窗口
            drill_id: 钻孔ID
            existing_layers: 已有的地层数据列表
            standard_layers: 标准地层列表
            layer_data: 地层数据（编辑模式时使用）
        """
        super().__init__(parent)
        self.drill_id = drill_id
        self.existing_layers = existing_layers if existing_layers else []
        self.standard_layers = standard_layers if standard_layers else []
        self.layer_data = layer_data if layer_data else {}
        
        self.setWindowTitle("编辑钻孔地层" if layer_data else "添加钻孔地层")
        self.resize(500, 350)
        
        self.init_ui()
    
    def init_ui(self):
        """
        初始化用户界面
        """
        # 主布局
        layout = QVBoxLayout(self)
        
        # 表单区域
        form_layout = QGridLayout()
        
        # 层号
        form_layout.addWidget(QLabel("层号："), 0, 0)
        self.layer_no_edit = QLineEdit(self.layer_data.get("layer_no", ""))
        form_layout.addWidget(self.layer_no_edit, 0, 1)
        
        # 层底深度
        form_layout.addWidget(QLabel("层底深度(m)："), 1, 0)
        self.bottom_depth_spin = QDoubleSpinBox()
        self.bottom_depth_spin.setRange(0.1, 200.0)
        self.bottom_depth_spin.setSingleStep(0.1)
        
        # 如果是新添加的地层，自动计算默认底深
        if not self.layer_data:
            if self.existing_layers:
                # 按层底深度排序
                sorted_layers = sorted(self.existing_layers, key=lambda x: x.get("bottom_depth", 0))
                default_bottom_depth = sorted_layers[-1].get("bottom_depth", 0.0) + 2.0
            else:
                default_bottom_depth = 2.0
            
            self.bottom_depth_spin.setValue(default_bottom_depth)
        else:
            self.bottom_depth_spin.setValue(self.layer_data.get("bottom_depth", 2.0))
        
        form_layout.addWidget(self.bottom_depth_spin, 1, 1)
        
        # 从标准地层选择
        form_layout.addWidget(QLabel("从标准地层选择："), 2, 0)
        self.standard_layer_combo = QComboBox()
        self.standard_layer_combo.addItem("-- 不使用 --", None)
        
        for layer in self.standard_layers:
            self.standard_layer_combo.addItem(
                f"{layer.get('name')} ({layer.get('code')})", 
                layer
            )
        
        # 如果是编辑模式且已有对应的标准地层，自动选择
        if self.layer_data:
            for i in range(1, self.standard_layer_combo.count()):
                standard_layer = self.standard_layer_combo.itemData(i)
                if standard_layer and \
                   standard_layer.get("name") == self.layer_data.get("name") and \
                   standard_layer.get("code") == self.layer_data.get("code"):
                    self.standard_layer_combo.setCurrentIndex(i)
                    break
        
        self.standard_layer_combo.currentIndexChanged.connect(self.on_standard_layer_selected)
        form_layout.addWidget(self.standard_layer_combo, 2, 1)
        
        # 地层名称
        form_layout.addWidget(QLabel("地层名称："), 3, 0)
        self.name_edit = QLineEdit(self.layer_data.get("name", ""))
        form_layout.addWidget(self.name_edit, 3, 1)
        
        # 地层代号
        form_layout.addWidget(QLabel("地层代号："), 4, 0)
        self.code_edit = QLineEdit(self.layer_data.get("code", ""))
        form_layout.addWidget(self.code_edit, 4, 1)
        
        # 地层描述
        form_layout.addWidget(QLabel("地层描述："), 5, 0)
        self.description_edit = QTextEdit(self.layer_data.get("description", ""))
        self.description_edit.setMaximumHeight(80)
        form_layout.addWidget(self.description_edit, 5, 1)
        
        # 备注
        form_layout.addWidget(QLabel("备注："), 6, 0)
        self.remark_edit = QLineEdit(self.layer_data.get("remark", ""))
        form_layout.addWidget(self.remark_edit, 6, 1)
        
        # 添加表单到主布局
        layout.addLayout(form_layout)
        
        # 按钮区域
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel, Qt.Horizontal, self)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        
        layout.addWidget(buttons)
    
    def on_standard_layer_selected(self, index):
        """
        标准地层选择事件处理
        
        Args:
            index: 选中的索引
        """
        if index > 0:  # 不是默认选项
            standard_layer = self.standard_layer_combo.itemData(index)
            if standard_layer:
                self.layer_no_edit.setText(standard_layer.get("layer_no", ""))
                self.name_edit.setText(standard_layer.get("name", ""))
                self.code_edit.setText(standard_layer.get("code", ""))
                self.description_edit.setPlainText(standard_layer.get("description", ""))
    
    def get_layer_data(self):
        """
        获取地层数据
        
        Returns:
            dict: 地层数据
        """
        return {
            "layer_no": self.layer_no_edit.text(),
            "bottom_depth": self.bottom_depth_spin.value(),
            "name": self.name_edit.text(),
            "code": self.code_edit.text(),
            "description": self.description_edit.toPlainText(),
            "remark": self.remark_edit.text()
        }


class StandardLayerSelectionDialog(QDialog):
    """
    标准地层选择对话框
    用于从标准地层中选择多个地层进行导入
    """
    def __init__(self, parent=None, standard_layers=None):
        """
        初始化对话框
        
        Args:
            parent: 父窗口
            standard_layers: 标准地层列表
        """
        super().__init__(parent)
        self.standard_layers = standard_layers if standard_layers else []
        self.selected_indices = []
        
        self.setWindowTitle("选择标准地层")
        self.resize(500, 400)
        
        self.init_ui()
    
    def init_ui(self):
        """
        初始化用户界面
        """
        # 主布局
        layout = QVBoxLayout(self)
        
        # 说明标签
        label = QLabel("请选择要导入的标准地层（可多选）：")
        layout.addWidget(label)
        
        # 地层列表
        self.layers_table = QTableWidget()
        self.layers_table.setColumnCount(4)
        self.layers_table.setHorizontalHeaderLabels(["选择", "层号", "地层名称", "地层代号"])
        self.layers_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        
        # 添加数据行
        for i, layer in enumerate(self.standard_layers):
            row_position = self.layers_table.rowCount()
            self.layers_table.insertRow(row_position)
            
            # 添加复选框
            check_box = QTableWidgetItem()
            check_box.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
            check_box.setCheckState(Qt.Unchecked)
            self.layers_table.setItem(row_position, 0, check_box)
            
            # 设置其他数据
            self.layers_table.setItem(row_position, 1, 
                QTableWidgetItem(layer.get("layer_no", "")))
            self.layers_table.setItem(row_position, 2, 
                QTableWidgetItem(layer.get("name", "")))
            self.layers_table.setItem(row_position, 3, 
                QTableWidgetItem(layer.get("code", "")))
        
        layout.addWidget(self.layers_table)
        
        # 按钮区域
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel, Qt.Horizontal, self)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        
        layout.addWidget(buttons)
    
    def get_selected_layers(self):
        """
        获取选中的地层
        
        Returns:
            list: 选中的地层列表
        """
        selected_layers = []
        
        for i in range(self.layers_table.rowCount()):
            check_box = self.layers_table.item(i, 0)
            if check_box and check_box.checkState() == Qt.Checked:
                selected_layers.append(self.standard_layers[i])
        
        return selected_layers


# 用于演示的简化控件类（实际项目中应使用PyQt5的标准控件）
class QComboBox(QWidget):
    """
    组合框控件的简化实现
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self._items = []
        self._data = []
        self._current_index = -1
    
    def clear(self):
        self._items = []
        self._data = []
        self._current_index = -1
    
    def addItem(self, text, data=None):
        self._items.append(text)
        self._data.append(data)
    
    def addItems(self, items):
        for item in items:
            self.addItem(item)
    
    def setCurrentIndex(self, index):
        self._current_index = index
    
    def currentIndex(self):
        return self._current_index
    
    def itemData(self, index):
        if 0 <= index < len(self._data):
            return self._data[index]
        return None
    
    def count(self):
        return len(self._items)
    
    def currentData(self):
        if 0 <= self._current_index < len(self._data):
            return self._data[self._current_index]
        return None
    
    def currentIndexChanged(self, func):
        # 仅作为信号连接的占位实现
        pass


class QPushButton(QWidget):
    """
    按钮控件的简化实现
    """
    def __init__(self, text="", parent=None):
        super().__init__(parent)
        self._text = text
    
    def clicked(self):
        # 仅作为信号连接的占位实现
        pass
    
    def connect(self, func):
        # 仅作为信号连接的占位实现
        pass
    
    def setEnabled(self, enabled):
        # 仅作为占位实现
        pass


class QLabel(QWidget):
    """
    标签控件的简化实现
    """
    def __init__(self, text="", parent=None):
        super().__init__(parent)
        self._text = text
    
    def setText(self, text):
        self._text = text


class QLineEdit(QWidget):
    """
    行编辑控件的简化实现
    """
    def __init__(self, text="", parent=None):
        super().__init__(parent)
        self._text = text
        self._placeholder = ""
    
    def setPlaceholderText(self, text):
        self._placeholder = text
    
    def text(self):
        return self._text
    
    def setText(self, text):
        self._text = text
    
    def textChanged(self, func):
        # 仅作为信号连接的占位实现
        pass


class QTextEdit(QWidget):
    """
    文本编辑控件的简化实现
    """
    def __init__(self, text="", parent=None):
        super().__init__(parent)
        self._text = text
        self._placeholder = ""
    
    def setPlaceholderText(self, text):
        self._placeholder = text
    
    def setPlainText(self, text):
        self._text = text
    
    def toPlainText(self):
        return self._text
    
    def setMaximumHeight(self, height):
        # 仅作为占位实现
        pass


class QTableWidget(QWidget):
    """
    表格控件的简化实现
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self._columns = 0
        self._headers = []
        self._rows = []
        self._horizontal_header = None
    
    def setColumnCount(self, count):
        self._columns = count
        self._headers = ["" for _ in range(count)]
    
    def setHorizontalHeaderLabels(self, labels):
        self._headers = labels[:self._columns]
    
    def horizontalHeader(self):
        if self._horizontal_header is None:
            self._horizontal_header = QHeaderView()
        return self._horizontal_header
    
    def setAlternatingRowColors(self, enable):
        # 仅作为占位实现
        pass
    
    def setSelectionBehavior(self, behavior):
        # 仅作为占位实现
        pass
    
    def cellClicked(self, func):
        # 仅作为信号连接的占位实现
        pass
    
    def setRowCount(self, count):
        self._rows = [[] for _ in range(count)]
    
    def rowCount(self):
        return len(self._rows)
    
    def insertRow(self, row):
        self._rows.insert(row, [])
    
    def removeRow(self, row):
        if 0 <= row < len(self._rows):
            del self._rows[row]
    
    def setItem(self, row, column, item):
        # 确保行和列存在
        while len(self._rows) <= row:
            self._rows.append([])
        
        while len(self._rows[row]) <= column:
            self._rows[row].append(None)
        
        self._rows[row][column] = item
    
    def item(self, row, column):
        if 0 <= row < len(self._rows) and 0 <= column < len(self._rows[row]):
            return self._rows[row][column]
        return None
    
    def selectionModel(self):
        # 返回一个简化的选择模型
        return QItemSelectionModel(self)


class QTableWidgetItem:
    """
    表格项目的简化实现
    """
    def __init__(self, text="", type=0):
        self._text = text
        self._type = type
        self._flags = 0
        self._check_state = 0
        self._background = None
    
    def setText(self, text):
        self._text = text
    
    def text(self):
        return self._text
    
    def setFlags(self, flags):
        self._flags = flags
    
    def setCheckState(self, state):
        self._check_state = state
    
    def checkState(self):
        return self._check_state
    
    def setBackground(self, color):
        self._background = color


class QHeaderView:
    """
    表头视图的简化实现
    """
    def __init__(self, orientation=None):
        self._orientation = orientation
    
    def setSectionResizeMode(self, mode):
        # 仅作为占位实现
        pass


class QItemSelectionModel:
    """
    选择模型的简化实现
    """
    def __init__(self, model):
        self._model = model
    
    def selectedRows(self):
        # 返回简化的选择行
        return []


class QVBoxLayout:
    """
    垂直布局的简化实现
    """
    def __init__(self, parent=None):
        self._parent = parent
        self._items = []
    
    def addWidget(self, widget):
        self._items.append(widget)
    
    def addLayout(self, layout):
        self._items.append(layout)
    
    def addStretch(self):
        # 仅作为占位实现
        pass


class QHBoxLayout:
    """
    水平布局的简化实现
    """
    def __init__(self, parent=None):
        self._parent = parent
        self._items = []
    
    def addWidget(self, widget):
        self._items.append(widget)
    
    def addLayout(self, layout):
        self._items.append(layout)
    
    def addStretch(self):
        # 仅作为占位实现
        pass


# 使用PyQt5的QGridLayout，移除自定义实现


class QDialogButtonBox:
    """
    对话框按钮盒的简化实现
    """
    def __init__(self, buttons, orientation, parent=None):
        self._buttons = buttons
        self._orientation = orientation
        self._parent = parent
    
    def accepted(self):
        # 仅作为信号连接的占位实现
        pass
    
    def rejected(self):
        # 仅作为信号连接的占位实现
        pass
    
    def connect(self, func):
        # 仅作为信号连接的占位实现
        pass


class QSplitter:
    """
    分割器的简化实现
    """
    def __init__(self, orientation, parent=None):
        self._orientation = orientation
        self._parent = parent
        self._widgets = []
    
    def addWidget(self, widget):
        self._widgets.append(widget)
    
    def setSizes(self, sizes):
        # 仅作为占位实现
        pass


class QGroupBox(QWidget):
    """
    分组框的简化实现
    """
    def __init__(self, title="", parent=None):
        super().__init__(parent)
        self._title = title


class QDoubleSpinBox(QWidget):
    """
    双精度数值输入框的简化实现
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self._value = 0.0
        self._minimum = 0.0
        self._maximum = 100.0
        self._single_step = 1.0
    
    def setRange(self, minimum, maximum):
        self._minimum = minimum
        self._maximum = maximum
    
    def setSingleStep(self, step):
        self._single_step = step
    
    def setValue(self, value):
        self._value = value
    
    def value(self):
        return self._value


class QSpinBox(QDoubleSpinBox):
    """
    整数数值输入框的简化实现
    """
    def value(self):
        return int(super().value())


class QFileDialog:
    """
    文件对话框的简化实现
    """
    @staticmethod
    def getOpenFileName(parent=None, caption="", directory="", filter=""):
        # 仅返回模拟的文件路径
        return "", ""
    
    @staticmethod
    def getSaveFileName(parent=None, caption="", directory="", filter=""):
        # 仅返回模拟的文件路径
        return "", ""


class QMessageBox:
    """
    消息框的简化实现
    """
    Yes = 1
    No = 2
    Warning = 3
    Information = 4
    Question = 5
    
    @staticmethod
    def warning(parent, title, text):
        print(f"警告: {text}")
    
    @staticmethod
    def information(parent, title, text):
        print(f"信息: {text}")
    
    @staticmethod
    def question(parent, title, text, buttons, default_button):
        print(f"问题: {text}")
        return QMessageBox.Yes


class QDialog(QWidget):
    """
    对话框的简化实现
    """
    Accepted = 1
    Rejected = 0
    
    def __init__(self, parent=None):
        super().__init__(parent)
    
    def setWindowTitle(self, title):
        # 仅作为占位实现
        pass
    
    def resize(self, width, height):
        # 仅作为占位实现
        pass
    
    def exec_(self):
        # 仅返回模拟的结果
        return self.Accepted
    
    def accept(self):
        # 仅作为占位实现
        pass
    
    def reject(self):
        # 仅作为占位实现
        pass


class QFrame(QWidget):
    """
    框架控件的简化实现
    """
    def __init__(self, parent=None):
        super().__init__(parent)


class Qt:
    """
    Qt常量的简化实现
    """
    Vertical = 1
    Horizontal = 2
    ItemIsUserCheckable = 1
    ItemIsEnabled = 2
    Unchecked = 0
    Checked = 1
    Stretch = 1


class QSortFilterProxyModel:
    """
    排序过滤代理模型的简化实现
    """
    def __init__(self, parent=None):
        self._parent = parent
    
    def setSourceModel(self, model):
        # 仅作为占位实现
        pass
    
    def setFilterKeyColumn(self, column):
        # 仅作为占位实现
        pass
    
    def setFilterCaseSensitivity(self, sensitivity):
        # 仅作为占位实现
        pass
    
    def setFilterRegExp(self, regex):
        # 仅作为占位实现
        pass


class QColor:
    """
    颜色类的简化实现
    """
    def __init__(self, color):
        self._color = color


class QFont:
    """
    字体类的简化实现
    """
    def __init__(self):
        pass
    
    def setBold(self, bold):
        # 仅作为占位实现
        pass


# 示例用法（仅在单独运行此文件时执行）
if __name__ == "__main__":
    # 这里是简化的演示代码，实际使用时应使用PyQt5的真实控件
    # 例如:
    # import sys
    # from PyQt5.QtWidgets import QApplication
    # app = QApplication(sys.argv)
    # layer_manager = LayerManagerModule()
    # layer_manager.show()
    # sys.exit(app.exec_())
    
    print("地层管理模块加载完成")