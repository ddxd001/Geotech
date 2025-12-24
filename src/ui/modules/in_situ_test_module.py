#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
原位测试模块
为每种原位测试类型提供单独的输入窗口
"""

import sys
import os
# 添加src目录到Python路径
sys.path.insert(0, os.path.abspath(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))))

from PyQt5.QtWidgets import (QApplication, QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QLineEdit,
                           QComboBox, QDateEdit, QTextEdit, QPushButton, QTableWidget, QTableWidgetItem,
                           QMessageBox, QGroupBox, QFormLayout, QScrollArea, QWidget, QHeaderView,
                           QDoubleSpinBox, QSpinBox, QDialogButtonBox, QFrame, QCheckBox, QListWidget, QListWidgetItem)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QFont
import sqlite3
from datetime import datetime
from .in_situ_test_table_dialog import InSituTestTableDialog


class InSituTestModule(QWidget):
    """原位测试模块主类"""
    
    def __init__(self, project_id=None, business_manager=None, parent=None):
        super().__init__(parent)
        # 初始化project_id，确保它是None或数值类型
        if project_id is None or isinstance(project_id, (int, str, float)):
            self.project_id = project_id
        elif hasattr(project_id, 'id'):
            self.project_id = project_id.id
        else:
            self.project_id = None
        self.business_manager = business_manager
        self.db_path = "D:/1/Geotech/data/geot.db"
        
        # 初始化钻孔列表为空列表
        self.drilling_points = []
        
        self.setup_ui()
        
        # 加载钻孔列表
        self.load_drilling_points()
        
    def set_selected_project(self, project):
        """设置当前选中的项目"""
        if project and hasattr(project, 'id'):
            # 确保project_id是整数类型
            self.project_id = int(project.id)
            # 尝试使用business_manager获取钻孔数据
            if self.business_manager:
                try:
                    # 获取钻孔数据，确保使用整数类型的project_id
                    drillings = self.business_manager.drilling_manager.get_drillings_by_project(self.project_id)
                    # 转换为元组列表格式，与原有代码兼容
                    # 修复属性名：使用point_code而不是drill_code
                    self.drilling_points = [(d.id, d.point_code) for d in drillings]
                except Exception as e:
                    QMessageBox.warning(self, "警告", f"使用business_manager获取钻孔数据失败: {str(e)}")
                    # 如果business_manager获取钻孔数据失败，使用原有方式获取
                    self.load_drilling_points()
            else:
                # 如果business_manager不可用，使用原有方式获取
                self.load_drilling_points()
            # 更新测试数据，确保只显示当前项目的试验数据
            self.load_test_data()
    
    def setup_ui(self):
        """设置UI界面"""
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 标题
        title_label = QLabel("原位测试数据管理")
        title_label.setFont(QFont("Arial", 14, QFont.Bold))
        main_layout.addWidget(title_label)
        
        # 分栏布局：左侧钻孔列表，右侧测试数据
        splitter_layout = QHBoxLayout()
        
        # 左侧：钻孔列表
        left_panel = QGroupBox("当前项目钻孔列表")
        left_layout = QVBoxLayout(left_panel)
        
        # 钻孔列表
        self.drilling_list = QListWidget()
        self.drilling_list.setSelectionMode(QListWidget.SingleSelection)
        self.drilling_list.setMinimumWidth(150)
        # 连接钻孔选择信号
        self.drilling_list.currentItemChanged.connect(self.on_drilling_selected)
        left_layout.addWidget(self.drilling_list)
        
        # 右侧：测试数据管理
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        # 测试类型选择
        test_type_layout = QHBoxLayout()
        test_type_layout.addWidget(QLabel("选择测试类型:"))
        
        self.test_type_combo = QComboBox()
        self.test_type_combo.addItems([
            "全部测试",
            "标准贯入试验", 
            "动力触探试验", 
            "十字板剪切试验",
            "载荷试验",
            "静力触探",
            "波速试验",
            "旁压试验",
            "渗透试验"
        ])
        # 连接测试类型变化信号
        self.test_type_combo.currentIndexChanged.connect(self.load_test_data)
        test_type_layout.addWidget(self.test_type_combo)
        
        test_type_layout.addStretch()
        right_layout.addLayout(test_type_layout)
        
        # 分隔线
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        right_layout.addWidget(line)
        
        # 操作按钮
        button_layout = QHBoxLayout()
        
        self.btn_add_test = QPushButton("添加测试")
        self.btn_add_test.clicked.connect(self.add_test)
        button_layout.addWidget(self.btn_add_test)
        
        self.btn_table_input = QPushButton("表格输入")
        self.btn_table_input.clicked.connect(self.table_input)
        button_layout.addWidget(self.btn_table_input)
        
        self.btn_view_tests = QPushButton("查看测试数据")
        self.btn_view_tests.clicked.connect(self.view_tests)
        button_layout.addWidget(self.btn_view_tests)
        
        self.btn_validate = QPushButton("验证数据合理性")
        self.btn_validate.clicked.connect(self.validate_test_data)
        button_layout.addWidget(self.btn_validate)
        
        button_layout.addStretch()
        right_layout.addLayout(button_layout)
        
        # 测试数据表格
        self.test_table = QTableWidget()
        self.test_table.setColumnCount(7)
        self.test_table.setHorizontalHeaderLabels([
            "ID", "测试类型", "钻孔编号", "测试深度", "主要结果", "测试日期", "状态"
        ])
        
        # 设置表格属性
        self.test_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.test_table.setSelectionMode(QTableWidget.SingleSelection)
        self.test_table.setEditTriggers(QTableWidget.NoEditTriggers)
        
        # 设置列宽策略
        header = self.test_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Fixed)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        header.setSectionResizeMode(3, QHeaderView.Stretch)
        header.setSectionResizeMode(4, QHeaderView.Stretch)
        header.setSectionResizeMode(5, QHeaderView.Stretch)
        header.setSectionResizeMode(6, QHeaderView.Stretch)
        
        # 隐藏ID列
        self.test_table.setColumnHidden(0, True)
        
        right_layout.addWidget(self.test_table)
        
        # 将左右面板添加到分栏布局
        splitter_layout.addWidget(left_panel)
        splitter_layout.addWidget(right_panel, 2)  # 右侧占2/3宽度
        main_layout.addLayout(splitter_layout)
        
        # 加载数据
        self.load_drilling_points()
        self.load_test_data()
    
    def load_drilling_points(self):
        """加载钻孔点数据"""
        try:
            print(f"[DEBUG] 开始加载钻孔数据，当前project_id: {self.project_id}")
            self.drilling_points = []
            
            # 获取project_id
            project_id = None
            
            # 1. 优先使用实例属性self.project_id
            if self.project_id is not None:
                if isinstance(self.project_id, (int, str, float)):
                    project_id = int(self.project_id)
                elif hasattr(self.project_id, 'id'):
                    project_id = int(self.project_id.id)
            
            # 2. 如果self.project_id无效，尝试从business_manager获取当前项目ID
            if project_id is None and self.business_manager:
                # 方法1: 直接获取当前项目ID
                if hasattr(self.business_manager, 'get_current_project_id'):
                    project_id = self.business_manager.get_current_project_id()
                    print(f"[DEBUG] 从business_manager获取到project_id: {project_id}")
                
                # 方法2: 如果方法1失败或返回None，获取当前项目对象
                if project_id is None and hasattr(self.business_manager, 'get_current_project'):
                    current_project = self.business_manager.get_current_project()
                    if current_project and hasattr(current_project, 'id'):
                        project_id = current_project.id
                        print(f"[DEBUG] 从current_project获取到project_id: {project_id}")
                
                # 方法3: 如果方法2失败或返回None，尝试从current_project_id属性获取
                if project_id is None and hasattr(self.business_manager, 'current_project_id'):
                    project_id = self.business_manager.current_project_id
                    print(f"[DEBUG] 从business_manager.current_project_id获取到project_id: {project_id}")
            
            # 更新实例属性self.project_id
            if project_id is not None:
                self.project_id = project_id
            
            print(f"[DEBUG] 最终确定的project_id: {project_id}")
            
            # 1. 优先从business_manager获取钻孔数据
            if self.business_manager and hasattr(self.business_manager, 'drilling_manager'):
                print(f"[DEBUG] 尝试从business_manager获取钻孔数据")
                
                # 方法1: 如果有project_id，优先获取指定项目的钻孔数据
                if project_id is not None:
                    if hasattr(self.business_manager.drilling_manager, 'get_drillings_by_project'):
                        try:
                            drillings = self.business_manager.drilling_manager.get_drillings_by_project(project_id)
                            if drillings:
                                self.drilling_points = [(d.id, getattr(d, 'point_code', getattr(d, 'drill_code', f'钻孔{d.id}'))) for d in drillings]
                                print(f"[DEBUG] 从business_manager获取到项目{project_id}的 {len(self.drilling_points)} 个钻孔数据")
                        except Exception as e:
                            print(f"[DEBUG] 从business_manager获取指定项目钻孔数据失败: {str(e)}")
                
                # 方法2: 如果没有project_id或获取指定项目失败，获取所有钻孔数据
                if not self.drilling_points:
                    if hasattr(self.business_manager.drilling_manager, 'get_all_drillings'):
                        try:
                            drillings = self.business_manager.drilling_manager.get_all_drillings()
                            if drillings:
                                # 转换为元组列表格式，支持point_code和drill_code两种属性名
                                self.drilling_points = []
                                for d in drillings:
                                    # 优先使用point_code，其次使用drill_code，最后使用id
                                    point_code = getattr(d, 'point_code', getattr(d, 'drill_code', f'钻孔{d.id}'))
                                    self.drilling_points.append((d.id, point_code))
                                print(f"[DEBUG] 从business_manager获取到 {len(self.drilling_points)} 个钻孔数据")
                                print(f"[DEBUG] 钻孔数据示例: {self.drilling_points[:3]}")
                        except Exception as e:
                            print(f"[DEBUG] 从business_manager获取所有钻孔数据失败: {str(e)}")
            
            # 2. 如果business_manager获取失败，尝试从数据库获取
            if not self.drilling_points:
                print(f"[DEBUG] 从business_manager获取失败，尝试从数据库获取钻孔数据")
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                if project_id is not None:
                    # 使用project_id查询钻孔数据
                    cursor.execute("SELECT id, point_code FROM drilling_points WHERE project_id = ?", (project_id,))
                    self.drilling_points = cursor.fetchall()
                    print(f"[DEBUG] 使用project_id {project_id} 从数据库加载到 {len(self.drilling_points)} 个钻孔数据")
                else:
                    # 查询所有钻孔数据
                    cursor.execute("SELECT id, point_code FROM drilling_points")
                    self.drilling_points = cursor.fetchall()
                    print(f"[DEBUG] 从数据库加载到所有 {len(self.drilling_points)} 个钻孔数据")
                conn.close()
            
            print(f"[DEBUG] 最终获取到 {len(self.drilling_points)} 个钻孔数据")
            # 更新钻孔列表显示
            self.update_drilling_list()
        except Exception as e:
            print(f"[DEBUG] 加载钻孔数据失败: {str(e)}")
            import traceback
            print(f"[DEBUG] 错误堆栈: {traceback.format_exc()}")
            # 只在严重错误时显示错误消息，避免频繁弹窗
            if "no such table" in str(e).lower():
                QMessageBox.critical(self, "错误", f"数据库表不存在: {str(e)}")
            else:
                QMessageBox.warning(self, "警告", f"加载钻孔数据失败: {str(e)}")
            self.drilling_points = []
            # 更新钻孔列表显示
            self.update_drilling_list()
            
    def update_drilling_list(self):
        """更新钻孔列表显示"""
        # 清空列表
        self.drilling_list.clear()
        # 添加钻孔到列表
        for drill_id, drill_code in self.drilling_points:
            item = QListWidgetItem(drill_code)
            item.setData(Qt.UserRole, drill_id)
            self.drilling_list.addItem(item)
            
    def on_drilling_selected(self, current, previous):
        """处理钻孔选择事件"""
        # 加载所选钻孔的测试数据
        self.load_test_data()
        
    def get_selected_drilling_id(self):
        """获取当前选择的钻孔ID"""
        selected_item = self.drilling_list.currentItem()
        if selected_item:
            return selected_item.data(Qt.UserRole)
        return None
    
    def load_test_data(self):
        """加载测试数据"""
        try:
            # 获取当前选择的测试类型
            current_test_type = self.test_type_combo.currentText()
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 初始化查询结果列表
            all_tests = []
            
            # 测试类型映射到表名和查询SQL
            test_type_queries = {
                "标准贯入试验": {
                    "table": "standard_penetration_tests",
                    "sql": '''
                        SELECT spt.id, '标准贯入试验' as test_type, dp.point_code, spt.test_depth, 
                               spt.blow_count || '击' as test_result, 
                               spt.created_at
                        FROM standard_penetration_tests spt
                        JOIN drilling_points dp ON spt.drilling_point_id = dp.id
                        {project_filter}
                        ORDER BY spt.created_at DESC
                    '''
                },
                "动力触探试验": {
                    "table": "dynamic_penetration_tests",
                    "sql": '''
                        SELECT dpt.id, '动力触探试验' as test_type, dp.point_code, dpt.test_depth, 
                               CASE 
                                   WHEN dpt.n10_value > 0 THEN dpt.n10_value || '击' 
                                   WHEN dpt.n635_value > 0 THEN dpt.n635_value || '击' 
                                   WHEN dpt.n120_value > 0 THEN dpt.n120_value || '击' 
                                   ELSE '' 
                               END as test_result, 
                               dpt.created_at
                        FROM dynamic_penetration_tests dpt
                        JOIN drilling_points dp ON dpt.drilling_point_id = dp.id
                        {project_filter}
                        ORDER BY dpt.created_at DESC
                    '''
                },
                "十字板剪切试验": {
                    "table": "vane_shear_tests",
                    "sql": '''
                        SELECT vst.id, '十字板剪切试验' as test_type, dp.point_code, vst.test_depth, 
                               vst.undisturbed_shear_strength || 'kPa' as test_result, 
                               vst.created_at
                        FROM vane_shear_tests vst
                        JOIN drilling_points dp ON vst.drilling_point_id = dp.id
                        {project_filter}
                        ORDER BY vst.created_at DESC
                    '''
                },
                "载荷试验": {
                    "table": "load_tests",
                    "sql": '''
                        SELECT lt.id, '载荷试验' as test_type, dp.point_code, lt.test_depth, 
                               lt.ultimate_load || 'kN' as test_result, 
                               lt.created_at
                        FROM load_tests lt
                        JOIN drilling_points dp ON lt.drilling_point_id = dp.id
                        {project_filter}
                        ORDER BY lt.created_at DESC
                    '''
                },
                "静力触探": {
                    "table": "static_cone_tests",
                    "sql": '''
                        SELECT sct.id, '静力触探' as test_type, dp.point_code, sct.test_depth, 
                               sct.qc || 'MPa' as test_result, 
                               sct.created_at
                        FROM static_cone_tests sct
                        JOIN drilling_points dp ON sct.drilling_point_id = dp.id
                        {project_filter}
                        ORDER BY sct.created_at DESC
                    '''
                },
                "波速试验": {
                    "table": "wave_velocity_tests",
                    "sql": '''
                        SELECT wvt.id, '波速试验' as test_type, dp.point_code, wvt.test_depth, 
                               wvt.compression_wave_velocity || 'm/s' as test_result, 
                               wvt.created_at
                        FROM wave_velocity_tests wvt
                        JOIN drilling_points dp ON wvt.drilling_point_id = dp.id
                        {project_filter}
                        ORDER BY wvt.created_at DESC
                    '''
                },
                "旁压试验": {
                    "table": "pressuremeter_tests",
                    "sql": '''
                        SELECT pt.id, '旁压试验' as test_type, dp.point_code, pt.test_depth, 
                               pt.limit_pressure || 'kPa' as test_result, 
                               pt.created_at
                        FROM pressuremeter_tests pt
                        JOIN drilling_points dp ON pt.drilling_point_id = dp.id
                        {project_filter}
                        ORDER BY pt.created_at DESC
                    '''
                },
                "渗透试验": {
                    "table": "permeability_tests",
                    "sql": '''
                        SELECT pt.id, '渗透试验' as test_type, dp.point_code, pt.test_depth, 
                               pt.permeability_coefficient || 'cm/s' as test_result, 
                               pt.created_at
                        FROM permeability_tests pt
                        JOIN drilling_points dp ON pt.drilling_point_id = dp.id
                        {project_filter}
                        ORDER BY pt.created_at DESC
                    '''
                }
            }
            
            # 构建过滤条件
            filters = []
            params = []
            
            # 确保project_id被正确设置
            project_id = self.project_id
            
            # 1. 检查当前project_id是否有效
            if project_id is not None:
                if isinstance(project_id, (int, str, float)):
                    project_id = int(project_id)
                elif hasattr(project_id, 'id'):
                    project_id = int(project_id.id)
                else:
                    project_id = None
            
            # 2. 如果project_id无效，尝试从business_manager获取
            if project_id is None and self.business_manager:
                # 方法1: 直接获取当前项目ID
                if hasattr(self.business_manager, 'get_current_project_id'):
                    project_id = self.business_manager.get_current_project_id()
                    print(f"[DEBUG] 从business_manager获取到project_id: {project_id}")
                # 方法2: 获取当前项目对象
                elif hasattr(self.business_manager, 'get_current_project'):
                    current_project = self.business_manager.get_current_project()
                    if current_project and hasattr(current_project, 'id'):
                        project_id = current_project.id
                        print(f"[DEBUG] 从current_project获取到project_id: {project_id}")
            
            # 3. 添加项目过滤条件
            if project_id is not None:
                filters.append("dp.project_id = ?")
                params.append(project_id)
            
            # 4. 添加钻孔过滤条件
            selected_drilling_id = self.get_selected_drilling_id()
            if selected_drilling_id is not None:
                filters.append("dp.id = ?")
                params.append(selected_drilling_id)
            
            # 5. 构建最终的过滤条件
            project_filter = ""
            if filters:
                project_filter = "WHERE " + " AND ".join(filters)
            
            # 根据测试类型执行查询
            if current_test_type == "全部测试":
                # 查询所有测试类型的数据
                for test_type, query_info in test_type_queries.items():
                    try:
                        # 先检查表是否存在
                        cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{query_info['table']}'")
                        if cursor.fetchone():
                            # 表存在，执行查询
                            sql = query_info['sql'].format(project_filter=project_filter)
                            cursor.execute(sql, params)
                            all_tests.extend(cursor.fetchall())
                    except Exception as table_e:
                        # 忽略单个表的查询错误，继续查询其他表
                        print(f"[DEBUG] 查询{test_type}数据失败: {str(table_e)}")
            else:
                # 查询特定测试类型的数据
                if current_test_type in test_type_queries:
                    query_info = test_type_queries[current_test_type]
                    try:
                        # 先检查表是否存在
                        cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{query_info['table']}'")
                        if cursor.fetchone():
                            # 表存在，执行查询
                            sql = query_info['sql'].format(project_filter=project_filter)
                            cursor.execute(sql, params)
                            all_tests.extend(cursor.fetchall())
                    except Exception as table_e:
                        # 显示特定测试类型的查询错误
                        print(f"[DEBUG] 查询{current_test_type}数据失败: {str(table_e)}")
            
            conn.close()
            
            # 填充表格
            self.test_table.setRowCount(0)
            for row, test in enumerate(all_tests):
                self.test_table.insertRow(row)
                for col, value in enumerate(test):
                    item = QTableWidgetItem(str(value) if value is not None else "")
                    self.test_table.setItem(row, col, item)
                # 设置第6列（状态列）为"已完成"
                self.test_table.setItem(row, 6, QTableWidgetItem("已完成"))
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载测试数据失败: {str(e)}")
    
    def add_test(self):
        """添加测试数据 - 使用表格输入方式"""
        test_type = self.test_type_combo.currentText()
        
        # 确保钻孔数据已加载
        if not self.drilling_points:
            self.load_drilling_points()
            # 如果仍然没有钻孔数据，尝试从business_manager获取当前项目
            if not self.drilling_points and self.business_manager:
                print(f"[DEBUG] 首次加载钻孔数据失败，尝试从business_manager获取当前项目")
                # 尝试获取当前项目
                if hasattr(self.business_manager, 'get_current_project'):
                    current_project = self.business_manager.get_current_project()
                    if current_project and hasattr(current_project, 'id'):
                        print(f"[DEBUG] 从business_manager获取到当前项目: {current_project.id}")
                        # 设置当前项目
                        self.set_selected_project(current_project)
                        # 再次尝试加载钻孔数据
                        self.load_drilling_points()
            
            # 如果仍然没有钻孔数据，尝试直接从数据库获取所有钻孔数据
            if not self.drilling_points:
                print(f"[DEBUG] 从business_manager获取当前项目后仍然没有钻孔数据，尝试直接从数据库获取所有钻孔数据")
                try:
                    conn = sqlite3.connect(self.db_path)
                    cursor = conn.cursor()
                    # 直接获取所有钻孔数据，不考虑project_id
                    cursor.execute("SELECT id, point_code FROM drilling_points")
                    self.drilling_points = cursor.fetchall()
                    conn.close()
                    print(f"[DEBUG] 直接从数据库获取到 {len(self.drilling_points)} 个钻孔数据")
                except Exception as e:
                    print(f"[DEBUG] 直接从数据库获取钻孔数据失败: {str(e)}")
            
            # 如果仍然没有钻孔数据，尝试从business_manager的drilling_manager获取所有钻孔数据
            if not self.drilling_points and self.business_manager and hasattr(self.business_manager, 'drilling_manager'):
                print(f"[DEBUG] 直接从数据库获取钻孔数据失败，尝试从business_manager.drilling_manager获取所有钻孔数据")
                try:
                    if hasattr(self.business_manager.drilling_manager, 'get_all_drillings'):
                        drillings = self.business_manager.drilling_manager.get_all_drillings()
                        self.drilling_points = [(d.id, d.point_code) for d in drillings]
                        print(f"[DEBUG] 从business_manager.drilling_manager获取到 {len(self.drilling_points)} 个钻孔数据")
                except Exception as e:
                    print(f"[DEBUG] 从business_manager.drilling_manager获取所有钻孔数据失败: {str(e)}")
            
            # 如果仍然没有钻孔数据，显示警告
            if not self.drilling_points:
                QMessageBox.warning(self, "警告", "没有找到可用的钻孔数据，请先选择项目或添加钻孔")
                return
        
        # 测试类型映射
        test_type_map = {
            "标准贯入试验": "standard_penetration",
            "动力触探试验": "dynamic_penetration",
            "十字板剪切试验": "vane_shear",
            "载荷试验": "load_test",
            "静力触探": "static_cone",
            "波速试验": "wave_velocity",
            "旁压试验": "pressuremeter",
            "渗透试验": "permeability"
        }
        
        # 获取内部测试类型标识符
        internal_test_type = test_type_map.get(test_type, "standard_penetration")
        
        # 创建表格输入对话框
        dialog = InSituTestTableDialog(self.project_id, self.drilling_points, self.db_path, internal_test_type, self)
        
        if dialog.exec_() == QDialog.Accepted:
            self.load_test_data()
    
    def table_input(self):
        """表格输入测试数据"""
        test_type = self.test_type_combo.currentText()
        
        # 确保钻孔数据已加载
        if not self.drilling_points:
            self.load_drilling_points()
            # 如果仍然没有钻孔数据，尝试从business_manager获取当前项目
            if not self.drilling_points and self.business_manager:
                print(f"[DEBUG] 首次加载钻孔数据失败，尝试从business_manager获取当前项目")
                # 尝试获取当前项目
                if hasattr(self.business_manager, 'get_current_project'):
                    current_project = self.business_manager.get_current_project()
                    if current_project and hasattr(current_project, 'id'):
                        print(f"[DEBUG] 从business_manager获取到当前项目: {current_project.id}")
                        # 设置当前项目
                        self.set_selected_project(current_project)
                        # 再次尝试加载钻孔数据
                        self.load_drilling_points()
            
            # 如果仍然没有钻孔数据，尝试直接从数据库获取所有钻孔数据
            if not self.drilling_points:
                print(f"[DEBUG] 从business_manager获取当前项目后仍然没有钻孔数据，尝试直接从数据库获取所有钻孔数据")
                try:
                    conn = sqlite3.connect(self.db_path)
                    cursor = conn.cursor()
                    # 直接获取所有钻孔数据，不考虑project_id
                    cursor.execute("SELECT id, point_code FROM drilling_points")
                    self.drilling_points = cursor.fetchall()
                    conn.close()
                    print(f"[DEBUG] 直接从数据库获取到 {len(self.drilling_points)} 个钻孔数据")
                except Exception as e:
                    print(f"[DEBUG] 直接从数据库获取钻孔数据失败: {str(e)}")
            
            # 如果仍然没有钻孔数据，尝试从business_manager的drilling_manager获取所有钻孔数据
            if not self.drilling_points and self.business_manager and hasattr(self.business_manager, 'drilling_manager'):
                print(f"[DEBUG] 直接从数据库获取钻孔数据失败，尝试从business_manager.drilling_manager获取所有钻孔数据")
                try:
                    if hasattr(self.business_manager.drilling_manager, 'get_all_drillings'):
                        drillings = self.business_manager.drilling_manager.get_all_drillings()
                        self.drilling_points = [(d.id, d.point_code) for d in drillings]
                        print(f"[DEBUG] 从business_manager.drilling_manager获取到 {len(self.drilling_points)} 个钻孔数据")
                except Exception as e:
                    print(f"[DEBUG] 从business_manager.drilling_manager获取所有钻孔数据失败: {str(e)}")
            
            # 如果仍然没有钻孔数据，显示警告
            if not self.drilling_points:
                QMessageBox.warning(self, "警告", "没有找到可用的钻孔数据，请先选择项目或添加钻孔")
                return
        
        # 测试类型映射
        test_type_map = {
            "标准贯入试验": "standard_penetration",
            "动力触探试验": "dynamic_penetration",
            "十字板剪切试验": "vane_shear",
            "载荷试验": "load_test",
            "静力触探": "static_cone",
            "波速试验": "wave_velocity",
            "旁压试验": "pressuremeter",
            "渗透试验": "permeability"
        }
        
        # 获取内部测试类型标识符
        internal_test_type = test_type_map.get(test_type, "standard_penetration")
        
        # 创建表格输入对话框
        dialog = InSituTestTableDialog(self.project_id, self.drilling_points, self.db_path, internal_test_type, self)
        
        if dialog.exec_() == QDialog.Accepted:
            self.load_test_data()
    
    def validate_test_data(self):
        """验证测试数据合理性"""
        # 获取选中的测试
        selected_rows = self.test_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "警告", "请先选择一条测试记录")
            return
        
        row = selected_rows[0].row()
        test_id = int(self.test_table.item(row, 0).text())
        test_type = self.test_table.item(row, 1).text()
        
        # 根据测试类型执行相应的验证
        validation_result = self.validate_specific_test(test_id, test_type)
        
        if validation_result["is_valid"]:
            QMessageBox.information(self, "验证结果", f"测试数据合理\n{validation_result['message']}")
        else:
            QMessageBox.warning(self, "验证结果", f"测试数据存在问题\n{validation_result['message']}")
    
    def validate_specific_test(self, test_id, test_type):
        """验证特定类型的测试数据"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            if test_type == "标准贯入试验":
                # 验证标准贯入试验数据
                cursor.execute('''
                    SELECT n_value, corrected_n_value, test_depth 
                    FROM standard_penetration_tests 
                    WHERE id = ?
                ''', (test_id,))
                test = cursor.fetchone()
                
                if not test:
                    return {"is_valid": False, "message": "测试数据不存在"}
                
                n_value, corrected_n, depth = test
                issues = []
                
                # 验证N值范围
                if n_value < 0 or n_value > 100:
                    issues.append(f"实测锤击数N值({n_value})超出合理范围(0-100)")
                
                # 验证修正N值
                if corrected_n and (corrected_n < 0 or corrected_n > 150):
                    issues.append(f"修正N值({corrected_n})超出合理范围(0-150)")
                
                # 验证深度合理性
                if depth < 0:
                    issues.append(f"测试深度({depth})不能为负数")
                
                if issues:
                    return {"is_valid": False, "message": "\n".join(issues)}
                else:
                    return {"is_valid": True, "message": "所有指标均在合理范围内"}
            
            elif test_type == "动力触探试验":
                # 验证动力触探试验数据
                cursor.execute('''
                    SELECT n10_value, n635_value, n120_value, test_depth 
                    FROM dynamic_penetration_tests 
                    WHERE id = ?
                ''', (test_id,))
                test = cursor.fetchone()
                
                if not test:
                    return {"is_valid": False, "message": "测试数据不存在"}
                
                n10, n635, n120, depth = test
                issues = []
                
                # 验证N10值
                if n10 < 0 or n10 > 50:
                    issues.append(f"N10值({n10})超出合理范围(0-50)")
                
                # 验证N63.5值
                if n635 < 0 or n635 > 100:
                    issues.append(f"N63.5值({n635})超出合理范围(0-100)")
                
                # 验证N120值
                if n120 < 0 or n120 > 200:
                    issues.append(f"N120值({n120})超出合理范围(0-200)")
                
                # 验证深度合理性
                if depth < 0:
                    issues.append(f"测试深度({depth})不能为负数")
                
                if issues:
                    return {"is_valid": False, "message": "\n".join(issues)}
                else:
                    return {"is_valid": True, "message": "所有指标均在合理范围内"}
            
            elif test_type == "十字板剪切试验":
                # 验证十字板剪切试验数据
                cursor.execute('''
                    SELECT undisturbed_shear_strength, remolded_shear_strength, sensitivity, test_depth 
                    FROM vane_shear_tests 
                    WHERE id = ?
                ''', (test_id,))
                test = cursor.fetchone()
                
                if not test:
                    return {"is_valid": False, "message": "测试数据不存在"}
                
                shear_strength, remolded_strength, sensitivity, depth = test
                issues = []
                
                # 验证剪切强度
                if shear_strength < 0 or shear_strength > 500:
                    issues.append(f"原状土剪切强度({shear_strength})超出合理范围(0-500 kPa)")
                
                # 验证重塑强度
                if remolded_strength < 0 or remolded_strength > 200:
                    issues.append(f"重塑土剪切强度({remolded_strength})超出合理范围(0-200 kPa)")
                
                # 验证灵敏度
                if sensitivity < 1 or sensitivity > 100:
                    issues.append(f"灵敏度({sensitivity})超出合理范围(1-100)")
                
                # 验证深度合理性
                if depth < 0:
                    issues.append(f"测试深度({depth})不能为负数")
                
                if issues:
                    return {"is_valid": False, "message": "\n".join(issues)}
                else:
                    return {"is_valid": True, "message": "所有指标均在合理范围内"}
            
            # 其他测试类型的验证逻辑可以在这里添加
            else:
                return {"is_valid": True, "message": f"{test_type}的验证功能正在开发中"}
            
        except Exception as e:
            return {"is_valid": False, "message": f"验证过程中发生错误: {str(e)}"}
        finally:
            conn.close()
    
    def view_tests(self):
        """查看测试数据"""
        # 获取选中的测试
        selected_rows = self.test_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "警告", "请先选择一条测试记录")
            return
        
        row = selected_rows[0].row()
        test_id = int(self.test_table.item(row, 0).text())
        test_type = self.test_table.item(row, 1).text()
        
        # 确保钻孔数据已加载
        if not self.drilling_points:
            self.load_drilling_points()
        
        # 根据测试类型选择对应的查看窗口
        if test_type == "标准贯入试验":
            dialog = StandardPenetrationTestDialog(self.project_id, self.drilling_points, self.db_path, self, test_id)
        elif test_type == "动力触探试验":
            dialog = DynamicPenetrationTestDialog(self.project_id, self.drilling_points, self.db_path, self, test_id)
        elif test_type == "十字板剪切试验":
            dialog = VaneShearTestDialog(self.project_id, self.drilling_points, self.db_path, self, test_id)
        elif test_type == "载荷试验":
            dialog = LoadTestDialog(self.project_id, self.drilling_points, self.db_path, self, test_id)
        elif test_type == "静力触探":
            dialog = StaticConePenetrationDialog(self.project_id, self.drilling_points, self.db_path, self, test_id)
        elif test_type == "波速试验":
            dialog = WaveVelocityTestDialog(self.project_id, self.drilling_points, self.db_path, self, test_id)
        elif test_type == "旁压试验":
            dialog = PressuremeterTestDialog(self.project_id, self.drilling_points, self.db_path, self, test_id)
        elif test_type == "渗透试验":
            dialog = PermeabilityTestDialog(self.project_id, self.drilling_points, self.db_path, self, test_id)
        else:
            QMessageBox.warning(self, "警告", "未知的测试类型")
            return
        
        dialog.exec_()


class StandardPenetrationTestDialog(QDialog):
    """标准贯入试验输入窗口 - 表格输入版本"""
    
    def __init__(self, project_id, drilling_points, db_path, parent=None, test_id=None):
        super().__init__(parent)
        self.project_id = project_id
        self.drilling_points = drilling_points
        self.db_path = db_path
        self.test_id = test_id
        
        self.setWindowTitle("标准贯入试验")
        self.setModal(True)
        self.setMinimumWidth(1000)
        self.setMinimumHeight(600)
        
        self.setup_ui()
        
        if test_id:
            self.load_test_data()
        else:
            # 当没有test_id时，手动调用on_drilling_changed方法，加载当前选择钻孔的所有测试数据
            self.on_drilling_changed()
    
    def setup_ui(self):
        """设置UI界面"""
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 顶部控制区域
        control_group = QGroupBox("控制选项")
        control_layout = QGridLayout(control_group)
        
        # 钻孔选择
        control_layout.addWidget(QLabel("钻孔编号:"), 0, 0)
        self.drilling_combo = QComboBox()
        self.drilling_combo.setMinimumHeight(30)
        for drill in self.drilling_points:
            self.drilling_combo.addItem(drill[1], drill[0])
        # 连接钻孔选择变化信号
        self.drilling_combo.currentIndexChanged.connect(self.on_drilling_changed)
        control_layout.addWidget(self.drilling_combo, 0, 1)
        
        # 起始深度
        control_layout.addWidget(QLabel("起始深度:"), 0, 2)
        self.start_depth_spin = QDoubleSpinBox()
        self.start_depth_spin.setMinimumHeight(30)
        self.start_depth_spin.setRange(0, 1000)
        self.start_depth_spin.setDecimals(2)
        self.start_depth_spin.setSuffix(" m")
        control_layout.addWidget(self.start_depth_spin, 0, 3)
        
        # 深度间隔
        control_layout.addWidget(QLabel("深度间隔:"), 0, 4)
        self.depth_interval_spin = QDoubleSpinBox()
        self.depth_interval_spin.setMinimumHeight(30)
        self.depth_interval_spin.setRange(0.1, 100)
        self.depth_interval_spin.setDecimals(2)
        self.depth_interval_spin.setSuffix(" m")
        self.depth_interval_spin.setValue(0.5)  # 默认0.5m间隔
        control_layout.addWidget(self.depth_interval_spin, 0, 5)
        
        # 测试日期
        control_layout.addWidget(QLabel("测试日期:"), 1, 0)
        self.test_date_edit = QDateEdit()
        self.test_date_edit.setMinimumHeight(30)
        self.test_date_edit.setCalendarPopup(True)
        self.test_date_edit.setDate(QDate.currentDate())
        control_layout.addWidget(self.test_date_edit, 1, 1)
        
        # 操作人员
        control_layout.addWidget(QLabel("操作人员:"), 1, 2)
        self.operator_edit = QLineEdit()
        self.operator_edit.setMinimumHeight(30)
        control_layout.addWidget(self.operator_edit, 1, 3)
        
        # 自动复制上一行
        self.auto_copy_check = QCheckBox("自动复制上一行数据")
        self.auto_copy_check.setChecked(True)
        control_layout.addWidget(self.auto_copy_check, 1, 4, 1, 2)
        
        main_layout.addWidget(control_group)
        
        # 表格区域
        table_group = QGroupBox("测试数据表格")
        table_layout = QVBoxLayout(table_group)
        
        # 创建表格
        self.test_table = QTableWidget()
        self.test_table.setMinimumHeight(400)
        
        # 设置表格列
        self.setup_table_columns()
        
        # 设置表格属性
        self.test_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.test_table.setSelectionMode(QTableWidget.SingleSelection)
        self.test_table.setEditTriggers(QTableWidget.AllEditTriggers)
        
        # 设置表头样式
        header = self.test_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        
        table_layout.addWidget(self.test_table)
        main_layout.addWidget(table_group)
        
        # 底部按钮区域
        button_layout = QHBoxLayout()
        
        # 添加行按钮
        self.add_row_btn = QPushButton("添加行")
        self.add_row_btn.clicked.connect(self.add_row)
        button_layout.addWidget(self.add_row_btn)
        
        # 删除行按钮
        self.delete_row_btn = QPushButton("删除行")
        self.delete_row_btn.clicked.connect(self.delete_row)
        button_layout.addWidget(self.delete_row_btn)
        
        # 批量生成按钮
        self.generate_btn = QPushButton("批量生成")
        self.generate_btn.clicked.connect(self.generate_rows)
        button_layout.addWidget(self.generate_btn)
        
        button_layout.addStretch()
        
        # 标准按钮
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        button_layout.addWidget(button_box)
        
        main_layout.addLayout(button_layout)
        
        # 连接表格信号
        self.test_table.cellChanged.connect(self.on_cell_changed)
        
        # 添加初始行
        self.add_row()
    
    def setup_table_columns(self):
        """设置表格列"""
        columns = [
            "深度(m)", "一阵击击数(击)", "贯入量(cm)", "每30cm击数(击)", 
            "杆长(m)", "杆长校正系数", "修正N值(击)", "备注"
        ]
        
        self.test_table.setColumnCount(len(columns))
        self.test_table.setHorizontalHeaderLabels(columns)
    
    def add_row(self):
        """添加一行数据"""
        row = self.test_table.rowCount()
        self.test_table.insertRow(row)
        
        # 设置默认深度
        if row == 0:
            default_depth = self.start_depth_spin.value()
        else:
            # 获取上一行深度
            prev_depth_item = self.test_table.item(row-1, 0)
            if prev_depth_item:
                try:
                    prev_depth = float(prev_depth_item.text())
                    default_depth = prev_depth + self.depth_interval_spin.value()
                except:
                    default_depth = self.start_depth_spin.value() + row * self.depth_interval_spin.value()
            else:
                default_depth = self.start_depth_spin.value() + row * self.depth_interval_spin.value()
        
        # 设置深度单元格
        depth_item = QTableWidgetItem(f"{default_depth:.2f}")
        self.test_table.setItem(row, 0, depth_item)
        
        # 自动复制上一行数据（如果勾选）
        if self.auto_copy_check.isChecked() and row > 0:
            for col in range(1, self.test_table.columnCount()):
                prev_item = self.test_table.item(row-1, col)
                if prev_item:
                    self.test_table.setItem(row, col, QTableWidgetItem(prev_item.text()))
        else:
            # 设置默认值
            self.test_table.setItem(row, 1, QTableWidgetItem("0"))  # 一阵击击数默认0击
            self.test_table.setItem(row, 2, QTableWidgetItem("30"))  # 贯入量默认30cm
            self.test_table.setItem(row, 3, QTableWidgetItem("0"))  # 每30cm击数默认0击
            self.test_table.setItem(row, 4, QTableWidgetItem("0.0"))  # 杆长默认0.0m
            self.test_table.setItem(row, 5, QTableWidgetItem("1.0"))  # 杆长校正系数默认1.0
            self.test_table.setItem(row, 6, QTableWidgetItem("0"))  # 修正N值默认0击
        
        # 自动计算初始值
        self.calculate_row(row)
    
    def delete_row(self):
        """删除选中行"""
        selected_rows = self.test_table.selectionModel().selectedRows()
        if selected_rows:
            row = selected_rows[0].row()
            self.test_table.removeRow(row)
    
    def generate_rows(self):
        """批量生成行"""
        # 清空现有行
        self.test_table.setRowCount(0)
        
        # 批量添加行
        for i in range(10):  # 默认生成10行
            self.add_row()
    
    def on_drilling_changed(self):
        """当钻孔选择变化时，加载该钻孔的已有测试数据"""
        # 获取当前选定的钻孔ID
        drilling_point_id = self.drilling_combo.currentData()
        if not drilling_point_id:
            return
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 查询该钻孔的所有标准贯入试验数据，按深度升序排列
            cursor.execute('''
                SELECT test_depth, blow_count, rod_correction_factor, corrected_n, rod_length
                FROM standard_penetration_tests
                WHERE drilling_point_id = ?
                ORDER BY test_depth ASC
            ''', (drilling_point_id,))
            
            test_data = cursor.fetchall()
            conn.close()
            
            # 清空现有表格
            self.test_table.setRowCount(0)
            
            # 如果有数据，填充表格
            if test_data:
                for i, test in enumerate(test_data):
                    # 添加一行
                    self.test_table.insertRow(i)
                    
                    # 填充数据
                    self.test_table.setItem(i, 0, QTableWidgetItem(f"{test[0]:.2f}"))  # 深度
                    # 一阵击击数和贯入量默认值，因为数据库中没有这些字段
                    self.test_table.setItem(i, 1, QTableWidgetItem("0"))  # 一阵击击数
                    self.test_table.setItem(i, 2, QTableWidgetItem("30"))  # 贯入量
                    self.test_table.setItem(i, 3, QTableWidgetItem(str(test[1])))  # 每30cm击数
                    self.test_table.setItem(i, 4, QTableWidgetItem(str(test[4]) if test[4] else "0.0"))  # 杆长
                    self.test_table.setItem(i, 5, QTableWidgetItem(str(test[2])))  # 杆长校正系数
                    self.test_table.setItem(i, 6, QTableWidgetItem(str(test[3])))  # 修正N值
                    self.test_table.setItem(i, 7, QTableWidgetItem(""))  # 备注
            else:
                # 如果没有数据，添加一行默认数据
                self.add_row()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载钻孔测试数据失败: {str(e)}")
            # 清空表格并添加一行默认数据
            self.test_table.setRowCount(0)
            self.add_row()
    
    def calculate_row(self, row):
        """计算行数据"""
        try:
            # 获取一阵击击数和贯入量，计算每30cm击数
            blow_count_item = self.test_table.item(row, 1)
            penetration_item = self.test_table.item(row, 2)
            
            blow_count = int(blow_count_item.text()) if blow_count_item and blow_count_item.text().isdigit() else 0
            penetration = float(penetration_item.text()) if penetration_item else 30.0
            
            # 计算每30cm击数
            if penetration > 0:
                n_per_30cm = (blow_count / penetration) * 30
                self.test_table.setItem(row, 3, QTableWidgetItem(f"{n_per_30cm:.1f}"))
            else:
                self.test_table.setItem(row, 3, QTableWidgetItem("0"))
            
            # 获取杆长，计算杆长校正系数
            rod_length_item = self.test_table.item(row, 4)
            rod_length = float(rod_length_item.text()) if rod_length_item else 0.0
            
            # 计算杆长校正系数
            if rod_length <= 3:
                rod_correction = 1.0
            elif rod_length <= 6:
                rod_correction = 0.92
            elif rod_length <= 9:
                rod_correction = 0.86
            elif rod_length <= 12:
                rod_correction = 0.81
            elif rod_length <= 15:
                rod_correction = 0.77
            else:
                rod_correction = 0.73
            
            self.test_table.setItem(row, 5, QTableWidgetItem(f"{rod_correction:.2f}"))
            
            # 计算修正N值
            n_per_30cm_item = self.test_table.item(row, 3)
            n_per_30cm = float(n_per_30cm_item.text()) if n_per_30cm_item else 0.0
            
            corrected_n = n_per_30cm * rod_correction
            self.test_table.setItem(row, 6, QTableWidgetItem(f"{corrected_n:.1f}"))
        except Exception as e:
            # 计算出错时不影响程序运行
            pass
    
    def on_cell_changed(self, row, column):
        """单元格内容变化时的处理"""
        # 当一阵击击数、贯入量或杆长变化时，重新计算
        if column in [1, 2, 4]:
            self.calculate_row(row)
    
    def on_drilling_changed(self):
        """当钻孔选择变化时，加载该钻孔的已有测试数据"""
        # 获取当前选定的钻孔ID
        drilling_point_id = self.drilling_combo.currentData()
        if not drilling_point_id:
            return
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 查询该钻孔的所有标准贯入试验数据，按深度升序排列
            cursor.execute('''
                SELECT test_depth, blow_count, penetration, n_per_30cm, rod_length, rod_correction_factor, corrected_n
                FROM standard_penetration_tests
                WHERE drilling_point_id = ?
                ORDER BY test_depth ASC
            ''', (drilling_point_id,))
            
            test_data = cursor.fetchall()
            conn.close()
            
            # 清空现有表格
            self.test_table.setRowCount(0)
            
            # 如果有数据，填充表格
            if test_data:
                for i, test in enumerate(test_data):
                    # 添加一行
                    self.test_table.insertRow(i)
                    
                    # 填充数据
                    self.test_table.setItem(i, 0, QTableWidgetItem(f"{test[0]:.2f}"))  # 深度
                    # 一阵击击数
                    self.test_table.setItem(i, 1, QTableWidgetItem(str(test[1])))  # 一阵击击数
                    # 贯入量
                    self.test_table.setItem(i, 2, QTableWidgetItem(str(test[2]) if test[2] else "30"))  # 贯入量
                    # 30cm击数
                    self.test_table.setItem(i, 3, QTableWidgetItem(str(test[3])))  # 30cm击数
                    # 杆长
                    self.test_table.setItem(i, 4, QTableWidgetItem(str(test[4]) if test[4] else "0.0"))  # 杆长
                    # 杆长校正系数
                    self.test_table.setItem(i, 5, QTableWidgetItem(str(test[5]) if test[5] else "1.0"))  # 杆长校正系数
                    # 修正N值
                    self.test_table.setItem(i, 6, QTableWidgetItem(str(test[6])))  # 修正N值
                    # 备注
                    self.test_table.setItem(i, 7, QTableWidgetItem(""))  # 备注
            else:
                # 如果没有数据，添加一行默认数据
                self.add_row()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载钻孔测试数据失败: {str(e)}")
            # 清空表格并添加一行默认数据
            self.test_table.setRowCount(0)
            self.add_row()
    
    def load_test_data(self):
        """加载测试数据"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 查询测试数据
            cursor.execute('''
                SELECT * FROM standard_penetration_tests WHERE id = ?
            ''', (self.test_id,))
            
            test = cursor.fetchone()
            if test:
                # 设置钻孔选择
                drilling_point_id = test[1]
                # 查找钻孔在下拉框中的索引
                for i in range(self.drilling_combo.count()):
                    if self.drilling_combo.itemData(i) == drilling_point_id:
                        self.drilling_combo.setCurrentIndex(i)
                        break
                
                # 设置测试日期
                if len(test) > 8 and test[8]:
                    test_date = QDate.fromString(test[8], "yyyy-MM-dd")
                    if test_date.isValid():
                        self.test_date_edit.setDate(test_date)
                
                # 设置操作人员
                if len(test) > 9:
                    self.operator_edit.setText(test[9] if test[9] else "")
                
                # 触发on_drilling_changed方法，加载该钻孔的所有测试数据
                self.on_drilling_changed()
            
            conn.close()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载测试数据失败: {str(e)}")
    
    def accept(self):
        """保存测试数据"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 获取钻孔ID
            drill_id = self.drilling_combo.currentData()
            test_date = self.test_date_edit.date().toString("yyyy-MM-dd")
            operator = self.operator_edit.text().strip()
            
            # 遍历表格中的所有行
            for row in range(self.test_table.rowCount()):
                # 获取行数据
                depth_item = self.test_table.item(row, 0)
                n_per_30cm_item = self.test_table.item(row, 3)
                rod_length_item = self.test_table.item(row, 4)
                rod_correction_item = self.test_table.item(row, 5)
                corrected_n_item = self.test_table.item(row, 6)
                notes_item = self.test_table.item(row, 7)
                
                # 检查关键数据是否存在
                if not depth_item or not n_per_30cm_item:
                    continue
                
                # 转换数据类型
                depth = float(depth_item.text())
                n_per_30cm = float(n_per_30cm_item.text()) if n_per_30cm_item else 0.0
                rod_length = float(rod_length_item.text()) if rod_length_item else 0.0
                rod_correction = float(rod_correction_item.text()) if rod_correction_item else 1.0
                corrected_n = float(corrected_n_item.text()) if corrected_n_item else 0.0
                notes = notes_item.text() if notes_item else ""
                
                if self.test_id:
                    # 更新现有测试（仅更新第一行）
                    cursor.execute('''
                        UPDATE standard_penetration_tests 
                        SET drilling_point_id = ?, test_depth = ?, blow_count = ?, 
                            corrected_n = ?, rod_correction_factor = ?, rod_length = ?, 
                            test_date = ?, operator = ?, notes = ?, updated_at = datetime('now')
                        WHERE id = ?
                    ''', (drill_id, depth, n_per_30cm, corrected_n, rod_correction, rod_length, 
                          test_date, operator, notes, self.test_id))
                    
                    # 不再更新in_situ_test_data表，只使用standard_penetration_tests表
                    
                    # 重置test_id，后续行作为新数据插入
                    self.test_id = None
                else:
                    # 插入新测试到standard_penetration_tests表
                    cursor.execute('''
                        INSERT INTO standard_penetration_tests 
                        (drilling_point_id, test_depth, blow_count, corrected_n, rod_correction_factor, 
                         rod_length, test_date, operator, notes, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'))
                    ''', (drill_id, depth, n_per_30cm, corrected_n, rod_correction, rod_length, 
                          test_date, operator, notes))
                    
                    # 获取插入的ID
                    test_id = cursor.lastrowid
                    
                    # 不再插入到in_situ_test_data表，只使用standard_penetration_tests表
            
            conn.commit()
            conn.close()
            
            QMessageBox.information(self, "成功", "测试数据保存成功")
            super().accept()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存测试数据失败: {str(e)}")


class DynamicPenetrationTestDialog(QDialog):
    """动力触探试验输入窗口"""
    
    def __init__(self, project_id, drilling_points, db_path, parent=None, test_id=None):
        super().__init__(parent)
        self.project_id = project_id
        self.drilling_points = drilling_points
        self.db_path = db_path
        self.test_id = test_id
        
        self.setWindowTitle("动力触探试验")
        self.setModal(True)
        self.setMinimumWidth(500)
        
        self.setup_ui()
        
        if test_id:
            self.load_test_data()
        else:
            # 当没有test_id时，手动调用on_drilling_changed方法，加载当前选择钻孔的所有测试数据
            self.on_drilling_changed()
    
    def setup_ui(self):
        """设置UI界面"""
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 顶部控制区域
        control_group = QGroupBox("控制选项")
        control_layout = QGridLayout(control_group)
        
        # 钻孔选择
        control_layout.addWidget(QLabel("钻孔编号:"), 0, 0)
        self.drilling_combo = QComboBox()
        self.drilling_combo.setMinimumHeight(30)
        for drill in self.drilling_points:
            self.drilling_combo.addItem(drill[1], drill[0])
        # 连接钻孔选择变化信号
        self.drilling_combo.currentIndexChanged.connect(self.on_drilling_changed)
        control_layout.addWidget(self.drilling_combo, 0, 1)
        
        # 起始深度
        control_layout.addWidget(QLabel("起始深度:"), 0, 2)
        self.start_depth_spin = QDoubleSpinBox()
        self.start_depth_spin.setMinimumHeight(30)
        self.start_depth_spin.setRange(0, 1000)
        self.start_depth_spin.setDecimals(2)
        self.start_depth_spin.setSuffix(" m")
        control_layout.addWidget(self.start_depth_spin, 0, 3)
        
        # 深度间隔
        control_layout.addWidget(QLabel("深度间隔:"), 0, 4)
        self.depth_interval_spin = QDoubleSpinBox()
        self.depth_interval_spin.setMinimumHeight(30)
        self.depth_interval_spin.setRange(0.1, 100)
        self.depth_interval_spin.setDecimals(2)
        self.depth_interval_spin.setSuffix(" m")
        self.depth_interval_spin.setValue(0.5)  # 默认0.5m间隔
        control_layout.addWidget(self.depth_interval_spin, 0, 5)
        
        # 测试类型
        control_layout.addWidget(QLabel("试验类型:"), 1, 0)
        self.test_type_combo = QComboBox()
        self.test_type_combo.setMinimumHeight(30)
        self.test_type_combo.addItems(["轻型(N10)", "重型(N63.5)", "超重型(N120)"])
        control_layout.addWidget(self.test_type_combo, 1, 1)
        
        # 自动复制上一行
        self.auto_copy_check = QCheckBox("自动复制上一行数据")
        self.auto_copy_check.setChecked(True)
        control_layout.addWidget(self.auto_copy_check, 1, 2, 1, 4)
        
        main_layout.addWidget(control_group)
        
        # 表格区域
        table_group = QGroupBox("测试数据表格")
        table_layout = QVBoxLayout(table_group)
        
        # 创建表格
        self.test_table = QTableWidget()
        self.test_table.setMinimumHeight(400)
        self.test_table.setMinimumWidth(900)
        
        # 设置表格列
        self.setup_table_columns()
        
        # 设置表格属性
        self.test_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.test_table.setSelectionMode(QTableWidget.SingleSelection)
        self.test_table.setEditTriggers(QTableWidget.AllEditTriggers)
        
        # 设置表头样式
        header = self.test_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        
        table_layout.addWidget(self.test_table)
        main_layout.addWidget(table_group)
        
        # 底部按钮区域
        button_layout = QHBoxLayout()
        
        # 添加行按钮
        self.add_row_btn = QPushButton("添加行")
        self.add_row_btn.clicked.connect(self.add_row)
        button_layout.addWidget(self.add_row_btn)
        
        # 删除行按钮
        self.delete_row_btn = QPushButton("删除行")
        self.delete_row_btn.clicked.connect(self.delete_row)
        button_layout.addWidget(self.delete_row_btn)
        
        # 批量生成按钮
        self.generate_btn = QPushButton("批量生成")
        self.generate_btn.clicked.connect(self.generate_rows)
        button_layout.addWidget(self.generate_btn)
        
        button_layout.addStretch()
        
        # 标准按钮
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        button_layout.addWidget(button_box)
        
        main_layout.addLayout(button_layout)
        
        # 连接表格信号
        self.test_table.cellChanged.connect(self.on_cell_changed)
        
        # 添加初始行
        self.add_row()
    
    def setup_table_columns(self):
        """设置表格列"""
        columns = [
            "深度(m)", "一阵击击数(击)", "贯入量(cm)", "每10cm击数(击)", 
            "杆长(m)", "杆长校正系数", "修正击数(击)", "备注"
        ]
        
        self.test_table.setColumnCount(len(columns))
        self.test_table.setHorizontalHeaderLabels(columns)
    
    def add_row(self):
        """添加一行数据"""
        row = self.test_table.rowCount()
        self.test_table.insertRow(row)
        
        # 设置默认深度
        if row == 0:
            default_depth = self.start_depth_spin.value()
        else:
            # 获取上一行深度
            prev_depth_item = self.test_table.item(row-1, 0)
            if prev_depth_item:
                try:
                    prev_depth = float(prev_depth_item.text())
                    default_depth = prev_depth + self.depth_interval_spin.value()
                except:
                    default_depth = self.start_depth_spin.value() + row * self.depth_interval_spin.value()
            else:
                default_depth = self.start_depth_spin.value() + row * self.depth_interval_spin.value()
        
        # 设置深度单元格
        depth_item = QTableWidgetItem(f"{default_depth:.2f}")
        self.test_table.setItem(row, 0, depth_item)
        
        # 自动复制上一行数据（如果勾选）
        if self.auto_copy_check.isChecked() and row > 0:
            for col in range(1, self.test_table.columnCount()):
                prev_item = self.test_table.item(row-1, col)
                if prev_item:
                    self.test_table.setItem(row, col, QTableWidgetItem(prev_item.text()))
        else:
            # 设置默认值
            self.test_table.setItem(row, 1, QTableWidgetItem("0"))  # 一阵击击数默认0击
            self.test_table.setItem(row, 2, QTableWidgetItem("10"))  # 贯入量默认10cm
            self.test_table.setItem(row, 3, QTableWidgetItem("0"))  # 每10cm击数默认0击
            self.test_table.setItem(row, 4, QTableWidgetItem("0.0"))  # 杆长默认0.0m
            self.test_table.setItem(row, 5, QTableWidgetItem("1.0"))  # 杆长校正系数默认1.0
            self.test_table.setItem(row, 6, QTableWidgetItem("0"))  # 修正击数默认0击
        
        # 自动计算初始值
        self.calculate_row(row)
    
    def delete_row(self):
        """删除选中行"""
        selected_rows = self.test_table.selectionModel().selectedRows()
        if selected_rows:
            row = selected_rows[0].row()
            self.test_table.removeRow(row)
    
    def generate_rows(self):
        """批量生成行"""
        # 清空现有行
        self.test_table.setRowCount(0)
        
        # 批量添加行
        for i in range(10):  # 默认生成10行
            self.add_row()
    
    def calculate_row(self, row):
        """计算行数据"""
        try:
            # 获取一阵击击数和贯入量，计算每10cm击数
            blow_count_item = self.test_table.item(row, 1)
            penetration_item = self.test_table.item(row, 2)
            
            blow_count = int(blow_count_item.text()) if blow_count_item and blow_count_item.text().isdigit() else 0
            penetration = float(penetration_item.text()) if penetration_item else 10.0
            
            # 计算每10cm击数
            if penetration > 0:
                n_per_10cm = (blow_count / penetration) * 10
                self.test_table.setItem(row, 3, QTableWidgetItem(f"{n_per_10cm:.1f}"))
            else:
                self.test_table.setItem(row, 3, QTableWidgetItem("0"))
            
            # 获取杆长，计算杆长校正系数
            rod_length_item = self.test_table.item(row, 4)
            rod_length = float(rod_length_item.text()) if rod_length_item else 0.0
            
            # 获取试验类型
            test_type_text = self.test_type_combo.currentText()
            
            # 计算杆长校正系数
            if test_type_text == "轻型(N10)":
                # 轻型触探杆长校正系数
                if rod_length <= 2:
                    rod_correction = 1.0
                elif rod_length <= 4:
                    rod_correction = 0.96
                elif rod_length <= 6:
                    rod_correction = 0.90
                elif rod_length <= 8:
                    rod_correction = 0.84
                elif rod_length <= 10:
                    rod_correction = 0.78
                else:
                    rod_correction = 0.72
            elif test_type_text == "重型(N63.5)":
                # 重型触探杆长校正系数
                if rod_length <= 3:
                    rod_correction = 1.0
                elif rod_length <= 6:
                    rod_correction = 0.92
                elif rod_length <= 9:
                    rod_correction = 0.86
                elif rod_length <= 12:
                    rod_correction = 0.81
                elif rod_length <= 15:
                    rod_correction = 0.77
                else:
                    rod_correction = 0.73
            else:  # 超重型(N120)
                # 超重型触探杆长校正系数
                if rod_length <= 1:
                    rod_correction = 1.0
                elif rod_length <= 2:
                    rod_correction = 0.95
                elif rod_length <= 3:
                    rod_correction = 0.90
                elif rod_length <= 5:
                    rod_correction = 0.85
                elif rod_length <= 10:
                    rod_correction = 0.80
                elif rod_length <= 15:
                    rod_correction = 0.75
                else:
                    rod_correction = 0.70
            
            self.test_table.setItem(row, 5, QTableWidgetItem(f"{rod_correction:.2f}"))
            
            # 计算修正击数
            n_per_10cm_item = self.test_table.item(row, 3)
            n_per_10cm = float(n_per_10cm_item.text()) if n_per_10cm_item else 0.0
            
            corrected_n = n_per_10cm * rod_correction
            self.test_table.setItem(row, 6, QTableWidgetItem(f"{corrected_n:.1f}"))
        except Exception as e:
            # 计算出错时不影响程序运行
            pass
    
    def on_cell_changed(self, row, column):
        """单元格内容变化时的处理"""
        # 当一阵击击数、贯入量或杆长变化时，重新计算
        if column in [1, 2, 4]:
            self.calculate_row(row)
    
    def on_drilling_changed(self):
        """当钻孔选择变化时，加载该钻孔的已有测试数据"""
        # 获取当前选定的钻孔ID
        drilling_point_id = self.drilling_combo.currentData()
        if not drilling_point_id:
            return
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 查询该钻孔的所有动力触探试验数据，按深度升序排列
            cursor.execute('''
                SELECT id, drilling_point_id, test_depth, n10_value, n635_value, n120_value, 
                       test_type, rod_length, created_at, updated_at, notes 
                FROM dynamic_penetration_tests
                WHERE drilling_point_id = ?
                ORDER BY test_depth ASC
            ''', (drilling_point_id,))
            
            test_data = cursor.fetchall()
            conn.close()
            
            # 清空现有表格
            self.test_table.setRowCount(0)
            
            # 如果有数据，填充表格
            if test_data:
                for i, test in enumerate(test_data):
                    # 添加一行
                    self.test_table.insertRow(i)
                    
                    # 填充数据
                    self.test_table.setItem(i, 0, QTableWidgetItem(f"{test[2]:.2f}"))  # 深度
                    # 一阵击击数和贯入量默认值，因为数据库中没有这些字段
                    self.test_table.setItem(i, 1, QTableWidgetItem("0"))  # 一阵击击数
                    self.test_table.setItem(i, 2, QTableWidgetItem("10"))  # 贯入量
                    
                    # 根据试验类型设置每10cm击数
                    if test[6] == "轻型(N10)":
                        self.test_table.setItem(i, 3, QTableWidgetItem(str(test[3])))  # N10值
                    elif test[6] == "重型(N63.5)":
                        self.test_table.setItem(i, 3, QTableWidgetItem(str(test[4])))  # N63.5值
                    else:  # 超重型(N120)
                        self.test_table.setItem(i, 3, QTableWidgetItem(str(test[5])))  # N120值
                    
                    # 杆长
                    self.test_table.setItem(i, 4, QTableWidgetItem(str(test[7] if test[7] else "0.0")))  # 杆长
                    # 杆长校正系数默认值，后续会自动计算
                    self.test_table.setItem(i, 5, QTableWidgetItem("1.0"))  # 杆长校正系数
                    # 修正击数默认值，后续会自动计算
                    self.test_table.setItem(i, 6, QTableWidgetItem("0"))  # 修正击数
                    # 备注
                    self.test_table.setItem(i, 7, QTableWidgetItem(test[10] if test[10] else ""))  # 备注
                    
                    # 重新计算行数据，确保所有计算字段正确
                    self.calculate_row(i)
            else:
                # 如果没有数据，添加一行默认数据
                self.add_row()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载钻孔测试数据失败: {str(e)}")
            # 清空表格并添加一行默认数据
            self.test_table.setRowCount(0)
            self.add_row()
    
    def load_test_data(self):
        """加载测试数据"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 查询测试数据，明确指定字段顺序
            cursor.execute('''
                SELECT id, drilling_point_id, test_depth, n10_value, n635_value, n120_value, 
                       test_type, rod_length, created_at, updated_at, notes 
                FROM dynamic_penetration_tests WHERE id = ?
            ''', (self.test_id,))
            
            test = cursor.fetchone()
            if test:
                # 清空表格
                self.test_table.setRowCount(0)
                
                # 添加一行
                self.test_table.insertRow(0)
                
                # 填充表格
                self.test_table.setItem(0, 0, QTableWidgetItem(f"{test[2]:.2f}"))  # 深度
                # 一阵击击数和贯入量默认值，因为数据库中没有这些字段
                self.test_table.setItem(0, 1, QTableWidgetItem("0"))  # 一阵击击数
                self.test_table.setItem(0, 2, QTableWidgetItem("10"))  # 贯入量
                
                # 从数据库获取试验类型并设置下拉框
                if test[6]:  # test[6]是明确指定的test_type字段
                    test_type_text = test[6]
                    # 设置试验类型下拉框
                    test_type_index = self.test_type_combo.findText(test_type_text)
                    if test_type_index != -1:
                        self.test_type_combo.setCurrentIndex(test_type_index)
                else:
                    # 默认使用轻型(N10)
                    test_type_text = "轻型(N10)"
                    self.test_type_combo.setCurrentIndex(0)
                
                # 根据测试类型设置对应的值
                if test_type_text == "轻型(N10)":
                    self.test_table.setItem(0, 3, QTableWidgetItem(str(test[3])))  # N10值
                elif test_type_text == "重型(N63.5)":
                    self.test_table.setItem(0, 3, QTableWidgetItem(str(test[4])))  # N63.5值
                else:  # 超重型(N120)
                    self.test_table.setItem(0, 3, QTableWidgetItem(str(test[5])))  # N120值
                
                self.test_table.setItem(0, 4, QTableWidgetItem(str(test[7] if test[7] else 0.0)))  # 杆长
                self.test_table.setItem(0, 5, QTableWidgetItem("1.0"))  # 杆长校正系数
                self.test_table.setItem(0, 6, QTableWidgetItem("0"))  # 修正击数
                self.test_table.setItem(0, 7, QTableWidgetItem(test[10] if test[10] else ""))  # 备注
                
                # 重新计算行数据，确保所有计算字段正确
                self.calculate_row(0)
            
            conn.close()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载测试数据失败: {str(e)}")
    
    def accept(self):
        """保存测试数据"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 获取钻孔ID
            drill_id = self.drilling_combo.currentData()
            
            # 遍历表格中的所有行
            for row in range(self.test_table.rowCount()):
                # 获取行数据
                depth_item = self.test_table.item(row, 0)
                n_per_10cm_item = self.test_table.item(row, 3)
                rod_length_item = self.test_table.item(row, 4)
                notes_item = self.test_table.item(row, 7)
                
                # 检查关键数据是否存在
                if not depth_item or not n_per_10cm_item:
                    continue
                
                # 转换数据类型
                depth = float(depth_item.text())
                n_per_10cm = float(n_per_10cm_item.text()) if n_per_10cm_item else 0.0
                rod_length = float(rod_length_item.text()) if rod_length_item else 0.0
                notes = notes_item.text() if notes_item else ""
                
                # 获取试验类型
                test_type_text = self.test_type_combo.currentText()
                
                # 初始化N值
                n10 = 0
                n635 = 0
                n120 = 0
                
                # 根据试验类型设置对应的值
                if test_type_text == "轻型(N10)":
                    n10 = n_per_10cm
                    n_value = n10
                elif test_type_text == "重型(N63.5)":
                    n635 = n_per_10cm
                    n_value = n635
                else:  # 超重型(N120)
                    n120 = n_per_10cm
                    n_value = n120
                
                if self.test_id:
                    # 更新现有测试（仅更新第一行）
                    cursor.execute('''
                        UPDATE dynamic_penetration_tests 
                        SET drilling_point_id = ?, test_depth = ?, n10_value = ?, n635_value = ?, 
                            n120_value = ?, rod_length = ?, test_type = ?, updated_at = datetime('now')
                        WHERE id = ?
                    ''', (drill_id, depth, n10, n635, n120, rod_length, test_type_text, self.test_id))
                    
                    # 不再更新in_situ_test_data表，只使用dynamic_penetration_tests表
                    
                    # 重置test_id，后续行作为新数据插入
                    self.test_id = None
                else:
                    # 插入新测试到dynamic_penetration_tests表
                    cursor.execute('''
                        INSERT INTO dynamic_penetration_tests 
                        (drilling_point_id, test_depth, n10_value, n635_value, n120_value, 
                         rod_length, test_type, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'))
                    ''', (drill_id, depth, n10, n635, n120, rod_length, test_type_text))
                    
                    # 获取插入的ID
                    test_id = cursor.lastrowid
                    
                    # 不再插入到in_situ_test_data表，只使用dynamic_penetration_tests表
            
            conn.commit()
            conn.close()
            
            QMessageBox.information(self, "成功", "测试数据保存成功")
            super().accept()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存测试数据失败: {str(e)}")


class VaneShearTestDialog(QDialog):
    """十字板剪切试验输入窗口"""
    
    def __init__(self, project_id, drilling_points, db_path, parent=None, test_id=None):
        super().__init__(parent)
        self.project_id = project_id
        self.drilling_points = drilling_points
        self.db_path = db_path
        self.test_id = test_id
        
        self.setWindowTitle("十字板剪切试验")
        self.setModal(True)
        self.setMinimumWidth(500)
        
        self.setup_ui()
        
        if test_id:
            self.load_test_data()
    
    def setup_ui(self):
        """设置UI界面"""
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 顶部控制区域
        control_group = QGroupBox("控制选项")
        control_layout = QGridLayout(control_group)
        
        # 钻孔选择
        control_layout.addWidget(QLabel("钻孔编号:"), 0, 0)
        self.drilling_combo = QComboBox()
        self.drilling_combo.setMinimumHeight(30)
        for drill in self.drilling_points:
            self.drilling_combo.addItem(drill[1], drill[0])
        # 连接钻孔选择变化信号
        self.drilling_combo.currentIndexChanged.connect(self.on_drilling_changed)
        control_layout.addWidget(self.drilling_combo, 0, 1)
        
        # 起始深度
        control_layout.addWidget(QLabel("起始深度:"), 0, 2)
        self.start_depth_spin = QDoubleSpinBox()
        self.start_depth_spin.setMinimumHeight(30)
        self.start_depth_spin.setRange(0, 1000)
        self.start_depth_spin.setDecimals(2)
        self.start_depth_spin.setSuffix(" m")
        control_layout.addWidget(self.start_depth_spin, 0, 3)
        
        # 深度间隔
        control_layout.addWidget(QLabel("深度间隔:"), 0, 4)
        self.depth_interval_spin = QDoubleSpinBox()
        self.depth_interval_spin.setMinimumHeight(30)
        self.depth_interval_spin.setRange(0.1, 100)
        self.depth_interval_spin.setDecimals(2)
        self.depth_interval_spin.setSuffix(" m")
        self.depth_interval_spin.setValue(0.5)  # 默认0.5m间隔
        control_layout.addWidget(self.depth_interval_spin, 0, 5)
        
        # 自动复制上一行
        self.auto_copy_check = QCheckBox("自动复制上一行数据")
        self.auto_copy_check.setChecked(True)
        control_layout.addWidget(self.auto_copy_check, 1, 0, 1, 6)
        
        main_layout.addWidget(control_group)
        
        # 表格区域
        table_group = QGroupBox("测试数据表格")
        table_layout = QVBoxLayout(table_group)
        
        # 创建表格
        self.test_table = QTableWidget()
        self.test_table.setMinimumHeight(400)
        self.test_table.setMinimumWidth(900)
        
        # 设置表格列
        self.setup_table_columns()
        
        # 设置表格属性
        self.test_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.test_table.setSelectionMode(QTableWidget.SingleSelection)
        self.test_table.setEditTriggers(QTableWidget.AllEditTriggers)
        
        # 设置表头样式
        header = self.test_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        
        table_layout.addWidget(self.test_table)
        main_layout.addWidget(table_group)
        
        # 底部按钮区域
        button_layout = QHBoxLayout()
        
        # 添加行按钮
        self.add_row_btn = QPushButton("添加行")
        self.add_row_btn.clicked.connect(self.add_row)
        button_layout.addWidget(self.add_row_btn)
        
        # 删除行按钮
        self.delete_row_btn = QPushButton("删除行")
        self.delete_row_btn.clicked.connect(self.delete_row)
        button_layout.addWidget(self.delete_row_btn)
        
        # 批量生成按钮
        self.generate_btn = QPushButton("批量生成")
        self.generate_btn.clicked.connect(self.generate_rows)
        button_layout.addWidget(self.generate_btn)
        
        button_layout.addStretch()
        
        # 标准按钮
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        button_layout.addWidget(button_box)
        
        main_layout.addLayout(button_layout)
        
        # 连接表格信号
        self.test_table.cellChanged.connect(self.on_cell_changed)
        
        # 添加初始行
        self.add_row()
    
    def setup_table_columns(self):
        """设置表格列"""
        columns = [
            "深度(m)", "原状土剪切强度(kPa)", "重塑土剪切强度(kPa)", "灵敏度", 
            "剪切速率(deg/min)", "备注"
        ]
        
        self.test_table.setColumnCount(len(columns))
        self.test_table.setHorizontalHeaderLabels(columns)
    
    def add_row(self):
        """添加一行数据"""
        row = self.test_table.rowCount()
        self.test_table.insertRow(row)
        
        # 设置默认深度
        if row == 0:
            default_depth = self.start_depth_spin.value()
        else:
            # 获取上一行深度
            prev_depth_item = self.test_table.item(row-1, 0)
            if prev_depth_item:
                try:
                    prev_depth = float(prev_depth_item.text())
                    default_depth = prev_depth + self.depth_interval_spin.value()
                except:
                    default_depth = self.start_depth_spin.value() + row * self.depth_interval_spin.value()
            else:
                default_depth = self.start_depth_spin.value() + row * self.depth_interval_spin.value()
        
        # 设置深度单元格
        depth_item = QTableWidgetItem(f"{default_depth:.2f}")
        self.test_table.setItem(row, 0, depth_item)
        
        # 自动复制上一行数据（如果勾选）
        if self.auto_copy_check.isChecked() and row > 0:
            for col in range(1, self.test_table.columnCount()):
                prev_item = self.test_table.item(row-1, col)
                if prev_item:
                    self.test_table.setItem(row, col, QTableWidgetItem(prev_item.text()))
        else:
            # 设置默认值
            self.test_table.setItem(row, 1, QTableWidgetItem("0"))  # 原状土剪切强度默认0 kPa
            self.test_table.setItem(row, 2, QTableWidgetItem("0"))  # 重塑土剪切强度默认0 kPa
            self.test_table.setItem(row, 3, QTableWidgetItem("0"))  # 灵敏度默认0
            self.test_table.setItem(row, 4, QTableWidgetItem("1"))  # 剪切速率默认1 deg/min
        
        # 自动计算初始值
        self.calculate_row(row)
    
    def delete_row(self):
        """删除选中行"""
        selected_rows = self.test_table.selectionModel().selectedRows()
        if selected_rows:
            row = selected_rows[0].row()
            self.test_table.removeRow(row)
    
    def generate_rows(self):
        """批量生成行"""
        # 清空现有行
        self.test_table.setRowCount(0)
        
        # 批量添加行
        for i in range(10):  # 默认生成10行
            self.add_row()
    
    def calculate_row(self, row):
        """计算行数据"""
        try:
            # 获取原状土剪切强度和重塑土剪切强度，计算灵敏度
            shear_strength_item = self.test_table.item(row, 1)
            remolded_strength_item = self.test_table.item(row, 2)
            
            shear_strength = float(shear_strength_item.text()) if shear_strength_item else 0.0
            remolded_strength = float(remolded_strength_item.text()) if remolded_strength_item else 0.0
            
            # 计算灵敏度
            if remolded_strength > 0:
                sensitivity = shear_strength / remolded_strength
                self.test_table.setItem(row, 3, QTableWidgetItem(f"{sensitivity:.2f}"))
            else:
                self.test_table.setItem(row, 3, QTableWidgetItem("0"))
        except Exception as e:
            # 计算出错时不影响程序运行
            pass
    
    def on_cell_changed(self, row, column):
        """单元格内容变化时的处理"""
        # 当原状土剪切强度或重塑土剪切强度变化时，重新计算灵敏度
        if column in [1, 2]:
            self.calculate_row(row)
    
    def load_test_data(self):
        """加载测试数据"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 查询测试数据
            cursor.execute('''
                SELECT * FROM vane_shear_tests WHERE id = ?
            ''', (self.test_id,))
            
            test = cursor.fetchone()
            if test:
                # 设置钻孔选择
                drilling_point_id = test[1]
                # 查找钻孔在下拉框中的索引
                for i in range(self.drilling_combo.count()):
                    if self.drilling_combo.itemData(i) == drilling_point_id:
                        self.drilling_combo.setCurrentIndex(i)
                        break
                
                # 触发on_drilling_changed方法，加载该钻孔的所有测试数据
                self.on_drilling_changed()
            
            conn.close()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载测试数据失败: {str(e)}")
    
    def on_drilling_changed(self):
        """当钻孔选择变化时，加载该钻孔的已有测试数据"""
        # 获取当前选定的钻孔ID
        drilling_point_id = self.drilling_combo.currentData()
        if not drilling_point_id:
            return
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 查询该钻孔的所有十字板剪切试验数据，按深度升序排列
            cursor.execute('''
                SELECT test_depth, shear_strength, remolded_strength, sensitivity, shear_rate, notes
                FROM vane_shear_tests
                WHERE drilling_point_id = ?
                ORDER BY test_depth ASC
            ''', (drilling_point_id,))
            
            test_data = cursor.fetchall()
            conn.close()
            
            # 清空现有表格
            self.test_table.setRowCount(0)
            
            # 如果有数据，填充表格
            if test_data:
                for i, test in enumerate(test_data):
                    # 添加一行
                    self.test_table.insertRow(i)
                    
                    # 填充数据
                    self.test_table.setItem(i, 0, QTableWidgetItem(f"{test[0]:.2f}"))  # 深度
                    self.test_table.setItem(i, 1, QTableWidgetItem(str(test[1])))  # 剪切强度
                    self.test_table.setItem(i, 2, QTableWidgetItem(str(test[2])))  # 重塑强度
                    self.test_table.setItem(i, 3, QTableWidgetItem(str(test[3])))  # 灵敏度
                    self.test_table.setItem(i, 4, QTableWidgetItem(str(test[4])))  # 剪切速率
                    self.test_table.setItem(i, 5, QTableWidgetItem(test[5] if test[5] else ""))  # 备注
            else:
                # 如果没有数据，添加一行默认数据
                self.add_row()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载钻孔测试数据失败: {str(e)}")
            # 清空表格并添加一行默认数据
            self.test_table.setRowCount(0)
            self.add_row()
    
    def accept(self):
        """保存测试数据"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 获取钻孔ID
            drill_id = self.drilling_combo.currentData()
            
            # 遍历表格中的所有行
            for row in range(self.test_table.rowCount()):
                # 获取行数据
                depth_item = self.test_table.item(row, 0)
                shear_strength_item = self.test_table.item(row, 1)
                remolded_strength_item = self.test_table.item(row, 2)
                shear_rate_item = self.test_table.item(row, 4)
                notes_item = self.test_table.item(row, 5)
                
                # 检查关键数据是否存在
                if not depth_item or not shear_strength_item:
                    continue
                
                # 转换数据类型
                depth = float(depth_item.text())
                shear_strength = float(shear_strength_item.text()) if shear_strength_item else 0.0
                remolded_strength = float(remolded_strength_item.text()) if remolded_strength_item else 0.0
                shear_rate = float(shear_rate_item.text()) if shear_rate_item else 0.0
                notes = notes_item.text() if notes_item else ""
                
                # 计算灵敏度
                sensitivity = 0.0
                if remolded_strength > 0:
                    sensitivity = shear_strength / remolded_strength
                
                if self.test_id:
                    # 更新现有测试（仅更新第一行）
                    cursor.execute('''
                        UPDATE vane_shear_tests 
                        SET drilling_point_id = ?, test_depth = ?, undisturbed_shear_strength = ?, 
                            remolded_shear_strength = ?, sensitivity = ?, shear_rate = ?, 
                            updated_at = datetime('now')
                        WHERE id = ?
                    ''', (drill_id, depth, shear_strength, remolded_strength, 
                          sensitivity, shear_rate, self.test_id))
                    
                    # 更新in_situ_test_data表
                    cursor.execute('''
                        UPDATE in_situ_test_data 
                        SET drill_id = ?, test_type = '十字板剪切试验', depth = ?, 
                            n_value = ?
                        WHERE id = ?
                    ''', (drill_id, depth, shear_strength, self.test_id))
                    
                    # 重置test_id，后续行作为新数据插入
                    self.test_id = None
                else:
                    # 插入新测试到vane_shear_tests表
                    cursor.execute('''
                        INSERT INTO vane_shear_tests 
                        (drilling_point_id, test_depth, undisturbed_shear_strength, remolded_shear_strength, sensitivity, 
                         shear_rate, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'))
                    ''', (drill_id, depth, shear_strength, remolded_strength, sensitivity, 
                          shear_rate))
                    
                    # 获取插入的ID
                    test_id = cursor.lastrowid
                    
                    # 不再插入到in_situ_test_data表，只使用vane_shear_tests表
            
            conn.commit()
            conn.close()
            
            QMessageBox.information(self, "成功", "测试数据保存成功")
            super().accept()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存测试数据失败: {str(e)}")


class LoadTestDialog(QDialog):
    """载荷试验输入窗口"""
    
    def __init__(self, project_id, drilling_points, db_path, parent=None, test_id=None):
        super().__init__(parent)
        self.project_id = project_id
        self.drilling_points = drilling_points
        self.db_path = db_path
        self.test_id = test_id
        
        self.setWindowTitle("载荷试验")
        self.setModal(True)
        self.setMinimumWidth(600)
        
        self.setup_ui()
        
        if test_id:
            self.load_test_data()
        else:
            # 当没有test_id时，手动调用on_drilling_changed方法，加载当前选择钻孔的所有测试数据
            self.on_drilling_changed()
    
    def setup_ui(self):
        """设置UI界面"""
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 顶部控制区域
        control_group = QGroupBox("控制选项")
        control_layout = QGridLayout(control_group)
        
        # 钻孔选择
        control_layout.addWidget(QLabel("钻孔编号:"), 0, 0)
        self.drilling_combo = QComboBox()
        self.drilling_combo.setMinimumHeight(30)
        for drill in self.drilling_points:
            self.drilling_combo.addItem(drill[1], drill[0])
        # 连接钻孔选择变化信号
        self.drilling_combo.currentIndexChanged.connect(self.on_drilling_changed)
        control_layout.addWidget(self.drilling_combo, 0, 1)
        
        # 承压板面积
        control_layout.addWidget(QLabel("承压板面积(m²):"), 0, 2)
        self.plate_area_spin = QDoubleSpinBox()
        self.plate_area_spin.setMinimumHeight(30)
        self.plate_area_spin.setRange(0, 10)
        self.plate_area_spin.setDecimals(3)
        self.plate_area_spin.setValue(1.0)  # 默认1.0m²
        control_layout.addWidget(self.plate_area_spin, 0, 3)
        
        # 回弹量
        control_layout.addWidget(QLabel("回弹量(mm):"), 0, 4)
        self.rebound_spin = QDoubleSpinBox()
        self.rebound_spin.setMinimumHeight(30)
        self.rebound_spin.setRange(0, 100)
        self.rebound_spin.setDecimals(2)
        control_layout.addWidget(self.rebound_spin, 0, 5)
        
        # 自动复制上一行
        self.auto_copy_check = QCheckBox("自动复制上一行数据")
        self.auto_copy_check.setChecked(True)
        control_layout.addWidget(self.auto_copy_check, 1, 0, 1, 6)
        
        main_layout.addWidget(control_group)
        
        # 表格区域
        table_group = QGroupBox("各级荷载与沉降数据")
        table_layout = QVBoxLayout(table_group)
        
        # 创建表格
        self.test_table = QTableWidget()
        self.test_table.setMinimumHeight(400)
        self.test_table.setMinimumWidth(900)
        
        # 设置表格列
        self.setup_table_columns()
        
        # 设置表格属性
        self.test_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.test_table.setSelectionMode(QTableWidget.SingleSelection)
        self.test_table.setEditTriggers(QTableWidget.AllEditTriggers)
        
        # 设置表头样式
        header = self.test_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        
        table_layout.addWidget(self.test_table)
        main_layout.addWidget(table_group)
        
        # 底部按钮区域
        button_layout = QHBoxLayout()
        
        # 添加行按钮
        self.add_row_btn = QPushButton("添加行")
        self.add_row_btn.clicked.connect(self.add_row)
        button_layout.addWidget(self.add_row_btn)
        
        # 删除行按钮
        self.delete_row_btn = QPushButton("删除行")
        self.delete_row_btn.clicked.connect(self.delete_row)
        button_layout.addWidget(self.delete_row_btn)
        
        # 批量生成按钮
        self.generate_btn = QPushButton("批量生成")
        self.generate_btn.clicked.connect(self.generate_rows)
        button_layout.addWidget(self.generate_btn)
        
        button_layout.addStretch()
        
        # 标准按钮
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        button_layout.addWidget(button_box)
        
        main_layout.addLayout(button_layout)
        
        # 连接表格信号
        self.test_table.cellChanged.connect(self.on_cell_changed)
        
        # 添加初始行
        self.add_row()
    
    def setup_table_columns(self):
        """设置表格列"""
        columns = [
            "荷载(kPa)", "沉降量(mm)", "备注"
        ]
        
        self.test_table.setColumnCount(len(columns))
        self.test_table.setHorizontalHeaderLabels(columns)
    
    def add_row(self):
        """添加一行数据"""
        row = self.test_table.rowCount()
        self.test_table.insertRow(row)
        
        # 自动复制上一行数据（如果勾选）
        if self.auto_copy_check.isChecked() and row > 0:
            for col in range(self.test_table.columnCount()):
                prev_item = self.test_table.item(row-1, col)
                if prev_item:
                    self.test_table.setItem(row, col, QTableWidgetItem(prev_item.text()))
        else:
            # 设置默认值
            self.test_table.setItem(row, 0, QTableWidgetItem("0"))  # 荷载默认0 kPa
            self.test_table.setItem(row, 1, QTableWidgetItem("0"))  # 沉降量默认0 mm
    
    def delete_row(self):
        """删除选中行"""
        selected_rows = self.test_table.selectionModel().selectedRows()
        if selected_rows:
            row = selected_rows[0].row()
            self.test_table.removeRow(row)
    
    def generate_rows(self):
        """批量生成行"""
        # 清空现有行
        self.test_table.setRowCount(0)
        
        # 批量添加行
        for i in range(10):  # 默认生成10行
            self.add_row()
    
    def on_cell_changed(self, row, column):
        """单元格内容变化时的处理"""
        # 可以在这里添加自动计算逻辑
        pass
    
    def load_test_data(self):
        """加载测试数据"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 查询测试数据
            cursor.execute('''
                SELECT * FROM load_tests WHERE id = ?
            ''', (self.test_id,))
            
            test = cursor.fetchone()
            if test:
                # 设置钻孔选择
                drilling_point_id = test[1]
                # 查找钻孔在下拉框中的索引
                for i in range(self.drilling_combo.count()):
                    if self.drilling_combo.itemData(i) == drilling_point_id:
                        self.drilling_combo.setCurrentIndex(i)
                        break
                
                # 触发on_drilling_changed方法，加载该钻孔的所有测试数据
                self.on_drilling_changed()
            
            conn.close()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载测试数据失败: {str(e)}")
    
    def on_drilling_changed(self):
        """当钻孔选择变化时，加载该钻孔的已有测试数据"""
        # 获取当前选定的钻孔ID
        drilling_point_id = self.drilling_combo.currentData()
        if not drilling_point_id:
            return
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 查询该钻孔的所有载荷试验数据
            cursor.execute('''
                SELECT id, plate_area, rebound, load_settlement_data
                FROM load_tests
                WHERE drilling_point_id = ?
            ''', (drilling_point_id,))
            
            test_data = cursor.fetchone()
            conn.close()
            
            # 清空现有表格
            self.test_table.setRowCount(0)
            
            # 如果有数据，填充表格
            if test_data:
                # 设置承压板面积和回弹量
                self.plate_area_spin.setValue(test_data[1])
                self.rebound_spin.setValue(test_data[2])
                
                # 解析各级荷载与沉降数据
                load_settlement_data = test_data[3] if test_data[3] else ""
                if load_settlement_data:
                    lines = load_settlement_data.strip().split('\n')
                    for line in lines:
                        line = line.strip()
                        if line:
                            # 添加一行
                            row = self.test_table.rowCount()
                            self.test_table.insertRow(row)
                            
                            # 解析数据
                            parts = line.split(',')
                            if len(parts) >= 2:
                                self.test_table.setItem(row, 0, QTableWidgetItem(parts[0].strip()))
                                self.test_table.setItem(row, 1, QTableWidgetItem(parts[1].strip()))
            else:
                # 如果没有数据，添加一行默认数据
                self.add_row()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载钻孔测试数据失败: {str(e)}")
            # 清空表格并添加一行默认数据
            self.test_table.setRowCount(0)
            self.add_row()
    
    def accept(self):
        """保存测试数据"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 获取钻孔ID
            drill_id = self.drilling_combo.currentData()
            plate_area = self.plate_area_spin.value()
            rebound = self.rebound_spin.value()
            
            # 构建各级荷载与沉降数据字符串
            load_settlement_data = []
            for row in range(self.test_table.rowCount()):
                load_item = self.test_table.item(row, 0)
                settlement_item = self.test_table.item(row, 1)
                
                if load_item and settlement_item:
                    load = load_item.text()
                    settlement = settlement_item.text()
                    load_settlement_data.append(f"{load},{settlement}")
            
            load_settlement_text = '\n'.join(load_settlement_data)
            
            # 计算极限荷载和比例界限（这里简单取最大值作为极限荷载，可根据实际需求调整）
            ultimate_load = 0.0
            proportional_limit = 0.0
            
            for row in range(self.test_table.rowCount()):
                load_item = self.test_table.item(row, 0)
                if load_item:
                    try:
                        load = float(load_item.text())
                        if load > ultimate_load:
                            ultimate_load = load
                    except:
                        pass
            
            # 比例界限简单取极限荷载的一半，可根据实际需求调整
            proportional_limit = ultimate_load * 0.5
            
            if self.test_id:
                # 更新现有测试
                cursor.execute('''
                    UPDATE load_tests 
                    SET drilling_point_id = ?, plate_area = ?, ultimate_load = ?, 
                        proportional_limit = ?, rebound = ?, load_settlement_data = ?, 
                        updated_at = datetime('now')
                    WHERE id = ?
                ''', (drill_id, plate_area, ultimate_load, proportional_limit, 
                      rebound, load_settlement_text, self.test_id))
                    
                # 更新in_situ_test_data表
                cursor.execute('''
                    UPDATE in_situ_test_data 
                    SET drill_id = ?, test_type = '载荷试验', 
                        n_value = ?
                    WHERE id = ?
                ''', (drill_id, ultimate_load, self.test_id))
            else:
                # 插入新测试到load_tests表
                cursor.execute('''
                    INSERT INTO load_tests 
                    (drilling_point_id, plate_area, ultimate_load, proportional_limit, 
                     rebound, load_settlement_data, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'))
                ''', (drill_id, plate_area, ultimate_load, proportional_limit, 
                      rebound, load_settlement_text))
                
                # 获取插入的ID
                test_id = cursor.lastrowid
                
                # 不再插入到in_situ_test_data表，只使用plate_load_tests表
            
            conn.commit()
            conn.close()
            
            QMessageBox.information(self, "成功", "测试数据保存成功")
            super().accept()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存测试数据失败: {str(e)}")


class StaticConePenetrationDialog(QDialog):
    """静力触探输入窗口"""
    
    def __init__(self, project_id, drilling_points, db_path, parent=None, test_id=None):
        super().__init__(parent)
        self.project_id = project_id
        self.drilling_points = drilling_points
        self.db_path = db_path
        self.test_id = test_id
        
        self.setWindowTitle("静力触探")
        self.setModal(True)
        self.setMinimumWidth(500)
        
        self.setup_ui()
        
        if test_id:
            self.load_test_data()
        else:
            # 当没有test_id时，手动调用on_drilling_changed方法，加载当前选择钻孔的所有测试数据
            self.on_drilling_changed()
    
    def setup_ui(self):
        """设置UI界面"""
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 顶部控制区域
        control_group = QGroupBox("控制选项")
        control_layout = QGridLayout(control_group)
        
        # 钻孔选择
        control_layout.addWidget(QLabel("钻孔编号:"), 0, 0)
        self.drilling_combo = QComboBox()
        self.drilling_combo.setMinimumHeight(30)
        for drill in self.drilling_points:
            self.drilling_combo.addItem(drill[1], drill[0])
        # 连接钻孔选择变化信号
        self.drilling_combo.currentIndexChanged.connect(self.on_drilling_changed)
        control_layout.addWidget(self.drilling_combo, 0, 1)
        
        # 起始深度
        control_layout.addWidget(QLabel("起始深度:"), 0, 2)
        self.start_depth_spin = QDoubleSpinBox()
        self.start_depth_spin.setMinimumHeight(30)
        self.start_depth_spin.setRange(0, 1000)
        self.start_depth_spin.setDecimals(2)
        self.start_depth_spin.setSuffix(" m")
        control_layout.addWidget(self.start_depth_spin, 0, 3)
        
        # 深度间隔
        control_layout.addWidget(QLabel("深度间隔:"), 0, 4)
        self.depth_interval_spin = QDoubleSpinBox()
        self.depth_interval_spin.setMinimumHeight(30)
        self.depth_interval_spin.setRange(0.1, 100)
        self.depth_interval_spin.setDecimals(2)
        self.depth_interval_spin.setSuffix(" m")
        self.depth_interval_spin.setValue(0.5)  # 默认0.5m间隔
        control_layout.addWidget(self.depth_interval_spin, 0, 5)
        
        # 自动复制上一行
        self.auto_copy_check = QCheckBox("自动复制上一行数据")
        self.auto_copy_check.setChecked(True)
        control_layout.addWidget(self.auto_copy_check, 1, 0, 1, 6)
        
        main_layout.addWidget(control_group)
        
        # 表格区域
        table_group = QGroupBox("测试数据表格")
        table_layout = QVBoxLayout(table_group)
        
        # 创建表格
        self.test_table = QTableWidget()
        self.test_table.setMinimumHeight(400)
        self.test_table.setMinimumWidth(900)
        
        # 设置表格列
        self.setup_table_columns()
        
        # 设置表格属性
        self.test_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.test_table.setSelectionMode(QTableWidget.SingleSelection)
        self.test_table.setEditTriggers(QTableWidget.AllEditTriggers)
        
        # 设置表头样式
        header = self.test_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        
        table_layout.addWidget(self.test_table)
        main_layout.addWidget(table_group)
        
        # 底部按钮区域
        button_layout = QHBoxLayout()
        
        # 添加行按钮
        self.add_row_btn = QPushButton("添加行")
        self.add_row_btn.clicked.connect(self.add_row)
        button_layout.addWidget(self.add_row_btn)
        
        # 删除行按钮
        self.delete_row_btn = QPushButton("删除行")
        self.delete_row_btn.clicked.connect(self.delete_row)
        button_layout.addWidget(self.delete_row_btn)
        
        # 批量生成按钮
        self.generate_btn = QPushButton("批量生成")
        self.generate_btn.clicked.connect(self.generate_rows)
        button_layout.addWidget(self.generate_btn)
        
        button_layout.addStretch()
        
        # 标准按钮
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        button_layout.addWidget(button_box)
        
        main_layout.addLayout(button_layout)
        
        # 连接表格信号
        self.test_table.cellChanged.connect(self.on_cell_changed)
        
        # 添加初始行
        self.add_row()
    
    def setup_table_columns(self):
        """设置表格列"""
        columns = [
            "深度(m)", "锥头阻力 qc(MPa)", "侧壁摩阻力 fs(kPa)", "摩阻比 Rf(%)", 
            "孔隙水压力 u(kPa)", "备注"
        ]
        
        self.test_table.setColumnCount(len(columns))
        self.test_table.setHorizontalHeaderLabels(columns)
    
    def add_row(self):
        """添加一行数据"""
        row = self.test_table.rowCount()
        self.test_table.insertRow(row)
        
        # 设置默认深度
        if row == 0:
            default_depth = self.start_depth_spin.value()
        else:
            # 获取上一行深度
            prev_depth_item = self.test_table.item(row-1, 0)
            if prev_depth_item:
                try:
                    prev_depth = float(prev_depth_item.text())
                    default_depth = prev_depth + self.depth_interval_spin.value()
                except:
                    default_depth = self.start_depth_spin.value() + row * self.depth_interval_spin.value()
            else:
                default_depth = self.start_depth_spin.value() + row * self.depth_interval_spin.value()
        
        # 设置深度单元格
        depth_item = QTableWidgetItem(f"{default_depth:.2f}")
        self.test_table.setItem(row, 0, depth_item)
        
        # 自动复制上一行数据（如果勾选）
        if self.auto_copy_check.isChecked() and row > 0:
            for col in range(1, self.test_table.columnCount()):
                prev_item = self.test_table.item(row-1, col)
                if prev_item:
                    self.test_table.setItem(row, col, QTableWidgetItem(prev_item.text()))
        else:
            # 设置默认值
            self.test_table.setItem(row, 1, QTableWidgetItem("0"))  # 锥头阻力默认0 MPa
            self.test_table.setItem(row, 2, QTableWidgetItem("0"))  # 侧壁摩阻力默认0 kPa
            self.test_table.setItem(row, 3, QTableWidgetItem("0"))  # 摩阻比默认0 %
            self.test_table.setItem(row, 4, QTableWidgetItem("0"))  # 孔隙水压力默认0 kPa
        
        # 自动计算初始值
        self.calculate_row(row)
    
    def delete_row(self):
        """删除选中行"""
        selected_rows = self.test_table.selectionModel().selectedRows()
        if selected_rows:
            row = selected_rows[0].row()
            self.test_table.removeRow(row)
    
    def generate_rows(self):
        """批量生成行"""
        # 清空现有行
        self.test_table.setRowCount(0)
        
        # 批量添加行
        for i in range(10):  # 默认生成10行
            self.add_row()
    
    def calculate_row(self, row):
        """计算行数据"""
        try:
            # 获取锥头阻力和侧壁摩阻力，计算摩阻比
            qc_item = self.test_table.item(row, 1)
            fs_item = self.test_table.item(row, 2)
            
            qc = float(qc_item.text()) if qc_item else 0.0
            fs = float(fs_item.text()) if fs_item else 0.0
            
            # 计算摩阻比
            if qc > 0:
                rf = (fs / (qc * 1000)) * 100  # 转换qc从MPa到kPa
                self.test_table.setItem(row, 3, QTableWidgetItem(f"{rf:.2f}"))
            else:
                self.test_table.setItem(row, 3, QTableWidgetItem("0"))
        except Exception as e:
            # 计算出错时不影响程序运行
            pass
    
    def on_cell_changed(self, row, column):
        """单元格内容变化时的处理"""
        # 当锥头阻力或侧壁摩阻力变化时，重新计算摩阻比
        if column in [1, 2]:
            self.calculate_row(row)
    
    def load_test_data(self):
        """加载测试数据"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 查询测试数据
            cursor.execute('''
                SELECT * FROM static_cone_tests WHERE id = ?
            ''', (self.test_id,))
            
            test = cursor.fetchone()
            if test:
                # 设置钻孔选择
                drilling_point_id = test[1]
                # 查找钻孔在下拉框中的索引
                for i in range(self.drilling_combo.count()):
                    if self.drilling_combo.itemData(i) == drilling_point_id:
                        self.drilling_combo.setCurrentIndex(i)
                        break
                
                # 触发on_drilling_changed方法，加载该钻孔的所有测试数据
                self.on_drilling_changed()
            
            conn.close()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载测试数据失败: {str(e)}")
    
    def on_drilling_changed(self):
        """当钻孔选择变化时，加载该钻孔的已有测试数据"""
        # 获取当前选定的钻孔ID
        drilling_point_id = self.drilling_combo.currentData()
        if not drilling_point_id:
            return
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 查询该钻孔的所有静力触探试验数据，按深度升序排列
            cursor.execute('''
                SELECT test_depth, qc, fs, rf, pore_pressure, notes
                FROM static_cone_tests
                WHERE drilling_point_id = ?
                ORDER BY test_depth ASC
            ''', (drilling_point_id,))
            
            test_data = cursor.fetchall()
            conn.close()
            
            # 清空现有表格
            self.test_table.setRowCount(0)
            
            # 如果有数据，填充表格
            if test_data:
                for i, test in enumerate(test_data):
                    # 添加一行
                    self.test_table.insertRow(i)
                    
                    # 填充数据
                    self.test_table.setItem(i, 0, QTableWidgetItem(f"{test[0]:.2f}"))  # 深度
                    self.test_table.setItem(i, 1, QTableWidgetItem(str(test[1])))  # 锥头阻力
                    self.test_table.setItem(i, 2, QTableWidgetItem(str(test[2])))  # 侧壁摩阻力
                    self.test_table.setItem(i, 3, QTableWidgetItem(str(test[3])))  # 摩阻比
                    self.test_table.setItem(i, 4, QTableWidgetItem(str(test[4])))  # 孔隙水压力
                    self.test_table.setItem(i, 5, QTableWidgetItem(test[5] if test[5] else ""))  # 备注
            else:
                # 如果没有数据，添加一行默认数据
                self.add_row()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载钻孔测试数据失败: {str(e)}")
            # 清空表格并添加一行默认数据
            self.test_table.setRowCount(0)
            self.add_row()
    
    def accept(self):
        """保存测试数据"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 获取钻孔ID
            drill_id = self.drilling_combo.currentData()
            
            # 遍历表格中的所有行
            for row in range(self.test_table.rowCount()):
                # 获取行数据
                depth_item = self.test_table.item(row, 0)
                qc_item = self.test_table.item(row, 1)
                fs_item = self.test_table.item(row, 2)
                rf_item = self.test_table.item(row, 3)
                pore_pressure_item = self.test_table.item(row, 4)
                notes_item = self.test_table.item(row, 5)
                
                # 检查关键数据是否存在
                if not depth_item or not qc_item:
                    continue
                
                # 转换数据类型
                depth = float(depth_item.text())
                qc = float(qc_item.text()) if qc_item else 0.0
                fs = float(fs_item.text()) if fs_item else 0.0
                rf = float(rf_item.text()) if rf_item else 0.0
                pore_pressure = float(pore_pressure_item.text()) if pore_pressure_item else 0.0
                notes = notes_item.text() if notes_item else ""
                
                # 计算摩阻比
                if qc > 0:
                    rf = (fs / (qc * 1000)) * 100  # 转换qc从MPa到kPa
                
                if self.test_id:
                    # 更新现有测试（仅更新第一行）
                    cursor.execute('''
                        UPDATE static_cone_tests 
                        SET drilling_point_id = ?, test_depth = ?, qc = ?, fs = ?, 
                            rf = ?, pore_pressure = ?, updated_at = datetime('now')
                        WHERE id = ?
                    ''', (drill_id, depth, qc, fs, rf, pore_pressure, self.test_id))
                    
                    # 更新in_situ_test_data表
                    cursor.execute('''
                        UPDATE in_situ_test_data 
                        SET drill_id = ?, test_type = '静力触探', depth = ?, 
                            n_value = ?
                        WHERE id = ?
                    ''', (drill_id, depth, qc, self.test_id))
                    
                    # 重置test_id，后续行作为新数据插入
                    self.test_id = None
                else:
                    # 插入新测试到static_cone_tests表
                    cursor.execute('''
                        INSERT INTO static_cone_tests 
                        (drilling_point_id, test_depth, qc, fs, rf, pore_pressure, 
                         created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'))
                    ''', (drill_id, depth, qc, fs, rf, pore_pressure))
                    
                    # 获取插入的ID
                    test_id = cursor.lastrowid
                    
                    # 不再插入到in_situ_test_data表，只使用cone_penetration_tests表
            
            conn.commit()
            conn.close()
            
            QMessageBox.information(self, "成功", "测试数据保存成功")
            super().accept()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存测试数据失败: {str(e)}")


class WaveVelocityTestDialog(QDialog):
    """波速试验输入窗口"""
    
    def __init__(self, project_id, drilling_points, db_path, parent=None, test_id=None):
        super().__init__(parent)
        self.project_id = project_id
        self.drilling_points = drilling_points
        self.db_path = db_path
        self.test_id = test_id
        
        self.setWindowTitle("波速试验")
        self.setModal(True)
        self.setMinimumWidth(500)
        
        self.setup_ui()
        
        if test_id:
            self.load_test_data()
    
    def setup_ui(self):
        """设置UI界面"""
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 顶部控制区域
        control_group = QGroupBox("控制选项")
        control_layout = QGridLayout(control_group)
        
        # 钻孔选择
        control_layout.addWidget(QLabel("钻孔编号:"), 0, 0)
        self.drilling_combo = QComboBox()
        self.drilling_combo.setMinimumHeight(30)
        for drill in self.drilling_points:
            self.drilling_combo.addItem(drill[1], drill[0])
        control_layout.addWidget(self.drilling_combo, 0, 1)
        
        # 测试方法
        control_layout.addWidget(QLabel("测试方法:"), 0, 2)
        self.method_combo = QComboBox()
        self.method_combo.setMinimumHeight(30)
        self.method_combo.addItems(["跨孔", "单孔"])
        control_layout.addWidget(self.method_combo, 0, 3)
        
        # 起始深度
        control_layout.addWidget(QLabel("起始深度:"), 0, 4)
        self.start_depth_spin = QDoubleSpinBox()
        self.start_depth_spin.setMinimumHeight(30)
        self.start_depth_spin.setRange(0, 1000)
        self.start_depth_spin.setDecimals(2)
        self.start_depth_spin.setSuffix(" m")
        control_layout.addWidget(self.start_depth_spin, 0, 5)
        
        # 深度间隔
        control_layout.addWidget(QLabel("深度间隔:"), 1, 0)
        self.depth_interval_spin = QDoubleSpinBox()
        self.depth_interval_spin.setMinimumHeight(30)
        self.depth_interval_spin.setRange(0.1, 100)
        self.depth_interval_spin.setDecimals(2)
        self.depth_interval_spin.setSuffix(" m")
        self.depth_interval_spin.setValue(0.5)  # 默认0.5m间隔
        control_layout.addWidget(self.depth_interval_spin, 1, 1)
        
        # 自动复制上一行
        self.auto_copy_check = QCheckBox("自动复制上一行数据")
        self.auto_copy_check.setChecked(True)
        control_layout.addWidget(self.auto_copy_check, 1, 2, 1, 4)
        
        main_layout.addWidget(control_group)
        
        # 表格区域
        table_group = QGroupBox("波速试验数据")
        table_layout = QVBoxLayout(table_group)
        
        # 创建表格
        self.test_table = QTableWidget()
        self.test_table.setMinimumHeight(400)
        self.test_table.setMinimumWidth(900)
        
        # 设置表格列
        self.setup_table_columns()
        
        # 设置表格属性
        self.test_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.test_table.setSelectionMode(QTableWidget.SingleSelection)
        self.test_table.setEditTriggers(QTableWidget.AllEditTriggers)
        
        # 设置表头样式
        header = self.test_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        
        table_layout.addWidget(self.test_table)
        main_layout.addWidget(table_group)
        
        # 底部按钮区域
        button_layout = QHBoxLayout()
        
        # 添加行按钮
        self.add_row_btn = QPushButton("添加行")
        self.add_row_btn.clicked.connect(self.add_row)
        button_layout.addWidget(self.add_row_btn)
        
        # 删除行按钮
        self.delete_row_btn = QPushButton("删除行")
        self.delete_row_btn.clicked.connect(self.delete_row)
        button_layout.addWidget(self.delete_row_btn)
        
        # 批量生成按钮
        self.generate_btn = QPushButton("批量生成")
        self.generate_btn.clicked.connect(self.generate_rows)
        button_layout.addWidget(self.generate_btn)
        
        button_layout.addStretch()
        
        # 标准按钮
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        button_layout.addWidget(button_box)
        
        main_layout.addLayout(button_layout)
        
        # 连接表格信号
        self.test_table.cellChanged.connect(self.on_cell_changed)
        
        # 添加初始行
        self.add_row()
    
    def setup_table_columns(self):
        """设置表格列"""
        columns = [
            "深度(m)", "压缩波速 Vp(m/s)", "剪切波速 Vs(m/s)", "动弹模计算值(MPa)", "备注"
        ]
        
        self.test_table.setColumnCount(len(columns))
        self.test_table.setHorizontalHeaderLabels(columns)
    
    def add_row(self):
        """添加一行数据"""
        row = self.test_table.rowCount()
        self.test_table.insertRow(row)
        
        # 设置默认深度
        if row == 0:
            default_depth = self.start_depth_spin.value()
        else:
            # 获取上一行深度
            prev_depth_item = self.test_table.item(row-1, 0)
            if prev_depth_item:
                try:
                    prev_depth = float(prev_depth_item.text())
                    default_depth = prev_depth + self.depth_interval_spin.value()
                except:
                    default_depth = self.start_depth_spin.value() + row * self.depth_interval_spin.value()
            else:
                default_depth = self.start_depth_spin.value() + row * self.depth_interval_spin.value()
        
        # 设置深度单元格
        depth_item = QTableWidgetItem(f"{default_depth:.2f}")
        self.test_table.setItem(row, 0, depth_item)
        
        # 自动复制上一行数据（如果勾选）
        if self.auto_copy_check.isChecked() and row > 0:
            for col in range(1, self.test_table.columnCount()):
                prev_item = self.test_table.item(row-1, col)
                if prev_item:
                    self.test_table.setItem(row, col, QTableWidgetItem(prev_item.text()))
        else:
            # 设置默认值
            self.test_table.setItem(row, 1, QTableWidgetItem("0"))  # 压缩波速默认0 m/s
            self.test_table.setItem(row, 2, QTableWidgetItem("0"))  # 剪切波速默认0 m/s
            self.test_table.setItem(row, 3, QTableWidgetItem("0"))  # 动弹模计算值默认0 MPa
        
        # 自动计算初始值
        self.calculate_row(row)
    
    def delete_row(self):
        """删除选中行"""
        selected_rows = self.test_table.selectionModel().selectedRows()
        if selected_rows:
            row = selected_rows[0].row()
            self.test_table.removeRow(row)
    
    def generate_rows(self):
        """批量生成行"""
        # 清空现有行
        self.test_table.setRowCount(0)
        
        # 批量添加行
        for i in range(10):  # 默认生成10行
            self.add_row()
    
    def calculate_row(self, row):
        """计算行数据 - 自动计算动弹模"""
        try:
            # 获取压缩波速和剪切波速
            vp_item = self.test_table.item(row, 1)
            vs_item = self.test_table.item(row, 2)
            
            vp = float(vp_item.text()) if vp_item else 0.0
            vs = float(vs_item.text()) if vs_item else 0.0
            
            # 计算动弹模 Ed = ρ * Vs² * (1 + ν) * 10^-6
            # 其中：ρ=1800 kg/m³，ν=0.3，10^-6用于将Pa转换为MPa
            if vs > 0:
                density = 1800  # kg/m³
                poisson_ratio = 0.3
                dynamic_modulus = density * vs ** 2 * (1 + poisson_ratio) * 1e-6
                self.test_table.setItem(row, 3, QTableWidgetItem(f"{dynamic_modulus:.2f}"))
            else:
                self.test_table.setItem(row, 3, QTableWidgetItem("0"))
        except Exception as e:
            # 计算出错时不影响程序运行
            pass
    
    def on_cell_changed(self, row, column):
        """单元格内容变化时的处理"""
        # 当压缩波速或剪切波速变化时，重新计算动弹模
        if column in [1, 2]:
            self.calculate_row(row)
    
    def load_test_data(self):
        """加载测试数据"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 查询测试数据
            cursor.execute('''
                SELECT * FROM wave_velocity_tests WHERE id = ?
            ''', (self.test_id,))
            
            test = cursor.fetchone()
            if test:
                # 清空表格
                self.test_table.setRowCount(0)
                
                # 设置测试方法
                method_index = self.method_combo.findText(test[3])
                if method_index >= 0:
                    self.method_combo.setCurrentIndex(method_index)
                
                # 添加一行
                self.test_table.insertRow(0)
                
                # 填充表格
                self.test_table.setItem(0, 0, QTableWidgetItem(f"{test[2]:.2f}"))  # 深度
                self.test_table.setItem(0, 1, QTableWidgetItem(str(test[4])))
                self.test_table.setItem(0, 2, QTableWidgetItem(str(test[5])))
                self.test_table.setItem(0, 3, QTableWidgetItem(str(test[6])))
            
            conn.close()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载测试数据失败: {str(e)}")
    
    def accept(self):
        """保存测试数据"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 获取钻孔ID和测试方法
            drill_id = self.drilling_combo.currentData()
            method = self.method_combo.currentText()
            
            # 遍历表格中的所有行
            for row in range(self.test_table.rowCount()):
                # 获取行数据
                depth_item = self.test_table.item(row, 0)
                vp_item = self.test_table.item(row, 1)
                vs_item = self.test_table.item(row, 2)
                dynamic_modulus_item = self.test_table.item(row, 3)
                notes_item = self.test_table.item(row, 4)
                
                # 检查关键数据是否存在
                if not depth_item or not vp_item or not vs_item:
                    continue
                
                # 转换数据类型
                depth = float(depth_item.text())
                vp = float(vp_item.text()) if vp_item else 0.0
                vs = float(vs_item.text()) if vs_item else 0.0
                dynamic_modulus = float(dynamic_modulus_item.text()) if dynamic_modulus_item else 0.0
                notes = notes_item.text() if notes_item else ""
                
                if self.test_id:
                    # 更新现有测试（仅更新第一行）
                    cursor.execute('''
                        UPDATE wave_velocity_tests 
                        SET drilling_point_id = ?, test_depth = ?, method = ?, 
                            vp = ?, vs = ?, dynamic_modulus = ?, 
                            updated_at = datetime('now')
                        WHERE id = ?
                    ''', (drill_id, depth, method, vp, vs, dynamic_modulus, self.test_id))
                    
                    # 更新in_situ_test_data表
                    cursor.execute('''
                        UPDATE in_situ_test_data 
                        SET drill_id = ?, test_type = '波速试验', depth = ?, 
                            n_value = ?
                        WHERE id = ?
                    ''', (drill_id, depth, vs, self.test_id))
                    
                    # 重置test_id，后续行作为新数据插入
                    self.test_id = None
                else:
                    # 插入新测试到wave_velocity_tests表
                    cursor.execute('''
                        INSERT INTO wave_velocity_tests 
                        (drilling_point_id, test_depth, method, vp, vs, dynamic_modulus, 
                         created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'))
                    ''', (drill_id, depth, method, vp, vs, dynamic_modulus))
                    
                    # 获取插入的ID
                    test_id = cursor.lastrowid
                    
                    # 不再插入到in_situ_test_data表，只使用wave_velocity_tests表
            
            conn.commit()
            conn.close()
            
            QMessageBox.information(self, "成功", "测试数据保存成功")
            super().accept()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存测试数据失败: {str(e)}")


class PressuremeterTestDialog(QDialog):
    """旁压试验输入窗口"""
    
    def __init__(self, project_id, drilling_points, db_path, parent=None, test_id=None):
        super().__init__(parent)
        self.project_id = project_id
        self.drilling_points = drilling_points
        self.db_path = db_path
        self.test_id = test_id
        
        self.setWindowTitle("旁压试验")
        self.setModal(True)
        self.setMinimumWidth(500)
        
        self.setup_ui()
        
        if test_id:
            self.load_test_data()
    
    def setup_ui(self):
        """设置UI界面"""
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 顶部控制区域
        control_group = QGroupBox("控制选项")
        control_layout = QGridLayout(control_group)
        
        # 钻孔选择
        control_layout.addWidget(QLabel("钻孔编号:"), 0, 0)
        self.drilling_combo = QComboBox()
        self.drilling_combo.setMinimumHeight(30)
        for drill in self.drilling_points:
            self.drilling_combo.addItem(drill[1], drill[0])
        control_layout.addWidget(self.drilling_combo, 0, 1)
        
        # 旁压器直径
        control_layout.addWidget(QLabel("旁压器直径(m):"), 0, 2)
        self.probe_diameter_spin = QDoubleSpinBox()
        self.probe_diameter_spin.setMinimumHeight(30)
        self.probe_diameter_spin.setRange(0, 0.5)
        self.probe_diameter_spin.setDecimals(3)
        self.probe_diameter_spin.setValue(0.05)  # 默认0.05m
        control_layout.addWidget(self.probe_diameter_spin, 0, 3)
        
        # 起始深度
        control_layout.addWidget(QLabel("起始深度:"), 0, 4)
        self.start_depth_spin = QDoubleSpinBox()
        self.start_depth_spin.setMinimumHeight(30)
        self.start_depth_spin.setRange(0, 1000)
        self.start_depth_spin.setDecimals(2)
        self.start_depth_spin.setSuffix(" m")
        control_layout.addWidget(self.start_depth_spin, 0, 5)
        
        # 深度间隔
        control_layout.addWidget(QLabel("深度间隔:"), 1, 0)
        self.depth_interval_spin = QDoubleSpinBox()
        self.depth_interval_spin.setMinimumHeight(30)
        self.depth_interval_spin.setRange(0.1, 100)
        self.depth_interval_spin.setDecimals(2)
        self.depth_interval_spin.setSuffix(" m")
        self.depth_interval_spin.setValue(0.5)  # 默认0.5m间隔
        control_layout.addWidget(self.depth_interval_spin, 1, 1)
        
        # 自动复制上一行
        self.auto_copy_check = QCheckBox("自动复制上一行数据")
        self.auto_copy_check.setChecked(True)
        control_layout.addWidget(self.auto_copy_check, 1, 2, 1, 4)
        
        main_layout.addWidget(control_group)
        
        # 表格区域
        table_group = QGroupBox("旁压试验数据")
        table_layout = QVBoxLayout(table_group)
        
        # 创建表格
        self.test_table = QTableWidget()
        self.test_table.setMinimumHeight(400)
        self.test_table.setMinimumWidth(900)
        
        # 设置表格列
        self.setup_table_columns()
        
        # 设置表格属性
        self.test_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.test_table.setSelectionMode(QTableWidget.SingleSelection)
        self.test_table.setEditTriggers(QTableWidget.AllEditTriggers)
        
        # 设置表头样式
        header = self.test_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        
        table_layout.addWidget(self.test_table)
        main_layout.addWidget(table_group)
        
        # 底部按钮区域
        button_layout = QHBoxLayout()
        
        # 添加行按钮
        self.add_row_btn = QPushButton("添加行")
        self.add_row_btn.clicked.connect(self.add_row)
        button_layout.addWidget(self.add_row_btn)
        
        # 删除行按钮
        self.delete_row_btn = QPushButton("删除行")
        self.delete_row_btn.clicked.connect(self.delete_row)
        button_layout.addWidget(self.delete_row_btn)
        
        # 批量生成按钮
        self.generate_btn = QPushButton("批量生成")
        self.generate_btn.clicked.connect(self.generate_rows)
        button_layout.addWidget(self.generate_btn)
        
        button_layout.addStretch()
        
        # 标准按钮
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        button_layout.addWidget(button_box)
        
        main_layout.addLayout(button_layout)
        
        # 连接表格信号
        self.test_table.cellChanged.connect(self.on_cell_changed)
        
        # 添加初始行
        self.add_row()
    
    def setup_table_columns(self):
        """设置表格列"""
        columns = [
            "深度(m)", "临塑压力(kPa)", "极限压力(kPa)", "压力-体积变化曲线数据", "备注"
        ]
        
        self.test_table.setColumnCount(len(columns))
        self.test_table.setHorizontalHeaderLabels(columns)
    
    def add_row(self):
        """添加一行数据"""
        row = self.test_table.rowCount()
        self.test_table.insertRow(row)
        
        # 设置默认深度
        if row == 0:
            default_depth = self.start_depth_spin.value()
        else:
            # 获取上一行深度
            prev_depth_item = self.test_table.item(row-1, 0)
            if prev_depth_item:
                try:
                    prev_depth = float(prev_depth_item.text())
                    default_depth = prev_depth + self.depth_interval_spin.value()
                except:
                    default_depth = self.start_depth_spin.value() + row * self.depth_interval_spin.value()
            else:
                default_depth = self.start_depth_spin.value() + row * self.depth_interval_spin.value()
        
        # 设置深度单元格
        depth_item = QTableWidgetItem(f"{default_depth:.2f}")
        self.test_table.setItem(row, 0, depth_item)
        
        # 自动复制上一行数据（如果勾选）
        if self.auto_copy_check.isChecked() and row > 0:
            for col in range(1, self.test_table.columnCount()):
                prev_item = self.test_table.item(row-1, col)
                if prev_item:
                    self.test_table.setItem(row, col, QTableWidgetItem(prev_item.text()))
        else:
            # 设置默认值
            self.test_table.setItem(row, 1, QTableWidgetItem("0"))  # 临塑压力默认0 kPa
            self.test_table.setItem(row, 2, QTableWidgetItem("0"))  # 极限压力默认0 kPa
    
    def delete_row(self):
        """删除选中行"""
        selected_rows = self.test_table.selectionModel().selectedRows()
        if selected_rows:
            row = selected_rows[0].row()
            self.test_table.removeRow(row)
    
    def generate_rows(self):
        """批量生成行"""
        # 清空现有行
        self.test_table.setRowCount(0)
        
        # 批量添加行
        for i in range(10):  # 默认生成10行
            self.add_row()
    
    def on_cell_changed(self, row, column):
        """单元格内容变化时的处理"""
        # 可以在这里添加自动计算逻辑
        pass
    
    def load_test_data(self):
        """加载测试数据"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 查询测试数据
            cursor.execute('''
                SELECT * FROM pressuremeter_tests WHERE id = ?
            ''', (self.test_id,))
            
            test = cursor.fetchone()
            if test:
                # 清空表格
                self.test_table.setRowCount(0)
                
                # 设置旁压器直径
                self.probe_diameter_spin.setValue(test[3])
                
                # 添加一行
                self.test_table.insertRow(0)
                
                # 填充表格
                self.test_table.setItem(0, 0, QTableWidgetItem(f"{test[2]:.2f}"))  # 深度
                self.test_table.setItem(0, 1, QTableWidgetItem(str(test[4])))
                self.test_table.setItem(0, 2, QTableWidgetItem(str(test[5])))
                self.test_table.setItem(0, 3, QTableWidgetItem(test[6] if test[6] else ""))
            
            conn.close()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载测试数据失败: {str(e)}")
    
    def accept(self):
        """保存测试数据"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 获取钻孔ID和旁压器直径
            drill_id = self.drilling_combo.currentData()
            probe_diameter = self.probe_diameter_spin.value()
            
            # 遍历表格中的所有行
            for row in range(self.test_table.rowCount()):
                # 获取行数据
                depth_item = self.test_table.item(row, 0)
                limit_pressure_item = self.test_table.item(row, 1)
                ultimate_pressure_item = self.test_table.item(row, 2)
                curve_data_item = self.test_table.item(row, 3)
                notes_item = self.test_table.item(row, 4)
                
                # 检查关键数据是否存在
                if not depth_item or not limit_pressure_item or not ultimate_pressure_item:
                    continue
                
                # 转换数据类型
                depth = float(depth_item.text())
                limit_pressure = float(limit_pressure_item.text()) if limit_pressure_item else 0.0
                ultimate_pressure = float(ultimate_pressure_item.text()) if ultimate_pressure_item else 0.0
                curve_data = curve_data_item.text().strip() if curve_data_item else ""
                notes = notes_item.text().strip() if notes_item else ""
                
                if self.test_id:
                    # 更新现有测试（仅更新第一行）
                    cursor.execute('''
                        UPDATE pressuremeter_tests 
                        SET drilling_point_id = ?, test_depth = ?, probe_diameter = ?, 
                           limit_pressure = ?, ultimate_pressure = ?, curve_data = ?, 
                            notes = ?, updated_at = datetime('now')
                        WHERE id = ?
                    ''', (drill_id, depth, probe_diameter, limit_pressure, ultimate_pressure, 
                          curve_data, notes, self.test_id))
                    
                    # 更新in_situ_test_data表
                    cursor.execute('''
                        UPDATE in_situ_test_data 
                        SET drill_id = ?, test_type = '旁压试验', depth = ?, 
                            n_value = ?
                        WHERE id = ?
                    ''', (drill_id, depth, ultimate_pressure, self.test_id))
                    
                    # 重置test_id，后续行作为新数据插入
                    self.test_id = None
                else:
                    # 插入新测试到pressuremeter_tests表
                    cursor.execute('''
                        INSERT INTO pressuremeter_tests 
                        (drilling_point_id, test_depth, probe_diameter, limit_pressure, ultimate_pressure, 
                         curve_data, notes, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'))
                    ''', (drill_id, depth, probe_diameter, limit_pressure, ultimate_pressure, 
                          curve_data, notes))
                    
                    # 获取插入的ID
                    test_id = cursor.lastrowid
                    
                    # 插入到in_situ_test_data表
                    cursor.execute('''
                        INSERT INTO in_situ_test_data 
                        (project_id, drill_id, test_type, depth, n_value)
                        VALUES (?, ?, ?, ?, ?)
                    ''', (self.project_id, drill_id, '旁压试验', depth, ultimate_pressure))
            
            conn.commit()
            conn.close()
            
            QMessageBox.information(self, "成功", "测试数据保存成功")
            super().accept()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存测试数据失败: {str(e)}")


class PermeabilityTestDialog(QDialog):
    """渗透试验输入窗口 - 表格输入版本"""
    
    def __init__(self, project_id, drilling_points, db_path, parent=None, test_id=None):
        super().__init__(parent)
        self.project_id = project_id
        self.drilling_points = drilling_points
        self.db_path = db_path
        self.test_id = test_id
        
        self.setWindowTitle("渗透试验")
        self.setModal(True)
        self.setMinimumWidth(1000)
        self.setMinimumHeight(600)
        
        self.setup_ui()
        
        if test_id:
            self.load_test_data()
    
    def setup_ui(self):
        """设置UI界面"""
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 顶部控制区域
        control_group = QGroupBox("控制选项")
        control_layout = QGridLayout(control_group)
        
        # 钻孔选择
        control_layout.addWidget(QLabel("钻孔编号:"), 0, 0)
        self.drilling_combo = QComboBox()
        self.drilling_combo.setMinimumHeight(30)
        for drill in self.drilling_points:
            self.drilling_combo.addItem(drill[1], drill[0])
        control_layout.addWidget(self.drilling_combo, 0, 1)
        
        # 测试类型
        control_layout.addWidget(QLabel("测试类型:"), 0, 2)
        self.type_combo = QComboBox()
        self.type_combo.setMinimumHeight(30)
        self.type_combo.addItems(["抽水", "注水", "变水头"])
        control_layout.addWidget(self.type_combo, 0, 3)
        
        # 起始深度
        control_layout.addWidget(QLabel("起始深度:"), 0, 4)
        self.start_depth_spin = QDoubleSpinBox()
        self.start_depth_spin.setMinimumHeight(30)
        self.start_depth_spin.setRange(0, 1000)
        self.start_depth_spin.setDecimals(2)
        self.start_depth_spin.setSuffix(" m")
        control_layout.addWidget(self.start_depth_spin, 0, 5)
        
        # 深度间隔
        control_layout.addWidget(QLabel("深度间隔:"), 1, 0)
        self.depth_interval_spin = QDoubleSpinBox()
        self.depth_interval_spin.setMinimumHeight(30)
        self.depth_interval_spin.setRange(0.1, 100)
        self.depth_interval_spin.setDecimals(2)
        self.depth_interval_spin.setSuffix(" m")
        self.depth_interval_spin.setValue(0.5)  # 默认0.5m间隔
        control_layout.addWidget(self.depth_interval_spin, 1, 1)
        
        # 自动复制上一行
        self.auto_copy_check = QCheckBox("自动复制上一行数据")
        self.auto_copy_check.setChecked(True)
        control_layout.addWidget(self.auto_copy_check, 1, 2, 1, 4)
        
        main_layout.addWidget(control_group)
        
        # 表格区域
        table_group = QGroupBox("测试数据表格")
        table_layout = QVBoxLayout(table_group)
        
        # 创建表格
        self.test_table = QTableWidget()
        self.test_table.setMinimumHeight(400)
        
        # 设置表格列
        self.setup_table_columns()
        
        # 设置表格属性
        self.test_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.test_table.setSelectionMode(QTableWidget.SingleSelection)
        self.test_table.setEditTriggers(QTableWidget.AllEditTriggers)
        
        # 设置表头样式
        header = self.test_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        
        table_layout.addWidget(self.test_table)
        main_layout.addWidget(table_group)
        
        # 底部按钮区域
        button_layout = QHBoxLayout()
        
        # 添加行按钮
        self.add_row_btn = QPushButton("添加行")
        self.add_row_btn.clicked.connect(self.add_row)
        button_layout.addWidget(self.add_row_btn)
        
        # 删除行按钮
        self.delete_row_btn = QPushButton("删除行")
        self.delete_row_btn.clicked.connect(self.delete_row)
        button_layout.addWidget(self.delete_row_btn)
        
        # 批量生成按钮
        self.generate_btn = QPushButton("批量生成")
        self.generate_btn.clicked.connect(self.generate_rows)
        button_layout.addWidget(self.generate_btn)
        
        button_layout.addStretch()
        
        # 标准按钮
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        button_layout.addWidget(button_box)
        
        main_layout.addLayout(button_layout)
        
        # 连接表格信号
        self.test_table.cellChanged.connect(self.on_cell_changed)
        
        # 添加初始行
        self.add_row()
    
    def setup_table_columns(self):
        """设置表格列"""
        columns = [
            "深度(m)", "渗透系数 k(cm/s)", "试验水头(m)", "测试段长度(m)", "备注"
        ]
        
        self.test_table.setColumnCount(len(columns))
        self.test_table.setHorizontalHeaderLabels(columns)
    
    def add_row(self):
        """添加一行数据"""
        row = self.test_table.rowCount()
        self.test_table.insertRow(row)
        
        # 设置默认深度
        if row == 0:
            default_depth = self.start_depth_spin.value()
        else:
            # 获取上一行深度
            prev_depth_item = self.test_table.item(row-1, 0)
            if prev_depth_item:
                try:
                    prev_depth = float(prev_depth_item.text())
                    default_depth = prev_depth + self.depth_interval_spin.value()
                except:
                    default_depth = self.start_depth_spin.value() + row * self.depth_interval_spin.value()
            else:
                default_depth = self.start_depth_spin.value() + row * self.depth_interval_spin.value()
        
        # 设置深度单元格
        depth_item = QTableWidgetItem(f"{default_depth:.2f}")
        self.test_table.setItem(row, 0, depth_item)
        
        # 自动复制上一行数据（如果勾选）
        if self.auto_copy_check.isChecked() and row > 0:
            for col in range(1, self.test_table.columnCount()):
                prev_item = self.test_table.item(row-1, col)
                if prev_item:
                    self.test_table.setItem(row, col, QTableWidgetItem(prev_item.text()))
        else:
            # 设置默认值
            self.test_table.setItem(row, 1, QTableWidgetItem("0"))  # 渗透系数默认0 cm/s
            self.test_table.setItem(row, 2, QTableWidgetItem("0"))  # 试验水头默认0 m
            self.test_table.setItem(row, 3, QTableWidgetItem("0"))  # 测试段长度默认0 m
    
    def delete_row(self):
        """删除选中行"""
        selected_rows = self.test_table.selectionModel().selectedRows()
        if selected_rows:
            row = selected_rows[0].row()
            self.test_table.removeRow(row)
    
    def generate_rows(self):
        """批量生成行"""
        # 清空现有行
        self.test_table.setRowCount(0)
        
        # 批量添加行
        for i in range(10):  # 默认生成10行
            self.add_row()
    
    def on_cell_changed(self, row, column):
        """单元格内容变化时的处理"""
        # 可以在这里添加自动计算逻辑
        pass
    
    def load_test_data(self):
        """加载测试数据"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 查询测试数据
            cursor.execute('''
                SELECT * FROM permeability_tests WHERE id = ?
            ''', (self.test_id,))
            
            test = cursor.fetchone()
            if test:
                # 清空表格
                self.test_table.setRowCount(0)
                
                # 设置测试类型
                type_index = self.type_combo.findText(test[3])
                if type_index >= 0:
                    self.type_combo.setCurrentIndex(type_index)
                
                # 添加一行
                self.test_table.insertRow(0)
                
                # 填充表格
                self.test_table.setItem(0, 0, QTableWidgetItem(f"{test[2]:.2f}"))  # 深度
                self.test_table.setItem(0, 1, QTableWidgetItem(str(test[4])))  # 渗透系数
                self.test_table.setItem(0, 2, QTableWidgetItem(str(test[5])))  # 试验水头
                self.test_table.setItem(0, 3, QTableWidgetItem(str(test[6])))  # 测试段长度
            
            conn.close()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载测试数据失败: {str(e)}")
    
    def accept(self):
        """保存测试数据"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 获取钻孔ID和测试类型
            drill_id = self.drilling_combo.currentData()
            test_type = self.type_combo.currentText()
            
            # 遍历表格中的所有行
            for row in range(self.test_table.rowCount()):
                # 获取行数据
                depth_item = self.test_table.item(row, 0)
                k_item = self.test_table.item(row, 1)
                head_item = self.test_table.item(row, 2)
                test_length_item = self.test_table.item(row, 3)
                notes_item = self.test_table.item(row, 4)
                
                # 检查关键数据是否存在
                if not depth_item or not k_item or not head_item or not test_length_item:
                    continue
                
                # 转换数据类型
                depth = float(depth_item.text())
                k = float(k_item.text()) if k_item else 0.0
                head = float(head_item.text()) if head_item else 0.0
                test_length = float(test_length_item.text()) if test_length_item else 0.0
                notes = notes_item.text().strip() if notes_item else ""
                
                if self.test_id:
                    # 更新现有测试（仅更新第一行）
                    cursor.execute('''
                        UPDATE permeability_tests 
                        SET drilling_point_id = ?, test_depth = ?, test_type = ?, 
                            k = ?, head = ?, test_length = ?, 
                            notes = ?, updated_at = datetime('now')
                        WHERE id = ?
                    ''', (drill_id, depth, test_type, k, head, test_length, 
                          notes, self.test_id))
                    
                    # 更新in_situ_test_data表
                    cursor.execute('''
                        UPDATE in_situ_test_data 
                        SET drill_id = ?, test_type = '渗透试验', depth = ?, 
                            n_value = ?
                        WHERE id = ?
                    ''', (drill_id, depth, k, self.test_id))
                    
                    # 重置test_id，后续行作为新数据插入
                    self.test_id = None
                else:
                    # 插入新测试到permeability_tests表
                    cursor.execute('''
                        INSERT INTO permeability_tests 
                        (drilling_point_id, test_depth, test_type, k, head, test_length, 
                         notes, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'))
                    ''', (drill_id, depth, test_type, k, head, test_length, notes))
                    
                    # 获取插入的ID
                    test_id = cursor.lastrowid
                    
                    # 插入到in_situ_test_data表
                    cursor.execute('''
                        INSERT INTO in_situ_test_data 
                        (project_id, drill_id, test_type, depth, n_value)
                        VALUES (?, ?, ?, ?, ?)
                    ''', (self.project_id, drill_id, '渗透试验', depth, k))
            
            conn.commit()
            conn.close()
            
            QMessageBox.information(self, "成功", "测试数据保存成功")
            super().accept()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存测试数据失败: {str(e)}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = InSituTestModule()
    window.show()
    sys.exit(app.exec_())
