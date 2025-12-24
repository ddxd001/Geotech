#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
土工试验模块
实现土工试验的输入、统计、计算、输出功能
"""

import sys
import os
import json
import pandas as pd
import numpy as np
from datetime import datetime, date
from typing import List, Dict, Any, Optional

from src.database.db_manager import DatabaseManager


class GeotechTestModule:
    """
    土工试验模块类
    实现土工试验的全流程管理
    """
    
    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        """
        初始化土工试验模块
        
        Args:
            db_manager: 数据库管理器实例，如未提供则创建新实例
        """
        self.db_manager = db_manager or DatabaseManager()
        if not self.db_manager.is_connected:
            self.db_manager.connect()
        
        # 设置数据保存目录
        self.data_dir = r"D:/1/Geotech/data"
        os.makedirs(self.data_dir, exist_ok=True)
        
        # 设置子目录
        self.sample_list_dir = os.path.join(self.data_dir, "sample_list")
        self.delivery_order_dir = os.path.join(self.data_dir, "delivery_order")
        self.test_report_dir = os.path.join(self.data_dir, "test_report")
        self.visualization_dir = os.path.join(self.data_dir, "visualization")
        self.analysis_report_dir = os.path.join(self.data_dir, "analysis_report")
        
        # 创建子目录
        for dir_path in [self.sample_list_dir, self.delivery_order_dir, self.test_report_dir, 
                        self.visualization_dir, self.analysis_report_dir]:
            os.makedirs(dir_path, exist_ok=True)
    
    def close(self):
        """
        关闭模块，释放资源
        """
        if self.db_manager and self.db_manager.is_connected:
            self.db_manager.disconnect()
    
    # =========================================================================
    # 1. 取样清单生成功能
    # =========================================================================
    
    def generate_sample_list(self, borehole_code: str, sample_info_list: List[Dict[str, Any]], 
                           save_excel: bool = True) -> pd.DataFrame:
        """
        生成取样清单
        
        Args:
            borehole_code: 钻孔/探井编号
            sample_info_list: 取样信息列表
            save_excel: 是否保存为Excel文件
            
        Returns:
            pd.DataFrame: 取样清单数据
        """
        try:
            # 校验钻孔存在性
            borehole_query = "SELECT id FROM drilling_points WHERE point_code = ?"
            borehole_result = self.db_manager.execute_query(borehole_query, (borehole_code,))
            
            if not borehole_result:
                raise ValueError(f"钻孔/探井{borehole_code}不存在，请先录入基础信息")
            
            borehole_id = borehole_result[0]['id']
            
            # 删除该钻孔原有的所有取样记录
            delete_query = "DELETE FROM samples WHERE drilling_id = ?"
            self.db_manager.execute_update(delete_query, (borehole_id,))
            print(f"已删除钻孔{borehole_code}的所有原有取样记录")
            
            sample_data = []
            
            for idx, info in enumerate(sample_info_list):
                # 生成样品编号
                sample_code = f"{borehole_code}-{info['depth']}-{info['lithology']}-{idx+1}"
                
                # 准备样品数据
                sample_date = info['date']
                if isinstance(sample_date, str):
                    sample_date = datetime.strptime(sample_date, '%Y-%m-%d').date()
                elif isinstance(sample_date, datetime):
                    sample_date = sample_date.date()
                
                # 插入样品数据到数据库
                sample_insert_query = """
                    INSERT INTO samples (drilling_id, sample_code, sample_type, sample_depth, 
                                       lithology, sample_weight, sampler, sample_date, 
                                       preservation_status, description)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """
                sample_params = (
                    borehole_id,
                    sample_code,
                    info['sample_type'],
                    info['depth'],
                    info['lithology'],
                    info['weight'],
                    info['sampler'],
                    sample_date.isoformat(),
                    info.get('state', '完好'),
                    info.get('remark', '')
                )
                
                self.db_manager.execute_update(sample_insert_query, sample_params)
                
                # 收集Excel数据
                sample_data.append({
                    '样品编号': sample_code,
                    '所属钻孔/探井': borehole_code,
                    '取样深度(m)': info['depth'],
                    '样品类型': info['sample_type'],
                    '岩性': info['lithology'],
                    '样品重量(kg)': info['weight'],
                    '取样人': info['sampler'],
                    '取样日期': sample_date.isoformat(),
                    '样品状态': info.get('state', '完好'),
                    '备注': info.get('remark', '')
                })
            
            # 生成DataFrame
            df_sample = pd.DataFrame(sample_data)
            
            # 保存Excel
            if save_excel:
                excel_path = os.path.join(self.sample_list_dir, f"取样清单_{borehole_code}_{date.today()}.xlsx")
                df_sample.to_excel(excel_path, index=False, engine='openpyxl')
                print(f"取样清单已保存：{excel_path}")
            
            return df_sample
        except Exception as e:
            print(f"生成取样清单失败: {e}")
            raise
    
    # =========================================================================
    # 2. 送样单编制功能
    # =========================================================================
    
    def generate_delivery_order(self, sample_codes: List[str], lab_name: str, deliverer: str, 
                              delivery_date: str, receive_person: str = '', 
                              delivery_code: str = None, save_excel: bool = True, 
                              project_id: int = None) -> tuple:
        """
        生成送样单+试验任务分配
        
        Args:
            sample_codes: 样品编号列表
            lab_name: 试验室名称
            deliverer: 送样人
            delivery_date: 送样日期
            receive_person: 接收人
            save_excel: 是否保存为Excel文件
            
        Returns:
            tuple: (送样单数据DataFrame, 试验任务数据DataFrame)
        """
        try:
            # 生成送样单编号
            if not delivery_code:
                # 自动生成唯一送样单编号
                today = date.today().strftime('%Y%m%d')
                base_code = f"SY{today}"
                
                # 查询当天最大序号
                max_seq_query = "SELECT MAX(CAST(SUBSTR(delivery_code, INSTR(delivery_code, '-') + 1) AS INTEGER)) as max_seq FROM delivery_order WHERE delivery_code LIKE ?"
                max_seq_result = self.db_manager.execute_query(max_seq_query, (f"{base_code}%",))
                max_seq = max_seq_result[0]['max_seq'] or 0
                
                delivery_code = f"{base_code}-{max_seq + 1}"
            else:
                # 检查手动输入的编号是否已存在
                check_query = "SELECT COUNT(*) as count FROM delivery_order WHERE delivery_code = ?"
                check_result = self.db_manager.execute_query(check_query, (delivery_code,))
                if check_result[0]['count'] > 0:
                    raise ValueError(f"送样单编号{delivery_code}已存在，请重新输入")
            
            # 岩性-试验项目匹配规则
            lithology_test_mapping = {
                '黏土': [
                    ('物理性质', '天然含水率', '常规'),
                    ('物理性质', '天然密度', '常规'),
                    ('界限含水量', '液限', '碟式仪法'),
                    ('界限含水量', '塑限', '搓条法'),
                    ('力学性质', '固结试验', '高压固结(800kPa)'),
                    ('力学性质', '剪切试验', '直剪固结快剪'),
                    ('力学性质', '无侧限抗压强度', '常规')
                ],
                '粉砂': [
                    ('物理性质', '天然含水率', '常规'),
                    ('物理性质', '天然密度', '常规'),
                    ('易溶盐分析', '易溶盐总量', '重量法'),
                    ('易溶盐分析', '阳离子分析', 'Na+/K+/Ca2+/Mg2+'),
                    ('易溶盐分析', '阴离子分析', 'Cl-/SO42-/HCO3-/CO32-')
                ],
                '砾砂': [
                    ('颗粒分析', '粗粒土颗粒分析', '筛分法'),
                    ('物理性质', '天然密度', '常规')
                ],
                '粉质黏土': [
                    ('物理性质', '天然含水率', '常规'),
                    ('界限含水量', '液限', '碟式仪法'),
                    ('界限含水量', '塑限', '搓条法'),
                    ('特殊试验', '湿陷系数', '单线法'),
                    ('特殊试验', '有机质含量', '重铬酸钾容量法')
                ]
            }
            
            # 送样单数据+试验任务数据
            delivery_data = []
            test_task_data = []
            
            # 转换日期格式
            delivery_date_obj = datetime.strptime(delivery_date, '%Y-%m-%d').date() if isinstance(delivery_date, str) else delivery_date
            
            # 遍历样品列表，为每个样品生成独立的送样单记录，使用不同的送样单编号
            for sample_index, sample_code in enumerate(sample_codes):
                # 为每个样品生成唯一的送样单编号
                sample_delivery_code = f"{delivery_code}-{sample_index + 1}"
                
                # 获取样品信息
                sample_query = """
                    SELECT s.id, s.lithology, dp.point_code 
                    FROM samples s 
                    JOIN drilling_points dp ON s.drilling_id = dp.id 
                    WHERE s.sample_code = ?
                """
                sample_result = self.db_manager.execute_query(sample_query, (sample_code,))
                
                if not sample_result:
                    raise ValueError(f"样品{sample_code}不存在")
                
                sample_id = sample_result[0]['id']
                lithology = sample_result[0]['lithology']
                borehole_code = sample_result[0]['point_code']
                
                # 写入送样单
                if project_id:
                    delivery_insert_query = """
                        INSERT INTO delivery_order (delivery_code, sample_id, lab_name, deliverer, 
                                                  delivery_date, receive_person, project_id)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """
                    delivery_params = (
                        sample_delivery_code,
                        sample_id,
                        lab_name,
                        deliverer,
                        delivery_date_obj.isoformat(),
                        receive_person,
                        project_id
                    )
                else:
                    delivery_insert_query = """
                        INSERT INTO delivery_order (delivery_code, sample_id, lab_name, deliverer, 
                                                  delivery_date, receive_person)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """
                    delivery_params = (
                        sample_delivery_code,
                        sample_id,
                        lab_name,
                        deliverer,
                        delivery_date_obj.isoformat(),
                        receive_person
                    )
                
                self.db_manager.execute_update(delivery_insert_query, delivery_params)
                delivery_id = self.db_manager.execute_query("SELECT last_insert_rowid() as id")[0]['id']
                
                # 匹配试验项目
                test_items = lithology_test_mapping.get(lithology, [])
                
                # 如果没有匹配到试验项目，尝试使用默认试验项目
                if not test_items:
                    # 为所有样品添加默认试验项目
                    test_items = [
                        ('物理性质', '天然含水率', '常规'),
                        ('物理性质', '天然密度', '常规')
                    ]
                    print(f"岩性{lithology}没有匹配到试验项目，使用默认试验项目")
                
                for test_cat, test_name, test_subtype in test_items:
                    # 获取试验项目ID
                    test_type_query = """
                        SELECT id, test_standard FROM test_type_dict 
                        WHERE test_category = ? AND test_name = ? AND test_subtype = ?
                    """
                    test_type_result = self.db_manager.execute_query(
                        test_type_query, (test_cat, test_name, test_subtype)
                    )
                    
                    if test_type_result:
                        test_type_id = test_type_result[0]['id']
                        test_standard = test_type_result[0]['test_standard']
                        
                        # 试验参数
                        test_params = {}
                        if test_name == '固结试验':
                            test_params = {'压力等级(kPa)': [50, 100, 200, 400, 800], '稳定标准': '24h'}
                        elif test_name == '剪切试验':
                            test_params = {'法向压力(kPa)': [50, 100, 200, 300], '剪切速率(mm/min)': 0.8}
                        elif test_name == '粗粒土颗粒分析':
                            test_params = {'筛孔尺寸(mm)': [60, 40, 20, 10, 5, 2, 1, 0.5, 0.25, 0.075]}
                        
                        # 写入试验任务
                        test_assignment_insert_query = """
                            INSERT INTO test_assignment (delivery_id, test_type_id, test_params, is_required)
                            VALUES (?, ?, ?, ?)
                        """
                        test_assignment_params = (
                            delivery_id,
                            test_type_id,
                            json.dumps(test_params, ensure_ascii=False),
                            1
                        )
                        
                        self.db_manager.execute_update(test_assignment_insert_query, test_assignment_params)
                        
                        # 收集试验任务数据
                        test_task_data.append({
                            '送样单编号': sample_delivery_code,
                            '样品编号': sample_code,
                            '试验大类': test_cat,
                            '试验名称': test_name,
                            '试验子类型': test_subtype,
                            '试验参数': json.dumps(test_params, ensure_ascii=False),
                            '是否必做': '是',
                            '试验标准': test_standard
                        })
                    else:
                        print(f"警告：试验项目{test_cat}-{test_name}-{test_subtype}未配置，跳过该试验项目")
                        # 即使试验项目未配置，也添加到试验任务数据中
                        test_task_data.append({
                            '送样单编号': sample_delivery_code,
                            '样品编号': sample_code,
                            '试验大类': test_cat,
                            '试验名称': test_name,
                            '试验子类型': test_subtype,
                            '试验参数': '{}',
                            '是否必做': '是',
                            '试验标准': '未配置'
                        })
                
            # 收集送样单数据
            delivery_data.append({
                '送样单编号': sample_delivery_code,
                '样品编号': sample_code,
                '所属钻孔/探井': borehole_code,
                '取样深度(m)': self._get_sample_depth(sample_code),
                '岩性': lithology,
                '样品类型': self._get_sample_type(sample_code),
                '送样试验室': lab_name,
                '送样人': deliverer,
                '送样日期': delivery_date_obj.isoformat(),
                '接收人': receive_person
            })
            
            # 生成DataFrame
            df_delivery = pd.DataFrame(delivery_data)
            df_test_task = pd.DataFrame(test_task_data)
            
            # 保存Excel
            if save_excel:
                excel_path = os.path.join(self.delivery_order_dir, f"送样单_{delivery_code}.xlsx")
                with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
                    df_delivery.to_excel(writer, sheet_name='送样单', index=False)
                    df_test_task.to_excel(writer, sheet_name='试验任务', index=False)
                print(f"送样单已保存：{excel_path}")
            
            return df_delivery, df_test_task
        except Exception as e:
            print(f"生成送样单失败: {e}")
            raise
    
    def _get_sample_depth(self, sample_code: str) -> float:
        """
        获取样品深度
        """
        sample_query = "SELECT sample_depth FROM samples WHERE sample_code = ?"
        result = self.db_manager.execute_query(sample_query, (sample_code,))
        return result[0]['sample_depth'] if result else 0.0
    
    def _get_sample_type(self, sample_code: str) -> str:
        """
        获取样品类型
        """
        sample_query = "SELECT sample_type FROM samples WHERE sample_code = ?"
        result = self.db_manager.execute_query(sample_query, (sample_code,))
        return result[0]['sample_type'] if result else ''
    
    # =========================================================================
    # 3. 试验室报告导入 + 计算指标功能
    # =========================================================================
    
    def import_raw_data(self, excel_path: str, delivery_code: str) -> int:
        """
        导入试验室原始数据（兼容多种格式）
        
        Args:
            excel_path: Excel文件路径
            delivery_code: 送样单编号
            
        Returns:
            int: 导入成功的记录数
        """
        return self.import_test_data(excel_path, delivery_code, "default")
    
    def import_test_data(self, file_path: str, delivery_code: str, import_format: str) -> int:
        """
        导入试验数据（支持多种格式）
        
        Args:
            file_path: 文件路径
            delivery_code: 送样单编号
            import_format: 导入格式
                - "default": 默认格式（试验室标准模板）
                - "nanjing_soil": 南京土壤仪器厂土工试验原始数据
                - "lizheng": 理正工程地质勘察软件
                - "huaning": 华宁岩土勘察软件
                - "company_excel": 公司自用土工试验报告Excel
                - "manual": 手动输入数据
        
        Returns:
            int: 导入成功的记录数
        """
        try:
            # 根据不同格式选择解析器
            if import_format == "nanjing_soil":
                test_data_list = self._parse_nanjing_soil_data(file_path)
            elif import_format == "lizheng":
                test_data_list = self._parse_lizheng_data(file_path)
            elif import_format == "huaning":
                test_data_list = self._parse_huaning_data(file_path)
            elif import_format == "company_excel":
                test_data_list = self._parse_company_excel(file_path)
            elif import_format == "manual":
                test_data_list = self._parse_manual_data(file_path)
            else:  # default格式
                test_data_list = self._parse_default_format(file_path)
            
            # 导入数据到数据库
            imported_count = self._import_data_to_db(test_data_list, delivery_code)
            
            print(f"成功导入{imported_count}条试验数据，格式: {import_format}")
            return imported_count
        except Exception as e:
            print(f"导入试验数据失败: {e}")
            raise
    
    def _parse_default_format(self, excel_path: str) -> list:
        """
        解析默认格式的试验数据
        
        Args:
            excel_path: Excel文件路径
        
        Returns:
            list: 试验数据列表
        """
        df_raw = pd.read_excel(excel_path, engine='openpyxl', sheet_name='原始数据')
        test_data_list = []
        
        for _, row in df_raw.iterrows():
            sample_code = row['样品编号']
            test_name = row['试验名称']
            test_subtype = row['试验子类型']
            raw_data_str = row['原始数据']
            test_date = row['试验日期']
            lab_technician = row['试验员']
            report_code = row['报告编号']
            
            try:
                raw_data = json.loads(raw_data_str)
            except Exception as e:
                print(f"样品{sample_code}的{test_name}原始数据格式错误，跳过: {e}")
                continue
            
            test_data_list.append({
                'sample_code': sample_code,
                'test_name': test_name,
                'test_subtype': test_subtype,
                'raw_data': raw_data,
                'test_date': test_date,
                'lab_technician': lab_technician,
                'report_code': report_code
            })
        
        return test_data_list
    
    def _parse_nanjing_soil_data(self, file_path: str) -> list:
        """
        解析南京土壤仪器厂土工试验原始数据
        
        Args:
            file_path: 文件路径
        
        Returns:
            list: 试验数据列表
        """
        # 南京土壤仪器厂数据格式解析
        # 假设格式为Excel，包含特定的工作表和列名
        df = pd.read_excel(file_path, engine='openpyxl')
        test_data_list = []
        
        # 映射表：南京土壤仪器厂字段名 -> 系统字段名
        field_mapping = {
            '样品号': 'sample_code',
            '试验项目': 'test_name',
            '试验方法': 'test_subtype',
            '试验日期': 'test_date',
            '试验员': 'lab_technician',
            '报告编号': 'report_code'
        }
        
        for _, row in df.iterrows():
            try:
                # 提取基本信息
                sample_code = row['样品号']
                test_name = row['试验项目']
                test_subtype = row['试验方法']
                test_date = row['试验日期']
                lab_technician = row['试验员']
                report_code = row['报告编号']
                
                # 根据试验类型提取原始数据
                raw_data = {}
                
                if test_name == '天然含水率':
                    raw_data = {
                        '天然含水率(%)': row['含水率(%)'],
                        '盒号': row['盒号'],
                        '盒重(g)': row['盒重(g)'],
                        '盒+湿土重(g)': row['盒+湿土重(g)'],
                        '盒+干土重(g)': row['盒+干土重(g)']
                    }
                elif test_name == '天然密度':
                    raw_data = {
                        '天然密度(g/cm³)': row['密度(g/cm³)'],
                        '环刀号': row['环刀号'],
                        '环刀体积(cm³)': row['环刀体积(cm³)'],
                        '环刀+土重(g)': row['环刀+土重(g)'],
                        '环刀重(g)': row['环刀重(g)']
                    }
                elif test_name == '颗粒分析':
                    # 颗粒分析数据需要特殊处理
                    raw_data = {
                        '粒径(mm)': [0.075, 0.25, 0.5, 1, 2, 5, 10, 20, 40, 60],
                        '通过率(%)': [row[f'通过率{i}(%)'] for i in range(1, 11)]
                    }
                elif test_name == '界限含水量':
                    raw_data = {
                        '液限(%)': row['液限(%)'],
                        '塑限(%)': row['塑限(%)'],
                        '天然含水率(%)': row['天然含水率(%)']
                    }
                elif test_name == '剪切试验':
                    raw_data = {
                        '法向压力(kPa)': [50, 100, 200, 300],
                        '剪切强度(kPa)': [row[f'剪切强度{i}(kPa)'] for i in range(1, 5)]
                    }
                elif test_name == '固结试验':
                    raw_data = {
                        '压力(kPa)': [50, 100, 200, 400, 800],
                        '孔隙比': [row[f'孔隙比{i}'] for i in range(1, 6)]
                    }
                else:
                    # 其他试验类型的默认处理
                    raw_data = {'原始数据': str(row.to_dict())}
                
                test_data_list.append({
                    'sample_code': sample_code,
                    'test_name': test_name,
                    'test_subtype': test_subtype,
                    'raw_data': raw_data,
                    'test_date': test_date,
                    'lab_technician': lab_technician,
                    'report_code': report_code
                })
            except KeyError as e:
                print(f"解析南京土壤仪器厂数据时缺少字段: {e}")
                continue
        
        return test_data_list
    
    def _parse_lizheng_data(self, file_path: str) -> list:
        """
        解析理正工程地质勘察软件的试验数据
        
        Args:
            file_path: 文件路径
        
        Returns:
            list: 试验数据列表
        """
        # 理正软件数据格式解析
        # 假设理正软件导出的是Excel文件，包含特定格式
        df = pd.read_excel(file_path, engine='openpyxl')
        test_data_list = []
        
        for _, row in df.iterrows():
            try:
                sample_code = row['样品编号']
                test_name = row['试验名称']
                test_subtype = row['试验方法']
                test_date = row['试验日期']
                lab_technician = row['试验人员']
                report_code = row['报告编号']
                
                # 理正软件的数据格式处理
                raw_data = {}
                
                if test_name == '物理性质试验':
                    raw_data = {
                        '天然含水率(%)': row['含水率(%)'],
                        '天然密度(g/cm³)': row['密度(g/cm³)'],
                        '土粒比重': row['土粒比重'],
                        '干密度(g/cm³)': row['干密度(g/cm³)'],
                        '孔隙比': row['孔隙比'],
                        '饱和度(%)': row['饱和度(%)']
                    }
                elif test_name == '界限含水率试验':
                    raw_data = {
                        '液限(%)': row['液限(%)'],
                        '塑限(%)': row['塑限(%)'],
                        '塑性指数': row['塑性指数'],
                        '液性指数': row['液性指数']
                    }
                elif test_name == '剪切试验':
                    raw_data = {
                        '法向压力(kPa)': [50, 100, 200, 300],
                        '剪切强度(kPa)': [row['τ1'], row['τ2'], row['τ3'], row['τ4']]
                    }
                else:
                    raw_data = {'原始数据': str(row.to_dict())}
                
                test_data_list.append({
                    'sample_code': sample_code,
                    'test_name': test_name,
                    'test_subtype': test_subtype,
                    'raw_data': raw_data,
                    'test_date': test_date,
                    'lab_technician': lab_technician,
                    'report_code': report_code
                })
            except Exception as e:
                print(f"解析理正软件数据失败: {e}")
                continue
        
        return test_data_list
    
    def _parse_huaning_data(self, file_path: str) -> list:
        """
        解析华宁岩土勘察软件的试验数据
        
        Args:
            file_path: 文件路径
        
        Returns:
            list: 试验数据列表
        """
        # 华宁软件数据格式解析
        # 假设华宁软件导出的是Excel文件
        df = pd.read_excel(file_path, engine='openpyxl')
        test_data_list = []
        
        for _, row in df.iterrows():
            try:
                sample_code = row['样品编号']
                test_name = row['试验名称']
                test_subtype = row['试验方法']
                test_date = row['试验日期']
                lab_technician = row['试验员']
                report_code = row['报告编号']
                
                # 华宁软件的数据格式处理
                raw_data = {}
                
                if test_name == '颗粒分析':
                    raw_data = {
                        '粒径(mm)': [float(col.split('mm')[0]) for col in df.columns if 'mm' in col and '通过率' not in col],
                        '通过率(%)': [row[col] for col in df.columns if '通过率' in col]
                    }
                elif test_name == '物理性质':
                    raw_data = {
                        '天然含水率(%)': row['含水率(%)'],
                        '天然密度(g/cm³)': row['密度(g/cm³)'],
                        '土粒比重': row['土粒比重']
                    }
                else:
                    raw_data = {'原始数据': str(row.to_dict())}
                
                test_data_list.append({
                    'sample_code': sample_code,
                    'test_name': test_name,
                    'test_subtype': test_subtype,
                    'raw_data': raw_data,
                    'test_date': test_date,
                    'lab_technician': lab_technician,
                    'report_code': report_code
                })
            except Exception as e:
                print(f"解析华宁软件数据失败: {e}")
                continue
        
        return test_data_list
    
    def _parse_company_excel(self, file_path: str) -> list:
        """
        解析公司自用土工试验报告Excel文件
        
        Args:
            file_path: 文件路径
        
        Returns:
            list: 试验数据列表
        """
        # 公司自用Excel格式解析
        # 假设公司自用格式包含多个工作表，每个工作表对应一种试验类型
        test_data_list = []
        excel_file = pd.ExcelFile(file_path, engine='openpyxl')
        
        # 遍历所有工作表
        for sheet_name in excel_file.sheet_names:
            df = pd.read_excel(excel_file, sheet_name=sheet_name)
            
            for _, row in df.iterrows():
                try:
                    sample_code = row['样品编号']
                    test_date = row['试验日期']
                    lab_technician = row['试验员']
                    report_code = row['报告编号']
                    
                    # 根据工作表名确定试验类型
                    test_name_map = {
                        '物理性质试验': '物理性质',
                        '界限含水率试验': '界限含水量',
                        '颗粒分析试验': '颗粒分析',
                        '剪切试验': '剪切试验',
                        '固结试验': '固结试验',
                        '易溶盐分析': '易溶盐分析',
                        '湿陷性试验': '湿陷系数'
                    }
                    
                    test_name = test_name_map.get(sheet_name, sheet_name)
                    test_subtype = row.get('试验方法', '常规')
                    
                    # 根据试验类型提取原始数据
                    raw_data = {}
                    
                    if sheet_name == '物理性质试验':
                        raw_data = {
                            '天然含水率(%)': row['含水率(%)'],
                            '天然密度(g/cm³)': row['密度(g/cm³)'],
                            '土粒比重': row['土粒比重']
                        }
                    elif sheet_name == '界限含水率试验':
                        raw_data = {
                            '液限(%)': row['液限(%)'],
                            '塑限(%)': row['塑限(%)'],
                            '天然含水率(%)': row['天然含水率(%)']
                        }
                    elif sheet_name == '颗粒分析试验':
                        raw_data = {
                            '粒径(mm)': [0.075, 0.25, 0.5, 1, 2, 5, 10, 20, 40, 60],
                            '通过率(%)': [row[f'P{i}'] for i in range(1, 11)]
                        }
                    elif sheet_name == '剪切试验':
                        raw_data = {
                            '法向压力(kPa)': [50, 100, 200, 300],
                            '剪切强度(kPa)': [row[f'τ{i}'] for i in range(1, 5)]
                        }
                    elif sheet_name == '固结试验':
                        raw_data = {
                            '压力(kPa)': [50, 100, 200, 400, 800],
                            '孔隙比': [row[f'e{i}'] for i in range(1, 6)]
                        }
                    elif sheet_name == '易溶盐分析':
                        raw_data = {
                            '易溶盐总量(%)': row['易溶盐总量(%)'],
                            'pH值': row['pH值'],
                            '阳离子分析': f"Na+/K+: {row['Na+K+']}, Ca2+: {row['Ca2+']}, Mg2+: {row['Mg2+']}",
                            '阴离子分析': f"Cl-: {row['Cl-']}, SO42-: {row['SO42-']}, HCO3-: {row['HCO3-']}"
                        }
                    elif sheet_name == '湿陷性试验':
                        raw_data = {
                            '天然状态下高度(mm)': row['h0(mm)'],
                            '加压后高度(mm)': row['hp(mm)'],
                            '浸水后高度(mm)': row['hs(mm)']
                        }
                    else:
                        raw_data = {'原始数据': str(row.to_dict())}
                    
                    test_data_list.append({
                        'sample_code': sample_code,
                        'test_name': test_name,
                        'test_subtype': test_subtype,
                        'raw_data': raw_data,
                        'test_date': test_date,
                        'lab_technician': lab_technician,
                        'report_code': report_code
                    })
                except Exception as e:
                    print(f"解析公司自用Excel数据失败: {e}")
                    continue
        
        return test_data_list
    
    def _parse_manual_data(self, file_path: str) -> list:
        """
        解析手动输入的试验数据（JSON格式）
        
        Args:
            file_path: 文件路径
        
        Returns:
            list: 试验数据列表
        """
        # 手动输入数据格式为JSON文件
        with open(file_path, 'r', encoding='utf-8') as f:
            manual_data = json.load(f)
        
        return manual_data
    
    def _import_data_to_db(self, test_data_list: list, delivery_code: str) -> int:
        """
        将试验数据导入到数据库
        
        Args:
            test_data_list: 试验数据列表
            delivery_code: 送样单编号
        
        Returns:
            int: 导入成功的记录数
        """
        imported_count = 0
        
        # 检查送样单是否存在
        delivery_query = "SELECT id FROM delivery_order WHERE delivery_code = ?"
        delivery_result = self.db_manager.execute_query(delivery_query, (delivery_code,))
        
        if not delivery_result:
            # 如果送样单不存在，创建一个新的送样单
            try:
                # 生成送样单记录
                insert_delivery_query = """
                    INSERT INTO delivery_order (delivery_code, lab_name, deliverer, delivery_date, receive_person)
                    VALUES (?, ?, ?, ?, ?)
                """
                insert_delivery_params = (
                    delivery_code,
                    "默认试验室",
                    "默认送样人",
                    date.today().isoformat(),
                    "默认接收人"
                )
                self.db_manager.execute_update(insert_delivery_query, insert_delivery_params)
                delivery_result = self.db_manager.execute_query(delivery_query, (delivery_code,))
                print(f"已创建新的送样单: {delivery_code}")
            except Exception as e:
                print(f"创建送样单失败: {e}")
                raise ValueError(f"送样单{delivery_code}不存在，且创建新送样单失败")
        
        delivery_id = delivery_result[0]['id']
        
        for test_data in test_data_list:
            sample_code = test_data['sample_code']
            test_name = test_data['test_name']
            test_subtype = test_data['test_subtype']
            raw_data = test_data['raw_data']
            test_date = test_data['test_date']
            lab_technician = test_data['lab_technician']
            report_code = test_data['report_code']
            
            try:
                # 检查样品是否存在
                sample_query = "SELECT id FROM samples WHERE sample_code = ?"
                sample_result = self.db_manager.execute_query(sample_query, (sample_code,))
                
                if not sample_result:
                    # 样品不存在，尝试从样品编号中提取送样单编号
                    # 假设样品编号格式为：送样单编号-序号
                    try:
                        # 提取送样单编号
                        extracted_delivery_code = sample_code.split('-')[0]
                        print(f"样品{sample_code}不存在，尝试提取送样单编号: {extracted_delivery_code}")
                        
                        # 检查提取的送样单编号是否与输入的送样单编号匹配
                        if extracted_delivery_code == delivery_code:
                            # 匹配，创建新样品
                            # 生成样品深度和岩性信息
                            sample_depth = float(sample_code.split('-')[1]) if len(sample_code.split('-')) > 1 else 0.0
                            lithology = "默认岩性"
                            
                            # 插入样品记录
                            insert_sample_query = """
                                INSERT INTO samples (drilling_id, sample_code, sample_type, sample_depth, 
                                                   lithology, sample_weight, sampler, sample_date, 
                                                   preservation_status, description)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """
                            insert_sample_params = (
                                1,  # 默认钻孔ID为1
                                sample_code,
                                "原状样",
                                sample_depth,
                                lithology,
                                5.0,  # 默认重量
                                "系统导入",
                                date.today().isoformat(),
                                "完好",
                                f"从送样单{delivery_code}导入"
                            )
                            self.db_manager.execute_update(insert_sample_query, insert_sample_params)
                            sample_result = self.db_manager.execute_query(sample_query, (sample_code,))
                            print(f"已创建新样品: {sample_code}")
                        else:
                            print(f"样品{sample_code}不存在，且送样单编号不匹配，跳过")
                            continue
                    except Exception as e:
                        print(f"创建样品{sample_code}失败: {e}")
                        continue
                
                # 检查试验类型是否配置
                test_type_query = """
                    SELECT id, test_category FROM test_type_dict 
                    WHERE test_name = ? AND test_subtype = ?
                """
                test_type_result = self.db_manager.execute_query(
                    test_type_query, (test_name, test_subtype)
                )
                
                if not test_type_result:
                    print(f"试验项目{test_name}-{test_subtype}未配置，跳过")
                    continue
                
                test_type_id = test_type_result[0]['id']
                test_category = test_type_result[0]['test_category']
                
                # 检查试验任务是否分配
                test_assignment_query = """
                    SELECT id FROM test_assignment 
                    WHERE delivery_id = ? AND test_type_id = ?
                """
                test_assignment_result = self.db_manager.execute_query(
                    test_assignment_query, (delivery_id, test_type_id)
                )
                
                if not test_assignment_result:
                    # 如果试验任务未分配，创建一个新的试验任务
                    try:
                        insert_assignment_query = """
                            INSERT INTO test_assignment (delivery_id, test_type_id, test_status, assigned_date)
                            VALUES (?, ?, ?, ?)
                        """
                        insert_assignment_params = (
                            delivery_id,
                            test_type_id,
                            "已完成",
                            date.today().isoformat()
                        )
                        self.db_manager.execute_update(insert_assignment_query, insert_assignment_params)
                        test_assignment_result = self.db_manager.execute_query(
                            test_assignment_query, (delivery_id, test_type_id)
                        )
                        print(f"已创建新的试验任务: {test_name}-{test_subtype}")
                    except Exception as e:
                        print(f"创建试验任务失败: {e}")
                        continue
                
                test_assignment_id = test_assignment_result[0]['id']
                
                # 写入原始数据表
                test_raw_insert_query = """
                    INSERT INTO test_raw_data (test_assignment_id, raw_data, test_date, 
                                            lab_technician, report_code)
                    VALUES (?, ?, ?, ?, ?)
                """
                test_raw_params = (
                    test_assignment_id,
                    json.dumps(raw_data, ensure_ascii=False),
                    test_date.isoformat() if isinstance(test_date, date) else test_date,
                    lab_technician,
                    report_code
                )
                
                self.db_manager.execute_update(test_raw_insert_query, test_raw_params)
                test_raw_id = self.db_manager.execute_query("SELECT last_insert_rowid() as id")[0]['id']
                
                # 计算派生指标
                calc_indexes = self._calc_derived_indexes(test_category, test_name, raw_data)
                
                # 写入计算指标
                if calc_indexes:
                    calc_data_insert_query = """
                        INSERT INTO test_calc_data (test_raw_id, calc_indexes)
                        VALUES (?, ?)
                    """
                    calc_data_params = (
                        test_raw_id,
                        json.dumps(calc_indexes, ensure_ascii=False)
                    )
                    
                    self.db_manager.execute_update(calc_data_insert_query, calc_data_params)
                
                imported_count += 1
            except Exception as e:
                print(f"导入数据失败: {e}")
                continue
        
        return imported_count
    
    def _calc_derived_indexes(self, test_category: str, test_name: str, 
                            raw_data: Dict[str, Any]) -> Dict[str, float]:
        """
        计算派生指标
        
        Args:
            test_category: 试验大类
            test_name: 试验名称
            raw_data: 原始数据
            
        Returns:
            Dict[str, float]: 计算指标字典
        """
        calc_indexes = {}
        
        # 1. 物理性质计算指标
        if test_category == '物理性质':
            w = raw_data.get('天然含水率(%)')
            rho = raw_data.get('天然密度(g/cm³)')
            
            if w and rho:
                rho_d = rho / (1 + w/100)  # 干密度
                Gs = raw_data.get('土粒比重', 2.7)
                e = Gs * 1 / rho_d - 1  # 孔隙比
                
                calc_indexes['干密度(g/cm³)'] = round(rho_d, 3)
                calc_indexes['孔隙比'] = round(e, 3)
        
        # 2. 界限含水量计算指标
        elif test_category == '界限含水量':
            wl = raw_data.get('液限(%)')
            wp = raw_data.get('塑限(%)')
            w = raw_data.get('天然含水率(%)')
            
            if wl and wp:
                Ip = wl - wp  # 塑性指数
                calc_indexes['塑性指数'] = round(Ip, 1)
                
                if w:
                    Il = (w - wp) / (wl - wp) if (wl - wp) != 0 else 0  # 液性指数
                    calc_indexes['液性指数'] = round(Il, 3)
        
        # 3. 固结试验计算指标
        elif test_name == '固结试验':
            p_list = raw_data.get('压力(kPa)', [])
            e_list = raw_data.get('孔隙比', [])
            
            if len(p_list) >= 2 and len(e_list) >= 2:
                p1, p2 = 100, 200
                if p1 in p_list and p2 in p_list:
                    idx1 = p_list.index(p1)
                    idx2 = p_list.index(p2)
                    e1, e2 = e_list[idx1], e_list[idx2]
                    
                    a1_2 = (e1 - e2) / (p2 - p1) * 1000  # 压缩系数(MPa^-1)
                    Es1_2 = (1 + e1) / a1_2  # 压缩模量(MPa)
                    
                    calc_indexes['压缩系数a1-2(MPa^-1)'] = round(a1_2, 4)
                    calc_indexes['压缩模量Es1-2(MPa)'] = round(Es1_2, 2)
                
                # 先期固结压力
                calc_indexes['先期固结压力(kPa)'] = round(self._calc_preconsolidation_pressure(p_list, e_list), 0)
        
        # 4. 剪切试验计算指标
        elif test_name == '剪切试验':
            sigma_list = raw_data.get('法向压力(kPa)', [])
            tau_list = raw_data.get('剪切强度(kPa)', [])
            
            if len(sigma_list) >= 3 and len(tau_list) >= 3:
                try:
                    from scipy import stats
                    slope, intercept, r_value, _, _ = stats.linregress(sigma_list, tau_list)
                    c = intercept  # 黏聚力(kPa)
                    phi = np.degrees(np.arctan(slope))  # 内摩擦角(°)
                    
                    calc_indexes['黏聚力c(kPa)'] = round(c, 1)
                    calc_indexes['内摩擦角φ(°)'] = round(phi, 1)
                    calc_indexes['拟合R²'] = round(r_value**2, 3)
                except ImportError:
                    # 如果scipy.stats不可用，使用numpy的线性回归作为替代
                    A = np.vstack([sigma_list, np.ones(len(sigma_list))]).T
                    slope, intercept = np.linalg.lstsq(A, tau_list, rcond=None)[0]
                    c = intercept  # 黏聚力(kPa)
                    phi = np.degrees(np.arctan(slope))  # 内摩擦角(°)
                    
                    calc_indexes['黏聚力c(kPa)'] = round(c, 1)
                    calc_indexes['内摩擦角φ(°)'] = round(phi, 1)
                    # 无法计算R²，留空
                    calc_indexes['拟合R²'] = -1
        
        # 5. 易溶盐分析计算指标
        elif test_category == '易溶盐分析':
            total_salt = raw_data.get('易溶盐总量(%)')
            
            if total_salt:
                if total_salt < 0.1:
                    salt_level = '非盐渍土'
                elif total_salt < 0.2:
                    salt_level = '弱盐渍土'
                elif total_salt < 0.5:
                    salt_level = '中盐渍土'
                else:
                    salt_level = '强盐渍土'
                
                calc_indexes['盐化程度'] = salt_level
        
        # 6. 颗粒分析计算指标
        elif test_name == '粗粒土颗粒分析':
            d_list = raw_data.get('粒径(mm)', [])
            p_list = raw_data.get('通过率(%)', [])
            
            if len(d_list) >= 3 and len(p_list) >= 3:
                d10 = self._get_d_by_p(p_list, d_list, 10)
                d30 = self._get_d_by_p(p_list, d_list, 30)
                d60 = self._get_d_by_p(p_list, d_list, 60)
                
                if d10 and d30 and d60 and d10 != 0:
                    Cu = d60 / d10
                    Cc = (d30**2) / (d10 * d60)
                    
                    calc_indexes['d10(mm)'] = round(d10, 3)
                    calc_indexes['d30(mm)'] = round(d30, 3)
                    calc_indexes['d60(mm)'] = round(d60, 3)
                    calc_indexes['不均匀系数Cu'] = round(Cu, 1)
                    calc_indexes['曲率系数Cc'] = round(Cc, 1)
                    
                    if Cu >= 5 and 1 <= Cc <= 3:
                        gradation = '良好级配'
                    else:
                        gradation = '不良级配'
                    
                    calc_indexes['级配判定'] = gradation
        
        # 7. 湿陷性试验计算指标
        elif test_name == '湿陷系数':
            h0 = raw_data.get('天然状态下高度(mm)')
            hp = raw_data.get('加压后高度(mm)')
            hs = raw_data.get('浸水后高度(mm)')
            
            if h0 and hp and hs:
                delta_s = (hp - hs) / h0
                calc_indexes['湿陷系数δs'] = round(delta_s, 4)
                calc_indexes['湿陷性判定'] = '湿陷性' if delta_s >= 0.015 else '非湿陷性'
        
        return calc_indexes
    
    def _get_d_by_p(self, p_list: List[float], d_list: List[float], target_p: float) -> float:
        """
        根据通过率获取对应粒径
        
        Args:
            p_list: 通过率列表
            d_list: 粒径列表
            target_p: 目标通过率
            
        Returns:
            float: 对应粒径
        """
        sorted_pairs = sorted(zip(p_list, d_list), key=lambda x: x[0])
        p_sorted = [x[0] for x in sorted_pairs]
        d_sorted = [x[1] for x in sorted_pairs]
        
        if target_p <= min(p_sorted):
            return d_sorted[0]
        elif target_p >= max(p_sorted):
            return d_sorted[-1]
        else:
            return np.interp(target_p, p_sorted, d_sorted)
    
    def _calc_preconsolidation_pressure(self, p_list: List[float], e_list: List[float]) -> float:
        """
        简化计算先期固结压力
        
        Args:
            p_list: 压力列表
            e_list: 孔隙比列表
            
        Returns:
            float: 先期固结压力
        """
        try:
            log_p = np.log10(p_list)
            second_deriv = np.gradient(np.gradient(e_list, log_p), log_p)
            inflection_idx = np.argmax(np.abs(second_deriv))
            pc = p_list[inflection_idx]
            return round(pc, 0)
        except:
            return 0
    
    # =========================================================================
    # 4. 可视化分析功能
    # =========================================================================
    
    def generate_chart(self, test_raw_id: int, chart_type: str) -> str:
        """
        生成图表
        
        Args:
            test_raw_id: 原始数据ID
            chart_type: 图表类型
            
        Returns:
            str: 图表保存路径
        """
        try:
            import matplotlib.pyplot as plt
            plt.rcParams['font.sans-serif'] = ['SimHei']  # 中文显示
            plt.rcParams['axes.unicode_minus'] = False
            
            # 从数据库读取数据
            test_raw_query = """
                SELECT trd.raw_data, ta.id as ta_id, tt.test_name, tt.test_subtype
                FROM test_raw_data trd
                JOIN test_assignment ta ON trd.test_assignment_id = ta.id
                JOIN test_type_dict tt ON ta.test_type_id = tt.id
                WHERE trd.id = ?
            """
            test_raw_result = self.db_manager.execute_query(test_raw_query, (test_raw_id,))
            
            if not test_raw_result:
                raise ValueError(f"原始数据ID{test_raw_id}不存在")
            
            raw_data = json.loads(test_raw_result[0]['raw_data'])
            test_name = test_raw_result[0]['test_name']
            test_subtype = test_raw_result[0]['test_subtype']
            
            # 获取样品信息
            sample_query = """
                SELECT s.sample_code
                FROM samples s
                JOIN delivery_order do ON s.id = do.sample_id
                JOIN test_assignment ta ON do.id = ta.delivery_id
                WHERE ta.id = ?
            """
            sample_result = self.db_manager.execute_query(sample_query, (test_raw_result[0]['ta_id'],))
            
            if not sample_result:
                raise ValueError("无法获取样品信息")
            
            sample_code = sample_result[0]['sample_code']
            
            chart_path = ""
            
            # 1. 级配曲线
            if chart_type == '级配曲线':
                d_list = raw_data.get('粒径(mm)', [])
                p_list = raw_data.get('通过率(%)', [])
                
                if not d_list or not p_list:
                    raise ValueError("颗粒分析原始数据缺失")
                
                fig, ax = plt.subplots(figsize=(10, 6))
                ax.semilogx(d_list, p_list, 'b-', linewidth=2, marker='o', markersize=6, label='级配曲线')
                
                # 标注特征粒径（从数据库读取计算指标）
                calc_data_query = """
                    SELECT calc_indexes FROM test_calc_data 
                    WHERE test_raw_id = ?
                """
                calc_data_result = self.db_manager.execute_query(calc_data_query, (test_raw_id,))
                
                if calc_data_result:
                    calc_indexes = json.loads(calc_data_result[0]['calc_indexes'])
                    d10 = calc_indexes.get('d10(mm)')
                    d30 = calc_indexes.get('d30(mm)')
                    d60 = calc_indexes.get('d60(mm)')
                    
                    if d10:
                        ax.axvline(x=d10, color='r', linestyle='--', label=f'd10={d10:.3f}mm')
                    if d30:
                        ax.axvline(x=d30, color='g', linestyle='--', label=f'd30={d30:.3f}mm')
                    if d60:
                        ax.axvline(x=d60, color='orange', linestyle='--', label=f'd60={d60:.3f}mm')
                
                ax.set_xlabel('粒径(mm)（对数坐标）', fontsize=12)
                ax.set_ylabel('通过率(%)', fontsize=12)
                ax.set_title(f'{sample_code} 粗粒土级配曲线', fontsize=14, fontweight='bold')
                ax.grid(True, which="both", ls="-", alpha=0.3)
                ax.legend(loc='best')
                
                chart_path = os.path.join(self.visualization_dir, f"{sample_code}_级配曲线.png")
                plt.savefig(chart_path, dpi=300, bbox_inches='tight')
                plt.close()
            
            # 2. 固结曲线
            elif chart_type == '固结曲线':
                p_list = raw_data.get('压力(kPa)', [])
                e_list = raw_data.get('孔隙比', [])
                
                if not p_list or not e_list:
                    raise ValueError("固结试验原始数据缺失")
                
                fig, ax = plt.subplots(figsize=(10, 6))
                log_p = np.log10(p_list)
                ax.plot(log_p, e_list, 'b-', linewidth=2, marker='s', markersize=6, label='e-logp曲线')
                
                # 标注计算指标
                calc_data_query = """
                    SELECT calc_indexes FROM test_calc_data 
                    WHERE test_raw_id = ?
                """
                calc_data_result = self.db_manager.execute_query(calc_data_query, (test_raw_id,))
                
                if calc_data_result:
                    calc_indexes = json.loads(calc_data_result[0]['calc_indexes'])
                    a1_2 = calc_indexes.get('压缩系数a1-2(MPa^-1)')
                    Es1_2 = calc_indexes.get('压缩模量Es1-2(MPa)')
                    pc = calc_indexes.get('先期固结压力(kPa)')
                    
                    if a1_2 and Es1_2:
                        ax.text(0.05, 0.95, f'a1-2={a1_2}MPa^-1\nEs1-2={Es1_2}MPa', 
                                transform=ax.transAxes, fontsize=10, verticalalignment='top',
                                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
                    if pc:
                        ax.axvline(x=np.log10(pc), color='r', linestyle='--', label=f'先期固结压力={pc}kPa')
                
                ax.set_xlabel('压力log10(p/kPa)', fontsize=12)
                ax.set_ylabel('孔隙比e', fontsize=12)
                ax.set_title(f'{sample_code} 固结试验e-logp曲线', fontsize=14, fontweight='bold')
                ax.grid(True, alpha=0.3)
                ax.legend(loc='best')
                
                chart_path = os.path.join(self.visualization_dir, f"{sample_code}_固结曲线.png")
                plt.savefig(chart_path, dpi=300, bbox_inches='tight')
                plt.close()
            
            # 3. 剪切曲线
            elif chart_type == '剪切曲线':
                from scipy import stats
                
                sigma_list = raw_data.get('法向压力(kPa)', [])
                tau_list = raw_data.get('剪切强度(kPa)', [])
                
                if not sigma_list or not tau_list:
                    raise ValueError("剪切试验原始数据缺失")
                
                fig, ax = plt.subplots(figsize=(10, 6))
                ax.scatter(sigma_list, tau_list, color='red', s=50, label='试验数据')
                
                slope, intercept, r_value, _, _ = stats.linregress(sigma_list, tau_list)
                sigma_fit = np.linspace(0, max(sigma_list)*1.1, 100)
                tau_fit = intercept + slope * sigma_fit
                
                ax.plot(sigma_fit, tau_fit, 'b-', linewidth=2, label='拟合直线')
                
                # 标注计算指标
                calc_data_query = """
                    SELECT calc_indexes FROM test_calc_data 
                    WHERE test_raw_id = ?
                """
                calc_data_result = self.db_manager.execute_query(calc_data_query, (test_raw_id,))
                
                if calc_data_result:
                    calc_indexes = json.loads(calc_data_result[0]['calc_indexes'])
                    c = calc_indexes.get('黏聚力c(kPa)')
                    phi = calc_indexes.get('内摩擦角φ(°)')
                    
                    if c and phi:
                        ax.text(0.05, 0.95, f'黏聚力c={c}kPa\n内摩擦角φ={phi}°', 
                                transform=ax.transAxes, fontsize=10, verticalalignment='top',
                                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
                
                ax.set_xlabel('法向压力σ(kPa)', fontsize=12)
                ax.set_ylabel('剪切强度τ(kPa)', fontsize=12)
                ax.set_title(f'{sample_code} 剪切试验τ-σ曲线', fontsize=14, fontweight='bold')
                ax.grid(True, alpha=0.3)
                ax.legend(loc='best')
                
                chart_path = os.path.join(self.visualization_dir, f"{sample_code}_剪切曲线.png")
                plt.savefig(chart_path, dpi=300, bbox_inches='tight')
                plt.close()
            
            # 记录可视化路径至数据库
            visualization_insert_query = """
                INSERT INTO test_visualization (test_raw_id, chart_type, chart_path, chart_config)
                VALUES (?, ?, ?, ?)
            """
            visualization_params = (
                test_raw_id,
                chart_type,
                chart_path,
                json.dumps({'figsize': (10,6), 'dpi': 300})
            )
            
            self.db_manager.execute_update(visualization_insert_query, visualization_params)
            print(f"{chart_type}生成完成：{chart_path}")
            
            return chart_path
        except Exception as e:
            print(f"生成图表失败: {e}")
            raise
    
    # =========================================================================
    # 5. 全指标统计分析功能
    # =========================================================================
    
    def analyze_by_lithology(self, lithology: str, save_report: bool = True) -> Dict[str, Any]:
        """
        按岩性统计指标
        
        Args:
            lithology: 岩性
            save_report: 是否保存报告
            
        Returns:
            Dict[str, Any]: 分析报告
        """
        try:
            # 从数据库查询数据
            samples_query = "SELECT id FROM samples WHERE lithology = ?"
            samples_result = self.db_manager.execute_query(samples_query, (lithology,))
            
            if not samples_result:
                raise ValueError(f"数据库中未找到岩性为{lithology}的样品")
            
            sample_ids = [sample['id'] for sample in samples_result]
            
            # 收集指标
            all_raw_indexes = {}
            all_calc_indexes = {}
            
            for sample_id in sample_ids:
                # 获取该样品的所有原始数据
                test_raw_query = """
                    SELECT trd.id as trd_id, trd.raw_data, tt.test_name, tt.test_subtype, tt.test_category
                    FROM test_raw_data trd
                    JOIN test_assignment ta ON trd.test_assignment_id = ta.id
                    JOIN delivery_order do ON ta.delivery_id = do.id
                    JOIN test_type_dict tt ON ta.test_type_id = tt.id
                    WHERE do.sample_id = ?
                """
                test_raw_result = self.db_manager.execute_query(test_raw_query, (sample_id,))
                
                for trd in test_raw_result:
                    raw_data = json.loads(trd['raw_data'])
                    test_name = trd['test_name']
                    test_subtype = trd['test_subtype']
                    
                    # 原始指标
                    for key, value in raw_data.items():
                        if isinstance(value, (int, float)) and not np.isnan(value):
                            index_key = f"{test_name}-{test_subtype}-{key}"
                            if index_key not in all_raw_indexes:
                                all_raw_indexes[index_key] = []
                            all_raw_indexes[index_key].append(value)
                    
                    # 计算指标
                    calc_data_query = "SELECT calc_indexes FROM test_calc_data WHERE test_raw_id = ?"
                    calc_data_result = self.db_manager.execute_query(calc_data_query, (trd['trd_id'],))
                    
                    if calc_data_result:
                        calc_indexes = json.loads(calc_data_result[0]['calc_indexes'])
                        for key, value in calc_indexes.items():
                            if isinstance(value, (int, float)) and not np.isnan(value):
                                index_key = f"计算指标-{key}"
                                if index_key not in all_calc_indexes:
                                    all_calc_indexes[index_key] = []
                                all_calc_indexes[index_key].append(value)
            
            # 统计计算
            stats_result = {}
            
            for index_key, values in all_raw_indexes.items():
                arr = np.array(values)
                stats_result[index_key] = {
                    '样本数': len(arr),
                    '均值': round(np.mean(arr), 3),
                    '标准差': round(np.std(arr, ddof=1), 3),
                    '最大值': round(np.max(arr), 3),
                    '最小值': round(np.min(arr), 3),
                    '变异系数': round(np.std(arr, ddof=1)/np.mean(arr), 3) if np.mean(arr) != 0 else 0
                }
            
            for index_key, values in all_calc_indexes.items():
                arr = np.array(values)
                stats_result[index_key] = {
                    '样本数': len(arr),
                    '均值': round(np.mean(arr), 3),
                    '标准差': round(np.std(arr, ddof=1), 3),
                    '最大值': round(np.max(arr), 3),
                    '最小值': round(np.min(arr), 3),
                    '变异系数': round(np.std(arr, ddof=1)/np.mean(arr), 3) if np.mean(arr) != 0 else 0
                }
            
            # 生成分析报告
            analysis_report = {
                '岩性': lithology,
                '统计时间': date.today().strftime('%Y-%m-%d'),
                '样本总数': len(sample_ids),
                '统计指标': stats_result,
                '工程评价': self._generate_engineering_evaluation(lithology, stats_result)
            }
            
            # 保存报告
            if save_report:
                df_stats = pd.DataFrame.from_dict(stats_result, orient='index')
                excel_path = os.path.join(self.analysis_report_dir, f"{lithology}_试验指标统计报告_{date.today()}.xlsx")
                
                with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
                    df_stats.to_excel(writer, sheet_name='指标统计', index_label='指标名称')
                    df_evaluation = pd.DataFrame([analysis_report['工程评价']], columns=['工程评价'])
                    df_evaluation.to_excel(writer, sheet_name='工程评价', index=False)
                
                print(f"统计报告已保存：{excel_path}")
            
            return analysis_report
        except Exception as e:
            print(f"统计分析失败: {e}")
            raise
    
    def _generate_engineering_evaluation(self, lithology: str, stats_result: Dict[str, Any]) -> str:
        """
        生成工程评价
        
        Args:
            lithology: 岩性
            stats_result: 统计结果
            
        Returns:
            str: 工程评价
        """
        evaluation = []
        
        if lithology == '黏土':
            ip_mean = stats_result.get('计算指标-塑性指数', {}).get('均值', 0)
            a1_2_mean = stats_result.get('计算指标-压缩系数a1-2(MPa^-1)', {}).get('均值', 0)
            c_mean = stats_result.get('计算指标-黏聚力c(kPa)', {}).get('均值', 0)
            phi_mean = stats_result.get('计算指标-内摩擦角φ(°)', {}).get('均值', 0)
            
            evaluation.append(f"1. 塑性指数均值为{ip_mean}，")
            if ip_mean < 10:
                evaluation.append("属于粉质黏土，塑性较低；")
            elif ip_mean < 17:
                evaluation.append("属于黏土，塑性中等；")
            else:
                evaluation.append("属于高塑性黏土，塑性较高；")
            
            evaluation.append(f"2. 压缩系数a1-2均值为{a1_2_mean}MPa^-1，")
            if a1_2_mean < 0.1:
                evaluation.append("属于低压缩性土；")
            elif a1_2_mean < 0.5:
                evaluation.append("属于中压缩性土；")
            else:
                evaluation.append("属于高压缩性土；")
            
            evaluation.append(f"3. 抗剪强度指标：黏聚力均值为{c_mean}kPa，内摩擦角均值为{phi_mean}°，")
            if c_mean > 50 and phi_mean > 20:
                evaluation.append("抗剪强度较高，工程性质较好。")
            else:
                evaluation.append("抗剪强度中等，需根据具体工程情况评估。")
        
        elif lithology == '粉砂':
            w_mean = stats_result.get('物理性质-常规-天然含水率(%)', {}).get('均值', 0)
            rho_mean = stats_result.get('物理性质-常规-天然密度(g/cm³)', {}).get('均值', 0)
            
            evaluation.append(f"1. 天然含水率均值为{w_mean}%，")
            if w_mean < 10:
                evaluation.append("含水率较低；")
            elif w_mean < 20:
                evaluation.append("含水率中等；")
            else:
                evaluation.append("含水率较高；")
            
            evaluation.append(f"2. 天然密度均值为{rho_mean}g/cm³，")
            if rho_mean > 2.0:
                evaluation.append("密度较大，压缩性较低；")
            else:
                evaluation.append("密度中等，需注意其工程性质。")
        
        elif lithology == '砾砂':
            cu_mean = stats_result.get('计算指标-不均匀系数Cu', {}).get('均值', 0)
            cc_mean = stats_result.get('计算指标-曲率系数Cc', {}).get('均值', 0)
            
            evaluation.append(f"1. 不均匀系数Cu均值为{cu_mean}，曲率系数Cc均值为{cc_mean}，")
            if cu_mean >= 5 and 1 <= cc_mean <= 3:
                evaluation.append("级配良好，")
            else:
                evaluation.append("级配不良，")
            
            evaluation.append("作为地基持力层时，承载力较高，压缩性较低。")
        
        elif lithology == '粉质黏土':
            ip_mean = stats_result.get('计算指标-塑性指数', {}).get('均值', 0)
            il_mean = stats_result.get('计算指标-液性指数', {}).get('均值', 0)
            
            evaluation.append(f"1. 塑性指数均值为{ip_mean}，")
            if ip_mean < 10:
                evaluation.append("接近粉土，")
            else:
                evaluation.append("属于粉质黏土，")
            
            evaluation.append(f"2. 液性指数均值为{il_mean}，")
            if il_mean < 0:
                evaluation.append("处于坚硬状态；")
            elif il_mean < 0.25:
                evaluation.append("处于硬塑状态；")
            elif il_mean < 0.75:
                evaluation.append("处于可塑状态；")
            elif il_mean < 1.0:
                evaluation.append("处于软塑状态；")
            else:
                evaluation.append("处于流塑状态；")
        
        else:
            evaluation.append(f"岩性为{lithology}，")
            evaluation.append("相关试验指标统计结果见报告，")
            evaluation.append("工程性质需结合具体指标进一步分析。")
        
        return ''.join(evaluation)
    
    # =========================================================================
    # 6. 其他辅助功能
    # =========================================================================
    
    def get_all_lithologies(self) -> List[str]:
        """
        获取所有岩性
        
        Returns:
            List[str]: 岩性列表
        """
        try:
            lithologies_query = "SELECT DISTINCT lithology FROM samples ORDER BY lithology"
            lithologies_result = self.db_manager.execute_query(lithologies_query)
            return [lithology['lithology'] for lithology in lithologies_result]
        except Exception as e:
            print(f"获取岩性列表失败: {e}")
            return []
    
    def get_test_raw_data_list(self) -> List[Dict[str, Any]]:
        """
        获取所有原始数据列表
        
        Returns:
            List[Dict[str, Any]]: 原始数据列表
        """
        try:
            test_raw_query = """
                SELECT trd.id, s.sample_code, tt.test_name, tt.test_subtype, trd.test_date
                FROM test_raw_data trd
                JOIN test_assignment ta ON trd.test_assignment_id = ta.id
                JOIN delivery_order do ON ta.delivery_id = do.id
                JOIN samples s ON do.sample_id = s.id
                JOIN test_type_dict tt ON ta.test_type_id = tt.id
                ORDER BY trd.test_date DESC
            """
            test_raw_result = self.db_manager.execute_query(test_raw_query)
            return [dict(row) for row in test_raw_result]
        except Exception as e:
            print(f"获取原始数据列表失败: {e}")
            return []


# 测试代码
if __name__ == "__main__":
    # 创建测试实例
    geotech_test = GeotechTestModule()
    
    try:
        # 测试初始化试验项目字典（如果需要）
        print("测试初始化试验项目字典...")
        # geotech_test.init_test_type_dict()
        
        # 测试获取岩性列表
        print("\n测试获取岩性列表...")
        lithologies = geotech_test.get_all_lithologies()
        print(f"岩性列表: {lithologies}")
        
        # 测试获取原始数据列表
        print("\n测试获取原始数据列表...")
        test_raw_list = geotech_test.get_test_raw_data_list()
        print(f"原始数据数量: {len(test_raw_list)}")
        if test_raw_list:
            print(f"第一条原始数据: {test_raw_list[0]}")
            
    except Exception as e:
        print(f"测试失败: {e}")
    finally:
        # 关闭连接
        geotech_test.close()
