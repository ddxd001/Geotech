#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
送样单清单窗口
用于为每个样品选择试验项目，并生成送样单
"""

import sys
import os
import json
import pandas as pd
import logging
from datetime import datetime, date
from typing import List, Dict, Any

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget, 
    QTableWidgetItem, QPushButton, QCheckBox, QGroupBox, QGridLayout, 
    QMessageBox, QComboBox, QDateEdit, QLineEdit, QSplitter, QHeaderView
)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QFont

from src.database.db_manager import DatabaseManager
from src.modules.test.geotech_test_module import GeotechTestModule

# 配置日志
logger = logging.getLogger(__name__)


class DeliveryOrderWindow(QMainWindow):
    """
    送样单清单窗口
    """
    
    def __init__(self, business_manager=None, parent=None):
        """
        初始化送样单清单窗口
        
        Args:
            business_manager: 业务管理器
            parent: 父窗口
        """
        super().__init__(parent)
        
        self.business_manager = business_manager
        self.db_manager = DatabaseManager()
        if not self.db_manager.connect():
            QMessageBox.critical(self, "错误", "无法连接数据库")
            self.close()
            return
        
        self.test_module = GeotechTestModule(self.db_manager)
        
        # 设置窗口属性
        self.setWindowTitle("送样单清单")
        self.setMinimumSize(1200, 800)
        
        # 初始化数据
        self.sample_list = []  # 样品列表
        self.test_items_dict = {}  # 试验项目字典 {test_type_id: {test_cat, test_name, test_subtype}}
        
        # 获取当前项目ID
        self.current_project_id = None
        if self.business_manager:
            try:
                self.current_project_id = self.business_manager.get_current_project_id()
            except Exception as e:
                print(f"获取当前项目ID失败: {e}")
        
        # 样品类型与试验项目映射关系
        self.sample_type_test_mapping = {
            '粗粒土样': ['易溶盐分析', '颗粒分析项目'],
            '扰动样': ['简常规', '易溶盐分析', '颗粒分析项目'],
            '原状样': ['土常规', '高压固结', '直剪试验', '三轴剪切', '湿陷试验', '易溶盐分析'],
            '岩样': ['土常规', '高压固结', '直剪试验', '三轴剪切', '抗压强度', '易溶盐分析']
        }
        
        # 加载试验项目
        self._load_test_items()
        
        # 加载样品数据（仅当前项目）
        self._load_sample_data()
        
        # 初始化UI
        self._init_ui()
        
    def _load_test_items(self):
        """
        从数据库加载试验项目
        """
        try:
            query = """
                SELECT id, test_category, test_name, test_subtype, test_standard
                FROM test_type_dict
                ORDER BY test_category, test_name, test_subtype
            """
            results = self.db_manager.execute_query(query)
            
            for row in results:
                test_type_id = row['id']
                self.test_items_dict[test_type_id] = {
                    'test_cat': row['test_category'],
                    'test_name': row['test_name'],
                    'test_subtype': row['test_subtype'],
                    'test_standard': row['test_standard']
                }
        except Exception as e:
            QMessageBox.warning(self, "警告", f"加载试验项目失败: {str(e)}")
    
    def _load_sample_data(self):
        """
        从数据库加载样品数据（仅当前项目）
        """
        try:
            if self.current_project_id:
                # 只加载当前项目的样品数据
                query = """
                    SELECT s.id, s.sample_code, s.sample_type, s.sample_depth, 
                           s.lithology, dp.point_code, dp.project_id
                    FROM samples s
                    JOIN drilling_points dp ON s.drilling_id = dp.id
                    WHERE dp.project_id = ?
                    ORDER BY dp.point_code, s.sample_depth
                """
                results = self.db_manager.execute_query(query, (self.current_project_id,))
            else:
                # 如果没有当前项目ID，加载所有样品数据
                query = """
                    SELECT s.id, s.sample_code, s.sample_type, s.sample_depth, 
                           s.lithology, dp.point_code
                    FROM samples s
                    JOIN drilling_points dp ON s.drilling_id = dp.id
                    ORDER BY dp.point_code, s.sample_depth
                """
                results = self.db_manager.execute_query(query)
            
            self.sample_list = []
            for row in results:
                # 确保样品类型有值，默认为'原状样'
                sample_type = row['sample_type'] if row['sample_type'] else '原状样'
                sample_data = {
                    'id': row['id'],
                    'sample_code': row['sample_code'],
                    'sample_type': sample_type,
                    'sample_depth': row['sample_depth'],
                    'lithology': row['lithology'],
                    'point_code': row['point_code']
                }
                if self.current_project_id:
                    sample_data['project_id'] = row['project_id']
                self.sample_list.append(sample_data)
        except Exception as e:
            QMessageBox.warning(self, "警告", f"加载样品数据失败: {str(e)}")
    
    def _init_ui(self):
        """
        初始化UI
        """
        # 创建中心部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QVBoxLayout(central_widget)
        
        # 顶部：送样单基本信息
        self._init_header_section(main_layout)
        
        # 中间：样品和试验项目选择
        self._init_content_section(main_layout)
        
        # 底部：操作按钮
        self._init_footer_section(main_layout)
    
    def _init_header_section(self, layout):
        """
        初始化顶部送样单基本信息区域
        """
        header_group = QGroupBox("送样单基本信息")
        header_layout = QGridLayout(header_group)
        
        # 试验室名称
        header_layout.addWidget(QLabel("试验室名称:"), 0, 0)
        self.lab_name_edit = QLineEdit()
        header_layout.addWidget(self.lab_name_edit, 0, 1, 1, 3)
        
        # 送样人
        header_layout.addWidget(QLabel("送样人:"), 0, 4)
        self.deliverer_edit = QLineEdit()
        header_layout.addWidget(self.deliverer_edit, 0, 5, 1, 3)
        
        # 送样日期
        header_layout.addWidget(QLabel("送样日期:"), 1, 0)
        self.delivery_date_edit = QDateEdit()
        self.delivery_date_edit.setCalendarPopup(True)
        self.delivery_date_edit.setDate(QDate.currentDate())
        header_layout.addWidget(self.delivery_date_edit, 1, 1)
        
        # 接收人
        header_layout.addWidget(QLabel("接收人:"), 1, 2)
        self.receive_person_edit = QLineEdit()
        header_layout.addWidget(self.receive_person_edit, 1, 3, 1, 3)
        
        # 送样单编号（自动生成）
        header_layout.addWidget(QLabel("送样单编号:"), 1, 6)
        self.delivery_code_edit = QLineEdit()
        self.delivery_code_edit.setReadOnly(True)
        header_layout.addWidget(self.delivery_code_edit, 1, 7)
        
        # 生成送样单编号按钮
        generate_code_btn = QPushButton("生成编号")
        generate_code_btn.clicked.connect(self._generate_delivery_code)
        header_layout.addWidget(generate_code_btn, 1, 8)
        
        layout.addWidget(header_group)
    
    def _init_content_section(self, layout):
        """
        初始化中间样品和试验项目选择区域
        """
        # 主表格区域
        main_group = QGroupBox("送样单试验项目选择")
        main_layout = QVBoxLayout(main_group)
        
        # 检查试验项目是否存在
        if not self.test_items_dict:
            no_test_items_label = QLabel("当前没有可用的试验项目，请先在数据库中添加试验项目")
            no_test_items_label.setAlignment(Qt.AlignCenter)
            no_test_items_label.setStyleSheet("color: red; font-weight: bold;")
            main_layout.addWidget(no_test_items_label)
        else:
            # 按分类组织试验项目
            test_items_by_category = {}
            for test_type_id, test_info in self.test_items_dict.items():
                category = test_info['test_cat']
                if category not in test_items_by_category:
                    test_items_by_category[category] = []
                test_items_by_category[category].append((test_type_id, test_info))
            
            # 合并试验项目为组
            self._group_test_items()
            
            # 主表格：包含样品信息和试验项目选择
            self.main_table = QTableWidget()
            
            # 列数：基本信息列 + 每个试验项目组一列
            basic_cols = 5  # 选择、样品编号、钻孔编号、取样深度(m)、土样状态
            test_cols = len(self.test_groups)  # 每个试验项目组一列
            total_cols = basic_cols + test_cols  # 不包含特殊要求列
            
            self.main_table.setColumnCount(total_cols)
            
            # 设置表头
            headers = ["选择", "样品编号", "钻孔编号", "取样深度(m)", "土样状态"]
            for test_group in self.test_groups:
                headers.append(test_group)
            
            self.main_table.setHorizontalHeaderLabels(headers)
            
            # 设置表头样式
            header = self.main_table.horizontalHeader()
            header.setSectionResizeMode(QHeaderView.Stretch)
            header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
            header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
            header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
            
            # 填充主表格数据
            self._populate_main_table_v2()
            
            # 添加垂直滚动条
            self.main_table.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
            
            main_layout.addWidget(self.main_table)
        
        # 全选/取消全选按钮
        select_all_btn = QPushButton("全选样品")
        select_all_btn.clicked.connect(lambda: self._toggle_select_all(True))
        
        deselect_all_btn = QPushButton("取消全选样品")
        deselect_all_btn.clicked.connect(lambda: self._toggle_select_all(False))
        
        # 添加试验项目组全选/取消全选按钮
        select_all_tests_btn = QPushButton("全选试验项目组")
        select_all_tests_btn.clicked.connect(lambda: self._toggle_select_all_tests(True))
        
        deselect_all_tests_btn = QPushButton("取消全选试验项目组")
        deselect_all_tests_btn.clicked.connect(lambda: self._toggle_select_all_tests(False))
        
        select_layout = QHBoxLayout()
        select_layout.addWidget(select_all_btn)
        select_layout.addWidget(deselect_all_btn)
        select_layout.addWidget(select_all_tests_btn)
        select_layout.addWidget(deselect_all_tests_btn)
        select_layout.addStretch()
        
        layout.addLayout(select_layout)
        layout.addWidget(main_group)
    
    def _init_footer_section(self, layout):
        """
        初始化底部操作按钮区域
        """
        footer_layout = QHBoxLayout()
        footer_layout.addStretch()
        
        # 取消按钮
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.close)
        footer_layout.addWidget(cancel_btn)
        
        # 生成送样单按钮
        generate_btn = QPushButton("生成送样单")
        generate_btn.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold;")
        generate_btn.clicked.connect(self._generate_delivery_order)
        footer_layout.addWidget(generate_btn)
        
        layout.addLayout(footer_layout)
    
    def _populate_sample_table(self):
        """
        填充样品表格（已废弃，改用 _populate_main_table）
        """
        pass
    
    def _populate_main_table(self, test_items_by_category):
        """
        填充主表格（已废弃，改用 _populate_main_table_v2）
        """
        pass
    
    def _populate_main_table_v2(self):
        """
        填充主表格，根据样品类型动态显示试验项目复选框
        """
        # 合并试验项目为组
        self._group_test_items()
        
        self.main_table.setRowCount(len(self.sample_list))
        
        for row_idx, sample in enumerate(self.sample_list):
            # 1. 选择复选框（用于选择样品）
            select_checkbox = QCheckBox()
            select_checkbox.setChecked(False)
            select_checkbox.stateChanged.connect(self._on_sample_check_state_changed)
            self.main_table.setCellWidget(row_idx, 0, select_checkbox)
            
            # 2. 样品编号
            self.main_table.setItem(row_idx, 1, QTableWidgetItem(sample['sample_code']))
            
            # 3. 钻孔编号
            self.main_table.setItem(row_idx, 2, QTableWidgetItem(sample['point_code']))
            
            # 4. 取样深度
            self.main_table.setItem(row_idx, 3, QTableWidgetItem(f"{sample['sample_depth']:.2f}"))
            
            # 5. 土样状态
            # 这里简化处理，实际应该从数据库中获取土样状态
            soil_state = sample.get('sample_type', '原状')  # 使用样品类型作为土样状态
            self.main_table.setItem(row_idx, 4, QTableWidgetItem(soil_state))
            
            # 6. 试验项目复选框（根据样品类型动态显示）
            col_idx = 5  # 试验项目起始列
            
            # 获取当前样品类型允许的试验项目组
            allowed_test_groups = self.sample_type_test_mapping.get(soil_state, [])
            
            # 为每个试验项目组显示一个复选框
            for test_group in allowed_test_groups:
                test_checkbox = QCheckBox(test_group)
                test_checkbox.setChecked(False)
                # 存储试验项目组名称到复选框对象
                test_checkbox.setProperty("test_group", test_group)
                
                # 添加鼠标悬停提示，显示该组包含的具体试验项目
                if test_group in self.test_group_items_mapping:
                    test_items = self.test_group_items_mapping[test_group]
                    if test_items:
                        # 获取具体试验项目名称
                        test_item_names = []
                        for test_type_id in test_items:
                            if test_type_id in self.test_items_dict:
                                test_info = self.test_items_dict[test_type_id]
                                test_item_names.append(f"{test_info['test_name']}({test_info['test_subtype']})")
                        # 设置提示信息
                        tooltip = f"{test_group}包含：\n" + "\n".join(test_item_names)
                        test_checkbox.setToolTip(tooltip)
                
                self.main_table.setCellWidget(row_idx, col_idx, test_checkbox)
                col_idx += 1
            
            # 隐藏该样品类型不允许的试验项目组
            for test_group in self.test_groups:
                if test_group not in allowed_test_groups:
                    # 创建一个空的QTableWidgetItem来填充空白
                    empty_item = QTableWidgetItem("")
                    empty_item.setFlags(Qt.NoItemFlags)  # 设置为不可编辑
                    self.main_table.setItem(row_idx, col_idx, empty_item)
                    col_idx += 1
            
            # 设置行高，适应复选框
            self.main_table.setRowHeight(row_idx, 40)  # 设置合适的行高
    
    def _group_test_items(self):
        """
        合并试验项目为组，用于根据样品类型显示
        """
        # 定义试验项目组的显示顺序
        preferred_order = ['简常规', '土常规', '颗粒分析项目', '易溶盐分析', 
                          '高压固结', '直剪试验']
        
        # 从映射关系中获取所有唯一的试验项目组
        all_groups = set()
        for groups in self.sample_type_test_mapping.values():
            all_groups.update(groups)
        
        # 按照首选顺序排序试验项目组
        self.test_groups = []
        for group in preferred_order:
            if group in all_groups:
                self.test_groups.append(group)
        
        # 添加剩余的试验项目组
        for group in all_groups:
            if group not in self.test_groups:
                self.test_groups.append(group)
        
        # 创建试验项目组到具体试验项目ID的映射
        self.test_group_items_mapping = {
            '简常规': [],
            '易溶盐分析': [],
            '颗粒分析项目': [],
            '土常规': [],
            '高压固结': [],
            '直剪试验': [],
            '三轴剪切': [],
            '湿陷试验': [],
            '抗压强度': [],
            '易溶盐': []
        }
        
        # 获取试验项目是否为计算指标
        test_is_calc = {}
        try:
            query = "SELECT id, is_calc FROM test_type_dict"
            results = self.db_manager.execute_query(query)
            for row in results:
                test_is_calc[row['id']] = row['is_calc']
        except Exception as e:
            print(f"获取试验项目计算指标标记失败: {e}")
        
        # 根据试验项目名称将试验项目ID分配到对应的组
        for test_type_id, test_info in self.test_items_dict.items():
            # 如果是计算指标，跳过分组，因为它们是通过原始数据计算得出的，不需要在送样单中选择
            if test_is_calc.get(test_type_id, 0) == 1:
                continue
                
            test_name = test_info['test_name']
            test_subtype = test_info['test_subtype']
            test_full_name = f"{test_name}({test_subtype})"
            
            # 更精确的试验项目组匹配逻辑
            mapped = False
            
            # 1. 精确匹配试验项目组
            for test_group in self.test_group_items_mapping:
                if test_group in test_full_name or test_group in test_name:
                    self.test_group_items_mapping[test_group].append(test_type_id)
                    mapped = True
                    break
            
            # 2. 如果没有精确匹配，使用关键词匹配
            if not mapped:
                if '常规' in test_name:
                    if '简' in test_name or '简易' in test_name:
                        self.test_group_items_mapping['简常规'].append(test_type_id)
                    else:
                        self.test_group_items_mapping['土常规'].append(test_type_id)
                elif '易溶盐' in test_name:
                    if '分析' in test_name:
                        self.test_group_items_mapping['易溶盐分析'].append(test_type_id)
                    else:
                        self.test_group_items_mapping['易溶盐'].append(test_type_id)
                elif '颗粒分析' in test_name or '筛分' in test_name:
                    self.test_group_items_mapping['颗粒分析项目'].append(test_type_id)
                elif '高压固结' in test_name or '固结' in test_name:
                    self.test_group_items_mapping['高压固结'].append(test_type_id)
                elif '直剪' in test_name:
                    self.test_group_items_mapping['直剪试验'].append(test_type_id)
                elif '三轴' in test_name or '三轴剪切' in test_name:
                    self.test_group_items_mapping['三轴剪切'].append(test_type_id)
                elif '湿陷' in test_name:
                    self.test_group_items_mapping['湿陷试验'].append(test_type_id)
                elif '抗压强度' in test_name or '单轴抗压' in test_name:
                    self.test_group_items_mapping['抗压强度'].append(test_type_id)
                elif '剪切' in test_name:
                    # 先检查是否为三轴剪切，否则归为直剪试验
                    if '三轴' in test_name:
                        self.test_group_items_mapping['三轴剪切'].append(test_type_id)
                    else:
                        self.test_group_items_mapping['直剪试验'].append(test_type_id)
                # 新增：处理天然含水率、天然密度、液限、塑限等基础试验项目
                elif '天然含水率' in test_name:
                    self.test_group_items_mapping['土常规'].append(test_type_id)
                elif '天然密度' in test_name:
                    self.test_group_items_mapping['土常规'].append(test_type_id)
                elif '液限' in test_name:
                    self.test_group_items_mapping['土常规'].append(test_type_id)
                elif '塑限' in test_name:
                    self.test_group_items_mapping['土常规'].append(test_type_id)
                elif '有机质含量' in test_name:
                    self.test_group_items_mapping['土常规'].append(test_type_id)
                elif '不均匀系数' in test_name or '曲率系数' in test_name:
                    self.test_group_items_mapping['颗粒分析项目'].append(test_type_id)
    
    def _init_test_table(self):
        """
        初始化试验项目表格（已废弃，改用主表格）
        """
        pass
    
    def _add_sample_to_test_table(self, sample):
        """
        向试验项目表格添加样品（已废弃，改用主表格）
        """
        pass
    
    def _on_sample_check_state_changed(self):
        """
        样品选择状态变化时的处理
        """
        # 主表格结构不需要额外更新，样品选择状态直接反映在主表格中
        pass
    
    def _toggle_select_all(self, select_all):
        """
        全选/取消全选样品
        
        Args:
            select_all: 是否全选
        """
        if hasattr(self, 'main_table'):
            for row_idx in range(self.main_table.rowCount()):
                checkbox = self.main_table.cellWidget(row_idx, 0)
                if checkbox:
                    checkbox.setChecked(select_all)
    
    def _toggle_select_all_tests(self, select_all):
        """
        全选/取消全选试验项目组
        
        Args:
            select_all: 是否全选
        """
        if hasattr(self, 'main_table'):
            basic_cols = 5  # 基本信息列数
            end_col = basic_cols + len(self.test_groups)  # 试验项目组结束列
            
            for row_idx in range(self.main_table.rowCount()):
                # 检查样品是否被选中
                select_checkbox = self.main_table.cellWidget(row_idx, 0)
                if select_checkbox and select_checkbox.isChecked():
                    # 为当前样品的所有试验项目组复选框设置选中状态
                    for col_idx in range(basic_cols, end_col):
                        test_checkbox = self.main_table.cellWidget(row_idx, col_idx)
                        if test_checkbox:
                            test_checkbox.setChecked(select_all)
    
    def _generate_delivery_code(self):
        """
        生成唯一的送样单编号
        """
        try:
            # 自动生成唯一送样单编号
            today = date.today().strftime('%Y%m%d')
            base_code = f"SY{today}"
            
            # 查询当天最大序号
            max_seq_query = "SELECT MAX(CAST(SUBSTR(delivery_code, INSTR(delivery_code, '-') + 1) AS INTEGER)) as max_seq FROM delivery_order WHERE delivery_code LIKE ?"
            max_seq_result = self.db_manager.execute_query(max_seq_query, (f"{base_code}%",))
            max_seq = max_seq_result[0]['max_seq'] or 0
            
            delivery_code = f"{base_code}-{max_seq + 1}"
            self.delivery_code_edit.setText(delivery_code)
        except Exception as e:
            QMessageBox.warning(self, "警告", f"生成送样单编号失败: {str(e)}")
    
    def _generate_delivery_order(self):
        """
        生成送样单
        """
        try:
            # 验证基本信息
            lab_name = self.lab_name_edit.text().strip()
            deliverer = self.deliverer_edit.text().strip()
            delivery_date = self.delivery_date_edit.date().toString('yyyy-MM-dd')
            delivery_code = self.delivery_code_edit.text().strip()
            
            if not lab_name:
                QMessageBox.warning(self, "警告", "请输入试验室名称")
                return
            
            if not deliverer:
                QMessageBox.warning(self, "警告", "请输入送样人")
                return
            
            if not delivery_code:
                QMessageBox.warning(self, "警告", "请先生成送样单编号")
                return
            
            # 检查试验项目是否存在
            if not self.test_items_dict:
                QMessageBox.warning(self, "警告", "当前没有可用的试验项目，请先在数据库中添加试验项目")
                return
            
            # 检查主表格是否存在
            if not hasattr(self, 'main_table'):
                QMessageBox.warning(self, "警告", "主表格未初始化，请重新打开窗口")
                return
            
            # 收集选择的样品和试验项目
            selected_samples = []
            test_selections = {}
            
            # 统计信息
            total_selected = 0
            test_group_stats = {}
            
            for row_idx in range(self.main_table.rowCount()):
                # 检查样品是否被选中
                select_checkbox = self.main_table.cellWidget(row_idx, 0)
                if select_checkbox and select_checkbox.isChecked():
                    sample_code = self.main_table.item(row_idx, 1).text()
                    selected_samples.append(sample_code)
                    total_selected += 1
                    
                    # 收集选择的试验项目
                    test_selections[sample_code] = []
                    basic_cols = 5  # 基本信息列数
                    end_col = basic_cols + len(self.test_groups)  # 试验项目组结束列
                    
                    for col_idx in range(basic_cols, end_col):
                        test_checkbox = self.main_table.cellWidget(row_idx, col_idx)
                        if test_checkbox and test_checkbox.isChecked():
                            # 获取试验项目组名称
                            test_group = test_checkbox.property("test_group")
                            # 获取该试验项目组对应的所有试验项目ID
                            test_type_ids = self.test_group_items_mapping.get(test_group, [])
                            # 添加到选择的试验项目列表
                            test_selections[sample_code].extend(test_type_ids)
                            
                            # 更新统计信息
                            if test_group in test_group_stats:
                                test_group_stats[test_group] += 1
                            else:
                                test_group_stats[test_group] = 1
            
            # 显示统计信息
            print(f"\n送样单统计信息：")
            print(f"选中样品数量：{total_selected}")
            print(f"试验项目组选择情况：")
            for test_group, count in test_group_stats.items():
                print(f"  {test_group}: {count}次选择")
            
            if not selected_samples:
                QMessageBox.warning(self, "警告", "请选择至少一个样品")
                return
            
            # 检查每个样品是否选择了至少一个试验项目
            for sample_code, test_type_ids in test_selections.items():
                if not test_type_ids:
                    QMessageBox.warning(self, "警告", f"样品 {sample_code} 未选择任何试验项目")
                    return
            
            # 生成送样单，不自动保存，由用户选择保存位置
            df_delivery, df_test_task = self.test_module.generate_delivery_order(
                selected_samples, lab_name, deliverer, delivery_date, 
                self.receive_person_edit.text().strip(), delivery_code, save_excel=False, 
                project_id=self.current_project_id
            )
            
            # 添加项目信息到送样单数据
            if self.current_project_id:
                df_delivery['项目ID'] = self.current_project_id
                df_test_task['项目ID'] = self.current_project_id
            
            # 确保所有样品都与当前项目关联
            for sample_code in selected_samples:
                try:
                    # 查询样品ID
                    sample_query = "SELECT id, drilling_id FROM samples WHERE sample_code = ?"
                    sample_result = self.db_manager.execute_query(sample_query, (sample_code,))
                    if sample_result:
                        sample_id = sample_result[0]['id']
                        drilling_id = sample_result[0]['drilling_id']
                        
                        # 确保钻孔与当前项目关联
                        if self.current_project_id:
                            update_query = "UPDATE drilling_points SET project_id = ? WHERE id = ?"
                            self.db_manager.execute_update(update_query, (self.current_project_id, drilling_id))
                            
                            # 确保送样单与当前项目关联
                            delivery_query = "UPDATE delivery_order SET project_id = ? WHERE sample_id = ?"
                            self.db_manager.execute_update(delivery_query, (self.current_project_id, sample_id))
                except Exception as e:
                    print(f"更新样品关联失败: {e}")
            
            # 检查试验任务数据是否为空
            if df_test_task.empty:
                # 如果为空，尝试从数据库中获取试验任务数据
                try:
                    # 查询送样单ID
                    delivery_query = "SELECT id FROM delivery_order WHERE delivery_code LIKE ?"
                    delivery_result = self.db_manager.execute_query(delivery_query, (f"{delivery_code}%",))
                    
                    if delivery_result:
                        # 收集所有送样单ID
                        delivery_ids = [result['id'] for result in delivery_result]
                        
                        # 查询所有试验任务
                        # 构建IN子句的参数占位符
                        in_placeholders = ','.join(['?']*len(delivery_ids))
                        test_task_query = f"""
                            SELECT do.delivery_code, s.sample_code, 
                                   tt.test_category, tt.test_name, tt.test_subtype, 
                                   tt.test_standard, ta.test_params
                            FROM test_assignment ta
                            JOIN delivery_order do ON ta.delivery_id = do.id
                            JOIN samples s ON do.sample_id = s.id
                            JOIN test_type_dict tt ON ta.test_type_id = tt.id
                            WHERE do.id IN ({in_placeholders})
                        """
                        test_task_result = self.db_manager.execute_query(
                            test_task_query, delivery_ids
                        )
                        
                        # 构建试验任务数据
                        test_task_data = []
                        for task in test_task_result:
                            test_task_data.append({
                                '送样单编号': task['delivery_code'],
                                '样品编号': task['sample_code'],
                                '试验大类': task['test_category'],
                                '试验名称': task['test_name'],
                                '试验子类型': task['test_subtype'],
                                '试验标准': task['test_standard'],
                                '试验参数': task['test_params'],
                                '是否必做': '是'
                            })
                        
                        # 生成DataFrame
                        df_test_task = pd.DataFrame(test_task_data)
                except Exception as db_error:
                    print(f"从数据库获取试验任务失败: {db_error}")
            
            # 导出到Excel文件
            from PyQt5.QtWidgets import QFileDialog
            import os
            
            # 打开文件保存对话框
            options = QFileDialog.Options()
            default_filename = f"送样单_{delivery_code}.xlsx"
            file_path, _ = QFileDialog.getSaveFileName(
                self, "保存送样单", default_filename, "Excel Files (*.xlsx);;All Files (*)", options=options
            )
            
            if file_path:
                try:
                    # 创建Excel写入器
                    with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                        # 写入送样单信息
                        df_delivery.to_excel(writer, sheet_name='送样单信息', index=False)
                        # 写入试验任务信息
                        df_test_task.to_excel(writer, sheet_name='试验任务', index=False)
                    
                    QMessageBox.information(self, "成功", f"送样单生成成功！\n送样单编号: {delivery_code}\n样品数量: {len(selected_samples)}\n已保存到: {file_path}")
                except Exception as excel_error:
                    QMessageBox.critical(self, "错误", f"导出Excel文件失败: {str(excel_error)}")
                    import traceback
                    print(f"导出Excel错误堆栈: {traceback.format_exc()}")
                    return
            else:
                QMessageBox.information(self, "成功", f"送样单生成成功！\n送样单编号: {delivery_code}\n样品数量: {len(selected_samples)}\n未保存到文件")
            
            self.close()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"生成送样单失败: {str(e)}")
            import traceback
            print(f"生成送样单错误堆栈: {traceback.format_exc()}")
    
    def closeEvent(self, event):
        """
        窗口关闭事件
        """
        if self.db_manager:
            self.db_manager.disconnect()
        event.accept()


# 测试代码
if __name__ == "__main__":
    from PyQt5.QtWidgets import QApplication
    app = QApplication(sys.argv)
    window = DeliveryOrderWindow()
    window.show()
    sys.exit(app.exec_())
