from PyQt5.QtWidgets import (    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QPushButton, QLabel,    QComboBox, QTableWidget, QTableWidgetItem, QHeaderView, QSplitter,    QMessageBox, QFileDialog, QCheckBox, QLineEdit, QSpinBox, QDoubleSpinBox,    QFormLayout, QGridLayout, QDialog, QDialogButtonBox, QListWidget,    QListWidgetItem, QGraphicsView, QGraphicsScene, QTabWidget, QAction, QMenu,    QGraphicsRectItem, QGraphicsLineItem, QApplication)
from PyQt5.QtWidgets import QGraphicsItem
from PyQt5.QtCore import QEvent
from PyQt5.QtWidgets import QGraphicsSceneMouseEvent
from PyQt5.QtCore import Qt, QSize, QRect, QRectF, QPoint, QPointF, pyqtSignal
from PyQt5.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPixmap, QImage, QPolygonF, QTextOption
import sys
import os
import logging
import math
from datetime import datetime
from dataclasses import dataclass
from typing import List, Optional, Dict
import numpy as np

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

logger = logging.getLogger(__name__)

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
# 导入数据库管理器
from src.db.db_manager import DatabaseManager

# 从profile_module.py导入必要的类
from .profile_module import ProfileMapModule

class GenerateProfileModule(QWidget):
    """
    生成剖面图模块
    负责生成剖面图功能
    """
    def __init__(self, business_manager, parent=None):
        super().__init__(parent)
        self.business_manager = business_manager
        self.parent = parent
        
        # 当前项目ID
        self.current_project_id = None
        if business_manager:
            if hasattr(business_manager, 'get_current_project_id'):
                self.current_project_id = business_manager.get_current_project_id()
            elif hasattr(business_manager, 'get_current_project'):
                current_project = business_manager.get_current_project()
                if current_project and hasattr(current_project, 'id'):
                    self.current_project_id = current_project.id
            elif hasattr(business_manager, 'current_project_id'):
                self.current_project_id = business_manager.current_project_id
        
        # 初始化UI
        self.init_ui()
        
        # 加载数据
        self.load_profile_lines()
        
        # 连接信号
        self.connect_signals()
    
    def init_ui(self):
        """
        初始化UI
        """
        # 主布局
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)
        
        # 水平分隔器
        splitter = QSplitter(Qt.Horizontal)
        splitter.setHandleWidth(10)
        
        # 创建左侧面板
        left_panel = self.create_left_panel()
        splitter.addWidget(left_panel)
        
        # 创建右侧面板
        right_panel = self.create_right_panel()
        splitter.addWidget(right_panel)
        
        # 设置分隔器比例
        splitter.setSizes([250, 750])
        
        main_layout.addWidget(splitter)
        
        # 创建底部按钮
        self.create_bottom_buttons(main_layout)
    
    def create_left_panel(self):
        """
        创建左侧面板
        仅包含剖面线选择功能，删除关联钻孔功能
        """
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # 剖面线选择组
        profile_group = QGroupBox("剖面线选择")
        profile_layout = QVBoxLayout(profile_group)
        
        # 搜索框
        search_layout = QHBoxLayout()
        search_label = QLabel("搜索:")
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("输入剖面线编号搜索")
        search_layout.addWidget(search_label)
        search_layout.addWidget(self.search_edit)
        profile_layout.addLayout(search_layout)
        
        # 剖面线列表
        self.profile_list = QListWidget()
        self.profile_list.setSelectionMode(QListWidget.SingleSelection)
        profile_layout.addWidget(self.profile_list)
        
        layout.addWidget(profile_group)
        
        # 连接信号
        self.search_edit.textChanged.connect(self.on_search_text_changed)
        self.profile_list.itemSelectionChanged.connect(self.on_profile_selection_changed)
        
        return panel
    
    def create_right_panel(self):
        """
        创建右侧面板
        包含剖面图参数设置，将所有参数合并到一个设置组中
        """
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # 剖面图参数设置，将所有参数合并到一个组中
        settings_widget = QWidget()
        settings_layout = QVBoxLayout(settings_widget)
        
        # 合并后的设置组，不显示标题
        merged_group = QGroupBox()
        merged_layout = QVBoxLayout(merged_group)
        
        # 剖面线信息行
        info_layout = QGridLayout()
        
        # 长度和高度范围
        self.length_edit = QLineEdit()
        self.length_edit.setReadOnly(True)
        self.length_edit.setStyleSheet("background-color: #f0f0f0;")
        self.height_edit = QLineEdit()
        self.height_edit.setReadOnly(True)
        self.height_edit.setStyleSheet("background-color: #f0f0f0;")
        
        info_layout.addWidget(QLabel("长度 (m):"), 0, 0)
        info_layout.addWidget(self.length_edit, 0, 1)
        info_layout.addWidget(QLabel("高度范围 (m):"), 0, 2)
        info_layout.addWidget(self.height_edit, 0, 3)
        
        merged_layout.addLayout(info_layout)
        
        # 适合图框行
        frame_layout = QHBoxLayout()
        frame_layout.addWidget(QLabel("图框尺寸:"))
        
        self.frame_size_combo = QComboBox()
        frame_sizes = [
            "A0 841*1189", "A0 1189*841", "A1 594*841", "A1 841*594",
            "A2 420*594", "A2 594*420", "A3 297*420", "A3 420*297",
            "A4 210*297", "A4 297*210", "自定义尺寸"
        ]
        self.frame_size_combo.addItems(frame_sizes)
        frame_layout.addWidget(self.frame_size_combo)
        
        # 自定义尺寸输入
        self.custom_width_edit = QDoubleSpinBox()
        self.custom_width_edit.setRange(100, 2000)
        self.custom_width_edit.setSingleStep(10)
        self.custom_width_edit.setValue(1189)
        self.custom_width_edit.hide()
        self.custom_height_edit = QDoubleSpinBox()
        self.custom_height_edit.setRange(100, 2000)
        self.custom_height_edit.setSingleStep(10)
        self.custom_height_edit.setValue(841)
        self.custom_height_edit.hide()
        
        frame_layout.addWidget(QLabel("长 (mm):"))
        frame_layout.addWidget(self.custom_width_edit)
        frame_layout.addWidget(QLabel("宽 (mm):"))
        frame_layout.addWidget(self.custom_height_edit)
        
        # 连接信号
        self.frame_size_combo.currentIndexChanged.connect(self.on_frame_size_changed)
        
        merged_layout.addLayout(frame_layout)
        
        # 比例尺设置行
        scale_layout = QGridLayout()
        
        # 水平比例尺
        scale_layout.addWidget(QLabel("水平比例尺:"), 0, 0)
        self.horizontal_scale_combo = QComboBox()
        horizontal_scales = ["1:100", "1:200", "1:300", "1:400", "1:500", "1:1000", "1:5000"]
        self.horizontal_scale_combo.addItems(horizontal_scales)
        self.horizontal_scale_combo.setCurrentText("1:1000")
        scale_layout.addWidget(self.horizontal_scale_combo, 0, 1)
        
        # 垂直比例尺
        scale_layout.addWidget(QLabel("垂直比例尺:"), 0, 2)
        self.vertical_scale_combo = QComboBox()
        vertical_scales = ["1:50", "1:100", "1:150", "1:200", "1:300", "1:400", "1:500"]
        self.vertical_scale_combo.addItems(vertical_scales)
        self.vertical_scale_combo.setCurrentText("1:200")
        scale_layout.addWidget(self.vertical_scale_combo, 0, 3)
        
        merged_layout.addLayout(scale_layout)
        
        # 填充方式设置行
        fill_layout = QVBoxLayout()
        fill_layout.addWidget(QLabel("填充方式:"))
        
        # 创建单选按钮组
        from PyQt5.QtWidgets import QRadioButton, QButtonGroup
        self.fill_button_group = QButtonGroup()
        
        # 满填充选项
        self.full_fill_radio = QRadioButton("满填充，全部地层进行填充")
        self.full_fill_radio.setChecked(True)  # 默认选择满填充
        self.fill_button_group.addButton(self.full_fill_radio, 0)
        fill_layout.addWidget(self.full_fill_radio)
        
        # 钻孔两侧填充选项
        self.drill_fill_radio = QRadioButton("钻孔两侧各50个单位宽度用所在层PAT文件填充")
        self.fill_button_group.addButton(self.drill_fill_radio, 1)
        fill_layout.addWidget(self.drill_fill_radio)
        
        merged_layout.addLayout(fill_layout)
        
        settings_layout.addWidget(merged_group)
        
        # 直接添加设置控件到右侧面板，不使用选项卡
        layout.addWidget(settings_widget)
        
        return panel
    
    def create_bottom_buttons(self, main_layout):
        """
        创建底部按钮
        只保留在AUTO CAD中生成剖面图按钮
        """
        # 创建底部按钮布局
        bottom_layout = QHBoxLayout()
        
        # 在AUTO CAD中生成剖面图按钮
        self.generate_cad_btn = QPushButton("在AUTO CAD中生成剖面图")
        self.generate_cad_btn.clicked.connect(self.generate_cad_profile)
        bottom_layout.addWidget(self.generate_cad_btn)
        
        bottom_layout.addStretch()
        
        main_layout.addLayout(bottom_layout)
    
    def load_profile_lines(self):
        """
        加载剖面线数据
        """
        # 从数据库加载剖面线数据
        try:
            if self.business_manager and hasattr(self.business_manager, 'get_profile_lines'):
                profile_lines = self.business_manager.get_profile_lines(self.current_project_id)
                self.profile_list.clear()
                for line in profile_lines:
                    item = QListWidgetItem(f"{line['profile_name']}")
                    item.setData(Qt.UserRole, line['id'])
                    self.profile_list.addItem(item)
        except Exception as e:
            logger.error(f"加载剖面线数据失败: {str(e)}")
            QMessageBox.warning(self, "警告", f"加载剖面线数据失败: {str(e)}")
    
    def on_search_text_changed(self, text):
        """
        搜索框文本变化事件
        """
        # 过滤显示的剖面线
        for i in range(self.profile_list.count()):
            item = self.profile_list.item(i)
            item_text = item.text()
            if text.lower() in item_text.lower():
                item.setHidden(False)
            else:
                item.setHidden(True)
    
    def on_profile_selection_changed(self):
        """
        剖面线选择变化事件
        删除了关联钻孔加载
        """
        selected_items = self.profile_list.selectedItems()
        if selected_items:
            profile_id = selected_items[0].data(Qt.UserRole)
            # 不再加载关联的钻孔数据
            pass
        else:
            # 不再清空钻孔表格
            pass
    
    def on_frame_size_changed(self, index):
        """
        图框尺寸选择变化事件处理
        
        Args:
            index: 选中项的索引
        """
        # 根据选中的图框尺寸显示或隐藏自定义尺寸输入
        frame_size = self.frame_size_combo.currentText()
        if frame_size == "自定义尺寸":
            self.custom_width_edit.show()
            self.custom_height_edit.show()
        else:
            self.custom_width_edit.hide()
            self.custom_height_edit.hide()
    
    def connect_signals(self):
        """
        连接信号
        """
        pass
    
    def generate_cad_profile(self):
        """
        在AutoCAD中生成剖面图
        """
        try:
            logger.info("开始在AutoCAD中生成剖面图")
            
            # 获取选中的剖面线
            selected_items = self.profile_list.selectedItems()
            if not selected_items:
                logger.warning("在AutoCAD中生成剖面图失败：未选中剖面线")
                QMessageBox.warning(self, "警告", "请先选择剖面线")
                return False
            
            profile_id = selected_items[0].data(Qt.UserRole)
            logger.info(f"开始在AutoCAD中生成剖面线ID为{profile_id}的剖面图")
            
            # 直接调用当前类的AutoCAD生成方法
            result = self._generate_cad_profile(profile_id)
            if result:
                QMessageBox.information(self, "成功", f"已在AutoCAD中生成剖面线ID为 {profile_id} 的剖面图")
                return True
            else:
                QMessageBox.warning(self, "警告", f"在AutoCAD中生成剖面线ID为 {profile_id} 的剖面图失败")
                return False
        except Exception as e:
            logger.error(f"在AutoCAD中生成剖面图失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
            QMessageBox.warning(self, "错误", f"在AutoCAD中生成剖面图失败: {str(e)}")
            return False
            
    def _generate_cad_profile(self, profile_id):
        """
        在AutoCAD中生成剖面图
        
        Returns:
            bool: 是否生成成功
        """
        try:
            logger.info(f"开始生成剖面线ID为{profile_id}的CAD剖面图")
            
            # 尝试导入COM相关模块
            try:
                import win32com.client
                import pythoncom
                
                # 初始化COM
                pythoncom.CoInitialize()
                
                # 连接到AutoCAD
                logger.info("连接到AutoCAD")
                # 使用基本的Dispatch方法连接AutoCAD，这是最可靠的方法
                try:
                    # 首先尝试直接连接AutoCAD
                    acad = win32com.client.Dispatch("AutoCAD.Application")
                    logger.info("成功连接到AutoCAD实例")
                except Exception as e:
                    logger.error(f"无法连接到AutoCAD: {str(e)}")
                    raise Exception(f"无法连接到AutoCAD: {str(e)}")
                
                # 确保AutoCAD可见（添加异常处理，某些版本中Visible属性可能是只读的）
                try:
                    acad.Visible = True
                    logger.info("成功设置AutoCAD可见")
                except Exception as e:
                    logger.info(f"无法设置AutoCAD可见，程序将继续执行: {str(e)}")
                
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
                
                # 在连接CAD后，将数据库中所有PAT文件的填充比例改为1
                logger.info("开始更新数据库中所有PAT文件的填充比例为1")
                try:
                    # 更新数据库中所有PAT文件的填充比例
                    update_query = """
                        UPDATE layer_classification 
                        SET pattern_scale = 1 
                        WHERE pattern_file IS NOT NULL AND pattern_file != ''
                    """
                    self.business_manager.db_manager.execute_query(update_query)
                    logger.info("成功更新数据库中所有PAT文件的填充比例为1")
                except Exception as e:
                    logger.error(f"更新PAT文件填充比例失败: {str(e)}")
                    # 这里不抛出异常，只记录日志，继续执行后续操作
                
                # 重新获取文档对象，确保其有效性
                try:
                    doc = acad.ActiveDocument
                    if not doc:
                        doc = acad.Documents.Add()
                        logger.info("重新创建了新的AutoCAD文档")
                    logger.info("成功获取有效的AutoCAD文档对象")
                except Exception as e:
                    logger.error(f"无法重新获取AutoCAD文档: {str(e)}")
                    raise Exception(f"无法重新获取AutoCAD文档: {str(e)}")
                
                # 访问ModelSpace
                try:
                    model = doc.ModelSpace
                    logger.info("成功获取AutoCAD ModelSpace")
                except AttributeError as e:
                    logger.error(f"无法访问ModelSpace属性: {str(e)}")
                    # 尝试使用另一种方式访问ModelSpace
                    try:
                        # 尝试使用Documents.Item(index).ModelSpace
                        model = acad.Documents.Item(0).ModelSpace
                        logger.info("通过Documents.Item(0).ModelSpace成功获取ModelSpace")
                    except Exception as e2:
                        logger.error(f"通过Documents.Item(0).ModelSpace访问也失败: {str(e2)}")
                        raise Exception(f"无法访问AutoCAD ModelSpace: {str(e)}")
                
                # 在连接CAD后，将数据库中所有PAT文件的目录添加到AutoCAD支持路径并加载PAT文件
                logger.info("开始将PAT文件目录添加到AutoCAD支持路径并加载PAT文件")
                try:
                    # 查询数据库中所有PAT文件
                    query = """
                        SELECT DISTINCT pattern_file 
                        FROM layer_classification 
                        WHERE pattern_file IS NOT NULL AND pattern_file != ''
                    """
                    pat_files = self.business_manager.db_manager.execute_query(query)
                    
                    # 已添加的支持路径集合，避免重复添加
                    added_support_paths = set()
                    
                    # 提取PAT文件中的填充图案名称
                    def extract_pattern_name(pattern_file):
                        """
                        从PAT文件中提取填充图案名称
                        """
                        try:
                            # 尝试使用多种编码读取文件
                            encodings = ['gbk', 'utf-8', 'gb2312', 'ansi']
                            first_line = None
                            
                            for encoding in encodings:
                                try:
                                    with open(pattern_file, 'r', encoding=encoding) as f:
                                        first_line = f.readline().strip()
                                    break
                                except UnicodeDecodeError:
                                    continue
                            
                            if first_line and first_line.startswith('*'):
                                # 解析第一行：*填充花纹名称，中文名称
                                pattern_info = first_line[1:]  # 去掉*号
                                if ',' in pattern_info:
                                    # 只取逗号前的部分作为填充样式名称
                                    pattern_name = pattern_info.split(',')[0].strip()
                                else:
                                    # 如果没有逗号，使用整个内容
                                    pattern_name = pattern_info.strip()
                            else:
                                # 如果第一行不是预期格式，使用文件名作为填充样式名称
                                pattern_name = os.path.splitext(os.path.basename(pattern_file))[0]
                            
                            return pattern_name
                        except Exception as e:
                            logger.warning(f"读取PAT文件 {pattern_file} 第一行失败，使用文件名作为填充名称: {str(e)}")
                            return os.path.splitext(os.path.basename(pattern_file))[0]
                    
                    for pat_info in pat_files:
                        pattern_file = pat_info['pattern_file']
                        
                        # 检查PAT文件是否存在
                        if os.path.exists(pattern_file):
                            # 提取PAT文件目录
                            pat_dir = os.path.dirname(pattern_file)
                            
                            # 将PAT目录添加到AutoCAD支持路径
                            if pat_dir not in added_support_paths:
                                try:
                                    # 获取当前支持路径
                                    current_support_path = acad.Preferences.Files.SupportPath
                                    # 检查目录是否已在支持路径中
                                    if pat_dir not in current_support_path:
                                        # 添加目录到支持路径
                                        acad.Preferences.Files.SupportPath += f";{pat_dir}"
                                        added_support_paths.add(pat_dir)
                                        logger.info(f"已将PAT目录添加到AutoCAD支持路径: {pat_dir}")
                                    else:
                                        logger.info(f"PAT目录已在AutoCAD支持路径中: {pat_dir}")
                                        added_support_paths.add(pat_dir)
                                except Exception as e:
                                    logger.warning(f"无法添加PAT目录到AutoCAD支持路径: {str(e)}")
                            
                            # 提取填充图案名称
                            pattern_name = extract_pattern_name(pattern_file)
                            
                            # 加载PAT文件到AutoCAD
                            try:
                                # 直接尝试加载填充样式文件
                                # 如果样式已存在，LoadHatchPatternFile会自动跳过
                                doc.LoadHatchPatternFile(pattern_name, pattern_file)
                                logger.info(f"成功加载PAT文件到AutoCAD: {pattern_file} -> {pattern_name}")
                            except Exception as e:
                                logger.warning(f"加载PAT文件到AutoCAD失败: {pattern_file}, 错误: {str(e)}")
                        else:
                            logger.warning(f"PAT文件不存在: {pattern_file}")
                    
                    logger.info("完成将PAT文件目录添加到AutoCAD支持路径并加载PAT文件")
                except Exception as e:
                    logger.error(f"处理PAT文件目录时失败: {str(e)}")
                    # 这里不抛出异常，只记录日志，继续执行后续操作
                
                # 获取剖面线数据
                profile_data = self.get_profile_data(profile_id)
                if not profile_data:
                    QMessageBox.warning(self, "警告", "获取剖面线数据失败")
                    return False
                
                # 调用draw_profile_directly方法绘制剖面图
                result = self.draw_profile_directly(doc, model, profile_data)
                if result:
                    return True
                else:
                    return False
            except ImportError as com_e:
                logger.error(f"无法导入COM相关模块: {str(com_e)}")
                QMessageBox.warning(self, "错误", "无法导入COM相关模块，可能未安装pywin32")
                return False
            except Exception as cad_e:
                logger.error(f"AutoCAD操作失败: {str(cad_e)}")
                import traceback
                logger.error(f"AutoCAD操作错误堆栈: {traceback.format_exc()}")
                QMessageBox.warning(self, "错误", f"AutoCAD操作失败: {str(cad_e)}")
                return False
            finally:
                # 释放COM资源
                pythoncom.CoUninitialize()
        except Exception as e:
            logger.error(f"生成CAD剖面图失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
            QMessageBox.critical(self, "错误", f"生成CAD剖面图失败: {str(e)}")
            return False
            
    def get_profile_data(self, profile_id):
        """
        获取剖面线数据
        
        Args:
            profile_id: 剖面线ID
            
        Returns:
            dict: 剖面线数据
        """
        try:
            logger.info(f"获取剖面线ID为{profile_id}的数据")
            
            if not self.business_manager or not hasattr(self.business_manager, 'db_manager'):
                logger.error("业务管理器或db_manager未初始化")
                return None
            
            # 查询剖面线基本信息
            profile_query = """
                SELECT profile_name, direction, horizontal_scale, vertical_scale, project_id, point_spacing 
                FROM profile_lines 
                WHERE id = ?
            """
            profile_result = self.business_manager.db_manager.execute_query(profile_query, (profile_id,))
            
            if not profile_result:
                logger.warning(f"未找到剖面线ID为{profile_id}的基本信息")
                return None
            
            # 确保profile_info是字典格式，包含project_id和point_spacing
            profile_info = {}
            if isinstance(profile_result[0], (list, tuple)):
                # 如果结果是列表/元组，转换为字典
                profile_info = {
                    'profile_name': profile_result[0][0],
                    'direction': profile_result[0][1],
                    'horizontal_scale': profile_result[0][2],
                    'vertical_scale': profile_result[0][3],
                    'project_id': profile_result[0][4] if len(profile_result[0]) > 4 else 1,
                    'point_spacing': profile_result[0][5] if len(profile_result[0]) > 5 else ''
                }
            else:
                # 如果结果已经是字典，直接使用
                profile_info = profile_result[0].copy()
                if 'project_id' not in profile_info:
                    profile_info['project_id'] = 1
                if 'point_spacing' not in profile_info:
                    profile_info['point_spacing'] = ''
            
            # 查询关联的钻孔ID列表（保留顺序）
            association_query = """
                SELECT drilling_point_id FROM profile_drilling_points 
                WHERE profile_id = ?
                ORDER BY id
            """
            association_result = self.business_manager.db_manager.execute_query(association_query, (profile_id,))
            
            if not association_result:
                logger.warning(f"剖面线ID为{profile_id}未关联任何钻孔")
                return None
            
            # 提取钻孔ID列表
            drill_ids = []
            for row in association_result:
                if isinstance(row, (list, tuple)):
                    drill_ids.append(row[0])
                elif isinstance(row, dict):
                    drill_ids.append(row.get('drilling_point_id'))
            
            if not drill_ids:
                logger.warning(f"未提取到有效的钻孔ID列表")
                return None
            
            # 查询钻孔数据
            placeholders = ','.join(['?'] * len(drill_ids))
            drill_query = f"""
                SELECT dp.id, dp.point_code, dp.elevation, dp.final_depth, dp.x_coordinate, dp.y_coordinate
                FROM drilling_points dp
                WHERE dp.id IN ({placeholders})
            """
            drills = self.business_manager.db_manager.execute_query(drill_query, drill_ids)
            
            # 查询地层数据
            stratum_query = f"""
                SELECT dp.id as drill_id, ds.stratum_name, ds.layer_name, ds.top_depth, ds.bottom_depth, ds.stratum_order 
                FROM drilling_strata ds 
                JOIN drilling_points dp ON ds.drilling_point_id = dp.id 
                WHERE dp.id IN ({placeholders})
            """
            strata = self.business_manager.db_manager.execute_query(stratum_query, drill_ids)
            
            # 组织数据
            profile_data = {
                'profile_id': profile_id,
                'profile_info': profile_info,
                'drills': drills,
                'strata': strata
            }
            
            return profile_data
        except Exception as e:
            logger.error(f"获取剖面线数据失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
            return None
            
    def get_stratum_info_by_drill_id(self, drill_id, stratum_identifier):
        """
        根据钻孔ID和地层标识获取地层信息
        
        Args:
            drill_id: 钻孔ID
            stratum_identifier: 地层标识（可以是stratum_id、地层名称等）
        
        Returns:
            dict: 地层信息或None
        """
        try:
            if not hasattr(self, 'business_manager') or not self.business_manager or not hasattr(self.business_manager, 'db_manager'):
                logger.warning("business_manager或db_manager不可用，无法获取地层信息")
                return None
                
            db_manager = self.business_manager.db_manager
            if not db_manager:
                logger.warning("db_manager为None，无法获取地层信息")
                return None
            
            # 查询地层信息，包含bottom_depth
            query = """
            SELECT stratum_name, layer_name, stratum_order, bottom_depth
            FROM drilling_strata
            WHERE drilling_point_id = ?
            AND (stratum_name = ? OR layer_name = ? OR (stratum_name || '-' || layer_name) = ?)
            """
            
            result = db_manager.execute_query(query, (drill_id, stratum_identifier, stratum_identifier, stratum_identifier))
            
            if result:
                return result[0]
            
            # 如果精确匹配失败，尝试部分匹配
            query = """
            SELECT stratum_name, layer_name, stratum_order, bottom_depth
            FROM drilling_strata
            WHERE drilling_point_id = ?
            AND (stratum_name LIKE ? OR layer_name LIKE ?)
            """
            
            result = db_manager.execute_query(query, (drill_id, f"%{stratum_identifier}%", f"%{stratum_identifier}%"))
            
            return result[0] if result else None
            
        except Exception as e:
            logger.error(f"获取钻孔地层信息失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
            return None
    
    def find_corresponding_stratum(self, left_drill_id, right_drill_id, left_stratum_id, connection_type):
        """
        根据连接类型和匹配规则查找右侧钻孔的对应地层
        使用bottom_depth进行匹配，确保同名不同层序地层正确匹配
        
        Args:
            left_drill_id: 左侧钻孔ID
            right_drill_id: 右侧钻孔ID
            left_stratum_id: 左侧地层ID
            connection_type: 连接类型
        
        Returns:
            dict: 右侧地层信息或None
        """
        try:
            logger.info(f"开始查找对应地层: 左侧钻孔={left_drill_id}, 右侧钻孔={right_drill_id}, 左侧地层={left_stratum_id}, 连接类型={connection_type}")
            
            if not hasattr(self, 'business_manager') or not self.business_manager or not hasattr(self.business_manager, 'db_manager'):
                logger.warning("business_manager或db_manager不可用，无法查找对应地层")
                return None
                
            db_manager = self.business_manager.db_manager
            if not db_manager:
                logger.warning("db_manager为None，无法查找对应地层")
                return None
            
            # 获取左侧地层的详细信息
            left_stratum_info = self.get_stratum_info_by_drill_id(left_drill_id, left_stratum_id)
            if not left_stratum_info:
                logger.warning(f"无法获取左侧地层信息: drill_id={left_drill_id}, stratum_id={left_stratum_id}")
                return None
            
            left_stratum_name = left_stratum_info['stratum_name']
            left_layer_name = left_stratum_info['layer_name']
            left_stratum_order = left_stratum_info['stratum_order']
            left_bottom_depth = left_stratum_info.get('bottom_depth')  # 获取层底埋深
            left_composite_key = f"{left_stratum_name}-{left_layer_name}"
            
            logger.info(f"左侧地层详细信息: 名称={left_stratum_name}, 层编号={left_layer_name}, 层序={left_stratum_order}, 层底埋深={left_bottom_depth}, 复合键={left_composite_key}")
            
            # 根据连接类型采用不同的匹配策略，使用bottom_depth进行匹配
            if left_bottom_depth is not None:
                # 优先使用bottom_depth进行匹配，这是最准确的匹配方式
                logger.info("使用bottom_depth匹配策略：优先匹配相同地层名称和层底埋深")
                query = """
                SELECT stratum_name, layer_name, stratum_order, bottom_depth
                FROM drilling_strata
                WHERE drilling_point_id = ?
                AND stratum_name = ?
                AND layer_name = ?
                ORDER BY ABS(bottom_depth - ?)
                LIMIT 1
                """
                result = db_manager.execute_query(query, (right_drill_id, left_stratum_name, left_layer_name, left_bottom_depth))
                
                if result:
                    logger.info(f"成功匹配相同地层名称和层编号，按bottom_depth差异排序: {result[0]}")
                    return result[0]
            
            if connection_type in ['top_to_top', 'bottom_to_bottom']:
                # 相同层位连接：优先匹配相同地层名称
                logger.info("使用相同层位连接策略：优先匹配相同地层名称")
                query = """
                SELECT stratum_name, layer_name, stratum_order, bottom_depth
                FROM drilling_strata
                WHERE drilling_point_id = ?
                AND stratum_name = ?
                ORDER BY ABS(bottom_depth - ?)
                LIMIT 1
                """
                result = db_manager.execute_query(query, (right_drill_id, left_stratum_name, left_bottom_depth or left_stratum_order))
                
                if result:
                    logger.info(f"成功匹配相同地层名称: {result[0]}")
                    return result[0]
            
            elif connection_type in ['bottom_to_top', 'top_to_bottom']:
                # 跨层位连接：可能需要调整层序匹配规则
                logger.info("使用跨层位连接策略")
                query = """
                SELECT stratum_name, layer_name, stratum_order, bottom_depth
                FROM drilling_strata
                WHERE drilling_point_id = ?
                AND stratum_name = ?
                ORDER BY bottom_depth
                LIMIT 1
                """
                result = db_manager.execute_query(query, (right_drill_id, left_stratum_name))
                
                if result:
                    logger.info(f"成功匹配跨层位: {result[0]}")
                    return result[0]
            
            # 最后尝试：匹配相同地层名称（不限制层序）
            logger.info("所有匹配策略失败，最后尝试匹配相同地层名称")
            query = """
            SELECT stratum_name, layer_name, stratum_order, bottom_depth
            FROM drilling_strata
            WHERE drilling_point_id = ?
            AND stratum_name = ?
            ORDER BY bottom_depth
            LIMIT 1
            """
            result = db_manager.execute_query(query, (right_drill_id, left_stratum_name))
            
            if result:
                logger.info(f"最后尝试匹配成功: {result[0]}")
            else:
                logger.warning(f"未找到对应地层")
                
            return result[0] if result else None
            
        except Exception as e:
            logger.error(f"查找对应地层失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
            return None
    
    def draw_autocad_lines_from_connections(self, doc, model, connections, drill_dict, stratum_dict, scale_params, hatch_mapping):
        """
        根据保存的地层连接关系，在AutoCAD中绘制连线
        
        Args:
            doc: AutoCAD文档对象
            model: AutoCAD模型空间对象
            connections: 从数据库加载的连接数据
            drill_dict: 钻孔位置数据，格式为{drill_id: {'x': x, 'y': y, 'elevation': elevation}}
            stratum_dict: 地层数据，格式为{drill_id: {stratum_id: {'top_elev': top_elev, 'bottom_elev': bottom_elev}}}
            scale_params: 比例尺参数，包含水平和垂直比例尺
            hatch_mapping: 地层填充参数映射字典
        """
        import win32com.client
        import pythoncom
        import math
        import os
        
        logger.info("=== 开始执行draw_autocad_lines_from_connections函数 ===")
        logger.info(f"共接收到 {len(connections)} 条连接数据")
        
        logger.info(f"drill_dict: {drill_dict}")
        logger.info(f"stratum_dict 包含 {len(stratum_dict)} 个钻孔的地层数据")
        logger.info(f"scale_params: {scale_params}")
        
        # 设置图层
        if "Geotech_DiCengLianXian" in [layer.Name for layer in doc.Layers]:
            doc.ActiveLayer = doc.Layers.Item("Geotech_DiCengLianXian")
        else:
            # 如果图层不存在，创建它
            layer = doc.Layers.Add("Geotech_DiCengLianXian")
            layer.Color = 8  # 深灰色
            doc.ActiveLayer = layer
        
        # 从scale_params中获取比例尺
        h_scale = scale_params.get('h_scale', 1000)  # 水平比例尺默认1:1000
        v_scale = scale_params.get('v_scale', 200)  # 垂直比例尺默认1:200
        margin = scale_params.get('margin', 100)  # 边距默认100
        max_elevation = scale_params.get('max_elevation', 0)  # 最大高程
        
        # 预处理：为每个钻孔的地层按从上到下排序（顶层优先）
        drill_strata_order = {}
        drill_strata_order_map = {}  # 保存每个钻孔的层底深度到地层ID的映射
        drill_strata_idx_map = {}    # 保存每个钻孔的地层索引到地层ID的映射
        
        for drill_id, strata in stratum_dict.items():
            # 按top_elev降序排序（高程越高越靠上）
            sorted_strata = sorted(strata.items(), key=lambda x: x[1]['top_elev'], reverse=True)
            
            # 保存地层顺序
            drill_strata_order[drill_id] = [sid for sid, data in sorted_strata]
            
            # 构建层底深度到地层ID的映射
            order_map = {}
            idx_map = {}
            
            for idx, (sid, data) in enumerate(sorted_strata, 1):
                # 优先使用数据中实际的bottom_depth作为键
                actual_order = data.get('bottom_depth', data.get('stratum_order', idx))
                order_map[actual_order] = sid
                idx_map[idx] = sid
            
            drill_strata_order_map[drill_id] = order_map
            drill_strata_idx_map[drill_id] = idx_map
        
        logger.info(f"每个钻孔的地层顺序: {drill_strata_order}")
        logger.info(f"每个钻孔的stratum_order映射: {drill_strata_order_map}")
        logger.info(f"每个钻孔的地层索引映射: {drill_strata_idx_map}")
        
        # 预处理：获取钻孔的左右关系（根据x坐标排序）
        sorted_drills = sorted(drill_dict.items(), key=lambda x: x[1]['x'])
        drill_order = [drill_id for drill_id, pos in sorted_drills]
        logger.info(f"钻孔顺序: {drill_order}")
        
        # 初始化：记录每个钻孔每层的顶线和底线是否已连线
        connected_lines = {}
        for drill_id in drill_dict:
            connected_lines[drill_id] = {
                'top': {},  # {stratum_id: {'left': False, 'right': False}}
                'bottom': {}
            }
        
        # 首先，标记所有需要连接的线为未连接
        for drill_id, strata in stratum_dict.items():
            for stratum_id in strata:
                connected_lines[drill_id]['top'][stratum_id] = {'left': False, 'right': False}
                connected_lines[drill_id]['bottom'][stratum_id] = {'left': False, 'right': False}
        
        # 从scale_params中获取当前绘制的剖面图的project_id和profile_id
        current_project_id = scale_params.get('project_id')
        current_profile_id = scale_params.get('profile_id')
        
        # 绘制初始连线并标记已连接的线
        drawn_lines = 0
        skipped_lines = 0
        logger.info(f"开始处理 {len(connections)} 条连接数据")
        logger.info(f"current_project_id={current_project_id}, current_profile_id={current_profile_id}")
        
        # 按stratum_order对连接进行排序，确保自上而下绘制（stratum_order越小，越靠上）
        connections_sorted = sorted(connections, key=lambda x: (
            x.get('stratum_order', 1) if isinstance(x, dict) else x[5] if len(x) > 5 else 1,
            x.get('stratum_order2', 1) if isinstance(x, dict) else x[6] if len(x) > 6 else 1
        ))
        logger.info(f"连接数据按层序排序后数量: {len(connections_sorted)}")
        
        for conn in connections_sorted:
            # 处理字典类型的结果
            if isinstance(conn, dict):
                conn_project_id = conn.get('project_id')
                conn_profile_id = conn.get('profile_id')
                conn_stratum_id = conn.get('stratum_id')
                conn_stratum2_id = conn.get('stratum2_id')  # 添加stratum2_id
                conn_stratum_order = conn.get('stratum_order', 1)
                conn_stratum_order2 = conn.get('stratum_order2', 1)  # 添加stratum_order2
                conn_drill_from_id = conn.get('drill_from_id')
                drill_to_id = conn.get('drill_to_id')
                from_type = conn.get('from_type')
                to_type = conn.get('to_type')
                connection_type = conn.get('connection_type')
                is_auto = conn.get('is_auto', 0)
            else:
                # 处理元组类型的结果
                # 根据实际查询语句返回的字段顺序映射索引
                # 查询语句返回的字段顺序：id, project_id, profile_id, stratum_order, stratum_order2, stratum_id, stratum2_id, drill_from_id, drill_to_id, from_type, to_type, connection_type, is_auto, created_at, updated_at
                conn_project_id = conn[1] if len(conn) > 1 else None
                conn_profile_id = conn[2] if len(conn) > 2 else None
                conn_stratum_order = conn[3] if len(conn) > 3 else 1   # 正确：stratum_order位于索引3
                conn_stratum_order2 = conn[4] if len(conn) > 4 else 1   # 正确：stratum_order2位于索引4
                conn_stratum_id = conn[5] if len(conn) > 5 else None   # 正确：stratum_id位于索引5
                conn_stratum2_id = conn[6] if len(conn) > 6 else None  # 正确：stratum2_id位于索引6
                conn_drill_from_id = conn[7] if len(conn) > 7 else None  # 正确：drill_from_id位于索引7
                drill_to_id = conn[8] if len(conn) > 8 else None       # 正确：drill_to_id位于索引8
                from_type = conn[9] if len(conn) > 9 else None         # 正确：from_type位于索引9
                to_type = conn[10] if len(conn) > 10 else None           # 正确：to_type位于索引10
                connection_type = conn[11] if len(conn) > 11 else None  # 正确：connection_type位于索引11
                is_auto = conn[12] if len(conn) > 12 else 0           # 正确：is_auto位于索引12
            
            logger.info(f"=== 处理连线 ===")
            logger.info(f"原始连接数据: {conn}")
            logger.info(f"conn_project_id={conn_project_id}, conn_profile_id={conn_profile_id}")
            logger.info(f"conn_stratum_id={conn_stratum_id}, conn_stratum2_id={conn_stratum2_id}, conn_drill_from_id={conn_drill_from_id}, drill_to_id={drill_to_id}")
            
            # 提取连接数据的字段
            # 去除stratum_id中的空格，确保匹配准确性
            stratum_id = conn_stratum_id.strip() if isinstance(conn_stratum_id, str) else conn_stratum_id
            stratum2_id = conn_stratum2_id.strip() if isinstance(conn_stratum2_id, str) else conn_stratum2_id  # 添加stratum2_id
            stratum_order = conn_stratum_order
            stratum_order2 = conn_stratum_order2  # 添加stratum_order2
            # 去除钻孔ID中的空格
            drill_from_id = conn_drill_from_id.strip() if isinstance(conn_drill_from_id, str) else conn_drill_from_id
            drill_to_id = drill_to_id.strip() if isinstance(drill_to_id, str) else drill_to_id
            
            # 验证地层连线的匹配条件
            # 检查project_id是否匹配
            if current_project_id is not None and conn_project_id is not None and conn_project_id != current_project_id:
                logger.warning(f"跳过不同项目的连线: 连线project_id={conn_project_id}, 当前project_id={current_project_id}")
                skipped_lines += 1
                continue
            
            # 检查profile_id是否匹配
            if current_profile_id is not None and conn_profile_id is not None and conn_profile_id != current_profile_id:
                logger.warning(f"跳过不同剖面线的连线: 连线profile_id={conn_profile_id}, 当前profile_id={current_profile_id}")
                skipped_lines += 1
                continue
            
            # 检查stratum_id是否存在
            if not conn_stratum_id:
                logger.warning(f"跳过缺少stratum_id的连线: {conn}")
                skipped_lines += 1
                continue
            
            # 检查drill_from_id是否存在
            if not conn_drill_from_id:
                logger.warning(f"跳过缺少drill_from_id的连线: {conn}")
                skipped_lines += 1
                continue
            
            logger.info(f"处理连线: drill_from_id={drill_from_id}, drill_to_id={drill_to_id}, stratum_id={stratum_id}, connection_type={connection_type}")
            
            # 查找对应的钻孔和地层数据
            from_drill = drill_dict.get(drill_from_id)
            if not from_drill:
                # 尝试使用字符串类型的钻孔ID查找
                from_drill = drill_dict.get(str(drill_from_id))
                if not from_drill:
                    logger.warning(f"未找到钻孔数据: drill_from_id={drill_from_id}")
                    skipped_lines += 1
                    continue
            
            # 调试日志：打印当前查找的钻孔ID和地层ID
            logger.info(f"查找地层数据：drill_from_id={drill_from_id} (类型: {type(drill_from_id)}), stratum_id={stratum_id} (类型: {type(stratum_id)})")
            logger.info(f"stratum_dict的键：{list(stratum_dict.keys())}")
            
            # 多种方式查找地层数据
            from_stratum = None
            
            # 使用新的地层匹配方法获取左侧地层信息，确保与数据库一致
            logger.info(f"使用新的地层匹配方法获取左侧地层信息")
            left_stratum_info = self.get_stratum_info_by_drill_id(drill_from_id, stratum_id)
            if left_stratum_info:
                # 构建标准的地层标识
                stratum_id = f"{left_stratum_info['stratum_name']}-{left_stratum_info['layer_name']}"
                # 优先使用bottom_depth作为stratum_order
                stratum_order = left_stratum_info.get('bottom_depth', left_stratum_info['stratum_order'])
                logger.info(f"左侧钻孔地层信息: {stratum_id}, 层底埋深: {stratum_order}")
            else:
                # 如果无法获取左侧地层信息，跳过此连线
                logger.warning(f"未找到左侧钻孔{drill_from_id}中对应地层{stratum_id}，跳过此连线")
                skipped_lines += 1
                continue
            
            # 查找右侧对应地层（如果有右侧钻孔），确保与数据库一致
            if drill_to_id:
                logger.info(f"开始查找右侧对应地层: 左侧钻孔={drill_from_id}, 右侧钻孔={drill_to_id}, 左侧地层={stratum_id}, 连接类型={connection_type}")
                right_stratum_info = self.find_corresponding_stratum(
                    drill_from_id, drill_to_id, stratum_id, connection_type
                )
                if right_stratum_info:
                    stratum2_id = f"{right_stratum_info['stratum_name']}-{right_stratum_info['layer_name']}"
                    # 优先使用bottom_depth作为stratum_order2
                    stratum_order2 = right_stratum_info.get('bottom_depth', right_stratum_info['stratum_order'])
                    logger.info(f"右侧钻孔地层信息: {stratum2_id}, 层底埋深: {stratum_order2}")
                else:
                    # 无法找到右侧对应地层，尝试直接使用左侧地层信息作为备选
                    query = """
                    SELECT stratum_name, layer_name, stratum_order, bottom_depth
                    FROM drilling_strata
                    WHERE drilling_point_id = ?
                    AND stratum_name = ?
                    AND layer_name = ?
                    ORDER BY bottom_depth
                    LIMIT 1
                    """
                    
                    # 解析左侧地层的stratum_name和layer_name
                    left_parts = stratum_id.split('-')
                    if len(left_parts) >= 2:
                        left_sname = left_parts[0]
                        left_lname = left_parts[1]
                        
                        direct_match_result = self.business_manager.db_manager.execute_query(
                            query, (drill_to_id, left_sname, left_lname)
                        )
                        
                        if direct_match_result:
                            # 找到相同名称和层编号的地层，直接使用
                            stratum2_id = f"{direct_match_result[0]['stratum_name']}-{direct_match_result[0]['layer_name']}"
                            stratum_order2 = direct_match_result[0].get('bottom_depth', direct_match_result[0]['stratum_order'])
                            logger.info(f"使用右侧钻孔中相同名称和层编号的地层: {stratum2_id}, 层底埋深: {stratum_order2}")
                        else:
                            # 无法找到任何匹配的右侧地层，跳过此连线
                            logger.warning(f"未找到右侧钻孔{drill_to_id}中对应地层，跳过此连线")
                            skipped_lines += 1
                            continue
                    else:
                        # 左侧地层ID格式不正确，无法解析，跳过此连线
                        logger.warning(f"左侧地层ID格式不正确: {stratum_id}，跳过此连线")
                        skipped_lines += 1
                        continue
            
            # 尝试获取钻孔数据的所有可能键
            possible_drill_keys = []
            if isinstance(drill_from_id, (str, int)):
                possible_drill_keys.append(drill_from_id)
                if isinstance(drill_from_id, str):
                    try:
                        possible_drill_keys.append(int(drill_from_id))
                    except ValueError:
                        pass
                else:
                    possible_drill_keys.append(str(drill_from_id))
            
            # 遍历所有可能的钻孔键
            for drill_key in possible_drill_keys:
                if drill_key in stratum_dict:
                    drill_strata = stratum_dict[drill_key]
                    
                    # 方法1：直接匹配stratum_id和层底深度
                    # 检查stratum_id是否直接作为键存在
                    if stratum_id in drill_strata:
                        # 获取地层数据
                        candidate_stratum = drill_strata[stratum_id]
                        # 检查层底深度是否匹配，允许一定的容错
                        # 计算层底深度：top_elev - bottom_elev
                        # 注意：top_elev是地面高程，bottom_elev是层底高程，所以层底深度是地面高程减去层底高程
                        candidate_bottom_depth = candidate_stratum.get('bottom_depth', 
                                        candidate_stratum.get('stratum_order', 
                                        candidate_stratum.get('top_elev', 0) - candidate_stratum.get('bottom_elev', 0)))
                        if abs(candidate_bottom_depth - stratum_order) < 0.1:  # 允许0.1的误差
                            from_stratum = candidate_stratum
                            logger.info(f"方法1直接匹配 - 找到地层数据: {from_stratum}")
                            break
                        else:
                            logger.info(f"方法1直接匹配 - 层底深度不匹配，期望: {stratum_order}, 实际: {candidate_bottom_depth}")
                    
                    # 方法2：使用包含层底深度的composite_key查找
                    # 尝试使用包含层底深度的composite_key查找
                    composite_key = f"{stratum_id}-{stratum_order}"
                    if composite_key in drill_strata:
                        from_stratum = drill_strata[composite_key]
                        logger.info(f"方法2composite_key匹配 - 找到地层数据: {from_stratum}")
                        break
                    
                    # 方法3：遍历所有地层，查找匹配项
                    found_match = False
                    for stratum_key, stratum in drill_strata.items():
                        # 检查键名是否包含目标地层名称
                        if isinstance(stratum_key, str) and stratum_id in stratum_key:
                            # 检查层底深度是否匹配，允许一定的容错
                            # 计算层底深度：top_elev - bottom_elev
                            candidate_bottom_depth = stratum.get('bottom_depth', 
                                            stratum.get('stratum_order', 
                                            stratum.get('top_elev', 0) - stratum.get('bottom_elev', 0)))
                            if abs(candidate_bottom_depth - stratum_order) < 0.1:  # 允许0.1的误差
                                from_stratum = stratum
                                logger.info(f"方法3键名包含匹配 - 找到地层数据: {from_stratum}")
                                found_match = True
                                break
                        # 检查地层数据中的layer_name或stratum_name是否匹配
                        if isinstance(stratum, dict):
                            layer_name = stratum.get('layer_name')
                            stratum_name = stratum.get('stratum_name')
                            full_name = f"{stratum_name}-{layer_name}" if stratum_name and layer_name else ""
                            
                            logger.info(f"比较地层信息：层名称={layer_name}, 地层名称={stratum_name}, 全名={full_name}")
                            
                            # 检查多种匹配方式
                            is_match = (layer_name == stratum_id or \
                                       stratum_name == stratum_id or \
                                       full_name == stratum_id or
                                       stratum_id in (layer_name or "") or \
                                       stratum_id in (stratum_name or "") or
                                       stratum_id in (full_name or ""))
                            
                            if is_match:
                                # 检查层底深度是否匹配，允许一定的容错
                                # 计算层底深度：top_elev - bottom_elev
                                candidate_bottom_depth = stratum.get('bottom_depth', 
                                                stratum.get('stratum_order', 
                                                stratum.get('top_elev', 0) - stratum.get('bottom_elev', 0)))
                                if abs(candidate_bottom_depth - stratum_order) < 0.1:  # 允许0.1的误差
                                    from_stratum = stratum
                                    logger.info(f"方法3地层属性匹配 - 找到地层数据: {from_stratum}")
                                    found_match = True
                                    break
                                else:
                                    logger.info(f"方法3地层属性匹配 - 层底深度不匹配，期望: {stratum_order}, 实际: {candidate_bottom_depth}")
                    
                    if found_match:
                        break
                    
                    # 方法4：备用方案 - 使用地层的实际顺序（根据top_elev排序的索引）
                    logger.info(f"尝试方法4 - 使用地层的实际顺序作为备用")
                    if drill_key in drill_strata_order_map:
                        # 使用层底深度匹配，允许一定的容错
                        for candidate_order, target_sid in drill_strata_order_map[drill_key].items():
                            if abs(candidate_order - stratum_order) < 0.1:  # 允许0.1的误差
                                if target_sid in drill_strata:
                                    from_stratum = drill_strata[target_sid]
                                    logger.info(f"方法4stratum_order_map - 找到地层数据: {from_stratum}")
                                    break
                        if from_stratum:
                            break
                    
                    # 方法5：备用方案 - 使用地层索引
                    # 跳过，因为层底深度和索引没有直接关系
                    
                    # 方法6：备用方案 - 遍历所有地层，找到stratum_id匹配的任意地层（最后的备用）
                    for stratum_key, stratum in drill_strata.items():
                        if isinstance(stratum, dict):
                            layer_name = stratum.get('layer_name')
                            stratum_name = stratum.get('stratum_name')
                            full_name = f"{stratum_name}-{layer_name}" if stratum_name and layer_name else ""
                            
                            is_match = (layer_name == stratum_id or \
                                       stratum_name == stratum_id or \
                                       full_name == stratum_id or
                                       stratum_id in (layer_name or "") or \
                                       stratum_id in (stratum_name or "") or
                                       stratum_id in (full_name or ""))
                            
                            if is_match:
                                # 检查层底深度是否匹配，允许一定的容错
                                candidate_bottom_depth = stratum.get('bottom_depth', stratum.get('stratum_order', 1))
                                if abs(candidate_bottom_depth - stratum_order) < 0.1:  # 允许0.1的误差
                                    from_stratum = stratum
                                    logger.info(f"方法6最后的备用 - 找到地层数据: {from_stratum}")
                                    break
                    
                    if from_stratum:
                        break
                else:
                    logger.warning(f"未找到钻孔数据: drill_to_id={drill_to_id}")
            
            # 检查from_stratum是否找到
            if not from_stratum:
                logger.warning(f"所有方法都未找到地层数据: drill_from_id={drill_from_id}, stratum_id={stratum_id}, stratum_order={stratum_order}")
                skipped_lines += 1
                continue
            
            # 查找目标钻孔数据
            to_drill = None
            if drill_to_id is not None:
                to_drill = drill_dict.get(drill_to_id)
                if not to_drill:
                    # 尝试使用字符串类型的钻孔ID查找
                    to_drill = drill_dict.get(str(drill_to_id))
            
            # 查找目标地层数据
            to_stratum = None
            if drill_to_id is not None:
                # 多种方式查找地层数据
                # 尝试获取钻孔数据的所有可能键
                possible_drill_keys = []
                if isinstance(drill_to_id, (str, int)):
                    possible_drill_keys.append(drill_to_id)
                    if isinstance(drill_to_id, str):
                        try:
                            possible_drill_keys.append(int(drill_to_id))
                        except ValueError:
                            pass
                    else:
                        possible_drill_keys.append(str(drill_to_id))
                
                # 遍历所有可能的钻孔键
                for drill_key in possible_drill_keys:
                    if drill_key in stratum_dict:
                        drill_strata = stratum_dict[drill_key]
                        
                        # 检查stratum_id是否直接作为键存在
                        if stratum_id in drill_strata:
                            # 获取地层数据
                            candidate_stratum = drill_strata[stratum_id]
                            # 检查stratum_order2是否匹配（使用stratum_order2匹配右侧孔的层序）
                            if candidate_stratum.get('stratum_order', 1) == stratum_order2:
                                to_stratum = candidate_stratum
                                logger.info(f"直接找到目标地层数据: {to_stratum}")
                                break
                        
                        # 尝试使用包含stratum_order2的composite_key查找
                        composite_key = f"{stratum_id}-{stratum_order2}"
                        if composite_key in drill_strata:
                            to_stratum = drill_strata[composite_key]
                            logger.info(f"通过composite_key找到目标地层数据: {to_stratum}")
                            break
                        
                        # 遍历所有地层，查找匹配项
                        for stratum_key, stratum in drill_strata.items():
                            # 检查键名是否包含目标地层名称
                            if isinstance(stratum_key, str) and stratum_id in stratum_key:
                                # 检查stratum_order2是否匹配
                                if stratum.get('stratum_order', 1) == stratum_order2:
                                    to_stratum = stratum
                                    logger.info(f"通过目标键名包含匹配找到地层数据: {to_stratum}")
                                    break
                            # 检查地层数据中的layer_name或stratum_name是否匹配
                            if isinstance(stratum, dict):
                                layer_name = stratum.get('layer_name')
                                stratum_name = stratum.get('stratum_name')
                                full_name = f"{stratum_name}-{layer_name}" if stratum_name and layer_name else ""
                                
                                logger.info(f"比较目标地层信息：层名称={layer_name}, 地层名称={stratum_name}, 全名={full_name}")
                                
                                # 检查多种匹配方式
                                if (layer_name == stratum_id or \
                                    stratum_name == stratum_id or \
                                    full_name == stratum_id or
                                    stratum_id in (layer_name or "") or \
                                    stratum_id in (stratum_name or "") or
                                    stratum_id in (full_name or "")):
                                    # 检查stratum_order2是否匹配
                                    if stratum.get('stratum_order', 1) == stratum_order2:
                                        to_stratum = stratum
                                        logger.info(f"通过目标地层属性匹配找到地层数据: {to_stratum}")
                                        break
                    if to_stratum:
                        break
                else:
                    logger.warning(f"未找到钻孔数据: drill_to_id={drill_to_id}")
            
            # 查找目标地层数据
            to_stratum = None
            if drill_to_id is not None:
                # 多种方式查找地层数据
                # 尝试获取钻孔数据的所有可能键
                possible_drill_keys = []
                if isinstance(drill_to_id, (str, int)):
                    possible_drill_keys.append(drill_to_id)
                    if isinstance(drill_to_id, str):
                        try:
                            possible_drill_keys.append(int(drill_to_id))
                        except ValueError:
                            pass
                    else:
                        possible_drill_keys.append(str(drill_to_id))
                
                # 遍历所有可能的钻孔键
                for drill_key in possible_drill_keys:
                    if drill_key in stratum_dict:
                        drill_strata = stratum_dict[drill_key]
                        
                            # 方法1：直接匹配stratum_id/stratum2_id和层底深度
                        # 检查stratum2_id是否直接作为键存在
                        if stratum2_id in drill_strata:
                            # 优先使用stratum2_id查找
                            candidate_stratum = drill_strata[stratum2_id]
                            # 检查层底深度是否匹配，允许一定的容错
                            # 计算层底深度：top_elev - bottom_elev
                            candidate_bottom_depth = candidate_stratum.get('bottom_depth', 
                                            candidate_stratum.get('stratum_order', 
                                            candidate_stratum.get('top_elev', 0) - candidate_stratum.get('bottom_elev', 0)))
                            if abs(candidate_bottom_depth - stratum_order2) < 0.1:  # 允许0.1的误差
                                to_stratum = candidate_stratum
                                logger.info(f"目标地层方法1直接匹配 - 使用stratum2_id找到地层数据: {to_stratum}")
                                break
                            else:
                                logger.info(f"目标地层方法1直接匹配 - 使用stratum2_id但层底深度不匹配，期望: {stratum_order2}, 实际: {candidate_bottom_depth}")
                        elif stratum_id in drill_strata:
                            # 使用stratum_id作为备选
                            candidate_stratum = drill_strata[stratum_id]
                            # 检查层底深度是否匹配，允许一定的容错
                            # 计算层底深度：top_elev - bottom_elev
                            candidate_bottom_depth = candidate_stratum.get('bottom_depth', 
                                            candidate_stratum.get('stratum_order', 
                                            candidate_stratum.get('top_elev', 0) - candidate_stratum.get('bottom_elev', 0)))
                            if abs(candidate_bottom_depth - stratum_order2) < 0.1:  # 允许0.1的误差
                                to_stratum = candidate_stratum
                                logger.info(f"目标地层方法1直接匹配 - 使用stratum_id找到地层数据: {to_stratum}")
                                break
                            else:
                                logger.info(f"目标地层方法1直接匹配 - 使用stratum_id但层底深度不匹配，期望: {stratum_order2}, 实际: {candidate_bottom_depth}")
                        
                        # 方法2：使用包含层底深度的composite_key查找
                        # 尝试使用包含层底深度的composite_key查找，优先使用stratum2_id
                        if stratum2_id:
                            composite_key = f"{stratum2_id}-{stratum_order2}"
                            if composite_key in drill_strata:
                                to_stratum = drill_strata[composite_key]
                                logger.info(f"目标地层方法2composite_key匹配 - 使用stratum2_id找到地层数据: {to_stratum}")
                                break
                        
                        # 如果stratum2_id的composite_key不存在，尝试使用stratum_id
                        composite_key = f"{stratum_id}-{stratum_order2}"
                        if composite_key in drill_strata:
                            to_stratum = drill_strata[composite_key]
                            logger.info(f"目标地层方法2composite_key匹配 - 使用stratum_id找到地层数据: {to_stratum}")
                            break
                        
                        # 方法3：遍历所有地层，查找匹配项
                        found_match = False
                        for stratum_key, stratum in drill_strata.items():
                            # 检查键名是否包含目标地层名称，优先使用stratum2_id
                            if isinstance(stratum_key, str):
                                if stratum2_id and stratum2_id in stratum_key:
                                    # 检查层底深度是否匹配，允许一定的容错
                                    # 计算层底深度：top_elev - bottom_elev
                                    candidate_bottom_depth = stratum.get('bottom_depth', 
                                                    stratum.get('stratum_order', 
                                                    stratum.get('top_elev', 0) - stratum.get('bottom_elev', 0)))
                                    if abs(candidate_bottom_depth - stratum_order2) < 0.1:  # 允许0.1的误差
                                        to_stratum = stratum
                                        logger.info(f"目标地层方法3键名包含匹配 - 使用stratum2_id找到地层数据: {to_stratum}")
                                        found_match = True
                                        break
                                elif stratum_id in stratum_key:
                                    # 检查层底深度是否匹配，允许一定的容错
                                    # 计算层底深度：top_elev - bottom_elev
                                    candidate_bottom_depth = stratum.get('bottom_depth', 
                                                    stratum.get('stratum_order', 
                                                    stratum.get('top_elev', 0) - stratum.get('bottom_elev', 0)))
                                    if abs(candidate_bottom_depth - stratum_order2) < 0.1:  # 允许0.1的误差
                                        to_stratum = stratum
                                        logger.info(f"目标地层方法3键名包含匹配 - 使用stratum_id找到地层数据: {to_stratum}")
                                        found_match = True
                                        break
                            # 检查地层数据中的layer_name或stratum_name是否匹配
                            if isinstance(stratum, dict):
                                layer_name = stratum.get('layer_name')
                                stratum_name = stratum.get('stratum_name')
                                full_name = f"{stratum_name}-{layer_name}" if stratum_name and layer_name else ""
                                
                                logger.info(f"比较目标地层信息：层名称={layer_name}, 地层名称={stratum_name}, 全名={full_name}")
                                
                                # 检查多种匹配方式，优先使用stratum2_id
                                is_match = False
                                if stratum2_id:
                                    is_match = (layer_name == stratum2_id or \
                                               stratum_name == stratum2_id or \
                                               full_name == stratum2_id or
                                               stratum2_id in (layer_name or "") or \
                                               stratum2_id in (stratum_name or "") or
                                               stratum2_id in (full_name or ""))
                                
                                # 如果stratum2_id匹配失败，再尝试使用stratum_id
                                if not is_match:
                                    is_match = (layer_name == stratum_id or \
                                               stratum_name == stratum_id or \
                                               full_name == stratum_id or
                                               stratum_id in (layer_name or "") or \
                                               stratum_id in (stratum_name or "") or
                                               stratum_id in (full_name or ""))
                                
                                if is_match:
                                    # 检查层底深度是否匹配，允许一定的容错
                                    # 计算层底深度：top_elev - bottom_elev
                                    candidate_bottom_depth = stratum.get('bottom_depth', 
                                                    stratum.get('stratum_order', 
                                                    stratum.get('top_elev', 0) - stratum.get('bottom_elev', 0)))
                                    if abs(candidate_bottom_depth - stratum_order2) < 0.1:  # 允许0.1的误差
                                        to_stratum = stratum
                                        logger.info(f"目标地层方法3地层属性匹配 - 找到地层数据: {to_stratum}")
                                        found_match = True
                                        break
                                    else:
                                        logger.info(f"目标地层方法3地层属性匹配 - 层底深度不匹配，期望: {stratum_order2}, 实际: {candidate_bottom_depth}")
                        
                        if found_match:
                            break
                        
                        # 方法4：备用方案 - 使用地层的实际顺序（根据top_elev排序的索引）
                        logger.info(f"目标地层尝试方法4 - 使用地层的实际顺序作为备用")
                        if drill_key in drill_strata_order_map:
                            # 使用层底深度匹配，允许一定的容错
                            for candidate_order, target_sid in drill_strata_order_map[drill_key].items():
                                if abs(candidate_order - stratum_order2) < 0.1:  # 允许0.1的误差
                                    if target_sid in drill_strata:
                                        to_stratum = drill_strata[target_sid]
                                        logger.info(f"目标地层方法4stratum_order_map - 找到地层数据: {to_stratum}")
                                        break
                            if to_stratum:
                                break
                        
                        # 方法5：备用方案 - 使用地层索引
                        # 跳过，因为层底深度和索引没有直接关系
                        
                        # 方法6：备用方案 - 遍历所有地层，找到stratum_id匹配的任意地层（最后的备用）
                        for stratum_key, stratum in drill_strata.items():
                            if isinstance(stratum, dict):
                                layer_name = stratum.get('layer_name')
                                stratum_name = stratum.get('stratum_name')
                                full_name = f"{stratum_name}-{layer_name}" if stratum_name and layer_name else ""
                                
                                # 检查多种匹配方式，优先使用stratum2_id
                                is_match = False
                                if stratum2_id:
                                    is_match = (layer_name == stratum2_id or \
                                               stratum_name == stratum2_id or \
                                               full_name == stratum2_id or
                                               stratum2_id in (layer_name or "") or \
                                               stratum2_id in (stratum_name or "") or
                                               stratum2_id in (full_name or ""))
                                
                                # 如果stratum2_id匹配失败，再尝试使用stratum_id
                                if not is_match:
                                    is_match = (layer_name == stratum_id or \
                                               stratum_name == stratum_id or \
                                               full_name == stratum_id or
                                               stratum_id in (layer_name or "") or \
                                               stratum_id in (stratum_name or "") or
                                               stratum_id in (full_name or ""))
                                
                                if is_match:
                                    # 检查层底深度是否匹配，允许一定的容错
                                    # 计算层底深度：top_elev - bottom_elev
                                    candidate_bottom_depth = stratum.get('bottom_depth', 
                                                    stratum.get('stratum_order', 
                                                    stratum.get('top_elev', 0) - stratum.get('bottom_elev', 0)))
                                    if abs(candidate_bottom_depth - stratum_order2) < 0.1:  # 允许0.1的误差
                                        to_stratum = stratum
                                        logger.info(f"目标地层方法6最后的备用 - 找到地层数据: {to_stratum}")
                                        break
                    if to_stratum:
                        break
                else:
                    logger.warning(f"未找到钻孔数据: drill_to_id={drill_to_id}")
            
            # 确保只有当所有字段匹配时才绘制连线
            if drill_to_id is not None and to_stratum and to_drill:
                # 检查目标地层的字段是否匹配
                # 添加更宽松的匹配逻辑，允许某些字段缺失
                from_project_id = from_stratum.get('project_id')
                to_project_id = to_stratum.get('project_id')
                from_profile_id = from_stratum.get('profile_id')
                to_profile_id = to_stratum.get('profile_id')
                from_strat_id = from_stratum.get('stratum_id')
                to_strat_id = to_stratum.get('stratum_id')
                
                logger.info(f"字段匹配检查：源地层={from_stratum}, 目标地层={to_stratum}")
                logger.info(f"源project_id={from_project_id}, 目标project_id={to_project_id}")
                logger.info(f"源profile_id={from_profile_id}, 目标profile_id={to_profile_id}")
                logger.info(f"源stratum_id={from_strat_id}, 目标stratum_id={to_strat_id}")
                
                # 更宽松的匹配逻辑：只有当所有非None字段都匹配时才跳过
                should_skip = False
                if from_project_id is not None and to_project_id is not None and from_project_id != to_project_id:
                    should_skip = True
                    logger.warning(f"project_id不匹配：源={from_project_id}, 目标={to_project_id}")
                elif from_profile_id is not None and to_profile_id is not None and from_profile_id != to_profile_id:
                    should_skip = True
                    logger.warning(f"profile_id不匹配：源={from_profile_id}, 目标={to_profile_id}")
                elif from_strat_id is not None and to_strat_id is not None and from_strat_id != to_strat_id:
                    should_skip = True
                    logger.warning(f"stratum_id不匹配：源={from_strat_id}, 目标={to_strat_id}")
                
                if should_skip:
                    logger.warning(f"跳过字段不匹配的连线: 源地层={from_stratum}, 目标地层={to_stratum}")
                    skipped_lines += 1
                    continue
            
            # 计算AutoCAD坐标
            from_x = from_drill['x']
            
            # 获取最小高程，如果没有则使用默认值
            min_elevation = scale_params.get('min_elevation', 0.0)
            
            # 修改y坐标计算逻辑，确保与draw_profile_directly中的计算方式一致
            # 高程越高位置越靠上
            from_top_y = margin + (from_stratum['top_elev'] - min_elevation) * v_scale
            from_bottom_y = margin + (from_stratum['bottom_elev'] - min_elevation) * v_scale
            
            # 根据连接类型绘制连线
            logger.info(f"准备绘制连线：connection_type={connection_type}, to_stratum={to_stratum}, to_drill={to_drill}")
            
            # 处理尖灭地层的特殊连线逻辑
            # 1. 处理正常连接（非尖灭情况）
            if connection_type in ['top_to_top'] and to_stratum and to_drill:
                # 连接第一个地层柱的层顶和第二个地层柱的层顶
                to_x = to_drill['x']
                to_top_y = margin + (to_stratum['top_elev'] - min_elevation) * v_scale
                
                # 绘制连线：from_top -> to_top
                start_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [from_x, from_top_y, 0.0])
                end_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [to_x, to_top_y, 0.0])
                line = model.AddLine(start_point, end_point)
                logger.info(f"绘制top_to_top连线: from_x={from_x}, from_top_y={from_top_y}, to_x={to_x}, to_top_y={to_top_y}")
                drawn_lines += 1  # 绘制了一条线
            
            elif connection_type in ['bottom_to_bottom'] and to_stratum and to_drill:
                # 连接第一个地层柱的层底和第二个地层柱的层底
                to_x = to_drill['x']
                to_bottom_y = margin + (to_stratum['bottom_elev'] - min_elevation) * v_scale
                
                # 绘制连线：from_bottom -> to_bottom
                start_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [from_x, from_bottom_y, 0.0])
                end_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [to_x, to_bottom_y, 0.0])
                line = model.AddLine(start_point, end_point)
                logger.info(f"绘制bottom_to_bottom连线: from_x={from_x}, from_bottom_y={from_bottom_y}, to_x={to_x}, to_bottom_y={to_bottom_y}")
                drawn_lines += 1  # 绘制了一条线
            
            # 2. 处理尖灭情况（bottom_to_top和top_to_bottom）
            # 根据用户要求：上一层的层底线和下一层的层顶线不连，跳过绘制
            elif connection_type in ['bottom_to_top', 'top_to_bottom'] and to_stratum and to_drill:
                logger.info(f"检测到{connection_type}连接，根据尖灭地层处理要求，跳过绘制")
                skipped_lines += 1  # 跳过了一条线
                # 跳过绘制这种类型的连线，因为上一层的层底线和下一层的层顶线不应该连接
            
            elif connection_type in ['left_taper']:
                # 左尖灭 - 从钻孔左侧向左边延伸
                # 根据用户要求：层顶线连接尖灭地层的顶层线，层底线只连尖灭地层的下层层底线
                left_x = from_x - 50  # 尖灭点向左偏移50
                middle_y = (from_top_y + from_bottom_y) / 2
                
                # 绘制左尖灭线：顶部到尖灭点
                start_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [from_x, from_top_y, 0.0])
                end_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [left_x, middle_y, 0.0])
                line1 = model.AddLine(start_point, end_point)
                logger.info(f"绘制左尖灭线1: from_x={from_x}, from_top_y={from_top_y}, left_x={left_x}, middle_y={middle_y}")
                
                # 绘制左尖灭线：尖灭点到底部
                start_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [left_x, middle_y, 0.0])
                end_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [from_x, from_bottom_y, 0.0])
                line2 = model.AddLine(start_point, end_point)
                logger.info(f"绘制左尖灭线2: left_x={left_x}, middle_y={middle_y}, from_x={from_x}, from_bottom_y={from_bottom_y}")
                drawn_lines += 2  # 绘制了两条线
            
            elif connection_type in ['right_taper']:
                # 右尖灭 - 从钻孔右侧向右边延伸
                # 根据用户要求：层顶线连接尖灭地层的顶层线，层底线只连尖灭地层的下层层底线
                right_x = from_x + 50  # 尖灭点向右偏移50
                middle_y = (from_top_y + from_bottom_y) / 2
                
                # 绘制右尖灭线：顶部到尖灭点
                start_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [from_x, from_top_y, 0.0])
                end_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [right_x, middle_y, 0.0])
                line1 = model.AddLine(start_point, end_point)
                logger.info(f"绘制右尖灭线1: from_x={from_x}, from_top_y={from_top_y}, right_x={right_x}, middle_y={middle_y}")
                
                # 绘制右尖灭线：尖灭点到底部
                start_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [right_x, middle_y, 0.0])
                end_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [from_x, from_bottom_y, 0.0])
                line2 = model.AddLine(start_point, end_point)
                logger.info(f"绘制右尖灭线2: right_x={right_x}, middle_y={middle_y}, from_x={from_x}, from_bottom_y={from_bottom_y}")
                drawn_lines += 2  # 绘制了两条线
            
            # 处理from_type和to_type的连线
            elif from_type and to_type and to_stratum and to_drill:
                # 根据from_type和to_type确定连线位置
                if from_type == 'top':
                    start_x = from_x
                    start_y = from_top_y
                elif from_type == 'bottom':
                    start_x = from_x
                    start_y = from_bottom_y
                else:
                    start_x = from_x
                    start_y = from_top_y
                
                if to_type == 'top':
                    end_x = to_drill['x']
                    end_y = margin + (to_stratum['top_elev'] - min_elevation) * v_scale
                elif to_type == 'bottom':
                    end_x = to_drill['x']
                    end_y = margin + (to_stratum['bottom_elev'] - min_elevation) * v_scale
                else:
                    end_x = to_drill['x']
                    end_y = margin + (to_stratum['top_elev'] - min_elevation) * v_scale
                
                # 绘制连线
                start_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [start_x, start_y, 0.0])
                end_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [end_x, end_y, 0.0])
                line = model.AddLine(start_point, end_point)
                logger.info(f"根据from_type和to_type绘制连线: from_type={from_type}, to_type={to_type}, start_x={start_x}, start_y={start_y}, end_x={end_x}, end_y={end_y}")
            
            # 根据用户要求：绘制完层顶线和层底线后立即进行填充
            # 1. 获取填充方式
            fill_mode = 0  # 默认满填充
            try:
                # 从ProfileMapModule实例获取填充方式设置
                if hasattr(self, 'fill_button_group'):
                    fill_mode = self.fill_button_group.checkedId()
            except Exception as e:
                logger.warning(f"获取填充方式失败，使用默认满填充: {str(e)}")
                fill_mode = 0
            
            # 2. 在两种填充模式下都按地层连线进行填充
            if fill_mode in [0, 1]:
                # 3. 为当前地层绘制填充
                if drill_to_id is not None and to_stratum and to_drill:
                    # 计算填充边界点
                    if fill_mode == 0:
                        # 满填充模式：使用完整的地层边界
                        boundary_points = [
                            (from_x, from_top_y),
                            (to_drill['x'], margin + (to_stratum['top_elev'] - min_elevation) * v_scale),
                            (to_drill['x'], margin + (to_stratum['bottom_elev'] - min_elevation) * v_scale),
                            (from_x, from_bottom_y),
                            (from_x, from_top_y)  # 闭合
                        ]
                    else:  # fill_mode == 1：钻孔两侧填充
                        # 钻孔两侧各50个单位宽度用所在层PAT文件填充
                        drill_spacing = abs(to_drill['x'] - from_x)
                        # 左侧钻孔右侧50单位宽度
                        left_fill_right_x = from_x + 50
                        # 右侧钻孔左侧50单位宽度
                        right_fill_left_x = to_drill['x'] - 50
                        
                        # 确保填充区域在两个钻孔之间
                        if left_fill_right_x < right_fill_left_x:
                            # 中间区域使用所在层PAT文件填充
                            boundary_points = [
                                (left_fill_right_x, from_top_y),
                                (right_fill_left_x, margin + (to_stratum['top_elev'] - min_elevation) * v_scale),
                                (right_fill_left_x, margin + (to_stratum['bottom_elev'] - min_elevation) * v_scale),
                                (left_fill_right_x, from_bottom_y),
                                (left_fill_right_x, from_top_y)  # 闭合
                            ]
                        else:
                            # 两个钻孔之间距离小于100单位，直接填充中间区域
                            mid_x = (from_x + to_drill['x']) / 2
                            boundary_points = [
                                (from_x, from_top_y),
                                (to_drill['x'], margin + (to_stratum['top_elev'] - min_elevation) * v_scale),
                                (to_drill['x'], margin + (to_stratum['bottom_elev'] - min_elevation) * v_scale),
                                (from_x, from_bottom_y),
                                (from_x, from_top_y)  # 闭合
                            ]
                    
                    # 4. 尝试获取填充参数
                    hatch_params = None
                    try:
                        # 从hatch_mapping中获取填充参数
                        if stratum_id in hatch_mapping:
                            hatch_params = hatch_mapping[stratum_id]
                        elif from_stratum.get('layer_name') in hatch_mapping:
                            hatch_params = hatch_mapping[from_stratum.get('layer_name')]
                        elif from_stratum.get('stratum_name') in hatch_mapping:
                            hatch_params = hatch_mapping[from_stratum.get('stratum_name')]
                        else:
                            # 使用默认填充参数
                            hatch_params = {
                                "pattern_file": "",
                                "scale": 1.0,
                                "angle": 0.0
                            }
                        
                        # 5. 验证填充边界
                        def validate_single_connection(stratum_id, drill_from_id, drill_to_id, stratum_data):
                            """
                            验证单个地层连线是否符合要求：
                            1. 连线连接了两个钻孔
                            2. 两个钻孔中的地层为同一地层
                            
                            Args:
                                stratum_id: 地层ID
                                drill_from_id: 起始钻孔ID
                                drill_to_id: 目标钻孔ID
                                stratum_data: 所有钻孔的地层数据
                                
                            Returns:
                                bool: 验证是否通过
                            """
                            # 检查是否连接了两个钻孔
                            if drill_from_id is None or drill_to_id is None:
                                logger.warning(f"   验证失败：地层 {stratum_id} 的连线没有连接两个钻孔")
                                return False
                            
                            # 检查两个钻孔是否都有地层数据
                            if drill_from_id not in stratum_data or drill_to_id not in stratum_data:
                                logger.warning(f"   验证失败：地层 {stratum_id} 的连线涉及的钻孔没有地层数据")
                                return False
                            
                            from_stratum = stratum_data[drill_from_id]
                            to_stratum = stratum_data[drill_to_id]
                            
                            # 检查两个地层是否属于同一地层
                            if from_stratum.get('stratum_name') != to_stratum.get('stratum_name'):
                                logger.warning(f"   验证失败：地层 {stratum_id} 的连线连接的地层名称不一致")
                                return False
                            
                            if from_stratum.get('layer_name') != to_stratum.get('layer_name'):
                                logger.warning(f"   验证失败：地层 {stratum_id} 的连线连接的层编号不一致")
                                return False
                            
                            logger.info(f"   验证通过：地层 {stratum_id} 的连线连接了同一地层")
                            return True
                        
                        # 执行验证
                        if validate_single_connection(stratum_id, drill_from_id, drill_to_id, stratum_dict):
                            # 调用填充函数
                            logger.info(f"绘制完连线后立即填充地层 {stratum_id}")
                            success = self.apply_hatch_to_stratum(doc, model, stratum_id, boundary_points, hatch_params)
                            if success:
                                logger.info(f"成功为地层 {stratum_id} 应用填充")
                            else:
                                logger.warning(f"为地层 {stratum_id} 应用填充失败")
                        else:
                            logger.warning(f"跳过填充：地层 {stratum_id} 的连线未通过验证")
                    except Exception as e:
                        logger.error(f"填充地层 {stratum_id} 失败: {str(e)}")
                        import traceback
                        logger.error(f"填充错误堆栈：{traceback.format_exc()}")
            
            # 6. 处理尖灭情况的填充
            if connection_type in ['left_taper', 'right_taper']:
                if fill_mode in [0, 1]:
                    # 计算尖灭填充边界点
                    if connection_type == 'left_taper':
                        left_x = from_x - 50
                        # 将尖灭边界从三角形改为7边形
                        segment_height = (from_bottom_y - from_top_y) / 6  # 6个线段，7个顶点
                        boundary_points = [
                            (from_x, from_top_y),                      # 顶点1：钻孔顶部
                            (from_x - 10, from_top_y),                 # 顶点2：顶部向右偏移
                            (left_x, from_top_y + segment_height),     # 顶点3：上1/6高度
                            (left_x, from_top_y + segment_height * 2), # 顶点4：上2/6高度
                            (left_x, from_top_y + segment_height * 3), # 顶点5：中间高度
                            (left_x, from_top_y + segment_height * 4), # 顶点6：下2/6高度
                            (left_x, from_top_y + segment_height * 5), # 顶点7：下1/6高度
                            (from_x - 10, from_bottom_y),              # 顶点8：底部向右偏移
                            (from_x, from_bottom_y),                   # 顶点9：钻孔底部
                            (from_x, from_top_y)                       # 顶点10：闭合
                        ]
                    else:  # right_taper
                        right_x = from_x + 50
                        # 将尖灭边界从三角形改为7边形
                        segment_height = (from_bottom_y - from_top_y) / 6  # 6个线段，7个顶点
                        boundary_points = [
                            (from_x, from_top_y),                       # 顶点1：钻孔顶部
                            (from_x + 10, from_top_y),                  # 顶点2：顶部向左偏移
                            (right_x, from_top_y + segment_height),      # 顶点3：上1/6高度
                            (right_x, from_top_y + segment_height * 2),  # 顶点4：上2/6高度
                            (right_x, from_top_y + segment_height * 3),  # 顶点5：中间高度
                            (right_x, from_top_y + segment_height * 4),  # 顶点6：下2/6高度
                            (right_x, from_top_y + segment_height * 5),  # 顶点7：下1/6高度
                            (from_x + 10, from_bottom_y),               # 顶点8：底部向左偏移
                            (from_x, from_bottom_y),                    # 顶点9：钻孔底部
                            (from_x, from_top_y)                        # 顶点10：闭合
                        ]
                    
                    # 尝试获取填充参数
                    hatch_params = None
                    try:
                        if stratum_id in hatch_mapping:
                            hatch_params = hatch_mapping[stratum_id]
                        elif from_stratum.get('layer_name') in hatch_mapping:
                            hatch_params = hatch_mapping[from_stratum.get('layer_name')]
                        elif from_stratum.get('stratum_name') in hatch_mapping:
                            hatch_params = hatch_mapping[from_stratum.get('stratum_name')]
                        else:
                            # 使用默认填充参数
                            hatch_params = {
                                "pattern_file": "",
                                "scale": 1.0,
                                "angle": 0.0
                            }
                        
                        # 调用填充函数
                        # 尖灭填充不需要两个钻孔的验证，因为它本身就是一个钻孔的地层尖灭
                        logger.info(f"绘制完尖灭连线后立即填充地层 {stratum_id}")
                        success = self.apply_hatch_to_stratum(doc, model, stratum_id, boundary_points, hatch_params)
                        if success:
                            logger.info(f"成功为尖灭地层 {stratum_id} 应用填充")
                        else:
                            logger.warning(f"为尖灭地层 {stratum_id} 应用填充失败")
                    except Exception as e:
                        logger.error(f"填充尖灭地层 {stratum_id} 失败: {str(e)}")
                        import traceback
                        logger.error(f"填充错误堆栈：{traceback.format_exc()}")
        
        # 绘制连线完成后，检查遗漏的地层线和未填充区域
        logger.info(f"=== 开始检查遗漏的地层线和未填充区域 ===")
        
        # 1. 检查每条地层线是否都已连接
        for drill_id, strata in stratum_dict.items():
            for stratum_id, stratum in strata.items():
                top_connected = connected_lines[drill_id]['top'].get(stratum_id, {'left': False, 'right': False})
                bottom_connected = connected_lines[drill_id]['bottom'].get(stratum_id, {'left': False, 'right': False})
                
                # 检查地层顶部连接情况
                if not top_connected['left'] and not top_connected['right']:
                    logger.warning(f"地层顶部未连接: drill_id={drill_id}, stratum_id={stratum_id}, top_connected={top_connected}")
                
                # 检查地层底部连接情况
                if not bottom_connected['left'] and not bottom_connected['right']:
                    logger.warning(f"地层底部未连接: drill_id={drill_id}, stratum_id={stratum_id}, bottom_connected={bottom_connected}")
        
        # 2. 检查尖灭地层的填充情况
        for drill_id, strata in stratum_dict.items():
            for stratum_id, stratum in strata.items():
                # 检查是否有尖灭地层未填充
                has_taper_connections = any(
                    conn.get('connection_type') in ['left_taper', 'right_taper'] and 
                    conn.get('drill_from_id') == drill_id and 
                    conn.get('stratum_id') == stratum_id
                    for conn in connections
                )
                
                if has_taper_connections:
                    logger.info(f"尖灭地层已处理: drill_id={drill_id}, stratum_id={stratum_id}")
        
        # 绘制连线完成后，打印统计信息
        logger.info(f"=== 绘制连线统计信息 ===")
        logger.info(f"共接收到 {len(connections)} 条连接数据")
        logger.info(f"成功绘制 {drawn_lines} 条连线")
        logger.info(f"跳过 {skipped_lines} 条连线")
        logger.info(f"剩余未处理的线: {len(connections) - drawn_lines - skipped_lines}")
            
        logger.info("draw_autocad_lines_from_connections函数执行完成")
    
    def apply_hatch_to_stratum(self, doc, model, stratum_name, boundary_points, hatch_params, inner_boundaries=None):
        """
        为地层闭合区域应用花纹填充
        
        Args:
            doc: AutoCAD文档对象
            model: AutoCAD模型空间对象
            stratum_name: 地层名称
            boundary_points: 闭合区域的边界点列表
            hatch_params: 填充参数
            inner_boundaries: 内部边界点列表，用于定义填充区域内的孤岛（可选）
            
        Returns:
            bool: 是否填充成功
        """
        import win32com.client
        import pythoncom
        import traceback
        
        logger.info(f"=== 开始执行apply_hatch_to_stratum函数 ===")
        logger.info(f"地层名称: {stratum_name}")
        logger.info(f"边界点数量: {len(boundary_points)}")
        logger.info(f"内部边界数量: {len(inner_boundaries) if inner_boundaries else 0}")
        logger.info(f"填充参数: {hatch_params}")
        
        try:
            # 确保边界点是闭合的
            if boundary_points[0] != boundary_points[-1]:
                logger.warning(f"边界点不是闭合的，自动添加闭合点")
                boundary_points.append(boundary_points[0])
                logger.info(f"闭合后边界点数量: {len(boundary_points)}")
            
            # 根据hatch_params设置填充参数
            pattern_name = "SOLID"  # 默认使用实体填充，确保可见
            scale = hatch_params.get('scale', 1.0)
            angle = hatch_params.get('angle', 0.0)
            pattern_file = hatch_params.get('pattern_file')
            
            # 如果提供了pattern_file，使用对应的pattern_name
            if pattern_file and 'pattern_name' in hatch_params:
                pattern_name = hatch_params['pattern_name']
                logger.info(f"使用自定义图案填充: {pattern_name} (来自文件: {pattern_file})")
            else:
                logger.info(f"使用SOLID填充，确保可见")
            
            # 创建多段线作为填充边界
            temporary_polylines = []
            
            # 转换外部边界点为VT_ARRAY | VT_R8类型
            outer_vertices = []
            for pt in boundary_points:
                outer_vertices.extend([pt[0], pt[1], 0.0])
            
            logger.info(f"外部边界顶点: {outer_vertices}")
            
            outer_polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, outer_vertices)
            outer_polyline = model.AddPolyline(outer_polyline_vertices)
            outer_polyline.Layer = "Geotech_Temporary"  # 将临时多段线放入临时图层
            outer_polyline.Color = 7  # 白色
            outer_polyline.Linetype = "CONTINUOUS"  # 实线
            temporary_polylines.append(outer_polyline)
            logger.info(f"创建外部边界多段线成功")
            
            # 创建内部边界多段线列表
            inner_polylines = []
            if inner_boundaries:
                logger.info(f"处理{len(inner_boundaries)}个内部边界")
                for inner_points in inner_boundaries:
                    # 确保内部边界点是闭合的
                    if inner_points[0] != inner_points[-1]:
                        inner_points.append(inner_points[0])
                    
                    inner_vertices = []
                    for pt in inner_points:
                        inner_vertices.extend([pt[0], pt[1], 0.0])
                    
                    inner_polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, inner_vertices)
                    inner_polyline = model.AddPolyline(inner_polyline_vertices)
                    inner_polyline.Layer = "Geotech_Temporary"  # 将临时多段线放入临时图层
                    inner_polyline.Color = 7  # 白色
                    inner_polyline.Linetype = "CONTINUOUS"  # 实线
                    inner_polylines.append(inner_polyline)
                    temporary_polylines.append(inner_polyline)
            
            # 使用最可靠的填充方式：非关联填充，Normal模式
            hatch_success = False
            hatch_type = 0  # Normal模式
            hatch_layer = "Geotech_TianChong"  # 使用基础填充图层
            
            logger.info(f"准备创建填充，填充类型: {hatch_type}，图案名称: {pattern_name}，图层: {hatch_layer}")
            
            # 创建填充对象
            hatch = model.AddHatch(hatch_type, pattern_name, False)  # 非关联填充，最可靠
            logger.info(f"创建填充对象成功")
            
            # 设置填充属性
            hatch.Layer = hatch_layer
            logger.info(f"设置填充图层成功: {hatch_layer}")
            
            # 显式设置填充颜色，确保可见
            hatch.Color = 3  # 使用绿色，确保可见
            logger.info(f"设置填充颜色成功: 绿色")
            
            hatch.PatternScale = scale
            logger.info(f"设置填充比例成功: {scale}")
            
            hatch.PatternAngle = angle
            logger.info(f"设置填充角度成功: {angle}")
            
            # 添加外部边界 - AppendOuterLoop需要接收对象数组
            logger.info(f"准备添加外部边界")
            try:
                # 将单个多段线转换为对象数组
                outer_loop = [outer_polyline]
                hatch.AppendOuterLoop(outer_loop)
                logger.info(f"添加外部边界成功")
            except Exception as e:
                logger.error(f"添加外部边界失败: {str(e)}")
                # 尝试另一种方式：将多段线转换为VT_ARRAY类型
                import pythoncom
                import win32com.client
                try:
                    outer_loop_array = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_DISPATCH, [outer_polyline])
                    hatch.AppendOuterLoop(outer_loop_array)
                    logger.info(f"使用VT_ARRAY方式添加外部边界成功")
                except Exception as e2:
                    logger.error(f"使用VT_ARRAY方式添加外部边界也失败: {str(e2)}")
                    raise
            
            # 添加内部边界（如果有）
            if inner_polylines:
                logger.info(f"准备添加{len(inner_polylines)}个内部边界")
                for inner_polyline in inner_polylines:
                    try:
                        # 将单个内部多段线转换为对象数组
                        inner_loop = [inner_polyline]
                        hatch.AppendInnerLoop(inner_loop)
                        logger.info(f"添加内部边界成功")
                    except Exception as e:
                        logger.error(f"添加内部边界失败: {str(e)}")
                        # 尝试另一种方式
                        try:
                            import pythoncom
                            import win32com.client
                            inner_loop_array = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_DISPATCH, [inner_polyline])
                            hatch.AppendInnerLoop(inner_loop_array)
                            logger.info(f"使用VT_ARRAY方式添加内部边界成功")
                        except Exception as e2:
                            logger.error(f"使用VT_ARRAY方式添加内部边界也失败: {str(e2)}")
                            raise
            
            # 评估填充，生成可见的填充图案
            logger.info(f"准备评估填充")
            hatch.Evaluate()
            logger.info(f"评估填充成功")
            
            # 检查填充是否可见
            try:
                is_visible = hatch.Visible
                logger.info(f"填充可见性: {is_visible}")
            except Exception as e:
                logger.warning(f"无法获取填充可见性: {str(e)}")
            
            hatch_success = True
            logger.info(f"成功为地层[{stratum_name}]创建填充图案")
            
            # 删除所有临时多段线
            try:
                for temp_polyline in temporary_polylines:
                    temp_polyline.Delete()
                logger.info(f"删除临时多段线成功")
            except Exception as del_e:
                logger.warning(f"删除临时多段线失败：{str(del_e)}")
                # 不影响填充结果，继续执行
            
            logger.info(f"=== apply_hatch_to_stratum函数执行成功 ===")
            return True
        except Exception as e:
            logger.error(f"=== apply_hatch_to_stratum函数执行失败 ===")
            logger.error(f"地层[{stratum_name}]填充失败：{str(e)}")
            import traceback
            logger.error(f"填充错误堆栈：{traceback.format_exc()}")
            
            # 清理临时多段线
            try:
                for temp_polyline in temporary_polylines:
                    temp_polyline.Delete()
                logger.info(f"删除临时多段线成功")
            except Exception as del_e:
                logger.warning(f"删除临时多段线失败：{str(del_e)}")
            
            return False
    
    def validate_fill_boundary(self, stratum_id, connections, stratum_data):
        """
        验证填充边界是否符合要求：
        1. 每个填充边界须有两条线为stratum_connections数据表地层连线
        2. 两条线中间地层为同一地层
        
        Args:
            stratum_id: 地层ID
            connections: 当前地层的所有连线
            stratum_data: 当前地层的所有钻孔地层数据
            
        Returns:
            bool: 验证是否通过
        """
        logger.info(f"=== 开始执行validate_fill_boundary函数 ===")
        logger.info(f"验证地层 {stratum_id} 的填充边界")
        
        # 检查是否有至少两条连线
        if len(connections) < 2:
            logger.warning(f"   验证失败：地层 {stratum_id} 只有 {len(connections)} 条连线，需要至少2条")
            return False
        
        # 检查所有连线是否连接的是同一地层
        stratum_names = set()
        layer_names = set()
        
        for connection in connections:
            # 获取连线两端的地层信息
            drill_from_id = connection.get('drill_from_id')
            drill_to_id = connection.get('drill_to_id')
            stratum2_id = connection.get('stratum2_id', stratum_id)
            
            # 检查两端地层是否一致
            if stratum2_id != stratum_id:
                logger.warning(f"   验证失败：连线 {connection.get('id')} 连接的地层不一致，stratum_id={stratum_id}, stratum2_id={stratum2_id}")
                return False
            
            # 检查两端钻孔的地层数据
            if drill_from_id in stratum_data and drill_to_id in stratum_data:
                from_stratum = stratum_data[drill_from_id]
                to_stratum = stratum_data[drill_to_id]
                
                stratum_names.add(from_stratum.get('stratum_name', ''))
                stratum_names.add(to_stratum.get('stratum_name', ''))
                
                layer_names.add(from_stratum.get('layer_name', ''))
                layer_names.add(to_stratum.get('layer_name', ''))
        
        # 检查所有连线是否属于同一地层
        if len(stratum_names) != 1:
            logger.warning(f"   验证失败：地层 {stratum_id} 包含多种地层名称 {stratum_names}")
            return False
        
        if len(layer_names) != 1:
            logger.warning(f"   验证失败：地层 {stratum_id} 包含多种层编号 {layer_names}")
            return False
        
        logger.info(f"   验证通过：地层 {stratum_id} 有 {len(connections)} 条连线，且中间地层为同一地层")
        logger.info(f"=== validate_fill_boundary函数执行成功 ===")
        return True

    def draw_profile_directly(self, doc, model, profile_data):
        """
        直接使用AutoCAD COM API绘制剖面图，根据模板规范
        
        Args:
            doc: AutoCAD文档对象
            model: AutoCAD模型空间对象
            profile_data: 剖面线数据
        """
        import win32com.client
        import pythoncom
        import math
        import sqlite3
        import os
        import traceback
        
        logger.info("开始执行draw_profile_directly函数")
        logger.info(f"profile_data内容: {profile_data}")
        logger.info(f"profile_data keys: {profile_data.keys()}")
        # 从profile_info中获取profile_id，而不是从顶层获取
        profile_info = profile_data.get('profile_info', {})
        profile_id = profile_info.get('profile_id') or profile_data.get('profile_id')
        logger.info(f"profile_id: {profile_id}")
        logger.info(f"profile_info中的profile_id: {profile_info.get('profile_id')}")
        
        # 首先检查数据库中是否存在该剖面线的地层连线数据
        logger.info("开始检查数据库地层连线数据...")
        has_connections = False
        connection_data = []
        initial_connection_data = []  # 存储初始查询结果，避免被末尾重复查询覆盖
        
        try:
            # 从profile_data中获取profile_id
            if profile_id:
                # 连接数据库
                logger.info("检查business_manager是否有db_manager属性")
                if hasattr(self.business_manager, 'db_manager'):
                    db_manager = self.business_manager.db_manager
                    logger.info(f"获取到db_manager: {db_manager}")
                    if db_manager and hasattr(db_manager, 'execute_query'):
                        # 查询该剖面线的所有连线
                        query = "SELECT * FROM stratum_connections WHERE profile_id = ? AND project_id = ?"
                        project_id = profile_data.get('profile_info', {}).get('project_id', 1)  # 默认项目ID为1
                        logger.info("db_manager有execute_query方法")
                        logger.info(f"profile_info内容: {profile_data.get('profile_info', {})}")
                        logger.info(f"准备执行查询，project_id={project_id}, profile_id={profile_id}")
                        connections = db_manager.execute_query(query, (profile_id, project_id))
                        
                        logger.info(f"查询结果: {connections}")
                        if connections:
                            has_connections = True
                            connection_data = connections
                            initial_connection_data = connections  # 同时保存到初始变量，避免被覆盖
                            logger.info(f"找到{len(connection_data)}条地层连线数据，将按照数据库数据进行连线")
                            # 打印每条连线的详细信息
                            for i, conn in enumerate(connection_data):
                                logger.info(f"连线{i+1}详情: drill_from_id={conn.get('drill_from_id')}, drill_to_id={conn.get('drill_to_id')}, stratum_id={conn.get('stratum_id')}, from_type={conn.get('from_type')}, to_type={conn.get('to_type')}")
                        else:
                            # 尝试查询所有连线，不限制profile_id，用于调试
                            all_connections = db_manager.execute_query("SELECT * FROM stratum_connections WHERE project_id = ?", (project_id,))
                            logger.warning(f"没有找到地层连线数据，project_id={project_id}, profile_id={profile_id}")
                            logger.info(f"当前项目所有连线: {all_connections}")
                            logger.info(f"当前项目ID={project_id}中选择的剖面线ID={profile_id}没有找到地层连线数据，将按照原方法进行连线")
                    else:
                        logger.warning("db_manager没有execute_query方法")
                else:
                    logger.warning("business_manager没有db_manager属性")
            else:
                logger.warning("没有获取到有效的profile_id")
        except Exception as e:
            logger.error(f"查询地层连线数据失败: {str(e)}", exc_info=True)
            logger.info("查询地层连线数据失败，将按照原方法进行连线")
        
        # 检查model对象是否有效
        if not model:
            logger.error("draw_profile_directly: model对象为None，无法绘制剖面图")
            return False
        
        # 检查doc对象是否有效
        if not doc:
            logger.error("draw_profile_directly: doc对象为None，无法绘制剖面图")
            return False
        
        logger.info("开始创建字体样式和图层")
        
        # 添加图层检查和创建函数
        def ensure_layer_exists(doc, layer_name, color=7):
            """
            创建图层，如果图层已存在则忽略
            
            Args:
                doc: AutoCAD文档对象
                layer_name: 图层名称
                color: 图层颜色（默认7为白色）
            """
            try:
                # 获取图层集合
                layers = doc.Layers
                
                # 检查图层是否存在
                layer_exists = False
                try:
                    layer = layers.Item(layer_name)
                    layer_exists = True
                except Exception:
                    layer_exists = False
                
                if not layer_exists:
                    # 创建新图层
                    layer = layers.Add(layer_name)
                    layer.Color = color
                    logger.info(f"成功创建图层: {layer_name}")
                    return True
                else:
                    # 图层已存在，设置颜色
                    layer = layers.Item(layer_name)
                    layer.Color = color
                    logger.info(f"图层{layer_name}已存在，设置颜色成功")
                    return True
            except Exception as e:
                logger.error(f"处理图层{layer_name}失败: {str(e)}")
                return False
        
        # 创建所有需要的图层
        required_layers = [
            ("Geotech_ZuanKong", 1),       # 钻孔图层，红色
            ("Geotech_WenZi", 7),          # 文字图层，白色
            ("Geotech_PouMian", 3),        # 地层图层，绿色
            ("Geotech_ZhuZhiBiaoChi", 5),  # 立柱标尺图层，蓝色
            ("Geotech_TianChong", 6),      # 填充图层，洋红色
            ("Geotech_TuKuang", 1),       # 图框图层，红色
            ("Geotech_BeiJiaoZhiShi", 2),  # 北角指示图层，黄色
            ("Geotech_BianJieXian", 7),    # 边界线图层，白色
            ("Geotech_DiMianXian", 1),      # 地面线图层，红色
            ("Geotech_PouMianBiaoZhuLan", 7),  # 剖面图标注栏图层，白色
            ("Geotech_Temporary", 7),       # 临时图层，白色，用于绘制临时元素
            ("Geotech_DiCengLianXian", 5)   # 地层连线图层，蓝色
        ]
        
        logger.info(f"开始创建图层，共{len(required_layers)}个图层")
        for layer_name, color in required_layers:
            ensure_layer_exists(doc, layer_name, color)
        
        # 确保临时图层可见，绘制完成后关闭
        temp_layer = doc.Layers.Item("Geotech_Temporary")
        temp_layer.LayerOn = True
        
        # 创建仿宋文字样式
        def create_song_font_style(doc):
            try:
                text_styles = doc.TextStyles
                # 检查仿宋样式是否存在
                style_exists = False
                try:
                    style = text_styles.Item("文字样式")
                    style_exists = True
                except Exception:
                    style_exists = False
                
                if not style_exists:
                    # 创建新的文字样式
                    style = text_styles.Add("仿宋")
                    # 使用更兼容的字体名称设置方式，避免直接设置FontName可能导致的失败
                    try:
                        style.FontName = "仿宋"
                        logger.info("成功创建仿宋文字样式")
                    except Exception as font_error:
                        logger.warning(f"设置仿宋字体失败，使用默认字体: {str(font_error)}")
                        # 不设置FontName，使用AutoCAD默认字体
                else:
                    logger.info("仿宋文字样式已存在")
                return True
            except Exception as e:
                logger.error(f"创建仿宋文字样式失败: {str(e)}")
                return False
        
        # 创建仿宋文字样式
        logger.info("开始创建仿宋文字样式")
        create_song_font_style(doc)
        
        # 设置当前文字样式为仿宋
        logger.info("开始设置当前文字样式为仿宋")
        original_text_style = doc.ActiveTextStyle
        doc.ActiveTextStyle = doc.TextStyles.Item("仿宋")
        
        logger.info("字体样式和图层创建完成")
        
        # 1. 数据库读取，建立地层名称→填充参数映射
        def get_layer_hatch_mapping(db_path: str) -> dict:
            """
            从geot.db读取layer_classification表，返回映射字典：
            key=地层名称, value={pattern_file: 填充文件路径, scale: 比例, angle: 角度}
            """
            try:
                # 创建数据库管理器实例
                from src.db.db_manager import DatabaseManager
                db_manager = DatabaseManager(db_path)
                
                # 连接数据库
                if db_manager.connect():
                    # 查询表数据
                    query_sql = """
                        SELECT layer_name, pattern_file, pattern_scale, pattern_angle
                        FROM layer_classification
                        WHERE pattern_file IS NOT NULL AND pattern_file != ''
                    """
                    results = db_manager.execute_query(query_sql)
                    
                    # 构建映射字典，按图层名称映射
                    hatch_mapping = {}
                    for row in results:
                        layer_name = row['layer_name']
                        pattern_file = row['pattern_file']
                        # 处理默认值
                        scale = row['pattern_scale'] if row['pattern_scale'] is not None else 1
                        angle = row['pattern_angle'] if row['pattern_angle'] is not None else 0.0
                        
                        # 校验填充文件是否存在
                        if pattern_file and os.path.exists(pattern_file):
                            # 按图层名称映射，覆盖已有映射，确保最新数据生效
                            hatch_mapping[layer_name] = {
                                "pattern_file": pattern_file,
                                "scale": scale,
                                "angle": angle
                            }
                    
                    # 断开数据库连接
                    db_manager.disconnect()
                    return hatch_mapping
                else:
                    logger.error("数据库连接失败")
                    return {}
            except Exception as e:
                logger.error(f"数据库读取失败：{str(e)}")
                return {}
        
        # 调用get_layer_hatch_mapping函数，获取地层名称到填充参数的映射
        # 获取数据库路径
        db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "data", "geot.db")
        logger.info(f"获取填充映射，数据库路径：{db_path}")
        hatch_mapping = get_layer_hatch_mapping(db_path)
        logger.info(f"获取到 {len(hatch_mapping)} 个地层填充映射")
        logger.info(f"填充映射内容：{hatch_mapping}")
        
        # 确保PAT文件已加载到AutoCAD
        # 提取所有需要的PAT文件
        required_pat_files = set()
        for mapping in hatch_mapping.values():
            pattern_file = mapping['pattern_file']
            if os.path.exists(pattern_file):
                required_pat_files.add(pattern_file)
        
        # 提取PAT文件中的填充图案名称
        def extract_pattern_name(pattern_file):
            """
            从PAT文件中提取填充图案名称
            """
            try:
                # 尝试使用多种编码读取文件
                encodings = ['gbk', 'utf-8', 'gb2312', 'ansi']
                first_line = None
                
                for encoding in encodings:
                    try:
                        with open(pattern_file, 'r', encoding=encoding) as f:
                            first_line = f.readline().strip()
                        break
                    except UnicodeDecodeError:
                        continue
                
                if first_line and first_line.startswith('*'):
                    # 解析第一行：*填充花纹名称，中文名称
                    pattern_info = first_line[1:]  # 去掉*号
                    if ',' in pattern_info:
                        # 只取逗号前的部分作为填充样式名称
                        pattern_name = pattern_info.split(',')[0].strip()
                    else:
                        # 如果没有逗号，使用整个内容
                        pattern_name = pattern_info.strip()
                else:
                    # 如果第一行不是预期格式，使用文件名作为填充样式名称
                    pattern_name = os.path.splitext(os.path.basename(pattern_file))[0]
                
                return pattern_name
            except Exception as e:
                logger.warning(f"读取PAT文件 {pattern_file} 第一行失败，使用文件名作为填充名称: {str(e)}")
                return os.path.splitext(os.path.basename(pattern_file))[0]
        
        # 创建PAT文件映射：pattern_file -> pattern_name，类似于import_pat_to_cad.py中的pat_mapping
        pat_mapping = {}
        
        # 加载所有需要的PAT文件并创建映射
        for pattern_file in required_pat_files:
            try:
                pattern_name = extract_pattern_name(pattern_file)
                # 保存映射关系
                pat_mapping[pattern_file] = pattern_name
                # 尝试加载PAT文件，添加更详细的错误处理
                try:
                    # 确保PAT文件存在
                    if os.path.exists(pattern_file):
                        doc.LoadHatchPatternFile(pattern_name, pattern_file)
                        logger.info(f"已加载PAT文件: {pattern_file} -> {pattern_name}")
                    else:
                        logger.warning(f"PAT文件不存在: {pattern_file}")
                except Exception as e:
                    logger.warning(f"加载PAT文件失败: {pattern_file}, 错误: {str(e)}")
                    # 这里不抛出异常，只记录日志，继续执行后续操作
            except Exception as e:
                logger.warning(f"处理PAT文件 {pattern_file} 失败: {str(e)}")
        
        logger.info(f"创建了 {len(pat_mapping)} 个PAT文件映射")
        
        # 更新hatch_mapping，添加pattern_name字段
        for layer_name, params in hatch_mapping.items():
            pattern_file = params['pattern_file']
            if pattern_file in pat_mapping:
                hatch_mapping[layer_name]['pattern_name'] = pat_mapping[pattern_file]
                logger.info(f"更新hatch_mapping: {layer_name} -> pattern_name={pat_mapping[pattern_file]}")
        
        # 2. 获取闭合区域填充边界
        def get_stratum_boundary_points(current_stratum, next_stratum, current_drill, next_drill):
            """
            获取地层闭合区域的边界点
            
            Args:
                current_stratum: 当前钻孔的地层数据
                next_stratum: 下一个钻孔的地层数据
                current_drill: 当前钻孔数据
                next_drill: 下一个钻孔数据
                
            Returns:
                list: 闭合区域的边界点列表
            """
            boundary_points = []
            
            # 当前钻孔的地层顶部和底部点
            current_top_pt = (current_drill['x'], current_stratum['top_y'])
            current_bottom_pt = (current_drill['x'], current_stratum['bottom_y'])
            
            # 下一个钻孔的地层顶部和底部点
            next_top_pt = (next_drill['x'], next_stratum['top_y'])
            next_bottom_pt = (next_drill['x'], next_stratum['bottom_y'])
            
            # 构建闭合区域
            boundary_points.extend([
                current_top_pt,
                next_top_pt,
                next_bottom_pt,
                current_bottom_pt,
                current_top_pt  # 闭合
            ])
            
            return boundary_points

        # 设置CAD图层和文字样式
        logger.info("开始设置CAD图层和文字样式...")
        
        # 图层映射
        layer_map = {
            'frame': 'Geotech_TuKuang',           # 图框
            'profile': 'Geotech_PouMian',         # 剖面主体
            'drill_hole': 'Geotech_ZuanKong',     # 钻孔
            'stratum': 'Geotech_PouMian',         # 地层
            'ruler': 'Geotech_ZhuZhiBiaoChi',     # 立柱标尺
            'text': 'Geotech_WenZi',              # 文字
            'hatch': 'Geotech_TianChong',         # 填充
            'north_arrow': 'Geotech_BeiJiaoZhiShi',# 北角指示
            'boundary': 'Geotech_BianJieXian',     # 边界线
            'ground_line': 'Geotech_DiMianXian'    # 地面线
        }
        
        # 文字样式映射
        text_style_map = {
            'title': '标题',                       # 标题
            'profile_code': '标题',                 # 剖面编号
            'drill_code': '孔口标注',              # 钻孔编号
            'elevation': '孔口标注',              # 高程标注
            'legend': '图例',                     # 说明文字
            'note': '标注栏-第一列',              # 备注
            'depth': '层底深度',                  # 层底深度
            'stratum': '土层名称',                 # 地层编号+名称
            'scale': '标注栏-第一列'              # 比例尺标注
        }
        
        # 水平偏移量，用于文本定位
        horizontal_offset = 0.01  # 1cm偏移量
        
        # 转换单位（1cm=0.01米）
        def cm_to_m(cm):
            return cm / 100
        
        def m_to_cm(m):
            return m * 100
        
        # 设置当前图层和文字样式的辅助函数
        def set_layer_and_style(entity, layer_name, text_style=None, text_height=0.01):
            """
            设置实体的图层和文字样式
            
            Args:
                entity: AutoCAD实体对象
                layer_name: 图层名称
                text_style: 文字样式名称（仅对文字对象有效）
                text_height: 文字高度（米）
            """
            if entity:
                # 设置图层
                try:
                    entity.Layer = layer_name
                except Exception as e:
                    logger.warning(f"设置实体图层为 {layer_name} 失败: {str(e)}")
                
                # 设置文字样式（仅对文字对象有效）
                if text_style and hasattr(entity, 'StyleName'):
                    try:
                        entity.StyleName = text_style
                    except Exception as e:
                        logger.warning(f"设置文字样式为 {text_style} 失败: {str(e)}")
        
        # 获取剖面数据
        profile_info = profile_data.get('profile_info', {})
        drills = profile_data.get('drills', [])
        strata = profile_data.get('strata', [])
        
        if not drills:
            # 当没有钻孔点时，显示提示信息
            try:
                text_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [10, 200, 0])
                text = model.AddText("没有找到钻孔点数据", text_pt, 8)  # 字体大小8毫米
                text.Alignment = 0  # 取消对齐，按坐标标注
        
            except Exception as e:
                logger.error(f"绘制无钻孔点提示信息失败: {str(e)}")
            return False
        
        # 1. 计算高程范围
        # 获取所有钻孔的孔口高程
        all_elevations = []
        for drill in drills:
            if isinstance(drill, (list, tuple)):
                all_elevations.append(drill[4])  # elevation
            else:
                all_elevations.append(drill.get('elevation', 0.0))
        
        # 获取所有地层的底部高程
        all_strata_bottoms = []
        for stratum in strata:
            if isinstance(stratum, (list, tuple)):
                depth_from = stratum[3]  # depth_from
                depth_to = stratum[4]    # depth_to
                drill_id = stratum[0]    # drill_id
                # 查找对应的钻孔高程
                drill = next((d for d in drills if (isinstance(d, (list, tuple)) and d[0] == drill_id) or (isinstance(d, dict) and d.get('id') == drill_id)), None)
                if drill:
                    elevation = drill[4] if isinstance(drill, (list, tuple)) else drill.get('elevation', 0.0)
                    all_strata_bottoms.append(elevation - depth_to)
            else:
                depth_to = stratum.get('depth_to', 0.0)
                drill_id = stratum.get('drill_id', 0)
                drill = next((d for d in drills if (isinstance(d, (list, tuple)) and d[0] == drill_id) or (isinstance(d, dict) and d.get('id') == drill_id)), None)
                if drill:
                    elevation = drill.get('elevation', 0.0)
                    all_strata_bottoms.append(elevation - depth_to)
        
        if not all_elevations or not all_strata_bottoms:
            logger.error("无法计算高程范围，缺少必要数据")
            return False
        
        # 计算最大和最小高程
        max_elevation = max(all_elevations) + 5.0  # 最大高程加5米
        min_elevation = min(all_strata_bottoms) - 5.0  # 最小高程减5米
        elevation_range = max_elevation - min_elevation
        
        # 2. 比例尺设置
        # 从profile_data获取比例尺，否则使用默认值
        horizontal_scale = profile_info.get('horizontal_scale', 500.0)  # 1:500
        vertical_scale = profile_info.get('vertical_scale', 100.0)  # 1:100
        
        # 解析比例尺，如果是字符串格式（如"1:500"或"1 : 500"）
        def parse_scale(scale_value):
            if isinstance(scale_value, str):
                # 处理各种格式："1:500", "1 : 500", "500"
                scale_value = scale_value.strip()
                if ':' in scale_value:
                    # 从"1:500"或"1 : 500"中提取数值
                    scale_value = scale_value.split(':')[1].strip()
                return float(scale_value)
            return float(scale_value)
        
        # 确保比例尺是数值类型，避免字符串除法错误
        try:
            horizontal_scale = parse_scale(horizontal_scale)
            vertical_scale = parse_scale(vertical_scale)
        except (ValueError, TypeError) as e:
            logger.error(f"比例尺转换为数值类型失败: {str(e)}")
            # 使用默认值
            horizontal_scale = 500.0
            vertical_scale = 100.0
        
        logger.info(f"使用的比例尺：水平={horizontal_scale}，垂直={vertical_scale}")
        
        # 根据比例尺计算比例尺因子
        # 公式：CAD单位 = 实际长度（米） * 比例尺因子
        # 对于1:200比例尺，实际1米 = CAD中5个单位
        # 比例尺因子 = 1000 / 比例尺 （因为1米=1000毫米，比例尺是毫米:毫米）
        horizontal_scale_factor = 1000.0 / horizontal_scale  # 单位/米
        vertical_scale_factor = 1000.0 / vertical_scale  # 单位/米
        
        logger.info(f"使用的比例尺因子：水平={horizontal_scale_factor} 单位/米，垂直={vertical_scale_factor} 单位/米")
        
        # 3. 计算钻孔位置
        drill_positions = []  # 存储钻孔位置和数据
        all_strata_lines = []  # 存储所有地层线数据
        
        # 设置绘图参数（米），根据水平比例尺调整
        # 基础边距（cm）
        base_left_margin = 3.0  # 左侧边距3.0cm
        base_right_margin = 2.0  # 右侧边距2.0cm
        base_top_margin = 3.0  # 上侧边距3.0cm
        base_bottom_margin = 2.5  # 下侧边距2.5cm
        
        # 根据水平比例尺调整边距
        scale_factor = horizontal_scale_factor / 0.01  # 0.01是1cm=0.01米的转换因子
        left_margin = cm_to_m(base_left_margin) * scale_factor  # 左侧边距
        right_margin = cm_to_m(base_right_margin) * scale_factor  # 右侧边距
        top_margin = cm_to_m(base_top_margin) * scale_factor  # 上侧边距
        bottom_margin = cm_to_m(base_bottom_margin) * scale_factor  # 下侧边距
        
        # 钻孔起始位置
        drill_start_x = left_margin + cm_to_m(1.5) * scale_factor  # 最左侧钻孔左面1.5cm处是标尺
        
        # Pre-calculate ruler_left_x for later use in annotation bar
        ruler_x = drill_start_x - cm_to_m(1.5) * scale_factor - 45  # 标尺位置，向左移动45个CAD单位
        ruler_left_x = ruler_x - 2.5  # 立柱左边界，宽度为5个CAD单位
        
        # 计算每个钻孔的x位置（考虑实际间距）
        current_x = drill_start_x
        
        # 按照profile_drilling_points表中的顺序排序钻孔
        # 1. 创建钻孔ID到钻孔数据的映射
        drill_id_map = {}
        for drill in drills:
            drill_id = drill[0] if isinstance(drill, (list, tuple)) else drill.get('id')
            drill_id_map[drill_id] = drill
        
        # 2. 从profile_data中获取钻孔ID的顺序（即profile_drilling_points表中的顺序）
        # 这里我们假设profile_data中的drills顺序是按照关联表顺序返回的，
        # 如果不是，我们需要重新排序
        sorted_drills = []
        for drill in drills:
            drill_id = drill[0] if isinstance(drill, (list, tuple)) else drill.get('id')
            if drill_id in drill_id_map:
                sorted_drills.append(drill_id_map[drill_id])
        
        # 3. 解析point_spacing字段，计算钻孔间距
        drill_spacings = []
        point_spacing_str = profile_data['profile_info'].get('point_spacing', '')
        
        # 处理point_spacing字段
        if point_spacing_str:
            if ',' in point_spacing_str:
                # 多个间距值，逗号分隔
                spacing_values = [s.strip() for s in point_spacing_str.split(',') if s.strip()]
                spacing_values = [float(sp) for sp in spacing_values if sp]
                
                # 为每个钻孔对分配间距值
                for i in range(len(sorted_drills) - 1):
                    if i < len(spacing_values):
                        spacing = spacing_values[i]
                    else:
                        # 如果间距值不足，使用最后一个值
                        spacing = spacing_values[-1] if spacing_values else 0.0
                    
                    # 如果间距为0，使用实际坐标计算
                    if spacing <= 0:
                        drill1 = sorted_drills[i]
                        drill2 = sorted_drills[i+1]
                        drill1_x = drill1[4] if isinstance(drill1, (list, tuple)) else drill1.get('x_coordinate', 0.0)
                        drill2_x = drill2[4] if isinstance(drill2, (list, tuple)) else drill2.get('x_coordinate', 0.0)
                        spacing = abs(drill2_x - drill1_x)
                    
                    drill_spacings.append(spacing)
            else:
                # 单个间距值
                try:
                    spacing = float(point_spacing_str)
                    
                    # 为所有钻孔对分配相同的间距值
                    for i in range(len(sorted_drills) - 1):
                        if spacing <= 0:
                            # 如果间距为0，使用实际坐标计算
                            drill1 = sorted_drills[i]
                            drill2 = sorted_drills[i+1]
                            drill1_x = drill1[4] if isinstance(drill1, (list, tuple)) else drill1.get('x_coordinate', 0.0)
                            drill2_x = drill2[4] if isinstance(drill2, (list, tuple)) else drill2.get('x_coordinate', 0.0)
                            drill_spacing = abs(drill2_x - drill1_x)
                        else:
                            drill_spacing = spacing
                        drill_spacings.append(drill_spacing)
                except ValueError:
                    # 如果无法解析为数字，使用实际坐标计算
                    for i in range(len(sorted_drills) - 1):
                        drill1 = sorted_drills[i]
                        drill2 = sorted_drills[i+1]
                        drill1_x = drill1[4] if isinstance(drill1, (list, tuple)) else drill1.get('x_coordinate', 0.0)
                        drill2_x = drill2[4] if isinstance(drill2, (list, tuple)) else drill2.get('x_coordinate', 0.0)
                        spacing = abs(drill2_x - drill1_x)
                        drill_spacings.append(spacing)
        else:
            # point_spacing字段为空，使用实际坐标计算
            for i in range(len(sorted_drills) - 1):
                drill1 = sorted_drills[i]
                drill2 = sorted_drills[i+1]
                drill1_x = drill1[4] if isinstance(drill1, (list, tuple)) else drill1.get('x_coordinate', 0.0)
                drill2_x = drill2[4] if isinstance(drill2, (list, tuple)) else drill2.get('x_coordinate', 0.0)
                spacing = abs(drill2_x - drill1_x)
                drill_spacings.append(spacing)
        
        # 保存钻孔x位置，用于计算图框大小
        temp_drill_x = []
        
        for i, drill in enumerate(sorted_drills):
            # 获取钻孔数据
            if isinstance(drill, (list, tuple)):
                drill_id = drill[0]
                point_code = drill[1]
                elevation = drill[2]  # 字段顺序恢复正常
                final_depth = drill[3]
                x_coord = drill[4]
                y_coord = drill[5]
                point_type = '钻孔'  # 默认是钻孔
            else:
                drill_id = drill.get('id')
                point_code = drill.get('point_code')
                elevation = drill.get('elevation', 0.0)
                final_depth = drill.get('final_depth', 0.0)
                x_coord = drill.get('x_coordinate', 0.0)
                y_coord = drill.get('y_coordinate', 0.0)
                point_type = drill.get('point_type', '钻孔')
            
            bottom_elevation = elevation - final_depth  # 孔底高程
            
            # 计算Y坐标
            # 修改Y坐标计算逻辑，确保高程越高位置越靠上
            top_y = top_margin + (elevation - min_elevation) * vertical_scale_factor
            bottom_y = top_margin + (bottom_elevation - min_elevation) * vertical_scale_factor
            
            # 保存钻孔x位置，用于计算图框大小
            temp_drill_x.append(current_x)
            
            # 保存钻孔位置和数据
            drill_positions.append({
                'x': current_x,
                'id': drill_id,
                'code': point_code,
                'point_code': point_code,  # 同时保存为point_code字段，确保与数据库字段名一致
                'elevation': elevation,
                'final_depth': final_depth,
                'bottom_elevation': bottom_elevation,
                'top_y': top_y,
                'bottom_y': bottom_y,
                'point_type': point_type
            })
            
            # 处理地层数据
            point_strata = []
            drill_strata = [s for s in strata if (isinstance(s, (list, tuple)) and s[0] == drill_id) or (isinstance(s, dict) and s.get('drill_id') == drill_id)]
            
            # 初始化地层序号字典，处理同名地层
            stratum_order_dict = {}
            
            for stratum in drill_strata:
                if isinstance(stratum, (list, tuple)):
                    depth_from = stratum[3]  # top_depth
                    depth_to = stratum[4]    # bottom_depth
                    stratum_name = stratum[1]  # stratum_name
                    layer_name = stratum[2]    # layer_name
                    # 使用地层名称和层底深度组合作为stratum_id
                    stratum_id = f"{stratum_name}_{layer_name}_{depth_to:.2f}"
                else:
                    depth_from = stratum.get('top_depth', 0.0)
                    depth_to = stratum.get('bottom_depth', 0.0)
                    stratum_name = stratum.get('stratum_name', '')
                    layer_name = stratum.get('layer_name', '')
                    # 使用地层名称和层底深度组合作为stratum_id
                    stratum_id = f"{stratum_name}_{layer_name}_{depth_to:.2f}"
                
                # 为同名地层分配序号
                key = f"{stratum_name}_{layer_name}"
                if key not in stratum_order_dict:
                    stratum_order_dict[key] = 1
                else:
                    stratum_order_dict[key] += 1
                stratum_order = stratum_order_dict[key]
                
                # 计算层顶和层底高程
                top_elev = elevation - depth_from
                bottom_elev = elevation - depth_to
                
                # 计算Y坐标
                stratum_top_y = top_margin + (top_elev - min_elevation) * vertical_scale_factor
                stratum_bottom_y = top_margin + (bottom_elev - min_elevation) * vertical_scale_factor
                
                # 保存地层数据，添加连线状态字段
                point_strata.append({
                    'stratum_id': stratum_id,
                    'top_depth': depth_from,
                    'bottom_depth': depth_to,
                    'top_elevation': top_elev,
                    'bottom_elevation': bottom_elev,
                    'top_y': stratum_top_y,
                    'bottom_y': stratum_bottom_y,
                    'stratum_name': stratum_name,
                    'layer_name': layer_name,
                    'full_name': f"{stratum_name}-{layer_name}",
                    # 添加连线状态字段
                    'left_connected': False,
                    'right_connected': False,
                    # 添加地层序号，处理同名地层
                    'stratum_order': stratum_order_dict.get(f"{stratum_name}_{layer_name}", 1)
                })
            
            all_strata_lines.append(point_strata)
            
            # 计算下一个钻孔的x位置（考虑勘探点间距）
            if i < len(drill_spacings):
                # 使用实际勘探点间距乘以水平比例尺
                actual_spacing = drill_spacings[i]  # 实际间距（米）
                cad_spacing = actual_spacing * horizontal_scale_factor  # CAD单位（米）
                current_x += cad_spacing
            else:
                # 默认间距，根据比例尺调整
                current_x += cm_to_m(4.0) * scale_factor
        
        # 4.1 为每个钻孔中的同名地层添加出现序号
        logger.info("开始为同名地层添加出现序号...")
        
        # 为每个钻孔中的同名地层添加出现序号
        for drill_idx, strata in enumerate(all_strata_lines):
            # 统计每个地层名称在当前钻孔中的出现次数
            stratum_counts = {}
            for stratum in strata:
                stratum_name = stratum['stratum_name']
                if stratum_name not in stratum_counts:
                    stratum_counts[stratum_name] = 0
                stratum_counts[stratum_name] += 1
            
            # 对于出现多次的地层，添加序号
            current_occurrences = {}
            for stratum in strata:
                stratum_name = stratum['stratum_name']
                layer_name = stratum['layer_name']
                
                if stratum_name not in current_occurrences:
                    current_occurrences[stratum_name] = 0
                current_occurrences[stratum_name] += 1
                
                occurrence = current_occurrences[stratum_name]
                
                # 如果该地层在当前钻孔中出现多次，添加序号
                if stratum_counts[stratum_name] > 1:
                    stratum['stratum_name_with_occurrence'] = f"{stratum_name}-{occurrence}"
                    stratum['full_name_with_occurrence'] = f"{stratum_name}-{occurrence}-{layer_name}"
                else:
                    stratum['stratum_name_with_occurrence'] = stratum_name
                    stratum['full_name_with_occurrence'] = stratum['full_name']
            
            # 更新地层线数据
            all_strata_lines[drill_idx] = strata
        
        logger.info("同名地层出现序号添加完成")
        
        # 4.1.5 绘制地面线（连接所有钻孔孔口，线宽0.7，红色）
        logger.info("绘制地面线...")
        if len(drill_positions) >= 2:
            # 收集所有钻孔的顶部点
            ground_vertices = []
            for drill in drill_positions:
                ground_vertices.extend([drill['x'], drill['top_y'], 0.0])
            
            # 创建地面线多义线
            ground_polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, ground_vertices)
            ground_polyline = model.AddPolyline(ground_polyline_vertices)
            
            # 设置颜色为红色
            ground_polyline.Color = 1  # 红色
            
            # 使用图层线宽，不再直接设置ConstantWidth
            try:
                ground_polyline.Layer = "Geotech_LineWidth_07"  # 0.7mm线宽
            except Exception as e:
                # 回退到原图层
                ground_polyline.Layer = "Geotech_DiMianXian"  # 地面线图层
                logger.warning(f"设置地面线图层失败: {str(e)}")
            
            logger.info("地面线绘制完成")
        
        # 4.2 绘制钻孔垂直线（使用多义线，线宽0.7）
        for drill_idx, drill in enumerate(drill_positions):
            point_type = drill.get('point_type', '钻孔')
            
            if '探井' in point_type or '人工' in point_type:
                # 绘制人工探井
                logger.info(f"绘制人工探井: {drill['code']}")
                
                # 探井宽度（cm转换为CAD单位）
                well_width = cm_to_m(3.0) * scale_factor  # 探井宽度3cm
                half_width = well_width / 2
                
                # 探井左右边界
                left_x = drill['x'] - half_width
                right_x = drill['x'] + half_width
                
                # 绘制探井外框（绿色边框）
                well_vertices = [
                    left_x, drill['top_y'], 0.0,
                    right_x, drill['top_y'], 0.0,
                    right_x, drill['bottom_y'], 0.0,
                    left_x, drill['bottom_y'], 0.0,
                    left_x, drill['top_y'], 0.0
                ]
                well_polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, well_vertices)
                well_polyline = model.AddPolyline(well_polyline_vertices)
                well_polyline.Color = 3  # 绿色
                # 使用图层线宽，不再直接设置ConstantWidth
                try:
                    well_polyline.Layer = "Geotech_LineWidth_07"  # 0.7mm线宽
                except Exception as e:
                    # 回退到原图层
                    well_polyline.Layer = "Geotech_ZuanKong"  # 钻孔图层
                    logger.warning(f"设置探井线图层失败: {str(e)}")
                
                # 绘制探井顶部盖子（绿色矩形）
                lid_height = cm_to_m(1.0) * scale_factor  # 盖子高度1cm
                lid_vertices = [
                    left_x - cm_to_m(0.5) * scale_factor, drill['top_y'], 0.0,
                    right_x + cm_to_m(0.5) * scale_factor, drill['top_y'], 0.0,
                    right_x + cm_to_m(0.5) * scale_factor, drill['top_y'] + lid_height, 0.0,
                    left_x - cm_to_m(0.5) * scale_factor, drill['top_y'] + lid_height, 0.0,
                    left_x - cm_to_m(0.5) * scale_factor, drill['top_y'], 0.0
                ]
                lid_polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, lid_vertices)
                lid_polyline = model.AddPolyline(lid_polyline_vertices)
                lid_polyline.Color = 3  # 绿色
                # 使用图层线宽，不再直接设置ConstantWidth
                try:
                    lid_polyline.Layer = "Geotech_LineWidth_05"  # 0.5mm线宽
                except Exception as e:
                    # 回退到原图层
                    lid_polyline.Layer = "Geotech_ZuanKong"  # 钻孔图层
                    logger.warning(f"设置探井盖图层失败: {str(e)}")
                
                # 填充盖子（使用交叉线填充）
                try:
                    # 创建盖子填充
                    hatch = model.AddHatch(0, "ANSI31", True)  # 0=Normal, ANSI31=交叉线图案
                    hatch.Layer = "Geotech_ZuanKong"
                    hatch.PatternScale = 0.5
                    hatch.PatternAngle = 45
                    
                    # 添加外边界 - 需要对象数组
                    try:
                        # 将单个多段线转换为对象数组
                        lid_loop = [lid_polyline]
                        hatch.AppendOuterLoop(lid_loop)
                    except Exception as e:
                        logger.error(f"添加探井盖子外边界失败: {str(e)}")
                        # 尝试另一种方式
                        try:
                            import pythoncom
                            import win32com.client
                            lid_loop_array = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_DISPATCH, [lid_polyline])
                            hatch.AppendOuterLoop(lid_loop_array)
                        except Exception as e2:
                            logger.error(f"使用VT_ARRAY方式添加探井盖子外边界也失败: {str(e2)}")
                            raise
                    hatch.Evaluate()
                except Exception as e:
                    logger.warning(f"填充探井盖子失败: {str(e)}")
                
                # 绘制探井内部黑色填充
                inner_vertices = [
                    left_x + 0.1, drill['top_y'], 0.0,
                    right_x - 0.1, drill['top_y'], 0.0,
                    right_x - 0.1, drill['bottom_y'], 0.0,
                    left_x + 0.1, drill['bottom_y'], 0.0,
                    left_x + 0.1, drill['top_y'], 0.0
                ]
                inner_polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, inner_vertices)
                inner_polyline = model.AddPolyline(inner_polyline_vertices)
                inner_polyline.Color = 2  # 黄色
                # 使用图层线宽，不再直接设置ConstantWidth
                try:
                    inner_polyline.Layer = "Geotech_LineWidth_01"  # 0.1mm线宽
                except Exception as e:
                    # 回退到原图层
                    inner_polyline.Layer = "Geotech_ZuanKong"  # 钻孔图层
                    logger.warning(f"设置探井内部线图层失败: {str(e)}")
                
                # 填充内部为黑色
                try:
                    hatch = model.AddHatch(0, "SOLID", True)  # 0=Normal, SOLID=实体填充
                    hatch.Layer = "Geotech_ZuanKong"
                    hatch.Color = 0  # 黑色
                    # 添加外边界 - 需要对象数组
                    try:
                        # 将单个多段线转换为对象数组
                        inner_loop = [inner_polyline]
                        hatch.AppendOuterLoop(inner_loop)
                    except Exception as e:
                        logger.error(f"添加探井内部外边界失败: {str(e)}")
                        # 尝试另一种方式
                        try:
                            import pythoncom
                            import win32com.client
                            inner_loop_array = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_DISPATCH, [inner_polyline])
                            hatch.AppendOuterLoop(inner_loop_array)
                        except Exception as e2:
                            logger.error(f"使用VT_ARRAY方式添加探井内部外边界也失败: {str(e2)}")
                            raise
                    hatch.Evaluate()
                except Exception as e:
                    logger.warning(f"填充探井内部失败: {str(e)}")
                
                # 绘制探井内部的垂直白色线条
                line_spacing = well_width / 10  # 10条垂直线条
                start_x = left_x + line_spacing
                
                for i in range(8):
                    line_x = start_x + i * line_spacing
                    line_start = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [line_x, drill['top_y'], 0])
                    line_end = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [line_x, drill['bottom_y'], 0])
                    v_line = model.AddLine(line_start, line_end)
                    v_line.Layer = "Geotech_ZuanKong"
                    v_line.Color = 7  # 白色
                    v_line.Linetype = "CONTINUOUS"  # 实线
            else:
                # 绘制普通钻孔垂直线（使用多义线，线宽0.7）
                # 多义线顶点：钻孔顶部和底部
                vertices = [
                    drill['x'], drill['top_y'], 0.0,
                    drill['x'], drill['bottom_y'], 0.0
                ]
                
                # 创建多义线
                polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, vertices)
                polyline = model.AddPolyline(polyline_vertices)
                
                # 设置图层和线宽
                polyline.Color = 3  # 绿色
                # 使用图层线宽，不再直接设置ConstantWidth
                try:
                    polyline.Layer = "Geotech_LineWidth_07"  # 0.7mm线宽
                except Exception as e:
                    # 回退到原图层
                    polyline.Layer = "Geotech_ZuanKong"  # 钻孔图层
                    logger.warning(f"设置钻孔线图层失败: {str(e)}")
            
            # 绘制钻孔编号（在上）
            code_text = drill['code']
            code_text_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [drill['x']-5, drill['top_y'] + 15, 0])
            # 设置当前文字样式为仿宋
            original_text_style = doc.ActiveTextStyle
            try:
                doc.ActiveTextStyle = doc.TextStyles.Item("Geotech_FangSong")
            except Exception as e:
                logger.warning(f"无法设置当前文字样式: {str(e)}")
            
            code_text_obj = model.AddText(code_text, code_text_pt, 6)  # 字体大小6毫米
            code_text_obj.Layer = "Geotech_WenZi"  # 文字图层
            code_text_obj.Alignment = 0  # 取消对齐，按坐标标注
            
            # 恢复原始文字样式
            try:
                doc.ActiveTextStyle = original_text_style
            except Exception as e:
                logger.warning(f"无法恢复原始文字样式: {str(e)}")
            
            # 绘制直线，位于钻孔编号和孔口高程的中间
            # 钻孔编号在y=drill['top_y']+15，孔口高程在y=drill['top_y']+5，中间位置为(15+5)/2=10
            line_start = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [drill['x'] - 15, drill['top_y'] + 10, 0])
            line_end = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [drill['x'] + 15, drill['top_y'] + 10, 0])
            line = model.AddLine(line_start, line_end)
            line.Layer = "Geotech_WenZi"  # 文字图层
            # 注意：AutoCAD直线对象不支持ConstantWidth属性，移除线宽设置
            logger.info("AutoCAD直线对象不支持线宽设置，跳过线宽设置")
            
            # 绘制孔口高程（在下，红色）
            elevation_text = f"{drill['elevation']:.2f}m"
            elevation_text_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [drill['x']-5, drill['top_y'] + 5, 0])
            elevation_text_obj = model.AddText(elevation_text, elevation_text_pt, 6)  # 字体大小6毫米
            elevation_text_obj.Layer = "Geotech_WenZi"  # 文字图层
            elevation_text_obj.Color = 1  # 红色
            elevation_text_obj.Alignment = 0  # 取消对齐，按坐标标注
            
            # 计算0.3cm对应的CAD单位
            offset_x = drill['x'] + cm_to_m(0.3) * scale_factor  # 钻孔右侧0.3cm处
            
            # 获取当前钻孔的地层数据
            if drill_idx < len(all_strata_lines):
                strata = all_strata_lines[drill_idx]
                
                # 绘制各层层底埋深和层底标高（合并为一个标注）
                for stratum in strata:
                    # 计算文字位置
                    text_y = stratum['bottom_y']  # 层底Y坐标
                    
                    # 绘制层底深度及层底高程，格式：层底深度m(层底高程）
                    depth_elev_text = f"{stratum['bottom_depth']:.2f}m({stratum['bottom_elevation']:.2f})"
                    depth_elev_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [offset_x, text_y-3, 0])
                    depth_elev_text_obj = model.AddText(depth_elev_text, depth_elev_pt, 5)  # 字体大小5毫米
                    depth_elev_text_obj.Layer = "Geotech_WenZi"  # 文字图层
                    depth_elev_text_obj.Alignment = 0  # 取消对齐，按坐标标注

        # 创建图层并设置线宽
        logger.info("开始创建图层并设置线宽...")
        
        # 定义图层名称和对应的线宽
        layer_line_weights = {
            "Geotech_LineWidth_01": 0.1,  # 细线
            "Geotech_LineWidth_025": 0.25,  # 中细线
            "Geotech_LineWidth_04": 0.4,  # 中线
            "Geotech_LineWidth_05": 0.5,  # 中粗线
            "Geotech_LineWidth_07": 0.7   # 粗线
        }
        
        # 创建图层并设置线宽
        for layer_name, line_weight in layer_line_weights.items():
            try:
                # 检查图层是否已存在
                layer_exists = layer_name in [layer.Name for layer in doc.Layers]
                if not layer_exists:
                    # 创建新图层
                    layer = doc.Layers.Add(layer_name)
                    # 设置线宽 (注意：LineWeight属性使用整数值，1000 = 1.0 mm)
                    layer.LineWeight = int(line_weight * 1000)
                    logger.info(f"已创建图层 {layer_name}，线宽 {line_weight} mm")
                else:
                    logger.info(f"图层 {layer_name} 已存在，跳过创建")
            except Exception as e:
                logger.warning(f"创建图层 {layer_name} 失败: {str(e)}")
        
        logger.info("图层创建完成")
        
        # 创建文字样式
        logger.info("开始创建文字样式...")
        text_style_name = "Geotech_FangSong"
        try:
            # 检查文字样式是否已存在
            text_style_exists = text_style_name in [style.Name for style in doc.TextStyles]
            if not text_style_exists:
                # 创建仿宋文字样式
                text_style = doc.TextStyles.Add(text_style_name)
                text_style.FontName = "仿宋"
                text_style.BigFontName = ""
                text_style.TextSize = 5  # 默认字体大小5毫米
                logger.info(f"已创建文字样式 {text_style_name}，字体：仿宋")
            else:
                logger.info(f"文字样式 {text_style_name} 已存在，跳过创建")
            
            # 设置当前文字样式
            doc.ActiveTextStyle = doc.TextStyles.Item(text_style_name)
            logger.info(f"已将文字样式 {text_style_name} 设置为当前样式")
        except Exception as e:
            logger.warning(f"创建或设置文字样式失败: {str(e)}")
        
        logger.info("文字样式设置完成")
        
        # 6. 绘制底部标注栏
        logger.info("开始绘制底部标注栏...")
        
        # 修改：计算最小孔底高程
        min_bottom_elev = min([drill['elevation'] - drill['final_depth'] for drill in drill_positions])
        
        # 修改：标注栏向下移动至最小孔底高程往下10个cad单位处
        min_bottom_y = top_margin + (min_bottom_elev - min_elevation) * vertical_scale_factor - 10  # 10个CAD单位
        table_top_y = min_bottom_y - cm_to_m(2.0) * scale_factor  # 标注栏顶部
        table_bottom_y = table_top_y - cm_to_m(4.0) * scale_factor  # 标注栏底部
        
        # 修改：左侧延伸到标注字体左侧
        # 计算最大标注字体宽度
        max_text_width = 0
        # 估算刻度标注最大宽度
        elevation_step = 10.0  # 默认10米间隔
        if elevation_range < 50:
            elevation_step = 5.0  # 小于50米用5米间隔
        elif elevation_range < 20:
            elevation_step = 2.0  # 小于20米用2米间隔
        # 计算起始和结束高程（向上取整到elevation_step的倍数）
        start_elev = int(max_elevation / elevation_step) * elevation_step
        end_elev = int(min_elevation / elevation_step) * elevation_step
        # 计算最大标注宽度
        current_elev = start_elev
        while current_elev >= end_elev:
            elev_text = f"{current_elev:.0f}"
            # 估算字体宽度，每个字符约3个CAD单位
            text_width = len(elev_text) * 3
            if text_width > max_text_width:
                max_text_width = text_width
            current_elev -= elevation_step
        # 估算标题和坐标说明宽度
        title_text = "高程(m)"
        coord_text = "(黄海高程系)"
        title_width = len(title_text) * 3  # 估算标题宽度
        coord_width = len(coord_text) * 3  # 估算坐标说明宽度
        # 标注栏左侧延伸到最大宽度的左侧
        max_left_extension = max(max_text_width, title_width, coord_width)
        table_left_x = ruler_left_x - max_left_extension - 5  # 延伸到标注字体左侧，预留5个CAD单位间距
        table_right_x = drill_positions[-1]['x']  # 标注栏右边界
        
        # 更新高程立柱底部与标注栏连接
        ruler_bottom_y = table_top_y
        
        # 计算每个钻孔在标注栏中的位置
        table_columns = []
        for drill in drill_positions:
            table_columns.append({
                'x': drill['x'],
                'width': cm_to_m(3.0) * scale_factor  # 每个钻孔列宽3cm
            })
        
        # 绘制表格外框
        table_vertices = [
            table_left_x, table_top_y, 0.0,
            table_right_x, table_top_y, 0.0,
            table_right_x, table_bottom_y, 0.0,
            table_left_x, table_bottom_y, 0.0,
            table_left_x, table_top_y, 0.0
        ]
        table_polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, table_vertices)
        table_polyline = model.AddPolyline(table_polyline_vertices)
        table_polyline.Color = 1  # 红色
        # 使用图层线宽，不再直接设置ConstantWidth
        try:
            table_polyline.Layer = "Geotech_LineWidth_05"  # 0.5mm线宽
        except Exception as e:
            # 回退到原图层
            table_polyline.Layer = "Geotech_WenZi"
            logger.warning(f"设置标注栏表格线图层失败: {str(e)}")
        
        # 绘制水平分隔线
        row_height = (table_top_y - table_bottom_y) / 3  # 3行：孔深、孔口高程、钻孔间距
        
        for i in range(1, 4):
            line_y = table_top_y - i * row_height
            line_start = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [table_left_x, line_y, 0])
            line_end = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [table_right_x, line_y, 0])
            h_line = model.AddLine(line_start, line_end)
            h_line.Layer = "Geotech_WenZi"
            h_line.Color = 1  # 红色
        
        # 绘制垂直分隔线
        for col in table_columns:
            line_x = col['x']
            line_start = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [line_x, table_top_y, 0])
            line_end = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [line_x, table_bottom_y, 0])
            v_line = model.AddLine(line_start, line_end)
            v_line.Layer = "Geotech_WenZi"
            v_line.Color = 1  # 红色
        
        # 绘制表头
        headers = ["孔深 (m)", "地下水位 (m)", "钻孔间距 (m)"]
        for i, header in enumerate(headers):
            header_y = table_top_y - (i + 0.5) * row_height
            header_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [table_left_x - cm_to_m(2.0) * scale_factor+20, header_y - 2, 0])
            header_obj = model.AddText(header, header_pt, 5)  # 字体大小5毫米
            header_obj.Layer = "Geotech_WenZi"
            header_obj.Color = 1  # 红色
        
        # 填充表格数据
        for col_idx, drill in enumerate(drill_positions):
            col_x = drill['x']
            
            # 孔深
            depth_text = f"{drill['final_depth']:.2f}"
            depth_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [col_x - 5, table_top_y - 0.5 * row_height - 2, 0])
            depth_obj = model.AddText(depth_text, depth_pt, 4)  # 字体大小4毫米
            depth_obj.Layer = "Geotech_WenZi"
            
            # 稳定水位
            # 检查drill字典中是否有地下水相关数据
            groundwater_elevation = drill.get('groundwater_elevation')
            if groundwater_elevation is None:
                # 尝试从depth_to计算
                if 'groundwater_depth' in drill:
                    groundwater_elevation = drill['elevation'] - drill['groundwater_depth']
                else:
                    groundwater_elevation = drill['elevation']  # 默认使用孔口高程
            
            elevation_text = f"{groundwater_elevation:.2f}"
            elevation_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [col_x - 5, table_top_y - 1.5 * row_height - 2, 0])
            elevation_obj = model.AddText(elevation_text, elevation_pt, 4)  # 字体大小4毫米
            elevation_obj.Layer = "Geotech_WenZi"
            
            # 钻孔间距（只在第二个及以后的钻孔绘制）
            if col_idx > 0:
                prev_drill = drill_positions[col_idx - 1]
                spacing = abs(drill['x'] - prev_drill['x']) / horizontal_scale_factor  # 转换为实际米数
                spacing_text = f"{spacing:.2f}"
                spacing_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [col_x - 5, table_top_y - 2.5 * row_height - 2, 0])
                spacing_obj = model.AddText(spacing_text, spacing_pt, 4)  # 字体大小4毫米
                spacing_obj.Layer = "Geotech_WenZi"
        
        logger.info("底部标注栏绘制完成")
        
        # 5. 绘制左侧立柱
        logger.info("开始绘制左侧立柱...")
        
        # 计算立柱位置
        ruler_x = drill_start_x - cm_to_m(1.5) * scale_factor - 45  # 标尺位置，向左移动45个CAD单位
        
        # 修改：高程立柱宽度设置为5个cad单位
        ruler_left_x = ruler_x - 2.5  # 立柱左边界
        ruler_right_x = ruler_x + 2.5  # 立柱右边界，宽度为5个CAD单位
        
        # 绘制立柱外框
        ruler_top_y = top_margin + (max_elevation - min_elevation) * vertical_scale_factor
        # 修改：高程立柱向下延伸至标注栏顶的位置
        ruler_bottom_y = table_top_y  # 立柱底部与标注栏顶部连接
        
        # 绘制立柱矩形边框
        ruler_vertices = [
            ruler_left_x, ruler_top_y, 0.0,
            ruler_right_x, ruler_top_y, 0.0,
            ruler_right_x, ruler_bottom_y, 0.0,
            ruler_left_x, ruler_bottom_y, 0.0,
            ruler_left_x, ruler_top_y, 0.0
        ]
        ruler_polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, ruler_vertices)
        ruler_polyline = model.AddPolyline(ruler_polyline_vertices)
        ruler_polyline.Color = 1  # 红色
        # 使用图层线宽，不再直接设置ConstantWidth
        try:
            ruler_polyline.Layer = "Geotech_LineWidth_05"  # 0.5mm线宽
        except Exception as e:
            # 回退到原图层
            ruler_polyline.Layer = "Geotech_ZhuZhiBiaoChi"  # 立柱标尺图层
            logger.warning(f"设置立柱标尺线图层失败: {str(e)}")
        
        # 绘制垂直刻度线和高程标注
        # 计算刻度间隔（根据高程范围动态调整）
        elevation_step = 10.0  # 默认10米间隔
        if elevation_range < 50:
            elevation_step = 5.0  # 小于50米用5米间隔
        elif elevation_range < 20:
            elevation_step = 2.0  # 小于20米用2米间隔
        
        # 计算起始和结束高程（向上取整到elevation_step的倍数）
        start_elev = int(max_elevation / elevation_step) * elevation_step
        end_elev = int(min_elevation / elevation_step) * elevation_step
        
        # 绘制刻度线和标注
        current_elev = start_elev
        while current_elev >= end_elev:
            # 计算Y坐标
            y_pos = top_margin + (current_elev - min_elevation) * vertical_scale_factor
            
            # 绘制垂直刻度线
            line_start = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [ruler_left_x, y_pos, 0])
            line_end = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [ruler_right_x, y_pos, 0])
            tick_line = model.AddLine(line_start, line_end)
            tick_line.Layer = "Geotech_ZhuZhiBiaoChi"
            tick_line.Color = 7  # 白色
            
            # 绘制高程标注
            elev_text = f"{current_elev:.0f}"
            text_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [ruler_left_x - cm_to_m(1.0) * scale_factor, y_pos - 2, 0])
            elev_text_obj = model.AddText(elev_text, text_pt, 5)  # 字体大小5毫米
            elev_text_obj.Layer = "Geotech_WenZi"
            elev_text_obj.Alignment = 0  # 左对齐
            
            # 下一个刻度
            current_elev -= elevation_step
        
        # 绘制立柱标题
        title_text = "高程 (m)"
        title_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [ruler_left_x - cm_to_m(2.5) * scale_factor, ruler_top_y + 10, 0])
        title_obj = model.AddText(title_text, title_pt, 6)  # 字体大小6毫米
        title_obj.Layer = "Geotech_WenZi"
        title_obj.Color = 1  # 红色
        
        # 绘制坐标系统说明
        coord_text = "(黄海高程系)"
        coord_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [ruler_left_x - cm_to_m(2.5) * scale_factor, ruler_top_y + 3, 0])
        coord_obj = model.AddText(coord_text, coord_pt, 5)  # 字体大小5毫米
        coord_obj.Layer = "Geotech_WenZi"
        coord_obj.Color = 1  # 红色
        
        logger.info("左侧立柱绘制完成")
        # 7. 绘制地层连线和填充   删除以后代码
        
        
        # 实现动态规划地层匹配函数
        def dynamic_programming_match(drill_strata1, drill_strata2):
            """
            使用动态规划算法匹配两个钻孔的地层
            
            Args:
                drill_strata1: 左侧钻孔的地层列表
                drill_strata2: 右侧钻孔的地层列表
                
            Returns:
                list: 匹配结果列表，每个元素是(s1, s2, action)三元组，
                      s1和s2是匹配的地层，action是'match'、's1_missing'或's2_missing'
            """
            logger.info("开始执行动态规划地层匹配")
            
            m = len(drill_strata1)
            n = len(drill_strata2)
            
            # 初始化DP表，用于存储匹配路径
            dp = [[0] * (n + 1) for _ in range(m + 1)]
            path = [[None] * (n + 1) for _ in range(m + 1)]
            
            # 定义匹配分数计算函数
            def calculate_score(s1, s2):
                """
                计算两个地层的匹配分数
                
                Args:
                    s1: 左侧地层
                    s2: 右侧地层
                    
                Returns:
                    float: 匹配分数，0-1之间
                """
                if not s1 or not s2:
                    return 0.0
                
                # 提取地层名称（去除序号）
                base_s1_name = s1['layer_name'].split('-')[0] if '-' in s1['layer_name'] else s1['layer_name']
                base_s2_name = s2['layer_name'].split('-')[0] if '-' in s2['layer_name'] else s2['layer_name']
                
                # 计算名称匹配分数
                name_score = 0.7 if base_s1_name == base_s2_name else 0
                
                # 计算层位匹配分数
                layer_score = 0.2 if s1['layer_name'] == s2['layer_name'] else 0
                
                # 计算顺序匹配分数
                next_s1_name = drill_strata1[drill_strata1.index(s1)+1]['layer_name'] if drill_strata1.index(s1)+1 < len(drill_strata1) else ""
                next_s2_name = drill_strata2[drill_strata2.index(s2)+1]['layer_name'] if drill_strata2.index(s2)+1 < len(drill_strata2) else ""
                next_base_s1_name = next_s1_name.split('-')[0] if '-' in next_s1_name else next_s1_name
                next_base_s2_name = next_s2_name.split('-')[0] if '-' in next_s2_name else next_s2_name
                order_score = 0.1 if next_base_s1_name == next_base_s2_name else 0
                
                total_score = name_score + layer_score + order_score
                logger.info(f"地层 {s1['layer_name']} 与 {s2['layer_name']} 匹配分数: {total_score:.2f}")
                return total_score
            
            # 初始化DP表的第一行和第一列
            for i in range(1, m + 1):
                dp[i][0] = dp[i-1][0] + 0.5  # 左侧地层缺失，惩罚0.5
                path[i][0] = (i-1, 0, 's1_missing')
            
            for j in range(1, n + 1):
                dp[0][j] = dp[0][j-1] + 0.5  # 右侧地层缺失，惩罚0.5
                path[0][j] = (0, j-1, 's2_missing')
            
            # 填充DP表
            for i in range(1, m + 1):
                for j in range(1, n + 1):
                    s1 = drill_strata1[i-1]
                    s2 = drill_strata2[j-1]
                    
                    # 计算三种可能的路径分数
                    match_score = dp[i-1][j-1] + calculate_score(s1, s2)
                    s1_missing_score = dp[i-1][j] + 0.5  # 左侧地层缺失，惩罚0.5
                    s2_missing_score = dp[i][j-1] + 0.5  # 右侧地层缺失，惩罚0.5
                    
                    # 选择最优路径
                    if match_score >= s1_missing_score and match_score >= s2_missing_score:
                        dp[i][j] = match_score
                        path[i][j] = (i-1, j-1, 'match')
                    elif s1_missing_score >= match_score and s1_missing_score >= s2_missing_score:
                        dp[i][j] = s1_missing_score
                        path[i][j] = (i-1, j, 's1_missing')
                    else:
                        dp[i][j] = s2_missing_score
                        path[i][j] = (i, j-1, 's2_missing')
            
            # 回溯路径，获取匹配结果
            result = []
            i, j = m, n
            
            while i > 0 or j > 0:
                if not path[i][j]:
                    break
                
                prev_i, prev_j, action = path[i][j]
                
                if action == 'match':
                    s1 = drill_strata1[i-1]
                    s2 = drill_strata2[j-1]
                    result.append((s1, s2, action))
                elif action == 's1_missing':
                    s1 = drill_strata1[i-1]
                    result.append((s1, None, action))
                elif action == 's2_missing':
                    s2 = drill_strata2[j-1]
                    result.append((None, s2, action))
                
                i, j = prev_i, prev_j
            
            # 反转结果，使其按照地层顺序排列
            result.reverse()
            
            logger.info(f"动态规划地层匹配完成，匹配结果数量: {len(result)}")
            return result
        
        # 实现处理单侧尖灭的函数
        def handle_unilateral_pinchout(doc, model, left_hole, right_hole, stratum, is_left_to_right, depth_sequence, min_elevation, top_margin, vertical_scale_factor, hatch_mapping):
            """
            处理单侧尖灭（左尖灭或右尖灭）
            
            Args:
                doc: AutoCAD文档对象
                model: AutoCAD模型空间对象
                left_hole: 左侧钻孔数据
                right_hole: 右侧钻孔数据
                stratum: 需要尖灭的地层数据
                is_left_to_right: 是否从左向右尖灭（True: 右侧地层在左侧缺失，向左尖灭；False: 左侧地层在右侧缺失，向右尖灭）
                depth_sequence: 深度序列
                min_elevation: 最小高程
                top_margin: 顶部边距
                vertical_scale_factor: 垂直缩放因子
                hatch_mapping: 填充映射
            """
            logger.info(f"开始处理单侧尖灭: 地层{stratum['stratum_name']}-{stratum['layer_name']}, 尖灭方向: {'左' if is_left_to_right else '右'}")
            
            # 计算钻孔间距
            drill_spacing = abs(right_hole['x'] - left_hole['x'])
            
            # 根据尖灭方向确定尖灭线的起点和终点钻孔
            if is_left_to_right:
                # 从右向左尖灭：右侧地层在左侧缺失
                start_hole = right_hole
                end_hole = left_hole
            else:
                # 从左向右尖灭：左侧地层在右侧缺失
                start_hole = left_hole
                end_hole = right_hole
            
            # 计算尖灭点位置（相邻钻孔间距1/3处）
            taper_distance = drill_spacing / 3
            
            if is_left_to_right:
                # 向左尖灭：尖灭点在右侧钻孔左侧1/3间距处
                taper_x = start_hole['x'] - taper_distance
            else:
                # 向右尖灭：尖灭点在左侧钻孔右侧1/3间距处
                taper_x = start_hole['x'] + taper_distance
            
            # 计算地层的层顶和层底Y坐标
            # 直接使用当前地层的层顶和层底高程，不考虑上下层土层
            top_y = top_margin + (stratum['top_elevation'] - min_elevation) * vertical_scale_factor
            bottom_y = top_margin + (stratum['bottom_elevation'] - min_elevation) * vertical_scale_factor
            
            # 计算尖灭点Y坐标，使两条直线相交于尖灭点
            taper_y = (top_y + bottom_y) / 2
            
            # 绘制尖灭线
            # 层顶到尖灭点的直线
            line1_vertices = [
                start_hole['x'], top_y, 0,
                taper_x, taper_y, 0
            ]
            line1 = model.AddPolyline(win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, line1_vertices))
            line1.Color = 5  # 蓝色
            line1.Linetype = "CONTINUOUS"  # 实线
            try:
                line1.Layer = "Geotech_DiCengLianXian"  # 地层连线图层
                logger.info(f"成功绘制{stratum['stratum_name']}-{stratum['layer_name']}层顶尖灭线")
            except Exception as e:
                logger.warning(f"设置尖灭线上侧图层失败: {str(e)}")
            
            # 层底到尖灭点的直线
            line2_vertices = [
                start_hole['x'], bottom_y, 0,
                taper_x, taper_y, 0
            ]
            line2 = model.AddPolyline(win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, line2_vertices))
            line2.Color = 5  # 蓝色
            line2.Linetype = "CONTINUOUS"  # 实线
            try:
                line2.Layer = "Geotech_DiCengLianXian"  # 地层连线图层
                logger.info(f"成功绘制{stratum['stratum_name']}-{stratum['layer_name']}层底尖灭线")
            except Exception as e:
                logger.warning(f"设置尖灭线下侧图层失败: {str(e)}")
            
            # 在尖灭线处理中添加填充逻辑
            # 计算填充边界点
            fill_points = [
                (start_hole['x'], top_y),
                (taper_x, taper_y),
                (start_hole['x'], bottom_y),
                (start_hole['x'], top_y)  # 闭合
            ]
            
            # 尝试获取填充参数
            hatch_params = None
            # 方式1：尝试使用layer_name匹配
            if stratum['layer_name'] in hatch_mapping:
                hatch_params = hatch_mapping[stratum['layer_name']]
                logger.info(f"通过layer_name={stratum['layer_name']}找到填充参数")
            
            # 方式2：尝试使用stratum_name匹配
            if not hatch_params and stratum['stratum_name'] in hatch_mapping:
                hatch_params = hatch_mapping[stratum['stratum_name']]
                logger.info(f"通过stratum_name={stratum['stratum_name']}找到填充参数")
            
            # 方式3：使用默认填充参数
            if not hatch_params:
                logger.info(f"未找到地层填充参数，使用默认填充参数")
                # 使用默认填充参数，确保每个地层都能被填充
                hatch_params = {
                    "pattern_file": "",  # 空字符串表示使用默认图案
                    "scale": 1.0,
                    "angle": 0.0
                }
            
            # 应用填充
            logger.info(f"准备调用apply_hatch_to_stratum函数，填充参数：{hatch_params}")
            try:
                success = self.apply_hatch_to_stratum(doc, model, stratum['layer_name'], fill_points, hatch_params)
                if success:
                    logger.info(f"成功为尖灭地层{stratum['stratum_name']}-{stratum['layer_name']}应用填充")
                else:
                    logger.warning(f"为尖灭地层{stratum['stratum_name']}-{stratum['layer_name']}应用填充失败")
            except Exception as e:
                logger.error(f"调用apply_hatch_to_stratum函数失败: {str(e)}")
                import traceback
                logger.error(f"填充错误堆栈：{traceback.format_exc()}")
        
        # 跳过重复的数据库查询，使用函数开头的查询结果
        logger.info("跳过重复的数据库查询，使用函数开头的查询结果")
        # 直接使用函数开头查询到的connection_data，不重新查询
        
        # 打印关键信息，确保能够追踪执行流程
        logger.info(f"=== 绘制地层连线和填充关键信息 ===")
        logger.info(f"connection_data内容: {connection_data}")
        logger.info(f"initial_connection_data内容: {initial_connection_data}")
        logger.info(f"是否有连线数据: {bool(connection_data or initial_connection_data)}")
        logger.info(f"connection_data长度: {len(connection_data)}")
        logger.info(f"initial_connection_data长度: {len(initial_connection_data)}")
        logger.info(f"drill_positions长度: {len(drill_positions)}")
        logger.info(f"all_strata_lines长度: {len(all_strata_lines)}")
        logger.info(f"hatch_mapping包含 {len(hatch_mapping)} 个填充映射")
        
        # 按照连线数据或原方法进行连线
        # 如果connection_data被重置，直接使用初始查询结果
        use_database_connections = connection_data or initial_connection_data
        if use_database_connections:
            # 使用初始查询结果，避免被末尾的重复查询覆盖
            if initial_connection_data:
                connection_data = initial_connection_data
                logger.info(f"使用初始查询结果，共 {len(connection_data)} 条数据库连线数据")
            logger.info("=== 开始按照数据库连线数据绘制地层连线 ===")
            logger.info(f"共找到 {len(connection_data)} 条数据库连线数据")
            
            # 构建钻孔位置快速查找字典
            drill_dict = {}
            for drill in drill_positions:
                # 同时使用数据库ID和钻孔编号作为键
                drill_dict[drill['id']] = drill
                if 'code' in drill:
                    drill_dict[drill['code']] = drill
                if 'point_code' in drill:
                    drill_dict[drill['point_code']] = drill
                # 支持字符串和整数类型的钻孔ID
                if isinstance(drill['id'], int):
                    drill_dict[str(drill['id'])] = drill
                else:
                    try:
                        drill_dict[int(drill['id'])] = drill
                    except (ValueError, TypeError):
                        pass
            
            # 构建地层快速查找字典
            stratum_dict = {}
            for drill_idx, drill in enumerate(drill_positions):
                # 使用多种键构建地层查找
                drill_id = drill['id']
                drill_code = drill.get('code') or drill.get('point_code') or str(drill_id)
                stratum_dict[drill_id] = {}
                stratum_dict[drill_code] = {}
                
                if drill_idx < len(all_strata_lines):
                    drill_strata = all_strata_lines[drill_idx]
                    for stratum in drill_strata:
                        stratum_id = stratum['stratum_id']
                        layer_name = stratum['layer_name']
                        stratum_name = stratum['stratum_name']
                        
                        # 为每个地层添加多种查找方式
                        stratum_dict[drill_id][stratum_id] = {
                            'top_elev': stratum['top_elevation'],
                            'bottom_elev': stratum['bottom_elevation'],
                            'layer_name': layer_name,
                            'stratum_name': stratum_name
                        }
                        stratum_dict[drill_code][stratum_id] = {
                            'top_elev': stratum['top_elevation'],
                            'bottom_elev': stratum['bottom_elevation'],
                            'layer_name': layer_name,
                            'stratum_name': stratum_name
                        }
                        stratum_dict[drill_id][layer_name] = {
                            'top_elev': stratum['top_elevation'],
                            'bottom_elev': stratum['bottom_elevation'],
                            'layer_name': layer_name,
                            'stratum_name': stratum_name
                        }
                        stratum_dict[drill_code][layer_name] = {
                            'top_elev': stratum['top_elevation'],
                            'bottom_elev': stratum['bottom_elevation'],
                            'layer_name': layer_name,
                            'stratum_name': stratum_name
                        }
                        stratum_dict[drill_id][stratum_name] = {
                            'top_elev': stratum['top_elevation'],
                            'bottom_elev': stratum['bottom_elevation'],
                            'layer_name': layer_name,
                            'stratum_name': stratum_name
                        }
                        stratum_dict[drill_code][stratum_name] = {
                            'top_elev': stratum['top_elevation'],
                            'bottom_elev': stratum['bottom_elevation'],
                            'layer_name': layer_name,
                            'stratum_name': stratum_name
                        }
            
            # 构建比例尺参数
            scale_params = {
                'h_scale': horizontal_scale_factor,  # 水平比例尺因子（单位/米）
                'v_scale': vertical_scale_factor,  # 垂直比例尺因子（单位/米）
                'margin': top_margin,  # 边距
                'max_elevation': max_elevation,  # 最大高程
                'min_elevation': min_elevation,  # 最小高程
                'project_id': project_id,  # 添加project_id
                'profile_id': profile_id  # 添加profile_id
            }
            
            # 调用新函数，在CAD中使用同样的方法连接地层线
            logger.info("调用新函数draw_autocad_lines_from_connections绘制地层连线")
            self.draw_autocad_lines_from_connections(doc, model, use_database_connections, drill_dict, stratum_dict, scale_params, hatch_mapping)
            
            # 新函数已经完成了地层连线绘制，但是还需要执行后续的图案填充等步骤
            logger.info("新函数已完成地层连线绘制，继续执行后续步骤")
            # 不再提前返回，继续执行后续步骤
            # return True
        else:
            # 尝试从数据库加载地层连线数据
            logger.info("尝试从数据库加载地层连线数据")
            try:
                # 获取profile_id
                profile_id = profile_info.get('profile_id') or profile_data.get('profile_id')
                if profile_id:
                    # 调用新函数加载地层连线数据，添加project_id参数
                    connections = self.load_stratum_connections_from_db(profile_id, project_id)
                    if connections:
                        logger.info(f"成功从数据库加载 {len(connections)} 条地层连线数据")
                        # 构建钻孔位置快速查找字典
                        drill_dict = {}
                        for drill in drill_positions:
                            # 同时使用数据库ID和钻孔编号作为键
                            drill_dict[drill['id']] = drill
                            if 'code' in drill:
                                drill_dict[drill['code']] = drill
                            if 'point_code' in drill:
                                drill_dict[drill['point_code']] = drill
                            # 支持字符串和整数类型的钻孔ID
                            if isinstance(drill['id'], int):
                                drill_dict[str(drill['id'])] = drill
                            else:
                                try:
                                    drill_dict[int(drill['id'])] = drill
                                except (ValueError, TypeError):
                                    pass
                        
                        # 构建地层快速查找字典
                        stratum_dict = {}
                        for drill_idx, drill in enumerate(drill_positions):
                            # 使用多种键构建地层查找
                            drill_id = drill['id']
                            drill_code = drill.get('code') or drill.get('point_code') or str(drill_id)
                            stratum_dict[drill_id] = {}
                            stratum_dict[drill_code] = {}
                            
                            if drill_idx < len(all_strata_lines):
                                drill_strata = all_strata_lines[drill_idx]
                                for stratum in drill_strata:
                                    stratum_id = stratum['stratum_id']
                                    layer_name = stratum['layer_name']
                                    stratum_name = stratum['stratum_name']
                                    
                                    # 为每个地层添加多种查找方式
                                    stratum_dict[drill_id][stratum_id] = {
                                        'top_elev': stratum['top_elevation'],
                                        'bottom_elev': stratum['bottom_elevation'],
                                        'layer_name': layer_name,
                                        'stratum_name': stratum_name
                                    }
                                    stratum_dict[drill_code][stratum_id] = {
                                        'top_elev': stratum['top_elevation'],
                                        'bottom_elev': stratum['bottom_elevation'],
                                        'layer_name': layer_name,
                                        'stratum_name': stratum_name
                                    }
                                    stratum_dict[drill_id][layer_name] = {
                                        'top_elev': stratum['top_elevation'],
                                        'bottom_elev': stratum['bottom_elevation'],
                                        'layer_name': layer_name,
                                        'stratum_name': stratum_name
                                    }
                                    stratum_dict[drill_code][layer_name] = {
                                        'top_elev': stratum['top_elevation'],
                                        'bottom_elev': stratum['bottom_elevation'],
                                        'layer_name': layer_name,
                                        'stratum_name': stratum_name
                                    }
                                    stratum_dict[drill_id][stratum_name] = {
                                        'top_elev': stratum['top_elevation'],
                                        'bottom_elev': stratum['bottom_elevation'],
                                        'layer_name': layer_name,
                                        'stratum_name': stratum_name
                                    }
                                    stratum_dict[drill_code][stratum_name] = {
                                        'top_elev': stratum['top_elevation'],
                                        'bottom_elev': stratum['bottom_elevation'],
                                        'layer_name': layer_name,
                                        'stratum_name': stratum_name
                                    }
                        
                        # 构建比例尺参数
                        scale_params = {
                            'h_scale': horizontal_scale,  # 水平比例尺
                            'v_scale': vertical_scale,  # 垂直比例尺
                            'margin': top_margin,  # 边距
                            'max_elevation': max_elevation  # 最大高程
                        }
                        
                        # 调用新函数绘制地层连线
                        logger.info("调用新函数draw_autocad_lines_from_connections绘制地层连线")
                        self.draw_autocad_lines_from_connections(doc, model, connections, drill_dict, stratum_dict, scale_params, hatch_mapping)
                        # 新函数已经完成了地层连线绘制，继续执行后续步骤
                        logger.info("新函数已完成地层连线绘制，继续执行后续步骤")  
                        # 不再提前返回，继续执行后续步骤
                        # return True
                    else:
                        logger.info("数据库中没有找到该剖面线的地层连线数据")
                else:
                    logger.warning("无法获取剖面线ID，无法加载地层连线数据")
            except Exception as e:
                logger.error(f"加载地层连线数据失败: {str(e)}")
                import traceback
                logger.error(f"错误堆栈: {traceback.format_exc()}")
            
            # 原有连线绘制逻辑已删除，仅保留新的连线绘制逻辑
            logger.info("原有连线绘制逻辑已删除，仅保留新的连线绘制逻辑")
            # 继续执行后续步骤
            
            # 这里需要实现按照数据库连线数据绘制连线的逻辑
            # 首先需要将钻孔位置和地层数据与连线数据关联
            drill_dict = {}
            for drill in drill_positions:
                # 同时使用数据库ID和钻孔编号作为键
                drill_dict[drill['id']] = drill
                
                # 支持point_code字段（钻孔编号）
                if 'point_code' in drill:
                    drill_dict[drill['point_code']] = drill
                
                # 支持code字段（钻孔编号）
                if 'code' in drill:
                    drill_dict[drill['code']] = drill
                
                # 确保钻孔编号在drill_dict中
                drill_code = drill.get('code') or drill.get('point_code')
                if drill_code:
                    drill_dict[drill_code] = drill
                    logger.info(f"添加钻孔编号到drill_dict: {drill_code} -> drill_id: {drill['id']}")
                
                # 同时支持字符串和整数类型的钻孔ID
                if isinstance(drill['id'], int):
                    drill_dict[str(drill['id'])] = drill
                else:
                    try:
                        drill_dict[int(drill['id'])] = drill
                    except (ValueError, TypeError):
                        pass
            
            # 调试：打印drill_dict的键
            logger.info(f"drill_dict包含的键: {list(drill_dict.keys())}")
            
            # 构建地层快速查找字典，参考剖面图窗口的实现方式
            logger.info("构建地层快速查找字典...")
            stratum_dict = {}
            for drill_idx, drill in enumerate(drill_positions):
                # 使用钻孔编号作为键
                drill_code = drill.get('point_code') or drill.get('code') or str(drill['id'])
                stratum_dict[drill_code] = {}
                drill_strata = all_strata_lines[drill_idx]
                for stratum in drill_strata:
                    # 为每个地层ID、层名称、地层名称创建索引
                    stratum_dict[drill_code][stratum['stratum_id']] = stratum
                    stratum_dict[drill_code][stratum['layer_name']] = stratum
                    stratum_dict[drill_code][stratum['stratum_name']] = stratum
                    # 也可以添加复合键
                    composite_key = f"{stratum['stratum_name']}_{stratum['layer_name']}"
                    stratum_dict[drill_code][composite_key] = stratum
            logger.info(f"地层快速查找字典构建完成，包含 {len(stratum_dict)} 个钻孔的地层数据")
            
            # 绘制连线
            logger.info(f"开始遍历连线数据，共 {len(connection_data)} 条")
            for i, connection in enumerate(connection_data):
                try:
                    logger.info(f"处理连线 {i+1}/{len(connection_data)}")
                    logger.info(f"连线数据内容: {connection}")
                    
                    # 获取连线的起点和终点钻孔
                    drill_from_id = connection.get('drill_from_id')
                    drill_to_id = connection.get('drill_to_id')
                    
                    logger.info(f"处理连线：drill_from_id={drill_from_id}, drill_to_id={drill_to_id}, stratum_id={connection.get('stratum_id')}")
                    logger.info(f"drill_dict包含的键：{list(drill_dict.keys())}")
                    
                    if drill_from_id and drill_to_id:
                        # 双边连线
                        # 确保使用正确的类型查找，支持字符串和整数类型
                        drill_from = None
                        drill_to = None
                        
                        # 尝试直接查找
                        if drill_from_id in drill_dict:
                            drill_from = drill_dict[drill_from_id]
                        elif isinstance(drill_from_id, str):
                            # 尝试转换为整数查找
                            try:
                                drill_from = drill_dict[int(drill_from_id)]
                            except (ValueError, TypeError, KeyError):
                                pass
                        elif isinstance(drill_from_id, int):
                            # 尝试转换为字符串查找
                            try:
                                drill_from = drill_dict[str(drill_from_id)]
                            except (KeyError):
                                pass
                        
                        # 对drill_to_id执行相同的查找逻辑
                        if drill_to_id in drill_dict:
                            drill_to = drill_dict[drill_to_id]
                        elif isinstance(drill_to_id, str):
                            try:
                                drill_to = drill_dict[int(drill_to_id)]
                            except (ValueError, TypeError, KeyError):
                                pass
                        elif isinstance(drill_to_id, int):
                            try:
                                drill_to = drill_dict[str(drill_to_id)]
                            except (KeyError):
                                pass
                        
                        if drill_from and drill_to:
                            
                            # 根据from_type和to_type确定连线位置
                            from_type = connection.get('from_type', 'top')
                            to_type = connection.get('to_type', 'top')
                            
                            # 获取对应地层
                            stratum_id = connection.get('stratum_id')
                            
                            # 查找对应的地层
                            from_stratum = None
                            to_stratum = None
                            # 获取连线数据中的层底埋深（stratum_order和stratum_order2现在存储的是bottom_depth）
                            bottom_depth_from = connection.get('stratum_order', 1)
                            bottom_depth_to = connection.get('stratum_order2', 1)  # 使用stratum_order2匹配右侧孔的层底埋深
                            
                            # 遍历所有钻孔，查找匹配的地层
                            for drill_idx, drill in enumerate(drill_positions):
                                # 获取当前钻孔的所有地层
                                drill_strata = all_strata_lines[drill_idx]
                                
                                # 确保比较时类型一致
                                # 使用钻孔编号（point_code或code）而不是数据库ID进行匹配
                                current_drill_code = drill.get('point_code') or drill.get('code') or str(drill['id'])
                                drill_from_id_str = str(drill_from_id)
                                drill_to_id_str = str(drill_to_id)
                                
                                if current_drill_code == drill_from_id_str:
                                    # 查找起始钻孔的地层
                                    for stratum in drill_strata:
                                        # 只使用严格的精确匹配，与剖面图窗口保持一致
                                        if stratum['stratum_id'] == stratum_id:
                                            # 检查层底埋深是否匹配（允许小误差）
                                            if abs(stratum.get('bottom_depth', 0) - bottom_depth_from) < 0.1:
                                                from_stratum = stratum
                                                break
                                elif current_drill_code == drill_to_id_str:
                                    # 查找目标钻孔的地层
                                    for stratum in drill_strata:
                                        # 只使用严格的精确匹配，与剖面图窗口保持一致
                                        if stratum['stratum_id'] == stratum_id:
                                            # 检查层底埋深是否匹配（允许小误差）
                                            if abs(stratum.get('bottom_depth', 0) - bottom_depth_to) < 0.1:
                                                to_stratum = stratum
                                                break
                                
                                if from_stratum and to_stratum:
                                    break
                            
                            # 移除模糊匹配逻辑，只使用严格的精确匹配，与剖面图窗口保持一致
                                                    
                            if from_stratum and to_stratum:
                                # 根据连接类型绘制连线，完全复制剖面图窗口逻辑
                                connection_type = connection.get('connection_type')
                                
                                logger.info(f"根据连接类型{connection_type}绘制连线")
                                
                                # 计算连线的起点和终点坐标
                                if connection_type in ['bottom_to_top']:
                                    # 连接第一个地层柱的层底和第二个地层柱的层顶
                                    from_y = from_stratum['bottom_y']
                                    to_y = to_stratum['top_y']
                                elif connection_type in ['top_to_bottom']:
                                    # 连接第一个地层柱的层顶和第二个地层柱的层底
                                    from_y = from_stratum['top_y']
                                    to_y = to_stratum['bottom_y']
                                elif connection_type in ['top_to_top']:
                                    # 连接第一个地层柱的层顶和第二个地层柱的层顶
                                    from_y = from_stratum['top_y']
                                    to_y = to_stratum['top_y']
                                elif connection_type in ['bottom_to_bottom']:
                                    # 连接第一个地层柱的层底和第二个地层柱的层底
                                    from_y = from_stratum['bottom_y']
                                    to_y = to_stratum['bottom_y']
                                else:
                                    # 默认使用from_type和to_type确定连线位置
                                    if from_type == 'top':
                                        from_y = from_stratum['top_y']
                                    else:
                                        from_y = from_stratum['bottom_y']
                                    
                                    if to_type == 'top':
                                        to_y = to_stratum['top_y']
                                    else:
                                        to_y = to_stratum['bottom_y']
                                
                                # 绘制连线 - 使用Polyline支持线宽
                                line_vertices = [
                                    drill_from['x'], from_y, 0,
                                    drill_to['x'], to_y, 0
                                ]
                                logger.info(f"绘制{connection_type}连线：从({drill_from['x']}, {from_y})到({drill_to['x']}, {to_y})")
                                stratum_line = model.AddPolyline(win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, line_vertices))
                                
                                # 设置连线的基本属性，确保可见
                                stratum_line.Color = 5  # 设置为蓝色，与剖面图窗口一致
                                stratum_line.Linetype = "CONTINUOUS"  # 实线
                                
                                # 尝试设置图层，失败后使用默认图层
                                try:
                                    stratum_line.Layer = "Geotech_DiCengLianXian"  # 地层连线图层
                                    logger.info("成功设置图层为Geotech_DiCengLianXian")
                                    # 线宽通过图层设置，不再直接设置
                                except Exception as e:
                                    logger.warning(f"设置地层连线图层失败，使用默认图层: {str(e)}")
                                
                                # 在连线中间添加编号标注
                                # 计算连线中点坐标
                                mid_x = (drill_from['x'] + drill_to['x']) / 2
                                mid_y = (from_y + to_y) / 2
                                
                                # 使用带圈数字作为编号，如①、②、③
                                # Python中可以使用Unicode编码表示带圈数字
                                circle_numbers = [
                                    '①', '②', '③', '④', '⑤', '⑥', '⑦', '⑧', '⑨', '⑩',
                                    '⑪', '⑫', '⑬', '⑭', '⑮', '⑯', '⑰', '⑱', '⑲', '⑳'
                                ]
                                # 超出20个的话，使用普通数字加括号
                                if i < len(circle_numbers):
                                    number_text = circle_numbers[i]
                                else:
                                    number_text = f'({i+1})'
                                
                                # 创建文本标注
                                text_point = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [mid_x, mid_y + 5, 0])  # 向上偏移5个单位，避免重叠
                                text = model.AddText(number_text, text_point, 5)  # 字体大小5毫米
                                
                                # 设置文本属性
                                text.Color = 1  # 红色，醒目
                                text.Layer = "Geotech_WenZi"  # 文字图层
                                text.Alignment = 0  # 左对齐，AutoCAD会自动居中
                                
                                logger.info(f"已在连线{number_text}中间添加编号标注")
                        else:
                            logger.warning(f"钻孔ID {drill_from_id}或{drill_to_id}未找到")
                    else:
                        # 尖灭线（只有drill_from_id，没有drill_to_id）
                        drill_from = None
                        
                        # 尝试直接查找
                        if drill_from_id in drill_dict:
                            drill_from = drill_dict[drill_from_id]
                        elif isinstance(drill_from_id, str):
                            # 尝试转换为整数查找
                            try:
                                drill_from = drill_dict[int(drill_from_id)]
                            except (ValueError, TypeError, KeyError):
                                pass
                        elif isinstance(drill_from_id, int):
                            # 尝试转换为字符串查找
                            try:
                                drill_from = drill_dict[str(drill_from_id)]
                            except (KeyError):
                                pass
                        
                        if drill_from:
                            connection_type = connection.get('connection_type')
                            
                            # 查找对应的地层
                            stratum_id = connection.get('stratum_id')
                            from_stratum = None
                            
                            for drill in drill_positions:
                                # 使用钻孔编号（point_code或code）匹配，而不是数据库ID
                                drill_code = drill.get('point_code') or drill.get('code') or str(drill['id'])
                                if drill_code == drill_from_id:
                                    drill_idx = drill_positions.index(drill)
                                    for stratum in all_strata_lines[drill_idx]:
                                        # 只使用严格的精确匹配，与剖面图窗口保持一致
                                        if stratum['stratum_id'] == stratum_id:
                                            # 检查层底埋深是否匹配（允许小误差）
                                            if abs(stratum.get('bottom_depth', 0) - stratum_order) < 0.1:
                                                from_stratum = stratum
                                                break
                                    break
                            
                            if from_stratum:
                                # 绘制尖灭线
                                # 考虑上层土层和下层土层，而不是简单的图层
                                logger.info(f"开始绘制尖灭线，考虑上层和下层土层")
                                
                                # 获取当前地层在钻孔中的索引
                                drill_idx = drill_positions.index(drill_from)
                                current_strata = all_strata_lines[drill_idx]
                                stratum_idx = -1
                                
                                # 查找当前地层在列表中的索引
                                for i, s in enumerate(current_strata):
                                    if s == from_stratum:
                                        stratum_idx = i
                                        break
                                
                                # 绘制尖灭线
                                # 按该层层顶和层底分别绘制一条直线到左侧或右侧，相邻两个钻孔间距1/3相交
                                top_x = drill_from['x']
                                bottom_x = drill_from['x']
                                
                                # 直接使用当前地层的层顶，不考虑上层土层
                                top_y = from_stratum['top_y']
                                logger.info(f"使用当前地层的层顶 {top_y} 绘制尖灭线")
                                
                                # 直接使用当前地层的层底，不考虑下层土层
                                bottom_y = from_stratum['bottom_y']
                                logger.info(f"使用当前地层的层底 {bottom_y} 绘制尖灭线")
                                
                                # 计算相邻钻孔间距
                                adjacent_drill = None
                                min_distance = float('inf')
                                drill_spacing = 30  # 默认间距
                                
                                # 查找相邻钻孔
                                for drill in drill_positions:
                                    if drill['id'] != drill_from['id']:
                                        distance = abs(drill['x'] - drill_from['x'])
                                        if distance < min_distance:
                                            min_distance = distance
                                            adjacent_drill = drill
                                
                                # 使用找到的相邻钻孔间距，否则使用默认值
                                if adjacent_drill:
                                    drill_spacing = min_distance
                                
                                # 计算相交点位置（相邻钻孔间距的1/3）
                                intersection_distance = drill_spacing / 3
                                
                                if connection_type == 'left_taper':
                                    # 左尖灭 - 向左延伸1/3间距
                                    taper_x = drill_from['x'] - intersection_distance
                                    logger.info(f"绘制左尖灭线，相邻钻孔间距: {drill_spacing:.2f}, 延伸距离: {intersection_distance:.2f}")
                                else:
                                    # 右尖灭 - 向右延伸1/3间距
                                    taper_x = drill_from['x'] + intersection_distance
                                    logger.info(f"绘制右尖灭线，相邻钻孔间距: {drill_spacing:.2f}, 延伸距离: {intersection_distance:.2f}")
                                
                                # 绘制尖灭线 - 使用Polyline支持线宽
                                # 上侧边线
                                # 计算尖灭点Y坐标，使两条直线在1/3间距端点相交
                                taper_y = (top_y + bottom_y) / 2
                                
                                # 层顶到尖灭点的直线
                                line1_vertices = [
                                    top_x, top_y, 0,
                                    taper_x, taper_y, 0
                                ]
                                line1 = model.AddPolyline(win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, line1_vertices))
                                line1.Color = 5  # 蓝色，与剖面图窗口一致
                                line1.Linetype = "CONTINUOUS"  # 实线
                                # 直接设置为地层连线图层
                                try:
                                    line1.Layer = "Geotech_DiCengLianXian"  # 地层连线图层
                                    logger.info("成功设置尖灭线上侧图层为Geotech_DiCengLianXian")
                                except Exception as e:
                                    logger.warning(f"设置尖灭线上侧图层失败，使用默认图层: {str(e)}")
                                
                                # 层底到尖灭点的直线
                                line2_vertices = [
                                    bottom_x, bottom_y, 0,
                                    taper_x, taper_y, 0
                                ]
                                line2 = model.AddPolyline(win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, line2_vertices))
                                line2.Color = 5  # 蓝色，与剖面图窗口一致
                                line2.Linetype = "CONTINUOUS"  # 实线
                                # 直接设置为地层连线图层
                                try:
                                    line2.Layer = "Geotech_DiCengLianXian"  # 地层连线图层
                                    logger.info("成功设置尖灭线下侧图层为Geotech_DiCengLianXian")
                                except Exception as e:
                                    logger.warning(f"设置尖灭线下侧图层失败，使用默认图层: {str(e)}")
                except Exception as e:
                    logger.error(f"绘制地层连线失败: {str(e)}")
            
            logger.info("按照数据库连线数据绘制地层连线完成")
            logger.info("开始进行数据库连线数据的地层图案填充...")
            
            # 创建图层，用于分离主层和透镜体填充，防止覆盖
            try:
                if "Geotech_ZhuCeng_TianChong" not in [layer.Name for layer in doc.Layers]:
                    zhu_ceng_layer = doc.Layers.Add("Geotech_ZhuCeng_TianChong")
                    zhu_ceng_layer.Color = 1  # 红色
                if "Geotech_TouJingTi_TianChong" not in [layer.Name for layer in doc.Layers]:
                    tou_jing_ti_layer = doc.Layers.Add("Geotech_TouJingTi_TianChong")
                    tou_jing_ti_layer.Color = 2  # 黄色
            except Exception as e:
                logger.warning(f"创建填充图层失败: {str(e)}")
            
            # 按照地层进行分组，收集每个地层的所有连线
            stratum_connections = {}
            for connection in connection_data:
                stratum_id = connection.get('stratum_id')
                if stratum_id not in stratum_connections:
                    stratum_connections[stratum_id] = []
                stratum_connections[stratum_id].append(connection)
            
            # 为每个地层绘制填充
            for stratum_id, connections in stratum_connections.items():
                logger.info(f"处理地层 {stratum_id} 的图案填充")
                
                # 查找所有相关的钻孔和地层数据
                related_drills = set()
                for connection in connections:
                    drill_from_id = connection.get('drill_from_id')
                    drill_to_id = connection.get('drill_to_id')
                    if drill_from_id:
                        related_drills.add(str(drill_from_id))
                    if drill_to_id:
                        related_drills.add(str(drill_to_id))
                
                # 将钻孔按x坐标排序，使用钻孔编号匹配，而不是数据库ID
                sorted_drills = []
                for drill in drill_positions:
                    # 获取钻孔编号（point_code或code）
                    drill_code = drill.get('point_code') or drill.get('code')
                    # 检查钻孔编号是否在related_drills中
                    if drill_code in related_drills:
                        sorted_drills.append(drill)
                # 按x坐标排序，先过滤掉缺少x坐标的钻孔
                sorted_drills = [drill for drill in sorted_drills if 'x' in drill]
                if len(sorted_drills) < 2:
                    logger.warning(f"地层 {stratum_id} 相关钻孔不足2个，跳过填充")
                    continue
                sorted_drills.sort(key=lambda x: x['x'])
                
                if len(sorted_drills) < 2:
                    logger.warning(f"地层 {stratum_id} 相关钻孔不足2个，跳过填充")
                    continue
                
                # 获取每个钻孔中对应的地层数据
                stratum_data = {}
                for drill_idx, drill in enumerate(drill_positions):
                    # 使用钻孔编号（point_code或code）作为键
                    drill_code = drill.get('point_code') or drill.get('code')
                    if drill_code in related_drills:
                        # 尝试从快速查找字典中获取地层
                        if drill_code in stratum_dict:
                            # 尝试直接匹配
                            if stratum_id in stratum_dict[drill_code]:
                                stratum_data[drill_code] = stratum_dict[drill_code][stratum_id]
                            else:
                                # 尝试更灵活的匹配
                                for s_id, stratum in stratum_dict[drill_code].items():
                                    if stratum_id in s_id or \
                                       stratum['layer_name'] in stratum_id or \
                                       stratum['stratum_name'] in stratum_id:
                                        stratum_data[drill_code] = stratum
                                        break
                        else:
                            # 传统查找方式作为备选
                            for stratum in all_strata_lines[drill_idx]:
                                # 尝试多种匹配方式
                                if (
                                    stratum['stratum_id'] == stratum_id or
                                    stratum['layer_name'] == stratum_id or
                                    stratum['stratum_name'] == stratum_id or
                                    f"{stratum['stratum_name']}-{stratum['layer_name']}" == stratum_id or
                                    stratum_id in stratum['stratum_id'] or
                                    stratum['layer_name'] in stratum_id
                                ):
                                    stratum_data[drill_code] = stratum
                                    break
                
                if len(stratum_data) < 2:
                    logger.warning(f"地层 {stratum_id} 相关地层数据不足2个，跳过填充")
                    continue
                
                # 计算闭合区域并填充
                try:
                    # 遍历相邻钻孔，绘制填充
                    for i in range(len(sorted_drills) - 1):
                        current_drill = sorted_drills[i]
                        next_drill = sorted_drills[i + 1]
                        
                        # 使用钻孔编号（point_code或code）作为键
                        current_drill_code = current_drill.get('point_code') or current_drill.get('code')
                        next_drill_code = next_drill.get('point_code') or next_drill.get('code')
                            
                        if current_drill_code in stratum_data and next_drill_code in stratum_data:
                            current_stratum = stratum_data[current_drill_code]
                            next_stratum = stratum_data[next_drill_code]
                            
                            # 获取填充方式
                            fill_mode = 0  # 默认满填充
                            # 尝试获取填充方式设置
                            try:
                                # 从ProfileMapModule实例获取填充方式设置
                                if hasattr(self, 'fill_button_group'):
                                    fill_mode = self.fill_button_group.checkedId()
                            except Exception as e:
                                logger.warning(f"获取填充方式失败，使用默认满填充: {str(e)}")
                                fill_mode = 0
                            
                            # 根据填充方式计算边界点
                            if fill_mode == 1:  # 钻孔两侧各50个单位宽度填充
                                logger.info(f"使用钻孔两侧填充方式，填充范围：钻孔两侧各50个单位")
                                
                                # 计算钻孔两侧边界
                                drill_center_x = current_drill['x']
                                next_drill_center_x = next_drill['x']
                                
                                # 左侧钻孔的左右边界
                                left_drill_left = drill_center_x - 50
                                left_drill_right = drill_center_x + 50
                                
                                # 右侧钻孔的左右边界
                                right_drill_left = next_drill_center_x - 50
                                right_drill_right = next_drill_center_x + 50
                                
                                # 构建边界点，只填充钻孔两侧50个单位范围
                                boundary_points = [
                                    # 左侧钻孔的左侧边界
                                    (left_drill_left, current_stratum['top_y']),
                                    (left_drill_right, current_stratum['top_y']),
                                    (right_drill_left, next_stratum['top_y']),
                                    (right_drill_left, next_stratum['bottom_y']),
                                    (left_drill_right, current_stratum['bottom_y']),
                                    (left_drill_left, current_stratum['bottom_y']),
                                    (left_drill_left, current_stratum['top_y'])  # 闭合
                                ]
                            else:  # 满填充，全部地层进行填充
                                logger.info(f"使用满填充方式，填充全部地层")
                                # 计算完整边界点
                                boundary_points = [
                                    (current_drill['x'], current_stratum['top_y']),
                                    (next_drill['x'], next_stratum['top_y']),
                                    (next_drill['x'], next_stratum['bottom_y']),
                                    (current_drill['x'], current_stratum['bottom_y']),
                                    (current_drill['x'], current_stratum['top_y'])  # 闭合
                                ]
                            
                            # 获取填充参数，添加更详细的日志
                            logger.info(f"   开始获取地层填充参数，地层ID：{stratum_id}")
                            logger.info(f"   当前stratum_data包含 {len(stratum_data)} 个钻孔地层数据")
                            logger.info(f"   当前hatch_mapping包含 {len(hatch_mapping)} 个映射项")
                            
                            # 尝试多种匹配方式获取填充参数
                            hatch_params = None
                            
                            # 方式1：尝试直接使用stratum_id匹配
                            if stratum_id in hatch_mapping:
                                hatch_params = hatch_mapping[stratum_id]
                                logger.info(f"   通过stratum_id={stratum_id}找到填充参数")
                            
                            # 方式2：尝试使用layer_name匹配
                            if not hatch_params:
                                for drill_code, stratum in stratum_data.items():
                                    if stratum['layer_name'] in hatch_mapping:
                                        hatch_params = hatch_mapping[stratum['layer_name']]
                                        logger.info(f"   通过layer_name={stratum['layer_name']}找到填充参数")
                                        break
                            
                            # 方式3：尝试使用stratum_name匹配
                            if not hatch_params:
                                for drill_code, stratum in stratum_data.items():
                                    if stratum['stratum_name'] in hatch_mapping:
                                        hatch_params = hatch_mapping[stratum['stratum_name']]
                                        logger.info(f"   通过stratum_name={stratum['stratum_name']}找到填充参数")
                                        break
                            
                            # 方式4：如果没有找到填充参数，使用默认填充参数
                            if not hatch_params:
                                logger.info(f"   未找到地层 {stratum_id} 的填充参数，使用默认填充参数")
                                # 使用默认填充参数，确保每个地层都能被填充
                                hatch_params = {
                                    "pattern_file": "",  # 空字符串表示使用默认图案
                                    "scale": 1.0,
                                    "angle": 0.0
                                }
                            
                            # 执行验证
            if self.validate_fill_boundary(stratum_id, connections, stratum_data):
                # 调用填充函数
                logger.info(f"   准备调用apply_hatch_to_stratum函数，填充参数：{hatch_params}")
                try:
                    success = self.apply_hatch_to_stratum(doc, model, stratum_id, boundary_points, hatch_params)
                    if success:
                        logger.info(f"   成功为地层 {stratum_id} 应用填充")
                    else:
                        logger.warning(f"   为地层 {stratum_id} 应用填充失败")
                except Exception as e:
                    logger.error(f"   调用apply_hatch_to_stratum函数失败: {str(e)}")
                    import traceback
                    logger.error(f"   填充错误堆栈：{traceback.format_exc()}")
            else:
                logger.warning(f"   跳过填充：地层 {stratum_id} 未通过边界验证")
            
            logger.info("数据库连线数据的地层图案填充完成")
            logger.info("=== 数据库连线处理流程完成 ===")
            logger.info(f"connection_data内容: {connection_data}")
            logger.info(f"initial_connection_data内容: {initial_connection_data}")


            # 数据库连线处理完成，跳过原方法绘制的地层连线逻辑
            # 但继续执行图案填充和其他逻辑
            logger.info("跳过原方法的地层连线绘制，继续执行图案填充")

        logger.info(f"=== 检查是否跳过原方法绘制 ===")
        logger.info(f"是否有数据库连线数据: {bool(connection_data or initial_connection_data)}")
        logger.info(f"原方法绘制循环将{'' if (connection_data or initial_connection_data) else '不'}被跳过")
        
        for drill_pair_idx in range(len(drill_positions) - 1):
            # 如果有数据库连线数据，跳过原方法的绘制逻辑
            if connection_data or initial_connection_data:
                logger.info(f"跳过原方法绘制循环，drill_pair_idx={drill_pair_idx}")
                continue
            # 恢复原始地层数据，确保每次处理钻孔对时都使用原始数据
            all_strata_lines = [strata.copy() for strata in original_all_strata_lines]
            
            # 获取当前钻孔对
            left_hole_idx = drill_pair_idx  # 左侧孔索引
            right_hole_idx = drill_pair_idx + 1  # 右侧孔索引
            
            left_hole = drill_positions[left_hole_idx]  # 左侧孔
            right_hole = drill_positions[right_hole_idx]  # 右侧孔
            
            logger.info(f"处理钻孔对: {left_hole['code']}（左） - {right_hole['code']}（右）")
            
            # 获取当前钻孔对的地层数据
            left_strata = all_strata_lines[left_hole_idx].copy()  # 左侧孔地层（原始数据）
            right_strata = all_strata_lines[right_hole_idx].copy()  # 右侧孔地层（原始数据）
            
            logger.info(f"处理钻孔对: {left_hole['code']}（左） - {right_hole['code']}（右）")
        
        # 方法结尾，确保返回True
        logger.info("draw_profile_directly方法执行完成")
        return True
