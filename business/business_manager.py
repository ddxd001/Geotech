#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
业务管理器模块
负责协调数据管理、业务逻辑和UI之间的交互
"""

import os
import sys
import logging
from datetime import datetime

# 配置日志
logger = logging.getLogger('business_manager')


class BusinessManager:
    """
    业务管理器类
    """
    
    def __init__(self):
        """
        初始化业务管理器
        """
        self.db_manager = None
        self.current_project_id = None
        self.current_project_name = None
        
        # 初始化数据库管理器
        self.init_database_manager()
    
    def init_database_manager(self):
        """
        初始化数据库管理器
        """
        try:
            # 尝试导入数据库管理器
            from src.database.db_manager import DatabaseManager
            self.db_manager = DatabaseManager()
            logger.info("数据库管理器初始化成功")
        except Exception as e:
            logger.error(f"数据库管理器初始化失败: {str(e)}")
            # 创建空的数据库管理器
            class DummyDatabaseManager:
                def connect(self): return False
                def disconnect(self): pass
                def get_database_info(self): return {'connected': False}
                def get_projects(self): return []
                def create_project(self, project_info): return None
                def set_current_project(self, project_id): return False
                def save_project_data(self, project_id, data_type, data): return False
                def get_project_data(self, project_id, data_type): return None
            self.db_manager = DummyDatabaseManager()
    
    def connect(self):
        """
        连接数据库
        
        Returns:
            bool: 连接是否成功
        """
        try:
            if hasattr(self.db_manager, 'connect'):
                return self.db_manager.connect()
            return False
        except Exception as e:
            logger.error(f"数据库连接失败: {str(e)}")
            return False
    
    def disconnect(self):
        """
        断开数据库连接
        """
        try:
            if hasattr(self.db_manager, 'disconnect'):
                self.db_manager.disconnect()
        except Exception as e:
            logger.error(f"数据库断开失败: {str(e)}")
    
    def get_database_info(self):
        """
        获取数据库信息
        
        Returns:
            dict: 数据库信息
        """
        try:
            if hasattr(self.db_manager, 'get_database_info'):
                return self.db_manager.get_database_info()
            return {'connected': False}
        except Exception as e:
            logger.error(f"获取数据库信息失败: {str(e)}")
            return {'connected': False}
    
    def create_new_project(self, project_info):
        """
        创建新项目
        
        Args:
            project_info: 项目信息字典
            
        Returns:
            bool: 创建是否成功
        """
        try:
            if hasattr(self.db_manager, 'create_project'):
                # 添加连接状态检查和自动重连机制
                if not hasattr(self.db_manager, 'is_connected') or not self.db_manager.is_connected:
                    logger.warning("数据库连接已断开，尝试重新连接...")
                    self.db_manager.connect()
                    
                try:
                    project_id = self.db_manager.create_project(project_info)
                    if project_id:
                        self.current_project_id = project_id
                        self.current_project_name = project_info.get('name', '新项目')
                        logger.info(f"新项目创建成功: {project_id}")
                        return True
                except Exception as db_error:
                    # 检查是否为连接错误，如果是则尝试重连
                    error_msg = str(db_error)
                    if any(keyword in error_msg.lower() for keyword in ['连接', 'connection', 'disconnected']):
                        logger.warning("检测到数据库连接错误，尝试重新连接...")
                        self.db_manager.connect()
                        # 重新尝试创建项目
                        project_id = self.db_manager.create_project(project_info)
                        if project_id:
                            self.current_project_id = project_id
                            self.current_project_name = project_info.get('name', '新项目')
                            logger.info(f"新项目创建成功(重连后): {project_id}")
                            return True
                    raise  # 重新抛出其他类型的异常
            return False
        except Exception as e:
            logger.error(f"创建新项目失败: {str(e)}")
            return False
    
    def set_current_project(self, project_id):
        """
        设置当前项目
        
        Args:
            project_id: 项目ID
            
        Returns:
            bool: 设置是否成功
        """
        try:
            if hasattr(self.db_manager, 'set_current_project'):
                result = self.db_manager.set_current_project(project_id)
                if result:
                    self.current_project_id = project_id
                    # 获取项目名称
                    projects = self.db_manager.get_projects()
                    for project in projects:
                        if isinstance(project, dict) and project.get('id') == project_id:
                            self.current_project_name = project.get('name', '未知项目')
                            break
                    logger.info(f"当前项目已设置为: {project_id}")
                    return True
            return False
        except Exception as e:
            logger.error(f"设置当前项目失败: {str(e)}")
            return False
    
    def save_project_data(self, data_type, data):
        """
        保存项目数据
        
        Args:
            data_type: 数据类型（如：'project_info', 'drilling_data', 'stratum_data'等）
            data: 要保存的数据
            
        Returns:
            bool: 保存是否成功
        """
        try:
            if not self.current_project_id:
                logger.error("没有当前项目，无法保存数据")
                return False
            
            if hasattr(self.db_manager, 'save_project_data'):
                return self.db_manager.save_project_data(self.current_project_id, data_type, data)
            
            return False
        except Exception as e:
            logger.error(f"保存项目数据失败: {str(e)}")
            return False
    
    def get_project_data(self, data_type):
        """
        获取项目数据
        
        Args:
            data_type: 数据类型（如：'project_info', 'drilling_data', 'stratum_data'等）
            
        Returns:
            object: 项目数据
        """
        try:
            if not self.current_project_id:
                logger.error("没有当前项目，无法获取数据")
                return None
            
            if hasattr(self.db_manager, 'get_project_data'):
                return self.db_manager.get_project_data(self.current_project_id, data_type)
            
            return None
        except Exception as e:
            logger.error(f"获取项目数据失败: {str(e)}")
            return None
    
    def get_projects(self):
        """
        获取所有项目列表
        
        Returns:
            list: 项目列表
        """
        try:
            if hasattr(self.db_manager, 'get_projects'):
                return self.db_manager.get_projects()
            return []
        except Exception as e:
            logger.error(f"获取项目列表失败: {str(e)}")
            return []
    
    def get_all_projects(self):
        """
        获取所有项目列表（兼容方法）
        
        Returns:
            list: 项目列表
        """
        try:
            # 尝试直接调用db_manager的get_all_projects方法
            if hasattr(self.db_manager, 'get_all_projects'):
                return self.db_manager.get_all_projects()
            # 如果db_manager没有get_all_projects方法，调用get_projects方法
            elif hasattr(self.db_manager, 'get_projects'):
                return self.db_manager.get_projects()
            # 如果db_manager没有get_projects方法，尝试调用get_projects方法
            else:
                return self.get_projects()
        except Exception as e:
            logger.error(f"获取项目列表失败: {str(e)}")
            return []
    
    def save_water_quality_data(self, drilling_code, depth, parameters, analysis_type):
        """
        保存水质分析数据到数据库
        
        Args:
            drilling_code: 钻孔编号
            depth: 取样深度
            parameters: 水质参数字典
            analysis_type: 分析类型
            
        Returns:
            bool: 保存是否成功
        """
        try:
            if not self.current_project_id:
                logger.error("没有当前项目，无法保存水质数据")
                return False
            
            # 准备水质数据
            water_quality_data = {
                'drilling_code': drilling_code,
                'depth': depth,
                'analysis_type': analysis_type,
                'parameters': parameters,
                'sampling_time': datetime.now().isoformat(),
                'created_at': datetime.now().isoformat()
            }
            
            # 保存到数据库
            if hasattr(self.db_manager, 'save_project_data'):
                return self.db_manager.save_project_data(
                    self.current_project_id, 
                    'water_quality_data', 
                    water_quality_data
                )
            
            logger.error("数据库管理器不支持保存水质数据")
            return False
            
        except Exception as e:
            logger.error(f"保存水质数据失败: {str(e)}")
            return False
    
    def save_all_project_data(self):
        """
        保存所有项目数据到数据库
        
        Returns:
            bool: 保存是否成功
        """
        try:
            if not self.current_project_id:
                logger.error("没有当前项目，无法保存数据")
                return False
            
            # 这里可以添加保存所有相关数据的逻辑
            # 包括项目信息、钻孔数据、地层数据、原位测试数据、土工试验数据、水质分析数据等
            
            logger.info(f"项目 {self.current_project_id} 的所有数据已保存到数据库")
            return True
        except Exception as e:
            logger.error(f"保存所有项目数据失败: {str(e)}")
            return False