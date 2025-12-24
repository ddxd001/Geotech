#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
创建地层数据和试验数据表结构
"""

import sqlite3
import os

def create_strata_and_test_tables():
    """创建地层数据和试验数据表"""
    db_path = 'D:/1/Geotech/data/geot.db'
    
    if not os.path.exists(db_path):
        print(f"数据库文件不存在: {db_path}")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 1. 标准地层库表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS standard_strata (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            stratum_code TEXT NOT NULL UNIQUE,          -- 地层代号，如①₁素填土、②粉质黏土
            stratum_name TEXT NOT NULL,                -- 地层名称
            color TEXT,                                -- 颜色
            state TEXT,                                -- 状态：软塑/可塑/硬塑
            clay_content REAL,                         -- 黏粒含量(%)
            sand_content REAL,                         -- 砂粒含量(%)
            gravel_content REAL,                       -- 砾石含量(%)
            genesis_type TEXT,                         -- 成因类型：残积/冲积/洪积
            special_properties TEXT,                   -- 特殊性质标记：可液化/湿陷性/盐渍土
            description_template TEXT,                  -- 地层描述模板
            region TEXT,                               -- 地区
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # 2. 勘探点地层数据表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS drilling_strata (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            drilling_point_id INTEGER NOT NULL,        -- 关联勘探点ID
            stratum_code TEXT NOT NULL,                 -- 地层代号
            top_depth REAL NOT NULL,                    -- 层顶深度(m)
            bottom_depth REAL NOT NULL,                 -- 层底深度(m)
            thickness REAL NOT NULL,                    -- 层厚(m)
            top_elevation REAL,                         -- 层顶高程
            stratum_epoch TEXT,                         -- 地层时代
            genesis_type TEXT,                          -- 地层成因
            description TEXT,                          -- 地层描述（含夹层、透镜体等）
            layer_order INTEGER,                        -- 层序（自动排序）
            stratum_order INTEGER NOT NULL DEFAULT 1,   -- 地层序号，用于处理同一钻孔有2个以上相同地层编号和地层名称的情况
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id),
            FOREIGN KEY (stratum_code) REFERENCES standard_strata(stratum_code)
        )
        """)
        
        # 3. 剖面图数据管理表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS profile_lines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,                -- 关联项目ID
            profile_name TEXT NOT NULL,                -- 剖面线名称
            start_x REAL NOT NULL,                      -- 起点X坐标
            start_y REAL NOT NULL,                      -- 起点Y坐标
            end_x REAL NOT NULL,                        -- 终点X坐标
            end_y REAL NOT NULL,                        -- 终点Y坐标
            direction REAL,                             -- 剖面方向(度)
            scale TEXT,                                -- 比例尺：1:200/1:500
            distance_threshold REAL,                   -- 距离阈值(m)
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (project_id) REFERENCES projects(project_id)
        )
        """)
        
        # 4. 剖面关联勘探点表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS profile_drilling_points (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            profile_id INTEGER NOT NULL,                -- 剖面线ID
            drilling_point_id INTEGER NOT NULL,         -- 勘探点ID
            distance_to_line REAL,                      -- 到剖面线的距离
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (profile_id) REFERENCES profile_lines(id),
            FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id)
        )
        """)
        
        # 5 标准贯入试验数据表.
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS standard_penetration_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            drilling_point_id INTEGER NOT NULL,         -- 关联勘探点ID
            test_depth REAL NOT NULL,                   -- 试验深度(m)
            blow_count INTEGER NOT NULL,                -- 实测锤击数N
            rod_length_correction REAL,                 -- 杆长校正系数
            water_level_depth REAL,                     -- 地下水位深度(m)
            stratum_code TEXT,                          -- 对应地层代号
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id)
        )
        """)
        
        # 6. 动力触探试验数据表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS dynamic_penetration_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            drilling_point_id INTEGER NOT NULL,         -- 关联勘探点ID
            test_type TEXT NOT NULL,                    -- 类型：轻型/重型/超重型
            test_depth REAL NOT NULL,                   -- 测试深度(m)
            blow_count_per_10cm INTEGER,                 -- 每10cm击数
            rod_length_correction REAL,                 -- 杆长校正值
            stratum_change_point BOOLEAN,               -- 地层变化点标记
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id)
        )
        """)
        
        # 7. 十字板剪切试验数据表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS vane_shear_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            drilling_point_id INTEGER NOT NULL,         -- 关联勘探点ID
            test_depth REAL NOT NULL,                   -- 试验深度(m)
            undisturbed_shear_strength REAL,             -- 原状土剪切强度(kPa)
            remolded_shear_strength REAL,               -- 重塑土剪切强度(kPa)
            sensitivity REAL,                           -- 灵敏度
            shear_rate REAL,                            -- 剪切速率(度/秒)
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id)
        )
        """)
        
        # 8. 载荷试验数据表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS plate_load_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            drilling_point_id INTEGER NOT NULL,         -- 关联勘探点ID
            plate_area REAL NOT NULL,                   -- 承压板面积(m²)
            load_level REAL NOT NULL,                   -- 荷载(kPa)
            settlement REAL NOT NULL,                   -- 沉降量(mm)
            rebound REAL,                               -- 回弹量(mm)
            ultimate_load REAL,                         -- 极限荷载(kPa)
            proportional_limit REAL,                    -- 比例界限(kPa)
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id)
        )
        """)
        
        # 9. 静力触探试验数据表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS cone_penetration_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            drilling_point_id INTEGER NOT NULL,         -- 关联勘探点ID
            test_depth REAL NOT NULL,                   -- 深度(m)
            cone_resistance REAL,                       -- 锥头阻力qc(MPa)
            sleeve_friction REAL,                       -- 侧壁摩阻力fs(kPa)
            friction_ratio REAL,                        -- 摩阻比Rf(%)
            pore_water_pressure REAL,                   -- 孔隙水压力u(kPa)
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id)
        )
        """)
        
        # 10. 波速试验数据表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS wave_velocity_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            drilling_point_id INTEGER NOT NULL,         -- 关联勘探点ID
            test_method TEXT NOT NULL,                  -- 测试方法：跨孔/单孔
            test_depth REAL NOT NULL,                   -- 深度(m)
            compression_wave_velocity REAL,             -- 压缩波速Vp(m/s)
            shear_wave_velocity REAL,                   -- 剪切波速Vs(m/s)
            dynamic_modulus REAL,                       -- 动弹模计算值(MPa)
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id)
        )
        """)
        
        # 11. 旁压试验数据表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS pressuremeter_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            drilling_point_id INTEGER NOT NULL,         -- 关联勘探点ID
            pressuremeter_diameter REAL,               -- 旁压器直径(mm)
            test_depth REAL NOT NULL,                   -- 测试深度(m)
            pressure REAL NOT NULL,                      -- 压力(kPa)
            volume_change REAL NOT NULL,                -- 体积变化(cm³)
            creep_pressure REAL,                        -- 临塑压力(kPa)
            limit_pressure REAL,                        -- 极限压力(kPa)
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id)
        )
        """)
        
        # 12. 渗透试验数据表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS permeability_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            drilling_point_id INTEGER NOT NULL,         -- 关联勘探点ID
            test_type TEXT NOT NULL,                    -- 类型：抽水/注水/变水头
            permeability_coefficient REAL,              -- 渗透系数k(cm/s)
            test_head REAL,                             -- 试验水头(m)
            test_section_length REAL,                   -- 测试段长度(m)
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id)
        )
        """)
        
        # 13. 土工试验数据表 - 物理性质
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS soil_physical_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            drilling_point_id INTEGER NOT NULL,         -- 关联勘探点ID
            stratum_code TEXT NOT NULL,                 -- 地层代号
            water_content REAL,                         -- 含水量ω(%)
            natural_density REAL,                       -- 天然密度ρ(g/cm³)
            specific_gravity REAL,                      -- 比重Gs
            dry_density REAL,                           -- 干密度ρd(g/cm³)
            void_ratio REAL,                            -- 孔隙比e
            porosity REAL,                              -- 孔隙率n(%)
            saturation_degree REAL,                      -- 饱和度Sr(%)
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id)
        )
        """)
        
        # 14. 界限含水量试验数据表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS atterberg_limits_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            drilling_point_id INTEGER NOT NULL,         -- 关联勘探点ID
            stratum_code TEXT NOT NULL,                 -- 地层代号
            liquid_limit REAL,                          -- 液限ωL(%)
            plastic_limit REAL,                         -- 塑限ωP(%)
            plasticity_index REAL,                      -- 塑性指数IP
            liquidity_index REAL,                       -- 液性指数IL
            test_method TEXT,                           -- 测试方法：卡萨格兰德法
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id)
        )
        """)
        
        # 15. 击实试验数据表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS compaction_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            drilling_point_id INTEGER NOT NULL,         -- 关联勘探点ID
            stratum_code TEXT NOT NULL,                 -- 地层代号
            water_content REAL NOT NULL,                -- 含水率(%)
            dry_density REAL NOT NULL,                  -- 对应干密度(g/cm³)
            optimum_moisture_content REAL,              -- 最优含水率(%)
            maximum_dry_density REAL,                   -- 最大干密度(g/cm³)
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id)
        )
        """)
        
        # 16. 固结试验数据表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS consolidation_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            drilling_point_id INTEGER NOT NULL,         -- 关联勘探点ID
            stratum_code TEXT NOT NULL,                 -- 地层代号
            pressure REAL NOT NULL,                      -- 压力p(kPa)
            void_ratio REAL NOT NULL,                   -- 孔隙比e
            compression_coefficient REAL,               -- 压缩系数av(MPa⁻¹)
            compression_modulus REAL,                     -- 压缩模量Es(MPa)
            consolidation_coefficient REAL,             -- 固结系数cv(cm²/s)
            preconsolidation_pressure REAL,             -- 前期固结压力pc(kPa)
            overconsolidation_ratio REAL,                -- 超固结比OCR
            test_type TEXT,                             -- 试验类型：常规/高压
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id)
        )
        """)
        
        # 17. 强度试验数据表 - 三轴压缩
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS triaxial_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            drilling_point_id INTEGER NOT NULL,         -- 关联勘探点ID
            stratum_code TEXT NOT NULL,                 -- 地层代号
            confining_pressure REAL NOT NULL,           -- 围压σ3(kPa)
            deviator_stress REAL NOT NULL,              -- 轴向应力σ1-σ3(kPa)
            pore_water_pressure REAL,                   -- 孔隙水压力u(kPa)
            cohesion REAL,                              -- 黏聚力c(kPa)
            friction_angle REAL,                        -- 内摩擦角φ(°)
            test_type TEXT NOT NULL,                    -- 试验类型：UU/CU/CD
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id)
        )
        """)
        
        # 18. 直剪试验数据表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS direct_shear_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            drilling_point_id INTEGER NOT NULL,         -- 关联勘探点ID
            stratum_code TEXT NOT NULL,                 -- 地层代号
            normal_pressure REAL NOT NULL,              -- 法向压力σ(kPa)
            shear_strength REAL NOT NULL,               -- 剪切强度τ(kPa)
            cohesion REAL,                              -- 黏聚力c(kPa)
            friction_angle REAL,                        -- 内摩擦角φ(°)
            test_type TEXT NOT NULL,                    -- 试验类型：快剪/固结快剪/慢剪
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id)
        )
        """)
        
        # 19. 无测限抗压试验数据表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS unconfined_compression_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            drilling_point_id INTEGER NOT NULL,         -- 关联勘探点ID
            stratum_code TEXT NOT NULL,                 -- 地层代号
            compressive_strength REAL NOT NULL,         -- 抗压强度qu(kPa)
            cohesion REAL,                              -- 黏聚力c(kPa)
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id)
        )
        """)
        
        # 20. 颗粒分析试验数据表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS grain_size_analysis (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            drilling_point_id INTEGER NOT NULL,         -- 关联勘探点ID
            stratum_code TEXT NOT NULL,                 -- 地层代号
            sieve_size REAL NOT NULL,                   -- 筛孔尺寸(mm)
            retained_weight REAL,                       -- 筛余量(g)
            passing_percentage REAL,                     -- 小于某粒径含量(%)
            test_method TEXT,                           -- 测试方法：筛分法/比重计法
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id)
        )
        """)
        
        # 21. 黄土湿陷试验数据表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS loess_collapse_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            drilling_point_id INTEGER NOT NULL,         -- 关联勘探点ID
            stratum_code TEXT NOT NULL,                 -- 地层代号
            pressure_level REAL NOT NULL,               -- 分级压力(kPa)
            collapse_coefficient REAL,                  -- 湿陷系数δs
            self_weight_collapse_coefficient REAL,      -- 自重湿陷系数δzs
            collapse_start_pressure REAL,               -- 湿陷起始压力(kPa)
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id)
        )
        """)
        
        # 22. 易溶盐分析试验数据表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS soluble_salt_analysis (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            drilling_point_id INTEGER NOT NULL,         -- 关联勘探点ID
            stratum_code TEXT NOT NULL,                 -- 地层代号
            ph_value REAL,                              -- pH值
            na_ion_content REAL,                        -- Na⁺含量(mg/kg)
            k_ion_content REAL,                         -- K⁺含量(mg/kg)
            ca_ion_content REAL,                        -- Ca²⁺含量(mg/kg)
            mg_ion_content REAL,                        -- Mg²⁺含量(mg/kg)
            cl_ion_content REAL,                        -- Cl⁻含量(mg/kg)
            so4_ion_content REAL,                       -- SO₄²⁻含量(mg/kg)
            total_salt_content REAL,                    -- 总盐量(mg/kg)
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id)
        )
        """)
        
        # 23. 冻土试验数据表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS frozen_soil_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            drilling_point_id INTEGER NOT NULL,         -- 关联勘探点ID
            stratum_code TEXT NOT NULL,                 -- 地层代号
            natural_water_content REAL,                 -- 天然含水率(%)
            ice_content REAL,                            -- 含冰量(%)
            frost_heave_ratio REAL,                      -- 冻胀率η(%)
            thaw_settlement_coefficient REAL,            -- 融沉系数
            frost_heave_start_water_content REAL,       -- 起始冻胀含水率(%)
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id)
        )
        """)
        
        # 更新表结构 - 只添加不存在的列
        def column_exists(table, column):
            cursor.execute(f"PRAGMA table_info({table})")
            columns = [info[1] for info in cursor.fetchall()]
            return column in columns
        
        # 更新drilling_points表结构
        if not column_exists('drilling_points', 'initial_water_level'):
            cursor.execute("ALTER TABLE drilling_points ADD COLUMN initial_water_level REAL;")
        if not column_exists('drilling_points', 'initial_water_date'):
            cursor.execute("ALTER TABLE drilling_points ADD COLUMN initial_water_date TEXT;")
        if not column_exists('drilling_points', 'stable_water_level'):
            cursor.execute("ALTER TABLE drilling_points ADD COLUMN stable_water_level REAL;")
        if not column_exists('drilling_points', 'stable_water_date'):
            cursor.execute("ALTER TABLE drilling_points ADD COLUMN stable_water_date TEXT;")
        if not column_exists('drilling_points', 'diameter'):
            cursor.execute("ALTER TABLE drilling_points ADD COLUMN diameter REAL;")
        if not column_exists('drilling_points', 'drilling_method'):
            cursor.execute("ALTER TABLE drilling_points ADD COLUMN drilling_method TEXT;")
        if not column_exists('drilling_points', 'responsible_person'):
            cursor.execute("ALTER TABLE drilling_points ADD COLUMN responsible_person TEXT;")
        if not column_exists('drilling_points', 'description'):
            cursor.execute("ALTER TABLE drilling_points ADD COLUMN description TEXT;")
        if not column_exists('drilling_points', 'soil_type'):
            cursor.execute("ALTER TABLE drilling_points ADD COLUMN soil_type TEXT;")
        if not column_exists('drilling_points', 'max_layer_depth'):
            cursor.execute("ALTER TABLE drilling_points ADD COLUMN max_layer_depth REAL;")
        
        # 更新drilling_strata表结构，添加地层时代和地层成因字段
        if not column_exists('drilling_strata', 'stratum_epoch'):
            cursor.execute("ALTER TABLE drilling_strata ADD COLUMN stratum_epoch TEXT;")
        if not column_exists('drilling_strata', 'genesis_type'):
            cursor.execute("ALTER TABLE drilling_strata ADD COLUMN genesis_type TEXT;")
        
        # 创建岩芯回收数据表（如果不存在）
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='core_recovery'")
        if not cursor.fetchone():
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS core_recovery (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                drilling_point_id INTEGER NOT NULL,
                stratum_code TEXT NOT NULL,
                top_depth REAL NOT NULL,
                bottom_depth REAL NOT NULL,
                core_recovery_rate REAL NOT NULL,
                rock_quality_designation REAL,
                description TEXT,
                FOREIGN KEY (drilling_point_id) REFERENCES drilling_points(id),
                FOREIGN KEY (stratum_code) REFERENCES standard_strata(stratum_code)
            )
            """)
        conn.commit()
        conn.close()
        
        print("地层数据和试验数据表创建成功！")
        return True
        
    except Exception as e:
        print(f"创建表时出错: {str(e)}")
        return False

def check_tables_created():
    """检查表是否创建成功"""
    db_path = 'D:/1/Geotech/data/geot.db'
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 检查新创建的表
        new_tables = [
            'standard_strata', 'drilling_strata', 'profile_lines', 'profile_drilling_points',
            'standard_penetration_tests', 'dynamic_penetration_tests', 'vane_shear_tests',
            'plate_load_tests', 'cone_penetration_tests', 'wave_velocity_tests',
            'pressuremeter_tests', 'permeability_tests', 'soil_physical_tests',
            'atterberg_limits_tests', 'compaction_tests', 'consolidation_tests',
            'triaxial_tests', 'direct_shear_tests', 'unconfined_compression_tests',
            'grain_size_analysis', 'loess_collapse_tests', 'soluble_salt_analysis',
            'frozen_soil_tests'
        ]
        
        print("\n检查新创建的表:")
        print("=" * 60)
        
        for table_name in new_tables:
            cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table_name}'")
            table_exists = cursor.fetchone() is not None
            print(f"{table_name}: {'✓ 存在' if table_exists else '✗ 不存在'}")
        
        conn.close()
        
    except Exception as e:
        print(f"检查表时出错: {str(e)}")

if __name__ == "__main__":
    print("开始创建地层数据和试验数据表...")
    
    if create_strata_and_test_tables():
        print("\n验证表结构...")
        check_tables_created()
        print("\n地层数据和试验数据表创建并验证成功！")
    else:
        print("\n创建地层数据和试验数据表失败！")