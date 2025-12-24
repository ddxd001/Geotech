#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
创建勘探点数据表
"""

import sqlite3
import os

def create_drilling_points_table():
    """创建勘探点数据表"""
    db_path = 'D:/1/Geotech/data/geot.db'
    
    if not os.path.exists(db_path):
        print(f"数据库文件不存在: {db_path}")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 创建勘探点数据表
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS drilling_points (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            point_code TEXT NOT NULL,                    -- 勘探点编号
            point_type TEXT NOT NULL,                    -- 勘探点类型：钻孔/探井/试坑/原位测试点/波速测试孔/取样孔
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

            status TEXT DEFAULT 'active',                -- 状态：active/inactive
            notes TEXT,                                  -- 备注
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            created_by TEXT,
            
            FOREIGN KEY (project_id) REFERENCES projects(id),
            UNIQUE(project_id, point_code)
        )
        """
        
        cursor.execute(create_table_sql)
        
        # 创建索引
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_drilling_points_project ON drilling_points(project_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_drilling_points_coordinates ON drilling_points(x_coordinate, y_coordinate)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_drilling_points_type ON drilling_points(point_type)")
        
        conn.commit()
        conn.close()
        
        print("勘探点数据表创建成功！")
        return True
        
    except Exception as e:
        print(f"创建勘探点数据表时出错: {str(e)}")
        return False

def check_table_exists():
    """检查表是否创建成功"""
    db_path = 'D:/1/Geotech/data/geot.db'
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 检查表是否存在
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='drilling_points';")
        table_exists = cursor.fetchone() is not None
        
        if table_exists:
            # 获取表结构
            cursor.execute("PRAGMA table_info(drilling_points);")
            columns = cursor.fetchall()
            
            print("\n勘探点数据表结构:")
            print("=" * 60)
            for col in columns:
                cid, name, type_, notnull, dflt_value, pk = col
                is_pk = "是" if pk else "否"
                not_null = "NOT NULL" if notnull else "NULL"
                default_value = str(dflt_value) if dflt_value is not None else "NULL"
                print(f"{name:<25} {type_:<15} {not_null:<10} PK:{is_pk:<5} 默认值:{default_value}")
        
        conn.close()
        return table_exists
        
    except Exception as e:
        print(f"检查表结构时出错: {str(e)}")
        return False

if __name__ == "__main__":
    print("开始创建勘探点数据表...")
    
    if create_drilling_points_table():
        print("\n验证表结构...")
        if check_table_exists():
            print("\n勘探点数据表创建并验证成功！")
        else:
            print("\n勘探点数据表创建失败！")
    else:
        print("\n创建勘探点数据表失败！")