from PyQt5.QtWidgets import (    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QPushButton, QLabel,    QComboBox, QTableWidget, QTableWidgetItem, QHeaderView, QSplitter,    QMessageBox, QFileDialog, QCheckBox, QLineEdit, QSpinBox, QDoubleSpinBox,    QFormLayout, QGridLayout, QDialog, QDialogButtonBox, QListWidget,    QListWidgetItem, QGraphicsView, QGraphicsScene, QTabWidget, QAction, QMenu,    QGraphicsRectItem, QGraphicsLineItem, QApplication)
from PyQt5.QtWidgets import QGraphicsItem
from PyQt5.QtCore import QEvent
from PyQt5.QtWidgets import QGraphicsSceneMouseEvent
from PyQt5.QtCore import Qt, QSize, QRect, QRectF, QPoint, QPointF, pyqtSignal, QDateTime, QObject, QEvent
from PyQt5.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPixmap, QImage, QPolygonF, QTextOption
import sys
import os
import logging
import math
from datetime import datetime
from dataclasses import dataclass
from typing import List, Optional, Dict
import numpy as np


class FlowLayout(QObject):
    """
    自定义流式布局，实现控件自动换行
    当窗口宽度不足以显示所有控件时，自动将控件换行显示
    """
    def __init__(self, parent=None, margin=0, spacing=6):
        super().__init__(parent)
        self.parent_widget = parent
        self.margin = margin
        self.spacing = spacing
        self.items = []
        
        if parent:
            parent.installEventFilter(self)
    
    def eventFilter(self, obj, event):
        """
        监听父控件的 resize 事件，重新计算布局
        """
        if obj == self.parent_widget and event.type() == QEvent.Resize:
            self.update_layout()
        return False
    
    def addWidget(self, widget):
        """
        添加控件到布局
        """
        self.items.append(widget)
        widget.setParent(self.parent_widget)
        self.update_layout()
    
    def update_layout(self):
        """
        更新布局，实现自动换行
        """
        if not self.parent_widget or not self.items:
            return
        
        rect = self.parent_widget.rect()
        left = self.margin
        top = self.margin
        right = rect.width() - self.margin
        bottom = rect.height() - self.margin
        
        x = left
        y = top
        line_height = 0
        
        for item in self.items:
            if not item.isVisible():
                continue
            
            # 获取控件的理想尺寸
            size_hint = item.sizeHint()
            width = size_hint.width()
            height = size_hint.height()
            
            # 如果超出右边界，换行
            if x + width > right:
                x = left
                y += line_height + self.spacing
                line_height = 0
            
            # 设置控件位置
            item.setGeometry(QRect(x, y, width, height))
            
            # 更新下一个控件的x坐标和当前行高
            x += width + self.spacing
            line_height = max(line_height, height)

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
    def _get_validated_stratum_info(self, drill_id, stratum_identifier, bottom_depth):
        """
        验证并获取地层信息，确保bottom_depth与实际地层表一致
        """
        try:
            # 首先解析stratum_identifier，如果包含'-'则分割为stratum_name和layer_name
            stratum_name = ""
            layer_name = ""
            if '-' in stratum_identifier:
                # 解析复合标识符，如"粉质粘土-②" -> stratum_name="粉质粘土", layer_name="②"
                parts = stratum_identifier.split('-', 1)
                stratum_name = parts[0]
                layer_name = parts[1]
                logger.info(f"解析结果: stratum_name={stratum_name}, layer_name={layer_name}")
            else:
                # 直接使用stratum_identifier作为layer_name
                layer_name = stratum_identifier
                logger.info(f"直接使用stratum_identifier作为layer_name: {layer_name}")
            
            # 首先尝试通过bottom_depth和layer_name精确匹配
            query = """
            SELECT stratum_name, layer_name, stratum_order, bottom_depth, depth_from, depth_to
            FROM drilling_strata
            WHERE drilling_point_id = ? 
              AND bottom_depth = ?
              AND layer_name = ?
            LIMIT 1
            """
            
            result = self.db_manager.execute_query(query, (drill_id, bottom_depth, layer_name))
            
            if result:
                # 如果通过bottom_depth和layer_name找到了匹配项
                stratum_data = result[0] if isinstance(result[0], dict) else {
                    'stratum_name': result[0][0],
                    'layer_name': result[0][1],
                    'stratum_order': result[0][2],
                    'bottom_depth': result[0][3],
                    'depth_from': result[0][4] if len(result[0]) > 4 else 0,
                    'depth_to': result[0][5] if len(result[0]) > 5 else 0
                }
                logger.info(f"通过bottom_depth和layer_name精确匹配找到地层: {stratum_data}")
                return stratum_data
            
            # 如果精确匹配失败，尝试通过layer_name匹配，然后选择最接近的bottom_depth
            query = """
            SELECT stratum_name, layer_name, stratum_order, bottom_depth, depth_from, depth_to
            FROM drilling_strata
            WHERE drilling_point_id = ?
              AND layer_name = ?
            ORDER BY bottom_depth
            """
            
            result = self.db_manager.execute_query(query, (drill_id, layer_name))
            
            if not result:
                # 尝试模糊匹配layer_name
                query = """
                SELECT stratum_name, layer_name, stratum_order, bottom_depth, depth_from, depth_to
                FROM drilling_strata
                WHERE drilling_point_id = ?
                  AND layer_name LIKE ?
                ORDER BY bottom_depth
                """
                result = self.db_manager.execute_query(query, (
                    drill_id, f"%{layer_name}%"
                ))
                
                # 如果模糊匹配layer_name也失败，尝试使用stratum_name进行匹配
                if not result and stratum_name:
                    query = """
                    SELECT stratum_name, layer_name, stratum_order, bottom_depth, depth_from, depth_to
                    FROM drilling_strata
                    WHERE drilling_point_id = ?
                      AND stratum_name LIKE ?
                    ORDER BY bottom_depth
                    """
                    result = self.db_manager.execute_query(query, (
                        drill_id, f"%{stratum_name}%"
                    ))
            
            if result:
                # 如果有多个结果，选择最接近预期bottom_depth的地层
                strata_list = []
                for row in result:
                    data = row if isinstance(row, dict) else {
                        'stratum_name': row[0],
                        'layer_name': row[1],
                        'stratum_order': row[2],
                        'bottom_depth': row[3],
                        'depth_from': row[4] if len(row) > 4 else 0,
                        'depth_to': row[5] if len(row) > 5 else 0
                    }
                    strata_list.append(data)
                
                # 优先选择与预期bottom_depth最接近的地层
                if strata_list:
                    # 计算每个地层与预期bottom_depth的差异
                    for stratum in strata_list:
                        stratum['depth_diff'] = abs(stratum['bottom_depth'] - bottom_depth)
                    
                    # 按差异排序，选择最小的
                    strata_list.sort(key=lambda x: x['depth_diff'])
                    best_match = strata_list[0]
                    
                    logger.info(f"通过名称匹配找到地层: {best_match['stratum_name']}, 实际bottom_depth: {best_match['bottom_depth']}")
                    return best_match
            
            # 如果还是找不到，返回基础信息并记录警告
            logger.warning(f"未找到钻孔 {drill_id} 的地层 {stratum_identifier}，使用默认bottom_depth: {bottom_depth}")
            return {
                'stratum_name': stratum_name,
                'layer_name': layer_name or '',
                'stratum_order': 0,
                'bottom_depth': bottom_depth,  # 使用bottom_depth作为默认值
                'depth_from': 0,
                'depth_to': bottom_depth  # 设置depth_to为bottom_depth
            }
            
        except Exception as e:
            logger.error(f"验证地层信息失败: {str(e)}")
            # 出错时返回基础信息
            if '-' in stratum_identifier:
                parts = stratum_identifier.split('-', 1)
                return {
                    'stratum_name': parts[0],
                    'layer_name': parts[1],
                    'stratum_order': 0,
                    'bottom_depth': bottom_depth,  # 使用bottom_depth作为默认值
                    'depth_from': 0,
                    'depth_to': bottom_depth  # 设置depth_to为bottom_depth
                }
            else:
                return {
                    'stratum_name': stratum_identifier,
                    'layer_name': '',
                    'stratum_order': 0,
                    'bottom_depth': bottom_depth,  # 使用bottom_depth作为默认值
                    'depth_from': 0,
                    'depth_to': bottom_depth  # 设置depth_to为bottom_depth
                }
    
    def find_stratum_by_flexible_matching(self, drill_id, stratum_id, expected_bottom_depth):
        """
        通过灵活匹配查找地层项，确保同一钻孔多层相同地层时根据层底深度精确匹配
        """
        logger.info(f"开始灵活匹配地层: drill_id={drill_id}, stratum_id={stratum_id}, expected_bottom_depth={expected_bottom_depth}")
        
        # 解析stratum_id，如果包含'-'则提取layer_name
        layer_name = stratum_id
        if '-' in stratum_id:
            # 解析复合标识符，提取layer_name
            layer_name = stratum_id.split('-', 1)[1]
            logger.info(f"从stratum_id提取layer_name: {layer_name}")
        
        # 首先尝试精确匹配（使用原始stratum_id构建composite_key）
        composite_key = f"{stratum_id}-{expected_bottom_depth}"
        stratum_item = self.stratum_dict.get(drill_id, {}).get(composite_key)
        
        if stratum_item:
            actual_bottom_depth = stratum_item.stratum_info.get('bottom_depth')
            logger.info(f"✅ 精确匹配地层: {stratum_id}, 层底深度: {actual_bottom_depth}m")
            return stratum_item
        
        # 获取该钻孔的所有地层
        drill_strata = self.stratum_dict.get(drill_id, {})
        logger.info(f"获取到钻孔 {drill_id} 的地层数量: {len(drill_strata)}")
        
        # 找出所有匹配layer_name的地层
        matching_strata = []
        for key, item in drill_strata.items():
            item_layer_name = item.stratum_info.get('layer_name')
            item_stratum_id = item.stratum_info.get('stratum_id')
            item_bottom_depth = item.stratum_info.get('bottom_depth')
            
            logger.debug(f"检查地层项: key={key}, layer_name={item_layer_name}, stratum_id={item_stratum_id}, bottom_depth={item_bottom_depth}")
            
            # 检查layer_name是否匹配
            if item_layer_name and (item_layer_name == layer_name or layer_name in item_layer_name):
                matching_strata.append((item, item_bottom_depth))
            # 同时检查stratum_id是否直接匹配（兼容旧数据）
            elif item_stratum_id and (item_stratum_id == stratum_id or stratum_id in item_stratum_id):
                matching_strata.append((item, item_bottom_depth))
        
        logger.info(f"找到 {len(matching_strata)} 个匹配的地层")
        
        if matching_strata:
            # 如果有多个匹配地层，找出层底深度最接近预期值的地层
            min_diff = float('inf')
            best_match = None
            
            for item, actual_depth in matching_strata:
                diff = abs(actual_depth - expected_bottom_depth)
                logger.debug(f"比较深度: 期望={expected_bottom_depth}, 实际={actual_depth}, 差值={diff}")
                if diff < min_diff:
                    min_diff = diff
                    best_match = item
            
            if best_match:
                actual_bottom_depth = best_match.stratum_info.get('bottom_depth')
                logger.info(f"⚠️  精确匹配失败，找到最接近的匹配地层: {stratum_id}, 期望深度: {expected_bottom_depth}m, 实际深度: {actual_bottom_depth}m, 差值: {min_diff:.2f}m")
                # 放宽匹配条件，允许更大的深度差值（从0.5m调整为1.0m）
                if min_diff < 1.0:
                    return best_match
                else:
                    logger.warning(f"❌ 地层深度差值过大: {min_diff:.2f}m，拒绝匹配")
        
        # 尝试通过bottom_depth精确匹配（不考虑地层名称）
        logger.info(f"尝试通过bottom_depth精确匹配: {expected_bottom_depth}")
        for key, item in drill_strata.items():
            item_bottom_depth = item.stratum_info.get('bottom_depth')
            if item_bottom_depth == expected_bottom_depth:
                actual_stratum_id = item.stratum_info.get('stratum_id')
                actual_layer_name = item.stratum_info.get('layer_name')
                logger.info(f"⚠️  通过层底深度匹配到地层: stratum_id={actual_stratum_id}, layer_name={actual_layer_name}, 层底深度: {item_bottom_depth}m")
                return item
        
        # 如果还是找不到，返回None
        logger.error(f"❌ 在钻孔 {drill_id} 中找不到地层 {stratum_id} (bottom_depth {expected_bottom_depth})，尝试了多种匹配方式")
        return None
    
    def load_lines_from_connections(self, connections):
        """
        根据保存的地层连接关系重新绘制连线
        
        Args:
            connections: 从数据库加载的连接数据
        """
        logger.info(f"开始加载连线，共接收到 {len(connections)} 条连接数据")
        
        for conn in connections:
            logger.info(f"处理连接数据: {conn}")
            
            # 处理字典类型的结果
            if isinstance(conn, dict):
                project_id = conn.get('project_id')
                profile_id = conn.get('profile_id')
                stratum_id = conn.get('stratum_id')
                stratum2_id = conn.get('stratum2_id', stratum_id)  # 获取右侧地层ID
                # 使用实际保存的stratum_order和stratum_order2（层底深度），不使用默认值1
                stratum_order = conn.get('stratum_order')
                stratum_order2 = conn.get('stratum_order2')
                drill_from_id = conn.get('drill_from_id')
                drill_to_id = conn.get('drill_to_id')
                from_type = conn.get('from_type')
                to_type = conn.get('to_type')
                connection_type = conn.get('connection_type')
                is_auto = conn.get('is_auto', 0)
            else:
                # 处理元组类型的结果，确保索引正确
                # 查询语句返回的字段顺序：id, project_id, profile_id, stratum_order, stratum_order2, stratum_id, stratum2_id, drill_from_id, drill_to_id, from_type, to_type, connection_type, is_auto, created_at, updated_at
                try:
                    project_id = conn[1] if len(conn) > 1 else None
                    profile_id = conn[2] if len(conn) > 2 else None
                    stratum_order = conn[3] if len(conn) > 3 else None
                    stratum_order2 = conn[4] if len(conn) > 4 else None
                    stratum_id = conn[5] if len(conn) > 5 else None
                    stratum2_id = conn[6] if len(conn) > 6 else stratum_id  # 获取右侧地层ID
                    drill_from_id = conn[7] if len(conn) > 7 else None
                    drill_to_id = conn[8] if len(conn) > 8 else None
                    from_type = conn[9] if len(conn) > 9 else None
                    to_type = conn[10] if len(conn) > 10 else None
                    connection_type = conn[11] if len(conn) > 11 else None
                    is_auto = conn[12] if len(conn) > 12 else 0
                except IndexError as e:
                    logger.error(f"处理元组类型连接数据失败: {str(e)}, conn: {conn}")
                    continue
            
            # 确保必填字段存在
            if not stratum_id or not drill_from_id:
                logger.warning(f"缺少必要字段，跳过此连线: stratum_id={stratum_id}, drill_from_id={drill_from_id}")
                continue
            
            # 直接使用原始的stratum_order和stratum_order2，不进行验证（避免验证失败导致连线丢失）
            validated_bottom_depth = stratum_order
            validated_stratum_order2 = stratum_order2
            
            # 查找源地层，改进匹配逻辑
            from_stratum = None
            drill_dict = self.stratum_dict.get(drill_from_id, {})
            logger.info(f"在stratum_dict中查找源地层: drill_from_id={drill_from_id}, 可用键: {list(drill_dict.keys())}")
            
            # 提取stratum_id中的layer_name（如"粉质粘土-②" -> "②"）
            expected_layer_name = stratum_id
            if '-' in stratum_id:
                expected_layer_name = stratum_id.split('-', 1)[1]
            
            logger.info(f"解析后期望的layer_name: {expected_layer_name}, 期望的bottom_depth: {validated_bottom_depth}")
            
            # 遍历该钻孔的所有地层，尝试多种匹配方式
            for composite_key, item in drill_dict.items():
                # 解析复合键
                key_stratum_id, key_bottom_depth = composite_key.rsplit('-', 1)
                key_bottom_depth = float(key_bottom_depth)
                
                # 获取地层项的实际信息
                item_stratum_id = item.stratum_info.get('stratum_id')  # 这实际上是layer_name
                item_layer_name = item.stratum_info.get('layer_name')
                item_bottom_depth = item.stratum_info.get('bottom_depth')
                
                logger.info(f"检查地层项: composite_key={composite_key}, item_stratum_id={item_stratum_id}, item_layer_name={item_layer_name}, item_bottom_depth={item_bottom_depth}")
                
                # 匹配条件1：layer_name直接匹配
                if item_stratum_id == expected_layer_name or item_layer_name == expected_layer_name:
                    logger.info(f"layer_name匹配成功: item_stratum_id={item_stratum_id}, expected_layer_name={expected_layer_name}")
                    from_stratum = item
                    break
                
                # 匹配条件2：深度非常接近（误差<0.5）
                if abs(item_bottom_depth - validated_bottom_depth) < 0.5:
                    logger.info(f"深度匹配成功: item_bottom_depth={item_bottom_depth}, validated_bottom_depth={validated_bottom_depth}, 误差={abs(item_bottom_depth - validated_bottom_depth)}")
                    from_stratum = item
                    break
                
                # 匹配条件3：宽松的深度匹配（误差<3.0）
                if abs(item_bottom_depth - validated_bottom_depth) < 3.0:
                    logger.info(f"宽松深度匹配成功: item_bottom_depth={item_bottom_depth}, validated_bottom_depth={validated_bottom_depth}, 误差={abs(item_bottom_depth - validated_bottom_depth)}")
                    from_stratum = item
                    break
            
            if not from_stratum:
                # 最后尝试直接使用第一个地层项（避免连线完全消失）
                if drill_dict:
                    from_stratum = next(iter(drill_dict.values()))
                    logger.warning(f"使用第一个地层项作为后备: drill_from_id={drill_from_id}, 地层项={from_stratum.stratum_info.get('stratum_id')}")
                else:
                    logger.warning(f"未找到匹配的源地层且无后备: drill_from_id={drill_from_id}, stratum_id={stratum_id}, bottom_depth={validated_bottom_depth}")
                    continue
            
            to_stratum = None
            if drill_to_id:
                # 查找目标地层，使用与源地层相同的改进匹配逻辑
                drill_dict = self.stratum_dict.get(drill_to_id, {})
                logger.info(f"在stratum_dict中查找目标地层: drill_to_id={drill_to_id}, 可用键: {list(drill_dict.keys())}")
                
                # 提取stratum2_id中的layer_name（如"粉质粘土-②" -> "②"）
                expected_layer_name2 = stratum2_id
                if '-' in stratum2_id:
                    expected_layer_name2 = stratum2_id.split('-', 1)[1]
                
                logger.info(f"解析后期望的目标layer_name: {expected_layer_name2}, 期望的目标bottom_depth: {validated_stratum_order2}")
                
                # 遍历该钻孔的所有地层，尝试多种匹配方式
                for composite_key, item in drill_dict.items():
                    # 解析复合键
                    key_stratum_id, key_bottom_depth = composite_key.rsplit('-', 1)
                    key_bottom_depth = float(key_bottom_depth)
                    
                    # 获取地层项的实际信息
                    item_stratum_id = item.stratum_info.get('stratum_id')  # 这实际上是layer_name
                    item_layer_name = item.stratum_info.get('layer_name')
                    item_bottom_depth = item.stratum_info.get('bottom_depth')
                    
                    logger.info(f"检查目标地层项: composite_key={composite_key}, item_stratum_id={item_stratum_id}, item_layer_name={item_layer_name}, item_bottom_depth={item_bottom_depth}")
                    
                    # 匹配条件1：layer_name直接匹配
                    if item_stratum_id == expected_layer_name2 or item_layer_name == expected_layer_name2:
                        logger.info(f"目标layer_name匹配成功: item_stratum_id={item_stratum_id}, expected_layer_name2={expected_layer_name2}")
                        to_stratum = item
                        break
                    
                    # 匹配条件2：深度非常接近（误差<0.5）
                    if abs(item_bottom_depth - validated_stratum_order2) < 0.5:
                        logger.info(f"目标深度匹配成功: item_bottom_depth={item_bottom_depth}, validated_stratum_order2={validated_stratum_order2}, 误差={abs(item_bottom_depth - validated_stratum_order2)}")
                        to_stratum = item
                        break
                    
                    # 匹配条件3：宽松的深度匹配（误差<3.0）
                    if abs(item_bottom_depth - validated_stratum_order2) < 3.0:
                        logger.info(f"目标宽松深度匹配成功: item_bottom_depth={item_bottom_depth}, validated_stratum_order2={validated_stratum_order2}, 误差={abs(item_bottom_depth - validated_stratum_order2)}")
                        to_stratum = item
                        break
                
                if not to_stratum and drill_dict:
                    # 最后尝试直接使用第一个地层项作为后备
                    to_stratum = next(iter(drill_dict.values()))
                    logger.warning(f"使用第一个地层项作为目标后备: drill_to_id={drill_to_id}, 地层项={to_stratum.stratum_info.get('stratum_id')}")
            
            # 无论是否找到to_stratum，都尝试绘制连线（处理尖灭线等情况）
            rect1 = from_stratum.rect()
            
            if to_stratum:
                rect2 = to_stratum.rect()
                
                # 根据connection_type确定连接方式，优先使用from_type和to_type
                # 如果from_type和to_type为None，则根据connection_type推断
                # 确定起点连接点
                if from_type == 'bottom':
                    start_point = QPointF(rect1.center().x(), rect1.bottom())
                elif from_type == 'top':
                    start_point = QPointF(rect1.center().x(), rect1.top())
                else:  # 根据connection_type推断
                    if connection_type in ['bottom_to_top', 'bottom_to_bottom']:
                        start_point = QPointF(rect1.center().x(), rect1.bottom())
                    else:  # 默认使用top
                        start_point = QPointF(rect1.center().x(), rect1.top())
                
                # 确定终点连接点
                if to_type == 'bottom':
                    end_point = QPointF(rect2.center().x(), rect2.bottom())
                elif to_type == 'top':
                    end_point = QPointF(rect2.center().x(), rect2.top())
                else:  # 根据connection_type推断
                    if connection_type in ['top_to_bottom', 'bottom_to_bottom']:
                        end_point = QPointF(rect2.center().x(), rect2.bottom())
                    else:  # 默认使用top
                        end_point = QPointF(rect2.center().x(), rect2.top())
                
                # 绘制连线
                line = self.addLine(
                    start_point.x(), start_point.y(),
                    end_point.x(), end_point.y(),
                    QPen(QColor(0, 0, 255), 2)
                )
                self.drawn_lines.append(line)
                
                # 保存线信息，使用原始的stratum_order和stratum_order2
                line_info = {
                    'line': line,
                    'start_point': start_point,
                    'end_point': end_point,
                    'stratum_id': stratum_id,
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
        splitter.setHandleWidth(8)  # 减小分隔器宽度
        
        # 创建左侧面板
        left_panel = self.create_left_panel()
        splitter.addWidget(left_panel)
        
        # 创建右侧面板（绘图区）
        right_panel = self.create_right_panel()
        splitter.addWidget(right_panel)
        
        # 设置分隔器比例 - 减小左侧面板宽度，增大右侧绘图区宽度
        splitter.setSizes([200, 800])
        
        main_layout.addWidget(splitter)
        
        # 添加地层连线提示list框 - 作为代码运行期间的提示窗口
        self.hint_listbox = QListWidget()
        self.hint_listbox.setFixedHeight(70)  # 减小提示窗口高度，最大化绘图区
        self.hint_listbox.setStyleSheet("border: 1px solid #4CAF50; background-color: #f8fff8; font-family: Consolas, monospace; font-size: 9pt;")
        self.hint_listbox.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.hint_listbox.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        # 设置选择模式为不可选择
        self.hint_listbox.setSelectionMode(QListWidget.NoSelection)
        # 添加标题
        self.hint_listbox.addItem("=== 地层连线提示信息 ===")
        self.hint_listbox.addItem("正在初始化地层连线模块...")
        main_layout.addWidget(self.hint_listbox)
    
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
        
        # 添加绘图视图 - 设置拉伸因子为1，使其占据大部分空间
        drawing_layout.addWidget(self.graphics_view, 1)  # 拉伸因子1，确保绘图区最大化
        
        # 创建控制按钮布局 - 拉伸因子0，固定高度
        control_layout = QVBoxLayout()
        control_layout.addStretch(0)
        
        # 地层连线管理按钮组 - 包含所有连线相关按钮
        connection_group = QGroupBox("地层连线管理")
        connection_layout = QVBoxLayout(connection_group)
        
        # 使用QGridLayout实现响应式布局，自动换行
        buttons_grid = QGridLayout()
        buttons_grid.setContentsMargins(5, 5, 5, 5)
        buttons_grid.setSpacing(10)
        
        # 创建所有按钮
        all_buttons = []
        
        # 交互模式切换
        self.draw_mode_button = QPushButton("开启手动绘制模式")
        self.draw_mode_button.setCheckable(True)
        self.draw_mode_button.clicked.connect(self.toggle_draw_mode)
        all_buttons.append(self.draw_mode_button)
        
        # 自动连线按钮
        self.auto_connect_btn = QPushButton("自动连线")
        self.auto_connect_btn.clicked.connect(self.auto_connect_strata)
        all_buttons.append(self.auto_connect_btn)
        
        # 层顶连接按钮
        self.connect_top_btn = QPushButton("层顶连接")
        self.connect_top_btn.clicked.connect(self.connect_to_stratum_top)
        all_buttons.append(self.connect_top_btn)
        
        # 层底连接按钮
        self.connect_bottom_btn = QPushButton("层底连接")
        self.connect_bottom_btn.clicked.connect(self.connect_to_stratum_bottom)
        all_buttons.append(self.connect_bottom_btn)
        
        # 层底到层顶连接按钮
        self.connect_bottom_to_top_btn = QPushButton("层底→层顶")
        self.connect_bottom_to_top_btn.clicked.connect(self.graphics_scene.start_bottom_to_top_connection)
        all_buttons.append(self.connect_bottom_to_top_btn)
        
        # 层顶到层底连接按钮
        self.connect_top_to_bottom_btn = QPushButton("层顶→层底")
        self.connect_top_to_bottom_btn.clicked.connect(self.graphics_scene.start_top_to_bottom_connection)
        all_buttons.append(self.connect_top_to_bottom_btn)
        
        # 左尖灭按钮
        self.left_taper_btn = QPushButton("左尖灭")
        self.left_taper_btn.clicked.connect(self.left_taper)
        all_buttons.append(self.left_taper_btn)
        
        # 右尖灭按钮
        self.right_taper_btn = QPushButton("右尖灭")
        self.right_taper_btn.clicked.connect(self.right_taper)
        all_buttons.append(self.right_taper_btn)
        
        # 保存连线按钮
        self.save_connections_btn = QPushButton("保存连线")
        self.save_connections_btn.clicked.connect(self.save_stratum_connections)
        all_buttons.append(self.save_connections_btn)
        
        # 删除选中连线按钮
        self.delete_line_btn = QPushButton("删除选中")
        self.delete_line_btn.clicked.connect(self.delete_selected_line)
        all_buttons.append(self.delete_line_btn)
        
        # 清除所有连线按钮
        self.clear_lines_btn = QPushButton("清除所有")
        self.clear_lines_btn.clicked.connect(self.clear_all_lines)
        all_buttons.append(self.clear_lines_btn)
        
        # 加载连线按钮
        self.load_connections_btn = QPushButton("加载连线")
        self.load_connections_btn.clicked.connect(self.load_stratum_connections)
        all_buttons.append(self.load_connections_btn)
        
        # 将生成剖面图按钮添加到按钮列表
        # 生成剖面图按钮
        self.generate_profile_btn = QPushButton("生成剖面图")
        self.generate_profile_btn.setStyleSheet("background-color: #4CAF50; color: white;")
        self.generate_profile_btn.clicked.connect(self.generate_profile)
        self.generate_profile_btn.setEnabled(True)  # 初始启用
        all_buttons.append(self.generate_profile_btn)
        
        # 将按钮添加到网格布局，每行6个按钮
        buttons_per_row = 6
        for i, button in enumerate(all_buttons):
            row = i // buttons_per_row
            col = i % buttons_per_row
            buttons_grid.addWidget(button, row, col)
        
        # 添加布局到连接组
        connection_layout.addLayout(buttons_grid)
        
        # 添加地层连线管理组到控制布局
        control_layout.addWidget(connection_group)
        
        # 添加控制布局到绘图布局
        drawing_layout.addLayout(control_layout)
        
        layout.addWidget(drawing_tab_widget)
        
        return panel
    

    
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
    
    def update_hint(self, message):
        """
        更新地层连线提示信息
        
        Args:
            message: 要显示的提示信息
        """
        # 确保消息不为空
        if not message:
            return
            
        # 添加时间戳
        timestamp = QDateTime.currentDateTime().toString("HH:mm:ss")
        formatted_message = f"[{timestamp}] {message}"
        
        # 添加到提示列表
        self.hint_listbox.addItem(formatted_message)
        
        # 自动滚动到底部
        self.hint_listbox.scrollToBottom()
        
        # 限制列表项数量，最多保留20条
        if self.hint_listbox.count() > 20:
            self.hint_listbox.takeItem(2)  # 保留前两项（标题和初始消息）
    
    def on_profile_selection_changed(self):
        """
        剖面线选择变化事件
        删除了关联钻孔加载
        """
        selected_items = self.profile_list.selectedItems()
        if selected_items:
            profile_id = selected_items[0].data(Qt.UserRole)
            # 更新提示信息
            self.update_hint(f"选择了剖面线: ID={profile_id}")
            # 不再加载关联的钻孔数据
            # 清空当前绘图区
            self.graphics_scene.clear_all_items()
            self.update_hint("清空了绘图区，准备绘制新剖面")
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
            # 更新提示信息
            self.update_hint("开始执行自动连线操作...")
            
            # 获取选中的剖面线
            selected_items = self.profile_list.selectedItems()
            if not selected_items:
                self.update_hint("自动连线失败: 请先选择剖面线")
                QMessageBox.warning(self, "警告", "请先选择剖面线")
                return
            
            # 直接调用场景的自动连线方法
            self.graphics_scene.auto_connect_all_strata()
            # 重置地层颜色
            self.graphics_scene.reset_strata_colors()
            QMessageBox.information(self, "成功", "自动连线完成")
        except Exception as e:
            logger.error(f"自动连线失败: {str(e)}")
            QMessageBox.warning(self, "警告", f"自动连线失败: {str(e)}")
            # 重置地层颜色
            self.graphics_scene.reset_strata_colors()
    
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
        try:
            self.graphics_scene.left_taper()
        finally:
            # 重置地层颜色
            self.graphics_scene.reset_strata_colors()
    
    def right_taper(self):
        """
        右尖灭
        """
        try:
            self.graphics_scene.right_taper()
        finally:
            # 重置地层颜色
            self.graphics_scene.reset_strata_colors()
    
    def delete_selected_line(self):
        """
        删除选中的连线
        """
        self.update_hint("删除选中的地层连线")
        self.graphics_scene.delete_selected_line()
    
    def clear_all_lines(self):
        """
        清除所有手动连线
        """
        self.update_hint("清除所有手动绘制的地层连线")
        self.graphics_scene.clear_drawn_lines()
        self.update_hint("已清除所有手动连线")
    
    def save_stratum_connections(self):
        """
        保存地层连线到数据库
        """
        try:
            self.update_hint("开始保存地层连线到数据库...")
            
            # 获取当前选中的剖面线ID
            selected_items = self.profile_list.selectedItems()
            if not selected_items:
                self.update_hint("保存失败: 请先选择一个剖面线")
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
                
                # 辅助方法：严格验证stratum_order与数据库一致性（改进版，支持中文编号）
                def _validate_stratum_order(drill_id, stratum_identifier, expected_order):
                    """
                    严格验证stratum_order与数据库一致性
                    支持中文编号地层标识（如"圆砾-⑤"）
                    """
                    try:
                        logger.info(f"开始验证stratum_order: 钻孔{drill_id}, 地层{stratum_identifier}, 期望{expected_order}")
                        
                        # 使用与_get_validated_stratum_info相同的灵活匹配策略
                        # 1. 优先使用完整地层标识匹配
                        query = """
                        SELECT stratum_name, layer_name, stratum_order
                        FROM drilling_strata
                        WHERE drilling_point_id = ? 
                          AND (stratum_name = ? OR stratum_name LIKE ? OR layer_name LIKE ?)
                        ORDER BY ABS(stratum_order - ?)
                        LIMIT 1
                        """
                        
                        result = db_manager.execute_query(query, (
                            drill_id, stratum_identifier, f"%{stratum_identifier}%", f"%{stratum_identifier}%", expected_order
                        ))
                        
                        if not result:
                            # 2. 尝试只匹配地层名称部分（去除编号）
                            if '-' in stratum_identifier:
                                stratum_name = stratum_identifier.split('-')[0]
                                query = """
                                SELECT stratum_name, layer_name, stratum_order
                                FROM drilling_strata
                                WHERE drilling_point_id = ? 
                                  AND (stratum_name = ? OR stratum_name LIKE ?)
                                ORDER BY ABS(stratum_order - ?)
                                LIMIT 1
                                """
                                result = db_manager.execute_query(query, (
                                    drill_id, stratum_name, f"%{stratum_name}%", expected_order
                                ))
                        
                        if result:
                            stratum_data = result[0] if isinstance(result[0], dict) else {
                                'stratum_name': result[0][0],
                                'layer_name': result[0][1],
                                'stratum_order': result[0][2]
                            }
                            
                            actual_order = stratum_data['stratum_order']
                            logger.info(f"stratum_order验证成功: 期望{expected_order}, 实际{actual_order}")
                            
                            if actual_order != expected_order:
                                logger.warning(f"stratum_order不匹配: 钻孔{drill_id}, 地层{stratum_identifier}, 期望{expected_order}, 实际{actual_order}")
                            
                            return actual_order
                        else:
                            # 如果还是找不到，记录警告但允许继续
                            logger.warning(f"在钻孔{drill_id}中找不到地层{stratum_identifier}的stratum_order，使用预期值{expected_order}")
                            # 返回预期值，允许保存继续
                            return expected_order
                    except Exception as e:
                        logger.error(f"验证stratum_order失败: {str(e)}")
                        # 出错时返回预期值，允许保存继续
                        return expected_order
                
                # 辅助方法：验证并获取地层信息（改进版，支持中文编号）
                def _get_validated_stratum_info(drill_id, stratum_identifier, bottom_depth):
                    """
                    验证并获取地层信息，确保与数据库一致
                    支持中文编号地层标识（如"圆砾-⑤"）
                    返回bottom_depth而不是stratum_order
                    """
                    try:
                        # 记录验证开始
                        logger.info(f"开始验证地层: 钻孔{drill_id}, 地层标识{stratum_identifier}, 预期bottom_depth{bottom_depth}")
                        
                        # 首先尝试解析stratum_identifier，提取stratum_name和layer_name
                        # 处理中文编号的情况（如"圆砾-⑤"）
                        stratum_name = stratum_identifier
                        layer_name = None
                        
                        if '-' in stratum_identifier:
                            parts = stratum_identifier.split('-', 1)
                            stratum_name = parts[0]
                            layer_name = parts[1]
                        
                        logger.info(f"解析结果: stratum_name={stratum_name}, layer_name={layer_name}")
                        
                        # 1. 优先使用bottom_depth进行精确匹配
                        query = """
                        SELECT stratum_name, layer_name, stratum_order, bottom_depth
                        FROM drilling_strata
                        WHERE drilling_point_id = ? 
                          AND bottom_depth = ?
                        LIMIT 1
                        """
                        
                        result = db_manager.execute_query(query, (
                            drill_id, bottom_depth
                        ))
                        
                        if result:
                            logger.info(f"bottom_depth匹配成功: {result}")
                        else:
                            # 2. 尝试使用stratum_identifier进行精确匹配（支持直接使用完整标识作为stratum_name的情况）
                            query = """
                            SELECT stratum_name, layer_name, stratum_order, bottom_depth
                            FROM drilling_strata
                            WHERE drilling_point_id = ? 
                              AND (stratum_name = ? OR stratum_name = ?)
                            LIMIT 1
                            """
                            
                            result = db_manager.execute_query(query, (
                                drill_id, stratum_identifier, stratum_name
                            ))
                            
                            if result:
                                logger.info(f"直接匹配成功: {result}")
                            else:
                                # 3. 尝试使用stratum_name和layer_name进行精确匹配
                                query = """
                                SELECT stratum_name, layer_name, stratum_order, bottom_depth
                                FROM drilling_strata
                                WHERE drilling_point_id = ? 
                                  AND stratum_name = ?
                                  AND (layer_name = ? OR layer_name IS NULL OR layer_name = '')
                                LIMIT 1
                                """
                                
                                result = db_manager.execute_query(query, (
                                    drill_id, stratum_name, layer_name
                                ))
                                
                                if result:
                                    logger.info(f"stratum_name+layer_name匹配成功: {result}")
                                else:
                                    # 4. 尝试只匹配stratum_name，忽略layer_name
                                    query = """
                                    SELECT stratum_name, layer_name, stratum_order, bottom_depth
                                    FROM drilling_strata
                                    WHERE drilling_point_id = ? 
                                      AND stratum_name = ?
                                    LIMIT 1
                                    """
                                    result = db_manager.execute_query(query, (
                                        drill_id, stratum_name
                                    ))
                                    
                                    if result:
                                        logger.info(f"仅stratum_name匹配成功: {result}")
                                    else:
                                        # 5. 尝试使用stratum_identifier作为layer_name匹配
                                        query = """
                                        SELECT stratum_name, layer_name, stratum_order, bottom_depth
                                        FROM drilling_strata
                                        WHERE drilling_point_id = ? 
                                          AND (layer_name = ? OR layer_name LIKE ?)
                                        LIMIT 1
                                        """
                                        result = db_manager.execute_query(query, (
                                            drill_id, stratum_identifier, f"%{stratum_identifier}%"
                                        ))
                                        
                                        if result:
                                            logger.info(f"layer_name匹配成功: {result}")
                                        else:
                                            # 6. 尝试更宽松的模糊匹配，使用bottom_depth
                                            query = """
                                            SELECT stratum_name, layer_name, stratum_order, bottom_depth
                                            FROM drilling_strata
                                            WHERE drilling_point_id = ? 
                                              AND (stratum_name LIKE ? OR layer_name LIKE ?)
                                            ORDER BY ABS(bottom_depth - ?)
                                            LIMIT 1
                                            """
                                            result = db_manager.execute_query(query, (
                                                drill_id, f"%{stratum_name}%", f"%{stratum_identifier}%", bottom_depth
                                            ))
                                            
                                            if result:
                                                logger.info(f"模糊匹配成功: {result}")
                                        
                        if result:
                            stratum_data = result[0] if isinstance(result[0], dict) else {
                                'stratum_name': result[0][0],
                                'layer_name': result[0][1],
                                'stratum_order': result[0][2],
                                'bottom_depth': result[0][3]  # 获取层底埋深
                            }
                            
                            logger.info(f"验证成功，返回地层信息: {stratum_data}")
                            return stratum_data
                        else:
                            # 如果还是找不到，记录详细错误信息，便于调试
                            logger.error(f"在钻孔 {drill_id} 中找不到地层 {stratum_identifier} (bottom_depth {bottom_depth})，尝试了多种匹配方式")
                            # 临时允许保存，避免完全阻止用户操作
                            logger.warning(f"允许保存地层连线，但建议检查数据一致性: 钻孔{drill_id}, 地层{stratum_identifier}")
                            # 返回基本信息，允许保存
                            return {
                                'stratum_name': stratum_name,
                                'layer_name': layer_name or '',
                                'stratum_order': 0,
                                'bottom_depth': bottom_depth  # 使用bottom_depth作为默认值
                            }
                        
                    except Exception as e:
                        logger.error(f"验证地层信息失败: {str(e)}")
                        # 出错时返回基础信息，允许保存
                        return {
                            'stratum_name': stratum_identifier.split('-')[0] if '-' in stratum_identifier else stratum_identifier,
                            'layer_name': stratum_identifier.split('-')[1] if '-' in stratum_identifier else '',
                            'stratum_order': 0,
                            'bottom_depth': bottom_depth  # 使用bottom_depth作为默认值
                        }
                
                # 辅助方法：保存前的严格校验
                def _before_save_validation(line_info):
                    """
                    保存前的严格校验
                    """
                    for line in line_info:
                        # 验证左侧地层
                        left_stratum_id = line.get('stratum_id')
                        left_drill_id = line.get('drill_from')
                        left_bottom_depth = line.get('stratum_order', 1)  # 这里stratum_order已经是bottom_depth
                        
                        if left_stratum_id and left_drill_id:
                            # 先通过基本验证
                            left_stratum_info = _get_validated_stratum_info(left_drill_id, left_stratum_id, left_bottom_depth)
                            if not left_stratum_info:
                                logger.error(f"左侧地层验证失败: {line}")
                                return False, f"左侧地层验证失败: 钻孔{left_drill_id}, 地层{left_stratum_id}"
                        
                        # 验证右侧地层（如果存在）
                        right_drill_id = line.get('drill_to')
                        if right_drill_id:
                            right_stratum_id = line.get('stratum2_id', left_stratum_id)
                            right_bottom_depth = line.get('stratum_order2', left_bottom_depth)  # 这里stratum_order2已经是bottom_depth
                            
                            # 先通过基本验证
                            right_stratum_info = _get_validated_stratum_info(right_drill_id, right_stratum_id, right_bottom_depth)
                            if not right_stratum_info:
                                logger.error(f"右侧地层验证失败: {line}")
                                return False, f"右侧地层验证失败: 钻孔{right_drill_id}, 地层{right_stratum_id}"
                    
                    return True, "验证通过"
                
                # 保存前的严格校验
                is_valid, validation_msg = _before_save_validation(line_info)
                if not is_valid:
                    logger.error(f"保存前验证失败: {validation_msg}")
                    QMessageBox.warning(self, "警告", f"保存前验证失败: {validation_msg}")
                    return
                
                # 插入新的连线
                insert_query = """
                INSERT INTO stratum_connections 
                (project_id, profile_id, stratum_order, stratum_order2, stratum_id, stratum2_id, drill_from_id, drill_to_id, 
                from_type, to_type, connection_type, is_auto, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """
                
                now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                
                # 去重：相同起点和终点的线只保存一条
                # 使用集合存储已处理的线标识
                processed_lines = set()
                # 存储已处理线的坐标信息，用于基于坐标差值的去重
                processed_line_coords = []
                
                # 辅助函数：检查两条线是否坐标相近（差值小于5单位视为同一线）
                def is_same_line_by_coords(new_start, new_end):
                    # 定义坐标差值阈值
                    COORD_TOLERANCE = 5.0
                    
                    for start, end in processed_line_coords:
                        # 检查正向匹配（新线的起点终点与已处理线的起点终点相近）
                        if (abs(new_start.x() - start.x()) < COORD_TOLERANCE and
                            abs(new_start.y() - start.y()) < COORD_TOLERANCE and
                            abs(new_end.x() - end.x()) < COORD_TOLERANCE and
                            abs(new_end.y() - end.y()) < COORD_TOLERANCE):
                            return True
                        # 检查反向匹配（新线的起点终点与已处理线的终点起点相近）
                        if (abs(new_start.x() - end.x()) < COORD_TOLERANCE and
                            abs(new_start.y() - end.y()) < COORD_TOLERANCE and
                            abs(new_end.x() - start.x()) < COORD_TOLERANCE and
                            abs(new_end.y() - start.y()) < COORD_TOLERANCE):
                            return True
                    return False
                
                # 辅助方法：查找对应地层
                def _find_corresponding_stratum(left_stratum, right_drill_id, connection_type, default_bottom_depth=None):
                    """
                    查找右侧钻孔对应地层
                    返回bottom_depth而不是stratum_order
                    """
                    try:
                        left_stratum_name = left_stratum['stratum_name']
                        left_layer_name = left_stratum['layer_name']
                        left_bottom_depth = left_stratum['bottom_depth']
                        
                        logger.info(f"开始查找对应地层: left_layer_name={left_layer_name}, right_drill_id={right_drill_id}, left_bottom_depth={left_bottom_depth}, default_bottom_depth={default_bottom_depth}")
                        
                        # 1. 优先使用layer_name进行精确匹配，这是最可靠的匹配方式
                        query = """
                        SELECT stratum_name, layer_name, stratum_order, bottom_depth
                        FROM drilling_strata
                        WHERE drilling_point_id = ? 
                          AND layer_name = ?
                        ORDER BY ABS(bottom_depth - ?)
                        LIMIT 1
                        """
                        result = db_manager.execute_query(query, (right_drill_id, left_layer_name, left_bottom_depth))
                        
                        if result:
                            matched_depth = result[0][3] if isinstance(result[0], (list, tuple)) else result[0]['bottom_depth']
                            logger.info(f"✅ 成功通过layer_name精确匹配到地层，bottom_depth={matched_depth}")
                            return result[0] if isinstance(result[0], dict) else {
                                'stratum_name': result[0][0],
                                'layer_name': result[0][1],
                                'stratum_order': result[0][2],
                                'bottom_depth': matched_depth  # 获取层底埋深
                            }
                        
                        # 2. 尝试使用layer_name和bottom_depth范围匹配
                        depth_min = left_bottom_depth - 3.0  # 扩大搜索范围
                        depth_max = left_bottom_depth + 3.0
                        query = """
                        SELECT stratum_name, layer_name, stratum_order, bottom_depth
                        FROM drilling_strata
                        WHERE drilling_point_id = ? 
                          AND layer_name = ?
                          AND bottom_depth BETWEEN ? AND ?
                        ORDER BY ABS(bottom_depth - ?)
                        LIMIT 1
                        """
                        result = db_manager.execute_query(query, (right_drill_id, left_layer_name, depth_min, depth_max, left_bottom_depth))
                        
                        if result:
                            matched_depth = result[0][3] if isinstance(result[0], (list, tuple)) else result[0]['bottom_depth']
                            logger.info(f"✅ 成功通过layer_name和深度范围匹配到地层，bottom_depth={matched_depth}")
                            return result[0] if isinstance(result[0], dict) else {
                                'stratum_name': result[0][0],
                                'layer_name': result[0][1],
                                'stratum_order': result[0][2],
                                'bottom_depth': matched_depth  # 获取层底埋深
                            }
                        
                        # 3. 如果layer_name匹配失败，尝试使用stratum_name匹配
                        query = """
                        SELECT stratum_name, layer_name, stratum_order, bottom_depth
                        FROM drilling_strata
                        WHERE drilling_point_id = ? 
                          AND stratum_name = ?
                        ORDER BY ABS(bottom_depth - ?)
                        LIMIT 1
                        """
                        result = db_manager.execute_query(query, (right_drill_id, left_stratum_name, left_bottom_depth))
                        
                        if result:
                            matched_depth = result[0][3] if isinstance(result[0], (list, tuple)) else result[0]['bottom_depth']
                            logger.info(f"✅ 成功通过stratum_name匹配到地层，bottom_depth={matched_depth}")
                            return result[0] if isinstance(result[0], dict) else {
                                'stratum_name': result[0][0],
                                'layer_name': result[0][1],
                                'stratum_order': result[0][2],
                                'bottom_depth': matched_depth  # 获取层底埋深
                            }
                        
                        # 4. 尝试模糊匹配layer_name
                        query = """
                        SELECT stratum_name, layer_name, stratum_order, bottom_depth
                        FROM drilling_strata
                        WHERE drilling_point_id = ? 
                          AND layer_name LIKE ?
                        ORDER BY ABS(bottom_depth - ?)
                        LIMIT 1
                        """
                        result = db_manager.execute_query(query, (right_drill_id, f"%{left_layer_name}%", left_bottom_depth))
                        
                        if result:
                            matched_depth = result[0][3] if isinstance(result[0], (list, tuple)) else result[0]['bottom_depth']
                            logger.info(f"✅ 成功通过模糊匹配layer_name到地层，bottom_depth={matched_depth}")
                            return result[0] if isinstance(result[0], dict) else {
                                'stratum_name': result[0][0],
                                'layer_name': result[0][1],
                                'stratum_order': result[0][2],
                                'bottom_depth': matched_depth  # 获取层底埋深
                            }
                        
                        # 5. 如果还是找不到，使用提供的默认值（这是关键！）
                        if default_bottom_depth is not None:
                            logger.info(f"使用提供的default_bottom_depth: {default_bottom_depth}")
                            return {
                                'stratum_name': left_stratum_name,
                                'layer_name': left_layer_name,
                                'stratum_order': 0,
                                'bottom_depth': default_bottom_depth  # 优先使用提供的default_bottom_depth
                            }
                        
                        # 6. 最后使用left_bottom_depth作为兜底
                        logger.warning(f"未找到右侧钻孔 {right_drill_id} 中对应地层，使用left_bottom_depth作为默认值: {left_bottom_depth}")
                        return {
                            'stratum_name': left_stratum_name,
                            'layer_name': left_layer_name,
                            'stratum_order': 0,
                            'bottom_depth': left_bottom_depth  # 使用左侧层底埋深作为默认值
                        }
                        
                    except Exception as e:
                        logger.error(f"查找对应地层失败: {str(e)}")
                        # 出错时优先使用提供的default_bottom_depth
                        final_depth = default_bottom_depth if default_bottom_depth is not None else left_bottom_depth
                        logger.info(f"出错时使用final_depth: {final_depth}")
                        return {
                            'stratum_name': left_stratum['stratum_name'],
                            'layer_name': left_stratum['layer_name'],
                            'stratum_order': 0,
                            'bottom_depth': final_depth  # 优先使用提供的默认值
                        }
                
                for line in line_info:
                    # 获取线的信息
                    stratum_id = line.get('stratum_id')
                    drill_from_id = line.get('drill_from')
                    drill_to_id = line.get('drill_to')
                    connection_type = line.get('type', 'top_to_top')
                    is_auto = line.get('is_auto', 0)
                    
                    # 初始值 - 设置合理的默认值，后续会通过数据库查询进一步验证和修正
                    stratum_order = line.get('stratum_order', 1)
                    stratum_order2 = stratum_order  # 默认与左侧层序相同，后续会通过数据库查询修正
                    stratum2_id = stratum_id  # 默认与左侧地层ID相同，后续会通过数据库查询修正
                    end_info = None
                    
                    # 对于手工绘制的线，如果缺少必要字段，尝试根据start_point和end_point获取地层信息
                    start_point = line.get('start_point')
                    end_point = line.get('end_point')
                    
                    if not (stratum_id and drill_from_id):
                        # 尝试从start_point获取地层信息
                        if start_point and hasattr(self.graphics_scene, 'items'):
                            # 获取起点附近的地层矩形
                            start_items = self.graphics_scene.items(start_point)
                            start_stratum = None
                            
                            for item in start_items:
                                if hasattr(item, 'stratum_info'):
                                    start_stratum = item
                                    break
                            
                            if start_stratum:
                                start_info = start_stratum.stratum_info
                                stratum_id = start_info.get('stratum_id')
                                drill_from_id = start_info.get('drill_id')
                                if 'bottom_depth' in start_info:
                                    stratum_order = start_info['bottom_depth']
                                elif 'stratum_order' in start_info:
                                    stratum_order = start_info['stratum_order']
                    
                    # 尝试从end_point获取右侧地层信息
                    if drill_to_id and end_point and hasattr(self.graphics_scene, 'items'):
                        # 获取终点附近的地层矩形
                        end_items = self.graphics_scene.items(end_point)
                        end_stratum = None
                        
                        for item in end_items:
                            if hasattr(item, 'stratum_info'):
                                end_stratum = item
                                break
                        
                        if end_stratum:
                            end_info = end_stratum.stratum_info
                            if 'bottom_depth' in end_info:
                                stratum_order2 = end_info['bottom_depth']
                                # 使用end_info中的地层信息构造stratum2_id
                                end_stratum_name = end_info.get('stratum_name', '')
                                end_layer_name = end_info.get('layer_name', '')
                                if end_stratum_name:
                                    stratum2_id = f"{end_stratum_name}-{end_layer_name}" if end_layer_name else end_stratum_name
                            elif 'stratum_order' in end_info:
                                stratum_order2 = end_info['stratum_order']
                    
                    # 确保必填字段存在
                    if not (stratum_id and drill_from_id):
                        logger.warning(f"缺少必要字段，跳过此连线: stratum_id={stratum_id}, drill_from_id={drill_from_id}")
                        continue
                    
                    # 基于坐标差值的重复线检查
                    if start_point and end_point:
                        if is_same_line_by_coords(start_point, end_point):
                            logger.info(f"跳过坐标相近的重复线: {stratum_id} - {drill_from_id} -> {drill_to_id}")
                            continue
                    
                    # 1. 验证左侧地层信息，确保与drilling_strata表一致
                    left_stratum_info = _get_validated_stratum_info(
                        drill_from_id, stratum_id, stratum_order
                    )
                    
                    if not left_stratum_info:
                        logger.warning(f"未找到左侧钻孔{drill_from_id}中对应地层{stratum_id}，跳过此连线")
                        continue
                    
                    # 构造正确的左侧stratum_id：stratum_name+layer_name
                    correct_stratum_id = f"{left_stratum_info['stratum_name']}-{left_stratum_info['layer_name']}" if left_stratum_info['layer_name'] else left_stratum_info['stratum_name']
                    correct_stratum_order = left_stratum_info.get('bottom_depth', left_stratum_info['stratum_order'])  # 使用层底埋深作为stratum_order
                    
                    logger.info(f"左侧钻孔地层信息已验证: {correct_stratum_id}, 层底埋深: {correct_stratum_order}, 钻孔ID: {drill_from_id}")
                    
                    # 2. 处理右侧钻孔地层信息（仅当有右侧钻孔时）
                    if drill_to_id:
                        # 先从line_info中获取原始的stratum_order2（这是正确的值！）
                        original_stratum_order2 = line.get('stratum_order2')
                        logger.info(f"从line_info获取原始stratum_order2: {original_stratum_order2}")
                        
                        # 先尝试使用end_info中的地层信息（如果有）
                        right_stratum_info = None
                        valid_end_info = False
                        
                        if end_info:
                            # 从end_info中获取右侧地层信息
                            end_stratum_name = end_info.get('stratum_name', '')
                            end_layer_name = end_info.get('layer_name', '')
                            end_bottom_depth = end_info.get('bottom_depth')
                            
                            # 验证end_info是否有效
                            if end_stratum_name and end_layer_name:
                                right_stratum_info = {
                                    'stratum_name': end_stratum_name,
                                    'layer_name': end_layer_name,
                                    'bottom_depth': end_bottom_depth,
                                    'stratum_order': end_info.get('stratum_order', 0)
                                }
                                valid_end_info = True
                                logger.info(f"从end_point获取到有效右侧地层信息: {right_stratum_info}, 钻孔ID: {drill_to_id}")
                            else:
                                logger.warning(f"从end_point获取到无效右侧地层信息: 缺少stratum_name或layer_name, 钻孔ID: {drill_to_id}")
                        
                        # 如果end_info无效，或者获取的信息不完整，则查找右侧对应地层
                        if not valid_end_info:
                            # 使用line_info中的原始stratum_order2作为default_bottom_depth
                            default_bd = original_stratum_order2 if original_stratum_order2 is not None else stratum_order2
                            right_stratum_info = _find_corresponding_stratum(
                                left_stratum_info, drill_to_id, connection_type, default_bd
                            )
                            logger.info(f"通过_find_corresponding_stratum获取右侧地层信息: {right_stratum_info}, 钻孔ID: {drill_to_id}")
                        
                        # 构造正确的右侧stratum2_id：stratum_name+layer_name
                        stratum2_id = f"{right_stratum_info['stratum_name']}-{right_stratum_info['layer_name']}" if right_stratum_info['layer_name'] else right_stratum_info['stratum_name']
                        
                        # 使用右侧地层的实际bottom_depth作为stratum_order2
                        # 但优先使用原始stratum_order2（如果存在），这是从line_info中直接获取的正确值
                        if original_stratum_order2 is not None:
                            stratum_order2 = original_stratum_order2
                            logger.info(f"优先使用line_info中的原始stratum_order2: {stratum_order2}")
                        else:
                            stratum_order2 = right_stratum_info.get('bottom_depth', right_stratum_info['stratum_order'])  # 使用层底埋深作为stratum_order2
                            logger.info(f"使用右侧地层的实际bottom_depth作为stratum_order2: {stratum_order2}")
                        
                        logger.info(f"最终确定右侧对应地层: {stratum2_id}, 层底埋深: {stratum_order2}, 钻孔ID: {drill_to_id}")
                    
                    # 使用验证后的正确值
                    stratum_id = correct_stratum_id
                    stratum_order = correct_stratum_order
                    
                    # 确定from_type和to_type
                    from_type = line.get('from_type')
                    to_type = line.get('to_type')
                    
                    # 无论是否有from_type和to_type，都根据connection_type确定
                    # 这样可以确保手工绘制的线也能根据实际连接类型保存
                    if connection_type in ['bottom_to_top']:
                        from_type = 'bottom'
                        to_type = 'top'
                    elif connection_type in ['top_to_bottom']:
                        from_type = 'top'
                        to_type = 'bottom'
                    elif connection_type in ['top_to_top']:
                        from_type = 'top'
                        to_type = 'top'
                    elif connection_type in ['bottom_to_bottom']:
                        from_type = 'bottom'
                        to_type = 'bottom'
                    elif connection_type in ['left_taper', 'right_taper']:
                        # 对于尖灭线，保持默认的from_type和to_type
                        from_type = from_type or 'top'
                        to_type = to_type or 'top'
                    else:
                        # 对于其他类型的线，根据start_point和end_point的位置关系确定连接类型
                        start_point = line.get('start_point')
                        end_point = line.get('end_point')
                        
                        # 尝试从start_point和end_point获取地层信息，确定连接类型
                        if start_point and end_point:
                            # 获取起点附近的地层矩形
                            start_items = self.graphics_scene.items(start_point)
                            end_items = self.graphics_scene.items(end_point)
                            
                            start_stratum = None
                            end_stratum = None
                            
                            for item in start_items:
                                if hasattr(item, 'stratum_info'):
                                    start_stratum = item
                                    break
                            
                            for item in end_items:
                                if hasattr(item, 'stratum_info'):
                                    end_stratum = item
                                    break
                            
                            if start_stratum and end_stratum:
                                # 计算起点和终点在地层中的位置
                                start_rect = start_stratum.rect()
                                end_rect = end_stratum.rect()
                                
                                # 计算起点距离地层顶部和底部的距离
                                start_top_dist = abs(start_point.y() - start_rect.top())
                                start_bottom_dist = abs(start_point.y() - start_rect.bottom())
                                end_top_dist = abs(end_point.y() - end_rect.top())
                                end_bottom_dist = abs(end_point.y() - end_rect.bottom())
                                
                                # 根据距离判断连接类型
                                if start_top_dist < start_bottom_dist and end_top_dist < end_bottom_dist:
                                    # 起点和终点都靠近地层顶部
                                    from_type = 'top'
                                    to_type = 'top'
                                    connection_type = 'top_to_top'
                                elif start_bottom_dist < start_top_dist and end_bottom_dist < end_top_dist:
                                    # 起点和终点都靠近地层底部
                                    from_type = 'bottom'
                                    to_type = 'bottom'
                                    connection_type = 'bottom_to_bottom'
                                elif start_bottom_dist < start_top_dist and end_top_dist < end_bottom_dist:
                                    # 起点靠近地层底部，终点靠近地层顶部
                                    from_type = 'bottom'
                                    to_type = 'top'
                                    connection_type = 'bottom_to_top'
                                elif start_top_dist < start_bottom_dist and end_bottom_dist < end_top_dist:
                                    # 起点靠近地层顶部，终点靠近地层底部
                                    from_type = 'top'
                                    to_type = 'bottom'
                                    connection_type = 'top_to_bottom'
                                else:
                                    # 默认使用top_to_top
                                    from_type = 'top'
                                    to_type = 'top'
                                    connection_type = 'top_to_top'
                            else:
                                # 无法确定地层信息，使用默认值
                                from_type = from_type or 'top'
                                to_type = to_type or 'top'
                                connection_type = connection_type or 'top_to_top'
                        else:
                            # 没有起点和终点信息，使用默认值
                            from_type = from_type or 'top'
                            to_type = to_type or 'top'
                            connection_type = connection_type or 'top_to_top'
                    
                    # 确保必填字段存在，drill_to_id可能为空（如尖灭线）
                    if stratum_id and drill_from_id:
                        # 对于尖灭线等单向连接，不需要stratum2_id和stratum_order2
                        if not drill_to_id:
                            # 单向连接（如尖灭线），stratum2_id和stratum_order2可以为空
                            logger.info(f"处理单向连接（如尖灭线）: drill_from_id={drill_from_id}, stratum_id={stratum_id}")
                        else:
                            # 双向连接，stratum2_id和stratum_order2已经在前面通过_find_corresponding_stratum方法正确获取
                            logger.info(f"最终确定的stratum2_id: {stratum2_id} (drill_to_id: {drill_to_id}), stratum_order2: {stratum_order2}")
                        
                        # 生成线的唯一标识，用于去重
                        # 对于双向连接（如top_to_top, bottom_to_bottom），确保标识唯一，不受钻孔顺序影响
                        if connection_type in ['top_to_top', 'bottom_to_bottom', 'bottom_to_top', 'top_to_bottom']:
                            # 双向连接，根据钻孔ID和地层ID生成唯一标识
                            # 确保标识唯一，不受钻孔顺序影响
                            if drill_from_id and drill_to_id:
                                # 对钻孔ID和地层ID排序，确保相同连接生成相同标识
                                drill_ids = sorted([drill_from_id, drill_to_id])
                                stratum_ids = sorted([stratum_id, stratum2_id])
                                # 生成线标识
                                line_key = f"{connection_type}:{drill_ids[0]}:{drill_ids[1]}:{stratum_ids[0]}:{stratum_ids[1]}:{from_type}:{to_type}"
                            else:
                                # 单向连接（如尖灭线），直接使用当前参数生成标识
                                line_key = f"{connection_type}:{drill_from_id}:{drill_to_id}:{stratum_id}:{stratum2_id}:{from_type}:{to_type}"
                        else:
                            # 其他连接类型，直接使用当前参数生成标识
                            line_key = f"{connection_type}:{drill_from_id}:{drill_to_id}:{stratum_id}:{stratum2_id}:{from_type}:{to_type}"
                        
                        # 检查是否已经处理过这条线
                        if line_key in processed_lines:
                            logger.info(f"跳过重复线: {line_key}")
                            continue
                        
                        # 记录已处理的线标识
                        processed_lines.add(line_key)
                        
                        # 将当前线的坐标添加到已处理列表，用于基于坐标差值的去重
                        if start_point and end_point:
                            processed_line_coords.append((start_point, end_point))
                        
                        logger.info(f"插入数据到stratum_connections表: {current_project_id}, {profile_id}, {stratum_order}, {stratum_order2}, {stratum_id}, {stratum2_id}, {drill_from_id}, {drill_to_id}, {from_type}, {to_type}, {connection_type}, {is_auto}")
                        try:
                            db_manager.execute_update(
                            insert_query, 
                            (current_project_id, profile_id, stratum_order, stratum_order2, stratum_id, stratum2_id, drill_from_id, drill_to_id, 
                             from_type, to_type, connection_type, is_auto, now, now)
                        )
                        except Exception as insert_error:
                            logger.error(f"插入数据失败: {str(insert_error)}")
                
                QMessageBox.information(self, "成功", "地层连线已保存到数据库")
            except Exception as db_error:
                logger.error(f"保存地层连线到数据库失败: {str(db_error)}")
                QMessageBox.warning(self, "警告", f"保存地层连线到数据库失败: {str(db_error)}")
        except Exception as e:
            logger.error(f"保存地层连线失败: {str(e)}")
            QMessageBox.warning(self, "警告", f"保存地层连线失败: {str(e)}")
    
    def add_hint(self, hint_text, is_error=False):
        """
        添加地层连线提示
        
        Args:
            hint_text: 提示文本
            is_error: 是否为错误提示
        """
        from PyQt5.QtWidgets import QListWidgetItem
        from PyQt5.QtCore import Qt
        from PyQt5.QtGui import QColor
        
        item = QListWidgetItem(hint_text)
        if is_error:
            item.setForeground(QColor(255, 0, 0))
        else:
            item.setForeground(QColor(0, 0, 255))
        
        if hasattr(self, 'hint_listbox'):
            self.hint_listbox.addItem(item)
            # 保持滚动到底部
            self.hint_listbox.scrollToBottom()
            # 限制最多显示10条提示
            if self.hint_listbox.count() > 10:
                self.hint_listbox.takeItem(0)
    
    def clear_hints(self):
        """
        清除所有提示
        """
        if hasattr(self, 'hint_listbox'):
            self.hint_listbox.clear()
    
    def update_button_states(self, has_connections=False):
        """
        更新底部按钮的可用性
        
        Args:
            has_connections: 是否有地层连线
        """
        # 根据是否有地层连线更新生成剖面图按钮的可用性
        if hasattr(self, 'generate_profile_btn'):
            self.generate_profile_btn.setEnabled(has_connections)
            
        # 添加提示信息
        if has_connections:
            self.add_hint("地层连线已完成，可以生成剖面图")
        else:
            self.add_hint("请先完成地层连线")
    
    def on_stratum_connected(self, connection_info):
        """
        地层连线完成信号处理
        
        Args:
            connection_info: 连线信息
        """
        # 显示连线提示
        if connection_info:
            drill_from = connection_info.get('drill_from', '')
            drill_to = connection_info.get('drill_to', '')
            stratum_id = connection_info.get('stratum_id', '')
            connection_type = connection_info.get('type', '')
            
            hint_text = f"已连接 {drill_from} 和 {drill_to} 的 {stratum_id} 地层 ({connection_type})"
            self.add_hint(hint_text)
        
        # 更新按钮状态
        self.update_button_states(has_connections=True)
    
    def load_stratum_connections(self):
        """
        加载已保存的地层连线
        """
        try:
            self.update_hint("开始加载已保存的地层连线...")
            
            # 获取当前选中的剖面线ID
            selected_items = self.profile_list.selectedItems()
            if not selected_items:
                self.update_hint("加载失败: 请先选择一个剖面线")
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
    


