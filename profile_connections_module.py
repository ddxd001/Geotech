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
from typing import List, Optional, Dict, Any
import numpy as np

# 导入地层连线一致性检查模块
from stratum_connection_consistency import StratumConnectionConsistency, StratumOrderConsistencyChecker

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

logger = logging.getLogger(__name__)

# 从profile_module.py导入必要的类和函数
from .profile_module import InteractiveProfileScene, InteractiveProfileView, ProfileMapModule

# 扩展InteractiveProfileScene类，添加load_lines_from_connections方法的完整实现
class ExtendedInteractiveProfileScene(InteractiveProfileScene):
    """
    扩展的交互式剖面图场景，添加完整的load_lines_from_connections方法
    """
    def load_lines_from_connections(self, connections):
        """
        根据保存的地层连接关系重新绘制连线
        
        Args:
            connections: 从数据库加载的连接数据
        """
        for conn in connections:
            # 处理字典类型的结果
            if isinstance(conn, dict):
                project_id = conn.get('project_id')
                profile_id = conn.get('profile_id')
                stratum_id = conn.get('stratum_id')
                stratum2_id = conn.get('stratum2_id', stratum_id)  # 获取右侧地层ID
                stratum_order = conn.get('stratum_order', 1)
                stratum_order2 = conn.get('stratum_order2', 1)
                drill_from_id = conn.get('drill_from_id')
                drill_to_id = conn.get('drill_to_id')
                from_type = conn.get('from_type')
                to_type = conn.get('to_type')
                connection_type = conn.get('connection_type')
                is_auto = conn.get('is_auto', 0)
            else:
                # 处理元组类型的结果
                project_id = conn[1] if len(conn) > 1 else None
                profile_id = conn[2] if len(conn) > 2 else None
                stratum_id = conn[3] if len(conn) > 3 else None
                stratum2_id = conn[4] if len(conn) > 4 else stratum_id  # 获取右侧地层ID
                stratum_order = conn[5] if len(conn) > 5 else 1
                stratum_order2 = conn[6] if len(conn) > 6 else 1
                drill_from_id = conn[7] if len(conn) > 7 else None
                drill_to_id = conn[8] if len(conn) > 8 else None
                from_type = conn[9] if len(conn) > 9 else None
                to_type = conn[10] if len(conn) > 10 else None
                connection_type = conn[11] if len(conn) > 11 else None
                is_auto = conn[12] if len(conn) > 12 else 0
            
            # 查找对应的地层矩形项
            # 使用复合键，包含stratum_order，以便区分同一钻孔中的同名地层
            from_composite_key = f"{stratum_id}-{stratum_order}"
            from_stratum = self.stratum_dict.get(drill_from_id, {}).get(from_composite_key)
            if not from_stratum:
                logger.warning(f"未找到匹配的源地层: drill_from_id={drill_from_id}, composite_key={from_composite_key}")
                continue
            
            # 验证project_id和profile_id是否匹配
            if hasattr(self, 'project_id') and self.project_id is not None:
                # 从stratum_info中获取地层所属的project_id和profile_id
                stratum_project_id = from_stratum.stratum_info.get('project_id')
                stratum_profile_id = from_stratum.stratum_info.get('profile_id')
                
                # 检查project_id是否匹配
                if stratum_project_id is not None and stratum_project_id != self.project_id:
                    logger.warning(f"项目ID不匹配: 地层={stratum_project_id}, 场景={self.project_id}")
                    continue
                
                # 检查profile_id是否匹配
                if stratum_profile_id is not None and stratum_profile_id != self.profile_id:
                    logger.warning(f"剖面线ID不匹配: 地层={stratum_profile_id}, 场景={self.profile_id}")
                    continue
            
            to_stratum = None
            if drill_to_id:
                # 使用正确的右侧地层信息生成复合键
                to_composite_key = f"{stratum2_id}-{stratum_order2}"
                to_stratum = self.stratum_dict.get(drill_to_id, {}).get(to_composite_key)
                if not to_stratum:
                    logger.warning(f"未找到匹配的目标地层: drill_to_id={drill_to_id}, composite_key={to_composite_key}")
                    continue
                
                # 验证目标地层的project_id和profile_id是否匹配
                if hasattr(self, 'project_id') and self.project_id is not None:
                    # 从stratum_info中获取地层所属的project_id和profile_id
                    to_stratum_project_id = to_stratum.stratum_info.get('project_id')
                    to_stratum_profile_id = to_stratum.stratum_info.get('profile_id')
                    
                    # 检查project_id是否匹配
                    if to_stratum_project_id is not None and to_stratum_project_id != self.project_id:
                        logger.warning(f"目标地层项目ID不匹配: 地层={to_stratum_project_id}, 场景={self.project_id}")
                        continue
                    
                    # 检查profile_id是否匹配
                    if to_stratum_profile_id is not None and to_stratum_profile_id != self.profile_id:
                        logger.warning(f"目标地层剖面线ID不匹配: 地层={to_stratum_profile_id}, 场景={self.profile_id}")
                        continue
            
            # 根据连接类型绘制连线
            if connection_type in ['bottom_to_top'] and to_stratum:
                # 连接第一个地层柱的层底和第二个地层柱的层顶
                rect1 = from_stratum.rect()
                rect2 = to_stratum.rect()
                bottom1 = QPointF(rect1.center().x(), rect1.bottom())
                top2 = QPointF(rect2.center().x(), rect2.top())
                
                # 绘制连线
                line = self.addLine(
                    bottom1.x(), bottom1.y(),
                    top2.x(), top2.y(),
                    QPen(QColor(0, 0, 255), 2)
                )
                self.drawn_lines.append(line)
                
                # 保存线信息
                line_info = {
                    'line': line,
                    'start_point': bottom1,
                    'end_point': top2,
                    'stratum_id': stratum_id,
                    'stratum2_id': stratum2_id,
                    'stratum_order': stratum_order,
                    'stratum_order2': stratum_order2,
                    'drill_from': drill_from_id,
                    'drill_to': drill_to_id,
                    'is_auto': is_auto,
                    'type': connection_type
                }
                self.line_info.append(line_info)
            
            elif connection_type in ['top_to_bottom'] and to_stratum:
                # 连接第一个地层柱的层顶和第二个地层柱的层底
                rect1 = from_stratum.rect()
                rect2 = to_stratum.rect()
                top1 = QPointF(rect1.center().x(), rect1.top())
                bottom2 = QPointF(rect2.center().x(), rect2.bottom())
                
                # 绘制连线
                line = self.addLine(
                    top1.x(), top1.y(),
                    bottom2.x(), bottom2.y(),
                    QPen(QColor(0, 0, 255), 2)
                )
                self.drawn_lines.append(line)
                
                # 保存线信息
                line_info = {
                    'line': line,
                    'start_point': top1,
                    'end_point': bottom2,
                    'stratum_id': stratum_id,
                    'stratum2_id': stratum2_id,
                    'stratum_order': stratum_order,
                    'stratum_order2': stratum_order2,
                    'drill_from': drill_from_id,
                    'drill_to': drill_to_id,
                    'is_auto': is_auto,
                    'type': connection_type
                }
                self.line_info.append(line_info)
            
            elif connection_type in ['top_to_top'] and to_stratum:
                # 连接第一个地层柱的层顶和第二个地层柱的层顶
                rect1 = from_stratum.rect()
                rect2 = to_stratum.rect()
                top1 = QPointF(rect1.center().x(), rect1.top())
                top2 = QPointF(rect2.center().x(), rect2.top())
                
                # 绘制连线
                line = self.addLine(
                    top1.x(), top1.y(),
                    top2.x(), top2.y(),
                    QPen(QColor(0, 0, 255), 2)
                )
                self.drawn_lines.append(line)
                
                # 保存线信息
                line_info = {
                    'line': line,
                    'start_point': top1,
                    'end_point': top2,
                    'stratum_id': stratum_id,
                    'stratum2_id': stratum2_id,
                    'stratum_order': stratum_order,
                    'stratum_order2': stratum_order2,
                    'drill_from': drill_from_id,
                    'drill_to': drill_to_id,
                    'is_auto': is_auto,
                    'type': connection_type
                }
                self.line_info.append(line_info)
            
            elif connection_type in ['bottom_to_bottom'] and to_stratum:
                # 连接第一个地层柱的层底和第二个地层柱的层底
                rect1 = from_stratum.rect()
                rect2 = to_stratum.rect()
                bottom1 = QPointF(rect1.center().x(), rect1.bottom())
                bottom2 = QPointF(rect2.center().x(), rect2.bottom())
                
                # 绘制连线
                line = self.addLine(
                    bottom1.x(), bottom1.y(),
                    bottom2.x(), bottom2.y(),
                    QPen(QColor(0, 0, 255), 2)
                )
                self.drawn_lines.append(line)
                
                # 保存线信息
                line_info = {
                    'line': line,
                    'start_point': bottom1,
                    'end_point': bottom2,
                    'stratum_id': stratum_id,
                    'stratum2_id': stratum2_id,
                    'stratum_order': stratum_order,
                    'stratum_order2': stratum_order2,
                    'drill_from': drill_from_id,
                    'drill_to': drill_to_id,
                    'is_auto': is_auto,
                    'type': connection_type
                }
                self.line_info.append(line_info)
            
            elif connection_type in ['left_taper']:
                # 左尖灭 - 从钻孔左侧向左边延伸
                rect1 = from_stratum.rect()
                top1 = QPointF(rect1.center().x(), rect1.top())
                bottom1 = QPointF(rect1.center().x(), rect1.bottom())
                
                # 计算尖灭点位置（向左50单位）
                left_x = rect1.left() - 50
                middle_y = (top1.y() + bottom1.y()) / 2
                
                # 绘制左尖灭线：顶部到尖灭点
                line1 = self.addLine(
                    top1.x(), top1.y(),
                    left_x, middle_y,
                    QPen(QColor(0, 0, 255), 2)
                )
                self.drawn_lines.append(line1)
                
                # 绘制左尖灭线：尖灭点到底部
                line2 = self.addLine(
                    left_x, middle_y,
                    bottom1.x(), bottom1.y(),
                    QPen(QColor(0, 0, 255), 2)
                )
                self.drawn_lines.append(line2)
                
                # 保存线信息
                line_info1 = {
                    'line': line1,
                    'start_point': top1,
                    'end_point': QPointF(left_x, middle_y),
                    'stratum_id': stratum_id,
                    'stratum2_id': stratum2_id,
                    'stratum_order': stratum_order,
                    'stratum_order2': stratum_order2,
                    'drill_from': drill_from_id,
                    'drill_to': None,
                    'is_auto': is_auto,
                    'type': 'left_taper'
                }
                line_info2 = {
                    'line': line2,
                    'start_point': QPointF(left_x, middle_y),
                    'end_point': bottom1,
                    'stratum_id': stratum_id,
                    'stratum2_id': stratum2_id,
                    'stratum_order': stratum_order,
                    'stratum_order2': stratum_order2,
                    'drill_from': drill_from_id,
                    'drill_to': None,
                    'is_auto': is_auto,
                    'type': 'left_taper'
                }
                self.line_info.append(line_info1)
                self.line_info.append(line_info2)
            
            elif connection_type in ['right_taper']:
                # 右尖灭 - 从钻孔右侧向右边延伸
                rect1 = from_stratum.rect()
                top1 = QPointF(rect1.center().x(), rect1.top())
                bottom1 = QPointF(rect1.center().x(), rect1.bottom())
                
                # 计算尖灭点位置（向右50单位）
                right_x = rect1.right() + 50
                middle_y = (top1.y() + bottom1.y()) / 2
                
                # 绘制右尖灭线：顶部到尖灭点
                line1 = self.addLine(
                    top1.x(), top1.y(),
                    right_x, middle_y,
                    QPen(QColor(0, 0, 255), 2)
                )
                self.drawn_lines.append(line1)
                
                # 绘制右尖灭线：尖灭点到底部
                line2 = self.addLine(
                    right_x, middle_y,
                    bottom1.x(), bottom1.y(),
                    QPen(QColor(0, 0, 255), 2)
                )
                self.drawn_lines.append(line2)
                
                # 保存线信息
                line_info1 = {
                    'line': line1,
                    'start_point': top1,
                    'end_point': QPointF(right_x, middle_y),
                    'stratum_id': stratum_id,
                    'stratum2_id': stratum2_id,
                    'stratum_order': stratum_order,
                    'stratum_order2': stratum_order2,
                    'drill_from': drill_from_id,
                    'drill_to': None,
                    'is_auto': is_auto,
                    'type': 'right_taper'
                }
                line_info2 = {
                    'line': line2,
                    'start_point': QPointF(right_x, middle_y),
                    'end_point': bottom1,
                    'stratum_id': stratum_id,
                    'stratum2_id': stratum2_id,
                    'stratum_order': stratum_order,
                    'stratum_order2': stratum_order2,
                    'drill_from': drill_from_id,
                    'drill_to': None,
                    'is_auto': is_auto,
                    'type': 'right_taper'
                }
                self.line_info.append(line_info1)
                self.line_info.append(line_info2)

class ProfileConnectionsModule(QWidget):
    """
    剖面图连线模块
    负责地质剖面图的地层连线功能
    """
    
    # 信号定义
    profile_connected = pyqtSignal(dict)  # 地层连线完成信号
    
    def __init__(self, business_manager=None, parent=None):
        """
        初始化剖面图连线模块
        
        Args:
            business_manager: 业务管理器实例
            parent: 父控件
        """
        super().__init__(parent)
        
        # 业务管理器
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
        初始化UI界面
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
        
        # 创建右侧面板（绘图区）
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
        包含剖面图绘图区
        """
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # 剖面图绘图区，使用扩展的场景类
        self.graphics_scene = ExtendedInteractiveProfileScene()
        self.graphics_view = InteractiveProfileView()
        self.graphics_view.setScene(self.graphics_scene)
        
        # 创建绘图区选项卡内容（包含绘图区和控制按钮）
        drawing_tab_widget = QWidget()
        drawing_layout = QVBoxLayout(drawing_tab_widget)
        
        # 添加绘图视图
        drawing_layout.addWidget(self.graphics_view)
        
        # 创建控制按钮布局
        control_layout = QVBoxLayout()
        
        # 交互模式切换和快捷按钮布局
        draw_mode_layout = QHBoxLayout()
        
        # 交互模式切换
        self.draw_mode_button = QPushButton("开启手动绘制模式")
        self.draw_mode_button.setCheckable(True)
        self.draw_mode_button.clicked.connect(self.toggle_draw_mode)
        draw_mode_layout.addWidget(self.draw_mode_button)
        
        # 添加分隔线
        draw_mode_layout.addStretch()
        
        # 自动连线按钮
        self.auto_connect_btn = QPushButton("自动连线")
        self.auto_connect_btn.clicked.connect(self.auto_connect_strata)
        draw_mode_layout.addWidget(self.auto_connect_btn)
        
        # 层顶连接按钮
        self.connect_top_btn = QPushButton("层顶连接")
        self.connect_top_btn.clicked.connect(self.connect_to_stratum_top)
        draw_mode_layout.addWidget(self.connect_top_btn)
        
        # 层底连接按钮
        self.connect_bottom_btn = QPushButton("层底连接")
        self.connect_bottom_btn.clicked.connect(self.connect_to_stratum_bottom)
        draw_mode_layout.addWidget(self.connect_bottom_btn)
        
        # 层底到层顶连接按钮
        self.connect_bottom_to_top_btn = QPushButton("层底→层顶连接")
        self.connect_bottom_to_top_btn.clicked.connect(self.graphics_scene.start_bottom_to_top_connection)
        draw_mode_layout.addWidget(self.connect_bottom_to_top_btn)
        
        # 层顶到层底连接按钮
        self.connect_top_to_bottom_btn = QPushButton("层顶→层底连接")
        self.connect_top_to_bottom_btn.clicked.connect(self.graphics_scene.start_top_to_bottom_connection)
        draw_mode_layout.addWidget(self.connect_top_to_bottom_btn)
        
        # 左尖灭按钮
        self.left_taper_btn = QPushButton("左尖灭")
        self.left_taper_btn.clicked.connect(self.left_taper)
        draw_mode_layout.addWidget(self.left_taper_btn)
        
        # 右尖灭按钮
        self.right_taper_btn = QPushButton("右尖灭")
        self.right_taper_btn.clicked.connect(self.right_taper)
        draw_mode_layout.addWidget(self.right_taper_btn)
        
        # 将交互模式和快捷按钮布局添加到控制布局
        control_layout.addLayout(draw_mode_layout)
        
        # 地层连线管理按钮
        connection_group = QGroupBox("地层连线管理")
        connection_layout = QHBoxLayout(connection_group)
        
        # 保存连线按钮
        self.save_connections_btn = QPushButton("保存地层连线到数据库")
        self.save_connections_btn.clicked.connect(self.save_stratum_connections)
        connection_layout.addWidget(self.save_connections_btn)
        
        # 删除选中连线按钮
        self.delete_line_btn = QPushButton("删除选中连线")
        self.delete_line_btn.clicked.connect(self.delete_selected_line)
        connection_layout.addWidget(self.delete_line_btn)
        
        # 清除所有连线按钮
        self.clear_lines_btn = QPushButton("清除所有手动连线")
        self.clear_lines_btn.clicked.connect(self.clear_all_lines)
        connection_layout.addWidget(self.clear_lines_btn)
        
        # 加载连线按钮
        self.load_connections_btn = QPushButton("加载已保存连线")
        self.load_connections_btn.clicked.connect(self.load_stratum_connections)
        connection_layout.addWidget(self.load_connections_btn)
        
        control_layout.addWidget(connection_group)
        
        # 添加控制布局到绘图布局
        drawing_layout.addLayout(control_layout)
        
        layout.addWidget(drawing_tab_widget)
        
        return panel
    
    def create_bottom_buttons(self, main_layout):
        """
        创建底部操作按钮
        仅保留生成剖面图按钮，删除导出、刷新和CAD生成按钮
        """
        button_layout = QHBoxLayout()
        
        # 生成剖面图按钮
        self.generate_profile_btn = QPushButton("生成剖面图")
        self.generate_profile_btn.setStyleSheet("background-color: #4CAF50; color: white;")
        self.generate_profile_btn.clicked.connect(self.generate_profile)
        
        button_layout.addWidget(self.generate_profile_btn)
        button_layout.addStretch()
        
        main_layout.addLayout(button_layout)
    
    def load_profile_lines(self):
        """
        加载剖面线数据
        """
        # 从数据库加载剖面线数据
        try:
            if self.business_manager and hasattr(self.business_manager, 'get_profile_lines'):
                # 传递project_id参数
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
            # 清空当前绘图区
            self.graphics_scene.clear_all_items()
        else:
            # 不再清空钻孔表格
            # 清空当前绘图区
            self.graphics_scene.clear_all_items()
    

    
    def toggle_draw_mode(self, checked):
        """
        切换绘制模式
        
        Args:
            checked: 是否开启绘图模式
        """
        # 使用直接引用的graphics_view
        graphics_view = self.graphics_view
        
        if checked:
            # 开启绘制模式
            graphics_view.set_drag_mode(False)  # 禁用拖拽，启用绘图
            self.draw_mode_button.setText("开启平移模式")
            logger.info("切换到绘制模式，禁用平移")
        else:
            # 开启平移模式
            graphics_view.set_drag_mode(True)  # 启用拖拽，禁用绘图
            self.draw_mode_button.setText("开启手动绘制模式")
            logger.info("切换到平移模式，禁用绘制")
        
        # 设置场景为焦点，确保事件能正确传递
        graphics_view.setFocus(Qt.MouseFocusReason)
    
    def auto_connect_strata(self):
        """
        自动连接所有相同地层
        """
        try:
            # 获取选中的剖面线
            selected_items = self.profile_list.selectedItems()
            if not selected_items:
                QMessageBox.warning(self, "警告", "请先选择剖面线")
                return
            
            # 直接调用场景的自动连线方法
            self.graphics_scene.auto_connect_all_strata()
            QMessageBox.information(self, "成功", "自动连线完成")
        except Exception as e:
            logger.error(f"自动连线失败: {str(e)}")
            QMessageBox.warning(self, "警告", f"自动连线失败: {str(e)}")
    
    def connect_to_stratum_top(self):
        """
        连接到另一个地层柱的层顶
        """
        self.graphics_scene.start_top_to_top_connection()
    
    def connect_to_stratum_bottom(self):
        """
        连接到另一个地层柱的层底
        """
        self.graphics_scene.start_bottom_to_bottom_connection()
    
    def left_taper(self):
        """
        左尖灭
        """
        self.graphics_scene.left_taper()
    
    def right_taper(self):
        """
        右尖灭
        """
        self.graphics_scene.right_taper()
    
    def delete_selected_line(self):
        """
        删除选中的连线
        """
        self.graphics_scene.delete_selected_line()
    
    def clear_all_lines(self):
        """
        清除所有手动连线
        """
        self.graphics_scene.clear_drawn_lines()
    
    def save_stratum_connections(self):
        """
        保存地层连线到数据库
        """
        try:
            # 获取当前选中的剖面线ID
            selected_items = self.profile_list.selectedItems()
            if not selected_items:
                QMessageBox.warning(self, "警告", "请先选择一个剖面线")
                return
            
            profile_id = selected_items[0].data(Qt.UserRole)
            if not profile_id:
                QMessageBox.warning(self, "警告", "无法获取剖面线ID")
                return
            
            # 获取当前项目ID
            current_project_id = None
            if self.business_manager and hasattr(self.business_manager, 'get_current_project_id'):
                current_project_id = self.business_manager.get_current_project_id()
            
            if not current_project_id:
                QMessageBox.warning(self, "警告", "无法获取当前项目ID")
                return
            
            # 获取所有线的信息
            line_info = self.graphics_scene.get_all_lines()
            logger.info(f"获取到的线信息数量: {len(line_info)}")
            for i, line in enumerate(line_info):
                logger.info(f"线 {i+1} 信息: {line}")
            if not line_info:
                QMessageBox.warning(self, "警告", "没有可保存的地层连线")
                return
            
            # 连接数据库
            try:
                if not self.business_manager:
                    QMessageBox.warning(self, "警告", "无法连接到业务管理器")
                    return
                    
                # 检查business_manager.db_manager是否存在且有效
                if not hasattr(self.business_manager, 'db_manager'):
                    QMessageBox.warning(self, "警告", "业务管理器没有数据库管理器属性")
                    return
                    
                db_manager = self.business_manager.db_manager
                if db_manager is None:
                    QMessageBox.warning(self, "警告", "数据库管理器为None")
                    return
                    
                # 确保db_manager不是布尔值
                if isinstance(db_manager, bool):
                    QMessageBox.warning(self, "警告", "数据库管理器是布尔值，不是有效的数据库管理器实例")
                    return
                    
                # 确保db_manager有execute_query方法
                if not hasattr(db_manager, 'execute_query') or not callable(getattr(db_manager, 'execute_query')):
                    QMessageBox.warning(self, "警告", "数据库管理器缺少execute_query方法")
                    return
                    
                # 保存地层连线到数据库
                # 首先删除该剖面线已有的所有连线
                delete_query = "DELETE FROM stratum_connections WHERE project_id = ? AND profile_id = ?"
                db_manager.execute_update(delete_query, (current_project_id, profile_id))
                
                # 插入新的连线
                insert_query = """
                INSERT INTO stratum_connections 
                (project_id, profile_id, stratum_order, stratum_order2, stratum_id, stratum2_id, drill_from_id, drill_to_id, 
                from_type, to_type, connection_type, is_auto, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """
                
                now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                
                for line in line_info:
                    # 获取线的信息
                    stratum_id = line.get('stratum_id')
                    drill_from_id = line.get('drill_from')
                    drill_to_id = line.get('drill_to')
                    connection_type = line.get('type', 'top_to_top')
                    is_auto = line.get('is_auto', 0)
                    
                    # 初始化变量
                    stratum_order = 1
                    stratum_order2 = 1
                    stratum2_id = None
                    
                    # 数据录入验证：检查必填字段
                    if not all([stratum_id, drill_from_id]):
                        logger.warning(f"必填字段缺失，跳过此连线: stratum_id={stratum_id}, drill_from_id={drill_from_id}")
                        continue
                    
                    # 数据录入验证：检查钻孔ID格式
                    if not isinstance(drill_from_id, (int, str)) or (isinstance(drill_from_id, str) and not drill_from_id.strip()):
                        logger.warning(f"左侧钻孔ID格式无效: {drill_from_id}")
                        continue
                    
                    if drill_to_id and (not isinstance(drill_to_id, (int, str)) or (isinstance(drill_to_id, str) and not drill_to_id.strip())):
                        logger.warning(f"右侧钻孔ID格式无效: {drill_to_id}")
                        continue
                    
                    # 1. 获取左侧钻孔地层信息
                    left_stratum_info = self.get_stratum_info_by_drill_id(drill_from_id, stratum_id)
                    if left_stratum_info:
                        stratum_id = f"{left_stratum_info['stratum_name']}-{left_stratum_info['layer_name']}"
                        stratum_order = left_stratum_info['stratum_order']
                        logger.info(f"左侧钻孔地层信息: {stratum_id}, 层序: {stratum_order}, 钻孔ID: {drill_from_id}")
                    else:
                        # 如果找不到左侧地层信息，跳过此连线
                        logger.warning(f"未找到左侧钻孔{drill_from_id}中对应地层{stratum_id}，跳过此连线")
                        continue
                    
                    # 2. 获取右侧钻孔地层信息（仅当有右侧钻孔时）
                    if drill_to_id:
                        # 根据连接类型和地层匹配规则查找右侧对应地层
                        logger.info(f"开始查找右侧对应地层: 左侧钻孔={drill_from_id}, 右侧钻孔={drill_to_id}, 左侧地层={stratum_id}, 连接类型={connection_type}")
                        right_stratum_info = self.find_corresponding_stratum(
                            drill_from_id, drill_to_id, stratum_id, connection_type
                        )
                        
                        if right_stratum_info:
                            stratum2_id = f"{right_stratum_info['stratum_name']}-{right_stratum_info['layer_name']}"
                            stratum_order2 = right_stratum_info['stratum_order']
                            logger.info(f"成功找到右侧对应地层: {stratum2_id}, 层序: {stratum_order2}, 钻孔ID: {drill_to_id}")
                        else:
                            # 无法找到右侧对应地层，尝试直接使用左侧地层信息作为备选
                            # 首先检查右侧钻孔中是否存在与左侧相同名称和层编号的地层
                            query = """
                            SELECT stratum_name, layer_name, stratum_order
                            FROM drilling_strata
                            WHERE drilling_point_id = ?
                            AND stratum_name = ?
                            AND layer_name = ?
                            ORDER BY stratum_order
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
                                    stratum_order2 = direct_match_result[0]['stratum_order']
                                    logger.info(f"使用右侧钻孔中相同名称和层编号的地层: {stratum2_id}, 层序: {stratum_order2}")
                                else:
                                    # 无法找到任何匹配的右侧地层，跳过此连线
                                    logger.warning(f"未找到右侧钻孔{drill_to_id}中对应地层，跳过此连线")
                                    continue
                            else:
                                # 左侧地层ID格式不正确，无法解析，跳过此连线
                                logger.warning(f"左侧地层ID格式不正确: {stratum_id}，跳过此连线")
                                continue
                    
                    # 3. 确定连接类型对应的from_type和to_type
                    from_type, to_type = self.determine_connection_types(connection_type)
                    
                    # 4. 保存到数据库
                    insert_params = (
                        current_project_id, profile_id,
                        stratum_order, stratum_order2,
                        stratum_id, stratum2_id,
                        drill_from_id, drill_to_id,
                        from_type, to_type, connection_type, is_auto, now, now
                    )
                    logger.info(f"准备插入地层连线数据: 项目ID={current_project_id}, 剖面线ID={profile_id}, 左侧地层={stratum_id}(层序{stratum_order}), 右侧地层={stratum2_id}(层序{stratum_order2}), 连接类型={connection_type}")
                    try:
                        db_manager.execute_update(insert_query, insert_params)
                        logger.info(f"成功插入地层连线数据")
                    except Exception as insert_error:
                        logger.error(f"插入地层连线数据失败: {str(insert_error)}, 参数: {insert_params}")
                
                # 保存成功后，检查并修复地层连线一致性
                try:
                    consistency_checker = StratumConnectionConsistency(db_manager)
                    repair_result = consistency_checker.fix_all_inconsistent_connections(current_project_id)
                    
                    if repair_result.get('total_inconsistent', 0) > 0:
                        logger.info(f"修复地层连线一致性结果: {repair_result}")
                        if repair_result.get('total_repaired', 0) > 0:
                            QMessageBox.information(self, "成功", f"地层连线已保存到数据库\n\n修复结果: 共发现{repair_result['total_inconsistent']}个不一致连线，成功修复{repair_result['total_repaired']}个")
                        else:
                            QMessageBox.information(self, "成功", f"地层连线已保存到数据库\n\n检测到{repair_result['total_inconsistent']}个不一致连线，但修复失败")
                    else:
                        QMessageBox.information(self, "成功", "地层连线已保存到数据库")
                except Exception as consistency_error:
                    logger.error(f"检查和修复地层连线一致性失败: {str(consistency_error)}")
                    QMessageBox.information(self, "成功", "地层连线已保存到数据库，但一致性检查失败")
            except Exception as db_error:
                logger.error(f"保存地层连线到数据库失败: {str(db_error)}")
                QMessageBox.warning(self, "警告", f"保存地层连线到数据库失败: {str(db_error)}")
        except Exception as e:
            logger.error(f"保存地层连线失败: {str(e)}")
            QMessageBox.warning(self, "警告", f"保存地层连线失败: {str(e)}")
    
    def load_stratum_connections(self):
        """
        加载已保存的地层连线
        """
        try:
            # 获取当前选中的剖面线ID
            selected_items = self.profile_list.selectedItems()
            if not selected_items:
                QMessageBox.warning(self, "警告", "请先选择一个剖面线")
                return
            
            profile_id = selected_items[0].data(Qt.UserRole)
            if not profile_id:
                QMessageBox.warning(self, "警告", "无法获取剖面线ID")
                return
            
            # 获取当前项目ID
            current_project_id = None
            if self.business_manager and hasattr(self.business_manager, 'get_current_project_id'):
                current_project_id = self.business_manager.get_current_project_id()
            
            if not current_project_id:
                QMessageBox.warning(self, "警告", "无法获取当前项目ID")
                return
            
            # 连接数据库
            try:
                if not self.business_manager:
                    QMessageBox.warning(self, "警告", "无法连接到业务管理器")
                    return
                    
                # 检查business_manager.db_manager是否存在且有效
                if not hasattr(self.business_manager, 'db_manager'):
                    QMessageBox.warning(self, "警告", "业务管理器没有数据库管理器属性")
                    return
                    
                db_manager = self.business_manager.db_manager
                if db_manager is None:
                    QMessageBox.warning(self, "警告", "数据库管理器为None")
                    return
                    
                # 确保db_manager不是布尔值
                if isinstance(db_manager, bool):
                    QMessageBox.warning(self, "警告", "数据库管理器是布尔值，不是有效的数据库管理器实例")
                    return
                    
                # 确保db_manager有execute_query方法
                if not hasattr(db_manager, 'execute_query') or not callable(getattr(db_manager, 'execute_query')):
                    QMessageBox.warning(self, "警告", "数据库管理器缺少execute_query方法")
                    return
                    
                # 查询保存的地层连线
                query = """
                SELECT id, project_id, profile_id, stratum_order, stratum_order2, stratum_id, stratum2_id, drill_from_id, drill_to_id, 
                       from_type, to_type, connection_type, is_auto, created_at, updated_at
                FROM stratum_connections 
                WHERE project_id = ? AND profile_id = ?
                """
                
                connections = db_manager.execute_query(query, (current_project_id, profile_id))
                
                # 清除现有连线
                self.graphics_scene.clear_drawn_lines()
                
                # 加载连线
                self.graphics_scene.load_lines_from_connections(connections)
                
                QMessageBox.information(self, "成功", "已加载保存的地层连线")
            except Exception as db_error:
                logger.error(f"加载地层连线从数据库失败: {str(db_error)}")
                QMessageBox.warning(self, "警告", f"加载地层连线从数据库失败: {str(db_error)}")
        except Exception as e:
            logger.error(f"加载地层连线失败: {str(e)}")
            QMessageBox.warning(self, "警告", f"加载地层连线失败: {str(e)}")
    
    def connect_signals(self):
        """
        连接信号
        """
        pass
    
    def get_stratum_by_drill_and_id(self, drill_id, stratum_id):
        """
        根据钻孔ID和地层ID获取地层数据
        """
        try:
            # 查询数据库获取地层数据
            query = """
                SELECT ds.id, ds.stratum_id, ds.stratum_name, ds.layer_name, ds.stratum_order, 
                       ds.top_depth, ds.bottom_depth, dp.elevation 
                FROM drilling_strata ds 
                JOIN drilling_points dp ON ds.drilling_point_id = dp.id 
                WHERE dp.id = ? AND ds.stratum_id = ? 
            """
            result = self.business_manager.db_manager.execute_query(
                query, (drill_id, stratum_id)
            )
            
            if result:
                return result[0]  # 返回第一个匹配的地层
            
            # 如果直接匹配stratum_id失败，尝试使用stratum_name或layer_name匹配（兼容旧数据）
            backup_query = """
                SELECT ds.id, ds.stratum_id, ds.stratum_name, ds.layer_name, ds.stratum_order, 
                       ds.top_depth, ds.bottom_depth, dp.elevation 
                FROM drilling_strata ds 
                JOIN drilling_points dp ON ds.drilling_point_id = dp.id 
                WHERE dp.id = ? AND (ds.stratum_name = ? OR ds.layer_name = ?) 
            """
            backup_result = self.business_manager.db_manager.execute_query(
                backup_query, (drill_id, stratum_id, stratum_id)
            )
            
            if backup_result:
                return backup_result[0]
                
            return None
        except Exception as e:
            logger.error(f"获取地层数据失败: {str(e)}")
            return None
    
    def get_strata_by_drill_id(self, drill_id):
        """
        根据钻孔ID获取所有地层
        """
        try:
            query = """
                SELECT ds.id, ds.stratum_name, ds.layer_name, ds.stratum_order, 
                       ds.top_depth, ds.bottom_depth, dp.elevation 
                FROM drilling_strata ds 
                JOIN drilling_points dp ON ds.drilling_point_id = dp.id 
                WHERE dp.id = ? 
                ORDER BY ds.stratum_order ASC
            """
            result = self.business_manager.db_manager.execute_query(query, (drill_id,))
            return result
        except Exception as e:
            logger.error(f"获取钻孔地层失败: {str(e)}")
            return []
    
    def get_stratum_info_by_drill_id(self, drill_id, stratum_identifier):
        """
        根据钻孔ID和地层标识获取地层信息，严格匹配确保与数据库一致
        
        Args:
            drill_id: 钻孔ID
            stratum_identifier: 地层标识（可以是stratum_id、地层名称等）
        
        Returns:
            dict: 地层信息或None
        """
        try:
            if not self.business_manager or not hasattr(self.business_manager, 'db_manager'):
                logger.error("无法访问数据库管理器")
                return None
                
            db_manager = self.business_manager.db_manager
            if not db_manager:
                logger.error("数据库管理器为None")
                return None
            
            logger.info(f"查询钻孔{drill_id}的地层信息，标识: {stratum_identifier}")
            
            # 1. 精确匹配：使用stratum_name和layer_name的组合（最优先）
            query = """
            SELECT stratum_name, layer_name, stratum_order
            FROM drilling_strata
            WHERE drilling_point_id = ?
            AND CONCAT(stratum_name, '-', layer_name) = ?
            """
            
            result = db_manager.execute_query(query, (drill_id, stratum_identifier))
            
            if result:
                logger.info(f"精确匹配成功: {result[0]}")
                return result[0]
            
            # 2. 尝试匹配stratum_name
            query = """
            SELECT stratum_name, layer_name, stratum_order
            FROM drilling_strata
            WHERE drilling_point_id = ?
            AND stratum_name = ?
            """
            
            result = db_manager.execute_query(query, (drill_id, stratum_identifier))
            
            if result:
                logger.info(f"匹配stratum_name成功: {result[0]}")
                return result[0]
            
            # 3. 尝试匹配layer_name
            query = """
            SELECT stratum_name, layer_name, stratum_order
            FROM drilling_strata
            WHERE drilling_point_id = ?
            AND layer_name = ?
            """
            
            result = db_manager.execute_query(query, (drill_id, stratum_identifier))
            
            if result:
                logger.info(f"匹配layer_name成功: {result[0]}")
                return result[0]
            
            # 4. 检查是否为复合标识，尝试拆分匹配
            if '-' in stratum_identifier:
                parts = stratum_identifier.split('-')
                if len(parts) >= 2:
                    stratum_name = parts[0]
                    layer_name = parts[1]
                    
                    query = """
                    SELECT stratum_name, layer_name, stratum_order
                    FROM drilling_strata
                    WHERE drilling_point_id = ?
                    AND stratum_name = ?
                    AND layer_name = ?
                    """
                    
                    result = db_manager.execute_query(query, (drill_id, stratum_name, layer_name))
                    
                    if result:
                        logger.info(f"拆分复合标识匹配成功: {result[0]}")
                        return result[0]
            
            logger.warning(f"未找到钻孔{drill_id}中对应地层{stratum_identifier}")
            return None
            
        except Exception as e:
            logger.error(f"获取钻孔地层信息失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
            return None
    
    def _get_validated_stratum_info(self, drill_id, stratum_identifier, bottom_depth):
        """
        验证并获取地层信息，确保层底埋深与实际地层表一致
        """
        try:
            # 首先尝试通过地层名称和层名匹配
            # 解析地层标识符
            if '-' in stratum_identifier:
                parts = stratum_identifier.split('-', 1)
                stratum_name = parts[0]
                layer_name = parts[1]
            else:
                stratum_name = stratum_identifier
                layer_name = ''
            
            query = """
            SELECT stratum_name, layer_name, bottom_depth, top_depth
            FROM drilling_strata
            WHERE drilling_point_id = ? AND stratum_name = ?
            LIMIT 1
            """
            
            result = self.db_manager.execute_query(query, (drill_id, stratum_name))
            
            if result:
                # 获取地层数据
                stratum_data = result[0] if isinstance(result[0], dict) else {
                    'stratum_name': result[0][0],
                    'layer_name': result[0][1],
                    'bottom_depth': result[0][2],
                    'top_depth': result[0][3] if len(result[0]) > 3 else 0
                }
                
                # 验证地层名称是否匹配
                expected_name = stratum_identifier.split('-')[0] if '-' in stratum_identifier else stratum_identifier
                if stratum_data['stratum_name'] == expected_name:
                    return stratum_data
                else:
                    logger.warning(f"地层名称不匹配: 期望{expected_name}, 实际{stratum_data['stratum_name']}")
            
            # 如果名称不一致，通过地层名称匹配
            query = """
            SELECT stratum_name, layer_name, bottom_depth, top_depth
            FROM drilling_strata
            WHERE drilling_point_id = ?
              AND stratum_name = ?
            ORDER BY bottom_depth
            """
            
            # 解析地层标识符
            if '-' in stratum_identifier:
                parts = stratum_identifier.split('-', 1)
                stratum_name = parts[0]
                layer_name = parts[1]
            else:
                stratum_name = stratum_identifier
                layer_name = None
            
            result = self.db_manager.execute_query(query, (drill_id, stratum_name))
            
            if not result:
                # 尝试模糊匹配
                query = """
                SELECT stratum_name, layer_name, bottom_depth, top_depth
                FROM drilling_strata
                WHERE drilling_point_id = ?
                  AND (stratum_name LIKE ? OR layer_name LIKE ?)
                ORDER BY bottom_depth
                """
                result = self.db_manager.execute_query(query, (
                    drill_id, f"%{stratum_name}%", f"%{layer_name}%" if layer_name else f"%{stratum_name}%"
                ))
            
            if result:
                # 如果有多个结果，选择第一个结果
                best_match = result[0] if isinstance(result[0], dict) else {
                    'stratum_name': result[0][0],
                    'layer_name': result[0][1],
                    'bottom_depth': result[0][2],
                    'top_depth': result[0][3] if len(result[0]) > 3 else 0
                }
                
                logger.info(f"通过名称匹配找到地层: {best_match['stratum_name']}, 层底埋深: {best_match['bottom_depth']}")
                return best_match
            
            # 如果还是找不到，返回基础信息并记录警告
            logger.warning(f"未找到钻孔 {drill_id} 的地层 {stratum_identifier}，使用默认值")
            return {
                'stratum_name': stratum_name,
                'layer_name': layer_name or '',
                'bottom_depth': bottom_depth,
                'top_depth': 0
            }
            
        except Exception as e:
            logger.error(f"验证地层信息失败: {str(e)}")
            # 出错时返回基础信息
            if '-' in stratum_identifier:
                parts = stratum_identifier.split('-', 1)
                return {
                    'stratum_name': parts[0],
                    'layer_name': parts[1],
                    'bottom_depth': bottom_depth,
                    'top_depth': 0
                }
            else:
                return {
                    'stratum_name': stratum_identifier,
                    'layer_name': '',
                    'bottom_depth': bottom_depth,
                    'top_depth': 0
                }
    
    def _find_corresponding_stratum(self, left_stratum, right_drill_id, connection_type):
        """
        查找右侧钻孔对应地层，确保层底埋深准确
        """
        try:
            left_stratum_name = left_stratum['stratum_name']
            left_layer_name = left_stratum['layer_name']
            left_bottom_depth = left_stratum.get('bottom_depth', 0)
            left_top_depth = left_stratum.get('top_depth', 0)
            
            # 首先尝试通过相同地层名称匹配
            query = """
            SELECT stratum_name, layer_name, bottom_depth, top_depth
            FROM drilling_strata
            WHERE drilling_point_id = ?
              AND stratum_name = ?
            LIMIT 1
            """
            
            result = self.db_manager.execute_query(query, (
                right_drill_id, left_stratum_name
            ))
            
            if result:
                stratum_data = result[0] if isinstance(result[0], dict) else {
                    'stratum_name': result[0][0],
                    'layer_name': result[0][1],
                    'bottom_depth': result[0][2],
                    'top_depth': result[0][3] if len(result[0]) > 3 else 0
                }
                logger.info(f"通过名称匹配找到对应地层: {stratum_data['stratum_name']}, 层底埋深: {stratum_data['bottom_depth']}")
                return stratum_data
            
            # 如果深度匹配失败，尝试模糊匹配
            query = """
            SELECT stratum_name, layer_name, bottom_depth, top_depth
            FROM drilling_strata
            WHERE drilling_point_id = ?
              AND (stratum_name LIKE ? OR layer_name LIKE ?)
            ORDER BY bottom_depth
            LIMIT 1
            """
            
            result = self.db_manager.execute_query(query, (
                right_drill_id, f"%{left_stratum_name}%", f"%{left_layer_name}%"
            ))
            
            if result:
                stratum_data = result[0] if isinstance(result[0], dict) else {
                    'stratum_name': result[0][0],
                    'layer_name': result[0][1],
                    'bottom_depth': result[0][2],
                    'top_depth': result[0][3] if len(result[0]) > 3 else 0
                }
                logger.info(f"通过模糊匹配找到对应地层: {stratum_data['stratum_name']}, 层底埋深: {stratum_data['bottom_depth']}")
                return stratum_data
            
            # 如果还是找不到，使用左侧地层信息作为默认值
            logger.warning(f"未找到右侧钻孔 {right_drill_id} 中对应地层，使用左侧地层信息")
            return {
                'stratum_name': left_stratum_name,
                'layer_name': left_layer_name,
                'bottom_depth': left_bottom_depth,
                'top_depth': left_top_depth
            }
            
        except Exception as e:
            logger.error(f"查找对应地层失败: {str(e)}")
            return {
                'stratum_name': left_stratum['stratum_name'],
                'layer_name': left_stratum['layer_name'],
                'bottom_depth': left_stratum.get('bottom_depth', 0),
                'top_depth': left_stratum.get('top_depth', 0)
            }
    
    def validate_stratum_connection(self, drill_id, stratum_id, stratum_order):
        """
        严格验证地层连接数据的准确性
        """
        try:
            # 解析地层标识符
            if '-' in stratum_id:
                stratum_name = stratum_id.split('-')[0]
            else:
                stratum_name = stratum_id
            
            query = """
            SELECT COUNT(*)
            FROM drilling_strata
            WHERE drilling_point_id = ?
              AND stratum_name = ?
            """
            
            result = self.db_manager.execute_query(query, (drill_id, stratum_name))
            count = result[0][0] if result else 0
            
            if count == 0:
                # 查找实际存在的地层信息
                query = """
                SELECT stratum_name, bottom_depth
                FROM drilling_strata
                WHERE drilling_point_id = ?
                ORDER BY bottom_depth
                """
                actual_strata = self.db_manager.execute_query(query, (drill_id,))
                
                logger.warning(f"地层验证失败: 钻孔{drill_id}中不存在地层{stratum_name}")
                logger.warning(f"该钻孔实际存在的地层: {actual_strata}")
                
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"地层验证异常: {str(e)}")
            return False
    
    def find_corresponding_stratum(self, left_drill_id, right_drill_id, left_stratum_id, connection_type):
        """
        根据连接类型和匹配规则查找右侧钻孔的对应地层
        确保右侧地层信息严格来自数据库，匹配正确
        
        Args:
            left_drill_id: 左侧钻孔ID
            right_drill_id: 右侧钻孔ID
            left_stratum_id: 左侧地层ID
            connection_type: 连接类型
        
        Returns:
            dict: 右侧地层信息或None
        """
        try:
            logger.info(f"开始查找右侧对应地层: 左侧钻孔={left_drill_id}, 右侧钻孔={right_drill_id}, 左侧地层={left_stratum_id}, 连接类型={connection_type}")
            
            if not self.business_manager or not hasattr(self.business_manager, 'db_manager'):
                logger.error("无法访问数据库管理器")
                return None
                
            self.db_manager = self.business_manager.db_manager
            if not self.db_manager:
                logger.error("数据库管理器为None")
                return None
            
            # 获取左侧地层的详细信息
            left_stratum_info = self.get_stratum_info_by_drill_id(left_drill_id, left_stratum_id)
            if not left_stratum_info:
                logger.warning(f"无法获取左侧地层信息，无法匹配右侧地层")
                return None
            
            # 添加深度信息到左侧地层
            if 'depth_from' not in left_stratum_info or 'depth_to' not in left_stratum_info:
                # 查询深度信息
                query = """
                SELECT depth_from, depth_to
                FROM drilling_strata
                WHERE drilling_point_id = ?
                AND stratum_name = ?
                AND stratum_order = ?
                LIMIT 1
                """
                result = self.db_manager.execute_query(query, (left_drill_id, left_stratum_info['stratum_name'], left_stratum_info['stratum_order']))
                if result:
                    depth_data = result[0]
                    if isinstance(depth_data, dict):
                        left_stratum_info['depth_from'] = depth_data.get('depth_from', 0)
                        left_stratum_info['depth_to'] = depth_data.get('depth_to', 0)
                    else:
                        left_stratum_info['depth_from'] = depth_data[0] if len(depth_data) > 0 else 0
                        left_stratum_info['depth_to'] = depth_data[1] if len(depth_data) > 1 else 0
                else:
                    left_stratum_info['depth_from'] = 0
                    left_stratum_info['depth_to'] = 0
            
            # 使用新的对应地层查找方法
            right_stratum_info = self._find_corresponding_stratum(left_stratum_info, right_drill_id, connection_type)
            if right_stratum_info:
                return right_stratum_info
            
            # 如果新方法失败，回退到原有方法
            left_stratum_name = left_stratum_info['stratum_name']
            left_layer_name = left_stratum_info['layer_name']
            left_stratum_order = left_stratum_info['stratum_order']
            left_composite_key = f"{left_stratum_name}-{left_layer_name}"
            
            logger.info(f"左侧地层详细信息: 名称={left_stratum_name}, 层编号={left_layer_name}, 层序={left_stratum_order}, 复合键={left_composite_key}")
            
            # 根据连接类型采用不同的匹配策略
            if connection_type in ['top_to_top', 'bottom_to_bottom']:
                # 相同层位连接：优先匹配相同地层名称和层序
                logger.info("使用相同层位连接策略：优先匹配相同地层名称和层序")
                query = """
                SELECT stratum_name, layer_name, stratum_order
                FROM drilling_strata
                WHERE drilling_point_id = ?
                AND stratum_name = ?
                AND stratum_order = ?
                """
                result = self.db_manager.execute_query(query, (right_drill_id, left_stratum_name, left_stratum_order))
                
                if result:
                    logger.info(f"成功匹配相同层位: {result[0]}")
                    return result[0]
                
                # 如果相同层序匹配失败，尝试匹配相同地层名称
                logger.info(f"相同层序匹配失败，尝试匹配相同地层名称，按层序差异排序")
                query = """
                SELECT stratum_name, layer_name, stratum_order
                FROM drilling_strata
                WHERE drilling_point_id = ?
                AND stratum_name = ?
                ORDER BY ABS(stratum_order - ?)
                LIMIT 1
                """
                result = db_manager.execute_query(query, (right_drill_id, left_stratum_name, left_stratum_order))
                
                if result:
                    logger.info(f"成功匹配相同地层名称: {result[0]}")
                    return result[0]
            
            elif connection_type in ['bottom_to_top', 'top_to_bottom']:
                # 跨层位连接：根据连接类型调整匹配逻辑
                logger.info("使用跨层位连接策略")
                
                # 对于层底到层顶连接，可能需要查找上一层
                if connection_type == 'bottom_to_top':
                    query = """
                    SELECT stratum_name, layer_name, stratum_order
                    FROM drilling_strata
                    WHERE drilling_point_id = ?
                    AND stratum_name = ?
                    AND stratum_order = ? - 1
                    """
                    result = db_manager.execute_query(query, (right_drill_id, left_stratum_name, left_stratum_order))
                    
                    if result:
                        logger.info(f"成功匹配bottom_to_top: {result[0]}")
                        return result[0]
                
                # 对于层顶到底部连接，可能需要查找下一层
                elif connection_type == 'top_to_bottom':
                    query = """
                    SELECT stratum_name, layer_name, stratum_order
                    FROM drilling_strata
                    WHERE drilling_point_id = ?
                    AND stratum_name = ?
                    AND stratum_order = ? + 1
                    """
                    result = db_manager.execute_query(query, (right_drill_id, left_stratum_name, left_stratum_order))
                    
                    if result:
                        logger.info(f"成功匹配top_to_bottom: {result[0]}")
                        return result[0]
                
                # 如果精确匹配失败，尝试默认策略
                query = """
                SELECT stratum_name, layer_name, stratum_order
                FROM drilling_strata
                WHERE drilling_point_id = ?
                AND stratum_name = ?
                ORDER BY stratum_order
                LIMIT 1
                """
                result = db_manager.execute_query(query, (right_drill_id, left_stratum_name))
                
                if result:
                    logger.info(f"成功匹配跨层位默认策略: {result[0]}")
                    return result[0]
            
            # 最后尝试：匹配相同地层名称和层编号组合
            logger.info("所有匹配策略失败，最后尝试匹配相同地层名称和层编号组合")
            query = """
            SELECT stratum_name, layer_name, stratum_order
            FROM drilling_strata
            WHERE drilling_point_id = ?
            AND stratum_name = ?
            AND layer_name = ?
            ORDER BY stratum_order
            LIMIT 1
            """
            result = db_manager.execute_query(query, (right_drill_id, left_stratum_name, left_layer_name))
            
            if result:
                logger.info(f"最后尝试匹配成功: {result[0]}")
                return result[0]
            
            logger.warning(f"未找到右侧钻孔{right_drill_id}中对应左侧地层{left_composite_key}的地层")
            return None
            
        except Exception as e:
            logger.error(f"查找对应地层失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
            return None
    
    def determine_connection_types(self, connection_type):
        """
        根据连接类型确定from_type和to_type
        
        Args:
            connection_type: 连接类型
        
        Returns:
            tuple: (from_type, to_type)
        """
        type_mapping = {
            'top_to_top': ('top', 'top'),
            'bottom_to_bottom': ('bottom', 'bottom'),
            'bottom_to_top': ('bottom', 'top'),
            'top_to_bottom': ('top', 'bottom'),
            'left_taper': ('top', 'top'),  # 尖灭线默认使用顶部连接
            'right_taper': ('top', 'top')   # 尖灭线默认使用顶部连接
        }
        
        return type_mapping.get(connection_type, ('top', 'top'))
    
    def validate_and_fix_stratum_connections(self):
        """
        验证和修复地层连线数据一致性
        使用复合键(drill_id, stratum_id, stratum_order)进行验证
        """
        try:
            logger.info("开始验证和修复地层连线数据一致性")
            
            # 查询所有地层连线
            query = """
                SELECT sc.id, sc.stratum_id, sc.stratum_order, sc.stratum2_id, sc.stratum_order2,
                       sc.drill_from_id, sc.drill_to_id, sc.connection_type
                FROM stratum_connections sc
                WHERE sc.project_id = ?
            """
            
            connections = self.business_manager.db_manager.execute_query(
                query, (self.current_project_id,)
            )
            
            logger.info(f"共查询到 {len(connections)} 条地层连线数据")
            
            fixed_count = 0
            for conn in connections:
                conn_id = conn['id']
                stratum_id = conn['stratum_id']
                stratum_order = conn['stratum_order']
                stratum2_id = conn['stratum2_id']
                stratum_order2 = conn['stratum_order2']
                drill_from_id = conn['drill_from_id']
                drill_to_id = conn['drill_to_id']
                connection_type = conn['connection_type']
                
                logger.info(f"开始验证连线 {conn_id}: 左侧钻孔={drill_from_id}, 左侧地层={stratum_id}(层序{stratum_order}), 右侧钻孔={drill_to_id}, 右侧地层={stratum2_id}(层序{stratum_order2})")
                
                needs_fix = False
                updates = {}
                
                # 1. 验证左侧地层信息
                left_validation_query = """
                    SELECT stratum_name, layer_name, stratum_order
                    FROM drilling_strata
                    WHERE drilling_point_id = ?
                """
                left_strata = self.business_manager.db_manager.execute_query(
                    left_validation_query, (drill_from_id,)
                )
                
                # 验证左侧复合键
                left_valid = False
                for stratum in left_strata:
                    composite_key = f"{stratum['stratum_name']}-{stratum['layer_name']}"
                    if composite_key == stratum_id and stratum['stratum_order'] == stratum_order:
                        left_valid = True
                        break
                
                if not left_valid and left_strata:
                    # 修复左侧地层信息
                    logger.warning(f"连线 {conn_id} 左侧地层信息无效，开始修复")
                    # 尝试找到最匹配的左侧地层
                    for stratum in left_strata:
                        if stratum['stratum_order'] == stratum_order:
                            updates['stratum_id'] = f"{stratum['stratum_name']}-{stratum['layer_name']}"
                            needs_fix = True
                            logger.info(f"修复左侧地层: 将 {stratum_id} 改为 {updates['stratum_id']}")
                            break
                
                # 2. 验证右侧地层信息（如果有右侧钻孔）
                if drill_to_id:
                    right_validation_query = """
                        SELECT stratum_name, layer_name, stratum_order
                        FROM drilling_strata
                        WHERE drilling_point_id = ?
                    """
                    right_strata = self.business_manager.db_manager.execute_query(
                        right_validation_query, (drill_to_id,)
                    )
                    
                    # 验证右侧复合键
                    right_valid = False
                    for stratum in right_strata:
                        composite_key = f"{stratum['stratum_name']}-{stratum['layer_name']}"
                        if composite_key == stratum2_id and stratum['stratum_order'] == stratum_order2:
                            right_valid = True
                            break
                    
                    if not right_valid and right_strata:
                        # 修复右侧地层信息
                        logger.warning(f"连线 {conn_id} 右侧地层信息无效，开始修复")
                        # 尝试找到最匹配的右侧地层
                        for stratum in right_strata:
                            if stratum['stratum_order'] == stratum_order2:
                                updates['stratum2_id'] = f"{stratum['stratum_name']}-{stratum['layer_name']}"
                                needs_fix = True
                                logger.info(f"修复右侧地层: 将 {stratum2_id} 改为 {updates['stratum2_id']}")
                                break
                            
                        # 如果没有找到相同层序的地层，重新查找对应地层
                        if not needs_fix or 'stratum2_id' not in updates:
                            logger.info(f"重新查找右侧对应地层: 左侧钻孔={drill_from_id}, 右侧钻孔={drill_to_id}, 左侧地层={stratum_id}, 连接类型={connection_type}")
                            right_stratum_info = self.find_corresponding_stratum(
                                drill_from_id, drill_to_id, stratum_id, connection_type
                            )
                            if right_stratum_info:
                                updates['stratum2_id'] = f"{right_stratum_info['stratum_name']}-{right_stratum_info['layer_name']}"
                                updates['stratum_order2'] = right_stratum_info['stratum_order']
                                needs_fix = True
                                logger.info(f"重新匹配右侧地层: 地层={updates['stratum2_id']}, 层序={updates['stratum_order2']}")
                
                if needs_fix:
                    # 执行更新
                    set_clause = ', '.join([f"{k} = ?" for k in updates.keys()])
                    update_query = f"UPDATE stratum_connections SET {set_clause} WHERE id = ?"
                    update_params = list(updates.values()) + [conn_id]
                    
                    logger.info(f"执行修复: 连线 {conn_id}, 更新字段: {updates}")
                    self.business_manager.db_manager.execute_update(update_query, update_params)
                    fixed_count += 1
                    logger.info(f"成功修复连线 {conn_id}")
            
            logger.info(f"完成验证和修复，共修复 {fixed_count} 条地层连线数据")
            return fixed_count
            
        except Exception as e:
            logger.error(f"验证修复地层连线数据失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
            return 0
    
    def generate_profile(self):
        """
        生成剖面图
        直接在当前窗口的graphics_scene中绘制剖面图
        """
        try:
            logger.info("开始生成剖面图")
            
            # 获取选中的剖面线
            selected_items = self.profile_list.selectedItems()
            if not selected_items:
                logger.warning("生成剖面图失败：未选中剖面线")
                QMessageBox.warning(self, "警告", "请先选择剖面线")
                return False
            
            profile_id = selected_items[0].data(Qt.UserRole)
            logger.info(f"开始生成剖面线ID为{profile_id}的剖面图")
            
            # 直接调用ProfileMapModule的draw_profile方法，但将结果绘制在当前窗口的graphics_scene中
            # 首先备份当前的graphics_scene
            original_scene = self.graphics_scene
            
            # 创建ProfileMapModule实例
            profile_map_module = ProfileMapModule(self.business_manager, self.parent)
            
            # 设置ProfileMapModule实例的graphics_scene为当前窗口的graphics_scene
            profile_map_module.graphics_scene = original_scene
            
            # 设置选中的剖面线
            for i in range(profile_map_module.profile_list.count()):
                item = profile_map_module.profile_list.item(i)
                if item.data(Qt.UserRole) == profile_id:
                    profile_map_module.profile_list.setCurrentItem(item)
                    break
            
            # 调用draw_profile方法直接绘制在当前窗口的graphics_scene中
            profile_map_module.draw_profile(profile_id)
            
            logger.info(f"成功生成剖面线ID为{profile_id}的剖面图")
            QMessageBox.information(self, "成功", f"已生成剖面线ID为 {profile_id} 的剖面图")
            return True
        except Exception as e:
            logger.error(f"生成剖面图失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
            QMessageBox.warning(self, "错误", f"生成剖面图失败: {str(e)}")
            return False
    


