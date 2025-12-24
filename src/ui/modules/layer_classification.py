#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
地层分类管理模块
实现地层分类表数据的添加、修改、删除和关闭功能
"""

import sys
import os
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLabel, QLineEdit, QDoubleSpinBox, QDialog,
    QDialogButtonBox, QFormLayout, QMessageBox, QHeaderView, QFileDialog,
    QGroupBox
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QPixmap

# 配置日志
import logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('layer_classification')


class LayerClassificationDialog(QDialog):
    """地层分类添加/修改对话框"""
    
    def __init__(self, parent=None, classification_data=None):
        """
        初始化对话框
        
        Args:
            parent: 父窗口
            classification_data: 地层分类数据，None表示添加新记录
        """
        super().__init__(parent)
        self.classification_data = classification_data
        self.init_ui()
    
    def init_ui(self):
        """初始化对话框UI"""
        self.setWindowTitle("修改地层分类" if self.classification_data else "添加地层分类")
        self.setGeometry(100, 100, 500, 400)
        
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 表单布局
        form_layout = QFormLayout()
        
        # 地层名称
        self.layer_name_edit = QLineEdit()
        if self.classification_data:
            self.layer_name_edit.setText(self.classification_data.get('layer_name', ''))
        form_layout.addRow("地层名称:", self.layer_name_edit)
        
        # 地层分类
        self.layer_type_edit = QLineEdit()
        if self.classification_data:
            self.layer_type_edit.setText(self.classification_data.get('layer_type', ''))
        form_layout.addRow("地层分类:", self.layer_type_edit)
        
        # 填充比例
        self.fill_ratio_spin = QDoubleSpinBox()
        self.fill_ratio_spin.setRange(0.0, 1.0)
        self.fill_ratio_spin.setSingleStep(0.1)
        if self.classification_data:
            self.fill_ratio_spin.setValue(self.classification_data.get('fill_ratio', 0.5))
        form_layout.addRow("填充比例:", self.fill_ratio_spin)
        
        # 地层花纹组
        pattern_group = QGroupBox("地层花纹")
        pattern_layout = QVBoxLayout(pattern_group)
        
        # 花纹选择按钮
        self.select_pattern_button = QPushButton("选择花纹图片")
        self.select_pattern_button.clicked.connect(self.select_pattern_image)
        pattern_layout.addWidget(self.select_pattern_button)
        
        # 花纹预览
        self.pattern_preview = QLabel("花纹预览")
        self.pattern_preview.setAlignment(Qt.AlignCenter)
        self.pattern_preview.setFixedHeight(100)
        self.pattern_preview.setStyleSheet("border: 1px solid #ccc; background-color: #f0f0f0;")
        pattern_layout.addWidget(self.pattern_preview)
        
        form_layout.addRow(pattern_group)
        
        # 地层填充花纹文件组
        pattern_file_group = QGroupBox("地层填充花纹文件")
        pattern_file_layout = QVBoxLayout(pattern_file_group)
        
        # 文件选择按钮和路径显示
        file_layout = QHBoxLayout()
        self.pattern_file_path = QLineEdit()
        self.pattern_file_path.setReadOnly(True)
        file_layout.addWidget(self.pattern_file_path, 1)
        
        self.select_pattern_file_button = QPushButton("选择PAT文件")
        self.select_pattern_file_button.clicked.connect(self.select_pattern_file)
        file_layout.addWidget(self.select_pattern_file_button)
        
        pattern_file_layout.addLayout(file_layout)
        
        form_layout.addRow(pattern_file_group)
        
        main_layout.addLayout(form_layout)
        
        # 按钮布局
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        main_layout.addWidget(button_box)
        
        # 初始化数据
        self.layer_pattern = None
        self.pattern_file = ""
        
        if self.classification_data:
            # 加载现有花纹数据
            self.pattern_file = self.classification_data.get('pattern_file', '')
            self.pattern_file_path.setText(self.pattern_file)
            
            # 加载现有花纹图片
            layer_pattern = self.classification_data.get('layer_pattern')
            if layer_pattern:
                self.layer_pattern = layer_pattern
                self.display_pattern_preview(layer_pattern)
    
    def get_data(self):
        """
        获取对话框输入的数据
        
        Returns:
            dict: 地层分类数据
        """
        return {
            'layer_name': self.layer_name_edit.text().strip(),
            'layer_type': self.layer_type_edit.text().strip(),
            'fill_ratio': self.fill_ratio_spin.value(),
            'layer_pattern': self.layer_pattern,
            'pattern_file': self.pattern_file
        }
    
    def select_pattern_image(self):
        """
        选择花纹图片
        """
        try:
            # 打开文件选择对话框
            file_path, _ = QFileDialog.getOpenFileName(
                self, "选择花纹图片", "", 
                "图片文件 (*.png *.jpg *.jpeg *.bmp *.gif);;所有文件 (*.*)"
            )
            
            if file_path:
                # 读取图片文件为二进制数据
                with open(file_path, 'rb') as f:
                    self.layer_pattern = f.read()
                
                # 显示预览
                self.display_pattern_preview(self.layer_pattern)
        except Exception as e:
            logger.error(f"选择花纹图片失败: {str(e)}")
            QMessageBox.error(self, "错误", f"选择花纹图片失败: {str(e)}")
    
    def select_pattern_file(self):
        """
        选择PAT文件
        """
        try:
            # 打开文件选择对话框
            file_path, _ = QFileDialog.getOpenFileName(
                self, "选择PAT文件", "", 
                "PAT文件 (*.pat);;所有文件 (*.*)"
            )
            
            if file_path:
                self.pattern_file = file_path
                self.pattern_file_path.setText(file_path)
        except Exception as e:
            logger.error(f"选择PAT文件失败: {str(e)}")
            QMessageBox.error(self, "错误", f"选择PAT文件失败: {str(e)}")
    
    def display_pattern_preview(self, pattern_data):
        """
        显示花纹预览
        
        Args:
            pattern_data: 花纹图片的二进制数据
        """
        try:
            # 保存临时文件用于预览
            temp_file = "temp_pattern_preview.png"
            with open(temp_file, 'wb') as f:
                f.write(pattern_data)
            
            # 显示预览
            pixmap = QPixmap(temp_file)
            if not pixmap.isNull():
                # 调整图片大小以适应预览区域
                scaled_pixmap = pixmap.scaled(
                    self.pattern_preview.width(), self.pattern_preview.height(),
                    Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
                self.pattern_preview.setPixmap(scaled_pixmap)
            else:
                self.pattern_preview.setText("无法显示图片")
            
            # 删除临时文件
            if os.path.exists(temp_file):
                os.remove(temp_file)
        except Exception as e:
            logger.error(f"显示花纹预览失败: {str(e)}")
            self.pattern_preview.setText("预览失败")


class LayerClassificationWindow(QWidget):
    """地层分类管理窗口"""
    
    def __init__(self, business_manager=None, parent=None):
        """
        初始化地层分类管理窗口
        
        Args:
            business_manager: 业务管理器实例
            parent: 父窗口
        """
        super().__init__(parent)
        self.business_manager = business_manager
        self.db_manager = business_manager.db_manager if business_manager else None
        self.init_ui()
        self.load_data()
    
    def init_ui(self):
        """初始化用户界面"""
        self.setWindowTitle("地层分类设置")
        self.setGeometry(100, 100, 800, 600)
        
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 标题
        title_label = QLabel("地层分类管理")
        title_label.setFont(QFont("Arial", 14, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title_label)
        
        # 表格
        self.table_widget = QTableWidget()
        self.table_widget.setColumnCount(6)  # 隐藏创建时间和更新时间
        self.table_widget.setHorizontalHeaderLabels(["序号", "地层名称", "地层分类", "地层填充花纹", "地层填充花纹文件", "填充比例"])
        
        # 设置表头拉伸，加宽各列
        header = self.table_widget.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Fixed)  # 序号列固定宽度
        header.setSectionResizeMode(1, QHeaderView.Stretch)  # 地层名称列拉伸
        header.setSectionResizeMode(2, QHeaderView.Stretch)  # 地层分类列拉伸
        header.setSectionResizeMode(3, QHeaderView.Fixed)  # 地层填充花纹列固定宽度
        header.setSectionResizeMode(4, QHeaderView.Stretch)  # 地层填充花纹文件列拉伸
        header.setSectionResizeMode(5, QHeaderView.Fixed)  # 填充比例列固定宽度
        
        # 加宽各列宽度
        self.table_widget.setColumnWidth(0, 80)  # 序号列加宽
        self.table_widget.setColumnWidth(3, 150)  # 地层填充花纹列加宽
        self.table_widget.setColumnWidth(5, 100)  # 填充比例列加宽
        
        main_layout.addWidget(self.table_widget)
        
        # 按钮布局
        button_layout = QHBoxLayout()
        
        # 导入按钮
        self.import_button = QPushButton("导入")
        self.import_button.clicked.connect(self.import_csv)
        button_layout.addWidget(self.import_button)
        
        # 添加按钮
        self.add_button = QPushButton("添加")
        self.add_button.clicked.connect(self.add_classification)
        button_layout.addWidget(self.add_button)
        
        # 修改按钮
        self.modify_button = QPushButton("修改")
        self.modify_button.clicked.connect(self.modify_classification)
        button_layout.addWidget(self.modify_button)
        
        # 删除按钮
        self.delete_button = QPushButton("删除")
        self.delete_button.clicked.connect(self.delete_classification)
        button_layout.addWidget(self.delete_button)
        
        # 关闭按钮
        self.close_button = QPushButton("关闭")
        self.close_button.clicked.connect(self.close_window)
        button_layout.addWidget(self.close_button)
        
        main_layout.addLayout(button_layout)
    
    def load_data(self):
        """加载地层分类数据"""
        try:
            if not self.db_manager or not self.db_manager.is_connected:
                QMessageBox.warning(self, "错误", "数据库未连接")
                return
            
            # 查询地层分类数据
            query = "SELECT * FROM layer_classification ORDER BY id"
            results = self.db_manager.execute_query(query)
            
            # 添加调试信息
            if results:
                logger.info(f"查询结果字段: {list(results[0].keys())}")
                logger.info(f"第一条记录数据: {results[0]}")
            
            # 清空表格
            self.table_widget.setRowCount(0)
            
            # 填充表格
            for i, row in enumerate(results):
                self.table_widget.insertRow(i)
                
                # 序号
                self.table_widget.setItem(i, 0, QTableWidgetItem(str(row.get('id', ''))))
                
                # 地层名称
                self.table_widget.setItem(i, 1, QTableWidgetItem(row.get('layer_name', '')))
                
                # 地层分类
                self.table_widget.setItem(i, 2, QTableWidgetItem(row.get('layer_type', '')))
                
                # 地层填充花纹（图片预览）
                pattern_data = row.get('pattern_image')
                pattern_label = QLabel()
                if pattern_data:
                    try:
                        # 保存临时文件用于预览
                        temp_file = f"temp_pattern_{i}.png"
                        with open(temp_file, 'wb') as f:
                            f.write(pattern_data)
                        
                        # 显示预览
                        pixmap = QPixmap(temp_file)
                        if not pixmap.isNull():
                            # 调整图片大小以适应单元格
                            scaled_pixmap = pixmap.scaled(80, 40, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                            pattern_label.setPixmap(scaled_pixmap)
                        else:
                            pattern_label.setText("无法显示")
                        
                        # 删除临时文件
                        if os.path.exists(temp_file):
                            os.remove(temp_file)
                    except Exception as e:
                        pattern_label.setText("预览失败")
                else:
                    pattern_label.setText("无图片")
                pattern_label.setAlignment(Qt.AlignCenter)
                self.table_widget.setCellWidget(i, 3, pattern_label)
                
                # 地层填充花纹文件
                pattern_file = row.get('pattern_file', '')
                self.table_widget.setItem(i, 4, QTableWidgetItem(pattern_file))
                
                # 填充比例
                fill_ratio = row.get('fill_ratio', 0.5)
                self.table_widget.setItem(i, 5, QTableWidgetItem(f"{fill_ratio:.1f}"))
            
        except Exception as e:
            logger.error(f"加载地层分类数据失败: {str(e)}")
            QMessageBox.error(self, "错误", f"加载地层分类数据失败: {str(e)}")
    
    def add_classification(self):
        """添加地层分类"""
        try:
            dialog = LayerClassificationDialog(self)
            if dialog.exec_() == QDialog.Accepted:
                data = dialog.get_data()
                
                # 验证数据
                if not data['layer_name'] or not data['layer_type']:
                    QMessageBox.warning(self, "警告", "地层名称和地层分类不能为空")
                    return
                
                # 插入数据
                query = """
                    INSERT INTO layer_classification (layer_name, layer_type, pattern_image, pattern_file, fill_ratio)
                    VALUES (?, ?, ?, ?, ?)
                """
                params = (
                    data['layer_name'], 
                    data['layer_type'], 
                    data['layer_pattern'], 
                    data['pattern_file'], 
                    data['fill_ratio']
                )
                self.db_manager.execute_update(query, params)
                
                # 重新加载数据
                self.load_data()
                QMessageBox.information(self, "成功", "地层分类添加成功")
        except Exception as e:
            logger.error(f"添加地层分类失败: {str(e)}")
            QMessageBox.error(self, "错误", f"添加地层分类失败: {str(e)}")
    
    def modify_classification(self):
        """修改地层分类"""
        try:
            # 获取选中的行
            selected_items = self.table_widget.selectedItems()
            if not selected_items:
                QMessageBox.warning(self, "警告", "请先选择要修改的地层分类")
                return
            
            # 获取选中行的ID
            row = selected_items[0].row()
            classification_id = int(self.table_widget.item(row, 0).text())
            
            # 查询当前数据
            query = "SELECT * FROM layer_classification WHERE id = ?"
            results = self.db_manager.execute_query(query, (classification_id,))
            if not results:
                QMessageBox.warning(self, "警告", "选中的地层分类不存在")
                return
            
            # 打开修改对话框
            dialog = LayerClassificationDialog(self, results[0])
            if dialog.exec_() == QDialog.Accepted:
                data = dialog.get_data()
                
                # 验证数据
                if not data['layer_name'] or not data['layer_type']:
                    QMessageBox.warning(self, "警告", "地层名称和地层分类不能为空")
                    return
                
                # 更新数据
                query = """
                    UPDATE layer_classification 
                    SET layer_name = ?, layer_type = ?, pattern_image = ?, pattern_file = ?, fill_ratio = ?
                    WHERE id = ?
                """
                params = (
                    data['layer_name'], 
                    data['layer_type'], 
                    data['layer_pattern'], 
                    data['pattern_file'], 
                    data['fill_ratio'], 
                    classification_id
                )
                self.db_manager.execute_update(query, params)
                
                # 重新加载数据
                self.load_data()
                QMessageBox.information(self, "成功", "地层分类修改成功")
        except Exception as e:
            logger.error(f"修改地层分类失败: {str(e)}")
            QMessageBox.error(self, "错误", f"修改地层分类失败: {str(e)}")
    
    def delete_classification(self):
        """删除地层分类"""
        try:
            # 获取选中的行
            selected_items = self.table_widget.selectedItems()
            if not selected_items:
                QMessageBox.warning(self, "警告", "请先选择要删除的地层分类")
                return
            
            # 确认删除
            reply = QMessageBox.question(
                self, "确认删除", "确定要删除选中的地层分类吗？",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No
            )
            if reply != QMessageBox.Yes:
                return
            
            # 获取选中行的ID
            row = selected_items[0].row()
            classification_id = int(self.table_widget.item(row, 0).text())
            
            # 删除数据
            query = "DELETE FROM layer_classification WHERE id = ?"
            self.db_manager.execute_update(query, (classification_id,))
            
            # 重新加载数据
            self.load_data()
            QMessageBox.information(self, "成功", "地层分类删除成功")
        except Exception as e:
            logger.error(f"删除地层分类失败: {str(e)}")
            QMessageBox.error(self, "错误", f"删除地层分类失败: {str(e)}")
    
    def close_window(self):
        """关闭窗口"""
        self.close()
    
    def import_csv(self):
        """
        从CSV文件导入地层分类数据
        """
        try:
            # 打开文件选择对话框
            file_path, _ = QFileDialog.getOpenFileName(
                self, "选择CSV文件", "", "CSV文件 (*.csv);;所有文件 (*.*)"
            )
            
            if not file_path:
                return  # 用户取消了选择
            
            # 读取CSV文件，尝试多种编码
            import csv
            rows = []
            encodings = ['utf-8', 'gbk', 'gb2312', 'ansi']
            reader = None
            
            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as f:
                        # 使用普通reader，按列索引读取
                        csv_reader = csv.reader(f)
                        rows = list(csv_reader)
                    break
                except UnicodeDecodeError:
                    continue
            
            if not rows:
                QMessageBox.warning(self, "警告", "CSV文件为空")
                return
            
            # 跳过表头，从第2行开始读入
            if len(rows) < 2:
                QMessageBox.warning(self, "警告", "CSV文件缺少数据行")
                return
            
            # 导入数据
            success_count = 0
            error_count = 0
            
            # 从第2行开始处理数据
            for i, row in enumerate(rows[1:], start=2):
                try:
                    # 按列索引提取数据
                    # 第一列：地层名称
                    layer_name = row[0].strip() if len(row) > 0 else ''
                    # 第二列：地层分类
                    layer_type = row[1].strip() if len(row) > 1 else ''
                    # 第三列：地层花纹（暂时忽略，需要图片处理）
                    # 第四列：地层填充花纹文件
                    pattern_file = row[3].strip() if len(row) > 3 else ''
                    # 第五列：填充比例
                    fill_ratio = float(row[4].strip()) if len(row) > 4 and row[4].strip() else 0.5
                    
                    # 验证数据
                    if not layer_name or not layer_type:
                        error_count += 1
                        continue
                    
                    # 插入数据
                    query = """
                        INSERT INTO layer_classification (layer_name, layer_type, pattern_file, fill_ratio)
                        VALUES (?, ?, ?, ?)
                    """
                    params = (layer_name, layer_type, pattern_file, fill_ratio)
                    self.db_manager.execute_update(query, params)
                    
                    success_count += 1
                except Exception as e:
                    error_count += 1
                    logger.error(f"导入第{i}行数据失败: {str(e)}")
            
            # 重新加载数据
            self.load_data()
            
            # 显示导入结果
            QMessageBox.information(
                self, "成功", 
                f"导入完成！成功导入 {success_count} 条数据，失败 {error_count} 条数据"
            )
        except Exception as e:
            logger.error(f"导入CSV文件失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"导入CSV文件失败: {str(e)}")
