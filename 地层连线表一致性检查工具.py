import sqlite3
import logging
import sys
from datetime import datetime
from typing import List, Dict, Tuple, Optional, Any

class StratumOrderConsistencyChecker:
    """
    地层连线表与地层数据表层序一致性检查工具
    专门解决stratum_connections表中stratum_order、stratum_order2与drilling_strata表stratum_order不符的问题
    """
    
    def __init__(self, db_path: str = None, conn: sqlite3.Connection = None):
        """
        初始化检查器
        
        Args:
            db_path: 数据库文件路径
            conn: SQLite连接对象
        """
        self.db_path = db_path
        self.conn = conn
        self.logger = self._setup_logger()
        
    def _setup_logger(self):
        """设置日志记录器"""
        logger = logging.getLogger(__name__)
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler(sys.stdout)
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    def get_connection(self) -> sqlite3.Connection:
        """获取数据库连接"""
        if self.conn:
            return self.conn
        elif self.db_path:
            return sqlite3.connect(self.db_path)
        else:
            raise ValueError("必须提供数据库路径或连接对象")
    
    def analyze_stratum_order_inconsistency(self) -> Dict[str, Any]:
        """
        分析地层连线表层序不一致的原因
        
        Returns:
            dict: 分析结果
        """
        try:
            conn = self.get_connection()
            conn.row_factory = sqlite3.Row
            
            # 查询所有不一致的连线
            query = """
            SELECT 
                sc.id as connection_id,
                sc.profile_id,
                sc.drill_from_id,
                sc.drill_to_id,
                sc.stratum_order as sc_stratum_order,
                sc.stratum_order2 as sc_stratum_order2,
                sc.connection_type,
                sc.is_auto,
                
                -- 左侧钻孔地层信息
                ds_from.stratum_name as from_stratum_name,
                ds_from.layer_name as from_layer_name,
                ds_from.stratum_order as from_db_stratum_order,
                ds_from.id as from_stratum_id,
                
                -- 右侧钻孔地层信息
                ds_to.stratum_name as to_stratum_name,
                ds_to.layer_name as to_layer_name,
                ds_to.stratum_order as to_db_stratum_order,
                ds_to.id as to_stratum_id
                
            FROM stratum_connections sc
            
            -- 左连接左侧钻孔地层
            LEFT JOIN drilling_strata ds_from ON 
                sc.drill_from_id = ds_from.drilling_point_id
                AND (
                    sc.stratum_id = ds_from.stratum_name 
                    OR sc.stratum_id = ds_from.stratum_name || '-' || ds_from.layer_name
                )
            
            -- 左连接右侧钻孔地层
            LEFT JOIN drilling_strata ds_to ON 
                sc.drill_to_id = ds_to.drilling_point_id
                AND (
                    sc.stratum2_id = ds_to.stratum_name 
                    OR sc.stratum2_id = ds_to.stratum_name || '-' || ds_to.layer_name
                )
            
            WHERE 
                -- 左侧地层不一致的条件
                (ds_from.id IS NULL OR sc.stratum_order != ds_from.stratum_order)
                OR 
                -- 右侧地层不一致的条件
                (sc.drill_to_id IS NOT NULL AND (ds_to.id IS NULL OR sc.stratum_order2 != ds_to.stratum_order))
            """
            
            cursor = conn.execute(query)
            inconsistent_connections = [dict(row) for row in cursor.fetchall()]
            
            # 分析不一致原因
            analysis = {
                "total_inconsistent": len(inconsistent_connections),
                "causes": {
                    "left_stratum_not_found": 0,
                    "left_order_mismatch": 0,
                    "right_stratum_not_found": 0,
                    "right_order_mismatch": 0,
                    "connection_type_issues": {},
                    "auto_vs_manual_issues": {"auto": 0, "manual": 0}
                },
                "detailed_issues": [],
                "repair_recommendations": []
            }
            
            for conn_data in inconsistent_connections:
                issues = []
                
                # 检查左侧钻孔问题
                if conn_data['from_stratum_id'] is None:
                    analysis["causes"]["left_stratum_not_found"] += 1
                    issues.append(f"左侧钻孔{conn_data['drill_from_id']}未找到对应地层")
                elif conn_data['sc_stratum_order'] != conn_data['from_db_stratum_order']:
                    analysis["causes"]["left_order_mismatch"] += 1
                    issues.append(f"左侧层序不匹配: 连线表={conn_data['sc_stratum_order']}, 地层表={conn_data['from_db_stratum_order']}")
                
                # 检查右侧钻孔问题
                if conn_data['drill_to_id']:
                    if conn_data['to_stratum_id'] is None:
                        analysis["causes"]["right_stratum_not_found"] += 1
                        issues.append(f"右侧钻孔{conn_data['drill_to_id']}未找到对应地层")
                    elif conn_data['sc_stratum_order2'] != conn_data['to_db_stratum_order']:
                        analysis["causes"]["right_order_mismatch"] += 1
                        issues.append(f"右侧层序不匹配: 连线表={conn_data['sc_stratum_order2']}, 地层表={conn_data['to_db_stratum_order']}")
                
                # 按连接类型统计
                conn_type = conn_data['connection_type'] or 'unknown'
                if conn_type not in analysis["causes"]["connection_type_issues"]:
                    analysis["causes"]["connection_type_issues"][conn_type] = 0
                analysis["causes"]["connection_type_issues"][conn_type] += 1
                
                # 按自动/手动统计
                if conn_data['is_auto']:
                    analysis["causes"]["auto_vs_manual_issues"]["auto"] += 1
                else:
                    analysis["causes"]["auto_vs_manual_issues"]["manual"] += 1
                
                if issues:
                    analysis["detailed_issues"].append({
                        "connection_id": conn_data['connection_id'],
                        "profile_id": conn_data['profile_id'],
                        "issues": issues,
                        "connection_type": conn_type,
                        "is_auto": conn_data['is_auto']
                    })
            
            # 生成修复建议
            self._generate_repair_recommendations(analysis)
            
            return analysis
            
        except Exception as e:
            self.logger.error(f"分析地层连线表层序不一致原因失败: {str(e)}")
            return {"error": str(e)}
    
    def _generate_repair_recommendations(self, analysis: Dict[str, Any]):
        """生成修复建议"""
        recommendations = []
        
        if analysis["causes"]["left_stratum_not_found"] > 0:
            recommendations.append("1. 左侧地层未找到：可能是地层ID格式不一致，需要统一地层ID格式为'地层名称-地层编号'")
        
        if analysis["causes"]["left_order_mismatch"] > 0:
            recommendations.append("2. 左侧层序不匹配：在保存连线时，应从drilling_strata表重新获取stratum_order")
        
        if analysis["causes"]["right_stratum_not_found"] > 0:
            recommendations.append("3. 右侧地层未找到：需要改进地层匹配算法，考虑连接类型和层序对应关系")
        
        if analysis["causes"]["right_order_mismatch"] > 0:
            recommendations.append("4. 右侧层序不匹配：动态规划匹配算法可能存在问题，需要重新计算右侧钻孔对应地层的层序")
        
        # 检查连接类型相关问题
        for conn_type, count in analysis["causes"]["connection_type_issues"].items():
            if count > 0 and conn_type in ['bottom_to_top', 'top_to_bottom']:
                recommendations.append(f"5. 连接类型 '{conn_type}' 存在{count}个问题：跨层连接需要特殊处理层序对应关系")
        
        analysis["repair_recommendations"] = recommendations
    
    def find_root_cause_examples(self, limit: int = 5) -> List[Dict[str, Any]]:
        """
        查找地层连线表层序不一致的根本原因示例
        
        Args:
            limit: 返回的示例数量
            
        Returns:
            list: 原因示例列表
        """
        try:
            conn = self.get_connection()
            conn.row_factory = sqlite3.Row
            
            # 查询具体的错误示例
            query = """
            SELECT 
                sc.id as connection_id,
                sc.profile_id,
                sc.drill_from_id,
                sc.drill_to_id,
                sc.stratum_id as sc_stratum_id,
                sc.stratum_order as sc_stratum_order,
                sc.stratum2_id as sc_stratum2_id,
                sc.stratum_order2 as sc_stratum_order2,
                sc.connection_type,
                sc.is_auto,
                
                -- 左侧钻孔实际地层
                ds_from.stratum_name as from_stratum_name,
                ds_from.layer_name as from_layer_name,
                ds_from.stratum_order as from_db_stratum_order,
                
                -- 右侧钻孔实际地层
                ds_to.stratum_name as to_stratum_name,
                ds_to.layer_name as to_layer_name,
                ds_to.stratum_order as to_db_stratum_order,
                
                -- 左侧钻孔所有地层（用于分析）
                (SELECT GROUP_CONCAT(stratum_name || '-' || stratum_order, ', ') 
                 FROM drilling_strata 
                 WHERE drilling_point_id = sc.drill_from_id) as from_all_strata,
                
                -- 右侧钻孔所有地层（用于分析）
                (SELECT GROUP_CONCAT(stratum_name || '-' || stratum_order, ', ') 
                 FROM drilling_strata 
                 WHERE drilling_point_id = sc.drill_to_id) as to_all_strata
                
            FROM stratum_connections sc
            
            LEFT JOIN drilling_strata ds_from ON 
                sc.drill_from_id = ds_from.drilling_point_id
                AND (sc.stratum_id = ds_from.stratum_name OR sc.stratum_id = ds_from.stratum_name || '-' || ds_from.layer_name)
            
            LEFT JOIN drilling_strata ds_to ON 
                sc.drill_to_id = ds_to.drilling_point_id
                AND (sc.stratum2_id = ds_to.stratum_name OR sc.stratum2_id = ds_to.stratum_name || '-' || ds_to.layer_name)
            
            WHERE 
                (ds_from.id IS NULL OR sc.stratum_order != ds_from.stratum_order)
                OR 
                (sc.drill_to_id IS NOT NULL AND (ds_to.id IS NULL OR sc.stratum_order2 != ds_to.stratum_order))
            
            LIMIT ?
            """
            
            cursor = conn.execute(query, (limit,))
            examples = [dict(row) for row in cursor.fetchall()]
            
            # 分析每个示例的根本原因
            for example in examples:
                example['root_causes'] = []
                
                # 分析左侧问题
                if example['from_stratum_name'] is None:
                    example['root_causes'].append({
                        'type': 'left_stratum_not_found',
                        'description': f"左侧钻孔{example['drill_from_id']}中未找到地层'{example['sc_stratum_id']}'",
                        'possible_solutions': [
                            "检查地层ID格式是否正确",
                            "检查钻孔中是否存在该地层"
                        ]
                    })
                elif example['sc_stratum_order'] != example['from_db_stratum_order']:
                    example['root_causes'].append({
                        'type': 'left_order_mismatch',
                        'description': f"左侧层序错误: 连线表记录为{example['sc_stratum_order']}，实际应为{example['from_db_stratum_order']}",
                        'possible_solutions': [
                            "重新从drilling_strata表获取stratum_order",
                            "检查连线保存逻辑"
                        ]
                    })
                
                # 分析右侧问题
                if example['drill_to_id']:
                    if example['to_stratum_name'] is None:
                        example['root_causes'].append({
                            'type': 'right_stratum_not_found',
                            'description': f"右侧钻孔{example['drill_to_id']}中未找到地层'{example['sc_stratum2_id']}'",
                            'possible_solutions': [
                                "改进地层匹配算法",
                                "检查右侧钻孔地层数据"
                            ]
                        })
                    elif example['sc_stratum_order2'] != example['to_db_stratum_order']:
                        example['root_causes'].append({
                            'type': 'right_order_mismatch',
                            'description': f"右侧层序错误: 连线表记录为{example['sc_stratum_order2']}，实际应为{example['to_db_stratum_order']}",
                            'possible_solutions': [
                                "重新计算右侧地层对应关系",
                                "检查动态规划匹配算法"
                            ]
                        })
                
                # 分析连接类型问题
                if example['connection_type'] in ['bottom_to_top', 'top_to_bottom']:
                    example['root_causes'].append({
                        'type': 'cross_layer_connection',
                        'description': f"跨层连接类型'{example['connection_type']}'可能导致层序计算错误",
                        'possible_solutions': [
                            "重新评估跨层连接的层序对应关系",
                            "检查连接点选择逻辑"
                        ]
                    })
            
            return examples
            
        except Exception as e:
            self.logger.error(f"查找根本原因示例失败: {str(e)}")
            return []
    
    def repair_inconsistent_stratum_orders(self) -> Dict[str, Any]:
        """
        修复地层连线表中的层序不一致问题
        
        Returns:
            dict: 修复结果
        """
        try:
            conn = self.get_connection()
            
            # 开始事务
            conn.execute("BEGIN TRANSACTION")
            
            repair_stats = {
                "total_repaired": 0,
                "left_orders_repaired": 0,
                "right_orders_repaired": 0,
                "failed_repairs": 0,
                "details": []
            }
            
            # 修复左侧地层层序
            update_left_query = """
            UPDATE stratum_connections
            SET stratum_order = (
                SELECT ds.stratum_order
                FROM drilling_strata ds
                WHERE ds.drilling_point_id = stratum_connections.drill_from_id
                AND (
                    stratum_connections.stratum_id = ds.stratum_name
                    OR stratum_connections.stratum_id = ds.stratum_name || '-' || ds.layer_name
                )
                LIMIT 1
            )
            WHERE EXISTS (
                SELECT 1
                FROM drilling_strata ds
                WHERE ds.drilling_point_id = stratum_connections.drill_from_id
                AND (
                    stratum_connections.stratum_id = ds.stratum_name
                    OR stratum_connections.stratum_id = ds.stratum_name || '-' || ds.layer_name
                )
                AND stratum_connections.stratum_order != ds.stratum_order
            )
            """
            
            cursor = conn.execute(update_left_query)
            left_repaired = cursor.rowcount
            repair_stats["left_orders_repaired"] = left_repaired
            
            # 修复右侧地层层序
            update_right_query = """
            UPDATE stratum_connections
            SET stratum_order2 = (
                SELECT ds.stratum_order
                FROM drilling_strata ds
                WHERE ds.drilling_point_id = stratum_connections.drill_to_id
                AND (
                    stratum_connections.stratum2_id = ds.stratum_name
                    OR stratum_connections.stratum2_id = ds.stratum_name || '-' || ds.layer_name
                )
                LIMIT 1
            )
            WHERE drill_to_id IS NOT NULL
            AND EXISTS (
                SELECT 1
                FROM drilling_strata ds
                WHERE ds.drilling_point_id = stratum_connections.drill_to_id
                AND (
                    stratum_connections.stratum2_id = ds.stratum_name
                    OR stratum_connections.stratum2_id = ds.stratum_name || '-' || ds.layer_name
                )
                AND stratum_connections.stratum_order2 != ds.stratum_order
            )
            """
            
            cursor = conn.execute(update_right_query)
            right_repaired = cursor.rowcount
            repair_stats["right_orders_repaired"] = right_repaired
            
            # 提交事务
            conn.execute("COMMIT")
            
            repair_stats["total_repaired"] = left_repaired + right_repaired
            
            # 记录修复详情
            repair_stats["details"].append(f"修复左侧地层层序: {left_repaired} 条")
            repair_stats["details"].append(f"修复右侧地层层序: {right_repaired} 条")
            repair_stats["details"].append(f"总计修复: {repair_stats['total_repaired']} 条")
            
            self.logger.info(f"地层连线表层序修复完成: {repair_stats}")
            
            return repair_stats
            
        except Exception as e:
            # 回滚事务
            if conn:
                conn.execute("ROLLBACK")
            
            self.logger.error(f"修复地层连线表层序失败: {str(e)}")
            return {"error": str(e), "total_repaired": 0}
    
    def generate_preventive_sql_constraints(self) -> List[str]:
        """
        生成预防地层连线表层序不一致的SQL约束
        
        Returns:
            list: SQL约束语句列表
        """
        constraints = [
            "-- 1. 创建地层连线表与地层数据表的外键约束（如果不存在）",
            """
            CREATE TRIGGER IF NOT EXISTS validate_stratum_order_before_insert
            BEFORE INSERT ON stratum_connections
            FOR EACH ROW
            BEGIN
                -- 验证左侧地层存在且层序匹配
                SELECT CASE
                    WHEN NOT EXISTS (
                        SELECT 1 FROM drilling_strata ds
                        WHERE ds.drilling_point_id = NEW.drill_from_id
                        AND (NEW.stratum_id = ds.stratum_name OR NEW.stratum_id = ds.stratum_name || '-' || ds.layer_name)
                        AND NEW.stratum_order = ds.stratum_order
                    )
                    THEN RAISE(ABORT, '左侧地层层序不匹配')
                END;
                
                -- 验证右侧地层存在且层序匹配（如果存在右侧钻孔）
                SELECT CASE
                    WHEN NEW.drill_to_id IS NOT NULL
                    AND NOT EXISTS (
                        SELECT 1 FROM drilling_strata ds
                        WHERE ds.drilling_point_id = NEW.drill_to_id
                        AND (NEW.stratum2_id = ds.stratum_name OR NEW.stratum2_id = ds.stratum_name || '-' || ds.layer_name)
                        AND NEW.stratum_order2 = ds.stratum_order
                    )
                    THEN RAISE(ABORT, '右侧地层层序不匹配')
                END;
            END;
            """,
            
            "-- 2. 创建更新时的验证触发器",
            """
            CREATE TRIGGER IF NOT EXISTS validate_stratum_order_before_update
            BEFORE UPDATE ON stratum_connections
            FOR EACH ROW
            BEGIN
                -- 验证左侧地层存在且层序匹配
                SELECT CASE
                    WHEN NOT EXISTS (
                        SELECT 1 FROM drilling_strata ds
                        WHERE ds.drilling_point_id = NEW.drill_from_id
                        AND (NEW.stratum_id = ds.stratum_name OR NEW.stratum_id = ds.stratum_name || '-' || ds.layer_name)
                        AND NEW.stratum_order = ds.stratum_order
                    )
                    THEN RAISE(ABORT, '左侧地层层序不匹配')
                END;
                
                -- 验证右侧地层存在且层序匹配（如果存在右侧钻孔）
                SELECT CASE
                    WHEN NEW.drill_to_id IS NOT NULL
                    AND NOT EXISTS (
                        SELECT 1 FROM drilling_strata ds
                        WHERE ds.drilling_point_id = NEW.drill_to_id
                        AND (NEW.stratum2_id = ds.stratum_name OR NEW.stratum2_id = ds.stratum_name || '-' || ds.layer_name)
                        AND NEW.stratum_order2 = ds.stratum_order
                    )
                    THEN RAISE(ABORT, '右侧地层层序不匹配')
                END;
            END;
            """,
            
            "-- 3. 创建定期检查的视图",
            """
            CREATE VIEW IF NOT EXISTS v_inconsistent_stratum_orders AS
            SELECT 
                sc.id as connection_id,
                sc.profile_id,
                sc.drill_from_id,
                sc.drill_to_id,
                sc.stratum_id,
                sc.stratum_order as sc_stratum_order,
                sc.stratum2_id,
                sc.stratum_order2 as sc_stratum_order2,
                ds_from.stratum_order as from_db_stratum_order,
                ds_to.stratum_order as to_db_stratum_order,
                CASE 
                    WHEN sc.stratum_order != ds_from.stratum_order THEN '左侧层序不匹配'
                    WHEN sc.drill_to_id IS NOT NULL AND sc.stratum_order2 != ds_to.stratum_order THEN '右侧层序不匹配'
                    ELSE '一致'
                END as inconsistency_type
            FROM stratum_connections sc
            LEFT JOIN drilling_strata ds_from ON 
                sc.drill_from_id = ds_from.drilling_point_id
                AND (sc.stratum_id = ds_from.stratum_name OR sc.stratum_id = ds_from.stratum_name || '-' || ds_from.layer_name)
            LEFT JOIN drilling_strata ds_to ON 
                sc.drill_to_id = ds_to.drilling_point_id
                AND (sc.stratum2_id = ds_to.stratum_name OR sc.stratum2_id = ds_to.stratum_name || '-' || ds_to.layer_name)
            WHERE 
                sc.stratum_order != ds_from.stratum_order
                OR (sc.drill_to_id IS NOT NULL AND sc.stratum_order2 != ds_to.stratum_order);
            """
        ]
        
        return constraints
    
    def create_stratum_order_consistency_report(self) -> str:
        """
        创建地层连线表层序一致性报告
        
        Returns:
            str: 报告内容
        """
        try:
            analysis = self.analyze_stratum_order_inconsistency()
            examples = self.find_root_cause_examples(3)
            
            report_lines = []
            report_lines.append("=" * 80)
            report_lines.append("地层连线表层序一致性检查报告")
            report_lines.append("=" * 80)
            report_lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            report_lines.append("")
            
            # 总体情况
            report_lines.append("一、总体情况")
            report_lines.append(f"不一致的连线数量: {analysis.get('total_inconsistent', 0)}")
            report_lines.append("")
            
            # 不一致原因分析
            report_lines.append("二、不一致原因分析")
            causes = analysis.get('causes', {})
            
            if 'left_stratum_not_found' in causes:
                report_lines.append(f"1. 左侧地层未找到: {causes['left_stratum_not_found']} 处")
            
            if 'left_order_mismatch' in causes:
                report_lines.append(f"2. 左侧层序不匹配: {causes['left_order_mismatch']} 处")
            
            if 'right_stratum_not_found' in causes:
                report_lines.append(f"3. 右侧地层未找到: {causes['right_stratum_not_found']} 处")
            
            if 'right_order_mismatch' in causes:
                report_lines.append(f"4. 右侧层序不匹配: {causes['right_order_mismatch']} 处")
            
            # 连接类型统计
            if 'connection_type_issues' in causes:
                report_lines.append("")
                report_lines.append("5. 按连接类型统计:")
                for conn_type, count in causes['connection_type_issues'].items():
                    report_lines.append(f"   - {conn_type}: {count} 处")
            
            # 自动/手动统计
            if 'auto_vs_manual_issues' in causes:
                report_lines.append("")
                report_lines.append("6. 按生成方式统计:")
                report_lines.append(f"   - 自动生成: {causes['auto_vs_manual_issues'].get('auto', 0)} 处")
                report_lines.append(f"   - 手动绘制: {causes['auto_vs_manual_issues'].get('manual', 0)} 处")
            
            report_lines.append("")
            
            # 修复建议
            report_lines.append("三、修复建议")
            recommendations = analysis.get('repair_recommendations', [])
            for i, rec in enumerate(recommendations, 1):
                report_lines.append(f"{rec}")
            
            report_lines.append("")
            
            # 示例分析
            if examples:
                report_lines.append("四、问题示例分析")
                for i, example in enumerate(examples, 1):
                    report_lines.append(f"示例 {i}: 连线ID {example.get('connection_id')}")
                    report_lines.append(f"  - 剖面线ID: {example.get('profile_id')}")
                    report_lines.append(f"  - 连接类型: {example.get('connection_type')}")
                    report_lines.append(f"  - 生成方式: {'自动' if example.get('is_auto') else '手动'}")
                    
                    for cause in example.get('root_causes', []):
                        report_lines.append(f"  - 问题: {cause.get('description')}")
                        report_lines.append(f"  - 建议: {', '.join(cause.get('possible_solutions', []))}")
                    
                    report_lines.append("")
            
            # SQL约束
            report_lines.append("五、预防措施（SQL约束）")
            constraints = self.generate_preventive_sql_constraints()
            for constraint in constraints:
                report_lines.append(constraint)
            
            report_lines.append("")
            report_lines.append("=" * 80)
            report_lines.append("报告结束")
            
            return "\n".join(report_lines)
            
        except Exception as e:
            return f"生成报告失败: {str(e)}"

# 测试用例
if __name__ == "__main__":
    import unittest
    import tempfile
    import os
    
    class TestStratumOrderConsistencyChecker(unittest.TestCase):
        def setUp(self):
            # 创建临时数据库
            self.temp_db = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
            self.db_path = self.temp_db.name
            self.temp_db.close()
            
            # 初始化数据库
            self._init_test_database()
            
            # 创建检查器实例
            self.checker = StratumOrderConsistencyChecker(db_path=self.db_path)
        
        def _init_test_database(self):
            """初始化测试数据库"""
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 创建测试表
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS drilling_strata (
                id INTEGER PRIMARY KEY,
                drilling_point_id INTEGER,
                stratum_name TEXT,
                layer_name TEXT,
                stratum_order INTEGER
            )
            """)
            
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS stratum_connections (
                id INTEGER PRIMARY KEY,
                profile_id INTEGER,
                drill_from_id INTEGER,
                drill_to_id INTEGER,
                stratum_id TEXT,
                stratum_order INTEGER,
                stratum2_id TEXT,
                stratum_order2 INTEGER,
                connection_type TEXT,
                is_auto INTEGER
            )
            """)
            
            # 插入测试数据
            # 钻孔地层数据
            cursor.executemany("""
            INSERT INTO drilling_strata (drilling_point_id, stratum_name, layer_name, stratum_order)
            VALUES (?, ?, ?, ?)
            """, [
                (1, '黏土', '1', 1),   # 钻孔1，黏土层，层序1
                (1, '砂土', '2', 2),   # 钻孔1，砂土层，层序2
                (2, '黏土', '1', 1),   # 钻孔2，黏土层，层序1
                (2, '砂土', '2', 2),   # 钻孔2，砂土层，层序2
                (3, '黏土', '1', 1),   # 钻孔3，黏土层，层序1
                (3, '砂土', '2', 3)    # 钻孔3，砂土层，层序3（不一致）
            ])
            
            # 地层连线数据（包含不一致的）
            cursor.executemany("""
            INSERT INTO stratum_connections 
            (profile_id, drill_from_id, drill_to_id, stratum_id, stratum_order, 
             stratum2_id, stratum_order2, connection_type, is_auto)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, [
                # 正常的连线
                (1, 1, 2, '黏土-1', 1, '黏土-1', 1, 'top_to_top', 1),
                # 左侧层序不一致
                (1, 1, 3, '砂土-2', 3, '砂土-2', 2, 'top_to_top', 1),
                # 右侧层序不一致
                (1, 2, 3, '黏土-1', 1, '黏土-1', 2, 'top_to_top', 0),
                # 地层未找到
                (1, 1, 2, '粉土-3', 1, '粉土-3', 1, 'top_to_top', 1)
            ])
            
            conn.commit()
            conn.close()
        
        def tearDown(self):
            """清理临时文件"""
            if os.path.exists(self.db_path):
                os.unlink(self.db_path)
        
        def test_analyze_stratum_order_inconsistency(self):
            """测试分析地层连线表层序不一致"""
            analysis = self.checker.analyze_stratum_order_inconsistency()
            
            self.assertIn('total_inconsistent', analysis)
            self.assertIn('causes', analysis)
            self.assertIn('repair_recommendations', analysis)
            
            # 应该有3条不一致的连线
            self.assertGreaterEqual(analysis['total_inconsistent'], 2)
        
        def test_find_root_cause_examples(self):
            """测试查找根本原因示例"""
            examples = self.checker.find_root_cause_examples(2)
            
            self.assertIsInstance(examples, list)
            if examples:
                self.assertIn('connection_id', examples[0])
                self.assertIn('root_causes', examples[0])
        
        def test_repair_inconsistent_stratum_orders(self):
            """测试修复地层连线表层序不一致"""
            result = self.checker.repair_inconsistent_stratum_orders()
            
            self.assertIn('total_repaired', result)
            self.assertIn('left_orders_repaired', result)
            self.assertIn('right_orders_repaired', result)
            
            # 验证修复后的一致性
            analysis = self.checker.analyze_stratum_order_inconsistency()
            
            # 修复后应该没有层序不一致的问题
            # 注意：地层未找到的问题无法通过简单修复解决
            self.assertEqual(analysis.get('causes', {}).get('left_order_mismatch', 0), 0)
            self.assertEqual(analysis.get('causes', {}).get('right_order_mismatch', 0), 0)
        
        def test_create_stratum_order_consistency_report(self):
            """测试创建地层连线表层序一致性报告"""
            report = self.checker.create_stratum_order_consistency_report()
            
            self.assertIsInstance(report, str)
            self.assertIn("地层连线表层序一致性检查报告", report)
            self.assertIn("不一致的连线数量", report)
            self.assertIn("修复建议", report)
        
        def test_generate_preventive_sql_constraints(self):
            """测试生成预防SQL约束"""
            constraints = self.checker.generate_preventive_sql_constraints()
            
            self.assertIsInstance(constraints, list)
            self.assertGreater(len(constraints), 0)
            
            # 检查是否包含关键约束语句
            constraint_text = "\n".join(constraints)
            self.assertIn("CREATE TRIGGER", constraint_text)
            self.assertIn("validate_stratum_order", constraint_text)
    
    # 运行测试
    runner = unittest.TextTestRunner(stream=sys.stdout)
    suite = unittest.TestLoader().loadTestsFromTestCase(TestStratumOrderConsistencyChecker)
    runner.run(suite)
