#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
db_manager.py
数据库管理器
处理数据库连接、查询和事务管理
"""

import os
import sqlite3
import json
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional

# 配置日志
logger = logging.getLogger('database_manager')

# 导入错误处理模块
from ..utils.error_handler import (
    DatabaseError, ValidationError,
    handle_db_error, global_error_handler
)


class DatabaseManager:
    """
    数据库管理器类
    负责数据库连接、查询执行和事务管理
    """
    
    def __init__(self, db_path: str = None):
        """
        初始化数据库管理器
        
        Args:
            db_path: 数据库文件路径，如果为None则使用默认路径
        """
        # 数据库连接对象
        self.conn: Optional[sqlite3.Connection] = None
        
        # 数据库游标
        self.cursor: Optional[sqlite3.Cursor] = None
        
        # 直接使用绝对路径，确保所有代码使用相同的数据库文件位置
        self.db_path = "D:/1/Geotech/data/geot.db"
        
        # 连接状态
        self.is_connected = False
        
        # 事务状态
        self.is_in_transaction = False
        
        # 错误处理器
        self.error_handler = global_error_handler
    
    @handle_db_error
    def connect(self) -> bool:
        """
        连接到数据库
        
        Returns:
            bool: 连接是否成功
        """
        try:
            # 确保数据目录存在
            try:
                os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            except OSError as e:
                raise DatabaseError(f"创建数据目录失败: {str(e)}", file_path=self.db_path)
            
            # 连接到SQLite数据库
            # 去掉detect_types参数，避免时间戳转换错误
            self.conn = sqlite3.connect(
                self.db_path, 
                check_same_thread=False  # 允许在不同线程中使用同一连接
            )
            
            # 设置行工厂，使结果以字典形式返回
            self.conn.row_factory = sqlite3.Row
            
            # 创建游标
            self.cursor = self.conn.cursor()
            
            # 先设置连接状态为True，避免execute_query中的验证失败
            self.is_connected = True
            
            try:
                # 启用外键约束
                self.execute_query("PRAGMA foreign_keys = ON;")
                
                # 检查并创建所需的表
                self._create_tables_if_not_exist()
                
                # 验证表是否创建成功
                try:
                    tables = self.get_tables()
                    if isinstance(tables, list):
                        logger.info(f"数据库表创建完成，当前表数量: {len(tables)}")
                    else:
                        logger.warning("获取表列表失败，但连接已建立")
                except Exception as e:
                    logger.warning(f"获取表列表时出错: {e}")
                    # 继续连接，不因为表列表获取失败而中断连接
            except Exception as e:
                # 如果后续操作失败，重置连接状态
                self.is_connected = False
                self.conn = None
                self.cursor = None
                raise
            self.error_handler.log_error(f"成功连接到数据库: {self.db_path}", "Database")
            return True
            
        except sqlite3.Error as e:
            self.is_connected = False
            raise DatabaseError(f"数据库连接错误: {str(e)}", file_path=self.db_path)
        except Exception as e:
            self.is_connected = False
            if not isinstance(e, DatabaseError):
                raise DatabaseError(f"数据库连接异常: {str(e)}")
            raise
    
    def disconnect(self) -> bool:
        """
        断开数据库连接
        
        Returns:
            bool: 断开是否成功
        """
        try:
            if self.conn:
                self.conn.close()
                self.conn = None
                self.cursor = None
            
            self.is_connected = False
            # 直接打印日志，避免使用可能已经失效的error_handler
            print(f"[Database] INFO: 数据库连接已断开")
            return True
            
        except Exception as e:
            # 断开连接失败不应该阻止程序退出
            print(f"[Database] WARNING: 数据库断开时出现警告: {str(e)}")
            return False
    
    def _validate_connection(self):
        """
        验证数据库连接状态
        
        Raises:
            DatabaseError: 如果连接无效
        """
        if not self.is_connected or not self.cursor or not self.conn:
            # 尝试重新连接
            logger.warning("检测到数据库连接无效，尝试重新连接...")
            try:
                self.connect()
            except Exception as e:
                logger.error(f"重新连接数据库失败: {str(e)}")
                raise DatabaseError("数据库连接无效，请重新连接")
    
    @handle_db_error
    def execute_query(self, query: str, params: tuple = None) -> List[Dict[str, Any]]:
        """
        执行SQL查询
        
        Args:
            query: SQL查询语句
            params: 查询参数
            
        Returns:
            List[Dict[str, Any]]: 查询结果列表
            
        Raises:
            DatabaseError: 查询执行失败时抛出
        """
        try:
            # 验证连接
            self._validate_connection()
            
            # 执行查询
            if params:
                self.cursor.execute(query, params)
            else:
                self.cursor.execute(query)
            
            # 获取结果
            results = []
            for row in self.cursor.fetchall():
                results.append(dict(row))
            
            return results
            
        except DatabaseError:
            # 重新抛出数据库错误
            raise
        except sqlite3.Error as e:
            raise DatabaseError(
                f"SQL查询错误: {str(e)}",
                details=f"查询语句: {query}\n查询参数: {params}"
            )
        except Exception as e:
            raise DatabaseError(
                f"查询执行异常: {str(e)}",
                details=f"查询语句: {query}\n查询参数: {params}"
            )
    
    @handle_db_error
    def execute_update(self, query: str, params: tuple = None) -> int:
        """
        执行更新操作（INSERT, UPDATE, DELETE）
        
        Args:
            query: SQL更新语句
            params: 查询参数
            
        Returns:
            int: 受影响的行数
            
        Raises:
            DatabaseError: 更新执行失败时抛出
        """
        try:
            # 验证连接
            self._validate_connection()
            
            # 执行更新
            if params:
                self.cursor.execute(query, params)
            else:
                self.cursor.execute(query)
            
            # 提交事务
            self.conn.commit()
            
            # 返回受影响的行数
            return self.cursor.rowcount
            
        except DatabaseError:
            # 重新抛出数据库错误
            raise
        except sqlite3.Error as e:
            # 回滚事务
            if self.conn:
                try:
                    self.conn.rollback()
                except:
                    pass
            
            raise DatabaseError(
                f"SQL更新错误: {str(e)}",
                details=f"更新语句: {query}\n更新参数: {params}"
            )
        except Exception as e:
            # 回滚事务
            if self.conn:
                try:
                    self.conn.rollback()
                except:
                    pass
            
            raise DatabaseError(
                f"更新执行异常: {str(e)}",
                details=f"更新语句: {query}\n更新参数: {params}"
            )
    
    @handle_db_error
    def begin_transaction(self) -> bool:
        """
        开始事务
        
        Returns:
            bool: 是否成功
            
        Raises:
            DatabaseError: 开始事务失败时抛出
        """
        try:
            # 验证连接
            self._validate_connection()
            
            # 检查是否已经在事务中
            if self.is_in_transaction:
                logger.info("已经在事务中，跳过BEGIN TRANSACTION")
                return True
            
            self.execute_query("BEGIN TRANSACTION;")
            self.is_in_transaction = True
            logger.info("事务开始成功")
            return True
            
        except Exception as e:
            raise DatabaseError(f"开始事务错误: {str(e)}")
    
    @handle_db_error
    def commit_transaction(self) -> bool:
        """
        提交事务
        
        Returns:
            bool: 是否成功
            
        Raises:
            DatabaseError: 提交事务失败时抛出
        """
        try:
            # 验证连接
            self._validate_connection()
            
            # 检查是否在事务中
            if not self.is_in_transaction:
                logger.info("不在事务中，跳过COMMIT")
                return True
            
            self.conn.commit()
            self.is_in_transaction = False
            logger.info("事务提交成功")
            return True
            
        except Exception as e:
            raise DatabaseError(f"提交事务错误: {str(e)}")
    
    @handle_db_error
    def rollback_transaction(self) -> bool:
        """
        回滚事务
        
        Returns:
            bool: 是否成功
            
        Raises:
            DatabaseError: 回滚事务失败时抛出
        """
        try:
            # 验证连接
            self._validate_connection()
            
            # 检查是否在事务中
            if not self.is_in_transaction:
                logger.info("不在事务中，跳过ROLLBACK")
                return True
            
            self.conn.rollback()
            self.is_in_transaction = False
            logger.info("事务回滚成功")
            return True
            
        except Exception as e:
            raise DatabaseError(f"回滚事务错误: {str(e)}")
    
    @handle_db_error
    def get_tables(self) -> List[str]:
        """
        获取数据库中的所有表名
        
        Returns:
            List[str]: 表名列表
            
        Raises:
            DatabaseError: 查询失败时抛出
        """
        try:
            query = """
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name NOT LIKE 'sqlite_%'
            """
            results = self.execute_query(query)
            return [row['name'] for row in results]
            
        except Exception as e:
            raise DatabaseError(f"获取表列表错误: {str(e)}")
    
    @handle_db_error
    def get_table_structure(self, table_name: str) -> List[Dict[str, Any]]:
        """
        获取表的结构
        
        Args:
            table_name: 表名
            
        Returns:
            List[Dict[str, Any]]: 表结构信息列表
            
        Raises:
            DatabaseError: 查询失败时抛出
            ValidationError: 表名无效时抛出
        """
        try:
            # 验证表名（防止SQL注入）
            if not table_name or not isinstance(table_name, str) or ';' in table_name:
                raise ValidationError(f"无效的表名: {table_name}")
            
            query = f"PRAGMA table_info({table_name});"
            return self.execute_query(query)
            
        except ValidationError:
            # 重新抛出验证错误
            raise
        except Exception as e:
            raise DatabaseError(f"获取表结构错误: {str(e)}")
    
    def _save_project_info(self, project_id, project_info):
        """
        保存项目详细信息到project_info表
        
        Args:
            project_id: 项目ID
            project_info: 项目详细信息字典
        """
        try:
            # 检查是否已存在项目信息
            existing = self.execute_query(
                "SELECT id FROM project_info WHERE project_id = ?",
                (project_id,)
            )
            
            current_time = datetime.now().isoformat()
            
            # 准备项目信息数据
            project_name = project_info.get('project_name', '') or project_info.get('name', '')
            project_code = project_info.get('project_code', '') or project_info.get('code', '')
            
            if existing:
                # 更新现有项目信息
                query = """
                    UPDATE project_info SET 
                    name = ?, code = ?, description = ?, location = ?,
                    survey_stage = ?, construction_unit = ?, survey_unit = ?,
                    coordinate_system = ?, elevation_system = ?, responsible_person = ?,
                    updated_at = ?
                    WHERE project_id = ?
                """
                params = (
                    project_name,
                    project_code,
                    project_info.get('description', ''),
                    project_info.get('location', ''),
                    project_info.get('survey_stage', ''),
                    project_info.get('construction_unit', ''),
                    project_info.get('survey_unit', ''),
                    project_info.get('coordinate_system', ''),
                    project_info.get('elevation_system', ''),
                    project_info.get('responsible_person', '') or project_info.get('manager', ''),
                    current_time,
                    project_id
                )
            else:
                # 插入新项目信息
                query = """
                    INSERT INTO project_info (
                    project_id, name, code, description, location,
                    survey_stage, construction_unit, survey_unit,
                    coordinate_system, elevation_system, responsible_person,
                    created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """
                params = (
                    project_id,
                    project_name,
                    project_code,
                    project_info.get('description', ''),
                    project_info.get('location', ''),
                    project_info.get('survey_stage', ''),
                    project_info.get('construction_unit', ''),
                    project_info.get('survey_unit', ''),
                    project_info.get('coordinate_system', ''),
                    project_info.get('elevation_system', ''),
                    project_info.get('responsible_person', '') or project_info.get('manager', ''),
                    current_time,
                    current_time
                )
            
            self.execute_update(query, params)
            logger.info(f"项目详细信息保存成功: 项目ID {project_id}")
            
        except Exception as e:
            logger.error(f"保存项目详细信息失败: {str(e)}")
            # 不抛出异常，避免影响主流程
            pass
    
    def _create_tables_if_not_exist(self):
        """
        检查并创建所需的表
        
        Raises:
            DatabaseError: 创建表失败时抛出
        """
        try:
            # 创建项目表（单独执行每个CREATE TABLE语句）
            self.execute_update("""
                CREATE TABLE IF NOT EXISTS projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    code TEXT NOT NULL,
                    location TEXT,
                    description TEXT,
                    start_date DATE,
                    end_date DATE,
                    survey_stage TEXT,
                    construction_unit TEXT,
                    survey_unit TEXT,
                    coordinate_system TEXT,
                    elevation_system TEXT,
                    responsible_person TEXT,
                    created_by TEXT DEFAULT 'system',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(code)
                )
            """)
            logger.info("项目表projects创建或验证成功")
            
            # 创建项目信息表
            self.execute_update("""
                CREATE TABLE IF NOT EXISTS project_info (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER NOT NULL,
                    name TEXT,
                    code TEXT,
                    description TEXT,
                    location TEXT,
                    survey_stage TEXT,
                    construction_unit TEXT,
                    survey_unit TEXT,
                    coordinate_system TEXT,
                    elevation_system TEXT,
                    responsible_person TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
                )
            """)
            logger.info("项目信息表project_info创建或验证成功")
            
            # 创建勘探点表（合并了drillings和drilling_data表的所有字段）
            self.execute_update("""
                CREATE TABLE IF NOT EXISTS drilling_points (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER NOT NULL,
                    point_code TEXT NOT NULL,                    -- 勘探点编号
                    point_type TEXT NOT NULL DEFAULT '钻孔',     -- 勘探点类型
                    x_coordinate REAL NOT NULL,                  -- X坐标
                    y_coordinate REAL NOT NULL,                  -- Y坐标
                    elevation REAL NOT NULL,                     -- 孔口高程
                    final_depth REAL,                            -- 终孔深度
                    initial_water_level REAL,                    -- 初见水位
                    initial_water_date TEXT,                     -- 初见水位测量日期
                    stable_water_level REAL,                     -- 稳定水位
                    stable_water_date TEXT,                      -- 稳定水位测量日期
                    start_date TEXT,                             -- 开孔日期
                    end_date TEXT,                               -- 终孔日期
                    construction_team TEXT,                      -- 施工班组
                    status TEXT DEFAULT 'active',                -- 状态
                    location TEXT,                               -- 位置
                    diameter REAL,                               -- 钻孔直径
                    drilling_method TEXT,                        -- 钻探方法
                    responsible_person TEXT,                     -- 负责人
                    description TEXT,                            -- 描述
                    created_at TEXT,                             -- 创建时间
                    updated_at TEXT,                             -- 更新时间
                    
                    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
                    UNIQUE(project_id, point_code)
                )
            """)
            logger.info("勘探点表drilling_points创建或验证成功")
            
            # 创建地层表（合并后的drilling_strata表）
            self.execute_update("""
                CREATE TABLE IF NOT EXISTS drilling_strata (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    drilling_point_id INTEGER NOT NULL,          -- 关联勘探点ID
                    name TEXT NOT NULL,                          -- 地层名称
                    description TEXT,                            -- 地层描述
                    top_depth REAL NOT NULL,                     -- 顶面深度
                    bottom_depth REAL NOT NULL,                  -- 底面深度
                    color TEXT,                                  -- 颜色
                    moisture_content REAL,                       -- 含水率
                    density REAL,                                -- 密度
                    permeability REAL,                           -- 渗透性
                    -- 以下是扩展字段
                    lithology TEXT,                              -- 岩性
                    in_situ_density REAL,                        -- 天然密度
                    void_ratio REAL,                             -- 孔隙比
                    plasticity_index REAL,                       -- 塑性指数
                    liquidity_index REAL,                        -- 液性指数
                    compression_modulus REAL,                    -- 压缩模量
                    cohesion REAL,                               -- 粘聚力
                    internal_friction REAL,                      -- 内摩擦角
                    -- 以下是后期添加的字段
                    layer_type TEXT,                             -- 地层类型
                    stratum_name TEXT,                           -- 地层名称（新）
                    layer_name TEXT,                             -- 层名称
                    genesis_type TEXT,                           -- 成因类型
                    stratum_epoch TEXT,                          -- 地层时代
                    density_degree TEXT,                         -- 密实度
                    moisture TEXT,                               -- 湿度
                    state TEXT,                                  -- 状态
                    weathering_degree TEXT,                      -- 风化程度
                    inclusions TEXT,                             -- 夹杂物
                    stratum_order INTEGER NOT NULL DEFAULT 1,    -- 地层序号，用于处理同一钻孔有2个以上相同地层编号和地层名称的情况
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    
                    FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id) ON DELETE CASCADE
                )
            """)
            logger.info("地层表drilling_strata创建或验证成功")
            
            # 创建野外试验表
            self.execute_update("""
                CREATE TABLE IF NOT EXISTS field_tests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    drilling_point_id INTEGER NOT NULL,
                    test_type TEXT NOT NULL,
                    depth REAL,
                    test_date DATE,
                    result TEXT,
                    operator TEXT,
                    remark TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id) ON DELETE CASCADE
                )
            """)
            logger.info("野外试验表field_tests创建或验证成功")
            
            # 创建样品表
            self.execute_update("""
                CREATE TABLE IF NOT EXISTS samples (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    drilling_id INTEGER NOT NULL,
                    sample_code TEXT NOT NULL,
                    sample_type TEXT,
                    sample_depth REAL,
                    sample_length REAL,
                    sample_date DATE,
                    preservation_status TEXT,
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (drilling_id) REFERENCES drilling_points(id) ON DELETE CASCADE
                )
            """)
            logger.info("样品表samples创建或验证成功")
            
            # 创建室内试验表
            self.execute_update("""
                CREATE TABLE IF NOT EXISTS lab_tests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sample_id INTEGER,
                    test_type TEXT NOT NULL,
                    test_date DATE,
                    test_results TEXT,
                    test_lab TEXT,
                    report_no TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (sample_id) REFERENCES samples(id) ON DELETE CASCADE
                )
            """)
            logger.info("室内试验表lab_tests创建或验证成功")
            
            # 创建平面图表
            self.execute_update("""
                CREATE TABLE IF NOT EXISTS plans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER,
                    name TEXT NOT NULL,
                    type TEXT,
                    scale REAL,
                    description TEXT,
                    file_path TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
                )
            """)
            logger.info("平面图表plans创建或验证成功")
            
            # 创建报告表
            self.execute_update("""
                CREATE TABLE IF NOT EXISTS reports (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER,
                    name TEXT NOT NULL,
                    type TEXT,
                    description TEXT,
                    file_path TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
                )
            """)
            logger.info("报告表reports创建或验证成功")
            
            # 创建配置表
            self.execute_update("""
                CREATE TABLE IF NOT EXISTS configurations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key TEXT NOT NULL,
                    value TEXT,
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(key)
                )
            """)
            logger.info("配置表configurations创建或验证成功")
            
            # 创建水质分析数据表
            self.execute_update("""
                CREATE TABLE IF NOT EXISTS water_analysis_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER NOT NULL,
                    drilling_id INTEGER NOT NULL,
                    sample_depth REAL,
                    analysis_type TEXT NOT NULL,
                    water_temperature REAL,
                    transparency REAL,
                    turbidity REAL,
                    ph_value REAL,
                    orp_value REAL,
                    ca_content REAL,
                    mg_content REAL,
                    total_hardness REAL,
                    chloride_content REAL,
                    sulfate_content REAL,
                    tds REAL,
                    analysis_date TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
                    FOREIGN KEY (drilling_id) REFERENCES drilling_points(id) ON DELETE CASCADE
                )
            """)
            logger.info("水质分析数据表water_analysis_data创建或验证成功")
            
            # 创建岩芯采取率表
            self.execute_update("""
                CREATE TABLE IF NOT EXISTS core_recovery (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER NOT NULL,
                    drilling_point_id INTEGER NOT NULL,
                    depth_from REAL NOT NULL,
                    depth_to REAL NOT NULL,
                    recovery_rate REAL NOT NULL,
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
                    FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id) ON DELETE CASCADE
                )
            """)
            logger.info("岩芯采取率表core_recovery创建或验证成功")
            
            # 创建地层连线表
            self.execute_update("""
                CREATE TABLE IF NOT EXISTS stratum_connections (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER NOT NULL DEFAULT 0,
        profile_id INTEGER NOT NULL,
        stratum_id TEXT NOT NULL,
        stratum2_id TEXT,
        stratum_order INTEGER NOT NULL DEFAULT 1,
        stratum_order2 INTEGER NOT NULL DEFAULT 1,
        drill_from_id TEXT NOT NULL,
        drill_to_id TEXT,
        from_type TEXT NOT NULL DEFAULT 'top',
        to_type TEXT,
        connection_type TEXT NOT NULL DEFAULT 'normal',
        is_auto INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
            """)
            logger.info("stratum_connections表创建或验证成功")
            
            # 创建标准地层表
            self.execute_update("""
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
                    layer_type TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            logger.info("标准地层表standard_strata创建或验证成功")
            
            # 创建地层分类表
            self.execute_update("""
                CREATE TABLE IF NOT EXISTS layer_classification (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    layer_name TEXT NOT NULL,
                    layer_type TEXT NOT NULL,
                    fill_ratio REAL DEFAULT 0.5,
                    pattern_image BLOB,
                    pattern_file TEXT,
                    pattern_scale REAL DEFAULT 0.2,
                    pattern_angle REAL DEFAULT 0.0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(layer_name, layer_type)
                )
            """)
            logger.info("地层分类表layer_classification创建或验证成功")
            
            # 创建更新时间触发器，确保更新时自动更新updated_at字段
            self.execute_update("""
                CREATE TRIGGER IF NOT EXISTS update_layer_classification_updated_at
                AFTER UPDATE ON layer_classification
                FOR EACH ROW
                BEGIN
                    UPDATE layer_classification
                    SET updated_at = CURRENT_TIMESTAMP
                    WHERE id = NEW.id;
                END;
            """)
            logger.info("地层分类表更新时间触发器创建成功")
            
            # 创建勘探点类型表
            self.execute_update("""
                CREATE TABLE IF NOT EXISTS exploration_point_types (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    point_type TEXT NOT NULL UNIQUE,           -- 勘探点类型
                    type_symbol TEXT,                         -- 类型图块（符号）
                    symbol_path TEXT,                         -- 图块路径
                    description TEXT,                        -- 类型描述
                    is_active BOOLEAN DEFAULT TRUE,          -- 是否启用
                    sort_order INTEGER DEFAULT 0,           -- 排序顺序
                    created_by TEXT DEFAULT 'system',       -- 创建人
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, -- 创建时间
                    updated_by TEXT DEFAULT 'system',       -- 更新人
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP  -- 更新时间
                );
            """)
            logger.info("勘探点类型表exploration_point_types创建或验证成功")
            
            # 创建试验项目字典表（标准化所有试验）
            self.execute_update("""
                CREATE TABLE IF NOT EXISTS test_type_dict (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    test_category TEXT NOT NULL,       -- 试验大类：物理性质/界限含水量/力学性质/易溶盐/颗粒分析
                    test_name TEXT NOT NULL,           -- 试验名称：液限/塑限/直剪试验/易溶盐总量/颗粒分析
                    test_subtype TEXT NOT NULL,        -- 试验子类型：高压固结/快剪/易溶盐离子分析/粗粒土颗粒分析
                    test_standard TEXT,               -- 试验标准（GB/T 50123-2019）
                    is_calc INTEGER DEFAULT 0,         -- 是否为计算指标：1=是，0=否
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(test_name, test_subtype)
                )
            """)
            logger.info("试验项目字典表test_type_dict创建或验证成功")
            
            # 创建送样单表
            self.execute_update("""
                CREATE TABLE IF NOT EXISTS delivery_order (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    delivery_code TEXT UNIQUE NOT NULL,  -- 送样单编号（SY20250501-001）
                    sample_id INTEGER,                   -- 样品ID
                    lab_name TEXT NOT NULL,              -- 试验室名称
                    deliverer TEXT,                      -- 送样人
                    delivery_date DATE,                  -- 送样日期
                    receive_person TEXT,                 -- 试验室接收人
                    receive_date DATE,                   -- 接收日期
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (sample_id) REFERENCES samples(id) ON DELETE CASCADE
                )
            """)
            logger.info("送样单表delivery_order创建或验证成功")
            
            # 创建试验任务分配表（送样单-试验项目关联）
            self.execute_update("""
                CREATE TABLE IF NOT EXISTS test_assignment (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    delivery_id INTEGER,                -- 送样单ID
                    test_type_id INTEGER,               -- 试验项目ID
                    test_params TEXT,                   -- 试验参数：固结压力/剪切速率等（JSON格式）
                    is_required INTEGER DEFAULT 1,      -- 1=必做，0=选做
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (delivery_id) REFERENCES delivery_order(id) ON DELETE CASCADE,
                    FOREIGN KEY (test_type_id) REFERENCES test_type_dict(id) ON DELETE CASCADE
                )
            """)
            logger.info("试验任务分配表test_assignment创建或验证成功")
            
            # 创建试验原始数据表（存储所有原始指标）
            self.execute_update("""
                CREATE TABLE IF NOT EXISTS test_raw_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    test_assignment_id INTEGER,         -- 试验任务ID
                    raw_data TEXT,                      -- 原始数据JSON：如颗粒分析的粒径-通过率，固结试验的时间-变形
                    test_date DATE,                     -- 试验日期
                    lab_technician TEXT,                -- 试验员
                    report_code TEXT,                   -- 报告编号
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (test_assignment_id) REFERENCES test_assignment(id) ON DELETE CASCADE
                )
            """)
            logger.info("试验原始数据表test_raw_data创建或验证成功")
            
            # 创建试验计算指标表（存储派生/计算指标）
            self.execute_update("""
                CREATE TABLE IF NOT EXISTS test_calc_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    test_raw_id INTEGER,                -- 原始数据ID
                    calc_indexes TEXT,                  -- 计算指标JSON：塑性指数/压缩系数/黏聚力/内摩擦角等
                    calc_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (test_raw_id) REFERENCES test_raw_data(id) ON DELETE CASCADE
                )
            """)
            logger.info("试验计算指标表test_calc_data创建或验证成功")
            
            # 创建可视化结果存储表（图表路径/配置）
            self.execute_update("""
                CREATE TABLE IF NOT EXISTS test_visualization (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    test_raw_id INTEGER,                -- 原始数据ID
                    chart_type TEXT NOT NULL,           -- 图表类型：级配曲线/固结曲线/剪切曲线/易溶盐离子分布图
                    chart_path TEXT,                    -- 图表保存路径
                    chart_config TEXT,                  -- 图表配置：坐标轴/样式等（JSON格式）
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (test_raw_id) REFERENCES test_raw_data(id) ON DELETE CASCADE
                )
            """)
            logger.info("可视化结果存储表test_visualization创建或验证成功")
            
            logger.info("数据库表创建/检查完成")
            
            # 更新表结构（如果需要）
            self._update_tables()
        except Exception as e:
            logger.error(f"创建表错误: {str(e)}")
            raise DatabaseError(f"创建表错误: {str(e)}")
    
    def _update_tables(self):
        """
        更新表结构（用于版本升级）
        """
        try:
            # 先检查standard_strata表是否存在
            if 'standard_strata' in self.get_tables():
                # 获取当前表结构
                table_info = self.get_table_structure('standard_strata')
                existing_fields = [col['name'] for col in table_info]
                
                # 检查并为standard_strata表添加layer_type字段
                if 'layer_type' not in existing_fields:
                    self.execute_update("ALTER TABLE standard_strata ADD COLUMN layer_type TEXT")
            
            # 先检查drilling_strata表是否存在
            if 'drilling_strata' in self.get_tables():
                # 获取当前表结构
                table_info = self.get_table_structure('drilling_strata')
                existing_fields = [col['name'] for col in table_info]
                
                # 检查并为drilling_strata表添加layer_type字段
                if 'layer_type' not in existing_fields:
                    self.execute_update("ALTER TABLE drilling_strata ADD COLUMN layer_type TEXT")
                
                # 检查并为drilling_strata表添加stratum_name字段
                if 'stratum_name' not in existing_fields:
                    self.execute_update("ALTER TABLE drilling_strata ADD COLUMN stratum_name TEXT")
                
                # 检查并为drilling_strata表添加layer_name字段
                if 'layer_name' not in existing_fields:
                    self.execute_update("ALTER TABLE drilling_strata ADD COLUMN layer_name TEXT")
                
                # 检查并为drilling_strata表添加genesis_type字段
                if 'genesis_type' not in existing_fields:
                    self.execute_update("ALTER TABLE drilling_strata ADD COLUMN genesis_type TEXT")
                
                # 检查并为drilling_strata表添加stratum_epoch字段
                if 'stratum_epoch' not in existing_fields:
                    self.execute_update("ALTER TABLE drilling_strata ADD COLUMN stratum_epoch TEXT")
                
                # 检查并为drilling_strata表添加新的地层属性字段
                if 'density_degree' not in existing_fields:
                    self.execute_update("ALTER TABLE drilling_strata ADD COLUMN density_degree TEXT")
                
                if 'moisture' not in existing_fields:
                    self.execute_update("ALTER TABLE drilling_strata ADD COLUMN moisture TEXT")
                
                if 'state' not in existing_fields:
                    self.execute_update("ALTER TABLE drilling_strata ADD COLUMN state TEXT")
                
                if 'weathering_degree' not in existing_fields:
                    self.execute_update("ALTER TABLE drilling_strata ADD COLUMN weathering_degree TEXT")
                
                if 'inclusions' not in existing_fields:
                    self.execute_update("ALTER TABLE drilling_strata ADD COLUMN inclusions TEXT")
                
                # 检查并为drilling_strata表添加stratum_order字段，用于处理同一钻孔有2个以上相同地层编号和地层名称的情况
                if 'stratum_order' not in existing_fields:
                    self.execute_update("ALTER TABLE drilling_strata ADD COLUMN stratum_order INTEGER NOT NULL DEFAULT 1")
            
            # 更新stratum_connections表结构
            try:
                # 先检查stratum_connections表是否存在
                if 'stratum_connections' in self.get_tables():
                    # 获取当前表结构
                    table_info = self.get_table_structure('stratum_connections')
                    existing_fields = [col['name'] for col in table_info]
                    
                    # 添加project_id字段
                    if 'project_id' not in existing_fields:
                        self.execute_update("ALTER TABLE stratum_connections ADD COLUMN project_id INTEGER NOT NULL DEFAULT 0")
                    
                    # 添加from_type字段
                    if 'from_type' not in existing_fields:
                        self.execute_update("ALTER TABLE stratum_connections ADD COLUMN from_type TEXT NOT NULL DEFAULT 'top'")
                    
                    # 添加to_type字段
                    if 'to_type' not in existing_fields:
                        self.execute_update("ALTER TABLE stratum_connections ADD COLUMN to_type TEXT")
                    
                    # 添加connection_type字段
                    if 'connection_type' not in existing_fields:
                        self.execute_update("ALTER TABLE stratum_connections ADD COLUMN connection_type TEXT NOT NULL DEFAULT 'normal'")
                    
                    # 添加stratum_order字段，用于处理同一钻孔有2个以上相同地层编号和地层名称的情况
                    if 'stratum_order' not in existing_fields:
                        self.execute_update("ALTER TABLE stratum_connections ADD COLUMN stratum_order INTEGER NOT NULL DEFAULT 1")
                    
                    # 添加stratum_order2字段，用于处理右侧孔层序匹配
                    if 'stratum_order2' not in existing_fields:
                        self.execute_update("ALTER TABLE stratum_connections ADD COLUMN stratum_order2 INTEGER NOT NULL DEFAULT 1")
                    
                    # 添加stratum2_id字段，用于保存右侧钻孔的地层名称+地层编号，用于准确匹配同一钻孔中多层相同地层
                    if 'stratum2_id' not in existing_fields:
                        self.execute_update("ALTER TABLE stratum_connections ADD COLUMN stratum2_id TEXT")
                
                logger.info("stratum_connections表结构更新完成")
            except Exception as e:
                logger.warning(f"更新stratum_connections表结构时出错: {str(e)}")
            
            logger.info("表结构更新完成")
            
        except Exception as e:
            self.error_handler.log_error(f"更新表结构错误: {str(e)}", "Database")
            # 不抛出异常，允许程序继续运行
            pass
    
    def get_last_error(self) -> str:
        """
        获取最近的错误信息
        
        Returns:
            str: 错误信息
        """
        # 这个方法可以扩展为从日志中获取最近的错误
        return "未知错误"
    
    def check_database_health(self) -> Dict[str, Any]:
        """
        检查数据库健康状态
        
        Returns:
            Dict[str, Any]: 健康状态信息
        """
        try:
            # 检查连接状态
            if not self.is_connected:
                if not self.connect():
                    return {
                        "status": "error",
                        "message": "数据库连接失败"
                    }
            
            # 检查表结构
            tables = self.get_tables()
            required_tables = [
                "projects", "project_info", "drillings", "strata", 
                "field_tests", "lab_tests", "plans", 
                "reports", "configurations"
            ]
            
            missing_tables = [table for table in required_tables if table not in tables]
            
            # 检查数据库完整性
            integrity_check = self.execute_query("PRAGMA integrity_check;")
            integrity_ok = integrity_check and integrity_check[0].get('integrity_check') == 'ok'
            
            return {
                "status": "healthy" if not missing_tables and integrity_ok else "warning",
                "connected": True,
                "tables_count": len(tables),
                "missing_tables": missing_tables,
                "integrity_ok": integrity_ok,
                "db_path": self.db_path,
                "tables": tables
            }
            
        except Exception as e:
            return {
                "status": "error",
                "message": f"数据库检查失败: {str(e)}",
                "connected": self.is_connected,
                "db_path": self.db_path
            }

    @handle_db_error
    def create_project(self, project_info: Dict[str, Any]) -> Optional[int]:
        """
        创建新项目
        
        Args:
            project_info: 项目信息字典
            
        Returns:
            Optional[int]: 项目ID，创建失败返回None
        """
        try:
            # 验证连接
            self._validate_connection()
            
            # 提取项目信息
            name = project_info.get('name', '')
            code = project_info.get('code', '')
            # 确保有code字段（必填）
            if not code:
                raise ValidationError("项目编号不能为空")
            location = project_info.get('location', '')
            description = project_info.get('description', '')
            client = project_info.get('client', '')
            start_date = project_info.get('start_date', None)
            end_date = project_info.get('end_date', None)
            created_by = project_info.get('created_by', 'system')
            # 确保survey_stage使用有效值（满足CHECK约束）
            survey_stage = project_info.get('survey_stage', '')
            valid_stages = ['初勘', '详勘', '施工勘察']
            if not survey_stage or survey_stage not in valid_stages:
                survey_stage = '详勘'  # 默认使用'详勘'
            construction_unit = project_info.get('construction_unit', '')
            survey_unit = project_info.get('survey_unit', '')
            # 确保coordinate_system使用有效值（满足CHECK约束）
            coordinate_system = project_info.get('coordinate_system', '')
            valid_coordinate_systems = ['北京54', '西安80', '2000国家大地坐标系']
            if not coordinate_system or coordinate_system not in valid_coordinate_systems:
                coordinate_system = '2000国家大地坐标系'  # 默认使用'2000国家大地坐标系'
            elevation_system = project_info.get('elevation_system', '')
            responsible_person = project_info.get('responsible_person', '') or project_info.get('manager', '')
            
            # 验证必填字段
            if not name:
                raise ValidationError("项目名称不能为空")
            
            # 如果没有提供code，使用name作为code
            if not code:
                code = name
            
            # 检查项目名称是否已存在
            existing = self.execute_query(
                "SELECT project_id FROM projects WHERE name = ?", 
                (name,)
            )
            if existing:
                raise ValidationError(f"项目名称 '{name}' 已存在")
            
            # 插入新项目（包含必填的code字段）
            query = """
                INSERT INTO projects (name, code, description, location, 
                client, start_date, end_date, survey_stage, construction_unit, survey_unit, 
                coordinate_system, elevation_system, responsible_person, 
                created_by, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            current_time = datetime.now().isoformat()
            params = (name, code, description, location, 
                     client, start_date, end_date, survey_stage, construction_unit, survey_unit, 
                     coordinate_system, elevation_system, responsible_person, 
                     created_by, current_time)
            
            self.execute_update(query, params)
            
            # 获取新插入的项目ID
            project_id = self.cursor.lastrowid
            
            logger.info(f"项目创建成功: {name} (ID: {project_id})")
            return project_id
            
        except Exception as e:
            logger.error(f"创建项目失败: {str(e)}")
            return None

    @handle_db_error
    def get_projects(self) -> List[Dict[str, Any]]:
        """
        获取所有项目列表
        
        Returns:
            List[Dict[str, Any]]: 项目列表
        """
        try:
            # 验证连接
            self._validate_connection()
            
            # 直接查询projects表（已合并project_info的所有字段）
            query = """
                SELECT *
                FROM projects
                ORDER BY created_at DESC
            """
            
            return self.execute_query(query)
            
        except Exception as e:
            logger.error(f"获取项目列表失败: {str(e)}")
            return []
    
    @handle_db_error
    def get_all_projects(self) -> List[Dict[str, Any]]:
        """
        获取所有项目列表（兼容方法）
        
        Returns:
            List[Dict[str, Any]]: 项目列表
        """
        try:
            # 直接调用get_projects方法保持兼容
            return self.get_projects()
        except Exception as e:
            logger.error(f"获取所有项目列表失败: {str(e)}")
            return []
            
    @handle_db_error
    def get_project_by_id(self, project_id: int) -> Optional[Dict[str, Any]]:
        """
        根据ID获取项目信息
        
        Args:
            project_id: 项目ID
            
        Returns:
            Optional[Dict[str, Any]]: 项目信息，不存在返回None
        """
        try:
            # 验证连接
            self._validate_connection()
            
            query = """
                SELECT *
                FROM projects
                WHERE id = ?
            """
            
            results = self.execute_query(query, (project_id,))
            return results[0] if results else None
            
        except Exception as e:
            logger.error(f"获取项目信息失败: {str(e)}")
            return None
            
    @handle_db_error
    def get_drilling_points_by_project(self, project_id: int) -> List[Dict[str, Any]]:
        """
        获取指定项目的所有勘探点数据（合并了drillings和drilling_data表的数据）
        
        Args:
            project_id: 项目ID
            
        Returns:
            勘探点数据列表
        """
        try:
            # 验证连接
            self._validate_connection()
            
            query = """
                SELECT *
                FROM drilling_points
                WHERE project_id = ?
                ORDER BY created_at DESC
            """
            
            return self.execute_query(query, (project_id,))
            
        except Exception as e:
            logger.error(f"获取项目钻孔点失败: {str(e)}")
            return []
    
    @handle_db_error
    def get_all_drilling_data(self, project_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        获取所有钻孔数据
        
        Args:
            project_id: 项目ID，可选，如果提供则只返回该项目的数据
            
        Returns:
            List[Dict[str, Any]]: 钻孔数据列表
        """
        try:
            # 验证连接
            self._validate_connection()
            
            if project_id:
                query = """
                    SELECT *
                    FROM drilling_points
                    WHERE project_id = ?
                    ORDER BY created_at DESC
                """
                return self.execute_query(query, (project_id,))
            else:
                query = """
                    SELECT *
                    FROM drilling_points
                    ORDER BY created_at DESC
                """
                return self.execute_query(query)
                
        except Exception as e:
            logger.error(f"获取钻孔数据失败: {str(e)}")
            return []

    @handle_db_error
    def save_project_data(self, project_id: int, data_type: str, data: Any) -> bool:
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
            # 验证连接
            self._validate_connection()
            
            # 检查项目是否存在
            project = self.execute_query(
                "SELECT project_id FROM projects WHERE project_id = ?", 
                (project_id,)
            )
            if not project:
                raise ValidationError(f"项目ID {project_id} 不存在")
            
            # 根据数据类型执行不同的保存逻辑
            if data_type == 'project_info':
                # 更新项目基本信息和扩展信息（合并了project_info的字段）
                query = """
                    UPDATE projects SET 
                    name = ?, code = ?, location = ?, description = ?,
                    survey_stage = ?, construction_unit = ?, survey_unit = ?,
                    coordinate_system = ?, elevation_system = ?, responsible_person = ?,
                    updated_at = ?
                    WHERE project_id = ?
                """
                params = (
                    data.get('name', ''),
                    data.get('code', ''),
                    data.get('location', ''),
                    data.get('description', ''),
                    data.get('survey_stage', ''),
                    data.get('construction_unit', ''),
                    data.get('survey_unit', ''),
                    data.get('coordinate_system', ''),
                    data.get('elevation_system', ''),
                    data.get('responsible_person', '') or data.get('manager', ''),
                    datetime.now().isoformat(),
                    project_id
                )
                self.execute_update(query, params)
                
            elif data_type == 'drilling_data':
                # 保存钻孔数据
                if isinstance(data, list):
                    for drill_data in data:
                        self._save_drilling_data(project_id, drill_data)
                else:
                    self._save_drilling_data(project_id, data)
                    
            elif data_type == 'stratum_data':
                # 保存地层数据
                if isinstance(data, list):
                    for stratum_data in data:
                        self._save_stratum_data(stratum_data)
                else:
                    self._save_stratum_data(data)
                    
            elif data_type == 'water_quality_data':
                # 保存水质数据
                if isinstance(data, list):
                    for water_quality_data in data:
                        self._save_water_quality_data(water_quality_data)
                else:
                    self._save_water_quality_data(data)
                    
            else:
                logger.warning(f"未知的数据类型: {data_type}")
                return False
            
            logger.info(f"项目数据保存成功: {data_type} for project {project_id}")
            return True
            
        except Exception as e:
            logger.error(f"保存项目数据失败: {str(e)}")
            return False

    def _save_drilling_data(self, project_id: int, drill_data: Dict[str, Any]):
        """
        保存勘探点数据到合并后的drilling_points表
        
        Args:
            project_id: 项目ID
            drill_data: 勘探点数据
        """
        try:
            # 使用point_code作为唯一标识符，兼容旧数据结构
            point_code = drill_data.get('point_code', drill_data.get('drill_code', drill_data.get('code')))
            
            # 首先检查是否存在同名勘探点
            existing_point = self.execute_query(
                "SELECT id FROM drilling_points WHERE project_id = ? AND point_code = ?",
                (project_id, point_code)
            )
            
            # 获取当前时间
            current_time = datetime.now().isoformat()
            
            if existing_point:
                # 更新现有勘探点
                point_id = existing_point[0]['id']
                self.execute_update(
                    """
                    UPDATE drilling_points 
                    SET 
                        point_type = COALESCE(?, point_type),
                        x_coordinate = COALESCE(?, x_coordinate),
                        y_coordinate = COALESCE(?, y_coordinate),
                        elevation = COALESCE(?, elevation),
                        final_depth = COALESCE(?, final_depth),
                        initial_water_level = COALESCE(?, initial_water_level),
                        initial_water_date = COALESCE(?, initial_water_date),
                        stable_water_level = COALESCE(?, stable_water_level),
                        stable_water_date = COALESCE(?, stable_water_date),
                        start_date = COALESCE(?, start_date),
                        end_date = COALESCE(?, end_date),
                        construction_team = COALESCE(?, construction_team),
                        status = COALESCE(?, status),
                        location = COALESCE(?, location),
                        diameter = COALESCE(?, diameter),
                        drilling_method = COALESCE(?, drilling_method),
                        responsible_person = COALESCE(?, responsible_person),
                        description = COALESCE(?, description),
                        updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        drill_data.get('point_type'),
                        drill_data.get('x_coordinate'),
                        drill_data.get('y_coordinate'),
                        drill_data.get('elevation'),
                        drill_data.get('final_depth'),
                        drill_data.get('initial_water_level'),
                        drill_data.get('initial_water_date'),
                        drill_data.get('stable_water_level'),
                        drill_data.get('stable_water_date'),
                        drill_data.get('start_date'),
                        drill_data.get('end_date'),
                        drill_data.get('construction_team'),
                        drill_data.get('status'),
                        drill_data.get('location'),
                        drill_data.get('diameter'),
                        drill_data.get('drilling_method'),
                        drill_data.get('responsible_person'),
                        drill_data.get('description'),
                        current_time,
                        point_id
                    )
                )
            else:
                # 插入新勘探点
                point_id = self.execute_update(
                    """
                    INSERT INTO drilling_points 
                    (project_id, point_code, point_type, x_coordinate, y_coordinate, elevation,
                     final_depth, initial_water_level, initial_water_date, stable_water_level,
                     stable_water_date, start_date, end_date, construction_team, status, location,
                     diameter, drilling_method, responsible_person, description, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        project_id,
                        point_code,
                        drill_data.get('point_type', '钻孔'),
                        drill_data.get('x_coordinate', 0),
                        drill_data.get('y_coordinate', 0),
                        drill_data.get('elevation', 0),
                        drill_data.get('final_depth'),
                        drill_data.get('initial_water_level'),
                        drill_data.get('initial_water_date'),
                        drill_data.get('stable_water_level'),
                        drill_data.get('stable_water_date'),
                        drill_data.get('start_date'),
                        drill_data.get('end_date'),
                        drill_data.get('construction_team'),
                        drill_data.get('status', 'active'),
                        drill_data.get('location'),
                        drill_data.get('diameter'),
                        drill_data.get('drilling_method'),
                        drill_data.get('responsible_person'),
                        drill_data.get('description'),
                        current_time,
                        current_time
                    )
                )
        except Exception as e:
            logger.error(f"保存勘探点数据失败: {str(e)}")
            raise

    def _save_stratum_data(self, stratum_data: Dict[str, Any]):
        """
        保存地层数据到合并后的drilling_strata表
        
        Args:
            stratum_data: 地层数据
        """
        try:
            # 使用drilling_point_id替代drilling_id，保持兼容性
            drilling_point_id = stratum_data.get('drilling_point_id', stratum_data.get('drilling_id'))
            
            # 获取地层名称和层名称
            stratum_name = stratum_data.get('stratum_name', stratum_data.get('name', ''))
            layer_name = stratum_data.get('layer_name', '')
            
            # 检查是否存在指定勘探点的该层位数据
            existing_stratum = self.execute_query(
                """
                SELECT id FROM drilling_strata 
                WHERE drilling_point_id = ? AND stratum_name = ? AND layer_name = ? AND top_depth = ? AND bottom_depth = ?
                """,
                (
                    drilling_point_id,
                    stratum_name,
                    layer_name,
                    stratum_data.get('top_depth'),
                    stratum_data.get('bottom_depth')
                )
            )
            
            if existing_stratum:
                # 更新现有地层数据
                stratum_id = existing_stratum[0]['id']
                self.execute_update(
                    """
                    UPDATE drilling_strata 
                    SET 
                        description = COALESCE(?, description), 
                        color = COALESCE(?, color), 
                        moisture_content = COALESCE(?, moisture_content), 
                        density = COALESCE(?, density), 
                        permeability = COALESCE(?, permeability),
                        lithology = COALESCE(?, lithology),
                        in_situ_density = COALESCE(?, in_situ_density),
                        void_ratio = COALESCE(?, void_ratio),
                        plasticity_index = COALESCE(?, plasticity_index),
                        liquidity_index = COALESCE(?, liquidity_index),
                        compression_modulus = COALESCE(?, compression_modulus),
                        cohesion = COALESCE(?, cohesion),
                        internal_friction = COALESCE(?, internal_friction),
                        layer_type = COALESCE(?, layer_type),
                        stratum_name = COALESCE(?, stratum_name),
                        layer_name = COALESCE(?, layer_name),
                        genesis_type = COALESCE(?, genesis_type),
                        stratum_epoch = COALESCE(?, stratum_epoch),
                        density_degree = COALESCE(?, density_degree),
                        moisture = COALESCE(?, moisture),
                        state = COALESCE(?, state),
                        weathering_degree = COALESCE(?, weathering_degree),
                        inclusions = COALESCE(?, inclusions),
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (
                        stratum_data.get('description'),
                        stratum_data.get('color'),
                        stratum_data.get('moisture_content'),
                        stratum_data.get('density'),
                        stratum_data.get('permeability'),
                        stratum_data.get('lithology'),
                        stratum_data.get('in_situ_density'),
                        stratum_data.get('void_ratio'),
                        stratum_data.get('plasticity_index'),
                        stratum_data.get('liquidity_index'),
                        stratum_data.get('compression_modulus'),
                        stratum_data.get('cohesion'),
                        stratum_data.get('internal_friction'),
                        stratum_data.get('layer_type'),
                        stratum_data.get('stratum_name'),
                        stratum_data.get('layer_name'),
                        stratum_data.get('genesis_type'),
                        stratum_data.get('stratum_epoch'),
                        stratum_data.get('density_degree'),
                        stratum_data.get('moisture'),
                        stratum_data.get('state'),
                        stratum_data.get('weathering_degree'),
                        stratum_data.get('inclusions'),
                        stratum_id
                    )
                )
            else:
                # 计算该地层的stratum_order
                # 查询同一钻孔中同名地层的数量
                same_strata = self.execute_query(
                    """
                    SELECT COUNT(*) as count FROM drilling_strata 
                    WHERE drilling_point_id = ? AND stratum_name = ? AND layer_name = ?
                    """,
                    (drilling_point_id, stratum_name, layer_name)
                )
                
                stratum_order = same_strata[0]['count'] + 1
                
                # 插入新地层数据，包含stratum_order
                self.execute_update(
                    """
                    INSERT INTO drilling_strata 
                    (drilling_point_id, name, description, top_depth, bottom_depth, 
                     color, moisture_content, density, permeability,
                     lithology, in_situ_density, void_ratio, plasticity_index,
                     liquidity_index, compression_modulus, cohesion, internal_friction,
                     layer_type, stratum_name, layer_name, genesis_type, stratum_epoch,
                     density_degree, moisture, state, weathering_degree, inclusions,
                     stratum_order)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        drilling_point_id,
                        stratum_data.get('name'),
                        stratum_data.get('description'),
                        stratum_data.get('top_depth'),
                        stratum_data.get('bottom_depth'),
                        stratum_data.get('color'),
                        stratum_data.get('moisture_content'),
                        stratum_data.get('density'),
                        stratum_data.get('permeability'),
                        stratum_data.get('lithology'),
                        stratum_data.get('in_situ_density'),
                        stratum_data.get('void_ratio'),
                        stratum_data.get('plasticity_index'),
                        stratum_data.get('liquidity_index'),
                        stratum_data.get('compression_modulus'),
                        stratum_data.get('cohesion'),
                        stratum_data.get('internal_friction'),
                        stratum_data.get('layer_type'),
                        stratum_name,
                        layer_name,
                        stratum_data.get('genesis_type'),
                        stratum_data.get('stratum_epoch'),
                        stratum_data.get('density_degree'),
                        stratum_data.get('moisture'),
                        stratum_data.get('state'),
                        stratum_data.get('weathering_degree'),
                        stratum_data.get('inclusions'),
                        stratum_order
                    )
                )
        except Exception as e:
            logger.error(f"保存地层数据失败: {str(e)}")
            raise

    def _save_water_quality_data(self, water_quality_data: Dict[str, Any]):
        """
        保存水质分析数据
        
        Args:
            water_quality_data: 水质数据
        """
        try:
            # 获取钻孔ID
            drilling_code = water_quality_data.get('drilling_code')
            if not drilling_code:
                raise ValidationError("水质数据缺少钻孔编号")
            
            # 查询钻孔ID和项目ID
            drilling = self.execute_query(
                "SELECT id, project_id FROM drilling_points WHERE point_code = ?", 
                (drilling_code,)
            )
            
            if not drilling:
                raise ValidationError(f"钻孔编号不存在: {drilling_code}")
            
            drilling_id = drilling[0]['id']
            project_id = drilling[0].get('project_id')
            
            if not project_id:
                raise ValidationError(f"钻孔 {drilling_code} 未关联项目")
            
            # 检查水质数据是否已存在
            existing = self.execute_query(
                "SELECT id FROM water_analysis_data WHERE drilling_id = ? AND sample_depth = ? AND analysis_type = ?", 
                (drilling_id, water_quality_data.get('depth'), water_quality_data.get('analysis_type'))
            )
            
            parameters = water_quality_data.get('parameters', {})
            
            if existing:
                # 更新现有水质数据
                query = """
                    UPDATE water_analysis_data SET 
                    water_temperature = ?, transparency = ?, turbidity = ?, ph_value = ?, orp_value = ?,
                    ca_content = ?, mg_content = ?, total_hardness = ?, chloride_content = ?, sulfate_content = ?,
                    tds = ?, analysis_date = ?, updated_at = ?
                    WHERE id = ?
                """
                params = (
                    parameters.get('water_temperature'),
                    parameters.get('transparency'),
                    parameters.get('turbidity'),
                    parameters.get('ph_value'),
                    parameters.get('orp_value'),
                    parameters.get('ca_content'),
                    parameters.get('mg_content'),
                    parameters.get('total_hardness'),
                    parameters.get('chloride_content'),
                    parameters.get('sulfate_content'),
                    parameters.get('tds'),
                    water_quality_data.get('sampling_time'),
                    datetime.now().isoformat(),
                    existing[0]['id']
                )
            else:
                # 插入新水质数据
                query = """
                    INSERT INTO water_analysis_data 
                    (project_id, drilling_id, sample_depth, analysis_type, 
                     water_temperature, transparency, turbidity, ph_value, orp_value,
                     ca_content, mg_content, total_hardness, chloride_content, sulfate_content,
                     tds, analysis_date, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """
                params = (
                    project_id,
                    drilling_id,
                    water_quality_data.get('depth'),
                    water_quality_data.get('analysis_type'),
                    parameters.get('water_temperature'),
                    parameters.get('transparency'),
                    parameters.get('turbidity'),
                    parameters.get('ph_value'),
                    parameters.get('orp_value'),
                    parameters.get('ca_content'),
                    parameters.get('mg_content'),
                    parameters.get('total_hardness'),
                    parameters.get('chloride_content'),
                    parameters.get('sulfate_content'),
                    parameters.get('tds'),
                    water_quality_data.get('sampling_time'),
                    datetime.now().isoformat(),
                    datetime.now().isoformat()
                )
            
            self.execute_update(query, params)
            
        except Exception as e:
            logger.error(f"保存水质数据失败: {str(e)}")
            raise

    @handle_db_error
    def get_project_data(self, project_id: int, data_type: str) -> Any:
        """
        获取项目数据
        
        Args:
            project_id: 项目ID
            data_type: 数据类型
            
        Returns:
            Any: 项目数据
        """
        try:
            # 验证连接
            self._validate_connection()
            
            # 检查项目是否存在
            project = self.execute_query(
                "SELECT project_id FROM projects WHERE project_id = ?", 
                (project_id,)
            )
            if not project:
                raise ValidationError(f"项目ID {project_id} 不存在")
            
            # 根据数据类型执行不同的查询逻辑
            if data_type == 'project_info':
                # 获取项目基本信息
                query = """
                    -- 获取项目基本信息
                    SELECT p.project_id, p.name, p.code, p.location, p.description, 
                           p.created_at,
                           pi.survey_stage, pi.construction_unit, pi.survey_unit,
                           pi.coordinate_system
                    FROM projects p
                    LEFT JOIN project_info pi ON p.project_id = pi.project_id
                    WHERE p.project_id = ?
                """
                result = self.execute_query(query, (project_id,))
                return result[0] if result else None
                
            elif data_type == 'drilling_data':
                # 获取钻孔数据
                query = """
                    SELECT id, point_code as code, location, x_coordinate, y_coordinate, elevation as z_coordinate,
                           final_depth as depth, diameter, end_date as drilling_date, description, created_at, updated_at
                    FROM drilling_points 
                    WHERE project_id = ?
                    ORDER BY point_code
                """
                return self.execute_query(query, (project_id,))
                
            elif data_type == 'stratum_data':
                # 获取地层数据
                query = """
                    SELECT s.id, s.drilling_point_id as drilling_id, d.point_code as drill_code, s.name, s.description,
                           s.top_depth, s.bottom_depth, s.color, s.moisture_content, 
                           s.density, s.permeability, s.created_at, s.updated_at
                    FROM drilling_strata s
                    JOIN drilling_points d ON s.drilling_point_id = d.id
                    WHERE d.project_id = ?
                    ORDER BY d.point_code, s.top_depth
                """
                return self.execute_query(query, (project_id,))
                
            elif data_type == 'water_quality_data':
                # 获取水质分析数据
                query = """
                    SELECT w.id, d.point_code as drill_code, w.sample_depth, w.analysis_type, 
                           w.water_temperature, w.transparency, w.turbidity, w.ph_value,
                           w.orp_value, w.ca_content, w.mg_content, w.total_hardness,
                           w.chloride_content, w.sulfate_content, w.tds, w.analysis_date,
                           w.created_at, w.updated_at
                    FROM water_analysis_data w
                    JOIN drilling_points d ON w.drilling_id = d.id
                    WHERE d.project_id = ?
                    ORDER BY d.point_code, w.sample_depth
                """
                return self.execute_query(query, (project_id,))
                
            else:
                logger.warning(f"未知的数据类型: {data_type}")
                return None
            
        except Exception as e:
            logger.error(f"获取项目数据失败: {str(e)}")
            return None

    def set_current_project(self, project_id: int) -> bool:
        """
        设置当前项目（主要用于业务逻辑层）
        
        Args:
            project_id: 项目ID
            
        Returns:
            bool: 设置是否成功
        """
        try:
            # 检查项目是否存在
            project = self.execute_query(
                "SELECT project_id FROM projects WHERE project_id = ?", 
                (project_id,)
            )
            if not project:
                logger.error(f"项目ID {project_id} 不存在")
                return False
            
            logger.info(f"当前项目已设置为: {project_id}")
            return True
            
        except Exception as e:
            logger.error(f"设置当前项目失败: {str(e)}")
            return False

    @handle_db_error
    def migrate_project_info_data(self) -> Dict[str, Any]:
        """
        字段合并功能：将projects表中的字段合并到现有的project_info表记录中
        保留原有记录，不进行数据迁移
        
        Returns:
            合并结果状态
        """
        # 验证数据库连接
        self._validate_connection()
        
        result = {
            "success": False,
            "message": "",
            "projects_processed": 0,
            "fields_merged": 0
        }
        
        # 确保事务开始前的状态正确
        transaction_started = False
        
        try:
            logger.info("开始项目信息字段合并")
            
            # 检查表是否存在
            logger.info("检查表是否存在")
            tables = self.get_tables()
            
            # 两个表都需要存在
            if 'projects' not in tables:
                raise DatabaseError("projects表不存在")
            
            if 'project_info' not in tables:
                raise DatabaseError("project_info表不存在")
            
            # 获取project_info表的实际结构
            logger.info("获取project_info表的实际结构")
            project_info_structure = self.get_table_structure('project_info')
            available_columns = [col['name'] for col in project_info_structure]
            logger.info(f"project_info表可用列: {available_columns}")
            
            # 开始事务
            if self.begin_transaction():
                transaction_started = True
                logger.info("事务开始成功")
            else:
                raise DatabaseError("无法开始数据库事务")
            
            # 查询所有project_info表中的记录
            logger.info("查询project_info表中已有的项目记录")
            project_info_records = self.execute_query("SELECT project_id FROM project_info")
            
            # 获取需要合并的项目ID列表
            project_ids_to_merge = [record.get('project_id') for record in project_info_records if record.get('project_id')]
            result['projects_processed'] = len(project_ids_to_merge)
            logger.info(f"找到 {result['projects_processed']} 个需要合并字段的项目记录")
            
            # 定义需要合并的字段映射
            fields_to_merge = [
                'name', 'code', 'description', 'location', 'survey_stage', 
                'construction_unit', 'survey_unit', 'coordinate_system', 
                'elevation_system', 'responsible_person'
            ]
            
            # 过滤出实际存在的字段
            actual_merge_fields = [field for field in fields_to_merge if field in available_columns]
            logger.info(f"实际需要合并的字段: {actual_merge_fields}")
            
            # 对每个需要合并的项目记录进行处理
            for project_id in project_ids_to_merge:
                try:
                    # 查询projects表中对应项目的数据
                    project_data = self.execute_query(
                        "SELECT * FROM projects WHERE project_id = ?",
                        (project_id,)
                    )
                    
                    if not project_data:
                        logger.warning(f"在projects表中未找到项目ID: {project_id}")
                        continue
                    
                    project = project_data[0]
                    logger.info(f"处理项目ID: {project_id}, 名称: {project.get('name', '未命名')}")
                    
                    # 构建UPDATE语句，只更新存在的字段
                    update_fields = []
                    update_params = []
                    
                    for field in actual_merge_fields:
                        if field in project and project[field]:
                            update_fields.append(f"{field} = ?")
                            update_params.append(project[field])
                    
                    # 只有当有字段需要更新时才执行UPDATE
                    if update_fields:
                        # 添加更新时间戳
                        update_fields.append("updated_at = ?")
                        update_params.append(datetime.now().isoformat())
                        update_params.append(project_id)
                        
                        update_clause = ', '.join(update_fields)
                        update_query = f"UPDATE project_info SET {update_clause} WHERE project_id = ?"
                        
                        affected_rows = self.execute_update(update_query, tuple(update_params))
                        if affected_rows > 0:
                            result['fields_merged'] += 1
                            logger.info(f"成功合并项目ID {project_id} 的字段，影响行数: {affected_rows}")
                        else:
                            logger.info(f"项目ID {project_id} 无字段需要更新")
                    else:
                        logger.info(f"项目ID {project_id} 无有效字段需要合并")
                    
                except Exception as merge_error:
                    logger.error(f"合并项目ID {project_id} 的字段时出错: {str(merge_error)}")
                    # 继续处理其他项目
                    continue
            
            # 提交事务
            if transaction_started:
                self.commit_transaction()
                logger.info("事务提交成功")
            
            result['success'] = True
            result['message'] = "项目信息字段合并成功"
            logger.info(f"项目信息字段合并完成: 处理 {result['projects_processed']} 个项目, 成功合并 {result['fields_merged']} 条记录的字段")
            
        except Exception as e:
            # 回滚事务
            if transaction_started:
                try:
                    self.rollback_transaction()
                    logger.warning("事务回滚成功")
                except Exception as rollback_error:
                    logger.error(f"事务回滚失败: {str(rollback_error)}")
            
            error_msg = f"项目信息字段合并失败: {str(e)}"
            result['message'] = error_msg
            logger.error(error_msg, exc_info=True)
            # 重新抛出异常，让调用方处理
            raise DatabaseError(error_msg) from e
        
        return result

    def migrate_drilling_data(self) -> Dict[str, Any]:
        """
        迁移旧表数据到新表
        
        Returns:
            迁移结果状态
        """
        result = {
            "success": False,
            "message": "",
            "drillings_migrated": 0,
            "strata_migrated": 0
        }
        
        try:
            self.begin_transaction()
            
            # 检查旧表是否存在
            tables = self.get_tables()
            
            # 迁移drillings和drilling_data表数据到drilling_points表
            if 'drillings' in tables:
                # 先查询所有drillings数据
                drillings = self.execute_query("SELECT * FROM drillings")
                
                for drill in drillings:
                    # 查询对应的drilling_data数据（如果有）
                    drilling_data = {}
                    if 'drilling_data' in tables:
                        drilling_data_rows = self.execute_query(
                            "SELECT * FROM drilling_data WHERE drill_id = ?", 
                            (drill['id'],)
                        )
                        if drilling_data_rows:
                            drilling_data = drilling_data_rows[0]
                    
                    # 构建插入数据
                    insert_data = {
                        'project_id': drill['project_id'],
                        'point_code': drill['code'],
                        'point_type': '钻孔',
                        'x_coordinate': drill['x_coordinate'],
                        'y_coordinate': drill['y_coordinate'],
                        'elevation': drilling_data.get('ground_elevation', 0),
                        'location': drill['location'],
                        'z_coordinate': drill['z_coordinate'],
                        'final_depth': drill['depth'],
                        'diameter': drill['diameter'],
                        'drilling_date': drill['drilling_date'],
                        'description': drill['description'],
                        'drill_number': drilling_data.get('drill_number'),
                        'drill_name': drilling_data.get('drill_name'),
                        'ground_elevation': drilling_data.get('ground_elevation'),
                        'drill_depth': drilling_data.get('drill_depth'),
                        'status': 'active'
                    }
                    
                    # 插入到新表
                    self.execute_update(
                        """
                        INSERT INTO drilling_points 
                        (project_id, point_code, point_type, x_coordinate, y_coordinate, 
                         elevation, location, z_coordinate, final_depth, diameter, 
                         drilling_date, description, drill_number, drill_name, 
                         ground_elevation, drill_depth, status)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        tuple(insert_data.values())
                    )
                    
                    result['drillings_migrated'] += 1
            
            # 迁移strata表数据到drilling_strata表
            if 'strata' in tables:
                # 先查询所有strata数据
                strata = self.execute_query("SELECT * FROM strata")
                
                for stratum in strata:
                    # 插入到新表
                    self.execute_update(
                        """
                        INSERT INTO drilling_strata 
                        (drilling_point_id, name, description, top_depth, bottom_depth, 
                         color, moisture_content, density, permeability)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            stratum['drilling_id'],  # 注意：这里直接使用drilling_id，假设ID映射关系存在
                            stratum['name'],
                            stratum['description'],
                            stratum['top_depth'],
                            stratum['bottom_depth'],
                            stratum['color'],
                            stratum['moisture_content'],
                            stratum['density'],
                            stratum['permeability']
                        )
                    )
                    
                    result['strata_migrated'] += 1
            
            # 更新野外试验表外键
            if 'field_tests' in tables:
                self.execute_update(
                    "ALTER TABLE field_tests RENAME COLUMN drilling_id TO drilling_point_id"
                )
            
            self.commit_transaction()
            result['success'] = True
            result['message'] = f"成功迁移 {result['drillings_migrated']} 个钻孔数据和 {result['strata_migrated']} 个地层数据"
            
        except Exception as e:
            self.rollback_transaction()
            result['message'] = f"迁移失败: {str(e)}"
            logger.error(f"数据迁移失败: {str(e)}")
        
        return result
    
    def get_database_info(self) -> Dict[str, Any]:
        """
        获取数据库信息
        
        Returns:
            数据库信息字典
        """
        return {
            "version": "1.1.0",
            "tables": self.get_tables() if self.is_connected else [],
            "last_updated": datetime.now().isoformat(),
            "data_migration": "已完成表结构合并: drilling_points(合并了drillings/drilling_data), drilling_strata(合并了strata)",
            "connected": self.is_connected,
            "db_path": self.db_path
        }