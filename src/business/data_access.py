#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据访问层模块
提供高级数据操作接口
"""

import logging
from typing import List, Dict, Any, Optional, Generic, TypeVar, Type
from datetime import datetime

from ..db.db_manager import DatabaseManager
from ..models.models import BaseModel

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('data_access')

T = TypeVar('T', bound=BaseModel)


class DataAccessObject(Generic[T]):
    """
    数据访问对象基类
    提供通用的CRUD操作
    """
    
    def __init__(self, db_manager: DatabaseManager, model_class: Type[T], table_name: str):
        """
        初始化数据访问对象
        
        Args:
            db_manager: 数据库管理器
            model_class: 模型类
            table_name: 表名
        """
        self.db_manager = db_manager
        self.model_class = model_class
        self.table_name = table_name
    
    def create(self, model: T) -> bool:
        """
        创建记录
        
        Args:
            model: 模型对象
            
        Returns:
            bool: 创建是否成功
        """
        try:
            # 设置创建时间
            if not model.created_at:
                model.created_at = datetime.now()
            if not model.updated_at:
                model.updated_at = datetime.now()
            
            # 转换为字典
            data = model.to_dict()
            
            # 移除id字段（自增）
            if 'id' in data:
                del data['id']
            
            # 构建SQL语句
            fields = ', '.join(data.keys())
            placeholders = ', '.join(['?' for _ in data.keys()])
            query = f"INSERT INTO {self.table_name} ({fields}) VALUES ({placeholders})"
            
            # 执行插入
            success = self.db_manager.execute_update(query, tuple(data.values()))
            
            # 获取插入的ID
            if success:
                model.id = self.db_manager.cursor.lastrowid
            
            return success
        except Exception as e:
            logger.error(f"创建记录失败: {str(e)}")
            return False
    
    def get_by_id(self, record_id: int) -> Optional[T]:
        """
        根据ID获取记录
        
        Args:
            record_id: 记录ID
            
        Returns:
            T: 模型对象
        """
        try:
            query = f"SELECT * FROM {self.table_name} WHERE id = ?"
            results = self.db_manager.execute_query(query, (record_id,))
            
            if results and len(results) > 0:
                model = self.model_class()
                model.from_dict(results[0])
                return model
            return None
        except Exception as e:
            logger.error(f"获取记录失败: {str(e)}")
            return None
    
    def get_all(self, order_by: str = 'id') -> List[T]:
        """
        获取所有记录
        
        Args:
            order_by: 排序字段
            
        Returns:
            List[T]: 模型对象列表
        """
        try:
            query = f"SELECT * FROM {self.table_name} ORDER BY {order_by}"
            results = self.db_manager.execute_query(query)
            
            models = []
            if results:
                for data in results:
                    model = self.model_class()
                    model.from_dict(data)
                    models.append(model)
            
            return models
        except Exception as e:
            logger.error(f"获取所有记录失败: {str(e)}")
            return []
    
    def get_by_condition(self, condition: str, params: tuple = None, 
                        order_by: str = 'id') -> List[T]:
        """
        根据条件获取记录
        
        Args:
            condition: WHERE条件
            params: 参数
            order_by: 排序字段
            
        Returns:
            List[T]: 模型对象列表
        """
        try:
            query = f"SELECT * FROM {self.table_name} WHERE {condition} ORDER BY {order_by}"
            results = self.db_manager.execute_query(query, params)
            
            models = []
            if results:
                for data in results:
                    model = self.model_class()
                    model.from_dict(data)
                    models.append(model)
            
            return models
        except Exception as e:
            logger.error(f"根据条件获取记录失败: {str(e)}")
            return []
    
    def update(self, model: T) -> bool:
        """
        更新记录
        
        Args:
            model: 模型对象
            
        Returns:
            bool: 更新是否成功
        """
        try:
            if not model.id:
                logger.error("更新失败：模型ID不能为空")
                return False
            
            # 更新更新时间
            model.updated_at = datetime.now()
            
            # 转换为字典
            data = model.to_dict()
            
            # 移除id字段
            if 'id' in data:
                del data['id']
            
            # 构建更新语句
            update_fields = ', '.join([f"{key} = ?" for key in data.keys()])
            query = f"UPDATE {self.table_name} SET {update_fields} WHERE id = ?"
            
            # 构建参数
            params = list(data.values())
            params.append(model.id)
            
            return self.db_manager.execute_update(query, tuple(params))
        except Exception as e:
            logger.error(f"更新记录失败: {str(e)}")
            return False
    
    def delete(self, record_id: int) -> bool:
        """
        删除记录
        
        Args:
            record_id: 记录ID
            
        Returns:
            bool: 删除是否成功
        """
        try:
            query = f"DELETE FROM {self.table_name} WHERE id = ?"
            return self.db_manager.execute_update(query, (record_id,))
        except Exception as e:
            logger.error(f"删除记录失败: {str(e)}")
            return False
    
    def delete_by_condition(self, condition: str, params: tuple = None) -> bool:
        """
        根据条件删除记录
        
        Args:
            condition: WHERE条件
            params: 参数
            
        Returns:
            bool: 删除是否成功
        """
        try:
            query = f"DELETE FROM {self.table_name} WHERE {condition}"
            return self.db_manager.execute_update(query, params)
        except Exception as e:
            logger.error(f"根据条件删除记录失败: {str(e)}")
            return False
    
    def count(self, condition: str = None, params: tuple = None) -> int:
        """
        统计记录数量
        
        Args:
            condition: WHERE条件
            params: 参数
            
        Returns:
            int: 记录数量
        """
        try:
            if condition:
                query = f"SELECT COUNT(*) as count FROM {self.table_name} WHERE {condition}"
                results = self.db_manager.execute_query(query, params)
            else:
                query = f"SELECT COUNT(*) as count FROM {self.table_name}"
                results = self.db_manager.execute_query(query)
            
            if results:
                return results[0].get('count', 0)
            return 0
        except Exception as e:
            logger.error(f"统计记录失败: {str(e)}")
            return 0
    
    def exists(self, condition: str, params: tuple = None) -> bool:
        """
        检查记录是否存在
        
        Args:
            condition: WHERE条件
            params: 参数
            
        Returns:
            bool: 是否存在
        """
        return self.count(condition, params) > 0
    
    def execute_query(self, query: str, params: tuple = None) -> Optional[List[Dict[str, Any]]]:
        """
        执行自定义查询
        
        Args:
            query: SQL查询语句
            params: 参数
            
        Returns:
            List[Dict[str, Any]]: 查询结果
        """
        return self.db_manager.execute_query(query, params)
    
    def execute_update(self, query: str, params: tuple = None) -> bool:
        """
        执行自定义更新
        
        Args:
            query: SQL更新语句
            params: 参数
            
        Returns:
            bool: 更新是否成功
        """
        return self.db_manager.execute_update(query, params)


class DrillDataDAO(DataAccessObject):
    """
    钻孔数据访问对象
    扩展基础DAO功能，提供钻孔特定的查询
    """
    
    def __init__(self, db_manager: DatabaseManager, model_class, table_name: str = 'drill_data'):
        super().__init__(db_manager, model_class, table_name)
    
    def get_by_project(self, project_id: int) -> List[T]:
        """
        获取项目的所有钻孔
        
        Args:
            project_id: 项目ID
            
        Returns:
            List[T]: 钻孔列表
        """
        return self.get_by_condition("project_id = ?", (project_id,), "drill_code")
    
    def get_by_status(self, status: str) -> List[T]:
        """
        根据状态获取钻孔
        
        Args:
            status: 状态
            
        Returns:
            List[T]: 钻孔列表
        """
        return self.get_by_condition("status = ?", (status,), "drill_code")
    
    def get_by_project_and_status(self, project_id: int, status: str) -> List[T]:
        """
        获取项目中特定状态的钻孔
        
        Args:
            project_id: 项目ID
            status: 状态
            
        Returns:
            List[T]: 钻孔列表
        """
        return self.get_by_condition(
            "project_id = ? AND status = ?", 
            (project_id, status), 
            "drill_code"
        )
    
    def get_by_coordinate_range(self, min_x: float, max_x: float, 
                              min_y: float, max_y: float) -> List[T]:
        """
        根据坐标范围获取钻孔
        
        Args:
            min_x: 最小X坐标
            max_x: 最大X坐标
            min_y: 最小Y坐标
            max_y: 最大Y坐标
            
        Returns:
            List[T]: 钻孔列表
        """
        condition = "x_coordinate BETWEEN ? AND ? AND y_coordinate BETWEEN ? AND ?"
        params = (min_x, max_x, min_y, max_y)
        return self.get_by_condition(condition, params, "drill_code")
    
    def get_statistics_by_project(self, project_id: int) -> Dict[str, Any]:
        """
        获取项目钻孔统计信息
        
        Args:
            project_id: 项目ID
            
        Returns:
            Dict[str, Any]: 统计信息
        """
        try:
            # 总钻孔数
            total_count = self.count("project_id = ?", (project_id,))
            
            # 已完成钻孔数
            completed_count = self.count(
                "project_id = ? AND status = '已完成'", 
                (project_id,)
            )
            
            # 总深度
            total_depth_query = """
                SELECT SUM(depth) as total_depth, MAX(depth) as max_depth 
                FROM drill_data 
                WHERE project_id = ?
            """
            depth_stats = self.execute_query(total_depth_query, (project_id,))
            
            statistics = {
                'total_drills': total_count,
                'completed_drills': completed_count,
                'total_depth': 0.0,
                'max_depth': 0.0
            }
            
            if depth_stats and len(depth_stats) > 0:
                statistics['total_depth'] = round(depth_stats[0].get('total_depth', 0.0), 2)
                statistics['max_depth'] = round(depth_stats[0].get('max_depth', 0.0), 2)
            
            return statistics
        except Exception as e:
            logger.error(f"获取钻孔统计信息失败: {str(e)}")
            return {
                'total_drills': 0,
                'completed_drills': 0,
                'total_depth': 0.0,
                'max_depth': 0.0
            }


class LayerDataDAO(DataAccessObject):
    """
    地层数据访问对象
    扩展基础DAO功能，提供地层特定的查询
    """
    
    def __init__(self, db_manager: DatabaseManager, model_class, table_name: str = 'layer_info'):
        super().__init__(db_manager, model_class, table_name)
    
    def get_by_drilling(self, drilling_id: int) -> List[T]:
        """
        获取钻孔的所有地层
        
        Args:
            drilling_id: 钻孔ID
            
        Returns:
            List[T]: 地层列表
        """
        return self.get_by_condition("drilling_id = ?", (drilling_id,), "top_depth")
    
    def get_by_depth_range(self, drilling_id: int, min_depth: float, max_depth: float) -> List[T]:
        """
        获取深度范围内的地层
        
        Args:
            drilling_id: 钻孔ID
            min_depth: 最小深度
            max_depth: 最大深度
            
        Returns:
            List[T]: 地层列表
        """
        condition = "drilling_id = ? AND top_depth <= ? AND bottom_depth >= ?"
        params = (drilling_id, max_depth, min_depth)
        return self.get_by_condition(condition, params, "top_depth")
    
    def get_by_layer_name(self, layer_name: str) -> List[T]:
        """
        根据地层名称获取地层
        
        Args:
            layer_name: 地层名称
            
        Returns:
            List[T]: 地层列表
        """
        # 使用LIKE进行模糊匹配
        condition = "layer_name LIKE ?"
        params = (f"%{layer_name}%",)
        return self.get_by_condition(condition, params, "top_depth")
    
    def get_layer_count_by_drilling(self, drilling_id: int) -> int:
        """
        获取钻孔的地层数量
        
        Args:
            drilling_id: 钻孔ID
            
        Returns:
            int: 地层数量
        """
        return self.count("drilling_id = ?", (drilling_id,))
    
    def get_statistics_by_project(self, project_id: int) -> Dict[str, Any]:
        """
        获取项目地层统计信息
        
        Args:
            project_id: 项目ID
            
        Returns:
            Dict[str, Any]: 统计信息
        """
        try:
            # 子查询获取项目所有钻孔的地层数量
            query = """
                SELECT COUNT(*) as total_layers 
                FROM layer_info li
                JOIN drill_data dd ON li.drilling_id = dd.id
                WHERE dd.project_id = ?
            """
            result = self.execute_query(query, (project_id,))
            
            total_layers = result[0].get('total_layers', 0) if result else 0
            
            # 获取地层类型统计
            layer_type_query = """
                SELECT layer_name, COUNT(*) as count 
                FROM layer_info li
                JOIN drill_data dd ON li.drilling_id = dd.id
                WHERE dd.project_id = ?
                GROUP BY layer_name
                ORDER BY count DESC
            """
            layer_types = self.execute_query(layer_type_query, (project_id,))
            
            return {
                'total_layers': total_layers,
                'layer_types': layer_types if layer_types else []
            }
        except Exception as e:
            logger.error(f"获取地层统计信息失败: {str(e)}")
            return {
                'total_layers': 0,
                'layer_types': []
            }


class DAOFactory:
    """
    数据访问对象工厂
    负责创建各种DAO实例
    """
    
    def __init__(self, db_manager: DatabaseManager):
        """
        初始化DAO工厂
        
        Args:
            db_manager: 数据库管理器
        """
        self.db_manager = db_manager
    
    def create_dao(self, model_class: Type[T], table_name: str) -> DataAccessObject[T]:
        """
        创建基础DAO
        
        Args:
            model_class: 模型类
            table_name: 表名
            
        Returns:
            DataAccessObject: DAO实例
        """
        return DataAccessObject(self.db_manager, model_class, table_name)
    
    def create_drill_dao(self, model_class) -> DrillDataDAO:
        """
        创建钻孔DAO
        
        Args:
            model_class: 模型类
            
        Returns:
            DrillDataDAO: 钻孔DAO实例
        """
        return DrillDataDAO(self.db_manager, model_class)
    
    def create_layer_dao(self, model_class) -> LayerDataDAO:
        """
        创建地层DAO
        
        Args:
            model_class: 模型类
            
        Returns:
            LayerDataDAO: 地层DAO实例
        """
        return LayerDataDAO(self.db_manager, model_class)


# 工具函数
def create_pagination_query(base_query: str, page: int, page_size: int) -> str:
    """
    创建分页查询
    
    Args:
        base_query: 基础查询语句
        page: 页码（从1开始）
        page_size: 每页大小
        
        Returns:
            str: 分页查询语句
    """
    offset = (page - 1) * page_size
    return f"{base_query} LIMIT {page_size} OFFSET {offset}"

def get_total_pages(total_count: int, page_size: int) -> int:
    """
    计算总页数
    
    Args:
        total_count: 总记录数
        page_size: 每页大小
        
        Returns:
            int: 总页数
    """
    if page_size <= 0:
        return 0
    return (total_count + page_size - 1) // page_size

def validate_pagination(page: int, page_size: int) -> tuple:
    """
    验证分页参数
    
    Args:
        page: 页码
        page_size: 每页大小
        
        Returns:
            tuple: (有效页码, 有效页大小)
    """
    # 确保页码至少为1
    if page < 1:
        page = 1
    
    # 限制每页大小范围
    if page_size < 1:
        page_size = 10
    elif page_size > 1000:
        page_size = 1000
    
    return page, page_size


# 示例用法
if __name__ == "__main__":
    from ..models.models import DrillingPoint, Stratum
    
    # 创建数据库管理器
    # 使用统一的数据库路径
        db_manager = DatabaseManager("D:/1/Geotech/data/geot.db")
    if db_manager.connect():
        try:
            # 创建DAO工厂
            dao_factory = DAOFactory(db_manager)
            
            # 创建钻孔DAO
            drill_dao = dao_factory.create_drill_dao(DrillingPoint)
            
            # 获取钻孔统计信息（以项目ID为1为例）
            stats = drill_dao.get_statistics_by_project(1)
            print("钻孔统计信息:")
            print(f"  总钻孔数: {stats['total_drills']}")
            print(f"  已完成钻孔: {stats['completed_drills']}")
            print(f"  总深度: {stats['total_depth']}m")
            print(f"  最大深度: {stats['max_depth']}m")
            
            # 创建地层DAO
            layer_dao = dao_factory.create_layer_dao(Stratum)
            
            # 获取地层统计信息（以项目ID为1为例）
            layer_stats = layer_dao.get_statistics_by_project(1)
            print("\n地层统计信息:")
            print(f"  总地层数: {layer_stats['total_layers']}")
            print("  地层类型统计:")
            for layer_type in layer_stats['layer_types']:
                print(f"    - {layer_type['layer_name']}: {layer_type['count']}次")
                
        finally:
            db_manager.disconnect()
    else:
        print("无法连接到数据库")