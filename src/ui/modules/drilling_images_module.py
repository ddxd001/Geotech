import sys
import os
from typing import List, Dict, Any
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem, 
    QPushButton, QLabel, QLineEdit, QComboBox, QDateEdit, QTextEdit, 
    QFileDialog, QMessageBox, QGroupBox, QGridLayout, QSplitter,
    QFrame, QScrollArea, QTabWidget, QHeaderView, QDialog
)
from PyQt5.QtCore import Qt, QDate, QSize
from PyQt5.QtGui import QPixmap, QIcon
import logging

logger = logging.getLogger(__name__)

class DrillingImagesModule(QWidget):
    """
    钻孔影像资料管理模块
    """
    def __init__(self, business_manager, parent=None):
        super().__init__(parent)
        self.business_manager = business_manager
        self.current_project_id = None
        self.current_drilling_point_id = None
        self.init_ui()
        self.load_drilling_points()
    
    def init_ui(self):
        """
        初始化UI
        """
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        

        
        # 创建主分割器
        main_splitter = QSplitter(Qt.Horizontal)
        main_splitter.setHandleWidth(5)
        main_splitter.setStyleSheet("QSplitter::handle { background-color: #e0e0e0; }")
        
        # 创建左侧控制面板
        left_panel = self.create_left_panel()
        main_splitter.addWidget(left_panel)
        main_splitter.setSizes([300, 700])
        
        # 创建右侧内容区域
        right_panel = self.create_right_panel()
        main_splitter.addWidget(right_panel)
        
        main_layout.addWidget(main_splitter)
    
    def create_left_panel(self):
        """
        创建左侧控制面板
        """
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(5, 5, 5, 5)
        
        # 钻孔选择组
        drilling_group = QGroupBox("钻孔选择")
        drilling_layout = QVBoxLayout(drilling_group)
        
        self.drilling_combo = QComboBox()
        self.drilling_combo.currentIndexChanged.connect(self.on_drilling_selected)
        drilling_layout.addWidget(QLabel("选择钻孔:"))
        drilling_layout.addWidget(self.drilling_combo)
        
        layout.addWidget(drilling_group)
        
        # 影像类型筛选
        type_group = QGroupBox("影像类型筛选")
        type_layout = QVBoxLayout(type_group)
        
        self.image_type_combo = QComboBox()
        self.image_type_combo.addItem("全部", "")
        self.image_type_combo.addItem("放样", "放样")
        self.image_type_combo.addItem("开钻", "开钻")
        self.image_type_combo.addItem("取样", "取样")
        self.image_type_combo.addItem("原位测试", "原位测试")
        self.image_type_combo.addItem("终孔", "终孔")
        self.image_type_combo.addItem("钻孔回填", "钻孔回填")
        self.image_type_combo.addItem("岩芯全景照", "岩芯全景照")
        self.image_type_combo.currentIndexChanged.connect(self.load_images)
        
        type_layout.addWidget(QLabel("影像类型:"))
        type_layout.addWidget(self.image_type_combo)
        
        layout.addWidget(type_group)
        
        # 操作按钮组
        button_group = QGroupBox("操作")
        button_layout = QVBoxLayout(button_group)
        
        self.add_image_btn = QPushButton("添加影像")
        self.add_image_btn.clicked.connect(self.add_image)
        button_layout.addWidget(self.add_image_btn)
        
        self.delete_image_btn = QPushButton("删除影像")
        self.delete_image_btn.clicked.connect(self.delete_image)
        button_layout.addWidget(self.delete_image_btn)
        
        self.refresh_btn = QPushButton("刷新")
        self.refresh_btn.clicked.connect(self.load_images)
        button_layout.addWidget(self.refresh_btn)
        
        layout.addWidget(button_group)
        
        # 拉伸空间
        layout.addStretch()
        
        return panel
    
    def create_right_panel(self):
        """
        创建右侧内容区域
        """
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(5, 5, 5, 5)
        
        # 创建影像列表
        self.image_table = QTableWidget()
        self.image_table.setColumnCount(6)
        self.image_table.setHorizontalHeaderLabels(["ID", "类型", "名称", "拍摄日期", "描述", "操作"])
        self.image_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.image_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.image_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.image_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.image_table.setEditTriggers(QTableWidget.NoEditTriggers)
        
        layout.addWidget(QLabel("影像列表:"))
        layout.addWidget(self.image_table)
        
        # 创建影像预览区域
        preview_group = QGroupBox("影像预览")
        preview_layout = QVBoxLayout(preview_group)
        
        self.image_preview = QLabel("请选择一张影像进行预览")
        self.image_preview.setAlignment(Qt.AlignCenter)
        self.image_preview.setStyleSheet("border: 1px solid #e0e0e0; background-color: #f5f5f5;")
        self.image_preview.setMinimumHeight(300)
        
        preview_layout.addWidget(self.image_preview)
        
        layout.addWidget(preview_group)
        
        return panel
    
    def load_drilling_points(self):
        """
        加载钻孔列表
        """
        try:
            # 清空现有选项
            self.drilling_combo.clear()
            self.drilling_combo.addItem("请选择钻孔", 0)
            
            # 获取当前项目
            current_project = self.business_manager.get_current_project()
            if not current_project:
                return
            
            self.current_project_id = current_project.id
            
            # 获取钻孔列表
            drilling_points = self.business_manager.get_drilling_points_by_project(self.current_project_id)
            
            # 添加到下拉框
            for point in drilling_points:
                self.drilling_combo.addItem(f"{point.drill_code}", point.id)
        except Exception as e:
            logger.error(f"加载钻孔列表失败: {str(e)}")
            QMessageBox.critical(self, "错误", f"加载钻孔列表失败: {str(e)}")
    
    def on_drilling_selected(self, index):
        """
        钻孔选择变化处理
        """
        self.current_drilling_point_id = self.drilling_combo.currentData()
        if self.current_drilling_point_id:
            self.load_images()
        else:
            self.image_table.setRowCount(0)
            self.image_preview.setText("请选择一张影像进行预览")
    
    def load_images(self):
        """
        加载影像列表
        """
        if not self.current_drilling_point_id:
            return
        
        try:
            # 获取影像列表
            images = self.business_manager.get_drilling_images(self.current_drilling_point_id)
            
            # 筛选影像类型
            filter_type = self.image_type_combo.currentData()
            if filter_type:
                images = [img for img in images if img['image_type'] == filter_type]
            
            # 更新表格
            self.image_table.setRowCount(len(images))
            
            for row, img in enumerate(images):
                # ID
                self.image_table.setItem(row, 0, QTableWidgetItem(str(img['id'])))
                # 类型
                self.image_table.setItem(row, 1, QTableWidgetItem(img['image_type']))
                # 名称
                self.image_table.setItem(row, 2, QTableWidgetItem(img['image_name']))
                # 拍摄日期
                date_str = img['capture_date'] if img['capture_date'] else ""
                self.image_table.setItem(row, 3, QTableWidgetItem(date_str))
                # 描述
                self.image_table.setItem(row, 4, QTableWidgetItem(img['description']))
                # 操作按钮
                view_btn = QPushButton("查看")
                view_btn.clicked.connect(lambda checked, img=img: self.view_image(img))
                self.image_table.setCellWidget(row, 5, view_btn)
            
        except Exception as e:
            logger.error(f"加载影像列表失败: {str(e)}")
            QMessageBox.critical(self, "错误", f"加载影像列表失败: {str(e)}")
    
    def add_image(self):
        """
        添加影像
        """
        if not self.current_drilling_point_id:
            QMessageBox.warning(self, "提示", "请先选择一个钻孔")
            return
        
        # 创建添加影像对话框
        dialog = AddImageDialog(self.current_drilling_point_id, self.business_manager, self)
        if dialog.exec_() == QMessageBox.Accepted:
            self.load_images()
    
    def delete_image(self):
        """
        删除影像
        """
        current_row = self.image_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "提示", "请先选择一张影像")
            return
        
        image_id = int(self.image_table.item(current_row, 0).text())
        
        reply = QMessageBox.question(self, "确认", "确定要删除这张影像吗？", 
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            try:
                self.business_manager.delete_drilling_image(image_id)
                QMessageBox.information(self, "成功", "影像删除成功")
                self.load_images()
            except Exception as e:
                logger.error(f"删除影像失败: {str(e)}")
                QMessageBox.critical(self, "错误", f"删除影像失败: {str(e)}")
    
    def view_image(self, image_data):
        """
        查看影像
        """
        # 显示影像详情
        dialog = ImageDetailDialog(image_data, self)
        dialog.exec_()

class AddImageDialog(QDialog):
    """
    添加影像对话框
    """
    def __init__(self, drilling_point_id, business_manager, parent=None):
        super().__init__(parent)
        self.drilling_point_id = drilling_point_id
        self.business_manager = business_manager
        self.setWindowTitle("添加影像")
        self.setModal(True)
        self.setFixedSize(500, 400)
        self.init_ui()
    
    def init_ui(self):
        """
        初始化UI
        """
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # 创建表单布局
        form_layout = QGridLayout()
        
        # 影像类型
        form_layout.addWidget(QLabel("影像类型:"), 0, 0)
        self.image_type_combo = QComboBox()
        self.image_type_combo.addItems(["放样", "开钻", "取样", "原位测试", "终孔", "钻孔回填", "岩芯全景照"])
        form_layout.addWidget(self.image_type_combo, 0, 1)
        
        # 影像名称
        form_layout.addWidget(QLabel("影像名称:"), 1, 0)
        self.image_name_edit = QLineEdit()
        form_layout.addWidget(self.image_name_edit, 1, 1)
        
        # 影像文件
        form_layout.addWidget(QLabel("影像文件:"), 2, 0)
        file_layout = QHBoxLayout()
        self.image_path_edit = QLineEdit()
        self.image_path_edit.setReadOnly(True)
        file_layout.addWidget(self.image_path_edit)
        browse_btn = QPushButton("浏览")
        browse_btn.clicked.connect(self.browse_image)
        file_layout.addWidget(browse_btn)
        form_layout.addLayout(file_layout, 2, 1)
        
        # 拍摄日期
        form_layout.addWidget(QLabel("拍摄日期:"), 3, 0)
        self.capture_date_edit = QDateEdit()
        self.capture_date_edit.setCalendarPopup(True)
        self.capture_date_edit.setDate(QDate.currentDate())
        form_layout.addWidget(self.capture_date_edit, 3, 1)
        
        # 纬度
        form_layout.addWidget(QLabel("纬度:"), 4, 0)
        self.latitude_edit = QLineEdit()
        self.latitude_edit.setPlaceholderText("可选")
        form_layout.addWidget(self.latitude_edit, 4, 1)
        
        # 经度
        form_layout.addWidget(QLabel("经度:"), 5, 0)
        self.longitude_edit = QLineEdit()
        self.longitude_edit.setPlaceholderText("可选")
        form_layout.addWidget(self.longitude_edit, 5, 1)
        
        # 高程
        form_layout.addWidget(QLabel("高程:"), 6, 0)
        self.elevation_edit = QLineEdit()
        self.elevation_edit.setPlaceholderText("可选")
        form_layout.addWidget(self.elevation_edit, 6, 1)
        
        # 描述
        form_layout.addWidget(QLabel("描述:"), 7, 0)
        self.description_edit = QTextEdit()
        self.description_edit.setMinimumHeight(100)
        form_layout.addWidget(self.description_edit, 7, 1)
        
        layout.addLayout(form_layout)
        
        # 创建按钮布局
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(cancel_btn)
        
        ok_btn = QPushButton("确定")
        ok_btn.clicked.connect(self.accept)
        button_layout.addWidget(ok_btn)
        
        layout.addLayout(button_layout)
    
    def browse_image(self):
        """
        浏览选择影像文件
        """
        file_path, _ = QFileDialog.getOpenFileName(self, "选择影像文件", "", 
                                                  "Image Files (*.png *.jpg *.jpeg *.bmp *.gif)")
        if file_path:
            self.image_path_edit.setText(file_path)
    
    def accept(self):
        """
        确认添加
        """
        # 验证输入
        if not self.image_name_edit.text():
            QMessageBox.warning(self, "提示", "请输入影像名称")
            return
        
        if not self.image_path_edit.text():
            QMessageBox.warning(self, "提示", "请选择影像文件")
            return
        
        try:
            # 获取系统字段值，转换为float类型，如果为空则使用默认值0.0
            def get_float_value(text):
                if text.strip():
                    try:
                        return float(text.strip())
                    except ValueError:
                        return 0.0
                return 0.0
            
            # 准备影像数据
            image_data = {
                'drilling_point_id': self.drilling_point_id,
                'image_type': self.image_type_combo.currentText(),
                'image_path': self.image_path_edit.text(),
                'image_name': self.image_name_edit.text(),
                'description': self.description_edit.toPlainText(),
                'capture_date': self.capture_date_edit.date().toString("yyyy-MM-dd"),
                'latitude': get_float_value(self.latitude_edit.text()),
                'longitude': get_float_value(self.longitude_edit.text()),
                'elevation': get_float_value(self.elevation_edit.text())
            }
            
            # 添加影像
            self.business_manager.add_drilling_image(image_data)
            
            QMessageBox.information(self, "成功", "影像添加成功")
            self.close()
        except Exception as e:
            logger.error(f"添加影像失败: {str(e)}")
            QMessageBox.critical(self, "错误", f"添加影像失败: {str(e)}")
    
    def reject(self):
        """
        取消添加
        """
        self.close()
    
    def accept(self):
        """
        确认添加
        """
        # 验证输入
        if not self.image_name_edit.text():
            QMessageBox.warning(self, "提示", "请输入影像名称")
            return
        
        if not self.image_path_edit.text():
            QMessageBox.warning(self, "提示", "请选择影像文件")
            return
        
        try:
            # 获取系统字段值，转换为float类型，如果为空则使用默认值0.0
            def get_float_value(text):
                if text.strip():
                    try:
                        return float(text.strip())
                    except ValueError:
                        return 0.0
                return 0.0
            
            # 准备影像数据
            image_data = {
                'drilling_point_id': self.drilling_point_id,
                'image_type': self.image_type_combo.currentText(),
                'image_path': self.image_path_edit.text(),
                'image_name': self.image_name_edit.text(),
                'description': self.description_edit.toPlainText(),
                'capture_date': self.capture_date_edit.date().toString("yyyy-MM-dd"),
                'latitude': get_float_value(self.latitude_edit.text()),
                'longitude': get_float_value(self.longitude_edit.text()),
                'elevation': get_float_value(self.elevation_edit.text())
            }
            
            # 添加影像
            self.business_manager.add_drilling_image(image_data)
            
            QMessageBox.information(self, "成功", "影像添加成功")
            super().accept()
        except Exception as e:
            logger.error(f"添加影像失败: {str(e)}")
            QMessageBox.critical(self, "错误", f"添加影像失败: {str(e)}")
    
    def reject(self):
        """
        取消添加
        """
        super().reject()

class ImageDetailDialog(QDialog):
    """
    影像详情对话框
    """
    def __init__(self, image_data, parent=None):
        super().__init__(parent)
        self.image_data = image_data
        self.setWindowTitle("影像详情")
        self.setModal(True)
        self.setFixedSize(600, 500)
        self.init_ui()
    
    def init_ui(self):
        """
        初始化UI
        """
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # 显示影像
        image_label = QLabel()
        pixmap = QPixmap(self.image_data['image_path'])
        scaled_pixmap = pixmap.scaled(560, 300, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        image_label.setPixmap(scaled_pixmap)
        image_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(image_label)
        
        # 显示影像信息
        info_group = QGroupBox("影像信息")
        info_layout = QGridLayout(info_group)
        
        info_layout.addWidget(QLabel("ID:"), 0, 0)
        info_layout.addWidget(QLabel(str(self.image_data['id'])), 0, 1)
        
        info_layout.addWidget(QLabel("类型:"), 1, 0)
        info_layout.addWidget(QLabel(self.image_data['image_type']), 1, 1)
        
        info_layout.addWidget(QLabel("名称:"), 2, 0)
        info_layout.addWidget(QLabel(self.image_data['image_name']), 2, 1)
        
        info_layout.addWidget(QLabel("拍摄日期:"), 3, 0)
        info_layout.addWidget(QLabel(self.image_data['capture_date']), 3, 1)
        
        info_layout.addWidget(QLabel("路径:"), 4, 0)
        path_label = QLabel(self.image_data['image_path'])
        path_label.setWordWrap(True)
        info_layout.addWidget(path_label, 4, 1)
        
        info_layout.addWidget(QLabel("描述:"), 5, 0)
        desc_label = QLabel(self.image_data['description'])
        desc_label.setWordWrap(True)
        info_layout.addWidget(desc_label, 5, 1)
        
        layout.addWidget(info_group)
        
        # 关闭按钮
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.close)
        close_btn.setFixedWidth(100)
        layout.addWidget(close_btn, alignment=Qt.AlignCenter)
    

