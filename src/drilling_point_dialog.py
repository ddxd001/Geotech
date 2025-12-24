#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
钻孔数据窗口
用于显示和管理钻孔点数据
"""

import sys
import os
import sqlite3
import csv
from PyQt5.QtWidgets import (
    QWidget, QDialog, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLabel, QLineEdit, QComboBox, QDoubleSpinBox, QTextEdit, QDateEdit,
    QGroupBox, QFormLayout, QMessageBox, QHeaderView, QSplitter, QCheckBox,
    QDialogButtonBox, QProgressBar, QListWidget, QListWidgetItem, QScrollArea,
    QFileDialog
)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QFont, QColor, QBrush

# 配置日志
import logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('drilling_point_dialog')

# 全局安全转换为float函数
def safe_float(value, default=0.0):
    """安全转换为float，处理None值"""
    if value is None:
        return default
    try:
        return float(value)
    except (ValueError, TypeError):
        return default


class DrillingPointEditDialog(QDialog):
    """
    钻孔点编辑对话框
    用于添加和编辑钻孔点数据
    """
    
    def __init__(self, project_id, db_path, drilling_data=None, parent=None):
        """
        初始化钻孔点编辑对话框
        
        Args:
            project_id: 项目ID
            db_path: 数据库路径
            drilling_data: 钻孔点数据，用于编辑模式
            parent: 父控件
        """
        super().__init__(parent)
        self.project_id = project_id
        self.db_path = db_path
        self.drilling_data = drilling_data
        
        self.setWindowTitle("编辑钻孔点" if drilling_data else "添加钻孔点")
        self.setModal(True)
        self.setMinimumWidth(500)
        
        self.setup_ui()
        
        if drilling_data:
            self.load_data()
        else:
            # 添加新钻孔点时，自动生成连续编号
            self.generate_next_point_code()
    
    def generate_next_point_code(self):
        """
        生成下一个连续的钻孔编号
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 获取所有钻孔编号
            cursor.execute("SELECT point_code FROM drilling_points")
            point_codes = cursor.fetchall()
            conn.close()
            
            if not point_codes:
                # 没有钻孔点，使用默认编号
                next_code = "ZK-001"
            else:
                # 提取所有编号的数字部分
                max_num = 0
                prefix = "ZK-"
                
                for code_tuple in point_codes:
                    code = code_tuple[0]
                    if code:
                        # 尝试提取数字部分
                        try:
                            # 查找编号中的数字部分
                            import re
                            match = re.search(r'\d+', code)
                            if match:
                                num = int(match.group())
                                if num > max_num:
                                    max_num = num
                                # 提取前缀
                                prefix_match = re.search(r'[^\d]+', code)
                                if prefix_match:
                                    prefix = prefix_match.group()
                        except Exception as e:
                            pass
                
                # 生成下一个编号
                next_num = max_num + 1
                next_code = f"{prefix}{next_num:03d}"
            
            # 设置建议编号
            self.point_code_edit.setText(next_code)
            
            # 显示提醒
            QMessageBox.information(self, "编号建议", f"建议使用连续编号: {next_code}")
            
        except Exception as e:
            # 如果出错，不影响程序运行
            pass
    
    def setup_ui(self):
        """设置UI界面"""
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 滚动区域
        scroll_area = QScrollArea()
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_widget)
        
        # 基本信息组
        basic_group = QGroupBox("基本信息")
        basic_layout = QFormLayout(basic_group)
        
        # 钻孔编号和钻孔类型在同一行
        point_layout = QHBoxLayout()
        
        # 钻孔编号
        point_layout.addWidget(QLabel("钻孔编号:"))
        self.point_code_edit = QLineEdit()
        point_layout.addWidget(self.point_code_edit)
        point_layout.addSpacing(20)
        
        # 钻孔类型
        point_layout.addWidget(QLabel("钻孔类型:"))
        from src.drilling_point_types import DrillingPointType
        self.point_type_combo = QComboBox()
        self.point_type_combo.addItems([pt.value for pt in DrillingPointType])
        point_layout.addWidget(self.point_type_combo)
        
        basic_layout.addRow(point_layout)
        
        # X和Y坐标在同一行
        coordinate_layout = QHBoxLayout()
        
        # X坐标 - 改为文本框
        coordinate_layout.addWidget(QLabel("X坐标:"))
        self.x_coordinate_spin = QLineEdit()
        coordinate_layout.addWidget(self.x_coordinate_spin)
        coordinate_layout.addSpacing(20)
        
        # Y坐标 - 改为文本框
        coordinate_layout.addWidget(QLabel("Y坐标:"))
        self.y_coordinate_spin = QLineEdit()
        coordinate_layout.addWidget(self.y_coordinate_spin)
        
        # 从CAD提取坐标按钮
        self.extract_cad_button = QPushButton("从CAD取回坐标")
        self.extract_cad_button.clicked.connect(self.extract_coordinates_from_cad)
        coordinate_layout.addWidget(self.extract_cad_button)
        
        basic_layout.addRow(coordinate_layout)
        
        # 孔口高程和终孔深度在同一行
        elevation_depth_layout = QHBoxLayout()
        
        # 孔口高程
        elevation_depth_layout.addWidget(QLabel("孔口高程:"))
        self.elevation_spin = QDoubleSpinBox()
        self.elevation_spin.setRange(-1000, 1000)
        self.elevation_spin.setDecimals(2)
        elevation_depth_layout.addWidget(self.elevation_spin)
        elevation_depth_layout.addSpacing(20)
        
        # 终孔深度
        elevation_depth_layout.addWidget(QLabel("终孔深度:"))
        self.final_depth_spin = QDoubleSpinBox()
        self.final_depth_spin.setRange(0, 1000)
        self.final_depth_spin.setDecimals(2)
        elevation_depth_layout.addWidget(self.final_depth_spin)
        
        basic_layout.addRow(elevation_depth_layout)
        
        # 钻探方法和负责人在同一行
        method_responsible_layout = QHBoxLayout()
        
        # 钻探方法（改为ComboBox）
        method_responsible_layout.addWidget(QLabel("钻探方法:"))
        self.drilling_method_edit = QComboBox()
        # 添加钻探方法选项
        drilling_methods = ["干钻", "泥浆护壁钻进", "清水钻进", "风钻", "根管钻进"]
        self.drilling_method_edit.addItems(drilling_methods)
        method_responsible_layout.addWidget(self.drilling_method_edit)
        method_responsible_layout.addSpacing(20)
        
        # 负责人
        method_responsible_layout.addWidget(QLabel("负责人:"))
        self.responsible_person_edit = QLineEdit()
        method_responsible_layout.addWidget(self.responsible_person_edit)
        
        basic_layout.addRow(method_responsible_layout)
        

        
        
        # 开始日期和结束日期在同一行
        date_layout = QHBoxLayout()
        
        # 开始日期
        date_layout.addWidget(QLabel("开始日期:"))
        self.start_date_edit = QDateEdit()
        self.start_date_edit.setCalendarPopup(True)
        self.start_date_edit.setDate(QDate.currentDate())
        date_layout.addWidget(self.start_date_edit)
        date_layout.addSpacing(20)
        
        # 结束日期
        date_layout.addWidget(QLabel("结束日期:"))
        self.end_date_edit = QDateEdit()
        self.end_date_edit.setCalendarPopup(True)
        self.end_date_edit.setDate(QDate.currentDate())
        date_layout.addWidget(self.end_date_edit)
        
        basic_layout.addRow(date_layout)
        
        # 备注
        self.notes_edit = QTextEdit()
        self.notes_edit.setMaximumHeight(80)
        basic_layout.addRow("备注:", self.notes_edit)
        
        scroll_layout.addWidget(basic_group)
        scroll_area.setWidget(scroll_widget)
        scroll_area.setWidgetResizable(True)
        main_layout.addWidget(scroll_area)
        
        # 按钮
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        main_layout.addWidget(button_box)
    
    def load_data(self):
        """加载数据"""
        if not self.drilling_data:
            return
        
        self.point_code_edit.setText(self.drilling_data[1] if self.drilling_data[1] else "")
        # 修复钻孔类型加载：确保使用正确的索引位置
        # 从SQL查询可知，point_type在索引2位置
        current_point_type = self.drilling_data[2] if self.drilling_data[2] is not None else ""
        # 只在类型为空时使用默认值
        if not current_point_type:
            current_point_type = "钻探点"
        # 设置当前类型，确保下拉框中存在该类型
        index = self.point_type_combo.findText(current_point_type)
        if index >= 0:
            self.point_type_combo.setCurrentIndex(index)
        else:
            # 如果下拉框中没有该类型，添加并选中
            self.point_type_combo.addItem(current_point_type)
            self.point_type_combo.setCurrentIndex(self.point_type_combo.count() - 1)
        
        # 初始化X和Y坐标文本框，使用setText方法，不再限制小数位数
        self.x_coordinate_spin.setText(str(safe_float(self.drilling_data[3])))
        self.y_coordinate_spin.setText(str(safe_float(self.drilling_data[4])))
        # 高程和终孔深度仍然是QDoubleSpinBox，继续使用setValue方法
        self.elevation_spin.setValue(safe_float(self.drilling_data[5]))
        self.final_depth_spin.setValue(safe_float(self.drilling_data[6]))
        
        if self.drilling_data[7]:
            # 检查钻探方法是否在ComboBox选项中，如果不在则添加
            method_text = self.drilling_data[7]
            if self.drilling_method_edit.findText(method_text) == -1:
                self.drilling_method_edit.addItem(method_text)
            self.drilling_method_edit.setCurrentText(method_text)
        self.responsible_person_edit.setText(self.drilling_data[8] if self.drilling_data[8] else "")

        
        # 设置日期
        if self.drilling_data[9]:
            start_date = QDate.fromString(self.drilling_data[9], "yyyy-MM-dd")
            if start_date.isValid():
                self.start_date_edit.setDate(start_date)
        
        if self.drilling_data[10]:
            end_date = QDate.fromString(self.drilling_data[10], "yyyy-MM-dd")
            if end_date.isValid():
                self.end_date_edit.setDate(end_date)
        
        self.notes_edit.setText(self.drilling_data[12] if self.drilling_data[12] else "")
    
    def extract_coordinates_from_cad(self):
        """
        从CAD提取坐标
        功能：连接AutoCAD，提示用户点击一个点，获取该点的X和Y坐标，填入窗口文本框，保持窗口显示
        """
        try:
            # 移除self.hide()调用，因为它会导致模态对话框关闭
            # 直接保持窗口显示，不需要隐藏
            
            # 连接到AutoCAD
            import win32com.client
            import traceback
            
            # 尝试导入pythoncom
            try:
                import pythoncom
                # 设置COM线程模型
                pythoncom.CoInitialize()
            except ImportError:
                # 如果pythoncom不可用，继续执行，但可能会导致COM操作失败
                pythoncom = None
                logger.warning("pythoncom模块不可用，CAD坐标提取功能可能受限")
            
            acad = None
            doc = None
            
            try:
                # 尝试使用更直接的方式连接AutoCAD
                # 首先尝试获取正在运行的AutoCAD实例
                try:
                    acad = win32com.client.GetActiveObject("AutoCAD.Application")
                    logger.info("成功连接到正在运行的AutoCAD实例")
                except Exception as e:
                    logger.error(f"无法获取正在运行的AutoCAD实例: {str(e)}")
                    # 尝试获取特定版本的AutoCAD实例
                    # 尝试AutoCAD 2023 (版本27)
                    try:
                        acad = win32com.client.GetActiveObject("AutoCAD.Application.27")  # AutoCAD 2023
                        logger.info("成功连接到正在运行的AutoCAD 2023实例")
                    except Exception as e2:
                        logger.error(f"无法获取正在运行的AutoCAD 2023实例: {str(e2)}")
                        # 尝试AutoCAD 2018 (版本22)
                        try:
                            acad = win32com.client.GetActiveObject("AutoCAD.Application.22")  # AutoCAD 2018
                            logger.info("成功连接到正在运行的AutoCAD 2018实例")
                        except Exception as e3:
                            logger.error(f"无法获取正在运行的AutoCAD 2018实例: {str(e3)}")
                            # 如果没有正在运行的实例，尝试启动AutoCAD
                            # 尝试启动AutoCAD 2023
                            try:
                                acad = win32com.client.DispatchEx("AutoCAD.Application.27")  # 尝试启动AutoCAD 2023
                                logger.info("成功启动AutoCAD 2023实例")
                            except Exception as e4:
                                logger.error(f"无法启动AutoCAD 2023实例: {str(e4)}")
                                # 尝试启动AutoCAD 2018
                                try:
                                    acad = win32com.client.DispatchEx("AutoCAD.Application.22")  # 尝试启动AutoCAD 2018
                                    logger.info("成功启动AutoCAD 2018实例")
                                except Exception as e5:
                                    logger.error(f"无法启动AutoCAD 2018实例: {str(e5)}")
                                    # 尝试启动默认版本
                                    try:
                                        acad = win32com.client.DispatchEx("AutoCAD.Application")
                                        logger.info("成功启动默认版本AutoCAD实例")
                                    except Exception as e6:
                                        # 详细的错误分析
                                        error_msg = str(e6)
                                        logger.error(f"无法启动默认版本AutoCAD实例: {error_msg}")
                                         
                                        # 检查错误类型
                                        if "-2147024156" in error_msg or "请求的操作需要提升" in error_msg:
                                            raise Exception(f"无法连接或启动AutoCAD: 权限不足。请尝试以下解决方法：\n1. 确保AutoCAD已经以管理员身份启动\n2. 关闭所有AutoCAD实例，重新以管理员身份启动\n3. 检查Windows用户账户控制(UAC)设置\n4. 尝试重启计算机\n\n错误详情: {error_msg}")
                                        elif "-2147221020" in error_msg or "未注册的类" in error_msg:
                                            raise Exception(f"无法连接或启动AutoCAD: AutoCAD可能未正确安装或注册。请检查AutoCAD安装状态。错误详情: {error_msg}")
                                        else:
                                            raise Exception(f"无法连接或启动AutoCAD: {error_msg}")
                
                if not acad:
                    raise Exception("无法连接到AutoCAD")
                
                # 确保AutoCAD可见
                acad.Visible = True
                
                # 获取当前文档
                try:
                    doc = acad.ActiveDocument
                    if not doc:
                        # 如果没有活动文档，创建一个新文档
                        doc = acad.Documents.Add()
                        logger.info("创建了新的AutoCAD文档")
                except Exception as e:
                    logger.error(f"无法获取或创建AutoCAD文档: {str(e)}")
                    raise Exception(f"无法获取或创建AutoCAD文档: {str(e)}")
                
                # 直接点击拾取坐标，使用GetEntity方法获取点或对象
                # 实现循环，直到获取到有效坐标或用户取消
                point = None
                while True:
                    try:
                        # 检查doc对象是否有效且包含Utility属性
                        if not hasattr(doc, 'Utility'):
                            raise Exception("AutoCAD文档对象不包含Utility属性")
                        
                        # 获取Utility对象
                        utility = doc.Utility
                        
                        # 确保AutoCAD可见
                        acad.Visible = True
                        logger.info("AutoCAD已设置为可见")
                        
                        # 简单提示用户点击点或对象，支持ESC键取消
                        utility.Prompt("请点击CAD图上的点或对象（按ESC键取消）...\n")
                        logger.info("提示用户点击CAD图上的点或对象，支持ESC键取消")
                        
                        # 使用GetEntity方法获取实体和拾取点
                        try:
                            # 尝试获取实体和拾取点
                            entity_res = utility.GetEntity()
                            logger.info(f"GetEntity返回结果: {entity_res}")
                            
                            # 正常返回格式: (entity_object, pick_point)
                            if isinstance(entity_res, tuple) and len(entity_res) >= 2:
                                # 直接使用拾取点，不需要处理实体
                                pick_point = entity_res[1]  # 拾取点是返回结果的第二个元素
                                logger.info(f"获取到拾取点: {pick_point}")
                                point = pick_point
                                break  # 获取到有效点，退出循环
                            else:
                                logger.error(f"GetEntity返回无效结果: {entity_res}")
                                # 继续循环，再次尝试
                                utility.Prompt("获取无效，再次尝试点击...\n")
                                logger.info("获取无效，再次尝试点击")
                                continue
                        except Exception as e:
                            # 检查是否为用户取消操作
                            # -2147352567 (0x80020009) 是DISP_E_EXCEPTION错误
                            # -2147467260 (0x80004004) 是E_ABORT错误，表示用户取消
                            error_code = getattr(e, 'args', [None])[0]
                            if error_code in [-2147352567, -2147467260]:
                                logger.info("用户按下ESC键取消了CAD选择操作")
                                raise Exception("用户取消了选择操作")
                            else:
                                logger.error(f"GetEntity调用失败: {str(e)}")
                                # 继续循环，再次尝试
                                utility.Prompt(f"获取失败: {str(e)}, 再次尝试...\n")
                                logger.info(f"GetEntity调用失败，再次尝试: {str(e)}")
                                continue
                    except Exception as e:
                        # 检查是否为用户取消操作
                        if "用户取消" in str(e):
                            raise  # 重新抛出用户取消异常
                        else:
                            logger.error(f"尝试获取坐标失败: {str(e)}")
                            # 继续循环，再次尝试
                            utility.Prompt(f"操作失败: {str(e)}, 再次尝试...\n")
                            logger.info(f"操作失败，再次尝试: {str(e)}")
                            continue
                
                # 处理获取到的点坐标
                if point and isinstance(point, (list, tuple)) and len(point) >= 2:
                    # 取回该点的X和Y坐标
                    x = point[0]
                    y = point[1]
                    logger.info(f"提取到坐标: X={x}, Y={y}")
                    
                    # 填入窗口文本框 - 现在使用QLineEdit，不再限制小数位数
                    self.x_coordinate_spin.setText(str(x))
                    self.y_coordinate_spin.setText(str(y))
                    
                    # 将编辑窗口显示到最前端
                    self.show()
                    self.activateWindow()
                    self.raise_()
                    logger.info("编辑窗口已显示到最前端，坐标已填入文本框")
                else:
                    logger.error(f"获取到无效的坐标格式: {point}")
                    raise Exception(f"获取到无效的坐标格式: {point}")
            except Exception as e:
                logger.error(f"从CAD提取坐标失败: {str(e)}")
                logger.error(traceback.format_exc())
                raise
            finally:
                # 释放资源
                doc = None
                acad = None
            
            # 显示窗口
            self.show()
        except Exception as e:
            # 显示错误信息
            QMessageBox.critical(self, "错误", f"从CAD提取坐标失败: {str(e)}")
            # 确保窗口重新显示
            self.show()
        finally:
            # 释放COM资源，只有在pythoncom可用时才调用
            if 'pythoncom' in locals() and pythoncom is not None:
                try:
                    pythoncom.CoUninitialize()
                except Exception:
                    pass
    
    def get_data(self):
        """获取数据"""
        return {
            "point_code": self.point_code_edit.text().strip(),
            "point_type": self.point_type_combo.currentText(),
            "x_coordinate": safe_float(self.x_coordinate_spin.text()),
            "y_coordinate": safe_float(self.y_coordinate_spin.text()),
            "elevation": self.elevation_spin.value(),
            "final_depth": self.final_depth_spin.value(),
            "drilling_method": self.drilling_method_edit.currentText().strip(),
            "responsible_person": self.responsible_person_edit.text().strip(),

            "start_date": self.start_date_edit.date().toString("yyyy-MM-dd"),
            "end_date": self.end_date_edit.date().toString("yyyy-MM-dd"),
            "notes": self.notes_edit.toPlainText().strip()
        }


class DrillingPointDialog(QDialog):
    """
    钻孔数据对话框
    用于显示和管理钻孔点数据
    """
    
    def __init__(self, business_manager=None, project_id=None, db_path=None, parent=None):
        """
        初始化钻孔数据对话框
        
        Args:
            business_manager: 业务管理器实例
            project_id: 当前项目ID
            db_path: 数据库路径
            parent: 父控件
        """
        super().__init__(parent)
        self.business_manager = business_manager
        self.project_id = project_id
        
        # 确保db_path有一个有效的值
        if db_path:
            self.db_path = db_path
        elif business_manager and hasattr(business_manager, 'db_manager') and business_manager.db_manager:
            # 从business_manager获取数据库路径
            self.db_path = business_manager.db_manager.db_path
        else:
            # 使用默认数据库路径
            self.db_path = "D:/1/Geotech/data/geot.db"
            
        self.setWindowTitle("钻孔数据管理")
        self.setMinimumSize(1000, 600)
        self.init_ui()
    
    def init_ui(self):
        """初始化用户界面"""
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 创建表格控件
        self.points_table = QTableWidget()
        self.points_table.setColumnCount(13)  # 删除岩芯采取率列后，列数变为13
        self.points_table.setHorizontalHeaderLabels([
            "ID", "钻孔编号", "钻孔类型", "X坐标", "Y坐标", "高程", "终孔深度",
            "钻探方法", "负责人", "开始日期", "结束日期", "状态", "备注"
        ])
        
        # 设置表格属性
        self.points_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.points_table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.points_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.points_table.setSelectionMode(QTableWidget.SingleSelection)
        # 隐藏ID列
        self.points_table.setColumnHidden(0, True)
        
        # 创建按钮组
        button_layout = QHBoxLayout()
        
        self.add_button = QPushButton("添加钻孔")
        self.edit_button = QPushButton("编辑钻孔")
        self.delete_button = QPushButton("删除钻孔")
        self.refresh_button = QPushButton("刷新数据")
        self.export_button = QPushButton("导出数据")
        
        # 添加按钮到布局
        button_layout.addWidget(self.add_button)
        button_layout.addWidget(self.edit_button)
        button_layout.addWidget(self.delete_button)
        button_layout.addWidget(self.refresh_button)
        button_layout.addWidget(self.export_button)
        button_layout.addStretch()
        
        # 添加控件到主布局
        main_layout.addLayout(button_layout)
        main_layout.addWidget(self.points_table)
        
        # 连接信号槽
        self.refresh_button.clicked.connect(self.load_data)
        self.add_button.clicked.connect(self.add_drilling_point)
        self.edit_button.clicked.connect(self.edit_drilling_point)
        self.delete_button.clicked.connect(self.delete_drilling_point)
        self.export_button.clicked.connect(self.export_data)
        
        # 初始加载数据
        self.load_data()
    
    def add_drilling_point(self):
        """添加钻孔点"""
        try:
            # 创建编辑对话框
            dialog = DrillingPointEditDialog(self.project_id, self.db_path, parent=self)
            
            # 显示对话框
            if dialog.exec_() == QDialog.Accepted:
                # 获取数据
                drilling_data = dialog.get_data()
                
                # 验证数据
                if not drilling_data["point_code"]:
                    QMessageBox.warning(self, "警告", "钻孔编号不能为空")
                    return
                
                # 保存到数据库
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                # 插入数据
                cursor.execute('''
                    INSERT INTO drilling_points 
                    (project_id, point_code, point_type, x_coordinate, y_coordinate, elevation, final_depth, 
                    drilling_method, responsible_person, start_date, end_date, status, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (self.project_id, drilling_data["point_code"], drilling_data["point_type"], 
                      drilling_data["x_coordinate"], drilling_data["y_coordinate"], drilling_data["elevation"], 
                      drilling_data["final_depth"], drilling_data["drilling_method"], 
                      drilling_data["responsible_person"], 
                      drilling_data["start_date"], drilling_data["end_date"], "active", drilling_data["notes"]))
                
                conn.commit()
                conn.close()
                
                QMessageBox.information(self, "成功", "钻孔点添加成功")
                self.load_data()  # 刷新数据
        except Exception as e:
            QMessageBox.critical(self, "错误", f"添加钻孔点失败: {str(e)}")
    
    def edit_drilling_point(self):
        """编辑钻孔点"""
        current_row = self.points_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "警告", "请先选择一个钻孔点")
            return
        
        try:
            # 获取选中的钻孔点ID
            point_id = int(self.points_table.item(current_row, 0).text())
            
            # 从数据库获取完整数据
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, point_code, point_type, x_coordinate, y_coordinate, elevation, final_depth, 
                drilling_method, responsible_person, start_date, end_date, status, notes 
                FROM drilling_points WHERE id = ?
            ''', (point_id,))
            drilling_data = cursor.fetchone()
            conn.close()
            
            if not drilling_data:
                QMessageBox.warning(self, "警告", "未找到钻孔点数据")
                return
            
            # 创建编辑对话框并加载数据
            dialog = DrillingPointEditDialog(self.project_id, self.db_path, drilling_data, parent=self)
            
            # 显示对话框
            if dialog.exec_() == QDialog.Accepted:
                # 获取数据
                updated_data = dialog.get_data()
                
                # 验证数据
                if not updated_data["point_code"]:
                    QMessageBox.warning(self, "警告", "钻孔编号不能为空")
                    return
                
                # 更新到数据库
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                # 更新数据
                cursor.execute('''
                    UPDATE drilling_points 
                    SET point_code = ?, point_type = ?, x_coordinate = ?, y_coordinate = ?, elevation = ?, 
                    final_depth = ?, drilling_method = ?, responsible_person = ?, 
                    start_date = ?, end_date = ?, notes = ?
                    WHERE id = ?
                ''', (updated_data["point_code"], updated_data["point_type"], 
                      updated_data["x_coordinate"], updated_data["y_coordinate"], updated_data["elevation"], 
                      updated_data["final_depth"], updated_data["drilling_method"], 
                      updated_data["responsible_person"], 
                      updated_data["start_date"], updated_data["end_date"], updated_data["notes"], point_id))
                
                conn.commit()
                conn.close()
                
                QMessageBox.information(self, "成功", "钻孔点更新成功")
                self.load_data()  # 刷新数据
        except Exception as e:
            QMessageBox.critical(self, "错误", f"编辑钻孔点失败: {str(e)}")
    
    def delete_drilling_point(self):
        """删除钻孔点"""
        current_row = self.points_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "警告", "请先选择一个钻孔点")
            return
        
        try:
            # 获取选中的钻孔点ID
            point_id = int(self.points_table.item(current_row, 0).text())
            
            # 确认删除
            reply = QMessageBox.question(self, "确认删除", "确定要删除这个钻孔点吗？此操作将删除所有相关数据。",
                                      QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            
            if reply == QMessageBox.Yes:
                # 检查business_manager是否可用
                if self.business_manager and hasattr(self.business_manager, 'delete_drilling_point'):
                    success = self.business_manager.delete_drilling_point(point_id)
                    if success:
                        QMessageBox.information(self, "成功", "钻孔点删除成功")
                        self.load_data()  # 刷新数据
                    else:
                        QMessageBox.warning(self, "失败", "钻孔点删除失败")
                else:
                    # 直接使用数据库连接删除
                    conn = sqlite3.connect(self.db_path)
                    cursor = conn.cursor()
                    
                    # 开始事务
                    conn.execute("BEGIN TRANSACTION")
                    
                    try:
                        # 删除相关数据，使用try-except处理表不存在的情况
                        try:
                            cursor.execute("DELETE FROM standard_penetration_tests WHERE drilling_point_id = ?", (point_id,))
                        except sqlite3.OperationalError:
                            pass
                        
                        try:
                            cursor.execute("DELETE FROM in_situ_test_data WHERE drill_id = ?", (point_id,))
                        except sqlite3.OperationalError:
                            pass
                        
                        try:
                            cursor.execute("DELETE FROM strata WHERE drilling_id = ?", (point_id,))
                        except sqlite3.OperationalError:
                            pass
                        
                        # 删除主表数据
                        cursor.execute("DELETE FROM drilling_points WHERE id = ?", (point_id,))
                        
                        # 提交事务
                        conn.commit()
                        QMessageBox.information(self, "成功", "钻孔点删除成功")
                        self.load_data()  # 刷新数据
                    except Exception as e:
                        # 回滚事务
                        conn.rollback()
                        QMessageBox.critical(self, "错误", f"删除钻孔点失败: {str(e)}")
                    finally:
                        conn.close()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"删除钻孔点失败: {str(e)}")
    
    def export_data(self):
        """导出数据"""
        try:
            # 获取表格中的所有数据
            row_count = self.points_table.rowCount()
            if row_count == 0:
                QMessageBox.warning(self, "警告", "没有数据可导出")
                return
            
            # 打开文件对话框
            file_path, _ = QFileDialog.getSaveFileName(self, "导出数据", "", "CSV文件 (*.csv)")
            if not file_path:
                return
            
            # 写入CSV文件
            with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                
                # 写入表头
                header = ["ID", "钻孔编号", "钻孔类型", "X坐标", "Y坐标", "高程", "终孔深度", 
                         "钻探方法", "负责人", "岩芯采取率", "开始日期", "结束日期", "状态", "备注"]
                writer.writerow(header)
                
                # 写入数据
                for row in range(row_count):
                    row_data = []
                    for col in range(self.points_table.columnCount()):
                        item = self.points_table.item(row, col)
                        row_data.append(item.text() if item else "")
                    writer.writerow(row_data)
            
            QMessageBox.information(self, "成功", f"数据已导出到: {file_path}")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"导出数据失败: {str(e)}")
    
    def load_data(self):
        """加载勘探点数据"""
        # 清空表格
        self.points_table.setRowCount(0)
        
        if not self.project_id:
            # 添加提示行
            self.points_table.insertRow(0)
            item = QTableWidgetItem("请先选择一个项目")
            item.setFlags(item.flags() & ~Qt.ItemIsSelectable)
            item.setForeground(QColor(0, 0, 255))  # 蓝色文字
            item.setFont(QFont("Arial", 12, QFont.Bold))  # 加粗字体
            self.points_table.setItem(0, 0, item)
            self.points_table.setSpan(0, 0, 1, self.points_table.columnCount())
            # 设置居中对齐
            self.points_table.item(0, 0).setTextAlignment(Qt.AlignCenter)
            return
            
        try:
            points = []
            
            # 优先使用business_manager获取数据
            if self.business_manager:
                print("Using business_manager to get data")
                if hasattr(self.business_manager, 'drilling_manager') and hasattr(self.business_manager.drilling_manager, 'get_drillings_by_project'):
                    print("Using business_manager.drilling_manager.get_drillings_by_project")
                    points = self.business_manager.drilling_manager.get_drillings_by_project(self.project_id)
                elif hasattr(self.business_manager, 'get_drilling_points_by_project'):
                    print("Using business_manager.get_drilling_points_by_project")
                    points = self.business_manager.get_drilling_points_by_project(self.project_id)
                elif hasattr(self.business_manager, 'get_drillings_by_project'):
                    print("Using business_manager.get_drillings_by_project")
                    points = self.business_manager.get_drillings_by_project(self.project_id)
                elif hasattr(self.business_manager, 'db_manager') and hasattr(self.business_manager.db_manager, 'get_drilling_points_by_project'):
                    print("Using business_manager.db_manager.get_drilling_points_by_project")
                    points = self.business_manager.db_manager.get_drilling_points_by_project(self.project_id)
                elif hasattr(self.business_manager, 'db_manager') and hasattr(self.business_manager.db_manager, 'execute_query'):
                    print("Using business_manager.db_manager.execute_query")
                    points = self.business_manager.db_manager.execute_query(
                        "SELECT * FROM drilling_points WHERE project_id = ? ORDER BY point_code",
                        (self.project_id,)
                    )
            
            # 如果business_manager不可用或没有获取到数据，回退到直接数据库连接
            if not points:
                print(f"Falling back to direct database connection, db_path: {self.db_path}")
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                # 简单的SQL查询，避免使用三重引号，移除status = 'active'条件，确保所有数据都能显示
                sql = "SELECT id, point_code, point_type, x_coordinate, y_coordinate, elevation, final_depth, drilling_method, responsible_person, start_date, end_date, status, notes FROM drilling_points WHERE project_id = ? ORDER BY point_code"
                print(f"Executing SQL: {sql} with project_id: {self.project_id}")
                cursor.execute(sql, (self.project_id,))
                points = cursor.fetchall()
                conn.close()
                print(f"Retrieved {len(points)} points from database")
            else:
                print(f"Got {len(points)} points from business_manager")
            
            # 清空表格
            self.points_table.setRowCount(0)
            print("Table cleared")
            
            # 填充表格
            if points:
                for row, point in enumerate(points):
                    print(f"Adding row {row}: {point}")
                    self.points_table.insertRow(row)
                    
                    # 确保point是元组格式
                    if not isinstance(point, (list, tuple)):
                        # 如果point是对象，将其转换为列表
                        if hasattr(point, '__dict__'):
                            # 处理字段名映射问题：对象属性名可能与数据库字段名不同
                            point_id = getattr(point, 'id', 0)
                            point_code = getattr(point, 'point_code', '') or getattr(point, 'drill_code', '')
                            # 处理类型字段 - 从日志看，对象可能没有point_type属性，需要检查其他可能的属性名
                            point_type = getattr(point, 'point_type', '') or getattr(point, 'type', '')
                            # 确保类型字段不为空
                            if not point_type:
                                # 尝试从其他属性获取类型信息，或者使用默认值
                                point_type = "钻探点"  # 设置默认值
                            x_coordinate = getattr(point, 'x_coordinate', 0.0)
                            y_coordinate = getattr(point, 'y_coordinate', 0.0)
                            elevation = getattr(point, 'elevation', 0.0)
                            
                            # 钻孔总深度与数据表中final_depth字段对应
                            final_depth = getattr(point, 'final_depth', 0.0) or getattr(point, 'depth', 0.0)
                            drilling_method = getattr(point, 'drilling_method', '')
                            responsible_person = getattr(point, 'responsible_person', '')

                            start_date = getattr(point, 'start_date', '')
                            end_date = getattr(point, 'end_date', '')
                            status = getattr(point, 'status', 'active')
                            notes = getattr(point, 'notes', '')
                            
                            # 转换为列表格式，确保与表格列对应
                            point = [point_id, point_code, point_type, x_coordinate, y_coordinate, elevation,
                                    final_depth, drilling_method, responsible_person, 
                                    start_date, end_date, status, notes]
                        else:
                            continue
                    
                    # 直接填充表格，不进行复杂的对象转换
                    if isinstance(point, (list, tuple)):
                        # 如果point是元组或列表，直接使用
                        for col, value in enumerate(point):
                            if col < self.points_table.columnCount():
                                item = QTableWidgetItem(str(value) if value is not None else "")
                                self.points_table.setItem(row, col, item)
                    else:
                        # 如果point是对象，直接使用属性填充
                        self.points_table.setItem(row, 0, QTableWidgetItem(str(getattr(point, 'id', 0))))
                        self.points_table.setItem(row, 1, QTableWidgetItem(getattr(point, 'point_code', '') or getattr(point, 'drill_code', '')))
                        # 修复钻孔类型显示：确保从正确的属性获取类型，并避免默认值覆盖实际数据
                        point_type = getattr(point, 'point_type', '')
                        # 只在类型为空时使用默认值
                        if not point_type:
                            point_type = getattr(point, 'type', '') 
                        self.points_table.setItem(row, 2, QTableWidgetItem(point_type))
                        self.points_table.setItem(row, 3, QTableWidgetItem(str(getattr(point, 'x_coordinate', 0.0))))
                        self.points_table.setItem(row, 4, QTableWidgetItem(str(getattr(point, 'y_coordinate', 0.0))))
                        self.points_table.setItem(row, 5, QTableWidgetItem(str(getattr(point, 'elevation', 0.0))))
                        self.points_table.setItem(row, 6, QTableWidgetItem(str(getattr(point, 'final_depth', 0.0) or getattr(point, 'depth', 0.0))))
                        self.points_table.setItem(row, 7, QTableWidgetItem(getattr(point, 'drilling_method', '')))
                        self.points_table.setItem(row, 8, QTableWidgetItem(getattr(point, 'responsible_person', '')))
                        self.points_table.setItem(row, 9, QTableWidgetItem(str(getattr(point, 'start_date', ''))))
                        self.points_table.setItem(row, 10, QTableWidgetItem(str(getattr(point, 'end_date', ''))))
                        self.points_table.setItem(row, 11, QTableWidgetItem(getattr(point, 'status', 'active')))
                        self.points_table.setItem(row, 12, QTableWidgetItem(getattr(point, 'notes', '')))
            else:
                # 如果没有获取到数据，添加一个提示项
                self.points_table.insertRow(0)
                item = QTableWidgetItem("未找到勘探点数据")
                item.setFlags(item.flags() & ~Qt.ItemIsSelectable)
                item.setForeground(QColor(0, 0, 255))  # 蓝色文字
                item.setFont(QFont("Arial", 12, QFont.Bold))  # 加粗字体
                self.points_table.setItem(0, 0, item)
                self.points_table.setSpan(0, 0, 1, self.points_table.columnCount())
                # 设置居中对齐
                self.points_table.item(0, 0).setTextAlignment(Qt.AlignCenter)
        
        except Exception as e:
            # 加载失败时显示错误消息
            self.points_table.insertRow(0)
            item = QTableWidgetItem(f"加载数据失败: {str(e)}")
            item.setFlags(item.flags() & ~Qt.ItemIsSelectable)
            item.setForeground(QColor(255, 0, 0))
            self.points_table.setItem(0, 0, item)
            self.points_table.setSpan(0, 0, 1, self.points_table.columnCount())
            # 设置居中对齐
            self.points_table.item(0, 0).setTextAlignment(Qt.AlignCenter)
            print(f"Error loading data: {e}")
