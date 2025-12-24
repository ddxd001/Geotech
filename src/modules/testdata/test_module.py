#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
试验数据模块
实现土工试验数据的管理、编辑、查询等功能
"""

import sys
import os
from datetime import datetime
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem, 
    QPushButton, QGroupBox, QFormLayout, QLineEdit, QComboBox, QSpinBox,
    QDoubleSpinBox, QLabel, QMessageBox, QHeaderView, QSplitter, 
    QTabWidget, QDateEdit, QTextEdit, QTreeWidget, QTreeWidgetItem,
    QDialog, QDialogButtonBox, QGridLayout, QFrame, QFileDialog, QListWidget,
    QListWidgetItem, QCheckBox, QScrollArea, QCalendarWidget, QApplication, QStyledItemDelegate,
    QMenu, QAction
)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QFont

from src.business.business_manager import BusinessManager
from src.modules.test.geotech_test_module import GeotechTestModule



# 从common_components导入增强表格组件和自定义表头
from src.ui.components.common_components import EnhancedTableWidget, VerticalHeaderView

# 导入对话框类
from .import_grain_analysis_dialog import ImportGrainAnalysisDialog


class TestModule(QWidget):
    """
    试验数据管理模块类
    """
    
    def __init__(self, parent=None):
        """
        初始化试验数据模块
        
        Args:
            parent: 父窗口部件
        """
        super().__init__(parent)
        
        # 业务管理器
        self.business_manager = None
        if parent and hasattr(parent, 'business_manager'):
            self.business_manager = parent.business_manager
        else:
            # 如果没有提供业务管理器，则创建一个
            self.business_manager = BusinessManager()
            self.business_manager.connect()
        
        # 初始化UI
        self.init_ui()
    
    def init_ui(self):
        """
        初始化用户界面
        """
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 创建标签页控件
        self.tab_widget = QTabWidget()
        
        # 直接创建四个试验数据输入标签页
        self.create_undisturbed_sample_tab()
        self.create_soluble_salt_tab()
        self.create_grain_analysis_tab()
        self.create_compressive_strength_tab()
        
        # 连接标签页切换信号，实现激活时自动加载数据
        self.tab_widget.currentChanged.connect(self.on_tab_changed)
        
        # 添加标签页到主布局
        main_layout.addWidget(self.tab_widget)
        
        # 设置样式
        self.setStyleSheet("""
            QGroupBox { font-weight: bold; margin-top: 10px; }
            QPushButton { padding: 8px 12px; margin: 5px; }
            QTableWidget { font-size: 12px; }
            QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit { padding: 5px; }
            QTabWidget::tab { padding: 5px 10px; height: 20px; }
            /* 统一设置所有表格表头样式 */
            QHeaderView::section {
                text-align: center;
                padding: 10px 0;
            }
        """)
    

    

    

    

    

    

    

    

    

    

    
    def create_soil_routine_tab(self):
        """
        创建土常规试验输入标签页
        """
        tab = QWidget()
        tab_layout = QVBoxLayout(tab)
        
        # 创建表格控件
        self.soil_routine_table = QTableWidget()
        
        # 创建并设置自定义垂直表头
        vertical_header = VerticalHeaderView(Qt.Horizontal)
        self.soil_routine_table.setHorizontalHeader(vertical_header)
        
        # 定义表格列（用户要求的格式）
        columns = [
            "钻孔编号", "土样编号", "取样深度", 
            "含水量", "湿密度", "干密度", "比重", "孔隙比", "孔隙率", "饱和度", 
            "液限", "塑限", "塑性指数", "液性指数", 
            "压缩系数a1-2", "压缩模量Es", "压缩系数a2-3", "压缩模量Es", 
            "粘聚力c", "内摩擦角φ", 
            "起始压力", "湿陷系数δ", "自重湿陷系数δz", "土的定名"
        ]
        
        self.soil_routine_table.setColumnCount(len(columns))
        self.soil_routine_table.setRowCount(1)  # 默认一行
        
        # 设置表头标签（用户要求的格式）
        header_labels = [
            "钻孔编号", "土样编号", "取样深度(m)", 
            "W(%)", "ρ0(g/cm³)", "ρd(g/cm³)", "Gs", "e", "n(%)", "sr(%)", 
            "WL(%)", "Wp(%)", "Ip", "IL", 
            "a1-2", "Es", "a2-3", "Es", 
            "c(kPa)", "φ(°)", 
            "", "δ", "δz", "土的定名"
        ]
        
        self.soil_routine_table.setHorizontalHeaderLabels(header_labels)
        
        # 设置表格属性
        self.soil_routine_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.soil_routine_table.verticalHeader().setDefaultSectionSize(30)
        
        # 设置右键菜单
        self.setup_table_context_menu(self.soil_routine_table)
        
        # 设置表头样式
        header = self.soil_routine_table.horizontalHeader()
        font = QFont()
        font.setBold(True)
        header.setFont(font)
        
        # 设置表头文字竖排
        for i in range(self.soil_routine_table.columnCount()):
            header_item = self.soil_routine_table.horizontalHeaderItem(i)
            if header_item:
                header_item.setTextAlignment(Qt.AlignCenter)  # 居中对齐
        
        # 添加按钮组
        button_layout = QHBoxLayout()
        add_row_btn = QPushButton("添加行")
        add_row_btn.clicked.connect(lambda: self.add_table_row(self.soil_routine_table))
        
        del_row_btn = QPushButton("删除行")
        del_row_btn.clicked.connect(lambda: self.delete_table_row(self.soil_routine_table))
        
        save_btn = QPushButton("保存土常规试验数据")
        save_btn.clicked.connect(self.save_soil_routine_data)
        
        button_layout.addWidget(add_row_btn)
        button_layout.addWidget(del_row_btn)
        button_layout.addStretch()
        button_layout.addWidget(save_btn)
        
        # 添加到布局
        tab_layout.addWidget(self.soil_routine_table)
        tab_layout.addLayout(button_layout)
        
        # 添加标签页
        self.test_input_tabs.addTab(tab, "土常规")
    
    def create_simple_routine_tab(self):
        """
        创建简常规试验输入标签页
        """
        tab = QWidget()
        tab_layout = QVBoxLayout(tab)
        
        # 创建表格控件
        self.simple_routine_table = QTableWidget()
        
        # 创建并设置自定义垂直表头
        vertical_header = VerticalHeaderView(Qt.Horizontal)
        self.simple_routine_table.setHorizontalHeader(vertical_header)
        
        # 定义表格列
        columns = [
            "样品编号", "钻孔编号", "取样深度(m)", 
            "含水量(%)", "比重", "液限(%)", "塑限(%)", 
            "塑性指数", "液性指数"
        ]
        
        self.simple_routine_table.setColumnCount(len(columns))
        self.simple_routine_table.setHorizontalHeaderLabels(columns)
        self.simple_routine_table.setRowCount(1)  # 默认一行
        
        # 设置表格属性
        self.simple_routine_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.simple_routine_table.verticalHeader().setDefaultSectionSize(30)
        
        # 设置右键菜单
        self.setup_table_context_menu(self.simple_routine_table)
        
        # 设置表头样式和文字竖排
        header = self.simple_routine_table.horizontalHeader()
        font = QFont()
        font.setBold(True)
        header.setFont(font)
        
        # 设置表头文字竖排
        for i in range(self.simple_routine_table.columnCount()):
            header_item = self.simple_routine_table.horizontalHeaderItem(i)
            if header_item:
                header_item.setTextAlignment(Qt.AlignCenter)  # 居中对齐
        
        # 添加按钮组
        button_layout = QHBoxLayout()
        add_row_btn = QPushButton("添加行")
        add_row_btn.clicked.connect(lambda: self.add_table_row(self.simple_routine_table))
        
        del_row_btn = QPushButton("删除行")
        del_row_btn.clicked.connect(lambda: self.delete_table_row(self.simple_routine_table))
        
        save_btn = QPushButton("保存简常规试验数据")
        save_btn.clicked.connect(self.save_simple_routine_data)
        
        button_layout.addWidget(add_row_btn)
        button_layout.addWidget(del_row_btn)
        button_layout.addStretch()
        button_layout.addWidget(save_btn)
        
        # 添加到布局
        tab_layout.addWidget(self.simple_routine_table)
        tab_layout.addLayout(button_layout)
        
        # 添加标签页
        self.test_input_tabs.addTab(tab, "简常规")
    
    def create_soluble_salt_tab(self):
        """
        创建易溶盐分析试验输入标签页
        """
        tab = QWidget()
        tab_layout = QVBoxLayout(tab)
        
        # 创建表格控件
        self.soluble_salt_table = QTableWidget()
        
        # 创建并设置自定义垂直表头
        vertical_header = VerticalHeaderView(Qt.Horizontal)
        self.soluble_salt_table.setHorizontalHeader(vertical_header)
        
        # 定义表格列 - 删除样品编号和所在地层编号，添加缺少的碳酸根、碳酸氢根字段
        columns = [
            "钻孔编号", "取样深度(m)", 
            "pH值", "总盐量(%)", 
            "CO₃²⁻(mg/kg)", "HCO₃⁻(mg/kg)",
            "Na⁺(mg/kg)", "K⁺(mg/kg)", "Ca²⁺(mg/kg)", "Mg²⁺(mg/kg)", 
            "Cl⁻(mg/kg)", "SO₄²⁻(mg/kg)"
        ]
        
        self.soluble_salt_table.setColumnCount(len(columns))
        self.soluble_salt_table.setHorizontalHeaderLabels(columns)
        self.soluble_salt_table.setRowCount(1)  # 默认一行
        
        # 设置表格属性
        self.soluble_salt_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.soluble_salt_table.verticalHeader().setDefaultSectionSize(30)
        
        # 设置右键菜单
        self.setup_table_context_menu(self.soluble_salt_table)
        
        # 设置表头样式和文字竖排
        header = self.soluble_salt_table.horizontalHeader()
        font = QFont()
        font.setBold(True)
        header.setFont(font)
        
        # 设置表头文字竖排
        for i in range(self.soluble_salt_table.columnCount()):
            header_item = self.soluble_salt_table.horizontalHeaderItem(i)
            if header_item:
                header_item.setTextAlignment(Qt.AlignCenter)  # 居中对齐
        
        # 添加按钮组
        button_layout = QHBoxLayout()
        add_row_btn = QPushButton("添加行")
        add_row_btn.clicked.connect(lambda: self.add_table_row(self.soluble_salt_table))
        
        del_row_btn = QPushButton("删除行")
        del_row_btn.clicked.connect(lambda: self.delete_table_row(self.soluble_salt_table))
        
        save_btn = QPushButton("保存易溶盐分析数据")
        save_btn.clicked.connect(self.save_soluble_salt_data)
        
        button_layout.addWidget(add_row_btn)
        button_layout.addWidget(del_row_btn)
        button_layout.addStretch()
        button_layout.addWidget(save_btn)
        
        # 添加到布局
        tab_layout.addWidget(self.soluble_salt_table)
        tab_layout.addLayout(button_layout)
        
        # 加载已保存的数据
        self.load_soluble_salt_data()
        
        # 添加标签页
        self.tab_widget.addTab(tab, "易溶盐分析")
    
    def load_grain_analysis_data(self):
        """
        加载颗粒分析数据到表格中
        """
        try:
            # 清空表格
            self.grain_analysis_table.setRowCount(0)
            
            # 获取当前项目ID
            current_project_id = self.business_manager.get_current_project_id()
            
            # 获取当前项目的所有勘探点数据
            drillings = self.business_manager.get_drillings_by_project(current_project_id)
            # 提取钻孔编号列表
            valid_drill_codes = {drill.drill_code for drill in drillings}
            
            # 查询所有数据
            sql = "SELECT * FROM test_raw_data WHERE (test_type = ? OR test_type IS NULL) AND project_id = ?"
            results = self.business_manager.db_manager.execute_query(
                sql, ("grain_analysis", current_project_id)
            )
            
            # 过滤并填充颗粒分析数据
            for row_data in results:
                try:
                    # 解析raw_data字段
                    import json
                    import ast
                    # 注意：row_data是字典，应该使用键名访问而不是索引
                    raw_data_str = row_data['raw_data']
                    
                    # 尝试JSON解析
                    try:
                        raw_data = json.loads(raw_data_str)
                    except json.JSONDecodeError:
                        # 如果JSON解析失败，尝试使用ast.literal_eval解析旧格式数据
                        try:
                            raw_data = ast.literal_eval(raw_data_str)
                        except (SyntaxError, ValueError) as e:
                            # 如果两种解析都失败，跳过该行
                            print(f"加载颗粒分析数据失败: 无法解析数据格式 - {str(e)}")
                            continue
                    
                    # 检查是否为颗粒分析数据（通过数据结构判断）
                    if isinstance(raw_data, dict) and "钻孔编号" in raw_data and (">60" in raw_data or "60～40" in raw_data or "40～20" in raw_data):
                        # 检查钻孔编号是否在当前项目的勘探点数据表中
                        drill_code = raw_data.get("钻孔编号", "")
                        if drill_code not in valid_drill_codes:
                            continue
                        
                        # 添加新行
                        row = self.grain_analysis_table.rowCount()
                        self.grain_analysis_table.insertRow(row)
                        
                        # 填充数据到表格
                        grain_columns = [
                            "钻孔编号", "取样深度(m)", "所在地层编号", ">60mm", "60～40mm", "40～20mm", "20～10mm", "10～5mm", "5～2mm", "2.0～0.5mm",
                            "0.5～0.25mm", "0.25～0.075mm", "<0.075mm", "土样定名"
                        ]
                        
                        for col_idx, col_name in enumerate(grain_columns):
                            if col_name in raw_data:
                                item = QTableWidgetItem(str(raw_data[col_name]))
                                self.grain_analysis_table.setItem(row, col_idx, item)
                except Exception as e:
                    # 如果解析失败，跳过该行数据
                    print(f"加载颗粒分析数据失败: {str(e)}")
                    continue
            
            # 如果没有数据，添加一行空数据
            if self.grain_analysis_table.rowCount() == 0:
                self.grain_analysis_table.setRowCount(1)
        except Exception as e:
            QMessageBox.warning(self, "警告", f"加载颗粒分析数据失败: {str(e)}")
    
    def load_soluble_salt_data(self):
        """
        加载易溶盐分析数据到表格中
        """
        try:
            # 清空表格
            self.soluble_salt_table.setRowCount(0)
            
            # 获取当前项目ID
            current_project_id = self.business_manager.get_current_project_id()
            
            # 获取当前项目的所有勘探点数据
            drillings = self.business_manager.get_drillings_by_project(current_project_id)
            # 提取钻孔编号列表
            valid_drill_codes = {drill.drill_code for drill in drillings}
            
            # 查询所有数据
            sql = "SELECT * FROM test_raw_data WHERE test_type = ? AND project_id = ?"
            results = self.business_manager.db_manager.execute_query(
                sql, ("soluble_salt", current_project_id)
            )
            
            # 填充易溶盐分析数据
            for row_data in results:
                try:
                    # 解析raw_data字段
                    import json
                    import ast
                    # 注意：row_data是字典，应该使用键名访问而不是索引
                    raw_data_str = row_data['raw_data']
                    
                    # 尝试JSON解析
                    try:
                        raw_data = json.loads(raw_data_str)
                    except json.JSONDecodeError:
                        # 如果JSON解析失败，尝试使用ast.literal_eval解析旧格式数据
                        try:
                            raw_data = ast.literal_eval(raw_data_str)
                        except (SyntaxError, ValueError) as e:
                            # 如果两种解析都失败，跳过该行
                            print(f"加载易溶盐分析数据失败: 无法解析数据格式 - {str(e)}")
                            continue
                    
                    # 检查钻孔编号是否在当前项目的勘探点数据表中
                    drill_code = raw_data.get("钻孔编号", "")
                    if drill_code not in valid_drill_codes:
                        continue
                    
                    # 添加新行
                    row = self.soluble_salt_table.rowCount()
                    self.soluble_salt_table.insertRow(row)
                    
                    # 填充数据到表格
                    for col in range(self.soluble_salt_table.columnCount()):
                        # 获取列名，处理可能的None值
                        header_item = self.soluble_salt_table.horizontalHeaderItem(col)
                        col_name = header_item.text() if header_item else f"列{col}"
                        if col_name in raw_data:
                            self.soluble_salt_table.setItem(row, col, QTableWidgetItem(str(raw_data[col_name])))
                except Exception as e:
                    # 如果解析失败，跳过该行数据
                    print(f"加载易溶盐分析数据失败: {str(e)}")
                    continue
            
            # 如果没有数据，添加一行空数据
            if self.soluble_salt_table.rowCount() == 0:
                self.soluble_salt_table.setRowCount(1)
        except Exception as e:
            print(f"加载易溶盐分析数据失败: {str(e)}")
            QMessageBox.warning(self, "警告", f"加载易溶盐分析数据失败: {str(e)}")
    
    def load_compressive_strength_data(self):
        """
        加载抗压强度试验数据到表格中
        """
        try:
            # 清空表格
            self.compressive_strength_table.setRowCount(0)
            
            # 获取当前项目ID
            current_project_id = self.business_manager.get_current_project_id()
            
            # 获取当前项目的所有勘探点数据
            drillings = self.business_manager.get_drillings_by_project(current_project_id)
            # 提取钻孔编号列表
            valid_drill_codes = {drill.drill_code for drill in drillings}
            
            # 查询所有数据
            sql = "SELECT * FROM test_raw_data WHERE test_type = ? AND project_id = ?"
            results = self.business_manager.db_manager.execute_query(
                sql, ("compressive_strength", current_project_id)
            )
            
            # 填充抗压强度试验数据
            for row_data in results:
                try:
                    # 解析raw_data字段
                    import json
                    import ast
                    # 注意：row_data是字典，应该使用键名访问而不是索引
                    raw_data_str = row_data['raw_data']
                    
                    # 尝试JSON解析
                    try:
                        raw_data = json.loads(raw_data_str)
                    except json.JSONDecodeError:
                        # 如果JSON解析失败，尝试使用ast.literal_eval解析旧格式数据
                        try:
                            raw_data = ast.literal_eval(raw_data_str)
                        except (SyntaxError, ValueError) as e:
                            # 如果两种解析都失败，跳过该行
                            print(f"加载抗压强度试验数据失败: 无法解析数据格式 - {str(e)}")
                            continue
                    
                    # 检查钻孔编号是否在当前项目的勘探点数据表中
                    drill_code = raw_data.get("钻孔编号", "")
                    if drill_code not in valid_drill_codes:
                        continue
                    
                    # 添加新行
                    row = self.compressive_strength_table.rowCount()
                    self.compressive_strength_table.insertRow(row)
                    
                    # 填充数据到表格
                    for col in range(self.compressive_strength_table.columnCount()):
                        # 获取列名，处理可能的None值
                        header_item = self.compressive_strength_table.horizontalHeaderItem(col)
                        col_name = header_item.text() if header_item else f"列{col}"
                        if col_name in raw_data:
                            self.compressive_strength_table.setItem(row, col, QTableWidgetItem(str(raw_data[col_name])))
                except Exception as e:
                    # 如果解析失败，跳过该行数据
                    print(f"加载抗压强度试验数据失败: {str(e)}")
                    continue
            
            # 如果没有数据，添加一行空数据
            if self.compressive_strength_table.rowCount() == 0:
                self.compressive_strength_table.setRowCount(1)
        except Exception as e:
            print(f"加载抗压强度试验数据失败: {str(e)}")
            QMessageBox.warning(self, "警告", f"加载抗压强度试验数据失败: {str(e)}")
    
    def on_tab_changed(self, index):
        """
        标签页切换时自动加载对应的数据
        
        Args:
            index: 当前激活的标签页索引
        """
        # 根据标签页索引调用对应的加载方法
        if index == 0:  # 原状样试验
            self.load_undisturbed_sample_data()
        elif index == 1:  # 易溶盐分析
            self.load_soluble_salt_data()
        elif index == 2:  # 颗粒分析项目
            self.load_grain_analysis_data()
        elif index == 3:  # 抗压强度
            self.load_compressive_strength_data()
    
    def create_grain_analysis_tab(self):
        """
        创建颗粒分析试验输入标签页
        简化设计：只包含表格控件和操作按钮
        """
        tab = QWidget()
        main_layout = QVBoxLayout(tab)
        
        # 创建表格控件
        self.grain_analysis_table = QTableWidget()
        # 创建并设置自定义垂直表头
        vertical_header = VerticalHeaderView(Qt.Horizontal)
        self.grain_analysis_table.setHorizontalHeader(vertical_header)
        
        # 设置表格列 - 删除取样编号和所在地层编号
        grain_columns = [
            "钻孔编号", "取样深度(m)", ">60mm", "60～40mm", "40～20mm", "20～10mm", "10～5mm", "5～2mm", "2.0～0.5mm",
            "0.5～0.25mm", "0.25～0.075mm", "<0.075mm", "土样定名"
        ]
        self.grain_analysis_table.setColumnCount(len(grain_columns))
        self.grain_analysis_table.setHorizontalHeaderLabels(grain_columns)
        self.grain_analysis_table.setRowCount(1)  # 默认一行
        
        # 设置表格属性
        self.grain_analysis_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.grain_analysis_table.verticalHeader().setDefaultSectionSize(30)
        
        # 设置多行多列选择
        self.grain_analysis_table.setSelectionMode(QTableWidget.ContiguousSelection)
        self.grain_analysis_table.setSelectionBehavior(QTableWidget.SelectItems)
        
        # 设置右键菜单
        self.setup_grain_table_context_menu()
        
        main_layout.addWidget(self.grain_analysis_table)
        
        # 操作按钮组
        button_layout = QHBoxLayout()
        
        # 添加数据按钮
        self.add_grain_data_btn = QPushButton("添加数据")
        self.add_grain_data_btn.clicked.connect(self.on_add_grain_data)
        
        # 删除选择数据按钮
        self.edit_grain_data_btn = QPushButton("删除选择数据")
        self.edit_grain_data_btn.clicked.connect(self.on_delete_grain_data)
        
        # 保存数据按钮
        self.save_grain_data_btn = QPushButton("保存数据")
        self.save_grain_data_btn.clicked.connect(self.save_grain_data)
        
        # 导入数据按钮
        self.import_grain_data_btn = QPushButton("导入数据")
        self.import_grain_data_btn.clicked.connect(self.on_import_grain_data)
        
        button_layout.addWidget(self.add_grain_data_btn)
        button_layout.addWidget(self.edit_grain_data_btn)
        button_layout.addWidget(self.save_grain_data_btn)
        button_layout.addWidget(self.import_grain_data_btn)
        
        main_layout.addLayout(button_layout)
        
        # 添加标签页
        self.tab_widget.addTab(tab, "颗粒分析项目")
        
        # 加载原有数据
        self.load_grain_analysis_data()
    
    def create_high_pressure_consolidation_tab(self):
        """
        创建高压固结试验输入标签页
        """
        tab = QWidget()
        tab_layout = QVBoxLayout(tab)
        
        # 创建主表格
        main_layout = QVBoxLayout()
        
        # 样品信息
        self.hpc_sample_table = QTableWidget()
        # 创建并设置自定义垂直表头
        vertical_header = VerticalHeaderView(Qt.Horizontal)
        self.hpc_sample_table.setHorizontalHeader(vertical_header)
        
        sample_columns = ["样品编号", "钻孔编号", "取样深度(m)"]
        self.hpc_sample_table.setColumnCount(len(sample_columns))
        self.hpc_sample_table.setHorizontalHeaderLabels(sample_columns)
        self.hpc_sample_table.setRowCount(1)
        self.hpc_sample_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        # 设置右键菜单
        self.setup_table_context_menu(self.hpc_sample_table)
        
        main_layout.addWidget(QLabel("样品信息"))
        main_layout.addWidget(self.hpc_sample_table)
        
        # 高压固结数据
        main_layout.addWidget(QLabel("高压固结试验数据"))
        self.hpc_table = QTableWidget()
        # 创建并设置自定义垂直表头
        vertical_header = VerticalHeaderView(Qt.Horizontal)
        self.hpc_table.setHorizontalHeader(vertical_header)
        
        self.hpc_table.setColumnCount(3)
        self.hpc_table.setHorizontalHeaderLabels(["压力(kPa)", "孔隙比", "压缩系数(MPa⁻¹)"])
        self.hpc_table.setRowCount(8)
        
        # 常用压力等级
        common_pressures = [50, 100, 200, 400, 800, 1600, 3200, 6400]
        for i, pressure in enumerate(common_pressures):
            self.hpc_table.setItem(i, 0, QTableWidgetItem(str(pressure)))
            self.hpc_table.setItem(i, 1, QTableWidgetItem(""))
            self.hpc_table.setItem(i, 2, QTableWidgetItem(""))
        
        # 设置右键菜单
        self.setup_table_context_menu(self.hpc_table)
        
        # 设置表头样式和文字竖排
        header = self.hpc_table.horizontalHeader()
        font = QFont()
        font.setBold(True)
        header.setFont(font)
        
        # 设置表头文字竖排
        for i in range(self.hpc_table.columnCount()):
            header_item = self.hpc_table.horizontalHeaderItem(i)
            if header_item:
                header_item.setTextAlignment(Qt.AlignCenter)  # 居中对齐
        
        main_layout.addWidget(self.hpc_table)
        
        # 添加按钮组
        button_layout = QHBoxLayout()
        add_row_btn = QPushButton("添加样品行")
        add_row_btn.clicked.connect(lambda: self.add_table_row(self.hpc_sample_table))
        
        del_row_btn = QPushButton("删除样品行")
        del_row_btn.clicked.connect(lambda: self.delete_table_row(self.hpc_sample_table))
        
        save_btn = QPushButton("保存高压固结数据")
        save_btn.clicked.connect(self.save_high_pressure_consolidation_data)
        
        button_layout.addWidget(add_row_btn)
        button_layout.addWidget(del_row_btn)
        button_layout.addStretch()
        button_layout.addWidget(save_btn)
        
        main_layout.addLayout(button_layout)
        
        # 添加到标签页
        scroll_area = QScrollArea()
        scroll_widget = QWidget()
        scroll_widget.setLayout(main_layout)
        scroll_area.setWidget(scroll_widget)
        scroll_area.setWidgetResizable(True)
        
        tab_layout.addWidget(scroll_area)
        
        # 添加标签页
        self.test_input_tabs.addTab(tab, "高压固结")
    
    def create_direct_shear_tab(self):
        """
        创建直剪试验输入标签页
        """
        tab = QWidget()
        tab_layout = QVBoxLayout(tab)
        
        # 创建主表格
        main_layout = QVBoxLayout()
        
        # 样品信息
        self.shear_sample_table = QTableWidget()
        # 创建并设置自定义垂直表头
        vertical_header = VerticalHeaderView(Qt.Horizontal)
        self.shear_sample_table.setHorizontalHeader(vertical_header)
        
        sample_columns = ["样品编号", "钻孔编号", "取样深度(m)"]
        self.shear_sample_table.setColumnCount(len(sample_columns))
        self.shear_sample_table.setHorizontalHeaderLabels(sample_columns)
        self.shear_sample_table.setRowCount(1)
        self.shear_sample_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        # 设置右键菜单
        self.setup_table_context_menu(self.shear_sample_table)
        
        main_layout.addWidget(QLabel("样品信息"))
        main_layout.addWidget(self.shear_sample_table)
        
        # 直剪试验数据
        main_layout.addWidget(QLabel("直剪试验数据"))
        self.shear_table = QTableWidget()
        # 创建并设置自定义垂直表头
        vertical_header = VerticalHeaderView(Qt.Horizontal)
        self.shear_table.setHorizontalHeader(vertical_header)
        
        self.shear_table.setColumnCount(3)
        self.shear_table.setHorizontalHeaderLabels(["法向压力(kPa)", "剪切强度(kPa)", "备注"])
        self.shear_table.setRowCount(4)
        
        # 常用法向压力
        common_pressures = [50, 100, 200, 300]
        for i, pressure in enumerate(common_pressures):
            self.shear_table.setItem(i, 0, QTableWidgetItem(str(pressure)))
            self.shear_table.setItem(i, 1, QTableWidgetItem(""))
            self.shear_table.setItem(i, 2, QTableWidgetItem(""))
        
        # 设置右键菜单
        self.setup_table_context_menu(self.shear_table)
        
        # 设置表头样式和文字竖排
        header = self.shear_table.horizontalHeader()
        font = QFont()
        font.setBold(True)
        header.setFont(font)
        
        # 设置表头文字竖排
        for i in range(self.shear_table.columnCount()):
            header_item = self.shear_table.horizontalHeaderItem(i)
            if header_item:
                header_item.setTextAlignment(Qt.AlignCenter)  # 居中对齐
        
        main_layout.addWidget(self.shear_table)
        
        # 试验结果
        result_group = QGroupBox("试验结果")
        result_layout = QGridLayout(result_group)
        
        self.c_value_edit = QLineEdit()
        self.phi_value_edit = QLineEdit()
        
        result_layout.addWidget(QLabel("粘聚力c(kPa):"), 0, 0)
        result_layout.addWidget(self.c_value_edit, 0, 1)
        result_layout.addWidget(QLabel("内摩擦角φ(°):"), 0, 2)
        result_layout.addWidget(self.phi_value_edit, 0, 3)
        
        main_layout.addWidget(result_group)
        
        # 添加按钮组
        button_layout = QHBoxLayout()
        add_row_btn = QPushButton("添加样品行")
        add_row_btn.clicked.connect(lambda: self.add_table_row(self.shear_sample_table))
        
        del_row_btn = QPushButton("删除样品行")
        del_row_btn.clicked.connect(lambda: self.delete_table_row(self.shear_sample_table))
        
        save_btn = QPushButton("保存直剪试验数据")
        save_btn.clicked.connect(self.save_direct_shear_data)
        
        button_layout.addWidget(add_row_btn)
        button_layout.addWidget(del_row_btn)
        button_layout.addStretch()
        button_layout.addWidget(save_btn)
        
        main_layout.addLayout(button_layout)
        
        # 添加到标签页
        scroll_area = QScrollArea()
        scroll_widget = QWidget()
        scroll_widget.setLayout(main_layout)
        scroll_area.setWidget(scroll_widget)
        scroll_area.setWidgetResizable(True)
        
        tab_layout.addWidget(scroll_area)
        
        # 添加标签页
        self.test_input_tabs.addTab(tab, "直剪试验")
    
    def create_triaxial_shear_tab(self):
        """
        创建三轴剪切试验输入标签页
        """
        tab = QWidget()
        tab_layout = QVBoxLayout(tab)
        
        # 创建主表格
        main_layout = QVBoxLayout()
        
        # 样品信息
        self.triaxial_sample_table = QTableWidget()
        # 创建并设置自定义垂直表头
        vertical_header = VerticalHeaderView(Qt.Horizontal)
        self.triaxial_sample_table.setHorizontalHeader(vertical_header)
        
        sample_columns = ["样品编号", "钻孔编号", "取样深度(m)"]
        self.triaxial_sample_table.setColumnCount(len(sample_columns))
        self.triaxial_sample_table.setHorizontalHeaderLabels(sample_columns)
        self.triaxial_sample_table.setRowCount(1)
        self.triaxial_sample_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        # 设置右键菜单
        self.setup_table_context_menu(self.triaxial_sample_table)
        
        main_layout.addWidget(QLabel("样品信息"))
        main_layout.addWidget(self.triaxial_sample_table)
        
        # 三轴剪切数据
        main_layout.addWidget(QLabel("三轴剪切试验数据"))
        self.triaxial_table = QTableWidget()
        # 创建并设置自定义垂直表头
        vertical_header = VerticalHeaderView(Qt.Horizontal)
        self.triaxial_table.setHorizontalHeader(vertical_header)
        
        self.triaxial_table.setColumnCount(4)
        self.triaxial_table.setHorizontalHeaderLabels(["围压(kPa)", "轴向应力(kPa)", "孔隙水压力(kPa)", "备注"])
        self.triaxial_table.setRowCount(3)
        
        # 常用围压
        common_cell_pressures = [100, 200, 300]
        for i, pressure in enumerate(common_cell_pressures):
            self.triaxial_table.setItem(i, 0, QTableWidgetItem(str(pressure)))
            self.triaxial_table.setItem(i, 1, QTableWidgetItem(""))
            self.triaxial_table.setItem(i, 2, QTableWidgetItem(""))
            self.triaxial_table.setItem(i, 3, QTableWidgetItem(""))
        
        # 设置右键菜单
        self.setup_table_context_menu(self.triaxial_table)
        
        # 设置表头样式和文字竖排
        header = self.triaxial_table.horizontalHeader()
        font = QFont()
        font.setBold(True)
        header.setFont(font)
        
        # 设置表头文字竖排
        for i in range(self.triaxial_table.columnCount()):
            header_item = self.triaxial_table.horizontalHeaderItem(i)
            if header_item:
                header_item.setTextAlignment(Qt.AlignCenter)  # 居中对齐
        
        main_layout.addWidget(self.triaxial_table)
        
        # 试验结果
        result_group = QGroupBox("试验结果")
        result_layout = QGridLayout(result_group)
        
        self.triaxial_c_value_edit = QLineEdit()
        self.triaxial_phi_value_edit = QLineEdit()
        
        result_layout.addWidget(QLabel("粘聚力c(kPa):"), 0, 0)
        result_layout.addWidget(self.triaxial_c_value_edit, 0, 1)
        result_layout.addWidget(QLabel("内摩擦角φ(°):"), 0, 2)
        result_layout.addWidget(self.triaxial_phi_value_edit, 0, 3)
        
        main_layout.addWidget(result_group)
        
        # 添加按钮组
        button_layout = QHBoxLayout()
        add_row_btn = QPushButton("添加样品行")
        add_row_btn.clicked.connect(lambda: self.add_table_row(self.triaxial_sample_table))
        
        del_row_btn = QPushButton("删除样品行")
        del_row_btn.clicked.connect(lambda: self.delete_table_row(self.triaxial_sample_table))
        
        save_btn = QPushButton("保存三轴剪切数据")
        save_btn.clicked.connect(self.save_triaxial_shear_data)
        
        button_layout.addWidget(add_row_btn)
        button_layout.addWidget(del_row_btn)
        button_layout.addStretch()
        button_layout.addWidget(save_btn)
        
        main_layout.addLayout(button_layout)
        
        # 添加到标签页
        scroll_area = QScrollArea()
        scroll_widget = QWidget()
        scroll_widget.setLayout(main_layout)
        scroll_area.setWidget(scroll_widget)
        scroll_area.setWidgetResizable(True)
        
        tab_layout.addWidget(scroll_area)
        
        # 添加标签页
        self.test_input_tabs.addTab(tab, "三轴剪切")
    
    def create_undisturbed_sample_tab(self):
        """
        创建原状样试验数据输入标签页
        合并土样和岩样的试验项目，按钻孔编号和取样深度顺序显示
        """
        tab = QWidget()
        tab_layout = QVBoxLayout(tab)
        
        # 创建表格控件
        self.undisturbed_sample_table = QTableWidget()
        # 创建并设置自定义垂直表头
        vertical_header = VerticalHeaderView(Qt.Horizontal)
        self.undisturbed_sample_table.setHorizontalHeader(vertical_header)
        
        # 定义表格列 - 合并土样和岩样的所有试验项目，添加取样编号，删除所在地层编号
        self.all_columns = [
            "钻孔编号", "取样编号", "取样深度(m)",
            # 基本物理性质（土样和岩样都包含）
            "含水量(%)", "比重", "湿密度(g/cm³)", "干密度(g/cm³)",
            "孔隙比", "孔隙率(%)", "饱和度(%)",
            # 土样特有的试验项目
            "液限(%)", "塑限(%)", "塑性指数", "液性指数",
            # 压缩试验
            "低压压缩系数(MPa⁻¹)", "低压压缩模量(MPa)",
            "中压压缩系数(MPa⁻¹)", "中压压缩模量(MPa)",
            "高压压缩系数(MPa⁻¹)", "高压压缩模量(MPa)",
            # 强度试验
            "粘聚力c(kPa)", "内摩擦角φ(°)",
            # 湿陷试验（土样特有）
            "湿陷起始压力(kPa)", "湿陷系数δs", "自重湿陷系数δzs"
        ]
        
        self.undisturbed_sample_table.setColumnCount(len(self.all_columns))
        self.undisturbed_sample_table.setHorizontalHeaderLabels(self.all_columns)
        self.undisturbed_sample_table.setRowCount(1)  # 默认一行
        
        # 设置表格属性
        self.undisturbed_sample_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.undisturbed_sample_table.verticalHeader().setDefaultSectionSize(30)
        
        # 设置右键菜单
        self.setup_table_context_menu(self.undisturbed_sample_table)
        
        # 设置表头样式
        header = self.undisturbed_sample_table.horizontalHeader()
        font = QFont()
        font.setBold(True)
        header.setFont(font)
        
        # 设置表头文字居中对齐
        for i in range(self.undisturbed_sample_table.columnCount()):
            header_item = self.undisturbed_sample_table.horizontalHeaderItem(i)
            if header_item:
                header_item.setTextAlignment(Qt.AlignCenter)  # 居中对齐
        
        # 添加按钮组
        button_layout = QHBoxLayout()
        add_row_btn = QPushButton("添加行")
        add_row_btn.clicked.connect(lambda: self.add_table_row(self.undisturbed_sample_table))
        
        del_row_btn = QPushButton("删除行")
        del_row_btn.clicked.connect(lambda: self.delete_table_row(self.undisturbed_sample_table))
        
        save_btn = QPushButton("保存原状样试验数据")
        save_btn.clicked.connect(self.save_undisturbed_sample_data)
        
        sort_btn = QPushButton("按钻孔和深度排序")
        sort_btn.clicked.connect(self.sort_by_hole_and_depth)
        
        button_layout.addWidget(add_row_btn)
        button_layout.addWidget(del_row_btn)
        button_layout.addWidget(sort_btn)
        button_layout.addStretch()
        button_layout.addWidget(save_btn)
        
        # 添加到布局
        tab_layout.addWidget(self.undisturbed_sample_table)
        tab_layout.addLayout(button_layout)
        
        # 加载已保存的数据
        self.load_undisturbed_sample_data()
        
        # 添加标签页
        self.tab_widget.addTab(tab, "原状样试验")
    

    
    def create_compressive_strength_tab(self):
        """
        创建抗压强度试验输入标签页
        """
        tab = QWidget()
        tab_layout = QVBoxLayout(tab)
        
        # 创建表格控件
        self.compressive_strength_table = QTableWidget()
        
        # 创建并设置自定义垂直表头
        vertical_header = VerticalHeaderView(Qt.Horizontal)
        self.compressive_strength_table.setHorizontalHeader(vertical_header)
        
        # 定义表格列 - 删除样品编号和所在地层编号
        columns = [
            "钻孔编号", "取样深度(m)",
            "试验日期", "试件尺寸(mm)", "试件质量(g)",
            "破坏荷载(kN)", "抗压强度(MPa)", "备注"
        ]
        
        self.compressive_strength_table.setColumnCount(len(columns))
        self.compressive_strength_table.setHorizontalHeaderLabels(columns)
        self.compressive_strength_table.setRowCount(1)  # 默认一行
        
        # 设置表格属性
        self.compressive_strength_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.compressive_strength_table.verticalHeader().setDefaultSectionSize(30)
        
        # 设置右键菜单
        self.setup_table_context_menu(self.compressive_strength_table)
        
        # 设置表头样式
        header = self.compressive_strength_table.horizontalHeader()
        font = QFont()
        font.setBold(True)
        header.setFont(font)
        
        # 设置表头文字竖排
        for i in range(self.compressive_strength_table.columnCount()):
            header_item = self.compressive_strength_table.horizontalHeaderItem(i)
            if header_item:
                header_item.setTextAlignment(Qt.AlignCenter)  # 居中对齐
        
        # 添加按钮组
        button_layout = QHBoxLayout()
        add_row_btn = QPushButton("添加行")
        add_row_btn.clicked.connect(lambda: self.add_table_row(self.compressive_strength_table))
        
        del_row_btn = QPushButton("删除行")
        del_row_btn.clicked.connect(lambda: self.delete_table_row(self.compressive_strength_table))
        
        save_btn = QPushButton("保存抗压强度数据")
        save_btn.clicked.connect(self.save_compressive_strength_data)
        
        button_layout.addWidget(add_row_btn)
        button_layout.addWidget(del_row_btn)
        button_layout.addStretch()
        button_layout.addWidget(save_btn)
        
        # 添加到布局
        tab_layout.addWidget(self.compressive_strength_table)
        tab_layout.addLayout(button_layout)
        
        # 加载已保存的数据
        self.load_compressive_strength_data()
        
        # 添加标签页
        self.tab_widget.addTab(tab, "抗压强度")
    
    def setup_table_context_menu(self, table):
        """
        设置表格的右键菜单
        
        Args:
            table: QTableWidget对象
        """
        table.setContextMenuPolicy(Qt.CustomContextMenu)
        table.customContextMenuRequested.connect(lambda pos: self.show_table_context_menu(table, pos))
    
    def setup_grain_table_context_menu(self):
        """
        设置颗粒分析表格的右键菜单
        """
        self.grain_analysis_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.grain_analysis_table.customContextMenuRequested.connect(self.show_grain_table_context_menu)
    
    def show_table_context_menu(self, table, pos):
        """
        显示表格的右键菜单
        
        Args:
            table: QTableWidget对象
            pos: 鼠标位置
        """
        menu = QMenu(table)
        
        # 剪切操作
        cut_action = QAction("剪切", table)
        cut_action.triggered.connect(lambda: self.on_cut_action(table))
        menu.addAction(cut_action)
        
        # 复制操作
        copy_action = QAction("复制", table)
        copy_action.triggered.connect(lambda: self.on_copy_action(table))
        menu.addAction(copy_action)
        
        # 粘贴操作
        paste_action = QAction("粘贴", table)
        paste_action.triggered.connect(lambda: self.on_paste_action(table))
        menu.addAction(paste_action)
        
        # 删除操作
        delete_action = QAction("删除", table)
        delete_action.triggered.connect(lambda: self.on_delete_action(table))
        menu.addAction(delete_action)
        
        # 显示菜单
        menu.exec_(table.mapToGlobal(pos))
    
    def show_grain_table_context_menu(self, pos):
        """
        显示颗粒分析表格的右键菜单
        包含：复制、粘贴、保存数据
        
        Args:
            pos: 鼠标位置
        """
        menu = QMenu(self.grain_analysis_table)
        
        # 复制操作
        copy_action = QAction("复制", self.grain_analysis_table)
        copy_action.triggered.connect(lambda: self.on_copy_action(self.grain_analysis_table))
        menu.addAction(copy_action)
        
        # 粘贴操作
        paste_action = QAction("粘贴", self.grain_analysis_table)
        paste_action.triggered.connect(lambda: self.on_paste_action(self.grain_analysis_table))
        menu.addAction(paste_action)
        
        # 保存数据操作
        save_action = QAction("保存数据", self.grain_analysis_table)
        save_action.triggered.connect(self.save_grain_data)
        menu.addAction(save_action)
        
        # 显示菜单
        menu.exec_(self.grain_analysis_table.mapToGlobal(pos))
    
    def on_cut_action(self, table):
        """
        剪切操作
        
        Args:
            table: QTableWidget对象
        """
        # 先复制
        self.on_copy_action(table)
        # 再删除
        self.on_delete_action(table)
    
    def on_copy_action(self, table):
        """
        复制操作
        
        Args:
            table: QTableWidget对象
        """
        selected_ranges = table.selectedRanges()
        if not selected_ranges:
            return
        
        text = ""
        for table_range in selected_ranges:
            for row in range(table_range.topRow(), table_range.bottomRow() + 1):
                for col in range(table_range.leftColumn(), table_range.rightColumn() + 1):
                    item = table.item(row, col)
                    text += (item.text() if item else "") + "\t"
                text = text.rstrip("\t") + "\n"
        
        # 设置到剪贴板
        clipboard = QApplication.clipboard()
        clipboard.setText(text.rstrip("\n"))
    
    def on_paste_action(self, table):
        """
        粘贴操作
        
        Args:
            table: QTableWidget对象
        """
        clipboard = QApplication.clipboard()
        text = clipboard.text()
        if not text:
            return
        
        # 获取当前选中的单元格
        selected_ranges = table.selectedRanges()
        if not selected_ranges:
            return
        
        # 获取起始行和列
        start_row = selected_ranges[0].topRow()
        start_col = selected_ranges[0].leftColumn()
        
        # 解析剪贴板数据
        rows = text.split("\n")
        for i, row_text in enumerate(rows):
            columns = row_text.split("\t")
            for j, col_text in enumerate(columns):
                row = start_row + i
                col = start_col + j
                
                # 确保行存在
                while row >= table.rowCount():
                    table.insertRow(table.rowCount())
                
                # 确保列存在
                while col >= table.columnCount():
                    table.insertColumn(table.columnCount())
                
                # 设置单元格数据
                table.setItem(row, col, QTableWidgetItem(col_text))
    
    def on_delete_action(self, table):
        """
        删除操作
        
        Args:
            table: QTableWidget对象
        """
        selected_ranges = table.selectedRanges()
        if not selected_ranges:
            return
        
        # 从后往前删除，避免索引错误
        for table_range in reversed(selected_ranges):
            for row in reversed(range(table_range.topRow(), table_range.bottomRow() + 1)):
                table.removeRow(row)
    
    def sort_by_hole_and_depth(self):
        """
        按钻孔编号和取样深度对表格数据进行排序
        """
        if hasattr(self, 'undisturbed_sample_table'):
            table = self.undisturbed_sample_table
            
            # 获取表格数据 - 使用字典存储，确保字段名与值对应
            data = []
            for row in range(table.rowCount()):
                # 构建行数据字典
                row_dict = {}
                is_empty = True
                for col in range(table.columnCount()):
                    header_item = table.horizontalHeaderItem(col)
                    if header_item:
                        col_name = header_item.text()
                        item = table.item(row, col)
                        value = item.text() if item else ""
                        row_dict[col_name] = value
                        if value:
                            is_empty = False
                
                if not is_empty:
                    data.append(row_dict)
            
            # 排序数据
            def sort_key(row_dict):
                # 按钻孔编号排序，然后按取样深度排序
                hole_number = row_dict.get("钻孔编号", "")
                try:
                    depth = float(row_dict.get("取样深度(m)", "0"))
                except ValueError:
                    depth = 0.0
                return (hole_number, depth)
            
            data.sort(key=sort_key)
            
            # 清空表格并重新填充
            table.setRowCount(0)
            for row_dict in data:
                row = table.rowCount()
                table.insertRow(row)
                # 根据列名填充数据
                for col in range(table.columnCount()):
                    header_item = table.horizontalHeaderItem(col)
                    if header_item:
                        col_name = header_item.text()
                        value = row_dict.get(col_name, "")
                        table.setItem(row, col, QTableWidgetItem(value))
            
            # 确保至少有一行空数据
            if table.rowCount() == 0:
                table.setRowCount(1)
    
    def add_table_row(self, table):
        """
        增加表格行
        
        Args:
            table: QTableWidget对象
        """
        table.insertRow(table.rowCount())
    
    def delete_table_row(self, table):
        """
        删除表格行
        
        Args:
            table: QTableWidget对象
        """
        current_row = table.currentRow()
        if current_row >= 0:
            table.removeRow(current_row)
    
    def save_undisturbed_sample_data(self):
        """
        保存原状样试验数据到数据库
        """
        try:
            # 获取当前打开的项目ID
            current_project_id = self.business_manager.get_current_project_id()
            
            # 遍历表格所有行
            for row in range(self.undisturbed_sample_table.rowCount()):
                # 获取钻孔编号和取样深度
                hole_num_item = self.undisturbed_sample_table.item(row, 0)
                depth_item = self.undisturbed_sample_table.item(row, 2)
                
                if not hole_num_item or not hole_num_item.text() or not depth_item or not depth_item.text():
                    continue
                
                # 使用钻孔编号+取样深度作为唯一标识符
                hole_num = hole_num_item.text()
                depth = depth_item.text()
                sample_code = f"{hole_num}_{depth}"
                
                # 构建数据字典
                data = {}
                
                # 遍历所有列
                for col in range(self.undisturbed_sample_table.columnCount()):
                    # 获取列名，处理可能的None值
                    header_item = self.undisturbed_sample_table.horizontalHeaderItem(col)
                    col_name = header_item.text() if header_item else f"列{col}"
                    item = self.undisturbed_sample_table.item(row, col)
                    data[col_name] = item.text() if item else ""
                
                # 保存到数据库
                import json
                sql = "INSERT OR REPLACE INTO test_raw_data (sample_code, test_type, raw_data, project_id) VALUES (?, ?, ?, ?)"
                self.business_manager.db_manager.execute_update(
                    sql, 
                    (sample_code, "undisturbed_sample", json.dumps(data), current_project_id)
                )
            
            QMessageBox.information(self, "成功", "原状样试验数据保存成功")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存原状样试验数据失败: {str(e)}")
    
    def save_disturbed_sample_data(self):
        """
        保存扰动样试验数据到数据库
        """
        try:
            # 获取当前打开的项目ID
            current_project_id = self.business_manager.get_current_project_id()
            
            # 遍历表格所有行
            for row in range(self.disturbed_sample_table.rowCount()):
                # 获取样品编号
                sample_code_item = self.disturbed_sample_table.item(row, 0)
                if not sample_code_item or not sample_code_item.text():
                    continue
                sample_code = sample_code_item.text()
                
                # 构建数据字典
                data = {}
                
                # 遍历所有列
                for col in range(self.disturbed_sample_table.columnCount()):
                    # 获取列名，处理可能的None值
                    header_item = self.disturbed_sample_table.horizontalHeaderItem(col)
                    col_name = header_item.text() if header_item else f"列{col}"
                    item = self.disturbed_sample_table.item(row, col)
                    data[col_name] = item.text() if item else ""
                
                # 保存到数据库
                import json
                sql = "INSERT OR REPLACE INTO test_raw_data (sample_code, test_type, raw_data, project_id) VALUES (?, ?, ?, ?)"
                self.business_manager.db_manager.execute_update(
                    sql, 
                    (sample_code, "disturbed_sample", json.dumps(data), current_project_id)
                )
            
            QMessageBox.information(self, "成功", "扰动样试验数据保存成功")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存扰动样试验数据失败: {str(e)}")
    

    
    def save_soluble_salt_data(self):
        """
        保存易溶盐分析数据到数据库
        """
        try:
            # 获取当前打开的项目ID
            current_project_id = self.business_manager.get_current_project_id()
            
            # 遍历表格所有行
            for row in range(self.soluble_salt_table.rowCount()):
                # 获取钻孔编号和取样深度
                hole_num_item = self.soluble_salt_table.item(row, 0)
                depth_item = self.soluble_salt_table.item(row, 1)
                
                if not hole_num_item or not hole_num_item.text() or not depth_item or not depth_item.text():
                    continue
                
                # 使用钻孔编号+取样深度作为唯一标识符
                hole_num = hole_num_item.text()
                depth = depth_item.text()
                sample_code = f"{hole_num}_{depth}"
                
                # 构建数据字典
                data = {}
                
                # 遍历所有列
                for col in range(self.soluble_salt_table.columnCount()):
                    # 获取列名，处理可能的None值
                    header_item = self.soluble_salt_table.horizontalHeaderItem(col)
                    col_name = header_item.text() if header_item else f"列{col}"
                    item = self.soluble_salt_table.item(row, col)
                    data[col_name] = item.text() if item else ""
                
                # 保存到数据库
                import json
                sql = "INSERT OR REPLACE INTO test_raw_data (sample_code, test_type, raw_data, project_id) VALUES (?, ?, ?, ?)"
                self.business_manager.db_manager.execute_update(
                    sql, 
                    (sample_code, "soluble_salt", json.dumps(data), current_project_id)
                )
            
            QMessageBox.information(self, "成功", "易溶盐分析数据保存成功")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存易溶盐分析数据失败: {str(e)}")
    
    def save_compressive_strength_data(self):
        """
        保存抗压强度数据到数据库
        """
        try:
            # 获取当前打开的项目ID
            current_project_id = self.business_manager.get_current_project_id()
            
            # 遍历表格所有行
            for row in range(self.compressive_strength_table.rowCount()):
                # 获取钻孔编号和取样深度
                hole_num_item = self.compressive_strength_table.item(row, 0)
                depth_item = self.compressive_strength_table.item(row, 1)
                
                if not hole_num_item or not hole_num_item.text() or not depth_item or not depth_item.text():
                    continue
                
                # 使用钻孔编号+取样深度作为唯一标识符
                hole_num = hole_num_item.text()
                depth = depth_item.text()
                sample_code = f"{hole_num}_{depth}"
                
                # 构建数据字典
                data = {}
                
                # 遍历所有列
                for col in range(self.compressive_strength_table.columnCount()):
                    # 获取列名，处理可能的None值
                    header_item = self.compressive_strength_table.horizontalHeaderItem(col)
                    col_name = header_item.text() if header_item else f"列{col}"
                    item = self.compressive_strength_table.item(row, col)
                    data[col_name] = item.text() if item else ""
                
                # 保存到数据库
                import json
                sql = "INSERT OR REPLACE INTO test_raw_data (sample_code, test_type, raw_data, project_id) VALUES (?, ?, ?, ?)"
                self.business_manager.db_manager.execute_update(
                    sql, 
                    (sample_code, "compressive_strength", json.dumps(data), current_project_id)
                )
            
            QMessageBox.information(self, "成功", "抗压强度数据保存成功")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存抗压强度数据失败: {str(e)}")
    
    def load_undisturbed_sample_data(self):
        """
        加载原状样试验数据到表格中
        """
        try:
            # 清空表格
            self.undisturbed_sample_table.setRowCount(0)
            
            # 获取当前项目ID
            current_project_id = self.business_manager.get_current_project_id()
            
            # 获取当前项目的所有勘探点数据
            drillings = self.business_manager.get_drillings_by_project(current_project_id)
            # 提取钻孔编号列表
            valid_drill_codes = {drill.drill_code for drill in drillings}
            
            # 查询所有数据
            sql = "SELECT * FROM test_raw_data WHERE test_type = ? AND project_id = ?"
            results = self.business_manager.db_manager.execute_query(
                sql, ("undisturbed_sample", current_project_id)
            )
            
            # 填充原状样试验数据
            for row_data in results:
                try:
                    # 解析raw_data字段
                    import json
                    import ast
                    # 注意：row_data是字典，应该使用键名访问而不是索引
                    raw_data_str = row_data['raw_data']
                    
                    # 尝试JSON解析
                    try:
                        raw_data = json.loads(raw_data_str)
                    except json.JSONDecodeError:
                        # 如果JSON解析失败，尝试使用ast.literal_eval解析Python字典格式
                        try:
                            raw_data = ast.literal_eval(raw_data_str)
                        except (SyntaxError, ValueError) as e:
                            # 如果两种解析都失败，跳过该行
                            print(f"加载原状样试验数据失败: 无法解析数据格式 - {str(e)}")
                            continue
                    
                    # 检查钻孔编号是否在当前项目的勘探点数据表中
                    drill_code = raw_data.get("钻孔编号", "")
                    if drill_code not in valid_drill_codes:
                        continue
                    
                    # 添加新行
                    row = self.undisturbed_sample_table.rowCount()
                    self.undisturbed_sample_table.insertRow(row)
                    
                    # 填充数据到表格
                    for col in range(self.undisturbed_sample_table.columnCount()):
                        # 获取列名，处理可能的None值
                        header_item = self.undisturbed_sample_table.horizontalHeaderItem(col)
                        col_name = header_item.text() if header_item else f"列{col}"
                        if col_name in raw_data:
                            self.undisturbed_sample_table.setItem(row, col, QTableWidgetItem(str(raw_data[col_name])))
                except Exception as e:
                    # 如果解析失败，跳过该行数据
                    print(f"加载原状样试验数据失败: {str(e)}")
                    continue
            
            # 如果没有数据，添加一行空数据
            if self.undisturbed_sample_table.rowCount() == 0:
                self.undisturbed_sample_table.setRowCount(1)
        except Exception as e:
            print(f"加载原状样试验数据失败: {str(e)}")
            QMessageBox.warning(self, "警告", f"加载原状样试验数据失败: {str(e)}")
    
    def load_projects(self):
        """
        加载所有项目到项目选择组合框中
        """
        try:
            # 查询所有项目
            sql = "SELECT project_id, project_name FROM projects"
            results = self.business_manager.db_manager.execute_query(sql)
            
            # 清空组合框
            self.project_combo.clear()
            
            # 添加项目到组合框
            for row in results:
                project_id = row[0]
                project_name = row[1]
                self.project_combo.addItem(project_name, project_id)
            
            # 默认选择第一个项目
            if self.project_combo.count() > 0:
                self.project_combo.setCurrentIndex(0)
        except Exception as e:
            self.info_text.append(f"加载项目列表失败: {str(e)}")
    
    def save_soil_routine_data(self):
        """
        保存土常规试验数据到数据库
        """
        try:
            # 获取当前打开的项目ID
            current_project_id = self.business_manager.get_current_project_id()
            
            # 遍历表格所有行
            for row in range(self.soil_routine_table.rowCount()):
                # 获取土样编号
                sample_code_item = self.soil_routine_table.item(row, 1)
                if not sample_code_item or not sample_code_item.text():
                    continue
                sample_code = sample_code_item.text()
                
                # 构建数据字典
                data = {}
                
                # 遍历所有列
                for col in range(self.soil_routine_table.columnCount()):
                    # 获取列名，处理可能的None值
                    header_item = self.soil_routine_table.horizontalHeaderItem(col)
                    col_name = header_item.text() if header_item else f"列{col}"
                    item = self.soil_routine_table.item(row, col)
                    data[col_name] = item.text() if item else ""
                
                # 保存到数据库
                import json
                sql = "INSERT OR REPLACE INTO test_raw_data (sample_code, test_type, raw_data, project_id) VALUES (?, ?, ?, ?)"
                self.business_manager.db_manager.execute_update(
                    sql, 
                    (sample_code, "soil_routine", json.dumps(data), current_project_id)
                )
            
            QMessageBox.information(self, "成功", "土常规试验数据保存成功")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存土常规试验数据失败: {str(e)}")
    
    def save_simple_routine_data(self):
        """
        保存简常规试验数据到数据库
        """
        try:
            # 获取当前打开的项目ID
            current_project_id = self.business_manager.get_current_project_id()
            
            # 遍历表格所有行
            for row in range(self.simple_routine_table.rowCount()):
                # 获取样品编号
                sample_code_item = self.simple_routine_table.item(row, 0)
                if not sample_code_item or not sample_code_item.text():
                    continue
                sample_code = sample_code_item.text()
                
                # 构建数据字典
                data = {}
                
                # 遍历所有列
                for col in range(self.simple_routine_table.columnCount()):
                    # 获取列名，处理可能的None值
                    header_item = self.simple_routine_table.horizontalHeaderItem(col)
                    col_name = header_item.text() if header_item else f"列{col}"
                    item = self.simple_routine_table.item(row, col)
                    data[col_name] = item.text() if item else ""
                
                # 保存到数据库
                import json
                sql = "INSERT OR REPLACE INTO test_raw_data (sample_code, test_type, raw_data, project_id) VALUES (?, ?, ?, ?)"
                self.business_manager.db_manager.execute_update(
                    sql, 
                    (sample_code, "simple_routine", json.dumps(data), current_project_id)
                )
            
            QMessageBox.information(self, "成功", "简常规试验数据保存成功")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存简常规试验数据失败: {str(e)}")
    
    def save_grain_analysis_data(self):
        """
        保存颗粒分析数据到数据库
        """
        try:
            # 获取当前打开的项目ID
            current_project_id = self.business_manager.get_current_project_id()
            
            # 遍历样品信息表格所有行
            for row in range(self.grain_sample_table.rowCount()):
                # 获取样品编号
                sample_code_item = self.grain_sample_table.item(row, 0)
                if not sample_code_item or not sample_code_item.text():
                    continue
                sample_code = sample_code_item.text()
                
                # 构建样品信息数据
                sample_data = {}
                for col in range(self.grain_sample_table.columnCount()):
                    # 获取列名，处理可能的None值
                    header_item = self.grain_sample_table.horizontalHeaderItem(col)
                    col_name = header_item.text() if header_item else f"列{col}"
                    item = self.grain_sample_table.item(row, col)
                    sample_data[col_name] = item.text() if item else ""
                
                # 构建颗粒分析数据
                grain_data = []
                for data_row in range(self.grain_table.rowCount()):
                    row_data = {}
                    for col in range(self.grain_table.columnCount()):
                        # 获取列名，处理可能的None值
                        header_item = self.grain_table.horizontalHeaderItem(col)
                        col_name = header_item.text() if header_item else f"列{col}"
                        item = self.grain_table.item(data_row, col)
                        row_data[col_name] = item.text() if item else ""
                    grain_data.append(row_data)
                
                # 合并数据
                data = {
                    "样品信息": sample_data,
                    "颗粒分析数据": grain_data
                }
                
                # 保存到数据库
                import json
                sql = "INSERT OR REPLACE INTO test_raw_data (sample_code, test_type, raw_data, project_id) VALUES (?, ?, ?, ?)"
                self.business_manager.db_manager.execute_update(
                    sql, 
                    (sample_code, "grain_analysis", json.dumps(data), current_project_id)
                )
            
            QMessageBox.information(self, "成功", "颗粒分析数据保存成功")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存颗粒分析数据失败: {str(e)}")
    
    def setup_sample_type_delegate(self):
        """
        为样品类型列设置下拉菜单委托
        """
        class SampleTypeDelegate(QStyledItemDelegate):
            def createEditor(self, parent, option, index):
                editor = QComboBox(parent)
                editor.addItems(["原状样", "扰动样"])
                return editor
            
            def setEditorData(self, editor, index):
                value = index.model().data(index, Qt.EditRole)
                editor.setCurrentText(value)
            
            def setModelData(self, editor, model, index):
                model.setData(index, editor.currentText(), Qt.EditRole)
            
            def updateEditorGeometry(self, editor, option, index):
                editor.setGeometry(option.rect)
        
        # 设置委托
        self.soil_sample_table.setItemDelegateForColumn(0, SampleTypeDelegate())
    
    def save_soil_sample_data(self):
        """
        保存土样试验数据
        """
        try:
            # 遍历表格所有行
            saved_count = 0
            for row in range(self.soil_sample_table.rowCount()):
                # 获取样品类型
                sample_type_item = self.soil_sample_table.item(row, 0)
                if not sample_type_item or not sample_type_item.text():
                    continue
                sample_type = sample_type_item.text()
                
                # 获取样品编号
                sample_code_item = self.soil_sample_table.item(row, 1)
                if not sample_code_item or not sample_code_item.text():
                    continue
                sample_code = sample_code_item.text()
                
                # 构建数据字典
                data = {}
                for col in range(self.soil_sample_table.columnCount()):
                    # 获取列名，处理可能的None值
                    header_item = self.soil_sample_table.horizontalHeaderItem(col)
                    col_name = header_item.text() if header_item else f"列{col}"
                    item = self.soil_sample_table.item(row, col)
                    data[col_name] = item.text() if item else ""
                
                # 根据样品类型保存到不同的测试类型
                test_type = "undisturbed_sample" if sample_type == "原状样" else "disturbed_sample"
                
                # 保存到数据库
                import json
                sql = "INSERT OR REPLACE INTO test_raw_data (sample_code, test_type, raw_data) VALUES (?, ?, ?)"
                self.business_manager.db_manager.execute_update(
                    sql, 
                    (sample_code, test_type, json.dumps(data))
                )
                
                saved_count += 1
            
            QMessageBox.information(self, "成功", f"成功保存了{saved_count}行土样试验数据")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存土样试验数据失败: {str(e)}")
    
    def on_import_grain_report(self):
        """
        导入颗粒分析试验报告
        """
        try:
            # 打开文件选择对话框
            file_path, _ = QFileDialog.getOpenFileName(
                self, "选择试验报告文件", "", "所有文件 (*.*);;文本文件 (*.txt);;Excel文件 (*.xls *.xlsx)"
            )
            if not file_path:
                return
            
            # 读取文件内容作为预览
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                self.report_preview_text.setText(content)
            
            QMessageBox.information(self, "成功", f"试验报告已导入: {os.path.basename(file_path)}")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"导入试验报告失败: {str(e)}")
    
    def on_import_grain_excel(self):
        """
        导入颗粒分析Excel表格数据
        """
        try:
            # 打开文件选择对话框
            file_path, _ = QFileDialog.getOpenFileName(
                self, "选择颗粒分析试验文件", "", "Excel Files (*.xls *.xlsx)"
            )
            if not file_path:
                return
            
            # 创建并显示导入对话框
            dialog = ImportGrainAnalysisDialog(self, self.business_manager.db_manager, file_path)
            if dialog.exec_() == QDialog.Accepted:
                QMessageBox.information(self, "成功", "颗粒分析数据导入完成")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"导入颗粒分析数据失败: {str(e)}")
    
    def auto_import_grain_excel(self):
        """
        自动导入指定的颗粒分析Excel表格数据
        """
        try:
            # 指定Excel文件路径
            file_path = r"D:\1\Geotech\颗粒原始分析曲线绘制软件.xls"
            
            if not os.path.exists(file_path):
                QMessageBox.warning(self, "警告", f"文件不存在: {file_path}")
                return
            
            # 创建并显示导入对话框
            dialog = ImportGrainAnalysisDialog(self, self.business_manager.db_manager, file_path)
            # 设置默认值
            dialog.header_start_spin.setValue(0)  # 表头起始行
            dialog.header_end_spin.setValue(3)  # 表头结束行
            dialog.data_start_spin.setValue(4)  # 数据起始行
            dialog.data_end_spin.setValue(100)  # 数据结束行（设置为较大值，会自动调整）
            
            # 自动映射字段
            if hasattr(dialog, 'mapping_table') and dialog.mapping_table.rowCount() >= 3:
                # 假设前3列分别是样品编号、粒径、通过率
                for i in range(min(3, dialog.mapping_table.rowCount())):
                    combo = dialog.mapping_table.cellWidget(i, 1)
                    if combo:
                        if i == 0:
                            combo.setCurrentText("样品编号")
                        elif i == 1:
                            combo.setCurrentText("粒径(mm)")
                        elif i == 2:
                            combo.setCurrentText("通过率(%)")
            
            if dialog.exec_() == QDialog.Accepted:
                QMessageBox.information(self, "成功", "颗粒分析数据导入完成")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"自动导入颗粒分析数据失败: {str(e)}")
    
    def on_clear_grain_report(self):
        """
        清空颗粒分析试验报告表单
        """
        # 清空样品信息
        self.grain_sample_id_edit.clear()
        self.grain_borehole_id_edit.clear()
        self.grain_depth_edit.setValue(0)
        
        # 清空报告预览
        self.report_preview_text.clear()
        
        # 清空结果摘要
        result_fields = [
            "grain_cu_edit",
            "grain_cc_edit",
            "grain_fine_content_edit",
            "grain_max_size_edit",
            "grain_soil_name_edit",
            "grain_test_date_edit",
            "grain_test_person_edit"
        ]
        
        for field in result_fields:
            if hasattr(self, field):
                getattr(self, field).clear()
        
        QMessageBox.information(self, "成功", "表单已清空")
    
    def save_grain_report_data(self):
        """
        保存颗粒分析试验报告数据到数据库
        """
        try:
            # 获取样品编号
            sample_code = self.grain_sample_id_edit.text()
            if not sample_code:
                QMessageBox.warning(self, "警告", "请输入样品编号")
                return
            
            # 构建样品信息
            sample_data = {
                "样品编号": sample_code,
                "钻孔编号": self.grain_borehole_id_edit.text(),
                "取样深度(m)": str(self.grain_depth_edit.value())
            }
            
            # 构建试验结果摘要
            result_data = {
                "不均匀系数Cu": self.grain_cu_edit.text(),
                "曲率系数Cc": self.grain_cc_edit.text(),
                "小于0.075mm含量(%)": self.grain_fine_content_edit.text(),
                "最大粒径(mm)": self.grain_max_size_edit.text(),
                "土的定名": self.grain_soil_name_edit.text(),
                "试验日期": self.grain_test_date_edit.text(),
                "试验人员": self.grain_test_person_edit.text()
            }
            
            # 构建报告数据
            report_data = {
                "样品信息": sample_data,
                "试验结果摘要": result_data,
                "报告内容": self.report_preview_text.toPlainText()
            }
            
            # 获取当前打开的项目ID
            current_project_id = self.business_manager.get_current_project_id()
            
            # 保存到数据库
            import json
            sql = "INSERT OR REPLACE INTO test_raw_data (sample_code, test_type, raw_data, project_id) VALUES (?, ?, ?, ?)"
            self.business_manager.db_manager.execute_update(
                sql, 
                (sample_code, "grain_analysis", json.dumps(report_data), current_project_id)
            )
            
            QMessageBox.information(self, "成功", "颗粒分析试验报告保存成功")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存试验报告失败: {str(e)}")
    
    def on_add_grain_data(self):
        """
        添加新的数据行
        """
        self.grain_analysis_table.insertRow(self.grain_analysis_table.rowCount())
    
    def on_delete_grain_data(self):
        """
        删除选中的数据行
        """
        selected_rows = self.grain_analysis_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "警告", "请先选择要删除的数据行")
            return
        
        # 弹出确认对话框
        reply = QMessageBox.question(self, "确认删除", 
                                     f"确定要删除选中的 {len(selected_rows)} 行数据吗？",
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            # 按行号从大到小排序，避免删除行后影响后续行号
            selected_rows.sort(key=lambda x: x.row(), reverse=True)
            
            # 删除选中的行
            for index in selected_rows:
                row = index.row()
                self.grain_analysis_table.removeRow(row)
            
            QMessageBox.information(self, "成功", f"已删除 {len(selected_rows)} 行数据")
    
    def save_grain_data(self):
        """
        保存颗粒分析表格数据到数据库
        """
        try:
            saved_count = 0
            
            # 获取当前打开的项目ID
            current_project_id = self.business_manager.get_current_project_id()
            
            for row in range(self.grain_analysis_table.rowCount()):
                # 获取钻孔编号和取样深度
                hole_num_item = self.grain_analysis_table.item(row, 0)
                depth_item = self.grain_analysis_table.item(row, 1)
                
                if not hole_num_item or not hole_num_item.text() or not depth_item or not depth_item.text():
                    continue
                
                # 使用钻孔编号+取样深度作为唯一标识符
                hole_num = hole_num_item.text()
                depth = depth_item.text()
                sample_code = f"{hole_num}_{depth}"
                
                # 构建数据字典
                data = {}
                for col in range(self.grain_analysis_table.columnCount()):
                    # 获取列名，处理可能的None值
                    header_item = self.grain_analysis_table.horizontalHeaderItem(col)
                    col_name = header_item.text() if header_item else f"列{col}"
                    item = self.grain_analysis_table.item(row, col)
                    data[col_name] = item.text() if item else ""
                
                # 保存到数据库 - 使用新的数据表结构
                import json
                sql = "INSERT OR REPLACE INTO test_raw_data (sample_code, test_type, raw_data, project_id) VALUES (?, ?, ?, ?)"
                self.business_manager.db_manager.execute_update(
                    sql, 
                    (sample_code, "grain_analysis", json.dumps(data), current_project_id)
                )
                saved_count += 1
            
            QMessageBox.information(self, "成功", f"共保存了{saved_count}条颗粒分析数据")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存颗粒分析数据失败: {str(e)}")
    
    def on_import_grain_data(self):
        """
        导入颗粒分析数据
        """
        try:
            # 打开文件选择对话框
            file_path, _ = QFileDialog.getOpenFileName(
                self, "选择颗粒分析试验文件", "", "Excel Files (*.xls *.xlsx)"
            )
            if not file_path:
                return
            
            # 创建并显示导入对话框
            dialog = ImportGrainAnalysisDialog(self, self.business_manager.db_manager, file_path)
            if dialog.exec_() == QDialog.Accepted:
                self.info_text.append("颗粒分析数据导入完成")
                QMessageBox.information(self, "成功", "颗粒分析数据导入完成")
        except Exception as e:
            self.info_text.append(f"导入颗粒分析数据失败: {str(e)}")
            QMessageBox.critical(self, "错误", f"导入颗粒分析数据失败: {str(e)}")
    
