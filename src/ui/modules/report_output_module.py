#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
成果输出模块
实现统计表格、CAD图表、报告辅助生成等功能
"""

import sys
import os
import logging
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QTabWidget, QTableWidget, QTableWidgetItem,
    QPushButton, QLabel, QLineEdit, QComboBox, QDoubleSpinBox, QTextEdit, QDateEdit,
    QGroupBox, QFormLayout, QMessageBox, QHeaderView, QSplitter, QCheckBox,
    QDialog, QDialogButtonBox, QProgressBar, QListWidget, QListWidgetItem,
    QFileDialog, QProgressDialog, QTreeWidget, QTreeWidgetItem
)
from PyQt5.QtCore import Qt, QDate, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QColor, QBrush
import pandas as pd
import numpy as np
from datetime import datetime

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('report_output')


class ReportOutputModule(QWidget):
    """成果输出模块主类"""
    
    def __init__(self, business_manager=None, parent=None):
        """
        初始化成果输出模块
        
        Args:
            business_manager: 业务管理器实例
            parent: 父控件
        """
        super().__init__(parent)
        self.business_manager = business_manager
        self.current_project_id = None
        self.init_ui()
    
    def init_ui(self):
        """初始化用户界面"""
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 创建选项卡
        self.tab_widget = QTabWidget()
        
        # 统计表格选项卡
        self.statistics_tab = self.create_statistics_tab()
        self.tab_widget.addTab(self.statistics_tab, "统计表格")
        
        # CAD图表选项卡
        self.cad_charts_tab = self.create_cad_charts_tab()
        self.tab_widget.addTab(self.cad_charts_tab, "CAD图表")
        
        # 报告生成选项卡
        self.report_tab = self.create_report_tab()
        self.tab_widget.addTab(self.report_tab, "报告生成")
        
        # 添加到主布局
        main_layout.addWidget(self.tab_widget)
        
        # 设置样式
        self.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #C2C7CB;
                background-color: #F0F0F0;
            }
            QTabBar::tab {
                background-color: #E1E1E1;
                border: 1px solid #C4C4C4;
                padding: 8px 20px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background-color: #007ACC;
                color: white;
            }
        """)
    
    def set_current_tab(self, tab_name):
        """
        设置当前显示的选项卡
        
        Args:
            tab_name: 选项卡名称（"统计表格"、"CAD图表"、"报告生成"）
        """
        tab_names = ["统计表格", "CAD图表", "报告生成"]
        if tab_name in tab_names:
            index = tab_names.index(tab_name)
            self.tab_widget.setCurrentIndex(index)
    
    def create_statistics_tab(self):
        """创建统计表格界面"""
        tab = QWidget()
        tab.setStyleSheet("""
            QGroupBox {
                border: 1px solid #e0e0e0;
                border-radius: 4px;
                margin-top: 10px;
                padding: 10px;
                background-color: #fafafa;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 5px;
                background-color: transparent;
                color: #333;
            }
            QComboBox {
                border: 1px solid #ccc;
                border-radius: 4px;
                padding: 5px;
                background-color: white;
                min-width: 200px;
            }
            QComboBox:hover {
                border-color: #2196F3;
            }
            QCheckBox {
                margin: 5px 10px;
                color: #333;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
                border: 1px solid #ccc;
                border-radius: 2px;
            }
            QCheckBox::indicator:checked {
                background-color: #2196F3;
                border-color: #2196F3;
            }
            QPushButton {
                padding: 8px 16px;
                border-radius: 4px;
                margin: 0 5px;
                font-weight: bold;
            }
        """)
        
        layout = QVBoxLayout(tab)
        
        # 统计类型选择
        stats_group = QGroupBox("统计类型选择")
        stats_layout = QHBoxLayout(stats_group)
        
        self.stats_type_combo = QComboBox()
        self.stats_type_combo.addItems([
            "勘探点一览表",
            "地层分布统计表", 
            "土工试验汇总表",
            "标准贯入试验统计表",
            "静力触探数据统计表",
            "颗粒分析成果表",
            "液化判定成果表",
            "湿陷性评价汇总表",
            "腐蚀性评价结果表",
            "冻胀性统计表"
        ])
        self.stats_type_combo.currentTextChanged.connect(self.on_stats_type_changed)
        
        stats_layout.addWidget(QLabel("统计类型:"))
        stats_layout.addWidget(self.stats_type_combo)
        stats_layout.addStretch()
        
        # 字段选择区域
        self.fields_group = QGroupBox("统计字段选择")
        self.fields_layout = QGridLayout(self.fields_group)  # 使用网格布局
        self.fields_layout.setSpacing(10)
        
        # 统计参数设置
        params_group = QGroupBox("统计参数设置")
        params_layout = QHBoxLayout(params_group)
        
        self.include_samples = QCheckBox("包含样本个数")
        self.include_samples.setChecked(True)
        
        self.include_max_min = QCheckBox("包含最大值/最小值")
        self.include_max_min.setChecked(True)
        
        self.include_mean = QCheckBox("包含平均值")
        self.include_mean.setChecked(True)
        
        self.include_std = QCheckBox("包含标准差")
        self.include_std.setChecked(True)
        
        params_layout.addWidget(self.include_samples)
        params_layout.addWidget(self.include_max_min)
        params_layout.addWidget(self.include_mean)
        params_layout.addWidget(self.include_std)
        params_layout.addStretch()
        
        # 操作按钮
        button_layout = QHBoxLayout()
        
        self.generate_stats_btn = QPushButton("生成统计表")
        self.generate_stats_btn.setStyleSheet("background-color: #4CAF50; color: white;")
        self.generate_stats_btn.clicked.connect(self.generate_statistics)
        
        self.export_excel_btn = QPushButton("导出Excel")
        self.export_excel_btn.setStyleSheet("background-color: #2196F3; color: white;")
        self.export_excel_btn.clicked.connect(self.export_to_excel)
        
        self.preview_btn = QPushButton("预览")
        self.preview_btn.setStyleSheet("background-color: #FF9800; color: white;")
        self.preview_btn.clicked.connect(self.preview_statistics)
        
        button_layout.addWidget(self.generate_stats_btn)
        button_layout.addWidget(self.export_excel_btn)
        button_layout.addWidget(self.preview_btn)
        button_layout.addStretch()
        
        # 统计结果表格
        self.stats_table = QTableWidget()
        self.stats_table.setAlternatingRowColors(True)
        self.stats_table.setStyleSheet("""
            QTableWidget {
                border: 1px solid #e0e0e0;
                border-radius: 4px;
                background-color: white;
                gridline-color: #e0e0e0;
            }
            QHeaderView::section {
                background-color: #f5f5f5;
                border: 1px solid #e0e0e0;
                padding: 8px;
                text-align: center;
                color: #333;
            }
            QTableWidget::item {
                padding: 5px;
                text-align: center;
            }
            QTableWidget::item:selected {
                background-color: #e3f2fd;
                color: #1976d2;
            }
        """)
        
        # 添加到布局
        layout.addWidget(stats_group)
        layout.addWidget(self.fields_group)
        layout.addWidget(params_group)
        layout.addLayout(button_layout)
        layout.addWidget(self.stats_table)
        
        # 初始化字段选择
        self.on_stats_type_changed(self.stats_type_combo.currentText())
        
        return tab
    
    def create_cad_charts_tab(self):
        """创建CAD图表界面"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 图表类型选择
        chart_group = QGroupBox("图表类型选择")
        chart_layout = QHBoxLayout(chart_group)
        
        self.chart_type_combo = QComboBox()
        self.chart_type_combo.addItems([
            "勘探点平面布置图",
            "工程地质剖面图", 
            "钻孔柱状图",
            "颗粒粒径累计曲线",
            "静力触探曲线",
            "固结试验曲线",
            "抗剪强度曲线"
        ])
        self.chart_type_combo.currentTextChanged.connect(self.on_chart_type_changed)
        
        chart_layout.addWidget(QLabel("图表类型:"))
        chart_layout.addWidget(self.chart_type_combo)
        chart_layout.addStretch()
        
        # 图表参数设置
        self.chart_params_group = QGroupBox("图表参数设置")
        self.chart_params_layout = QVBoxLayout(self.chart_params_group)
        
        # 操作按钮
        button_layout = QHBoxLayout()
        
        self.generate_chart_btn = QPushButton("生成图表")
        self.generate_chart_btn.setStyleSheet("QPushButton { background-color: #4CAF50; color: white; padding: 8px; }")
        self.generate_chart_btn.clicked.connect(self.generate_chart)
        
        self.export_cad_btn = QPushButton("导出CAD")
        self.export_cad_btn.setStyleSheet("QPushButton { background-color: #2196F3; color: white; padding: 8px; }")
        self.export_cad_btn.clicked.connect(self.export_to_cad)
        
        self.preview_chart_btn = QPushButton("预览")
        self.preview_chart_btn.setStyleSheet("QPushButton { background-color: #FF9800; color: white; padding: 8px; }")
        self.preview_chart_btn.clicked.connect(self.preview_chart)
        
        button_layout.addWidget(self.generate_chart_btn)
        button_layout.addWidget(self.export_cad_btn)
        button_layout.addWidget(self.preview_chart_btn)
        button_layout.addStretch()
        
        # 图表预览区域
        self.chart_preview_label = QLabel("图表预览区域")
        self.chart_preview_label.setAlignment(Qt.AlignCenter)
        self.chart_preview_label.setStyleSheet("border: 1px solid #CCCCCC; background-color: white; min-height: 400px;")
        
        # 添加到布局
        layout.addWidget(chart_group)
        layout.addWidget(self.chart_params_group)
        layout.addLayout(button_layout)
        layout.addWidget(self.chart_preview_label)
        
        # 初始化图表参数
        self.on_chart_type_changed(self.chart_type_combo.currentText())
        
        return tab
    
    def create_report_tab(self):
        """创建报告生成界面"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 报告模板选择
        template_group = QGroupBox("报告模板选择")
        template_layout = QHBoxLayout(template_group)
        
        self.template_combo = QComboBox()
        self.template_combo.addItems([
            "标准岩土工程勘察报告",
            "详细勘察报告",
            "初步勘察报告",
            "专项勘察报告"
        ])
        
        template_layout.addWidget(QLabel("报告模板:"))
        template_layout.addWidget(self.template_combo)
        template_layout.addStretch()
        
        # 章节选择
        chapters_group = QGroupBox("报告章节选择")
        chapters_layout = QVBoxLayout(chapters_group)
        
        self.chapters_tree = QTreeWidget()
        self.chapters_tree.setHeaderLabels(["章节", "包含"])
        
        # 添加章节项
        chapters = [
            ("工程概况", True),
            ("场地工程地质条件", True),
            ("地基稳定性评价", True),
            ("基础方案建议", True),
            ("施工注意事项", False),
            ("结论与建议", True)
        ]
        
        for chapter, included in chapters:
            item = QTreeWidgetItem([chapter, "✓" if included else "✗"])
            item.setCheckState(0, Qt.Checked if included else Qt.Unchecked)
            self.chapters_tree.addTopLevelItem(item)
        
        chapters_layout.addWidget(self.chapters_tree)
        
        # 操作按钮
        button_layout = QHBoxLayout()
        
        self.generate_report_btn = QPushButton("生成报告")
        self.generate_report_btn.setStyleSheet("QPushButton { background-color: #4CAF50; color: white; padding: 8px; }")
        self.generate_report_btn.clicked.connect(self.generate_report)
        
        self.export_word_btn = QPushButton("导出Word")
        self.export_word_btn.setStyleSheet("QPushButton { background-color: #2196F3; color: white; padding: 8px; }")
        self.export_word_btn.clicked.connect(self.export_to_word)
        
        self.preview_report_btn = QPushButton("预览报告")
        self.preview_report_btn.setStyleSheet("QPushButton { background-color: #FF9800; color: white; padding: 8px; }")
        self.preview_report_btn.clicked.connect(self.preview_report)
        
        button_layout.addWidget(self.generate_report_btn)
        button_layout.addWidget(self.export_word_btn)
        button_layout.addWidget(self.preview_report_btn)
        button_layout.addStretch()
        
        # 报告预览区域
        self.report_preview = QTextEdit()
        self.report_preview.setReadOnly(True)
        
        # 添加到布局
        layout.addWidget(template_group)
        layout.addWidget(chapters_group)
        layout.addLayout(button_layout)
        layout.addWidget(self.report_preview)
        
        return tab
    
    def on_stats_type_changed(self, stats_type):
        """统计类型改变时的处理"""
        # 清空字段选择区域
        for i in reversed(range(self.fields_layout.count())):
            widget = self.fields_layout.itemAt(i).widget()
            if widget:
                widget.deleteLater()
        
        # 根据统计类型添加字段选择
        if stats_type == "土工试验汇总表":
            fields = ["天然密度", "含水量", "孔隙比", "液限", "塑限", "压缩系数", "压缩模量"]
        elif stats_type == "标准贯入试验统计表":
            fields = ["标准贯入击数", "深度", "地层代号"]
        elif stats_type == "静力触探数据统计表":
            fields = ["锥尖阻力", "侧壁摩阻力", "深度", "地层代号"]
        elif stats_type == "颗粒分析成果表":
            fields = ["粒径分布", "不均匀系数", "曲率系数"]
        else:
            fields = []
        
        for field in fields:
            checkbox = QCheckBox(field)
            checkbox.setChecked(True)
            self.fields_layout.addWidget(checkbox)
    
    def on_chart_type_changed(self, chart_type):
        """图表类型改变时的处理"""
        # 清空参数设置区域
        for i in reversed(range(self.chart_params_layout.count())):
            widget = self.chart_params_layout.itemAt(i).widget()
            if widget:
                widget.deleteLater()
        
        # 根据图表类型添加参数设置
        if chart_type == "勘探点平面布置图":
            self.add_plan_params()
        elif chart_type == "工程地质剖面图":
            self.add_profile_params()
        elif chart_type == "钻孔柱状图":
            self.add_columnar_params()
        elif chart_type == "颗粒粒径累计曲线":
            self.add_grain_size_params()
    
    def add_plan_params(self):
        """添加平面图参数"""
        form_layout = QFormLayout()
        
        self.plan_scale = QComboBox()
        self.plan_scale.addItems(["1:500", "1:1000", "1:2000", "1:5000"])
        form_layout.addRow("比例尺:", self.plan_scale)
        
        self.include_coordinates = QCheckBox("包含坐标标注")
        self.include_coordinates.setChecked(True)
        form_layout.addRow("", self.include_coordinates)
        
        self.include_elevation = QCheckBox("包含高程标注")
        self.include_elevation.setChecked(True)
        form_layout.addRow("", self.include_elevation)
        
        self.chart_params_layout.addLayout(form_layout)
    
    def add_profile_params(self):
        """添加剖面图参数"""
        form_layout = QFormLayout()
        
        self.profile_scale_h = QComboBox()
        self.profile_scale_h.addItems(["1:100", "1:200", "1:500", "1:1000"])
        form_layout.addRow("水平比例尺:", self.profile_scale_h)
        
        self.profile_scale_v = QComboBox()
        self.profile_scale_v.addItems(["1:50", "1:100", "1:200", "1:500"])
        form_layout.addRow("垂直比例尺:", self.profile_scale_v)
        
        self.include_lens = QCheckBox("包含透镜体标注")
        self.include_lens.setChecked(True)
        form_layout.addRow("", self.include_lens)
        
        self.include_test_data = QCheckBox("包含原位测试数据")
        self.include_test_data.setChecked(True)
        form_layout.addRow("", self.include_test_data)
        
        self.chart_params_layout.addLayout(form_layout)
    
    def add_columnar_params(self):
        """添加柱状图参数"""
        form_layout = QFormLayout()
        
        self.columnar_scale = QComboBox()
        self.columnar_scale.addItems(["1:50", "1:100", "1:200"])
        form_layout.addRow("比例尺:", self.columnar_scale)
        
        self.page_size = QComboBox()
        self.page_size.addItems(["A4竖向", "A4横向", "A3竖向", "A3横向"])
        form_layout.addRow("图幅尺寸:", self.page_size)
        
        self.include_samples = QCheckBox("包含取样位置")
        self.include_samples.setChecked(True)
        form_layout.addRow("", self.include_samples)
        
        self.include_tests = QCheckBox("包含原位测试")
        self.include_tests.setChecked(True)
        form_layout.addRow("", self.include_tests)
        
        self.chart_params_layout.addLayout(form_layout)
    
    def add_grain_size_params(self):
        """添加颗粒分析参数"""
        form_layout = QFormLayout()
        
        self.grain_log_scale = QCheckBox("使用对数坐标")
        self.grain_log_scale.setChecked(True)
        form_layout.addRow("", self.grain_log_scale)
        
        self.include_curves = QCheckBox("包含累计曲线")
        self.include_curves.setChecked(True)
        form_layout.addRow("", self.include_curves)
        
        self.chart_params_layout.addLayout(form_layout)
    
    def generate_statistics(self):
        """生成统计表格"""
        try:
            stats_type = self.stats_type_combo.currentText()
            
            # 根据统计类型生成数据
            if stats_type == "勘探点一览表":
                data = self.generate_drilling_points_table()
            elif stats_type == "地层分布统计表":
                data = self.generate_strata_distribution_table()
            elif stats_type == "土工试验汇总表":
                data = self.generate_soil_test_table()
            else:
                data = []
            
            # 更新表格
            self.update_stats_table(data)
            
            QMessageBox.information(self, "成功", f"{stats_type}生成完成")
            
        except Exception as e:
            logger.error(f"生成统计表格失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"生成统计表格失败: {str(e)}")
    
    def generate_drilling_points_table(self):
        """生成勘探点一览表"""
        try:
            if self.business_manager and hasattr(self.business_manager, 'db_manager'):
                query = """
                    SELECT point_code, x_coordinate, y_coordinate, elevation, 
                           drilling_depth, groundwater_level, point_type
                    FROM drilling_points
                    ORDER BY point_code
                """
                
                results = self.business_manager.db_manager.execute_query(query)
                
                # 转换为表格数据格式
                headers = ["钻孔编号", "X坐标", "Y坐标", "孔口高程", "钻孔深度", "地下水位", "钻孔类型"]
                data = [headers]
                
                for row in results:
                    data.append([str(x) if x is not None else "" for x in row])
                
                return data
                
        except Exception as e:
            logger.error(f"生成勘探点一览表失败: {str(e)}")
        
        return []
    
    def generate_strata_distribution_table(self):
        """生成地层分布统计表"""
        try:
            if self.business_manager and hasattr(self.business_manager, 'db_manager'):
                query = """
                    SELECT s.stratum_code, s.stratum_name,
                           MIN(ds.top_depth) as min_top_depth,
                           MAX(ds.bottom_depth) as max_bottom_depth,
                           AVG(ds.thickness) as avg_thickness,
                           COUNT(DISTINCT ds.drilling_point_id) as point_count
                    FROM drilling_strata ds
                    JOIN standard_strata s ON ds.stratum_code = s.stratum_code
                    GROUP BY s.stratum_code, s.stratum_name
                    ORDER BY s.stratum_code
                """
                
                results = self.business_manager.db_manager.execute_query(query)
                
                headers = ["地层代号", "地层名称", "最小顶深(m)", "最大底深(m)", "平均层厚(m)", "出现钻孔数"]
                data = [headers]
                
                for row in results:
                    data.append([str(x) if x is not None else "" for x in row])
                
                return data
                
        except Exception as e:
            logger.error(f"生成地层分布统计表失败: {str(e)}")
        
        return []
    
    def generate_soil_test_table(self):
        """生成土工试验汇总表"""
        try:
            if self.business_manager and hasattr(self.business_manager, 'db_manager'):
                query = """
                    SELECT 
                        stratum_code,
                        COUNT(*) as sample_count,
                        AVG(natural_density) as avg_density,
                        AVG(water_content) as avg_water_content,
                        AVG(void_ratio) as avg_void_ratio,
                        AVG(liquid_limit) as avg_liquid_limit,
                        AVG(plastic_limit) as avg_plastic_limit
                    FROM soil_tests
                    GROUP BY stratum_code
                    ORDER BY stratum_code
                """
                
                results = self.business_manager.db_manager.execute_query(query)
                
                headers = ["地层代号", "样本数", "平均密度(g/cm³)", "平均含水量(%)", 
                          "平均孔隙比", "平均液限(%)", "平均塑限(%)"]
                data = [headers]
                
                for row in results:
                    data.append([str(round(x, 3)) if isinstance(x, (int, float)) else str(x) for x in row])
                
                return data
                
        except Exception as e:
            logger.error(f"生成土工试验汇总表失败: {str(e)}")
        
        return []
    
    def update_stats_table(self, data):
        """更新统计表格"""
        if not data:
            return
        
        headers = data[0]
        rows = data[1:]
        
        self.stats_table.setColumnCount(len(headers))
        self.stats_table.setRowCount(len(rows))
        self.stats_table.setHorizontalHeaderLabels(headers)
        
        for row_idx, row_data in enumerate(rows):
            for col_idx, value in enumerate(row_data):
                item = QTableWidgetItem(str(value))
                self.stats_table.setItem(row_idx, col_idx, item)
    
    def export_to_excel(self):
        """导出到Excel"""
        try:
            file_path, _ = QFileDialog.getSaveFileName(
                self, "导出Excel", "", "Excel Files (*.xlsx)"
            )
            
            if file_path:
                # 获取表格数据
                data = []
                headers = []
                
                # 获取表头
                for col in range(self.stats_table.columnCount()):
                    header_item = self.stats_table.horizontalHeaderItem(col)
                    headers.append(header_item.text() if header_item else f"Column{col}")
                
                data.append(headers)
                
                # 获取表格数据
                for row in range(self.stats_table.rowCount()):
                    row_data = []
                    for col in range(self.stats_table.columnCount()):
                        item = self.stats_table.item(row, col)
                        row_data.append(item.text() if item else "")
                    data.append(row_data)
                
                # 创建DataFrame并保存
                df = pd.DataFrame(data[1:], columns=data[0])
                df.to_excel(file_path, index=False)
                
                QMessageBox.information(self, "成功", f"数据已导出到: {file_path}")
                
        except Exception as e:
            logger.error(f"导出Excel失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"导出Excel失败: {str(e)}")
    
    def preview_statistics(self):
        """预览统计结果"""
        QMessageBox.information(self, "预览", "统计表格预览功能")
    
    def generate_chart(self):
        """生成图表"""
        chart_type = self.chart_type_combo.currentText()
        
        try:
            # 检查业务管理器是否可用
            if not self.business_manager:
                QMessageBox.warning(self, "警告", "数据库连接不可用，无法生成图表")
                return
            
            # 获取当前项目数据
            project_data = self.business_manager.get_current_project_data()
            if not project_data:
                QMessageBox.warning(self, "警告", "请先打开项目")
                return
            
            # 根据图表类型生成不同的图表
            if chart_type == "勘探点平面布置图":
                self.generate_plan_map(project_data)
            elif chart_type == "工程地质剖面图":
                self.generate_profile_map(project_data)
            elif chart_type == "钻孔柱状图":
                self.generate_columnar_map(project_data)
            else:
                # 其他图表类型的预览
                preview_text = f"{chart_type}预览\n\n"
                
                if chart_type == "勘探点平面布置图":
                    preview_text += "• 包含钻孔编号、坐标、高程标注\n"
                    preview_text += "• 比例尺: " + self.plan_scale.currentText() + "\n"
                    preview_text += "• 钻孔类型: 标注不同类型钻孔\n"
                    
                elif chart_type == "工程地质剖面图":
                    preview_text += "• 包含地层界线、透镜体标注\n"
                    preview_text += "• 水平比例尺: " + self.profile_scale_h.currentText() + "\n"
                    preview_text += "• 垂直比例尺: " + self.profile_scale_v.currentText() + "\n"
                    preview_text += "• 包含原位测试数据标注\n"
                    
                elif chart_type == "钻孔柱状图":
                    preview_text += "• 按A4竖向图幅输出\n"
                    preview_text += "• 比例尺: " + self.columnar_scale.currentText() + "\n"
                    preview_text += "• 包含取样位置和原位测试数据\n"
                    
                self.chart_preview_label.setText(preview_text)
                QMessageBox.information(self, "成功", f"{chart_type}生成完成")
                
        except Exception as e:
            logger.error(f"生成图表失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"生成图表失败: {str(e)}")
    
    def export_to_cad(self):
        """导出到CAD"""
        chart_type = self.chart_type_combo.currentText()
        
        try:
            file_path, _ = QFileDialog.getSaveFileName(
                self, f"导出{chart_type}", "", "CAD Files (*.dwg)"
            )
            
            if file_path:
                # 这里应该实现实际的CAD导出逻辑
                # 目前只是演示
                QMessageBox.information(self, "提示", f"{chart_type}导出功能开发中")
                
        except Exception as e:
            logger.error(f"导出CAD失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"导出CAD失败: {str(e)}")
    
    def generate_plan_map(self, project_data):
        """生成勘探点平面布置图"""
        try:
            # 获取钻孔数据 - 通过数据库管理器获取
            if not self.business_manager or not self.business_manager.db_manager:
                QMessageBox.warning(self, "警告", "业务管理器不可用，无法生成平面布置图")
                return
            
            drilling_data = self.business_manager.db_manager.get_all_drilling_data()
            if not drilling_data:
                QMessageBox.warning(self, "警告", "没有钻孔数据，无法生成平面布置图")
                return
            
            # 调用CAD生成器
            from src.utils.cad_generator import CADGenerator
            cad_generator = CADGenerator(self.business_manager)
            
            # 生成平面布置图
            scale = self.plan_scale.currentText()
            plan_map = cad_generator.generate_drilling_plan_map(
                drilling_data, 
                scale=scale,
                include_coordinates=True,
                include_elevation=True
            )
            
            # 显示预览
            preview_text = f"勘探点平面布置图预览\n\n"
            preview_text += f"• 包含钻孔数量: {len(drilling_data)}\n"
            preview_text += f"• 比例尺: {scale}\n"
            preview_text += f"• 图幅尺寸: {plan_map.get('width', 0):.1f} x {plan_map.get('height', 0):.1f}\n"
            preview_text += f"• 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            
            self.chart_preview_label.setText(preview_text)
            QMessageBox.information(self, "成功", "勘探点平面布置图生成完成")
            
        except Exception as e:
            logger.error(f"生成平面布置图失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"生成平面布置图失败: {str(e)}")
    
    def generate_profile_map(self, project_data):
        """生成工程地质剖面图"""
        try:
            # 获取剖面数据
            if not self.business_manager or not self.business_manager.db_manager:
                QMessageBox.warning(self, "警告", "业务管理器不可用，无法生成剖面图")
                return
            
            # 从数据库获取剖面线数据
            profiles = self.business_manager.db_manager.execute_query(
                "SELECT * FROM profiles WHERE project_id = ?", 
                (self.business_manager.get_current_project_id(),)
            )
            
            if not profiles:
                QMessageBox.warning(self, "警告", "没有找到剖面线数据")
                return
            
            # 选择第一个剖面线
            profile = profiles[0]
            profile_id = profile.get('id')
            profile_code = profile.get('profile_code', '剖面线1')
            
            # 获取剖面关联的钻孔数据
            drill_points = self.business_manager.db_manager.execute_query(
                "SELECT dp.* FROM drilling_points dp \
                 JOIN profile_drilling_points pdp ON dp.id = pdp.drilling_point_id \
                 WHERE pdp.profile_id = ?", 
                (profile_id,)
            )
            
            if not drill_points:
                QMessageBox.warning(self, "警告", "该剖面线没有关联的钻孔数据")
                return
            
            # 准备剖面数据
            points_list = []
            drilling_points_detail = []
            
            for point in drill_points:
                x = point.get('x_coordinate', 0.0)
                y = point.get('y_coordinate', 0.0)
                elevation = point.get('elevation', 0.0)
                final_depth = point.get('final_depth', 0.0)
                points_list.append({'x': x, 'y': y})
                drilling_points_detail.append({
                    'point_code': point.get('point_code', ''),
                    'x': x,
                    'y': y,
                    'elevation': elevation,
                    'final_depth': final_depth
                })
            
            # 获取地层数据
            strata_data = []
            for point in drill_points:
                drill_id = point.get('id')
                # 获取该钻孔的地层数据
                drill_strata = self.business_manager.db_manager.execute_query(
                    "SELECT * FROM strata WHERE drilling_id = ? ORDER BY top_elevation DESC", 
                    (drill_id,)
                )
                # 将地层数据添加到剖面数据中
                for stratum in drill_strata:
                    stratum['drilling_id'] = drill_id
                    strata_data.append(stratum)
            
            # 构建CAD剖面数据
            cad_profile_data = {
                'profile_line': {
                    'profile_code': profile_code,
                    'points': points_list,
                    'drilling_points': drilling_points_detail
                },
                'strata_data': strata_data,
                'test_data': []
            }
            
            # 调用CAD生成器
            from src.utils.cad_generator import CADGenerator
            cad_generator = CADGenerator(self.business_manager)
            
            # 生成剖面图
            horizontal_scale = self.profile_scale_h.currentText()
            vertical_scale = self.profile_scale_v.currentText()
            
            cad_result = cad_generator.generate_geological_profile(
                cad_profile_data, 
                horizontal_scale, 
                vertical_scale
            )
            
            if not cad_result or not cad_result.get('cad_commands'):
                QMessageBox.warning(self, "警告", "生成剖面图失败")
                return
            
            # 保存为DXF文件
            from PyQt5.QtWidgets import QFileDialog
            file_path, _ = QFileDialog.getSaveFileName(
                self, "保存剖面图", f"{profile_code}.dxf", "DXF Files (*.dxf);;All Files (*.*)"
            )
            
            if file_path:
                if cad_generator.export_to_dxf(cad_result, file_path):
                    QMessageBox.information(self, "成功", f"剖面图已保存到: {file_path}")
                    # 显示预览
                    preview_text = f"工程地质剖面图预览\n\n"
                    preview_text += f"• 剖面编号: {profile_code}\n"
                    preview_text += f"• 关联钻孔数量: {len(drill_points)}\n"
                    preview_text += f"• 水平比例尺: {horizontal_scale}\n"
                    preview_text += f"• 垂直比例尺: {vertical_scale}\n"
                    preview_text += f"• 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                    preview_text += f"• 保存路径: {file_path}\n"
                    self.chart_preview_label.setText(preview_text)
                else:
                    QMessageBox.warning(self, "警告", "保存剖面图失败")
            
        except Exception as e:
            logger.error(f"生成剖面图失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"生成剖面图失败: {str(e)}")
    
    def generate_columnar_map(self, project_data):
        """生成钻孔柱状图"""
        try:
            # 获取钻孔数据 - 通过数据库管理器获取
            if not self.business_manager or not self.business_manager.db_manager:
                QMessageBox.warning(self, "警告", "业务管理器不可用，无法生成柱状图")
                return
            
            # 获取所有钻孔数据
            drilling_data = self.business_manager.db_manager.get_all_drilling_data()
            if not drilling_data:
                QMessageBox.warning(self, "警告", "没有钻孔数据，无法生成柱状图")
                return
            
            # 调用CAD生成器
            from src.utils.cad_generator import CADGenerator
            cad_generator = CADGenerator(self.business_manager)
            
            # 生成柱状图
            scale = self.columnar_scale.currentText()
            page_size = "A4竖向"
            
            # 为每个钻孔生成柱状图
            for drill in drilling_data:
                drill_id = drill.get('id')
                point_code = drill.get('point_code', '')
                
                # 获取该钻孔的地层数据
                strata_data = self.business_manager.db_manager.execute_query(
                    "SELECT * FROM strata WHERE drilling_id = ? ORDER BY top_elevation DESC", 
                    (drill_id,)
                )
                
                if not strata_data:
                    logger.warning(f"钻孔 {point_code} 没有地层数据")
                    continue
                
                # 准备柱状图数据
                borehole_data = {
                    'borehole_info': {
                        'project_name': project_data.get('project_name', '示例项目'),
                        'project_code': project_data.get('project_code', 'JHGE02025YT-074'),
                        'borehole_code': point_code,
                        'elevation': drill.get('elevation', 0.0),
                        'diameter': drill.get('diameter', 127.0),
                        'x': drill.get('x_coordinate', 0.0),
                        'y': drill.get('y_coordinate', 0.0)
                    },
                    'strata_data': strata_data,
                    'sample_data': [],
                    'test_data': []
                }
                
                # 生成柱状图
                cad_result = cad_generator.generate_borehole_columnar(
                    borehole_data, 
                    scale, 
                    page_size
                )
                
                if not cad_result or not cad_result.get('cad_commands'):
                    logger.warning(f"生成钻孔 {point_code} 柱状图失败")
                    continue
                
                # 保存为DXF文件
                from PyQt5.QtWidgets import QFileDialog
                file_path, _ = QFileDialog.getSaveFileName(
                    self, f"保存钻孔 {point_code} 柱状图", f"{point_code}_柱状图.dxf", "DXF Files (*.dxf);;All Files (*.*)"
                )
                
                if file_path:
                    if cad_generator.export_to_dxf(cad_result, file_path):
                        QMessageBox.information(self, "成功", f"钻孔 {point_code} 柱状图已保存到: {file_path}")
                    else:
                        QMessageBox.warning(self, "警告", f"保存钻孔 {point_code} 柱状图失败")
            
            # 显示预览
            preview_text = f"钻孔柱状图预览\n\n"
            preview_text += f"• 钻孔数量: {len(drilling_data)}\n"
            preview_text += f"• 比例尺: {scale}\n"
            preview_text += f"• 图幅尺寸: {page_size}\n"
            preview_text += f"• 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            
            self.chart_preview_label.setText(preview_text)
            QMessageBox.information(self, "成功", "所有钻孔柱状图生成完成")
            
        except Exception as e:
            logger.error(f"生成柱状图失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"生成柱状图失败: {str(e)}")
    
    def preview_chart(self):
        """预览图表"""
        QMessageBox.information(self, "预览", "图表预览功能")
    
    def generate_report(self):
        """生成报告"""
        try:
            template = self.template_combo.currentText()
            
            # 生成报告内容
            report_content = self.generate_report_content(template)
            
            # 更新预览
            self.report_preview.setPlainText(report_content)
            
            QMessageBox.information(self, "成功", f"{template}生成完成")
            
        except Exception as e:
            logger.error(f"生成报告失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"生成报告失败: {str(e)}")
    
    def generate_report_content(self, template):
        """生成报告内容"""
        content = f"""{template}

工程概况
========

1. 项目基本信息
   • 项目名称: [项目名称]
   • 项目地点: [项目地点]
   • 勘察单位: [勘察单位]
   • 勘察时间: [勘察时间]

2. 勘察工作概况
   • 勘察目的: [勘察目的]
   • 勘察方法: [勘察方法]
   • 完成工作量: [工作量统计]

场地工程地质条件
================

1. 地形地貌
   • 地形特征: [地形描述]
   • 地貌类型: [地貌类型]

2. 地层岩性
   • 地层分布: [地层分布描述]
   • 岩性特征: [岩性描述]

3. 水文地质条件
   • 地下水类型: [地下水类型]
   • 水位埋深: [水位数据]

地基稳定性评价
==============

1. 地基承载力评价
   • 各土层承载力: [承载力数据]
   • 建议值: [建议承载力]

2. 变形特性评价
   • 沉降计算: [沉降数据]
   • 变形控制: [变形建议]

基础方案建议
============

1. 基础类型建议
   • 推荐基础形式: [基础形式]
   • 基础埋深: [埋深建议]

2. 施工注意事项
   • 基坑支护: [支护建议]
   • 降水措施: [降水建议]

结论与建议
==========

1. 主要结论
   • 工程地质条件评价: [条件评价]
   • 适宜性评价: [适宜性结论]

2. 建议措施
   • 设计建议: [设计建议]
   • 施工建议: [施工建议]

报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
        
        return content
    
    def export_to_word(self):
        """导出到Word"""
        try:
            file_path, _ = QFileDialog.getSaveFileName(
                self, "导出Word报告", "", "Word Files (*.docx)"
            )
            
            if file_path:
                # 这里应该实现实际的Word导出逻辑
                # 目前只是演示
                QMessageBox.information(self, "提示", "Word导出功能开发中")
                
        except Exception as e:
            logger.error(f"导出Word失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"导出Word失败: {str(e)}")
    
    def preview_report(self):
        """预览报告"""
        QMessageBox.information(self, "预览", "报告预览功能")


if __name__ == "__main__":
    # 测试代码
    import sys
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    
    # 创建测试窗口
    window = ReportOutputModule()
    window.show()
    
    sys.exit(app.exec_())