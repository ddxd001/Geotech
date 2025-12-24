#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
主窗口模块
实现系统主界面，包括菜单栏、导航面板和主内容区域
"""

import sys
import os
import logging

# 添加src目录到Python路径
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)
console_logger = logging.getLogger('MainWindowDebug')
console_logger.setLevel(logging.INFO)

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QTreeWidget, QTreeWidgetItem,
    QTabWidget, QLabel, QToolBar, QAction, QMessageBox, QSplitter, QDockWidget,
    QMenu, QMenuBar, QToolButton, QStatusBar, QApplication, QDialog
)

# 导入自定义菜单组件
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
try:
    from components.menu_bar import MainMenuBar
except ImportError:
    logger.warning("无法导入MainMenuBar组件，将使用默认菜单实现")
    MainMenuBar = None
from PyQt5.QtCore import Qt, QSize, QEvent, QPoint
from PyQt5.QtGui import QIcon, QFont, QPixmap, QPainter, QColor

# 导入业务逻辑模块
try:
    from src.business.business_manager import BusinessManager
    logger.info("BusinessManager导入成功")
except ImportError as e:
    # 如果导入失败，记录错误并创建空的业务管理器
    import logging
    logger = logging.getLogger('main_window')
    logger.error(f"无法导入BusinessManager: {str(e)}")
    import traceback
    logger.error(f"导入异常堆栈信息: {traceback.format_exc()}")

# 导入地层分类模块
try:
    from src.ui.modules.layer_classification import LayerClassificationWindow
    logger.info("LayerClassificationWindow导入成功")
except ImportError as e:
    logger.error(f"无法导入LayerClassificationWindow: {str(e)}")
    LayerClassificationWindow = None
    
    class BusinessManager:
        def __init__(self):
            # 添加缺失的属性和方法
            class DummyProjectManager:
                def get_all_projects(self): return []
                def get_project_by_id(self, project_id): return None
                def create_project(self, project): return False
                def update_project(self, project): return False
                def delete_project(self, project_id): return False
            
            self.project_manager = DummyProjectManager()
            self.current_project = None
            
        def create_new_project(self, project_info):
            return None
            
        def set_current_project(self, project_id):
            return False
            
        def get_current_project(self):
            return None
            
            class DummyDbManager:
                def execute_query(self, query, params=None): return []
                def execute_update(self, query, params=None): return True
                def get_all_projects(self): return []
                def get_project_by_id(self, project_id): return None
                def get_drilling_points(self, project_id): return []
                def get_strata(self, drilling_point_id): return []
                def get_drilling_points_by_project(self, project_id): return []
            
            self.project_manager = DummyProjectManager()
            self.db_manager = DummyDbManager()
            self.current_project_id = None
            self.current_project = None
            self.current_project_name = None
        
        def connect(self): return False
        def disconnect(self): pass
        def get_database_info(self): return {'connected': False}
        def create_new_project(self, project_info):
            try:
                # 使用db_manager保存项目信息
                if hasattr(self.db_manager, 'execute_query'):
                    # 先保存到projects表
                    query_project = """
                        INSERT INTO projects (name, code, description, location, created_by, created_at)
                        VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                    """
                    params = (
                        project_info.get('name', ''),
                        project_info.get('code', ''),
                        project_info.get('description', ''),
                        project_info.get('location', ''),
                        project_info.get('created_by', 'admin')
                    )
                    
                    # 执行插入并获取项目ID
                    self.db_manager.execute_update(query_project, params)
                    
                    # 获取刚插入的项目ID
                    project_id = self.db_manager.execute_query("SELECT last_insert_rowid()")[0][0]
                    
                    # 然后保存到project_info表
                    query_project_info = """
                        INSERT INTO project_info (project_id, survey_stage, construction_unit, 
                                               survey_unit, coordinate_system, elevation_system, 
                                               responsible_person, start_date, end_date)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """
                    params_info = (
                        project_id,
                        project_info.get('survey_stage', ''),
                        project_info.get('construction_unit', ''),
                        project_info.get('survey_unit', ''),
                        project_info.get('coordinate_system', ''),
                        project_info.get('elevation_system', ''),
                        project_info.get('responsible_person', ''),
                        project_info.get('start_date', ''),
                        project_info.get('end_date', '')
                    )
                    
                    self.db_manager.execute_update(query_project_info, params_info)
                    
                    return project_id
                return False
            except Exception as e:
                logger.error(f"创建新项目失败: {str(e)}")
                return False
        def set_current_project(self, project_id):
            try:
                # 模拟设置当前项目
                self.current_project_id = project_id
                project = self.get_project_by_id(project_id)
                
                # 如果有数据库管理器，尝试获取完整的项目信息
                if hasattr(self, 'db_manager') and self.db_manager and hasattr(self.db_manager, 'execute_query'):
                    try:
                        # 从project_info表获取更详细的项目信息
                        query = """
                            SELECT p.project_id, p.name, p.code, p.description, p.location, 
                                   pi.survey_stage, pi.construction_unit, pi.survey_unit,
                                   pi.coordinate_system, pi.elevation_system, pi.responsible_person
                            FROM projects p
                            LEFT JOIN project_info pi ON p.project_id = pi.project_id
                            WHERE p.project_id = ?
                        """
                        project_info = self.db_manager.execute_query(query, (project_id,))
                        
                        if project_info and len(project_info) > 0:
                            # 合并项目信息
                            if isinstance(project, dict):
                                project.update(project_info[0])
                            elif project:
                                # 如果project是对象，尝试更新其属性
                                for key, value in project_info[0].items():
                                    setattr(project, key, value)
                            else:
                                project = project_info[0]
                    except Exception as e:
                        logger.warning(f"获取项目详细信息失败: {str(e)}")
                
                if project:
                    self.current_project = project
                    if hasattr(project, 'name'):
                        self.current_project_name = project.name
                    elif isinstance(project, dict) and 'name' in project:
                        self.current_project_name = project['name']
                    else:
                        self.current_project_name = f"项目{project_id}"
                return True
            except Exception as e:
                logger.error(f"设置当前项目失败: {str(e)}")
                return False
        def get_current_project(self):
            return self.current_project
        def get_current_project_id(self):
            return self.current_project_id
        def clear_current_project(self):
            self.current_project_id = None
            self.current_project = None
            self.current_project_name = None
        def save_project_data(self, data_type, data): return False
        def get_project_data(self, data_type): return None
        def get_projects(self): return []
        def get_project_by_id(self, project_id):
            try:
                if hasattr(self.db_manager, 'execute_query'):
                    # 从数据库获取项目信息
                    query = """
                        SELECT p.project_id, p.name, p.code, p.description, p.location, 
                               pi.survey_stage, pi.construction_unit, pi.survey_unit,
                               pi.coordinate_system, pi.elevation_system, pi.responsible_person,
                               pi.start_date, pi.end_date
                        FROM projects p
                        LEFT JOIN project_info pi ON p.project_id = pi.project_id
                        WHERE p.project_id = ?
                    """
                    project_info = self.db_manager.execute_query(query, (project_id,))
                    
                    if project_info and len(project_info) > 0:
                        # 将结果转换为字典
                        return {
                            'project_id': project_info[0][0],
                            'name': project_info[0][1],
                            'code': project_info[0][2],
                            'description': project_info[0][3],
                            'location': project_info[0][4],
                            'survey_stage': project_info[0][5],
                            'construction_unit': project_info[0][6],
                            'survey_unit': project_info[0][7],
                            'coordinate_system': project_info[0][8],
                            'elevation_system': project_info[0][9],
                            'responsible_person': project_info[0][10],
                            'start_date': project_info[0][11],
                            'end_date': project_info[0][12]
                        }
                return None
            except Exception as e:
                logger.error(f"获取项目信息失败: {str(e)}")
                return None
        def save_all_project_data(self): return False
        def get_drillings_by_project(self, project_id): return []
        def get_all_standard_strata(self): return []
        def get_drilling_points_by_project(self, project_id): return []

# 导入数据校验模块
from .modules.data_validation_module import DataValidationModule


import logging
import sys
from datetime import datetime

# 设置直接输出到控制台的日志器
console_logger = logging.getLogger('MainWindowDebug')
console_logger.setLevel(logging.INFO)
if not console_logger.handlers:
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
    console_logger.addHandler(console_handler)

class MainWindow(QMainWindow):
    """
    系统主窗口类
    """
    
    def __getattr__(self, name):
        """处理未定义的动作属性"""
        if name.endswith('_action'):
            # 确保QAction在作用域内可用
            from PyQt5.QtWidgets import QAction
            
            # 动态创建动作属性并保存为实例属性
            action_text = name.replace('_action', '').replace('_', ' ').title()
            action = QAction(action_text, self)
            self.__dict__[name] = action  # 直接保存到__dict__中避免重复创建
            console_logger.info(f"[{datetime.now()}] [OK] 动态创建动作属性: {name}")
            return action
        raise AttributeError(f"'{self.__class__.__name__}' object has no attribute '{name}'")
    
    def __init__(self, business_manager=None):
        """
        初始化主窗口
        
        Args:
            business_manager: 外部提供的业务管理器实例，如果没有提供则创建一个新的
        """
        console_logger.info(f"[{datetime.now()}] 开始初始化MainWindow实例")
        super().__init__()
        
        # 确保QAction在作用域内可用
        from PyQt5.QtWidgets import QAction
        
        # 存储业务管理器，如果没有提供则创建一个新的实例
        if business_manager is None:
            try:
                # 尝试导入并创建真实的BusinessManager
                console_logger.info(f"[{datetime.now()}] 尝试导入RealBusinessManager")
                from src.business.business_manager import BusinessManager as RealBusinessManager
                console_logger.info(f"[{datetime.now()}] 导入RealBusinessManager成功")
                
                console_logger.info(f"[{datetime.now()}] 尝试创建RealBusinessManager实例")
                self.business_manager = RealBusinessManager()
                console_logger.info(f"[{datetime.now()}] [OK] 已创建RealBusinessManager实例")
                
                # 验证创建的业务管理器是否包含必要的方法
                required_methods = ['set_current_project', 'get_current_project', 'get_current_project_id', 'create_new_project']
                for method in required_methods:
                    if not hasattr(self.business_manager, method):
                        console_logger.warning(f"[{datetime.now()}] ! 业务管理器缺少{method}方法")
                        raise AttributeError(f"业务管理器缺少{method}方法")
                    else:
                        console_logger.info(f"[{datetime.now()}] ✓ 业务管理器包含{method}方法")
                        
            except Exception as e:
                console_logger.error(f"[{datetime.now()}] [ERROR] 创建RealBusinessManager实例失败: {str(e)}")
                import traceback
                console_logger.error(f"[{datetime.now()}] [ERROR] 详细错误信息: {traceback.format_exc()}")
                # 创建备用的业务管理器实例
                console_logger.info(f"[{datetime.now()}] 使用备用BusinessManager实例")
                self.business_manager = BusinessManager()
        else:
            self.business_manager = business_manager
        
        # 初始化所有动作属性为实例属性
        action_names = [
            'exit_action', 'save_action', 'save_as_action', 'export_action', 'print_action',
            'undo_action', 'redo_action', 'cut_action', 'copy_action', 'paste_action',
            'select_all_action', 'find_action', 'replace_action', 'zoom_in_action', 'zoom_out_action',
            'reset_zoom_action', 'toggle_fullscreen_action', 'toggle_toolbar_action', 'toggle_statusbar_action',
            'toggle_navigation_action', 'add_point_action', 'delete_point_action', 'modify_point_action',
            'move_point_action', 'rotate_point_action', 'scale_point_action', 'align_points_action',
            'distribute_points_action', 'group_points_action', 'ungroup_points_action', 'import_points_action',
            'export_points_action', 'analyze_points_action', 'validate_points_action', 'filter_points_action',
            'sort_points_action', 'statistical_analysis_action', 'data_validation_action', 'model_validation_action',
            'generate_report_action', 'export_report_action', 'share_report_action', 'view_logs_action',
            'settings_action', 'help_action', 'about_action', 'user_guide_action', 'check_for_updates_action',
            'feedback_action', 'contact_support_action',
            # 项目相关动作
            'new_project_action', 'open_project_action', 'save_project_action', 'save_project_as_action',
            # 视图菜单动作
            'toggle_nav_panel_action',
            # 工具菜单动作
            'import_data_action', 'export_data_action', 'db_settings_action',
            # 地层菜单动作
            'layer_list_action', 'standard_strata_action', 'drilling_strata_action', 'profile_data_action',
            # 输出菜单动作
            'statistical_tables_action', 'cad_charts_action', 'test_curves_action', 'report_generation_action',
            # 地基稳定性评价菜单动作
            'liquefaction_evaluation_action', 'collapsibility_evaluation_action', 'corrosion_evaluation_action',
            'frost_heave_evaluation_action', 'water_quality_analysis_action',
            # 帮助菜单动作
            'help_doc_action']
        
        # 为每个动作创建一个QAction实例作为实例属性
        for action_name in action_names:
            action_text = action_name.replace('_action', '').replace('_', ' ').title()
            self.__dict__[action_name] = QAction(action_text, self)
            console_logger.info(f"[{datetime.now()}] OK 已创建动作属性: {action_name}")
        
        # 设置窗口属性
        self.setWindowTitle("工程地质勘察系统")
        self.setMinimumSize(1200, 800)
        
        # 设置全局样式表 - 现代简洁设计
        self.setStyleSheet("""
            /* 全局字体设置 */
            QWidget {
                font-family: 'Segoe UI', 'Microsoft YaHei', Arial, sans-serif;
                font-size: 10pt;
                color: #333333;
            }
            
            /* 主窗口背景 */
            QMainWindow {
                background-color: #f5f7fa;
            }
            
            /* 导航树样式 */
            QTreeWidget {
                background-color: #ffffff;
                border: 1px solid #e0e0e0;
                border-radius: 10px;
                padding: 8px;
                margin: 5px;
            }
            
            QTreeWidget::item {
                height: 32px;
                padding-left: 12px;
                border-radius: 6px;
                border-left: 3px solid transparent;
            }
            
            QTreeWidget::item:hover {
                background-color: #f0f7ff;
            }
            
            QTreeWidget::item:selected {
                background-color: #e6f3ff;
                color: #0066cc;
                font-weight: 600;
                border-left: 3px solid #0066cc;
            }
            
            /* 标签页样式 */
            QTabWidget {
                background-color: #f5f7fa;
                border-radius: 10px;
                padding: 8px;
            }
            
            QTabBar::tab {
                background-color: #ffffff;
                color: #666666;
                padding: 12px 20px;
                margin-right: 4px;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                min-width: 130px;
                font-weight: 500;
                border: 1px solid #e0e0e0;
                border-bottom: none;
            }
            
            QTabBar::tab:hover {
                background-color: #f8f9fa;
                color: #0066cc;
            }
            
            QTabBar::tab:selected {
                background-color: #ffffff;
                color: #0066cc;
                font-weight: 600;
                border-color: #0066cc;
                border-bottom: 2px solid #0066cc;
            }
            
            /* 按钮样式 */
            QPushButton {
                background-color: #0066cc;
                color: #ffffff;
                border: none;
                padding: 10px 20px;
                border-radius: 8px;
                font-size: 9pt;
                font-weight: 600;
            }
            
            QPushButton:hover {
                background-color: #0052a3;
            }
            
            QPushButton:pressed {
                background-color: #004080;
            }
            
            QPushButton:disabled {
                background-color: #cccccc;
                color: #999999;
            }
            
            /* 组框样式 */
            QGroupBox {
                border: 1px solid #e0e0e0;
                border-radius: 10px;
                margin-top: 15px;
                font-weight: 600;
                color: #444444;
                padding: 20px;
                background-color: #ffffff;
            }
            
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 20px;
                padding: 0 10px 0 10px;
                background-color: transparent;
                font-size: 11pt;
            }
            
            /* 表格样式 */
            QTableWidget {
                background-color: #ffffff;
                border: 1px solid #e0e0e0;
                border-radius: 10px;
            }
            
            QHeaderView::section {
                background-color: #f0f4f8;
                padding: 10px;
                border: 1px solid #e0e0e0;
                font-weight: 600;
                color: #444444;
                border-radius: 4px;
            }
            
            /* 下拉框样式 */
            QComboBox {
                background-color: #ffffff;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                padding: 9px 12px;
                font-size: 9pt;
            }
            
            QComboBox:hover {
                border-color: #0066cc;
            }
            
            QComboBox:focus {
                border-color: #0066cc;
            }
            
            /* 输入框样式 */
            QLineEdit, QTextEdit, QSpinBox, QDoubleSpinBox, QDateEdit {
                background-color: #ffffff;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                padding: 9px 12px;
                font-size: 9pt;
            }
            
            QLineEdit:hover, QTextEdit:hover, QSpinBox:hover, QDoubleSpinBox:hover, QDateEdit:hover {
                border-color: #0066cc;
            }
            
            QLineEdit:focus, QTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus {
                border-color: #0066cc;
            }
            
            /* 状态栏样式 */
            QStatusBar {
                background-color: #ffffff;
                border-top: 1px solid #e0e0e0;
                color: #666666;
                padding: 8px 15px;
            }
            
            /* 工具栏样式 */
            QToolBar {
                background-color: #ffffff;
                border-bottom: 1px solid #e0e0e0;
                border-radius: 10px;
                padding: 8px;
                spacing: 12px;
            }
            
            /* 菜单样式 */
            QMenuBar {
                background-color: #ffffff;
                border-bottom: 1px solid #e0e0e0;
                padding: 8px 15px;
            }
            
            QMenuBar::item {
                padding: 8px 15px;
                border-radius: 6px;
                font-weight: 500;
            }
            
            QMenuBar::item:hover {
                background-color: #f0f7ff;
                color: #0066cc;
            }
            
            QMenu {
                background-color: #ffffff;
                border: 1px solid #e0e0e0;
                border-radius: 10px;
                padding: 6px;
            }
            
            QMenu::item {
                padding: 10px 24px;
                border-radius: 6px;
                font-weight: 500;
            }
            
            QMenu::item:hover {
                background-color: #f0f7ff;
                color: #0066cc;
            }
            
            QMenu::separator {
                height: 1px;
                background-color: #f0f0f0;
                margin: 4px 0;
            }
            
            /* 复选框和单选框样式 */
            QCheckBox::indicator, QRadioButton::indicator {
                width: 18px;
                height: 18px;
                border: 2px solid #e0e0e0;
                border-radius: 4px;
                background-color: #ffffff;
            }
            
            QRadioButton::indicator {
                border-radius: 9px;
            }
            
            QCheckBox::indicator:hover, QRadioButton::indicator:hover {
                border-color: #0066cc;
            }
            
            QCheckBox::indicator:checked, QRadioButton::indicator:checked {
                background-color: #0066cc;
                border-color: #0066cc;
            }
            
            /* 滚动条样式 */
            QScrollBar:vertical {
                background-color: #f0f0f0;
                width: 12px;
                border-radius: 6px;
            }
            
            QScrollBar::handle:vertical {
                background-color: #cccccc;
                border-radius: 6px;
                min-height: 20px;
            }
            
            QScrollBar::handle:vertical:hover {
                background-color: #999999;
            }
            
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                background: none;
            }
            
            QScrollBar:horizontal {
                background-color: #f0f0f0;
                height: 12px;
                border-radius: 6px;
            }
            
            QScrollBar::handle:horizontal {
                background-color: #cccccc;
                border-radius: 6px;
                min-width: 20px;
            }
            
            QScrollBar::handle:horizontal:hover {
                background-color: #999999;
            }
            
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
                background: none;
            }
        """)
        
        # 初始化所有需要的动作属性，确保create_menu_bar和connect_signals_slots方法能找到它们
        from PyQt5.QtWidgets import QAction
        
        # 文件菜单动作
        self.exit_action = getattr(self, 'exit_action', QAction("退出", self))
        self.new_project_action = getattr(self, 'new_project_action', QAction("新建项目", self))
        self.open_project_action = getattr(self, 'open_project_action', QAction("打开项目", self))
        self.save_project_action = getattr(self, 'save_project_action', QAction("保存项目", self))
        self.save_project_as_action = getattr(self, 'save_project_as_action', QAction("保存项目为", self))
        
        # 编辑菜单动作
        self.copy_action = getattr(self, 'copy_action', QAction("复制", self))
        self.paste_action = getattr(self, 'paste_action', QAction("粘贴", self))
        self.undo_action = getattr(self, 'undo_action', QAction("撤销", self))
        self.redo_action = getattr(self, 'redo_action', QAction("重做", self))
        
        # 视图菜单动作
        self.toggle_nav_panel_action = getattr(self, 'toggle_nav_panel_action', QAction("显示导航面板", self))
        
        # 工具菜单动作
        self.import_data_action = getattr(self, 'import_data_action', QAction("导入数据", self))
        self.export_data_action = getattr(self, 'export_data_action', QAction("导出数据", self))
        self.db_settings_action = getattr(self, 'db_settings_action', QAction("数据库设置", self))
        
        # 地层菜单动作
        self.layer_list_action = getattr(self, 'layer_list_action', QAction("地层列表", self))
        self.standard_strata_action = getattr(self, 'standard_strata_action', QAction("标准地层库", self))
        self.drilling_strata_action = getattr(self, 'drilling_strata_action', QAction("勘探点地层数据", self))
        self.profile_data_action = getattr(self, 'profile_data_action', QAction("剖面图数据", self))
        
        # 输出菜单动作
        self.statistical_tables_action = getattr(self, 'statistical_tables_action', QAction("统计表格", self))
        self.cad_charts_action = getattr(self, 'cad_charts_action', QAction("CAD图表", self))
        self.test_curves_action = getattr(self, 'test_curves_action', QAction("试验曲线", self))
        self.report_generation_action = getattr(self, 'report_generation_action', QAction("报告生成", self))
        
        # 地基稳定性评价菜单动作
        self.liquefaction_evaluation_action = getattr(self, 'liquefaction_evaluation_action', QAction("地震液化判定", self))
        self.collapsibility_evaluation_action = getattr(self, 'collapsibility_evaluation_action', QAction("湿陷性评价", self))
        self.corrosion_evaluation_action = getattr(self, 'corrosion_evaluation_action', QAction("腐蚀性评价", self))
        self.frost_heave_evaluation_action = getattr(self, 'frost_heave_evaluation_action', QAction("冻胀性评价", self))
        self.water_quality_analysis_action = getattr(self, 'water_quality_analysis_action', QAction("水质简分析", self))
        
        # 帮助菜单动作
        self.help_doc_action = getattr(self, 'help_doc_action', QAction("帮助文档", self))
        self.about_action = getattr(self, 'about_action', QAction("关于", self))
        
        # 数据校验动作
        self.data_validation_action = getattr(self, 'data_validation_action', QAction("数据校验", self))
        
        # 初始化UI组件
        self.init_ui()
        
        # 业务管理器
        try:
            if business_manager:
                self.business_manager = business_manager
                # 检查数据库连接状态
                db_connected = False
                if hasattr(self.business_manager, 'db_manager') and self.business_manager.db_manager:
                    if callable(self.business_manager.db_manager.is_connected):
                        db_connected = self.business_manager.db_manager.is_connected()
                    else:
                        db_connected = self.business_manager.db_manager.is_connected
                
                if db_connected:
                    self.update_db_status(True, self.business_manager.db_manager.db_path)
                    self.update_status_info("数据库连接成功")
                    
                    # 尝试设置默认项目（如果有项目存在）
                    self.set_default_project()
                    
                else:
                    self.update_db_status(False)
                    self.update_status_info("数据库连接失败")
            else:
                self.business_manager = BusinessManager()
                # 尝试连接数据库
                if self.business_manager.connect():
                    self.update_db_status(True, self.business_manager.db_manager.db_path)
                    self.update_status_info("数据库连接成功")
                    
                    # 尝试设置默认项目（如果有项目存在）
                    self.set_default_project()
                    
                else:
                    self.update_db_status(False)
                    self.update_status_info("数据库连接失败")
        except Exception as e:
            self.update_db_status(False)
            self.update_status_info(f"业务管理器初始化失败: {str(e)}")
            # 创建一个空的业务管理器以避免后续代码错误
            class DummyBusinessManager:
                def __init__(self):
                    # 添加缺失的属性和方法
                    class DummyProjectManager:
                        def get_all_projects(self): 
                            # 模拟返回项目列表
                            return [
                                {"id": 1, "name": "测试项目", "code": "TEST-001", "description": "测试项目描述"}
                            ]
                        def get_project_by_id(self, project_id): return None
                        def create_project(self, project): return False
                        def update_project(self, project): return False
                        def delete_project(self, project_id): return False
                    
                    class DummyDbManager:
                        """
                        虚拟数据库管理器
                        """
                        def execute_query(self, query, params=None):
                            """执行查询"""
                            logger.debug(f"DummyDbManager.execute_query: {query}")
                            # 模拟返回last_insert_rowid()的结果
                            if "last_insert_rowid()" in query:
                                return [[1]]  # 返回模拟的项目ID
                            return []
                        
                        def execute_update(self, query, params=None):
                            """执行更新"""
                            logger.debug(f"DummyDbManager.execute_update: {query}")
                            return True
                        
                        def get_all_projects(self): return []
                        def get_project_by_id(self, project_id): return None
                        def get_drilling_points(self, project_id): return []
                        def get_strata(self, drilling_point_id): return []
                        def get_drilling_points_by_project(self, project_id): return []
                        def is_connected(self): return False
                        
                        # 确保所有可能被调用的方法都存在
                        def get_stratum_by_code(self, code): return None
                        def get_all_strata(self): return []
                        def get_profile_lines(self, project_id): return []
                        def get_all_drilling_data(self, project_id): return []
                    
                    class DummyDrillingManager:
                        def get_drilling_points_by_project(self, project_id): return []
                    
                    class DummyStratumManager:
                        def get_all_standard_strata(self): return []
                    
                    class DummyTestManager:
                        def get_tests_by_project(self, project_id): return []
                    
                    self.project_manager = DummyProjectManager()
                    self.db_manager = DummyDbManager()
                    self.drilling_manager = DummyDrillingManager()
                    self.stratum_manager = DummyStratumManager()
                    self.test_manager = DummyTestManager()
                    self.is_connected = False
                    self.current_project_id = None
                
                def disconnect(self): pass
                def get_database_info(self): return {'connected': False}
                def create_new_project(self, project_info): return False
                def is_connected(self): return False
                
                # 确保所有可能被调用的方法都存在
                def get_drillings_by_project(self, project_id):
                    """根据项目ID获取钻孔数据"""
                    logger.debug(f"DummyBusinessManager.get_drillings_by_project: project_id={project_id}")
                    return []
                
                def get_current_project_info(self):
                    """获取当前项目信息"""
                    logger.debug("DummyBusinessManager.get_current_project_info")
                    try:
                        if self.current_project_id:
                            project_info = self.get_project_by_id(self.current_project_id)
                            logger.debug(f"获取到当前项目信息: {project_info}")
                            return project_info
                        logger.debug("当前没有选中的项目")
                        return None
                    except Exception as e:
                        logger.error(f"获取当前项目信息失败: {e}")
                        return None
                
                def get_current_project(self):
                    """获取当前项目"""
                    logger.debug("DummyBusinessManager.get_current_project")
                    try:
                        if self.current_project_id:
                            project_info = self.get_project_by_id(self.current_project_id)
                            logger.debug(f"获取到当前项目: {project_info}")
                            return project_info
                        logger.debug("当前没有选中的项目")
                        return None
                    except Exception as e:
                        logger.error(f"获取当前项目失败: {e}")
                        return None
                    
                def execute_query(self, query, params=None): return []
                def get_all_standard_strata(self): return []
                def get_all_drilling_points(self, project_id): return []
                def get_profile_lines(self, project_id): return []
                def get_all_projects(self): return []
                def set_current_project(self, project_id): 
                    logger.debug(f"DummyBusinessManager.set_current_project: project_id={project_id}")
                    self.current_project_id = project_id
                    return True
                def get_drilling_points(self, project_id): return []
                def get_drilling_points_by_project(self, project_id): return []
                def get_all_drills(self): return []
                def add_field_test(self, test_data): return False
                def get_tests_by_drilling(self, drilling_id): return []
                def update_field_test(self, test_data): return False
                def get_drills_by_project(self, project_id): return []
            self.business_manager = DummyBusinessManager()
        
        # 连接信号槽
        self.connect_signals_slots()
        
        # 确保导航面板始终显示
        self.toggle_nav_panel(True)
    
    def set_default_project(self):
        """
        设置默认项目（如果有项目存在）
        """
        try:
            # 检查是否有项目存在
            if hasattr(self.business_manager, 'project_manager'):
                projects = self.business_manager.project_manager.get_all_projects()
                if projects and len(projects) > 0:
                    # 选择第一个项目作为默认项目
                    first_project = projects[0]
                    if hasattr(first_project, 'project_id'):
                        project_id = first_project.project_id
                    elif hasattr(first_project, 'id'):
                        project_id = first_project.id
                    elif isinstance(first_project, dict):
                        project_id = first_project.get('project_id', first_project.get('id', 1))
                    else:
                        project_id = 1  # 默认项目ID
                    
                    # 设置当前项目
                    if hasattr(self.business_manager, 'set_current_project'):
                        result = self.business_manager.set_current_project(project_id)
                        if result:
                            self.update_status_info(f"默认项目已设置: {project_id}")
                            logger.info(f"默认项目已设置为: {project_id}")
                        else:
                            self.update_status_info("设置默认项目失败")
                            logger.warning("设置默认项目失败")
                    else:
                        logger.warning("业务管理器不支持设置当前项目")
                else:
                    logger.info("数据库中没有项目存在，跳过默认项目设置")
            else:
                logger.warning("业务管理器没有project_manager属性")
        except Exception as e:
            logger.error(f"设置默认项目失败: {str(e)}")
            self.update_status_info(f"设置默认项目失败: {str(e)}")
    
    def init_ui(self):
        """
        初始化UI
        """
        # 创建状态栏
        self.create_status_bar()
        
        # 创建菜单栏
        self.create_menu_bar()
        
        # 创建工具栏
        self.create_tool_bars()
        
        # 创建主布局
        self.create_main_layout()
    
    def create_status_bar(self):
        """
        创建状态栏
        """
        self.statusBar = QStatusBar()
        self.statusBar.setStyleSheet("""
            QStatusBar {
                background-color: #ffffff;
                border-top: 1px solid #e0e0e0;
                color: #666666;
                font-size: 9pt;
                padding: 8px 15px;
            }
            QStatusBar QLabel {
                padding: 0 12px;
                color: #666666;
            }
        """)
        self.setStatusBar(self.statusBar)
        
        # 添加就绪信息
        self.status_info = QLabel("就绪")
        self.statusBar.addWidget(self.status_info, 1)  # 扩展空间
        
        # 添加分隔线
        separator = QLabel("|")
        self.statusBar.addWidget(separator)
        
        # 添加项目信息
        self.project_info = QLabel("当前项目: 无")
        self.statusBar.addWidget(self.project_info)
        
        # 添加分隔线
        separator2 = QLabel("|")
        self.statusBar.addWidget(separator2)
        
        # 添加数据库连接状态
        self.db_status = QLabel("数据库: 未连接")
        self.db_status.setAlignment(Qt.AlignRight)
        self.statusBar.addPermanentWidget(self.db_status)  # 固定在右侧
        
        # 添加分隔线
        separator3 = QLabel("|")
        self.statusBar.addPermanentWidget(separator3)
        
        # 添加当前用户
        self.user_label = QLabel("用户: 系统用户")
        self.statusBar.addPermanentWidget(self.user_label)
    
    def create_menu_bar(self):
        """
        创建菜单栏
        """
        if MainMenuBar:
            try:
                # 使用自定义的MainMenuBar组件
                menu_bar = MainMenuBar(self)
                self.setMenuBar(menu_bar)
                logger.info("成功使用自定义MainMenuBar组件")
                
                # 使用辅助函数获取动作，如果不存在则创建默认动作
                from PyQt5.QtWidgets import QAction
                
                def get_or_create_action(action_id, default_text=""):
                    """获取指定ID的动作，如果不存在则创建默认动作"""
                    action = menu_bar.actions.get(action_id)
                    if action is None:
                        action = QAction(default_text, self)
                    return action
                
                # 将菜单动作复制到self实例属性中，确保其他方法可以访问
                self.new_project_action = menu_bar.actions.get("new_project") or QAction("新建项目", self)
                self.open_project_action = menu_bar.actions.get("open_project") or QAction("打开项目", self)
                self.save_project_action = menu_bar.actions.get("save_project") or QAction("保存项目", self)
                self.save_project_as_action = menu_bar.actions.get("save_project_as") or QAction("保存项目为", self)
                self.undo_action = menu_bar.actions.get("undo") or QAction("撤销", self)
                self.redo_action = menu_bar.actions.get("redo") or QAction("重做", self)
                self.copy_action = menu_bar.actions.get("copy") or QAction("复制", self)
                self.paste_action = menu_bar.actions.get("paste") or QAction("粘贴", self)
                self.toggle_nav_panel_action = menu_bar.actions.get("show_nav_panel") or QAction("显示导航面板", self)
                self.layer_list_action = menu_bar.actions.get("layer_list") or QAction("地层列表", self)
                self.data_validation_action = menu_bar.actions.get("data_validation") or QAction("数据校验", self)
                self.layer_classification_action = menu_bar.actions.get("layer_classification") or QAction("地层分类设置", self)
                self.exploration_point_classification_action = menu_bar.actions.get("exploration_point_classification") or QAction("勘探点分类设置", self)
                
                # 添加connect_signals_slots方法需要的所有动作映射
                self.exit_action = menu_bar.actions.get("exit") or QAction("退出", self)
                self.import_data_action = menu_bar.actions.get("import_drill_data") or QAction("导入数据", self)
                self.export_data_action = menu_bar.actions.get("export_drill_data") or QAction("导出数据", self)
                self.db_settings_action = menu_bar.actions.get("database_settings") or QAction("数据库设置", self)
                self.help_doc_action = menu_bar.actions.get("help_docs") or QAction("帮助文档", self)
                self.about_action = menu_bar.actions.get("about_us") or QAction("关于", self)
                self.standard_strata_action = menu_bar.actions.get("layer_codes") or QAction("标准地层库", self)
                self.drilling_strata_action = menu_bar.actions.get("layer_list") or QAction("勘探点地层数据", self)
                self.profile_data_action = menu_bar.actions.get("layer_list") or QAction("剖面图数据", self)
                self.statistical_tables_action = menu_bar.actions.get("statistics") or QAction("统计表格", self)
                self.cad_charts_action = menu_bar.actions.get("statistics") or QAction("CAD图表", self)
                self.test_curves_action = menu_bar.actions.get("statistics") or QAction("试验曲线", self)
                self.report_generation_action = menu_bar.actions.get("generate_report") or QAction("报告生成", self)
                self.liquefaction_evaluation_action = menu_bar.actions.get("data_validation") or QAction("地震液化判定", self)
                self.collapsibility_evaluation_action = menu_bar.actions.get("data_validation") or QAction("湿陷性评价", self)
                self.corrosion_evaluation_action = menu_bar.actions.get("data_validation") or QAction("腐蚀性评价", self)
                self.frost_heave_evaluation_action = menu_bar.actions.get("data_validation") or QAction("冻胀性评价", self)
                self.water_quality_analysis_action = menu_bar.actions.get("data_validation") or QAction("水质简分析", self)
                # 添加送样单动作
                self.delivery_order_action = menu_bar.actions.get("delivery_order") or QAction("送样单管理", self)
                
                return
            except Exception as e:
                logger.error(f"使用MainMenuBar组件失败: {str(e)}")
                # 如果自定义菜单组件使用失败，回退到默认实现
        
        # 默认菜单实现
        # 获取菜单栏
        menu_bar = self.menuBar()
        
        # 创建文件菜单
        self.file_menu = menu_bar.addMenu("文件")
        
        # 新建项目动作
        self.new_project_action = QAction("新建项目", self)
        self.new_project_action.setShortcut("Ctrl+N")
        self.file_menu.addAction(self.new_project_action)
        
        # 打开项目动作
        self.open_project_action = QAction("打开项目", self)
        self.open_project_action.setShortcut("Ctrl+O")
        self.file_menu.addAction(self.open_project_action)
        
        # 保存项目动作
        self.save_project_action = QAction("保存项目", self)
        self.save_project_action.setShortcut("Ctrl+S")
        self.file_menu.addAction(self.save_project_action)
        
        # 保存项目为动作
        self.save_project_as_action = QAction("保存项目为", self)
        self.file_menu.addAction(self.save_project_as_action)
        
        # 添加分隔线
        self.file_menu.addSeparator()
        
        # 退出动作
        self.exit_action = QAction("退出", self)
        self.exit_action.setShortcut("Ctrl+Q")
        self.file_menu.addAction(self.exit_action)
        
        # 创建编辑菜单
        self.edit_menu = menu_bar.addMenu("编辑")
        
        # 复制动作
        self.copy_action = QAction("复制", self)
        self.copy_action.setShortcut("Ctrl+C")
        self.edit_menu.addAction(self.copy_action)
        
        # 粘贴动作
        self.paste_action = QAction("粘贴", self)
        self.paste_action.setShortcut("Ctrl+V")
        self.edit_menu.addAction(self.paste_action)
        
        # 添加分隔线
        self.edit_menu.addSeparator()
        
        # 撤销动作
        self.undo_action = QAction("撤销", self)
        self.undo_action.setShortcut("Ctrl+Z")
        self.edit_menu.addAction(self.undo_action)
        
        # 重做动作
        self.redo_action = QAction("重做", self)
        self.redo_action.setShortcut("Ctrl+Y")
        self.edit_menu.addAction(self.redo_action)
        
        # 创建视图菜单
        self.view_menu = menu_bar.addMenu("视图")
        
        # 切换导航面板动作
        self.toggle_nav_panel_action = QAction("显示导航面板", self)
        self.toggle_nav_panel_action.setCheckable(True)
        self.toggle_nav_panel_action.setChecked(True)
        self.view_menu.addAction(self.toggle_nav_panel_action)
        
        # 创建工具菜单
        self.tools_menu = menu_bar.addMenu("工具")
        
        # 导入数据动作
        self.import_data_action = QAction("导入数据", self)
        self.tools_menu.addAction(self.import_data_action)
        
        # 导出数据动作
        self.export_data_action = QAction("导出数据", self)
        self.tools_menu.addAction(self.export_data_action)
        
        # 数据库设置动作
        self.db_settings_action = QAction("数据库设置", self)
        self.tools_menu.addAction(self.db_settings_action)
        
        # 添加送样单动作
        self.delivery_order_action = QAction("送样单管理", self)
        self.delivery_order_action.setStatusTip("创建和管理送样单")
        self.tools_menu.addAction(self.delivery_order_action)
        
        # 创建地层菜单
        self.layer_menu = menu_bar.addMenu("地层")
        
        # 地层列表动作
        self.layer_list_action = QAction("地层列表", self)
        self.layer_list_action.setStatusTip("查看所有地层列表")
        self.layer_menu.addAction(self.layer_list_action)
        
        # 添加分隔线
        self.layer_menu.addSeparator()
        
        # 标准地层库动作
        self.standard_strata_action = QAction("标准地层库", self)
        self.standard_strata_action.setStatusTip("管理标准地层库")
        self.layer_menu.addAction(self.standard_strata_action)
        
        # 勘探点地层数据动作
        self.drilling_strata_action = QAction("勘探点地层数据", self)
        self.drilling_strata_action.setStatusTip("管理勘探点地层数据")
        self.layer_menu.addAction(self.drilling_strata_action)
        
        # 剖面图数据动作
        self.profile_data_action = QAction("剖面图数据", self)
        self.profile_data_action.setStatusTip("管理剖面图数据")
        self.layer_menu.addAction(self.profile_data_action)
        
        # 创建成果输出菜单
        self.output_menu = menu_bar.addMenu("成果输出")
        
        # 统计表格动作
        self.statistical_tables_action = QAction("统计表格", self)
        self.statistical_tables_action.setStatusTip("生成Excel格式统计表格")
        self.output_menu.addAction(self.statistical_tables_action)
        
        # 添加分隔线
        self.output_menu.addSeparator()
        
        # CAD图表动作
        self.cad_charts_action = QAction("CAD图表", self)
        self.cad_charts_action.setStatusTip("生成CAD格式图表")
        self.output_menu.addAction(self.cad_charts_action)
        
        # 试验曲线动作
        self.test_curves_action = QAction("试验曲线", self)
        self.test_curves_action.setStatusTip("生成试验曲线图表")
        self.output_menu.addAction(self.test_curves_action)
        
        # 添加分隔线
        self.output_menu.addSeparator()
        
        # 报告生成动作
        self.report_generation_action = QAction("报告生成", self)
        self.report_generation_action.setStatusTip("生成Word格式报告")
        self.output_menu.addAction(self.report_generation_action)
        
        # 创建地基稳定性评价菜单
        self.foundation_stability_menu = menu_bar.addMenu("地基稳定性评价")
        
        # 地震液化判定动作
        self.liquefaction_evaluation_action = QAction("地震液化判定", self)
        self.liquefaction_evaluation_action.setStatusTip("依据GB50011进行地震液化判定")
        self.foundation_stability_menu.addAction(self.liquefaction_evaluation_action)
        
        # 湿陷性评价动作
        self.collapsibility_evaluation_action = QAction("湿陷性评价", self)
        self.collapsibility_evaluation_action.setStatusTip("依据GB50025进行湿陷性评价")
        self.foundation_stability_menu.addAction(self.collapsibility_evaluation_action)
        
        # 添加分隔线
        self.foundation_stability_menu.addSeparator()
        
        # 腐蚀性评价动作
        self.corrosion_evaluation_action = QAction("腐蚀性评价", self)
        self.corrosion_evaluation_action.setStatusTip("依据GB50021进行腐蚀性评价")
        self.foundation_stability_menu.addAction(self.corrosion_evaluation_action)
        
        # 冻胀性评价动作
        self.frost_heave_evaluation_action = QAction("冻胀性评价", self)
        self.frost_heave_evaluation_action.setStatusTip("依据GB50324进行冻胀性评价")
        self.foundation_stability_menu.addAction(self.frost_heave_evaluation_action)
        
        # 创建数据校验菜单
        self.data_validation_menu = menu_bar.addMenu("数据校验")
        
        # 数据校验动作
        self.data_validation_action = QAction("数据校验", self)
        self.data_validation_action.setStatusTip("对地层、原位测试、土工试验、水质简分析数据进行校验")
        self.data_validation_action.setShortcut("Ctrl+V")
        self.data_validation_menu.addAction(self.data_validation_action)
        
        # 创建水质简分析菜单
        self.water_quality_menu = menu_bar.addMenu("水质简分析")
        
        # 水质简分析动作
        self.water_quality_analysis_action = QAction("水质简分析", self)
        self.water_quality_analysis_action.setStatusTip("进行水质简分析，包含物理性质、化学性质和综合指标")
        self.water_quality_menu.addAction(self.water_quality_analysis_action)
        
        # 创建帮助菜单
        self.help_menu = menu_bar.addMenu("帮助")
        
        # 帮助文档动作
        self.help_doc_action = QAction("帮助文档", self)
        self.help_menu.addAction(self.help_doc_action)
        
        # 关于动作
        self.about_action = QAction("关于", self)
        self.help_menu.addAction(self.about_action)
    
    def create_tool_bars(self):
        """
        创建工具栏
        """
        # 创建标准工具栏
        self.main_tool_bar = QToolBar("主工具栏", self)
        self.main_tool_bar.setIconSize(QSize(24, 24))
        self.main_tool_bar.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)  # 图标下显示文字
        self.main_tool_bar.setStyleSheet("""
            QToolBar {
                background-color: #ffffff;
                border: 1px solid #e0e0e0;
                border-radius: 10px;
                spacing: 12px;
                padding: 10px 15px;
                margin: 5px 8px;
            }
            QToolButton {
                border: none;
                background-color: transparent;
                padding: 8px 12px;
                border-radius: 8px;
                font-weight: 500;
                color: #666666;
            }
            QToolButton:hover {
                background-color: #f0f7ff;
                color: #0066cc;
            }
            QToolButton:pressed {
                background-color: #e6f3ff;
            }
            QToolButton:checked {
                background-color: #e6f3ff;
                color: #0066cc;
                border: 1px solid #0066cc;
            }
        """)
        self.addToolBar(self.main_tool_bar)
        
        # 添加工具栏动作
        self.main_tool_bar.addAction(self.new_project_action)
        self.main_tool_bar.addAction(self.open_project_action)
        self.main_tool_bar.addAction(self.save_project_action)
        
        # 添加分隔符
        self.main_tool_bar.addSeparator()
        
        # 添加数据校验按钮
        self.main_tool_bar.addAction(self.data_validation_action)
        
        # 添加分隔符
        self.main_tool_bar.addSeparator()
        
        # 添加输出相关按钮
        if hasattr(self, 'statistical_tables_action'):
            self.main_tool_bar.addAction(self.statistical_tables_action)
        
        # 添加分隔符
        self.main_tool_bar.addSeparator()
        
        # 添加视图切换按钮
        self.view_button = QToolButton()
        self.view_button.setText("视图")
        self.view_button.setIconSize(QSize(20, 20))
        self.view_button.setPopupMode(QToolButton.MenuButtonPopup)
        
        # 创建视图菜单
        view_menu = QMenu(self)
        self.view_button.setMenu(view_menu)
        
        # 添加视图选项
        view_menu.addAction(self.toggle_nav_panel_action)
        
        # 添加视图按钮到工具栏
        self.main_tool_bar.addWidget(self.view_button)
        

    
    def create_main_layout(self):
        """
        创建主布局
        """
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # 创建分割器
        splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(splitter)
        
        # 创建左侧导航面板
        self.create_navigation_panel(splitter)
        
        # 创建右侧内容区域
        self.create_content_area(splitter)
        
        # 设置分割器比例
        splitter.setSizes([250, 950])
    
    def create_navigation_panel(self, parent):
        """创建导航面板"""
        # 创建导航面板容器
        nav_widget = QWidget()
        nav_layout = QVBoxLayout(nav_widget)
        nav_layout.setContentsMargins(0, 0, 0, 0)
        
        # 创建导航面板标题
        nav_title = QLabel("导航菜单")
        nav_title.setStyleSheet("background-color: #0066cc; color: white; padding: 12px 15px; font-weight: 600; font-size: 12pt; border-radius: 10px 10px 0 0;")
        nav_layout.addWidget(nav_title)
        
        # 创建导航树
        self.nav_tree = QTreeWidget()
        self.nav_tree.setHeaderHidden(True)
        self.nav_tree.setStyleSheet("""
            QTreeWidget {
                border: none;
                background-color: #ffffff;
            }
            QTreeWidget::item {
                padding-left: 15px;
            }
            QTreeWidget::branch {
                background-color: transparent;
            }
        """)
        nav_layout.addWidget(self.nav_tree)
        
        # 添加导航树到父部件
        parent.addWidget(nav_widget)
        parent.setMinimumWidth(260)
        
        # 初始化导航树
        self.init_nav_tree()
    
    def init_nav_tree(self):
        """
        初始化导航树
        """
        # 创建项目管理根节点
        project_root = QTreeWidgetItem(self.nav_tree)
        project_root.setText(0, "项目管理")
        project_root.setData(0, Qt.UserRole, "project_root")
        
        # 创建项目信息子节点
        project_item = QTreeWidgetItem(project_root)
        project_item.setText(0, "项目基本信息")
        project_item.setData(0, Qt.UserRole, "project")
        
        # 创建数据管理根节点
        data_root = QTreeWidgetItem(self.nav_tree)
        data_root.setText(0, "数据管理")
        data_root.setData(0, Qt.UserRole, "data_root")
        
        # 创建钻孔数据子节点
        drill_item = QTreeWidgetItem(data_root)
        drill_item.setText(0, "钻孔数据")
        drill_item.setData(0, Qt.UserRole, "drills")
        
        # 创建地层数据子节点
        layer_item = QTreeWidgetItem(data_root)
        layer_item.setText(0, "地层数据")
        layer_item.setData(0, Qt.UserRole, "layers")
        
        # 创建原位测试子节点
        test_item = QTreeWidgetItem(data_root)
        test_item.setText(0, "原位测试数据")
        test_item.setData(0, Qt.UserRole, "tests")
        
        # 创建室内试验子节点
        lab_test_item = QTreeWidgetItem(data_root)
        lab_test_item.setText(0, "室内试验数据")
        lab_test_item.setData(0, Qt.UserRole, "lab_tests")
        
        # 创建水质分析数据子节点
        water_quality_item = QTreeWidgetItem(data_root)
        water_quality_item.setText(0, "水质分析数据")
        water_quality_item.setData(0, Qt.UserRole, "water_quality")
        
        # 创建钻孔影像资料子节点
        drilling_images_item = QTreeWidgetItem(data_root)
        drilling_images_item.setText(0, "钻孔影像资料")
        drilling_images_item.setData(0, Qt.UserRole, "drilling_images")
        
        # 创建数据分析根节点
        analysis_root = QTreeWidgetItem(self.nav_tree)
        analysis_root.setText(0, "数据分析")
        analysis_root.setData(0, Qt.UserRole, "analysis_root")
        
        # 创建柱状图子节点
        columnar_item = QTreeWidgetItem(analysis_root)
        columnar_item.setText(0, "柱状图")
        columnar_item.setData(0, Qt.UserRole, "columnar")
        
        # 创建平面图子节点
        plan_item = QTreeWidgetItem(analysis_root)
        plan_item.setText(0, "平面图")
        plan_item.setData(0, Qt.UserRole, "plan")
        
        # 创建统计分析子节点
        stats_item = QTreeWidgetItem(analysis_root)
        stats_item.setText(0, "统计分析")
        stats_item.setData(0, Qt.UserRole, "statistics")
        
        # 创建地震液化判定子节点
        liquefaction_item = QTreeWidgetItem(analysis_root)
        liquefaction_item.setText(0, "地震液化判定")
        liquefaction_item.setData(0, Qt.UserRole, "liquefaction")
        
        # 创建剖面图管理根节点
        profile_root = QTreeWidgetItem(self.nav_tree)
        profile_root.setText(0, "剖面图管理")
        profile_root.setData(0, Qt.UserRole, "profile_root")
        
        # 创建剖面图设置子节点
        profile_settings_item = QTreeWidgetItem(profile_root)
        profile_settings_item.setText(0, "剖面图设置")
        profile_settings_item.setData(0, Qt.UserRole, "profile_settings")
        
        # 创建剖面图连线子节点
        profile_connections_item = QTreeWidgetItem(profile_root)
        profile_connections_item.setText(0, "剖面图连线")
        profile_connections_item.setData(0, Qt.UserRole, "profile_connections")
        
        # 创建生成剖面图子节点
        generate_profile_item = QTreeWidgetItem(profile_root)
        generate_profile_item.setText(0, "生成剖面图")
        generate_profile_item.setData(0, Qt.UserRole, "generate_profile")
        
        # 创建报告输出根节点
        report_root = QTreeWidgetItem(self.nav_tree)
        report_root.setText(0, "报告输出")
        report_root.setData(0, Qt.UserRole, "report_root")
        
        # 创建统计表格子节点
        table_item = QTreeWidgetItem(report_root)
        table_item.setText(0, "统计表格")
        table_item.setData(0, Qt.UserRole, "tables")
        
        # 创建工程报告子节点
        report_item = QTreeWidgetItem(report_root)
        report_item.setText(0, "工程报告")
        report_item.setData(0, Qt.UserRole, "reports")
        
        # 创建数据导入导出根节点
        io_root = QTreeWidgetItem(self.nav_tree)
        io_root.setText(0, "数据导入导出")
        io_root.setData(0, Qt.UserRole, "io_root")
        
        # 创建数据导入子节点
        import_item = QTreeWidgetItem(io_root)
        import_item.setText(0, "数据导入")
        import_item.setData(0, Qt.UserRole, "import")
        
        # 创建数据导出子节点
        export_item = QTreeWidgetItem(io_root)
        export_item.setText(0, "数据导出")
        export_item.setData(0, Qt.UserRole, "export")
        
        # 创建系统设置根节点
        settings_root = QTreeWidgetItem(self.nav_tree)
        settings_root.setText(0, "系统设置")
        settings_root.setData(0, Qt.UserRole, "settings_root")
        
        # 创建数据库设置子节点
        db_settings_item = QTreeWidgetItem(settings_root)
        db_settings_item.setText(0, "数据库设置")
        db_settings_item.setData(0, Qt.UserRole, "db_settings")
        
        # 创建界面设置子节点
        ui_settings_item = QTreeWidgetItem(settings_root)
        ui_settings_item.setText(0, "界面设置")
        ui_settings_item.setData(0, Qt.UserRole, "ui_settings")
        
        # 展开所有根节点
        project_root.setExpanded(True)
        data_root.setExpanded(True)
        analysis_root.setExpanded(True)
        report_root.setExpanded(True)
        io_root.setExpanded(True)
        settings_root.setExpanded(True)
        
        # 展开所有节点
        self.nav_tree.expandAll()
    
    def create_content_area(self, parent):
        """
        创建内容区域
        """
        # 创建内容区域容器
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        
        # 创建标签页控件
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabsClosable(True)
        content_layout.addWidget(self.tab_widget)
        
        # 添加标签页控件到父部件
        parent.addWidget(content_widget)
        
        # 创建默认标签页
        self.create_default_tab()
    
    def create_default_tab(self):
        """创建默认标签页"""
        # 创建默认标签页内容
        default_widget = QWidget()
        default_widget.setStyleSheet("background-color: #f5f7fa; border-radius: 10px; padding: 15px;")
        default_layout = QVBoxLayout(default_widget)
        default_layout.setContentsMargins(20, 20, 20, 20)
        default_layout.setSpacing(25)
        
        # 创建欢迎信息容器
        welcome_container = QWidget()
        welcome_container.setStyleSheet("background-color: #ffffff; border: 1px solid #e0e0e0; border-radius: 15px; padding: 30px;")
        welcome_layout = QVBoxLayout(welcome_container)
        welcome_layout.setSpacing(20)
        
        # 创建系统标题
        title_label = QLabel("工程地质勘察数据管理系统")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("font-size: 24px; font-weight: 700; color: #2c3e50; margin-bottom: 10px;")
        
        # 创建系统描述
        description_label = QLabel("""这是一个功能全面的工程地质勘察数据管理与分析系统，
帮助您高效地完成勘察数据的采集、管理、分析和报告生成工作。""")
        description_label.setAlignment(Qt.AlignCenter)
        description_label.setStyleSheet("font-size: 14px; color: #666666; line-height: 1.8; font-family: 'Segoe UI', 'Microsoft YaHei', Arial, sans-serif;")
        description_label.setWordWrap(True)
        
        # 创建功能提示
        features_label = QLabel("系统主要功能")
        features_label.setAlignment(Qt.AlignCenter)
        features_label.setStyleSheet("font-size: 18px; font-weight: 600; color: #0066cc; margin-top: 10px;")
        
        # 创建功能列表
        feature_list = QWidget()
        feature_list.setStyleSheet("background-color: #f8fafc; border-radius: 12px; padding: 20px;")
        feature_layout = QGridLayout(feature_list)
        feature_layout.setSpacing(15)
        
        # 添加功能项
        features = [
            ("📁", "项目信息管理"),
            ("⛏️", "钻孔数据录入与管理"),
            ("🏗️", "地层数据管理"),
            ("📊", "原位测试数据管理"),
            ("🔬", "室内试验数据管理"),
            ("📈", "数据统计与分析"),
            ("🗺️", "剖面图与柱状图绘制"),
            ("📋", "工程报告自动生成")
        ]
        
        for i, (icon, text) in enumerate(features):
            feature_item = QWidget()
            feature_item.setStyleSheet("background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 18px;")
            feature_item.setMinimumHeight(60)
            
            item_layout = QHBoxLayout(feature_item)
            item_layout.setAlignment(Qt.AlignCenter)
            item_layout.setContentsMargins(10, 0, 10, 0)
            
            icon_label = QLabel(f"{icon}")
            icon_label.setStyleSheet("font-size: 18px; margin-right: 10px;")
            
            text_label = QLabel(text)
            text_label.setStyleSheet("font-size: 14px; font-weight: 500; color: #334155;")
            
            item_layout.addWidget(icon_label)
            item_layout.addWidget(text_label)
            
            feature_layout.addWidget(feature_item, i // 2, i % 2)
        
        # 创建使用提示
        usage_label = QLabel("请使用左侧导航栏选择功能模块或通过顶部菜单栏访问系统功能")
        usage_label.setAlignment(Qt.AlignCenter)
        usage_label.setStyleSheet("font-size: 14px; color: #666666; font-style: italic;")
        
        # 添加到欢迎布局
        welcome_layout.addWidget(title_label)
        welcome_layout.addWidget(description_label)
        welcome_layout.addWidget(features_label)
        welcome_layout.addWidget(feature_list)
        welcome_layout.addWidget(usage_label)
        
        # 添加到默认布局
        default_layout.addWidget(welcome_container)
        
        # 添加标签页
        self.tab_widget.addTab(default_widget, "欢迎")
    
    def connect_signals_slots(self):
        """
        连接信号槽
        """
        # 导航树点击信号
        if hasattr(self, 'nav_tree'):
            self.nav_tree.itemClicked.connect(self.on_nav_item_clicked)
        
        # 标签页关闭信号
        if hasattr(self, 'tab_widget'):
            self.tab_widget.tabCloseRequested.connect(self.on_tab_close_requested)
        
        # 文件菜单动作信号
        if hasattr(self, 'exit_action') and hasattr(self.exit_action, 'triggered'):
            self.exit_action.triggered.connect(self.close)
        
        if hasattr(self, 'new_project_action') and hasattr(self.new_project_action, 'triggered'):
            self.new_project_action.triggered.connect(self.new_project)
        
        if hasattr(self, 'open_project_action') and hasattr(self.open_project_action, 'triggered'):
            self.open_project_action.triggered.connect(self.open_project)
        
        if hasattr(self, 'save_project_action') and hasattr(self.save_project_action, 'triggered'):
            self.save_project_action.triggered.connect(self.save_current_project)
        
        if hasattr(self, 'save_project_as_action') and hasattr(self.save_project_as_action, 'triggered'):
            self.save_project_as_action.triggered.connect(self.save_current_project)
        
        # 编辑菜单动作信号
        if hasattr(self, 'copy_action'):
            # 这里可以连接到全局复制功能
            pass
        if hasattr(self, 'paste_action'):
            # 这里可以连接到全局粘贴功能
            pass
        if hasattr(self, 'undo_action'):
            # 这里可以连接到全局撤销功能
            pass
        if hasattr(self, 'redo_action'):
            # 这里可以连接到全局重做功能
            pass
        
        # 视图菜单动作信号
        if hasattr(self, 'toggle_nav_panel_action') and hasattr(self.toggle_nav_panel_action, 'triggered'):
            self.toggle_nav_panel_action.triggered.connect(self.toggle_nav_panel)
        
        # 工具菜单动作信号
        if hasattr(self, 'import_data_action') and hasattr(self.import_data_action, 'triggered'):
            self.import_data_action.triggered.connect(self.import_data)
        
        if hasattr(self, 'export_data_action') and hasattr(self.export_data_action, 'triggered'):
            self.export_data_action.triggered.connect(self.export_data)
        
        if hasattr(self, 'db_settings_action') and hasattr(self.db_settings_action, 'triggered'):
            self.db_settings_action.triggered.connect(self.show_db_settings)
        
        # 地层分类设置动作信号
        if hasattr(self, 'layer_classification_action') and hasattr(self.layer_classification_action, 'triggered'):
            self.layer_classification_action.triggered.connect(self.show_layer_classification)
        
        # 勘探点分类设置动作信号
        if hasattr(self, 'exploration_point_classification_action') and hasattr(self.exploration_point_classification_action, 'triggered'):
            self.exploration_point_classification_action.triggered.connect(self.show_exploration_point_classification)
            
        # 单位转换动作（如果存在，保持兼容）
        if hasattr(self, 'unit_conversion_action') and hasattr(self.unit_conversion_action, 'triggered'):
            self.unit_conversion_action.triggered.connect(self.show_layer_classification)
        
        # 帮助菜单动作信号
        if hasattr(self, 'help_doc_action') and hasattr(self.help_doc_action, 'triggered'):
            self.help_doc_action.triggered.connect(self.show_help_documentation)
        
        if hasattr(self, 'about_action') and hasattr(self.about_action, 'triggered'):
            self.about_action.triggered.connect(self.show_about_dialog)
        
        # 连接地层菜单动作信号
        if hasattr(self, 'layer_list_action') and hasattr(self.layer_list_action, 'triggered'):
            self.layer_list_action.triggered.connect(lambda: self.open_layers_tab("地层列表"))
        
        # 其他地层菜单动作（可能不存在）
        action_mapping = {
            'standard_strata_action': "标准地层库",
            'drilling_strata_action': "勘探点地层数据",
            'profile_data_action': "剖面图数据"
        }
        for action_name, tab_name in action_mapping.items():
            if hasattr(self, action_name):
                action = getattr(self, action_name)
                if hasattr(action, 'triggered'):
                    action.triggered.connect(lambda checked=False, tab=tab_name: self.open_layers_tab(tab))
        
        # 连接成果输出菜单动作信号
        if hasattr(self, 'statistical_tables_action') and hasattr(self.statistical_tables_action, 'triggered'):
            self.statistical_tables_action.triggered.connect(lambda: self.open_output_tab("统计表格"))
        
        # 其他输出菜单动作（可能不存在）
        action_mapping = {
            'cad_charts_action': "CAD图表",
            'test_curves_action': "试验曲线",
            'report_generation_action': "报告生成"
        }
        for action_name, tab_name in action_mapping.items():
            if hasattr(self, action_name):
                action = getattr(self, action_name)
                if hasattr(action, 'triggered'):
                    action.triggered.connect(lambda checked=False, tab=tab_name: self.open_output_tab(tab))
        
        # 连接地基稳定性评价菜单动作信号
        action_mapping = {
            'liquefaction_evaluation_action': "地震液化判定",
            'collapsibility_evaluation_action': "湿陷性评价",
            'corrosion_evaluation_action': "腐蚀性评价",
            'frost_heave_evaluation_action': "冻胀性评价"
        }
        for action_name, tab_name in action_mapping.items():
            if hasattr(self, action_name):
                action = getattr(self, action_name)
                if hasattr(action, 'triggered'):
                    action.triggered.connect(lambda checked=False, tab=tab_name: self.open_foundation_stability_tab(tab))
        
        # 连接钻孔数据动作信号
        try:
            self.drilling_data_action.triggered.connect(self.open_drills_tab)
        except AttributeError:
            pass
        
        # 连接水质简分析菜单动作信号
        try:
            self.water_quality_analysis_action.triggered.connect(self.open_water_quality_tab)
        except AttributeError:
            pass
        
        # 连接数据校验菜单动作信号
        try:
            self.data_validation_action.triggered.connect(self.open_data_validation_tab)
        except AttributeError:
            pass

        # 连接送样单管理动作信号
        if hasattr(self, 'delivery_order_action') and hasattr(self.delivery_order_action, 'triggered'):
            self.delivery_order_action.triggered.connect(self.open_delivery_order_window)

        
        # 分割器移动信号 - 分割器没有保存为实例属性，所以不需要连接信号
    
    def on_nav_item_clicked(self, item, column):
        """
        导航树项点击事件处理
        
        Args:
            item: 点击的树项
            column: 点击的列
        """
        # 获取节点类型
        item_type = item.data(0, Qt.UserRole)
        
        # 根据节点类型执行相应操作
        if item_type == "project":
            self.open_project_tab()
        elif item_type == "drills":
            self.open_drills_tab()
        elif item_type == "layers":
            self.open_layers_tab()
        elif item_type == "profiles":
            self.open_profiles_tab()
        elif item_type == "columnar":
            self.open_columnar_tab()
        elif item_type == "plan":
            self.open_plan_tab()
        elif item_type == "reports":
            self.open_reports_tab()
        elif item_type == "water_quality":
            self.open_water_quality_tab()
        elif item_type == "tests":
            self.open_field_tests_tab()
        elif item_type == "lab_tests":
            self.open_lab_tests_tab()
        elif item_type == "drilling_images":
            self.open_drilling_images_tab()
        elif item_type == "profile_settings":
            self.open_profile_settings_tab()
        elif item_type == "profile_connections":
            self.open_profile_connections_tab()
        elif item_type == "generate_profile":
            self.open_generate_profile_tab()
    
    def on_tab_close_requested(self, index):
        """
        标签页关闭请求处理
        
        Args:
            index: 标签页索引
        """
        # 不允许关闭最后一个标签页
        if self.tab_widget.count() == 1:
            QMessageBox.information(self, "提示", "不能关闭最后一个标签页")
            return
        
        # 关闭标签页
        self.tab_widget.removeTab(index)
    
    def toggle_nav_panel(self, checked):
        """
        切换导航面板显示/隐藏
        
        Args:
            checked: 是否显示
        """
        # 获取分割器
        splitter = self.centralWidget().layout().itemAt(0).widget()
        if isinstance(splitter, QSplitter):
            # 获取左侧导航面板
            nav_widget = splitter.widget(0)
            nav_widget.setVisible(checked)
    
    def show_layer_classification(self):
        """
        显示地层分类设置窗口
        """
        try:
            from src.ui.modules.layer_classification import LayerClassificationWindow
            layer_classification_window = LayerClassificationWindow(self.business_manager, self)
            layer_classification_window.show()
        except Exception as e:
            logger.error(f"显示地层分类设置窗口失败: {str(e)}")
            import traceback
            logger.error(f"异常堆栈: {traceback.format_exc()}")
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.warning(self, "错误", f"显示地层分类设置窗口失败: {str(e)}")
                
    def show_exploration_point_classification(self):
        """
        显示勘探点分类设置窗口
        """
        try:
            from src.ui.modules.exploration_point_classification import ExplorationPointClassificationWindow
            exploration_point_classification_window = ExplorationPointClassificationWindow(self)
            exploration_point_classification_window.show()
        except Exception as e:
            logger.error(f"显示勘探点分类设置窗口失败: {str(e)}")
            import traceback
            logger.error(f"异常堆栈: {traceback.format_exc()}")
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.warning(self, "错误", f"显示勘探点分类设置窗口失败: {str(e)}")
                
    def on_splitter_moved(self, pos, index):
        """
        分割器移动事件处理
        
        Args:
            pos: 新位置
            index: 分割器索引
        """
        # 这里可以保存分割器位置到设置中
        pass
    
    def new_project(self):
        """
        新建项目 - 显示项目信息输入表单
        """
        try:
            # 导入ProjectInfoDialog类和DatabaseConnectionError异常
            from .project_info_dialog import ProjectInfoDialog
            from src.business.exceptions import DatabaseConnectionError
            
            # 创建项目信息对话框
            dialog = ProjectInfoDialog(self)
            
            # 显示对话框并获取结果
            if dialog.exec_() == QDialog.Accepted:
                # 项目已经在对话框中创建完成并设置为当前项目
                # 获取当前项目信息以验证
                current_project = self.business_manager.get_current_project()
                if current_project and hasattr(current_project, 'project_id'):
                    project_id = current_project.project_id
                    self.update_status_info(f"新项目创建成功并已设置为当前项目: ID={project_id}")
                    self.show_message("成功", "新项目创建成功并已设置为当前项目")
                else:
                    self.update_status_info("新项目创建成功")
                    self.show_message("成功", "新项目创建成功")
                
                # 刷新导航树
                self.refresh_navigation_tree()
                
                # 打开项目信息标签页
                self.open_project_tab()
                
                # 调用封装的方法刷新项目信息显示
                self.refresh_project_info_display()
            else:
                self.update_status_info("取消创建新项目")
        except Exception as e:
            # 处理其他类型的异常
            self.update_status_info(f"创建新项目时出错: {str(e)}")
            self.show_message("错误", f"创建新项目时出错: {str(e)}")
    
    def open_project(self, *args, **kwargs):
        """
        打开项目 - 显示项目选择对话框
        """
        try:
            # 导入ProjectSelectionDialog类
            from .project_selection_dialog import ProjectSelectionDialog
            
            # 创建项目选择对话框
            dialog = ProjectSelectionDialog(self.business_manager, self)
            
            # 显示对话框并获取结果
            if dialog.exec_() == QDialog.Accepted:
                # 获取选择的项目ID
                selected_project_id = dialog.get_selected_project_id()
                
                if selected_project_id:
                    # 调用业务管理器设置当前项目
                    if hasattr(self.business_manager, 'set_current_project'):
                        result = self.business_manager.set_current_project(selected_project_id)
                        if result:
                            # 获取项目信息（包括从project_info表的数据）
                            project_name = "未知项目"
                            if hasattr(self.business_manager, 'current_project') and self.business_manager.current_project:
                                project_data = self.business_manager.current_project
                                project_name = project_data.get('name', '') or project_data.name if hasattr(project_data, 'name') else project_name
                            
                            self.update_status_info(f"项目已打开: {project_name}")
                            
                            # 刷新导航树
                            self.refresh_navigation_tree()
                            
                            # 打开项目信息标签页
                            self.open_project_tab()
                        else:
                            self.update_status_info("打开项目失败")
                            self.show_message("错误", "打开项目失败，请检查数据库连接")
                    else:
                        self.update_status_info("业务管理器不支持设置当前项目")
                        self.show_message("错误", "业务管理器不支持设置当前项目功能")
                else:
                    self.update_status_info("未选择项目")
            else:
                self.update_status_info("取消打开项目")
                
        except Exception as e:
            self.update_status_info(f"打开项目失败: {str(e)}")
            self.show_message("错误", f"打开项目失败: {str(e)}")
    
    def open_project_tab(self):
        """
        打开项目标签页
        确保项目标签页显示当前选中的项目信息
        """
        # 检查是否已存在项目标签页
        index = self.find_tab_index("项目信息")
        
        try:
            # 尝试导入项目管理模块
            from src.modules.project.project_manager_module import ProjectManagerModule
            
            if index >= 0:
                # 如果标签页已存在，尝试刷新其中的项目管理模块内容
                tab_widget = self.tab_widget.widget(index)
                # 查找标签页中的ProjectManagerModule实例
                project_manager = None
                for child in tab_widget.findChildren(QWidget):
                    if isinstance(child, ProjectManagerModule):
                        project_manager = child
                        break
                
                if project_manager:
                    # 刷新项目信息
                    project_manager.load_current_project_info()
                    logger.info("刷新已存在的项目信息标签页")
                else:
                    # 如果找不到ProjectManagerModule实例，重新创建
                    logger.warning("项目标签页中未找到ProjectManagerModule，重新创建")
                    # 清空标签页内容
                    layout = tab_widget.layout()
                    if layout:
                        while layout.count() > 0:
                            item = layout.takeAt(0)
                            widget = item.widget()
                            if widget:
                                widget.deleteLater()
                    else:
                        layout = QVBoxLayout(tab_widget)
                    
                    # 创建新的项目管理器实例
                    project_manager = ProjectManagerModule(self.business_manager)
                    layout.addWidget(project_manager)
                    # 加载当前项目信息
                    project_manager.load_current_project_info()
                
                # 切换到项目标签页
                self.tab_widget.setCurrentIndex(index)
            else:
                # 创建新项目标签页
                project_widget = QWidget()
                project_layout = QVBoxLayout(project_widget)
                
                # 创建项目管理器模块实例
                project_manager = ProjectManagerModule(self.business_manager)
                project_layout.addWidget(project_manager)
                
                # 显式调用加载当前项目信息的方法，确保UI能正确显示项目数据
                project_manager.load_current_project_info()
                
                # 添加标签页
                self.tab_widget.addTab(project_widget, "项目信息")
                
                # 切换到项目标签页
                self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info("项目信息页面已打开并刷新")
            
        except Exception as e:
            # 如果导入失败，显示错误信息
            error_widget = QWidget()
            error_layout = QVBoxLayout(error_widget)
            
            error_label = QLabel(f"无法加载项目管理模块: {str(e)}")
            error_label.setAlignment(Qt.AlignCenter)
            error_label.setStyleSheet("color: red; font-weight: bold;")
            
            error_layout.addWidget(error_label)
            
            # 如果标签页已存在，替换其内容；否则创建新标签页
            if index >= 0:
                self.tab_widget.removeTab(index)
            
            # 添加标签页
            self.tab_widget.addTab(error_widget, "项目信息")
            
            logger.error(f"加载项目管理模块失败: {str(e)}")
            import traceback
            logger.error(f"异常堆栈: {traceback.format_exc()}")
            
            # 切换到项目标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info(f"加载项目管理模块失败: {str(e)}")

    
    def open_drills_tab(self):
        """
        打开钻孔标签页
        """
        # 检查是否已存在钻孔标签页
        index = self.find_tab_index("钻孔数据")
        if index >= 0:
            # 如果钻孔数据标签页已存在，更新其中的当前项目
            tab_widget = self.tab_widget.widget(index)
            # 查找标签页中的钻孔管理实例
            drill_manager = None
            for child in tab_widget.findChildren(QWidget):
                if hasattr(child, 'set_selected_project') or hasattr(child, 'load_data'):
                    drill_manager = child
                    break
            
            if drill_manager:
                # 获取当前打开的项目
                current_project = None
                if hasattr(self.business_manager, 'get_current_project'):
                    current_project = self.business_manager.get_current_project()
                # 更新钻孔数据模块的当前项目
                if hasattr(drill_manager, 'set_selected_project'):
                    drill_manager.set_selected_project(current_project)
                elif hasattr(drill_manager, 'project_id'):
                    drill_manager.project_id = current_project.id
                    drill_manager.load_data()
                logger.info("已更新钻孔数据窗口的当前项目")
            
            # 切换到钻孔数据标签页
            self.tab_widget.setCurrentIndex(index)
            return
        
        try:
            # 尝试使用原有的DrillingPointDialog
            from src.drilling_point_dialog import DrillingPointDialog
            
            # 获取当前打开的项目
            current_project = None
            if hasattr(self.business_manager, 'get_current_project'):
                current_project = self.business_manager.get_current_project()
                
            # 创建钻孔对话框实例
            project_id = current_project.id if current_project else None
            drill_dialog = DrillingPointDialog(project_id=project_id, business_manager=self.business_manager, parent=self)
            
            # 添加标签页
            self.tab_widget.addTab(drill_dialog, "钻孔数据")
            
            # 切换到钻孔数据标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info("钻孔数据页面已打开")
            
        except Exception as e:
            # 如果DrillingPointDialog导入失败，回退到DrillManagerModule
            logger.error(f"DrillingPointDialog初始化失败: {str(e)}")
            try:
                from src.modules.drill.drill_manager_module import DrillManagerModule
                
                # 获取当前打开的项目
                current_project = None
                if hasattr(self.business_manager, 'get_current_project'):
                    current_project = self.business_manager.get_current_project()
                    
                # 创建钻孔管理器模块实例
                drill_manager = DrillManagerModule(self, self.business_manager, current_project)
                
                # 添加标签页
                self.tab_widget.addTab(drill_manager, "钻孔数据")
                
                # 切换到钻孔数据标签页
                self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
                
                self.update_status_info("钻孔数据页面已打开")
                
            except Exception as e2:
                # 如果导入失败，显示错误信息
                error_widget = QWidget()
                error_layout = QVBoxLayout(error_widget)
                
                error_label = QLabel(f"无法加载钻孔管理模块: {str(e2)}")
                error_label.setAlignment(Qt.AlignCenter)
                error_label.setStyleSheet("color: red; font-weight: bold;")
                
                error_layout.addWidget(error_label)
                
                # 添加标签页
                self.tab_widget.addTab(error_widget, "钻孔数据")
                
                # 切换到钻孔数据标签页
                self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
                
                self.update_status_info(f"加载钻孔管理模块失败: {str(e2)}")
    
    def open_layers_tab(self, tab_name="地层列表"):
        """
        打开地层数据标签页
        
        Args:
            tab_name: 要显示的选项卡名称（"地层列表"、"标准地层库"、"勘探点地层数据"、"剖面图数据"）
        """
        # 检查是否已存在地层数据标签页
        index = self.find_tab_index("地层数据")
        if index >= 0:
            self.tab_widget.setCurrentIndex(index)
            # 如果标签页已存在，尝试设置指定的选项卡
            try:
                widget = self.tab_widget.widget(index)
                if hasattr(widget, 'layout') and widget.layout():
                    strata_module = widget.layout().itemAt(0).widget()
                    if hasattr(strata_module, 'set_current_tab'):
                        strata_module.set_current_tab(tab_name)
            except Exception as e:
                logger.warning(f"设置地层数据选项卡失败: {str(e)}")
            return
        
        try:
            # 尝试导入地层管理模块
            from .modules.strata_management import StrataManagementModule
            
            # 创建地层数据标签页
            layers_widget = QWidget()
            layers_layout = QVBoxLayout(layers_widget)
            
            # 创建地层管理器模块实例
            strata_module = StrataManagementModule(self.business_manager)
            layers_layout.addWidget(strata_module)
            
            # 设置初始选项卡
            if hasattr(strata_module, 'set_current_tab'):
                strata_module.set_current_tab(tab_name)
            
            # 添加标签页
            self.tab_widget.addTab(layers_widget, "地层数据")
            
            # 切换到地层数据标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info(f"地层数据页面已打开 - {tab_name}")
            
        except Exception as e:
            # 如果导入失败，显示错误信息
            error_widget = QWidget()
            error_layout = QVBoxLayout(error_widget)
            
            error_label = QLabel(f"无法加载地层管理模块: {str(e)}")
            error_label.setAlignment(Qt.AlignCenter)
            error_label.setStyleSheet("color: red; font-weight: bold;")
            
            error_layout.addWidget(error_label)
            
            # 添加标签页
            self.tab_widget.addTab(error_widget, "地层数据")
            
            # 切换到地层数据标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info(f"加载地层管理模块失败: {str(e)}")
    
    def open_profiles_tab(self):
        """
        打开剖面图标签页
        """
        # 检查是否已存在剖面图标签页
        index = self.find_tab_index("剖面图")
        if index >= 0:
            self.tab_widget.setCurrentIndex(index)
            return
        
        try:
            # 尝试导入剖面图模块
            from src.modules.profile.profile_module import ProfileMapModule
            
            # 创建剖面图标签页
            profiles_widget = QWidget()
            profiles_layout = QVBoxLayout(profiles_widget)
            
            # 创建剖面图模块实例
            profile_module = ProfileMapModule(self.business_manager)
            profiles_layout.addWidget(profile_module)
            
            # 添加标签页
            self.tab_widget.addTab(profiles_widget, "剖面图")
            
            # 切换到剖面图标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info("剖面图页面已打开")
            
        except Exception as e:
            # 如果导入失败，显示错误信息
            error_widget = QWidget()
            error_layout = QVBoxLayout(error_widget)
            
            error_label = QLabel(f"无法加载剖面图模块: {str(e)}")
            error_label.setAlignment(Qt.AlignCenter)
            error_label.setStyleSheet("color: red; font-weight: bold;")
            
            error_layout.addWidget(error_label)
            
            # 添加标签页
            self.tab_widget.addTab(error_widget, "剖面图")
            
            # 切换到剖面图标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info(f"加载剖面图模块失败: {str(e)}")
    
    def open_profile_settings_tab(self):
        """
        打开剖面图设置标签页
        将地层数据窗口的"剖面图数据"标签及上面所有按钮，功能代码移植到此处
        """
        # 检查是否已存在剖面图设置标签页
        index = self.find_tab_index("剖面图设置")
        if index >= 0:
            self.tab_widget.setCurrentIndex(index)
            return
        
        try:
            # 创建剖面图设置标签页
            settings_widget = QWidget()
            layout = QVBoxLayout(settings_widget)
            
            # 操作按钮
            button_layout = QHBoxLayout()
            
            # 从地层管理模块导入功能
            from src.ui.modules.strata_management import StrataManagementModule
            
            # 创建地层管理模块实例
            strata_manager = StrataManagementModule(self.business_manager)
            
            # 获取剖面图数据标签页的内容
            profile_data_tab = strata_manager.create_profile_data_tab()
            
            # 添加到布局
            layout.addWidget(profile_data_tab)
            
            # 添加标签页
            self.tab_widget.addTab(settings_widget, "剖面图设置")
            
            # 切换到剖面图设置标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info("剖面图设置页面已打开")
            
        except Exception as e:
            # 如果导入失败，显示错误信息
            error_widget = QWidget()
            error_layout = QVBoxLayout(error_widget)
            
            error_label = QLabel(f"无法加载剖面图设置模块: {str(e)}")
            error_label.setAlignment(Qt.AlignCenter)
            error_label.setStyleSheet("color: red; font-weight: bold;")
            
            error_layout.addWidget(error_label)
            
            # 添加标签页
            self.tab_widget.addTab(error_widget, "剖面图设置")
            
            # 切换到剖面图设置标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info(f"加载剖面图设置模块失败: {str(e)}")
    
    def open_profile_connections_tab(self):
        """
        打开剖面图连线标签页
        将"剖面图"窗口的"剖面图绘图区"标签及标签上所有按钮，再复制剖面线选择和关联钻孔两个group内所有内容，
        及底部生成剖面图剖面线选择和关联钻孔两个group内所有内容按钮等移植到此处
        """
        # 检查是否已存在剖面图连线标签页
        index = self.find_tab_index("剖面图连线")
        if index >= 0:
            self.tab_widget.setCurrentIndex(index)
            return
        
        try:
            # 尝试导入新创建的剖面图连线模块
            from src.modules.profile.profile_module import ProfileConnectionsModule
            
            # 创建剖面图连线标签页
            connections_widget = QWidget()
            layout = QVBoxLayout(connections_widget)
            
            # 创建剖面图连线模块实例
            profile_module = ProfileConnectionsModule(self.business_manager)
            
            # 添加到布局
            layout.addWidget(profile_module)
            
            # 添加标签页
            self.tab_widget.addTab(connections_widget, "剖面图连线")
            
            # 切换到剖面图连线标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info("剖面图连线页面已打开")
            
        except Exception as e:
            # 如果导入失败，显示错误信息
            error_widget = QWidget()
            error_layout = QVBoxLayout(error_widget)
            
            error_label = QLabel(f"无法加载剖面图连线模块: {str(e)}")
            error_label.setAlignment(Qt.AlignCenter)
            error_label.setStyleSheet("color: red; font-weight: bold;")
            
            error_layout.addWidget(error_label)
            
            # 添加标签页
            self.tab_widget.addTab(error_widget, "剖面图连线")
            
            # 切换到剖面图连线标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info(f"加载剖面图连线模块失败: {str(e)}")
    
    def open_generate_profile_tab(self):
        """
        打开生成剖面图标签页
        将剖面图窗口剩余剖面线选择和关联钻孔两个group内所有内容和剖面图设置标签页，嵌入新建窗口
        """
        # 检查是否已存在生成剖面图标签页
        index = self.find_tab_index("生成剖面图")
        if index >= 0:
            self.tab_widget.setCurrentIndex(index)
            return
        
        try:
            # 尝试导入新创建的生成剖面图模块
            from src.modules.profile.profile_module import GenerateProfileModule
            
            # 创建生成剖面图标签页
            generate_widget = QWidget()
            layout = QVBoxLayout(generate_widget)
            
            # 创建生成剖面图模块实例
            profile_module = GenerateProfileModule(self.business_manager)
            
            # 添加到布局
            layout.addWidget(profile_module)
            
            # 添加标签页
            self.tab_widget.addTab(generate_widget, "生成剖面图")
            
            # 切换到生成剖面图标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info("生成剖面图页面已打开")
            
        except Exception as e:
            # 如果导入失败，显示错误信息
            error_widget = QWidget()
            error_layout = QVBoxLayout(error_widget)
            
            error_label = QLabel(f"无法加载生成剖面图模块: {str(e)}")
            error_label.setAlignment(Qt.AlignCenter)
            error_label.setStyleSheet("color: red; font-weight: bold;")
            
            error_layout.addWidget(error_label)
            
            # 添加标签页
            self.tab_widget.addTab(error_widget, "生成剖面图")
            
            # 切换到生成剖面图标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info(f"加载生成剖面图模块失败: {str(e)}")
    
    def open_columnar_tab(self):
        """
        打开柱状图标签页
        """
        # 检查是否已存在柱状图标签页
        index = self.find_tab_index("柱状图")
        if index >= 0:
            self.tab_widget.setCurrentIndex(index)
            return
        
        try:
            # 尝试导入柱状图模块
            from src.modules.columnar.columnar_module import ColumnarMapModule
            
            # 创建柱状图标签页
            columnar_widget = QWidget()
            columnar_layout = QVBoxLayout(columnar_widget)
            
            # 创建柱状图模块实例
            columnar_module = ColumnarMapModule(self.business_manager)
            columnar_layout.addWidget(columnar_module)
            
            # 添加标签页
            self.tab_widget.addTab(columnar_widget, "柱状图")
            
            # 切换到柱状图标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info("柱状图页面已打开")
            
        except Exception as e:
            # 如果导入失败，显示错误信息
            error_widget = QWidget()
            error_layout = QVBoxLayout(error_widget)
            
            error_label = QLabel(f"无法加载柱状图模块: {str(e)}")
            error_label.setAlignment(Qt.AlignCenter)
            error_label.setStyleSheet("color: red; font-weight: bold;")
            
            error_layout.addWidget(error_label)
            
            # 添加标签页
            self.tab_widget.addTab(error_widget, "柱状图")
            
            # 切换到柱状图标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info(f"加载柱状图模块失败: {str(e)}")
    
    def open_plan_tab(self):
        """
        打开平面图标签页
        """
        # 检查是否已存在平面图标签页
        index = self.find_tab_index("平面图")
        if index >= 0:
            self.tab_widget.setCurrentIndex(index)
            return
        
        try:
            # 尝试导入平面图模块
            from src.modules.plan.plan_module import PlanMapModule
            
            # 创建平面图标签页
            plan_widget = QWidget()
            plan_layout = QVBoxLayout(plan_widget)
            
            # 创建平面图模块实例
            plan_module = PlanMapModule(self.business_manager)
            plan_layout.addWidget(plan_module)
            
            # 添加标签页
            self.tab_widget.addTab(plan_widget, "平面图")
            
            # 切换到平面图标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info("平面图页面已打开")
            
        except Exception as e:
            # 如果导入失败，显示错误信息
            error_widget = QWidget()
            error_layout = QVBoxLayout(error_widget)
            
            error_label = QLabel(f"无法加载平面图模块: {str(e)}")
            error_label.setAlignment(Qt.AlignCenter)
            error_label.setStyleSheet("color: red; font-weight: bold;")
            
            error_layout.addWidget(error_label)
            
            # 添加标签页
            self.tab_widget.addTab(error_widget, "平面图")
            
            # 切换到平面图标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info(f"加载平面图模块失败: {str(e)}")
    
    def open_output_tab(self, tab_name="统计表格"):
        """
        打开成果输出标签页
        
        Args:
            tab_name: 要显示的选项卡名称（"统计表格"、"CAD图表"、"试验曲线"、"报告生成"）
        """
        # 检查是否已存在成果输出标签页
        index = self.find_tab_index("成果输出")
        if index >= 0:
            self.tab_widget.setCurrentIndex(index)
            # 如果标签页已存在，尝试设置指定的选项卡
            try:
                widget = self.tab_widget.widget(index)
                if hasattr(widget, 'layout') and widget.layout():
                    output_module = widget.layout().itemAt(0).widget()
                    if hasattr(output_module, 'set_current_tab'):
                        output_module.set_current_tab(tab_name)
            except Exception as e:
                logger.warning(f"设置成果输出选项卡失败: {str(e)}")
            return
        
        try:
            # 尝试导入成果输出模块
            from .modules.report_output_module import ReportOutputModule
            
            # 创建成果输出标签页
            output_widget = QWidget()
            output_layout = QVBoxLayout(output_widget)
            
            # 创建成果输出模块实例
            output_module = ReportOutputModule(self.business_manager)
            output_layout.addWidget(output_module)
            
            # 设置初始选项卡
            if hasattr(output_module, 'set_current_tab'):
                output_module.set_current_tab(tab_name)
            
            # 添加标签页
            self.tab_widget.addTab(output_widget, "成果输出")
            
            # 切换到成果输出标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info(f"成果输出页面已打开 - {tab_name}")
            
        except Exception as e:
            # 如果导入失败，显示错误信息
            error_widget = QWidget()
            error_layout = QVBoxLayout(error_widget)
            
            error_label = QLabel(f"无法加载成果输出模块: {str(e)}")
            error_label.setAlignment(Qt.AlignCenter)
            error_label.setStyleSheet("color: red; font-weight: bold;")
            
            error_layout.addWidget(error_label)
            
            # 添加标签页
            self.tab_widget.addTab(error_widget, "成果输出")
            
            # 切换到成果输出标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info(f"加载成果输出模块失败: {str(e)}")
    
    def open_foundation_stability_tab(self, tab_name="地震液化判定"):
        """
        打开地基稳定性评价标签页
        
        Args:
            tab_name: 要显示的选项卡名称（"地震液化判定"、"湿陷性评价"、"腐蚀性评价"、"冻胀性评价"）
        """
        # 检查是否已存在地基稳定性评价标签页
        index = self.find_tab_index("地基稳定性评价")
        if index >= 0:
            self.tab_widget.setCurrentIndex(index)
            # 如果标签页已存在，尝试设置指定的选项卡
            try:
                widget = self.tab_widget.widget(index)
                if hasattr(widget, 'layout') and widget.layout():
                    stability_module = widget.layout().itemAt(0).widget()
                    if hasattr(stability_module, 'set_current_tab'):
                        stability_module.set_current_tab(tab_name)
            except Exception as e:
                logger.warning(f"设置地基稳定性评价选项卡失败: {str(e)}")
            return
        
        try:
            # 尝试导入地基稳定性评价模块
            from .modules.foundation_stability_module import FoundationStabilityModule
            
            # 创建地基稳定性评价标签页
            stability_widget = QWidget()
            stability_layout = QVBoxLayout(stability_widget)
            
            # 创建地基稳定性评价模块实例
            stability_module = FoundationStabilityModule(self.business_manager)
            stability_layout.addWidget(stability_module)
            
            # 设置初始选项卡
            if hasattr(stability_module, 'set_current_tab'):
                stability_module.set_current_tab(tab_name)
            
            # 添加标签页
            self.tab_widget.addTab(stability_widget, "地基稳定性评价")
            
            # 切换到地基稳定性评价标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info(f"地基稳定性评价页面已打开 - {tab_name}")
            
        except Exception as e:
            # 如果导入失败，显示错误信息
            error_widget = QWidget()
            error_layout = QVBoxLayout(error_widget)
            
            error_label = QLabel(f"无法加载地基稳定性评价模块: {str(e)}")
            error_label.setAlignment(Qt.AlignCenter)
            error_label.setStyleSheet("color: red; font-weight: bold;")
            
            error_layout.addWidget(error_label)
            
            # 添加标签页
            self.tab_widget.addTab(error_widget, "地基稳定性评价")
            
            # 切换到地基稳定性评价标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info(f"加载地基稳定性评价模块失败: {str(e)}")
    
    def open_water_quality_tab(self):
        """
        打开水质简分析标签页
        """
        # 检查是否已存在水质简分析标签页
        index = self.find_tab_index("水质简分析")
        if index >= 0:
            self.tab_widget.setCurrentIndex(index)
            return
        
        try:
            # 尝试导入水质简分析模块
            from .modules.water_quality_module import WaterQualityModule
            
            # 创建水质简分析标签页
            water_quality_widget = QWidget()
            water_quality_layout = QVBoxLayout(water_quality_widget)
            
            # 创建水质简分析模块实例
            water_quality_module = WaterQualityModule(self.business_manager)
            water_quality_layout.addWidget(water_quality_module)
            
            # 添加标签页
            self.tab_widget.addTab(water_quality_widget, "水质简分析")
            
            # 切换到水质简分析标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info("水质简分析页面已打开")
            
        except Exception as e:
            # 如果导入失败，显示错误信息
            error_widget = QWidget()
            error_layout = QVBoxLayout(error_widget)
            
            error_label = QLabel(f"无法加载水质简分析模块: {str(e)}")
            error_label.setAlignment(Qt.AlignCenter)
            error_label.setStyleSheet("color: red; font-weight: bold;")
            
            error_layout.addWidget(error_label)
            
            # 添加标签页
            self.tab_widget.addTab(error_widget, "水质简分析")
            
            # 切换到水质简分析标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info(f"加载水质简分析模块失败: {str(e)}")
    
    def open_field_tests_tab(self):
        """
        打开野外试验数据标签页
        """
        # 检查是否已存在野外试验数据标签页
        index = self.find_tab_index("野外试验数据")
        if index >= 0:
            self.tab_widget.setCurrentIndex(index)
            return
        
        try:
            # 尝试导入原位测试模块
            from .modules.in_situ_test_module import InSituTestModule
            
            # 创建野外试验数据标签页
            field_tests_widget = QWidget()
            field_tests_layout = QVBoxLayout(field_tests_widget)
            
            # 创建原位测试模块实例
            field_tests_module = InSituTestModule(business_manager=self.business_manager)
            field_tests_layout.addWidget(field_tests_module)
            
            # 添加标签页
            self.tab_widget.addTab(field_tests_widget, "野外试验数据")
            
            # 切换到野外试验数据标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info("野外试验数据页面已打开")
            
        except Exception as e:
            # 如果导入失败，显示错误信息
            error_widget = QWidget()
            error_layout = QVBoxLayout(error_widget)
            
            error_label = QLabel(f"无法加载野外试验数据模块: {str(e)}")
            error_label.setAlignment(Qt.AlignCenter)
            error_label.setStyleSheet("color: red; font-weight: bold;")
            
            error_layout.addWidget(error_label)
            
            # 添加标签页
            self.tab_widget.addTab(error_widget, "野外试验数据")
            
            # 切换到野外试验数据标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info(f"加载野外试验数据模块失败: {str(e)}")
    
    def open_lab_tests_tab(self):
        """
        打开室内试验数据标签页
        """
        # 检查是否已存在室内试验数据标签页
        index = self.find_tab_index("室内试验数据")
        if index >= 0:
            self.tab_widget.setCurrentIndex(index)
            return
        
        try:
            # 尝试导入试验数据模块
            from src.modules.testdata.test_module import TestModule
            
            # 创建室内试验数据标签页
            lab_tests_widget = QWidget()
            lab_tests_layout = QVBoxLayout(lab_tests_widget)
            
            # 创建试验数据模块实例
            lab_tests_module = TestModule(self)
            lab_tests_layout.addWidget(lab_tests_module)
            
            # 添加标签页
            self.tab_widget.addTab(lab_tests_widget, "室内试验数据")
            
            # 切换到室内试验数据标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info("室内试验数据页面已打开")
            
        except Exception as e:
            # 如果导入失败，显示错误信息
            error_widget = QWidget()
            error_layout = QVBoxLayout(error_widget)
            
            error_label = QLabel(f"无法加载室内试验数据模块: {str(e)}")
            error_label.setAlignment(Qt.AlignCenter)
            error_label.setStyleSheet("color: red; font-weight: bold;")
            
            error_layout.addWidget(error_label)
            
            # 添加标签页
            self.tab_widget.addTab(error_widget, "室内试验数据")
            
            # 切换到室内试验数据标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info(f"加载室内试验数据模块失败: {str(e)}")
    
    def open_drilling_images_tab(self):
        """
        打开钻孔影像资料标签页
        """
        # 检查是否已存在钻孔影像资料标签页
        index = self.find_tab_index("钻孔影像资料")
        if index >= 0:
            self.tab_widget.setCurrentIndex(index)
            return
        
        try:
            # 尝试导入钻孔影像资料模块
            from .modules.drilling_images_module import DrillingImagesModule
            
            # 创建钻孔影像资料标签页
            drilling_images_widget = QWidget()
            drilling_images_layout = QVBoxLayout(drilling_images_widget)
            
            # 创建钻孔影像资料模块实例
            drilling_images_module = DrillingImagesModule(self.business_manager, self)
            drilling_images_layout.addWidget(drilling_images_module)
            
            # 添加标签页
            self.tab_widget.addTab(drilling_images_widget, "钻孔影像资料")
            
            # 切换到钻孔影像资料标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info("钻孔影像资料页面已打开")
            
        except Exception as e:
            # 如果导入失败，显示错误信息
            error_widget = QWidget()
            error_layout = QVBoxLayout(error_widget)
            
            error_label = QLabel(f"无法加载钻孔影像资料模块: {str(e)}")
            error_label.setAlignment(Qt.AlignCenter)
            error_label.setStyleSheet("color: red; font-weight: bold;")
            
            error_layout.addWidget(error_label)
            
            # 添加标签页
            self.tab_widget.addTab(error_widget, "钻孔影像资料")
            
            # 切换到钻孔影像资料标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info(f"加载钻孔影像资料模块失败: {str(e)}")
    
    def open_tests_tab(self):
        """
        打开试验数据标签页（兼容旧版本）
        """
        # 默认打开野外试验数据标签页
        self.open_field_tests_tab()
    
    def open_data_validation_tab(self):
        """
        打开数据校验标签页
        """
        # 检查是否已存在数据校验标签页
        index = self.find_tab_index("数据校验")
        if index >= 0:
            self.tab_widget.setCurrentIndex(index)
            return
        
        try:
            # 创建数据校验标签页
            data_validation_widget = QWidget()
            data_validation_layout = QVBoxLayout(data_validation_widget)
            
            # 创建数据校验模块实例
            data_validation_module = DataValidationModule(self, self.business_manager)
            data_validation_layout.addWidget(data_validation_module)
            
            # 添加标签页
            self.tab_widget.addTab(data_validation_widget, "数据校验")
            
            # 切换到数据校验标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info("数据校验页面已打开")
            
        except Exception as e:
            # 如果导入失败，显示错误信息
            error_widget = QWidget()
            error_layout = QVBoxLayout(error_widget)
            
            error_label = QLabel(f"无法加载数据校验模块: {str(e)}")
            error_label.setAlignment(Qt.AlignCenter)
            error_label.setStyleSheet("color: red; font-weight: bold;")
            
            error_layout.addWidget(error_label)
            
            # 添加标签页
            self.tab_widget.addTab(error_widget, "数据校验")
            
            # 切换到数据校验标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info(f"加载数据校验模块失败: {str(e)}")
    
    def open_reports_tab(self):
        """
        打开报告标签页
        """
        # 检查是否已存在报告标签页
        index = self.find_tab_index("报告")
        if index >= 0:
            self.tab_widget.setCurrentIndex(index)
            return
        
        try:
            # 尝试导入报告模块
            from src.modules.report.report_module import ReportModule
            
            # 创建报告标签页
            report_widget = QWidget()
            report_layout = QVBoxLayout(report_widget)
            
            # 创建报告模块实例
            report_module = ReportModule(self.business_manager)
            report_layout.addWidget(report_module)
            
            # 添加标签页
            self.tab_widget.addTab(report_widget, "报告")
            
            # 切换到报告标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info("报告页面已打开")
            
        except Exception as e:
            # 如果导入失败，显示错误信息
            error_widget = QWidget()
            error_layout = QVBoxLayout(error_widget)
            
            error_label = QLabel(f"无法加载报告模块: {str(e)}")
            error_label.setAlignment(Qt.AlignCenter)
            error_label.setStyleSheet("color: red; font-weight: bold;")
            
            error_layout.addWidget(error_label)
            
            # 添加标签页
            self.tab_widget.addTab(error_widget, "报告")
            
            # 切换到报告标签页
            self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
            
            self.update_status_info(f"加载报告模块失败: {str(e)}")
    
    def find_tab_index(self, tab_name):
        """
        查找标签页索引
        
        Args:
            tab_name: 标签页名称
            
        Returns:
            int: 标签页索引，如果不存在返回-1
        """
        for i in range(self.tab_widget.count()):
            if self.tab_widget.tabText(i) == tab_name:
                return i
        return -1
    
    def update_status_info(self, message):
        """
        更新状态栏信息
        
        Args:
            message: 状态信息
        """
        self.status_info.setText(message)
        self.statusBar.showMessage(message, 5000)  # 5秒后自动消失
    
    def update_db_status(self, connected, db_name=""):
        """
        更新数据库连接状态
        
        Args:
            connected: 是否已连接
            db_name: 数据库名称
        """
        if connected:
            status_text = f"数据库: 已连接 - {db_name}"
        else:
            status_text = "数据库: 未连接"
        
        self.db_status.setText(status_text)
    
    def show_message(self, title, message, icon_type=QMessageBox.Information):
        """
        显示消息框
        
        Args:
            title: 标题
            message: 消息内容
            icon_type: 图标类型
        """
        QMessageBox(icon_type, title, message, QMessageBox.Ok, self).exec_()
    
    def refresh_navigation_tree(self):
        """
        刷新导航树 - 更新项目信息显示
        """
        try:
            # 检查是否有当前项目
            if hasattr(self.business_manager, 'get_current_project'):
                current_project = self.business_manager.get_current_project()
                
                # 如果有当前项目，更新导航树中的项目信息
                if current_project:
                    # 查找项目信息节点
                    for i in range(self.nav_tree.topLevelItemCount()):
                        root_item = self.nav_tree.topLevelItem(i)
                        # 检查是否是项目管理根节点
                        if root_item.data(0, Qt.UserRole) == "project_root":
                            # 在项目管理根节点的子节点中查找项目信息节点
                            for j in range(root_item.childCount()):
                                child_item = root_item.child(j)
                                if child_item.data(0, Qt.UserRole) == "project":
                                    # 更新项目名称显示
                                    if isinstance(current_project, dict):
                                        project_name = current_project.get('project_name', current_project.get('name', '项目信息'))
                                    else:
                                        project_name = getattr(current_project, 'project_name', getattr(current_project, 'name', '项目信息'))
                                    child_item.setText(0, f"项目信息 - {project_name}")
                                    break
            
            # 展开所有节点
            self.nav_tree.expandAll()
            
            self.update_status_info("导航树已刷新")
            
        except Exception as e:
            logger.warning(f"刷新导航树失败: {str(e)}")
            
    def refresh_project_info_display(self):
        """
        刷新所有项目信息显示组件
        确保所有相关窗口和标签页都显示最新的项目信息
        """
        try:
            # 获取当前项目
            current_project = None
            if hasattr(self.business_manager, 'get_current_project'):
                current_project = self.business_manager.get_current_project()
                logger.info(f"准备刷新项目信息显示，当前项目ID: {current_project.id if current_project else '无'}")
            
            # 首先尝试刷新project_tab_widget中的项目信息
            if hasattr(self, 'project_tab_widget'):
                for i in range(self.project_tab_widget.count()):
                    widget = self.project_tab_widget.widget(i)
                    if hasattr(widget, 'load_current_project_info'):
                        widget.load_current_project_info()
                        logger.info(f"成功刷新项目标签页 {i} 的项目信息")
            
            # 然后尝试刷新主标签页中的项目管理模块
            index = self.find_tab_index("项目信息")
            if index >= 0:
                tab_widget = self.tab_widget.widget(index)
                for child in tab_widget.findChildren(QWidget):
                    if hasattr(child, 'load_current_project_info'):
                        child.load_current_project_info()
                        logger.info("成功刷新主标签页中的项目信息")
                        break
            
            # 刷新钻孔数据窗口的当前项目
            index = self.find_tab_index("钻孔数据")
            if index >= 0:
                tab_widget = self.tab_widget.widget(index)
                for child in tab_widget.findChildren(QWidget):
                    if hasattr(child, 'load_drills') and hasattr(child, 'set_selected_project'):
                        child.set_selected_project(current_project)
                        logger.info("成功刷新钻孔数据窗口的当前项目")
                        break
            
            logger.info("项目信息显示刷新完成")
            
        except Exception as e:
            logger.error(f"刷新项目信息显示失败: {str(e)}")
            console_logger.error(f"刷新项目信息显示失败: {str(e)}")
    
    def closeEvent(self, event):
        """
        关闭窗口事件处理
        
        Args:
            event: 事件对象
        """
        # 询问是否确认退出
        reply = QMessageBox.question(
            self, 
            "确认退出", 
            "确定要退出系统吗？", 
            QMessageBox.Yes | QMessageBox.No, 
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # 断开数据库连接
            try:
                # 适配不同版本的断开连接方法名
                if hasattr(self.business_manager, 'disconnect_db'):
                    self.business_manager.disconnect_db()
                elif hasattr(self.business_manager, 'disconnect'):
                    self.business_manager.disconnect()
            except Exception as e:
                pass
            
            # 关闭窗口
            event.accept()
        else:
            event.ignore()
    
    def save_current_project(self):
        """
        保存当前项目
        """
        try:
            # 获取当前标签页
            current_index = self.tab_widget.currentIndex()
            current_tab = self.tab_widget.widget(current_index)
            tab_text = self.tab_widget.tabText(current_index)
            
            # 根据标签页类型调用不同的保存方法
            if tab_text == "项目信息" and hasattr(current_tab, 'save_project'):
                current_tab.save_project()
                self.update_status_info("项目保存成功")
            else:
                self.show_message("提示", "请先打开项目信息页面再保存")
        except Exception as e:
            self.update_status_info(f"保存项目失败: {str(e)}")
            self.show_message("错误", f"保存项目失败: {str(e)}")
    
    def import_data(self):
        """
        导入数据
        """
        try:
            from PyQt5.QtWidgets import QFileDialog
            
            # 显示文件选择对话框
            file_path, _ = QFileDialog.getOpenFileName(
                self, 
                "导入数据", 
                "", 
                "Excel Files (*.xlsx *.xls);;CSV Files (*.csv);;All Files (*)"
            )
            
            if file_path:
                # 这里可以根据文件类型调用不同的导入方法
                self.update_status_info(f"正在导入数据: {file_path}")
                
                # 获取当前项目数据
                if self.business_manager and self.business_manager.get_current_project():
                    try:
                        # 导入Excel数据
                        if file_path.lower().endswith(('.xlsx', '.xls')):
                            success = self._import_excel_data(file_path)
                        # 导入CSV数据
                        elif file_path.lower().endswith('.csv'):
                            success = self._import_csv_data(file_path)
                        else:
                            self.show_message("错误", "不支持的文件格式")
                            return
                            
                        if success:
                            self.update_status_info("数据导入成功")
                            self.show_message("成功", "数据导入成功")
                        else:
                            self.update_status_info("数据导入失败")
                            self.show_message("错误", "数据导入失败")
                    except Exception as import_error:
                        self.update_status_info(f"数据导入失败: {str(import_error)}")
                        self.show_message("错误", f"数据导入失败: {str(import_error)}")
                else:
                    self.show_message("错误", "请先打开一个项目")
        except Exception as e:
            self.update_status_info(f"数据导入失败: {str(e)}")
            self.show_message("错误", f"数据导入失败: {str(e)}")
    
    def export_data(self):
        """
        导出数据
        """
        try:
            from PyQt5.QtWidgets import QFileDialog
            
            # 显示文件保存对话框
            file_path, _ = QFileDialog.getSaveFileName(
                self, 
                "导出数据", 
                "", 
                "Excel Files (*.xlsx);;CSV Files (*.csv)"
            )
            
            if file_path:
                # 这里可以根据文件类型调用不同的导出方法
                self.update_status_info(f"正在导出数据: {file_path}")
                
                # 获取当前项目数据
                if self.business_manager and self.business_manager.get_current_project():
                    try:
                        # 导出Excel数据
                        if file_path.lower().endswith(('.xlsx', '.xls')):
                            success = self._export_excel_data(file_path)
                        # 导出CSV数据
                        elif file_path.lower().endswith('.csv'):
                            success = self._export_csv_data(file_path)
                        else:
                            self.show_message("错误", "不支持的文件格式")
                            return
                            
                        if success:
                            self.update_status_info("数据导出成功")
                            self.show_message("成功", "数据导出成功")
                        else:
                            self.update_status_info("数据导出失败")
                            self.show_message("错误", "数据导出失败")
                    except Exception as export_error:
                        self.update_status_info(f"数据导出失败: {str(export_error)}")
                        self.show_message("错误", f"数据导出失败: {str(export_error)}")
                else:
                    self.show_message("错误", "请先打开一个项目")
        except Exception as e:
            self.update_status_info(f"数据导出失败: {str(e)}")
            self.show_message("错误", f"数据导出失败: {str(e)}")
    
    def _import_excel_data(self, file_path: str) -> bool:
        """
        导入Excel数据
        
        Args:
            file_path: Excel文件路径
            
        Returns:
            bool: 是否成功
        """
        try:
            from src.utils.excel_importer import ExcelImporter
            
            importer = ExcelImporter()
            
            # 导入钻孔数据
            drilling_data = importer.import_drilling_data(file_path)
            if drilling_data:
                for drill_data in drilling_data:
                    if self.business_manager.drilling_manager.create_drilling_from_dict(drill_data):
                        self.update_status_info(f"成功导入钻孔: {drill_data.get('drilling_code', 'Unknown')}")
            
            # 导入地层数据
            strata_data = importer.import_strata_data(file_path)
            if strata_data:
                for stratum_data in strata_data:
                    if self.business_manager.stratum_manager.create_stratum_from_dict(stratum_data):
                        self.update_status_info(f"成功导入地层: {stratum_data.get('stratum_name', 'Unknown')}")
            
            return True
            
        except Exception as e:
            logger.error(f"导入Excel数据失败: {str(e)}")
            return False
    
    def _import_csv_data(self, file_path: str) -> bool:
        """
        导入CSV数据
        
        Args:
            file_path: CSV文件路径
            
        Returns:
            bool: 是否成功
        """
        try:
            import csv
            
            with open(file_path, 'r', encoding='utf-8-sig') as csvfile:
                # 尝试检测文件类型并导入
                reader = csv.DictReader(csvfile)
                
                # 简单的数据导入逻辑
                imported_count = 0
                for row in reader:
                    # 根据列名判断数据类型
                    if 'drilling_code' in row:
                        # 钻孔数据
                        if self.business_manager.drilling_manager.create_drilling_from_dict(row):
                            imported_count += 1
                    elif 'stratum_name' in row:
                        # 地层数据
                        if self.business_manager.stratum_manager.create_stratum_from_dict(row):
                            imported_count += 1
                
                self.update_status_info(f"成功导入 {imported_count} 条记录")
                return True
                
        except Exception as e:
            logger.error(f"导入CSV数据失败: {str(e)}")
            return False
    
    def _export_excel_data(self, file_path: str) -> bool:
        """
        导出到Excel文件
        
        Args:
            file_path: Excel文件路径
            
        Returns:
            bool: 是否成功
        """
        try:
            from src.utils.excel_exporter import ExcelExporter
            
            current_project = self.business_manager.get_current_project()
            if not current_project:
                return False
            
            exporter = ExcelExporter()
            
            # 收集当前项目的所有数据
            project_data = {
                'project': current_project.to_dict(),
                'drillings': [],
                'strata': [],
                'field_tests': [],
                'lab_tests': []
            }
            
            # 获取钻孔数据
            if hasattr(current_project, 'project_id'):
                drillings = self.business_manager.drilling_manager.get_drillings_by_project(current_project.project_id)
                for drilling in drillings:
                    project_data['drillings'].append(drilling.to_dict())
                    
                    # 获取地层信息
                    strata = self.business_manager.stratum_manager.get_strata_by_drilling(drilling.id)
                    for stratum in strata:
                        project_data['strata'].append(stratum.to_dict())
                    
                    # 获取现场测试数据
                    tests = self.business_manager.test_manager.get_tests_by_drilling(drilling.id)
                    for test in tests:
                        project_data['field_tests'].append(test.to_dict())
            
            # 导出各种统计表格
            table_types = ['勘探点一览表', '地层分布一览表', '土工试验数据汇总表']
            success = exporter.export_statistical_tables(project_data, table_types, file_path)
            
            return success
            
        except Exception as e:
            logger.error(f"导出Excel数据失败: {str(e)}")
            return False
    
    def _export_csv_data(self, file_path: str) -> bool:
        """
        导出到CSV文件
        
        Args:
            file_path: CSV文件路径
            
        Returns:
            bool: 是否成功
        """
        try:
            import csv
            
            current_project = self.business_manager.get_current_project()
            if not current_project:
                return False
            
            # 获取钻孔数据并导出
            if hasattr(current_project, 'project_id'):
                drillings = self.business_manager.drilling_manager.get_drillings_by_project(current_project.project_id)
                
                if drillings:
                    with open(file_path, 'w', newline='', encoding='utf-8-sig') as csvfile:
                        fieldnames = [
                            'drilling_code', 'drilling_name', 'x_coordinate', 'y_coordinate', 
                            'ground_elevation', 'drilling_depth', 'drilling_date', 'drilling_type'
                        ]
                        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                        writer.writeheader()
                        
                        for drilling in drillings:
                            row = drilling.to_dict()
                            # 只写出指定字段
                            filtered_row = {k: row.get(k, '') for k in fieldnames}
                            writer.writerow(filtered_row)
            
            return True
            
        except Exception as e:
            logger.error(f"导出CSV数据失败: {str(e)}")
            return False
    
    def show_db_settings(self):
        """
        显示数据库设置
        """
        try:
            from PyQt5.QtWidgets import QDialog, QFormLayout, QLineEdit, QPushButton, QVBoxLayout, QHBoxLayout
            
            # 创建设置对话框
            dialog = QDialog(self)
            dialog.setWindowTitle("数据库设置")
            dialog.resize(400, 200)
            
            # 创建布局
            main_layout = QVBoxLayout(dialog)
            form_layout = QFormLayout()
            
            # 创建数据库路径输入框
            db_path_edit = QLineEdit()
            if hasattr(self.business_manager, 'db_manager') and hasattr(self.business_manager.db_manager, 'db_path'):
                db_path_edit.setText(self.business_manager.db_manager.db_path)
            
            form_layout.addRow("数据库路径:", db_path_edit)
            
            # 创建按钮
            button_layout = QHBoxLayout()
            ok_button = QPushButton("确定")
            cancel_button = QPushButton("取消")
            
            button_layout.addWidget(ok_button)
            button_layout.addWidget(cancel_button)
            
            # 添加到主布局
            main_layout.addLayout(form_layout)
            main_layout.addLayout(button_layout)
            
            # 连接信号
            ok_button.clicked.connect(dialog.accept)
            cancel_button.clicked.connect(dialog.reject)
            
            # 显示对话框
            if dialog.exec_() == QDialog.Accepted:
                # 实现数据库路径更新逻辑
                new_db_path = db_path_edit.text().strip()
                
                if not new_db_path:
                    self.show_message("错误", "数据库路径不能为空")
                    return
                
                # 验证路径是否存在
                import os
                db_dir = os.path.dirname(new_db_path)
                if db_dir and not os.path.exists(db_dir):
                    try:
                        os.makedirs(db_dir, exist_ok=True)
                    except Exception as path_error:
                        self.show_message("错误", f"无法创建数据库目录: {str(path_error)}")
                        return
                
                # 保存配置到配置文件
                try:
                    import json
                    config_path = os.path.join(os.path.dirname(__file__), '../../configs/app_config.json')
                    
                    # 读取现有配置
                    config = {}
                    if os.path.exists(config_path):
                        with open(config_path, 'r', encoding='utf-8') as f:
                            config = json.load(f)
                    
                    # 更新数据库路径配置
                    if 'database' not in config:
                        config['database'] = {}
                    config['database']['path'] = new_db_path
                    
                    # 保存配置
                    with open(config_path, 'w', encoding='utf-8') as f:
                        json.dump(config, f, ensure_ascii=False, indent=2)
                    
                    self.update_status_info(f"数据库路径已更新: {new_db_path}")
                    self.show_message("成功", "数据库设置已更新，需要重启应用生效")
                    
                except Exception as config_error:
                    self.show_message("错误", f"保存配置失败: {str(config_error)}")
        except Exception as e:
            self.update_status_info(f"显示数据库设置失败: {str(e)}")
            self.show_message("错误", f"显示数据库设置失败: {str(e)}")
    
    def show_help_documentation(self):
        """
        显示帮助文档
        """
        self.show_message("帮助文档", "帮助文档功能正在开发中...")
    
    def show_about_dialog(self):
        """
        显示关于对话框
        """
        self.show_message(
            "关于", 
            "工程地质勘察系统 v1.0\n\n" +
            "用于岩土工程勘察数据管理、分析和可视化的专业软件。\n\n" +
            "© 2024 工程地质勘察系统开发团队"
        )
    
    def show_layer_classification(self):
        """
        显示地层分类设置窗口
        """
        if LayerClassificationWindow:
            try:
                self.layer_classification_window = LayerClassificationWindow(self.business_manager, self)
                self.layer_classification_window.show()
            except Exception as e:
                logger.error(f"显示地层分类设置窗口失败: {str(e)}")
                QMessageBox.warning(self, "错误", f"显示地层分类设置窗口失败: {str(e)}")
        else:
            QMessageBox.warning(self, "错误", "地层分类模块未正确导入")
    
    def open_delivery_order_window(self):
        """
        打开送样单管理窗口
        """
        try:
            # 尝试导入送样单窗口类
            from .delivery_order_window import DeliveryOrderWindow
            
            # 创建送样单窗口实例
            delivery_order_window = DeliveryOrderWindow(self.business_manager, self)
            delivery_order_window.show()
            
            self.update_status_info("送样单管理窗口已打开")
            
        except Exception as e:
            # 如果导入失败，显示错误信息
            logger.error(f"显示送样单管理窗口失败: {str(e)}")
            import traceback
            logger.error(f"异常堆栈: {traceback.format_exc()}")
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.warning(self, "错误", f"显示送样单管理窗口失败: {str(e)}")

# 示例用法
if __name__ == "__main__":
    # 创建应用程序
    app = QApplication(sys.argv)
    
    # 设置应用程序样式
    app.setStyle("Fusion")
    
    # 创建主窗口
    window = MainWindow()
    window.show()
    
    # 运行应用程序
    sys.exit(app.exec_())