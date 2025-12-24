#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Excel导入工具类
实现从Excel文件导入勘探点数据的功能
"""

import os
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional
import pandas as pd
from openpyxl import load_workbook

logger = logging.getLogger('excel_importer')


class ExcelImporter:
    """Excel导入工具类"""
    
    def __init__(self):
        """初始化Excel导入器"""
        self.workbook = None
    
    def import_drilling_points(self, file_path: str) -> List[Dict[str, Any]]:
        """
        从Excel文件导入勘探点数据
        
        Args:
            file_path: Excel文件路径
            
        Returns:
            导入的勘探点数据列表
            
        Raises:
            Exception: 导入过程中发生的错误
        """
        try:
            logger.info(f"开始从Excel导入勘探点数据: {file_path}")
            
            # 使用pandas读取Excel文件
            df = pd.read_excel(file_path)
            
            # 验证必要的列是否存在
            required_columns = ['point_code', 'point_type', 'x_coordinate', 'y_coordinate', 'elevation', 'final_depth']
            
            # 检查是否有缺失的必要列
            missing_columns = [col for col in required_columns if col not in df.columns]
            if missing_columns:
                raise ValueError(f"Excel文件缺少必要的列: {', '.join(missing_columns)}")
            
            # 转换数据类型和处理缺失值
            df = self._preprocess_data(df)
            
            # 转换为字典列表
            drilling_points = df.to_dict('records')
            
            logger.info(f"成功导入 {len(drilling_points)} 个勘探点数据")
            return drilling_points
            
        except Exception as e:
            logger.error(f"从Excel导入勘探点数据失败: {str(e)}")
            raise
    
    def _preprocess_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        预处理数据，转换数据类型和处理缺失值
        
        Args:
            df: 原始数据
            
        Returns:
            预处理后的数据
        """
        # 复制数据框以避免修改原始数据
        processed_df = df.copy()
        
        # 处理数值类型的列
        numeric_columns = ['x_coordinate', 'y_coordinate', 'elevation', 'final_depth', 'initial_water_level', 'stable_water_level', 'diameter']
        for col in numeric_columns:
            if col in processed_df.columns:
                # 将非数字值转换为NaN
                processed_df[col] = pd.to_numeric(processed_df[col], errors='coerce')
                # 填充缺失值为0
                processed_df[col] = processed_df[col].fillna(0)
        
        # 处理字符串类型的列
        string_columns = ['point_code', 'point_type', 'location', 'description', 'construction_team', 'drilling_method', 'responsible_person', 'supervision_unit']
        for col in string_columns:
            if col in processed_df.columns:
                # 填充缺失值为空字符串
                processed_df[col] = processed_df[col].fillna('')
                # 去除前后空格
                processed_df[col] = processed_df[col].str.strip()
        
        # 处理日期类型的列
        date_columns = ['construction_date', 'drilling_date', 'initial_water_date', 'stable_water_date']
        for col in date_columns:
            if col in processed_df.columns:
                # 尝试将日期转换为字符串格式
                try:
                    processed_df[col] = pd.to_datetime(processed_df[col]).dt.strftime('%Y-%m-%d')
                except:
                    # 如果转换失败，保留原始值
                    pass
        
        return processed_df
    
    def validate_data(self, drilling_points: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        验证导入的数据
        
        Args:
            drilling_points: 导入的勘探点数据列表
            
        Returns:
            验证结果，包含有效的数据和错误信息
        """
        valid_data = []
        errors = []
        
        for idx, point in enumerate(drilling_points):
            row_num = idx + 2  # 加上表头行和索引从0开始的偏移
            
            # 验证点编号
            if not point.get('point_code'):
                errors.append(f"第 {row_num} 行：点编号不能为空")
                continue
            
            # 验证点类型
            if not point.get('point_type'):
                errors.append(f"第 {row_num} 行：点类型不能为空")
                continue
            
            # 验证坐标范围
            if not (-180 <= point.get('x_coordinate', 0) <= 180):
                errors.append(f"第 {row_num} 行：X坐标超出有效范围（-180 到 180）")
                continue
            
            if not (-90 <= point.get('y_coordinate', 0) <= 90):
                errors.append(f"第 {row_num} 行：Y坐标超出有效范围（-90 到 90）")
                continue
            
            # 验证高程和终孔深度
            if not (-1000 <= point.get('elevation', 0) <= 10000):
                errors.append(f"第 {row_num} 行：高程超出有效范围（-1000 到 10000）")
                continue
            
            if point.get('final_depth', 0) <= 0:
                errors.append(f"第 {row_num} 行：终孔深度必须大于0")
                continue
            
            # 如果验证通过，添加到有效数据列表
            valid_data.append(point)
        
        return {
            'valid_data': valid_data,
            'errors': errors,
            'total_imported': len(drilling_points),
            'total_valid': len(valid_data),
            'total_errors': len(errors)
        }
    
    def import_drilling_data(self, file_path: str) -> List[Dict[str, Any]]:
        """
        从Excel文件导入钻孔数据
        
        Args:
            file_path: Excel文件路径
            
        Returns:
            导入的钻孔数据列表
        """
        try:
            logger.info(f"开始从Excel导入钻孔数据: {file_path}")
            
            # 使用pandas读取Excel文件
            df = pd.read_excel(file_path)
            
            # 验证必要的列是否存在
            required_columns = ['drill_code', 'x_coordinate', 'y_coordinate', 'elevation', 'depth']
            
            # 检查是否有缺失的必要列
            missing_columns = [col for col in required_columns if col not in df.columns]
            if missing_columns:
                raise ValueError(f"Excel文件缺少必要的列: {', '.join(missing_columns)}")
            
            # 转换数据类型和处理缺失值
            df = self._preprocess_data(df)
            
            # 转换为字典列表
            drilling_data = df.to_dict('records')
            
            logger.info(f"成功导入 {len(drilling_data)} 个钻孔数据")
            return drilling_data
            
        except Exception as e:
            logger.error(f"从Excel导入钻孔数据失败: {str(e)}")
            return []
    
    def import_strata_data(self, file_path: str) -> List[Dict[str, Any]]:
        """
        从Excel文件导入地层数据
        
        Args:
            file_path: Excel文件路径
            
        Returns:
            导入的地层数据列表
        """
        try:
            logger.info(f"开始从Excel导入地层数据: {file_path}")
            
            # 使用pandas读取Excel文件
            df = pd.read_excel(file_path)
            
            # 验证必要的列是否存在
            required_columns = ['drilling_id', 'layer_code', 'layer_name', 'top_depth', 'bottom_depth']
            
            # 检查是否有缺失的必要列
            missing_columns = [col for col in required_columns if col not in df.columns]
            if missing_columns:
                raise ValueError(f"Excel文件缺少必要的列: {', '.join(missing_columns)}")
            
            # 转换数据类型和处理缺失值
            df = self._preprocess_data(df)
            
            # 转换为字典列表
            strata_data = df.to_dict('records')
            
            logger.info(f"成功导入 {len(strata_data)} 个地层数据")
            return strata_data
            
        except Exception as e:
            logger.error(f"从Excel导入地层数据失败: {str(e)}")
            return []


# 测试代码
if __name__ == "__main__":
    # 测试Excel导入器
    importer = ExcelImporter()
    
    try:
        # 假设存在一个测试文件 test_import.xlsx
        test_file = "test_import.xlsx"
        if os.path.exists(test_file):
            drilling_points = importer.import_drilling_points(test_file)
            print(f"成功导入 {len(drilling_points)} 个勘探点数据")
            
            # 验证数据
            validation_result = importer.validate_data(drilling_points)
            print(f"验证结果：")
            print(f"  总导入数: {validation_result['total_imported']}")
            print(f"  有效数据: {validation_result['total_valid']}")
            print(f"  错误数据: {validation_result['total_errors']}")
            
            if validation_result['errors']:
                print("\n错误信息:")
                for error in validation_result['errors']:
                    print(f"  - {error}")
        else:
            print(f"测试文件不存在: {test_file}")
            # 创建一个测试文件用于演示
            import pandas as pd
            from datetime import date
            
            test_data = {
                'point_code': ['ZK-1', 'ZK-2', 'ZK-3'],
                'point_type': ['技术孔', '鉴别孔', '技术孔'],
                'x_coordinate': [100.0, 110.0, 120.0],
                'y_coordinate': [200.0, 210.0, 220.0],
                'elevation': [50.5, 51.0, 52.5],
                'final_depth': [30.0, 25.0, 35.0],
                'initial_water_level': [2.5, 3.0, 0],
                'stable_water_level': [2.0, 2.5, 0],
                'location': ['A区域', 'B区域', 'C区域'],
                'diameter': [110, 110, 150],
                'description': ['详细描述1', '详细描述2', '详细描述3']
            }
            
            df = pd.DataFrame(test_data)
            df.to_excel(test_file, index=False)
            print(f"创建了测试文件: {test_file}")
            
    except Exception as e:
        print(f"导入测试失败: {str(e)}")
