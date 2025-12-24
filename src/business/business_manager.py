#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
业务逻辑管理器模块
实现核心业务操作和数据处理功能
"""

import logging
import time
from typing import List, Dict, Any, Optional
from datetime import datetime

from ..database.db_manager import DatabaseManager
from ..models.models import (
    Project, DrillingPoint, Stratum, FieldTest, Sample, 
    LabTest, ProfileLine, CoreRecovery, DataTransformer
)
from ..utils.error_handler import ValidationError, handle_db_error, global_error_handler, DatabaseError
from .exceptions import AppError, DatabaseConnectionError, DataValidationError, ProjectError

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('business_manager')


class ProjectManager:
    """
    项目管理器
    负责项目相关的业务操作
    """
    
    def __init__(self, db_manager: DatabaseManager):
        """
        初始化项目管理器
        
        Args:
            db_manager: 数据库管理器实例
        """
        self.db_manager = db_manager
    
    def create_project(self, project: Project) -> bool:
        """
        创建新项目
        
        Args:
            project: 项目对象
            
        Returns:
            bool: 创建是否成功
        """
        try:
            # 验证project对象
            if not project:
                logger.error("创建项目失败: 项目对象为空")
                return False
            
            # 数据校验
            if not project.project_code:
                logger.warning("项目代码不能为空")
                raise ValidationError("项目代码不能为空", field="project_code")
            
            if not project.project_name:
                logger.warning("项目名称不能为空")
                raise ValidationError("项目名称不能为空", field="project_name")
            
            # 确保db_manager有效
            if not self.db_manager:
                logger.error("创建项目失败: 数据库管理器未初始化")
                return False
            
            # 确保db_manager有create_project方法
            if not hasattr(self.db_manager, 'create_project'):
                logger.error("创建项目失败: 数据库管理器缺少create_project方法")
                return False
            
            # 检查并确保数据库连接有效，如果无效则尝试重新连接
            if hasattr(self.db_manager, 'is_connected') and not self.db_manager.is_connected():
                logger.warning("数据库连接无效，尝试重新连接...")
                if hasattr(self.db_manager, 'connect'):
                    if not self.db_manager.connect():
                        logger.error("重新连接数据库失败")
                        return False
                else:
                    logger.error("数据库管理器缺少connect方法，无法重新连接")
                    return False
            
            # 准备与db_manager.create_project方法匹配的参数结构，包含所有必需字段
            project_data = {
                'name': project.project_name,
                'code': project.project_code,
                'location': getattr(project, 'location', ''),
                'description': getattr(project, 'description', ''),
                'survey_unit': getattr(project, 'survey_unit', ''),
                'responsible_person': getattr(project, 'manager', ''),
                'client': getattr(project, 'client', ''),
                'created_by': getattr(project, 'created_by', 'system'),
                # 添加额外的必需字段
                'survey_stage': getattr(project, 'survey_stage', ''),
                'construction_unit': getattr(project, 'construction_unit', ''),
                'coordinate_system': getattr(project, 'coordinate_system', ''),
                'elevation_system': getattr(project, 'elevation_system', ''),
                # 添加日期字段
                'start_date': getattr(project, 'start_date', None),
                'end_date': getattr(project, 'end_date', None)
            }
            
            # 记录详细的项目创建信息
            logger.info(f"准备创建项目 - 代码: {project.project_code}, 名称: {project.project_name}")
            logger.debug(f"项目数据: {project_data}")
            
            # 调用数据库管理器创建项目
            try:
                project_id = self.db_manager.create_project(project_data)
            except Exception as db_error:
                logger.error(f"调用数据库创建项目失败: {str(db_error)}")
                # 检查是否是数据库连接错误，如果是则尝试重新连接并再次创建
                if "连接" in str(db_error) or "connection" in str(db_error).lower():
                    logger.warning("检测到连接错误，尝试重新连接后再次创建...")
                    if hasattr(self.db_manager, 'connect'):
                        if self.db_manager.connect():
                            # 重新连接成功后再次尝试创建项目
                            project_id = self.db_manager.create_project(project_data)
                        else:
                            logger.error("重新连接数据库失败")
                            return False
                    else:
                        return False
                # 检查是否是项目代码重复的错误
                if "UNIQUE constraint failed" in str(db_error) or "duplicate" in str(db_error).lower():
                    raise ValidationError(f"项目代码 '{project.project_code}' 已存在，请使用不同的代码")
                return False
            
            if project_id:
                project.id = project_id
                project.project_id = project_id  # 同时设置project_id属性，保持一致性
                logger.info(f"项目创建成功: {project.project_name} (ID: {project_id})")
                return True
            else:
                logger.error("项目创建失败，未返回项目ID")
                return False
        except ValidationError as e:
            logger.error(f"项目数据校验失败: {str(e)}")
            raise  # 重新抛出ValidationError以便上层能够获取具体的验证错误信息
        except Exception as e:
            logger.error(f"创建项目失败: {str(e)}")
            import traceback
            logger.error(f"异常堆栈: {traceback.format_exc()}")
            return False
    
    def get_project_by_id(self, project_id: int) -> Optional[Project]:
        """
        根据ID获取项目
        
        Args:
            project_id: 项目ID
            
        Returns:
            Project: 项目对象
        """
        try:
            # 数据校验
            if not project_id or project_id <= 0:
                raise ValidationError("无效的项目ID", field="project_id")
            
            # 使用数据库管理器的get_project_by_id方法
            project_data = self.db_manager.get_project_by_id(project_id)
            
            if project_data:
                project = Project()
                # 将数据库字段映射到Project对象字段
                mapped_data = {
                    'project_id': project_data.get('project_id'),
                    'project_code': project_data.get('code', ''),
                    'project_name': project_data.get('name'),
                    'client': project_data.get('client'),
                    'description': project_data.get('description'),
                    'location': project_data.get('location'),
                    'survey_unit': project_data.get('survey_unit'),
                    'start_date': project_data.get('start_date'),
                    'end_date': project_data.get('end_date'),
                    'status': project_data.get('status'),
                    'created_at': project_data.get('created_at'),
                    'manager': project_data.get('created_by'),
                    'survey_stage': project_data.get('survey_stage', ''),
                    'construction_unit': project_data.get('construction_unit', ''),
                    'coordinate_system': project_data.get('coordinate_system', ''),
                    'elevation_system': project_data.get('elevation_system', '')
                }
                project.from_dict(mapped_data)
                
                # 更新项目统计信息
                self._update_project_statistics(project)
                
                return project
            return None
        except ValidationError as e:
            logger.error(f"项目数据校验失败: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"获取项目失败: {str(e)}")
            return None
    
    def get_all_projects(self) -> List[Project]:
        """
        获取所有项目
        
        Returns:
            List[Project]: 项目列表
        """
        try:
            # 使用数据库管理器查询project表
            # 使用正确的表名
            results = self.db_manager.execute_query("SELECT * FROM projects ORDER BY created_at DESC")
            
            projects = []
            if results:
                for data in results:
                    project = Project()
                    # 将数据库字段映射到Project对象字段
                    mapped_data = {
                        'project_id': data.get('project_id'),  # 数据库中实际是project_id字段
                        'project_name': data.get('name'),
                        'project_code': data.get('code'),  # 映射项目代码
                        'client': data.get('client'),  # 映射客户字段
                        'description': data.get('description'),
                        'location': data.get('location'),
                        'created_at': data.get('created_at'),
                        'manager': data.get('created_by'),
                        'survey_unit': data.get('survey_unit'),
                        'start_date': data.get('start_date'),
                        'end_date': data.get('end_date'),
                        'status': data.get('status', '进行中')
                    }
                    project.from_dict(mapped_data)
                    
                    # 更新项目统计信息
                    self._update_project_statistics(project)
                    
                    projects.append(project)
            
            return projects
        except Exception as e:
            logger.error(f"获取所有项目失败: {str(e)}")
            return []
    
    def update_project(self, project: Project) -> bool:
        """
        更新项目信息
        
        Args:
            project: 项目对象
            
        Returns:
            bool: 更新是否成功
        """
        try:
            # 数据校验
            if not project.id:
                raise ValidationError("项目ID不能为空", field="project_id")
            if not project.project_code:
                raise ValidationError("项目代码不能为空", field="project_code")
            if not project.project_name:
                raise ValidationError("项目名称不能为空", field="project_name")
            if not project.manager:
                raise ValidationError("项目经理不能为空", field="manager")
            
            project.updated_at = datetime.now()
            project_data = project.to_dict()
            
            # 准备更新数据（适应实际表结构）
            update_data = {
                'code': project_data.get('project_code', ''),
                'name': project_data.get('project_name', ''),
                'client': project_data.get('client', ''),
                'description': project_data.get('description', ''),
                'location': project_data.get('location', ''),
                'survey_unit': project_data.get('survey_unit', ''),
                'start_date': project_data.get('start_date'),
                'end_date': project_data.get('end_date'),
                'status': project_data.get('status', '进行中'),
                'created_by': project_data.get('manager', '')
            }
            
            # 使用数据库管理器的update_project方法
            return self.db_manager.update_project(project.project_id, update_data)
        except ValidationError as e:
            logger.error(f"项目数据校验失败: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"更新项目失败: {str(e)}")
            return False
    
    def delete_project(self, project_id: int) -> bool:
        """
        删除项目
        
        Args:
            project_id: 项目ID
            
        Returns:
            bool: 删除是否成功
        """
        try:
            # 数据校验
            if not project_id or project_id <= 0:
                raise ValidationError("无效的项目ID", field="project_id")
            
            # 开始事务
            self.db_manager.begin_transaction()
            
            # 删除项目相关的地层数据
            self.db_manager.execute_update(
                "DELETE FROM strata WHERE drilling_id IN "
                "(SELECT id FROM drilling_points WHERE project_id = ?)", (project_id,)
            )
            
            # 删除项目相关的钻孔数据
            self.db_manager.execute_update(
                "DELETE FROM drilling_points WHERE project_id = ?", (project_id,)
            )
            
            # 删除项目
            success = self.db_manager.delete_project(project_id)
            
            if success:
                self.db_manager.commit_transaction()
            else:
                self.db_manager.rollback_transaction()
            
            return success
        except ValidationError as e:
            logger.error(f"项目数据校验失败: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"删除项目失败: {str(e)}")
            if self.db_manager.conn:
                self.db_manager.rollback_transaction()
            return False
    
    def _update_project_statistics(self, project: Project):
        """
        更新项目统计信息
        
        Args:
            project: 项目对象
        """
        try:
            # 获取钻孔总数
            drill_count = self.db_manager.execute_query(
                "SELECT COUNT(*) as count FROM drilling_points WHERE project_id = ?",
                (project.project_id,)
            )
            if drill_count:
                project.total_drills = drill_count[0].get('count', 0)
            
            # 获取已完成钻孔数（使用end_date判断是否完成）
            completed_drills = self.db_manager.execute_query(
                "SELECT COUNT(*) as count FROM drilling_points WHERE project_id = ? AND end_date IS NOT NULL",
                (project.project_id,)
            )
            if completed_drills:
                project.completed_drills = completed_drills[0].get('count', 0)
            
            # 计算总钻探深度（从drilling_strata表获取每个钻孔的最大bottom_depth）
            total_depth = self.db_manager.execute_query(
                """
                SELECT SUM(max_depth) as total FROM (
                    SELECT MAX(bottom_depth) as max_depth FROM drilling_strata 
                    INNER JOIN drilling_points ON drilling_strata.drilling_point_id = drilling_points.id 
                    WHERE drilling_points.project_id = ? 
                    GROUP BY drilling_points.id
                ) AS subquery
                """,
                (project.project_id,)
            )
            if total_depth and total_depth[0].get('total'):
                project.total_depth = round(total_depth[0].get('total', 0), 2)
            
            # 获取最大钻孔深度（从drilling_strata表获取所有钻孔的最大bottom_depth）
            max_depth = self.db_manager.execute_query(
                """
                SELECT MAX(bottom_depth) as max FROM drilling_strata 
                INNER JOIN drilling_points ON drilling_strata.drilling_point_id = drilling_points.id 
                WHERE drilling_points.project_id = ?
                """,
                (project.project_id,)
            )
            if max_depth and max_depth[0].get('max'):
                project.max_depth = round(max_depth[0].get('max', 0), 2)
            
        except Exception as e:
            logger.error(f"更新项目统计信息失败: {str(e)}")


class DrillingManager:
    """
    钻孔管理器
    负责钻孔数据的业务操作
    """
    
    def __init__(self, db_manager: DatabaseManager):
        """
        初始化钻孔管理器
        
        Args:
            db_manager: 数据库管理器实例
        """
        self.db_manager = db_manager
        self.stratum_manager = StratumManager(db_manager)
    
    def add_drilling_point(self, drilling: DrillingPoint) -> bool:
        """
        添加钻孔点
        
        Args:
            drilling: 钻孔点对象
            
        Returns:
            bool: 添加是否成功
        """
        try:
            # 数据校验
            if not drilling.project_id or drilling.project_id <= 0:
                raise ValidationError("无效的项目ID", field="project_id")
            if not drilling.drill_code:
                raise ValidationError("钻孔编号不能为空", field="drill_code")
            if drilling.depth <= 0:
                raise ValidationError("钻孔深度必须为正数", field="depth")
            if not drilling.responsible_person:
                raise ValidationError("责任人不能为空", field="responsible_person")
            
            # 检查钻孔编号在项目内的唯一性
            existing_drills = self.get_drillings_by_project(drilling.project_id)
            for drill in existing_drills:
                if drill.drill_code == drilling.drill_code:
                    raise ValidationError("钻孔编号在项目内必须唯一", field="drill_code")
            
            # 校验地层信息
            for layer in drilling.layers:
                if not layer.layer_code:
                    raise ValidationError("地层代号不能为空", field="layer_code")
                if layer.top_depth < 0:
                    raise ValidationError("地层顶深度不能为负数", field="top_depth")
                if layer.bottom_depth <= layer.top_depth:
                    raise ValidationError("地层底深度必须大于顶深度", field="bottom_depth")
                if layer.bottom_depth > drilling.depth:
                    raise ValidationError("地层底深度不能超过钻孔深度", field="bottom_depth")
            
            drilling.created_at = datetime.now()
            drilling.updated_at = datetime.now()
            
            # 构建插入数据
            drill_data = drilling.to_dict()
            # 添加详细日志记录，帮助诊断问题
            logger.info(f"准备插入钻孔数据: drill_data={drill_data}")
            
            # 插入数据库，使用数据库中实际存在的字段名
            affected_rows = self.db_manager.execute_update(
                """
                INSERT INTO drilling_points 
                (project_id, point_code, point_type, x_coordinate, y_coordinate, elevation, 
                final_depth, diameter, drilling_method, start_date, end_date, 
                responsible_person, soil_type, description, status, created_at, updated_at,
                initial_water_level, initial_water_date, stable_water_level, stable_water_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (drill_data.get('project_id'),
                 drill_data.get('drill_code', ''),
                 drill_data.get('point_type', '钻孔'),  # 钻孔类型，必填字段
                 drill_data.get('x_coordinate', 0.0),
                 drill_data.get('y_coordinate', 0.0),
                 drill_data.get('elevation', 0.0),
                 drill_data.get('final_depth', drill_data.get('depth', 0.0)),  # 优先使用final_depth字段，如果没有则使用depth
                 drill_data.get('diameter', 0.0),
                 drill_data.get('drilling_method', ''),
                 drill_data.get('start_date', ''),
                 drill_data.get('end_date', ''),
                 drill_data.get('responsible_person', ''),
                 drill_data.get('soil_type', ''),
                 drill_data.get('description', ''),
                 drill_data.get('status', '待钻探'),
                 drill_data.get('created_at'),
                 drill_data.get('updated_at'),
                 drill_data.get('initial_water_level', 0.0),
                drill_data.get('initial_water_date', datetime.now().strftime('%Y-%m-%d %H:%M:%S')),
                drill_data.get('stable_water_level', 0.0),
                drill_data.get('stable_water_date', datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
            )
            
            # 如果成功插入，获取插入的ID
            if affected_rows > 0:
                # 使用SQL查询获取最后插入的ID
                last_id = self.db_manager.execute_query("SELECT LAST_INSERT_ROWID()")[0][0]
                drilling.id = last_id
                
                # 保存关联的地层信息
                for layer in drilling.layers:
                    layer.drilling_id = last_id
                    self.stratum_manager.add_stratum(layer)
                
                logger.info(f"钻孔添加成功，ID: {last_id}")
                return True
            else:
                logger.error("钻孔添加失败: 数据库插入操作未影响任何行")
                return False
        except ValidationError as e:
            logger.error(f"钻孔数据校验失败: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"添加钻孔点失败: {str(e)}")
            return False
    
    def get_drilling_by_id(self, drilling_id: int) -> Optional[DrillingPoint]:
        """
        根据ID获取钻孔点
        
        Args:
            drilling_id: 钻孔点ID
            
        Returns:
            DrillingPoint: 钻孔点对象
        """
        try:
            # 数据校验
            if not drilling_id or drilling_id <= 0:
                raise ValidationError("无效的钻孔ID", field="drilling_id")
            
            logger.info(f"尝试获取ID为{drilling_id}的钻孔")
            
            # 获取钻孔基本信息
            results = self.db_manager.execute_query(
                "SELECT * FROM drilling_points WHERE id = ?", (drilling_id,)
            )
            
            logger.info(f"数据库查询结果: {results}")
            
            if results and len(results) > 0:
                drilling = DrillingPoint()
                # 映射数据库字段到对象属性
                data = results[0]
                drilling.id = data.get('id')
                drilling.project_id = data.get('project_id')
                drilling.drill_code = data.get('point_code', '')  # 修复字段名错误：数据库字段名是point_code，对象属性名是drill_code
                drilling.drill_name = data.get('drill_name', '')  # drill_name字段在数据库中可能不存在，保持默认值
                drilling.point_type = data.get('point_type', '钻孔')  # 修复：添加point_type属性映射
                drilling.x_coordinate = data.get('x_coordinate', 0.0)
                drilling.y_coordinate = data.get('y_coordinate', 0.0)
                drilling.elevation = data.get('elevation', 0.0)
                drilling.depth = data.get('final_depth', 0.0)
                drilling.diameter = data.get('diameter', 0.0)
                drilling.drilling_method = data.get('drilling_method', '')
                drilling.soil_type = data.get('soil_type', '')
                drilling.sample_id = data.get('sample_id', '')
                drilling.water_level = data.get('water_level', 0.0)
                drilling.responsible_person = data.get('responsible_person', '')
                drilling.description = data.get('description', '')
                
                logger.info(f"成功创建钻孔对象: ID={drilling.id}, 编号={drilling.drill_code}")
                
                # 获取关联的地层信息
                try:
                    layers = self.stratum_manager.get_strata_by_drilling(drilling_id)
                    if layers:
                        for layer in layers:
                            drilling.add_layer(layer)
                except Exception as e:
                    logger.warning(f"获取钻孔{drilling_id}的地层信息失败: {str(e)}")
                
                return drilling
            return None
        except ValidationError as e:
            logger.error(f"钻孔数据校验失败: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"获取钻孔点失败: {str(e)}")
            return None
    
    def get_drilling_by_code(self, drill_code: str) -> Optional[DrillingPoint]:
        """
        根据钻孔编号获取钻孔点
        
        Args:
            drill_code: 钻孔编号
            
        Returns:
            DrillingPoint: 钻孔点对象
        """
        try:
            # 数据校验
            if not drill_code:
                raise ValidationError("钻孔编号不能为空", field="drill_code")
            
            results = self.db_manager.execute_query(
                "SELECT * FROM drilling_points WHERE point_code = ?", (drill_code,)
            )
            
            if results and len(results) > 0:
                return self.get_drilling_by_id(results[0].get('id'))
            return None
        except ValidationError as e:
            logger.error(f"钻孔数据校验失败: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"根据编号获取钻孔点失败: {str(e)}")
            return None
    
    def get_drillings_by_project(self, project_id: int) -> List[DrillingPoint]:
        """
        获取项目的所有钻孔点
        
        Args:
            project_id: 项目ID
            
        Returns:
            List[DrillingPoint]: 钻孔点列表
        """
        try:
            logger.info(f"尝试获取项目{project_id}的所有钻孔点")
            
            results = self.db_manager.execute_query(
                "SELECT * FROM drilling_points WHERE project_id = ? ORDER BY point_code",
                (project_id,)
            )
            
            logger.info(f"数据库查询返回了{len(results)}个钻孔记录")
            
            drillings = []
            if results:
                for i, data in enumerate(results):
                    drilling_id = data.get('id')
                    point_code = data.get('point_code')
                    logger.info(f"记录{i+1}: ID={drilling_id}, 编号={point_code}")
                    
                    drilling = self.get_drilling_by_id(drilling_id)
                    if drilling:
                        drillings.append(drilling)
            
            logger.info(f"最终返回了{len(drillings)}个钻孔对象")
            return drillings
        except Exception as e:
            logger.error(f"获取项目钻孔点失败: {str(e)}")
            return []
    
    def get_all_drillings(self) -> List[DrillingPoint]:
        """
        获取所有钻孔点
        
        Returns:
            List[DrillingPoint]: 钻孔点列表
        """
        try:
            results = self.db_manager.execute_query(
                "SELECT * FROM drilling_points ORDER BY point_code"
            )
            
            drillings = []
            if results:
                for data in results:
                    drilling = self.get_drilling_by_id(data.get('id'))
                    if drilling:
                        drillings.append(drilling)
            
            return drillings
        except Exception as e:
            logger.error(f"获取所有钻孔点失败: {str(e)}")
            return []
    
    def get_all_drills(self) -> List[DrillingPoint]:
        """
        获取所有钻孔点（别名方法，用于兼容旧代码）
        
        Returns:
            List[DrillingPoint]: 钻孔点列表
        """
        return self.get_all_drillings()
    
    def update_drilling_point(self, drilling: DrillingPoint) -> bool:
        """
        更新钻孔点
        
        Args:
            drilling: 钻孔点对象
            
        Returns:
            bool: 更新是否成功
        """
        try:
            # 数据校验
            if not drilling.id or drilling.id <= 0:
                raise ValidationError("无效的钻孔ID", field="id")
            if not drilling.project_id or drilling.project_id <= 0:
                raise ValidationError("无效的项目ID", field="project_id")
            if not drilling.drill_code:
                raise ValidationError("钻孔编号不能为空", field="drill_code")
            if drilling.depth <= 0:
                raise ValidationError("钻孔深度必须为正数", field="depth")
            if not drilling.responsible_person:
                raise ValidationError("责任人不能为空", field="responsible_person")
            
            # 校验地层信息
            for layer in drilling.layers:
                if not layer.layer_code:
                    raise ValidationError("地层代号不能为空", field="layer_code")
                if layer.top_depth < 0:
                    raise ValidationError("地层顶深度不能为负数", field="top_depth")
                if layer.bottom_depth <= layer.top_depth:
                    raise ValidationError("地层底深度必须大于顶深度", field="bottom_depth")
                if layer.bottom_depth > drilling.depth:
                    raise ValidationError("地层底深度不能超过钻孔深度", field="bottom_depth")
            
            drilling.updated_at = datetime.now()
            drill_data = drilling.to_dict()
            
            # 更新基本信息
            success = self.db_manager.execute_update(
                """
                UPDATE drilling_points SET 
                point_code = ?, final_depth = ?, 
                responsible_person = ?, updated_at = ? 
                WHERE id = ?
                """,
                (drill_data.get('drill_code', ''),
                 drill_data.get('depth', 0.0),
                 drill_data.get('responsible_person', ''),
                 drill_data.get('updated_at'),
                 drilling.id)
            )
            
            # 更新地层信息（简单实现：删除旧的，添加新的）
            if success and drilling.id:
                self.stratum_manager.delete_strata_by_drilling(drilling.id)
                for layer in drilling.layers:
                    layer.drilling_id = drilling.id
                    self.stratum_manager.add_stratum(layer)
            
            return success
        except ValidationError as e:
            logger.error(f"钻孔数据校验失败: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"更新钻孔点失败: {str(e)}")
            return False
    
    def delete_drilling_point(self, drilling_id: int) -> bool:
        """
        删除钻孔点
        
        Args:
            drilling_id: 钻孔点ID
            
        Returns:
            bool: 删除是否成功
        """
        try:
            # 数据校验
            if not drilling_id or drilling_id <= 0:
                raise ValidationError("无效的钻孔ID", field="drilling_id")
            
            # 开始事务
            self.db_manager.begin_transaction()
            
            # 删除关联的地层信息
            self.stratum_manager.delete_strata_by_drilling(drilling_id)
            
            # 删除关联的岩芯采取率数据
            self.delete_core_recoveries_by_drilling(drilling_id)
            
            # 删除钻孔点
            success = self.db_manager.execute_update(
                "DELETE FROM drilling_points WHERE id = ?", (drilling_id,)
            )
            
            if success:
                self.db_manager.commit_transaction()
            else:
                self.db_manager.rollback_transaction()
            
            return success
        except ValidationError as e:
            logger.error(f"钻孔数据校验失败: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"删除钻孔点失败: {str(e)}")
            if self.db_manager.conn:
                self.db_manager.rollback_transaction()
            return False
    
    def add_core_recovery(self, core: CoreRecovery) -> bool:
        """
        添加岩芯采取率记录
        
        Args:
            core: 岩芯采取率对象
            
        Returns:
            bool: 添加是否成功
        """
        try:
            # 数据校验
            if not core.drilling_id or core.drilling_id <= 0:
                raise ValidationError("无效的钻孔ID", field="drilling_id")
            if core.top_depth < 0:
                raise ValidationError("顶深度不能为负数", field="top_depth")
            if core.bottom_depth <= core.top_depth:
                raise ValidationError("底深度必须大于顶深度", field="bottom_depth")
            if core.core_recovery_rate < 0 or core.core_recovery_rate > 100:
                raise ValidationError("岩芯采取率必须在0-100之间", field="core_recovery_rate")
            if core.rock_quality_designation is not None and (core.rock_quality_designation < 0 or core.rock_quality_designation > 100):
                raise ValidationError("岩石质量指标必须在0-100之间", field="rock_quality_designation")
            
            core.created_at = datetime.now()
            core.updated_at = datetime.now()
            core_data = core.to_dict()
            
            # 插入数据
            success = self.db_manager.execute_update(
                """
                INSERT INTO core_recovery 
                (drilling_point_id, stratum_code, top_depth, bottom_depth, core_recovery_rate, 
                rock_quality_designation, description, created_at, updated_at) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (core_data.get('drilling_id'),
                 core_data.get('stratum_code', ''),
                 core_data.get('top_depth', 0.0),
                 core_data.get('bottom_depth', 0.0),
                 core_data.get('core_recovery_rate', 0.0),
                 core_data.get('rock_quality_designation'),
                 core_data.get('description', ''),
                 core_data.get('created_at'),
                 core_data.get('updated_at'))
            )
            
            if success:
                core.id = self.db_manager.cursor.lastrowid
            
            return success
        except ValidationError as e:
            logger.error(f"岩芯采取率数据校验失败: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"添加岩芯采取率失败: {str(e)}")
            return False
    
    def get_core_recoveries_by_drilling(self, drilling_id: int) -> List[CoreRecovery]:
        """
        根据钻孔ID获取所有岩芯采取率记录
        
        Args:
            drilling_id: 钻孔ID
            
        Returns:
            List[CoreRecovery]: 岩芯采取率列表
        """
        try:
            if not drilling_id or drilling_id <= 0:
                raise ValidationError("无效的钻孔ID", field="drilling_id")
            
            results = self.db_manager.execute_query(
                "SELECT * FROM core_recovery WHERE drilling_point_id = ? ORDER BY top_depth",
                (drilling_id,)
            )
            
            core_recoveries = []
            if results:
                for data in results:
                    core = CoreRecovery()
                    core.from_dict(data)
                    core_recoveries.append(core)
            
            return core_recoveries
        except ValidationError as e:
            logger.error(f"数据校验失败: {str(e)}")
            return []
        except Exception as e:
            logger.error(f"获取岩芯采取率数据失败: {str(e)}")
            return []
    
    def get_core_recovery_by_id(self, core_id: int) -> Optional[CoreRecovery]:
        """
        根据ID获取岩芯采取率记录
        
        Args:
            core_id: 岩芯采取率ID
            
        Returns:
            Optional[CoreRecovery]: 岩芯采取率对象
        """
        try:
            if not core_id or core_id <= 0:
                raise ValidationError("无效的岩芯采取率ID", field="core_id")
            
            results = self.db_manager.execute_query(
                "SELECT * FROM core_recovery WHERE id = ?", (core_id,)
            )
            
            if results and len(results) > 0:
                core = CoreRecovery()
                core.from_dict(results[0])
                return core
            return None
        except ValidationError as e:
            logger.error(f"数据校验失败: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"获取岩芯采取率记录失败: {str(e)}")
            return None
    
    def update_core_recovery(self, core: CoreRecovery) -> bool:
        """
        更新岩芯采取率记录
        
        Args:
            core: 岩芯采取率对象
            
        Returns:
            bool: 更新是否成功
        """
        try:
            if not core.id or core.id <= 0:
                raise ValidationError("无效的岩芯采取率ID", field="id")
            if not core.drilling_id or core.drilling_id <= 0:
                raise ValidationError("无效的钻孔ID", field="drilling_id")
            if core.top_depth < 0:
                raise ValidationError("顶深度不能为负数", field="top_depth")
            if core.bottom_depth <= core.top_depth:
                raise ValidationError("底深度必须大于顶深度", field="bottom_depth")
            if core.core_recovery_rate < 0 or core.core_recovery_rate > 100:
                raise ValidationError("岩芯采取率必须在0-100之间", field="core_recovery_rate")
            if core.rock_quality_designation is not None and (core.rock_quality_designation < 0 or core.rock_quality_designation > 100):
                raise ValidationError("岩石质量指标必须在0-100之间", field="rock_quality_designation")
            
            core.updated_at = datetime.now()
            core_data = core.to_dict()
            
            success = self.db_manager.execute_update(
                """
                UPDATE core_recovery SET 
                stratum_code = ?, top_depth = ?, bottom_depth = ?, 
                core_recovery_rate = ?, rock_quality_designation = ?, 
                description = ?, updated_at = ? 
                WHERE id = ?
                """,
                (core_data.get('stratum_code', ''),
                 core_data.get('top_depth', 0.0),
                 core_data.get('bottom_depth', 0.0),
                 core_data.get('core_recovery_rate', 0.0),
                 core_data.get('rock_quality_designation'),
                 core_data.get('description', ''),
                 core_data.get('updated_at'),
                 core.id)
            )
            
            return success
        except ValidationError as e:
            logger.error(f"岩芯采取率数据校验失败: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"更新岩芯采取率失败: {str(e)}")
            return False
    
    def delete_core_recovery(self, core_id: int) -> bool:
        """
        删除岩芯采取率记录
        
        Args:
            core_id: 岩芯采取率ID
            
        Returns:
            bool: 删除是否成功
        """
        try:
            if not core_id or core_id <= 0:
                raise ValidationError("无效的岩芯采取率ID", field="core_id")
            
            success = self.db_manager.execute_update(
                "DELETE FROM core_recovery WHERE id = ?", (core_id,)
            )
            
            return success
        except ValidationError as e:
            logger.error(f"数据校验失败: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"删除岩芯采取率失败: {str(e)}")
            return False
    
    def delete_core_recoveries_by_drilling(self, drilling_id: int) -> bool:
        """
        删除钻孔的所有岩芯采取率记录
        
        Args:
            drilling_id: 钻孔ID
            
        Returns:
            bool: 删除是否成功
        """
        try:
            if not drilling_id or drilling_id <= 0:
                raise ValidationError("无效的钻孔ID", field="drilling_id")
            
            success = self.db_manager.execute_update(
                "DELETE FROM core_recovery WHERE drilling_point_id = ?", (drilling_id,)
            )
            
            return success
        except ValidationError as e:
            logger.error(f"数据校验失败: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"删除钻孔岩芯采取率记录失败: {str(e)}")
            return False
    
    def create_drilling_from_dict(self, drill_data: dict) -> bool:
        """
        从字典创建钻孔记录
        
        Args:
            drill_data: 包含钻孔信息的字典
            
        Returns:
            bool: 创建是否成功
        """
        try:
            from ..models.models import DrillingPoint, Stratum
            
            # 创建钻孔对象
            drilling = DrillingPoint()
            drilling.project_id = drill_data.get('project_id')
            drilling.drill_code = drill_data.get('drill_code', '')
            drilling.drill_name = drill_data.get('drill_name', '')
            drilling.x_coordinate = float(drill_data.get('x_coordinate', 0.0))
            drilling.y_coordinate = float(drill_data.get('y_coordinate', 0.0))
            drilling.elevation = float(drill_data.get('elevation', 0.0))
            drilling.depth = float(drill_data.get('depth', 0.0))
            drilling.diameter = float(drill_data.get('diameter', 0.0))
            drilling.drilling_method = drill_data.get('drilling_method', '')
            drilling.soil_type = drill_data.get('soil_type', '')
            drilling.responsible_person = drill_data.get('responsible_person', '')
            drilling.description = drill_data.get('description', '')
            
            # 添加地层信息
            layers = drill_data.get('layers', [])
            for layer_data in layers:
                layer = Stratum()
                layer.layer_code = layer_data.get('layer_code', '')
                layer.layer_name = layer_data.get('layer_name', '')
                layer.top_depth = float(layer_data.get('top_depth', 0.0))
                layer.bottom_depth = float(layer_data.get('bottom_depth', 0.0))
                layer.soil_classification = layer_data.get('soil_classification', '')
                drilling.add_layer(layer)
            
            return self.add_drilling_point(drilling)
            
        except Exception as e:
            logger.error(f"从字典创建钻孔失败: {str(e)}")
            return False


class StratumManager:
    """
    地层管理器
    负责地层信息的业务操作
    """
    
    def __init__(self, db_manager: DatabaseManager):
        """
        初始化地层管理器
        
        Args:
            db_manager: 数据库管理器实例
        """
        self.db_manager = db_manager
    
    def add_stratum(self, stratum: Stratum) -> bool:
        """
        添加地层信息
        
        Args:
            stratum: 地层对象
            
        Returns:
            bool: 添加是否成功
        """
        try:
            # 数据校验
            if not stratum.drilling_id or stratum.drilling_id <= 0:
                raise ValidationError("无效的钻孔ID", field="drilling_id")
            if not stratum.layer_code:
                raise ValidationError("地层代号不能为空", field="layer_code")
            if not stratum.layer_name:
                raise ValidationError("地层名称不能为空", field="layer_name")
            if stratum.top_depth < 0:
                raise ValidationError("地层顶深度不能为负数", field="top_depth")
            if stratum.bottom_depth <= stratum.top_depth:
                raise ValidationError("地层底深度必须大于顶深度", field="bottom_depth")
            if stratum.layer_no <= 0:
                raise ValidationError("层号必须为正数", field="layer_no")
            
            # 计算层厚
            stratum.calculate_thickness()
            stratum.created_at = datetime.now()
            stratum.updated_at = datetime.now()
            
            # 计算stratum_order：统计同一钻孔中同名地层的数量
            same_strata_count = self.db_manager.execute_query(
                """
                SELECT COUNT(*) as count FROM drilling_strata 
                WHERE drilling_point_id = ? AND stratum_name = ? AND layer_name = ?
                """,
                (stratum.drilling_id, stratum.layer_name, f"{stratum.layer_code}-{stratum.layer_name}")
            )
            stratum_order = same_strata_count[0]['count'] + 1
            
            # 插入数据 - 使用表实际存在的列
            success = self.db_manager.execute_update(
                """
                INSERT INTO drilling_strata 
                (drilling_point_id, stratum_name, layer_name, top_depth, bottom_depth, 
                thickness, description, stratum_order) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (stratum.drilling_id,
                 stratum.layer_name,  # 使用stratum_name列
                 f"{stratum.layer_code}-{stratum.layer_name}",  # 使用layer_name列
                 stratum.top_depth,
                 stratum.bottom_depth,
                 stratum.thickness,
                 f"{stratum.layer_name} {stratum.soil_classification}",  # description列
                 stratum_order  # 添加stratum_order字段
                )
            )
            
            # 获取插入ID
            if success:
                stratum.id = self.db_manager.cursor.lastrowid
            
            return success
        except ValidationError as e:
            logger.error(f"地层数据校验失败: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"添加地层信息失败: {str(e)}")
            return False
    
    def get_stratum_by_id(self, stratum_id: int) -> Optional[Stratum]:
        """
        根据ID获取地层信息
        
        Args:
            stratum_id: 地层ID
            
        Returns:
            Stratum: 地层对象
        """
        try:
            # 数据校验
            if not stratum_id or stratum_id <= 0:
                raise ValidationError("无效的地层ID", field="stratum_id")
            
            results = self.db_manager.execute_query(
                "SELECT * FROM drilling_strata WHERE id = ?", (stratum_id,)
            )
            
            if results and len(results) > 0:
                data = results[0]
                stratum = Stratum()
                # 映射数据库字段到模型属性
                stratum.id = data.get('id')
                stratum.drilling_id = data.get('drilling_point_id')
                stratum.layer_no = 0  # 使用默认值，因为layer_order字段不存在
                stratum.layer_code = data.get('stratum_code', '')
                stratum.top_depth = data.get('top_depth', 0.0)
                stratum.bottom_depth = data.get('bottom_depth', 0.0)
                stratum.thickness = data.get('thickness', 0.0)
                
                # 从description字段解析地层名称和土的分类
                description = data.get('description', '')
                if description:
                    parts = description.split(' ')
                    if len(parts) >= 2:
                        stratum.layer_name = parts[0]
                        stratum.soil_classification = parts[1]
                    else:
                        stratum.layer_name = description
                        stratum.soil_classification = ''
                
                return stratum
            return None
        except ValidationError as e:
            logger.error(f"地层数据校验失败: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"获取地层信息失败: {str(e)}")
            return None
    
    def get_strata_by_drilling(self, drilling_id: int) -> List[Stratum]:
        """
        获取钻孔的所有地层信息
        
        Args:
            drilling_id: 钻孔ID
            
        Returns:
            List[Stratum]: 地层列表
        """
        try:
            # 数据校验
            if not drilling_id or drilling_id <= 0:
                raise ValidationError("无效的钻孔ID", field="drilling_id")
            
            results = self.db_manager.execute_query(
                "SELECT * FROM drilling_strata WHERE drilling_point_id = ? ORDER BY top_depth",
                (drilling_id,)
            )
            
            strata = []
            if results:
                for data in results:
                    stratum = Stratum()
                    # 映射数据库字段到模型属性
                    stratum.id = data.get('id')
                    stratum.drilling_id = data.get('drilling_point_id')
                    stratum.layer_no = 0  # 使用默认值，因为layer_order字段不存在
                    stratum.layer_code = data.get('stratum_code', '')
                    stratum.top_depth = data.get('top_depth', 0.0)
                    stratum.bottom_depth = data.get('bottom_depth', 0.0)
                    stratum.thickness = data.get('thickness', 0.0)
                    
                    # 从description字段解析地层名称和土的分类
                    description = data.get('description', '')
                    if description:
                        parts = description.split(' ')
                        if len(parts) >= 2:
                            stratum.layer_name = parts[0]
                            stratum.soil_classification = parts[1]
                        else:
                            stratum.layer_name = description
                            stratum.soil_classification = ''
                    
                    strata.append(stratum)
            
            return strata
        except ValidationError as e:
            logger.error(f"地层数据校验失败: {str(e)}")
            return []
        except Exception as e:
            logger.error(f"获取钻孔地层信息失败: {str(e)}")
            return []
    
    def get_strata_by_drill(self, drilling_id: int) -> List[Stratum]:
        """
        获取钻孔的所有地层信息（别名方法，用于兼容旧代码）
        
        Args:
            drilling_id: 钻孔ID
            
        Returns:
            List[Stratum]: 地层列表
        """
        return self.get_strata_by_drilling(drilling_id)
    
    def update_stratum(self, stratum: Stratum) -> bool:
        """
        更新地层信息
        
        Args:
            stratum: 地层对象
            
        Returns:
            bool: 更新是否成功
        """
        try:
            # 数据校验
            if not stratum.id or stratum.id <= 0:
                raise ValidationError("无效的地层ID", field="id")
            if not stratum.drilling_id or stratum.drilling_id <= 0:
                raise ValidationError("无效的钻孔ID", field="drilling_id")
            if not stratum.layer_code:
                raise ValidationError("地层代号不能为空", field="layer_code")
            if not stratum.layer_name:
                raise ValidationError("地层名称不能为空", field="layer_name")
            if stratum.top_depth < 0:
                raise ValidationError("地层顶深度不能为负数", field="top_depth")
            if stratum.bottom_depth <= stratum.top_depth:
                raise ValidationError("地层底深度必须大于顶深度", field="bottom_depth")
            if stratum.layer_no <= 0:
                raise ValidationError("层号必须为正数", field="layer_no")
            
            stratum.calculate_thickness()
            stratum.updated_at = datetime.now()
            
            # 获取当前地层的stratum_name和layer_name
            current_stratum = self.db_manager.execute_query(
                "SELECT stratum_name, layer_name FROM drilling_strata WHERE id = ?",
                (stratum.id,)
            )
            
            new_layer_name = f"{stratum.layer_code}-{stratum.layer_name}"
            new_stratum_name = stratum.layer_name
            
            # 检查是否需要重新计算stratum_order
            need_recalculate_order = False
            if current_stratum:
                old_stratum_name = current_stratum[0]['stratum_name']
                old_layer_name = current_stratum[0]['layer_name']
                
                # 如果stratum_name或layer_name发生了变化，需要重新计算stratum_order
                if old_stratum_name != new_stratum_name or old_layer_name != new_layer_name:
                    need_recalculate_order = True
            
            if need_recalculate_order:
                # 重新计算stratum_order：统计同一钻孔中同名地层的数量
                same_strata_count = self.db_manager.execute_query(
                    """
                    SELECT COUNT(*) as count FROM drilling_strata 
                    WHERE drilling_point_id = ? AND stratum_name = ? AND layer_name = ? AND id != ?
                    """,
                    (stratum.drilling_id, new_stratum_name, new_layer_name, stratum.id)
                )
                new_stratum_order = same_strata_count[0]['count'] + 1
                
                # 更新数据，包括stratum_order
                return self.db_manager.execute_update(
                    """
                    UPDATE drilling_strata SET 
                    stratum_name = ?, layer_name = ?, top_depth = ?, bottom_depth = ?, 
                    thickness = ?, description = ?, updated_at = ?, stratum_order = ? 
                    WHERE id = ?
                    """,
                    (new_stratum_name,  # 更新stratum_name
                     new_layer_name,  # 更新layer_name
                     stratum.top_depth,
                     stratum.bottom_depth,
                     stratum.thickness,
                     f"{stratum.layer_name} {stratum.soil_classification}",  # description
                     stratum.updated_at,
                     new_stratum_order,  # 更新stratum_order
                     stratum.id)
                )
            else:
                # 只更新必要字段，不改变stratum_order
                return self.db_manager.execute_update(
                    """
                    UPDATE drilling_strata SET 
                    layer_name = ?, top_depth = ?, bottom_depth = ?, 
                    thickness = ?, description = ?, updated_at = ? 
                    WHERE id = ?
                    """,
                    (new_layer_name,  # 更新layer_name
                     stratum.top_depth,
                     stratum.bottom_depth,
                     stratum.thickness,
                     f"{stratum.layer_name} {stratum.soil_classification}",  # description
                     stratum.updated_at,
                     stratum.id)
                )
        except ValidationError as e:
            logger.error(f"地层数据校验失败: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"更新地层信息失败: {str(e)}")
            return False
    
    def delete_stratum(self, stratum_id: int) -> bool:
        """
        删除地层信息
        
        Args:
            stratum_id: 地层ID
            
        Returns:
            bool: 删除是否成功
        """
        try:
            # 数据校验
            if not stratum_id or stratum_id <= 0:
                raise ValidationError("无效的地层ID", field="stratum_id")
            
            return self.db_manager.execute_update(
                "DELETE FROM drilling_strata WHERE id = ?", (stratum_id,)
            )
        except ValidationError as e:
            logger.error(f"地层数据校验失败: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"删除地层信息失败: {str(e)}")
            return False
    
    def delete_strata_by_drilling(self, drilling_id: int) -> bool:
        """
        删除钻孔的所有地层信息
        
        Args:
            drilling_id: 钻孔ID
            
        Returns:
            bool: 删除是否成功
        """
        try:
            # 数据校验
            if not drilling_id or drilling_id <= 0:
                raise ValidationError("无效的钻孔ID", field="drilling_id")
            
            return self.db_manager.execute_update(
                "DELETE FROM drilling_strata WHERE drilling_point_id = ?", (drilling_id,)
            )
        except ValidationError as e:
            logger.error(f"地层数据校验失败: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"删除钻孔地层信息失败: {str(e)}")
            return False
    
    def get_all_standard_strata(self):
        """
        获取所有标准地层
        
        Returns:
            List[Stratum]: 标准地层列表
        """
        try:
            # 查询所有标准地层信息
            results = self.db_manager.execute_query(
                "SELECT DISTINCT stratum_code, stratum_name FROM standard_strata ORDER BY stratum_code"
            )
            
            strata = []
            if results:
                for data in results:
                    stratum = Stratum()
                    stratum.layer_code = data.get('stratum_code')
                    stratum.layer_name = data.get('stratum_name', '')
                    stratum.soil_classification = ''
                    
                    strata.append(stratum)
            
            return strata
        except Exception as e:
            logger.error(f"获取标准地层信息失败: {str(e)}")
            return []
    
    def create_stratum_from_dict(self, stratum_data: dict) -> bool:
        """
        从字典创建地层记录
        
        Args:
            stratum_data: 包含地层信息的字典
            
        Returns:
            bool: 创建是否成功
        """
        try:
            from ..models.models import Stratum
            
            # 创建地层对象
            stratum = Stratum()
            stratum.drilling_id = int(stratum_data.get('drilling_id', 0))
            stratum.layer_code = stratum_data.get('layer_code', '')
            stratum.layer_name = stratum_data.get('layer_name', '')
            stratum.top_depth = float(stratum_data.get('top_depth', 0.0))
            stratum.bottom_depth = float(stratum_data.get('bottom_depth', 0.0))
            stratum.soil_classification = stratum_data.get('soil_classification', '')
            
            # 计算层厚
            stratum.calculate_thickness()
            
            return self.add_stratum(stratum)
            
        except Exception as e:
            logger.error(f"从字典创建地层失败: {str(e)}")
            return False
    



class TestManager:
    """
    测试数据管理器
    负责现场测试、样品和室内试验数据的业务操作
    """
    
    def __init__(self, db_manager: DatabaseManager):
        """
        初始化测试数据管理器
        
        Args:
            db_manager: 数据库管理器实例
        """
        self.db_manager = db_manager
    
    def add_field_test(self, test: FieldTest) -> bool:
        """
        添加现场测试数据
        
        Args:
            test: 现场测试对象
            
        Returns:
            bool: 添加是否成功
        """
        try:
            test.created_at = datetime.now()
            test.updated_at = datetime.now()
            
            return self.db_manager.execute_update(
                """
                INSERT INTO field_tests 
                (drilling_point_id, test_type, depth, result, test_date, 
                operator, remark, created_at, updated_at) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (test.drilling_id,
                 test.test_type,
                 test.test_depth,
                 test.test_value,
                 test.test_date,
                 test.operator,
                 test.remarks,
                 test.created_at,
                 test.updated_at)
            )
        except Exception as e:
            logger.error(f"添加现场测试数据失败: {str(e)}")
            return False
    
    def get_tests_by_drilling(self, drilling_id: int) -> List[FieldTest]:
        """
        获取钻孔的所有测试数据
        
        Args:
            drilling_id: 钻孔ID
            
        Returns:
            List[FieldTest]: 测试数据列表
        """
        try:
            results = self.db_manager.execute_query(
                "SELECT * FROM field_tests WHERE drilling_id = ? ORDER BY test_depth",
                (drilling_id,)
            )
            
            tests = []
            if results:
                for data in results:
                    test = FieldTest()
                    test.from_dict(data)
                    tests.append(test)
            
            return tests
        except Exception as e:
            logger.error(f"获取钻孔测试数据失败: {str(e)}")
            return []
    
    def update_field_test(self, test: FieldTest) -> bool:
        """
        更新现场测试数据
        
        Args:
            test: 现场测试对象
            
        Returns:
            bool: 更新是否成功
        """
        try:
            test.updated_at = datetime.now()
            
            return self.db_manager.execute_update(
                """
                UPDATE field_tests 
                SET drilling_id = ?, test_type = ?, test_depth = ?, test_value = ?, 
                    operator = ?, equipment = ?, remarks = ?, updated_at = ?
                WHERE id = ?
                """,
                (test.drilling_id,
                 test.test_type,
                 test.test_depth,
                 test.test_value,
                 test.operator,
                 test.equipment,
                 test.remarks,
                 test.updated_at,
                 test.id)
            )
        except Exception as e:
            logger.error(f"更新现场测试数据失败: {str(e)}")
            return False
    
    def delete_field_test(self, test_id: int) -> bool:
        """
        删除现场测试数据
        
        Args:
            test_id: 测试数据ID
            
        Returns:
            bool: 删除是否成功
        """
        try:
            return self.db_manager.execute_update(
                "DELETE FROM field_tests WHERE id = ?",
                (test_id,)
            )
        except Exception as e:
            logger.error(f"删除现场测试数据失败: {str(e)}")
            return False
    
    def get_tests_by_drill_and_type(self, drilling_id: int, test_type: str) -> List[FieldTest]:
        """
        根据钻孔ID和测试类型获取测试数据
        
        Args:
            drilling_id: 钻孔ID
            test_type: 测试类型
            
        Returns:
            List[FieldTest]: 测试数据列表
        """
        try:
            results = self.db_manager.execute_query(
                "SELECT * FROM field_tests WHERE drilling_id = ? AND test_type = ? ORDER BY test_depth",
                (drilling_id, test_type)
            )
            
            tests = []
            if results:
                for data in results:
                    test = FieldTest()
                    test.from_dict(data)
                    tests.append(test)
            
            return tests
        except Exception as e:
            logger.error(f"获取钻孔{drilling_id}的{test_type}测试数据失败: {str(e)}")
            return []
    
    def get_all_field_tests(self, project_id=None) -> List[FieldTest]:
        """
        获取所有现场测试数据
        
        Args:
            project_id: 项目ID，用于过滤数据
            
        Returns:
            List[FieldTest]: 测试数据列表
        """
        try:
            # 使用JOIN查询，只获取当前项目的现场测试数据
            if project_id:
                results = self.db_manager.execute_query(
                    "SELECT ft.* FROM field_tests ft "
                    "JOIN drilling_points dp ON ft.drilling_point_id = dp.id "
                    "WHERE dp.project_id = ? "
                    "ORDER BY ft.test_date DESC",
                    (project_id,)
                )
            else:
                # 如果没有提供project_id，返回所有数据（兼容旧代码）
                results = self.db_manager.execute_query(
                    "SELECT * FROM field_tests "
                    "ORDER BY test_date DESC"
                )
            
            tests = []
            if results:
                for data in results:
                    test = FieldTest()
                    test.from_dict(data)
                    tests.append(test)
            
            return tests
        except Exception as e:
            logger.error(f"获取所有现场测试数据失败: {str(e)}")
            return []
    
    def get_all_lab_tests(self, project_id=None) -> List[LabTest]:
        """
        获取所有室内测试数据
        
        Args:
            project_id: 项目ID，用于过滤数据
            
        Returns:
            List[LabTest]: 测试数据列表
        """
        try:
            # 使用JOIN查询，只获取当前项目的室内测试数据
            if project_id:
                results = self.db_manager.execute_query(
                    "SELECT lt.* FROM lab_tests lt "
                    "JOIN samples s ON lt.sample_id = s.id "
                    "JOIN drilling_points dp ON s.drilling_id = dp.id "
                    "WHERE dp.project_id = ? "
                    "ORDER BY lt.test_date DESC",
                    (project_id,)
                )
            else:
                # 如果没有提供project_id，返回所有数据（兼容旧代码）
                results = self.db_manager.execute_query(
                    "SELECT * FROM lab_tests "
                    "ORDER BY test_date DESC"
                )
            
            tests = []
            if results:
                for data in results:
                    test = LabTest()
                    test.from_dict(data)
                    tests.append(test)
            
            return tests
        except Exception as e:
            logger.error(f"获取所有室内测试数据失败: {str(e)}")
            return []
    
    def get_samples_by_drill(self, drilling_id: int) -> List[FieldTest]:
        """
        获取钻孔的所有样品数据（别名方法，用于兼容旧代码）
        
        Args:
            drilling_id: 钻孔ID
            
        Returns:
            List[FieldTest]: 样品数据列表
        """
        return self.get_tests_by_drilling(drilling_id)
    
    def get_lab_tests_by_drill_and_type(self, drilling_id: int, test_type: str) -> List[FieldTest]:
        """
        根据钻孔ID和测试类型获取实验室测试数据（别名方法，用于兼容旧代码）
        
        Args:
            drilling_id: 钻孔ID
            test_type: 测试类型
            
        Returns:
            List[FieldTest]: 测试数据列表
        """
        return self.get_tests_by_drill_and_type(drilling_id, test_type)
    
    def create_sample(self, sample: Sample) -> int:
        """
        创建样品记录
        
        Args:
            sample: 样品对象
            
        Returns:
            int: 新创建的样品ID，失败返回-1
        """
        try:
            sample.created_at = datetime.now()
            sample.updated_at = datetime.now()
            
            # 转换sample对象为字典
            sample_dict = sample.to_dict()
            
            # 执行插入操作
            cursor = self.db_manager.execute_update(
                """
                INSERT INTO samples 
                (drilling_id, sample_code, sample_type, sample_depth, sample_length, 
                 sample_date, preservation_status, description, created_at, updated_at) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (sample.drilling_id,
                 sample.sample_code,
                 sample.sample_type,
                 sample.sample_depth,
                 sample.sample_length,
                 sample.sample_date,
                 sample.preservation_status,
                 sample.description,
                 sample.created_at,
                 sample.updated_at)
            )
            
            if cursor:
                sample_id = cursor.lastrowid
                sample.id = sample_id
                logger.info(f"成功创建样品记录，ID: {sample_id}")
                return sample_id
            else:
                logger.error("创建样品记录失败")
                return -1
                
        except Exception as e:
            logger.error(f"创建样品记录失败: {str(e)}")
            return -1
    
    def create_lab_test(self, lab_test: LabTest) -> int:
        """
        创建室内试验记录
        
        Args:
            lab_test: 室内试验对象
            
        Returns:
            int: 新创建的试验ID，失败返回-1
        """
        try:
            lab_test.created_at = datetime.now()
            lab_test.updated_at = datetime.now()
            
            # 将试验结果字典转换为JSON字符串
            import json
            test_results_json = json.dumps(lab_test.test_results, ensure_ascii=False)
            
            # 执行插入操作
            cursor = self.db_manager.execute_update(
                """
                INSERT INTO lab_tests 
                (sample_id, test_type, test_date, test_results, test_lab, report_no, created_at, updated_at) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (lab_test.sample_id,
                 lab_test.test_type,
                 lab_test.test_date,
                 test_results_json,
                 lab_test.test_lab,
                 lab_test.report_no,
                 lab_test.created_at,
                 lab_test.updated_at)
            )
            
            if cursor:
                test_id = cursor.lastrowid
                lab_test.id = test_id
                logger.info(f"成功创建室内试验记录，ID: {test_id}")
                return test_id
            else:
                logger.error("创建室内试验记录失败")
                return -1
                
        except Exception as e:
            logger.error(f"创建室内试验记录失败: {str(e)}")
            return -1
    
    def get_samples_by_drilling(self, drilling_id: int) -> List[Sample]:
        """
        获取钻孔的所有样品数据
        
        Args:
            drilling_id: 钻孔ID
            
        Returns:
            List[Sample]: 样品数据列表
        """
        try:
            results = self.db_manager.execute_query(
                "SELECT * FROM samples WHERE drilling_id = ? ORDER BY sample_depth",
                (drilling_id,)
            )
            
            samples = []
            if results:
                for data in results:
                    sample = Sample()
                    sample.from_dict(data)
                    samples.append(sample)
            
            return samples
        except Exception as e:
            logger.error(f"获取钻孔样品数据失败: {str(e)}")
            return []
    
    def get_lab_tests_by_sample(self, sample_id: int) -> List[LabTest]:
        """
        获取样品的所有室内试验数据
        
        Args:
            sample_id: 样品ID
            
        Returns:
            List[LabTest]: 室内试验数据列表
        """
        try:
            results = self.db_manager.execute_query(
                "SELECT * FROM lab_tests WHERE sample_id = ? ORDER BY test_date",
                (sample_id,)
            )
            
            lab_tests = []
            if results:
                for data in results:
                    lab_test = LabTest()
                    lab_test.from_dict(data)
                    
                    # 解析试验结果JSON字符串
                    if data.get('test_results'):
                        try:
                            import json
                            lab_test.test_results = json.loads(data['test_results'])
                        except json.JSONDecodeError:
                            lab_test.test_results = {}
                    
                    lab_tests.append(lab_test)
            
            return lab_tests
        except Exception as e:
            logger.error(f"获取样品室内试验数据失败: {str(e)}")
            return []


# 导入错误处理模块
from src.utils.error_handler import (
    DatabaseError, ValidationError, AppError,
    handle_db_error, safe_call, global_error_handler
)


class BusinessManager:
    """
    业务逻辑总管理器
    整合所有业务模块
    """
    
    def __init__(self, db_path: str = None):
        """
        初始化业务管理器
        
        Args:
            db_path: 数据库路径
        """
        # 创建数据库管理器（使用相对路径，确保在不同环境下都能正确访问）
        self.db_manager = DatabaseManager(db_path)
        
        # 初始化各业务模块管理器
        self.project_manager = ProjectManager(self.db_manager)
        self.drilling_manager = DrillingManager(self.db_manager)
        self.stratum_manager = StratumManager(self.db_manager)
        self.test_manager = TestManager(self.db_manager)
        
        # 错误处理器
        self.error_handler = global_error_handler
        
        # 当前项目信息
        self.current_project_id = None
        self.current_project_name = None
        self.current_project = None
        
        # 连接状态
        self.is_connected = False
        
        # 自动连接数据库
        try:
            self.connect()
        except Exception as e:
            logger.error(f"初始化时连接数据库失败: {str(e)}")
    
    def get_drillings_by_project(self, project_id: int):
        """
        获取项目的所有钻孔点
        
        Args:
            project_id: 项目ID
            
        Returns:
            List[DrillingPoint]: 钻孔点列表
        """
        return self.drilling_manager.get_drillings_by_project(project_id)
    
    def get_all_projects(self):
        """
        获取所有项目
        
        Returns:
            List[Project]: 项目列表
        """
        return self.project_manager.get_all_projects()
    
    def get_project_by_id(self, project_id: int):
        """
        根据ID获取项目
        
        Args:
            project_id: 项目ID
            
        Returns:
            Project: 项目对象
        """
        return self.project_manager.get_project_by_id(project_id)
    
    def get_all_standard_strata(self):
        """
        获取所有标准地层
        
        Returns:
            List[Stratum]: 标准地层列表
        """
        return self.stratum_manager.get_all_standard_strata()
    
    def get_drilling_points_by_project(self, project_id: int):
        """
        获取项目的所有钻孔点
        
        Args:
            project_id: 项目ID
            
        Returns:
            List[DrillingPoint]: 钻孔点列表
        """
        return self.drilling_manager.get_drillings_by_project(project_id)
    
    def get_drills_by_project(self, project_id: int = None):
        """
        获取项目的所有钻孔点
        
        Args:
            project_id: 项目ID，如未提供则使用当前项目ID
            
        Returns:
            List[DrillingPoint]: 钻孔点列表
        """
        if project_id is None:
            project_id = self.current_project_id
        return self.drilling_manager.get_drillings_by_project(project_id)
    
    def get_drill_by_id(self, drill_id):
        """
        根据ID获取钻孔信息
        
        Args:
            drill_id: 钻孔ID
            
        Returns:
            DrillingPoint: 钻孔对象
        """
        return self.drilling_manager.get_drilling_by_id(drill_id)
    
    @handle_db_error
    def connect(self) -> bool:
        """
        连接到数据库
        
        Returns:
            bool: 连接是否成功
        """
        try:
            if not self.is_connected:
                self.is_connected = self.db_manager.connect()
                if self.is_connected:
                    self.error_handler.log_error("数据库连接成功", "Database")
                else:
                    raise DatabaseError("数据库连接失败，数据库文件可能不存在或权限不足")
            return self.is_connected
        except DatabaseError:
            # 重新抛出数据库错误，由装饰器处理
            raise
        except Exception as e:
            # 包装其他异常为数据库错误
            raise DatabaseError(f"数据库连接异常: {str(e)}")
    
    def check_connection(self) -> bool:
        """
        检查数据库连接状态
        
        Returns:
            bool: 连接是否成功
        """
        if hasattr(self.db_manager, 'is_connected'):
            if callable(self.db_manager.is_connected):
                return self.db_manager.is_connected()
            return self.db_manager.is_connected
        return False
    
    @handle_db_error
    def disconnect(self):
        """
        断开数据库连接
        """
        try:
            if self.is_connected and self.db_manager:
                self.db_manager.disconnect()
                self.is_connected = False
                self.error_handler.log_error("数据库连接已断开", "Database")
        except Exception as e:
            raise DatabaseError(f"数据库断开异常: {str(e)}")
    
    def __enter__(self):
        """
        上下文管理器入口
        """
        try:
            self.connect()
        except Exception as e:
            self.error_handler.handle_error(e, "初始化业务管理器失败")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """
        上下文管理器出口
        """
        self.disconnect()
    
    def validate_connection(self):
        """
        验证数据库连接状态
        
        Returns:
            bool: 连接是否有效
            
        Raises:
            DatabaseError: 如果连接无效
        """
        if not self.db_manager:
            logger.error("数据库管理器未初始化")
            raise DatabaseConnectionError("数据库管理器未初始化")
        
        # 检查连接状态
        try:
            # 先检查DatabaseManager的is_connected方法或属性
            if hasattr(self.db_manager, 'is_connected'):
                db_connected = self.db_manager.is_connected() if callable(self.db_manager.is_connected) else self.db_manager.is_connected
                if not db_connected:
                    logger.warning("数据库连接已断开(属性检查)，尝试重新连接")
                    success = self.db_manager.connect()
                    if not success:
                        logger.error("重新连接数据库失败")
                        raise DatabaseConnectionError("数据库连接失败")
            
            # 再检查conn和cursor对象
            if not self.db_manager.conn or not self.db_manager.cursor:
                logger.warning("数据库连接已断开(对象检查)，尝试重新连接")
                success = self.db_manager.connect()
                if not success:
                    logger.error("重新连接数据库失败")
                    raise DatabaseConnectionError("数据库连接失败")
            
            # 执行一个简单的查询来验证连接是否真正可用
            try:
                self.db_manager.execute_query("SELECT 1")
            except Exception as e:
                logger.warning(f"数据库连接测试失败: {str(e)}，尝试重新连接")
                success = self.db_manager.connect()
                if not success:
                    logger.error("重新连接数据库失败")
                    raise DatabaseConnectionError("数据库连接失败")
            
            self.is_connected = True
            logger.info("数据库连接验证成功")
            # 如果连接成功，尝试同步临时存储的项目数据
            if hasattr(self, '_sync_pending_projects'):
                self._sync_pending_projects()
            return True
        except Exception as e:
            logger.error(f"数据库连接验证失败: {str(e)}")
            self.is_connected = False
            raise DatabaseConnectionError(f"数据库连接验证失败: {str(e)}")
            
    def _save_to_temp_storage(self, project_info: Dict[str, Any]) -> bool:
        """
        将项目信息保存到临时存储（当数据库不可用时）
        
        Args:
            project_info: 项目信息字典
            
        Returns:
            bool: 保存是否成功
        """
        import json
        import os
        from datetime import datetime
        
        try:
            # 确保temp目录存在
            temp_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'temp')
            os.makedirs(temp_dir, exist_ok=True)
            
            # 生成唯一的文件名
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            temp_file = os.path.join(temp_dir, f"pending_project_{timestamp}.json")
            
            # 添加时间戳和状态信息
            project_data = {
                'data': project_info,
                'timestamp': datetime.now().isoformat(),
                'status': 'pending'
            }
            
            # 保存到文件
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(project_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"项目信息已保存到临时存储: {temp_file}")
            return True
        except Exception as e:
            logger.error(f"保存项目信息到临时存储失败: {str(e)}")
            return False
            
    def _sync_pending_projects(self):
        """
        同步临时存储中的项目数据到数据库（当数据库恢复连接时）
        """
        import json
        import os
        from datetime import datetime
        
        try:
            # 确保temp目录存在
            temp_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'temp')
            
            if not os.path.exists(temp_dir):
                return
            
            # 查找所有待处理的项目文件
            pending_files = [f for f in os.listdir(temp_dir) if f.startswith('pending_project_') and f.endswith('.json')]
            
            for file_name in pending_files:
                file_path = os.path.join(temp_dir, file_name)
                
                try:
                    # 读取临时文件
                    with open(file_path, 'r', encoding='utf-8') as f:
                        project_data = json.load(f)
                    
                    # 获取项目信息
                    project_info = project_data.get('data', {})
                    
                    # 尝试创建项目
                    if hasattr(self, 'create_new_project'):
                        project_id = self.create_new_project(project_info)
                        if project_id:
                            # 更新项目状态
                            project_data['status'] = 'synced'
                            project_data['synced_at'] = datetime.now().isoformat()
                            project_data['project_id'] = project_id
                            
                            # 保存更新后的状态
                            with open(file_path, 'w', encoding='utf-8') as f:
                                json.dump(project_data, f, ensure_ascii=False, indent=2)
                            
                            logger.info(f"成功同步临时项目到数据库，项目ID: {project_id}")
                except Exception as e:
                    logger.error(f"同步临时项目文件失败: {file_path}, 错误: {str(e)}")
                    # 继续处理下一个文件，不中断整个同步过程
                    continue
        except Exception as e:
            logger.error(f"同步临时项目失败: {str(e)}")
    
    def execute_transaction(self, func, *args, **kwargs):
        """
        在事务中执行操作
        
        Args:
            func: 要执行的函数
            *args: 函数参数
            **kwargs: 函数关键字参数
            
        Returns:
            函数的返回值
        """
        try:
            # 验证连接
            self.validate_connection()
            
            # 开始事务
            self.db_manager.begin_transaction()
            
            # 执行操作
            result = func(*args, **kwargs)
            
            # 提交事务
            self.db_manager.commit_transaction()
            
            return result
            
        except Exception as e:
            # 回滚事务
            if self.db_manager:
                self.db_manager.rollback_transaction()
            
            # 处理错误
            self.error_handler.handle_error(e, "事务执行失败")
            raise
    
    def check_module_availability(self, module_name):
        """
        检查业务模块是否可用
        
        Args:
            module_name: 模块名称
            
        Returns:
            bool: 模块是否可用
        """
        try:
            # 验证连接
            self.validate_connection()
            
            # 检查模块是否已初始化
            module = getattr(self, f"{module_name}_manager", None)
            if not module:
                raise ValidationError(f"业务模块 '{module_name}' 未初始化")
            
            return True
            
        except Exception as e:
            self.error_handler.handle_error(e, f"检查模块 '{module_name}' 可用性失败")
            return False
    
    def set_current_project(self, project_identifier) -> bool:
        """
        设置当前项目
        
        Args:
            project_identifier: 项目标识符（可以是数据库ID或项目编号）
            
        Returns:
            bool: 设置是否成功
        """
        try:
            # 首先尝试作为数据库ID查询
            project = None
            try:
                # 尝试将输入转换为整数作为ID查询
                project_id = int(project_identifier)
                project = self.db_manager.execute_query(
                "SELECT p.project_id, p.name, p.code, p.description, p.location, "
                "p.survey_stage, p.construction_unit, p.survey_unit, "
                "p.coordinate_system, p.responsible_person, p.client, "
                "p.start_date, p.end_date, p.elevation_system "
                "FROM projects p "
                "WHERE p.project_id = ?",
                (project_id,))
            except (ValueError, TypeError):
                # 如果转换失败，可能是项目编号，继续尝试
                pass
            
            # 如果ID查询失败，尝试作为项目编号查询
            if not project:
                project = self.db_manager.execute_query(
                "SELECT p.project_id, p.name, p.code, p.description, p.location, "
                "p.survey_stage, p.construction_unit, p.survey_unit, "
                "p.coordinate_system, p.responsible_person, p.client, "
                "p.start_date, p.end_date, p.elevation_system "
                "FROM projects p "
                "WHERE p.code = ?",
                  (str(project_identifier),)
            )
            
            if not project:
                logger.error(f"项目 {project_identifier} 不存在")
                return False
            
            # 将查询结果转换为Project对象
            data = project[0]
            mapped_data = {
                'project_id': data.get('project_id'),  # 使用查询中别名的project_id
                'project_code': data.get('code', ''),
                'project_name': data.get('name'),
                'client': data.get('client'),
                'location': data.get('location'),
                'survey_unit': data.get('survey_unit'),
                'description': data.get('description'),
                'survey_stage': data.get('survey_stage'),
                'coordinate_system': data.get('coordinate_system'),
                'elevation_system': data.get('elevation_system'),
                'start_date': data.get('start_date'),
                'end_date': data.get('end_date'),
                'responsible_person': data.get('responsible_person'),
                'construction_unit': data.get('construction_unit')
            }
            
            # 创建Project对象并设置属性
            from src.models.models import Project
            project_obj = Project()
            for key, value in mapped_data.items():
                setattr(project_obj, key, value)
            
            # 设置当前项目属性
            self.current_project_id = project_obj.project_id
            self.current_project = project_obj  # 存储完整的项目对象
            self.current_project_name = project_obj.project_name
            
            # 清除之前可能加载的钻孔数据缓存
            if hasattr(self, '_cached_drilling_data'):
                delattr(self, '_cached_drilling_data')
            
            logger.info(f"当前项目已设置为: {self.current_project_name} (ID: {self.current_project_id})")
            return True
            
        except Exception as e:
            logger.error(f"设置当前项目失败: {str(e)}")
            return False
    
    def get_current_project_info(self) -> Optional[Dict[str, Any]]:
        """
        获取当前项目详细信息（用于UI显示）
        
        Returns:
            Optional[Dict[str, Any]]: 当前项目详细信息
        """
        # 获取当前项目对象
        project = self.get_current_project()
        if project:
            # 将项目对象转换为字典返回
            return project.to_dict()
        return None
    
    def get_current_project(self) -> Optional[Project]:
        """
        获取当前项目信息
        
        Returns:
            Optional[Project]: 当前项目对象
        """
        try:
            if not self.current_project_id:
                return None
                
            # 查询完整的项目信息
            project = self.db_manager.execute_query(
                "SELECT p.project_id, p.name, p.code, p.description, p.location, "
                "p.survey_stage, p.construction_unit, p.survey_unit, "
                "p.coordinate_system, p.responsible_person, p.client, "
                "p.start_date, p.end_date, p.elevation_system, p.created_at, p.created_by "
                "FROM projects p "
                "WHERE p.project_id = ?",
                (self.current_project_id,)
            )
            
            if not project:
                return None
                
            # 将查询结果转换为Project对象
            data = project[0]
            mapped_data = {
                'id': data.get('project_id'),
                'project_id': data.get('project_id'),
                'project_code': data.get('code', ''),
                'project_name': data.get('name'),
                'client': data.get('client'),
                'description': data.get('description'),
                'location': data.get('location'),
                'survey_unit': data.get('survey_unit'),
                'start_date': data.get('start_date'),
                'end_date': data.get('end_date'),
                'created_at': data.get('created_at'),
                'manager': data.get('created_by')
            }
            
            project_obj = Project()
            project_obj.from_dict(mapped_data)
            
            # 暂时不更新项目统计信息，避免方法顺序问题
            
            # 缓存并返回项目对象
            self.current_project = project_obj
            return project_obj
            
        except Exception as e:
            logger.error(f"获取当前项目信息失败: {str(e)}")
            return None
    
    def get_current_project_id(self) -> Optional[int]:
        """
        获取当前项目ID
        
        Returns:
            Optional[int]: 当前项目ID
        """
        return self.current_project_id
    
    def get_database_info(self) -> Dict[str, Any]:
        """
        获取数据库信息
        
        Returns:
            Dict[str, Any]: 数据库信息
        """
        try:
            if not self.is_connected:
                self.connect()
            
            info = {
                'connected': self.is_connected,
                'db_path': self.db_manager.db_path if self.db_manager else '',
                'tables': [],
                'version': '1.0.0',
                'last_connected': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            
            if self.is_connected and self.db_manager:
                tables = self.db_manager.get_tables()
                table_info = []
                
                for table in tables:
                    structure = self.db_manager.get_table_structure(table)
                    count = self.db_manager.execute_query(f"SELECT COUNT(*) as count FROM {table}")
                    
                    table_info.append({
                        'name': table,
                        'column_count': len(structure) if structure else 0,
                        'row_count': count[0].get('count', 0) if count else 0
                    })
                
                info['tables'] = table_info
            
            return info
        except Exception as e:
            self.error_handler.log_error(e, "Database")
            return {
                'connected': False,
                'error': str(e),
                'last_connected': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
    
    def get_profile_lines(self, project_id: int) -> List[Dict[str, Any]]:
        """
        获取指定项目的所有剖面线数据
        
        Args:
            project_id: 项目ID
            
        Returns:
            List[Dict[str, Any]]: 剖面线数据列表
        """
        try:
            self.validate_connection()
            
            query = """
                SELECT id, project_id, profile_name, start_x, start_y, end_x, end_y, 
                       direction, scale, distance_threshold, created_at
                FROM profile_lines
                WHERE project_id = ?
                ORDER BY profile_name
            """
            params = (project_id,)
            profiles = self.db_manager.execute_query(query, params)
            
            return profiles
        except Exception as e:
            logger.error(f"获取剖面线数据失败: {str(e)}")
            return []
    
    def get_all_profiles(self, project_id: int = None) -> List[Dict[str, Any]]:
        """
        获取所有剖面线数据
        
        Args:
            project_id: 可选的项目ID，用于过滤特定项目的剖面线
            
        Returns:
            List[Dict[str, Any]]: 剖面线数据列表
        """
        try:
            self.validate_connection()
            
            # 检查是否存在剖面线表
            tables = self.db_manager.get_tables()
            if 'profile_lines' in tables:
                # 使用提供的project_id或当前项目ID
                if not project_id:
                    project_id = self.current_project_id
                
                if project_id:
                    # 获取指定项目的所有剖面线
                    query = """
                        SELECT id, project_id, profile_name, start_x, start_y, end_x, end_y, 
                               direction, scale, distance_threshold, created_at
                        FROM profile_lines
                        WHERE project_id = ?
                        ORDER BY profile_name
                    """
                    profiles = self.db_manager.execute_query(query, (project_id,))
                    return profiles
                else:
                    # 获取所有项目的剖面线
                    query = """
                        SELECT id, project_id, profile_name, start_x, start_y, end_x, end_y, 
                               direction, scale, distance_threshold, created_at
                        FROM profile_lines
                        ORDER BY project_id, profile_name
                    """
                    profiles = self.db_manager.execute_query(query)
                    return profiles
        except Exception as e:
            logger.error(f"获取所有剖面线数据失败: {str(e)}")
            return []
    
    def get_profile_drilling_points(self, profile_id: int) -> List[Dict[str, Any]]:
        """
        获取指定剖面线关联的勘探点
        
        Args:
            profile_id: 剖面线ID
            
        Returns:
            List[Dict[str, Any]]: 剖面关联勘探点数据列表
        """
        try:
            self.validate_connection()
            
            query = """
                SELECT pdp.id, pdp.profile_id, pdp.drilling_point_id, 
                       pdp.distance_to_line, pdp.created_at,
                       dp.point_code, dp.x_coordinate, dp.y_coordinate, dp.elevation
                FROM profile_drilling_points pdp
                INNER JOIN drilling_points dp ON pdp.drilling_point_id = dp.id
                WHERE pdp.profile_id = ?
                ORDER BY pdp.distance_to_line
            """
            params = (profile_id,)
            points = self.db_manager.execute_query(query, params)
            
            return points
        except Exception as e:
            logger.error(f"获取剖面关联勘探点失败: {str(e)}")
            return []
    
    def add_profile_line(self, profile_data: Dict[str, Any]) -> bool:
        """
        添加剖面线
        
        Args:
            profile_data: 剖面线数据
            
        Returns:
            bool: 是否添加成功
        """
        try:
            self.validate_connection()
            
            query = """
                INSERT INTO profile_lines 
                (project_id, profile_name, start_x, start_y, end_x, end_y, 
                 direction, scale, distance_threshold)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            params = (
                profile_data.get('project_id'),
                profile_data.get('profile_name'),
                profile_data.get('start_x'),
                profile_data.get('start_y'),
                profile_data.get('end_x'),
                profile_data.get('end_y'),
                profile_data.get('direction'),
                profile_data.get('scale'),
                profile_data.get('distance_threshold')
            )
            
            result = self.db_manager.execute_update(query, params)
            return result > 0
        except Exception as e:
            logger.error(f"添加剖面线失败: {str(e)}")
            return False
    
    def update_profile_line(self, profile_id: int, profile_data: Dict[str, Any]) -> bool:
        """
        更新剖面线
        
        Args:
            profile_id: 剖面线ID
            profile_data: 剖面线数据
            
        Returns:
            bool: 是否更新成功
        """
        try:
            self.validate_connection()
            
            query = """
                UPDATE profile_lines 
                SET profile_name = ?, start_x = ?, start_y = ?, end_x = ?, end_y = ?, 
                    direction = ?, scale = ?, distance_threshold = ?
                WHERE id = ?
            """
            params = (
                profile_data.get('profile_name'),
                profile_data.get('start_x'),
                profile_data.get('start_y'),
                profile_data.get('end_x'),
                profile_data.get('end_y'),
                profile_data.get('direction'),
                profile_data.get('scale'),
                profile_data.get('distance_threshold'),
                profile_id
            )
            
            result = self.db_manager.execute_update(query, params)
            return result > 0
        except Exception as e:
            logger.error(f"更新剖面线失败: {str(e)}")
            return False
    
    def delete_profile_line(self, profile_id: int) -> bool:
        """
        删除剖面线
        
        Args:
            profile_id: 剖面线ID
            
        Returns:
            bool: 是否删除成功
        """
        try:
            self.validate_connection()
            
            # 先删除关联的勘探点
            delete_points_query = "DELETE FROM profile_drilling_points WHERE profile_id = ?"
            self.db_manager.execute_update(delete_points_query, (profile_id,))
            
            # 再删除剖面线
            delete_profile_query = "DELETE FROM profile_lines WHERE id = ?"
            result = self.db_manager.execute_update(delete_profile_query, (profile_id,))
            
            return result > 0
        except Exception as e:
            logger.error(f"删除剖面线失败: {str(e)}")
            return False
    
    def add_profile_drilling_point(self, profile_id: int, drilling_point_id: int, distance_to_line: float, order_index: int = 0) -> bool:
        """
        添加剖面关联勘探点
        
        Args:
            profile_id: 剖面线ID
            drilling_point_id: 勘探点ID
            distance_to_line: 到剖面线的距离
            order_index: 勘探点在剖面线上的顺序索引
            
        Returns:
            bool: 是否添加成功
        """
        try:
            self.validate_connection()
            
            # 检查是否已存在关联
            check_query = """
                SELECT id FROM profile_drilling_points 
                WHERE profile_id = ? AND drilling_point_id = ?
            """
            check_params = (profile_id, drilling_point_id)
            existing = self.db_manager.execute_query(check_query, check_params)
            
            if existing:
                logger.warning(f"剖面关联勘探点已存在: profile_id={profile_id}, drilling_point_id={drilling_point_id}")
                return False
            
            # 添加关联，包含order_index
            insert_query = """
                INSERT INTO profile_drilling_points 
                (profile_id, drilling_point_id, distance_to_line, order_index)
                VALUES (?, ?, ?, ?)
            """
            insert_params = (profile_id, drilling_point_id, distance_to_line, order_index)
            
            result = self.db_manager.execute_update(insert_query, insert_params)
            # 兼容不同的返回类型：bool或int
            if isinstance(result, bool):
                return result
            else:
                return result > 0
        except Exception as e:
            logger.error(f"添加剖面关联勘探点失败: {str(e)}")
            return False
    
    def delete_profile_drilling_point(self, relation_id: int) -> bool:
        """
        删除剖面关联勘探点
        
        Args:
            relation_id: 关联ID
            
        Returns:
            bool: 是否删除成功
        """
        try:
            self.validate_connection()
            
            query = "DELETE FROM profile_drilling_points WHERE id = ?"
            params = (relation_id,)
            
            result = self.db_manager.execute_update(query, params)
            return result > 0
        except Exception as e:
            logger.error(f"删除剖面关联勘探点失败: {str(e)}")
            return False
    
    def get_drilling_images(self, drilling_point_id: int) -> List[Dict[str, Any]]:
        """
        获取指定勘探点的影像资料
        
        Args:
            drilling_point_id: 勘探点ID
            
        Returns:
            List[Dict[str, Any]]: 影像资料列表
        """
        try:
            self.validate_connection()
            
            query = """
                SELECT id, drilling_point_id, image_type, image_path, image_name, 
                       description, capture_date, latitude, longitude, elevation, created_at
                FROM drilling_images
                WHERE drilling_point_id = ?
                ORDER BY capture_date DESC
            """
            params = (drilling_point_id,)
            images = self.db_manager.execute_query(query, params)
            
            return images
        except Exception as e:
            logger.error(f"获取影像资料失败: {str(e)}")
            return []
    
    def add_drilling_image(self, image_data: Dict[str, Any]) -> bool:
        """
        添加钻孔影像资料
        
        Args:
            image_data: 影像资料数据
            
        Returns:
            bool: 是否添加成功
        """
        try:
            self.validate_connection()
            
            query = """
                INSERT INTO drilling_images 
                (drilling_point_id, image_type, image_path, image_name, 
                 description, capture_date, latitude, longitude, elevation)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            params = (
                image_data.get('drilling_point_id'),
                image_data.get('image_type'),
                image_data.get('image_path'),
                image_data.get('image_name'),
                image_data.get('description'),
                image_data.get('capture_date'),
                image_data.get('latitude'),
                image_data.get('longitude'),
                image_data.get('elevation')
            )
            
            result = self.db_manager.execute_update(query, params)
            return result > 0
        except Exception as e:
            logger.error(f"添加影像资料失败: {str(e)}")
            return False
    
    def delete_drilling_image(self, image_id: int) -> bool:
        """
        删除钻孔影像资料
        
        Args:
            image_id: 影像ID
            
        Returns:
            bool: 是否删除成功
        """
        try:
            self.validate_connection()
            
            # 先获取影像路径，用于删除文件
            query = "SELECT image_path FROM drilling_images WHERE id = ?"
            params = (image_id,)
            image = self.db_manager.execute_query(query, params)
            
            if image and len(image) > 0:
                image_path = image[0].get('image_path')
                # 删除文件
                if os.path.exists(image_path):
                    try:
                        os.remove(image_path)
                        logger.info(f"成功删除影像文件: {image_path}")
                    except Exception as file_e:
                        logger.warning(f"删除影像文件失败: {str(file_e)}")
            
            # 删除数据库记录
            delete_query = "DELETE FROM drilling_images WHERE id = ?"
            delete_params = (image_id,)
            result = self.db_manager.execute_update(delete_query, delete_params)
            
            return result > 0
        except Exception as e:
            logger.error(f"删除影像资料失败: {str(e)}")
            return False
    
    def save_water_quality_data(self, drilling_code: str, depth: float, parameters: Dict[str, Any], analysis_type: str) -> bool:
        """
        保存水质数据到数据库
        
        Args:
            drilling_code: 钻孔编号
            depth: 取样深度
            parameters: 水质参数
            analysis_type: 分析类型
            
        Returns:
            bool: 是否保存成功
        """
        try:
            self.validate_connection()
            
            # 首先获取钻孔ID
            drilling_query = "SELECT id FROM drilling_points WHERE point_code = ?"
            drilling_result = self.db_manager.execute_query(drilling_query, (drilling_code,))
            
            if not drilling_result:
                logger.error(f"未找到钻孔编号为 {drilling_code} 的钻孔")
                return False
            
            drilling_id = drilling_result[0]['id']
            
            # 检查water_analysis_data表是否存在
            tables = self.db_manager.get_tables()
            if 'water_analysis_data' not in tables:
                # 如果表不存在，创建表
                create_table_query = """
                    CREATE TABLE IF NOT EXISTS water_analysis_data (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        drilling_point_id INTEGER NOT NULL,
                        depth REAL NOT NULL,
                        analysis_type TEXT NOT NULL,
                        water_temperature REAL,
                        transparency REAL,
                        turbidity REAL,
                        ph_value REAL,
                        orp_value REAL,
                        ca_content REAL,
                        mg_content REAL,
                        na_content REAL,
                        k_content REAL,
                        cl_content REAL,
                        so4_content REAL,
                        hco3_content REAL,
                        co3_content REAL,
                        tds REAL,
                        nh4_n REAL,
                        no3_n REAL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id)
                    )
                """
                self.db_manager.execute_update(create_table_query)
            
            # 保存水质数据
            insert_query = """
                INSERT INTO water_analysis_data 
                (drilling_point_id, depth, analysis_type, water_temperature, transparency, 
                 turbidity, ph_value, orp_value, ca_content, mg_content, na_content, 
                 k_content, cl_content, so4_content, hco3_content, co3_content, 
                 tds, nh4_n, no3_n)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            
            insert_params = (
                drilling_id, depth, analysis_type,
                parameters.get('water_temperature'),
                parameters.get('transparency'),
                parameters.get('turbidity'),
                parameters.get('ph_value'),
                parameters.get('orp_value'),
                parameters.get('ca_content'),
                parameters.get('mg_content'),
                parameters.get('na_content'),
                parameters.get('k_content'),
                parameters.get('cl_content'),
                parameters.get('so4_content'),
                parameters.get('hco3_content'),
                parameters.get('co3_content'),
                parameters.get('tds'),
                parameters.get('nh4_n'),
                parameters.get('no3_n')
            )
            
            result = self.db_manager.execute_update(insert_query, insert_params)
            return result > 0
        except Exception as e:
            logger.error(f"保存水质数据失败: {str(e)}")
            return False
    
    def get_all_drills(self) -> List[Dict[str, Any]]:
        """
        获取所有钻孔数据
        
        Returns:
            List[Dict[str, Any]]: 钻孔数据列表
        """
        try:
            self.validate_connection()
            
            # 使用数据库管理器的钻孔数据方法
            drills = self.db_manager.get_all_drilling_data()
            
            if drills:
                return drills
            
            # 如果数据库中没有钻孔数据，返回模拟数据
            return [
                {
                    'id': '1',
                    'drill_code': 'ZK001',
                    'x': 1000.0,
                    'y': 1000.0,
                    'z': 100.0,
                    'depth': 30.5,
                    'method': '钻探',
                    'date': '2024-01-15',
                    'diameter': 110,
                    'description': '标准钻孔'
                },
                {
                    'id': '2',
                    'drill_code': 'ZK002',
                    'x': 1100.0,
                    'y': 1050.0,
                    'z': 98.5,
                    'depth': 28.2,
                    'method': '钻探',
                    'date': '2024-01-16',
                    'diameter': 110,
                    'description': '标准钻孔'
                },
                {
                    'id': '3',
                    'drill_code': 'ZK003',
                    'x': 1050.0,
                    'y': 1100.0,
                    'z': 99.2,
                    'depth': 35.8,
                    'method': '钻探',
                    'date': '2024-01-17',
                    'diameter': 110,
                    'description': '标准钻孔'
                }
            ]
        except Exception as e:
            logger.error(f"获取钻孔数据失败: {str(e)}")
            return []

    def create_new_project(self, project_info: Dict[str, Any]) -> Optional[int]:
        """
        创建新项目
        
        Args:
            project_info: 项目信息字典
            
        Returns:
            Optional[int]: 创建成功返回项目ID，失败返回None
        """
        try:
            # 尝试验证连接并创建项目
            try:
                self.validate_connection()
                
                # 创建Project对象
                project = Project()
                
                # 设置项目属性
                project.project_code = project_info.get('code', '')
                project.project_name = project_info.get('name', '')
                project.manager = project_info.get('manager', '')
                project.location = project_info.get('location', '')
                project.client = project_info.get('client', '')
                project.survey_unit = project_info.get('survey_unit', '')
                project.description = project_info.get('description', '')
                project.survey_stage = project_info.get('survey_stage', '')
                project.construction_unit = project_info.get('construction_unit', '')
                project.coordinate_system = project_info.get('coordinate_system', '')
                project.elevation_system = project_info.get('elevation_system', '')
                project.created_by = project_info.get('created_by', 'system')
                
                # 设置日期字段
                from datetime import datetime
                start_date_str = project_info.get('start_date')
                if start_date_str:
                    try:
                        project.start_date = datetime.strptime(start_date_str, "%Y-%m-%d")
                    except ValueError:
                        project.start_date = None
                        logger.warning(f"无效的开始日期格式: {start_date_str}")
                
                end_date_str = project_info.get('end_date')
                if end_date_str:
                    try:
                        project.end_date = datetime.strptime(end_date_str, "%Y-%m-%d")
                    except ValueError:
                        project.end_date = None
                        logger.warning(f"无效的结束日期格式: {end_date_str}")
                
                # 使用project_manager创建项目
                if hasattr(self.project_manager, 'create_project'):
                    # create_project返回bool值，但会设置project.id和project.project_id
                    success = self.project_manager.create_project(project)
                    # 优先使用project_id属性，保持与数据库的一致性
                    project_identifier = None
                    if hasattr(project, 'project_id') and project.project_id:
                        project_identifier = project.project_id
                    elif hasattr(project, 'id') and project.id:
                        project_identifier = project.id
                    
                    if success and project_identifier:
                        logger.info(f"项目创建成功，ID: {project_identifier}")
                        # 创建成功后立即设置为当前项目，确保所有相关属性都被更新
                        self.set_current_project(project_identifier)
                        return project_identifier
                    
                    # 备选方案：通过查询获取最新项目
                    elif hasattr(self.db_manager, 'execute_query'):
                        # 查询最新创建的项目（按创建时间排序）
                        latest_project = self.db_manager.execute_query(
                            "SELECT project_id FROM projects ORDER BY created_at DESC LIMIT 1"
                        )
                        if latest_project and len(latest_project) > 0:
                            project_id = latest_project[0][0] if isinstance(latest_project[0], tuple) else latest_project[0].get('project_id')
                            logger.info(f"通过备选方案获取项目ID: {project_id}")
                            # 创建成功后立即设置为当前项目，确保所有相关属性都被更新
                            self.set_current_project(project_id)
                            return project_id
                return None
            except DatabaseConnectionError as db_error:
                logger.error(f"数据库连接错误导致项目创建失败: {str(db_error)}")
                # 当数据库连接失败时，保存到临时存储
                if self._save_to_temp_storage(project_info):
                    logger.info("项目信息已保存到临时存储，将在数据库恢复连接后自动同步")
                    # 抛出特殊异常，以便上层可以显示适当的提示信息
                    raise DatabaseConnectionError("项目信息已保存，数据库连接暂时不可用。请检查数据库连接后重试创建项目。")
                else:
                    logger.error("临时存储也失败，项目信息可能丢失")
                    raise DatabaseConnectionError("数据库连接失败且临时存储也失败，项目信息无法保存")
        except AppError:
            # 重新抛出AppError，以便上层可以捕获并显示适当的提示信息
            raise
        except Exception as e:
            logger.error(f"创建新项目失败: {str(e)}")
            self.error_handler.handle_error(e, "创建新项目失败")
            return None

# 示例用法
if __name__ == "__main__":
    # 创建业务管理器实例
    business_manager = BusinessManager()
    
    # 连接数据库
    if business_manager.connect():
        try:
            # 获取数据库信息
            db_info = business_manager.get_database_info()
            print("数据库信息:")
            print(f"连接状态: {'已连接' if db_info['connected'] else '未连接'}")
            print(f"数据库路径: {db_info['db_path']}")
            print(f"表数量: {len(db_info['tables'])}")
            
            for table in db_info['tables']:
                print(f"- {table['name']}: {table['column_count']}列, {table['row_count']}行")
            
            # 获取项目列表
            projects = business_manager.project_manager.get_all_projects()
            print(f"\n项目数量: {len(projects)}")
            if projects:
                print(f"第一个项目: {projects[0].project_name}")
                print(f"  - 项目编号: {projects[0].project_code}")
                print(f"  - 钻孔总数: {projects[0].total_drills}")
                print(f"  - 已完成钻孔: {projects[0].completed_drills}")
                print(f"  - 总钻探深度: {projects[0].total_depth}m")
        finally:
            # 断开连接
            business_manager.disconnect()
    else:
        print("无法连接到数据库")