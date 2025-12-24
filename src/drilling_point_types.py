#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
勘探点类型枚举和坐标系统管理
"""

from enum import Enum
from typing import Dict, List, Any

class DrillingPointType(Enum):
    """勘探点类型枚举"""
    BOREHOLE = "钻孔"
    SOIL_SAMPLE_HOLE = "采取土试样钻孔"
    WATER_SAMPLE_HOLE = "采取水试样钻孔"
    SOIL_WATER_SAMPLE_HOLE = "采取土、水试样钻孔"
    TEST_PIT = "探井"
    TEST_PIT_SOIL_SAMPLE = "采取土样探井"
    TEST_PIT_WATER_SAMPLE = "采取水试样探井"
    TEST_PIT_SOIL_WATER_SAMPLE = "采取土、水试样探井"
    TEST_PIT_SMALL = "试坑"
    IN_SITU_TEST = "原位测试点"
    WAVE_VELOCITY_HOLE = "波速测试孔"
    SAMPLING_HOLE = "取样孔"
    WATER_INJECTION_TEST_HOLE = "注水试验孔"
    WATER_PUMPING_TEST_HOLE = "抽水试验孔"
    WATER_PRESSURE_TEST_HOLE = "压水试验孔"
    SIMPLE_SEEPAGE_TEST_WELL = "简易渗水试验井"
    SIMPLE_PUMPING_TEST_WELL = "简易抽水试验井"
    CPT_TEST_HOLE = "静力触探试验孔"
    VANE_SHEAR_TEST_HOLE = "十字板剪切试验孔"
    DYNAMIC_CONE_PENETRATION_HOLE = "圆锥动力触探试验孔"
    STANDARD_PENETRATION_HOLE = "标准贯入试验孔"
    GEOPHYSICAL_POINT = "物探点"
    LARGE_DIRECT_SHEAR_TEST_POINT = "大型直剪试验点"
    STATIC_LOAD_TEST_POINT = "静力载荷试验点"
    PRESSUREMETER_TEST_HOLE = "旁压试验孔"
    LONG_TERM_OBSERVATION_HOLE = "长期观测孔"
    EXPLORATION_TRENCH = "探槽"
    WATER_WELL = "水井"
    EXISTING_DATA_BOREHOLE = "利用已有资料钻孔"

class CoordinateSystem(Enum):
    """坐标系统枚举"""
    BEIJING54 = "北京54坐标系"
    XI_AN80 = "西安80坐标系"
    WGS84 = "WGS84坐标系"
    CGCS2000 = "2000国家大地坐标系"
    LOCAL = "地方坐标系"

class ElevationSystem(Enum):
    """高程系统枚举"""
    YELLOW_SEA_1956 = "1956年黄海高程系"
    YELLOW_SEA_1985 = "1985国家高程基准"
    WGS84_ELLIPSOID = "WGS84椭球高"
    LOCAL_ELEVATION = "地方高程系"

class DrillingPointManager:
    """勘探点数据管理器"""
    
    def __init__(self):
        self.point_types = {pt.value: pt.name for pt in DrillingPointType}
        self.coordinate_systems = {cs.value: cs.name for cs in CoordinateSystem}
        self.elevation_systems = {es.value: es.name for es in ElevationSystem}
    
    def get_point_type_options(self) -> List[Dict[str, str]]:
        """获取勘探点类型选项"""
        return [{"value": pt.value, "label": pt.value} for pt in DrillingPointType]
    
    def get_coordinate_system_options(self) -> List[Dict[str, str]]:
        """获取坐标系统选项"""
        return [{"value": cs.value, "label": cs.value} for cs in CoordinateSystem]
    
    def get_elevation_system_options(self) -> List[Dict[str, str]]:
        """获取高程系统选项"""
        return [{"value": es.value, "label": es.value} for es in ElevationSystem]
    
    def validate_coordinates(self, x: float, y: float, system: str) -> bool:
        """验证坐标值是否有效"""
        try:
            # 基本验证
            if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
                return False
            
            # 根据坐标系统进行验证
            if system == CoordinateSystem.BEIJING54.value:
                # 北京54坐标系验证（示例范围）
                return -180 <= x <= 180 and -90 <= y <= 90
            elif system == CoordinateSystem.CGCS2000.value:
                # 2000国家大地坐标系验证
                return -180 <= x <= 180 and -90 <= y <= 90
            else:
                # 其他坐标系使用通用验证
                return True
                
        except (ValueError, TypeError):
            return False
    
    def generate_point_code(self, project_code: str, point_type: str, sequence: int) -> str:
        """生成勘探点编号"""
        # 类型代码映射
        type_codes = {
            "一般钻孔": "YBZK",
            "控制性孔": "KZXK",
            "采取土试样钻孔": "TK",
            "采取水试样钻孔": "SK",
            "采取土、水试样钻孔": "TSK",
            "探井": "TJ", 
            "采取土样探井": "TTJ",
            "采取水试样探井": "STJ",
            "采取土、水试样探井": "TSTJ",
            "试坑": "SK",
            "原位测试点": "YC",
            "波速测试孔": "BC",
            "取样孔": "QY",
            "注水试验孔": "ZS",
            "抽水试验孔": "CS",
            "压水试验孔": "YS",
            "简易渗水试验井": "SS",
            "简易抽水试验井": "JS",
            "静力触探试验孔": "JL",
            "十字板剪切试验孔": "SZB",
            "圆锥动力触探试验孔": "DZ",
            "标准贯入试验孔": "BG",
            "物探点": "WT",
            "大型直剪试验点": "ZX",
            "静力载荷试验点": "ZL",
            "旁压试验孔": "PY",
            "长期观测孔": "GC",
            "探槽": "TC",
            "水井": "SJ",
            "利用已有资料钻孔": "LY"
        }
        
        type_code = type_codes.get(point_type, "PT")
        return f"{project_code}-{type_code}-{sequence:03d}"
    
    def parse_point_code(self, point_code: str) -> Dict[str, Any]:
        """解析勘探点编号"""
        try:
            parts = point_code.split('-')
            if len(parts) >= 3:
                return {
                    "project_code": parts[0],
                    "type_code": parts[1],
                    "sequence": int(parts[2])
                }
            return {}
        except (ValueError, IndexError):
            return {}

# 坐标转换工具类
class CoordinateConverter:
    """坐标转换工具类"""
    
    @staticmethod
    def degrees_to_decimal(degrees: float, minutes: float = 0, seconds: float = 0) -> float:
        """度分秒转十进制"""
        return degrees + minutes/60 + seconds/3600
    
    @staticmethod
    def decimal_to_degrees(decimal: float) -> tuple:
        """十进制转度分秒"""
        degrees = int(decimal)
        remainder = (decimal - degrees) * 60
        minutes = int(remainder)
        seconds = (remainder - minutes) * 60
        return degrees, minutes, seconds
    
    @staticmethod
    def calculate_distance(x1: float, y1: float, x2: float, y2: float) -> float:
        """计算两点间距离（平面距离）"""
        return ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5

# 勘探点数据验证类
class DrillingPointValidator:
    """勘探点数据验证类"""
    
    @staticmethod
    def validate_point_data(data: Dict[str, Any]) -> Dict[str, Any]:
        """验证勘探点数据"""
        errors = []
        warnings = []
        
        # 必填字段验证
        required_fields = ["project_id", "point_code", "point_type", "x_coordinate", "y_coordinate", "elevation", "responsible_person"]
        for field in required_fields:
            if field not in data or data[field] is None:
                errors.append(f"字段 '{field}' 为必填项")
            elif field == "responsible_person" and not data[field].strip():  # 特别验证责任人不能为空字符串
                errors.append(f"字段 '{field}' 为必填项")
        
        # 坐标验证
        if "x_coordinate" in data and "y_coordinate" in data:
            x, y = data["x_coordinate"], data["y_coordinate"]
            if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
                errors.append("坐标值必须为数字")
            elif x == 0 and y == 0:
                warnings.append("坐标为(0,0)，请确认是否正确")
        
        # 高程验证
        if "elevation" in data:
            elevation = data["elevation"]
            if not isinstance(elevation, (int, float)):
                errors.append("高程值必须为数字")
            elif elevation < -1000 or elevation > 10000:
                warnings.append("高程值超出常规范围，请确认")
        
        # 深度验证
        if "final_depth" in data and data["final_depth"] is not None:
            depth = data["final_depth"]
            if not isinstance(depth, (int, float)) or depth < 0:
                errors.append("终孔深度必须为非负数")
            elif depth > 1000:
                warnings.append("终孔深度超过1000米，请确认")
        
        # 日期验证
        date_fields = ["initial_water_date", "stable_water_date", "start_date", "end_date"]
        for field in date_fields:
            if field in data and data[field]:
                # 简单的日期格式验证
                if not isinstance(data[field], str) or len(data[field]) != 10:
                    warnings.append(f"字段 '{field}' 日期格式可能不正确")
        
        return {
            "is_valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }

# 单例实例
drilling_point_manager = DrillingPointManager()
coordinate_converter = CoordinateConverter()
point_validator = DrillingPointValidator()

if __name__ == "__main__":
    # 测试代码
    manager = DrillingPointManager()
    
    print("勘探点类型选项:")
    for option in manager.get_point_type_options():
        print(f"  {option['value']}")
    
    print("\n坐标系统选项:")
    for option in manager.get_coordinate_system_options():
        print(f"  {option['value']}")
    
    print("\n高程系统选项:")
    for option in manager.get_elevation_system_options():
        print(f"  {option['value']}")
    
    # 测试编号生成
    point_code = manager.generate_point_code("PRJ001", "钻孔", 1)
    print(f"\n生成的勘探点编号: {point_code}")
    
    # 测试坐标验证
    is_valid = manager.validate_coordinates(116.3974, 39.9093, "2000国家大地坐标系")
    print(f"坐标验证结果: {is_valid}")
    
    # 测试数据验证
    test_data = {
        "project_id": 1,
        "point_code": "PRJ001-ZK-001",
        "point_type": "钻孔",
        "x_coordinate": 116.3974,
        "y_coordinate": 39.9093,
        "elevation": 44.0,
        "final_depth": 50.0
    }
    
    validation_result = point_validator.validate_point_data(test_data)
    print(f"\n数据验证结果:")
    print(f"  是否有效: {validation_result['is_valid']}")
    print(f"  错误: {validation_result['errors']}")
    print(f"  警告: {validation_result['warnings']}")