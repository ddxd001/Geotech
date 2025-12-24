#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据模型类模块
定义系统中的核心数据结构
"""

from datetime import datetime
from typing import List, Dict, Any, Optional


class BaseModel:
    """
    基础模型类
    提供通用的模型方法
    """
    
    def __init__(self):
        self.id: Optional[int] = None
        self.created_at: Optional[datetime] = None
        self.updated_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """
        将模型转换为字典
        
        Returns:
            Dict[str, Any]: 模型数据字典
        """
        result = {}
        for key, value in self.__dict__.items():
            # 包含所有属性，不仅仅是非None的值，确保数值型字段如depth能被正确传递
            result[key] = value
        return result
    
    def from_dict(self, data: Dict[str, Any]):
        """
        从字典加载数据到模型
        
        Args:
            data: 数据字典
        """
        for key, value in data.items():
            if hasattr(self, key):
                # 尝试处理日期时间字符串
                if key in ['created_at', 'updated_at'] and isinstance(value, str):
                    try:
                        value = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
                    except ValueError:
                        pass  # 如果转换失败，保留原始值
                setattr(self, key, value)
    
    def __repr__(self) -> str:
        """
        模型的字符串表示
        """
        attrs = []
        for key, value in self.__dict__.items():
            if value is not None and not key.startswith('_'):
                attrs.append(f"{key}={value}")
        return f"{self.__class__.__name__}({', '.join(attrs)})"


class Project(BaseModel):
    """
    工程项目模型
    """
    
    def __init__(self):
        super().__init__()
        self.project_id: Optional[int] = None  # 项目ID（与数据库保持一致）
        self.project_code: str = ""  # 项目编号
        self.project_name: str = ""  # 项目名称
        self.client: str = ""        # 客户名称
        self.location: str = ""      # 项目地点
        self.survey_unit: str = ""   # 勘察单位
        self.survey_stage: str = ""  # 勘察阶段
        self.construction_unit: str = ""  # 建设单位
        self.coordinate_system: str = ""  # 坐标系
        self.elevation_system: str = ""  # 高程系统
        self.start_date: Optional[datetime] = None  # 开始日期
        self.end_date: Optional[datetime] = None    # 结束日期
        self.description: str = ""   # 项目描述
        self.status: str = "进行中"   # 项目状态：进行中、已完成、暂停
        self.total_drills: int = 0    # 钻孔总数
        self.completed_drills: int = 0  # 已完成钻孔数
        self.manager: str = ""       # 项目经理
        
        # 统计信息
        self.total_depth: float = 0.0  # 总钻探深度
        self.total_layers: int = 0     # 总地层数
        self.max_depth: float = 0.0    # 最大钻孔深度
        self.created_by: str = "system"  # 创建者


class DrillingPoint(BaseModel):
    """
    钻孔点数据模型
    """
    
    def __init__(self):
        super().__init__()
        self.project_id: Optional[int] = None  # 项目ID
        self.drill_code: str = ""             # 钻孔编号
        self.drill_name: str = ""             # 钻孔名称
        self.x_coordinate: float = 0.0         # X坐标
        self.y_coordinate: float = 0.0         # Y坐标
        self.elevation: float = 0.0            # 孔口高程
        self.depth: float = 0.0                # 钻孔深度
        self.diameter: float = 0.0             # 钻孔直径
        self.drilling_method: str = ""        # 钻探方法
        self.start_date: Optional[datetime] = None  # 开始日期
        self.end_date: Optional[datetime] = None    # 结束日期
        self.status: str = "待钻探"           # 状态：待钻探、进行中、已完成、异常
        self.responsible_person: str = ""     # 责任人
        self.description: str = ""            # 描述
        
        # 扩展信息
        self.soil_type: str = ""              # 主要土壤类型
        self.max_layer_depth: float = 0.0      # 最大层深度
        self.water_level: float = 0.0          # 地下水位
        
        # 地下水位信息
        self.initial_water_level: float = 0.0  # 初见水位
        self.initial_water_date: Optional[datetime] = None  # 初见水位日期
        self.stable_water_level: float = 0.0   # 稳定水位
        self.stable_water_date: Optional[datetime] = None  # 稳定水位日期
        
        # 关联的地层信息（运行时使用）
        self.layers: List['Stratum'] = []
    
    def add_layer(self, layer: 'Stratum'):
        """
        添加地层信息
        
        Args:
            layer: 地层对象
        """
        layer.drilling_id = self.id
        self.layers.append(layer)
        # 按顶深度排序
        self.layers.sort(key=lambda x: x.top_depth)
    
    def get_layer_by_depth(self, depth: float) -> Optional['Stratum']:
        """
        根据深度获取地层
        
        Args:
            depth: 深度值
            
        Returns:
            Stratum: 对应深度的地层，找不到返回None
        """
        for layer in self.layers:
            if layer.top_depth <= depth <= layer.bottom_depth:
                return layer
        return None


class Stratum(BaseModel):
    """
    地层信息模型
    """
    
    def __init__(self):
        super().__init__()
        self.drilling_id: Optional[int] = None  # 钻孔ID
        self.layer_no: int = 0                  # 层号
        self.layer_name: str = ""               # 地层名称
        self.layer_code: str = ""               # 地层代号
        self.top_depth: float = 0.0             # 顶深度
        self.bottom_depth: float = 0.0          # 底深度
        self.thickness: float = 0.0             # 层厚
        self.soil_classification: str = ""     # 土的分类
        self.color: str = ""                    # 颜色
        self.moisture_state: str = ""           # 湿度状态
        self.consistency: str = ""              # 稠度状态
        self.density: str = ""                  # 密实度
        self.description: str = ""              # 描述
        
        # 物理力学性质
        self.water_content: Optional[float] = None  # 含水率
        self.density_value: Optional[float] = None  # 密度
        self.void_ratio: Optional[float] = None     # 孔隙比
        self.plastic_limit: Optional[float] = None  # 塑限
        self.liquid_limit: Optional[float] = None   # 液限
        self.cohesion: Optional[float] = None       # 黏聚力
        self.friction_angle: Optional[float] = None # 内摩擦角
    
    def calculate_thickness(self):
        """
        计算层厚
        """
        self.thickness = round(self.bottom_depth - self.top_depth, 2)
    
    @property
    def layer_range(self) -> str:
        """
        获取地层深度范围字符串
        
        Returns:
            str: 深度范围字符串，如 "0.0-2.5m"
        """
        return f"{self.top_depth:.1f}-{self.bottom_depth:.1f}m"


class FieldTest(BaseModel):
    """
    现场测试数据模型
    """
    
    def __init__(self):
        super().__init__()
        self.drilling_id: Optional[int] = None  # 钻孔ID
        self.test_type: str = ""               # 测试类型：标贯、动探等
        self.test_depth: float = 0.0            # 测试深度
        self.test_value: float = 0.0            # 测试值
        self.test_date: Optional[datetime] = None  # 测试日期
        self.operator: str = ""                # 操作人员
        self.equipment: str = ""               # 设备型号
        self.remarks: str = ""                 # 备注


class Sample(BaseModel):
    """
    样品信息模型
    """
    
    def __init__(self):
        super().__init__()
        self.drilling_id: Optional[int] = None  # 钻孔ID
        self.sample_code: str = ""             # 样品编号
        self.sample_type: str = ""             # 样品类型：土样、岩样等
        self.sample_depth: float = 0.0          # 取样深度
        self.sample_length: float = 0.0         # 取样长度
        self.sample_date: Optional[datetime] = None  # 取样日期
        self.lab_test_id: Optional[int] = None  # 室内试验ID
        self.preservation_status: str = ""     # 保存状态
        self.description: str = ""             # 描述


class LabTest(BaseModel):
    """
    室内试验模型
    """
    
    def __init__(self):
        super().__init__()
        self.sample_id: Optional[int] = None    # 样品ID
        self.test_type: str = ""               # 试验类型
        self.test_date: Optional[datetime] = None  # 试验日期
        self.test_results: Dict[str, Any] = {}  # 试验结果，以字典形式存储
        self.test_lab: str = ""                # 试验单位
        self.report_no: str = ""               # 报告编号
        
    def add_result(self, key: str, value: Any):
        """
        添加试验结果
        
        Args:
            key: 结果名称
            value: 结果值
        """
        self.test_results[key] = value
    
    def get_result(self, key: str, default: Any = None) -> Any:
        """
        获取试验结果
        
        Args:
            key: 结果名称
            default: 默认值
            
        Returns:
            Any: 试验结果值
        """
        return self.test_results.get(key, default)


class ProfileLine(BaseModel):
    """
    剖面线模型
    """
    
    def __init__(self):
        super().__init__()
        self.project_id: Optional[int] = None  # 项目ID
        self.line_name: str = ""              # 剖面线名称
        self.line_code: str = ""              # 剖面线编号
        self.start_x: float = 0.0              # 起点X坐标
        self.start_y: float = 0.0              # 起点Y坐标
        self.end_x: float = 0.0                # 终点X坐标
        self.end_y: float = 0.0                # 终点Y坐标
        self.drilling_order: List[int] = []    # 钻孔顺序，存储钻孔ID列表
        self.description: str = ""             # 描述
    
    def add_drilling(self, drilling_id: int):
        """
        添加钻孔到剖面线
        
        Args:
            drilling_id: 钻孔ID
        """
        if drilling_id not in self.drilling_order:
            self.drilling_order.append(drilling_id)
    
    def remove_drilling(self, drilling_id: int):
        """
        从剖面线移除钻孔
        
        Args:
            drilling_id: 钻孔ID
        """
        if drilling_id in self.drilling_order:
            self.drilling_order.remove(drilling_id)


class CoreRecovery(BaseModel):
    """
    岩芯采取率模型
    """
    
    def __init__(self):
        super().__init__()
        self.drilling_id: Optional[int] = None  # 钻孔ID
        self.stratum_code: str = ""             # 地层代号
        self.top_depth: float = 0.0             # 顶深度
        self.bottom_depth: float = 0.0          # 底深度
        self.core_recovery_rate: float = 0.0    # 岩芯采取率
        self.rock_quality_designation: Optional[float] = None  # 岩石质量指标
        self.description: str = ""             # 描述
    
    def calculate_length(self):
        """
        计算岩芯段长度
        
        Returns:
            float: 岩芯段长度
        """
        return round(self.bottom_depth - self.top_depth, 2)


# 注册类型提示，解决循环引用问题
DrillingPoint.Stratum = Stratum


# 数据验证和转换工具函数
def validate_coordinates(x: float, y: float) -> bool:
    """
    验证坐标值
    
    Args:
        x: X坐标
        y: Y坐标
        
    Returns:
        bool: 坐标是否有效
    """
    # 简单验证，确保坐标在合理范围内
    return -180 <= x <= 180 and -90 <= y <= 90

def format_date(date: Optional[datetime], format_str: str = "%Y-%m-%d") -> str:
    """
    格式化日期
    
    Args:
        date: 日期对象
        format_str: 格式字符串
        
    Returns:
        str: 格式化后的日期字符串
    """
    if date:
        return date.strftime(format_str)
    return ""

def parse_date(date_str: str, format_str: str = "%Y-%m-%d") -> Optional[datetime]:
    """
    解析日期字符串
    
    Args:
        date_str: 日期字符串
        format_str: 格式字符串
        
    Returns:
        datetime: 日期对象，解析失败返回None
    """
    try:
        return datetime.strptime(date_str, format_str)
    except (ValueError, TypeError):
        return None


# 常量定义
class StatusConstants:
    """
    状态常量定义
    """
    # 钻孔状态
    DRILLING_STATUS_PENDING = "待钻探"
    DRILLING_STATUS_IN_PROGRESS = "进行中"
    DRILLING_STATUS_COMPLETED = "已完成"
    DRILLING_STATUS_ABNORMAL = "异常"
    
    # 项目状态
    PROJECT_STATUS_IN_PROGRESS = "进行中"
    PROJECT_STATUS_COMPLETED = "已完成"
    PROJECT_STATUS_PAUSED = "暂停"
    
    # 测试类型
    TEST_TYPE_SPT = "标准贯入试验"
    TEST_TYPE_DPT = "动力触探试验"
    TEST_TYPE_VANE = "十字板剪切试验"
    TEST_TYPE_PCPT = "静力触探试验"
    
    # 样品类型
    SAMPLE_TYPE_DISTURBED = "扰动土样"
    SAMPLE_TYPE_UNDISTURBED = "原状土样"
    SAMPLE_TYPE_ROCK = "岩样"
    
    # 土壤分类
    SOIL_TYPE_CLAY = "黏性土"
    SOIL_TYPE_SILT = "粉土"
    SOIL_TYPE_SAND = "砂土"
    SOIL_TYPE_GRAVEL = "碎石土"
    SOIL_TYPE_ROCK = "岩石"


# 数据转换器
class DataTransformer:
    """
    数据转换工具类
    """
    
    @staticmethod
    def drilling_data_to_model(db_data: Dict[str, Any]) -> DrillingPoint:
        """
        从数据库数据转换为钻孔模型
        
        Args:
            db_data: 数据库查询返回的字典
            
        Returns:
            DrillingPoint: 钻孔模型对象
        """
        model = DrillingPoint()
        model.from_dict(db_data)
        return model
    
    @staticmethod
    def stratum_data_to_model(db_data: Dict[str, Any]) -> Stratum:
        """
        从数据库数据转换为地层模型
        
        Args:
            db_data: 数据库查询返回的字典
            
        Returns:
            Stratum: 地层模型对象
        """
        model = Stratum()
        model.from_dict(db_data)
        model.calculate_thickness()  # 计算层厚
        return model
    
    @staticmethod
    def batch_drilling_to_model(db_data_list: List[Dict[str, Any]]) -> List[DrillingPoint]:
        """
        批量转换钻孔数据
        
        Args:
            db_data_list: 数据库数据列表
            
        Returns:
            List[DrillingPoint]: 钻孔模型列表
        """
        return [DataTransformer.drilling_data_to_model(data) for data in db_data_list]
    
    @staticmethod
    def batch_stratum_to_model(db_data_list: List[Dict[str, Any]]) -> List[Stratum]:
        """
        批量转换地层数据
        
        Args:
            db_data_list: 数据库数据列表
            
        Returns:
            List[Stratum]: 地层模型列表
        """
        return [DataTransformer.stratum_data_to_model(data) for data in db_data_list]