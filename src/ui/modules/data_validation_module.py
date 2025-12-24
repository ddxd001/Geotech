#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据校验模块
实现所有输入数据的校验功能，包括地层数据、原位测试数据、土工试验数据和水质简分析数据
"""

import re
import logging
from typing import Dict, List, Tuple, Any, Optional
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QTextEdit, QTabWidget, QProgressBar, QMessageBox,
    QSplitter, QGroupBox, QFormLayout, QCheckBox, QComboBox
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QFont, QColor
from src.database.db_manager import DatabaseManager

# 配置日志
logger = logging.getLogger('data_validation')


class ValidationResult:
    """校验结果类"""
    
    def __init__(self, data_type: str, field: str, value: Any, 
                 rule: str, status: str, message: str, severity: str = "info",
                 borehole_id: str = None, data_item_id: Any = None):
        self.data_type = data_type  # 数据类型：stratum, insitu_test, soil_test, water_quality
        self.field = field          # 字段名
        self.value = value          # 字段值
        self.rule = rule            # 校验规则
        self.status = status        # 状态：pass, warning, error
        self.message = message      # 校验消息
        self.severity = severity    # 严重程度：info, warning, error
        self.borehole_id = borehole_id  # 钻孔ID
        self.data_item_id = data_item_id  # 数据项ID（如地层ID、测试ID等）
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'data_type': self.data_type,
            'field': self.field,
            'value': str(self.value),
            'rule': self.rule,
            'status': self.status,
            'message': self.message,
            'severity': self.severity,
            'borehole_id': self.borehole_id,
            'data_item_id': self.data_item_id
        }


class DataValidator:
    """数据校验器基类"""
    
    def __init__(self):
        self.results: List[ValidationResult] = []
    
    def validate(self, data: Dict[str, Any]) -> List[ValidationResult]:
        """执行校验"""
        self.results = []
        self._validate_format(data)
        self._validate_logic(data)
        self._validate_relations(data)
        return self.results
    
    def _validate_format(self, data: Dict[str, Any]):
        """格式校验（子类实现）"""
        pass
    
    def _validate_logic(self, data: Dict[str, Any]):
        """逻辑校验（子类实现）"""
        pass
    
    def _validate_relations(self, data: Dict[str, Any]):
        """关联校验（子类实现）"""
        pass
    
    def _add_result(self, data_type: str, field: str, value: Any, 
                   rule: str, status: str, message: str, severity: str = "info",
                   borehole_id: str = None, data_item_id: Any = None):
        """添加校验结果"""
        result = ValidationResult(data_type, field, value, rule, status, message, severity, borehole_id, data_item_id)
        self.results.append(result)


class DateValidator(DataValidator):
    """日期和管理员字段校验器"""
    
    def _validate_logic(self, data: Dict[str, Any]):
        """检查日期和管理员字段"""
        # 检查日期字段格式
        date_fields = ['survey_date', 'start_date', 'end_date', 'survey_date', 
                      'initial_water_date', 'stable_water_date', 'test_date', 
                      'created_at', 'updated_at']
        
        for field in date_fields:
            if field in data:
                date_value = data[field]
                if date_value:
                    # 简单的日期格式检查
                    import re
                    date_pattern = r'^\d{4}-\d{2}-\d{2}( \d{2}:\d{2}:\d{2})?$'
                    if not re.match(date_pattern, str(date_value)):
                        self._add_result(
                            'common', field, date_value,
                            '日期格式', 'error',
                            f'{field}字段日期格式错误，应为YYYY-MM-DD或YYYY-MM-DD HH:MM:SS',
                            'error'
                        )
                else:
                    self._add_result(
                        'common', field, date_value,
                        '必填字段', 'warning',
                        f'{field}字段为空，建议补充',
                        'warning'
                    )
        
        # 检查管理员/责任人字段
        admin_fields = ['responsible_person', 'created_by', 'operator', 'survey_unit', 
                       'construction_unit', 'client']
        
        for field in admin_fields:
            if field in data and not data[field]:
                self._add_result(
                    'common', field, data[field],
                    '必填字段', 'warning',
                    f'{field}字段为空，建议补充',
                    'warning'
                )


class DatabaseUpdater:
    """数据库更新器类，用于更新数据库字段内容"""
    
    def __init__(self, db_manager: DatabaseManager, project_id: str = None):
        self.db_manager = db_manager
        self.updated_count = 0
        self.project_id = project_id  # 当前项目ID，用于过滤数据
    
    def update_all_data(self):
        """更新所有数据，只处理当前项目的数据"""
        logger.info(f"开始更新数据库数据，项目ID: {self.project_id}...")
        
        try:
            # 连接数据库
            if not self.db_manager.is_connected:
                if not self.db_manager.connect():
                    logger.error("数据库连接失败，无法执行更新")
                    return False
            
            # 先添加所需的列
            self._add_required_columns()
            
            # 执行各项更新，只处理当前项目的数据
            self._update_layer_numbers()
            self._update_computed_fields()
            self._update_empty_fields()
            self._ensure_unique_tests()
            self._check_depth_consistency()
            
            logger.info(f"数据库更新完成，共更新 {self.updated_count} 条记录，项目ID: {self.project_id}")
            return True
            
        except Exception as e:
            logger.error(f"更新过程中发生错误: {str(e)}")
            return False
        finally:
            self.db_manager.disconnect()
    
    def _add_required_columns(self):
        """添加所需的列"""
        logger.info("开始添加所需的列...")
        
        # 获取当前表结构
        table_structure = self.db_manager.execute_query(
            "PRAGMA table_info(drilling_strata)"
        )
        
        existing_columns = [col['name'] for col in table_structure]
        logger.debug(f"现有列: {existing_columns}")
        
        # 添加 layer_number 列（如果不存在）
        if 'layer_number' not in existing_columns:
            try:
                self.db_manager.execute_update(
                    "ALTER TABLE drilling_strata ADD COLUMN layer_number INTEGER"
                )
                logger.info("添加 layer_number 列成功")
            except Exception as e:
                logger.warning(f"添加 layer_number 列失败: {str(e)}")
        else:
            logger.info("layer_number 列已存在")
        
        # 添加 thickness 列（如果不存在）
        if 'thickness' not in existing_columns:
            try:
                self.db_manager.execute_update(
                    "ALTER TABLE drilling_strata ADD COLUMN thickness REAL"
                )
                logger.info("添加 thickness 列成功")
            except Exception as e:
                logger.warning(f"添加 thickness 列失败: {str(e)}")
        else:
            logger.info("thickness 列已存在")
        
        logger.info("所需列添加完成")
    
    def _update_layer_numbers(self):
        """根据地层深度更新层号，只处理当前项目的数据"""
        logger.info(f"开始更新层号，项目ID: {self.project_id}...")
        
        # 获取当前项目的所有钻孔点
        if self.project_id:
            drilling_points = self.db_manager.execute_query(
                "SELECT id FROM drilling_points WHERE project_id = ?",
                (self.project_id,)
            )
        else:
            drilling_points = self.db_manager.execute_query("SELECT id FROM drilling_points")
        
        for drilling_point in drilling_points:
            drilling_id = drilling_point['id']
            
            # 获取该钻孔的所有地层，按顶深度排序
            strata = self.db_manager.execute_query(
                "SELECT id, top_depth, bottom_depth FROM drilling_strata "
                "WHERE drilling_point_id = ? ORDER BY top_depth",
                (drilling_id,)
            )
            
            if not strata:
                continue
            
            # 更新层号（从1开始）
            for i, stratum in enumerate(strata, 1):
                stratum_id = stratum['id']
                layer_number = i
                
                # 更新层号
                affected_rows = self.db_manager.execute_update(
                    "UPDATE drilling_strata SET layer_number = ? WHERE id = ?",
                    (layer_number, stratum_id)
                )
                
                if affected_rows > 0:
                    self.updated_count += 1
                    logger.debug(f"更新钻孔 {drilling_id} 的地层 {stratum_id} 层号为 {layer_number}")
        
        logger.info(f"层号更新完成，项目ID: {self.project_id}")
    
    def _update_computed_fields(self):
        """计算并更新自动计算字段，只处理当前项目的数据"""
        logger.info(f"开始更新计算字段，项目ID: {self.project_id}...")
        
        # 更新地层的层厚
        if self.project_id:
            # 只更新当前项目的地层
            affected_rows = self.db_manager.execute_update(
                "UPDATE drilling_strata SET thickness = bottom_depth - top_depth "
                "WHERE top_depth IS NOT NULL AND bottom_depth IS NOT NULL "
                "AND drilling_point_id IN (SELECT id FROM drilling_points WHERE project_id = ?)",
                (self.project_id,)
            )
        else:
            # 更新所有地层
            affected_rows = self.db_manager.execute_update(
                "UPDATE drilling_strata SET thickness = bottom_depth - top_depth "
                "WHERE top_depth IS NOT NULL AND bottom_depth IS NOT NULL",
                ()
            )
        
        if affected_rows > 0:
            self.updated_count += affected_rows
            logger.info(f"更新了 {affected_rows} 条地层的层厚，项目ID: {self.project_id}")
        
        logger.info(f"计算字段更新完成，项目ID: {self.project_id}")
    
    def _update_empty_fields(self):
        """更新所有数据表中未填的日期字段及管理员等数据，只处理当前项目的数据"""
        logger.info(f"开始更新未填的日期和管理员字段，项目ID: {self.project_id}...")
        
        # 获取当前时间
        from datetime import datetime
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        default_user = "system"
        
        # 更新 projects 表
        if self.project_id:
            # 只更新当前项目
            affected_rows = self.db_manager.execute_update(
                "UPDATE projects SET "
                "survey_date = COALESCE(survey_date, ?), "
                "start_date = COALESCE(start_date, ?), "
                "end_date = COALESCE(end_date, ?), "
                "created_by = COALESCE(created_by, ?) "
                "WHERE project_id = ? AND (survey_date IS NULL OR start_date IS NULL OR end_date IS NULL OR created_by IS NULL)",
                (current_time, current_time, current_time, default_user, self.project_id)
            )
        else:
            # 更新所有项目
            affected_rows = self.db_manager.execute_update(
                "UPDATE projects SET "
                "survey_date = COALESCE(survey_date, ?), "
                "start_date = COALESCE(start_date, ?), "
                "end_date = COALESCE(end_date, ?), "
                "created_by = COALESCE(created_by, ?) "
                "WHERE survey_date IS NULL OR start_date IS NULL OR end_date IS NULL OR created_by IS NULL",
                (current_time, current_time, current_time, default_user)
            )
        if affected_rows > 0:
            self.updated_count += affected_rows
            logger.info(f"更新了 projects 表中的 {affected_rows} 条记录，项目ID: {self.project_id}")
        
        # 更新 drilling_points 表
        if self.project_id:
            # 只更新当前项目的钻孔点
            affected_rows = self.db_manager.execute_update(
                "UPDATE drilling_points SET "
                "initial_water_date = COALESCE(initial_water_date, ?), "
                "stable_water_date = COALESCE(stable_water_date, ?), "
                "start_date = COALESCE(start_date, ?), "
                "end_date = COALESCE(end_date, ?), "
                "created_by = COALESCE(created_by, ?), "
                "responsible_person = COALESCE(responsible_person, ?) "
                "WHERE project_id = ? AND (initial_water_date IS NULL OR stable_water_date IS NULL OR "
                "start_date IS NULL OR end_date IS NULL OR created_by IS NULL OR responsible_person IS NULL)",
                (current_time, current_time, current_time, current_time, default_user, default_user, self.project_id)
            )
        else:
            # 更新所有钻孔点
            affected_rows = self.db_manager.execute_update(
                "UPDATE drilling_points SET "
                "initial_water_date = COALESCE(initial_water_date, ?), "
                "stable_water_date = COALESCE(stable_water_date, ?), "
                "start_date = COALESCE(start_date, ?), "
                "end_date = COALESCE(end_date, ?), "
                "created_by = COALESCE(created_by, ?), "
                "responsible_person = COALESCE(responsible_person, ?) "
                "WHERE initial_water_date IS NULL OR stable_water_date IS NULL OR "
                "start_date IS NULL OR end_date IS NULL OR created_by IS NULL OR responsible_person IS NULL",
                (current_time, current_time, current_time, current_time, default_user, default_user)
            )
        if affected_rows > 0:
            self.updated_count += affected_rows
            logger.info(f"更新了 drilling_points 表中的 {affected_rows} 条记录，项目ID: {self.project_id}")
        
        # 更新 drilling_strata 表的 created_at 和 updated_at 字段（如果存在）
        drilling_strata_fields = [col['name'] for col in self.db_manager.execute_query("PRAGMA table_info(drilling_strata)")]
        if 'created_at' in drilling_strata_fields and 'updated_at' in drilling_strata_fields:
            if self.project_id:
                # 只更新当前项目的地层
                affected_rows = self.db_manager.execute_update(
                    "UPDATE drilling_strata SET "
                    "created_at = COALESCE(created_at, ?), "
                    "updated_at = COALESCE(updated_at, ?) "
                    "WHERE drilling_point_id IN (SELECT id FROM drilling_points WHERE project_id = ?) AND "
                    "(created_at IS NULL OR updated_at IS NULL)",
                    (current_time, current_time, self.project_id)
                )
            else:
                # 更新所有地层
                affected_rows = self.db_manager.execute_update(
                    "UPDATE drilling_strata SET "
                    "created_at = COALESCE(created_at, ?), "
                    "updated_at = COALESCE(updated_at, ?) "
                    "WHERE created_at IS NULL OR updated_at IS NULL",
                    (current_time, current_time)
                )
            if affected_rows > 0:
                self.updated_count += affected_rows
                logger.info(f"更新了 drilling_strata 表中的 {affected_rows} 条记录，项目ID: {self.project_id}")
        
        # 更新 field_tests 表
        if self.project_id:
            # 只更新当前项目的野外试验
            affected_rows = self.db_manager.execute_update(
                "UPDATE field_tests SET "
                "test_date = COALESCE(test_date, ?), "
                "operator = COALESCE(operator, ?) "
                "WHERE drill_id IN (SELECT id FROM drilling_points WHERE project_id = ?) AND "
                "(test_date IS NULL OR operator IS NULL)",
                (current_time, default_user, self.project_id)
            )
        else:
            # 更新所有野外试验
            affected_rows = self.db_manager.execute_update(
                "UPDATE field_tests SET "
                "test_date = COALESCE(test_date, ?), "
                "operator = COALESCE(operator, ?) "
                "WHERE test_date IS NULL OR operator IS NULL",
                (current_time, default_user)
            )
        if affected_rows > 0:
            self.updated_count += affected_rows
            logger.info(f"更新了 field_tests 表中的 {affected_rows} 条记录，项目ID: {self.project_id}")
        
        # 更新 lab_tests 表
        if self.project_id:
            # 只更新当前项目的室内试验
            affected_rows = self.db_manager.execute_update(
                "UPDATE lab_tests SET "
                "test_date = COALESCE(test_date, ?) "
                "WHERE drill_id IN (SELECT id FROM drilling_points WHERE project_id = ?) AND "
                "test_date IS NULL",
                (current_time, self.project_id)
            )
        else:
            # 更新所有室内试验
            affected_rows = self.db_manager.execute_update(
                "UPDATE lab_tests SET "
                "test_date = COALESCE(test_date, ?) "
                "WHERE test_date IS NULL",
                (current_time,)
            )
        if affected_rows > 0:
            self.updated_count += affected_rows
            logger.info(f"更新了 lab_tests 表中的 {affected_rows} 条记录，项目ID: {self.project_id}")
        
        logger.info(f"未填字段更新完成，项目ID: {self.project_id}")
    
    def _ensure_unique_tests(self):
        """确保每个深度每种测试类型只有一个测试，只处理当前项目的数据"""
        logger.info(f"开始检查并确保测试的唯一性，项目ID: {self.project_id}...")
        
        # 处理原位测试，只获取当前项目的测试
        if self.project_id:
            field_tests = self.db_manager.execute_query(
                "SELECT id, drill_id, test_type, test_depth FROM field_tests "
                "WHERE drill_id IN (SELECT id FROM drilling_points WHERE project_id = ?)",
                (self.project_id,)
            )
        else:
            field_tests = self.db_manager.execute_query(
                "SELECT id, drill_id, test_type, test_depth FROM field_tests"
            )
        
        # 按钻孔ID、测试类型和深度分组
        test_groups = {}
        for test in field_tests:
            key = (test['drill_id'], test['test_type'], round(float(test['test_depth'] or 0), 2))
            if key not in test_groups:
                test_groups[key] = []
            test_groups[key].append(test)
        
        # 保留每组中最新的测试，删除其他
        for key, tests in test_groups.items():
            if len(tests) > 1:
                # 按ID排序，保留最大的ID（假设最新）
                tests.sort(key=lambda x: x['id'])
                keep_test = tests[-1]
                delete_tests = tests[:-1]
                
                for test in delete_tests:
                    affected_rows = self.db_manager.execute_update(
                        "DELETE FROM field_tests WHERE id = ?",
                        (test['id'],)
                    )
                    if affected_rows > 0:
                        self.updated_count += 1
                        logger.debug(f"删除重复测试: 钻孔 {key[0]}, 类型 {key[1]}, 深度 {key[2]}")
        
        logger.info(f"测试唯一性检查完成，项目ID: {self.project_id}")
    
    def _check_depth_consistency(self):
        """检查勘探点深度与地层底深度的一致性，只处理当前项目的数据"""
        logger.info(f"开始检查深度一致性，项目ID: {self.project_id}...")
        
        # 获取当前项目的所有钻孔点
        if self.project_id:
            drilling_points = self.db_manager.execute_query(
                "SELECT id, final_depth FROM drilling_points WHERE project_id = ?",
                (self.project_id,)
            )
        else:
            drilling_points = self.db_manager.execute_query(
                "SELECT id, final_depth FROM drilling_points"
            )
        
        for drilling_point in drilling_points:
            drilling_id = drilling_point['id']
            final_depth = drilling_point['final_depth']
            
            if final_depth is None:
                continue
            
            # 获取该钻孔最深的地层底深度
            max_bottom_depth_result = self.db_manager.execute_query(
                "SELECT MAX(bottom_depth) as max_depth FROM drilling_strata "
                "WHERE drilling_point_id = ?",
                (drilling_id,)
            )
            
            max_bottom_depth = max_bottom_depth_result[0]['max_depth']
            
            if max_bottom_depth is None:
                continue
            
            # 检查深度一致性
            if abs(float(final_depth) - float(max_bottom_depth)) > 0.5:
                # 更新钻孔终孔深度为最深地层底深度
                affected_rows = self.db_manager.execute_update(
                    "UPDATE drilling_points SET final_depth = ? WHERE id = ?",
                    (max_bottom_depth, drilling_id)
                )
                
                if affected_rows > 0:
                    self.updated_count += 1
                    logger.debug(f"更新钻孔 {drilling_id} 的终孔深度从 {final_depth} 到 {max_bottom_depth}")
        
        logger.info(f"深度一致性检查完成，项目ID: {self.project_id}")


class StratumValidator(DataValidator):
    """地层数据校验器"""
    
    def _validate_format(self, data: Dict[str, Any]):
        """地层数据格式校验"""
        # 地层代号格式校验
        stratum_code = data.get('stratum_code', '')
        if stratum_code:
            # 检查是否遵循 "数字 + 字母 / 下标" 规则
            pattern = r'^[①②③④⑤⑥⑦⑧⑨⑩]+[₁₂₃₄₅₆₇₈₉₀]*[a-zA-Z\u4e00-\u9fff]+$'
            if not re.match(pattern, stratum_code):
                # 检查是否为纯数字或无层次编号
                if re.match(r'^\d+层$', stratum_code) or re.match(r'^[\u4e00-\u9fff]+$', stratum_code):
                    # 获取钻孔ID和数据项ID
                    borehole_id = data.get('borehole_id') or data.get('drilling_id') or data.get('drilling_point_id')
                    data_item_id = data.get('stratum_id') or data.get('id')
                    self._add_result(
                        'stratum', 'stratum_code', stratum_code,
                        '地层代号格式', 'error',
                        '地层代号格式错误：不允许纯数字或无层次编号（如"1层"、"黏土"），应使用"数字+字母/下标"格式',
                        'error',
                        borehole_id=borehole_id,
                        data_item_id=data_item_id
                    )
                else:
                    # 获取钻孔ID和数据项ID
                    borehole_id = data.get('borehole_id') or data.get('drilling_id') or data.get('drilling_point_id')
                    data_item_id = data.get('stratum_id') or data.get('id')
                    self._add_result(
                        'stratum', 'stratum_code', stratum_code,
                        '地层代号格式', 'error',
                        '地层代号格式错误，应遵循"数字+字母/下标"规则（如①素填土、②₁粉质黏土）',
                        'error',
                        borehole_id=borehole_id,
                        data_item_id=data_item_id
                    )
        
        # 层厚计算校验
        top_depth = data.get('top_depth')
        bottom_depth = data.get('bottom_depth')
        if top_depth is not None and bottom_depth is not None:
            thickness = bottom_depth - top_depth
            if thickness <= 0:
                # 获取钻孔ID和数据项ID
                borehole_id = data.get('borehole_id') or data.get('drilling_id') or data.get('drilling_point_id')
                data_item_id = data.get('stratum_id') or data.get('id')
                self._add_result(
                    'stratum', 'thickness', thickness,
                    '层厚计算', 'error',
                    f'层厚计算错误：底深度({bottom_depth}) - 顶深度({top_depth}) = {thickness} ≤ 0',
                    'error',
                    borehole_id=borehole_id,
                    data_item_id=data_item_id
                )
    
    def _validate_logic(self, data: Dict[str, Any]):
        """地层数据逻辑校验"""
        # 深度范围校验
        top_depth = data.get('top_depth')
        bottom_depth = data.get('bottom_depth')
        
        if top_depth is not None:
            if top_depth < 0:
                self._add_result(
                    'stratum', 'top_depth', top_depth,
                    '顶深度范围', 'error',
                    f'地层顶深度({top_depth}m)不能为负值',
                    'error'
                )
            elif top_depth > 100:  # 实际工程中很少超过100m
                self._add_result(
                    'stratum', 'top_depth', top_depth,
                    '顶深度范围', 'warning',
                    f'地层顶深度({top_depth}m)超过常规范围，建议确认',
                    'warning'
                )
        
        if bottom_depth is not None:
            if bottom_depth < 0:
                self._add_result(
                    'stratum', 'bottom_depth', bottom_depth,
                    '底深度范围', 'error',
                    f'地层底深度({bottom_depth}m)不能为负值',
                    'error'
                )
            elif bottom_depth > 100:  # 实际工程中很少超过100m
                self._add_result(
                    'stratum', 'bottom_depth', bottom_depth,
                    '底深度范围', 'warning',
                    f'地层底深度({bottom_depth}m)超过常规范围，建议确认',
                    'warning'
                )
        
        # 深度顺序校验
        if top_depth is not None and bottom_depth is not None:
            if top_depth >= bottom_depth:
                self._add_result(
                    'stratum', 'depth_order', f'{top_depth}->{bottom_depth}',
                    '深度顺序', 'error',
                    f'深度顺序错误：顶深度({top_depth}) ≥ 底深度({bottom_depth})',
                    'error'
                )
        
        prev_bottom_depth = data.get('prev_bottom_depth')
        if prev_bottom_depth is not None and top_depth is not None:
            if top_depth < prev_bottom_depth:
                self._add_result(
                    'stratum', 'depth_order', f'{prev_bottom_depth}->{top_depth}',
                    '深度顺序', 'error',
                    f'深度顺序错误：上层底深度({prev_bottom_depth}) > 下层顶深度({top_depth})，地层倒转',
                    'error'
                )
        
        # 层厚合理性校验
        if top_depth is not None and bottom_depth is not None:
            thickness = bottom_depth - top_depth
            if thickness > 20:  # 单层层厚超过20m，需特别关注
                self._add_result(
                    'stratum', 'thickness', thickness,
                    '层厚合理性', 'warning',
                    f'层厚({thickness}m)过大，建议复核分层数据',
                    'warning'
                )
            elif thickness < 0.1:  # 层厚小于0.1m，可能为夹层或数据误差
                self._add_result(
                    'stratum', 'thickness', thickness,
                    '层厚合理性', 'warning',
                    f'层厚({thickness}m)过小，建议复核分层数据',
                    'warning'
                )
        
        # 地层连续性校验（需要相邻钻孔数据）
        adjacent_strata = data.get('adjacent_strata', [])
        if adjacent_strata:
            current_top = data.get('top_depth')
            if current_top is not None:
                for adjacent in adjacent_strata:
                    adjacent_top = adjacent.get('top_depth')
                    borehole_type = adjacent.get('borehole_type', '常规')
                    if adjacent_top is not None:
                        depth_diff = abs(current_top - adjacent_top)
                        max_diff = 2.0 if borehole_type == '软土区' else 3.0
                        if depth_diff > max_diff:
                            self._add_result(
                                'stratum', 'stratum_continuity', f'差异{depth_diff:.1f}m',
                                '地层连续性', 'warning',
                                f'地层界线异常：相邻钻孔同一地层顶深差异{depth_diff:.1f}m>{max_diff}m，建议复核分层数据',
                                'warning'
                            )
        
        # 特殊地层关联校验
        special_type = data.get('special_type', '')
        if special_type in ['可液化', '湿陷性']:
            test_data = data.get('test_data')
            if not test_data:
                self._add_result(
                    'stratum', 'special_type', special_type,
                    '特殊地层关联', 'warning',
                    f'特殊地层"{special_type}"缺少对应的试验数据',
                    'warning'
                )
            elif special_type == '可液化':
                # 检查是否有标贯试验数据
                has_spt = False
                # 添加类型检查，确保test_data是列表
                if isinstance(test_data, list):
                    has_spt = any(test.get('test_type') == 'SPT' for test in test_data)
                elif isinstance(test_data, dict):
                    # 如果test_data是字典，直接检查是否有n_value字段（标贯试验数据）
                    has_spt = 'n_value' in test_data
                
                if not has_spt:
                    self._add_result(
                        'stratum', 'special_type', special_type,
                        '可液化地层关联', 'warning',
                        '可液化地层缺少标准贯入试验数据',
                        'warning'
                    )
    
    def _validate_relations(self, data: Dict[str, Any]):
        """地层数据关联校验"""
        # 检查地层与钻孔的关联
        borehole_id = data.get('borehole_id')
        if not borehole_id:
            self._add_result(
                'stratum', 'borehole_id', '',
                '钻孔关联', 'error',
                '地层数据未关联钻孔编号',
                'error'
            )
        
        # 检查地层与项目的关联
        project_id = data.get('project_id')
        if not project_id:
            self._add_result(
                'stratum', 'project_id', '',
                '项目关联', 'warning',
                '地层数据未关联项目编号',
                'warning'
            )
        
        # 液化土层特殊试验要求校验
        special_type = data.get('special_type', '')
        stratum_code = data.get('stratum_code', '')
        test_data = data.get('test_data', {})
        
        # 确保test_data是字典类型
        if not isinstance(test_data, dict):
            test_data = {} if not test_data else {'n_value': test_data}  # 尝试转换为字典
        
        if special_type == '可液化':
            # 1. 液化土层为粉土时需要做粘粒含量
            if '粉土' in stratum_code:
                if 'clay_content' not in test_data:
                    self._add_result(
                        'stratum', 'special_type', special_type,
                        '液化土层试验要求', 'warning',
                        f'液化粉土层（{stratum_code}）缺少粘粒含量试验数据',
                        'warning'
                    )
            
            # 2. 粉土、细砂、中砂、粗砂时需要有标准贯入试验
            if any(sand_type in stratum_code for sand_type in ['粉土', '细砂', '中砂', '粗砂']):
                if 'n_value' not in test_data:
                    self._add_result(
                        'stratum', 'special_type', special_type,
                        '液化土层试验要求', 'warning',
                        f'液化土层（{stratum_code}）缺少标准贯入试验数据',
                        'warning'
                    )
        
        # 湿陷性黄土特殊试验要求校验
        if '湿陷性黄土' in stratum_code or any(phrase in stratum_code for phrase in ['湿陷性', '黄土']):
            # 确保test_data是字典类型
            if not isinstance(test_data, dict):
                test_data = {} if not test_data else {'n_value': test_data}  # 尝试转换为字典
            
            # 湿陷性黄土需要做湿陷性系数和自重湿陷系数及起始压力
            required_tests = ['collapse_coefficient', 'self_weight_collapse_coefficient', 'initial_collapse_pressure']
            missing_tests = [test for test in required_tests if test not in test_data]
            
            if missing_tests:
                self._add_result(
                    'stratum', 'special_type', stratum_code,
                    '湿陷性黄土试验要求', 'warning',
                    f'湿陷性黄土（{stratum_code}）缺少必要试验数据：{missing_tests}',
                    'warning'
                )


class InsituTestValidator(DataValidator):
    """原位测试数据校验器"""
    
    def _validate_format(self, data: Dict[str, Any]):
        """原位测试数据格式校验"""
        # 试验编号格式校验
        test_id = data.get('test_id', '')
        if test_id:
            pattern = r'^[A-Za-z0-9]+-[A-Za-z]+-\d+$'
            if not re.match(pattern, test_id):
                self._add_result(
                    'insitu_test', 'test_id', test_id,
                    '试验编号格式', 'error',
                    '试验编号格式错误，应遵循"孔号-试验类型-序号"规则（如ZK12-SPT-03）',
                    'error'
                )
        
        # 测试深度范围校验
        test_depth = data.get('test_depth')
        borehole_depth = data.get('borehole_depth')
        if test_depth is not None and borehole_depth is not None:
            if test_depth < 0 or test_depth > borehole_depth:
                self._add_result(
                    'insitu_test', 'test_depth', test_depth,
                    '测试深度范围', 'error',
                    f'测试深度({test_depth})超出钻孔深度范围(0-{borehole_depth})',
                    'error'
                )
        
        # 试验类型校验
        test_type = data.get('test_type', '')
        valid_types = ['SPT', 'CPT', 'DPT', 'DMT', 'PMT']
        if test_type and test_type not in valid_types:
            self._add_result(
                'insitu_test', 'test_type', test_type,
                '试验类型格式', 'warning',
                f'试验类型"{test_type}"不在标准类型列表中，建议使用{valid_types}',
                'warning'
            )
    
    def _validate_logic(self, data: Dict[str, Any]):
        """原位测试数据逻辑校验"""
        test_type = data.get('test_type')
        test_depth = data.get('test_depth')
        stratum_code = data.get('stratum_code', '')
        rod_length = data.get('rod_length')
        
        # 标准贯入击数范围校验
        n_value = data.get('n_value')
        if n_value is not None:
            if n_value <= 0:
                self._add_result(
                    'insitu_test', 'n_value', n_value,
                    '标准贯入击数范围', 'error',
                    '标准贯入击数≤0击，判定为错误',
                    'error'
                )
            elif n_value > 50:
                self._add_result(
                    'insitu_test', 'n_value', n_value,
                    '标准贯入击数范围', 'warning',
                    '标准贯入击数>50击，按50计',
                    'warning'
                )
        
        # 标贯试验杆长校验
        if test_type == 'SPT' and test_depth is not None and rod_length is not None:
            if rod_length <= test_depth:
                self._add_result(
                    'insitu_test', 'rod_length', rod_length,
                    '标贯试验杆长', 'error',
                    f'标贯试验杆长({rod_length}m)必须大于试验深度({test_depth}m)',
                    'error'
                )
        
        # 标贯试验地层适用性校验
        if test_type == 'SPT':
            # 检查是否在粗颗粒地层（圆砾、卵石层等）
            if any(phrase in stratum_code for phrase in ['圆砾', '卵石', '砾石', '碎石']):
                self._add_result(
                    'insitu_test', 'test_type', test_type,
                    '标贯试验地层适用性', 'error',
                    f'粗颗粒地层（{stratum_code}）不得采用标贯试验，应采用圆锥动力触探试验',
                    'error'
                )
        
        # 十字板剪切试验地层适用性校验
        if test_type == 'VST':
            # 十字板剪切试验只能在软土地层进行
            if not any(phrase in stratum_code for phrase in ['软土', '淤泥', '淤泥质', '泥炭', '流塑', '软塑']):
                self._add_result(
                    'insitu_test', 'test_type', test_type,
                    '十字板剪切试验地层适用性', 'error',
                    '十字板剪切试验只能在软土地层进行',
                    'error'
                )
        
        # 静力触探锥头阻力范围校验
        qc_value = data.get('qc_value')
        if qc_value is not None:
            if qc_value < 0.1:
                self._add_result(
                    'insitu_test', 'qc_value', qc_value,
                    '锥头阻力范围', 'error',
                    f'锥头阻力({qc_value}MPa)过低，超出合理范围',
                    'error'
                )
            elif qc_value > 10:
                self._add_result(
                    'insitu_test', 'qc_value', qc_value,
                    '锥头阻力范围', 'warning',
                    f'锥头阻力({qc_value}MPa)超出常规范围(0.1-10MPa)，是否为设备故障？',
                    'warning'
                )
        
        # 侧壁摩阻力范围校验
        fs_value = data.get('fs_value')
        if fs_value is not None:
            if fs_value < 0:
                self._add_result(
                    'insitu_test', 'fs_value', fs_value,
                    '侧壁摩阻力范围', 'error',
                    f'侧壁摩阻力({fs_value}kPa)不能为负值',
                    'error'
                )
            elif fs_value > 500:
                self._add_result(
                    'insitu_test', 'fs_value', fs_value,
                    '侧壁摩阻力范围', 'warning',
                    f'侧壁摩阻力({fs_value}kPa)超出常规范围，建议复核数据',
                    'warning'
                )
        
        # 侧壁摩阻力与锥头阻力比值校验
        qc_value = data.get('qc_value')
        fs_value = data.get('fs_value')
        if qc_value is not None and fs_value is not None and qc_value > 0:
            friction_ratio = fs_value / qc_value * 100
            if friction_ratio < 0.1:
                self._add_result(
                    'insitu_test', 'friction_ratio', f'{friction_ratio:.2f}%',
                    '摩阻比范围', 'warning',
                    f'摩阻比({friction_ratio:.2f}%)过低，建议复核数据',
                    'warning'
                )
            elif friction_ratio > 10:
                self._add_result(
                    'insitu_test', 'friction_ratio', f'{friction_ratio:.2f}%',
                    '摩阻比范围', 'warning',
                    f'摩阻比({friction_ratio:.2f}%)超出常规范围(0.1-10%)，建议复核数据',
                    'warning'
                )
        
        # 标贯试验校正系数校验
        correction_factor = data.get('correction_factor')
        if correction_factor is not None:
            if correction_factor < 0.5:
                self._add_result(
                    'insitu_test', 'correction_factor', correction_factor,
                    '校正系数范围', 'error',
                    f'校正系数({correction_factor})过低，超出合理范围',
                    'error'
                )
            elif correction_factor > 2.0:
                self._add_result(
                    'insitu_test', 'correction_factor', correction_factor,
                    '校正系数范围', 'warning',
                    f'校正系数({correction_factor})超出合理范围(0.5-2.0)，建议复核',
                    'warning'
                )
        
        # 测试深度范围校验
        if test_depth is not None:
            if test_depth < 0:
                self._add_result(
                    'insitu_test', 'test_depth', test_depth,
                    '测试深度范围', 'error',
                    f'测试深度({test_depth}m)不能为负值',
                    'error'
                )
            elif test_depth > 100:
                self._add_result(
                    'insitu_test', 'test_depth', test_depth,
                    '测试深度范围', 'warning',
                    f'测试深度({test_depth}m)超过常规范围，建议确认',
                    'warning'
                )
    
    def _validate_relations(self, data: Dict[str, Any]):
        """原位测试数据关联校验"""
        # 试验数据与地层匹配校验
        stratum_code = data.get('stratum_code')
        if not stratum_code:
            self._add_result(
                'insitu_test', 'stratum_code', '',
                '地层关联', 'warning',
                '原位测试数据未关联地层代号，请绑定试验所在层位',
                'warning'
            )
        
        # 试验数据与钻孔关联校验（要求所有原位测试数据与钻孔一一对应）
        borehole_id = data.get('borehole_id')
        if not borehole_id:
            self._add_result(
                'insitu_test', 'borehole_id', '',
                '钻孔关联', 'error',
                '原位测试数据未关联钻孔编号，所有原位测试数据必须与钻孔一一对应',
                'error'
            )
        
        # 试验数据与项目关联校验
        project_id = data.get('project_id')
        if not project_id:
            self._add_result(
                'insitu_test', 'project_id', '',
                '项目关联', 'warning',
                '原位测试数据未关联项目编号',
                'warning'
            )


class SoilTestValidator(DataValidator):
    """土工试验数据校验器"""
    
    def _validate_format(self, data: Dict[str, Any]):
        """土工试验数据格式校验"""
        # 样品编号格式校验
        sample_id = data.get('sample_id', '')
        if sample_id:
            pattern = r'^[A-Za-z0-9]+-\d+\.?\d*-\d+$'
            if not re.match(pattern, sample_id):
                self._add_result(
                    'soil_test', 'sample_id', sample_id,
                    '样品编号格式', 'error',
                    '样品编号格式错误，应遵循"孔号-深度-序号"规则（如ZK08-6.5-01）',
                    'error'
                )
        
        # 数值精度校验
        density = data.get('density')
        if density is not None:
            if not isinstance(density, (int, float)) or density <= 0:
                self._add_result(
                    'soil_test', 'density', density,
                    '密度格式', 'error',
                    f'密度值({density})格式错误或≤0',
                    'error'
                )
        
        # 孔隙比格式校验
        void_ratio = data.get('void_ratio')
        if void_ratio is not None:
            if not isinstance(void_ratio, (int, float)) or void_ratio < 0:
                self._add_result(
                    'soil_test', 'void_ratio', void_ratio,
                    '孔隙比格式', 'error',
                    f'孔隙比({void_ratio})格式错误或<0',
                    'error'
                )
    
    def _validate_grain_size_analysis(self, data: Dict[str, Any]):
        """颗粒分析数据校验和计算"""
        # 检查是否包含颗粒分析数据
        grain_size_data = data.get('grain_size_data')
        if not grain_size_data:
            return
        
        # 确保颗粒分析数据是有效的字典或列表
        if isinstance(grain_size_data, list):
            # 如果是列表，转换为粒径-累积百分含量的字典
            grain_dict = {}
            for item in grain_size_data:
                if isinstance(item, dict) and 'particle_size' in item and 'cumulative_percentage' in item:
                    grain_dict[float(item['particle_size'])] = float(item['cumulative_percentage'])
            grain_size_data = grain_dict
        
        if not isinstance(grain_size_data, dict):
            self._add_result(
                'soil_test', 'grain_size_data', grain_size_data,
                '颗粒分析数据格式', 'error',
                '颗粒分析数据格式错误，应为字典类型',
                'error'
            )
            return
        
        # 排序粒径数据
        sorted_sizes = sorted(grain_size_data.keys())
        if not sorted_sizes:
            return
        
        # 计算特征粒径 D10, D30, D50, D60
        def calculate_diameter(percentile):
            """通过线性插值计算指定百分位的粒径"""
            # 查找包含该百分位的两个点
            for i in range(len(sorted_sizes) - 1):
                d1, d2 = sorted_sizes[i], sorted_sizes[i+1]
                p1, p2 = grain_size_data[d1], grain_size_data[d2]
                
                if p1 <= percentile <= p2:
                    # 线性插值
                    if p2 == p1:
                        return d1
                    ratio = (percentile - p1) / (p2 - p1)
                    return d1 + ratio * (d2 - d1)
            return None
        
        d10 = calculate_diameter(10)
        d30 = calculate_diameter(30)
        d50 = calculate_diameter(50)
        d60 = calculate_diameter(60)
        
        # 存储计算结果
        calculated_diameters = {'d10': d10, 'd30': d30, 'd50': d50, 'd60': d60}
        
        # 校验计算结果
        for name, value in calculated_diameters.items():
            if value is not None:
                data[name] = value
                self._add_result(
                    'soil_test', name, value,
                    '特征粒径计算', 'pass',
                    f'{name}计算完成，值为{value:.3f}mm',
                    'info'
                )
            else:
                self._add_result(
                    'soil_test', name, 0,
                    '特征粒径计算', 'error',
                    f'无法计算{name}，数据不足',
                    'error'
                )
        
        # 计算不均匀系数 Cu 和曲率系数 Cc
        if d10 and d60:
            cu = d60 / d10
            data['cu'] = cu
            self._add_result(
                'soil_test', 'cu', cu,
                '不均匀系数计算', 'pass',
                f'不均匀系数Cu计算完成，值为{cu:.2f}',
                'info'
            )
            
            if d30:
                cc = (d30 ** 2) / (d10 * d60)
                data['cc'] = cc
                self._add_result(
                    'soil_test', 'cc', cc,
                    '曲率系数计算', 'pass',
                    f'曲率系数Cc计算完成，值为{cc:.2f}',
                    'info'
                )
                
                # 校验级配曲线类型
                if cu >= 5 and 1 <= cc <= 3:
                    data['grading_type'] = '良好级配'
                    self._add_result(
                        'soil_test', 'grading_type', '良好级配',
                        '级配类型判定', 'pass',
                        f'级配类型判定为良好级配（Cu={cu:.2f}, Cc={cc:.2f}）',
                        'info'
                    )
                elif cu < 5:
                    data['grading_type'] = '均匀级配'
                    self._add_result(
                        'soil_test', 'grading_type', '均匀级配',
                        '级配类型判定', 'pass',
                        f'级配类型判定为均匀级配（Cu={cu:.2f}）',
                        'info'
                    )
                else:
                    data['grading_type'] = '不良级配'
                    self._add_result(
                        'soil_test', 'grading_type', '不良级配',
                        '级配类型判定', 'warning',
                        f'级配类型判定为不良级配（Cu={cu:.2f}, Cc={cc:.2f}）',
                        'warning'
                    )
        
        # 标记修改过的字段
        if 'modified_fields' not in data:
            data['modified_fields'] = []
        for field in ['d10', 'd30', 'd50', 'd60', 'cu', 'cc', 'grading_type']:
            if field in data and field not in data['modified_fields']:
                data['modified_fields'].append(field)
    
    def _validate_logic(self, data: Dict[str, Any]):
        """土工试验数据逻辑校验"""
        # 输入字段定义（根据要求：湿密度、含水量、比重、塑限、液限，压缩系数为输入字段）
        input_fields = ['density', 'water_content', 'grain_specific_gravity', 'plastic_limit', 'liquid_limit', 'compression_index']
        
        # 计算字段定义
        calculated_fields = ['void_ratio', 'saturation', 'plasticity_index', 'liquidity_index', 'dry_density']
        
        # 含水量范围校验
        water_content = data.get('water_content')
        if water_content is not None:
            if water_content <= 0:
                self._add_result(
                    'soil_test', 'water_content', water_content,
                    '含水量范围', 'error',
                    f'含水量({water_content}%)不能为负值或零',
                    'error'
                )
            elif water_content >= 100:
                self._add_result(
                    'soil_test', 'water_content', water_content,
                    '含水量范围', 'error',
                    f'含水量({water_content}%)超出合理范围(0-100%)',
                    'error'
                )
            elif water_content > 80:
                self._add_result(
                    'soil_test', 'water_content', water_content,
                    '含水量范围', 'warning',
                    f'含水量({water_content}%)过高，建议复核数据',
                    'warning'
                )
        
        # 颗粒分析校验和计算
        self._validate_grain_size_analysis(data)
        
        # 密度范围校验
        density = data.get('density')
        if density is not None:
            if density < 1.0:
                self._add_result(
                    'soil_test', 'density', density,
                    '密度范围', 'error',
                    f'密度({density}g/cm³)过低，超出常规土体范围',
                    'error'
                )
            elif density > 3.0:
                self._add_result(
                    'soil_test', 'density', density,
                    '密度范围', 'error',
                    f'密度({density}g/cm³)过高，超出常规土体范围',
                    'error'
                )
            elif density < 1.5 or density > 2.8:
                self._add_result(
                    'soil_test', 'density', density,
                    '密度范围', 'warning',
                    f'密度({density}g/cm³)接近常规范围边界，建议复核数据',
                    'warning'
                )
        
        # 比重范围校验
        grain_specific_gravity = data.get('grain_specific_gravity')
        if grain_specific_gravity is not None:
            if grain_specific_gravity < 2.0 or grain_specific_gravity > 3.5:
                self._add_result(
                    'soil_test', 'grain_specific_gravity', grain_specific_gravity,
                    '比重范围', 'warning',
                    f'比重({grain_specific_gravity})超出常规范围(2.0-3.5)，建议复核数据',
                    'warning'
                )
        
        # 压缩系数范围校验
        compression_index = data.get('compression_index')
        if compression_index is not None:
            if compression_index < 0:
                self._add_result(
                    'soil_test', 'compression_index', compression_index,
                    '压缩系数范围', 'error',
                    f'压缩系数({compression_index})不能为负值',
                    'error'
                )
            elif compression_index > 5:
                self._add_result(
                    'soil_test', 'compression_index', compression_index,
                    '压缩系数范围', 'warning',
                    f'压缩系数({compression_index})过大，超出常规范围，建议复核数据',
                    'warning'
                )
        
        # 界限含水量范围校验
        liquid_limit = data.get('liquid_limit')
        if liquid_limit is not None:
            if liquid_limit < 10:
                self._add_result(
                    'soil_test', 'liquid_limit', liquid_limit,
                    '液限范围', 'warning',
                    f'液限({liquid_limit}%)过低，建议复核数据',
                    'warning'
                )
            elif liquid_limit > 100:
                self._add_result(
                    'soil_test', 'liquid_limit', liquid_limit,
                    '液限范围', 'warning',
                    f'液限({liquid_limit}%)过高，建议复核数据',
                    'warning'
                )
        
        plastic_limit = data.get('plastic_limit')
        if plastic_limit is not None:
            if plastic_limit < 5:
                self._add_result(
                    'soil_test', 'plastic_limit', plastic_limit,
                    '塑限范围', 'warning',
                    f'塑限({plastic_limit}%)过低，建议复核数据',
                    'warning'
                )
            elif plastic_limit > 50:
                self._add_result(
                    'soil_test', 'plastic_limit', plastic_limit,
                    '塑限范围', 'warning',
                    f'塑限({plastic_limit}%)过高，建议复核数据',
                    'warning'
                )
        
        # 界限含水量逻辑校验
        if liquid_limit is not None and plastic_limit is not None:
            if liquid_limit <= plastic_limit:
                self._add_result(
                    'soil_test', 'limits', f'ωL={liquid_limit}, ωP={plastic_limit}',
                    '界限含水量', 'error',
                    '液限应大于塑限',
                    'error'
                )
        
        # 计算字段复核
        # 1. 孔隙比计算复核
        if 'void_ratio' in data and density is not None and grain_specific_gravity is not None and water_content is not None:
            # 计算理论孔隙比
            theoretical_void_ratio = (grain_specific_gravity * (1 + water_content / 100) / density) - 1
            actual_void_ratio = data['void_ratio']
            if actual_void_ratio is not None:
                # 允许0.05的误差
                if abs(actual_void_ratio - theoretical_void_ratio) > 0.05:
                    self._add_result(
                        'soil_test', 'void_ratio', actual_void_ratio,
                        '孔隙比计算复核', 'warning',
                        f'孔隙比计算异常：输入值({actual_void_ratio})与理论计算值({theoretical_void_ratio:.2f})差异超过0.05，建议复核',
                        'warning'
                    )
        
        # 2. 饱和度计算复核
        void_ratio = data.get('void_ratio')  # 确保void_ratio变量已定义
        if 'saturation' in data and void_ratio is not None and water_content is not None and grain_specific_gravity is not None:
            # 计算理论饱和度
            theoretical_saturation = (water_content * grain_specific_gravity / void_ratio) * 100 if void_ratio > 0 else 0
            theoretical_saturation = max(0, min(100, theoretical_saturation))
            actual_saturation = data['saturation']
            if actual_saturation is not None:
                # 允许5%的误差
                if abs(actual_saturation - theoretical_saturation) > 5:
                    self._add_result(
                        'soil_test', 'saturation', actual_saturation,
                        '饱和度计算复核', 'warning',
                        f'饱和度计算异常：输入值({actual_saturation}%)与理论计算值({theoretical_saturation:.1f}%)差异超过5%，建议复核',
                        'warning'
                    )
        
        # 3. 塑性指数计算复核
        if 'plasticity_index' in data and liquid_limit is not None and plastic_limit is not None:
            theoretical_plasticity_index = liquid_limit - plastic_limit
            actual_plasticity_index = data['plasticity_index']
            if actual_plasticity_index is not None:
                if actual_plasticity_index != theoretical_plasticity_index:
                    self._add_result(
                        'soil_test', 'plasticity_index', actual_plasticity_index,
                        '塑性指数计算复核', 'warning',
                        f'塑性指数计算异常：输入值({actual_plasticity_index})与理论计算值({theoretical_plasticity_index})不符，建议复核',
                        'warning'
                    )
        
        # 4. 液性指数计算复核
        if 'liquidity_index' in data and water_content is not None and liquid_limit is not None and plastic_limit is not None:
            if liquid_limit > plastic_limit:  # 避免除以零
                theoretical_liquidity_index = (water_content - plastic_limit) / (liquid_limit - plastic_limit)
                actual_liquidity_index = data['liquidity_index']
                if actual_liquidity_index is not None:
                    # 允许0.1的误差
                    if abs(actual_liquidity_index - theoretical_liquidity_index) > 0.1:
                        self._add_result(
                            'soil_test', 'liquidity_index', actual_liquidity_index,
                            '液性指数计算复核', 'warning',
                            f'液性指数计算异常：输入值({actual_liquidity_index})与理论计算值({theoretical_liquidity_index:.2f})差异超过0.1，建议复核',
                            'warning'
                        )
        
        # 5. 干密度计算复核
        if 'dry_density' in data and density is not None and water_content is not None:
            theoretical_dry_density = density / (1 + water_content / 100)
            actual_dry_density = data['dry_density']
            if actual_dry_density is not None:
                # 允许0.05的误差
                if abs(actual_dry_density - theoretical_dry_density) > 0.05:
                    self._add_result(
                        'soil_test', 'dry_density', actual_dry_density,
                        '干密度计算复核', 'warning',
                        f'干密度计算异常：输入值({actual_dry_density}g/cm³)与理论计算值({theoretical_dry_density:.2f}g/cm³)差异超过0.05，建议复核',
                        'warning'
                    )
    
    def _validate_relations(self, data: Dict[str, Any]):
        """土工试验数据关联校验"""
        # 平行试验数据离散度校验
        parallel_tests = data.get('parallel_tests', [])
        if len(parallel_tests) >= 3:
            # 计算标准差和离散度
            values = [test.get('value') for test in parallel_tests if test.get('value') is not None]
            if len(values) >= 3:
                mean = sum(values) / len(values)
                std_dev = (sum((x - mean) ** 2 for x in values) / len(values)) ** 0.5
                cv = std_dev / mean * 100 if mean != 0 else 0
                
                if cv > 10:  # 物理参数离散度阈值
                    self._add_result(
                        'soil_test', 'parallel_tests', f'CV={cv:.1f}%',
                        '平行试验离散度', 'warning',
                        f'平行试验数据离散度过大(CV={cv:.1f}%)，建议重新试验或备注原因',
                        'warning'
                    )
        
        # 试验数据与地层关联校验
        stratum_code = data.get('stratum_code')
        if not stratum_code:
            self._add_result(
                'soil_test', 'stratum_code', '',
                '地层关联', 'warning',
                '土工试验数据未关联地层代号',
                'warning'
            )
        
        # 试验数据与钻孔关联校验（要求所有土工试验数据与钻孔一一对应）
        borehole_id = data.get('borehole_id')
        if not borehole_id:
            self._add_result(
                'soil_test', 'borehole_id', '',
                '钻孔关联', 'error',
                '土工试验数据未关联钻孔编号，所有土工试验数据必须与钻孔一一对应',
                'error'
            )
        
        # 试验数据与项目关联校验
        project_id = data.get('project_id')
        if not project_id:
            self._add_result(
                'soil_test', 'project_id', '',
                '项目关联', 'warning',
                '土工试验数据未关联项目编号',
                'warning'
            )


class WaterQualityValidator(DataValidator):
    """水质简分析数据校验器"""
    
    def _validate_format(self, data: Dict[str, Any]):
        """水质简分析数据格式校验"""
        # pH值范围校验
        ph_value = data.get('ph_value')
        if ph_value is not None:
            if ph_value < 0 or ph_value > 14:
                self._add_result(
                    'water_quality', 'ph_value', ph_value,
                    'pH值范围', 'error',
                    f'pH值({ph_value})超出合理范围(0-14)',
                    'error'
                )
            elif ph_value < 4.5 or ph_value > 9.5:
                self._add_result(
                    'water_quality', 'ph_value', ph_value,
                    'pH值范围', 'warning',
                    f'pH值({ph_value})超出岩土工程勘察常规范围(4.5-9.5)',
                    'warning'
                )
        
        # 离子浓度格式校验
        ions = ['ca_ion', 'mg_ion', 'na_ion', 'k_ion', 'cl_ion', 'so4_ion', 'hco3_ion', 'co3_ion']
        for ion in ions:
            value = data.get(ion)
            if value is not None:
                if not isinstance(value, (int, float)) or value < 0:
                    self._add_result(
                        'water_quality', ion, value,
                        '离子浓度格式', 'error',
                        f'{ion}浓度({value})格式错误或<0',
                        'error'
                    )
    
    def _validate_soluble_salt_analysis(self, data: Dict[str, Any]):
        """易溶盐分析数据校验"""
        # 检查易溶盐分析数据
        salt_fields = ['soluble_salt_total', 'cl_content', 'so4_content', 'hco3_content', 'co3_content', 'ca_content', 'mg_content', 'na_content', 'k_content']
        has_salt_data = any(data.get(field) is not None for field in salt_fields)
        
        if not has_salt_data:
            return
        
        # 计算易溶盐总量
        calculated_total = sum([
            data.get('cl_content', 0),
            data.get('so4_content', 0),
            data.get('hco3_content', 0),
            data.get('co3_content', 0),
            data.get('ca_content', 0),
            data.get('mg_content', 0),
            data.get('na_content', 0),
            data.get('k_content', 0)
        ])
        
        # 与输入的易溶盐总量比较
        input_total = data.get('soluble_salt_total')
        if input_total is not None:
            if abs(calculated_total - input_total) > 0.1 * input_total:
                self._add_result(
                    'water_quality', 'soluble_salt_total', input_total,
                    '易溶盐总量校验', 'warning',
                    f'易溶盐总量计算值({calculated_total:.2f})与输入值({input_total:.2f})差异超过10%，建议复核',
                    'warning'
                )
        
        # 保存计算的易溶盐总量
        data['calculated_soluble_salt_total'] = calculated_total
        
        # 侵蚀性判定
        cl_content = data.get('cl_content', 0)
        if cl_content > 500:
            self._add_result(
                'water_quality', 'cl_content', cl_content,
                '氯离子侵蚀性', 'warning',
                f'氯离子含量({cl_content}mg/L)较高，可能具有侵蚀性',
                'warning'
            )
        
        so4_content = data.get('so4_content', 0)
        if so4_content > 1000:
            self._add_result(
                'water_quality', 'so4_content', so4_content,
                '硫酸根离子侵蚀性', 'warning',
                f'硫酸根离子含量({so4_content}mg/L)较高，可能具有侵蚀性',
                'warning'
            )
    
    def _validate_nutrient_balance(self, data: Dict[str, Any]):
        """营养离子平衡校验"""
        # 检查营养离子数据
        nutrient_fields = ['total_nitrogen', 'ammonium_nitrogen', 'nitrate_nitrogen', 'nitrite_nitrogen', 'total_phosphorus', 'available_phosphorus', 'total_potassium', 'available_potassium']
        has_nutrient_data = any(data.get(field) is not None for field in nutrient_fields)
        
        if not has_nutrient_data:
            return
        
        # 氮平衡校验
        total_n = data.get('total_nitrogen')
        inorganic_n = sum([
            data.get('ammonium_nitrogen', 0),
            data.get('nitrate_nitrogen', 0),
            data.get('nitrite_nitrogen', 0)
        ])
        
        if total_n is not None and total_n > 0:
            organic_n = total_n - inorganic_n
            data['organic_nitrogen'] = organic_n
            
            if organic_n < 0:
                self._add_result(
                    'water_quality', 'total_nitrogen', total_n,
                    '氮平衡', 'error',
                    f'总氮({total_n}mg/kg)小于无机氮之和({inorganic_n}mg/kg)，数据矛盾',
                    'error'
                )
            
            # 氮形态比例分析
            if total_n > 0:
                inorganic_ratio = inorganic_n / total_n * 100
                organic_ratio = 100 - inorganic_ratio
                
                self._add_result(
                    'water_quality', 'nitrogen_balance', f'无机氮{inorganic_ratio:.1f}%, 有机氮{organic_ratio:.1f}%',
                    '氮形态比例', 'pass',
                    f'氮形态比例分析完成：无机氮{inorganic_ratio:.1f}%，有机氮{organic_ratio:.1f}%',
                    'info'
                )
        
        # 标记修改过的字段
        if 'modified_fields' not in data:
            data['modified_fields'] = []
        for field in ['calculated_soluble_salt_total', 'organic_nitrogen']:
            if field in data and field not in data['modified_fields']:
                data['modified_fields'].append(field)
    
    def _validate_logic(self, data: Dict[str, Any]):
        """水质简分析数据逻辑校验"""
        # 离子平衡校验
        cations = sum([
            data.get('ca_ion', 0),
            data.get('mg_ion', 0),
            data.get('na_ion', 0),
            data.get('k_ion', 0)
        ])
        
        anions = sum([
            data.get('cl_ion', 0),
            data.get('so4_ion', 0),
            data.get('hco3_ion', 0),
            data.get('co3_ion', 0)
        ])
        
        if cations > 0 and anions > 0:
            relative_error = abs(cations - anions) / max(cations, anions) * 100
            if relative_error > 10:
                self._add_result(
                    'water_quality', 'ion_balance', f'误差={relative_error:.1f}%',
                    '离子平衡', 'error',
                    f'阳离子与阴离子总浓度相对误差({relative_error:.1f}%)>10%，数据矛盾，建议复核',
                    'error'
                )
        
        # 易溶盐分析校验
        self._validate_soluble_salt_analysis(data)
        
        # 营养离子平衡校验
        self._validate_nutrient_balance(data)
        
        # 总溶解固体(TDS)校验
        tds = data.get('tds')
        if tds is not None:
            if tds < 0:
                self._add_result(
                    'water_quality', 'tds', tds,
                    'TDS范围', 'error',
                    f'总溶解固体({tds}mg/L)<0，数据错误',
                    'error'
                )
            elif tds > 10000:
                self._add_result(
                    'water_quality', 'tds', tds,
                    'TDS范围', 'warning',
                    f'总溶解固体({tds}mg/L)>10000mg/L，可能为咸水或卤水',
                    'warning'
                )
        
        # 硬度校验
        hardness = data.get('hardness')
        if hardness is not None:
            if hardness < 0:
                self._add_result(
                    'water_quality', 'hardness', hardness,
                    '硬度范围', 'error',
                    f'硬度({hardness}mg/L)<0，数据错误',
                    'error'
                )
            elif hardness > 500:
                self._add_result(
                    'water_quality', 'hardness', hardness,
                    '硬度范围', 'warning',
                    f'硬度({hardness}mg/L)>500mg/L，为极硬水',
                    'warning'
                )
        
        # 侵蚀性离子校验
        so4_ion = data.get('so4_ion', 0)
        cl_ion = data.get('cl_ion', 0)
        if so4_ion > 500 or cl_ion > 500:
            self._add_result(
                'water_quality', 'aggressive_ions', f'SO4={so4_ion}, Cl={cl_ion}',
                '侵蚀性离子', 'warning',
                f'侵蚀性离子浓度较高(SO4={so4_ion}mg/L, Cl={cl_ion}mg/L)，需关注混凝土腐蚀性',
                'warning'
            )
    
    def _validate_relations(self, data: Dict[str, Any]):
        """水质简分析数据关联校验"""
        # 水质数据与钻孔关联校验（要求所有水质分析数据与钻孔一一对应）
        borehole_id = data.get('borehole_id')
        if not borehole_id:
            self._add_result(
                'water_quality', 'borehole_id', '',
                '钻孔关联', 'error',
                '水质简分析数据未关联钻孔编号，所有水质分析数据必须与钻孔一一对应',
                'error'
            )
        
        # 水质数据与项目关联校验
        project_id = data.get('project_id')
        if not project_id:
            self._add_result(
                'water_quality', 'project_id', '',
                '项目关联', 'warning',
                '水质简分析数据未关联项目编号',
                'warning'
            )
        
        # 水质数据与地层关联校验
        stratum_code = data.get('stratum_code')
        if not stratum_code:
            self._add_result(
                'water_quality', 'stratum_code', '',
                '地层关联', 'warning',
                '水质简分析数据未关联地层代号',
                'warning'
            )


class ExplorationPointValidator(DataValidator):
    """勘探点数据校验器"""
    
    def _validate_format(self, data: Dict[str, Any]):
        """勘探点数据格式校验"""
        # 勘探点编号格式校验
        point_id = data.get('point_id', '')
        if point_id:
            pattern = r'^[A-Za-z0-9]+$'
            if not re.match(pattern, point_id):
                self._add_result(
                    'exploration_point', 'point_id', point_id,
                    '勘探点编号格式', 'error',
                    '勘探点编号格式错误，应使用字母和数字组合',
                    'error'
                )
        
        # 坐标格式校验
        for coord in ['x_coord', 'y_coord', 'z_coord']:
            value = data.get(coord)
            if value is not None:
                if not isinstance(value, (int, float)):
                    self._add_result(
                        'exploration_point', coord, value,
                        f'{coord}格式', 'error',
                        f'{coord}({value})格式错误，应使用数值类型',
                        'error'
                    )
    
    def _validate_logic(self, data: Dict[str, Any]):
        """勘探点数据逻辑校验"""
        # 勘探点深度范围校验
        borehole_depth = data.get('borehole_depth')
        if borehole_depth is not None:
            if borehole_depth < 0:
                self._add_result(
                    'exploration_point', 'borehole_depth', borehole_depth,
                    '钻孔深度范围', 'error',
                    f'钻孔深度({borehole_depth}m)不能为负值',
                    'error'
                )
            elif borehole_depth > 100:  # 实际工程中很少超过100m
                self._add_result(
                    'exploration_point', 'borehole_depth', borehole_depth,
                    '钻孔深度范围', 'warning',
                    f'钻孔深度({borehole_depth}m)超过常规范围，建议确认',
                    'warning'
                )
        
        # 坐标合理性校验
        x_coord = data.get('x_coord')
        y_coord = data.get('y_coord')
        if x_coord is not None and y_coord is not None:
            # 检查坐标是否在合理范围内（示例范围，实际应根据项目情况调整）
            if abs(x_coord) > 1e7 or abs(y_coord) > 1e7:
                self._add_result(
                    'exploration_point', 'coordinates', f'X={x_coord}, Y={y_coord}',
                    '坐标合理性', 'warning',
                    f'坐标值({x_coord}, {y_coord})过大，建议确认',
                    'warning'
                )
        
        # 坐标系统校验
        coord_system = data.get('coord_system', '')
        if not coord_system:
            self._add_result(
                'exploration_point', 'coord_system', '',
                '坐标系统', 'warning',
                '未指定坐标系统，应使用现行国家坐标系（如2000国家大地坐标系）',
                'warning'
            )
        elif coord_system not in ['2000国家大地坐标系', 'CGCS2000', 'WGS84']:
            self._add_result(
                'exploration_point', 'coord_system', coord_system,
                '坐标系统', 'error',
                f'坐标系统({coord_system})不符合现行国家坐标系要求，应使用2000国家大地坐标系',
                'error'
            )
        
        # 高程系统校验
        elevation_system = data.get('elevation_system', '')
        if not elevation_system:
            self._add_result(
                'exploration_point', 'elevation_system', '',
                '高程系统', 'warning',
                '未指定高程系统，应使用黄海高程系',
                'warning'
            )
        elif elevation_system not in ['黄海高程系', '1985国家高程基准']:
            self._add_result(
                'exploration_point', 'elevation_system', elevation_system,
                '高程系统', 'error',
                f'高程系统({elevation_system})不符合要求，应使用黄海高程系',
                'error'
            )
    
    def _validate_relations(self, data: Dict[str, Any]):
        """勘探点数据关联校验"""
        # 勘探点与项目关联校验
        project_id = data.get('project_id')
        if not project_id:
            self._add_result(
                'exploration_point', 'project_id', '',
                '项目关联', 'warning',
                '勘探点数据未关联项目编号',
                'warning'
            )


class ProfileLineValidator(DataValidator):
    """剖面线设置校验器"""
    
    def _validate_format(self, data: Dict[str, Any]):
        """剖面线数据格式校验"""
        # 剖面线编号格式校验
        profile_id = data.get('profile_id', '')
        if profile_id:
            pattern = r'^[A-Za-z0-9-]+$'
            if not re.match(pattern, profile_id):
                self._add_result(
                    'profile_line', 'profile_id', profile_id,
                    '剖面线编号格式', 'error',
                    '剖面线编号格式错误，应使用字母、数字和连字符组合',
                    'error'
                )
        
        # 点列表格式校验
        points = data.get('points', [])
        if not isinstance(points, list):
            self._add_result(
                'profile_line', 'points', points,
                '点列表格式', 'error',
                '剖面线点列表格式错误，应使用列表类型',
                'error'
            )
        elif len(points) < 2:
            self._add_result(
                'profile_line', 'points', len(points),
                '点列表长度', 'error',
                f'剖面线至少需要2个点，当前只有{len(points)}个点',
                'error'
            )
    
    def _validate_logic(self, data: Dict[str, Any]):
        """剖面线数据逻辑校验"""
        # 检查剖面线长度合理性
        points = data.get('points', [])
        if len(points) >= 2:
            # 计算剖面线长度（简化计算）
            total_length = 0
            for i in range(len(points) - 1):
                x1, y1 = points[i].get('x', 0), points[i].get('y', 0)
                x2, y2 = points[i+1].get('x', 0), points[i+1].get('y', 0)
                segment_length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
                total_length += segment_length
            
            if total_length < 1.0:
                self._add_result(
                    'profile_line', 'length', total_length,
                    '剖面线长度', 'error',
                    f'剖面线长度({total_length:.2f}m)过短，建议调整',
                    'error'
                )
            elif total_length > 10000.0:  # 10km，根据实际项目调整
                self._add_result(
                    'profile_line', 'length', total_length,
                    '剖面线长度', 'warning',
                    f'剖面线长度({total_length:.2f}m)过长，建议确认',
                    'warning'
                )
    
    def _validate_relations(self, data: Dict[str, Any]):
        """剖面线数据关联校验"""
        # 剖面线与勘探点关联校验
        associated_points = data.get('associated_points', [])
        if not associated_points:
            self._add_result(
                'profile_line', 'associated_points', '',
                '勘探点关联', 'warning',
                '剖面线未关联任何勘探点',
                'warning'
            )


class BoreholeValidator(DataValidator):
    """钻孔数据校验器"""
    
    def _validate_format(self, data: Dict[str, Any]):
        """钻孔数据格式校验"""
        # 钻孔编号格式校验
        borehole_id = data.get('borehole_id', '')
        if borehole_id:
            pattern = r'^[A-Za-z0-9]+$'
            if not re.match(pattern, borehole_id):
                self._add_result(
                    'borehole', 'borehole_id', borehole_id,
                    '钻孔编号格式', 'error',
                    '钻孔编号格式错误，应使用字母和数字组合',
                    'error'
                )
        
        # 钻孔深度格式校验
        borehole_depth = data.get('borehole_depth')
        if borehole_depth is not None:
            if not isinstance(borehole_depth, (int, float)) or borehole_depth <= 0:
                self._add_result(
                    'borehole', 'borehole_depth', borehole_depth,
                    '钻孔深度格式', 'error',
                    f'钻孔深度({borehole_depth})格式错误或≤0',
                    'error'
                )
    
    def _validate_logic(self, data: Dict[str, Any]):
        """钻孔数据逻辑校验"""
        # 勘探点深度与最后一层层底深度一致性校验
        borehole_depth = data.get('borehole_depth')
        strata = data.get('strata', [])
        
        if borehole_depth is not None and strata:
            # 获取最后一层的底深度
            last_stratum = sorted(strata, key=lambda x: x.get('bottom_depth', 0), reverse=True)[0]
            last_bottom_depth = last_stratum.get('bottom_depth')
            
            if last_bottom_depth is not None:
                depth_diff = abs(borehole_depth - last_bottom_depth)
                if depth_diff > 0.5:  # 允许0.5m的误差
                    self._add_result(
                        'borehole', 'depth_consistency', f'孔深={borehole_depth}, 最后一层底深={last_bottom_depth}',
                        '孔深与层底深度一致性', 'error',
                        f'勘探点深度({borehole_depth}m)与最后一层底深度({last_bottom_depth}m)差异超过0.5m，建议复核',
                        'error'
                    )
                elif depth_diff > 0:
                    self._add_result(
                        'borehole', 'depth_consistency', f'孔深={borehole_depth}, 最后一层底深={last_bottom_depth}',
                        '孔深与层底深度一致性', 'warning',
                        f'勘探点深度({borehole_depth}m)与最后一层底深度({last_bottom_depth}m)存在差异，建议确认',
                        'warning'
                    )
    
    def _validate_relations(self, data: Dict[str, Any]):
        """钻孔数据关联校验"""
        # 同一孔同一深度每种试验只能为一组校验
        self._validate_test_uniqueness(data)
        
        # 根据地层埋深自动更新所在地层层号
        self._update_stratum_layer_numbers(data)
        
        # 计算所有计算字段
        self._calculate_computed_fields(data)
    
    def _validate_test_uniqueness(self, data: Dict[str, Any]):
        """同一孔同一深度每种试验只能为一组校验"""
        borehole_id = data.get('borehole_id')
        if not borehole_id:
            return
        
        # 收集所有试验数据
        all_tests = []
        
        # 原位测试数据
        insitu_tests = data.get('insitu_tests', [])
        for test in insitu_tests:
            test['test_category'] = 'insitu_test'
            all_tests.append(test)
        
        # 取样数据
        samples = data.get('samples', [])
        for sample in samples:
            sample['test_category'] = 'sample'
            all_tests.append(sample)
        
        # 土工试验数据
        soil_tests = data.get('soil_tests', [])
        for test in soil_tests:
            test['test_category'] = 'soil_test'
            all_tests.append(test)
        
        # 按深度和试验类型分组
        test_groups = {}
        for test in all_tests:
            test_depth = test.get('test_depth') or test.get('sample_depth')
            test_type = test.get('test_type') or test.get('sample_type')
            test_category = test.get('test_category')
            
            if test_depth is not None and test_type:
                key = (test_depth, test_type, test_category)
                if key in test_groups:
                    test_groups[key].append(test)
                else:
                    test_groups[key] = [test]
        
        # 检查重复试验
        for key, tests in test_groups.items():
            if len(tests) > 1:
                test_depth, test_type, test_category = key
                self._add_result(
                    'borehole', 'test_uniqueness', f'{test_category}-{test_type}-{test_depth}',
                    '试验唯一性', 'error',
                    f'同一钻孔同一深度({test_depth}m)存在多个相同类型({test_type})的{test_category}数据',
                    'error'
                )
    
    def _update_stratum_layer_numbers(self, data: Dict[str, Any]):
        """根据地层埋深自动更新所在地层层号"""
        strata = data.get('strata', [])
        insitu_tests = data.get('insitu_tests', [])
        soil_tests = data.get('soil_tests', [])
        samples = data.get('samples', [])
        
        # 按深度排序地层
        sorted_strata = sorted(strata, key=lambda x: x.get('top_depth', 0))
        
        # 更新原位测试的层号
        for test in insitu_tests:
            test_depth = test.get('test_depth')
            if test_depth is not None:
                # 找到对应的地层
                for stratum in sorted_strata:
                    top_depth = stratum.get('top_depth', 0)
                    bottom_depth = stratum.get('bottom_depth', float('inf'))
                    if top_depth <= test_depth < bottom_depth:
                        test['stratum_code'] = stratum.get('stratum_code', '')
                        # 添加修改记录
                        test['modified_fields'] = test.get('modified_fields', [])
                        test['modified_fields'].append('stratum_code')
                        break
        
        # 更新土工试验的层号
        for test in soil_tests:
            sample_depth = test.get('sample_depth') or test.get('test_depth')
            if sample_depth is not None:
                # 找到对应的地层
                for stratum in sorted_strata:
                    top_depth = stratum.get('top_depth', 0)
                    bottom_depth = stratum.get('bottom_depth', float('inf'))
                    if top_depth <= sample_depth < bottom_depth:
                        test['stratum_code'] = stratum.get('stratum_code', '')
                        # 添加修改记录
                        test['modified_fields'] = test.get('modified_fields', [])
                        test['modified_fields'].append('stratum_code')
                        break
        
        # 更新取样数据的层号
        for sample in samples:
            sample_depth = sample.get('sample_depth')
            if sample_depth is not None:
                # 找到对应的地层
                for stratum in sorted_strata:
                    top_depth = stratum.get('top_depth', 0)
                    bottom_depth = stratum.get('bottom_depth', float('inf'))
                    if top_depth <= sample_depth < bottom_depth:
                        sample['stratum_code'] = stratum.get('stratum_code', '')
                        # 添加修改记录
                        sample['modified_fields'] = sample.get('modified_fields', [])
                        sample['modified_fields'].append('stratum_code')
                        break
    
    def _calculate_computed_fields(self, data: Dict[str, Any]):
        """计算所有计算字段"""
        # 计算地层的层厚
        strata = data.get('strata', [])
        for stratum in strata:
            top_depth = stratum.get('top_depth')
            bottom_depth = stratum.get('bottom_depth')
            if top_depth is not None and bottom_depth is not None:
                thickness = bottom_depth - top_depth
                if 'thickness' not in stratum or stratum['thickness'] != thickness:
                    stratum['thickness'] = thickness
                    # 添加修改记录
                    stratum['modified_fields'] = stratum.get('modified_fields', [])
                    stratum['modified_fields'].append('thickness')
        
        # 计算原位测试的校正值
        insitu_tests = data.get('insitu_tests', [])
        for test in insitu_tests:
            # 标准贯入试验校正
            if test.get('test_type') == 'SPT':
                n_value = test.get('n_value')
                correction_factor = test.get('correction_factor', 1.0)
                if n_value is not None:
                    corrected_n_value = n_value * correction_factor
                    if 'corrected_n_value' not in test or test['corrected_n_value'] != corrected_n_value:
                        test['corrected_n_value'] = corrected_n_value
                        # 添加修改记录
                        test['modified_fields'] = test.get('modified_fields', [])
                        test['modified_fields'].append('corrected_n_value')
            
            # 静力触探摩阻比计算
            if test.get('test_type') == 'CPT':
                qc_value = test.get('qc_value')
                fs_value = test.get('fs_value')
                if qc_value is not None and fs_value is not None and qc_value > 0:
                    friction_ratio = fs_value / qc_value * 100
                    if 'friction_ratio' not in test or test['friction_ratio'] != friction_ratio:
                        test['friction_ratio'] = friction_ratio
                        # 添加修改记录
                        test['modified_fields'] = test.get('modified_fields', [])
                        test['modified_fields'].append('friction_ratio')
        
        # 计算土工试验的物理指标
        soil_tests = data.get('soil_tests', [])
        for test in soil_tests:
            # 计算塑性指数
            liquid_limit = test.get('liquid_limit')
            plastic_limit = test.get('plastic_limit')
            if liquid_limit is not None and plastic_limit is not None:
                plasticity_index = liquid_limit - plastic_limit
                if 'plasticity_index' not in test or test['plasticity_index'] != plasticity_index:
                    test['plasticity_index'] = plasticity_index
                    # 添加修改记录
                    test['modified_fields'] = test.get('modified_fields', [])
                    test['modified_fields'].append('plasticity_index')
            
            # 计算液性指数
            water_content = test.get('water_content')
            if liquid_limit is not None and plastic_limit is not None and water_content is not None:
                if plastic_limit < liquid_limit:  # 避免除以零
                    liquidity_index = (water_content - plastic_limit) / (liquid_limit - plastic_limit)
                    if 'liquidity_index' not in test or test['liquidity_index'] != liquidity_index:
                        test['liquidity_index'] = liquidity_index
                        # 添加修改记录
                        test['modified_fields'] = test.get('modified_fields', [])
                        test['modified_fields'].append('liquidity_index')
            
            # 计算饱和度
            density = test.get('density')
            void_ratio = test.get('void_ratio')
            if density is not None and void_ratio is not None:
                # 假设土粒相对密度为2.7
                gs = test.get('grain_specific_gravity', 2.7)
                water_density = 1.0  # g/cm³
                saturation = (density * void_ratio) / (gs * water_density) * 100
                # 确保饱和度在0-100%之间
                saturation = max(0, min(100, saturation))
                if 'saturation' not in test or abs(test['saturation'] - saturation) > 0.01:  # 允许0.01的误差
                    test['saturation'] = saturation
                    # 添加修改记录
                    test['modified_fields'] = test.get('modified_fields', [])
                    test['modified_fields'].append('saturation')


class ValidationWorker(QThread):
    """校验工作线程"""
    
    # 信号定义
    progress_updated = pyqtSignal(int)
    result_ready = pyqtSignal(list)
    validation_completed = pyqtSignal()
    update_completed = pyqtSignal(bool, int)  # 参数：是否成功，更新记录数
    
    def __init__(self, project_data: Dict[str, Any], perform_updates: bool = False):
        super().__init__()
        self.project_data = project_data
        self.perform_updates = perform_updates
    
    def _create_validator(self, data_type: str) -> DataValidator:
        """创建对应的校验器"""
        if data_type == 'stratum':
            return StratumValidator()
        elif data_type == 'insitu_test':
            return InsituTestValidator()
        elif data_type == 'soil_test':
            return SoilTestValidator()
        elif data_type == 'water_quality':
            return WaterQualityValidator()
        elif data_type == 'borehole':
            return BoreholeValidator()
        elif data_type == 'exploration_point':
            return ExplorationPointValidator()
        elif data_type == 'profile_line':
            return ProfileLineValidator()
        elif data_type == 'common':
            return DateValidator()
        else:
            return DataValidator()
    
    def run(self):
        """执行校验"""
        all_results = []
        
        # 定义数据类型映射
        data_type_mapping = {
            'exploration_points': 'exploration_point',
            'strata': 'stratum',
            'insitu_tests': 'insitu_test',
            'soil_tests': 'soil_test',
            'water_quality_tests': 'water_quality',
            'boreholes': 'borehole',
            'profile_lines': 'profile_line'
        }
        
        # 收集所有需要校验的数据项，计算总数量
        all_items = []
        for data_key, data_type in data_type_mapping.items():
            if data_key in self.project_data:
                items = self.project_data[data_key]
                for item in items:
                    all_items.append((data_type, item))
        
        total_items = len(all_items) + 1  # +1 for stratum consistency check
        
        # 遍历所有数据项进行校验
        for i, (data_type, item) in enumerate(all_items):
            validator = self._create_validator(data_type)
            results = validator.validate(item)
            all_results.extend(results)
            
            # 收集修改过的数据
            if 'modified_fields' in item and item['modified_fields']:
                for field in item['modified_fields']:
                    all_results.append(ValidationResult(
                        data_type,
                        field,
                        item.get(field, ''),
                        '字段更新',
                        'updated',
                        f'{field}字段已更新',
                        'info'
                    ))
            
            # 更新进度
            progress = int((i + 1) / total_items * 100)
            self.progress_updated.emit(progress)
        
        # 执行跨钻孔的地层一致性校验
        stratum_consistency_results = self._check_stratum_consistency()
        all_results.extend(stratum_consistency_results)
        
        # 如果需要执行数据库更新
        if self.perform_updates:
            self.progress_updated.emit(75)  # 更新进度
            logger.info("开始执行数据库更新...")
            
            # 提取项目ID
            project_id = self.project_data.get('project_id')
            logger.info(f"获取到项目ID: {project_id}")
            
            # 创建数据库管理器和更新器，传入项目ID
            db_manager = DatabaseManager()
            updater = DatabaseUpdater(db_manager, project_id)
            
            # 执行更新
            success = updater.update_all_data()
            
            # 发送更新完成信号
            self.update_completed.emit(success, updater.updated_count)
        
        # 更新进度为100%
        self.progress_updated.emit(100)
        
        # 发送结果
        self.result_ready.emit(all_results)
        self.validation_completed.emit()
    
    def _check_stratum_consistency(self) -> List[ValidationResult]:
        """检查所有勘探点中地层编号和名称的一致性"""
        results = []
        
        # 收集所有地层数据
        stratum_map = {}
        
        # 从所有钻孔中收集地层数据
        if 'boreholes' in self.project_data:
            for borehole in self.project_data['boreholes']:
                if 'strata' in borehole:
                    for stratum in borehole['strata']:
                        stratum_code = stratum.get('stratum_code', '')
                        stratum_name = stratum.get('stratum_name', '') or stratum.get('name', '')
                        
                        if stratum_code:
                            if stratum_code not in stratum_map:
                                stratum_map[stratum_code] = {
                                    'names': set(),
                                    'boreholes': set()
                                }
                            
                            if stratum_name:
                                stratum_map[stratum_code]['names'].add(stratum_name)
                            
                            borehole_id = borehole.get('borehole_id', '')
                            if borehole_id:
                                stratum_map[stratum_code]['boreholes'].add(borehole_id)
        
        # 检查是否有相同地层编号但不同名称的情况
        for stratum_code, info in stratum_map.items():
            if len(info['names']) > 1:
                # 找到出现频率最高的名称
                name_counts = {name: sum(1 for bh in info['boreholes'] if name in stratum_map[stratum_code]['names']) for name in info['names']}
                most_common_name = max(name_counts, key=name_counts.get)
                
                results.append(ValidationResult(
                    'stratum',
                    'stratum_consistency',
                    stratum_code,
                    '地层编号一致性',
                    'error',
                    f'地层编号{stratum_code}在不同钻孔中对应多个名称: {list(info["names"])}, 建议统一使用{most_common_name}',
                    'error'
                ))
        
        # 检查是否有相同名称但不同编号的情况
        name_to_codes = {}
        for stratum_code, info in stratum_map.items():
            for name in info['names']:
                if name:
                    if name not in name_to_codes:
                        name_to_codes[name] = set()
                    name_to_codes[name].add(stratum_code)
        
        for name, codes in name_to_codes.items():
            if len(codes) > 1:
                results.append(ValidationResult(
                    'stratum',
                    'stratum_consistency',
                    name,
                    '地层名称一致性',
                    'warning',
                    f'地层名称{name}对应多个地层编号: {list(codes)}, 建议检查地层编号是否统一',
                    'warning'
                ))
        
        return results


class DataValidationModule(QWidget):
    """数据校验模块主界面"""
    
    def __init__(self, parent=None, business_manager=None):
        super().__init__(parent)
        self.parent = parent
        self.business_manager = business_manager
        self.results = []
        self.init_ui()
    
    def init_ui(self):
        """初始化UI界面"""
        # 创建主布局
        main_layout = QVBoxLayout(self)
        
        # 创建控制面板
        self.create_control_panel(main_layout)
        
        # 创建结果显示区域
        self.create_results_area(main_layout)
        
        # 设置窗口属性
        self.setWindowTitle("数据校验")
        self.setMinimumSize(800, 600)
    
    def create_control_panel(self, layout):
        """创建控制面板"""
        control_group = QGroupBox("校验设置")
        control_layout = QFormLayout(control_group)
        
        # 校验选项
        self.format_check = QCheckBox("格式校验")
        self.format_check.setChecked(True)
        control_layout.addRow("校验选项:", self.format_check)
        
        self.logic_check = QCheckBox("逻辑校验")
        self.logic_check.setChecked(True)
        control_layout.addWidget(self.logic_check)
        
        self.relation_check = QCheckBox("关联校验")
        self.relation_check.setChecked(True)
        control_layout.addWidget(self.relation_check)
        
        # 数据更新选项
        self.perform_updates_check = QCheckBox("自动修复校验出的问题")
        self.perform_updates_check.setChecked(False)
        control_layout.addRow("数据更新:", self.perform_updates_check)
        
        # 校验按钮 - 全部项目数据一次性校验
        self.validate_btn = QPushButton("开始全部数据校验")
        self.validate_btn.clicked.connect(self.start_validation)
        control_layout.addRow("", self.validate_btn)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        control_layout.addRow("进度:", self.progress_bar)
        
        layout.addWidget(control_group)
    
    def create_results_area(self, layout):
        """创建结果显示区域"""
        # 创建分割器
        splitter = QSplitter(Qt.Vertical)
        
        # 创建统计信息区域
        stats_group = QGroupBox("校验统计")
        stats_layout = QHBoxLayout(stats_group)
        
        self.total_label = QLabel("总计: 0")
        self.pass_label = QLabel("通过: 0")
        self.warning_label = QLabel("警告: 0")
        self.error_label = QLabel("错误: 0")
        self.updated_label = QLabel("更新: 0")
        
        stats_layout.addWidget(self.total_label)
        stats_layout.addWidget(self.pass_label)
        stats_layout.addWidget(self.warning_label)
        stats_layout.addWidget(self.error_label)
        stats_layout.addWidget(self.updated_label)
        stats_layout.addStretch()
        
        # 创建结果表格
        self.results_table = QTableWidget()
        self.results_table.setColumnCount(8)
        self.results_table.setHorizontalHeaderLabels([
            "钻孔ID", "数据项ID", "数据类型", "字段", "值", "规则", "状态", "消息"
        ])
        
        # 创建详细消息区域
        self.details_text = QTextEdit()
        self.details_text.setReadOnly(True)
        self.details_text.setMaximumHeight(150)
        
        # 添加到分割器
        splitter.addWidget(stats_group)
        splitter.addWidget(self.results_table)
        splitter.addWidget(self.details_text)
        
        # 设置分割比例
        splitter.setSizes([50, 400, 150])
        
        layout.addWidget(splitter)
    
    def start_validation(self):
        """开始校验"""
        # 获取完整项目数据
        project_data = self._get_project_data()
        
        if not project_data:
            QMessageBox.warning(self, "警告", "暂无数据可校验")
            return
        
        # 显示进度条
        self.progress_bar.setVisible(True)
        self.validate_btn.setEnabled(False)
        
        # 创建工作线程，传入是否执行更新的参数
        perform_updates = self.perform_updates_check.isChecked()
        self.worker = ValidationWorker(project_data, perform_updates)
        
        # 连接信号
        self.worker.progress_updated.connect(self.update_progress)
        self.worker.result_ready.connect(self.display_results)
        self.worker.validation_completed.connect(self.on_validation_completed)
        self.worker.update_completed.connect(self.on_update_completed)
        
        # 启动线程
        self.worker.start()
    
    def on_update_completed(self, success: bool, updated_count: int):
        """处理数据更新完成信号"""
        if success:
            QMessageBox.information(self, "更新完成", f"数据库更新成功，共更新 {updated_count} 条记录")
        else:
            QMessageBox.critical(self, "更新失败", "数据库更新失败，请查看日志获取详细信息")
    
    def _get_project_data(self) -> Dict[str, Any]:
        """获取完整项目数据（包含所有数据类型）"""
        # 在实际应用中，这里应该从数据库或文件读取真实的完整项目数据
        return {
            'project_id': 'PROJ001',
            'project_name': '测试项目',
            'boreholes': [
                {
                    'borehole_id': 'ZK01',
                    'borehole_depth': 15.0,
                    'strata': [
                        {
                            'stratum_code': '①素填土',
                            'top_depth': 0.0,
                            'bottom_depth': 2.5
                        },
                        {
                            'stratum_code': '②₁粉质黏土',
                            'top_depth': 2.5,
                            'bottom_depth': 6.0
                        },
                        {
                            'stratum_code': '②₂黏土',
                            'top_depth': 6.0,
                            'bottom_depth': 10.5
                        },
                        {
                            'stratum_code': '③粉土',
                            'top_depth': 10.5,
                            'bottom_depth': 15.0
                        }
                    ],
                    'insitu_tests': [
                        {
                            'test_type': 'SPT',
                            'test_depth': 3.0,
                            'n_value': 15,
                            'correction_factor': 1.0
                        },
                        {
                            'test_type': 'SPT',
                            'test_depth': 7.0,
                            'n_value': 25,
                            'correction_factor': 1.0
                        }
                    ],
                    'samples': [
                        {
                            'sample_type': '取土样',
                            'sample_depth': 3.0
                        },
                        {
                            'sample_type': '取土样',
                            'sample_depth': 7.0
                        }
                    ],
                    'soil_tests': [
                        {
                            'sample_depth': 3.0,
                            'water_content': 22.5,
                            'liquid_limit': 32.0,
                            'plastic_limit': 18.0,
                            'density': 1.92,
                            'void_ratio': 0.62
                        },
                        {
                            'sample_depth': 7.0,
                            'water_content': 26.8,
                            'liquid_limit': 36.5,
                            'plastic_limit': 20.0,
                            'density': 1.88,
                            'void_ratio': 0.68
                        }
                    ]
                },
                # 测试孔深与层底深度不一致的情况
                {
                    'borehole_id': 'ZK02',
                    'borehole_depth': 16.0,
                    'strata': [
                        {
                            'stratum_code': '①素填土',
                            'top_depth': 0.0,
                            'bottom_depth': 2.0
                        },
                        {
                            'stratum_code': '②粉质黏土',
                            'top_depth': 2.0,
                            'bottom_depth': 15.0
                        }
                    ]
                }
            ],
            # 勘探点数据列表
            'exploration_points': [
                {
                    'point_id': 'ZK01',
                    'x_coord': 1000.0,
                    'y_coord': 2000.0,
                    'z_coord': 100.0,
                    'borehole_depth': 15.0
                },
                {
                    'point_id': 'ZK02',
                    'x_coord': 1050.0,
                    'y_coord': 2050.0,
                    'z_coord': 100.5,
                    'borehole_depth': 16.0
                },
                {
                    'point_id': 'ZK03',
                    'x_coord': 1100.0,
                    'y_coord': 2100.0,
                    'z_coord': 99.8,
                    'borehole_depth': 14.5
                }
            ],
            # 剖面线数据列表
            'profile_lines': [
                {
                    'profile_id': 'P1',
                    'profile_name': '剖面线1',
                    'points': [
                        {'x': 1000.0, 'y': 2000.0},
                        {'x': 1100.0, 'y': 2100.0}
                    ],
                    'associated_points': ['ZK01', 'ZK03']
                },
                {
                    'profile_id': 'P2',
                    'profile_name': '剖面线2',
                    'points': [
                        {'x': 1000.0, 'y': 2000.0},
                        {'x': 1050.0, 'y': 2050.0},
                        {'x': 1100.0, 'y': 2100.0}
                    ],
                    'associated_points': ['ZK01', 'ZK02', 'ZK03']
                },
                # 测试无效剖面线（只有一个点）
                {
                    'profile_id': 'P3',
                    'profile_name': '无效剖面线',
                    'points': [
                        {'x': 1000.0, 'y': 2000.0}
                    ],
                    'associated_points': []
                }
            ],
            # 单独的地层数据列表（用于地层校验）
            'strata': [
                {
                    'stratum_code': '①素填土',
                    'top_depth': 0.0,
                    'bottom_depth': 2.5,
                    'special_type': '可液化',
                    'test_data': {'n_value': 8}
                },
                {
                    'stratum_code': '②₁粉质黏土',
                    'top_depth': 2.5,
                    'bottom_depth': 6.0,
                    'prev_bottom_depth': 2.5
                },
                {
                    'stratum_code': '②₂黏土',
                    'top_depth': 6.0,
                    'bottom_depth': 10.5,
                    'prev_bottom_depth': 6.0
                },
                {
                    'stratum_code': '③粉土',
                    'top_depth': 10.5,
                    'bottom_depth': 15.0,
                    'prev_bottom_depth': 10.5
                }
            ],
            # 单独的原位测试数据列表
            'insitu_tests': [
                {
                    'test_id': 'ZK12-SPT-03',
                    'test_depth': 3.5,
                    'borehole_depth': 15.0,
                    'n_value': 25,
                    'stratum_code': '②₁粉质黏土'
                },
                {
                    'test_id': 'ZK12-SPT-04',
                    'test_depth': 5.0,
                    'borehole_depth': 15.0,
                    'n_value': 30,
                    'stratum_code': '②₁粉质黏土'
                }
            ],
            # 单独的土工试验数据列表
            'soil_tests': [
                {
                    'sample_id': 'ZK08-6.5-01',
                    'water_content': 25.5,
                    'saturation': 95.0,
                    'liquid_limit': 35.2,
                    'plastic_limit': 18.7
                },
                {
                    'sample_id': 'ZK08-8.0-02',
                    'water_content': 28.0,
                    'saturation': 98.0,
                    'liquid_limit': 38.0,
                    'plastic_limit': 20.0
                }
            ],
            # 水质简分析数据列表
            'water_quality_tests': [
                {
                    'ph_value': 7.2,
                    'ca_ion': 45.6,
                    'mg_ion': 12.3,
                    'na_ion': 28.9,
                    'k_ion': 3.4,
                    'cl_ion': 52.1,
                    'so4_ion': 18.7,
                    'hco3_ion': 120.5,
                    'co3_ion': 0.0
                },
                {
                    'ph_value': 7.5,
                    'ca_ion': 50.2,
                    'mg_ion': 15.8,
                    'na_ion': 32.5,
                    'k_ion': 4.1,
                    'cl_ion': 60.3,
                    'so4_ion': 22.4,
                    'hco3_ion': 130.2,
                    'co3_ion': 0.0
                }
            ]
        }
    
    def update_progress(self, value: int):
        """更新进度条"""
        self.progress_bar.setValue(value)
    
    def display_results(self, results: List[ValidationResult]):
        """显示校验结果"""
        self.results = results
        
        # 更新统计信息
        total = len(results)
        pass_count = len([r for r in results if r.status == 'pass'])
        warning_count = len([r for r in results if r.status == 'warning'])
        error_count = len([r for r in results if r.status == 'error'])
        updated_count = len([r for r in results if r.status == 'updated'])
        
        self.total_label.setText(f"总计: {total}")
        self.pass_label.setText(f"通过: {pass_count}")
        self.warning_label.setText(f"警告: {warning_count}")
        self.error_label.setText(f"错误: {error_count}")
        self.updated_label.setText(f"更新: {updated_count}")
        
        # 更新结果表格
        self.results_table.setRowCount(total)
        for i, result in enumerate(results):
            # 设置钻孔ID和数据项ID列
            self.results_table.setItem(i, 0, QTableWidgetItem(result.borehole_id or ''))
            self.results_table.setItem(i, 1, QTableWidgetItem(str(result.data_item_id) if result.data_item_id is not None else ''))
            
            # 设置原有列，位置后移2列
            self.results_table.setItem(i, 2, QTableWidgetItem(result.data_type))
            self.results_table.setItem(i, 3, QTableWidgetItem(result.field))
            self.results_table.setItem(i, 4, QTableWidgetItem(str(result.value)))
            self.results_table.setItem(i, 5, QTableWidgetItem(result.rule))
            self.results_table.setItem(i, 6, QTableWidgetItem(result.status))
            self.results_table.setItem(i, 7, QTableWidgetItem(result.message))
            
            # 设置行颜色
            if result.status == 'error' or result.severity == 'error':
                color = QColor(255, 200, 200)  # 红色背景
            elif result.status == 'warning' or result.severity == 'warning':
                color = QColor(255, 255, 200)  # 黄色背景
            elif result.status == 'updated':
                color = QColor(200, 220, 255)  # 蓝色背景
            else:
                color = QColor(200, 255, 200)  # 绿色背景
            
            for col in range(8):
                self.results_table.item(i, col).setBackground(color)
        
        # 调整列宽
        self.results_table.resizeColumnsToContents()
    
    def on_validation_completed(self):
        """校验完成处理"""
        self.progress_bar.setVisible(False)
        self.validate_btn.setEnabled(True)
        
        # 显示完成消息
        error_count = len([r for r in self.results if r.severity == 'error'])
        warning_count = len([r for r in self.results if r.severity == 'warning'])
        
        if error_count == 0 and warning_count == 0:
            QMessageBox.information(self, "完成", "数据校验完成，未发现错误和警告")
        else:
            QMessageBox.information(self, "完成", 
                                  f"数据校验完成，发现{error_count}个错误，{warning_count}个警告")


if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    window = DataValidationModule()
    window.show()
    sys.exit(app.exec_())