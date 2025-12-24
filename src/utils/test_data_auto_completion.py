#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试数据自动完成工具
用于自动填充和整合测试数据，支持钻孔和地层相关的数据操作
"""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

from business.business_manager import BusinessManager
from models.models import DrillingPoint, Stratum, FieldTest, LabTest, Sample
from utils.error_handler import handle_db_error

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('test_data_auto_completion')


class TestDataAutoCompletion:
    """
    测试数据自动完成工具类
    实现测试数据的自动填充、整合和验证功能
    """
    
    def __init__(self, business_manager: BusinessManager = None):
        """
        初始化测试数据自动完成工具
        
        Args:
            business_manager: 业务管理器实例，如果不提供则创建新实例
        """
        self.business_manager = business_manager or BusinessManager()
        if not self.business_manager.is_connected():
            self.business_manager.connect()
    
    def __enter__(self):
        """上下文管理器入口"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.business_manager.disconnect()
    
    @handle_db_error
    def auto_complete_drilling_test_data(self, drilling_point: DrillingPoint) -> bool:
        """
        自动完成钻孔的测试数据
        根据钻孔深度和地层信息，自动生成合理的测试点数据
        
        Args:
            drilling_point: 钻孔点对象
            
        Returns:
            bool: 是否成功完成自动填充
        """
        try:
            if not drilling_point.id:
                logger.error("无法为未保存的钻孔点自动生成测试数据")
                return False
            
            # 根据地层信息生成测试点
            generated_tests = []
            for stratum in drilling_point.layers:
                # 在每个地层的中部添加测试点
                if stratum.bottom_depth and stratum.top_depth:
                    test_depth = (stratum.top_depth + stratum.bottom_depth) / 2
                    
                    # 根据地层类型生成不同类型的测试
                    if "黏性土" in stratum.soil_type or "粉土" in stratum.soil_type:
                        # 为黏性土和粉土添加标准贯入试验
                        test = FieldTest()
                        test.drilling_id = drilling_point.id
                        test.test_type = "标准贯入试验"
                        test.test_depth = round(test_depth, 2)
                        # 根据深度生成合理的测试值
                        test.test_value = self._generate_spt_value(test_depth, stratum.soil_type)
                        test.test_date = datetime.now().date()
                        test.operator = "自动生成"
                        test.equipment = "标准贯入仪"
                        test.remarks = f"根据地层{stratum.name}自动生成的测试数据"
                        generated_tests.append(test)
                    elif "砂土" in stratum.soil_type or "碎石土" in stratum.soil_type:
                        # 为砂土和碎石土添加动力触探试验
                        test = FieldTest()
                        test.drilling_id = drilling_point.id
                        test.test_type = "动力触探试验"
                        test.test_depth = round(test_depth, 2)
                        # 根据深度生成合理的测试值
                        test.test_value = self._generate_dpt_value(test_depth, stratum.soil_type)
                        test.test_date = datetime.now().date()
                        test.operator = "自动生成"
                        test.equipment = "动力触探仪"
                        test.remarks = f"根据地层{stratum.name}自动生成的测试数据"
                        generated_tests.append(test)
            
            # 保存生成的测试数据
            for test in generated_tests:
                if not self.business_manager.test_manager.add_field_test(test):
                    logger.error(f"保存测试数据失败: {test.test_type} at {test.test_depth}m")
                    return False
            
            # 使用drill_code属性而不是point_code属性，因为DrillingPoint模型中定义的是drill_code
            drill_code = getattr(drilling_point, 'drill_code', '')
            if not drill_code:
                drill_code = getattr(drilling_point, 'point_code', f"钻孔{drilling_point.id}")
            logger.info(f"成功为钻孔点{drill_code}自动生成{len(generated_tests)}条测试数据")
            return True
            
        except Exception as e:
            logger.error(f"自动完成钻孔测试数据失败: {str(e)}")
            raise
    
    def _generate_spt_value(self, depth: float, soil_type: str) -> float:
        """
        根据深度和土类型生成标准贯入试验值
        
        Args:
            depth: 测试深度
            soil_type: 土类型
            
        Returns:
            float: 标准贯入试验值
        """
        # 基础值
        base_value = 5.0
        
        # 随深度增加而增加
        depth_factor = depth * 0.5
        
        # 土类型修正
        if "黏土" in soil_type:
            soil_factor = 2.0
        elif "粉质黏土" in soil_type:
            soil_factor = 1.5
        elif "粉土" in soil_type:
            soil_factor = 1.0
        else:
            soil_factor = 1.2
        
        # 生成最终值并取整
        final_value = base_value + depth_factor * soil_factor
        return round(final_value, 1)
    
    def _generate_dpt_value(self, depth: float, soil_type: str) -> float:
        """
        根据深度和土类型生成动力触探试验值
        
        Args:
            depth: 测试深度
            soil_type: 土类型
            
        Returns:
            float: 动力触探试验值
        """
        # 基础值
        base_value = 10.0
        
        # 随深度增加而增加
        depth_factor = depth * 0.8
        
        # 土类型修正
        if "碎石土" in soil_type:
            soil_factor = 1.5
        elif "砾砂" in soil_type:
            soil_factor = 1.3
        elif "粗砂" in soil_type:
            soil_factor = 1.2
        elif "中砂" in soil_type:
            soil_factor = 1.1
        elif "细砂" in soil_type:
            soil_factor = 1.0
        elif "粉砂" in soil_type:
            soil_factor = 0.9
        else:
            soil_factor = 1.0
        
        # 生成最终值并取整
        final_value = base_value + depth_factor * soil_factor
        return round(final_value, 1)
    
    @handle_db_error
    def batch_auto_complete_project_tests(self, project_id: int) -> Dict[str, Any]:
        """
        批量自动完成项目中所有钻孔的测试数据
        
        Args:
            project_id: 项目ID
            
        Returns:
            Dict[str, Any]: 包含统计信息的字典
        """
        try:
            # 获取项目的所有钻孔点
            drillings = self.business_manager.get_drilling_points_by_project(project_id)
            
            total_drillings = len(drillings)
            processed_drillings = 0
            successful_drillings = 0
            total_tests_generated = 0
            
            for drilling in drillings:
                processed_drillings += 1
                
                # 记录当前钻孔的测试数
                current_tests = len(self.business_manager.test_manager.get_tests_by_drilling(drilling.id))
                
                # 自动完成测试数据
                if self.auto_complete_drilling_test_data(drilling):
                    successful_drillings += 1
                    
                    # 计算新增的测试数
                    new_tests = len(self.business_manager.test_manager.get_tests_by_drilling(drilling.id))
                    total_tests_generated += (new_tests - current_tests)
            
            # 返回统计信息
            stats = {
                "total_drillings": total_drillings,
                "processed_drillings": processed_drillings,
                "successful_drillings": successful_drillings,
                "total_tests_generated": total_tests_generated,
                "success_rate": round(successful_drillings / total_drillings * 100, 2) if total_drillings > 0 else 0
            }
            
            logger.info(f"项目{project_id}批量自动完成测试数据完成: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"批量自动完成项目测试数据失败: {str(e)}")
            raise
    
    @handle_db_error
    def create_sample_and_lab_test(self, drilling_point: DrillingPoint, depth: float) -> Dict[str, Any]:
        """
        为钻孔点在指定深度创建样品和室内试验记录
        
        Args:
            drilling_point: 钻孔点对象
            depth: 取样深度
            
        Returns:
            Dict[str, Any]: 包含样品和试验信息的字典
        """
        try:
            if not drilling_point.id:
                logger.error("无法为未保存的钻孔点创建样品和室内试验")
                return None
            
            # 查找深度对应的地层
            stratum = drilling_point.get_layer_by_depth(depth)
            if not stratum:
                logger.warning(f"钻孔{drilling_point.point_code}在深度{depth}m处未找到对应的地层信息")
                return None
            
            # 创建样品记录
            sample = Sample()
            sample.drilling_id = drilling_point.id
            sample.sample_code = f"{drilling_point.point_code}-{int(depth*10)}"
            sample.sample_type = self._determine_sample_type(stratum.soil_type)
            sample.sample_depth = depth
            sample.sample_length = 0.2  # 默认取样长度20cm
            sample.sample_date = datetime.now().date()
            sample.preservation_status = "良好"
            sample.description = f"取自{stratum.name}，深度{depth}m"
            
            # 实现样品的保存方法
            if hasattr(self.business_manager, 'test_manager'):
                sample_id = self.business_manager.test_manager.create_sample(sample)
                if sample_id > 0:
                    sample.id = sample_id
                    logger.info(f"样品保存成功，ID: {sample_id}")
                else:
                    logger.warning("样品保存失败")
            else:
                logger.warning("未找到test_manager，无法保存样品")
            
            # 创建室内试验记录
            lab_test = LabTest()
            lab_test.sample_id = 1  # 临时ID，后续需要替换为实际的sample_id
            lab_test.test_type = self._determine_test_type(stratum.soil_type)
            lab_test.test_date = datetime.now().date()
            lab_test.test_lab = "地质实验室"
            lab_test.report_no = f"L{datetime.now().strftime('%Y%m%d')}-{drilling_point.point_code}"
            
            # 根据地层类型生成试验结果
            test_results = self._generate_lab_test_results(stratum.soil_type, depth)
            for key, value in test_results.items():
                lab_test.add_result(key, value)
            
            # 实现室内试验的保存方法
            if hasattr(self.business_manager, 'test_manager'):
                # 设置lab_test的sample_id为实际保存的样品ID
                if hasattr(sample, 'id') and sample.id:
                    lab_test.sample_id = sample.id
                    
                    test_id = self.business_manager.test_manager.create_lab_test(lab_test)
                    if test_id > 0:
                        lab_test.id = test_id
                        logger.info(f"室内试验保存成功，ID: {test_id}")
                    else:
                        logger.warning("室内试验保存失败")
                else:
                    logger.warning("样品ID未找到，无法保存室内试验")
            else:
                logger.warning("未找到test_manager，无法保存室内试验")
            
            result = {
                "sample": sample,
                "lab_test": lab_test,
                "stratum": stratum
            }
            
            logger.info(f"为钻孔点{drilling_point.point_code}在深度{depth}m处创建样品和室内试验记录")
            return result
            
        except Exception as e:
            logger.error(f"创建样品和室内试验失败: {str(e)}")
            raise
    
    def _determine_sample_type(self, soil_type: str) -> str:
        """
        根据土类型确定样品类型
        
        Args:
            soil_type: 土类型
            
        Returns:
            str: 样品类型
        """
        if "黏性土" in soil_type or "粉土" in soil_type:
            return "原状土样"
        elif "砂土" in soil_type or "碎石土" in soil_type:
            return "扰动土样"
        elif "岩石" in soil_type:
            return "岩样"
        else:
            return "扰动土样"
    
    def _determine_test_type(self, soil_type: str) -> str:
        """
        根据土类型确定室内试验类型
        
        Args:
            soil_type: 土类型
            
        Returns:
            str: 试验类型
        """
        if "黏性土" in soil_type or "粉土" in soil_type:
            return "常规物理力学试验"
        elif "砂土" in soil_type or "碎石土" in soil_type:
            return "颗粒分析试验"
        elif "岩石" in soil_type:
            return "岩石力学试验"
        else:
            return "常规物理试验"
    
    def _generate_lab_test_results(self, soil_type: str, depth: float) -> Dict[str, Any]:
        """
        根据土类型和深度生成室内试验结果
        
        Args:
            soil_type: 土类型
            depth: 取样深度
            
        Returns:
            Dict[str, Any]: 试验结果字典
        """
        results = {}
        
        # 基础物理性质
        results["天然密度"] = round(1.8 + depth * 0.01, 2)
        results["天然含水率"] = round(20 + depth * 0.1, 1)
        
        if "黏性土" in soil_type or "粉土" in soil_type:
            # 黏性土和粉土的试验结果
            results["液限"] = round(30 + depth * 0.05, 1)
            results["塑限"] = round(18 + depth * 0.03, 1)
            results["塑性指数"] = round(results["液限"] - results["塑限"], 1)
            results["压缩系数"] = round(0.3 - depth * 0.001, 3)
            results["压缩模量"] = round(8.0 + depth * 0.05, 1)
            results["黏聚力"] = round(25 - depth * 0.1, 1)
            results["内摩擦角"] = round(18 - depth * 0.05, 1)
        elif "砂土" in soil_type:
            # 砂土的试验结果
            results["孔隙比"] = round(0.6 + depth * 0.002, 3)
            results["相对密度"] = round(0.4 + depth * 0.003, 2)
            results["内摩擦角"] = round(30 - depth * 0.03, 1)
            if "细砂" in soil_type or "粉砂" in soil_type:
                results["不均匀系数"] = round(5.0 + depth * 0.02, 1)
            else:
                results["不均匀系数"] = round(8.0 + depth * 0.03, 1)
        elif "碎石土" in soil_type:
            # 碎石土的试验结果
            results["孔隙比"] = round(0.5 + depth * 0.001, 3)
            results["内摩擦角"] = round(35 - depth * 0.02, 1)
            results["最大粒径"] = round(50.0, 1)
            results["不均匀系数"] = round(10.0 + depth * 0.05, 1)
        elif "岩石" in soil_type:
            # 岩石的试验结果
            results["单轴抗压强度"] = round(30 + depth * 0.5, 1)
            results["弹性模量"] = round(10000 + depth * 10, 0)
            results["泊松比"] = round(0.25, 2)
            results["完整性系数"] = round(0.7 - depth * 0.001, 2)
        
        return results
    
    @handle_db_error
    def validate_test_data_consistency(self, drilling_point: DrillingPoint) -> Dict[str, Any]:
        """
        验证钻孔点的测试数据一致性
        检查测试数据与地层信息是否匹配
        
        Args:
            drilling_point: 钻孔点对象
            
        Returns:
            Dict[str, Any]: 验证结果，包含是否一致和问题列表
        """
        try:
            if not drilling_point.id:
                logger.error("无法验证未保存的钻孔点的测试数据")
                return None
            
            # 获取钻孔的所有测试数据
            tests = self.business_manager.test_manager.get_tests_by_drilling(drilling_point.id)
            
            issues = []
            for test in tests:
                # 查找测试深度对应的地层
                stratum = drilling_point.get_layer_by_depth(test.test_depth)
                if not stratum:
                    issues.append(f"测试深度{test.test_depth}m处未找到对应的地层信息")
                    continue
                
                # 检查测试类型是否适合该地层
                if not self._is_test_type_appropriate(test.test_type, stratum.soil_type):
                    issues.append(
                        f"地层{stratum.name}({stratum.soil_type})不适合进行{test.test_type}"
                    )
                
                # 检查测试值是否在合理范围内
                if not self._is_test_value_reasonable(test.test_type, test.test_value, test.test_depth, stratum.soil_type):
                    issues.append(
                        f"{test.test_type}在深度{test.test_depth}m处的值{test.test_value}超出合理范围"
                    )
            
            is_consistent = len(issues) == 0
            
            result = {
                "is_consistent": is_consistent,
                "total_tests": len(tests),
                "issue_count": len(issues),
                "issues": issues
            }
            
            return result
            
        except Exception as e:
            logger.error(f"验证测试数据一致性失败: {str(e)}")
            raise
    
    def _is_test_type_appropriate(self, test_type: str, soil_type: str) -> bool:
        """
        检查测试类型是否适合该地层类型
        
        Args:
            test_type: 测试类型
            soil_type: 土类型
            
        Returns:
            bool: 是否适合
        """
        # 标准贯入试验适用于黏性土、粉土和砂土
        if test_type == "标准贯入试验":
            return any(keyword in soil_type for keyword in ["黏性土", "粉土", "砂土"])
        
        # 动力触探试验适用于砂土和碎石土
        elif test_type == "动力触探试验":
            return any(keyword in soil_type for keyword in ["砂土", "碎石土"])
        
        # 十字板剪切试验适用于软黏土
        elif test_type == "十字板剪切试验":
            return "黏土" in soil_type and "软" in soil_type
        
        # 静力触探试验适用于大多数土类
        elif test_type == "静力触探试验":
            return True
        
        return True  # 默认认为适合
    
    def _is_test_value_reasonable(self, test_type: str, test_value: float, depth: float, soil_type: str) -> bool:
        """
        检查测试值是否在合理范围内
        
        Args:
            test_type: 测试类型
            test_value: 测试值
            depth: 测试深度
            soil_type: 土类型
            
        Returns:
            bool: 是否在合理范围内
        """
        if test_type == "标准贯入试验":
            # 标准贯入试验值通常在1-100之间
            min_value = 1.0
            max_value = 100.0
            
            # 深层土的SPT值通常更大
            if depth > 20:
                max_value = 150.0
                
        elif test_type == "动力触探试验":
            # 动力触探试验值通常在10-200之间
            min_value = 10.0
            max_value = 200.0
            
        elif test_type == "十字板剪切试验":
            # 十字板剪切试验值通常在10-100kPa之间
            min_value = 10.0
            max_value = 100.0
            
        elif test_type == "静力触探试验":
            # 静力触探试验值通常在0.1-10MPa之间
            min_value = 0.1
            max_value = 10.0
            
        else:
            # 对于未知测试类型，默认认为在合理范围内
            return True
        
        return min_value <= test_value <= max_value


# 示例用法
def main():
    """
    测试数据自动完成工具的示例用法
    """
    with TestDataAutoCompletion() as auto_completion:
        # 示例1: 为单个钻孔自动完成测试数据
        # drilling_id = 1
        # drilling = business_manager.drilling_manager.get_drilling_by_id(drilling_id)
        # if drilling:
        #     auto_completion.auto_complete_drilling_test_data(drilling)
        #     
        # 示例2: 批量为项目中的所有钻孔自动完成测试数据
        # project_id = 1
        # stats = auto_completion.batch_auto_complete_project_tests(project_id)
        # print(f"批量自动完成结果: {stats}")
        
        # 示例3: 验证测试数据一致性
        # if drilling:
        #     validation_result = auto_completion.validate_test_data_consistency(drilling)
        #     print(f"验证结果: {validation_result}")
        pass


if __name__ == "__main__":
    main()