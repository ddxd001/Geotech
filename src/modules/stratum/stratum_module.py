#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
地层管理模块
实现地层数据的管理、编辑、查询等功能
"""

import sys
import os
import json
from datetime import datetime
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem, 
    QPushButton, QGroupBox, QFormLayout, QLineEdit, QComboBox, QSpinBox,
    QDoubleSpinBox, QLabel, QMessageBox, QHeaderView, QSplitter, 
    QTabWidget, QDialog, QDialogButtonBox, QColorDialog, QProgressDialog
)
from PyQt5.QtCore import Qt, QSize, pyqtSignal, QThread
from PyQt5.QtGui import QColor, QBrush

from business.business_manager import BusinessManager

# 导入错误处理模块
from utils.error_handler import ErrorHandler, handle_error, AppError
# 导入性能优化模块
from utils.performance_optimizer import (
    cached, async_task, performance_measure, 
    RESOURCE_OPTIMIZER, ASYNC_MANAGER
)


class StratumModule(QWidget):
    """
    地层管理模块类
    """
    # 定义信号
    data_loaded = pyqtSignal(list)
    operation_completed = pyqtSignal(bool, str)
    
    def __init__(self, parent=None):
        """
        初始化地层管理模块
        
        Args:
            parent: 父窗口部件
        """
        super().__init__(parent)
        
        # 业务管理器
        self.business_manager = None
        if parent and hasattr(parent, 'business_manager'):
            self.business_manager = parent.business_manager
        else:
            # 如果没有提供业务管理器，则创建一个
            self.business_manager = BusinessManager()
            self.business_manager.connect()
        
        # 当前选中的地层ID
        self.current_stratum_id = None
        
        # 初始化错误处理器
        self.error_handler = ErrorHandler()
        
        # 初始化性能优化相关组件
        self._init_performance_optimizations()
        
        # 初始化UI
        self.init_ui()
        
        # 加载地层数据
        self.load_stratum_data()
    
    def _init_performance_optimizations(self):
        """
        初始化性能优化组件
        """
        # 创建对象池（例如用于创建表格项）
        RESOURCE_OPTIMIZER.create_object_pool(
            pool_name='table_items',
            create_func=lambda: QTableWidgetItem(),
            max_size=1000,
            validate_func=lambda obj: isinstance(obj, QTableWidgetItem)
        )
        
        # 连接信号
        self.data_loaded.connect(self._on_data_loaded)
        self.operation_completed.connect(self._on_operation_completed)
    
    def init_ui(self):
        """
        初始化用户界面
        """
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 创建分割器
        splitter = QSplitter(Qt.Horizontal)
        
        # 创建左侧数据列表
        self.create_stratum_list_panel(splitter)
        
        # 创建右侧编辑面板
        self.create_edit_panel(splitter)
        
        # 设置分割器比例
        splitter.setSizes([400, 600])
        
        # 创建按钮组
        self.create_action_buttons(main_layout)
        
        # 添加分割器到主布局
        main_layout.addWidget(splitter)
        
        # 设置样式
        self.setStyleSheet("""
            QGroupBox { font-weight: bold; margin-top: 10px; }
            QPushButton { padding: 8px 12px; margin: 5px; }
            QTableWidget { font-size: 12px; }
            QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox { padding: 5px; }
        """)
    
    def create_stratum_list_panel(self, parent):
        """
        创建地层列表面板
        
        Args:
            parent: 父窗口部件
        """
        # 创建面板
        panel = QWidget(parent)
        panel_layout = QVBoxLayout(panel)
        
        # 添加标题
        title_label = QLabel("地层列表")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        panel_layout.addWidget(title_label)
        
        # 创建表格
        self.stratum_table = QTableWidget()
        self.stratum_table.setColumnCount(5)
        self.stratum_table.setHorizontalHeaderLabels(["地层编号", "地层名称", "地层颜色", "地层描述", "备注"])
        
        # 设置表格属性
        self.stratum_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.stratum_table.setAlternatingRowColors(True)
        self.stratum_table.setSelectionBehavior(QTableWidget.SelectRows)
        
        # 连接选择事件
        self.stratum_table.itemSelectionChanged.connect(self.on_stratum_selected)
        
        panel_layout.addWidget(self.stratum_table)
    
    def create_edit_panel(self, parent):
        """
        创建编辑面板
        
        Args:
            parent: 父窗口部件
        """
        # 创建面板
        panel = QWidget(parent)
        panel_layout = QVBoxLayout(panel)
        
        # 添加标题
        title_label = QLabel("地层信息编辑")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        panel_layout.addWidget(title_label)
        
        # 创建表单组
        form_group = QGroupBox("地层属性")
        form_layout = QFormLayout()
        
        # 地层编号
        self.stratum_code_edit = QLineEdit()
        form_layout.addRow("地层编号:", self.stratum_code_edit)
        
        # 地层名称
        self.stratum_name_edit = QLineEdit()
        form_layout.addRow("地层名称:", self.stratum_name_edit)
        
        # 地层颜色
        color_layout = QHBoxLayout()
        self.color_label = QLabel()
        self.color_label.setFixedSize(30, 25)
        self.color_label.setStyleSheet("background-color: #87CEEB;")
        self.color_button = QPushButton("选择颜色")
        self.color_button.clicked.connect(self.select_color)
        color_layout.addWidget(self.color_label)
        color_layout.addWidget(self.color_button)
        form_layout.addRow("地层颜色:", color_layout)
        
        # 地层描述
        self.stratum_desc_edit = QLineEdit()
        form_layout.addRow("地层描述:", self.stratum_desc_edit)
        
        # 备注
        self.stratum_remark_edit = QLineEdit()
        form_layout.addRow("备注:", self.stratum_remark_edit)
        
        form_group.setLayout(form_layout)
        panel_layout.addWidget(form_group)
        
        # 添加占位符
        panel_layout.addStretch()
    
    def create_action_buttons(self, parent_layout):
        """
        创建操作按钮
        
        Args:
            parent_layout: 父布局
        """
        button_layout = QHBoxLayout()
        
        # 添加地层按钮
        self.add_button = QPushButton("添加地层")
        self.add_button.clicked.connect(self.add_stratum)
        button_layout.addWidget(self.add_button)
        
        # 更新地层按钮
        self.update_button = QPushButton("更新地层")
        self.update_button.clicked.connect(self.update_stratum)
        self.update_button.setEnabled(False)
        button_layout.addWidget(self.update_button)
        
        # 删除地层按钮
        self.delete_button = QPushButton("删除地层")
        self.delete_button.clicked.connect(self.delete_stratum)
        self.delete_button.setEnabled(False)
        button_layout.addWidget(self.delete_button)
        
        # 清空表单按钮
        self.clear_button = QPushButton("清空表单")
        self.clear_button.clicked.connect(self.clear_form)
        button_layout.addWidget(self.clear_button)
        
        # 刷新数据按钮
        self.refresh_button = QPushButton("刷新数据")
        self.refresh_button.clicked.connect(self.load_stratum_data)
        button_layout.addWidget(self.refresh_button)
        
        parent_layout.addLayout(button_layout)
    
    def select_color(self):
        """
        选择地层颜色
        """
        color = QColorDialog.getColor(QColor("#87CEEB"), self, "选择地层颜色")
        if color.isValid():
            self.color_label.setStyleSheet(f"background-color: {color.name()};")
    
    @handle_error
    def load_stratum_data(self):
        """
        加载地层数据
        """
        # 显示加载进度对话框
        self.progress_dialog = QProgressDialog("正在加载地层数据...", "取消", 0, 100, self)
        self.progress_dialog.setWindowTitle("加载进度")
        self.progress_dialog.setWindowModality(Qt.WindowModal)
        self.progress_dialog.setMinimumDuration(0)
        self.progress_dialog.setValue(10)
        
        # 异步加载数据
        self._async_load_stratum_data()
    
    def _async_load_stratum_data(self):
        """
        异步加载地层数据
        """
        @async_task(callback=self._on_data_load_complete, priority=1)
        def load_data_task():
            """加载数据的任务函数"""
            # 模拟进度
            for progress in range(10, 90, 10):
                # 使用信号更新进度
                self.progress_dialog.setValue(progress)
                if self.progress_dialog.wasCanceled():
                    raise AppError("操作取消", "数据加载已取消")
                import time
                time.sleep(0.1)  # 模拟加载过程
            
            # 获取地层数据
            stratum_data = self._get_stratum_data()
            
            # 完成进度
            self.progress_dialog.setValue(100)
            return stratum_data
        
        # 启动异步任务
        load_data_task()
    
    def _on_data_load_complete(self, result=None, error=None, task_id=None):
        """
        数据加载完成回调
        """
        try:
            # 关闭进度对话框
            if hasattr(self, 'progress_dialog'):
                self.progress_dialog.close()
            
            if error:
                raise error
            
            # 设置数据并更新UI
            if result:
                self.update_stratum_table(result)
            else:
                self.update_stratum_table([])
        except Exception as e:
            self.error_handler.handle_error(str(e))
    
    def _on_data_loaded(self, data):
        """
        数据加载完成后的处理
        """
        # 优化内存使用
        RESOURCE_OPTIMIZER.optimize_memory(force=False)
    
    def _on_operation_completed(self, success, message):
        """
        操作完成后的处理
        """
        if not success:
            self.error_handler.handle_error(message)
    
    @cached(cache_key="stratum_data", ttl=300)  # 缓存5分钟
    def _get_stratum_data(self):
        """
        获取地层数据（支持缓存）
        """
        # 从业务管理器获取地层数据
        return self.business_manager.stratum_manager.get_all_strata()
    
    def update_stratum_table(self, strata):
        """
        更新地层表格显示
        """
        try:
            # 清空表格
            self.stratum_table.setRowCount(0)
            
            # 批量更新开始
            self.stratum_table.setSortingEnabled(False)  # 暂停排序以提高性能
            
            # 预分配行
            self.stratum_table.setRowCount(len(strata))
            
            # 填充表格
            for row_position, stratum in enumerate(strata):
                # 从对象池获取或创建表格项
                try:
                    # 地层编号
                    id_item = RESOURCE_OPTIMIZER.get_object('table_items')
                    id_item.setText(str(stratum.id))
                    id_item.setFlags(id_item.flags() & ~Qt.ItemIsEditable)
                    self.stratum_table.setItem(row_position, 0, id_item)
                    
                    # 地层名称
                    name_item = RESOURCE_OPTIMIZER.get_object('table_items')
                    name_item.setText(stratum.name)
                    self.stratum_table.setItem(row_position, 1, name_item)
                    
                    # 地层颜色
                    color_item = RESOURCE_OPTIMIZER.get_object('table_items')
                    if hasattr(stratum, 'color') and stratum.color:
                        color = QColor(stratum.color)
                        color_item.setForeground(QBrush(color))
                        color_item.setText(stratum.color)
                    else:
                        color_item.setText("#87CEEB")
                    color_item.setFlags(color_item.flags() & ~Qt.ItemIsEditable)
                    self.stratum_table.setItem(row_position, 2, color_item)
                    
                    # 地层描述
                    desc_item = RESOURCE_OPTIMIZER.get_object('table_items')
                    desc = getattr(stratum, 'description', '')
                    desc_item.setText(desc)
                    self.stratum_table.setItem(row_position, 3, desc_item)
                    
                    # 备注
                    remark_item = RESOURCE_OPTIMIZER.get_object('table_items')
                    remark = getattr(stratum, 'remark', '')
                    remark_item.setText(remark)
                    self.stratum_table.setItem(row_position, 4, remark_item)
                except Exception:
                    # 如果对象池有问题，回退到直接创建
                    # 地层编号
                    id_item = QTableWidgetItem(str(stratum.id))
                    self.stratum_table.setItem(row_position, 0, id_item)
                    # 地层名称
                    name_item = QTableWidgetItem(stratum.name)
                    self.stratum_table.setItem(row_position, 1, name_item)
                    # 地层颜色
                    color_item = QTableWidgetItem()
                    if hasattr(stratum, 'color') and stratum.color:
                        color = QColor(stratum.color)
                        color_item.setForeground(QBrush(color))
                        color_item.setText(stratum.color)
                    else:
                        color_item.setText("#87CEEB")
                    self.stratum_table.setItem(row_position, 2, color_item)
                    # 地层描述
                    desc = getattr(stratum, 'description', '')
                    self.stratum_table.setItem(row_position, 3, QTableWidgetItem(desc))
                    # 备注
                    remark = getattr(stratum, 'remark', '')
                    self.stratum_table.setItem(row_position, 4, QTableWidgetItem(remark))
            
            # 批量更新结束
            self.stratum_table.setSortingEnabled(True)
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"更新地层表格失败: {str(e)}")
    
    def on_stratum_selected(self):
        """
        当地层被选中时的处理
        """
        selected_rows = self.stratum_table.selectionModel().selectedRows()
        if selected_rows:
            row = selected_rows[0].row()
            self.current_stratum_id = int(self.stratum_table.item(row, 0).text())
            
            # 填充表单
            self.stratum_code_edit.setText(self.stratum_table.item(row, 0).text())
            self.stratum_name_edit.setText(self.stratum_table.item(row, 1).text())
            
            # 设置颜色
            color_text = self.stratum_table.item(row, 2).text()
            self.color_label.setStyleSheet(f"background-color: {color_text};")
            
            # 设置描述和备注
            if self.stratum_table.item(row, 3):
                self.stratum_desc_edit.setText(self.stratum_table.item(row, 3).text())
            else:
                self.stratum_desc_edit.setText("")
            
            if self.stratum_table.item(row, 4):
                self.stratum_remark_edit.setText(self.stratum_table.item(row, 4).text())
            else:
                self.stratum_remark_edit.setText("")
            
            # 启用更新和删除按钮
            self.update_button.setEnabled(True)
            self.delete_button.setEnabled(True)
    
    def clear_form(self):
        """
        清空表单
        """
        self.stratum_code_edit.clear()
        self.stratum_name_edit.clear()
        self.color_label.setStyleSheet("background-color: #87CEEB;")
        self.stratum_desc_edit.clear()
        self.stratum_remark_edit.clear()
        self.current_stratum_id = None
        
        # 禁用更新和删除按钮
        self.update_button.setEnabled(False)
        self.delete_button.setEnabled(False)
        
        # 取消表格选择
        self.stratum_table.clearSelection()
    
    @handle_error
    def add_stratum(self):
        """
        添加新地层
        使用异步任务处理以避免UI阻塞
        """
        try:
            # 获取表单数据
            name = self.stratum_name_edit.text().strip()
            if not name:
                QMessageBox.warning(self, "警告", "地层名称不能为空")
                return
            
            # 获取颜色
            color_style = self.color_label.styleSheet()
            color = color_style.split(':')[1].strip().strip(';')
            
            # 创建地层对象
            from models.models import Stratum
            stratum = Stratum()
            stratum.name = name
            stratum.color = color
            stratum.description = self.stratum_desc_edit.text().strip()
            stratum.remark = self.stratum_remark_edit.text().strip()
            
            # 异步处理添加操作
            @async_task(callback=self._on_add_stratum_complete, priority=0)
            def add_stratum_task(stratum_obj):
                """异步添加地层的任务"""
                # 模拟处理延迟
                import time
                time.sleep(0.1)
                
                # 保存到数据库
                result = self.business_manager.stratum_manager.create_stratum(stratum_obj)
                
                # 清除缓存，确保下次获取最新数据
                from utils.performance_optimizer import GLOBAL_CACHE
                GLOBAL_CACHE.delete("stratum_data")
                
                return result, stratum_obj
            
            # 启动异步任务
            add_stratum_task(stratum_obj=stratum)
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"添加地层失败: {str(e)}")
    
    def _on_add_stratum_complete(self, result=None, error=None, task_id=None):
        """
        添加地层完成回调
        """
        try:
            if error:
                raise error
            
            if result:
                success, stratum_obj = result
                if success:
                    # 更新UI
                    self.load_stratum_data()
                    self.clear_form()
                    
                    # 发送完成信号
                    self.operation_completed.emit(
                        True, 
                        f"成功添加地层: {stratum_obj.name}"
                    )
                    
                    QMessageBox.information(self, "成功", f"地层 '{stratum_obj.name}' 添加成功！")
                else:
                    QMessageBox.warning(self, "失败", "地层添加失败")
        except Exception as e:
            self.operation_completed.emit(False, str(e))
    
    def update_stratum(self):
        """
        更新地层信息
        """
        if not self.current_stratum_id:
            QMessageBox.warning(self, "警告", "请先选择要更新的地层")
            return
        
        try:
            # 获取表单数据
            name = self.stratum_name_edit.text().strip()
            if not name:
                QMessageBox.warning(self, "警告", "地层名称不能为空")
                return
            
            # 获取颜色
            color_style = self.color_label.styleSheet()
            color = color_style.split(':')[1].strip().strip(';')
            
            # 创建地层对象
            from models.models import Stratum
            stratum = Stratum()
            stratum.id = self.current_stratum_id
            stratum.name = name
            stratum.color = color
            stratum.description = self.stratum_desc_edit.text().strip()
            stratum.remark = self.stratum_remark_edit.text().strip()
            
            # 更新数据库
            if self.business_manager.stratum_manager.update_stratum(stratum):
                QMessageBox.information(self, "成功", "地层更新成功")
                self.load_stratum_data()
                self.clear_form()
            else:
                QMessageBox.warning(self, "失败", "地层更新失败")
                
        except Exception as e:
            QMessageBox.critical(self, "错误", f"更新地层失败: {str(e)}")
    
    def delete_stratum(self):
        """
        删除地层
        """
        if not self.current_stratum_id:
            QMessageBox.warning(self, "警告", "请先选择要删除的地层")
            return
        
        # 确认删除
        reply = QMessageBox.question(
            self, "确认", 
            f"确定要删除地层 {self.stratum_name_edit.text()} 吗？此操作不可恢复！",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                # 删除地层
                if self.business_manager.stratum_manager.delete_stratum(self.current_stratum_id):
                    QMessageBox.information(self, "成功", "地层删除成功")
                    self.load_stratum_data()
                    self.clear_form()
                else:
                    QMessageBox.warning(self, "失败", "地层删除失败，可能该地层已被使用")
                    
            except Exception as e:
                QMessageBox.critical(self, "错误", f"删除地层失败: {str(e)}")


    def closeEvent(self, event):
        """
        窗口关闭事件
        清理资源和优化内存
        """
        # 优化内存
        RESOURCE_OPTIMIZER.optimize_memory(force=True)
        
        # 清空对象池
        try:
            RESOURCE_OPTIMIZER.clear_object_pool('table_items')
        except:
            pass
        
        event.accept()

if __name__ == "__main__":
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    # 设置中文字体
    font = app.font()
    font.setFamily("SimHei")
    app.setFont(font)
    
    window = StratumModule()
    window.setWindowTitle("地层管理")
    window.resize(1000, 600)
    window.show()
    
    sys.exit(app.exec_())