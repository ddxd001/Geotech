#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
钻孔管理模块
"""

import logging
from PyQt5.QtCore import Qt, QDateTime
from PyQt5.QtWidgets import (
    QWidget, QDialog, QDialogButtonBox, QMessageBox, QPushButton, 
    QTableWidgetItem, QVBoxLayout, QGridLayout, QFormLayout, QLabel,
    QDoubleSpinBox, QTextEdit, QDateTimeEdit, QComboBox, QLineEdit,
    QGroupBox, QHBoxLayout, QSplitter
)
from PyQt5.QtWidgets import QCheckBox

from src.business.business_manager import BusinessManager
from src.models.models import DrillingPoint

# 设置日志
logger = logging.getLogger(__name__)


class DrillManagerModule(QWidget):
    """
    钻孔管理模块
    """
    def __init__(self, parent=None, business_manager=None, current_project=None):
        super().__init__(parent)
        self.parent = parent
        self.business_manager = business_manager
        self.selected_project = current_project
        self.selected_drill = None
        self.strata_data = None
        self.test_data = None
        self.sample_data = None
        self.lab_test_data = None
        self.test_type_combo = None
        self.lab_test_type_combo = None
        self.analysis_type_combo = None
        self.stratum_table = None
        self.test_data_table = None
        self.sample_table = None
        self.lab_test_table = None
        self.core_recovery_table = None
        self.add_drill_btn = None
        self.edit_drill_btn = None
        self.delete_drill_btn = None
        self.edit_basic_info_btn = None
        self.add_stratum_btn = None
        self.edit_stratum_btn = None
        self.delete_stratum_btn = None
        self.add_core_recovery_btn = None
        self.edit_core_recovery_btn = None
        self.delete_core_recovery_btn = None
        # 初始化对话框和输入控件引用
        self.add_drill_dialog = None
        self.drill_code_edit = None
        self.responsible_edit = None
        self.depth_edit = None

    def add_drill(self):
        """
        添加钻孔
        """
        self.add_drill_dialog = QDialog(self)
        self.add_drill_dialog.setWindowTitle("添加钻孔")
        self.add_drill_dialog.setMinimumWidth(450)
        self.add_drill_dialog.setStyleSheet("""
            QDialog {
                background-color: #f5f5f5;
            }
            QLabel {
                color: #333;
            }
            QDoubleSpinBox, QTextEdit, QLineEdit, QComboBox, QDateTimeEdit {
                border: 1px solid #ccc;
                border-radius: 4px;
                padding: 5px;
                background-color: white;
            }
            QDoubleSpinBox:hover, QTextEdit:hover, QLineEdit:hover, QComboBox:hover, QDateTimeEdit:hover {
                border-color: #2196F3;
            }
        """)
        
        # 创建主布局
        main_layout = QVBoxLayout(self.add_drill_dialog)
        
        # 创建表单布局
        layout = QFormLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        # 创建输入控件
        # 钻孔编号（必填）
        self.drill_code_edit = QLineEdit()
        
        # 坐标输入
        self.x_coord_edit = QDoubleSpinBox()
        self.x_coord_edit.setMinimum(0)
        self.x_coord_edit.setMaximum(100000)
        self.x_coord_edit.setDecimals(3)
        
        self.y_coord_edit = QDoubleSpinBox()
        self.y_coord_edit.setMinimum(0)
        self.y_coord_edit.setMaximum(100000)
        self.y_coord_edit.setDecimals(3)
        
        self.z_coord_edit = QDoubleSpinBox()
        self.z_coord_edit.setMinimum(0)
        self.z_coord_edit.setMaximum(1000)
        self.z_coord_edit.setDecimals(3)
        
        # 孔口高程
        self.elevation_edit = QDoubleSpinBox()
        self.elevation_edit.setMinimum(-100)
        self.elevation_edit.setMaximum(1000)
        self.elevation_edit.setDecimals(3)
        
        # 钻孔深度（必填）
        self.depth_edit = QDoubleSpinBox()
        self.depth_edit.setMinimum(0)
        self.depth_edit.setMaximum(1000)
        self.depth_edit.setDecimals(2)
        
        # 勘探点类型
        self.point_type_combo = QComboBox()
        from src.drilling_point_types import DrillingPointType
        self.point_type_combo.addItems([pt.value for pt in DrillingPointType])
        
        # 开始日期
        self.start_date_edit = QDateTimeEdit()
        self.start_date_edit.setDateTime(QDateTime.currentDateTime())
        self.start_date_edit.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        
        # 结束日期
        self.end_date_edit = QDateTimeEdit()
        self.end_date_edit.setDateTime(QDateTime.currentDateTime())
        self.end_date_edit.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        
        # 编录责任人（必填）
        self.responsible_edit = QLineEdit()
        
        # 土质类型
        self.soil_type_edit = QLineEdit()
        
        # 初始水位
        self.initial_water_level_edit = QDoubleSpinBox()
        self.initial_water_level_edit.setMinimum(0)
        self.initial_water_level_edit.setMaximum(1000)
        self.initial_water_level_edit.setDecimals(2)
        
        # 初始水位日期
        self.initial_water_date_edit = QDateTimeEdit()
        self.initial_water_date_edit.setDateTime(QDateTime.currentDateTime())
        self.initial_water_date_edit.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        
        # 稳定水位
        self.stable_water_level_edit = QDoubleSpinBox()
        self.stable_water_level_edit.setMinimum(0)
        self.stable_water_level_edit.setMaximum(1000)
        self.stable_water_level_edit.setDecimals(2)
        
        # 稳定水位日期
        self.stable_water_date_edit = QDateTimeEdit()
        self.stable_water_date_edit.setDateTime(QDateTime.currentDateTime())
        self.stable_water_date_edit.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        
        # 钻孔直径
        self.diameter_edit = QDoubleSpinBox()
        self.diameter_edit.setMinimum(0)
        self.diameter_edit.setMaximum(500)
        self.diameter_edit.setDecimals(1)
        
        # 钻孔方法
        self.drilling_method_edit = QLineEdit()
        
        # 钻孔描述
        self.description_edit = QTextEdit()
        self.description_edit.setMinimumHeight(100)
        
        # 坐标布局
        coord_layout = QGridLayout()
        coord_layout.addWidget(QLabel("X坐标:"), 0, 0)
        # 添加从CAD图拾取坐标按钮
        pick_cad_coord_btn = QPushButton("从CAD图拾取")
        pick_cad_coord_btn.clicked.connect(lambda: self.pick_coordinates_from_cad(self.x_coord_edit, self.y_coord_edit))
        coord_layout.addWidget(pick_cad_coord_btn, 0, 1)
        coord_layout.addWidget(self.x_coord_edit, 0, 2)
        coord_layout.addWidget(QLabel("Y坐标:"), 0, 3)
        coord_layout.addWidget(self.y_coord_edit, 0, 4)
        # Z坐标字段已隐藏
        coord_layout.addWidget(QLabel("孔口高程:"), 0, 5)
        coord_layout.addWidget(self.elevation_edit, 0, 6)
        
        # 创建时间布局
        time_layout = QGridLayout()
        time_layout.addWidget(QLabel("开始日期:"), 0, 0)
        time_layout.addWidget(self.start_date_edit, 0, 1)
        time_layout.addWidget(QLabel("结束日期:"), 0, 2) 
        time_layout.addWidget(self.end_date_edit, 0, 3)
        
        # 创建地下水位布局
        water_level_layout = QGridLayout()
        water_level_layout.addWidget(QLabel("初见水位:"), 0, 0)
        water_level_layout.addWidget(self.initial_water_level_edit, 0, 1)
        water_level_layout.addWidget(QLabel("初见水位日期:"), 0, 3)
        water_level_layout.addWidget(self.initial_water_date_edit, 0, 4)
        water_level_layout.addWidget(QLabel("稳定水位:"), 0, 5)
        water_level_layout.addWidget(self.stable_water_level_edit, 0, 6)
        water_level_layout.addWidget(QLabel("稳定水位日期:"), 0, 7)
        water_level_layout.addWidget(self.stable_water_date_edit, 0, 8)
        
        # 创建钻孔参数布局
        param_layout = QGridLayout()
        param_layout.addWidget(QLabel("钻孔直径:"), 0, 0)
        param_layout.addWidget(self.diameter_edit, 0, 1)
        # 编录责任人（必填）
        required_label = QLabel("编录责任人:*")
        required_label.setStyleSheet("QLabel { color: red; }")
        param_layout.addWidget(required_label, 0, 2)
        param_layout.addWidget(self.responsible_edit, 0, 3)
        
        # 添加表单字段
        # 检查selected_project的类型并获取项目名称
        project_name = '未选择项目'
        if self.selected_project:
            if isinstance(self.selected_project, dict):
                # 字典类型
                if 'project_name' in self.selected_project:
                    project_name = self.selected_project['project_name']
                elif 'name' in self.selected_project:
                    project_name = self.selected_project['name']
            elif hasattr(self.selected_project, '__dict__'):
                # 对象类型
                if hasattr(self.selected_project, 'project_name'):
                    project_name = self.selected_project.project_name
                elif hasattr(self.selected_project, 'name'):
                    project_name = self.selected_project.name
        # 创建钻孔信息布局（所有主要信息在同一行）
        drill_info_layout = QGridLayout()
        drill_info_layout.addWidget(QLabel("所属项目:"), 0, 0)
        drill_info_layout.addWidget(QLabel(project_name), 0, 1)
        # 钻孔编号（必填）
        required_label = QLabel("钻孔编号:*")
        required_label.setStyleSheet("QLabel { color: red; }")
        drill_info_layout.addWidget(required_label, 1, 0)
        drill_info_layout.addWidget(self.drill_code_edit, 1, 1)
        # 钻孔深度（必填）
        required_label = QLabel("钻孔深度:*")
        required_label.setStyleSheet("QLabel { color: red; }")
        drill_info_layout.addWidget(required_label, 1, 2)
        drill_info_layout.addWidget(self.depth_edit, 1, 3)
        drill_info_layout.addWidget(QLabel("勘探点类型:"), 1, 4)
        drill_info_layout.addWidget(self.point_type_combo, 1, 5)
        drill_info_layout.addWidget(QLabel("钻孔方法:"), 1, 6)
        drill_info_layout.addWidget(self.drilling_method_edit, 1, 7)
        
        layout.addRow(drill_info_layout)
        layout.addRow(coord_layout)
        layout.addRow(time_layout)
        layout.addRow(water_level_layout)
        layout.addRow(param_layout)
        layout.addRow("钻孔描述:", self.description_edit)
        
        # 添加按钮
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        
        # 连接信号和槽
        button_box.accepted.connect(self.validate_and_accept_add_drill)
        button_box.rejected.connect(self.add_drill_dialog.reject)
        layout.addWidget(button_box)
        
        # 显示对话框
        if self.add_drill_dialog.exec_() == QDialog.Accepted:
            # 验证通过后处理数据
            # 获取项目ID
            project_id = None
            if self.selected_project:
                if hasattr(self.selected_project, 'id'):
                    project_id = int(self.selected_project.id)
                elif isinstance(self.selected_project, dict) and 'id' in self.selected_project:
                    project_id = int(self.selected_project['id'])
            
            # 如果未找到项目ID，显示错误
            if not project_id:
                QMessageBox.warning(self, "错误", "请先选择一个项目再添加钻孔")
                return
            
            # 提取所有字段值
            drill_code = self.drill_code_edit.text().strip()
            x_coordinate = self.x_coord_edit.value()
            y_coordinate = self.y_coord_edit.value()
            z_coordinate = self.z_coord_edit.value()
            elevation = self.elevation_edit.value()
            depth = self.depth_edit.value()
            point_type = self.point_type_combo.currentText()
            
            # 检查日期是否为空（默认日期为1900-01-01）
            if self.start_date_edit.dateTime() == QDateTime.fromString("1900-01-01 00:00:00", "yyyy-MM-dd HH:mm:ss"):
                start_date = ""
            else:
                start_date = self.start_date_edit.dateTime().toString("yyyy-MM-dd HH:mm:ss")
            
            if self.end_date_edit.dateTime() == QDateTime.fromString("1900-01-01 00:00:00", "yyyy-MM-dd HH:mm:ss"):
                end_date = ""
            else:
                end_date = self.end_date_edit.dateTime().toString("yyyy-MM-dd HH:mm:ss")
            
            responsible_person = self.responsible_edit.text().strip()
            soil_type = self.soil_type_edit.text().strip()
            
            initial_water_level = self.initial_water_level_edit.value()
            initial_water_date = self.initial_water_date_edit.dateTime().toString("yyyy-MM-dd HH:mm:ss")
            stable_water_level = self.stable_water_level_edit.value()
            stable_water_date = self.stable_water_date_edit.dateTime().toString("yyyy-MM-dd HH:mm:ss")
            diameter = self.diameter_edit.value()
            drilling_method = self.drilling_method_edit.text().strip()
            description = self.description_edit.toPlainText().strip()
            
            # 创建钻孔对象，设置数据库表中存在的所有属性
            drilling = DrillingPoint()
            drilling.project_id = project_id
            # 设置钻孔编号（兼容对象属性名drill_code和数据库字段名point_code）
            if hasattr(drilling, 'drill_code'):
                drilling.drill_code = drill_code
            if hasattr(drilling, 'point_code'):
                drilling.point_code = drill_code

            drilling.x_coordinate = x_coordinate
            drilling.y_coordinate = y_coordinate
            drilling.z_coordinate = z_coordinate
            drilling.elevation = elevation
            drilling.depth = depth
            drilling.point_type = point_type
            drilling.start_date = start_date
            drilling.end_date = end_date
            drilling.responsible_person = responsible_person
            drilling.soil_type = soil_type
            
            # 设置新字段的值
            drilling.initial_water_level = initial_water_level
            drilling.initial_water_date = initial_water_date
            drilling.stable_water_level = stable_water_level
            drilling.stable_water_date = stable_water_date
            drilling.diameter = diameter
            drilling.drilling_method = drilling_method
            drilling.description = description
            
            # 保存钻孔到数据库
            try:
                if self.business_manager and hasattr(self.business_manager, 'add_drilling_point'):
                    logger.info(f"添加钻孔到数据库: {drill_code}, project_id={project_id}")
                    result = self.business_manager.add_drilling_point(drilling)
                    if result:
                        QMessageBox.information(self, "成功", "钻孔添加成功")
                        # 重新加载钻孔列表
                        if hasattr(self, 'load_drill_data'):
                            self.load_drill_data()
                    else:
                        QMessageBox.warning(self, "失败", "钻孔添加失败")
                else:
                    QMessageBox.critical(self, "错误", "业务管理器未初始化或不支持添加钻孔功能")
            except Exception as e:
                logger.error(f"添加钻孔失败: {str(e)}")
                QMessageBox.critical(self, "错误", f"添加钻孔失败: {str(e)}")
    
    def validate_and_accept_add_drill(self):
        """
        验证添加钻孔表单并接受对话框
        """
        # 尝试获取项目ID
        project_id = None
        if self.selected_project:
            if hasattr(self.selected_project, 'id'):
                project_id = int(self.selected_project.id)
            elif isinstance(self.selected_project, dict) and 'id' in self.selected_project:
                project_id = int(self.selected_project['id'])
        
        # 如果未找到项目ID，显示错误
        if not project_id:
            QMessageBox.warning(self.add_drill_dialog, "错误", "请先选择一个项目再添加钻孔")
            return
        
        # 验证必填字段
        drill_code = self.drill_code_edit.text().strip()
        if not drill_code:
            QMessageBox.warning(self.add_drill_dialog, "警告", "请输入钻孔编号")
            self.drill_code_edit.setFocus()
            return
        
        responsible_person = self.responsible_edit.text().strip()
        if not responsible_person:
            QMessageBox.warning(self.add_drill_dialog, "警告", "请输入编录责任人")
            self.responsible_edit.setFocus()
            return
        
        depth = self.depth_edit.value()
        if depth <= 0:
            QMessageBox.warning(self.add_drill_dialog, "警告", "钻孔深度必须大于0")
            self.depth_edit.setFocus()
            return
        
        # 验证钻孔编号唯一性
        if self.business_manager:
            # 1. 通过业务层检查
            if hasattr(self.business_manager, 'drill_exists'):
                if self.business_manager.drill_exists(project_id, drill_code):
                    QMessageBox.warning(self.add_drill_dialog, "警告", f"钻孔编号 '{drill_code}' 已存在")
                    self.drill_code_edit.setFocus()
                    return
            
            # 2. 直接数据库查询检查
            try:
                if hasattr(self.business_manager, 'db_manager'):
                    results = self.business_manager.db_manager.execute_query(
                        "SELECT id FROM drilling_points WHERE point_code = ? AND project_id = ?",
                        (drill_code, project_id)
                    )
                    if results:
                        QMessageBox.warning(self.add_drill_dialog, "警告", f"钻孔编号 '{drill_code}' 已存在")
                        self.drill_code_edit.setFocus()
                        return
            except Exception as e:
                logger.error(f"检查钻孔编号唯一性失败: {str(e)}")
        
        # 验证通过，接受对话框
        self.add_drill_dialog.accept()

    def edit_drill(self):
        """
        编辑钻孔
        """
        if not self.selected_drill:
            QMessageBox.warning(self, "警告", "请先选择一个钻孔")
            return
        
        # 创建编辑对话框
        self.edit_drill_dialog = QDialog(self)
        self.edit_drill_dialog.setWindowTitle("编辑钻孔")
        self.edit_drill_dialog.setMinimumWidth(450)
        self.edit_drill_dialog.setStyleSheet("""
            QDialog {
                background-color: #f5f5f5;
            }
            QLabel {
                color: #333;
            }
            QDoubleSpinBox, QTextEdit, QLineEdit, QComboBox, QDateTimeEdit {
                border: 1px solid #ccc;
                border-radius: 4px;
                padding: 5px;
                background-color: white;
            }
            QDoubleSpinBox:hover, QTextEdit:hover, QLineEdit:hover, QComboBox:hover, QDateTimeEdit:hover {
                border-color: #2196F3;
            }
        """)
        
        # 创建主布局
        main_layout = QVBoxLayout(self.edit_drill_dialog)
        
        # 创建表单布局
        layout = QFormLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        # 创建输入控件
        # 钻孔编号（必填）
        self.drill_code_edit = QLineEdit()
        
        # 坐标输入
        self.x_coord_edit = QDoubleSpinBox()
        self.x_coord_edit.setMinimum(0)
        self.x_coord_edit.setMaximum(100000)
        self.x_coord_edit.setDecimals(3)
        
        self.y_coord_edit = QDoubleSpinBox()
        self.y_coord_edit.setMinimum(0)
        self.y_coord_edit.setMaximum(100000)
        self.y_coord_edit.setDecimals(3)
        
        self.z_coord_edit = QDoubleSpinBox()
        self.z_coord_edit.setMinimum(0)
        self.z_coord_edit.setMaximum(1000)
        self.z_coord_edit.setDecimals(3)
        
        # 孔口高程
        self.elevation_edit = QDoubleSpinBox()
        self.elevation_edit.setMinimum(-100)
        self.elevation_edit.setMaximum(1000)
        self.elevation_edit.setDecimals(3)
        
        # 钻孔深度（必填）
        self.depth_edit = QDoubleSpinBox()
        self.depth_edit.setMinimum(0)
        self.depth_edit.setMaximum(1000)
        self.depth_edit.setDecimals(2)
        
        # 勘探点类型
        self.point_type_combo = QComboBox()
        from src.drilling_point_types import DrillingPointType
        self.point_type_combo.addItems([pt.value for pt in DrillingPointType])
        
        # 开始日期
        self.start_date_edit = QDateTimeEdit()
        self.start_date_edit.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        
        # 结束日期
        self.end_date_edit = QDateTimeEdit()
        self.end_date_edit.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        
        # 编录责任人（必填）
        self.responsible_edit = QLineEdit()
        
        # 土质类型
        self.soil_type_edit = QLineEdit()
        
        # 初始水位
        self.initial_water_level_edit = QDoubleSpinBox()
        self.initial_water_level_edit.setMinimum(0)
        self.initial_water_level_edit.setMaximum(1000)
        self.initial_water_level_edit.setDecimals(2)
        
        # 初始水位日期
        self.initial_water_date_edit = QDateTimeEdit()
        self.initial_water_date_edit.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        
        # 稳定水位
        self.stable_water_level_edit = QDoubleSpinBox()
        self.stable_water_level_edit.setMinimum(0)
        self.stable_water_level_edit.setMaximum(1000)
        self.stable_water_level_edit.setDecimals(2)
        
        # 稳定水位日期
        self.stable_water_date_edit = QDateTimeEdit()
        self.stable_water_date_edit.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        
        # 钻孔直径
        self.diameter_edit = QDoubleSpinBox()
        self.diameter_edit.setMinimum(0)
        self.diameter_edit.setMaximum(500)
        self.diameter_edit.setDecimals(1)
        
        # 钻孔方法
        self.drilling_method_edit = QLineEdit()
        
        # 钻孔描述
        self.description_edit = QTextEdit()
        self.description_edit.setMinimumHeight(100)
        
        # 坐标布局
        coord_layout = QGridLayout()
        coord_layout.addWidget(QLabel("X坐标:"), 0, 0)
        # 添加从CAD图拾取坐标按钮
        pick_cad_coord_btn = QPushButton("从CAD图拾取")
        pick_cad_coord_btn.clicked.connect(lambda: self.pick_coordinates_from_cad(self.x_coord_edit, self.y_coord_edit))
        coord_layout.addWidget(pick_cad_coord_btn, 0, 1)
        coord_layout.addWidget(self.x_coord_edit, 0, 2)
        coord_layout.addWidget(QLabel("Y坐标:"), 0, 3)
        coord_layout.addWidget(self.y_coord_edit, 0, 4)
        # Z坐标字段已隐藏
        coord_layout.addWidget(QLabel("孔口高程:"), 0, 5)
        coord_layout.addWidget(self.elevation_edit, 0, 6)
        
        # 创建时间布局
        time_layout = QGridLayout()
        time_layout.addWidget(QLabel("开始日期:"), 0, 0)
        time_layout.addWidget(self.start_date_edit, 0, 1)
        time_layout.addWidget(QLabel("结束日期:"), 0, 2) 
        time_layout.addWidget(self.end_date_edit, 0, 3)
        
        # 创建地下水位布局
        water_level_layout = QGridLayout()
        water_level_layout.addWidget(QLabel("初见水位:"), 0, 0)
        water_level_layout.addWidget(self.initial_water_level_edit, 0, 1)
        water_level_layout.addWidget(QLabel("初见水位日期:"), 0, 3)
        water_level_layout.addWidget(self.initial_water_date_edit, 0, 4)
        water_level_layout.addWidget(QLabel("稳定水位:"), 0, 5)
        water_level_layout.addWidget(self.stable_water_level_edit, 0, 6)
        water_level_layout.addWidget(QLabel("稳定水位日期:"), 0, 7)
        water_level_layout.addWidget(self.stable_water_date_edit, 0, 8)
        
        # 创建钻孔参数布局
        param_layout = QGridLayout()
        param_layout.addWidget(QLabel("钻孔直径:"), 0, 0)
        param_layout.addWidget(self.diameter_edit, 0, 1)
        # 编录责任人（必填）
        required_label = QLabel("编录责任人:*")
        required_label.setStyleSheet("QLabel { color: red; }")
        param_layout.addWidget(required_label, 0, 2)
        param_layout.addWidget(self.responsible_edit, 0, 3)
        
        # 添加表单字段
        # 检查selected_project的类型并获取项目名称
        project_name = '未选择项目'
        if self.selected_project:
            if isinstance(self.selected_project, dict):
                # 字典类型
                if 'project_name' in self.selected_project:
                    project_name = self.selected_project['project_name']
                elif 'name' in self.selected_project:
                    project_name = self.selected_project['name']
            elif hasattr(self.selected_project, '__dict__'):
                # 对象类型
                if hasattr(self.selected_project, 'project_name'):
                    project_name = self.selected_project.project_name
                elif hasattr(self.selected_project, 'name'):
                    project_name = self.selected_project.name
        # 创建钻孔信息布局（所有主要信息在同一行）
        drill_info_layout = QGridLayout()
        drill_info_layout.addWidget(QLabel("所属项目:"), 0, 0)
        drill_info_layout.addWidget(QLabel(project_name), 0, 1)
        # 钻孔编号（必填）
        required_label = QLabel("钻孔编号:*")
        required_label.setStyleSheet("QLabel { color: red; }")
        drill_info_layout.addWidget(required_label, 1, 0)
        drill_info_layout.addWidget(self.drill_code_edit, 1, 1)
        # 钻孔深度（必填）
        required_label = QLabel("钻孔深度:*")
        required_label.setStyleSheet("QLabel { color: red; }")
        drill_info_layout.addWidget(required_label, 1, 2)
        drill_info_layout.addWidget(self.depth_edit, 1, 3)
        # 钻孔方法
        drill_info_layout.addWidget(QLabel("钻孔方法:"), 1, 4)
        drill_info_layout.addWidget(self.drilling_method_edit, 1, 5)
        
        # 添加表单字段
        layout.addRow(drill_info_layout)
        layout.addRow(coord_layout)
        layout.addRow(time_layout)
        layout.addRow(water_level_layout)
        layout.addRow(param_layout)
        layout.addRow("土质类型:", self.soil_type_edit)
        layout.addRow("钻孔描述:", self.description_edit)
        
        # 添加按钮
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        
        # 连接信号和槽
        button_box.accepted.connect(self.validate_and_accept_edit_drill)
        button_box.rejected.connect(self.edit_drill_dialog.reject)
        layout.addWidget(button_box)
        
        # 填充现有数据
        self._fill_edit_form_data()
        
        # 显示对话框
        if self.edit_drill_dialog.exec_() == QDialog.Accepted:
            # 验证通过后处理数据
            # 获取项目ID
            project_id = None
            if self.selected_project:
                if hasattr(self.selected_project, 'id'):
                    project_id = int(self.selected_project.id)
                elif isinstance(self.selected_project, dict) and 'id' in self.selected_project:
                    project_id = int(self.selected_project['id'])
            
            # 如果未找到项目ID，显示错误
            if not project_id:
                QMessageBox.warning(self, "错误", "请先选择一个项目再编辑钻孔")
                return
            
            # 提取所有字段值
            drill_code = self.drill_code_edit.text().strip()
            x_coordinate = self.x_coord_edit.value()
            y_coordinate = self.y_coord_edit.value()
            z_coordinate = self.z_coord_edit.value()
            elevation = self.elevation_edit.value()
            depth = self.depth_edit.value()
            point_type = self.point_type_combo.currentText()
            
            # 检查日期是否为空（默认日期为1900-01-01）
            if self.start_date_edit.dateTime() == QDateTime.fromString("1900-01-01 00:00:00", "yyyy-MM-dd HH:mm:ss"):
                start_date = ""
            else:
                start_date = self.start_date_edit.dateTime().toString("yyyy-MM-dd HH:mm:ss")
            
            if self.end_date_edit.dateTime() == QDateTime.fromString("1900-01-01 00:00:00", "yyyy-MM-dd HH:mm:ss"):
                end_date = ""
            else:
                end_date = self.end_date_edit.dateTime().toString("yyyy-MM-dd HH:mm:ss")
            
            responsible_person = self.responsible_edit.text().strip()
            soil_type = self.soil_type_edit.text().strip()
            
            initial_water_level = self.initial_water_level_edit.value()
            initial_water_date = self.initial_water_date_edit.dateTime().toString("yyyy-MM-dd HH:mm:ss")
            stable_water_level = self.stable_water_level_edit.value()
            stable_water_date = self.stable_water_date_edit.dateTime().toString("yyyy-MM-dd HH:mm:ss")
            diameter = self.diameter_edit.value()
            drilling_method = self.drilling_method_edit.text().strip()
            description = self.description_edit.toPlainText().strip()
            
            # 更新钻孔对象
            drilling = self.selected_drill
            drilling.project_id = project_id
            # 设置钻孔编号（兼容对象属性名drill_code和数据库字段名point_code）
            if hasattr(drilling, 'drill_code'):
                drilling.drill_code = drill_code
            if hasattr(drilling, 'point_code'):
                drilling.point_code = drill_code

            drilling.x_coordinate = x_coordinate
            drilling.y_coordinate = y_coordinate
            drilling.z_coordinate = z_coordinate
            drilling.elevation = elevation
            drilling.depth = depth
            drilling.point_type = point_type
            drilling.start_date = start_date
            drilling.end_date = end_date
            drilling.responsible_person = responsible_person
            drilling.soil_type = soil_type
            
            # 设置新字段的值
            drilling.initial_water_level = initial_water_level
            drilling.initial_water_date = initial_water_date
            drilling.stable_water_level = stable_water_level
            drilling.stable_water_date = stable_water_date
            drilling.diameter = diameter
            drilling.drilling_method = drilling_method
            drilling.description = description
            
            # 保存钻孔到数据库
            try:
                if self.business_manager and hasattr(self.business_manager, 'update_drilling_point'):
                    logger.info(f"更新钻孔到数据库: {drill_code}, project_id={project_id}")
                    result = self.business_manager.update_drilling_point(drilling)
                    if result:
                        QMessageBox.information(self, "成功", "钻孔更新成功")
                        # 重新加载钻孔列表
                        if hasattr(self, 'load_drill_data'):
                            self.load_drill_data()
                    else:
                        QMessageBox.warning(self, "失败", "钻孔更新失败")
                else:
                    QMessageBox.critical(self, "错误", "业务管理器未初始化或不支持更新钻孔功能")
            except Exception as e:
                logger.error(f"更新钻孔失败: {str(e)}")
                QMessageBox.critical(self, "错误", f"更新钻孔失败: {str(e)}")

    def _fill_edit_form_data(self):
        """
        填充编辑表单数据
        """
        if not self.selected_drill:
            return
        
        # 填充钻孔基本信息
        if hasattr(self.selected_drill, 'drill_code'):
            self.drill_code_edit.setText(self.selected_drill.drill_code)
        elif hasattr(self.selected_drill, 'point_code'):
            self.drill_code_edit.setText(self.selected_drill.point_code)
        
        # 填充坐标信息
        if hasattr(self.selected_drill, 'x_coordinate'):
            self.x_coord_edit.setValue(self.selected_drill.x_coordinate)
        if hasattr(self.selected_drill, 'y_coordinate'):
            self.y_coord_edit.setValue(self.selected_drill.y_coordinate)
        if hasattr(self.selected_drill, 'z_coordinate'):
            self.z_coord_edit.setValue(self.selected_drill.z_coordinate)
        if hasattr(self.selected_drill, 'elevation'):
            self.elevation_edit.setValue(self.selected_drill.elevation)
        if hasattr(self.selected_drill, 'depth'):
            self.depth_edit.setValue(self.selected_drill.depth)
        
        # 填充钻孔类型
        if hasattr(self.selected_drill, 'point_type'):
            point_type = self.selected_drill.point_type
            index = self.point_type_combo.findText(point_type)
            if index >= 0:
                self.point_type_combo.setCurrentIndex(index)
        
        # 填充日期信息
        if hasattr(self.selected_drill, 'start_date') and self.selected_drill.start_date:
            start_date = QDateTime.fromString(self.selected_drill.start_date, "yyyy-MM-dd HH:mm:ss")
            if start_date.isValid():
                self.start_date_edit.setDateTime(start_date)
        if hasattr(self.selected_drill, 'end_date') and self.selected_drill.end_date:
            end_date = QDateTime.fromString(self.selected_drill.end_date, "yyyy-MM-dd HH:mm:ss")
            if end_date.isValid():
                self.end_date_edit.setDateTime(end_date)
        
        # 填充责任人
        if hasattr(self.selected_drill, 'responsible_person'):
            self.responsible_edit.setText(self.selected_drill.responsible_person)
        
        # 填充土质类型
        if hasattr(self.selected_drill, 'soil_type'):
            self.soil_type_edit.setText(self.selected_drill.soil_type)
        
        # 填充水位信息
        if hasattr(self.selected_drill, 'initial_water_level'):
            self.initial_water_level_edit.setValue(self.selected_drill.initial_water_level)
        if hasattr(self.selected_drill, 'initial_water_date') and self.selected_drill.initial_water_date:
            initial_water_date = QDateTime.fromString(self.selected_drill.initial_water_date, "yyyy-MM-dd HH:mm:ss")
            if initial_water_date.isValid():
                self.initial_water_date_edit.setDateTime(initial_water_date)
        if hasattr(self.selected_drill, 'stable_water_level'):
            self.stable_water_level_edit.setValue(self.selected_drill.stable_water_level)
        if hasattr(self.selected_drill, 'stable_water_date') and self.selected_drill.stable_water_date:
            stable_water_date = QDateTime.fromString(self.selected_drill.stable_water_date, "yyyy-MM-dd HH:mm:ss")
            if stable_water_date.isValid():
                self.stable_water_date_edit.setDateTime(stable_water_date)
        
        # 填充钻孔参数
        if hasattr(self.selected_drill, 'diameter'):
            self.diameter_edit.setValue(self.selected_drill.diameter)
        if hasattr(self.selected_drill, 'drilling_method'):
            self.drilling_method_edit.setText(self.selected_drill.drilling_method)
        if hasattr(self.selected_drill, 'description'):
            self.description_edit.setPlainText(self.selected_drill.description)
    
    def validate_and_accept_edit_drill(self):
        """
        验证编辑钻孔表单并接受对话框
        """
        # 尝试获取项目ID
        project_id = None
        if self.selected_project:
            if hasattr(self.selected_project, 'id'):
                project_id = int(self.selected_project.id)
            elif isinstance(self.selected_project, dict) and 'id' in self.selected_project:
                project_id = int(self.selected_project['id'])
        
        # 如果未找到项目ID，显示错误
        if not project_id:
            QMessageBox.warning(self.edit_drill_dialog, "错误", "请先选择一个项目再编辑钻孔")
            return
        
        # 验证必填字段
        drill_code = self.drill_code_edit.text().strip()
        if not drill_code:
            QMessageBox.warning(self.edit_drill_dialog, "警告", "请输入钻孔编号")
            self.drill_code_edit.setFocus()
            return
        
        responsible_person = self.responsible_edit.text().strip()
        if not responsible_person:
            QMessageBox.warning(self.edit_drill_dialog, "警告", "请输入编录责任人")
            self.responsible_edit.setFocus()
            return
        
        depth = self.depth_edit.value()
        if depth <= 0:
            QMessageBox.warning(self.edit_drill_dialog, "警告", "钻孔深度必须大于0")
            self.depth_edit.setFocus()
            return
        
        # 验证钻孔编号唯一性（排除当前钻孔）
        if self.business_manager:
            # 1. 通过业务层检查
            if hasattr(self.business_manager, 'drill_exists'):
                if self.business_manager.drill_exists(project_id, drill_code, exclude_id=self.selected_drill.id):
                    QMessageBox.warning(self.edit_drill_dialog, "警告", f"钻孔编号 '{drill_code}' 已存在")
                    self.drill_code_edit.setFocus()
                    return
            
            # 2. 直接数据库查询检查
            try:
                if hasattr(self.business_manager, 'db_manager'):
                    results = self.business_manager.db_manager.execute_query(
                        "SELECT id FROM drilling_points WHERE point_code = ? AND project_id = ? AND id != ?",
                        (drill_code, project_id, self.selected_drill.id)
                    )
                    if results:
                        QMessageBox.warning(self.edit_drill_dialog, "警告", f"钻孔编号 '{drill_code}' 已存在")
                        self.drill_code_edit.setFocus()
                        return
            except Exception as e:
                logger.error(f"检查钻孔编号唯一性失败: {str(e)}")
        
        # 验证通过，接受对话框
        self.edit_drill_dialog.accept()

    def pick_coordinates_from_cad(self, x_edit, y_edit):
        """
        从CAD图拾取坐标
        """
        # 这里可以添加从CAD图拾取坐标的逻辑
        QMessageBox.information(self, "提示", "从CAD图拾取坐标功能待实现")

    def load_drill_data(self):
        """
        加载钻孔数据
        """
        # 这里可以添加加载钻孔数据的逻辑
        pass
