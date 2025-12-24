#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据库管理器模块
负责数据库连接和基础操作
"""

import sqlite3
import logging
import os
from typing import List, Dict, Any, Optional

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('db_manager')


class DatabaseManager:
    """
    数据库管理器类
    提供数据库连接和基础操作方法
    """
    
    def __init__(self, db_path: str = None):
        """
        初始化数据库管理器
        
        Args:
            db_path: 数据库文件路径
        """
        # 使用相对路径，确保兼容性
        if db_path:
            self.db_path = db_path
        else:
            # 获取当前脚本所在目录
            script_dir = os.path.dirname(os.path.abspath(__file__))
            # 构建相对路径到data目录
            self.db_path = "D:/1/Geotech/data/geot.db"
            # 标准化路径
            self.db_path = os.path.normpath(self.db_path)
        self.conn: Optional[sqlite3.Connection] = None
        self.cursor: Optional[sqlite3.Cursor] = None
        self.is_in_transaction = False
        
        # 检查表名
        self.TABLE_NAMES = {
            'projects': 'projects',  # 项目表
            'drilling_points': 'drilling_points',  # 钻孔点表
            'drilling_strata': 'drilling_strata',  # 钻孔地层表
            'standard_strata': 'standard_strata',  # 标准地层表
            'drill_data': 'drillings',  # 钻孔数据表（更新为新表）
            'layer_info': 'layer_info'   # 地层信息表（旧表，兼容）
        }
    
    def connect(self) -> bool:
        """
        连接到数据库
        
        Returns:
            bool: 连接是否成功
        """
        try:
            logger.info(f"准备连接数据库: {self.db_path}")
            # 确保数据库目录存在
            db_dir = os.path.dirname(self.db_path)
            if not os.path.exists(db_dir):
                logger.info(f"创建数据库目录: {db_dir}")
                os.makedirs(db_dir, exist_ok=True)
            else:
                logger.info(f"数据库目录已存在: {db_dir}")
            
            # 检查数据库文件是否存在
            if os.path.exists(self.db_path):
                logger.info(f"数据库文件已存在，大小: {os.path.getsize(self.db_path)} 字节")
            else:
                logger.info("数据库文件不存在，将创建新数据库")
            
            # 连接数据库，如果不存在则创建
            self.conn = sqlite3.connect(self.db_path)
            # 使用字典游标，方便操作
            self.conn.row_factory = sqlite3.Row
            self.cursor = self.conn.cursor()
            logger.info(f"成功连接到数据库: {self.db_path}")
            
            # 确保必要的表存在
            logger.info("正在检查/创建必要的表结构...")
            self._ensure_tables_exist()
            
            return True
        except Exception as e:
            logger.error(f"数据库连接失败: {str(e)}")
            self.conn = None
            self.cursor = None
            return False
    
    def is_connected(self) -> bool:
        """
        检查数据库连接状态
        
        Returns:
            bool: 连接是否成功
        """
        return self.conn is not None and self.cursor is not None
    
    def _ensure_tables_exist(self):
        """
        确保必要的表存在
        """
        try:
            # 首先创建projects表（如果不存在）
            self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                location TEXT,
                client TEXT,
                survey_stage TEXT CHECK(survey_stage IN ('初勘', '详勘', '施工勘察')),
                construction_unit TEXT,
                survey_unit TEXT,
                coordinate_system TEXT CHECK(coordinate_system IN ('北京54', '西安80', '2000国家大地坐标系')),
                elevation_system TEXT,
                responsible_person TEXT,
                survey_date TEXT,
                start_date TEXT,
                end_date TEXT,
                status TEXT DEFAULT '进行中',
                seismic_intensity TEXT,
                design_earthquake_acceleration TEXT,
                earthquake_group TEXT,
                site_category TEXT,
                climate_zone TEXT CHECK(climate_zone IN ('冻土区', '非冻土区', '湿陷性黄土区')),
                groundwater_type TEXT CHECK(groundwater_type IN ('上层滞水', '潜水', '承压水')),
                initial_water_level REAL,
                stable_water_depth REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by TEXT
            )
            """)
            logger.info("projects表检查/创建完成")
            
            # 更新项目表，确保有必要的列（兼容旧表）
            try:
                # 检查列是否存在
                self.cursor.execute("PRAGMA table_info(projects)")
                columns = [col[1] for col in self.cursor.fetchall()]
                
                # 检查并添加code字段
                if 'code' not in columns:
                    # 先添加普通列
                    self.cursor.execute("ALTER TABLE projects ADD COLUMN code TEXT")
                    logger.info("已为projects表添加code列")
                    
                    # 然后尝试添加UNIQUE约束
                    try:
                        self.cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_projects_code ON projects(code)")
                        logger.info("已为projects表的code列添加UNIQUE索引")
                    except Exception as e:
                        logger.warning(f"为code列添加UNIQUE约束失败: {str(e)}")
            except Exception as e:
                logger.error(f"更新项目表结构时出错: {str(e)}")
                # 忽略错误，继续执行
            
            # 创建drilling_points表
            self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS drilling_points (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                drill_code TEXT NOT NULL,
                depth REAL,
                soil_type TEXT,
                sample_id TEXT,
                responsible_person TEXT,
                created_at TIMESTAMP,
                updated_at TIMESTAMP,
                x_coordinate REAL,
                y_coordinate REAL,
                z_coordinate REAL,
                elevation REAL,
                point_type TEXT,
                start_date TIMESTAMP,
                end_date TIMESTAMP,
                FOREIGN KEY (project_id) REFERENCES projects(id)
            )
            """)
            logger.info("drilling_points表检查/创建完成")
            
            # 创建drilling_strata表
            self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS drilling_strata (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                drilling_point_id INTEGER NOT NULL,
                layer_name TEXT NOT NULL,
                top_depth REAL NOT NULL,
                bottom_depth REAL NOT NULL,
                thickness REAL,
                soil_type TEXT,
                description TEXT,
                FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id)
            )
            """)
            logger.info("drilling_strata表检查/创建完成")
            
            # 检查并添加stratum_order字段
            try:
                # 获取表结构
                self.cursor.execute("PRAGMA table_info(drilling_strata)")
                columns = self.cursor.fetchall()
                column_names = [column[1] for column in columns]
                
                # 检查stratum_order字段是否存在
                if 'stratum_order' not in column_names:
                    # 添加stratum_order字段
                    self.cursor.execute("ALTER TABLE drilling_strata ADD COLUMN stratum_order INTEGER NOT NULL DEFAULT 1")
                    logger.info("已为drilling_strata表添加stratum_order列")
            except Exception as e:
                logger.error(f"更新drilling_strata表结构时出错: {str(e)}")
                # 忽略错误，继续执行
            
            # 创建standard_strata表
            self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS standard_strata (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                stratum_code TEXT NOT NULL UNIQUE,
                stratum_name TEXT NOT NULL,
                color TEXT,
                state TEXT,
                clay_content REAL,
                sand_content REAL,
                gravel_content REAL,
                genesis_type TEXT,
                special_properties TEXT,
                description_template TEXT,
                region TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """)
            logger.info("standard_strata表检查/创建完成")
            
            # 创建角色表
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS roles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    permissions TEXT NOT NULL
                )
            ''')
            
            # 为角色表添加索引
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_roles_name ON roles (name)')
            logger.info("roles表检查/创建完成")
            
            # 创建用户表
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE,
                    password TEXT NOT NULL,
                    role_id INTEGER,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    last_login TEXT,
                    FOREIGN KEY (role_id) REFERENCES roles (id)
                )
            ''')
            
            # 为用户表添加索引
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_username ON users (username)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_role_id ON users (role_id)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_created_at ON users (created_at)')
            logger.info("users表检查/创建完成")
            
            # 创建用户操作日志表
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS user_operation_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    username TEXT NOT NULL,
                    operation_type TEXT NOT NULL,
                    resource_type TEXT NOT NULL,
                    resource_id TEXT,
                    operation_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    ip_address TEXT,
                    client_info TEXT,
                    success BOOLEAN DEFAULT TRUE,
                    details TEXT,
                    error_message TEXT,
                    execution_time REAL,
                    transaction_id TEXT,
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            ''')
            
            # 为日志表添加索引
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_logs_user_id ON user_operation_logs (user_id)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_logs_username ON user_operation_logs (username)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_logs_operation_type ON user_operation_logs (operation_type)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_logs_operation_time ON user_operation_logs (operation_time)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_logs_resource_type ON user_operation_logs (resource_type)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_logs_success ON user_operation_logs (success)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_logs_transaction_id ON user_operation_logs (transaction_id)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_logs_combined ON user_operation_logs (operation_time, user_id, operation_type)')
            logger.info("user_operation_logs表检查/创建完成")
            
            # 创建操作日志表
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    action TEXT NOT NULL,
                    table_name TEXT,
                    record_id INTEGER,
                    timestamp TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    details TEXT,
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            ''')
            
            # 为日志表添加索引
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_audit_user_id ON audit_logs (user_id)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_audit_action ON audit_logs (action)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_audit_table_record ON audit_logs (table_name, record_id)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_logs (timestamp)')
            logger.info("audit_logs表检查/创建完成")
            
            # 检查角色表是否为空
            self.cursor.execute("SELECT COUNT(*) FROM roles")
            if self.cursor.fetchone()[0] == 0:
                # 插入默认角色
                self.cursor.execute('''
                    INSERT INTO roles (name, permissions)
                    VALUES 
                    ('管理员', 'all'),
                    ('编辑', 'read,write'),
                    ('查看', 'read')
                ''')
                logger.info("插入默认角色成功")
            
            # 检查用户表是否为空
            self.cursor.execute("SELECT COUNT(*) FROM users")
            if self.cursor.fetchone()[0] == 0:
                # 插入默认管理员用户 (密码: admin123)
                self.cursor.execute('''
                    INSERT INTO users (username, password, role_id, created_at)
                    VALUES ('admin', 'admin123', 1, CURRENT_TIMESTAMP)
                ''')
                logger.info("插入默认管理员用户成功")
            
            # 创建drillings表
            self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS drillings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                drill_code TEXT NOT NULL UNIQUE,
                drill_name TEXT,
                x_coordinate REAL,
                y_coordinate REAL,
                elevation REAL,
                depth REAL,
                diameter REAL,
                drilling_method TEXT,
                start_date TIMESTAMP,
                end_date TIMESTAMP,
                status TEXT,
                responsible_person TEXT,
                description TEXT,
                soil_type TEXT,
                max_layer_depth REAL,
                water_level REAL,
                created_at TIMESTAMP,
                updated_at TIMESTAMP,
                FOREIGN KEY (project_id) REFERENCES projects(id)
            )
            """)
            logger.info("drillings表检查/创建完成")
            
            # 创建strata表
            self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS strata (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                drill_id INTEGER NOT NULL,
                layer_name TEXT NOT NULL,
                top_depth REAL NOT NULL,
                bottom_depth REAL NOT NULL,
                thickness REAL,
                soil_type TEXT,
                description TEXT,
                FOREIGN KEY (drill_id) REFERENCES drillings(id)
            )
            """)
            logger.info("strata表检查/创建完成")
            
            # 创建field_tests表
            self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS field_tests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                drill_id INTEGER NOT NULL,
                test_type TEXT NOT NULL,
                test_depth REAL NOT NULL,
                test_result TEXT,
                test_date TIMESTAMP,
                operator TEXT,
                FOREIGN KEY (drill_id) REFERENCES drillings(id)
            )
            """)
            logger.info("field_tests表检查/创建完成")
            
            # 创建lab_tests表
            self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS lab_tests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                drill_id INTEGER NOT NULL,
                test_type TEXT NOT NULL,
                sample_depth REAL NOT NULL,
                sample_type TEXT,
                test_result TEXT,
                test_date TIMESTAMP,
                lab_number TEXT,
                FOREIGN KEY (drill_id) REFERENCES drillings(id)
            )
            """)
            logger.info("lab_tests表检查/创建完成")
            
            # 创建plans表
            self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                plan_name TEXT NOT NULL,
                plan_type TEXT,
                plan_content TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by TEXT,
                FOREIGN KEY (project_id) REFERENCES projects(id)
            )
            """)
            logger.info("plans表检查/创建完成")
            
            # 创建reports表
            self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                report_name TEXT NOT NULL,
                report_type TEXT,
                report_content TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by TEXT,
                FOREIGN KEY (project_id) REFERENCES projects(id)
            )
            """)
            logger.info("reports表检查/创建完成")
            
            # 创建configurations表
            self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS configurations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                config_key TEXT NOT NULL UNIQUE,
                config_value TEXT,
                description TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """)
            logger.info("configurations表检查/创建完成")
            
            # 创建stratum_connections表，用于存储地层连线数据
            self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS stratum_connections (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER NOT NULL,
        profile_id INTEGER NOT NULL,
        stratum_id TEXT NOT NULL,
        stratum2_id TEXT,
        stratum_order INTEGER NOT NULL DEFAULT 1,
        stratum_order2 INTEGER NOT NULL DEFAULT 1,
        drill_from_id TEXT NOT NULL,
        drill_to_id TEXT,
        from_type TEXT NOT NULL,
        to_type TEXT,
        connection_type TEXT NOT NULL,
        is_auto INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
            """)
            logger.info("stratum_connections表检查/创建完成")
            
            # 检查并添加缺失字段
            try:
                # 获取表结构
                self.cursor.execute("PRAGMA table_info(stratum_connections)")
                columns = self.cursor.fetchall()
                column_names = [column[1] for column in columns]
                
                # 检查stratum_order2字段是否存在
                if 'stratum_order2' not in column_names:
                    # 添加stratum_order2字段
                    self.cursor.execute("ALTER TABLE stratum_connections ADD COLUMN stratum_order2 INTEGER NOT NULL DEFAULT 1")
                    logger.info("已为stratum_connections表添加stratum_order2列")
                
                # 检查stratum2_id字段是否存在
                if 'stratum2_id' not in column_names:
                    # 添加stratum2_id字段
                    self.cursor.execute("ALTER TABLE stratum_connections ADD COLUMN stratum2_id TEXT")
                    logger.info("已为stratum_connections表添加stratum2_id列")
            except Exception as e:
                logger.error(f"更新stratum_connections表结构时出错: {str(e)}")
                # 忽略错误，继续执行
            
            self.conn.commit()
        except Exception as e:
            logger.error(f"创建数据库结构失败: {str(e)}")
            self.conn.rollback()
    
    def disconnect(self):
        """
        断开数据库连接
        """
        try:
            if self.conn:
                self.conn.close()
                self.conn = None
                self.cursor = None
                logger.info("数据库连接已关闭")
        except Exception as e:
            logger.error(f"关闭数据库连接时出错: {str(e)}")
    
    def execute_query(self, query: str, params: tuple = None) -> Optional[List[Dict[str, Any]]]:
        """
        执行查询SQL
        
        Args:
            query: SQL查询语句
            params: 查询参数
            
        Returns:
            List[Dict[str, Any]]: 查询结果列表，每个元素是字典形式的行数据
        """
        try:
            if not self.cursor:
                logger.error("数据库未连接")
                return None
            
            if params:
                self.cursor.execute(query, params)
            else:
                self.cursor.execute(query)
            
            # 获取查询结果
            results = []
            for row in self.cursor.fetchall():
                # 将sqlite3.Row转换为字典
                results.append(dict(row))
            
            logger.info(f"查询执行成功，返回 {len(results)} 条记录")
            return results
        except Exception as e:
            logger.error(f"查询执行失败: {str(e)}")
            logger.error(f"SQL: {query}")
            logger.error(f"Params: {params}")
            return None
    
    def execute_update(self, query: str, params: tuple = None) -> bool:
        """
        执行更新SQL（INSERT, UPDATE, DELETE）
        
        Args:
            query: SQL语句
            params: 参数
            
        Returns:
            bool: 操作是否成功
        """
        try:
            # 检查连接状态
            if not self.conn or not self.cursor:
                logger.error("数据库未连接，尝试重新连接")
                if not self.connect():
                    logger.error("重新连接数据库失败")
                    return False
            
            # 执行SQL
            if params:
                logger.debug(f"执行SQL: {query}, 参数: {params}")
                self.cursor.execute(query, params)
            else:
                logger.debug(f"执行SQL: {query}")
                self.cursor.execute(query)
            
            # 提交事务
            self.conn.commit()
            logger.info(f"更新执行成功，影响行数: {self.cursor.rowcount}")
            return True
        except sqlite3.OperationalError as e:
            logger.error(f"数据库操作错误: {str(e)}")
            logger.error(f"SQL: {query}")
            logger.error(f"Params: {params}")
            # 连接可能已断开，尝试重新连接
            self.conn = None
            self.cursor = None
            return False
        except sqlite3.IntegrityError as e:
            logger.error(f"数据库完整性错误: {str(e)}")
            logger.error(f"SQL: {query}")
            logger.error(f"Params: {params}")
            if self.conn:
                self.conn.rollback()
            return False
        except Exception as e:
            logger.error(f"更新执行失败: {str(e)}")
            logger.error(f"SQL: {query}")
            logger.error(f"Params: {params}")
            # 发生错误时回滚事务
            if self.conn:
                self.conn.rollback()
            # 连接可能已损坏，重置连接
            self.conn = None
            self.cursor = None
            return False
    
    def get_tables(self) -> List[str]:
        """
        获取数据库中所有表名
        
        Returns:
            List[str]: 表名列表
        """
        query = """SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"""
        results = self.execute_query(query)
        if results:
            return [row['name'] for row in results]
        return []
    
    def get_table_structure(self, table_name: str) -> List[Dict[str, Any]]:
        """
        获取表结构
        
        Args:
            table_name: 表名
            
        Returns:
            List[Dict[str, Any]]: 表结构信息
        """
        query = f"PRAGMA table_info({table_name})"
        return self.execute_query(query)
    
    # 钻孔数据相关方法
    def get_all_drilling_data(self, project_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        获取所有钻孔数据
        
        Args:
            project_id: 项目ID，可选，如果提供则只返回该项目的数据
            
        Returns:
            List[Dict[str, Any]]: 钻孔数据列表
        """
        if project_id:
            query = f"SELECT * FROM {self.TABLE_NAMES['drill_data']} WHERE project_id = ? ORDER BY drill_code"
            return self.execute_query(query, (project_id,))
        else:
            query = f"SELECT * FROM {self.TABLE_NAMES['drill_data']} ORDER BY drill_code"
            return self.execute_query(query)
    
    def get_drilling_by_code(self, drill_code: str) -> Optional[Dict[str, Any]]:
        """
        根据钻孔编号获取钻孔数据
        
        Args:
            drill_code: 钻孔编号
            
        Returns:
            Dict[str, Any]: 钻孔数据字典
        """
        query = f"SELECT * FROM {self.TABLE_NAMES['drill_data']} WHERE drill_code = ?"
        results = self.execute_query(query, (drill_code,))
        return results[0] if results else None
    
    def add_drilling_data(self, drilling_data: Dict[str, Any]) -> bool:
        """
        添加钻孔数据
        
        Args:
            drilling_data: 钻孔数据字典
            
        Returns:
            bool: 添加是否成功
        """
        # 构建字段名和占位符
        fields = ', '.join(drilling_data.keys())
        placeholders = ', '.join(['?' for _ in drilling_data.keys()])
        
        query = f"INSERT INTO {self.TABLE_NAMES['drill_data']} ({fields}) VALUES ({placeholders})"
        return self.execute_update(query, tuple(drilling_data.values()))
    
    def update_drilling_data(self, drill_code: str, drilling_data: Dict[str, Any]) -> bool:
        """
        更新钻孔数据
        
        Args:
            drill_code: 钻孔编号
            drilling_data: 要更新的字段和值
            
        Returns:
            bool: 更新是否成功
        """
        # 构建更新字段和值
        update_fields = ', '.join([f"{key} = ?" for key in drilling_data.keys()])
        
        query = f"UPDATE {self.TABLE_NAMES['drill_data']} SET {update_fields} WHERE drill_code = ?"
        params = tuple(list(drilling_data.values()) + [drill_code])
        
        return self.execute_update(query, params)
    
    def delete_drilling_data(self, drill_code: str) -> bool:
        """
        删除钻孔数据
        
        Args:
            drill_code: 钻孔编号
            
        Returns:
            bool: 删除是否成功
        """
        query = f"DELETE FROM {self.TABLE_NAMES['drill_data']} WHERE drill_code = ?"
        return self.execute_update(query, (drill_code,))
    
    # 地层信息相关方法
    def get_layers_by_drilling(self, drilling_id: int) -> List[Dict[str, Any]]:
        """
        获取指定钻孔的所有地层信息
        
        Args:
            drilling_id: 钻孔ID
            
        Returns:
            List[Dict[str, Any]]: 地层信息列表
        """
        query = f"SELECT * FROM {self.TABLE_NAMES['layer_info']} WHERE drilling_id = ? ORDER BY top_depth"
        return self.execute_query(query, (drilling_id,))
    
    def add_layer_info(self, layer_data: Dict[str, Any]) -> bool:
        """
        添加地层信息
        
        Args:
            layer_data: 地层数据字典
            
        Returns:
            bool: 添加是否成功
        """
        fields = ', '.join(layer_data.keys())
        placeholders = ', '.join(['?' for _ in layer_data.keys()])
        
        query = f"INSERT INTO {self.TABLE_NAMES['layer_info']} ({fields}) VALUES ({placeholders})"
        return self.execute_update(query, tuple(layer_data.values()))
    
    def update_layer_info(self, layer_id: int, layer_data: Dict[str, Any]) -> bool:
        """
        更新地层信息
        
        Args:
            layer_id: 地层ID
            layer_data: 要更新的字段和值
            
        Returns:
            bool: 更新是否成功
        """
        update_fields = ', '.join([f"{key} = ?" for key in layer_data.keys()])
        
        query = f"UPDATE {self.TABLE_NAMES['layer_info']} SET {update_fields} WHERE id = ?"
        params = tuple(list(layer_data.values()) + [layer_id])
        
        return self.execute_update(query, params)
    
    def delete_layer_info(self, layer_id: int) -> bool:
        """
        删除地层信息
        
        Args:
            layer_id: 地层ID
            
        Returns:
            bool: 删除是否成功
        """
        query = f"DELETE FROM {self.TABLE_NAMES['layer_info']} WHERE id = ?"
        return self.execute_update(query, (layer_id,))
    
    # 事务管理方法
    def begin_transaction(self):
        """
        开始事务
        """
        try:
            if self.conn:
                # 检查是否已经在事务中
                if self.is_in_transaction:
                    logger.info("已经在事务中，跳过BEGIN TRANSACTION")
                    return
                
                self.conn.isolation_level = None  # 禁用自动提交
                self.cursor.execute("BEGIN TRANSACTION")
                self.is_in_transaction = True
                logger.info("事务已开始")
        except Exception as e:
            logger.error(f"开始事务失败: {str(e)}")
    
    def commit_transaction(self):
        """
        提交事务
        """
        try:
            if self.conn:
                # 检查是否在事务中
                if not self.is_in_transaction:
                    logger.info("不在事务中，跳过COMMIT")
                    return
                
                self.cursor.execute("COMMIT")
                self.conn.isolation_level = ''  # 恢复默认隔离级别
                self.is_in_transaction = False
                logger.info("事务已提交")
        except Exception as e:
            logger.error(f"提交事务失败: {str(e)}")
            self.is_in_transaction = False

    def rollback_transaction(self):
        """
        回滚事务
        """
        try:
            if self.conn:
                # 检查是否在事务中
                if not self.is_in_transaction:
                    logger.info("不在事务中，跳过ROLLBACK")
                    return
                
                self.cursor.execute("ROLLBACK")
                self.conn.isolation_level = ''  # 恢复默认隔离级别
                self.is_in_transaction = False
                logger.info("事务已回滚")
        except Exception as e:
            logger.error(f"回滚事务失败: {str(e)}")
            self.is_in_transaction = False
    
    # 项目相关方法
    def get_all_projects(self) -> List[Dict[str, Any]]:
        """
        获取所有项目
        
        Returns:
            List[Dict[str, Any]]: 项目列表
        """
        query = f"SELECT * FROM {self.TABLE_NAMES['projects']} ORDER BY project_id"
        return self.execute_query(query)
    
    def get_project_by_id(self, project_id: int) -> Optional[Dict[str, Any]]:
        """
        根据ID获取项目
        
        Args:
            project_id: 项目ID
            
        Returns:
            Dict[str, Any]: 项目数据
        """
        query = f"SELECT * FROM {self.TABLE_NAMES['projects']} WHERE project_id = ?"
        results = self.execute_query(query, (project_id,))
        return results[0] if results else None
    
    def add_project(self, project_data: Dict[str, Any]) -> Optional[int]:
        """
        添加项目
        
        Args:
            project_data: 项目数据
            
        Returns:
            int: 新添加的项目ID
        """
        try:
            # 开始事务
            self.begin_transaction()
            
            # 向project表插入数据
            fields = ', '.join(project_data.keys())
            placeholders = ', '.join(['?' for _ in project_data.keys()])
            
            query = f"INSERT INTO {self.TABLE_NAMES['projects']} ({fields}) VALUES ({placeholders})"
            if self.execute_update(query, tuple(project_data.values())):
                # 获取刚插入的ID
                if self.cursor:
                    self.cursor.execute("SELECT last_insert_rowid()")
                    result = self.cursor.fetchone()
                    if result:
                        project_id = result[0]
                        
                        # 确保project_info表存在
                        try:
                            self.cursor.execute("""
                            CREATE TABLE IF NOT EXISTS project_info (
                                id INTEGER PRIMARY KEY AUTOINCREMENT,
                                project_id INTEGER NOT NULL,
                                code TEXT,
                                name TEXT,
                                manager TEXT,
                                location TEXT,
                                client TEXT,
                                survey_unit TEXT,
                                description TEXT,
                                status TEXT,
                                FOREIGN KEY (project_id) REFERENCES projects(project_id)
                            )
                            """)
                            logger.info("project_info表检查/创建完成")
                        except Exception as table_e:
                            logger.warning(f"检查/创建project_info表失败: {str(table_e)}")
                        
                        # 同时向project_info表插入数据
                        # 提取项目基本信息用于project_info表
                        project_info_data = {
                            'project_id': project_id,
                            'code': project_data.get('code', ''),
                            'name': project_data.get('name', ''),
                            'manager': project_data.get('responsible_person', '') or project_data.get('manager', ''),
                            'location': project_data.get('location', ''),
                            'client': project_data.get('client', ''),
                            'survey_unit': project_data.get('survey_unit', ''),
                            'description': project_data.get('description', ''),
                            'status': project_data.get('status', '进行中')
                        }
                        
                        # 构建project_info插入语句
                        info_fields = ', '.join(project_info_data.keys())
                        info_placeholders = ', '.join(['?' for _ in project_info_data.keys()])
                        info_query = f"INSERT INTO project_info ({info_fields}) VALUES ({info_placeholders})"
                        
                        # 执行project_info插入
                        try:
                            self.execute_update(info_query, tuple(project_info_data.values()))
                        except Exception as info_e:
                            logger.warning(f"向project_info表插入数据失败: {str(info_e)}")
                            # 继续执行，不回滚主事务
                        
                        # 提交事务
                        self.commit_transaction()
                        return project_id
                    else:
                        logger.error("获取新插入项目ID失败: 未找到结果")
                else:
                    logger.error("获取新插入项目ID失败: 游标不存在")
            
            # 回滚事务
            self.rollback_transaction()
            return None
        except Exception as e:
            logger.error(f"添加项目失败: {str(e)}")
            # 确保回滚事务
            try:
                self.rollback_transaction()
            except:
                pass
            return None
    
    def update_project(self, project_id: int, project_data: Dict[str, Any]) -> bool:
        """
        更新项目
        
        Args:
            project_id: 项目ID
            project_data: 要更新的字段和值
            
        Returns:
            bool: 更新是否成功
        """
        update_fields = ', '.join([f"{key} = ?" for key in project_data.keys()])
        
        query = f"UPDATE {self.TABLE_NAMES['projects']} SET {update_fields} WHERE project_id = ?"
        params = tuple(list(project_data.values()) + [project_id])
        
        return self.execute_update(query, params)
    
    def delete_project(self, project_id: int) -> bool:
        """
        删除项目
        
        Args:
            project_id: 项目ID
            
        Returns:
            bool: 删除是否成功
        """
        query = f"DELETE FROM {self.TABLE_NAMES['projects']} WHERE project_id = ?"
        return self.execute_update(query, (project_id,))
    
    # 钻孔点相关方法
    def get_drilling_points_by_project(self, project_id: int) -> List[Dict[str, Any]]:
        """
        获取项目的所有钻孔点
        
        Args:
            project_id: 项目ID
            
        Returns:
            List[Dict[str, Any]]: 钻孔点列表
        """
        query = f"SELECT * FROM {self.TABLE_NAMES['drilling_points']} WHERE project_id = ?"
        return self.execute_query(query, (project_id,))


# 示例用法
if __name__ == "__main__":
    # 创建数据库管理器实例
    db_manager = DatabaseManager()
    
    # 连接数据库
    if db_manager.connect():
        try:
            # 获取所有表
            tables = db_manager.get_tables()
            print(f"数据库中的表: {tables}")
            
            # 查看表结构
            for table in tables:
                print(f"\n{table} 表结构:")
                structure = db_manager.get_table_structure(table)
                for col in structure:
                    print(f"  {col['name']} ({col['type']}) - NOT NULL: {bool(col['notnull'])}")
            
            # 获取钻孔数据示例
            drill_data = db_manager.get_all_drilling_data()
            print(f"\n钻孔数据数量: {len(drill_data)}")
            if drill_data:
                print(f"第一个钻孔数据: {drill_data[0]['drill_code']}")
                
                # 获取该钻孔的地层信息
                drill_id = drill_data[0]['id']
                layers = db_manager.get_layers_by_drilling(drill_id)
                print(f"该钻孔的地层数量: {len(layers)}")
        finally:
            # 断开连接
            db_manager.disconnect()
    else:
        print("无法连接到数据库")