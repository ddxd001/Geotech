#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
颗粒分析试验Excel导入对话框
支持直接导入表格形式的颗分试验数据
"""

import os
import json
import pandas as pd
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QFileDialog, 
    QProgressBar, QGroupBox, QGridLayout, QMessageBox, QTableWidget, 
    QTableWidgetItem, QComboBox, QLineEdit, QSpinBox, QSplitter, QWidget,
    QScrollArea
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont


class ImportGrainAnalysisDialog(QDialog):
    """
    颗粒分析试验Excel导入对话框
    """
    
    def __init__(self, parent=None, db_manager=None, file_path=None):
        """
        初始化导入对话框
        
        Args:
            parent: 父窗口
            db_manager: 数据库管理器
            file_path: Excel文件路径
        """
        super().__init__(parent)
        self.db_manager = db_manager
        self.file_path = file_path
        self.df = None
        self.sheet_names = []
        self.current_sheet = ""
        self.header_start = 0
        self.header_end = 0
        self.data_start = 0
        self.data_end = 0
        self.columns = []
        self.field_mapping = {}
        
        self.init_ui()
    
    def init_ui(self):
        """
        初始化用户界面
        """
        self.setWindowTitle("导入颗粒分析试验数据")
        self.setModal(True)
        self.resize(900, 700)
        
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 文件选择
        file_group = QGroupBox("Excel文件")
        file_layout = QHBoxLayout(file_group)
        
        self.file_label = QLabel("未选择文件")
        self.browse_btn = QPushButton("浏览")
        self.browse_btn.clicked.connect(self.browse_file)
        
        file_layout.addWidget(self.file_label)
        file_layout.addWidget(self.browse_btn)
        main_layout.addWidget(file_group)
        
        # 工作表选择
        sheet_group = QGroupBox("工作表选择")
        sheet_layout = QHBoxLayout(sheet_group)
        
        self.sheet_combo = QComboBox()
        self.sheet_combo.currentTextChanged.connect(self.on_sheet_changed)
        
        sheet_layout.addWidget(QLabel("选择工作表:"))
        sheet_layout.addWidget(self.sheet_combo)
        sheet_layout.addStretch()
        main_layout.addWidget(sheet_group)
        
        # Excel预览和设置区域
        preview_group = QGroupBox("Excel预览与设置")
        preview_layout = QVBoxLayout(preview_group)
        
        # 创建分割器
        splitter = QSplitter(Qt.Vertical)
        
        # 预览表格
        self.preview_table = QTableWidget()
        self.preview_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.preview_table.setSelectionMode(QTableWidget.NoSelection)
        self.preview_table.horizontalHeader().setStretchLastSection(True)
        
        # 设置区域
        setting_widget = QWidget()
        setting_layout = QGridLayout(setting_widget)
        
        # 表头区设置
        header_group = QGroupBox("表头区设置")
        header_layout = QGridLayout(header_group)
        
        header_layout.addWidget(QLabel("表头起始行:"), 0, 0)
        self.header_start_spin = QSpinBox()
        self.header_start_spin.setMinimum(0)
        self.header_start_spin.valueChanged.connect(self.on_settings_changed)
        header_layout.addWidget(self.header_start_spin, 0, 1)
        
        header_layout.addWidget(QLabel("表头结束行:"), 0, 2)
        self.header_end_spin = QSpinBox()
        self.header_end_spin.setMinimum(0)
        self.header_end_spin.valueChanged.connect(self.on_settings_changed)
        header_layout.addWidget(self.header_end_spin, 0, 3)
        
        setting_layout.addWidget(header_group, 0, 0, 1, 4)
        
        # 数据区设置
        data_group = QGroupBox("数据区设置")
        data_layout = QGridLayout(data_group)
        
        data_layout.addWidget(QLabel("数据起始行:"), 0, 0)
        self.data_start_spin = QSpinBox()
        self.data_start_spin.setMinimum(0)
        self.data_start_spin.valueChanged.connect(self.on_settings_changed)
        data_layout.addWidget(self.data_start_spin, 0, 1)
        
        data_layout.addWidget(QLabel("数据结束行:"), 0, 2)
        self.data_end_spin = QSpinBox()
        self.data_end_spin.setMinimum(0)
        self.data_end_spin.valueChanged.connect(self.on_settings_changed)
        data_layout.addWidget(self.data_end_spin, 0, 3)
        
        setting_layout.addWidget(data_group, 1, 0, 1, 4)
        
        # 刷新预览按钮
        refresh_btn = QPushButton("刷新预览")
        refresh_btn.clicked.connect(self.refresh_preview)
        setting_layout.addWidget(refresh_btn, 2, 0, 1, 4)
        
        splitter.addWidget(self.preview_table)
        splitter.addWidget(setting_widget)
        splitter.setSizes([400, 150])
        
        preview_layout.addWidget(splitter)
        main_layout.addWidget(preview_group)
        
        # 字段映射设置
        mapping_group = QGroupBox("字段映射")
        mapping_layout = QVBoxLayout(mapping_group)
        
        self.mapping_table = QTableWidget()
        self.mapping_table.setColumnCount(2)
        self.mapping_table.setHorizontalHeaderLabels(["Excel列", "对应字段"])
        self.mapping_table.horizontalHeader().setStretchLastSection(True)
        
        scroll_area = QScrollArea()
        scroll_area.setWidget(self.mapping_table)
        scroll_area.setWidgetResizable(True)
        
        mapping_layout.addWidget(scroll_area)
        main_layout.addWidget(mapping_group)
        
        # 操作按钮
        button_layout = QHBoxLayout()
        
        self.import_btn = QPushButton("导入数据")
        self.import_btn.clicked.connect(self.on_import)
        button_layout.addWidget(self.import_btn)
        
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_btn)
        
        main_layout.addLayout(button_layout)
        
        # 如果已有文件路径，直接显示（在所有UI组件创建完成后）
        if self.file_path:
            self.file_label.setText(self.file_path)
            self.load_excel_file()
    
    def browse_file(self):
        """
        浏览选择Excel文件
        """
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择颗粒分析试验文件", "", "Excel Files (*.xls *.xlsx)"
        )
        if file_path:
            self.file_path = file_path
            self.file_label.setText(file_path)
            self.load_excel_file()
    
    def load_excel_file(self):
        """
        加载Excel文件，只读取工作表名称
        """
        if not self.file_path or not os.path.exists(self.file_path):
            QMessageBox.warning(self, "警告", "文件不存在")
            return
        
        try:
            # 尝试使用不同的引擎
            engines = ['xlrd', 'openpyxl']
            sheet_names = None
            
            for engine in engines:
                try:
                    # 先读取所有工作表名称
                    xl = pd.ExcelFile(self.file_path, engine=engine)
                    sheet_names = xl.sheet_names
                    break
                except Exception as e:
                    continue
            
            if sheet_names is None:
                QMessageBox.critical(self, "错误", f"读取Excel文件失败: 所有引擎都尝试失败")
                return
            
            self.sheet_names = sheet_names
            
            # 填充工作表下拉框
            self.sheet_combo.clear()
            self.sheet_combo.addItems(self.sheet_names)
            
            if self.sheet_names:
                self.current_sheet = self.sheet_names[0]
                self.on_sheet_changed(self.current_sheet)
        except Exception as e:
            QMessageBox.critical(self, "错误", f"读取Excel文件失败: {str(e)}")
    
    def on_sheet_changed(self, sheet_name):
        """
        工作表选择变化，读取当前工作表内容
        """
        if not sheet_name:
            return
        
        self.current_sheet = sheet_name
        try:
            # 尝试使用不同的引擎
            engines = ['xlrd', 'openpyxl']
            current_df = None
            
            for engine in engines:
                try:
                    # 只读取当前选择的工作表
                    current_df = pd.read_excel(self.file_path, sheet_name=sheet_name, engine=engine)
                    break
                except Exception as e:
                    continue
            
            if current_df is None:
                QMessageBox.critical(self, "错误", f"读取工作表失败: 所有引擎都尝试失败")
                return
            
            self.current_df = current_df
            self.display_excel_preview()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"读取工作表失败: {str(e)}")
    
    def display_excel_preview(self):
        """
        显示Excel文件预览
        """
        if not hasattr(self, 'current_df') or self.current_df is None:
            return
        
        sheet_df = self.current_df
        
        # 设置表格行数列数
        self.preview_table.setRowCount(min(20, sheet_df.shape[0]))  # 最多显示20行
        self.preview_table.setColumnCount(sheet_df.shape[1])
        
        # 设置列标题
        column_headers = [f"列{chr(65+i)}" for i in range(sheet_df.shape[1])]
        self.preview_table.setHorizontalHeaderLabels(column_headers)
        
        # 填充数据
        for i in range(min(20, sheet_df.shape[0])):
            for j in range(sheet_df.shape[1]):
                value = sheet_df.iloc[i, j]
                if pd.notna(value):
                    item = QTableWidgetItem(str(value))
                else:
                    item = QTableWidgetItem("")
                self.preview_table.setItem(i, j, item)
        
        # 设置默认值
        self.header_start_spin.setMaximum(sheet_df.shape[0] - 1)
        self.header_end_spin.setMaximum(sheet_df.shape[0] - 1)
        self.data_start_spin.setMaximum(sheet_df.shape[0] - 1)
        self.data_end_spin.setMaximum(sheet_df.shape[0] - 1)
        self.header_end_spin.setValue(min(3, sheet_df.shape[0] - 1))  # 默认表头结束行为第3行
        self.data_end_spin.setValue(sheet_df.shape[0] - 1)
        
        # 初始化字段映射
        self.init_field_mapping()
    
    def init_field_mapping(self):
        """
        初始化字段映射表格
        """
        if not hasattr(self, 'current_df') or self.current_df is None:
            return
        
        sheet_df = self.current_df
        
        # 颗粒分析试验字段
        grain_fields = [
            "钻孔编号", "取样编号", "取样深度(m)",
            ">60", "60～40", "40～20", "20～10", "10～5", "5～2", "2.0～0.5",
            "0.5～0.25", "0.25～0.075", "<0.075", "土样定名",
            "不均匀系数Cu", "曲率系数Cc", "试验日期", "试验人员"
        ]
        
        # 设置映射表格
        self.mapping_table.setRowCount(sheet_df.shape[1])
        
        for i in range(sheet_df.shape[1]):
            # Excel列
            excel_col_item = QTableWidgetItem(f"列{chr(65+i)}")
            self.mapping_table.setItem(i, 0, excel_col_item)
            
            # 字段选择
            combo = QComboBox()
            combo.addItem("无映射")
            combo.addItems(grain_fields)
            self.mapping_table.setCellWidget(i, 1, combo)
    
    def on_settings_changed(self, value):
        """
        设置变化时更新
        """
        pass
    
    def refresh_preview(self):
        """
        刷新预览
        """
        self.display_excel_preview()
    
    def on_import(self):
        """
        执行数据导入
        """
        if not self.file_path or not os.path.exists(self.file_path):
            QMessageBox.warning(self, "警告", "请先选择Excel文件")
            return
        
        try:
            # 获取设置
            self.header_start = self.header_start_spin.value()
            self.header_end = self.header_end_spin.value()
            self.data_start = self.data_start_spin.value()
            self.data_end = self.data_end_spin.value()
            
            if self.data_start > self.data_end:
                QMessageBox.warning(self, "警告", "数据起始行不能大于数据结束行")
                return
            
            # 获取字段映射
            self.field_mapping = {}
            for i in range(self.mapping_table.rowCount()):
                excel_col = self.mapping_table.item(i, 0).text()
                combo = self.mapping_table.cellWidget(i, 1)
                field_name = combo.currentText()
                if field_name != "无映射":
                    # 转换为列索引
                    col_index = ord(excel_col[1:]) - ord('A')
                    self.field_mapping[col_index] = field_name
            
            if not self.field_mapping:
                QMessageBox.warning(self, "警告", "请至少映射一个字段")
                return
            
            # 开始导入
            imported_count = self.import_grain_analysis_data()
            
            QMessageBox.information(self, "成功", f"数据导入完成，共导入 {imported_count} 条数据")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"导入数据失败: {str(e)}")
    
    def import_grain_analysis_data(self):
        """
        导入颗粒分析试验数据
        """
        imported_count = 0
        
        if not hasattr(self, 'current_df') or self.current_df is None:
            return imported_count
        
        sheet_df = self.current_df
        
        # 遍历数据行
        for row_index in range(self.data_start, self.data_end + 1):
            if row_index >= sheet_df.shape[0]:
                break
            
            row = sheet_df.iloc[row_index]
            
            # 构建数据字典
            data = {}
            for col_index, field_name in self.field_mapping.items():
                if col_index < row.shape[0]:
                    value = row[col_index]
                    data[field_name] = str(value) if pd.notna(value) else ""
            
            # 确保样品编号存在
            if "样品编号" in data and data["样品编号"]:
                # 保存到数据库
                sql = "INSERT OR REPLACE INTO test_raw_data (sample_code, test_type, raw_data) VALUES (?, ?, ?)"
                self.db_manager.execute_update(
                    sql, 
                    (data["样品编号"], "grain_analysis", json.dumps(data))
                )
                imported_count += 1
        
        return imported_count
