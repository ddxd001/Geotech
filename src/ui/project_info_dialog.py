#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
项目信息对话框模块
用于新建项目时输入项目基本信息
"""
import sys
import os
import logging

# 添加项目根目录到Python路径，确保能导入business模块
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLineEdit, QTextEdit,
    QDialogButtonBox, QLabel, QGroupBox, QGridLayout, QMessageBox, QComboBox, QDateEdit
)
from PyQt5.QtCore import Qt, QDate

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('project_info_dialog')


class ProjectInfoDialog(QDialog):
    """
    项目信息对话框类
    """
    
    def __init__(self, parent=None):
        """
        初始化对话框
        
        Args:
            parent: 父窗口
        """
        super().__init__(parent)
        
        # 设置对话框属性
        self.setWindowTitle("新建项目")
        self.setMinimumSize(500, 400)
        self.setModal(True)
        
        # 初始化UI
        self.init_ui()
        
        # 初始化数据
        self.project_info = {}
    
    def init_ui(self):
        """
        初始化UI
        """
        # 创建主布局
        main_layout = QVBoxLayout(self)
        
        # 创建项目基本信息组
        info_group = QGroupBox("项目基本信息")
        info_layout = QFormLayout()
        
        # 项目编号（必填，同时作为code）
        self.code_edit = QLineEdit()
        self.code_edit.setPlaceholderText("请输入项目编号")
        info_layout.addRow("项目编号*:", self.code_edit)
        
        # 项目名称
        self.project_name_edit = QLineEdit()
        self.project_name_edit.setPlaceholderText("请输入项目名称")
        info_layout.addRow("项目名称*:", self.project_name_edit)
        
        # 项目经理
        self.manager_edit = QLineEdit()
        self.manager_edit.setPlaceholderText("请输入项目经理")
        info_layout.addRow("项目经理*:", self.manager_edit)
        
        # 建设单位（必填）
        self.construction_unit_edit = QLineEdit()
        self.construction_unit_edit.setPlaceholderText("请输入建设单位")
        info_layout.addRow("建设单位*:", self.construction_unit_edit)
        
        # 项目地点
        self.location_edit = QLineEdit()
        self.location_edit.setPlaceholderText("请输入项目地点")
        info_layout.addRow("项目地点:", self.location_edit)
        
        # 委托单位
        self.client_edit = QLineEdit()
        self.client_edit.setPlaceholderText("请输入委托单位")
        info_layout.addRow("委托单位:", self.client_edit)
        
        # 勘察单位
        self.survey_unit_edit = QLineEdit()
        self.survey_unit_edit.setPlaceholderText("请输入勘察单位")
        info_layout.addRow("勘察单位:", self.survey_unit_edit)
        
        # 勘察阶段（必填）
        self.survey_stage_combo = QComboBox()
        self.survey_stage_combo.addItems(["", "初勘", "详勘", "施工勘察"])
        self.survey_stage_combo.setMinimumWidth(150)
        info_layout.addRow("勘察阶段*:", self.survey_stage_combo)
        
        # 坐标系（必填）
        self.coordinate_system_combo = QComboBox()
        self.coordinate_system_combo.addItems(["", "北京54", "西安80", "2000国家大地坐标系"])
        self.coordinate_system_combo.setMinimumWidth(150)
        info_layout.addRow("坐标系*:", self.coordinate_system_combo)
        
        # 高程系统（必填）
        self.elevation_system_edit = QLineEdit()
        self.elevation_system_edit.setPlaceholderText("请输入高程系统，如：1985国家高程基准")
        info_layout.addRow("高程系统*:", self.elevation_system_edit)
        
        # 开始日期
        self.start_date_edit = QDateEdit()
        self.start_date_edit.setCalendarPopup(True)
        self.start_date_edit.setDate(QDate.currentDate())
        info_layout.addRow("开始日期:", self.start_date_edit)
        
        # 结束日期
        self.end_date_edit = QDateEdit()
        self.end_date_edit.setCalendarPopup(True)
        info_layout.addRow("结束日期:", self.end_date_edit)
        
        info_group.setLayout(info_layout)
        main_layout.addWidget(info_group)
        
        # 创建项目描述组
        desc_group = QGroupBox("项目描述")
        desc_layout = QVBoxLayout()
        
        self.description_edit = QTextEdit()
        self.description_edit.setPlaceholderText("请输入项目描述信息...")
        self.description_edit.setMaximumHeight(100)
        desc_layout.addWidget(self.description_edit)
        
        desc_group.setLayout(desc_layout)
        main_layout.addWidget(desc_group)
        
        # 创建按钮组
        button_layout = QHBoxLayout()
        
        self.button_box = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        
        button_layout.addStretch()
        button_layout.addWidget(self.button_box)
        
        main_layout.addLayout(button_layout)
        
        # 设置布局
        self.setLayout(main_layout)
        
        # 连接信号
        self.connect_signals()
    
    def connect_signals(self):
        """连接信号槽"""
        # 监听输入变化，动态更新确定按钮状态
        self.code_edit.textChanged.connect(self.validate_input)
        self.project_name_edit.textChanged.connect(self.validate_input)
        self.manager_edit.textChanged.connect(self.validate_input)
        self.construction_unit_edit.textChanged.connect(self.validate_input)
        self.survey_stage_combo.currentIndexChanged.connect(self.validate_input)
        self.coordinate_system_combo.currentIndexChanged.connect(self.validate_input)
        self.elevation_system_edit.textChanged.connect(self.validate_input)
    
    def validate_input(self):
        """验证输入
        
        Returns:
            bool: 输入是否有效
        """
        code = self.code_edit.text().strip()
        project_name = self.project_name_edit.text().strip()
        
        # 只验证真正必需的字段：项目编号和项目名称
        is_valid = bool(code and project_name)
        
        # 其他字段为可选，使用默认值
        
        # 更新确定按钮状态
        self.button_box.button(QDialogButtonBox.Ok).setEnabled(is_valid)
        
        return is_valid
    
    def get_project_info(self):
        """获取项目信息
        
        Returns:
            dict: 项目信息字典
        """
        code = self.code_edit.text().strip()
        return {
            'name': self.project_name_edit.text().strip(),
            'code': code,
            'location': self.location_edit.text().strip(),
            'client': self.client_edit.text().strip(),
            'survey_unit': self.survey_unit_edit.text().strip(),
            'description': self.description_edit.toPlainText().strip(),
            'manager': self.manager_edit.text().strip(),
            'responsible_person': self.manager_edit.text().strip(),  # 项目经理映射到责任人
            'construction_unit': self.construction_unit_edit.text().strip(),
            'survey_stage': self.survey_stage_combo.currentText().strip(),
            'coordinate_system': self.coordinate_system_combo.currentText().strip(),
            'elevation_system': self.elevation_system_edit.text().strip(),
            'start_date': self.start_date_edit.date().toString("yyyy-MM-dd"),
            'end_date': self.end_date_edit.date().toString("yyyy-MM-dd"),
            'created_by': 'system'
        }
    
    def accept(self):
        """接受对话框，增强数据库连接检查和自动重连机制，确保即使连接失败也能收集项目信息"""
        if not self.validate_input():
            # 显示输入错误信息
            QMessageBox.warning(self, "输入错误", "请填写必填字段（项目编号、项目名称和项目经理）")
            return
        
        # 获取项目信息
        self.project_info = self.get_project_info()
        
        # 数据库连接状态标志
        db_connected = False
        
        # 尝试数据库连接检查，但不会阻止对话框继续
        try:
            # 尝试导入业务管理器
            business_manager = None
            try:
                # 尝试多种导入路径，优先使用最可能成功的路径
                import_paths = [
                    ('src.business.business_manager', None),  # 优先尝试这个路径
                    ('business.business_manager', None),
                    (None, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'src', 'business', 'business_manager.py')),
                    (None, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'business', 'business_manager.py'))
                ]
                
                BusinessManager = None
                for import_path, file_path in import_paths:
                    try:
                        if import_path:
                            # 尝试模块导入
                            module = __import__(import_path, fromlist=['BusinessManager'])
                            BusinessManager = module.BusinessManager
                            logger.info(f"成功从{import_path}导入BusinessManager")
                            break
                        elif file_path and os.path.exists(file_path):
                            # 尝试文件导入
                            import importlib.util
                            spec = importlib.util.spec_from_file_location('business_manager', file_path)
                            business_module = importlib.util.module_from_spec(spec)
                            sys.modules['business_manager'] = business_module
                            spec.loader.exec_module(business_module)
                            BusinessManager = business_module.BusinessManager
                            logger.info(f"成功从文件{file_path}导入BusinessManager")
                            break
                    except Exception as import_e:
                        logger.warning(f"从{import_path or file_path}导入失败: {str(import_e)}")
                
                if BusinessManager:
                    # 初始化业务管理器
                    business_manager = BusinessManager()
                    logger.info("成功初始化BusinessManager实例")
                else:
                    logger.warning("无法导入BusinessManager类")
            except Exception as import_exception:
                logger.error(f"导入业务管理器时发生异常: {str(import_exception)}")
            
            # 如果业务管理器初始化成功，尝试数据库连接检查
            if business_manager:
                try:
                    # 尝试获取数据库连接信息
                    if hasattr(business_manager, 'get_database_info'):
                        db_info = business_manager.get_database_info()
                        db_connected = db_info.get('connected', False)
                        logger.info(f"数据库连接状态: {db_connected}")
                    else:
                        # 尝试直接检查连接状态
                        if hasattr(business_manager, 'is_connected'):
                            db_connected = business_manager.is_connected() if callable(business_manager.is_connected) else business_manager.is_connected
                        elif hasattr(business_manager, 'db_manager') and hasattr(business_manager.db_manager, 'is_connected'):
                            db_connected = business_manager.db_manager.is_connected() if callable(business_manager.db_manager.is_connected) else business_manager.db_manager.is_connected
                    
                    # 如果连接断开，尝试重新连接
                    if not db_connected and hasattr(business_manager, 'connect'):
                        logger.warning("数据库连接断开，尝试重新连接...")
                        
                        # 显示连接状态消息
                        msg_box = QMessageBox(self)
                        msg_box.setWindowTitle("连接状态")
                        msg_box.setText("数据库连接已断开，正在尝试重新连接...")
                        msg_box.setStandardButtons(QMessageBox.NoButton)
                        msg_box.show()
                        
                        # 尝试重新连接
                        try:
                            db_connected = business_manager.connect()
                            logger.info(f"重新连接结果: {db_connected}")
                        except Exception as connect_error:
                            logger.error(f"重新连接失败: {str(connect_error)}")
                            db_connected = False
                        
                        msg_box.close()
                        
                        # 连接失败时显示警告，但不阻止继续
                        if not db_connected:
                            QMessageBox.warning(self, "连接警告", "数据库连接暂时不可用，但您仍可以继续输入项目信息")
                except Exception as db_check_error:
                    logger.error(f"数据库连接检查异常: {str(db_check_error)}")
                    # 继续执行，不因检查失败而中断
            
            # 如果数据库连接成功，尝试创建项目
            if db_connected:
                try:
                    logger.info(f"尝试创建项目: {self.project_info}")
                    
                    # 尝试调用create_new_project方法
                    if hasattr(business_manager, 'create_new_project'):
                        project_id = business_manager.create_new_project(self.project_info)
                    else:
                        # 尝试调用create_project方法
                        project_id = business_manager.project_manager.create_project(self.project_info)
                    
                    if project_id:
                        logger.info(f"项目创建成功，ID: {project_id}")
                        QMessageBox.information(self, "成功", f"项目创建成功！项目ID: {project_id}")
                        
                        # 将新创建的项目设置为当前项目
                        if hasattr(business_manager, 'set_current_project'):
                            business_manager.set_current_project(project_id)
                            logger.info(f"新项目已设置为当前项目: ID={project_id}")
                    else:
                        logger.error("项目创建失败")
                        QMessageBox.warning(self, "警告", "项目创建失败，数据可能未保存到数据库")
                except Exception as create_error:
                    logger.error(f"项目创建异常: {str(create_error)}")
                    QMessageBox.warning(self, "警告", f"项目创建过程中发生错误: {str(create_error)}")
            
            logger.info(f"项目信息处理完成，数据库状态: {'已连接' if db_connected else '未连接'}")
            
        except Exception as e:
            logger.error(f"业务管理器处理异常: {str(e)}")
            QMessageBox.warning(self, "警告", f"处理项目信息时发生错误: {str(e)}")
            # 继续执行，不因异常而中断
        
        # 无论数据库连接状态如何，都接受对话框
        # 这确保了项目信息可以被收集，即使数据库连接暂时不可用
        try:
            super().accept()
        except Exception as accept_error:
            logger.error(f"接受对话框失败: {str(accept_error)}")
            QMessageBox.warning(self, "警告", "项目信息已收集，但对话框关闭过程中发生错误")
    
    def exec_(self):
        """执行对话框
        
        Returns:
            int: 对话框结果
        """
        try:
            # 初始验证
            self.validate_input()
            
            # 显示对话框并获取结果
            result = super().exec_()
            
            return result
        finally:
            # 在对话框关闭后重置输入，而不是在开始时
            self.code_edit.clear()
            self.project_name_edit.clear()
            self.manager_edit.clear()
            self.construction_unit_edit.clear()
            self.location_edit.clear()
            self.client_edit.clear()
            self.survey_unit_edit.clear()
            self.survey_stage_combo.setCurrentIndex(0)  # 重置为空白选项
            self.coordinate_system_combo.setCurrentIndex(0)  # 重置为空白选项
            self.elevation_system_edit.clear()
            self.start_date_edit.setDate(QDate.currentDate())  # 重置为当前日期
            self.end_date_edit.setDate(QDate())  # 重置为空日期
            self.description_edit.clear()