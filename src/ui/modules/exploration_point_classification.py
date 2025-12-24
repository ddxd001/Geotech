#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
勘探点分类设置窗口
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QMessageBox, QFileDialog, QDialog,
    QFormLayout, QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox, QLabel
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QPixmap

import sys
import os
import csv
from typing import Dict, List, Any
import logging

# 添加项目根目录到系统路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.database.db_manager import DatabaseManager




class ExplorationPointClassificationWindow(QWidget):
    """
    勘探点分类设置窗口
    用于管理勘探点分类数据
    """
    
    # 信号定义
    classification_changed = pyqtSignal()
    
    def __init__(self, parent=None):
        """
        初始化勘探点分类设置窗口
        """
        super().__init__(parent)
        self.setWindowTitle("勘探点分类设置")
        self.setMinimumSize(800, 600)
        
        # 数据库管理器
        self.db_manager = DatabaseManager()
        
        # 初始化UI
        self.init_ui()
        
        # 加载数据
        self.load_data()
        
        # 连接信号槽
        self.connect_signals_slots()
    
    def init_ui(self):
        """
        初始化UI界面
        """
        # 主布局
        main_layout = QVBoxLayout()
        
        # 顶部按钮布局
        button_layout = QHBoxLayout()
        
        # 添加按钮
        self.add_button = QPushButton("添加勘探点分类")
        button_layout.addWidget(self.add_button)
        
        # 修改按钮
        self.modify_button = QPushButton("修改勘探点分类")
        button_layout.addWidget(self.modify_button)
        
        # 删除按钮
        self.delete_button = QPushButton("删除勘探点分类")
        button_layout.addWidget(self.delete_button)
        
        # 导入按钮
        self.import_button = QPushButton("导入CSV数据")
        button_layout.addWidget(self.import_button)
        
        # 关闭按钮
        self.close_button = QPushButton("关闭")
        button_layout.addWidget(self.close_button)
        
        # 将按钮布局添加到主布局
        main_layout.addLayout(button_layout)
        
        # 表格控件
        self.table_widget = QTableWidget()
        self.table_widget.setColumnCount(8)
        self.table_widget.setHorizontalHeaderLabels([
            "序号", "勘探点类型", "类型符号", "图块路径", "描述", "是否启用", "排序顺序", "操作"
        ])
        
        # 设置表格属性
        self.table_widget.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_widget.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table_widget.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeToContents)
        
        # 添加表格到主布局
        main_layout.addWidget(self.table_widget)
        
        # 设置主布局
        self.setLayout(main_layout)
    
    def connect_signals_slots(self):
        """
        连接信号槽
        """
        # 按钮信号连接
        self.add_button.clicked.connect(self.add_classification)
        self.modify_button.clicked.connect(self.modify_classification)
        self.delete_button.clicked.connect(self.delete_classification)
        self.import_button.clicked.connect(self.import_csv)
        self.close_button.clicked.connect(self.close)
        
        # 表格信号连接
        self.table_widget.cellDoubleClicked.connect(self.modify_classification)
    
    def load_data(self):
        """
        从数据库加载勘探点分类数据
        """
        try:
            # 连接数据库
            self.db_manager.connect()
            
            # 查询数据
            query = "SELECT id, point_type, type_symbol, symbol_path, description, is_active, sort_order FROM exploration_point_types ORDER BY sort_order, id"
            data = self.db_manager.execute_query(query)
            
            # 清空表格
            self.table_widget.setRowCount(0)
            
            # 填充表格
            for row, item in enumerate(data):
                self.table_widget.insertRow(row)
                
                # 序号
                self.table_widget.setItem(row, 0, QTableWidgetItem(str(row + 1)))
                
                # 勘探点类型
                self.table_widget.setItem(row, 1, QTableWidgetItem(item["point_type"]))
                
                # 类型符号
                self.table_widget.setItem(row, 2, QTableWidgetItem(item["type_symbol"]))
                
                # 图块路径
                self.table_widget.setItem(row, 3, QTableWidgetItem(item["symbol_path"]))
                
                # 描述
                self.table_widget.setItem(row, 4, QTableWidgetItem(item["description"]))
                
                # 是否启用
                is_active_item = QTableWidgetItem("是" if item["is_active"] else "否")
                is_active_item.setTextAlignment(Qt.AlignCenter)
                self.table_widget.setItem(row, 5, is_active_item)
                
                # 排序顺序
                sort_order_item = QTableWidgetItem(str(item["sort_order"]))
                sort_order_item.setTextAlignment(Qt.AlignCenter)
                self.table_widget.setItem(row, 6, sort_order_item)
                
                # 操作按钮
                action_item = QTableWidgetItem("修改")
                action_item.setTextAlignment(Qt.AlignCenter)
                self.table_widget.setItem(row, 7, action_item)
                
                # 设置行数据
                self.table_widget.item(row, 0).setData(Qt.UserRole, item["id"])
        
        except Exception as e:
            logging.error(f"加载勘探点分类数据失败: {str(e)}")
            QMessageBox.critical(self, "错误", f"加载数据失败: {str(e)}")
        finally:
            self.db_manager.disconnect()
    
    def add_classification(self):
        """
        添加勘探点分类
        """
        # 创建添加对话框
        dialog = ExplorationPointClassificationDialog(self)
        
        # 显示对话框
        if dialog.exec_() == QDialog.Accepted:
            # 获取数据
            data = dialog.get_data()
            
            # 插入数据
            self.insert_data(data)
            
            # 刷新数据
            self.load_data()
            
            # 发送分类变更信号
            self.classification_changed.emit()
    
    def modify_classification(self):
        """
        修改勘探点分类
        """
        # 获取选中行
        selected_rows = self.table_widget.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "警告", "请选择要修改的记录")
            return
        
        # 获取选中行数据
        selected_row = selected_rows[0].row()
        classification_id = self.table_widget.item(selected_row, 0).data(Qt.UserRole)
        
        # 获取当前数据
        try:
            self.db_manager.connect()
            query = "SELECT id, point_type, type_symbol, symbol_path, description, is_active, sort_order FROM exploration_point_types WHERE id = ?"
            result = self.db_manager.execute_query(query, (classification_id,))
            
            if not result:
                QMessageBox.warning(self, "警告", "未找到该记录")
                return
            
            current_data = result[0]
            
            # 创建修改对话框
            dialog = ExplorationPointClassificationDialog(self, current_data)
            
            # 显示对话框
            if dialog.exec_() == QDialog.Accepted:
                # 获取修改后的数据
                modified_data = dialog.get_data()
                
                # 更新数据
                self.update_data(classification_id, modified_data)
                
                # 刷新数据
                self.load_data()
                
                # 发送分类变更信号
                self.classification_changed.emit()
        
        except Exception as e:
            logging.error(f"修改勘探点分类失败: {str(e)}")
            QMessageBox.critical(self, "错误", f"修改数据失败: {str(e)}")
        finally:
            self.db_manager.disconnect()
    
    def delete_classification(self):
        """
        删除勘探点分类
        """
        # 获取选中行
        selected_rows = self.table_widget.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "警告", "请选择要删除的记录")
            return
        
        # 确认删除
        reply = QMessageBox.question(
            self, "确认删除", "确定要删除选中的记录吗？",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                self.db_manager.connect()
                
                # 开始事务
                self.db_manager.begin_transaction()
                
                # 删除选中的记录
                for selected_row in selected_rows:
                    row = selected_row.row()
                    classification_id = self.table_widget.item(row, 0).data(Qt.UserRole)
                    query = "DELETE FROM exploration_point_types WHERE id = ?"
                    self.db_manager.execute_update(query, (classification_id,))
                
                # 提交事务
                self.db_manager.commit_transaction()
                
                # 刷新数据
                self.load_data()
                
                # 发送分类变更信号
                self.classification_changed.emit()
                
                QMessageBox.information(self, "成功", "删除成功")
            
            except Exception as e:
                self.db_manager.rollback_transaction()
                logging.error(f"删除勘探点分类失败: {str(e)}")
                QMessageBox.critical(self, "错误", f"删除数据失败: {str(e)}")
            finally:
                self.db_manager.disconnect()
    
    def import_csv(self):
        """
        从CSV文件导入数据
        """
        # 打开文件选择对话框
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择CSV文件", "", "CSV文件 (*.csv)"
        )
        
        if not file_path:
            return
        
        try:
            # 读取CSV文件
            with open(file_path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                data_list = list(reader)
            
            if not data_list:
                QMessageBox.warning(self, "警告", "CSV文件中没有数据")
                return
            
            # 连接数据库
            self.db_manager.connect()
            
            # 开始事务
            self.db_manager.begin_transaction()
            
            # 导入数据
            for data in data_list:
                # 验证数据
                if not self.validate_data(data):
                    continue
                
                # 插入数据
                self.insert_data(data)
            
            # 提交事务
            self.db_manager.commit_transaction()
            
            # 刷新数据
            self.load_data()
            
            # 发送分类变更信号
            self.classification_changed.emit()
            
            QMessageBox.information(self, "成功", f"成功导入 {len(data_list)} 条数据")
        
        except Exception as e:
            self.db_manager.rollback_transaction()
            logging.error(f"导入CSV数据失败: {str(e)}")
            QMessageBox.critical(self, "错误", f"导入数据失败: {str(e)}")
        finally:
            self.db_manager.disconnect()
    
    def insert_data(self, data):
        """
        插入数据
        """
        try:
            # 准备插入SQL
            insert_sql = """
            INSERT INTO exploration_point_types (
                point_type, type_symbol, symbol_path, description, is_active, sort_order
            ) VALUES (?, ?, ?, ?, ?, ?)
            """
            
            # 执行插入
            self.db_manager.execute_update(insert_sql, (
                data["point_type"],
                data["type_symbol"],
                data["symbol_path"],
                data["description"],
                data["is_active"],
                data["sort_order"]
            ))
        
        except Exception as e:
            logging.error(f"插入勘探点分类数据失败: {str(e)}")
            raise e
    
    def update_data(self, classification_id, data):
        """
        更新数据
        """
        try:
            # 准备更新SQL
            update_sql = """
            UPDATE exploration_point_types SET
                point_type = ?, type_symbol = ?, symbol_path = ?, description = ?, is_active = ?, sort_order = ?
            WHERE id = ?
            """
            
            # 执行更新
            self.db_manager.execute_update(update_sql, (
                data["point_type"],
                data["type_symbol"],
                data["symbol_path"],
                data["description"],
                data["is_active"],
                data["sort_order"],
                classification_id
            ))
        
        except Exception as e:
            logging.error(f"更新勘探点分类数据失败: {str(e)}")
            raise e
    
    def validate_data(self, data):
        """
        验证数据
        """
        # 检查必填字段
        required_fields = ["point_type", "type_symbol", "symbol_path"]
        for field in required_fields:
            if field not in data or not data[field].strip():
                logging.warning(f"缺失必填字段: {field}")
                return False
        
        return True
    
    def closeEvent(self, event):
        """
        关闭事件
        """
        self.db_manager.disconnect()
        event.accept()


class ExplorationPointClassificationDialog(QDialog):
    """
    勘探点分类对话框
    用于添加和修改勘探点分类
    """
    
    def __init__(self, parent=None, data=None):
        """
        初始化对话框
        
        Args:
            parent: 父窗口
            data: 现有数据，用于修改模式
        """
        super().__init__(parent)
        self.setWindowTitle("勘探点分类设置")
        
        # 初始化数据
        self.data = data or {
            "id": None,
            "point_type": "",
            "type_symbol": "",
            "symbol_path": "symbols/default.dwg",
            "description": "",
            "is_active": True,
            "sort_order": 0
        }
        
        # 初始化UI
        self.init_ui()
        
        # 填充数据
        self.fill_data()
    
    def init_ui(self):
        """
        初始化UI界面
        """
        # 主布局
        main_layout = QVBoxLayout()
        
        # 表单布局
        form_layout = QFormLayout()
        
        # 勘探点类型
        self.point_type_edit = QLineEdit()
        form_layout.addRow("勘探点类型:", self.point_type_edit)
        
        # 类型符号
        self.type_symbol_edit = QLineEdit()
        form_layout.addRow("类型符号:", self.type_symbol_edit)
        
        # 图块路径
        path_layout = QHBoxLayout()
        self.symbol_path_edit = QLineEdit()
        self.browse_button = QPushButton("浏览")
        path_layout.addWidget(self.symbol_path_edit)
        path_layout.addWidget(self.browse_button)
        form_layout.addRow("图块路径:", path_layout)
        
        # 描述
        self.description_edit = QLineEdit()
        form_layout.addRow("描述:", self.description_edit)
        
        # 是否启用
        self.is_active_combo = QComboBox()
        self.is_active_combo.addItems(["是", "否"])
        form_layout.addRow("是否启用:", self.is_active_combo)
        
        # 排序顺序
        self.sort_order_spin = QSpinBox()
        self.sort_order_spin.setMinimum(0)
        self.sort_order_spin.setMaximum(999)
        form_layout.addRow("排序顺序:", self.sort_order_spin)
        
        # 添加表单布局到主布局
        main_layout.addLayout(form_layout)
        
        # 按钮布局
        button_layout = QHBoxLayout()
        
        # 确定按钮
        self.ok_button = QPushButton("确定")
        button_layout.addWidget(self.ok_button)
        
        # 取消按钮
        self.cancel_button = QPushButton("取消")
        button_layout.addWidget(self.cancel_button)
        
        # 添加按钮布局到主布局
        main_layout.addLayout(button_layout)
        
        # 设置主布局
        self.setLayout(main_layout)
        
        # 连接信号槽
        self.connect_signals_slots()
    
    def connect_signals_slots(self):
        """
        连接信号槽
        """
        # 按钮信号连接
        self.ok_button.clicked.connect(self.accept)
        self.cancel_button.clicked.connect(self.reject)
        self.browse_button.clicked.connect(self.browse_file)
    
    def fill_data(self):
        """
        填充数据到表单
        """
        # 勘探点类型
        self.point_type_edit.setText(self.data["point_type"])
        
        # 类型符号
        self.type_symbol_edit.setText(self.data["type_symbol"])
        
        # 图块路径
        self.symbol_path_edit.setText(self.data["symbol_path"])
        
        # 描述
        self.description_edit.setText(self.data["description"])
        
        # 是否启用
        self.is_active_combo.setCurrentIndex(0 if self.data["is_active"] else 1)
        
        # 排序顺序
        self.sort_order_spin.setValue(self.data["sort_order"])
    
    def browse_file(self):
        """
        浏览文件
        """
        # 打开文件选择对话框
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择图块文件", "", "DWG文件 (*.dwg)"
        )
        
        if file_path:
            # 直接使用用户选择的文件路径，不进行任何转换
            self.symbol_path_edit.setText(file_path)
    

    
    def get_data(self):
        """
        获取表单数据
        """
        return {
            "point_type": self.point_type_edit.text().strip(),
            "type_symbol": self.type_symbol_edit.text().strip(),
            "symbol_path": self.symbol_path_edit.text().strip(),
            "description": self.description_edit.text().strip(),
            "is_active": self.is_active_combo.currentIndex() == 0,
            "sort_order": self.sort_order_spin.value()
        }


# 测试代码
if __name__ == "__main__":
    from PyQt5.QtWidgets import QApplication
    import sys
    
    app = QApplication(sys.argv)
    window = ExplorationPointClassificationWindow()
    window.show()
    sys.exit(app.exec_())
