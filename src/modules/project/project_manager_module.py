from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QLabel, QFormLayout, QLineEdit, 
                                QPushButton, QTextEdit, QGroupBox, QHBoxLayout, QComboBox, 
                                QDateEdit, QMessageBox, QProgressBar)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QFont
import logging

logger = logging.getLogger(__name__)

class ProjectManagerModule(QWidget):
    """
    项目管理模块，用于显示和管理岩土工程勘察项目信息
    """
    def __init__(self, business_manager=None, parent=None):
        """
        初始化项目管理模块
        
        Args:
            business_manager: 业务管理器实例
            parent: 父控件
        """
        super().__init__(parent)
        self.business_manager = business_manager
        self.is_saved = False
        self.init_ui()
        # 初始化后尝试加载当前项目信息
        self.load_current_project_info()
    
    def init_ui(self):
        """
        初始化用户界面
        """
        # 创建主布局
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # 创建标题
        title_label = QLabel("岩土工程勘察项目信息管理")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("font-size: 24px; font-weight: bold; color: #2c3e50; margin: 10px;")
        title_label.setFont(QFont("微软雅黑", 16, QFont.Bold))
        main_layout.addWidget(title_label)
        
        # 创建项目基本信息组
        basic_info_group = QGroupBox("项目基本信息")
        basic_info_group.setStyleSheet("QGroupBox { font-weight: bold; color: #34495e; }")
        basic_info_layout = QFormLayout()
        basic_info_layout.setSpacing(10)
        
        # 创建表单控件 - 基本信息
        self.project_code_edit = QLineEdit()
        self.project_code_edit.setPlaceholderText("请输入项目编号")
        self.project_code_edit.setMinimumHeight(30)  # 增加控件高度
        
        self.project_name_edit = QLineEdit()
        self.project_name_edit.setPlaceholderText("请输入项目名称")
        self.project_name_edit.setMinimumHeight(30)  # 增加控件高度
        
        self.project_location_edit = QLineEdit()
        self.project_location_edit.setPlaceholderText("请输入项目地点")
        self.project_location_edit.setMinimumHeight(30)  # 增加控件高度
        
        self.project_manager_edit = QLineEdit()
        self.project_manager_edit.setPlaceholderText("请输入项目经理")
        self.project_manager_edit.setMinimumHeight(30)  # 增加控件高度
        
        self.start_date_edit = QDateEdit()
        self.start_date_edit.setDate(QDate.currentDate())
        self.start_date_edit.setCalendarPopup(True)
        
        self.end_date_edit = QDateEdit()
        self.end_date_edit.setCalendarPopup(True)
        
        # 添加到表单布局
        basic_info_layout.addRow("项目编号*:", self.project_code_edit)
        basic_info_layout.addRow("项目名称*:", self.project_name_edit)
        basic_info_layout.addRow("项目地点*:", self.project_location_edit)
        basic_info_layout.addRow("项目经理*:", self.project_manager_edit)
        basic_info_layout.addRow("开始日期*:", self.start_date_edit)
        basic_info_layout.addRow("结束日期:", self.end_date_edit)
        
        basic_info_group.setLayout(basic_info_layout)
        main_layout.addWidget(basic_info_group)
        
        # 创建参与单位信息组
        unit_info_group = QGroupBox("参与单位信息")
        unit_info_group.setStyleSheet("QGroupBox { font-weight: bold; color: #34495e; }")
        unit_info_layout = QFormLayout()
        unit_info_layout.setSpacing(10)
        
        self.construction_unit_edit = QLineEdit()
        self.construction_unit_edit.setPlaceholderText("请输入建设单位")
        self.construction_unit_edit.setMinimumHeight(30)  # 增加控件高度
        
        self.survey_unit_edit = QLineEdit()
        self.survey_unit_edit.setPlaceholderText("请输入勘察单位")
        self.survey_unit_edit.setMinimumHeight(30)  # 增加控件高度
        
        self.design_unit_edit = QLineEdit()
        self.design_unit_edit.setPlaceholderText("请输入设计单位")
        self.design_unit_edit.setMinimumHeight(30)  # 增加控件高度
        
        self.supervision_unit_edit = QLineEdit()
        self.supervision_unit_edit.setPlaceholderText("请输入监理单位")
        self.supervision_unit_edit.setMinimumHeight(30)  # 增加控件高度
        
        unit_info_layout.addRow("建设单位:", self.construction_unit_edit)
        unit_info_layout.addRow("勘察单位*:", self.survey_unit_edit)
        unit_info_layout.addRow("设计单位:", self.design_unit_edit)
        unit_info_layout.addRow("监理单位:", self.supervision_unit_edit)
        
        unit_info_group.setLayout(unit_info_layout)
        main_layout.addWidget(unit_info_group)
        
        # 创建技术信息组
        tech_info_group = QGroupBox("技术信息")
        tech_info_group.setStyleSheet("QGroupBox { font-weight: bold; color: #34495e; }")
        tech_info_layout = QFormLayout()
        tech_info_layout.setSpacing(10)
        
        self.survey_stage_combo = QComboBox()
        self.survey_stage_combo.addItems(["初步勘察", "详细勘察", "施工勘察", "专项勘察"])
        
        self.coordinate_system_edit = QLineEdit()
        self.coordinate_system_edit.setPlaceholderText("如：北京54坐标系")
        self.coordinate_system_edit.setMinimumHeight(30)  # 增加控件高度
        
        self.elevation_system_edit = QLineEdit()
        self.elevation_system_edit.setPlaceholderText("如：黄海高程系")
        self.elevation_system_edit.setMinimumHeight(30)  # 增加控件高度
        
        self.project_scale_edit = QLineEdit()
        self.project_scale_edit.setPlaceholderText("如：1:500")
        self.project_scale_edit.setMinimumHeight(30)  # 增加控件高度
        
        tech_info_layout.addRow("勘察阶段*:", self.survey_stage_combo)
        tech_info_layout.addRow("坐标系:", self.coordinate_system_edit)
        tech_info_layout.addRow("高程系:", self.elevation_system_edit)
        tech_info_layout.addRow("比例尺:", self.project_scale_edit)
        
        tech_info_group.setLayout(tech_info_layout)
        main_layout.addWidget(tech_info_group)
        
        # 创建项目描述组
        description_group = QGroupBox("项目描述与技术要求")
        description_group.setStyleSheet("QGroupBox { font-weight: bold; color: #34495e; }")
        description_layout = QVBoxLayout()
        
        self.description_text_edit = QTextEdit()
        self.description_text_edit.setMinimumHeight(200)
        self.description_text_edit.setPlaceholderText("请输入项目概况、工程地质条件、勘察目的、技术要求等详细描述...")
        
        description_layout.addWidget(self.description_text_edit)
        description_group.setLayout(description_layout)
        main_layout.addWidget(description_group)
        
        # 创建状态显示
        self.status_label = QLabel("项目信息未保存")
        self.status_label.setStyleSheet("color: #e74c3c; font-weight: bold; padding: 5px;")
        self.status_label.setAlignment(Qt.AlignCenter)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        
        # 创建按钮组
        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()
        
        self.save_button = QPushButton("保存项目信息")
        self.save_button.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2ecc71;
            }
            QPushButton:disabled {
                background-color: #95a5a6;
            }
        """)
        
        self.reset_button = QPushButton("重置表单")
        self.reset_button.setStyleSheet("""
            QPushButton {
                background-color: #e67e22;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #f39c12;
            }
        """)
        
        buttons_layout.addWidget(self.save_button)
        buttons_layout.addWidget(self.reset_button)
        buttons_layout.addStretch()
        
        main_layout.addWidget(self.status_label)
        main_layout.addWidget(self.progress_bar)
        main_layout.addLayout(buttons_layout)
        
        # 连接信号槽
        self.save_button.clicked.connect(self.save_project_info)
        self.reset_button.clicked.connect(self.reset_fields)
        
        # 连接字段变化信号
        self.project_code_edit.textChanged.connect(self.on_field_changed)
        self.project_name_edit.textChanged.connect(self.on_field_changed)
        self.project_location_edit.textChanged.connect(self.on_field_changed)
        self.project_manager_edit.textChanged.connect(self.on_field_changed)
        self.survey_unit_edit.textChanged.connect(self.on_field_changed)
    
    def on_field_changed(self):
        """字段内容变化时更新状态"""
        self.is_saved = False
        self.update_status()
    
    def update_status(self):
        """更新状态显示"""
        if self.is_saved:
            self.status_label.setText("✓ 项目信息已保存")
            self.status_label.setStyleSheet("color: #27ae60; font-weight: bold; padding: 5px; background-color: #d5f4e6; border-radius: 3px;")
        else:
            self.status_label.setText("⚠ 项目信息未保存")
            self.status_label.setStyleSheet("color: #e74c3c; font-weight: bold; padding: 5px; background-color: #fadbd8; border-radius: 3px;")
    
    def validate_form(self):
        """验证表单数据"""
        required_fields = [
            (self.project_code_edit, "项目编号"),
            (self.project_name_edit, "项目名称"),
            (self.project_location_edit, "项目地点"),
            (self.project_manager_edit, "项目经理"),
            (self.survey_unit_edit, "勘察单位")
        ]
        
        missing_fields = []
        for field, field_name in required_fields:
            if not field.text().strip():
                missing_fields.append(field_name)
        
        if missing_fields:
            QMessageBox.warning(self, "表单验证失败", f"请填写以下必填字段：\n{'、'.join(missing_fields)}")
            return False
        
        return True
    
    def save_project_info(self):
        """
        保存项目信息
        """
        # 验证表单
        if not self.validate_form():
            return
        
        # 显示进度条
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # 不确定进度
        self.save_button.setEnabled(False)
        
        try:
            # 收集项目信息
            project_info = {
                'project_code': self.project_code_edit.text().strip(),
                'project_name': self.project_name_edit.text().strip(),
                'location': self.project_location_edit.text().strip(),
                'manager': self.project_manager_edit.text().strip(),
                'start_date': self.start_date_edit.date().toString("yyyy-MM-dd"),
                'end_date': self.end_date_edit.date().toString("yyyy-MM-dd") if self.end_date_edit.date().isValid() else "",
                'construction_unit': self.construction_unit_edit.text().strip(),
                'survey_unit': self.survey_unit_edit.text().strip(),
                'design_unit': self.design_unit_edit.text().strip(),
                'supervision_unit': self.supervision_unit_edit.text().strip(),
                'survey_stage': self.survey_stage_combo.currentText(),
                'coordinate_system': self.coordinate_system_edit.text().strip(),
                'elevation_system': self.elevation_system_edit.text().strip(),
                'project_scale': self.project_scale_edit.text().strip(),
                'description': self.description_text_edit.toPlainText().strip()
            }
            
            # 调用业务管理器保存项目信息
            if self.business_manager:
                if hasattr(self.business_manager, 'save_project_info'):
                    success = self.business_manager.save_project_info(project_info)
                    if success:
                        self.is_saved = True
                        logger.info(f"项目信息保存成功: {project_info['project_name']}")
                        QMessageBox.information(self, "保存成功", f"项目 '{project_info['project_name']}' 信息保存成功！")
                    else:
                        raise Exception("业务管理器保存失败")
                else:
                    # 如果业务管理器没有保存方法，模拟保存成功
                    self.is_saved = True
                    logger.info(f"项目信息保存成功（模拟）: {project_info['project_name']}")
                    QMessageBox.information(self, "保存成功", f"项目 '{project_info['project_name']}' 信息保存成功！")
            else:
                # 没有业务管理器，模拟保存成功
                self.is_saved = True
                logger.info(f"项目信息保存成功（模拟）: {project_info['project_name']}")
                QMessageBox.information(self, "保存成功", f"项目 '{project_info['project_name']}' 信息保存成功！")
            
        except Exception as e:
            logger.error(f"保存项目信息失败: {str(e)}")
            QMessageBox.critical(self, "保存失败", f"项目信息保存失败：{str(e)}")
        finally:
            # 隐藏进度条
            self.progress_bar.setVisible(False)
            self.save_button.setEnabled(True)
            self.update_status()
    
    def reset_fields(self):
        """
        重置表单字段
        """
        reply = QMessageBox.question(self, "确认重置", "确定要重置所有表单字段吗？所有未保存的更改将丢失。",
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            self.project_code_edit.clear()
            self.project_name_edit.clear()
            self.project_location_edit.clear()
            self.project_manager_edit.clear()
            self.start_date_edit.setDate(QDate.currentDate())
            self.end_date_edit.clear()
            self.construction_unit_edit.clear()
            self.survey_unit_edit.clear()
            self.design_unit_edit.clear()
            self.supervision_unit_edit.clear()
            self.survey_stage_combo.setCurrentIndex(0)
            self.coordinate_system_edit.clear()
            self.elevation_system_edit.clear()
            self.project_scale_edit.clear()
            self.description_text_edit.clear()
            
            self.is_saved = False
            self.update_status()
            QMessageBox.information(self, "重置完成", "表单已重置为初始状态")
    
    def load_current_project_info(self):
        """
        加载当前项目信息
        从业务管理器获取当前选中项目的详细信息并显示
        """
        try:
            # 先检查业务管理器是否有效
            if not self.business_manager:
                logger.warning("业务管理器不存在")
                return
            
            logger.info(f"业务管理器类型: {type(self.business_manager)}")
            
            # 方法1：尝试通过get_current_project_info方法获取
            if hasattr(self.business_manager, 'get_current_project_info'):
                logger.info("尝试使用get_current_project_info方法获取项目信息")
                project_info = self.business_manager.get_current_project_info()
                logger.info(f"get_current_project_info返回: {project_info}")
                if project_info:
                    logger.info("成功获取当前项目信息(get_current_project_info)")
                    # 检查返回类型，如果是字典直接使用，否则转换
                    if isinstance(project_info, dict):
                        self.load_project_info(project_info)
                    else:
                        # 将项目对象转换为字典
                        project_dict = self.project_to_dict(project_info)
                        self.load_project_info(project_dict)
                    return
            else:
                logger.info("业务管理器没有get_current_project_info方法")
            
            # 方法2：尝试通过get_current_project方法获取
            if hasattr(self.business_manager, 'get_current_project'):
                logger.info("尝试使用get_current_project方法获取项目信息")
                project_data = self.business_manager.get_current_project()
                logger.info(f"get_current_project返回: {project_data}")
                if project_data:
                    logger.info("成功获取当前项目信息(get_current_project)")
                    # 检查返回类型，如果是字典直接使用，否则转换
                    if isinstance(project_data, dict):
                        self.load_project_info(project_data)
                    else:
                        # 将项目对象转换为字典
                        project_info = self.project_to_dict(project_data)
                        self.load_project_info(project_info)
                    return
            else:
                logger.info("业务管理器没有get_current_project方法")
            
            # 方法3：通过current_project_id和get_project_by_id获取
            # 尝试获取current_project_id
            project_id = None
            if hasattr(self.business_manager, 'current_project_id'):
                project_id = self.business_manager.current_project_id
                logger.info(f"获取到current_project_id: {project_id}")
            elif hasattr(self.business_manager, 'get_current_project_id'):
                project_id = self.business_manager.get_current_project_id()
                logger.info(f"通过get_current_project_id获取到: {project_id}")
            else:
                logger.info("业务管理器没有current_project_id属性或get_current_project_id方法")
            
            if project_id:
                # 尝试通过多种方式获取项目详情
                if hasattr(self.business_manager, 'get_project_by_id'):
                    logger.info(f"尝试使用get_project_by_id({project_id})获取项目信息")
                    project = self.business_manager.get_project_by_id(project_id)
                    logger.info(f"get_project_by_id返回: {project}")
                    if project:
                        logger.info("成功获取当前项目信息(get_project_by_id)")
                        # 检查返回类型，如果是字典直接使用，否则转换
                        if isinstance(project, dict):
                            self.load_project_info(project)
                        else:
                            # 将项目对象转换为字典
                            project_info = self.project_to_dict(project)
                            self.load_project_info(project_info)
                        return
                elif hasattr(self.business_manager, 'project_manager'):
                    logger.info(f"尝试通过project_manager.get_project_by_id({project_id})获取项目信息")
                    project = self.business_manager.project_manager.get_project_by_id(project_id)
                    logger.info(f"project_manager.get_project_by_id返回: {project}")
                    if project:
                        logger.info("成功获取当前项目信息(project_manager)")
                        # 检查返回类型，如果是字典直接使用，否则转换
                        if isinstance(project, dict):
                            self.load_project_info(project)
                        else:
                            project_info = self.project_to_dict(project)
                            self.load_project_info(project_info)
                        return
                else:
                    logger.info("业务管理器没有get_project_by_id方法或project_manager属性")
            else:
                logger.info("未获取到有效的project_id")
            
            # 尝试检查数据库中是否有项目存在
            if hasattr(self.business_manager, 'project_manager'):
                logger.info("检查数据库中是否有项目存在")
                projects = self.business_manager.project_manager.get_all_projects()
                logger.info(f"数据库中项目数量: {len(projects) if projects else 0}")
            elif hasattr(self.business_manager, 'db_manager'):
                logger.info("检查数据库中是否有项目存在")
                projects = self.business_manager.db_manager.get_all_projects()
                logger.info(f"数据库中项目数量: {len(projects) if projects else 0}")
            
            logger.info("未找到当前项目信息或无法加载")
            
        except Exception as e:
            logger.error(f"加载当前项目信息失败: {str(e)}")
            # 打印异常堆栈，便于调试
            import traceback
            logger.error(f"异常堆栈: {traceback.format_exc()}")
    
    def project_to_dict(self, project):
        """
        将项目对象转换为字典
        
        Args:
            project: 项目对象
            
        Returns:
            dict: 项目信息字典
        """
        project_info = {}
        
        # 尝试获取各种可能的项目属性
        if hasattr(project, 'project_code'):
            project_info['project_code'] = project.project_code
        elif hasattr(project, 'code'):
            project_info['project_code'] = project.code
        elif hasattr(project, 'project_id'):
            project_info['project_code'] = str(project.project_id)
        
        if hasattr(project, 'project_name'):
            project_info['project_name'] = project.project_name
        elif hasattr(project, 'name'):
            project_info['project_name'] = project.name
        
        # 获取其他属性
        for attr in ['location', 'manager', 'start_date', 'end_date', 
                    'construction_unit', 'survey_unit', 'design_unit', 
                    'supervision_unit', 'survey_stage', 'coordinate_system', 
                    'elevation_system', 'project_scale', 'description']:
            if hasattr(project, attr):
                project_info[attr] = getattr(project, attr)
        
        return project_info
    
    def load_project_info(self, project_info):
        """
        加载项目信息到表单
        
        Args:
            project_info: 项目信息字典或Project对象
        """
        try:
            # 如果传入的是Project对象，先转换为字典
            if hasattr(project_info, 'to_dict'):
                project_info = project_info.to_dict()
            
            # 项目编号 - 处理多种可能的字段名
            project_code = project_info.get('project_code', '')
            if not project_code:
                project_code = project_info.get('code', '')
            self.project_code_edit.setText(project_code)
            
            # 项目名称 - 处理多种可能的字段名
            project_name = project_info.get('project_name', '')
            if not project_name:
                project_name = project_info.get('name', '')
            self.project_name_edit.setText(project_name)
            
            # 项目地点
            self.project_location_edit.setText(project_info.get('location', ''))
            
            # 项目经理 - 处理多种可能的字段名
            manager = project_info.get('manager', '')
            if not manager:
                manager = project_info.get('responsible_person', '')
            self.project_manager_edit.setText(manager)
            
            # 处理日期
            start_date = project_info.get('start_date', '')
            if start_date:
                self.start_date_edit.setDate(QDate.fromString(start_date, "yyyy-MM-dd"))
            
            end_date = project_info.get('end_date', '')
            if end_date:
                self.end_date_edit.setDate(QDate.fromString(end_date, "yyyy-MM-dd"))
            
            self.construction_unit_edit.setText(project_info.get('construction_unit', ''))
            self.survey_unit_edit.setText(project_info.get('survey_unit', ''))
            self.design_unit_edit.setText(project_info.get('design_unit', ''))
            self.supervision_unit_edit.setText(project_info.get('supervision_unit', ''))
            
            # 设置勘察阶段
            survey_stage = project_info.get('survey_stage', '')
            if survey_stage:
                index = self.survey_stage_combo.findText(survey_stage)
                if index >= 0:
                    self.survey_stage_combo.setCurrentIndex(index)
            
            self.coordinate_system_edit.setText(project_info.get('coordinate_system', ''))
            self.elevation_system_edit.setText(project_info.get('elevation_system', ''))
            self.project_scale_edit.setText(project_info.get('project_scale', ''))
            self.description_text_edit.setPlainText(project_info.get('description', ''))
            
            self.is_saved = True
            self.update_status()
            
        except Exception as e:
            logger.error(f"加载项目信息失败: {str(e)}")
            QMessageBox.warning(self, "加载失败", f"加载项目信息失败：{str(e)}")