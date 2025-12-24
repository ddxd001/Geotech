#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Excel导出工具类
实现各种统计表格的Excel格式导出功能
"""

import os
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows

logger = logging.getLogger('excel_exporter')


class ExcelExporter:
    """Excel导出工具类"""
    
    def __init__(self):
        """初始化Excel导出器"""
        self.workbook = None
        self.current_sheet = None
    
    def export_statistical_tables(self, data: Dict[str, Any], 
                                table_types: List[str], 
                                file_path: str) -> bool:
        """
        导出统计表格
        
        Args:
            data: 数据字典
            table_types: 表格类型列表
            file_path: 文件路径
            
        Returns:
            是否成功
        """
        try:
            # 创建工作簿
            self.workbook = Workbook()
            
            # 删除默认工作表
            if 'Sheet' in self.workbook.sheetnames:
                self.workbook.remove(self.workbook['Sheet'])
            
            # 创建各表格
            for table_type in table_types:
                if table_type == "勘探点一览表":
                    self._create_drilling_points_table(data.get('drilling_points', []))
                elif table_type == "地层分布统计表":
                    self._create_strata_distribution_table(data.get('strata_data', []))
                elif table_type == "土工试验汇总表":
                    self._create_soil_test_summary_table(data.get('soil_tests', []))
                elif table_type == "标准贯入试验统计表":
                    self._create_sp_test_statistics_table(data.get('sp_tests', []))
                elif table_type == "静力触探数据统计表":
                    self._create_cpt_statistics_table(data.get('cpt_tests', []))
                elif table_type == "颗粒分析成果表":
                    self._create_grain_analysis_table(data.get('grain_analysis', []))
                elif table_type == "液化判定成果表":
                    self._create_liquefaction_table(data.get('liquefaction_data', []))
                elif table_type == "湿陷性评价汇总表":
                    self._create_collapsibility_table(data.get('collapsibility_data', []))
                elif table_type == "腐蚀性评价结果表":
                    self._create_corrosion_table(data.get('corrosion_data', []))
                elif table_type == "冻胀性统计表":
                    self._create_frost_heave_table(data.get('frost_heave_data', []))
            
            # 保存文件
            self.workbook.save(file_path)
            logger.info(f"统计表格已导出到: {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"导出统计表格失败: {str(e)}")
            return False
    
    def _create_drilling_points_table(self, drilling_points: List[Dict[str, Any]]):
        """创建勘探点一览表"""
        sheet = self.workbook.create_sheet("勘探点一览表")
        
        # 表头
        headers = ["序号", "钻孔编号", "钻孔类型", "X坐标(m)", "Y坐标(m)", 
                  "孔口高程(m)", "钻孔深度(m)", "地下水位(m)", "开孔日期", "终孔日期"]
        
        # 添加表头
        for col, header in enumerate(headers, 1):
            cell = sheet.cell(row=1, column=col, value=header)
            self._apply_header_style(cell)
        
        # 添加数据
        for row_idx, point in enumerate(drilling_points, 2):
            sheet.cell(row=row_idx, column=1, value=row_idx-1)
            sheet.cell(row=row_idx, column=2, value=point.get('drill_no', ''))
            sheet.cell(row=row_idx, column=3, value=point.get('drill_type', ''))
            sheet.cell(row=row_idx, column=4, value=point.get('x_coord', 0))
            sheet.cell(row=row_idx, column=5, value=point.get('y_coord', 0))
            sheet.cell(row=row_idx, column=6, value=point.get('elevation', 0))
            sheet.cell(row=row_idx, column=7, value=point.get('depth', 0))
            sheet.cell(row=row_idx, column=8, value=point.get('water_level', 0))
            sheet.cell(row=row_idx, column=9, value=point.get('start_date', ''))
            sheet.cell(row=row_idx, column=10, value=point.get('end_date', ''))
        
        # 调整列宽
        self._adjust_column_width(sheet)
    
    def _create_strata_distribution_table(self, strata_data: List[Dict[str, Any]]):
        """创建地层分布统计表"""
        sheet = self.workbook.create_sheet("地层分布统计表")
        
        # 表头
        headers = ["地层编号", "地层名称", "成因时代", "层顶深度(m)", "层底深度(m)", 
                  "层厚(m)", "层顶高程(m)", "层底高程(m)", "岩性描述"]
        
        # 添加表头
        for col, header in enumerate(headers, 1):
            cell = sheet.cell(row=1, column=col, value=header)
            self._apply_header_style(cell)
        
        # 添加数据
        for row_idx, stratum in enumerate(strata_data, 2):
            top_depth = stratum.get('top_depth', 0)
            bottom_depth = stratum.get('bottom_depth', 0)
            thickness = bottom_depth - top_depth
            
            sheet.cell(row=row_idx, column=1, value=stratum.get('stratum_code', ''))
            sheet.cell(row=row_idx, column=2, value=stratum.get('stratum_name', ''))
            sheet.cell(row=row_idx, column=3, value=stratum.get('genetic_age', ''))
            sheet.cell(row=row_idx, column=4, value=top_depth)
            sheet.cell(row=row_idx, column=5, value=bottom_depth)
            sheet.cell(row=row_idx, column=6, value=thickness)
            sheet.cell(row=row_idx, column=7, value=stratum.get('top_elevation', 0))
            sheet.cell(row=row_idx, column=8, value=stratum.get('bottom_elevation', 0))
            sheet.cell(row=row_idx, column=9, value=stratum.get('lithology_desc', ''))
        
        # 调整列宽
        self._adjust_column_width(sheet)
    
    def _create_soil_test_summary_table(self, soil_tests: List[Dict[str, Any]]):
        """创建土工试验汇总表"""
        sheet = self.workbook.create_sheet("土工试验汇总表")
        
        # 表头（按规范GB 50021-2001 14.2条要求）
        headers = ["指标名称", "样本个数", "最大值", "最小值", "平均值", 
                  "标准差", "变异系数", "标准值", "统计修正系数"]
        
        # 添加表头
        for col, header in enumerate(headers, 1):
            cell = sheet.cell(row=1, column=col, value=header)
            self._apply_header_style(cell)
        
        # 统计指标列表
        indicators = [
            "天然密度", "天然含水量", "比重", "孔隙比", "饱和度",
            "液限", "塑限", "塑性指数", "液性指数", "压缩系数",
            "压缩模量", "内聚力", "内摩擦角"
        ]
        
        # 添加统计数据
        for row_idx, indicator in enumerate(indicators, 2):
            # 获取该指标的统计数据
            stats = self._calculate_soil_test_statistics(soil_tests, indicator)
            
            sheet.cell(row=row_idx, column=1, value=indicator)
            sheet.cell(row=row_idx, column=2, value=stats.get('sample_count', 0))
            sheet.cell(row=row_idx, column=3, value=stats.get('max_value', 0))
            sheet.cell(row=row_idx, column=4, value=stats.get('min_value', 0))
            sheet.cell(row=row_idx, column=5, value=stats.get('mean_value', 0))
            sheet.cell(row=row_idx, column=6, value=stats.get('std_deviation', 0))
            sheet.cell(row=row_idx, column=7, value=stats.get('variation_coefficient', 0))
            sheet.cell(row=row_idx, column=8, value=stats.get('standard_value', 0))
            sheet.cell(row=row_idx, column=9, value=stats.get('statistical_correction_factor', 0))
        
        # 调整列宽
        self._adjust_column_width(sheet)
    
    def _create_sp_test_statistics_table(self, sp_tests: List[Dict[str, Any]]):
        """创建标准贯入试验统计表"""
        sheet = self.workbook.create_sheet("标准贯入试验统计表")
        
        # 表头
        headers = ["地层编号", "地层名称", "样本个数", "最大击数", "最小击数", 
                  "平均击数", "标准差", "变异系数", "标准值"]
        
        # 添加表头
        for col, header in enumerate(headers, 1):
            cell = sheet.cell(row=1, column=col, value=header)
            self._apply_header_style(cell)
        
        # 按地层分组统计
        strata_stats = self._group_sp_tests_by_stratum(sp_tests)
        
        # 添加统计数据
        row_idx = 2
        for stratum_code, stats in strata_stats.items():
            sheet.cell(row=row_idx, column=1, value=stratum_code)
            sheet.cell(row=row_idx, column=2, value=stats.get('stratum_name', ''))
            sheet.cell(row=row_idx, column=3, value=stats.get('sample_count', 0))
            sheet.cell(row=row_idx, column=4, value=stats.get('max_value', 0))
            sheet.cell(row=row_idx, column=5, value=stats.get('min_value', 0))
            sheet.cell(row=row_idx, column=6, value=stats.get('mean_value', 0))
            sheet.cell(row=row_idx, column=7, value=stats.get('std_deviation', 0))
            sheet.cell(row=row_idx, column=8, value=stats.get('variation_coefficient', 0))
            sheet.cell(row=row_idx, column=9, value=stats.get('standard_value', 0))
            row_idx += 1
        
        # 调整列宽
        self._adjust_column_width(sheet)
    
    def _create_cpt_statistics_table(self, cpt_tests: List[Dict[str, Any]]):
        """创建静力触探数据统计表"""
        sheet = self.workbook.create_sheet("静力触探数据统计表")
        
        # 表头
        headers = ["指标名称", "样本个数", "最大值", "最小值", "平均值", 
                  "标准差", "变异系数", "标准值"]
        
        # 添加表头
        for col, header in enumerate(headers, 1):
            cell = sheet.cell(row=1, column=col, value=header)
            self._apply_header_style(cell)
        
        # 统计指标
        indicators = ["锥尖阻力qc", "侧壁摩阻力fs", "摩阻比Rf"]
        
        # 添加统计数据
        for row_idx, indicator in enumerate(indicators, 2):
            stats = self._calculate_cpt_statistics(cpt_tests, indicator)
            
            sheet.cell(row=row_idx, column=1, value=indicator)
            sheet.cell(row=row_idx, column=2, value=stats.get('sample_count', 0))
            sheet.cell(row=row_idx, column=3, value=stats.get('max_value', 0))
            sheet.cell(row=row_idx, column=4, value=stats.get('min_value', 0))
            sheet.cell(row=row_idx, column=5, value=stats.get('mean_value', 0))
            sheet.cell(row=row_idx, column=6, value=stats.get('std_deviation', 0))
            sheet.cell(row=row_idx, column=7, value=stats.get('variation_coefficient', 0))
            sheet.cell(row=row_idx, column=8, value=stats.get('standard_value', 0))
        
        # 调整列宽
        self._adjust_column_width(sheet)
    
    def _create_grain_analysis_table(self, grain_data: List[Dict[str, Any]]):
        """创建颗粒分析成果表"""
        sheet = self.workbook.create_sheet("颗粒分析成果表")
        
        # 表头
        headers = ["钻孔编号", "取样编号", "取样深度(m)", ">60", "60～40", "40～20", "20～10", "10～5", "5～2", "2.0～0.5", 
                  "0.5～0.25", "0.25～0.075", "<0.075", "土样定名"]
        
        # 添加表头
        for col, header in enumerate(headers, 1):
            cell = sheet.cell(row=1, column=col, value=header)
            self._apply_header_style(cell)
        
        # 添加数据
        for row_idx, sample in enumerate(grain_data, 2):
            sheet.cell(row=row_idx, column=1, value=sample.get('borehole_id', ''))
            sheet.cell(row=row_idx, column=2, value=sample.get('sample_no', ''))
            sheet.cell(row=row_idx, column=3, value=sample.get('sampling_depth', 0))
            sheet.cell(row=row_idx, column=4, value=sample.get('gt_60mm', 0))
            sheet.cell(row=row_idx, column=5, value=sample.get('60_40mm', 0))
            sheet.cell(row=row_idx, column=6, value=sample.get('40_20mm', 0))
            sheet.cell(row=row_idx, column=7, value=sample.get('20_10mm', 0))
            sheet.cell(row=row_idx, column=8, value=sample.get('10_5mm', 0))
            sheet.cell(row=row_idx, column=9, value=sample.get('5_2mm', 0))
            sheet.cell(row=row_idx, column=10, value=sample.get('2_0_0_5mm', 0))
            sheet.cell(row=row_idx, column=11, value=sample.get('0_5_0_25mm', 0))
            sheet.cell(row=row_idx, column=12, value=sample.get('0_25_0_075mm', 0))
            sheet.cell(row=row_idx, column=13, value=sample.get('lt_0_075mm', 0))
            sheet.cell(row=row_idx, column=14, value=sample.get('soil_name', ''))
        
        # 调整列宽
        self._adjust_column_width(sheet)
    
    def _create_liquefaction_table(self, liquefaction_data: List[Dict[str, Any]]):
        """创建液化判定成果表"""
        sheet = self.workbook.create_sheet("液化判定成果表")
        
        # 表头
        headers = ["钻孔编号", "地层编号", "深度(m)", "标准贯入击数", "临界击数", 
                  "液化指数", "液化等级", "判定结果"]
        
        # 添加表头
        for col, header in enumerate(headers, 1):
            cell = sheet.cell(row=1, column=col, value=header)
            self._apply_header_style(cell)
        
        # 添加数据
        for row_idx, data in enumerate(liquefaction_data, 2):
            sheet.cell(row=row_idx, column=1, value=data.get('drill_no', ''))
            sheet.cell(row=row_idx, column=2, value=data.get('stratum_code', ''))
            sheet.cell(row=row_idx, column=3, value=data.get('depth', 0))
            sheet.cell(row=row_idx, column=4, value=data.get('sp_count', 0))
            sheet.cell(row=row_idx, column=5, value=data.get('critical_count', 0))
            sheet.cell(row=row_idx, column=6, value=data.get('liquefaction_index', 0))
            sheet.cell(row=row_idx, column=7, value=data.get('liquefaction_grade', ''))
            sheet.cell(row=row_idx, column=8, value=data.get('judgment_result', ''))
        
        # 调整列宽
        self._adjust_column_width(sheet)
    
    def _create_collapsibility_table(self, collapsibility_data: List[Dict[str, Any]]):
        """创建湿陷性评价汇总表"""
        sheet = self.workbook.create_sheet("湿陷性评价汇总表")
        
        # 表头
        headers = ["钻孔编号", "地层编号", "湿陷系数", "自重湿陷系数", 
                  "湿陷起始压力", "湿陷等级", "湿陷类型", "评价结果"]
        
        # 添加表头
        for col, header in enumerate(headers, 1):
            cell = sheet.cell(row=1, column=col, value=header)
            self._apply_header_style(cell)
        
        # 添加数据
        for row_idx, data in enumerate(collapsibility_data, 2):
            sheet.cell(row=row_idx, column=1, value=data.get('drill_no', ''))
            sheet.cell(row=row_idx, column=2, value=data.get('stratum_code', ''))
            sheet.cell(row=row_idx, column=3, value=data.get('collapsibility_coefficient', 0))
            sheet.cell(row=row_idx, column=4, value=data.get('self_weight_coefficient', 0))
            sheet.cell(row=row_idx, column=5, value=data.get('initial_pressure', 0))
            sheet.cell(row=row_idx, column=6, value=data.get('collapsibility_grade', ''))
            sheet.cell(row=row_idx, column=7, value=data.get('collapsibility_type', ''))
            sheet.cell(row=row_idx, column=8, value=data.get('evaluation_result', ''))
        
        # 调整列宽
        self._adjust_column_width(sheet)
    
    def _create_corrosion_table(self, corrosion_data: List[Dict[str, Any]]):
        """创建腐蚀性评价结果表"""
        sheet = self.workbook.create_sheet("腐蚀性评价结果表")
        
        # 表头
        headers = ["样品类型", "样品编号", "pH值", "SO4²⁻", "Cl⁻", "Mg²⁺", 
                  "NH4⁺", "总矿化度", "腐蚀等级", "评价结果"]
        
        # 添加表头
        for col, header in enumerate(headers, 1):
            cell = sheet.cell(row=1, column=col, value=header)
            self._apply_header_style(cell)
        
        # 添加数据
        for row_idx, data in enumerate(corrosion_data, 2):
            sheet.cell(row=row_idx, column=1, value=data.get('sample_type', ''))
            sheet.cell(row=row_idx, column=2, value=data.get('sample_no', ''))
            sheet.cell(row=row_idx, column=3, value=data.get('ph_value', 0))
            sheet.cell(row=row_idx, column=4, value=data.get('so4_content', 0))
            sheet.cell(row=row_idx, column=5, value=data.get('cl_content', 0))
            sheet.cell(row=row_idx, column=6, value=data.get('mg_content', 0))
            sheet.cell(row=row_idx, column=7, value=data.get('nh4_content', 0))
            sheet.cell(row=row_idx, column=8, value=data.get('total_mineralization', 0))
            sheet.cell(row=row_idx, column=9, value=data.get('corrosion_grade', ''))
            sheet.cell(row=row_idx, column=10, value=data.get('evaluation_result', ''))
        
        # 调整列宽
        self._adjust_column_width(sheet)
    
    def _create_frost_heave_table(self, frost_heave_data: List[Dict[str, Any]]):
        """创建冻胀性统计表"""
        sheet = self.workbook.create_sheet("冻胀性统计表")
        
        # 表头
        headers = ["地层编号", "地层名称", "冻胀率", "冻胀量", "冻胀等级", 
                  "冻胀敏感性", "评价结果"]
        
        # 添加表头
        for col, header in enumerate(headers, 1):
            cell = sheet.cell(row=1, column=col, value=header)
            self._apply_header_style(cell)
        
        # 添加数据
        for row_idx, data in enumerate(frost_heave_data, 2):
            sheet.cell(row=row_idx, column=1, value=data.get('stratum_code', ''))
            sheet.cell(row=row_idx, column=2, value=data.get('stratum_name', ''))
            sheet.cell(row=row_idx, column=3, value=data.get('frost_heave_rate', 0))
            sheet.cell(row=row_idx, column=4, value=data.get('frost_heave_amount', 0))
            sheet.cell(row=row_idx, column=5, value=data.get('frost_heave_grade', ''))
            sheet.cell(row=row_idx, column=6, value=data.get('frost_sensitivity', ''))
            sheet.cell(row=row_idx, column=7, value=data.get('evaluation_result', ''))
        
        # 调整列宽
        self._adjust_column_width(sheet)
    
    def _calculate_soil_test_statistics(self, soil_tests: List[Dict[str, Any]], 
                                       indicator: str) -> Dict[str, float]:
        """计算土工试验统计值"""
        values = []
        
        for test in soil_tests:
            value = test.get(indicator)
            if value is not None:
                values.append(float(value))
        
        if not values:
            return {
                'sample_count': 0,
                'max_value': 0,
                'min_value': 0,
                'mean_value': 0,
                'std_deviation': 0,
                'variation_coefficient': 0,
                'standard_value': 0,
                'statistical_correction_factor': 0
            }
        
        import numpy as np
        values_array = np.array(values)
        
        sample_count = len(values)
        max_value = np.max(values_array)
        min_value = np.min(values_array)
        mean_value = np.mean(values_array)
        std_deviation = np.std(values_array, ddof=1)
        variation_coefficient = std_deviation / mean_value if mean_value != 0 else 0
        
        # 标准值计算（按规范GB 50021-2001 14.2条）
        if sample_count >= 6:
            statistical_correction_factor = 1 - (1.704 / np.sqrt(sample_count) + 4.678 / (sample_count ** 2)) * variation_coefficient
            standard_value = mean_value * statistical_correction_factor
        else:
            statistical_correction_factor = 1.0
            standard_value = mean_value
        
        return {
            'sample_count': sample_count,
            'max_value': max_value,
            'min_value': min_value,
            'mean_value': mean_value,
            'std_deviation': std_deviation,
            'variation_coefficient': variation_coefficient,
            'standard_value': standard_value,
            'statistical_correction_factor': statistical_correction_factor
        }
    
    def _group_sp_tests_by_stratum(self, sp_tests: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
        """按地层分组标准贯入试验数据"""
        strata_stats = {}
        
        for test in sp_tests:
            stratum_code = test.get('stratum_code', '未知')
            if stratum_code not in strata_stats:
                strata_stats[stratum_code] = {
                    'stratum_name': test.get('stratum_name', ''),
                    'values': []
                }
            
            sp_count = test.get('sp_count')
            if sp_count is not None:
                strata_stats[stratum_code]['values'].append(float(sp_count))
        
        # 计算统计值
        import numpy as np
        for stratum_code, data in strata_stats.items():
            values = data['values']
            if values:
                values_array = np.array(values)
                sample_count = len(values)
                max_value = np.max(values_array)
                min_value = np.min(values_array)
                mean_value = np.mean(values_array)
                std_deviation = np.std(values_array, ddof=1)
                variation_coefficient = std_deviation / mean_value if mean_value != 0 else 0
                
                # 标准值计算
                if sample_count >= 6:
                    statistical_correction_factor = 1 - (1.704 / np.sqrt(sample_count) + 4.678 / (sample_count ** 2)) * variation_coefficient
                    standard_value = mean_value * statistical_correction_factor
                else:
                    statistical_correction_factor = 1.0
                    standard_value = mean_value
                
                data.update({
                    'sample_count': sample_count,
                    'max_value': max_value,
                    'min_value': min_value,
                    'mean_value': mean_value,
                    'std_deviation': std_deviation,
                    'variation_coefficient': variation_coefficient,
                    'standard_value': standard_value
                })
            else:
                data.update({
                    'sample_count': 0,
                    'max_value': 0,
                    'min_value': 0,
                    'mean_value': 0,
                    'std_deviation': 0,
                    'variation_coefficient': 0,
                    'standard_value': 0
                })
        
        return strata_stats
    
    def _calculate_cpt_statistics(self, cpt_tests: List[Dict[str, Any]], 
                                indicator: str) -> Dict[str, float]:
        """计算静力触探统计值"""
        values = []
        
        for test in cpt_tests:
            if indicator == "锥尖阻力qc":
                value = test.get('qc')
            elif indicator == "侧壁摩阻力fs":
                value = test.get('fs')
            elif indicator == "摩阻比Rf":
                qc = test.get('qc', 0)
                fs = test.get('fs', 0)
                value = (fs / qc * 100) if qc != 0 else 0
            
            if value is not None:
                values.append(float(value))
        
        if not values:
            return {
                'sample_count': 0,
                'max_value': 0,
                'min_value': 0,
                'mean_value': 0,
                'std_deviation': 0,
                'variation_coefficient': 0,
                'standard_value': 0
            }
        
        import numpy as np
        values_array = np.array(values)
        
        sample_count = len(values)
        max_value = np.max(values_array)
        min_value = np.min(values_array)
        mean_value = np.mean(values_array)
        std_deviation = np.std(values_array, ddof=1)
        variation_coefficient = std_deviation / mean_value if mean_value != 0 else 0
        
        # 标准值计算
        if sample_count >= 6:
            statistical_correction_factor = 1 - (1.704 / np.sqrt(sample_count) + 4.678 / (sample_count ** 2)) * variation_coefficient
            standard_value = mean_value * statistical_correction_factor
        else:
            statistical_correction_factor = 1.0
            standard_value = mean_value
        
        return {
            'sample_count': sample_count,
            'max_value': max_value,
            'min_value': min_value,
            'mean_value': mean_value,
            'std_deviation': std_deviation,
            'variation_coefficient': variation_coefficient,
            'standard_value': standard_value
        }
    
    def _apply_header_style(self, cell):
        """应用表头样式"""
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        cell.alignment = Alignment(horizontal="center", vertical="center")
        
        # 边框
        thin_border = Border(left=Side(style='thin'), 
                           right=Side(style='thin'), 
                           top=Side(style='thin'), 
                           bottom=Side(style='thin'))
        cell.border = thin_border
    
    def _adjust_column_width(self, sheet):
        """调整列宽"""
        for column in sheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            
            adjusted_width = (max_length + 2) * 1.2
            sheet.column_dimensions[column_letter].width = min(adjusted_width, 50)


# 测试代码
if __name__ == "__main__":
    # 测试Excel导出器
    exporter = ExcelExporter()
    
    # 测试数据
    test_data = {
        'drilling_points': [
            {'drill_no': 'ZK1', 'drill_type': '技术孔', 'x_coord': 100.0, 'y_coord': 200.0, 
             'elevation': 50.5, 'depth': 30.0, 'water_level': 2.5, 'start_date': '2024-01-01', 'end_date': '2024-01-05'},
            {'drill_no': 'ZK2', 'drill_type': '鉴别孔', 'x_coord': 150.0, 'y_coord': 250.0, 
             'elevation': 51.0, 'depth': 25.0, 'water_level': 2.8, 'start_date': '2024-01-02', 'end_date': '2024-01-06'}
        ],
        'strata_data': [
            {'stratum_code': '①', 'stratum_name': '填土', 'genetic_age': 'Q4ml', 
             'top_depth': 0.0, 'bottom_depth': 2.0, 'top_elevation': 50.5, 'bottom_elevation': 48.5, 
             'lithology_desc': '杂色，松散，含建筑垃圾'},
            {'stratum_code': '②', 'stratum_name': '粉质粘土', 'genetic_age': 'Q4al', 
             'top_depth': 2.0, 'bottom_depth': 10.0, 'top_elevation': 48.5, 'bottom_elevation': 40.5, 
             'lithology_desc': '褐黄色，可塑，含铁锰质结核'}
        ],
        'soil_tests': [
            {'天然密度': 1.85, '天然含水量': 25.3, '液限': 35.2, '塑限': 18.5},
            {'天然密度': 1.92, '天然含水量': 28.1, '液限': 36.8, '塑限': 19.2}
        ]
    }
    
    # 导出测试
    table_types = ["勘探点一览表", "地层分布统计表", "土工试验汇总表"]
    success = exporter.export_statistical_tables(test_data, table_types, "test_tables.xlsx")
    
    if success:
        print("Excel表格导出成功")
    else:
        print("Excel表格导出失败")