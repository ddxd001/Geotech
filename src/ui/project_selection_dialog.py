#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
项目选择对话框
显示项目列表供用户选择
"""

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QHeaderView, QLabel, QMessageBox
)
from PyQt5.QtCore import Qt, pyqtSignal


class ProjectSelectionDialog(QDialog):
    """
    项目选择对话框
    """
    
    project_selected = pyqtSignal(dict)  # 项目选择信号
    
    def __init__(self, business_manager, parent=None):
        """
        初始化对话框
        
        Args:
            business_manager: 业务管理器
            parent: 父窗口
        """
        super().__init__(parent)
        self.business_manager = business_manager
        self.selected_project = None
        
        self.setWindowTitle("选择项目")
        self.setModal(True)
        self.resize(600, 400)
        
        self.init_ui()
        self.load_projects()
    
    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout(self)
        
        # 标题
        title_label = QLabel("请选择要打开的项目:")
        title_label.setStyleSheet("font-size: 14px; font-weight: bold; margin: 10px;")
        layout.addWidget(title_label)
        
        # 项目表格
        self.project_table = QTableWidget()
        self.project_table.setColumnCount(2)
        self.project_table.setHorizontalHeaderLabels(["项目编号", "项目名称"])
        self.project_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.project_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.project_table.setSelectionMode(QTableWidget.SingleSelection)
        self.project_table.setEditTriggers(QTableWidget.NoEditTriggers)  # 禁止编辑
        self.project_table.doubleClicked.connect(self.on_double_click)
        self.project_table.itemSelectionChanged.connect(self.selection_changed)
        layout.addWidget(self.project_table)
        
        # 按钮区域
        button_layout = QHBoxLayout()
        
        self.ok_button = QPushButton("确定")
        self.ok_button.clicked.connect(self.on_ok_clicked)
        self.ok_button.setEnabled(False)  # 初始禁用
        
        self.cancel_button = QPushButton("取消")
        self.cancel_button.clicked.connect(self.reject)
        
        button_layout.addStretch()
        button_layout.addWidget(self.ok_button)
        button_layout.addWidget(self.cancel_button)
        
        layout.addLayout(button_layout)
    
    def load_projects(self):
        """加载项目列表"""
        try:
            # 添加日志
            import logging
            logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            logger = logging.getLogger('ProjectSelectionDialog')
            logger.info("开始加载项目列表")
            
            # 获取项目列表
            projects = self.business_manager.get_all_projects()
            logger.info(f"获取到的项目数量: {len(projects)}")
            
            self.project_table.setRowCount(len(projects))
            
            for row, project in enumerate(projects):
                # 项目编号 - 安全获取，优先使用code或project_code字段，最后才使用id字段
                display_id = ''
                # 优先使用code或project_code字段
                if hasattr(project, 'code') and project.code:
                    display_id = str(project.code)
                elif hasattr(project, 'project_code') and project.project_code:
                    display_id = str(project.project_code)
                # 对于字典类型
                elif hasattr(project, 'get'):
                    display_id = str(project.get('code', '') or project.get('project_code', ''))
                # 只有在上述字段都不存在时才使用id字段
                elif hasattr(project, 'id'):
                    display_id = str(project.id)
                elif hasattr(project, 'project_id'):
                    display_id = str(project.project_id)
                elif hasattr(project, 'get'):
                    display_id = str(project.get('id', '') or project.get('project_id', ''))
                
                # 显示项目编号
                project_id_item = QTableWidgetItem(display_id)
                project_id_item.setFlags(Qt.ItemIsSelectable | Qt.ItemIsEnabled)
                # 存储完整项目对象到表格项中，用于后续获取真实ID
                project_id_item.setData(Qt.UserRole, project)
                self.project_table.setItem(row, 0, project_id_item)
                
                # 项目名称 - 安全获取，支持对象和字典两种格式
                project_name = ''
                if hasattr(project, 'project_name'):
                    project_name = str(project.project_name)
                elif hasattr(project, 'name'):
                    project_name = str(project.name)
                elif hasattr(project, 'get'):
                    project_name = str(project.get('project_name', '') or project.get('name', ''))
                
                project_name_item = QTableWidgetItem(project_name)
                project_name_item.setFlags(Qt.ItemIsSelectable | Qt.ItemIsEnabled)
                self.project_table.setItem(row, 1, project_name_item)
            
            # 如果没有项目，显示提示
            if not projects:
                self.project_table.setRowCount(1)
                no_data_item = QTableWidgetItem("暂无项目数据")
                no_data_item.setFlags(Qt.ItemIsSelectable | Qt.ItemIsEnabled)
                self.project_table.setItem(0, 0, no_data_item)
                self.project_table.setSpan(0, 0, 1, 2)
                
        except Exception as e:
            QMessageBox.warning(self, "错误", f"加载项目列表失败: {str(e)}")
    
    def on_double_click(self, index):
        """双击选择项目"""
        if self.project_table.rowCount() > 0:
            self.on_ok_clicked()
    
    def on_ok_clicked(self):
        """确定按钮点击事件"""
        current_row = self.project_table.currentRow()
        if current_row >= 0:
            # 获取选中的项目信息和显示的项目编号
            display_id = self.project_table.item(current_row, 0).text()
            
            # 获取真实的数据库ID（从存储的项目对象中）
            project_item = self.project_table.item(current_row, 0)
            project = project_item.data(Qt.UserRole)
            real_project_id = None
            
            # 尝试获取真实的数据库ID
            if project:
                if hasattr(project, 'project_id'):
                    real_project_id = project.project_id
                elif hasattr(project, 'get'):
                    real_project_id = project.get('project_id')
                elif hasattr(project, 'project_id'):
                    real_project_id = project.id
                elif hasattr(project, 'get'):
                    real_project_id = project.get('project_id')
            
            # 如果无法获取真实ID，使用显示的ID作为备选
            if real_project_id is None:
                real_project_id = display_id
            
            # 从业务管理器获取最新的项目信息（确保使用最新的数据库数据）
            project_name = self.project_table.item(current_row, 1).text()  # 先从表格获取作为备选
            try:
                # 尝试从业务管理器获取最新的项目信息
                if self.business_manager and hasattr(self.business_manager, 'get_project_by_id'):
                    latest_project = self.business_manager.get_project_by_id(real_project_id)
                    if latest_project:
                        if hasattr(latest_project, 'project_name'):
                            project_name = latest_project.project_name
                        elif hasattr(latest_project, 'name'):
                            project_name = latest_project.name
                        elif hasattr(latest_project, 'get'):
                            project_name = latest_project.get('project_name', '') or latest_project.get('name', '')
                        
                        # 同步更新表格中的项目名称（保持UI数据最新）
                        self.project_table.item(current_row, 1).setText(project_name)
            except Exception as e:
                # 如果获取最新信息失败，继续使用表格中的数据
                import logging
                logging.warning(f"获取最新项目信息失败: {str(e)}")
                pass
            
            # 构建标准格式的项目信息字典
            self.selected_project = {
                'project_id': real_project_id,  # 使用真实的数据库ID
                'display_id': display_id,       # 保存显示的项目编号
                'project_name': project_name
            }
            
            # 确保项目信息完整
            self.project_selected.emit(self.selected_project)
            self.accept()
        else:
            QMessageBox.warning(self, "提示", "请先选择一个项目")
    
    def get_selected_project(self):
        """获取选中的项目"""
        return self.selected_project
    
    def get_selected_project_id(self):
        """获取选中项目的ID
        
        Returns:
            str: 选中项目的ID，如果没有选中项目则返回None
        """
        if self.selected_project:
            return self.selected_project.get('project_id')
        return None
    
    def showEvent(self, event):
        """显示事件"""
        super().showEvent(event)
        # 清空选择
        self.project_table.clearSelection()
        self.ok_button.setEnabled(False)
    
    def selection_changed(self):
        """选择变化事件"""
        has_selection = self.project_table.currentRow() >= 0
        self.ok_button.setEnabled(has_selection)