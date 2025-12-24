#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
地层数据管理模块
实现标准地层库管理、勘探点地层数据录入等功能
"""

import sys
import os
import sqlite3
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QTableWidget, QTableWidgetItem,
    QPushButton, QLabel, QLineEdit, QComboBox, QDoubleSpinBox, QTextEdit, QDateEdit,
    QGroupBox, QFormLayout, QMessageBox, QHeaderView, QSplitter, QCheckBox,
    QDialog, QDialogButtonBox, QProgressBar, QListWidget, QListWidgetItem,
    QMenu, QAction
)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QFont, QColor, QBrush

# 配置日志
import logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('strata_management')


class StrataManagementModule(QWidget):
    """地层数据管理模块"""
    
    def __init__(self, business_manager=None, parent=None):
        """
        初始化地层数据管理模块
        
        Args:
            business_manager: 业务管理器实例
            parent: 父控件
        """
        super().__init__(parent)
        self.business_manager = business_manager
        # 从business_manager获取当前项目ID
        self.current_project_id = self.business_manager.get_current_project_id() if self.business_manager else None
        self.init_ui()
    
    def init_ui(self):
        """初始化用户界面"""
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 创建选项卡
        self.tab_widget = QTabWidget()
        
        # 标准地层库管理选项卡
        self.standard_strata_tab = self.create_standard_strata_tab()
        self.tab_widget.addTab(self.standard_strata_tab, "标准地层库")
        
        # 勘探点地层数据选项卡
        self.drilling_strata_tab = self.create_drilling_strata_tab()
        self.tab_widget.addTab(self.drilling_strata_tab, "勘探点地层数据")
        
        # 剖面图数据管理选项卡
        self.profile_data_tab = self.create_profile_data_tab()
        self.tab_widget.addTab(self.profile_data_tab, "剖面图数据")
        
        # 岩芯采取率选项卡
        self.core_recovery_tab = self.create_core_recovery_tab()
        self.tab_widget.addTab(self.core_recovery_tab, "岩芯采取率")
        
        # 取样数据选项卡
        self.sample_data_tab = self.create_sample_data_tab()
        self.tab_widget.addTab(self.sample_data_tab, "取样数据")
        
        # 添加到主布局
        main_layout.addWidget(self.tab_widget)
        
        # 连接选项卡切换信号，实现窗口激活时加载数据
        self.tab_widget.currentChanged.connect(self.on_tab_changed)
        
    def load_layer_classification_data(self):
        """
        加载地层分类数据，用于下拉框和自动填充
        """
        try:
            if self.business_manager and hasattr(self.business_manager, 'db_manager'):
                query = "SELECT layer_name, layer_type FROM layer_classification"
                self.layer_classification_data = self.business_manager.db_manager.execute_query(query)
                print(f"[DEBUG] 加载了 {len(self.layer_classification_data)} 条地层分类数据")
                logger.info(f"加载了 {len(self.layer_classification_data)} 条地层分类数据")
        except Exception as e:
            print(f"[DEBUG] 加载地层分类数据失败: {str(e)}")
            logger.error(f"加载地层分类数据失败: {str(e)}")
    
    def on_cell_clicked_or_double_clicked(self, row, column):
        """
        处理单元格点击和双击事件，为指定列创建下拉框编辑器
        当地层名称、地层成因、地层时代、颜色、密实度、湿度、状态、风化程度列被点击时，显示下拉选择框
        """
        # 只处理指定列，添加颜色列（第7列）
        if column not in [2, 5, 6, 7, 8, 9, 10, 11]:
            return
        
        # 确保单元格被选中
        self.drilling_strata_table.setCurrentCell(row, column)
        
        # 移除当前单元格的编辑器（如果有）
        if self.drilling_strata_table.cellWidget(row, column):
            self.drilling_strata_table.removeCellWidget(row, column)
        
        from PyQt5.QtWidgets import QComboBox
        combo_box = QComboBox()
        # 设置下拉框为可编辑模式，允许用户选择或直接输入
        combo_box.setEditable(True)
        
        # 地层成因选项映射（显示文本: 存储值）
        genesis_options = {
            "人工填土 (ml)": "ml",
            "植物层 (pd)": "pd",
            "冲积层 (al)": "al",
            "冲洪积 (ap+pl)": "ap+pl",
            "洪积层 (pl)": "pl",
            "坡积层 (dl)": "dl",
            "残积层 (el)": "el",
            "风积层 (eol)": "eol",
            "湖积层 (l)": "l",
            "海相沉积层 (m)": "m",
            "冰积层 (gl)": "gl",
            "火山堆积层 (b)": "b",
            "化学堆积物 (ch)": "ch",
            "生物堆积物 (o)": "o",
            "成因不明沉积 (pr)": "pr"
        }
        
        # 地层时代选项
        epoch_options = ["Q41", "Q42", "Q4", "Q32", "Q3", "Q2", "Q1", "N2", "N1", "E3", "E2", "E1", "M"]
        
        # 根据不同列设置不同的下拉选项
        if column == 2:  # 地层名称列
            # 添加地层名称选项
            layer_names = [item['layer_name'] for item in self.layer_classification_data]
            combo_box.addItems(layer_names)
            
            # 获取当前值并设置为默认选择
            current_value = ""
            current_item = self.drilling_strata_table.item(row, column)
            if current_item:
                current_value = current_item.text()
            if current_value in layer_names:
                combo_box.setCurrentText(current_value)
            
            # 连接下拉框选择变化信号
            combo_box.currentTextChanged.connect(lambda text, r=row, c=column: self.on_layer_name_changed(r, c, text))
        elif column == 5:  # 地层成因列
            # 添加地层成因选项（显示文本）
            combo_box.addItems(list(genesis_options.keys()))
            
            # 获取当前值并设置为默认选择
            current_value = ""
            current_item = self.drilling_strata_table.item(row, column)
            if current_item:
                current_value = current_item.text()
                # 查找对应的显示文本
                for display_text, stored_value in genesis_options.items():
                    if stored_value == current_value:
                        combo_box.setCurrentText(display_text)
                        break
            
            # 连接下拉框选择变化信号
            combo_box.currentTextChanged.connect(lambda text, r=row, c=column: self.on_genesis_type_changed(r, c, text, genesis_options))
        elif column == 6:  # 地层时代列
            # 添加地层时代选项
            combo_box.addItems(epoch_options)
            
            # 获取当前值并设置为默认选择
            current_value = ""
            current_item = self.drilling_strata_table.item(row, column)
            if current_item:
                current_value = current_item.text()
            if current_value in epoch_options:
                combo_box.setCurrentText(current_value)
            
            # 连接下拉框选择变化信号
            combo_box.currentTextChanged.connect(lambda text, r=row, c=column: self.on_stratum_epoch_changed(r, c, text))
        elif column == 8:  # 密实度列
            # 设置密实度选项
            density_options = ["松散", "稍密", "中密", "密实"]
            combo_box.addItems(density_options)
            
            # 获取当前值并设置为默认选择
            current_value = ""
            current_item = self.drilling_strata_table.item(row, column)
            if current_item:
                current_value = current_item.text()
            if current_value in density_options:
                combo_box.setCurrentText(current_value)
            
            # 连接下拉框选择变化信号
            combo_box.currentTextChanged.connect(lambda text, r=row, c=column: self.on_attribute_changed(r, c, text))
        elif column == 9:  # 湿度列
            # 设置湿度选项
            moisture_options = ["稍湿", "湿", "很湿"]
            combo_box.addItems(moisture_options)
            
            # 获取当前值并设置为默认选择
            current_value = ""
            current_item = self.drilling_strata_table.item(row, column)
            if current_item:
                current_value = current_item.text()
            if current_value in moisture_options:
                combo_box.setCurrentText(current_value)
            
            # 连接下拉框选择变化信号
            combo_box.currentTextChanged.connect(lambda text, r=row, c=column: self.on_attribute_changed(r, c, text))
        elif column == 10:  # 状态列
            # 设置状态选项
            state_options = ["硬塑", "可塑", "软塑", "流塑"]
            combo_box.addItems(state_options)
            
            # 获取当前值并设置为默认选择
            current_value = ""
            current_item = self.drilling_strata_table.item(row, column)
            if current_item:
                current_value = current_item.text()
            if current_value in state_options:
                combo_box.setCurrentText(current_value)
            
            # 连接下拉框选择变化信号
            combo_box.currentTextChanged.connect(lambda text, r=row, c=column: self.on_attribute_changed(r, c, text))
        elif column == 11:  # 风化程度列
            # 设置风化程度选项
            weathering_options = ["强风化", "中等风化", "微风化", "未风化"]
            combo_box.addItems(weathering_options)
            
            # 获取当前值并设置为默认选择
            current_value = ""
            current_item = self.drilling_strata_table.item(row, column)
            if current_item:
                current_value = current_item.text()
            if current_value in weathering_options:
                combo_box.setCurrentText(current_value)
            
            # 连接下拉框选择变化信号
            combo_box.currentTextChanged.connect(lambda text, r=row, c=column: self.on_attribute_changed(r, c, text))
        elif column == 7:  # 颜色列
            # 设置常用地层颜色选项
            color_options = ["灰色", "灰白色", "灰黄色", "黄色", "棕黄色", "褐色", "棕褐色", "红色", "紫红色", "绿色", "青灰色", "黑色", "杂色"]
            combo_box.addItems(color_options)
            
            # 获取当前值并设置为默认选择
            current_value = ""
            current_item = self.drilling_strata_table.item(row, column)
            if current_item:
                current_value = current_item.text()
            if current_value in color_options:
                combo_box.setCurrentText(current_value)
            else:
                # 如果当前值不在选项中，设置为当前值
                combo_box.setCurrentText(current_value)
            
            # 连接下拉框选择变化信号
            combo_box.currentTextChanged.connect(lambda text, r=row, c=column: self.on_attribute_changed(r, c, text))
        
        # 将下拉框添加到单元格
        self.drilling_strata_table.setCellWidget(row, column, combo_box)
        
        # 确保下拉框获得焦点，方便用户直接使用键盘选择
        combo_box.setFocus()
    
    def on_layer_name_changed(self, row, column, layer_name):
        """
        当地层名称下拉框选择变化时，自动填充地层分类
        """
        # 设置地层名称
        self.drilling_strata_table.setItem(row, column, QTableWidgetItem(layer_name))
        
        # 查找对应的地层分类
        layer_type = ""
        for item in self.layer_classification_data:
            if item['layer_name'] == layer_name:
                layer_type = item['layer_type']
                break
        
        # 设置地层分类
        self.drilling_strata_table.setItem(row, column + 1, QTableWidgetItem(layer_type))
        
        # 移除下拉框编辑器
        if self.drilling_strata_table.cellWidget(row, column):
            self.drilling_strata_table.removeCellWidget(row, column)
        
        # 触发层厚自动计算
        self.calculate_stratum_thickness(row)
    
    def on_genesis_type_changed(self, row, column, text, genesis_options):
        """
        当地层成因下拉框选择变化时，更新单元格内容
        """
        # 获取对应的存储值
        stored_value = genesis_options.get(text, text)
        # 设置单元格内容
        self.drilling_strata_table.setItem(row, column, QTableWidgetItem(stored_value))
        
        # 移除单元格编辑器
        if self.drilling_strata_table.cellWidget(row, column):
            self.drilling_strata_table.removeCellWidget(row, column)
    
    def on_stratum_epoch_changed(self, row, column, text):
        """
        当地层时代下拉框选择变化时，更新单元格内容
        """
        # 设置单元格内容
        self.drilling_strata_table.setItem(row, column, QTableWidgetItem(text))
        
        # 移除单元格编辑器
        if self.drilling_strata_table.cellWidget(row, column):
            self.drilling_strata_table.removeCellWidget(row, column)
    
    def on_attribute_changed(self, row, column, text):
        """
        当地层属性下拉框选择变化时，更新单元格内容
        """
        # 设置单元格内容
        self.drilling_strata_table.setItem(row, column, QTableWidgetItem(text))
        
        # 移除单元格编辑器
        if self.drilling_strata_table.cellWidget(row, column):
            self.drilling_strata_table.removeCellWidget(row, column)
    
    def calculate_stratum_thickness(self, row):
        """
        计算指定行的层厚
        层厚 = 当前层底深度 - 上一层层底深度
        对于第一层，层厚 = 当前层底深度（假设从地表开始）
        """
        try:
            # 获取当前行的层底深度
            current_item = self.drilling_strata_table.item(row, 4)
            if not current_item:
                return
            current_bottom_depth = float(current_item.text())
            
            if row == 0:
                # 第一层，层厚等于层底深度
                thickness = current_bottom_depth
            else:
                # 非第一层，层厚等于当前层底深度减去上一层层底深度
                prev_item = self.drilling_strata_table.item(row - 1, 4)
                if not prev_item:
                    return
                prev_bottom_depth = float(prev_item.text())
                thickness = current_bottom_depth - prev_bottom_depth
            
            print(f"[DEBUG] 行 {row} 层厚计算: 当前层底深度={current_bottom_depth}, 上一层层底深度={prev_bottom_depth if row > 0 else 0}, 层厚={thickness}")
            logger.info(f"行 {row} 层厚计算: 当前层底深度={current_bottom_depth}, 上一层层底深度={prev_bottom_depth if row > 0 else 0}, 层厚={thickness}")
            
            # 存储计算结果，用于后续保存
            # 这里可以将结果存储在一个字典中，或者在保存时重新计算
        except Exception as e:
            print(f"[DEBUG] 计算层厚失败: {str(e)}")
            logger.error(f"计算层厚失败: {str(e)}")
    
    def calculate_stratum_top_elevation(self, drilling_point_id, row):
        """
        计算指定行的层顶高程
        层顶高程 = 钻孔孔口高程 - 上一层层底深度
        对于第一层，层顶高程 = 钻孔孔口高程（假设从地表开始）
        """
        try:
            # 获取钻孔孔口高程
            elevation = 0.0
            query = "SELECT elevation FROM drilling_points WHERE id = ?"
            result = self.business_manager.db_manager.execute_query(query, (drilling_point_id,))
            if result:
                elevation = result[0]['elevation']
            
            # 获取当前行的层底深度
            current_item = self.drilling_strata_table.item(row, 4)
            if not current_item:
                return None
            current_bottom_depth = float(current_item.text())
            
            if row == 0:
                # 第一层，层顶高程等于钻孔孔口高程
                top_elevation = elevation
            else:
                # 非第一层，层顶高程 = 钻孔孔口高程 - 上一层层底深度
                prev_item = self.drilling_strata_table.item(row - 1, 4)
                if not prev_item:
                    return None
                prev_bottom_depth = float(prev_item.text())
                top_elevation = elevation - prev_bottom_depth
            
            print(f"[DEBUG] 行 {row} 层顶高程计算: 钻孔孔口高程={elevation}, 上一层层底深度={prev_bottom_depth if row > 0 else 0}, 层顶高程={top_elevation}")
            logger.info(f"行 {row} 层顶高程计算: 钻孔孔口高程={elevation}, 上一层层底深度={prev_bottom_depth if row > 0 else 0}, 层顶高程={top_elevation}")
            
            return top_elevation
        except Exception as e:
            print(f"[DEBUG] 计算层顶高程失败: {str(e)}")
            logger.error(f"计算层顶高程失败: {str(e)}")
            return None
    
    def save_drilling_strata(self, drilling_point_id):
        """
        保存勘探点地层数据，自动计算层厚和地层序号
        """
        try:
            # 获取所有行的数据
            rows = self.drilling_strata_table.rowCount()
            if rows == 0:
                return True
            
            # 删除该勘探点的所有地层数据
            delete_query = "DELETE FROM drilling_strata WHERE drilling_point_id = ?"
            self.business_manager.db_manager.execute_update(delete_query, (drilling_point_id,))
            
            # 获取钻孔孔口高程，用于计算层顶高程
            elevation = 0.0
            query = "SELECT elevation FROM drilling_points WHERE id = ?"
            result = self.business_manager.db_manager.execute_query(query, (drilling_point_id,))
            if result:
                elevation = result[0]['elevation']
            
            # 初始化地层序号字典，用于处理同名地层
            stratum_order_dict = {}
            
            # 逐个保存地层数据
            for row in range(rows):
                # 获取单元格数据
                layer_name = self.drilling_strata_table.item(row, 1).text()
                stratum_name = self.drilling_strata_table.item(row, 2).text()
                layer_type = self.drilling_strata_table.item(row, 3).text()
                bottom_depth = float(self.drilling_strata_table.item(row, 4).text())
                genesis_type = self.drilling_strata_table.item(row, 5).text()
                stratum_epoch = self.drilling_strata_table.item(row, 6).text()
                description = self.drilling_strata_table.item(row, 7).text()
                
                # 计算层厚
                if row == 0:
                    thickness = bottom_depth
                else:
                    prev_bottom_depth = float(self.drilling_strata_table.item(row - 1, 4).text())
                    thickness = bottom_depth - prev_bottom_depth
                
                # 计算层顶高程
                if row == 0:
                    top_depth = 0.0  # 第一层的层顶深度为0
                else:
                    top_depth = prev_bottom_depth
                
                # 计算地层序号：同名地层出现次数，从1开始
                key = f"{stratum_name}_{layer_name}"
                if key not in stratum_order_dict:
                    stratum_order_dict[key] = 1
                else:
                    stratum_order_dict[key] += 1
                stratum_order = stratum_order_dict[key]
                
                # 插入数据，包含stratum_order
                insert_query = """
                    INSERT INTO drilling_strata (
                        drilling_point_id, stratum_name, layer_name, layer_type, 
                        top_depth, bottom_depth, thickness, genesis_type, 
                        stratum_epoch, description, stratum_order
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """
                self.business_manager.db_manager.execute_update(insert_query, (
                    drilling_point_id, stratum_name, layer_name, layer_type, 
                    top_depth, bottom_depth, thickness, genesis_type, 
                    stratum_epoch, description, stratum_order
                ))
            
            print(f"[DEBUG] 成功保存了 {rows} 条地层数据")
            logger.info(f"成功保存了 {rows} 条地层数据")
            return True
        except Exception as e:
            print(f"[DEBUG] 保存地层数据失败: {str(e)}")
            logger.error(f"保存地层数据失败: {str(e)}")
            return False
    
    def create_core_recovery_tab(self):
        """创建岩芯采取率管理界面"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 操作按钮区域
        button_layout = QHBoxLayout()
        
        self.add_core_recovery_btn = QPushButton("添加岩芯采取率数据")
        self.add_core_recovery_btn.clicked.connect(self.add_core_recovery)
        
        self.save_core_recovery_btn = QPushButton("保存岩芯采取率数据")
        self.save_core_recovery_btn.clicked.connect(self.save_core_recovery)
        
        self.delete_core_recovery_btn = QPushButton("删除岩芯采取率数据")
        self.delete_core_recovery_btn.clicked.connect(self.delete_core_recovery)
        
        button_layout.addWidget(self.add_core_recovery_btn)
        button_layout.addWidget(self.save_core_recovery_btn)
        button_layout.addWidget(self.delete_core_recovery_btn)
        button_layout.addStretch()
        
        # 岩芯采取率数据表格
        self.core_recovery_table = QTableWidget()
        self.core_recovery_table.setColumnCount(6)
        self.core_recovery_table.setHorizontalHeaderLabels([
            "ID", "勘探点编号", "层序", "层底深度", "岩芯采取率(%)", "岩芯质量指标(RQD)(%)"
        ])
        
        self.core_recovery_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.core_recovery_table.setSelectionMode(QTableWidget.SingleSelection)
        self.core_recovery_table.setAlternatingRowColors(True)
        self.core_recovery_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.core_recovery_table.setColumnHidden(0, True)  # 隐藏ID列
        self.core_recovery_table.setColumnHidden(2, True)  # 隐藏层序字段
        
        # 连接单元格点击事件，为特定列创建下拉框编辑器
        self.core_recovery_table.cellClicked.connect(self.on_core_recovery_cell_clicked)
        self.core_recovery_table.cellDoubleClicked.connect(self.on_core_recovery_cell_clicked)
        
        # 加载数据
        self.load_core_recovery_data()
        
        # 添加右键快捷菜单
        self.setup_context_menu(self.core_recovery_table)
        
        layout.addLayout(button_layout)
        layout.addWidget(self.core_recovery_table)
        
        return tab
    
    def create_sample_data_tab(self):
        """创建取样数据管理界面"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 操作按钮区域
        button_layout = QHBoxLayout()
        
        self.add_sample_btn = QPushButton("添加取样数据")
        self.add_sample_btn.clicked.connect(self.add_sample)
        
        self.save_sample_btn = QPushButton("保存取样数据")
        self.save_sample_btn.clicked.connect(self.save_sample)
        
        self.delete_sample_btn = QPushButton("删除取样数据")
        self.delete_sample_btn.clicked.connect(self.delete_sample)
        
        button_layout.addWidget(self.add_sample_btn)
        button_layout.addWidget(self.save_sample_btn)
        button_layout.addWidget(self.delete_sample_btn)
        button_layout.addStretch()
        
        # 取样数据表格
        self.sample_data_table = QTableWidget()
        self.sample_data_table.setColumnCount(8)
        self.sample_data_table.setHorizontalHeaderLabels([
            "ID", "勘探点编号", "取样编号", "取样深度", "试样类型", "试样质量", "试验类型", "备注"
        ])
        
        self.sample_data_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.sample_data_table.setSelectionMode(QTableWidget.SingleSelection)
        self.sample_data_table.setAlternatingRowColors(True)
        self.sample_data_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.sample_data_table.setColumnHidden(0, True)  # 隐藏ID列
        self.sample_data_table.setColumnHidden(6, True)  # 隐藏试验类型字段
        
        # 连接单元格点击事件，为特定列创建下拉框编辑器
        self.sample_data_table.cellClicked.connect(self.on_sample_cell_clicked)
        self.sample_data_table.cellDoubleClicked.connect(self.on_sample_cell_clicked)
        
        # 加载数据
        self.load_sample_data()
        
        # 添加右键快捷菜单
        self.setup_context_menu(self.sample_data_table)
        
        layout.addLayout(button_layout)
        layout.addWidget(self.sample_data_table)
        
        return tab
    
    def load_core_recovery_data(self):
        """加载岩芯采取率数据"""
        # 这里实现岩芯采取率数据的加载逻辑
        # 目前只是初始化表格
        self.core_recovery_table.setRowCount(0)
    
    def load_sample_data(self):
        """加载取样数据"""
        # 这里实现取样数据的加载逻辑
        # 目前只是初始化表格
        self.sample_data_table.setRowCount(0)
    
    def add_core_recovery(self):
        """添加岩芯采取率数据"""
        # 添加一行空白数据
        row = self.core_recovery_table.rowCount()
        self.core_recovery_table.insertRow(row)
        for col in range(1, self.core_recovery_table.columnCount()):
            self.core_recovery_table.setItem(row, col, QTableWidgetItem(""))
    
    def save_core_recovery(self):
        """保存岩芯采取率数据"""
        # 这里实现岩芯采取率数据的保存逻辑
        QMessageBox.information(self, "提示", "岩芯采取率数据保存功能将在后续实现")
    
    def delete_core_recovery(self):
        """删除岩芯采取率数据"""
        current_row = self.core_recovery_table.currentRow()
        if current_row >= 0:
            self.core_recovery_table.removeRow(current_row)
    
    def add_sample(self):
        """添加取样数据"""
        # 添加一行空白数据
        row = self.sample_data_table.rowCount()
        self.sample_data_table.insertRow(row)
        for col in range(1, self.sample_data_table.columnCount()):
            self.sample_data_table.setItem(row, col, QTableWidgetItem(""))
    
    def save_sample(self):
        """保存取样数据"""
        # 这里实现取样数据的保存逻辑
        QMessageBox.information(self, "提示", "取样数据保存功能将在后续实现")
    
    def get_current_project_drillings(self):
        """获取当前项目的所有钻孔列表"""
        """
        获取当前项目的所有钻孔列表
        """
        try:
            # 初始化结果列表
            drillings = []
            
            # 确保business_manager存在
            if self.business_manager:
                # 尝试多种方式获取钻孔数据
                results = []
                
                # 方式1: 使用db_manager.execute_query
                if hasattr(self.business_manager, 'db_manager') and hasattr(self.business_manager.db_manager, 'execute_query'):
                    if self.current_project_id:
                        query = "SELECT id, point_code FROM drilling_points WHERE project_id = ? ORDER BY point_code"
                        results = self.business_manager.db_manager.execute_query(query, (self.current_project_id,))
                    else:
                        query = "SELECT id, point_code FROM drilling_points ORDER BY point_code"
                        results = self.business_manager.db_manager.execute_query(query)
                
                # 方式2: 尝试直接使用business_manager的execute_query
                elif hasattr(self.business_manager, 'execute_query'):
                    if self.current_project_id:
                        query = "SELECT id, point_code FROM drilling_points WHERE project_id = ? ORDER BY point_code"
                        results = self.business_manager.execute_query(query, (self.current_project_id,))
                    else:
                        query = "SELECT id, point_code FROM drilling_points ORDER BY point_code"
                        results = self.business_manager.execute_query(query)
                
                # 提取钻孔编号
                if results:
                    for result in results:
                        if isinstance(result, dict):
                            drillings.append(result.get('point_code', ''))
                        elif isinstance(result, (list, tuple)):
                            drillings.append(result[1])
            
            return drillings
        except Exception as e:
            logger.error(f"获取钻孔列表失败: {str(e)}")
            return []
    
    def on_core_recovery_cell_clicked(self, row, column):
        """
        处理岩芯采取率表格的单元格点击事件，为特定列创建下拉框编辑器
        """
        # 只处理勘探点编号列（第1列）
        if column != 1:
            return
        
        # 确保单元格被选中
        self.core_recovery_table.setCurrentCell(row, column)
        
        # 移除当前单元格的编辑器（如果有）
        if self.core_recovery_table.cellWidget(row, column):
            self.core_recovery_table.removeCellWidget(row, column)
        
        # 创建下拉框
        combo_box = QComboBox()
        combo_box.setEditable(True)
        
        # 获取当前项目的所有钻孔列表
        drillings = self.get_current_project_drillings()
        combo_box.addItems(drillings)
        
        # 获取当前值并设置为默认选择
        current_value = ""
        current_item = self.core_recovery_table.item(row, column)
        if current_item:
            current_value = current_item.text()
        if current_value in drillings:
            combo_box.setCurrentText(current_value)
        
        # 连接下拉框选择变化信号
        combo_box.currentTextChanged.connect(lambda text, r=row, c=column: self.on_core_recovery_drilling_changed(r, c, text))
        
        # 将下拉框添加到单元格
        self.core_recovery_table.setCellWidget(row, column, combo_box)
        
        # 确保下拉框获得焦点
        combo_box.setFocus()
    
    def on_core_recovery_drilling_changed(self, row, column, text):
        """
        当岩芯采取率表格的勘探点编号下拉框选择变化时，更新单元格内容
        """
        # 设置单元格内容
        self.core_recovery_table.setItem(row, column, QTableWidgetItem(text))
        
        # 移除单元格编辑器
        if self.core_recovery_table.cellWidget(row, column):
            self.core_recovery_table.removeCellWidget(row, column)
    
    def on_sample_cell_clicked(self, row, column):
        """
        处理取样数据表格的单元格点击事件，为特定列创建下拉框编辑器
        """
        # 只处理特定列：勘探点编号（1）、试样类型（4）、试样质量（5）
        if column not in [1, 4, 5]:
            return
        
        # 确保单元格被选中
        self.sample_data_table.setCurrentCell(row, column)
        
        # 移除当前单元格的编辑器（如果有）
        if self.sample_data_table.cellWidget(row, column):
            self.sample_data_table.removeCellWidget(row, column)
        
        # 创建下拉框
        combo_box = QComboBox()
        combo_box.setEditable(True)
        
        # 根据不同列设置不同的下拉选项
        if column == 1:  # 勘探点编号列
            # 获取当前项目的所有钻孔列表
            drillings = self.get_current_project_drillings()
            combo_box.addItems(drillings)
            
            # 获取当前值并设置为默认选择
            current_value = ""
            current_item = self.sample_data_table.item(row, column)
            if current_item:
                current_value = current_item.text()
            if current_value in drillings:
                combo_box.setCurrentText(current_value)
            
            # 连接下拉框选择变化信号
            combo_box.currentTextChanged.connect(lambda text, r=row, c=column: self.on_sample_drilling_changed(r, c, text))
        elif column == 4:  # 试样类型列
            # 设置试样类型选项
            sample_type_options = ["扰动样", "原状样", "岩样"]
            combo_box.addItems(sample_type_options)
            
            # 获取当前值并设置为默认选择
            current_value = ""
            current_item = self.sample_data_table.item(row, column)
            if current_item:
                current_value = current_item.text()
            if current_value in sample_type_options:
                combo_box.setCurrentText(current_value)
            
            # 连接下拉框选择变化信号
            combo_box.currentTextChanged.connect(lambda text, r=row, c=column: self.on_sample_attribute_changed(r, c, text))
        elif column == 5:  # 试样质量列
            # 设置试样质量选项
            sample_quality_options = ["完好", "较完好", "破碎"]
            combo_box.addItems(sample_quality_options)
            
            # 获取当前值并设置为默认选择
            current_value = ""
            current_item = self.sample_data_table.item(row, column)
            if current_item:
                current_value = current_item.text()
            if current_value in sample_quality_options:
                combo_box.setCurrentText(current_value)
            
            # 连接下拉框选择变化信号
            combo_box.currentTextChanged.connect(lambda text, r=row, c=column: self.on_sample_attribute_changed(r, c, text))
        
        # 将下拉框添加到单元格
        self.sample_data_table.setCellWidget(row, column, combo_box)
        
        # 确保下拉框获得焦点
        combo_box.setFocus()
    
    def on_sample_drilling_changed(self, row, column, text):
        """
        当取样数据表格的勘探点编号下拉框选择变化时，更新单元格内容
        """
        # 设置单元格内容
        self.sample_data_table.setItem(row, column, QTableWidgetItem(text))
        
        # 移除单元格编辑器
        if self.sample_data_table.cellWidget(row, column):
            self.sample_data_table.removeCellWidget(row, column)
    
    def on_sample_attribute_changed(self, row, column, text):
        """
        当取样数据表格的试样类型或质量下拉框选择变化时，更新单元格内容
        """
        # 设置单元格内容
        self.sample_data_table.setItem(row, column, QTableWidgetItem(text))
        
        # 移除单元格编辑器
        if self.sample_data_table.cellWidget(row, column):
            self.sample_data_table.removeCellWidget(row, column)
    
    def delete_sample(self):
        """删除取样数据"""
        current_row = self.sample_data_table.currentRow()
        if current_row >= 0:
            self.sample_data_table.removeRow(current_row)
    
    def setup_context_menu(self, table_widget):
        """
        为表格组件设置右键快捷菜单
        
        Args:
            table_widget: 要设置右键菜单的表格组件
        """
        # 启用右键菜单
        table_widget.setContextMenuPolicy(Qt.CustomContextMenu)
        # 连接右键菜单信号
        table_widget.customContextMenuRequested.connect(lambda pos, tw=table_widget: self.show_context_menu(tw, pos))
    
    def show_context_menu(self, table_widget, pos):
        """
        显示右键快捷菜单
        
        Args:
            table_widget: 表格组件
            pos: 右键菜单的位置
        """
        # 创建右键菜单
        context_menu = QMenu(table_widget)
        
        # 添加复制菜单项
        copy_action = QAction("复制", table_widget)
        copy_action.triggered.connect(lambda: self.copy_table_data(table_widget))
        context_menu.addAction(copy_action)
        
        # 添加粘贴菜单项
        paste_action = QAction("粘贴", table_widget)
        paste_action.triggered.connect(lambda: self.paste_table_data(table_widget))
        context_menu.addAction(paste_action)
        
        # 添加分隔线
        context_menu.addSeparator()
        
        # 添加保存菜单项
        save_action = QAction("保存数据", table_widget)
        save_action.triggered.connect(lambda: self.save_table_data(table_widget))
        context_menu.addAction(save_action)
        
        # 显示菜单
        context_menu.exec_(table_widget.mapToGlobal(pos))
    
    def copy_table_data(self, table_widget):
        """
        复制选中的表格数据到剪贴板
        
        Args:
            table_widget: 表格组件
        """
        try:
            # 获取选中的区域
            selected_ranges = table_widget.selectedRanges()
            if not selected_ranges:
                return
            
            # 提取选中的数据
            copy_text = ""
            first_range = selected_ranges[0]
            top_row = first_range.topRow()
            bottom_row = first_range.bottomRow()
            left_col = first_range.leftColumn()
            right_col = first_range.rightColumn()
            
            # 构建复制文本（制表符分隔列，换行符分隔行）
            for row in range(top_row, bottom_row + 1):
                for col in range(left_col, right_col + 1):
                    item = table_widget.item(row, col)
                    if item:
                        copy_text += item.text()
                    if col < right_col:
                        copy_text += "\t"  # 列之间用制表符分隔
                copy_text += "\n"  # 行之间用换行符分隔
            
            # 复制到剪贴板
            from PyQt5.QtWidgets import QApplication
            QApplication.clipboard().setText(copy_text)
        except Exception as e:
            logger.error(f"复制表格数据失败: {str(e)}")
    
    def paste_table_data(self, table_widget):
        """
        从剪贴板粘贴数据到表格
        
        Args:
            table_widget: 表格组件
        """
        try:
            from PyQt5.QtWidgets import QApplication
            # 从剪贴板获取文本
            paste_text = QApplication.clipboard().text()
            if not paste_text:
                return
            
            # 将文本按行和列拆分
            rows = paste_text.strip().split("\n")
            
            # 获取当前选中的起始位置
            selected_ranges = table_widget.selectedRanges()
            start_row = 0
            start_col = 0
            if selected_ranges:
                start_row = selected_ranges[0].topRow()
                start_col = selected_ranges[0].leftColumn()
            
            # 粘贴数据到表格
            for row_idx, row_text in enumerate(rows):
                cols = row_text.split("\t")
                for col_idx, cell_text in enumerate(cols):
                    # 计算目标单元格位置
                    target_row = start_row + row_idx
                    target_col = start_col + col_idx
                    
                    # 确保目标位置在表格范围内
                    if target_row < table_widget.rowCount() and target_col < table_widget.columnCount():
                        # 更新单元格内容
                        table_widget.setItem(target_row, target_col, QTableWidgetItem(cell_text))
        except Exception as e:
            logger.error(f"粘贴表格数据失败: {str(e)}")
    
    def save_table_data(self, table_widget):
        """
        保存表格数据
        
        Args:
            table_widget: 表格组件
        """
        try:
            # 根据表格组件类型调用不同的保存方法
            if table_widget == self.drilling_strata_table:
                # 获取当前选中的勘探点ID
                current_item = self.drilling_points_list.currentItem()
                if current_item:
                    drilling_point_id = current_item.data(Qt.UserRole)
                    if self.save_strata_direct(drilling_point_id):
                        QMessageBox.information(self, "成功", "地层数据保存成功")
                    else:
                        QMessageBox.warning(self, "失败", "地层数据保存失败")
                else:
                    QMessageBox.warning(self, "警告", "请先选择一个勘探点")
            elif table_widget == self.core_recovery_table:
                # 岩芯采取率数据保存
                self.save_core_recovery()
            elif table_widget == self.sample_data_table:
                # 取样数据保存
                self.save_sample()
        except Exception as e:
            logger.error(f"保存表格数据失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"保存数据失败: {str(e)}")
    
    def add_sample(self):
        """添加取样数据，实现取样编号自动增加和取样深度自动计算"""
        # 添加一行空白数据
        row = self.sample_data_table.rowCount()
        self.sample_data_table.insertRow(row)
        
        # 初始化单元格数据
        for col in range(1, self.sample_data_table.columnCount()):
            self.sample_data_table.setItem(row, col, QTableWidgetItem(""))
        
        # 自动计算取样编号
        if row > 0:
            # 获取上一行的取样编号
            prev_item = self.sample_data_table.item(row - 1, 2)
            if prev_item:
                prev_sample_num = prev_item.text()
                # 尝试从取样编号中提取数字部分
                try:
                    # 假设取样编号格式为 "S001" 或纯数字
                    # 提取数字部分
                    num_part = ''.join(filter(str.isdigit, prev_sample_num))
                    if num_part:
                        # 转换为数字并加1
                        next_num = int(num_part) + 1
                        # 格式化新的取样编号
                        next_sample_num = f"S{next_num:03d}"
                        self.sample_data_table.setItem(row, 2, QTableWidgetItem(next_sample_num))
                except Exception:
                    # 如果提取失败，默认从1开始
                    self.sample_data_table.setItem(row, 2, QTableWidgetItem("S001"))
        else:
            # 第一行，从S001开始
            self.sample_data_table.setItem(row, 2, QTableWidgetItem("S001"))
        
        # 自动计算取样深度：比上一个深度+1米
        if row > 0:
            # 获取上一行的取样深度
            prev_item = self.sample_data_table.item(row - 1, 3)
            if prev_item:
                prev_depth = prev_item.text()
                try:
                    # 转换为数字并加1
                    next_depth = float(prev_depth) + 1.0
                    # 格式化新的取样深度
                    self.sample_data_table.setItem(row, 3, QTableWidgetItem(f"{next_depth:.1f}"))
                except Exception:
                    # 如果转换失败，默认从0开始
                    self.sample_data_table.setItem(row, 3, QTableWidgetItem("0.0"))
        else:
            # 第一行，默认0.0米
            self.sample_data_table.setItem(row, 3, QTableWidgetItem("0.0"))
    
    def on_tab_changed(self, index):
        """
        选项卡切换事件处理
        """
        # 根据选项卡索引加载对应的数据
        if index == 0:  # 标准地层库
            self.load_standard_strata()
        elif index == 1:  # 勘探点地层数据
            self.load_drilling_points()
        elif index == 2:  # 剖面图数据
            self.load_profile_lines()
        elif index == 3:  # 岩芯采取率
            self.load_core_recovery_data()
        elif index == 4:  # 取样数据
            self.load_sample_data()
        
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
    
    def create_standard_strata_tab(self):
        """创建标准地层库管理界面"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 操作按钮区域
        button_layout = QHBoxLayout()
        
        self.add_stratum_btn = QPushButton("添加地层")
        self.add_stratum_btn.setStyleSheet("QPushButton { background-color: #4CAF50; color: white; padding: 8px; }")
        self.add_stratum_btn.clicked.connect(self.add_standard_stratum)
        
        self.edit_stratum_btn = QPushButton("编辑地层")
        self.edit_stratum_btn.setStyleSheet("QPushButton { background-color: #2196F3; color: white; padding: 8px; }")
        self.edit_stratum_btn.clicked.connect(self.edit_standard_stratum)
        
        self.delete_stratum_btn = QPushButton("删除地层")
        self.delete_stratum_btn.setStyleSheet("QPushButton { background-color: #F44336; color: white; padding: 8px; }")
        self.delete_stratum_btn.clicked.connect(self.delete_standard_stratum)
        
        self.refresh_btn = QPushButton("刷新")
        self.refresh_btn.setStyleSheet("QPushButton { background-color: #607D8B; color: white; padding: 8px; }")
        self.refresh_btn.clicked.connect(self.refresh_standard_strata)
        
        button_layout.addWidget(self.add_stratum_btn)
        button_layout.addWidget(self.edit_stratum_btn)
        button_layout.addWidget(self.delete_stratum_btn)
        button_layout.addWidget(self.refresh_btn)
        button_layout.addStretch()
        
        # 搜索区域
        search_layout = QHBoxLayout()
        search_layout.addWidget(QLabel("搜索:"))
        
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("输入地层代号或名称进行搜索...")
        self.search_edit.textChanged.connect(self.search_standard_strata)
        
        search_layout.addWidget(self.search_edit)
        
        # 地层列表表格 - 使用standard_layer_info表的字段
        self.strata_table = QTableWidget()
        self.strata_table.setColumnCount(14)
        self.strata_table.setHorizontalHeaderLabels([
            "标准层ID", "标准层代号", "标准层名称", "地层分类", "成因类型", "地层时代", 
            "密度", "湿度", "状态", "夹杂物", "风化程度", 
            "描述", "项目ID", "标准层标准ID"
        ])
        
        # 设置表格属性
        self.strata_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.strata_table.setSelectionMode(QTableWidget.SingleSelection)
        self.strata_table.setAlternatingRowColors(True)
        self.strata_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        
        # 隐藏不需要显示的列
        self.strata_table.setColumnHidden(0, True)  # 隐藏ID列
        self.strata_table.setColumnHidden(11, True)  # 隐藏项目ID列
        self.strata_table.setColumnHidden(12, True)  # 隐藏标准层标准ID列
        
        # 添加到布局
        layout.addLayout(button_layout)
        layout.addLayout(search_layout)
        layout.addWidget(self.strata_table)
        
        # 加载数据
        self.load_standard_strata()
        
        return tab
    
    def create_drilling_strata_tab(self):
        """创建勘探点地层数据管理界面"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 分栏布局
        splitter = QSplitter(Qt.Horizontal)
        
        # 左侧：勘探点列表
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        
        left_layout.addWidget(QLabel("勘探点列表:"))
        
        self.drilling_points_list = QListWidget()
        self.drilling_points_list.currentItemChanged.connect(self.on_drilling_point_selected)
        left_layout.addWidget(self.drilling_points_list)
        
        # 右侧：地层数据表格
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        # 操作按钮 - 直接在选项卡内进行添加、编辑、保存、删除操作
        button_layout = QHBoxLayout()
        
        self.add_strata_btn = QPushButton("添加地层")
        self.add_strata_btn.clicked.connect(self.add_strata_direct)
        
        self.save_strata_btn = QPushButton("保存地层")
        self.save_strata_btn.clicked.connect(self.save_strata_direct)
        
        self.delete_strata_btn = QPushButton("删除地层")
        self.delete_strata_btn.clicked.connect(self.delete_strata_direct)
        
        button_layout.addWidget(self.add_strata_btn)
        button_layout.addWidget(self.save_strata_btn)
        button_layout.addWidget(self.delete_strata_btn)
        button_layout.addStretch()
        
        # 地层数据表格
        self.drilling_strata_table = QTableWidget()
        # 设置表格列数为14，添加新的地层属性字段
        self.drilling_strata_table.setColumnCount(14)
        # 地层描述列与颜色列对换位置
        self.drilling_strata_table.setHorizontalHeaderLabels([
            "层序", "地层层号", "地层名称", "地层分类", "层底深度(m)", 
            "成因类型", "地层时代", "颜色", "密实度", "湿度", 
            "状态", "风化程度", "包含物", "地层描述"
        ])
        
        # 隐藏序号列
        self.drilling_strata_table.setColumnHidden(0, True)
        
        # 设置表格为可编辑模式
        self.drilling_strata_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.drilling_strata_table.setSelectionMode(QTableWidget.SingleSelection)
        self.drilling_strata_table.setAlternatingRowColors(True)
        # 设置编辑触发方式，点击和双击都可进入编辑模式
        self.drilling_strata_table.setEditTriggers(
            QTableWidget.DoubleClicked | QTableWidget.SelectedClicked | QTableWidget.EditKeyPressed
        )
        # 设置表格属性，确保数据能正确显示
        self.drilling_strata_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.drilling_strata_table.setRowCount(0)
        logger.info("地层数据表格初始化完成")
        
        # 存储地层分类数据，用于下拉框和自动填充
        self.layer_classification_data = []
        self.load_layer_classification_data()
        
        # 连接单元格点击和双击事件，为指定列创建下拉框编辑器
        self.drilling_strata_table.cellClicked.connect(self.on_cell_clicked_or_double_clicked)
        self.drilling_strata_table.cellDoubleClicked.connect(self.on_cell_clicked_or_double_clicked)
        
        # 添加右键快捷菜单
        self.setup_context_menu(self.drilling_strata_table)
        
        right_layout.addLayout(button_layout)
        right_layout.addWidget(self.drilling_strata_table)
        
        # 设置分栏比例
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 3)
        
        layout.addWidget(splitter)
        
        # 加载勘探点数据
        self.load_drilling_points()
        
        return tab
    
    def create_profile_data_tab(self):
        """创建剖面图数据管理界面"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 操作按钮
        button_layout = QHBoxLayout()
        
        self.add_profile_btn = QPushButton("添加剖面图")
        self.add_profile_btn.clicked.connect(self.add_profile_line)
        
        self.edit_profile_btn = QPushButton("编辑剖面图")
        self.edit_profile_btn.clicked.connect(self.edit_profile_line)
        
        self.delete_profile_btn = QPushButton("删除剖面图")
        self.delete_profile_btn.clicked.connect(self.delete_profile_line)
        
        self.generate_profile_btn = QPushButton("生成剖面图")
        self.generate_profile_btn.clicked.connect(self.generate_profile)
        
        button_layout.addWidget(self.add_profile_btn)
        button_layout.addWidget(self.edit_profile_btn)
        button_layout.addWidget(self.delete_profile_btn)
        button_layout.addWidget(self.generate_profile_btn)
        button_layout.addStretch()
        
        # 剖面图列表表格
        self.profile_lines_table = QTableWidget()
        self.profile_lines_table.setColumnCount(5)
        self.profile_lines_table.setHorizontalHeaderLabels([
            "剖面编号", "剖面方向", "勘探点", "点间距", "创建时间"
        ])
        
        self.profile_lines_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.profile_lines_table.setSelectionMode(QTableWidget.SingleSelection)
        self.profile_lines_table.setAlternatingRowColors(True)
        # 添加选择事件
        self.profile_lines_table.selectionModel().selectionChanged.connect(self.on_profile_selected)
        
        # 关联勘探点管理区域
        association_layout = QVBoxLayout()
        association_title = QLabel("关联勘探点管理")
        association_title.setStyleSheet("font-weight: bold; font-size: 14px;")
        association_layout.addWidget(association_title)
        
        # 关联勘探点操作按钮
        association_button_layout = QHBoxLayout()
        self.add_profile_point_btn = QPushButton("添加关联勘探点")
        self.add_profile_point_btn.clicked.connect(self.add_profile_point)
        self.delete_profile_point_btn = QPushButton("删除关联勘探点")
        self.delete_profile_point_btn.clicked.connect(self.delete_profile_point)
        association_button_layout.addWidget(self.add_profile_point_btn)
        association_button_layout.addWidget(self.delete_profile_point_btn)
        association_button_layout.addStretch()
        association_layout.addLayout(association_button_layout)
        
        # 关联勘探点表格
        self.profile_drilling_points_table = QTableWidget()
        self.profile_drilling_points_table.setColumnCount(6)
        self.profile_drilling_points_table.setHorizontalHeaderLabels([
            "ID", "勘探点编号", "X坐标", "Y坐标", "孔口高程", "终孔深度"
        ])
        self.profile_drilling_points_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.profile_drilling_points_table.setSelectionMode(QTableWidget.SingleSelection)
        self.profile_drilling_points_table.setAlternatingRowColors(True)
        # 隐藏ID列
        self.profile_drilling_points_table.setColumnHidden(0, True)
        association_layout.addWidget(self.profile_drilling_points_table)
        
        layout.addLayout(button_layout)
        layout.addWidget(self.profile_lines_table)
        layout.addLayout(association_layout)
        
        # 加载剖面线数据
        self.load_profile_lines()
        
        return tab
    
    def load_standard_strata(self):
        """加载标准地层库数据 - 从standard_layer_info表获取"""
        try:
            # 使用更安全的方式访问业务管理器
            if self.business_manager:
                # 尝试多种方式获取标准地层数据
                results = []
                
                # 构建查询，使用standard_layer_info表
                query = """
                    SELECT id, layer_name, layer_type, layer_genesis, layer_epoch, 
                           density, moisture, state, inclusions, weathering_degree, 
                           description, project_id, layer_std_id
                    FROM standard_layer_info
                    ORDER BY layer_name
                """
                
                # 优先使用db_manager.execute_query
                if hasattr(self.business_manager, 'db_manager') and hasattr(self.business_manager.db_manager, 'execute_query'):
                    results = self.business_manager.db_manager.execute_query(query)
                # 其次使用execute_query
                elif hasattr(self.business_manager, 'execute_query'):
                    results = self.business_manager.execute_query(query)
                # 最后尝试stratum_manager
                elif hasattr(self.business_manager, 'stratum_manager') and hasattr(self.business_manager.stratum_manager, 'db_manager'):
                    results = self.business_manager.stratum_manager.db_manager.execute_query(query)
                
                # 清空表格
                self.strata_table.setRowCount(0)
                
                # 填充数据
                if results:
                    for row_idx, row_data in enumerate(results):
                        self.strata_table.insertRow(row_idx)
                        for col_idx, value in enumerate(row_data):
                            item = QTableWidgetItem(str(value) if value is not None else "")
                            self.strata_table.setItem(row_idx, col_idx, item)
                    
                    logger.info(f"加载了 {len(results)} 条标准地层数据")
                
        except Exception as e:
            logger.error(f"加载标准地层数据失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"加载标准地层数据失败: {str(e)}")
    
    def load_drilling_points(self):
        """加载勘探点数据"""
        try:
            # 清空列表
            self.drilling_points_list.clear()
            
            print(f"[DEBUG] 开始加载勘探点数据")
            
            # 初始化结果列表
            results = []
            
            # 确保business_manager存在
            if not self.business_manager:
                print(f"[DEBUG] 未找到业务管理器")
                # 添加提示项
                item = QListWidgetItem("未找到业务管理器")
                item.setFlags(item.flags() & ~Qt.ItemIsSelectable)  # 不可选择
                self.drilling_points_list.addItem(item)
                return
            
            # 重新获取current_project_id，确保它是最新的
            if hasattr(self.business_manager, 'get_current_project_id'):
                self.current_project_id = self.business_manager.get_current_project_id()
                print(f"[DEBUG] 重新获取current_project_id: {self.current_project_id}")
            elif hasattr(self.business_manager, 'current_project_id'):
                self.current_project_id = self.business_manager.current_project_id
                print(f"[DEBUG] 从business_manager.current_project_id获取: {self.current_project_id}")
            elif hasattr(self.business_manager, 'get_current_project'):
                current_project = self.business_manager.get_current_project()
                if current_project and hasattr(current_project, 'id'):
                    self.current_project_id = current_project.id
                    print(f"[DEBUG] 从current_project获取id: {self.current_project_id}")
            
            print(f"[DEBUG] 当前项目ID: {self.current_project_id}")
            
            # 尝试多种方式获取钻孔数据
            # 方式1: 使用db_manager.execute_query方法
            if hasattr(self.business_manager, 'db_manager') and hasattr(self.business_manager.db_manager, 'execute_query'):
                try:
                    if self.current_project_id:
                        query = """
                            SELECT id, point_code, x_coordinate, y_coordinate, elevation 
                            FROM drilling_points 
                            WHERE project_id = ? 
                            ORDER BY point_code
                        """
                        print(f"[DEBUG] 使用db_manager.execute_query执行查询: {query}，参数: {self.current_project_id}")
                        results = self.business_manager.db_manager.execute_query(query, (self.current_project_id,))
                    else:
                        query = """
                            SELECT id, point_code, x_coordinate, y_coordinate, elevation 
                            FROM drilling_points 
                            ORDER BY point_code
                        """
                        print(f"[DEBUG] 使用db_manager.execute_query执行查询: {query}，无project_id")
                        results = self.business_manager.db_manager.execute_query(query)
                    print(f"[DEBUG] 方式1获取到 {len(results) if results else 0} 个点")
                except Exception as e:
                    print(f"[DEBUG] 方式1获取勘探点失败: {str(e)}")
            
            # 方式2: 尝试直接使用business_manager的execute_query方法
            if not results and hasattr(self.business_manager, 'execute_query'):
                try:
                    if self.current_project_id:
                        query = """
                            SELECT id, point_code, x_coordinate, y_coordinate, elevation 
                            FROM drilling_points 
                            WHERE project_id = ? 
                            ORDER BY point_code
                        """
                        print(f"[DEBUG] 使用business_manager.execute_query执行查询: {query}，参数: {self.current_project_id}")
                        results = self.business_manager.execute_query(query, (self.current_project_id,))
                    else:
                        query = """
                            SELECT id, point_code, x_coordinate, y_coordinate, elevation 
                            FROM drilling_points 
                            ORDER BY point_code
                        """
                        print(f"[DEBUG] 使用business_manager.execute_query执行查询: {query}，无project_id")
                        results = self.business_manager.execute_query(query)
                    print(f"[DEBUG] 方式2获取到 {len(results) if results else 0} 个点")
                except Exception as e:
                    print(f"[DEBUG] 方式2获取勘探点失败: {str(e)}")
            
            # 方式3: 尝试从drilling_manager获取
            if not results and hasattr(self.business_manager, 'drilling_manager'):
                try:
                    if hasattr(self.business_manager.drilling_manager, 'get_drillings_by_project') and self.current_project_id:
                        print(f"[DEBUG] 使用drilling_manager.get_drillings_by_project获取，project_id: {self.current_project_id}")
                        drillings = self.business_manager.drilling_manager.get_drillings_by_project(self.current_project_id)
                        results = [(d.id, d.point_code, d.x_coordinate, d.y_coordinate, d.elevation) for d in drillings]
                        print(f"[DEBUG] 方式3获取到 {len(results) if results else 0} 个点")
                    elif hasattr(self.business_manager.drilling_manager, 'get_all_drillings'):
                        print(f"[DEBUG] 使用drilling_manager.get_all_drillings获取")
                        drillings = self.business_manager.drilling_manager.get_all_drillings()
                        results = [(d.id, d.point_code, d.x_coordinate, d.y_coordinate, d.elevation) for d in drillings]
                        print(f"[DEBUG] 方式3获取到 {len(results) if results else 0} 个点")
                except Exception as e:
                    print(f"[DEBUG] 方式3获取勘探点失败: {str(e)}")
            
            # 方式4: 尝试使用business_manager的get_drilling_points_by_project方法
            if not results and hasattr(self.business_manager, 'get_drilling_points_by_project'):
                try:
                    if self.current_project_id:
                        print(f"[DEBUG] 使用business_manager.get_drilling_points_by_project获取，project_id: {self.current_project_id}")
                        drillings = self.business_manager.get_drilling_points_by_project(self.current_project_id)
                        print(f"[DEBUG] 获取到钻孔对象数量: {len(drillings) if drillings else 0}")
                        if drillings:
                            # 转换为列表格式，适应后续处理
                            results = []
                            for drill in drillings:
                                # 检查drill对象的属性
                                if hasattr(drill, 'id') and hasattr(drill, 'point_code') and hasattr(drill, 'x_coordinate') and hasattr(drill, 'y_coordinate') and hasattr(drill, 'elevation'):
                                    results.append((drill.id, drill.point_code, drill.x_coordinate, drill.y_coordinate, drill.elevation))
                                else:
                                    # 如果是字典格式
                                    results.append(drill)
                            print(f"[DEBUG] 方式4获取到 {len(results) if results else 0} 个点")
                except Exception as e:
                    print(f"[DEBUG] 方式4获取勘探点失败: {str(e)}")
            
            # 方式5: 尝试直接从数据库获取
            if not results:
                try:
                    print(f"[DEBUG] 尝试直接从数据库获取")
                    db_path = "D:/1/Geotech/data/geot.db"
                    conn = sqlite3.connect(db_path)
                    cursor = conn.cursor()
                    if self.current_project_id:
                        cursor.execute("SELECT id, point_code, x_coordinate, y_coordinate, elevation FROM drilling_points WHERE project_id = ? ORDER BY point_code", (self.current_project_id,))
                    else:
                        cursor.execute("SELECT id, point_code, x_coordinate, y_coordinate, elevation FROM drilling_points ORDER BY point_code")
                    results = cursor.fetchall()
                    conn.close()
                    print(f"[DEBUG] 方式4获取到 {len(results)} 个点")
                except Exception as e:
                    print(f"[DEBUG] 方式4获取勘探点失败: {str(e)}")
                    # 添加提示项
                    item = QListWidgetItem(f"无法连接到数据库: {str(e)}")
                    item.setFlags(item.flags() & ~Qt.ItemIsSelectable)  # 不可选择
                    self.drilling_points_list.addItem(item)
                    return
            
            print(f"[DEBUG] 查询结果类型: {type(results)}")
            print(f"[DEBUG] 查询结果数量: {len(results) if results else 0}")
            
            if not results:
                print(f"[DEBUG] 当前项目下没有勘探点数据")
                # 如果没有获取到数据，添加一个提示项
                item = QListWidgetItem("未找到勘探点数据")
                item.setFlags(item.flags() & ~Qt.ItemIsSelectable)  # 不可选择
                self.drilling_points_list.addItem(item)
                logger.info("未加载到勘探点数据")
                return
            
            print(f"[DEBUG] 查询结果示例: {results[0]}")
            
            # 填充数据
            for row_data in results:
                # 处理不同格式的返回数据
                if isinstance(row_data, dict):
                    print(f"[DEBUG] 点数据是字典格式")
                    point_id = row_data.get('id', 0)
                    point_code = row_data.get('point_code', f"未命名点{point_id}")
                    x = row_data.get('x_coordinate', 0.0)
                    y = row_data.get('y_coordinate', 0.0)
                    elevation = row_data.get('elevation', 0.0)
                elif isinstance(row_data, sqlite3.Row):
                    # 处理sqlite3.Row对象
                    print(f"[DEBUG] 点数据是sqlite3.Row格式")
                    point_id = row_data['id'] if 'id' in row_data else 0
                    point_code = row_data['point_code'] if 'point_code' in row_data else f"未命名点{point_id}"
                    x = row_data['x_coordinate'] if 'x_coordinate' in row_data else 0.0
                    y = row_data['y_coordinate'] if 'y_coordinate' in row_data else 0.0
                    elevation = row_data['elevation'] if 'elevation' in row_data else 0.0
                elif isinstance(row_data, (list, tuple)):
                    # 处理列表或元组格式
                    print(f"[DEBUG] 点数据是元组/列表格式")
                    point_id = row_data[0] if len(row_data) > 0 else 0
                    point_code = row_data[1] if len(row_data) > 1 else f"未命名点{point_id}"
                    x = row_data[2] if len(row_data) > 2 else 0.0
                    y = row_data[3] if len(row_data) > 3 else 0.0
                    elevation = row_data[4] if len(row_data) > 4 else 0.0
                else:
                    # 其他格式，跳过
                    print(f"[DEBUG] 未知数据格式: {type(row_data)}")
                    continue
                
                # 确保所有值都有合理的默认值
                point_id = point_id or 0
                point_code = point_code or f"未命名点{point_id}"
                x = x or 0.0
                y = y or 0.0
                elevation = elevation or 0.0
                
                print(f"[DEBUG] 处理点: ID={point_id}, 编号={point_code}, X={x}, Y={y}, 高程={elevation}")
                
                item_text = f"{point_code}"
                item = QListWidgetItem(item_text)
                item.setData(Qt.UserRole, point_id)  # 存储勘探点ID
                self.drilling_points_list.addItem(item)
                print(f"[DEBUG] 点已添加到列表")
            
            print(f"[DEBUG] 勘探点数据加载完成，共加载了 {len(results)} 个点")
            logger.info(f"加载了 {len(results)} 个勘探点")
        except Exception as e:
            print(f"[DEBUG] 加载勘探点数据失败: {str(e)}")
            logger.error(f"加载勘探点数据失败: {str(e)}")
            # 显示错误信息给用户
            QMessageBox.warning(self, "错误", f"加载勘探点数据失败: {str(e)}")
            # 添加一个提示项
            item = QListWidgetItem(f"加载失败: {str(e)}")
            item.setFlags(item.flags() & ~Qt.ItemIsSelectable)  # 不可选择
            self.drilling_points_list.addItem(item)
    
    def load_profile_lines(self):
        """加载剖面线数据"""
        try:
            # 使用更安全的方式访问业务管理器
            if self.business_manager and hasattr(self.business_manager, 'db_manager') and hasattr(self.business_manager.db_manager, 'execute_query'):
                # 从profile_lines表中获取数据，包括drilling_points和point_spacing字段
                query = """
                    SELECT profile_name, direction, drilling_points, point_spacing, created_at
                    FROM profile_lines
                    WHERE project_id = ?
                    ORDER BY created_at
                """
                results = self.business_manager.db_manager.execute_query(query, (self.current_project_id,))
                
                # 清空表格
                self.profile_lines_table.setRowCount(0)
                
                # 填充数据
                if results:
                    for row_idx, row_data in enumerate(results):
                        self.profile_lines_table.insertRow(row_idx)
                        # 处理不同格式的结果
                        if isinstance(row_data, dict):
                            # 如果是字典格式，按列名获取值
                            values = [
                                row_data.get('profile_name'),
                                row_data.get('direction'),
                                row_data.get('drilling_points') or '',  # drilling_points列
                                row_data.get('point_spacing') or '',  # point_spacing列
                                row_data.get('created_at')
                            ]
                        else:
                            # 元组格式
                            values = [
                                row_data[0],  # profile_name
                                row_data[1],  # direction
                                row_data[2] or '',  # drilling_points列
                                row_data[3] or '',  # point_spacing列
                                row_data[4]  # created_at
                            ]
                        
                        for col_idx, value in enumerate(values):
                            item = QTableWidgetItem(str(value) if value is not None else "")
                            self.profile_lines_table.setItem(row_idx, col_idx, item)
                    
                    logger.info(f"加载了 {len(results)} 条剖面线数据")
                
        except Exception as e:
            logger.error(f"加载剖面线数据失败: {str(e)}")
    
    def on_drilling_point_selected(self, current, previous):
        """当选择勘探点时加载对应的地层数据"""
        if current is None:
            return
        
        try:
            drilling_point_id = current.data(Qt.UserRole)
            print(f"[DEBUG] 选择了勘探点ID: {drilling_point_id}")
            logger.info(f"选择了勘探点ID: {drilling_point_id}")
            
            # 查询该勘探点的地层数据，使用正确的列名，包含所有字段
            query = """
                SELECT stratum_name, layer_name, layer_type, top_depth, bottom_depth, thickness, 
                       genesis_type, stratum_epoch, description, density_degree, moisture, 
                       state, weathering_degree, inclusions, color, stratum_order
                FROM drilling_strata
                WHERE drilling_point_id = ?
                ORDER BY bottom_depth
            """
            
            print(f"[DEBUG] 执行查询: {query}，参数: {drilling_point_id}")
            logger.info(f"执行查询: {query}，参数: {drilling_point_id}")
            results = self.business_manager.db_manager.execute_query(query, (drilling_point_id,))
            
            print(f"[DEBUG] 查询结果类型: {type(results)}")
            print(f"[DEBUG] 查询结果数量: {len(results) if results else 0}")
            logger.info(f"查询结果类型: {type(results)}")
            logger.info(f"查询结果数量: {len(results) if results else 0}")
            
            # 清空表格
            self.drilling_strata_table.setRowCount(0)
            print(f"[DEBUG] 表格已清空")
            
            # 填充数据
            if results:
                print(f"[DEBUG] 查询结果示例: {results[0]}")
                logger.info(f"查询结果示例: {results[0]}")
                
                for row_idx, row_data in enumerate(results):
                    print(f"[DEBUG] 处理行 {row_idx}: {row_data}")
                    self.drilling_strata_table.insertRow(row_idx)
                    
                    # execute_query方法返回的是字典列表，所以只需要处理字典格式
                    print(f"[DEBUG] 行数据是字典格式")
                    
                    # 确保所有需要的字段都存在
                    layer_name = row_data.get('layer_name', '')
                    stratum_name = row_data.get('stratum_name', '')
                    layer_type = row_data.get('layer_type', '')
                    bottom_depth = row_data.get('bottom_depth', 0.0)
                    thickness = row_data.get('thickness', 0.0)
                    genesis_type = row_data.get('genesis_type', '')
                    stratum_epoch = row_data.get('stratum_epoch', '')
                    description = row_data.get('description', '')
                    density_degree = row_data.get('density_degree', '')
                    moisture = row_data.get('moisture', '')
                    state = row_data.get('state', '')
                    weathering_degree = row_data.get('weathering_degree', '')
                    inclusions = row_data.get('inclusions', '')
                    color = row_data.get('color', '')
                    
                    # 修改显示列，移除层厚列，并将颜色和地层描述列互换位置
                    display_columns = [
                        row_idx + 1,  # 层序（使用行号+1）
                        layer_name,  # 地层层号 - 修正：原来这里是stratum_name，与地层名称互换了
                        stratum_name,  # 地层名称 - 修正：原来这里是layer_name，与地层层号互换了
                        layer_type,  # 地层分类
                        bottom_depth,  # 层底深度
                        genesis_type,  # 成因类型
                        stratum_epoch,  # 地层时代
                        color,   # 颜色（与地层描述互换位置）
                        density_degree,  # 密实度
                        moisture,  # 湿度
                        state,  # 状态
                        weathering_degree,  # 风化程度
                        inclusions,  # 包含物
                        description   # 地层描述（与颜色互换位置）
                    ]
                    
                    print(f"[DEBUG] 显示列数据: {display_columns}")
                    for col_idx, value in enumerate(display_columns):
                        print(f"[DEBUG] 设置单元格 ({row_idx}, {col_idx}) = {value}")
                        item = QTableWidgetItem(str(value) if value is not None else "")
                        self.drilling_strata_table.setItem(row_idx, col_idx, item)
            
            print(f"[DEBUG] 加载了 {len(results) if results else 0} 条地层数据")
            logger.info(f"加载了 {len(results) if results else 0} 条地层数据")
            # 强制更新表格
            self.drilling_strata_table.update()
            self.drilling_strata_table.repaint()
            print(f"[DEBUG] 表格已更新")
            
        except Exception as e:
            print(f"[DEBUG] 加载地层数据失败: {str(e)}")
            logger.error(f"加载地层数据失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"加载地层数据失败: {str(e)}")
    
    def add_standard_stratum(self):
        """添加标准地层"""
        dialog = StandardStratumDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            self.load_standard_strata()
    
    def edit_standard_stratum(self):
        """编辑标准地层"""
        current_row = self.strata_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "警告", "请选择要编辑的地层")
            return
        
        stratum_id_item = self.strata_table.item(current_row, 0)
        if not stratum_id_item:
            QMessageBox.warning(self, "警告", "选中的地层数据不完整")
            return
        stratum_id = stratum_id_item.text()
        dialog = StandardStratumDialog(self, stratum_id)
        if dialog.exec_() == QDialog.Accepted:
            self.load_standard_strata()
    
    def delete_standard_stratum(self):
        """删除标准地层"""
        current_row = self.strata_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "警告", "请选择要删除的地层")
            return
        
        stratum_id_item = self.strata_table.item(current_row, 0)
        stratum_code_item = self.strata_table.item(current_row, 1)
        stratum_name_item = self.strata_table.item(current_row, 2)
        
        if not stratum_id_item or not stratum_code_item or not stratum_name_item:
            QMessageBox.warning(self, "警告", "选中的地层数据不完整")
            return
        
        stratum_id = stratum_id_item.text()
        stratum_code = stratum_code_item.text()
        stratum_name = stratum_name_item.text()
        
        reply = QMessageBox.question(
            self, "确认删除", 
            f"确定要删除地层 '{stratum_code} - {stratum_name}' 吗？",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                query = "DELETE FROM standard_strata WHERE id = ?"
                self.business_manager.db_manager.execute_update(query, (int(stratum_id),))
                self.load_standard_strata()
                QMessageBox.information(self, "成功", "地层删除成功")
            except Exception as e:
                QMessageBox.warning(self, "错误", f"删除地层失败: {str(e)}")
    
    def refresh_standard_strata(self):
        """刷新标准地层数据"""
        self.load_standard_strata()
    
    def search_standard_strata(self, text):
        """搜索标准地层"""
        try:
            if not text or not text.strip():
                # 如果搜索文本为空，显示所有数据
                self.load_standard_strata()
                return
            
            search_text = text.strip()
            results = []
            
            # 使用更安全的方式访问业务管理器
            if self.business_manager:
                # 构建搜索查询，支持模糊搜索
                search_pattern = f"%{search_text}%"
                search_patterns = [search_pattern] * 6  # 为6个字段分别提供搜索模式
                
                # 构建查询，使用standard_strata表
                query = """
                    SELECT id, stratum_code, stratum_name, layer_type, genesis_type, stratum_epoch, 
                           density_degree, moisture, state, inclusions, weathering_degree, 
                           description_template, region
                    FROM standard_strata
                    WHERE stratum_code LIKE ? OR stratum_name LIKE ? OR layer_type LIKE ? OR 
                          genesis_type LIKE ? OR stratum_epoch LIKE ? OR description_template LIKE ?
                    ORDER BY stratum_code
                """
                
                # 优先使用db_manager.execute_query
                if hasattr(self.business_manager, 'db_manager') and hasattr(self.business_manager.db_manager, 'execute_query'):
                    results = self.business_manager.db_manager.execute_query(
                        query, 
                        search_patterns  # 为6个字段分别提供搜索模式
                    )
                # 其次使用execute_query
                elif hasattr(self.business_manager, 'execute_query'):
                    results = self.business_manager.execute_query(
                        query, 
                        search_patterns
                    )
                # 最后尝试stratum_manager
                elif hasattr(self.business_manager, 'stratum_manager') and hasattr(self.business_manager.stratum_manager, 'db_manager'):
                    results = self.business_manager.stratum_manager.db_manager.execute_query(
                        query, 
                        search_patterns
                    )
            
            # 清空表格
            self.strata_table.setRowCount(0)
            
            # 填充搜索结果
            if results:
                for row_idx, row_data in enumerate(results):
                    self.strata_table.insertRow(row_idx)
                    
                    # 使用字典get方法安全获取值
                    # ID
                    id_item = QTableWidgetItem(str(row_data.get('id', '')))
                    self.strata_table.setItem(row_idx, 0, id_item)
                    
                    # 标准层代号
                    stratum_code_item = QTableWidgetItem(str(row_data.get('stratum_code', '')))
                    # 高亮显示匹配的文本
                    if search_text.lower() in stratum_code_item.text().lower():
                        stratum_code_item.setBackground(QBrush(QColor(255, 255, 200)))  # 浅黄色背景
                    self.strata_table.setItem(row_idx, 1, stratum_code_item)
                    
                    # 标准层名称
                    stratum_name_item = QTableWidgetItem(str(row_data.get('stratum_name', '')))
                    if search_text.lower() in stratum_name_item.text().lower():
                        stratum_name_item.setBackground(QBrush(QColor(255, 255, 200)))
                    self.strata_table.setItem(row_idx, 2, stratum_name_item)
                    
                    # 地层分类
                    layer_type_item = QTableWidgetItem(str(row_data.get('layer_type', '')))
                    if search_text.lower() in layer_type_item.text().lower():
                        layer_type_item.setBackground(QBrush(QColor(255, 255, 200)))
                    self.strata_table.setItem(row_idx, 3, layer_type_item)
                    
                    # 成因类型
                    genesis_type_item = QTableWidgetItem(str(row_data.get('genesis_type', '')))
                    if search_text.lower() in genesis_type_item.text().lower():
                        genesis_type_item.setBackground(QBrush(QColor(255, 255, 200)))
                    self.strata_table.setItem(row_idx, 4, genesis_type_item)
                    
                    # 地层时代
                    stratum_epoch_item = QTableWidgetItem(str(row_data.get('stratum_epoch', '')))
                    if search_text.lower() in stratum_epoch_item.text().lower():
                        stratum_epoch_item.setBackground(QBrush(QColor(255, 255, 200)))
                    self.strata_table.setItem(row_idx, 5, stratum_epoch_item)
                    
                    # 密度
                    density_degree_item = QTableWidgetItem(str(row_data.get('density_degree', '')))
                    self.strata_table.setItem(row_idx, 6, density_degree_item)
                    
                    # 湿度
                    moisture_item = QTableWidgetItem(str(row_data.get('moisture', '')))
                    self.strata_table.setItem(row_idx, 7, moisture_item)
                    
                    # 状态
                    state_item = QTableWidgetItem(str(row_data.get('state', '')))
                    self.strata_table.setItem(row_idx, 8, state_item)
                    
                    # 夹杂物
                    inclusions_item = QTableWidgetItem(str(row_data.get('inclusions', '')))
                    self.strata_table.setItem(row_idx, 9, inclusions_item)
                    
                    # 风化程度
                    weathering_degree_item = QTableWidgetItem(str(row_data.get('weathering_degree', '')))
                    self.strata_table.setItem(row_idx, 10, weathering_degree_item)
                    
                    # 描述
                    description_item = QTableWidgetItem(str(row_data.get('description_template', '')))
                    if search_text.lower() in description_item.text().lower():
                        description_item.setBackground(QBrush(QColor(255, 255, 200)))
                    self.strata_table.setItem(row_idx, 11, description_item)
                    
                    # 项目ID（空值）
                    self.strata_table.setItem(row_idx, 12, QTableWidgetItem(""))
                    
                    # 标准层标准ID（空值）
                    self.strata_table.setItem(row_idx, 13, QTableWidgetItem(""))
                
                logger.info(f"搜索到 {len(results)} 条匹配的地层数据")
            else:
                # 显示空表格
                logger.info("未找到匹配的地层数据")
                
        except Exception as e:
            logger.error(f"搜索标准地层失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"搜索标准地层失败: {str(e)}")
    
    def add_drilling_stratum(self):
        """添加勘探点地层数据"""
        current_item = self.drilling_points_list.currentItem()
        if current_item is None:
            QMessageBox.warning(self, "警告", "请先选择勘探点")
            return
        
        drilling_point_id = current_item.data(Qt.UserRole)
        dialog = DrillingStratumDialog(self, drilling_point_id)
        if dialog.exec_() == QDialog.Accepted:
            self.on_drilling_point_selected(current_item, None)
    
    def edit_drilling_stratum(self):
        """编辑勘探点地层数据，显示当前选择钻孔的所有地层数据"""
        current_item = self.drilling_points_list.currentItem()
        if current_item is None:
            QMessageBox.warning(self, "警告", "请先选择勘探点")
            return
        
        drilling_point_id = current_item.data(Qt.UserRole)
        
        # 不需要选择单个地层，直接打开所有地层的编辑窗口
        dialog = DrillingStratumDialog(self, drilling_point_id)
        if dialog.exec_() == QDialog.Accepted:
            self.on_drilling_point_selected(current_item, None)
    
    def delete_drilling_stratum(self):
        """删除勘探点地层数据"""
        current_item = self.drilling_points_list.currentItem()
        if current_item is None:
            QMessageBox.warning(self, "警告", "请先选择勘探点")
            return
        
        current_row = self.drilling_strata_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "警告", "请选择要删除的地层数据")
            return
        
        stratum_code = self.drilling_strata_table.item(current_row, 1).text()
        
        reply = QMessageBox.question(
            self, "确认删除", 
            f"确定要删除地层 '{stratum_code}' 吗？",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                drilling_point_id = current_item.data(Qt.UserRole)
                # 获取当前选中行的地层层号和层底深度，用于精确匹配要删除的记录
                current_row = self.drilling_strata_table.currentRow()
                layer_name = self.drilling_strata_table.item(current_row, 1).text()  # 地层层号在第1列
                bottom_depth = self.drilling_strata_table.item(current_row, 4).text()  # 层底深度在第4列
                
                query = """
                    DELETE FROM drilling_strata 
                    WHERE drilling_point_id = ? AND layer_name = ? AND bottom_depth = ?
                """
                self.business_manager.db_manager.execute_query(query, (drilling_point_id, layer_name, float(bottom_depth)))
                self.on_drilling_point_selected(current_item, None)
                QMessageBox.information(self, "成功", "地层数据删除成功")
            except Exception as e:
                QMessageBox.warning(self, "错误", f"删除地层数据失败: {str(e)}")
    
    def add_strata_direct(self):
        """直接在表格中添加新的地层层，复制上一行数据并将层底深度增加5米"""
        current_item = self.drilling_points_list.currentItem()
        if current_item is None:
            QMessageBox.warning(self, "警告", "请先选择勘探点")
            return
        
        # 在表格末尾添加一行
        row_count = self.drilling_strata_table.rowCount()
        self.drilling_strata_table.insertRow(row_count)
        
        # 层序（隐藏列）
        self.drilling_strata_table.setItem(row_count, 0, QTableWidgetItem(str(row_count + 1)))
        
        if row_count > 0:
            # 有上一行，复制上一行数据，但地层层号自动增加
            prev_row = row_count - 1
            
            # 地层层号 - 自动增加
            prev_layer_name = self.drilling_strata_table.item(prev_row, 1)
            if prev_layer_name and prev_layer_name.text():
                try:
                    # 尝试将地层层号转换为数字并加1
                    layer_number = int(prev_layer_name.text())
                    new_layer_name = str(layer_number + 1)
                except ValueError:
                    # 如果无法转换为数字，使用默认值
                    new_layer_name = str(row_count + 1)
            else:
                new_layer_name = str(row_count + 1)
            self.drilling_strata_table.setItem(row_count, 1, QTableWidgetItem(new_layer_name))
            
            # 地层名称
            prev_stratum_name = self.drilling_strata_table.item(prev_row, 2)
            stratum_name = prev_stratum_name.text() if prev_stratum_name else ""
            self.drilling_strata_table.setItem(row_count, 2, QTableWidgetItem(stratum_name))
            
            # 地层分类
            prev_layer_type = self.drilling_strata_table.item(prev_row, 3)
            layer_type = prev_layer_type.text() if prev_layer_type else ""
            self.drilling_strata_table.setItem(row_count, 3, QTableWidgetItem(layer_type))
            
            # 层底深度 - 上一层深度 + 5米
            prev_bottom_depth = self.drilling_strata_table.item(prev_row, 4)
            if prev_bottom_depth and prev_bottom_depth.text():
                bottom_depth = float(prev_bottom_depth.text()) + 5.0
            else:
                bottom_depth = 5.0
            self.drilling_strata_table.setItem(row_count, 4, QTableWidgetItem(f"{bottom_depth:.1f}"))
            
            # 成因类型
            prev_genesis_type = self.drilling_strata_table.item(prev_row, 5)
            genesis_type = prev_genesis_type.text() if prev_genesis_type else ""
            self.drilling_strata_table.setItem(row_count, 5, QTableWidgetItem(genesis_type))
            
            # 地层时代
            prev_stratum_epoch = self.drilling_strata_table.item(prev_row, 6)
            stratum_epoch = prev_stratum_epoch.text() if prev_stratum_epoch else ""
            self.drilling_strata_table.setItem(row_count, 6, QTableWidgetItem(stratum_epoch))
            
            # 颜色（与地层描述互换位置后，颜色现在在第7列）
            prev_color = self.drilling_strata_table.item(prev_row, 7)
            color = prev_color.text() if prev_color else ""
            self.drilling_strata_table.setItem(row_count, 7, QTableWidgetItem(color))
            
            # 密实度
            prev_density_degree = self.drilling_strata_table.item(prev_row, 8)
            density_degree = prev_density_degree.text() if prev_density_degree else ""
            self.drilling_strata_table.setItem(row_count, 8, QTableWidgetItem(density_degree))
            
            # 湿度
            prev_moisture = self.drilling_strata_table.item(prev_row, 9)
            moisture = prev_moisture.text() if prev_moisture else ""
            self.drilling_strata_table.setItem(row_count, 9, QTableWidgetItem(moisture))
            
            # 状态
            prev_state = self.drilling_strata_table.item(prev_row, 10)
            state = prev_state.text() if prev_state else ""
            self.drilling_strata_table.setItem(row_count, 10, QTableWidgetItem(state))
            
            # 风化程度
            prev_weathering_degree = self.drilling_strata_table.item(prev_row, 11)
            weathering_degree = prev_weathering_degree.text() if prev_weathering_degree else ""
            self.drilling_strata_table.setItem(row_count, 11, QTableWidgetItem(weathering_degree))
            
            # 包含物
            prev_inclusions = self.drilling_strata_table.item(prev_row, 12)
            inclusions = prev_inclusions.text() if prev_inclusions else ""
            self.drilling_strata_table.setItem(row_count, 12, QTableWidgetItem(inclusions))
            
            # 地层描述（与颜色互换位置后，地层描述现在在第13列）
            prev_description = self.drilling_strata_table.item(prev_row, 13)
            description = prev_description.text() if prev_description else ""
            self.drilling_strata_table.setItem(row_count, 13, QTableWidgetItem(description))
        else:
            # 第一行，使用默认值，但层底深度设置为5米
            # 地层层号
            self.drilling_strata_table.setItem(row_count, 1, QTableWidgetItem(""))
            
            # 地层名称
            self.drilling_strata_table.setItem(row_count, 2, QTableWidgetItem(""))
            
            # 地层分类
            self.drilling_strata_table.setItem(row_count, 3, QTableWidgetItem(""))
            
            # 层底深度
            self.drilling_strata_table.setItem(row_count, 4, QTableWidgetItem("5.0"))
            
            # 成因类型
            self.drilling_strata_table.setItem(row_count, 5, QTableWidgetItem(""))
            
            # 地层时代
            self.drilling_strata_table.setItem(row_count, 6, QTableWidgetItem(""))
            
            # 颜色（与地层描述互换位置）
            self.drilling_strata_table.setItem(row_count, 7, QTableWidgetItem(""))
            
            # 密实度
            self.drilling_strata_table.setItem(row_count, 8, QTableWidgetItem(""))
            
            # 湿度
            self.drilling_strata_table.setItem(row_count, 9, QTableWidgetItem(""))
            
            # 状态
            self.drilling_strata_table.setItem(row_count, 10, QTableWidgetItem(""))
            
            # 风化程度
            self.drilling_strata_table.setItem(row_count, 11, QTableWidgetItem(""))
            
            # 包含物
            self.drilling_strata_table.setItem(row_count, 12, QTableWidgetItem(""))
            
            # 地层描述（与颜色互换位置）
            self.drilling_strata_table.setItem(row_count, 13, QTableWidgetItem(""))
        
        logger.info(f"添加了新的地层层，当前表格行数: {row_count + 1}")
        
    def save_strata_direct(self):
        """直接保存表格中的地层数据到数据库"""
        current_item = self.drilling_points_list.currentItem()
        if current_item is None:
            QMessageBox.warning(self, "警告", "请先选择勘探点")
            return
        
        try:
            drilling_point_id = current_item.data(Qt.UserRole)
            
            # 开始事务
            self.business_manager.db_manager.begin_transaction()
            
            # 删除原有数据
            delete_query = "DELETE FROM drilling_strata WHERE drilling_point_id = ?"
            self.business_manager.db_manager.execute_update(delete_query, (drilling_point_id,))
            
            # 初始化地层序号字典，用于处理同名地层
            stratum_order_dict = {}
            
            # 保存新数据
            insert_query = """
                INSERT INTO drilling_strata (
                    drilling_point_id, stratum_name, layer_name, layer_type, 
                    top_depth, bottom_depth, thickness, genesis_type, 
                    stratum_epoch, description, density_degree, moisture, 
                    state, weathering_degree, inclusions, color, 
                    stratum_order
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            
            # 遍历表格中的所有行
            for row in range(self.drilling_strata_table.rowCount()):
                # 获取数据
                # 地层层号在第1列
                layer_name_item = self.drilling_strata_table.item(row, 1)
                layer_name = layer_name_item.text().strip() if layer_name_item else ""
                
                # 地层名称在第2列
                stratum_name_item = self.drilling_strata_table.item(row, 2)
                stratum_name = stratum_name_item.text().strip() if stratum_name_item else ""
                
                # 地层分类在第3列
                layer_type_item = self.drilling_strata_table.item(row, 3)
                layer_type = layer_type_item.text().strip() if layer_type_item else ""
                
                # 层底深度在第4列
                bottom_depth_item = self.drilling_strata_table.item(row, 4)
                bottom_depth = float(bottom_depth_item.text()) if bottom_depth_item and bottom_depth_item.text().strip() else 0.0
                
                # 成因类型在第5列
                genesis_type_item = self.drilling_strata_table.item(row, 5)
                genesis_type = genesis_type_item.text().strip() if genesis_type_item else ""
                
                # 地层时代在第6列
                stratum_epoch_item = self.drilling_strata_table.item(row, 6)
                stratum_epoch = stratum_epoch_item.text().strip() if stratum_epoch_item else ""
                
                # 颜色在第7列（与地层描述互换位置）
                color_item = self.drilling_strata_table.item(row, 7)
                color = color_item.text().strip() if color_item else ""
                
                # 密实度在第8列
                density_degree_item = self.drilling_strata_table.item(row, 8)
                density_degree = density_degree_item.text().strip() if density_degree_item else ""
                
                # 湿度在第9列
                moisture_item = self.drilling_strata_table.item(row, 9)
                moisture = moisture_item.text().strip() if moisture_item else ""
                
                # 状态在第10列
                state_item = self.drilling_strata_table.item(row, 10)
                state = state_item.text().strip() if state_item else ""
                
                # 风化程度在第11列
                weathering_degree_item = self.drilling_strata_table.item(row, 11)
                weathering_degree = weathering_degree_item.text().strip() if weathering_degree_item else ""
                
                # 包含物在第12列
                inclusions_item = self.drilling_strata_table.item(row, 12)
                inclusions = inclusions_item.text().strip() if inclusions_item else ""
                
                # 地层描述在第13列（与颜色互换位置）
                description_item = self.drilling_strata_table.item(row, 13)
                description = description_item.text().strip() if description_item else ""
                
                # 计算层顶深度和层厚
                if row == 0:
                    top_depth = 0.0
                    thickness = bottom_depth
                else:
                    # 获取上一行的层底深度
                    prev_bottom_item = self.drilling_strata_table.item(row - 1, 4)
                    if prev_bottom_item:
                        prev_bottom_depth = float(prev_bottom_item.text())
                    else:
                        prev_bottom_depth = 0.0
                    top_depth = prev_bottom_depth
                    thickness = bottom_depth - prev_bottom_depth
                
                # 计算地层序号：同名地层出现次数，从1开始
                key = f"{stratum_name}_{layer_name}"
                if key not in stratum_order_dict:
                    stratum_order_dict[key] = 1
                else:
                    stratum_order_dict[key] += 1
                stratum_order = stratum_order_dict[key]
                
                # 插入数据，包含stratum_order
                params = (
                    drilling_point_id, stratum_name, layer_name, layer_type, 
                    top_depth, bottom_depth, thickness, genesis_type, 
                    stratum_epoch, description, density_degree, moisture, 
                    state, weathering_degree, inclusions, color, 
                    stratum_order
                )
                
                self.business_manager.db_manager.execute_update(insert_query, params)
            
            # 提交事务
            self.business_manager.db_manager.commit_transaction()
            
            QMessageBox.information(self, "成功", "地层数据保存成功")
            logger.info(f"保存了 {self.drilling_strata_table.rowCount()} 条地层数据")
            
            # 刷新数据，确保显示最新数据
            self.on_drilling_point_selected(current_item, None)
            
        except Exception as e:
            # 回滚事务
            self.business_manager.db_manager.rollback_transaction()
            QMessageBox.warning(self, "错误", f"保存地层数据失败: {str(e)}")
            logger.error(f"保存地层数据失败: {str(e)}")
        
    def delete_strata_direct(self):
        """直接删除表格中选中的地层数据"""
        current_row = self.drilling_strata_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "警告", "请先选择要删除的地层数据")
            return
        
        # 确认删除
        reply = QMessageBox.question(
            self, "确认删除", f"确定要删除第 {current_row + 1} 行地层数据吗？",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # 删除行
            self.drilling_strata_table.removeRow(current_row)
            
            # 更新序号
            for row_idx in range(self.drilling_strata_table.rowCount()):
                self.drilling_strata_table.setItem(row_idx, 0, QTableWidgetItem(str(row_idx + 1)))
            
            logger.info(f"删除了第 {current_row + 1} 行地层数据")
            
            QMessageBox.information(self, "成功", "地层数据删除成功")
        
    def sort_drilling_strata(self):
        """自动排序地层数据"""
        current_item = self.drilling_points_list.currentItem()
        if current_item is None:
            QMessageBox.warning(self, "警告", "请先选择勘探点")
            return
        
        try:
            drilling_point_id = current_item.data(Qt.UserRole)
            
            # 不再需要更新layer_order字段，因为该字段不存在
            self.on_drilling_point_selected(current_item, None)
            QMessageBox.information(self, "成功", "地层数据排序完成")
            
        except Exception as e:
            QMessageBox.warning(self, "错误", f"排序地层数据失败: {str(e)}")
    
    def on_profile_selected(self, selected, deselected):
        """
        当选择剖面线时，加载关联的勘探点数据
        """
        try:
            # 获取选中的行
            selected_rows = self.profile_lines_table.selectionModel().selectedRows()
            if not selected_rows:
                return
            
            current_row = selected_rows[0].row()
            profile_code = self.profile_lines_table.item(current_row, 0).text()
            
            # 加载关联的勘探点数据
            self.load_profile_drilling_points(profile_code)
        except Exception as e:
            logger.error(f"加载关联勘探点数据失败: {str(e)}")
    
    def load_profile_drilling_points(self, profile_code):
        """
        加载指定剖面线关联的勘探点数据
        """
        try:
            # 清空表格
            self.profile_drilling_points_table.setRowCount(0)
            
            if not profile_code or not self.business_manager:
                return
            
            # 查询剖面线ID
            profile_query = """
                SELECT id FROM profile_lines 
                WHERE profile_name = ? AND project_id = ?
            """
            profile_result = self.business_manager.db_manager.execute_query(profile_query, (profile_code, self.current_project_id))
            
            if not profile_result or profile_result == 0:
                logger.error(f"未找到剖面线: {profile_code}")
                return
            
            # 处理不同的返回格式
            if isinstance(profile_result, list):
                if not profile_result:
                    logger.error(f"未找到剖面线: {profile_code}")
                    return
                profile_id = profile_result[0][0] if isinstance(profile_result[0], (list, tuple)) else profile_result[0]['id']
            else:
                logger.error(f"查询返回格式错误: {profile_result}")
                return
            
            # 查询关联的勘探点，按order_index排序
            points_query = """
                SELECT dp.id, dp.point_code, dp.x_coordinate, dp.y_coordinate, dp.elevation, dp.final_depth
                FROM profile_drilling_points pdp
                JOIN drilling_points dp ON pdp.drilling_point_id = dp.id
                WHERE pdp.profile_id = ?
                ORDER BY pdp.order_index
            """
            points_result = self.business_manager.db_manager.execute_query(
                points_query, (profile_id,)
            )
            
            # 填充数据
            loaded_count = 0
            if points_result:
                for row_idx, point_data in enumerate(points_result):
                    self.profile_drilling_points_table.insertRow(row_idx)
                    
                    # 处理不同格式的返回结果
                    if isinstance(point_data, dict):
                        # 如果是字典格式，按顺序获取值
                        values = [
                            point_data.get('id', ''),
                            point_data.get('point_code', ''),
                            point_data.get('x_coordinate', ''),
                            point_data.get('y_coordinate', ''),
                            point_data.get('elevation', ''),
                            point_data.get('final_depth', '')
                        ]
                    else:
                        # 如果是元组或列表格式，直接使用
                        values = point_data
                    
                    # 填充表格
                    for col_idx, value in enumerate(values):
                        item = QTableWidgetItem(str(value) if value is not None else "")
                        self.profile_drilling_points_table.setItem(row_idx, col_idx, item)
                    loaded_count += 1
            
            logger.info(f"加载了 {loaded_count} 个关联勘探点")
        except Exception as e:
            logger.error(f"加载关联勘探点数据失败: {str(e)}")
    
    def add_profile_point(self):
        """添加关联勘探点"""
        # 实现添加关联勘探点的逻辑
        pass
    
    def delete_profile_point(self):
        """删除关联勘探点"""
        # 实现删除关联勘探点的逻辑
        pass
    
    def add_profile_line(self):
        """添加剖面图"""
        dialog = ProfileLineDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            self.load_profile_lines()
    
    def edit_profile_line(self):
        """编辑剖面图"""
        current_row = self.profile_lines_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "警告", "请选择要编辑的剖面图")
            return
        
        profile_code = self.profile_lines_table.item(current_row, 0).text()
        dialog = ProfileLineDialog(self, profile_code)
        if dialog.exec_() == QDialog.Accepted:
            self.load_profile_lines()
    
    def delete_profile_line(self):
        """删除剖面图"""
        current_row = self.profile_lines_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "警告", "请选择要删除的剖面图")
            return
        
        profile_code = self.profile_lines_table.item(current_row, 0).text()
        
        reply = QMessageBox.question(
            self, "确认删除", 
            f"确定要删除剖面图 '{profile_code}' 吗？",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                # 先获取剖面线ID
                profile_query = "SELECT id FROM profile_lines WHERE profile_name = ? AND project_id = ?"
                profile_result = self.business_manager.db_manager.execute_query(profile_query, (profile_code, self.current_project_id))
                
                if profile_result:
                    profile_id = profile_result[0][0] if isinstance(profile_result[0], (list, tuple)) else profile_result[0]['id']
                    
                    # 先删除关联的勘探点
                    delete_relation_query = "DELETE FROM profile_drilling_points WHERE profile_id = ?"
                    self.business_manager.db_manager.execute_update(delete_relation_query, (profile_id,))
                    
                    # 再删除剖面线
                    delete_profile_query = "DELETE FROM profile_lines WHERE id = ? AND project_id = ?"
                    self.business_manager.db_manager.execute_update(delete_profile_query, (profile_id, self.current_project_id))
                    
                    self.load_profile_lines()
                    QMessageBox.information(self, "成功", "剖面图删除成功")
                else:
                    QMessageBox.warning(self, "错误", f"未找到剖面图: {profile_code}")
            except Exception as e:
                logger.error(f"删除剖面图失败: {str(e)}")
                QMessageBox.warning(self, "错误", f"删除剖面图失败: {str(e)}")
    
    def generate_profile(self):
        """生成剖面图并支持直接在AutoCAD中绘制"""
        current_row = self.profile_lines_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "警告", "请选择要生成剖面图的剖面线")
            return
        
        try:
            profile_code = self.profile_lines_table.item(current_row, 0).text()
            
            # 查询剖面线数据
            query = "SELECT * FROM profile_lines WHERE profile_name = ? AND project_id = ?"
            profile_result = self.business_manager.db_manager.execute_query(query, (profile_code, self.current_project_id))
            
            if not profile_result:
                QMessageBox.warning(self, "警告", f"未找到剖面线数据: {profile_code}")
                return
            
            profile_data = profile_result[0]
            
            # 解析关联的勘探点
            # 处理不同格式的返回数据
            if isinstance(profile_data, dict):
                drilling_points_str = profile_data.get('drilling_points', '')
            else:
                drilling_points_str = profile_data[8]  # drilling_points字段
            
            # 处理不同格式的勘探点数据
            if drilling_points_str.startswith('[') and drilling_points_str.endswith(']'):
                # 旧格式：[id1, id2, ...]
                drilling_point_ids = eval(drilling_points_str)
                
                # 查询点详细信息
                placeholders = ','.join(['?'] * len(drilling_point_ids))
                drilling_query = f"""
                    SELECT id, point_code, x_coordinate, y_coordinate, elevation, final_depth
                    FROM drilling_points
                    WHERE id IN ({placeholders})
                """
                drilling_points = self.business_manager.db_manager.execute_query(drilling_query, drilling_point_ids)
            else:
                # 新格式：point_code1,point_code2,...
                point_codes = [pc.strip() for pc in drilling_points_str.split(',') if pc.strip()]
                
                if not point_codes:
                    QMessageBox.warning(self, "警告", f"剖面线 {profile_code} 未关联任何勘探点")
                    return
                
                # 查询点详细信息
                placeholders = ','.join(['?'] * len(point_codes))
                drilling_query = f"""
                    SELECT id, point_code, x_coordinate, y_coordinate, elevation, final_depth
                    FROM drilling_points
                    WHERE point_code IN ({placeholders}) AND project_id = ?
                """
                drilling_points = self.business_manager.db_manager.execute_query(
                    drilling_query, point_codes + [self.current_project_id]
                )
                
                # 按点编号顺序排序
                point_dict = {}
                for point in drilling_points:
                    if isinstance(point, dict):
                        point_dict[point['point_code']] = point
                    else:
                        point_dict[point[1]] = point
                
                # 按原始顺序排列
                ordered_drilling_points = []
                for pc in point_codes:
                    if pc in point_dict:
                        ordered_drilling_points.append(point_dict[pc])
                
                drilling_points = ordered_drilling_points
            
            if not drilling_points:
                QMessageBox.warning(self, "警告", f"剖面线 {profile_code} 未关联任何勘探点")
                return
            
            # 查询每个勘探点的地层数据
            strata_data = []
            for point in drilling_points:
                if isinstance(point, dict):
                    point_id = point['id']
                    point_code = point['point_code']
                else:
                    point_id = point[0]
                    point_code = point[1]
                
                strata_query = """
                    SELECT stratum_name, layer_name, top_depth, bottom_depth, thickness, genesis_type, stratum_epoch, description
                    FROM drilling_strata
                    WHERE drilling_point_id = ?
                    ORDER BY bottom_depth
                """
                point_strata = self.business_manager.db_manager.execute_query(strata_query, (point_id,))
                strata_data.append({
                    'drilling_point_id': point_id,
                    'point_code': point_code,
                    'strata': point_strata
                })
            
            # 准备CAD生成所需的数据
            # 构建点列表，包含孔口高程和孔深
            points_list = []
            drilling_points_detail = []
            for point in drilling_points:
                if isinstance(point, dict):
                    x = point['x_coordinate']
                    y = point['y_coordinate']
                    elevation = point.get('elevation', 0.0)
                    final_depth = point.get('final_depth', 0.0)
                else:
                    x = point[2]
                    y = point[3]
                    # 查询孔口高程和孔深
                    point_query = "SELECT elevation, final_depth FROM drilling_points WHERE id = ?"
                    point_result = self.business_manager.db_manager.execute_query(point_query, (point[0],))
                    if point_result:
                        if isinstance(point_result[0], dict):
                            elevation = point_result[0].get('elevation', 0.0)
                            final_depth = point_result[0].get('final_depth', 0.0)
                        else:
                            elevation = point_result[0][0] if len(point_result[0]) > 0 else 0.0
                            final_depth = point_result[0][1] if len(point_result[0]) > 1 else 0.0
                    else:
                        elevation = 0.0
                        final_depth = 0.0
                
                points_list.append({'x': x, 'y': y})
                drilling_points_detail.append({
                    'point_code': point['point_code'] if isinstance(point, dict) else point[1],
                    'x': x,
                    'y': y,
                    'elevation': elevation,
                    'final_depth': final_depth
                })
            
            cad_profile_data = {
                'profile_line': {
                    'profile_code': profile_code,
                    'profile_direction': profile_data[2],  # profile_direction字段
                    'points': points_list,  # x, y坐标
                    'drilling_points': drilling_points_detail  # 包含孔口高程和孔深的详细信息
                },
                'strata_data': strata_data,
                'test_data': []  # 可以根据需要添加原位测试数据
            }
            
            # 生成剖面图
            from src.utils.cad_generator import CADGenerator
            cad_generator = CADGenerator(self.business_manager)
            
            # 生成CAD数据
            cad_result = cad_generator.generate_geological_profile(cad_profile_data)
            
            if not cad_result or not cad_result.get('cad_commands'):
                QMessageBox.warning(self, "警告", "生成剖面图失败")
                return
            
            # 询问用户是否直接在AutoCAD中绘制
            reply = QMessageBox.question(
                self, "绘制选项", 
                "是否直接在AutoCAD中绘制剖面图？\n\n选择'是'将直接在AutoCAD中绘制，选择'否'将保存为DXF文件。",
                QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel
            )
            
            if reply == QMessageBox.Cancel:
                return
            
            if reply == QMessageBox.Yes:
                # 直接在AutoCAD中绘制
                self.draw_profile_in_autocad(cad_result['cad_commands'])
            else:
                # 保存为DXF文件
                from PyQt5.QtWidgets import QFileDialog
                file_path, _ = QFileDialog.getSaveFileName(self, "保存剖面图", f"{profile_code}.dxf", "DXF Files (*.dxf);;All Files (*.*)")
                if file_path:
                    try:
                        if cad_generator.export_to_dxf(cad_result, file_path):
                            QMessageBox.information(self, "成功", f"剖面图已保存到: {file_path}")
                        else:
                            QMessageBox.warning(self, "警告", "保存剖面图失败")
                    except Exception as e:
                        logger.error(f"生成剖面图失败: {str(e)}")
                        QMessageBox.warning(self, "错误", f"生成剖面图失败: {str(e)}")
        except Exception as e:
            logger.error(f"生成剖面图失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"生成剖面图失败: {str(e)}")
    
    def draw_profile_in_autocad(self, cad_commands):
        """
        直接在AutoCAD中绘制剖面图
        
        Args:
            cad_commands: CAD绘图指令列表
        """
        try:
            # 尝试导入pyautocad
            try:
                from pyautocad import Autocad, APoint
                has_pyautocad = True
            except ImportError:
                has_pyautocad = False
                QMessageBox.warning(self, "警告", "未安装pyautocad库，无法直接在AutoCAD中绘制")
                return
            
            # 连接到AutoCAD
            acad = Autocad(create_if_not_exists=True)
            
            # 设置当前图层
            acad.doc.ActiveLayer = acad.doc.Layers.Item("轮廓线")
            
            # 执行CAD命令
            for command in cad_commands:
                if command.startswith("LAYER"):
                    # 处理图层命令
                    parts = command.split()
                    if len(parts) >= 3:
                        layer_name = parts[2]
                        # 检查图层是否存在，不存在则创建
                        try:
                            layer = acad.doc.Layers.Item(layer_name)
                        except:
                            layer = acad.doc.Layers.Add(layer_name)
                elif command.startswith("LINE"):
                    # 处理直线命令
                    parts = command.split()
                    if len(parts) >= 3:
                        start_point = parts[1].split(',')
                        end_point = parts[2].split(',')
                        if len(start_point) == 2 and len(end_point) == 2:
                            try:
                                x1, y1 = float(start_point[0]), float(start_point[1])
                                x2, y2 = float(end_point[0]), float(end_point[1])
                                acad.model.AddLine(APoint(x1, y1), APoint(x2, y2))
                            except ValueError:
                                pass
        except Exception as e:
            QMessageBox.warning(self, "错误", f"在AutoCAD中绘制剖面图失败: {str(e)}")


class ProfileLineDialog(QDialog):
    """剖面线编辑对话框"""
    
    def __init__(self, parent=None, profile_code=None):
        super().__init__(parent)
        self.profile_code = profile_code
        self.business_manager = parent.business_manager if parent else None
        # 修复：正确获取current_project_id
        self.current_project_id = None
        if parent:
            # 优先从business_manager获取current_project_id
            if hasattr(parent, 'business_manager') and hasattr(parent.business_manager, 'get_current_project_id'):
                self.current_project_id = parent.business_manager.get_current_project_id()
            elif hasattr(parent, 'business_manager') and hasattr(parent.business_manager, 'current_project_id'):
                self.current_project_id = parent.business_manager.current_project_id
            # 其次从parent获取current_project_id
            elif hasattr(parent, 'current_project_id'):
                self.current_project_id = parent.current_project_id
        # 存储已选勘探点信息（id, point_code, x, y）
        self.selected_points = []
        # 存储点间距信息
        self.point_spacings = []
        self.init_ui()
        
        if profile_code:
            self.load_profile_data()
    
    def init_ui(self):
        """初始化对话框界面"""
        self.setWindowTitle("编辑剖面图" if self.profile_code else "添加剖面图")
        self.resize(900, 600)
        
        main_layout = QVBoxLayout(self)
        
        # 顶部表单布局
        form_layout = QFormLayout()
        
        # 剖面编号
        self.profile_code_edit = QLineEdit()
        self.profile_code_edit.setPlaceholderText("如：P1、P2")
        form_layout.addRow("剖面编号*:", self.profile_code_edit)
        
        # 剖面方向（只读，自动计算）
        self.profile_direction_edit = QLineEdit()
        self.profile_direction_edit.setReadOnly(True)
        self.profile_direction_edit.setPlaceholderText("自动计算")
        form_layout.addRow("剖面方向:", self.profile_direction_edit)
        
        main_layout.addLayout(form_layout)
        
        # 中部：勘探点选择区域
        points_layout = QHBoxLayout()
        
        # 可用勘探点列表
        available_group = QGroupBox("可用勘探点")
        available_layout = QVBoxLayout(available_group)
        
        self.available_points_list = QListWidget()
        self.available_points_list.setSelectionMode(QListWidget.SingleSelection)
        available_layout.addWidget(self.available_points_list)
        
        # 加载可用勘探点
        self.load_available_points()
        
        # 操作按钮
        button_layout = QVBoxLayout()
        self.add_point_btn = QPushButton("添加 >")
        self.add_point_btn.clicked.connect(self.add_point)
        self.remove_point_btn = QPushButton("< 移除")
        self.remove_point_btn.clicked.connect(self.remove_point)
        self.move_up_btn = QPushButton("上移")
        self.move_up_btn.clicked.connect(self.move_point_up)
        self.move_down_btn = QPushButton("下移")
        self.move_down_btn.clicked.connect(self.move_point_down)
        
        button_layout.addWidget(self.add_point_btn)
        button_layout.addWidget(self.remove_point_btn)
        button_layout.addStretch()
        button_layout.addWidget(self.move_up_btn)
        button_layout.addWidget(self.move_down_btn)
        
        # 已选勘探点列表
        selected_group = QGroupBox("已选勘探点（按顺序）")
        selected_layout = QVBoxLayout(selected_group)
        
        self.selected_points_list = QListWidget()
        self.selected_points_list.setSelectionMode(QListWidget.SingleSelection)
        selected_layout.addWidget(self.selected_points_list)
        
        points_layout.addWidget(available_group)
        points_layout.addLayout(button_layout)
        points_layout.addWidget(selected_group)
        
        main_layout.addLayout(points_layout)
        
        # 底部：点间距管理
        spacing_group = QGroupBox("点间距管理")
        spacing_layout = QVBoxLayout(spacing_group)
        
        # 点间距表格
        self.spacing_table = QTableWidget()
        self.spacing_table.setColumnCount(3)
        self.spacing_table.setHorizontalHeaderLabels(["起点", "终点", "间距(m)"])
        self.spacing_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        spacing_layout.addWidget(self.spacing_table)
        
        # 间距操作按钮
        spacing_btn_layout = QHBoxLayout()
        self.calc_spacing_btn = QPushButton("自动计算间距")
        self.calc_spacing_btn.clicked.connect(self.calculate_spacings)
        self.clear_spacing_btn = QPushButton("清空间距")
        self.clear_spacing_btn.clicked.connect(self.clear_spacings)
        
        spacing_btn_layout.addWidget(self.calc_spacing_btn)
        spacing_btn_layout.addWidget(self.clear_spacing_btn)
        spacing_btn_layout.addStretch()
        
        spacing_layout.addLayout(spacing_btn_layout)
        
        main_layout.addWidget(spacing_group)
        
        # 底部按钮
        self.button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.button_box.accepted.connect(self.save_profile)
        self.button_box.rejected.connect(self.reject)
        main_layout.addWidget(self.button_box)
        
        # 连接信号
        self.selected_points_list.itemSelectionChanged.connect(self.update_spacing_table)
        self.selected_points_list.itemChanged.connect(self.update_direction)
    
    def load_available_points(self):
        """加载可用的勘探点"""
        try:
            print(f"[DEBUG] 开始加载可用勘探点")
            self.available_points_list.clear()
            
            # 确保business_manager存在
            if not self.business_manager:
                print(f"[DEBUG] 未找到业务管理器，尝试直接从数据库获取")
                # 尝试直接从数据库获取
                try:
                    db_path = "D:/1/Geotech/data/geot.db"
                    conn = sqlite3.connect(db_path)
                    cursor = conn.cursor()
                    # 查询所有勘探点，不考虑project_id
                    cursor.execute("SELECT id, point_code, x_coordinate, y_coordinate, elevation FROM drilling_points ORDER BY point_code")
                    points = cursor.fetchall()
                    conn.close()
                    print(f"[DEBUG] 直接从数据库获取到 {len(points)} 个勘探点")
                except Exception as e:
                    print(f"[DEBUG] 直接从数据库获取勘探点失败: {str(e)}")
                    self.available_points_list.addItem("无法连接到数据库")
                    return
            else:
                print(f"[DEBUG] 业务管理器存在")
                
                # 确保self.current_project_id有效
                if not self.current_project_id:
                    # 尝试从business_manager获取最新的current_project_id
                    if hasattr(self.business_manager, 'get_current_project_id'):
                        print(f"[DEBUG] 尝试获取最新的current_project_id")
                        self.current_project_id = self.business_manager.get_current_project_id()
                        print(f"[DEBUG] 获取到current_project_id: {self.current_project_id}")
                    elif hasattr(self.business_manager, 'current_project_id'):
                        print(f"[DEBUG] 从business_manager.current_project_id获取")
                        self.current_project_id = self.business_manager.current_project_id
                        print(f"[DEBUG] 获取到current_project_id: {self.current_project_id}")
                    elif hasattr(self.business_manager, 'get_current_project'):
                        print(f"[DEBUG] 从business_manager.get_current_project()获取")
                        current_project = self.business_manager.get_current_project()
                        if current_project and hasattr(current_project, 'id'):
                            self.current_project_id = current_project.id
                            print(f"[DEBUG] 获取到current_project_id: {self.current_project_id}")
                    else:
                        print(f"[DEBUG] 未找到当前项目ID，尝试获取所有勘探点")
                
                print(f"[DEBUG] 当前项目ID: {self.current_project_id}")
                
                # 尝试多种方式获取钻孔数据
                points = None
                
                # 方式1: 使用db_manager.execute_query方法
                if hasattr(self.business_manager, 'db_manager') and hasattr(self.business_manager.db_manager, 'execute_query'):
                    try:
                        if self.current_project_id:
                            query = """
                                SELECT id, point_code, x_coordinate, y_coordinate, elevation 
                                FROM drilling_points 
                                WHERE project_id = ? 
                                ORDER BY point_code
                            """
                            print(f"[DEBUG] 使用db_manager.execute_query执行查询: {query}，参数: {self.current_project_id}")
                            points = self.business_manager.db_manager.execute_query(query, (self.current_project_id,))
                        else:
                            query = """
                                SELECT id, point_code, x_coordinate, y_coordinate, elevation 
                                FROM drilling_points 
                                ORDER BY point_code
                            """
                            print(f"[DEBUG] 使用db_manager.execute_query执行查询: {query}，无project_id")
                            points = self.business_manager.db_manager.execute_query(query)
                        print(f"[DEBUG] 方式1获取到 {len(points) if points else 0} 个点")
                    except Exception as e:
                        print(f"[DEBUG] 方式1获取勘探点失败: {str(e)}")
                
                # 方式2: 尝试直接使用business_manager的execute_query方法
                if not points and hasattr(self.business_manager, 'execute_query'):
                    try:
                        if self.current_project_id:
                            query = """
                                SELECT id, point_code, x_coordinate, y_coordinate, elevation 
                                FROM drilling_points 
                                WHERE project_id = ? 
                                ORDER BY point_code
                            """
                            print(f"[DEBUG] 使用business_manager.execute_query执行查询: {query}，参数: {self.current_project_id}")
                            points = self.business_manager.execute_query(query, (self.current_project_id,))
                        else:
                            query = """
                                SELECT id, point_code, x_coordinate, y_coordinate, elevation 
                                FROM drilling_points 
                                ORDER BY point_code
                            """
                            print(f"[DEBUG] 使用business_manager.execute_query执行查询: {query}，无project_id")
                            points = self.business_manager.execute_query(query)
                        print(f"[DEBUG] 方式2获取到 {len(points) if points else 0} 个点")
                    except Exception as e:
                        print(f"[DEBUG] 方式2获取勘探点失败: {str(e)}")
                
                # 方式3: 尝试从drilling_manager获取
                if not points and hasattr(self.business_manager, 'drilling_manager'):
                    try:
                        if hasattr(self.business_manager.drilling_manager, 'get_drillings_by_project') and self.current_project_id:
                            print(f"[DEBUG] 使用drilling_manager.get_drillings_by_project获取，project_id: {self.current_project_id}")
                            drillings = self.business_manager.drilling_manager.get_drillings_by_project(self.current_project_id)
                            points = [(d.id, d.point_code, d.x_coordinate, d.y_coordinate, d.elevation) for d in drillings]
                            print(f"[DEBUG] 方式3获取到 {len(points) if points else 0} 个点")
                        elif hasattr(self.business_manager.drilling_manager, 'get_all_drillings'):
                            print(f"[DEBUG] 使用drilling_manager.get_all_drillings获取")
                            drillings = self.business_manager.drilling_manager.get_all_drillings()
                            points = [(d.id, d.point_code, d.x_coordinate, d.y_coordinate, d.elevation) for d in drillings]
                            print(f"[DEBUG] 方式3获取到 {len(points) if points else 0} 个点")
                    except Exception as e:
                        print(f"[DEBUG] 方式3获取勘探点失败: {str(e)}")
                
                # 方式4: 尝试直接从数据库获取
                if not points:
                    try:
                        print(f"[DEBUG] 尝试直接从数据库获取")
                        db_path = "D:/1/Geotech/data/geot.db"
                        conn = sqlite3.connect(db_path)
                        cursor = conn.cursor()
                        if self.current_project_id:
                            cursor.execute("SELECT id, point_code, x_coordinate, y_coordinate, elevation FROM drilling_points WHERE project_id = ? ORDER BY point_code", (self.current_project_id,))
                        else:
                            cursor.execute("SELECT id, point_code, x_coordinate, y_coordinate, elevation FROM drilling_points ORDER BY point_code")
                        points = cursor.fetchall()
                        conn.close()
                        print(f"[DEBUG] 方式4获取到 {len(points)} 个点")
                    except Exception as e:
                        print(f"[DEBUG] 方式4获取勘探点失败: {str(e)}")
                        self.available_points_list.addItem("无法获取勘探点数据")
                        return
            
            print(f"[DEBUG] 查询结果类型: {type(points)}")
            print(f"[DEBUG] 查询结果数量: {len(points) if points else 0}")
            
            if not points:
                print(f"[DEBUG] 当前项目下没有勘探点数据")
                self.available_points_list.addItem("当前项目下没有勘探点数据")
                return
            
            print(f"[DEBUG] 查询结果示例: {points[0]}")
            
            for point in points:
                # 处理不同格式的返回数据
                if isinstance(point, dict):
                    print(f"[DEBUG] 点数据是字典格式")
                    point_id = point.get('id', 0)
                    point_code = point.get('point_code', f"未命名点{point_id}")
                    x = point.get('x_coordinate', 0.0)
                    y = point.get('y_coordinate', 0.0)
                    elevation = point.get('elevation', 0.0)
                else:  # tuple or list
                    print(f"[DEBUG] 点数据是元组格式")
                    point_id = point[0]
                    point_code = point[1]
                    x = point[2]
                    y = point[3]
                    elevation = point[4] if len(point) > 4 else 0.0
                
                print(f"[DEBUG] 处理点: ID={point_id}, 编号={point_code}, X={x}, Y={y}, 高程={elevation}")
                
                item = QListWidgetItem(f"{point_code} (X:{x}, Y:{y}, 高程:{elevation})")
                item.setData(Qt.UserRole, {
                    'id': point_id,
                    'point_code': point_code,
                    'x': x,
                    'y': y
                })
                self.available_points_list.addItem(item)
                print(f"[DEBUG] 点已添加到列表")
            
            print(f"[DEBUG] 可用勘探点加载完成，共加载了 {len(points)} 个点")
            
        except Exception as e:
            print(f"[DEBUG] 加载可用勘探点失败: {str(e)}")
            # 只在控制台显示错误，不弹窗，避免影响用户体验
            print(f"[ERROR] 加载可用勘探点失败: {str(e)}")
            # 添加错误信息到列表，方便调试
            self.available_points_list.addItem(f"加载失败: {str(e)}")
    
    def add_point(self):
        """添加选中的勘探点到已选列表"""
        current_item = self.available_points_list.currentItem()
        if not current_item:
            return
        
        point_data = current_item.data(Qt.UserRole)
        
        # 检查是否已添加
        for i in range(self.selected_points_list.count()):
            existing_item = self.selected_points_list.item(i)
            existing_data = existing_item.data(Qt.UserRole)
            if existing_data['id'] == point_data['id']:
                QMessageBox.warning(self, "警告", "该勘探点已添加")
                return
        
        # 添加到已选列表
        item = QListWidgetItem(f"{point_data['point_code']} (X:{point_data['x']}, Y:{point_data['y']})")
        item.setData(Qt.UserRole, point_data)
        self.selected_points_list.addItem(item)
        
        # 更新已选点列表
        self.update_selected_points()
        # 更新点间距表格
        self.update_spacing_table()
        # 更新剖面方向
        self.update_direction()
    
    def remove_point(self):
        """从已选列表中移除选中的勘探点"""
        current_row = self.selected_points_list.currentRow()
        if current_row < 0:
            return
        
        self.selected_points_list.takeItem(current_row)
        
        # 更新已选点列表
        self.update_selected_points()
        # 更新点间距表格
        self.update_spacing_table()
        # 更新剖面方向
        self.update_direction()
    
    def move_point_up(self):
        """将选中的勘探点上移"""
        current_row = self.selected_points_list.currentRow()
        if current_row <= 0:
            return
        
        item = self.selected_points_list.takeItem(current_row)
        self.selected_points_list.insertItem(current_row - 1, item)
        self.selected_points_list.setCurrentRow(current_row - 1)
        
        # 更新已选点列表
        self.update_selected_points()
        # 更新点间距表格
        self.update_spacing_table()
        # 更新剖面方向
        self.update_direction()
    
    def move_point_down(self):
        """将选中的勘探点下移"""
        current_row = self.selected_points_list.currentRow()
        if current_row < 0 or current_row >= self.selected_points_list.count() - 1:
            return
        
        item = self.selected_points_list.takeItem(current_row)
        self.selected_points_list.insertItem(current_row + 1, item)
        self.selected_points_list.setCurrentRow(current_row + 1)
        
        # 更新已选点列表
        self.update_selected_points()
        # 更新点间距表格
        self.update_spacing_table()
        # 更新剖面方向
        self.update_direction()
    
    def update_selected_points(self):
        """更新已选点列表数据"""
        self.selected_points = []
        for i in range(self.selected_points_list.count()):
            item = self.selected_points_list.item(i)
            point_data = item.data(Qt.UserRole)
            self.selected_points.append(point_data)
    
    def update_spacing_table(self):
        """更新点间距表格"""
        # 清空表格
        self.spacing_table.setRowCount(0)
        
        if len(self.selected_points) < 2:
            return
        
        # 设置行数
        self.spacing_table.setRowCount(len(self.selected_points) - 1)
        
        # 填充数据
        for i in range(len(self.selected_points) - 1):
            start_point = self.selected_points[i]
            end_point = self.selected_points[i + 1]
            
            # 起点和终点
            self.spacing_table.setItem(i, 0, QTableWidgetItem(start_point['point_code']))
            self.spacing_table.setItem(i, 1, QTableWidgetItem(end_point['point_code']))
            
            # 间距输入框
            spacing_item = QTableWidgetItem()
            # 如果有点间距数据，使用已有的，否则使用0.0
            if i < len(self.point_spacings):
                spacing_item.setText(str(self.point_spacings[i]))
            else:
                spacing_item.setText("0.0")
            self.spacing_table.setItem(i, 2, spacing_item)
    
    def update_direction(self):
        """根据起点和终点计算剖面方向"""
        if len(self.selected_points) < 2:
            self.profile_direction_edit.setText("")
            return
        
        start_point = self.selected_points[0]
        end_point = self.selected_points[-1]
        
        # 计算方向角
        delta_x = end_point['x'] - start_point['x']
        delta_y = end_point['y'] - start_point['y']
        
        import math
        angle = math.atan2(delta_y, delta_x) * 180 / math.pi
        
        # 转换为方向描述
        if -22.5 <= angle < 22.5:
            direction = "东"
        elif 22.5 <= angle < 67.5:
            direction = "东北"
        elif 67.5 <= angle < 112.5:
            direction = "北"
        elif 112.5 <= angle < 157.5:
            direction = "西北"
        elif 157.5 <= angle < 180 or -180 <= angle < -157.5:
            direction = "西"
        elif -157.5 <= angle < -112.5:
            direction = "西南"
        elif -112.5 <= angle < -67.5:
            direction = "南"
        elif -67.5 <= angle < -22.5:
            direction = "东南"
        else:
            direction = "东"
        
        self.profile_direction_edit.setText(direction)
    
    def calculate_spacings(self):
        """自动计算所有点间距"""
        if len(self.selected_points) < 2:
            QMessageBox.warning(self, "警告", "至少需要2个勘探点才能计算间距")
            return
        
        import math
        
        self.point_spacings = []
        for i in range(len(self.selected_points) - 1):
            start_point = self.selected_points[i]
            end_point = self.selected_points[i + 1]
            
            # 计算两点之间的距离
            delta_x = end_point['x'] - start_point['x']
            delta_y = end_point['y'] - start_point['y']
            distance = math.sqrt(delta_x ** 2 + delta_y ** 2)
            self.point_spacings.append(round(distance, 2))
        
        # 更新点间距表格
        self.update_spacing_table()
    
    def clear_spacings(self):
        """清空所有点间距"""
        self.point_spacings = []
        self.update_spacing_table()
    
    def get_point_spacings(self):
        """获取点间距数据"""
        spacings = []
        for i in range(self.spacing_table.rowCount()):
            spacing_item = self.spacing_table.item(i, 2)
            if spacing_item:
                try:
                    spacing = float(spacing_item.text())
                    spacings.append(spacing)
                except ValueError:
                    spacings.append(0.0)
            else:
                spacings.append(0.0)
        return spacings
    
    def load_profile_data(self):
        """加载剖面线数据"""
        try:
            query = "SELECT * FROM profiles WHERE profile_code = ? AND project_id = ?"
            result = self.business_manager.db_manager.execute_query(query, (self.profile_code, self.current_project_id))
            
            if result:
                profile = result[0]
                
                # 处理不同格式的返回数据
                if isinstance(profile, dict):
                    self.profile_code_edit.setText(profile.get('profile_code', ''))
                    self.profile_direction_edit.setText(profile.get('profile_direction', ''))
                    drilling_points_str = profile.get('drilling_points', '')
                    point_spacing_str = profile.get('point_spacing', '')
                else:  # tuple or list
                    self.profile_code_edit.setText(profile[1])
                    self.profile_direction_edit.setText(profile[2] if profile[2] else "")
                    drilling_points_str = profile[3]
                    point_spacing_str = profile[4] if profile[4] else ""
                
                # 解析勘探点
                if drilling_points_str:
                    # 旧格式：[id1, id2, ...]，新格式：point_code1,point_code2,...
                    if drilling_points_str.startswith('[') and drilling_points_str.endswith(']'):
                        # 旧格式，转换为点编号列表
                        drilling_point_ids = eval(drilling_points_str)
                        # 查询点编号
                        placeholders = ','.join(['?'] * len(drilling_point_ids))
                        query = f"""
                            SELECT id, point_code, x_coordinate, y_coordinate 
                            FROM drilling_points 
                            WHERE id IN ({placeholders})
                        """
                        points = self.business_manager.db_manager.execute_query(query, drilling_point_ids)
                        
                        # 构建点数据字典
                        point_dict = {}
                        for point in points:
                            if isinstance(point, dict):
                                point_id = point.get('id')
                                point_dict[point_id] = {
                                    'id': point_id,
                                    'point_code': point.get('point_code'),
                                    'x': point.get('x_coordinate'),
                                    'y': point.get('y_coordinate')
                                }
                            else:
                                point_id = point[0]
                                point_dict[point_id] = {
                                    'id': point_id,
                                    'point_code': point[1],
                                    'x': point[2],
                                    'y': point[3]
                                }
                        
                        # 按顺序添加到已选列表
                        for point_id in drilling_point_ids:
                            if point_id in point_dict:
                                point_data = point_dict[point_id]
                                item = QListWidgetItem(f"{point_data['point_code']} (X:{point_data['x']}, Y:{point_data['y']})")
                                item.setData(Qt.UserRole, point_data)
                                self.selected_points_list.addItem(item)
                    else:
                        # 新格式：point_code1,point_code2,...
                        point_codes = [pc.strip() for pc in drilling_points_str.split(',') if pc.strip()]
                        # 查询点信息
                        placeholders = ','.join(['?'] * len(point_codes))
                        query = f"""
                            SELECT id, point_code, x_coordinate, y_coordinate 
                            FROM drilling_points 
                            WHERE point_code IN ({placeholders}) AND project_id = ?
                        """
                        points = self.business_manager.db_manager.execute_query(
                            query, point_codes + [self.current_project_id]
                        )
                        
                        # 构建点数据字典
                        point_dict = {}
                        for point in points:
                            if isinstance(point, dict):
                                point_code = point.get('point_code')
                                point_dict[point_code] = {
                                    'id': point.get('id'),
                                    'point_code': point_code,
                                    'x': point.get('x_coordinate'),
                                    'y': point.get('y_coordinate')
                                }
                            else:
                                point_code = point[1]
                                point_dict[point_code] = {
                                    'id': point[0],
                                    'point_code': point_code,
                                    'x': point[2],
                                    'y': point[3]
                                }
                        
                        # 按顺序添加到已选列表
                        for point_code in point_codes:
                            if point_code in point_dict:
                                point_data = point_dict[point_code]
                                item = QListWidgetItem(f"{point_data['point_code']} (X:{point_data['x']}, Y:{point_data['y']})")
                                item.setData(Qt.UserRole, point_data)
                                self.selected_points_list.addItem(item)
                
                # 解析点间距
                if point_spacing_str:
                    # 旧格式：单个数值，新格式：spacing1,spacing2,...
                    if ',' in point_spacing_str:
                        # 新格式
                        self.point_spacings = [float(s.strip()) for s in point_spacing_str.split(',') if s.strip()]
                    else:
                        # 旧格式，转换为列表
                        try:
                            spacing = float(point_spacing_str)
                            self.point_spacings = [spacing] * (self.selected_points_list.count() - 1)
                        except ValueError:
                            self.point_spacings = []
                
                # 更新已选点列表
                self.update_selected_points()
                # 更新点间距表格
                self.update_spacing_table()
        except Exception as e:
            QMessageBox.warning(self, "错误", f"加载剖面线数据失败: {str(e)}")
    
    def save_profile(self):
        """保存剖面线数据"""
        try:
            profile_code = self.profile_code_edit.text().strip()
            
            if not profile_code:
                QMessageBox.warning(self, "警告", "剖面编号为必填项")
                return
            
            # 获取已选勘探点
            self.update_selected_points()
            if len(self.selected_points) < 2:
                QMessageBox.warning(self, "警告", "至少需要选择2个勘探点")
                return
            
            # 获取点间距
            point_spacings = self.get_point_spacings()
            
            # 准备数据
            # 勘探点：按顺序排列的点编号，用逗号分隔
            drilling_points_str = ','.join([point['point_code'] for point in self.selected_points])
            
            # 点间距：按顺序排列的间距，用逗号分隔
            point_spacing_str = ','.join([str(spacing) for spacing in point_spacings])
            
            # 剖面方向
            profile_direction = self.profile_direction_edit.text().strip()
            
            if self.profile_code:
                # 更新现有剖面线
                query = """
                    UPDATE profiles 
                    SET profile_code = ?, profile_direction = ?, drilling_points = ?, point_spacing = ?, updated_at = datetime('now') 
                    WHERE profile_code = ? AND project_id = ?
                """
                self.business_manager.db_manager.execute_query(
                    query, (profile_code, profile_direction, drilling_points_str, point_spacing_str, 
                           self.profile_code, self.current_project_id)
                )
            else:
                # 添加新剖面线
                query = """
                    INSERT INTO profiles (project_id, profile_code, profile_direction, 
                                        drilling_points, point_spacing, created_at, updated_at) 
                    VALUES (?, ?, ?, ?, ?, datetime('now'), datetime('now'))
                """
                self.business_manager.db_manager.execute_query(
                    query, (self.current_project_id, profile_code, profile_direction, 
                           drilling_points_str, point_spacing_str)
                )
            
            self.accept()
        except Exception as e:
            QMessageBox.warning(self, "错误", f"保存剖面线数据失败: {str(e)}")


    def add_profile_line(self):
        """添加剖面图"""
        dialog = ProfileLineDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            self.load_profile_lines()
    
    def edit_profile_line(self):
        """编辑剖面图"""
        current_row = self.profile_lines_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "警告", "请选择要编辑的剖面图")
            return
        
        profile_code = self.profile_lines_table.item(current_row, 0).text()
        dialog = ProfileLineDialog(self, profile_code)
        if dialog.exec_() == QDialog.Accepted:
            self.load_profile_lines()
    
    def delete_profile_line(self):
        """删除剖面图"""
        current_row = self.profile_lines_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "警告", "请选择要删除的剖面图")
            return
        
        profile_code = self.profile_lines_table.item(current_row, 0).text()
        
        reply = QMessageBox.question(
            self, "确认删除", 
            f"确定要删除剖面图 '{profile_code}' 吗？",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                # 先获取剖面线ID
                profile_query = "SELECT id FROM profile_lines WHERE profile_name = ? AND project_id = ?"
                profile_result = self.business_manager.db_manager.execute_query(profile_query, (profile_code, self.current_project_id))
                
                if profile_result:
                    profile_id = profile_result[0][0] if isinstance(profile_result[0], (list, tuple)) else profile_result[0]['id']
                    
                    # 先删除关联的勘探点
                    delete_relation_query = "DELETE FROM profile_drilling_points WHERE profile_id = ?"
                    self.business_manager.db_manager.execute_update(delete_relation_query, (profile_id,))
                    
                    # 再删除剖面线
                    delete_profile_query = "DELETE FROM profile_lines WHERE id = ? AND project_id = ?"
                    self.business_manager.db_manager.execute_update(delete_profile_query, (profile_id, self.current_project_id))
                    
                    self.load_profile_lines()
                    QMessageBox.information(self, "成功", "剖面图删除成功")
                else:
                    QMessageBox.warning(self, "错误", f"未找到剖面图: {profile_code}")
            except Exception as e:
                logger.error(f"删除剖面图失败: {str(e)}")
                QMessageBox.warning(self, "错误", f"删除剖面图失败: {str(e)}")
    

    
    def set_current_tab(self, tab_name):
        """
        设置当前显示的选项卡
        
        Args:
            tab_name: 选项卡名称（"标准地层库"、"勘探点地层数据"、"剖面图数据"）
        """
        try:
            # 根据选项卡名称设置当前选项卡
            if tab_name == "地层列表":
                # 地层列表对应标准地层库
                self.tab_widget.setCurrentIndex(0)
            elif tab_name == "标准地层库":
                self.tab_widget.setCurrentIndex(0)
            elif tab_name == "勘探点地层数据":
                self.tab_widget.setCurrentIndex(1)
            elif tab_name == "剖面图数据":
                self.tab_widget.setCurrentIndex(2)
            else:
                # 默认显示第一个选项卡
                self.tab_widget.setCurrentIndex(0)
            
            logger.info(f"已切换到选项卡: {tab_name}")
            
        except Exception as e:
            logger.error(f"设置选项卡失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"切换选项卡失败: {str(e)}")
    
    def on_profile_selected(self, selected, deselected):
        """
        剖面线选择事件处理
        
        Args:
            selected: 选中的项目
            deselected: 取消选中的项目
        """
        try:
            # 获取选中的行
            selected_rows = self.profile_lines_table.selectionModel().selectedRows()
            if not selected_rows:
                return
            
            current_row = selected_rows[0].row()
            profile_code = self.profile_lines_table.item(current_row, 0).text()
            
            # 加载关联的勘探点数据
            self.load_profile_drilling_points(profile_code)
        except Exception as e:
            logger.error(f"处理剖面线选择事件失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"处理剖面线选择事件失败: {str(e)}")
    
    def load_profile_drilling_points(self, profile_code):
        """
        加载剖面线关联的勘探点数据
        
        Args:
            profile_code: 剖面线编号
        """
        try:
            # 清空表格
            self.profile_drilling_points_table.setRowCount(0)
            
            if not profile_code or not self.business_manager:
                return
            
            # 查询剖面线ID
            profile_query = """
                SELECT id FROM profile_lines 
                WHERE profile_name = ? AND project_id = ?
            """
            profile_result = self.business_manager.db_manager.execute_query(
                profile_query, (profile_code, self.current_project_id)
            )
            
            if not profile_result:
                logger.info(f"未找到剖面线: {profile_code}")
                return
            
            # 处理不同格式的返回结果
            if isinstance(profile_result[0], (list, tuple)):
                profile_id = profile_result[0][0]
            else:
                profile_id = profile_result[0]['id']
            
            # 查询关联的勘探点，按order_index排序
            points_query = """
                SELECT dp.id, dp.point_code, dp.x_coordinate, dp.y_coordinate, dp.elevation, dp.final_depth
                FROM profile_drilling_points pdp
                JOIN drilling_points dp ON pdp.drilling_point_id = dp.id
                WHERE pdp.profile_id = ?
                ORDER BY pdp.order_index
            """
            points_result = self.business_manager.db_manager.execute_query(
                points_query, (profile_id,)
            )
            
            # 填充数据
            loaded_count = 0
            if points_result:
                for row_idx, point_data in enumerate(points_result):
                    self.profile_drilling_points_table.insertRow(row_idx)
                    
                    # 处理不同格式的返回结果
                    if isinstance(point_data, dict):
                        # 如果是字典格式，按顺序获取值
                        values = [
                            point_data.get('id', ''),
                            point_data.get('point_code', ''),
                            point_data.get('x_coordinate', ''),
                            point_data.get('y_coordinate', ''),
                            point_data.get('elevation', ''),
                            point_data.get('final_depth', '')
                        ]
                    else:
                        # 如果是元组或列表格式，直接使用
                        values = point_data
                    
                    # 填充表格
                    for col_idx, value in enumerate(values):
                        item = QTableWidgetItem(str(value) if value is not None else "")
                        self.profile_drilling_points_table.setItem(row_idx, col_idx, item)
                    loaded_count += 1
            
            logger.info(f"加载了 {loaded_count} 个关联勘探点")
        except Exception as e:
            logger.error(f"加载剖面线关联勘探点数据失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"加载剖面线关联勘探点数据失败: {str(e)}")
    
    def add_profile_point(self):
        """
        添加关联勘探点
        """
        try:
            # 获取选中的剖面线
            selected_rows = self.profile_lines_table.selectionModel().selectedRows()
            if not selected_rows:
                QMessageBox.warning(self, "警告", "请先选择一个剖面线")
                return
            
            current_row = selected_rows[0].row()
            profile_code = self.profile_lines_table.item(current_row, 0).text()
            
            # 查询剖面线ID
            profile_query = """
                SELECT id FROM profile_lines 
                WHERE profile_name = ? AND project_id = ?
            """
            profile_result = self.business_manager.db_manager.execute_query(profile_query, (profile_code, self.current_project_id))
            
            if not profile_result or not profile_result:
                QMessageBox.warning(self, "错误", f"未找到剖面线: {profile_code}")
                return
            
            profile_id = profile_result[0][0] if isinstance(profile_result[0], (list, tuple)) else profile_result[0]['id']
            
            # 创建选择勘探点的对话框
            from PyQt5.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QListWidget, QPushButton, QLabel
            
            dialog = QDialog(self)
            dialog.setWindowTitle("选择勘探点")
            dialog.resize(600, 400)
            
            layout = QVBoxLayout(dialog)
            
            # 勘探点列表
            layout.addWidget(QLabel("请选择要关联的勘探点:"))
            drilling_points_list = QListWidget()
            
            # 加载当前项目的所有勘探点
            query = """
                SELECT id, point_code, x_coordinate, y_coordinate, elevation
                FROM drilling_points
                WHERE project_id = ?
                ORDER BY point_code
            """
            drilling_points = self.business_manager.db_manager.execute_query(query, (self.current_project_id,))
            
            for point in drilling_points:
                if isinstance(point, dict):
                    point_id = point.get('id', 0)
                    point_code = point.get('point_code', '')
                    x = point.get('x_coordinate', 0.0)
                    y = point.get('y_coordinate', 0.0)
                    elevation = point.get('elevation', 0.0)
                else:
                    point_id, point_code, x, y, elevation = point
                item_text = f"{point_code} (X:{x}, Y:{y}, 高程:{elevation})"
                item = QListWidgetItem(item_text)
                item.setData(Qt.UserRole, point_id)
                drilling_points_list.addItem(item)
            
            layout.addWidget(drilling_points_list)
            
            # 按钮布局
            button_layout = QHBoxLayout()
            ok_btn = QPushButton("确定")
            cancel_btn = QPushButton("取消")
            button_layout.addWidget(ok_btn)
            button_layout.addWidget(cancel_btn)
            button_layout.addStretch()
            layout.addLayout(button_layout)
            
            # 连接信号
            ok_btn.clicked.connect(dialog.accept)
            cancel_btn.clicked.connect(dialog.reject)
            
            if dialog.exec_() == QDialog.Accepted:
                # 获取选中的勘探点
                selected_items = drilling_points_list.selectedItems()
                if not selected_items:
                    QMessageBox.warning(self, "警告", "请选择至少一个勘探点")
                    return
                
                # 获取当前剖面线的关联勘探点
                existing_query = """
                    SELECT drilling_point_id FROM profile_drilling_points 
                    WHERE profile_id = ?
                """
                existing_points = self.business_manager.db_manager.execute_query(existing_query, (profile_id,))
                existing_point_ids = [p[0] if isinstance(p, (list, tuple)) else p['drilling_point_id'] for p in existing_points]
                
                # 添加新的关联勘探点
                added_count = 0
                for item in selected_items:
                    point_id = item.data(Qt.UserRole)
                    if point_id not in existing_point_ids:
                        # 计算到剖面线的距离（这里简化为0.0，实际应该计算）
                        distance_to_line = 0.0
                        # 使用业务管理器方法添加关联
                        result = self.business_manager.add_profile_drilling_point(profile_id, point_id, distance_to_line, len(existing_point_ids) + added_count)
                        if result:
                            added_count += 1
                
                # 重新加载数据
                self.load_profile_lines()
                self.load_profile_drilling_points(profile_code)
                
                if added_count > 0:
                    QMessageBox.information(self, "成功", f"成功添加 {added_count} 个关联勘探点")
                else:
                    QMessageBox.information(self, "提示", "所有选中的勘探点已关联到该剖面线")
        except Exception as e:
            logger.error(f"添加关联勘探点失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"添加关联勘探点失败: {str(e)}")
    
    def delete_profile_point(self):
        """
        删除关联勘探点
        """
        try:
            # 获取选中的剖面线
            selected_profile_rows = self.profile_lines_table.selectionModel().selectedRows()
            if not selected_profile_rows:
                QMessageBox.warning(self, "警告", "请先选择一个剖面线")
                return
            
            current_profile_row = selected_profile_rows[0].row()
            profile_code = self.profile_lines_table.item(current_profile_row, 0).text()
            
            # 查询剖面线ID
            profile_query = """
                SELECT id FROM profile_lines 
                WHERE profile_name = ? AND project_id = ?
            """
            profile_result = self.business_manager.db_manager.execute_query(profile_query, (profile_code, self.current_project_id))
            
            if not profile_result or not profile_result:
                QMessageBox.warning(self, "错误", f"未找到剖面线: {profile_code}")
                return
            
            profile_id = profile_result[0][0] if isinstance(profile_result[0], (list, tuple)) else profile_result[0]['id']
            
            # 获取选中的关联勘探点
            selected_point_rows = self.profile_drilling_points_table.selectionModel().selectedRows()
            if not selected_point_rows:
                QMessageBox.warning(self, "警告", "请先选择要删除的关联勘探点")
                return
            
            # 确认删除
            reply = QMessageBox.question(
                self, "确认删除", 
                f"确定要删除选中的关联勘探点吗？",
                QMessageBox.Yes | QMessageBox.No
            )
            
            if reply != QMessageBox.Yes:
                return
            
            # 删除选中的关联勘探点
            deleted_count = 0
            for selected_row in selected_point_rows:
                current_point_row = selected_row.row()
                drilling_point_id = int(self.profile_drilling_points_table.item(current_point_row, 0).text())
                
                # 删除关联记录
                delete_query = "DELETE FROM profile_drilling_points WHERE profile_id = ? AND drilling_point_id = ?"
                result = self.business_manager.db_manager.execute_update(delete_query, (profile_id, drilling_point_id))
                if result:
                    deleted_count += 1
            
            # 重新加载数据
            self.load_profile_lines()
            self.load_profile_drilling_points(profile_code)
            
            if deleted_count > 0:
                QMessageBox.information(self, "成功", f"成功删除 {deleted_count} 个关联勘探点")
            else:
                QMessageBox.warning(self, "错误", "删除关联勘探点失败")
        except Exception as e:
            logger.error(f"删除关联勘探点失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"删除关联勘探点失败: {str(e)}")


class StandardStratumDialog(QDialog):
    """标准地层编辑对话框 - 表格输入版本"""
    
    def __init__(self, parent=None, stratum_id=None):
        super().__init__(parent)
        self.stratum_id = stratum_id
        self.business_manager = parent.business_manager if parent else None
        self.init_ui()
        
        if stratum_id:
            self.load_stratum_data()
        else:
            # 添加一行空数据
            self.add_row()
    
    def init_ui(self):
        """初始化对话框界面"""
        self.setWindowTitle("标准地层编辑" if self.stratum_id else "添加标准地层")
        self.resize(1000, 500)
        
        layout = QVBoxLayout(self)
        
        # 表格布局
        table_layout = QHBoxLayout()
        
        # 创建表格 - 使用standard_layer_info表的字段
        self.strata_table = QTableWidget()
        self.strata_table.setColumnCount(14)
        self.strata_table.setHorizontalHeaderLabels([
            "标准层ID", "标准层代号", "标准层名称", "地层分类", "成因类型", "地层时代", 
            "密度", "湿度", "状态", "夹杂物", "风化程度", 
            "描述", "项目ID", "标准层标准ID"
        ])
        
        # 设置表格属性
        self.strata_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.strata_table.setSelectionMode(QTableWidget.SingleSelection)
        self.strata_table.setAlternatingRowColors(True)
        self.strata_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.strata_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.strata_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        
        # 隐藏不需要显示的列
        self.strata_table.setColumnHidden(0, True)  # 隐藏标准层ID
        self.strata_table.setColumnHidden(11, True)  # 隐藏项目ID
        self.strata_table.setColumnHidden(12, True)  # 隐藏标准层标准ID
        
        # 连接信号
        self.strata_table.cellDoubleClicked.connect(self.copy_previous_row)
        self.strata_table.cellDoubleClicked.connect(self.on_cell_double_clicked)
        
        table_layout.addWidget(self.strata_table)
        
        # 存储地层分类数据，用于下拉框和自动填充
        self.layer_classification_data = []
        self.load_layer_classification_data()
        
        # 操作按钮
        button_layout = QVBoxLayout()
        
        self.add_row_btn = QPushButton("添加行")
        self.add_row_btn.clicked.connect(self.add_row)
        button_layout.addWidget(self.add_row_btn)
        
        self.delete_row_btn = QPushButton("删除行")
        self.delete_row_btn.clicked.connect(self.delete_row)
        button_layout.addWidget(self.delete_row_btn)
        
        button_layout.addStretch()
        table_layout.addLayout(button_layout)
        
        layout.addLayout(table_layout)
        
        # 底部按钮
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
    
    def add_row(self):
        """添加新行"""
        row_count = self.strata_table.rowCount()
        self.strata_table.insertRow(row_count)
        
        # 设置序号（使用行号+1）
        # self.strata_table.setItem(row_count, 0, QTableWidgetItem(str(row_count + 1)))
        
        # 如果有上一行，复制上一行的数据
        if row_count > 0:
            self.copy_row_data(row_count - 1, row_count)
    
    def delete_row(self):
        """删除当前选中行"""
        current_row = self.strata_table.currentRow()
        if current_row >= 0:
            self.strata_table.removeRow(current_row)
    
    def copy_previous_row(self, row, column):
        """双击单元格复制上一行数据"""
        if row > 0:
            self.copy_row_data(row - 1, row)
    
    def copy_row_data(self, source_row, target_row):
        """复制行数据"""
        for col_idx in range(1, self.strata_table.columnCount()):
            source_item = self.strata_table.item(source_row, col_idx)
            if source_item:
                target_item = QTableWidgetItem(source_item.text())
                self.strata_table.setItem(target_row, col_idx, target_item)
    
    def load_layer_classification_data(self):
        """
        加载地层分类数据，用于下拉框和自动填充
        """
        try:
            if self.business_manager and hasattr(self.business_manager, 'db_manager'):
                query = "SELECT layer_name, layer_type FROM layer_classification ORDER BY layer_name"
                self.layer_classification_data = self.business_manager.db_manager.execute_query(query)
                logger.info(f"加载了 {len(self.layer_classification_data)} 条地层分类数据")
        except Exception as e:
            logger.error(f"加载地层分类数据失败: {str(e)}")
    
    def on_cell_double_clicked(self, row, column):
        """
        处理单元格双击事件，为地层属性列创建下拉框编辑器
        """
        # 移除当前单元格的编辑器（如果有）
        if self.strata_table.cellWidget(row, column):
            self.strata_table.removeCellWidget(row, column)
        
        from PyQt5.QtWidgets import QComboBox
        combo_box = QComboBox()
        
        # 根据不同列设置不同的下拉选项
        if column == 4:  # 成因类型列
            # 设置地层成因选项映射（显示文本: 存储值）
            genesis_options = {
                "人工填土 (ml)": "ml",
                "植物层 (pd)": "pd",
                "冲积层 (al)": "al",
                "冲洪积 (ap+pl)": "ap+pl",
                "洪积层 (pl)": "pl",
                "坡积层 (dl)": "dl",
                "残积层 (el)": "el",
                "风积层 (eol)": "eol",
                "湖积层 (l)": "l",
                "海相沉积层 (m)": "m",
                "冰积层 (gl)": "gl",
                "火山堆积层 (b)": "b",
                "化学堆积物 (ch)": "ch",
                "生物堆积物 (o)": "o",
                "成因不明沉积 (pr)": "pr"
            }
            combo_box.addItems(list(genesis_options.keys()))
            
            # 获取当前值并设置为默认选择
            current_value = ""
            current_item = self.strata_table.item(row, column)
            if current_item:
                current_value = current_item.text()
            # 根据当前存储值找到对应的显示文本
            display_text = ""
            for text, value in genesis_options.items():
                if value == current_value:
                    display_text = text
                    break
            if display_text:
                combo_box.setCurrentText(display_text)
            
            # 连接下拉框选择变化信号
            combo_box.currentTextChanged.connect(lambda text, r=row, c=column: self.on_genesis_type_changed(r, c, text, genesis_options))
        elif column == 5:  # 地层时代列
            # 设置地层时代选项
            epoch_options = ["Q41", "Q42", "Q4", "Q32", "Q3", "Q2", "Q1", "N2", "N1", "E3", "E2", "E1", "M"]
            combo_box.addItems(epoch_options)
            
            # 获取当前值并设置为默认选择
            current_value = ""
            current_item = self.strata_table.item(row, column)
            if current_item:
                current_value = current_item.text()
            if current_value in epoch_options:
                combo_box.setCurrentText(current_value)
            
            # 连接下拉框选择变化信号
            combo_box.currentTextChanged.connect(lambda text, r=row, c=column: self.on_stratum_epoch_changed(r, c, text))
        elif column == 7:  # 湿度列
            # 设置湿度选项
            moisture_options = ["稍湿", "湿", "很湿"]
            combo_box.addItems(moisture_options)
            
            # 获取当前值并设置为默认选择
            current_value = ""
            current_item = self.strata_table.item(row, column)
            if current_item:
                current_value = current_item.text()
            if current_value in moisture_options:
                combo_box.setCurrentText(current_value)
            
            # 连接下拉框选择变化信号
            combo_box.currentTextChanged.connect(lambda text, r=row, c=column: self.on_attribute_changed(r, c, text))
        elif column == 8:  # 状态列
            # 设置状态选项
            state_options = ["硬塑", "可塑", "软塑", "流塑"]
            combo_box.addItems(state_options)
            
            # 获取当前值并设置为默认选择
            current_value = ""
            current_item = self.strata_table.item(row, column)
            if current_item:
                current_value = current_item.text()
            if current_value in state_options:
                combo_box.setCurrentText(current_value)
            
            # 连接下拉框选择变化信号
            combo_box.currentTextChanged.connect(lambda text, r=row, c=column: self.on_attribute_changed(r, c, text))
        elif column == 10:  # 风化程度列
            # 设置风化程度选项
            weathering_options = ["强风化", "中等风化", "微风化", "为风化"]
            combo_box.addItems(weathering_options)
            
            # 获取当前值并设置为默认选择
            current_value = ""
            current_item = self.strata_table.item(row, column)
            if current_item:
                current_value = current_item.text()
            if current_value in weathering_options:
                combo_box.setCurrentText(current_value)
            
            # 连接下拉框选择变化信号
            combo_box.currentTextChanged.connect(lambda text, r=row, c=column: self.on_attribute_changed(r, c, text))
        else:
            return  # 其他列不处理
        
        # 将下拉框添加到单元格
        self.strata_table.setCellWidget(row, column, combo_box)
    
    def on_genesis_type_changed(self, row, column, text, genesis_options):
        """
        当地层成因下拉框选择变化时，更新单元格内容
        """
        # 获取对应的存储值
        stored_value = genesis_options.get(text, text)
        # 设置单元格内容
        self.strata_table.setItem(row, column, QTableWidgetItem(stored_value))
        
        # 移除单元格编辑器
        if self.strata_table.cellWidget(row, column):
            self.strata_table.removeCellWidget(row, column)
    
    def on_stratum_epoch_changed(self, row, column, text):
        """
        当地层时代下拉框选择变化时，更新单元格内容
        """
        # 设置单元格内容
        self.strata_table.setItem(row, column, QTableWidgetItem(text))
        
        # 移除单元格编辑器
        if self.strata_table.cellWidget(row, column):
            self.strata_table.removeCellWidget(row, column)
    
    def on_attribute_changed(self, row, column, text):
        """
        当地层属性下拉框选择变化时，更新单元格内容
        """
        # 设置单元格内容
        self.strata_table.setItem(row, column, QTableWidgetItem(text))
        
        # 移除单元格编辑器
        if self.strata_table.cellWidget(row, column):
            self.strata_table.removeCellWidget(row, column)
    
    def load_stratum_data(self):
        """加载地层数据"""
        try:
            if self.business_manager and self.stratum_id:
                # 从standard_strata表加载数据
                query = """
                    SELECT id, stratum_name, layer_type, genesis_type, stratum_epoch, 
                           density_degree, moisture, state, inclusions, weathering_degree, 
                           description_template, region
                    FROM standard_strata
                    WHERE id = ?
                """
                
                results = self.business_manager.db_manager.execute_query(query, (self.stratum_id,))
                
                # 清空表格
                self.strata_table.setRowCount(0)
                
                # 填充数据
                if results:
                    for row in results:
                        row_idx = self.strata_table.rowCount()
                        self.strata_table.insertRow(row_idx)
                        
                        # ID
                        self.strata_table.setItem(row_idx, 0, QTableWidgetItem(str(row.get('id', ''))))
                        # 标准层代号
                        self.strata_table.setItem(row_idx, 1, QTableWidgetItem(str(row.get('stratum_name', ''))))
                        # 标准层名称
                        self.strata_table.setItem(row_idx, 2, QTableWidgetItem(str(row.get('layer_type', ''))))
                        # 地层分类
                        self.strata_table.setItem(row_idx, 3, QTableWidgetItem(str(row.get('genesis_type', ''))))
                        # 成因类型
                        self.strata_table.setItem(row_idx, 4, QTableWidgetItem(str(row.get('stratum_epoch', ''))))
                        # 密度
                        self.strata_table.setItem(row_idx, 5, QTableWidgetItem(str(row.get('density_degree', ''))))
                        # 湿度
                        self.strata_table.setItem(row_idx, 6, QTableWidgetItem(str(row.get('moisture', ''))))
                        # 状态
                        self.strata_table.setItem(row_idx, 7, QTableWidgetItem(str(row.get('state', ''))))
                        # 夹杂物
                        self.strata_table.setItem(row_idx, 8, QTableWidgetItem(str(row.get('inclusions', ''))))
                        # 风化程度
                        self.strata_table.setItem(row_idx, 9, QTableWidgetItem(str(row.get('weathering_degree', ''))))
                        # 描述
                        self.strata_table.setItem(row_idx, 10, QTableWidgetItem(str(row.get('description_template', ''))))
                        # 项目ID（空值）
                        self.strata_table.setItem(row_idx, 11, QTableWidgetItem(""))
                        # 标准层标准ID（空值）
                        self.strata_table.setItem(row_idx, 12, QTableWidgetItem(""))

        except Exception as e:
            logger.error(f"加载地层数据失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"加载地层数据失败: {str(e)}")
    
    def accept(self):
        """保存地层数据"""
        try:
            # 遍历表格中的所有行
            for row_idx in range(self.strata_table.rowCount()):
                # 获取数据
                stratum_id_item = self.strata_table.item(row_idx, 0)
                stratum_id = int(stratum_id_item.text()) if stratum_id_item and stratum_id_item.text().strip() else None
                
                stratum_code_item = self.strata_table.item(row_idx, 1)
                stratum_code = stratum_code_item.text().strip() if stratum_code_item else ""
                
                stratum_name_item = self.strata_table.item(row_idx, 2)
                stratum_name = stratum_name_item.text().strip() if stratum_name_item else ""
                
                layer_type_item = self.strata_table.item(row_idx, 3)
                layer_type = layer_type_item.text().strip() if layer_type_item else ""
                
                genesis_type_item = self.strata_table.item(row_idx, 4)
                genesis_type = genesis_type_item.text().strip() if genesis_type_item else ""
                
                stratum_epoch_item = self.strata_table.item(row_idx, 5)
                stratum_epoch = stratum_epoch_item.text().strip() if stratum_epoch_item else ""
                
                density_degree_item = self.strata_table.item(row_idx, 6)
                density_degree = density_degree_item.text().strip() if density_degree_item else ""
                
                moisture_item = self.strata_table.item(row_idx, 7)
                moisture = moisture_item.text().strip() if moisture_item else ""
                
                state_item = self.strata_table.item(row_idx, 8)
                state = state_item.text().strip() if state_item else ""
                
                inclusions_item = self.strata_table.item(row_idx, 9)
                inclusions = inclusions_item.text().strip() if inclusions_item else ""
                
                weathering_degree_item = self.strata_table.item(row_idx, 10)
                weathering_degree = weathering_degree_item.text().strip() if weathering_degree_item else ""
                
                # 验证必填字段
                if not stratum_code:
                    QMessageBox.warning(self, "错误", f"第 {row_idx + 1} 行的标准层代号不能为空")
                    return
                
                if not stratum_name:
                    QMessageBox.warning(self, "错误", f"第 {row_idx + 1} 行的标准层名称不能为空")
                    return
                
                # 准备数据
                data = {
                    'stratum_code': stratum_code,
                    'stratum_name': stratum_name,
                    'layer_type': layer_type,
                    'genesis_type': genesis_type,
                    'stratum_epoch': stratum_epoch,
                    'density_degree': density_degree,
                    'moisture': moisture,
                    'state': state,
                    'inclusions': inclusions,
                    'weathering_degree': weathering_degree,
                    'description_template': ''  # 描述
                }
                
                if stratum_id:
                    # 更新现有地层
                    query = """
                        UPDATE standard_strata 
                        SET stratum_code=?, stratum_name=?, layer_type=?, genesis_type=?, stratum_epoch=?, 
                            density_degree=?, moisture=?, state=?, inclusions=?, weathering_degree=?, 
                            description_template=?, updated_at=CURRENT_TIMESTAMP
                        WHERE id=?
                    """
                    params = (
                        data['stratum_code'], data['stratum_name'], data['layer_type'], data['genesis_type'],
                        data['stratum_epoch'], data['density_degree'], data['moisture'], data['state'],
                        data['inclusions'], data['weathering_degree'], data['description_template'],
                        stratum_id
                    )
                else:
                    # 插入新地层
                    query = """
                        INSERT INTO standard_strata 
                        (stratum_code, stratum_name, layer_type, genesis_type, stratum_epoch, 
                         density_degree, moisture, state, inclusions, weathering_degree, 
                         description_template, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                    """
                    params = (
                        data['stratum_code'], data['stratum_name'], data['layer_type'], data['genesis_type'],
                        data['stratum_epoch'], data['density_degree'], data['moisture'], data['state'],
                        data['inclusions'], data['weathering_degree'], data['description_template']
                    )
                
                # 执行SQL语句
                self.business_manager.db_manager.execute_update(query, params)
            
            logger.info(f"保存标准地层数据成功")
            super().accept()
        
        except Exception as e:
            logger.error(f"保存标准地层数据失败: {str(e)}")
            import traceback
            traceback.print_exc()
            QMessageBox.warning(self, "错误", f"保存标准地层数据失败: {str(e)}")


class DrillingStratumDialog(QDialog):
    """勘探点地层数据编辑对话框"""
    
    def __init__(self, parent=None, drilling_point_id=None, stratum_code=None):
        super().__init__(parent)
        self.drilling_point_id = drilling_point_id
        self.stratum_code = stratum_code
        self.business_manager = parent.business_manager if parent else None
        self.init_ui()
        
        # 加载现有地层信息 - 无论是否有stratum_code，都加载所有地层数据
        self.load_existing_strata()
    
    def init_ui(self):
        """初始化对话框界面"""
        self.setWindowTitle("勘探点地层编辑")
        self.resize(800, 500)
        
        layout = QVBoxLayout(self)
        
        # 表格布局
        table_layout = QHBoxLayout()
        
        # 创建表格
        self.strata_table = QTableWidget()
        # 修改列数为14，添加新的地层属性字段
        self.strata_table.setColumnCount(14)
        self.strata_table.setHorizontalHeaderLabels([
            "序号", "地层层号", "地层名称", "地层分类", "层底深度(m)", 
            "成因类型", "地层时代", "地层描述", "密实度", "湿度", 
            "状态", "风化程度", "包含物", "颜色"
        ])
        
        # 隐藏序号列
        self.strata_table.setColumnHidden(0, True)
        
        # 设置表格属性
        self.strata_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.strata_table.setSelectionMode(QTableWidget.SingleSelection)
        self.strata_table.setAlternatingRowColors(True)
        self.strata_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.strata_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.strata_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.strata_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        
        # 连接信号
        self.strata_table.cellDoubleClicked.connect(self.copy_previous_row)
        self.strata_table.cellChanged.connect(self.on_cell_changed)
        # 连接单元格双击事件，为地层名称列创建下拉框
        self.strata_table.cellDoubleClicked.connect(self.on_cell_double_clicked)
        
        table_layout.addWidget(self.strata_table)
        
        # 存储地层分类数据
        self.layer_classification_data = []
        self.load_layer_classification_data()
        
        # 添加操作按钮
        button_layout = QVBoxLayout()
        
        self.add_row_btn = QPushButton("添加行")
        self.add_row_btn.clicked.connect(self.add_row)
        button_layout.addWidget(self.add_row_btn)
        
        self.delete_row_btn = QPushButton("删除行")
        self.delete_row_btn.clicked.connect(self.delete_row)
        button_layout.addWidget(self.delete_row_btn)
        
        button_layout.addStretch()
        table_layout.addLayout(button_layout)
        
        layout.addLayout(table_layout)
        
        # 底部按钮
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
    

    
    def load_layer_classification_data(self):
        """
        加载地层分类数据，用于下拉框和自动填充
        """
        try:
            if self.business_manager and hasattr(self.business_manager, 'db_manager'):
                query = "SELECT layer_name, layer_type FROM layer_classification ORDER BY layer_name"
                self.layer_classification_data = self.business_manager.db_manager.execute_query(query)
                print(f"[DEBUG] 加载了 {len(self.layer_classification_data)} 条地层分类数据")
                logger.info(f"加载了 {len(self.layer_classification_data)} 条地层分类数据")
        except Exception as e:
            print(f"[DEBUG] 加载地层分类数据失败: {str(e)}")
            logger.error(f"加载地层分类数据失败: {str(e)}")
    
    def on_cell_double_clicked(self, row, column):
        """
        处理单元格双击事件，为地层名称列和地层属性列创建下拉框编辑器
        """
        # 移除当前单元格的编辑器（如果有）
        if self.strata_table.cellWidget(row, column):
            self.strata_table.removeCellWidget(row, column)
        
        from PyQt5.QtWidgets import QComboBox
        combo_box = QComboBox()
        
        # 根据不同列设置不同的下拉选项
        if column == 2:  # 地层名称列
            # 添加地层名称选项
            layer_names = [item['layer_name'] for item in self.layer_classification_data]
            combo_box.addItems(layer_names)
            
            # 获取当前值并设置为默认选择
            current_value = ""
            current_item = self.strata_table.item(row, column)
            if current_item:
                current_value = current_item.text()
            if current_value in layer_names:
                combo_box.setCurrentText(current_value)
            
            # 连接下拉框选择变化信号
            combo_box.currentTextChanged.connect(lambda text, r=row, c=column: self.on_layer_name_changed(r, c, text))
        elif column == 5:  # 地层成因列
            # 设置地层成因选项映射（显示文本: 存储值）
            genesis_options = {
                "人工填土 (ml)": "ml",
                "植物层 (pd)": "pd",
                "冲积层 (al)": "al",
                "冲洪积 (ap+pl)": "ap+pl",
                "洪积层 (pl)": "pl",
                "坡积层 (dl)": "dl",
                "残积层 (el)": "el",
                "风积层 (eol)": "eol",
                "湖积层 (l)": "l",
                "海相沉积层 (m)": "m",
                "冰积层 (gl)": "gl",
                "火山堆积层 (b)": "b",
                "化学堆积物 (ch)": "ch",
                "生物堆积物 (o)": "o",
                "成因不明沉积 (pr)": "pr"
            }
            combo_box.addItems(list(genesis_options.keys()))
            
            # 获取当前值并设置为默认选择
            current_value = ""
            current_item = self.strata_table.item(row, column)
            if current_item:
                current_value = current_item.text()
            # 根据当前存储值找到对应的显示文本
            display_text = ""
            for text, value in genesis_options.items():
                if value == current_value:
                    display_text = text
                    break
            if display_text:
                combo_box.setCurrentText(display_text)
            
            # 连接下拉框选择变化信号
            combo_box.currentTextChanged.connect(lambda text, r=row, c=column: self.on_genesis_type_changed(r, c, text, genesis_options))
        elif column == 6:  # 地层时代列
            # 设置地层时代选项
            epoch_options = ["Q41", "Q42", "Q4", "Q32", "Q3", "Q2", "Q1", "N2", "N1", "E3", "E2", "E1", "M"]
            combo_box.addItems(epoch_options)
            
            # 获取当前值并设置为默认选择
            current_value = ""
            current_item = self.strata_table.item(row, column)
            if current_item:
                current_value = current_item.text()
            if current_value in epoch_options:
                combo_box.setCurrentText(current_value)
            
            # 连接下拉框选择变化信号
            combo_box.currentTextChanged.connect(lambda text, r=row, c=column: self.on_stratum_epoch_changed(r, c, text))
        elif column == 8:  # 密实度列
            # 设置密实度选项
            density_options = ["松散", "稍密", "中密", "密实"]
            combo_box.addItems(density_options)
            
            # 获取当前值并设置为默认选择
            current_value = ""
            current_item = self.strata_table.item(row, column)
            if current_item:
                current_value = current_item.text()
            if current_value in density_options:
                combo_box.setCurrentText(current_value)
            
            # 连接下拉框选择变化信号
            combo_box.currentTextChanged.connect(lambda text, r=row, c=column: self.on_attribute_changed(r, c, text))
        elif column == 9:  # 湿度列
            # 设置湿度选项
            moisture_options = ["稍湿", "湿", "很湿"]
            combo_box.addItems(moisture_options)
            
            # 获取当前值并设置为默认选择
            current_value = ""
            current_item = self.strata_table.item(row, column)
            if current_item:
                current_value = current_item.text()
            if current_value in moisture_options:
                combo_box.setCurrentText(current_value)
            
            # 连接下拉框选择变化信号
            combo_box.currentTextChanged.connect(lambda text, r=row, c=column: self.on_attribute_changed(r, c, text))
        elif column == 10:  # 状态列
            # 设置状态选项
            state_options = ["硬塑", "可塑", "软塑", "流塑"]
            combo_box.addItems(state_options)
            
            # 获取当前值并设置为默认选择
            current_value = ""
            current_item = self.strata_table.item(row, column)
            if current_item:
                current_value = current_item.text()
            if current_value in state_options:
                combo_box.setCurrentText(current_value)
            
            # 连接下拉框选择变化信号
            combo_box.currentTextChanged.connect(lambda text, r=row, c=column: self.on_attribute_changed(r, c, text))
        elif column == 11:  # 风化程度列
            # 设置风化程度选项
            weathering_options = ["强风化", "中等风化", "微风化", "为风化"]
            combo_box.addItems(weathering_options)
            
            # 获取当前值并设置为默认选择
            current_value = ""
            current_item = self.strata_table.item(row, column)
            if current_item:
                current_value = current_item.text()
            if current_value in weathering_options:
                combo_box.setCurrentText(current_value)
            
            # 连接下拉框选择变化信号
            combo_box.currentTextChanged.connect(lambda text, r=row, c=column: self.on_attribute_changed(r, c, text))
        else:
            return  # 其他列不处理
        
        # 将下拉框添加到单元格
        self.strata_table.setCellWidget(row, column, combo_box)
    
    def on_layer_name_changed(self, row, column, layer_name):
        """
        当地层名称下拉框选择变化时，自动填充地层分类
        """
        # 设置地层名称
        self.strata_table.setItem(row, column, QTableWidgetItem(layer_name))
        
        # 查找对应的地层分类
        layer_type = ""
        for item in self.layer_classification_data:
            if item['layer_name'] == layer_name:
                layer_type = item['layer_type']
                break
        
        # 设置地层分类
        self.strata_table.setItem(row, column + 1, QTableWidgetItem(layer_type))
        
    def on_genesis_type_changed(self, row, column, text, genesis_options):
        """
        当地层成因下拉框选择变化时，更新单元格内容
        """
        # 获取对应的存储值
        stored_value = genesis_options.get(text, text)
        # 设置单元格内容
        self.strata_table.setItem(row, column, QTableWidgetItem(stored_value))
        
        # 移除单元格编辑器
        self.strata_table.removeCellWidget(row, column)
        
        # 移除下拉框编辑器
        if self.strata_table.cellWidget(row, column):
            self.strata_table.removeCellWidget(row, column)
    
    def on_stratum_epoch_changed(self, row, column, text):
        """
        当地层时代下拉框选择变化时，更新单元格内容
        """
        # 设置单元格内容
        self.strata_table.setItem(row, column, QTableWidgetItem(text))
        
        # 移除单元格编辑器
        self.strata_table.removeCellWidget(row, column)
        
        # 移除下拉框编辑器
        if self.strata_table.cellWidget(row, column):
            self.strata_table.removeCellWidget(row, column)
    
    def on_attribute_changed(self, row, column, text):
        """
        当地层属性下拉框选择变化时，更新单元格内容
        """
        # 设置单元格内容
        self.strata_table.setItem(row, column, QTableWidgetItem(text))
        
        # 移除单元格编辑器
        self.strata_table.removeCellWidget(row, column)
        
        # 移除下拉框编辑器
        if self.strata_table.cellWidget(row, column):
            self.strata_table.removeCellWidget(row, column)
        
        # 触发层厚和层顶高程自动计算
        self.calculate_stratum_data(row)
    
    def calculate_stratum_data(self, row):
        """
        计算层厚和层顶高程
        """
        try:
            # 获取当前行的层底深度
            current_item = self.strata_table.item(row, 4)
            if not current_item:
                return
            current_bottom_depth = float(current_item.text())
            
            # 计算层厚（内部使用，不显示）
            if row > 0:
                prev_item = self.strata_table.item(row - 1, 4)
                if not prev_item:
                    return
                prev_bottom_depth = float(prev_item.text())
                thickness = current_bottom_depth - prev_bottom_depth
            else:
                thickness = current_bottom_depth
            
            print(f"[DEBUG] 行 {row} 层厚计算: {thickness}")
        except Exception as e:
            print(f"[DEBUG] 计算地层数据失败: {str(e)}")
    
    def load_existing_strata(self):
        """加载现有地层信息"""
        try:
            if self.business_manager and self.drilling_point_id:
                # 获取该钻孔点的所有地层数据，按bottom_depth排序
                query = """
                    SELECT stratum_name, layer_name, layer_type, top_depth, bottom_depth, thickness, 
                           genesis_type, stratum_epoch, description, density_degree, moisture, 
                           state, weathering_degree, inclusions, color
                    FROM drilling_strata
                    WHERE drilling_point_id = ?
                    ORDER BY bottom_depth
                """
                
                results = self.business_manager.db_manager.execute_query(
                    query, (self.drilling_point_id,)
                )
                
                # 清空表格
                self.strata_table.setRowCount(0)
                
                # 填充数据
                if results:
                    for row_idx, row in enumerate(results):
                        self.strata_table.insertRow(row_idx)
                        
                        # 序号
                        self.strata_table.setItem(row_idx, 0, QTableWidgetItem(str(row_idx + 1)))
                        
                        # 地层层号 - 修正：原来这里使用了stratum_name，与地层名称互换了
                        self.strata_table.setItem(row_idx, 1, QTableWidgetItem(str(row.get('layer_name', ''))))
                        
                        # 地层名称 - 修正：原来这里使用了layer_name，与地层层号互换了
                        self.strata_table.setItem(row_idx, 2, QTableWidgetItem(str(row.get('stratum_name', ''))))
                        
                        # 地层分类
                        self.strata_table.setItem(row_idx, 3, QTableWidgetItem(str(row.get('layer_type', ''))))
                        
                        # 层底深度
                        self.strata_table.setItem(row_idx, 4, QTableWidgetItem(str(row.get('bottom_depth', '0.0'))))
                        
                        # 成因类型
                        self.strata_table.setItem(row_idx, 5, QTableWidgetItem(str(row.get('genesis_type', ''))))
                        
                        # 地层时代
                        self.strata_table.setItem(row_idx, 6, QTableWidgetItem(str(row.get('stratum_epoch', ''))))
                        
                        # 地层描述
                        self.strata_table.setItem(row_idx, 7, QTableWidgetItem(str(row.get('description', ''))))
                        
                        # 密实度
                        self.strata_table.setItem(row_idx, 8, QTableWidgetItem(str(row.get('density_degree', ''))))
                        
                        # 湿度
                        self.strata_table.setItem(row_idx, 9, QTableWidgetItem(str(row.get('moisture', ''))))
                        
                        # 状态
                        self.strata_table.setItem(row_idx, 10, QTableWidgetItem(str(row.get('state', ''))))
                        
                        # 风化程度
                        self.strata_table.setItem(row_idx, 11, QTableWidgetItem(str(row.get('weathering_degree', ''))))
                        
                        # 包含物
                        self.strata_table.setItem(row_idx, 12, QTableWidgetItem(str(row.get('inclusions', ''))))
                        
                        # 颜色
                        self.strata_table.setItem(row_idx, 13, QTableWidgetItem(str(row.get('color', ''))))
                else:
                    # 添加一行空数据
                    self.add_row()
        
        except Exception as e:
            logger.error(f"加载地层数据失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"加载地层数据失败: {str(e)}")
    
    def add_row(self):
        """添加新行"""
        row_count = self.strata_table.rowCount()
        self.strata_table.insertRow(row_count)
        
        # 设置序号
        self.strata_table.setItem(row_count, 0, QTableWidgetItem(str(row_count + 1)))
        
        # 如果有上一行，复制上一行的数据
        if row_count > 0:
            self.copy_row_data(row_count - 1, row_count)
    
    def delete_row(self):
        """删除当前选中行"""
        current_row = self.strata_table.currentRow()
        if current_row >= 0:
            self.strata_table.removeRow(current_row)
            
            # 更新序号
            for row_idx in range(self.strata_table.rowCount()):
                self.strata_table.setItem(row_idx, 0, QTableWidgetItem(str(row_idx + 1)))
    
    def copy_previous_row(self, row, column):
        """双击单元格复制上一行数据"""
        if row > 0:
            self.copy_row_data(row - 1, row)
    
    def copy_row_data(self, source_row, target_row):
        """复制行数据"""
        for col_idx in range(1, self.strata_table.columnCount()):
            source_item = self.strata_table.item(source_row, col_idx)
            if source_item:
                target_item = QTableWidgetItem(source_item.text())
                self.strata_table.setItem(target_row, col_idx, target_item)
    
    def on_cell_changed(self, row, column):
        """单元格内容变化时更新相关数据"""
        # 更新层厚和层顶高程
        if column == 4:  # 层底深度变化（现在是第5列，索引4）
            self.update_thickness_and_elevation(row)
    
    def update_thickness_and_elevation(self, current_row):
        """更新层厚和层顶高程"""
        # 获取孔口高程
        drilling_point_query = "SELECT elevation FROM drilling_points WHERE id = ?"
        drilling_point_result = self.business_manager.db_manager.execute_query(
            drilling_point_query, (self.drilling_point_id,)
        )
        
        hole_elevation = drilling_point_result[0].get('elevation', 0.0) if drilling_point_result else 0.0
        
        # 计算当前行的层顶深度
        if current_row == 0:
            top_depth = 0.0
        else:
            previous_bottom_item = self.strata_table.item(current_row - 1, 4)  # 前一行的层底深度现在是索引4
            top_depth = float(previous_bottom_item.text()) if previous_bottom_item else 0.0
        
        # 获取当前行的层底深度
        current_bottom_item = self.strata_table.item(current_row, 4)  # 当前行的层底深度现在是索引4
        if current_bottom_item:
            try:
                bottom_depth = float(current_bottom_item.text())
                thickness = bottom_depth - top_depth
                
                # 更新层厚（现在是索引5）
                self.strata_table.setItem(current_row, 5, QTableWidgetItem(f"{thickness:.2f}"))
                
                # 更新层顶高程（现在是索引8）
                top_elevation = hole_elevation - top_depth
                self.strata_table.setItem(current_row, 8, QTableWidgetItem(f"{top_elevation:.2f}"))
            except ValueError:
                pass
    
    def accept(self):
        """保存地层数据"""
        try:
            # 验证必填字段
            for row_idx in range(self.strata_table.rowCount()):
                # 验证地层层号
                layer_name_item = self.strata_table.item(row_idx, 1)
                if not layer_name_item or not layer_name_item.text().strip():
                    QMessageBox.warning(self, "错误", f"第{row_idx + 1}行的地层层号不能为空")
                    return
                
                # 验证地层名称
                stratum_name_item = self.strata_table.item(row_idx, 2)
                if not stratum_name_item or not stratum_name_item.text().strip():
                    QMessageBox.warning(self, "错误", f"第{row_idx + 1}行的地层名称不能为空")
                    return
                
                # 验证层底深度
                bottom_depth_item = self.strata_table.item(row_idx, 4)
                if not bottom_depth_item or not bottom_depth_item.text().strip():
                    QMessageBox.warning(self, "错误", f"第{row_idx + 1}行的层底深度不能为空")
                    return
                
                try:
                    bottom_depth = float(bottom_depth_item.text())
                    if bottom_depth <= 0:
                        QMessageBox.warning(self, "错误", f"第{row_idx + 1}行的层底深度必须大于0")
                        return
                except ValueError:
                    QMessageBox.warning(self, "错误", f"第{row_idx + 1}行的层底深度必须是数字")
                    return
            
            # 获取孔口高程
            drilling_point_query = "SELECT elevation FROM drilling_points WHERE id = ?"
            drilling_point_result = self.business_manager.db_manager.execute_query(
                drilling_point_query, (self.drilling_point_id,)
            )
            
            hole_elevation = drilling_point_result[0].get('elevation', 0.0) if drilling_point_result else 0.0
            
            # 开始事务
            self.business_manager.db_manager.begin_transaction()
            
            try:
                # 删除原有数据
                delete_query = "DELETE FROM drilling_strata WHERE drilling_point_id = ?"
                self.business_manager.db_manager.execute_update(delete_query, (self.drilling_point_id,))
                
                # 保存新数据
                insert_query = """
                    INSERT INTO drilling_strata 
                    (drilling_point_id, stratum_name, layer_name, layer_type, top_depth, bottom_depth, 
                     thickness, genesis_type, stratum_epoch, description, density_degree, moisture, 
                     state, weathering_degree, inclusions, color)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """
                
                top_depth = 0.0
                for row_idx in range(self.strata_table.rowCount()):
                    # 获取数据
                    # 地层层号在第1列，对应layer_name字段
                    layer_name_item = self.strata_table.item(row_idx, 1)
                    layer_name = layer_name_item.text().strip() if layer_name_item else ""
                    
                    # 地层名称在第2列，对应stratum_name字段
                    stratum_name_item = self.strata_table.item(row_idx, 2)
                    stratum_name = stratum_name_item.text().strip() if stratum_name_item else ""
                    
                    # 获取地层分类
                    layer_type_item = self.strata_table.item(row_idx, 3)
                    layer_type = layer_type_item.text().strip() if layer_type_item else ""
                    
                    # 获取层底深度
                    bottom_depth_item = self.strata_table.item(row_idx, 4)
                    if not bottom_depth_item:
                        continue
                    bottom_depth = float(bottom_depth_item.text())
                    thickness = bottom_depth - top_depth
                    
                    # 成因类型现在在第5列
                    genesis_item = self.strata_table.item(row_idx, 5)
                    genesis_type = genesis_item.text().strip() if genesis_item else ""
                    
                    # 地层时代现在在第6列
                    epoch_item = self.strata_table.item(row_idx, 6)
                    stratum_epoch = epoch_item.text().strip() if epoch_item else ""
                    
                    # 地层描述现在在第7列
                    desc_item = self.strata_table.item(row_idx, 7)
                    description = desc_item.text().strip() if desc_item else ""
                    
                    # 密实度现在在第8列
                    density_degree_item = self.strata_table.item(row_idx, 8)
                    density_degree = density_degree_item.text().strip() if density_degree_item else ""
                    
                    # 湿度现在在第9列
                    moisture_item = self.strata_table.item(row_idx, 9)
                    moisture = moisture_item.text().strip() if moisture_item else ""
                    
                    # 状态现在在第10列
                    state_item = self.strata_table.item(row_idx, 10)
                    state = state_item.text().strip() if state_item else ""
                    
                    # 风化程度现在在第11列
                    weathering_degree_item = self.strata_table.item(row_idx, 11)
                    weathering_degree = weathering_degree_item.text().strip() if weathering_degree_item else ""
                    
                    # 包含物现在在第12列
                    inclusions_item = self.strata_table.item(row_idx, 12)
                    inclusions = inclusions_item.text().strip() if inclusions_item else ""
                    
                    # 颜色现在在第13列
                    color_item = self.strata_table.item(row_idx, 13)
                    color = color_item.text().strip() if color_item else ""
                    
                    # 执行插入
                    params = (
                        self.drilling_point_id, stratum_name, layer_name, layer_type,
                        top_depth, bottom_depth, thickness,
                        genesis_type, stratum_epoch, description,
                        density_degree, moisture, state,
                        weathering_degree, inclusions, color
                    )
                    self.business_manager.db_manager.execute_update(insert_query, params)
                    
                    # 更新下一层的层顶深度
                    top_depth = bottom_depth
                
                # 提交事务
                self.business_manager.db_manager.commit_transaction()
                
                logger.info(f"保存地层数据成功，共保存了{self.strata_table.rowCount()}条记录")
                super().accept()
                
            except Exception as insert_e:
                # 回滚事务
                self.business_manager.db_manager.rollback_transaction()
                logger.error(f"保存地层数据失败: {str(insert_e)}")
                QMessageBox.warning(self, "错误", f"保存地层数据失败: {str(insert_e)}")
                
        except Exception as e:
            logger.error(f"保存地层数据失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"保存地层数据失败: {str(e)}")


class ProfileLineDialog(QDialog):
    """剖面线编辑对话框"""
    
    def __init__(self, parent=None, profile_name=None):
        super().__init__(parent)
        self.profile_name = profile_name
        self.business_manager = parent.business_manager if parent else None
        # 修复：使用parent而不是self.parent
        self.current_project_id = parent.business_manager.get_current_project_id() if parent and hasattr(parent, 'business_manager') else None
        self.drilling_points = []  # 存储选中的勘探点，格式：[(id, point_code, x, y), ...]
        self.point_spacings = []   # 存储点间距，与drilling_points对应，最后一个元素为0
        self.init_ui()
        
        if profile_name:
            self.load_profile_data()
    
    def init_ui(self):
        """初始化对话框界面"""
        self.setWindowTitle("剖面线编辑" if self.profile_name else "添加剖面线")
        self.resize(600, 500)
        
        layout = QVBoxLayout(self)
        
        # 表单布局
        form_layout = QFormLayout()
        
        # 剖面线名称
        self.name_edit = QLineEdit()
        form_layout.addRow("剖面线名称*:", self.name_edit)
        
        # 水平比例尺
        self.horizontal_scale_combo = QComboBox()
        self.horizontal_scale_combo.addItems(["", "1:100", "1:200", "1:300", "1:500", "1:1000", "1:2000", "1:5000"])
        form_layout.addRow("水平比例尺:", self.horizontal_scale_combo)
        
        # 垂直比例尺
        self.vertical_scale_combo = QComboBox()
        self.vertical_scale_combo.addItems(["", "1:50", "1:100", "1:200", "1:300", "1:500", "1:1000"])
        form_layout.addRow("垂直比例尺:", self.vertical_scale_combo)
        
        layout.addLayout(form_layout)
        
        # 勘探点选择区域
        points_group = QGroupBox("勘探点选择（按顺序排列）")
        points_layout = QHBoxLayout(points_group)
        
        # 左侧：可用勘探点列表
        left_layout = QVBoxLayout()
        left_layout.addWidget(QLabel("可用勘探点:"))
        self.available_points_list = QListWidget()
        self.available_points_list.setSelectionMode(QListWidget.MultiSelection)
        left_layout.addWidget(self.available_points_list)
        
        # 加载可用勘探点
        self.load_available_drilling_points()
        
        # 中间：操作按钮
        button_layout = QVBoxLayout()
        self.add_point_btn = QPushButton("添加 →")
        self.add_point_btn.clicked.connect(self.add_selected_points)
        self.remove_point_btn = QPushButton("← 删除")
        self.remove_point_btn.clicked.connect(self.remove_selected_points)
        self.move_up_btn = QPushButton("↑ 上移")
        self.move_up_btn.clicked.connect(self.move_point_up)
        self.move_down_btn = QPushButton("↓ 下移")
        self.move_down_btn.clicked.connect(self.move_point_down)
        
        button_layout.addWidget(self.add_point_btn)
        button_layout.addWidget(self.remove_point_btn)
        button_layout.addWidget(self.move_up_btn)
        button_layout.addWidget(self.move_down_btn)
        button_layout.addStretch()
        
        # 右侧：已选勘探点列表
        right_layout = QVBoxLayout()
        right_layout.addWidget(QLabel("已选勘探点（顺序决定剖面方向）:"))
        self.selected_points_list = QListWidget()
        self.selected_points_list.setSelectionMode(QListWidget.SingleSelection)
        right_layout.addWidget(self.selected_points_list)
        
        # 点间距设置
        spacing_group = QGroupBox("点间距设置")
        spacing_layout = QVBoxLayout(spacing_group)
        
        self.spacing_table = QTableWidget()
        self.spacing_table.setColumnCount(3)
        self.spacing_table.setHorizontalHeaderLabels(["序号", "勘探点对", "间距(m)"])
        self.spacing_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        spacing_layout.addWidget(self.spacing_table)
        
        # 自动计算间距复选框
        self.auto_calculate_spacing = QCheckBox("自动计算点间距（留空或填0.0则自动计算）")
        self.auto_calculate_spacing.setChecked(True)
        spacing_layout.addWidget(self.auto_calculate_spacing)
        
        right_layout.addWidget(spacing_group)
        
        # 组装勘探点选择区域
        points_layout.addLayout(left_layout)
        points_layout.addLayout(button_layout)
        points_layout.addLayout(right_layout)
        
        layout.addWidget(points_group)
        
        # 按钮
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        
        # 连接信号
        self.selected_points_list.itemSelectionChanged.connect(self.update_spacing_table)
        self.selected_points_list.itemChanged.connect(self.update_spacing_table)
    
    def load_available_drilling_points(self):
        """加载可用勘探点"""
        try:
            print(f"[DEBUG] 开始加载可用勘探点（第二个ProfileLineDialog）")
            self.available_points_list.clear()
            
            if not self.business_manager:
                print(f"[DEBUG] 未找到业务管理器")
                self.available_points_list.addItem("未找到业务管理器")
                return
            
            # 重新获取current_project_id，确保它是最新的
            if hasattr(self.business_manager, 'get_current_project_id'):
                self.current_project_id = self.business_manager.get_current_project_id()
                print(f"[DEBUG] 重新获取current_project_id: {self.current_project_id}")
            elif hasattr(self.business_manager, 'current_project_id'):
                self.current_project_id = self.business_manager.current_project_id
                print(f"[DEBUG] 从business_manager.current_project_id获取: {self.current_project_id}")
            elif hasattr(self.business_manager, 'get_current_project'):
                current_project = self.business_manager.get_current_project()
                if current_project and hasattr(current_project, 'id'):
                    self.current_project_id = current_project.id
                    print(f"[DEBUG] 从current_project获取id: {self.current_project_id}")
            
            print(f"[DEBUG] 当前项目ID: {self.current_project_id}")
            
            # 获取当前项目ID
            project_id = self.current_project_id
            
            # 尝试多种方式获取钻孔数据
            points = None
            
            # 方式1: 使用db_manager.execute_query方法
            if hasattr(self.business_manager, 'db_manager') and hasattr(self.business_manager.db_manager, 'execute_query'):
                try:
                    if project_id:
                        query = """
                            SELECT id, point_code, x_coordinate, y_coordinate, elevation 
                            FROM drilling_points 
                            WHERE project_id = ? 
                            ORDER BY point_code
                        """
                        print(f"[DEBUG] 使用db_manager.execute_query执行查询: {query}，参数: {project_id}")
                        points = self.business_manager.db_manager.execute_query(query, (project_id,))
                    else:
                        query = """
                            SELECT id, point_code, x_coordinate, y_coordinate, elevation 
                            FROM drilling_points 
                            ORDER BY point_code
                        """
                        print(f"[DEBUG] 使用db_manager.execute_query执行查询: {query}，无project_id")
                        points = self.business_manager.db_manager.execute_query(query)
                    print(f"[DEBUG] 方式1获取到 {len(points) if points else 0} 个点")
                except Exception as e:
                    print(f"[DEBUG] 方式1获取勘探点失败: {str(e)}")
            
            # 方式2: 尝试直接使用business_manager的execute_query方法
            if not points and hasattr(self.business_manager, 'execute_query'):
                try:
                    if project_id:
                        query = """
                            SELECT id, point_code, x_coordinate, y_coordinate, elevation 
                            FROM drilling_points 
                            WHERE project_id = ? 
                            ORDER BY point_code
                        """
                        print(f"[DEBUG] 使用business_manager.execute_query执行查询: {query}，参数: {project_id}")
                        points = self.business_manager.execute_query(query, (project_id,))
                    else:
                        query = """
                            SELECT id, point_code, x_coordinate, y_coordinate, elevation 
                            FROM drilling_points 
                            ORDER BY point_code
                        """
                        print(f"[DEBUG] 使用business_manager.execute_query执行查询: {query}，无project_id")
                        points = self.business_manager.execute_query(query)
                    print(f"[DEBUG] 方式2获取到 {len(points) if points else 0} 个点")
                except Exception as e:
                    print(f"[DEBUG] 方式2获取勘探点失败: {str(e)}")
            
            # 方式3: 尝试从drilling_manager获取
            if not points and hasattr(self.business_manager, 'drilling_manager'):
                try:
                    if hasattr(self.business_manager.drilling_manager, 'get_drillings_by_project') and project_id:
                        print(f"[DEBUG] 使用drilling_manager.get_drillings_by_project获取，project_id: {project_id}")
                        drillings = self.business_manager.drilling_manager.get_drillings_by_project(project_id)
                        points = [(d.id, d.point_code, d.x_coordinate, d.y_coordinate, d.elevation) for d in drillings]
                        print(f"[DEBUG] 方式3获取到 {len(points) if points else 0} 个点")
                    elif hasattr(self.business_manager.drilling_manager, 'get_all_drillings'):
                        print(f"[DEBUG] 使用drilling_manager.get_all_drillings获取")
                        drillings = self.business_manager.drilling_manager.get_all_drillings()
                        points = [(d.id, d.point_code, d.x_coordinate, d.y_coordinate, d.elevation) for d in drillings]
                        print(f"[DEBUG] 方式3获取到 {len(points) if points else 0} 个点")
                except Exception as e:
                    print(f"[DEBUG] 方式3获取勘探点失败: {str(e)}")
            
            # 方式4: 尝试直接从数据库获取
            if not points:
                try:
                    print(f"[DEBUG] 尝试直接从数据库获取")
                    db_path = "D:/1/Geotech/data/geot.db"
                    conn = sqlite3.connect(db_path)
                    cursor = conn.cursor()
                    if project_id:
                        cursor.execute("SELECT id, point_code, x_coordinate, y_coordinate, elevation FROM drilling_points WHERE project_id = ? ORDER BY point_code", (project_id,))
                    else:
                        cursor.execute("SELECT id, point_code, x_coordinate, y_coordinate, elevation FROM drilling_points ORDER BY point_code")
                    points = cursor.fetchall()
                    conn.close()
                    print(f"[DEBUG] 方式4获取到 {len(points)} 个点")
                except Exception as e:
                    print(f"[DEBUG] 方式4获取勘探点失败: {str(e)}")
                    self.available_points_list.addItem(f"无法连接到数据库: {str(e)}")
                    return
            
            print(f"[DEBUG] 查询结果类型: {type(points)}")
            print(f"[DEBUG] 查询结果数量: {len(points) if points else 0}")
            
            if not points:
                print(f"[DEBUG] 当前项目下没有勘探点数据")
                self.available_points_list.addItem("当前项目下没有勘探点数据")
                return
            
            print(f"[DEBUG] 查询结果示例: {points[0]}")
            
            for point in points:
                # 处理不同格式的返回数据
                if isinstance(point, dict):
                    print(f"[DEBUG] 点数据是字典格式")
                    point_id = point.get('id', 0)
                    point_code = point.get('point_code', f"未命名点{point_id}")
                    x = point.get('x_coordinate', 0.0)
                    y = point.get('y_coordinate', 0.0)
                    elevation = point.get('elevation', 0.0)
                elif isinstance(point, sqlite3.Row):
                    # 处理sqlite3.Row对象
                    print(f"[DEBUG] 点数据是sqlite3.Row格式")
                    point_id = point['id'] if 'id' in point else 0
                    point_code = point['point_code'] if 'point_code' in point else f"未命名点{point_id}"
                    x = point['x_coordinate'] if 'x_coordinate' in point else 0.0
                    y = point['y_coordinate'] if 'y_coordinate' in point else 0.0
                    elevation = point['elevation'] if 'elevation' in point else 0.0
                elif isinstance(point, (list, tuple)):
                    # 处理列表或元组格式
                    print(f"[DEBUG] 点数据是元组/列表格式")
                    point_id = point[0] if len(point) > 0 else 0
                    point_code = point[1] if len(point) > 1 else f"未命名点{point_id}"
                    x = point[2] if len(point) > 2 else 0.0
                    y = point[3] if len(point) > 3 else 0.0
                    elevation = point[4] if len(point) > 4 else 0.0
                else:
                    # 其他格式，跳过
                    print(f"[DEBUG] 未知数据格式: {type(point)}")
                    continue
                
                # 确保所有值都有合理的默认值
                point_id = point_id or 0
                point_code = point_code or f"未命名点{point_id}"
                x = x or 0.0
                y = y or 0.0
                elevation = elevation or 0.0
                
                print(f"[DEBUG] 处理点: ID={point_id}, 编号={point_code}, X={x}, Y={y}, 高程={elevation}")
                
                item_text = f"{point_code} (X:{x}, Y:{y})"
                item = QListWidgetItem(item_text)
                item.setData(Qt.UserRole, (point_id, point_code, x, y))
                self.available_points_list.addItem(item)
                print(f"[DEBUG] 点已添加到列表")
            
            print(f"[DEBUG] 可用勘探点加载完成，共加载了 {len(points)} 个点")
        except Exception as e:
            print(f"[DEBUG] 加载可用勘探点失败: {str(e)}")
            logger.error(f"加载可用勘探点失败: {str(e)}")
            self.available_points_list.addItem(f"加载失败: {str(e)}")
    
    def add_selected_points(self):
        """添加选中的勘探点"""
        selected_items = self.available_points_list.selectedItems()
        for item in selected_items:
            point_data = item.data(Qt.UserRole)
            if point_data not in self.drilling_points:
                self.drilling_points.append(point_data)
                self.update_selected_points_list()
        self.update_spacing_table()
    
    def remove_selected_points(self):
        """删除选中的勘探点"""
        selected_items = self.selected_points_list.selectedItems()
        for item in selected_items:
            row = self.selected_points_list.row(item)
            if 0 <= row < len(self.drilling_points):
                del self.drilling_points[row]
        self.update_selected_points_list()
        self.update_spacing_table()
    
    def move_point_up(self):
        """将选中的勘探点上移"""
        current_row = self.selected_points_list.currentRow()
        if current_row > 0:
            # 交换位置
            self.drilling_points[current_row], self.drilling_points[current_row - 1] = self.drilling_points[current_row - 1], self.drilling_points[current_row]
            # 更新显示
            self.update_selected_points_list()
            # 设置当前选中行
            self.selected_points_list.setCurrentRow(current_row - 1)
            # 更新间距表格
            self.update_spacing_table()
    
    def move_point_down(self):
        """将选中的勘探点下移"""
        current_row = self.selected_points_list.currentRow()
        if current_row < len(self.drilling_points) - 1:
            # 交换位置
            self.drilling_points[current_row], self.drilling_points[current_row + 1] = self.drilling_points[current_row + 1], self.drilling_points[current_row]
            # 更新显示
            self.update_selected_points_list()
            # 设置当前选中行
            self.selected_points_list.setCurrentRow(current_row + 1)
            # 更新间距表格
            self.update_spacing_table()
    
    def update_selected_points_list(self):
        """更新已选勘探点列表"""
        self.selected_points_list.clear()
        for i, point in enumerate(self.drilling_points):
            point_id, point_code, x, y = point
            item_text = f"{i+1}. {point_code} (X:{x}, Y:{y})"
            item = QListWidgetItem(item_text)
            item.setData(Qt.UserRole, point)
            self.selected_points_list.addItem(item)
    
    def update_spacing_table(self):
        """更新点间距表格"""
        self.spacing_table.setRowCount(0)
        
        # 确保点间距列表长度正确
        self.point_spacings = [0.0] * (len(self.drilling_points) - 1)
        
        for i in range(len(self.drilling_points) - 1):
            point1 = self.drilling_points[i]
            point2 = self.drilling_points[i+1]
            
            # 计算两点间距离
            x1, y1 = point1[2], point1[3]
            x2, y2 = point2[2], point2[3]
            distance = ((x2 - x1)**2 + (y2 - y1)**2)**0.5
            
            # 更新点间距列表
            self.point_spacings[i] = distance
            
            # 添加行
            self.spacing_table.insertRow(i)
            
            # 序号
            self.spacing_table.setItem(i, 0, QTableWidgetItem(str(i+1)))
            
            # 勘探点对
            point_pair = f"{point1[1]}-{point2[1]}"
            self.spacing_table.setItem(i, 1, QTableWidgetItem(point_pair))
            
            # 间距输入框 - 使用计算出的距离值
            spacing_item = QTableWidgetItem(f"{distance:.2f}")
            self.spacing_table.setItem(i, 2, spacing_item)
    
    def calculate_direction(self):
        """根据第一个和最后一个勘探点计算剖面方向"""
        if len(self.drilling_points) < 2:
            return 0.0
        
        first_point = self.drilling_points[0]
        last_point = self.drilling_points[-1]
        
        x1, y1 = first_point[2], first_point[3]
        x2, y2 = last_point[2], last_point[3]
        
        # 计算方向角（度）
        import math
        dx = x2 - x1
        dy = y2 - y1
        angle = math.atan2(dy, dx) * 180 / math.pi
        
        # 转换为0-360度
        if angle < 0:
            angle += 360
        
        return angle
    
    def get_point_spacings(self):
        """获取点间距列表"""
        spacings = []
        for i in range(self.spacing_table.rowCount()):
            item = self.spacing_table.item(i, 2)
            if item:
                try:
                    spacing = float(item.text())
                    spacings.append(spacing)
                except ValueError:
                    spacings.append(0.0)
            else:
                spacings.append(0.0)
        return spacings
    
    def calculate_point_spacings(self, spacings):
        """计算点间距"""
        calculated_spacings = []
        for i in range(len(self.drilling_points) - 1):
            spacing = spacings[i] if i < len(spacings) else 0.0
            
            if self.auto_calculate_spacing.isChecked() or spacing == 0.0:
                # 自动计算
                point1 = self.drilling_points[i]
                point2 = self.drilling_points[i+1]
                x1, y1 = point1[2], point1[3]
                x2, y2 = point2[2], point2[3]
                distance = ((x2 - x1)**2 + (y2 - y1)**2)**0.5
                calculated_spacings.append(distance)
            else:
                calculated_spacings.append(spacing)
        return calculated_spacings
    
    def load_profile_data(self):
        """加载剖面线数据"""
        try:
            if not self.business_manager or not self.profile_name:
                return
            
            # 获取当前项目ID
            project_id = self.current_project_id or 1
            
            # 查询剖面线数据，包括drilling_points、point_spacing、horizontal_scale和vertical_scale字段
            query = "SELECT id, profile_name, direction, scale, start_x, start_y, end_x, end_y, drilling_points, point_spacing, horizontal_scale, vertical_scale FROM profile_lines WHERE profile_name = ? AND project_id = ?"
            results = self.business_manager.db_manager.execute_query(query, (self.profile_name, project_id))
            
            if not results:
                return
            
            row = results[0]
            # 正确的赋值顺序：id, profile_name, direction, scale, start_x, start_y, end_x, end_y, drilling_points, point_spacing, horizontal_scale, vertical_scale
            if isinstance(row, dict):
                profile_id = row['id']
                profile_name = row['profile_name']
                direction = row['direction']
                scale = row['scale']
                start_x = row['start_x']
                start_y = row['start_y']
                end_x = row['end_x']
                end_y = row['end_y']
                drilling_points_str = row['drilling_points']
                point_spacing_str = row['point_spacing']
                # 获取水平和垂直比例尺
                horizontal_scale = row.get('horizontal_scale')
                vertical_scale = row.get('vertical_scale')
            else:
                # 元组格式，按索引赋值
                profile_id = row[0]
                profile_name = row[1]
                direction = row[2]
                scale = row[3]
                start_x = row[4]
                start_y = row[5]
                end_x = row[6]
                end_y = row[7]
                drilling_points_str = row[8]
                point_spacing_str = row[9]
                # 获取水平和垂直比例尺（注意索引位置）
                horizontal_scale = row[10] if len(row) > 10 else None
                vertical_scale = row[11] if len(row) > 11 else None
            
            # 设置基本信息
            self.name_edit.setText(profile_name)
            # 优先使用horizontal_scale和vertical_scale字段，如果没有则使用scale字段
            self.horizontal_scale_combo.setCurrentText(horizontal_scale or scale or "")
            self.vertical_scale_combo.setCurrentText(vertical_scale or scale or "")
            
            # 解析勘探点数据
            if drilling_points_str:
                # 移除末尾的分号
                drilling_points_str = drilling_points_str.rstrip(';')
                # 分割成点编号列表
                point_codes = drilling_points_str.split(',')
                
                # 清空现有列表
                self.drilling_points.clear()
                
                # 查询每个点的详细信息
                for point_code in point_codes:
                    point_code = point_code.strip()
                    if point_code:
                        point_query = "SELECT id, point_code, x_coordinate, y_coordinate FROM drilling_points WHERE project_id = ? AND point_code = ?"
                        point_result = self.business_manager.db_manager.execute_query(point_query, (project_id, point_code))
                        if point_result:
                            point_data = point_result[0]
                            # 将字典转换为元组，确保格式正确：(id, point_code, x, y)
                            if isinstance(point_data, dict):
                                self.drilling_points.append((
                                    point_data['id'],
                                    point_data['point_code'],
                                    point_data['x_coordinate'],
                                    point_data['y_coordinate']
                                ))
                            else:
                                self.drilling_points.append(point_data)
            
            # 解析点间距数据
            if point_spacing_str:
                # 移除末尾的逗号
                point_spacing_str = point_spacing_str.rstrip(',')
                # 分割成点间距数值字符串列表
                spacing_strings = point_spacing_str.split(',')
                
                # 清空现有点间距列表
                self.point_spacings = []
                
                # 直接解析每个点间距数值字符串
                for spacing_str in spacing_strings:
                    try:
                        # 直接将字符串转换为浮点数
                        spacing = float(spacing_str.strip())
                        self.point_spacings.append(spacing)
                    except ValueError:
                        # 如果解析失败，使用0.0
                        self.point_spacings.append(0.0)
            
            # 更新显示
            self.update_selected_points_list()
            self.update_spacing_table()
            
            # 更新点间距表格中的数值
            for i in range(len(self.point_spacings)):
                if i < self.spacing_table.rowCount():
                    self.spacing_table.setItem(i, 2, QTableWidgetItem(f"{self.point_spacings[i]:.2f}"))
        except Exception as e:
            logger.error(f"加载剖面线数据失败: {str(e)}")
    
    def accept(self):
        """保存剖面线数据"""
        try:
            # 验证必填字段
            profile_name = self.name_edit.text().strip()
            if not profile_name:
                QMessageBox.warning(self, "错误", "剖面线名称不能为空")
                return
            
            if len(self.drilling_points) < 2:
                QMessageBox.warning(self, "错误", "至少需要选择2个勘探点")
                return
            
            # 获取当前项目ID
            project_id = self.current_project_id or 1
            
            # 准备数据 - 按照用户要求的格式
            # 勘探点字段：钻孔编号1，钻孔编号2,钻孔编号3,钻孔编号4,钻孔编号5;
            point_codes = [point[1] for point in self.drilling_points]
            drilling_points_str = ','.join(point_codes) + ';'
            logger.info(f"[DEBUG] 准备保存的勘探点数据: {drilling_points_str}")
            
            # 获取并计算点间距
            input_spacings = self.get_point_spacings()
            calculated_spacings = self.calculate_point_spacings(input_spacings)
            logger.info(f"[DEBUG] 输入的点间距: {input_spacings}")
            logger.info(f"[DEBUG] 计算后的点间距: {calculated_spacings}")
            
            # 点距离字段：只保存计算后的间距数值，用逗号分隔
            point_spacing_parts = []
            for i in range(len(point_codes) - 1):
                spacing = calculated_spacings[i] if i < len(calculated_spacings) else 0.0
                # 只保存数值，保留两位小数
                point_spacing_parts.append(f"{spacing:.2f}")
            point_spacing_str = ','.join(point_spacing_parts) + ','
            logger.info(f"[DEBUG] 准备保存的点间距数据: {point_spacing_str}")
            
            # 计算方向
            direction = self.calculate_direction()
            
            # 获取第一个和最后一个点的坐标作为剖面的起点和终点
            start_x, start_y = self.drilling_points[0][2], self.drilling_points[0][3]
            end_x, end_y = self.drilling_points[-1][2], self.drilling_points[-1][3]
            
            # 保存数据
            profile_data = {
                'project_id': project_id,
                'profile_name': profile_name,
                'start_x': start_x,
                'start_y': start_y,
                'end_x': end_x,
                'end_y': end_y,
                'direction': direction,
                'horizontal_scale': self.horizontal_scale_combo.currentText(),
                'vertical_scale': self.vertical_scale_combo.currentText(),
                'distance_threshold': 0.0,  # 默认值
                'drilling_points': drilling_points_str,
                'point_spacing': point_spacing_str
            }
            
            profile_id = None
            if self.profile_name:
                # 更新现有剖面线
                # 先获取profile_id，使用旧的profile_name查询
                query = "SELECT id FROM profile_lines WHERE profile_name = ? AND project_id = ?"
                results = self.business_manager.db_manager.execute_query(query, (self.profile_name, project_id))
                if results:
                    # 处理不同格式的返回结果
                    if isinstance(results[0], dict):
                        profile_id = results[0].get('id')
                    else:
                        profile_id = results[0][0]
                else:
                    # 如果使用旧名称查询不到，可能是因为名称已经被修改过
                    # 尝试从当前编辑的名称查询
                    query = "SELECT id FROM profile_lines WHERE profile_name = ? AND project_id = ?"
                    results = self.business_manager.db_manager.execute_query(query, (profile_name, project_id))
                    if results:
                        if isinstance(results[0], dict):
                            profile_id = results[0].get('id')
                        else:
                            profile_id = results[0][0]
                
                # 确保获取到了profile_id
                if profile_id:
                    # 更新剖面线数据，包括drilling_points和point_spacing
                    update_query = """
                        UPDATE profile_lines 
                        SET profile_name=?, drilling_points=?, point_spacing=?, direction=?, 
                            horizontal_scale=?, vertical_scale=?, 
                            start_x=?, start_y=?, end_x=?, end_y=?, distance_threshold=?
                        WHERE id = ?
                    """
                    update_params = (
                        profile_data.get('profile_name'),
                        profile_data.get('drilling_points'),
                        profile_data.get('point_spacing'),
                        profile_data.get('direction'),
                        profile_data.get('horizontal_scale'),
                        profile_data.get('vertical_scale'),
                        profile_data.get('start_x'),
                        profile_data.get('start_y'),
                        profile_data.get('end_x'),
                        profile_data.get('end_y'),
                        profile_data.get('distance_threshold'),
                        profile_id
                    )
                    # 执行更新操作
                    try:
                        result = self.business_manager.db_manager.execute_update(update_query, update_params)
                        # 检查更新是否成功 - 0表示没有行被更新，可能是因为数据没有变化
                        if result is False:
                            logger.error(f"更新剖面线数据失败: {result}")
                            QMessageBox.warning(self, "错误", f"更新剖面线数据失败: {result}")
                            return
                        logger.info(f"更新剖面线数据成功，受影响行数: {result}")
                    except Exception as update_e:
                        logger.error(f"更新剖面线数据异常: {str(update_e)}")
                        QMessageBox.warning(self, "错误", f"更新剖面线数据异常: {str(update_e)}")
                        return
                else:
                    logger.error(f"未找到剖面线ID，无法更新数据")
                    QMessageBox.warning(self, "错误", "未找到剖面线ID，无法更新数据")
                    return
            else:
                # 插入新剖面线
                # 先执行插入
                query = """
                    INSERT INTO profile_lines 
                    (project_id, profile_name, start_x, start_y, end_x, end_y, 
                     direction, horizontal_scale, vertical_scale, distance_threshold, drilling_points, point_spacing)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """
                params = (
                    profile_data.get('project_id'),
                    profile_data.get('profile_name'),
                    profile_data.get('start_x'),
                    profile_data.get('start_y'),
                    profile_data.get('end_x'),
                    profile_data.get('end_y'),
                    profile_data.get('direction'),
                    profile_data.get('horizontal_scale'),
                    profile_data.get('vertical_scale'),
                    profile_data.get('distance_threshold'),
                    profile_data.get('drilling_points'),
                    profile_data.get('point_spacing')
                )
                try:
                    result = self.business_manager.db_manager.execute_update(query, params)
                    # 检查插入是否成功
                    if result is False:
                        logger.error(f"插入剖面线数据失败: {result}")
                        QMessageBox.warning(self, "错误", f"插入剖面线数据失败: {result}")
                        return
                    logger.info(f"插入剖面线数据成功，受影响行数: {result}")
                    
                    # 获取插入的ID - 使用更可靠的方法
                    select_id_query = "SELECT last_insert_rowid()"
                    id_result = self.business_manager.db_manager.execute_query(select_id_query)
                    if id_result:
                        if isinstance(id_result[0], dict):
                            profile_id = id_result[0].get('last_insert_rowid()')
                        else:
                            profile_id = id_result[0][0]
                    else:
                        # 尝试另一种方式获取
                        select_profile_query = "SELECT id FROM profile_lines WHERE profile_name = ? AND project_id = ?"
                        profile_result = self.business_manager.db_manager.execute_query(select_profile_query, (profile_name, project_id))
                        if profile_result:
                            if isinstance(profile_result[0], dict):
                                profile_id = profile_result[0].get('id')
                            else:
                                profile_id = profile_result[0][0]
                except Exception as insert_e:
                    logger.error(f"插入剖面线数据异常: {str(insert_e)}")
                    QMessageBox.warning(self, "错误", f"插入剖面线数据异常: {str(insert_e)}")
                    return
            
            # 保存关联的勘探点
            if profile_id:
                # 先删除旧的关联
                try:
                    delete_query = "DELETE FROM profile_drilling_points WHERE profile_id = ?"
                    delete_result = self.business_manager.db_manager.execute_update(delete_query, (profile_id,))
                    logger.info(f"删除旧关联勘探点成功，受影响行数: {delete_result}")
                except Exception as delete_e:
                    logger.error(f"删除旧关联勘探点失败: {str(delete_e)}")
                
                # 添加新的关联，保存顺序
                for i, point in enumerate(self.drilling_points):
                    point_id = point[0]
                    # 计算到剖面线的距离（这里简化为0.0，实际应该计算）
                    distance_to_line = 0.0
                    # 调用业务管理器方法添加关联，传递顺序索引
                    result = self.business_manager.add_profile_drilling_point(profile_id, point_id, distance_to_line, i)
                    if not result:
                        # 记录警告，但继续执行，因为关联可能已经存在
                        logger.warning(f"添加关联勘探点失败，可能已存在: profile_id={profile_id}, point_id={point_id}")
            
            # 保存成功，关闭对话框
            logger.info("剖面线数据保存成功")
            super().accept()
            
        except Exception as e:
            logger.error(f"保存剖面线数据失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"保存剖面线数据失败: {str(e)}")


if __name__ == "__main__":
    # 测试代码
    import sys
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    
    # 创建测试窗口
    window = StrataManagementModule()
    window.show()
    
    sys.exit(app.exec_())