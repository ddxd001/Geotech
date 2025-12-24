#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
地层连线表与地层数据表一致性修复模块
解决stratum_order、stratum_order2、stratum_id、stratum2_id字段不一致问题
"""

import logging
import os
import sys
from datetime import datetime
from typing import List, Dict, Tuple, Optional, Any

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

logger = logging.getLogger(__name__)


class StratumConnectionConsistencyFixer:
    """
    地层连线表与地层数据表一致性修复类
    """
    
    def __init__(self, business_manager=None, db_manager=None):
        """
        初始化修复器
        
        Args:
            business_manager: 业务管理器实例
            db_manager: 数据库管理器实例
        """
        self.business_manager = business_manager
        self.db_manager = db_manager
        self.current_project_id = None
        
        # 设置当前项目ID
        if business_manager:
            if hasattr(business_manager, 'get_current_project_id'):
                self.current_project_id = business_manager.get_current_project_id()
            elif hasattr(business_manager, 'current_project_id'):
                self.current_project_id = business_manager.current_project_id
    
    def fix_stratum_connections_consistency(self, profile_id=None):
        """
        修复地层连线表与地层数据表的一致性
        
        Args:
            profile_id: 剖面线ID，如果为None则修复所有剖面线
            
        Returns:
            tuple: (修复的连接数量, 错误信息列表)
        """
        try:
            logger.info("开始修复地层连线表与地层数据表的一致性")
            
            # 验证数据库连接
            if not self._validate_database_connection():
                return 0, ["数据库连接验证失败"]
            
            # 获取需要修复的剖面线列表
            profile_ids = self._get_profile_ids_to_fix(profile_id)
            if not profile_ids:
                return 0, ["未找到需要修复的剖面线"]
            
            fixed_count = 0
            errors = []
            
            # 遍历每个剖面线，修复其地层连线
            for pid in profile_ids:
                try:
                    count, profile_errors = self._fix_profile_stratum_connections(pid)
                    fixed_count += count
                    errors.extend(profile_errors)
                except Exception as e:
                    error_msg = f"修复剖面线 {pid} 的地层连线失败: {str(e)}"
                    logger.error(error_msg)
                    errors.append(error_msg)
            
            logger.info(f"地层连线一致性修复完成，共修复 {fixed_count} 条连线")
            return fixed_count, errors
            
        except Exception as e:
            error_msg = f"修复地层连线一致性失败: {str(e)}"
            logger.error(error_msg)
            return 0, [error_msg]
    
    def _validate_database_connection(self):
        """
        验证数据库连接
        
        Returns:
            bool: 连接是否有效
        """
        try:
            if not self.db_manager:
                logger.error("数据库管理器未设置")
                return False
            
            # 检查数据库管理器是否有必要的方法
            required_methods = ['execute_query', 'execute_update']
            for method in required_methods:
                if not hasattr(self.db_manager, method) or not callable(getattr(self.db_manager, method)):
                    logger.error(f"数据库管理器缺少必要方法: {method}")
                    return False
            
            # 测试查询
            test_query = "SELECT 1"
            result = self.db_manager.execute_query(test_query)
            if not result:
                logger.error("数据库连接测试失败")
                return False
                
            return True
        except Exception as e:
            logger.error(f"数据库连接验证失败: {str(e)}")
            return False
    
    def _get_profile_ids_to_fix(self, profile_id=None):
        """
        获取需要修复的剖面线ID列表
        
        Args:
            profile_id: 指定的剖面线ID，如果为None则获取所有剖面线
            
        Returns:
            list: 剖面线ID列表
        """
        try:
            if profile_id:
                # 检查指定的剖面线是否存在
                query = "SELECT id FROM profile_lines WHERE id = ?"
                result = self.db_manager.execute_query(query, (profile_id,))
                if result:
                    return [profile_id]
                else:
                    logger.warning(f"未找到剖面线ID: {profile_id}")
                    return []
            else:
                # 获取当前项目下的所有剖面线
                query = "SELECT id FROM profile_lines WHERE project_id = ?"
                result = self.db_manager.execute_query(query, (self.current_project_id,))
                return [row['id'] if isinstance(row, dict) else row[0] for row in result]
        except Exception as e:
            logger.error(f"获取剖面线ID列表失败: {str(e)}")
            return []
    
    def _fix_profile_stratum_connections(self, profile_id):
        """
        修复指定剖面线的地层连线一致性
        
        Args:
            profile_id: 剖面线ID
            
        Returns:
            tuple: (修复的连接数量, 错误信息列表)
        """
        try:
            logger.info(f"开始修复剖面线 {profile_id} 的地层连线一致性")
            
            # 获取该剖面线的所有地层连线
            connections = self._get_stratum_connections(profile_id)
            if not connections:
                logger.info(f"剖面线 {profile_id} 没有地层连线需要修复")
                return 0, []
            
            fixed_count = 0
            errors = []
            
            # 修复每条地层连线
            for conn in connections:
                try:
                    if self._fix_single_connection(conn):
                        fixed_count += 1
                except Exception as e:
                    error_msg = f"修复连线 {conn.get('id', '未知')} 失败: {str(e)}"
                    logger.error(error_msg)
                    errors.append(error_msg)
            
            logger.info(f"剖面线 {profile_id} 修复完成，修复了 {fixed_count} 条连线")
            return fixed_count, errors
            
        except Exception as e:
            error_msg = f"修复剖面线 {profile_id} 的地层连线失败: {str(e)}"
            logger.error(error_msg)
            return 0, [error_msg]
    
    def _get_stratum_connections(self, profile_id):
        """
        获取指定剖面线的地层连线数据
        
        Args:
            profile_id: 剖面线ID
            
        Returns:
            list: 地层连线列表
        """
        try:
            query = """
                SELECT 
                    sc.id, sc.project_id, sc.profile_id, 
                    sc.stratum_id, sc.stratum_order, 
                    sc.stratum2_id, sc.stratum_order2,
                    sc.drill_from_id, sc.drill_to_id,
                    sc.from_type, sc.to_type, sc.connection_type, sc.is_auto
                FROM stratum_connections sc
                WHERE sc.profile_id = ? AND sc.project_id = ?
            """
            params = (profile_id, self.current_project_id)
            result = self.db_manager.execute_query(query, params)
            
            # 转换为字典列表
            connections = []
            for row in result:
                if isinstance(row, dict):
                    connections.append(row)
                else:
                    # 转换为字典
                    conn_dict = {
                        'id': row[0],
                        'project_id': row[1],
                        'profile_id': row[2],
                        'stratum_id': row[3],
                        'stratum_order': row[4],
                        'stratum2_id': row[5],
                        'stratum_order2': row[6],
                        'drill_from_id': row[7],
                        'drill_to_id': row[8],
                        'from_type': row[9],
                        'to_type': row[10],
                        'connection_type': row[11],
                        'is_auto': row[12]
                    }
                    connections.append(conn_dict)
            
            logger.info(f"获取到剖面线 {profile_id} 的 {len(connections)} 条地层连线")
            return connections
        except Exception as e:
            logger.error(f"获取地层连线数据失败: {str(e)}")
            return []
    
    def _fix_single_connection(self, connection):
        """
        修复单条地层连线的一致性
        
        Args:
            connection: 地层连线数据
            
        Returns:
            bool: 是否成功修复
        """
        try:
            # 获取连线ID
            connection_id = connection['id']
            
            # 验证左侧钻孔和地层
            left_valid, left_stratum_data = self._validate_stratum_data(
                connection['drill_from_id'], 
                connection['stratum_id'], 
                connection['stratum_order']
            )
            
            # 验证右侧钻孔和地层（如果存在）
            right_valid = True
            right_stratum_data = None
            
            if connection['drill_to_id']:
                right_valid, right_stratum_data = self._validate_stratum_data(
                    connection['drill_to_id'],
                    connection.get('stratum2_id', connection['stratum_id']),
                    connection.get('stratum_order2', connection['stratum_order'])
                )
            
            # 如果两侧地层都有效，不需要修复
            if left_valid and right_valid:
                logger.debug(f"连线 {connection_id} 数据一致，无需修复")
                return False
            
            # 需要修复
            updates = {}
            
            # 修复左侧地层信息
            if not left_valid and left_stratum_data:
                updates['stratum_id'] = left_stratum_data['stratum_id']
                updates['stratum_order'] = left_stratum_data['stratum_order']
                logger.info(f"连线 {connection_id} 左侧地层信息需要修复")
            
            # 修复右侧地层信息
            if connection['drill_to_id'] and not right_valid and right_stratum_data:
                updates['stratum2_id'] = right_stratum_data['stratum_id']
                updates['stratum_order2'] = right_stratum_data['stratum_order']
                logger.info(f"连线 {connection_id} 右侧地层信息需要修复")
            
            # 如果没有需要修复的字段，记录并返回
            if not updates:
                logger.warning(f"连线 {connection_id} 数据不一致但无法修复")
                return False
            
            # 执行更新
            if self._update_connection(connection_id, updates):
                logger.info(f"成功修复连线 {connection_id}")
                return True
            else:
                logger.error(f"修复连线 {connection_id} 失败")
                return False
                
        except Exception as e:
            logger.error(f"修复单条连线失败: {str(e)}")
            return False
    
    def _validate_stratum_data(self, drill_id, stratum_id, bottom_depth):
        """
        验证地层数据的一致性
        
        Args:
            drill_id: 钻孔ID或钻孔编号
            stratum_id: 地层ID
            bottom_depth: 层底埋深
            
        Returns:
            tuple: (是否有效, 正确的地层数据)
        """
        try:
            # 1. 获取钻孔的数字ID
            actual_drill_id = drill_id
            
            # 如果drill_id是字符串（如ZK01、ZK02），则查询对应的数字ID
            if isinstance(drill_id, str) and not drill_id.isdigit():
                # 查询drilling_points表，获取对应的数字ID
                query = """
                SELECT id FROM drilling_points WHERE point_code = ?
                LIMIT 1
                """
                result = self.db_manager.execute_query(query, (drill_id,))
                
                if result:
                    actual_drill_id = result[0]['id'] if isinstance(result[0], dict) else result[0][0]
                else:
                    # 如果找不到对应的数字ID，尝试直接使用drill_id作为数字ID
                    try:
                        actual_drill_id = int(drill_id)
                    except ValueError:
                        logger.warning(f"未找到钻孔 {drill_id} 对应的数字ID")
                        return False, None
            
            # 2. 查询钻孔中的地层数据
            query = """
                SELECT 
                    ds.stratum_name, ds.layer_name, ds.bottom_depth,
                    (ds.stratum_name || '-' || ds.layer_name) as full_stratum_id
                FROM drilling_strata ds
                WHERE ds.drilling_point_id = ? 
                AND (ds.stratum_name = ? OR ds.layer_name = ? OR (ds.stratum_name || '-' || ds.layer_name) = ?)
            """
            params = (actual_drill_id, stratum_id, stratum_id, stratum_id)
            result = self.db_manager.execute_query(query, params)
            
            if not result:
                # 没有找到完全匹配的地层，尝试查找最接近的地层
                return self._find_closest_stratum(drill_id, stratum_id, bottom_depth)
            
            # 找到匹配的地层
            stratum_data = result[0] if isinstance(result[0], dict) else {
                'stratum_name': result[0][0],
                'layer_name': result[0][1],
                'bottom_depth': result[0][2],
                'full_stratum_id': result[0][3]
            }
            
            # 检查地层ID是否匹配
            expected_stratum_id = f"{stratum_data['stratum_name']}-{stratum_data['layer_name']}"
            if stratum_id == expected_stratum_id:
                return True, stratum_data
            else:
                # 地层ID不匹配，需要修复
                stratum_data['stratum_id'] = expected_stratum_id
                return False, stratum_data
                
        except Exception as e:
            logger.error(f"验证地层数据失败: {str(e)}")
            return False, None
    
    def _find_closest_stratum(self, drill_id, stratum_id, bottom_depth):
        """
        查找最接近的地层数据
        
        Args:
            drill_id: 钻孔ID或钻孔编号
            stratum_id: 地层ID
            bottom_depth: 层底埋深
            
        Returns:
            tuple: (是否找到接近的地层, 地层数据)
        """
        try:
            # 1. 获取钻孔的数字ID
            actual_drill_id = drill_id
            
            # 如果drill_id是字符串（如ZK01、ZK02），则查询对应的数字ID
            if isinstance(drill_id, str) and not drill_id.isdigit():
                # 查询drilling_points表，获取对应的数字ID
                query = """
                SELECT id FROM drilling_points WHERE point_code = ?
                LIMIT 1
                """
                result = self.db_manager.execute_query(query, (drill_id,))
                
                if result:
                    actual_drill_id = result[0]['id'] if isinstance(result[0], dict) else result[0][0]
                else:
                    # 如果找不到对应的数字ID，尝试直接使用drill_id作为数字ID
                    try:
                        actual_drill_id = int(drill_id)
                    except ValueError:
                        logger.warning(f"未找到钻孔 {drill_id} 对应的数字ID")
                        return False, None
            
            # 2. 策略1: 按地层名称查找
            query1 = """
                SELECT 
                    ds.stratum_name, ds.layer_name, ds.bottom_depth,
                    (ds.stratum_name || '-' || ds.layer_name) as full_stratum_id
                FROM drilling_strata ds
                WHERE ds.drilling_point_id = ? 
                AND (ds.stratum_name = ? OR ds.layer_name = ? OR (ds.stratum_name || '-' || ds.layer_name) = ?)
                LIMIT 1
            """
            params1 = (actual_drill_id, stratum_id, stratum_id, stratum_id)
            result1 = self.db_manager.execute_query(query1, params1)
            
            if result1:
                stratum_data = result1[0] if isinstance(result1[0], dict) else {
                    'stratum_name': result1[0][0],
                    'layer_name': result1[0][1],
                    'bottom_depth': result1[0][2],
                    'full_stratum_id': result1[0][3]
                }
                stratum_data['stratum_id'] = f"{stratum_data['stratum_name']}-{stratum_data['layer_name']}"
                return False, stratum_data  # 地层ID不匹配，需要修复
            
            # 3. 策略2: 查找该钻孔中的所有地层，按名称相似度排序
            query3 = """
                SELECT 
                    ds.stratum_name, ds.layer_name, ds.bottom_depth,
                    (ds.stratum_name || '-' || ds.layer_name) as full_stratum_id
                FROM drilling_strata ds
                WHERE ds.drilling_point_id = ?
                ORDER BY 
                    CASE 
                        WHEN ds.stratum_name LIKE ? THEN 1
                        WHEN ds.layer_name LIKE ? THEN 2
                        ELSE 3
                    END
                LIMIT 1
            """
            search_pattern = f"%{stratum_id}%"
            params3 = (actual_drill_id, search_pattern, search_pattern)
            result3 = self.db_manager.execute_query(query3, params3)
            
            if result3:
                stratum_data = result3[0] if isinstance(result3[0], dict) else {
                    'stratum_name': result3[0][0],
                    'layer_name': result3[0][1],
                    'bottom_depth': result3[0][2],
                    'full_stratum_id': result3[0][3]
                }
                stratum_data['stratum_id'] = f"{stratum_data['stratum_name']}-{stratum_data['layer_name']}"
                return False, stratum_data  # 地层ID不匹配，需要修复
            
            # 没有找到任何匹配的地层
            logger.warning(f"在钻孔 {drill_id} 中未找到地层 {stratum_id}")
            return False, None
            
        except Exception as e:
            logger.error(f"查找接近地层失败: {str(e)}")
            return False, None
    
    def _update_connection(self, connection_id, updates):
        """
        更新地层连线数据
        
        Args:
            connection_id: 连线ID
            updates: 需要更新的字段和值
            
        Returns:
            bool: 是否更新成功
        """
        try:
            if not updates:
                return True  # 没有需要更新的字段
            
            # 构建UPDATE语句
            set_clause = ', '.join([f"{k} = ?" for k in updates.keys()])
            query = f"UPDATE stratum_connections SET {set_clause} WHERE id = ?"
            params = list(updates.values()) + [connection_id]
            
            # 执行更新
            result = self.db_manager.execute_update(query, params)
            if result:
                logger.info(f"成功更新连线 {connection_id}: {updates}")
                return True
            else:
                logger.error(f"更新连线 {connection_id} 失败")
                return False
                
        except Exception as e:
            logger.error(f"更新地层连线失败: {str(e)}")
            return False
    
    def validate_stratum_connections_consistency(self, profile_id=None):
        """
        验证地层连线表与地层数据表的一致性
        
        Args:
            profile_id: 剖面线ID，如果为None则验证所有剖面线
            
        Returns:
            dict: 验证结果
        """
        try:
            logger.info("开始验证地层连线表与地层数据表的一致性")
            
            # 验证数据库连接
            if not self._validate_database_connection():
                return {
                    'success': False,
                    'message': '数据库连接验证失败',
                    'inconsistent_count': 0,
                    'inconsistent_connections': []
                }
            
            # 获取需要验证的剖面线列表
            profile_ids = self._get_profile_ids_to_fix(profile_id)
            if not profile_ids:
                return {
                    'success': True,
                    'message': '未找到需要验证的剖面线',
                    'inconsistent_count': 0,
                    'inconsistent_connections': []
                }
            
            inconsistent_connections = []
            
            # 遍历每个剖面线，验证其地层连线
            for pid in profile_ids:
                try:
                    profile_inconsistent = self._validate_profile_stratum_connections(pid)
                    inconsistent_connections.extend(profile_inconsistent)
                except Exception as e:
                    logger.error(f"验证剖面线 {pid} 的地层连线失败: {str(e)}")
            
            result = {
                'success': True,
                'message': f'验证完成，共发现 {len(inconsistent_connections)} 条不一致的连线',
                'inconsistent_count': len(inconsistent_connections),
                'inconsistent_connections': inconsistent_connections
            }
            
            logger.info(f"地层连线一致性验证完成，发现 {len(inconsistent_connections)} 条不一致的连线")
            return result
            
        except Exception as e:
            error_msg = f"验证地层连线一致性失败: {str(e)}"
            logger.error(error_msg)
            return {
                'success': False,
                'message': error_msg,
                'inconsistent_count': 0,
                'inconsistent_connections': []
            }
    
    def _validate_profile_stratum_connections(self, profile_id):
        """
        验证指定剖面线的地层连线一致性
        
        Args:
            profile_id: 剖面线ID
            
        Returns:
            list: 不一致的连线列表
        """
        try:
            # 获取该剖面线的所有地层连线
            connections = self._get_stratum_connections(profile_id)
            if not connections:
                return []
            
            inconsistent_connections = []
            
            # 验证每条地层连线
            for conn in connections:
                is_consistent, issues = self._validate_single_connection(conn)
                if not is_consistent:
                    inconsistent_connections.append({
                        'connection_id': conn['id'],
                        'profile_id': profile_id,
                        'issues': issues,
                        'current_data': {
                            'stratum_id': conn.get('stratum_id'),
                            'stratum_order': conn.get('stratum_order'),
                            'stratum2_id': conn.get('stratum2_id'),
                            'stratum_order2': conn.get('stratum_order2'),
                            'drill_from_id': conn.get('drill_from_id'),
                            'drill_to_id': conn.get('drill_to_id')
                        }
                    })
            
            return inconsistent_connections
            
        except Exception as e:
            logger.error(f"验证剖面线 {profile_id} 的地层连线失败: {str(e)}")
            return []
    
    def _validate_single_connection(self, connection):
        """
        验证单条地层连线的一致性
        
        Args:
            connection: 地层连线数据
            
        Returns:
            tuple: (是否一致, 问题描述列表)
        """
        issues = []
        
        # 验证左侧钻孔和地层
        left_valid, left_issue = self._check_stratum_consistency(
            connection['drill_from_id'], 
            connection['stratum_id'], 
            connection['stratum_order'],
            '左侧'
        )
        if not left_valid:
            issues.append(left_issue)
        
        # 验证右侧钻孔和地层（如果存在）
        if connection['drill_to_id']:
            right_valid, right_issue = self._check_stratum_consistency(
                connection['drill_to_id'],
                connection.get('stratum2_id', connection['stratum_id']),
                connection.get('stratum_order2', connection['stratum_order']),
                '右侧'
            )
            if not right_valid:
                issues.append(right_issue)
        
        return len(issues) == 0, issues
    
    def _check_stratum_consistency(self, drill_id, stratum_id, stratum_order, side):
        """
        检查地层数据的一致性
        
        Args:
            drill_id: 钻孔ID
            stratum_id: 地层ID
            stratum_order: 地层层序
            side: 左侧或右侧标识
            
        Returns:
            tuple: (是否一致, 问题描述)
        """
        try:
            # 查询钻孔中的地层数据
            query = """
                SELECT 
                    ds.stratum_name, ds.layer_name, ds.stratum_order,
                    CONCAT(ds.stratum_name, '-', ds.layer_name) as full_stratum_id
                FROM drilling_strata ds
                WHERE ds.drilling_point_id = ? 
                AND (ds.stratum_name = ? OR ds.layer_name = ? OR CONCAT(ds.stratum_name, '-', ds.layer_name) = ?)
                AND ds.stratum_order = ?
            """
            params = (drill_id, stratum_id, stratum_id, stratum_id, stratum_order)
            result = self.db_manager.execute_query(query, params)
            
            if not result:
                return False, f"{side}钻孔 {drill_id} 中未找到地层 {stratum_id} (层序 {stratum_order})"
            
            # 检查地层ID是否匹配
            stratum_data = result[0] if isinstance(result[0], dict) else {
                'stratum_name': result[0][0],
                'layer_name': result[0][1],
                'stratum_order': result[0][2],
                'full_stratum_id': result[0][3]
            }
            
            expected_stratum_id = f"{stratum_data['stratum_name']}-{stratum_data['layer_name']}"
            if stratum_id != expected_stratum_id:
                return False, f"{side}地层ID不匹配: 连线中为 {stratum_id}, 地层表中为 {expected_stratum_id}"
            
            return True, ""
                
        except Exception as e:
            return False, f"验证{side}地层数据失败: {str(e)}"
    
    def generate_consistency_report(self, profile_id=None, output_file=None):
        """
        生成地层连线一致性报告
        
        Args:
            profile_id: 剖面线ID，如果为None则生成所有剖面线的报告
            output_file: 输出文件路径，如果为None则只返回报告内容
            
        Returns:
            str: 报告内容
        """
        try:
            # 验证一致性
            validation_result = self.validate_stratum_connections_consistency(profile_id)
            
            # 生成报告
            report = self._generate_report_content(validation_result, profile_id)
            
            # 保存到文件（如果指定了输出文件）
            if output_file:
                with open(output_file, 'w', encoding='utf-8') as f:
                    f.write(report)
                logger.info(f"一致性报告已保存到: {output_file}")
            
            return report
            
        except Exception as e:
            error_msg = f"生成一致性报告失败: {str(e)}"
            logger.error(error_msg)
            return error_msg
    
    def _generate_report_content(self, validation_result, profile_id):
        """
        生成报告内容
        
        Args:
            validation_result: 验证结果
            profile_id: 剖面线ID
            
        Returns:
            str: 报告内容
        """
        report_lines = []
        report_lines.append("=" * 80)
        report_lines.append("地层连线表与地层数据表一致性报告")
        report_lines.append("=" * 80)
        report_lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append(f"项目ID: {self.current_project_id}")
        report_lines.append(f"剖面线ID: {profile_id if profile_id else '全部'}")
        report_lines.append("")
        
        if not validation_result['success']:
            report_lines.append(f"验证失败: {validation_result['message']}")
        else:
            report_lines.append(f"验证结果: {validation_result['message']}")
            report_lines.append(f"不一致的连线数量: {validation_result['inconsistent_count']}")
            report_lines.append("")
            
            if validation_result['inconsistent_count'] > 0:
                report_lines.append("不一致的连线详情:")
                report_lines.append("-" * 40)
                
                for conn in validation_result['inconsistent_connections']:
                    report_lines.append(f"连线ID: {conn['connection_id']}")
                    report_lines.append(f"剖面线ID: {conn['profile_id']}")
                    report_lines.append(f"问题: {', '.join(conn['issues'])}")
                    report_lines.append(f"当前数据:")
                    for key, value in conn['current_data'].items():
                        report_lines.append(f"  {key}: {value}")
                    report_lines.append("-" * 40)
        
        return "\n".join(report_lines)