#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据库管理器模块
负责数据库连接、项目管理和数据存储
"""

import os
import sys
import logging
import sqlite3
from datetime import datetime

# 配置日志
logger = logging.getLogger('db_manager')


class DatabaseManager:
    """
    数据库管理器类
    """
    
    def __init__(self, db_path=None):
        # 直接使用绝对路径，确保所有代码使用相同的数据库文件位置
        self.db_path = "D:\\1\\Geotech\\data\\geot.db"
        """
        初始化数据库管理器
        
        Args:
            db_path: 数据库文件路径，如果为None则使用默认路径
        """
        if db_path is None:
            # 默认数据库路径
            self.db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'geotech.db')
        else:
            self.db_path = db_path
        
        self.connection = None
        self.current_project_id = None
        
        # 确保数据库目录存在
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        # 初始化数据库
        self.init_database()
    
    def connect(self):
        """
        连接数据库
        
        Returns:
            bool: 连接是否成功
        """
        try:
            self.connection = sqlite3.connect(self.db_path, check_same_thread=False)
            self.connection.row_factory = sqlite3.Row
            logger.info(f"数据库连接成功: {self.db_path}")
            return True
        except Exception as e:
            logger.error(f"数据库连接失败: {str(e)}")
            return False
    
    def disconnect(self):
        """
        断开数据库连接
        """
        try:
            if self.connection:
                self.connection.close()
                self.connection = None
                logger.info("数据库连接已断开")
        except Exception as e:
            logger.error(f"断开数据库连接失败: {str(e)}")
    
    def init_database(self):
        """
        初始化数据库表结构
        """
        try:
            if not self.connect():
                return False
            
            cursor = self.connection.cursor()
            
            # 创建项目表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_number TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    location TEXT,
                    client TEXT,
                    created_date TEXT,
                    modified_date TEXT,
                    description TEXT
                )
            ''')
            
            # 创建钻孔数据表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS drilling_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER NOT NULL,
                    drill_number TEXT NOT NULL,
                    drill_name TEXT,
                    x_coordinate REAL,
                    y_coordinate REAL,
                    ground_elevation REAL,
                    drill_depth REAL,
                    FOREIGN KEY (project_id) REFERENCES projects (id)
                )
            ''')
            
            # 创建地层数据表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS stratum_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER NOT NULL,
                    drill_id INTEGER NOT NULL,
                    stratum_name TEXT NOT NULL,
                    top_depth REAL,
                    bottom_depth REAL,
                    thickness REAL,
                    soil_type TEXT,
                    moisture TEXT,
                    density TEXT,
                    state TEXT,
                    description TEXT,
                    FOREIGN KEY (project_id) REFERENCES projects (id),
                    FOREIGN KEY (drill_id) REFERENCES drilling_data (id)
                )
            ''')
            
            # 创建原位测试数据表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS in_situ_test_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER NOT NULL,
                    drill_id INTEGER NOT NULL,
                    test_type TEXT NOT NULL,
                    depth REAL,
                    n_value REAL,
                    corrected_n_value REAL,
                    test_date TEXT,
                    FOREIGN KEY (project_id) REFERENCES projects (id),
                    FOREIGN KEY (drill_id) REFERENCES drilling_data (id)
                )
            ''')
            
            # 创建土工试验数据表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS soil_test_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER NOT NULL,
                    drill_id INTEGER NOT NULL,
                    sample_depth REAL,
                    natural_density REAL,
                    dry_density REAL,
                    water_content REAL,
                    liquid_limit REAL,
                    plastic_limit REAL,
                    plasticity_index REAL,
                    compression_coefficient REAL,
                    cohesion REAL,
                    friction_angle REAL,
                    FOREIGN KEY (project_id) REFERENCES projects (id),
                    FOREIGN KEY (drill_id) REFERENCES drilling_data (id)
                )
            ''')
            
            # 创建水质分析数据表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS water_analysis_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER NOT NULL,
                    drill_id INTEGER NOT NULL,
                    sample_depth REAL,
                    ph_value REAL,
                    total_hardness REAL,
                    chloride_content REAL,
                    sulfate_content REAL,
                    analysis_date TEXT,
                    FOREIGN KEY (project_id) REFERENCES projects (id),
                    FOREIGN KEY (drill_id) REFERENCES drilling_data (id)
                )
            ''')
            
            self.connection.commit()
            logger.info("数据库表结构初始化完成")
            return True
            
        except Exception as e:
            logger.error(f"数据库初始化失败: {str(e)}")
            return False
        finally:
            self.disconnect()
    
    def get_database_info(self):
        """
        获取数据库信息
        
        Returns:
            dict: 数据库信息
        """
        return {
            'connected': self.connection is not None,
            'db_path': self.db_path,
            'current_project': self.current_project_id
        }
    
    def create_project(self, project_info):
        """
        创建新项目
        
        Args:
            project_info: 项目信息字典
            
        Returns:
            int: 项目ID，创建失败返回None
        """
        try:
            if not self.connect():
                return None
            
            cursor = self.connection.cursor()
            
            # 设置创建和修改时间
            current_time = datetime.now().isoformat()
            project_info['created_date'] = current_time
            project_info['modified_date'] = current_time
            
            # 插入项目数据
            cursor.execute('''
                INSERT INTO projects (project_number, name, location, client, created_date, modified_date, description)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                project_info.get('project_number'),
                project_info.get('name'),
                project_info.get('location'),
                project_info.get('client'),
                project_info.get('created_date'),
                project_info.get('modified_date'),
                project_info.get('description')
            ))
            
            project_id = cursor.lastrowid
            self.connection.commit()
            
            logger.info(f"项目创建成功: {project_id}")
            return project_id
            
        except Exception as e:
            logger.error(f"创建项目失败: {str(e)}")
            return None
        finally:
            self.disconnect()
    
    def set_current_project(self, project_id):
        """
        设置当前项目
        
        Args:
            project_id: 项目ID
            
        Returns:
            bool: 设置是否成功
        """
        try:
            if not self.connect():
                return False
            
            # 验证项目是否存在
            cursor = self.connection.cursor()
            cursor.execute('SELECT project_id FROM projects WHERE project_id = ?', (project_id,))
            project = cursor.fetchone()
            
            if project:
                self.current_project_id = project_id
                logger.info(f"当前项目已设置为: {project_id}")
                return True
            else:
                logger.error(f"项目不存在: {project_id}")
                return False
                
        except Exception as e:
            logger.error(f"设置当前项目失败: {str(e)}")
            return False
        finally:
            self.disconnect()
    
    def save_project_data(self, project_id, data_type, data):
        """
        保存项目数据
        
        Args:
            project_id: 项目ID
            data_type: 数据类型
            data: 要保存的数据
            
        Returns:
            bool: 保存是否成功
        """
        try:
            if not self.connect():
                return False
            
            cursor = self.connection.cursor()
            
            # 根据数据类型执行不同的保存逻辑
            if data_type == 'project_info':
                # 更新项目基本信息
                cursor.execute('''
                    UPDATE projects SET 
                    name = ?, location = ?, client = ?, modified_date = ?, description = ?
                    WHERE project_id = ?
                ''', (
                    data.get('name'),
                    data.get('location'),
                    data.get('client'),
                    datetime.now().isoformat(),
                    data.get('description'),
                    project_id
                ))
            
            elif data_type == 'drilling_data':
                # 保存钻孔数据
                for drill_data in data:
                    cursor.execute('''
                        INSERT OR REPLACE INTO drilling_data 
                        (id, project_id, drill_number, drill_name, x_coordinate, y_coordinate, ground_elevation, drill_depth)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        drill_data.get('id'),
                        project_id,
                        drill_data.get('drill_number'),
                        drill_data.get('drill_name'),
                        drill_data.get('x_coordinate'),
                        drill_data.get('y_coordinate'),
                        drill_data.get('ground_elevation'),
                        drill_data.get('drill_depth')
                    ))
            
            # 其他数据类型的保存逻辑可以在这里添加
            
            self.connection.commit()
            logger.info(f"项目数据保存成功: {data_type}")
            return True
            
        except Exception as e:
            logger.error(f"保存项目数据失败: {str(e)}")
            return False
        finally:
            self.disconnect()
    
    def get_project_data(self, project_id, data_type):
        """
        获取项目数据
        
        Args:
            project_id: 项目ID
            data_type: 数据类型
            
        Returns:
            object: 项目数据
        """
        try:
            if not self.connect():
                return None
            
            cursor = self.connection.cursor()
            
            if data_type == 'project_info':
                cursor.execute('SELECT * FROM projects WHERE project_id = ?', (project_id,))
                return dict(cursor.fetchone()) if cursor.fetchone() else None
            
            elif data_type == 'drilling_data':
                cursor.execute('SELECT * FROM drilling_data WHERE project_id = ?', (project_id,))
                return [dict(row) for row in cursor.fetchall()]
            
            # 其他数据类型的获取逻辑可以在这里添加
            
            return None
            
        except Exception as e:
            logger.error(f"获取项目数据失败: {str(e)}")
            return None
        finally:
            self.disconnect()
    
    def get_projects(self):
        """
        获取所有项目列表
        
        Returns:
            list: 项目列表
        """
        try:
            if not self.connect():
                return []
            
            cursor = self.connection.cursor()
            cursor.execute('SELECT project_id, project_number, name, location, created_date FROM projects ORDER BY created_date DESC')
            
            projects = []
            for row in cursor.fetchall():
                projects.append({
                    'project_id': row['project_id'],
                    'project_number': row['project_number'],
                    'name': row['name'],
                    'location': row['location'],
                    'created_date': row['created_date']
                })
            
            return projects
            
        except Exception as e:
            logger.error(f"获取项目列表失败: {str(e)}")
            return []
        finally:
            self.disconnect()
    
    def update_project(self, project_id, project_info):
        """
        更新项目信息
        
        Args:
            project_id: 项目ID
            project_info: 项目信息字典
            
        Returns:
            bool: 更新是否成功
        """
        try:
            if not self.connect():
                return False
            
            cursor = self.connection.cursor()
            cursor.execute('''
                UPDATE projects SET 
                project_number = ?, name = ?, location = ?, client = ?, modified_date = ?, description = ?
                WHERE id = ?
            ''', (
                project_info.get('project_number'),
                project_info.get('name'),
                project_info.get('location'),
                project_info.get('client'),
                datetime.now().isoformat(),
                project_info.get('description'),
                project_id
            ))
            
            self.connection.commit()
            logger.info(f"项目信息更新成功: {project_id}")
            return True
            
        except Exception as e:
            logger.error(f"更新项目信息失败: {str(e)}")
            return False
        finally:
            self.disconnect()