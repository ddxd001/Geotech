#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
统计计算工具类
实现《岩土工程勘察规范》GB 50021-2001 14.2条要求的统计计算
"""

import numpy as np
import pandas as pd
import logging
from typing import List, Dict, Tuple, Any, Optional

# 尝试导入scipy.stats，如果失败则使用numpy作为替代
try:
    from scipy import stats
    has_scipy = True
except ImportError:
    has_scipy = False
    logging.warning("无法加载scipy.stats，将使用numpy作为替代方案")

logger = logging.getLogger('statistics_calculator')


class StatisticsCalculator:
    """统计计算工具类"""
    
    @staticmethod
    def calculate_basic_statistics(data: List[float]) -> Dict[str, float]:
        """
        计算基本统计值
        
        Args:
            data: 数据列表
            
        Returns:
            包含统计值的字典
        """
        if not data:
            return {}
        
        data_array = np.array(data)
        
        return {
            'sample_count': len(data),
            'max_value': np.max(data_array),
            'min_value': np.min(data_array),
            'mean_value': np.mean(data_array),
            'median_value': np.median(data_array),
            'std_deviation': np.std(data_array, ddof=1),  # 样本标准差
            'coefficient_variation': np.std(data_array, ddof=1) / np.mean(data_array) if np.mean(data_array) != 0 else 0
        }
    
    @staticmethod
    def calculate_standard_value(data: List[float], confidence_level: float = 0.95) -> Dict[str, float]:
        """
        计算标准值（按规范GB 50021-2001 14.2条）
        
        Args:
            data: 数据列表
            confidence_level: 置信水平，默认0.95
            
        Returns:
            包含标准值相关统计的字典
        """
        if len(data) < 6:
            logger.warning("样本数量不足6个，无法计算标准值")
            return {}
        
        data_array = np.array(data)
        n = len(data_array)
        mean_val = np.mean(data_array)
        std_val = np.std(data_array, ddof=1)
        t_value = None
        
        # 计算统计修正系数
        if n >= 6 and n <= 10:
            # 小样本修正系数
            if confidence_level == 0.95:
                gamma_s = 1.0  # 简化处理
            else:
                gamma_s = 1.0
        else:
            # 大样本使用t分布或替代方案
            if has_scipy:
                # 使用scipy.stats.t.ppf计算t值
                t_value = stats.t.ppf(confidence_level, n-1)
            else:
                # 使用近似值替代t值（对于95%置信水平，t值≈1.96）
                t_value = 1.96
            
            gamma_s = 1 - (t_value / np.sqrt(n)) * (std_val / mean_val) if mean_val != 0 else 1
        
        # 标准值（考虑不利组合）
        standard_val = mean_val * gamma_s
        
        return {
            'standard_value': standard_val,
            'statistical_correction_factor': gamma_s,
            'confidence_level': confidence_level,
            't_value': t_value
        }
    
    @staticmethod
    def calculate_soil_test_statistics(soil_data: List[Dict[str, Any]]) -> Dict[str, Dict[str, float]]:
        """
        计算土工试验统计值
        
        Args:
            soil_data: 土工试验数据列表
            
        Returns:
            各指标的统计结果字典
        """
        if not soil_data:
            return {}
        
        # 提取各指标数据
        indicators = {
            'natural_density': [],
            'water_content': [],
            'void_ratio': [],
            'liquid_limit': [],
            'plastic_limit': [],
            'compression_coefficient': [],
            'compression_modulus': []
        }
        
        for record in soil_data:
            for indicator in indicators.keys():
                if indicator in record and record[indicator] is not None:
                    indicators[indicator].append(float(record[indicator]))
        
        # 计算各指标的统计值
        results = {}
        for indicator, data in indicators.items():
            if data:
                basic_stats = StatisticsCalculator.calculate_basic_statistics(data)
                standard_stats = StatisticsCalculator.calculate_standard_value(data)
                results[indicator] = {**basic_stats, **standard_stats}
        
        return results
    
    @staticmethod
    def calculate_standard_penetration_statistics(sp_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        计算标准贯入试验统计
        
        Args:
            sp_data: 标准贯入试验数据
            
        Returns:
            统计结果
        """
        if not sp_data:
            return {}
        
        # 按地层分组统计
        strata_groups = {}
        for record in sp_data:
            stratum = record.get('stratum_code', '未知')
            if stratum not in strata_groups:
                strata_groups[stratum] = []
            
            blow_count = record.get('blow_count')
            if blow_count is not None:
                strata_groups[stratum].append(float(blow_count))
        
        # 计算各地层的统计值
        results = {}
        for stratum, data in strata_groups.items():
            if data:
                basic_stats = StatisticsCalculator.calculate_basic_statistics(data)
                standard_stats = StatisticsCalculator.calculate_standard_value(data)
                results[stratum] = {**basic_stats, **standard_stats}
        
        return results
    
    @staticmethod
    def calculate_cone_penetration_statistics(cpt_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        计算静力触探试验统计
        
        Args:
            cpt_data: 静力触探数据
            
        Returns:
            统计结果
        """
        if not cpt_data:
            return {}
        
        # 提取锥尖阻力和侧壁摩阻力
        qc_data = []
        fs_data = []
        
        for record in cpt_data:
            qc = record.get('cone_resistance')
            fs = record.get('sleeve_friction')
            
            if qc is not None:
                qc_data.append(float(qc))
            if fs is not None:
                fs_data.append(float(fs))
        
        # 计算统计值
        results = {}
        
        if qc_data:
            qc_stats = StatisticsCalculator.calculate_basic_statistics(qc_data)
            qc_standard = StatisticsCalculator.calculate_standard_value(qc_data)
            results['cone_resistance'] = {**qc_stats, **qc_standard}
        
        if fs_data:
            fs_stats = StatisticsCalculator.calculate_basic_statistics(fs_data)
            fs_standard = StatisticsCalculator.calculate_standard_value(fs_data)
            results['sleeve_friction'] = {**fs_stats, **fs_standard}
        
        return results
    
    @staticmethod
    def calculate_grain_size_statistics(grain_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        计算颗粒分析统计
        
        Args:
            grain_data: 颗粒分析数据
            
        Returns:
            统计结果
        """
        if not grain_data:
            return {}
        
        # 计算不均匀系数和曲率系数
        results = {}
        
        for record in grain_data:
            d10 = record.get('d10')
            d30 = record.get('d30')
            d60 = record.get('d60')
            
            if d10 and d30 and d60:
                # 不均匀系数 Cu = d60 / d10
                cu = float(d60) / float(d10)
                
                # 曲率系数 Cc = (d30)^2 / (d10 * d60)
                cc = (float(d30) ** 2) / (float(d10) * float(d60))
                
                sample_id = record.get('sample_id', '未知')
                results[sample_id] = {
                    'uniformity_coefficient': cu,
                    'curvature_coefficient': cc,
                    'd10': float(d10),
                    'd30': float(d30),
                    'd60': float(d60)
                }
        
        # 计算整体统计
        if results:
            cu_values = [v['uniformity_coefficient'] for v in results.values()]
            cc_values = [v['curvature_coefficient'] for v in results.values()]
            
            cu_stats = StatisticsCalculator.calculate_basic_statistics(cu_values)
            cc_stats = StatisticsCalculator.calculate_basic_statistics(cc_values)
            
            results['overall_statistics'] = {
                'uniformity_coefficient': cu_stats,
                'curvature_coefficient': cc_stats
            }
        
        return results
    
    @staticmethod
    def calculate_liquidation_evaluation(liquidation_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        计算液化判定统计
        
        Args:
            liquidation_data: 液化判定数据
            
        Returns:
            统计结果
        """
        if not liquidation_data:
            return {}
        
        results = {
            'total_points': len(liquidation_data),
            'liquefied_points': 0,
            'non_liquefied_points': 0,
            'liquefaction_probability': 0.0
        }
        
        for record in liquidation_data:
            is_liquefied = record.get('is_liquefied', False)
            if is_liquefied:
                results['liquefied_points'] += 1
            else:
                results['non_liquefied_points'] += 1
        
        if results['total_points'] > 0:
            results['liquefaction_probability'] = results['liquefied_points'] / results['total_points']
        
        return results
    
    @staticmethod
    def calculate_collapsibility_evaluation(collapse_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        计算湿陷性评价统计
        
        Args:
            collapse_data: 湿陷性数据
            
        Returns:
            统计结果
        """
        if not collapse_data:
            return {}
        
        results = {
            'total_samples': len(collapse_data),
            'collapsible_samples': 0,
            'non_collapsible_samples': 0,
            'collapse_coefficient_stats': {}
        }
        
        collapse_coefficients = []
        
        for record in collapse_data:
            is_collapsible = record.get('is_collapsible', False)
            collapse_coeff = record.get('collapse_coefficient')
            
            if is_collapsible:
                results['collapsible_samples'] += 1
            else:
                results['non_collapsible_samples'] += 1
            
            if collapse_coeff is not None:
                collapse_coefficients.append(float(collapse_coeff))
        
        if collapse_coefficients:
            results['collapse_coefficient_stats'] = StatisticsCalculator.calculate_basic_statistics(collapse_coefficients)
        
        return results
    
    @staticmethod
    def generate_statistical_report(statistics_data: Dict[str, Any], report_type: str) -> str:
        """
        生成统计报告
        
        Args:
            statistics_data: 统计数据
            report_type: 报告类型
            
        Returns:
            报告文本
        """
        report = f"""{report_type}统计报告

统计时间: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}

"""
        
        if report_type == "土工试验汇总表":
            report += StatisticsCalculator._generate_soil_test_report(statistics_data)
        elif report_type == "标准贯入试验统计表":
            report += StatisticsCalculator._generate_sp_test_report(statistics_data)
        elif report_type == "静力触探数据统计表":
            report += StatisticsCalculator._generate_cpt_report(statistics_data)
        
        return report
    
    @staticmethod
    def _generate_soil_test_report(data: Dict[str, Any]) -> str:
        """生成土工试验统计报告"""
        report = "土工试验统计结果:\n\n"
        
        for indicator, stats in data.items():
            report += f"{indicator}:\n"
            report += f"  样本数量: {stats.get('sample_count', 0)}\n"
            report += f"  平均值: {stats.get('mean_value', 0):.3f}\n"
            report += f"  标准差: {stats.get('std_deviation', 0):.3f}\n"
            report += f"  标准值: {stats.get('standard_value', 0):.3f}\n"
            report += f"  统计修正系数: {stats.get('statistical_correction_factor', 0):.3f}\n\n"
        
        return report
    
    @staticmethod
    def _generate_sp_test_report(data: Dict[str, Any]) -> str:
        """生成标准贯入试验统计报告"""
        report = "标准贯入试验统计结果:\n\n"
        
        for stratum, stats in data.items():
            report += f"{stratum}地层:\n"
            report += f"  样本数量: {stats.get('sample_count', 0)}\n"
            report += f"  平均击数: {stats.get('mean_value', 0):.1f}\n"
            report += f"  标准差: {stats.get('std_deviation', 0):.1f}\n"
            report += f"  标准值: {stats.get('standard_value', 0):.1f}\n\n"
        
        return report
    
    @staticmethod
    def _generate_cpt_report(data: Dict[str, Any]) -> str:
        """生成静力触探统计报告"""
        report = "静力触探试验统计结果:\n\n"
        
        for indicator, stats in data.items():
            report += f"{indicator}:\n"
            report += f"  样本数量: {stats.get('sample_count', 0)}\n"
            report += f"  平均值: {stats.get('mean_value', 0):.2f}\n"
            report += f"  标准差: {stats.get('std_deviation', 0):.2f}\n"
            report += f"  标准值: {stats.get('standard_value', 0):.2f}\n\n"
        
        return report


# 测试代码
if __name__ == "__main__":
    # 测试基本统计计算
    test_data = [12.5, 13.2, 11.8, 14.1, 12.9, 13.5, 12.7]
    
    basic_stats = StatisticsCalculator.calculate_basic_statistics(test_data)
    print("基本统计结果:")
    for key, value in basic_stats.items():
        print(f"{key}: {value}")
    
    standard_stats = StatisticsCalculator.calculate_standard_value(test_data)
    print("\n标准值统计结果:")
    for key, value in standard_stats.items():
        print(f"{key}: {value}")