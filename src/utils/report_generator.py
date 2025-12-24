#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
报告生成工具类
实现Word格式报告的自动生成功能
"""

import os
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional

logger = logging.getLogger('report_generator')


class ReportGenerator:
    """报告生成工具类"""
    
    def __init__(self, business_manager=None):
        """
        初始化报告生成器
        
        Args:
            business_manager: 业务管理器实例
        """
        self.business_manager = business_manager
    
    def generate_geotechnical_report(self, project_data: Dict[str, Any], 
                                   template_type: str = "标准岩土工程勘察报告",
                                   include_chapters: List[str] = None) -> Dict[str, Any]:
        """
        生成岩土工程勘察报告
        
        Args:
            project_data: 项目数据
            template_type: 报告模板类型
            include_chapters: 包含的章节列表
            
        Returns:
            报告内容字典
        """
        try:
            # 默认包含所有章节
            if include_chapters is None:
                include_chapters = ["工程概况", "场地工程地质条件", "地基稳定性评价", 
                                  "基础方案建议", "结论与建议"]
            
            # 生成报告内容
            report_content = {}
            
            # 报告封面
            report_content['cover'] = self._generate_cover(project_data, template_type)
            
            # 目录
            report_content['toc'] = self._generate_table_of_contents(include_chapters)
            
            # 各章节内容
            for chapter in include_chapters:
                if chapter == "工程概况":
                    report_content['project_overview'] = self._generate_project_overview(project_data)
                elif chapter == "场地工程地质条件":
                    report_content['site_conditions'] = self._generate_site_conditions(project_data)
                elif chapter == "地基稳定性评价":
                    report_content['stability_evaluation'] = self._generate_stability_evaluation(project_data)
                elif chapter == "基础方案建议":
                    report_content['foundation_suggestions'] = self._generate_foundation_suggestions(project_data)
                elif chapter == "施工注意事项":
                    report_content['construction_notes'] = self._generate_construction_notes(project_data)
                elif chapter == "结论与建议":
                    report_content['conclusions'] = self._generate_conclusions(project_data)
            
            # 报告附件
            report_content['attachments'] = self._generate_attachments(project_data)
            
            return {
                'report_content': report_content,
                'template_type': template_type,
                'chapter_count': len(include_chapters),
                'generation_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            
        except Exception as e:
            logger.error(f"生成岩土工程勘察报告失败: {str(e)}")
            return {}
    
    def _generate_cover(self, project_data: Dict[str, Any], template_type: str) -> str:
        """生成报告封面"""
        cover = f"""
{template_type}

项目名称：{project_data.get('project_name', '未知项目')}

勘察单位：{project_data.get('survey_company', '未知单位')}

报告编号：{project_data.get('report_number', '未知编号')}

报告日期：{datetime.now().strftime('%Y年%m月%d日')}

"""
        return cover.strip()
    
    def _generate_table_of_contents(self, chapters: List[str]) -> str:
        """生成目录"""
        toc = "目 录\n\n"
        
        for i, chapter in enumerate(chapters, 1):
            toc += f"{i}. {chapter} ........................................................................ {i}\n"
        
        # 添加附件目录
        toc += f"\n附件 ........................................................................ {len(chapters) + 1}"
        
        return toc
    
    def _generate_project_overview(self, project_data: Dict[str, Any]) -> str:
        """生成工程概况章节"""
        content = """
1 工程概况

1.1 项目基本信息

• 项目名称：{project_name}
• 项目地点：{project_location}
• 建设单位：{construction_company}
• 勘察单位：{survey_company}
• 勘察时间：{survey_period}

1.2 勘察工作概况

1.2.1 勘察目的

本次勘察的主要目的是查明场地的工程地质条件，为工程设计提供可靠的地质依据。具体包括：

(1) 查明场地地层结构、岩土物理力学性质；
(2) 查明地下水埋藏条件及其对工程的影响；
(3) 评价场地稳定性和适宜性；
(4) 提出合理的基础方案建议。

1.2.2 勘察方法

本次勘察采用以下方法：

• 工程地质测绘与调查
• 钻探取样
• 原位测试（标准贯入试验、静力触探试验等）
• 室内土工试验

1.2.3 完成工作量

本次勘察完成的主要工作量如下：

• 工程地质测绘：{survey_area} km²
• 钻探总进尺：{total_drilling_depth} m
• 标准贯入试验：{sp_test_count} 次
• 静力触探试验：{cpt_test_count} 次
• 土工试验样品：{soil_test_count} 组

1.3 勘察依据

本次勘察主要依据以下规范标准：

• 《岩土工程勘察规范》（GB 50021-2001）
• 《建筑地基基础设计规范》（GB 50007-2011）
• 《建筑工程地质勘探与取样技术规程》（JGJ/T 87-2012）
• 相关设计文件和技术要求
"""
        
        # 填充数据
        data = {
            'project_name': project_data.get('project_name', '未知项目'),
            'project_location': project_data.get('project_location', '未知地点'),
            'construction_company': project_data.get('construction_company', '未知单位'),
            'survey_company': project_data.get('survey_company', '未知单位'),
            'survey_period': project_data.get('survey_period', '未知时间'),
            'survey_area': project_data.get('survey_area', 0),
            'total_drilling_depth': project_data.get('total_drilling_depth', 0),
            'sp_test_count': project_data.get('sp_test_count', 0),
            'cpt_test_count': project_data.get('cpt_test_count', 0),
            'soil_test_count': project_data.get('soil_test_count', 0)
        }
        
        return content.format(**data)
    
    def _generate_site_conditions(self, project_data: Dict[str, Any]) -> str:
        """生成场地工程地质条件章节"""
        content = """
2 场地工程地质条件

2.1 地形地貌

2.1.1 地形特征

场地位于{location_description}，地形{terrain_feature}，地面高程在{elevation_range} m之间，相对高差{height_difference} m。场地内{terrain_condition}。

2.1.2 地貌类型

场地属于{landform_type}地貌单元，{landform_description}。

2.2 地层岩性

2.2.1 地层分布特征

根据钻探揭露，场地内地层分布{strata_distribution}，主要地层包括{main_strata}。各地层特征分述如下：

{strata_description}

2.2.2 岩性特征

各土层的主要岩性特征如下：

{rock_properties}

2.3 水文地质条件

2.3.1 地下水类型

场地内地下水主要为{groundwater_type}，{groundwater_description}。

2.3.2 水位埋深

勘察期间测得地下水位埋深在{water_level_range} m之间，水位年变幅约{water_level_variation} m。

2.4 不良地质作用

场地内{adverse_geology}，{adverse_geology_description}。
"""
        
        # 获取地层数据
        strata_data = project_data.get('strata_data', [])
        strata_description = ""
        rock_properties = ""
        
        for i, stratum in enumerate(strata_data, 1):
            strata_description += f"({i}) {stratum.get('stratum_code', '')}层：{stratum.get('description', '')}\n"
            rock_properties += f"• {stratum.get('stratum_code', '')}层：{stratum.get('rock_properties', '')}\n"
        
        # 填充数据
        data = {
            'location_description': project_data.get('location_description', '未知区域'),
            'terrain_feature': project_data.get('terrain_feature', '平坦'),
            'elevation_range': project_data.get('elevation_range', '0-0'),
            'height_difference': project_data.get('height_difference', 0),
            'terrain_condition': project_data.get('terrain_condition', '地势较为平坦'),
            'landform_type': project_data.get('landform_type', '冲积平原'),
            'landform_description': project_data.get('landform_description', '地势平坦'),
            'strata_distribution': project_data.get('strata_distribution', '较为均匀'),
            'main_strata': project_data.get('main_strata', '粉质粘土、砂土等'),
            'strata_description': strata_description,
            'rock_properties': rock_properties,
            'groundwater_type': project_data.get('groundwater_type', '孔隙潜水'),
            'groundwater_description': project_data.get('groundwater_description', '主要赋存于砂土层中'),
            'water_level_range': project_data.get('water_level_range', '1.5-2.5'),
            'water_level_variation': project_data.get('water_level_variation', 1.0),
            'adverse_geology': project_data.get('adverse_geology', '未发现明显的不良地质作用'),
            'adverse_geology_description': project_data.get('adverse_geology_description', '场地稳定性较好')
        }
        
        return content.format(**data)
    
    def _generate_stability_evaluation(self, project_data: Dict[str, Any]) -> str:
        """生成地基稳定性评价章节"""
        content = """
3 地基稳定性评价

3.1 地基承载力评价

3.1.1 各土层承载力特征值

根据试验结果和地区经验，各土层承载力特征值建议如下：

{bearing_capacity_table}

3.1.2 承载力计算

根据规范要求，对主要土层进行了承载力计算，结果如下：

{bearing_capacity_calculation}

3.2 变形特性评价

3.2.1 沉降计算

采用分层总和法对典型荷载条件下的沉降进行了计算，最大沉降量为{max_settlement} mm，差异沉降为{differential_settlement} mm，满足规范要求。

3.2.2 变形控制

建议采取以下措施控制变形：

{deformation_control_measures}

3.3 特殊土评价

3.3.1 液化判定

根据标准贯入试验结果，按照《建筑抗震设计规范》进行液化判定，{liquidation_evaluation}。

3.3.2 湿陷性评价

{colapsibility_evaluation}

3.3.3 腐蚀性评价

根据土样和水样分析结果，{corrosion_evaluation}。
"""
        
        # 生成承载力表格
        strata_data = project_data.get('strata_data', [])
        bearing_capacity_table = ""
        
        for stratum in strata_data:
            code = stratum.get('stratum_code', '')
            name = stratum.get('stratum_name', '')
            capacity = stratum.get('bearing_capacity', 0)
            bearing_capacity_table += f"• {code}层（{name}）：{capacity} kPa\n"
        
        # 填充数据
        data = {
            'bearing_capacity_table': bearing_capacity_table,
            'bearing_capacity_calculation': project_data.get('bearing_capacity_calculation', '计算过程详见附件'),
            'max_settlement': project_data.get('max_settlement', 0),
            'differential_settlement': project_data.get('differential_settlement', 0),
            'deformation_control_measures': project_data.get('deformation_control_measures', '加强基础刚度，控制荷载分布'),
            'liquidation_evaluation': project_data.get('liquidation_evaluation', '场地内土层不液化'),
            'colapsibility_evaluation': project_data.get('colapsibility_evaluation', '场地内土层无湿陷性'),
            'corrosion_evaluation': project_data.get('corrosion_evaluation', '土和水对混凝土结构无腐蚀性')
        }
        
        return content.format(**data)
    
    def _generate_foundation_suggestions(self, project_data: Dict[str, Any]) -> str:
        """生成基础方案建议章节"""
        content = """
4 基础方案建议

4.1 基础类型建议

4.1.1 推荐基础形式

根据场地工程地质条件和建筑物荷载特点，建议采用{recommended_foundation_type}基础。

4.1.2 基础埋深建议

建议基础埋深在{foundation_depth_range} m，具体应根据地下水位和冻深等因素确定。

4.2 地基处理建议

4.2.1 地基处理必要性

{foundation_treatment_necessity}

4.2.2 处理措施建议

建议采取以下地基处理措施：

{treatment_measures}

4.3 施工注意事项

4.3.1 基坑支护

{excavation_support}

4.3.2 降水措施

{dewatering_measures}

4.3.3 质量检测

{quality_inspection}
"""
        
        # 填充数据
        data = {
            'recommended_foundation_type': project_data.get('recommended_foundation_type', '浅基础'),
            'foundation_depth_range': project_data.get('foundation_depth_range', '1.5-2.0'),
            'foundation_treatment_necessity': project_data.get('foundation_treatment_necessity', '根据计算分析，天然地基可以满足要求'),
            'treatment_measures': project_data.get('treatment_measures', '无需特殊处理'),
            'excavation_support': project_data.get('excavation_support', '基坑开挖时应根据深度采取适当的支护措施'),
            'dewatering_measures': project_data.get('dewatering_measures', '施工期间应采取有效的降水措施'),
            'quality_inspection': project_data.get('quality_inspection', '施工过程中应进行必要的质量检测和监测')
        }
        
        return content.format(**data)
    
    def _generate_construction_notes(self, project_data: Dict[str, Any]) -> str:
        """生成施工注意事项章节"""
        content = """
5 施工注意事项

5.1 一般要求

{general_requirements}

5.2 特殊要求

{special_requirements}

5.3 安全措施

{safety_measures}
"""
        
        # 填充数据
        data = {
            'general_requirements': project_data.get('general_requirements', '严格按照设计图纸和规范要求施工'),
            'special_requirements': project_data.get('special_requirements', '注意保护周边环境和现有设施'),
            'safety_measures': project_data.get('safety_measures', '制定完善的安全预案，确保施工安全')
        }
        
        return content.format(**data)
    
    def _generate_conclusions(self, project_data: Dict[str, Any]) -> str:
        """生成结论与建议章节"""
        content = """
6 结论与建议

6.1 主要结论

6.1.1 工程地质条件评价

{geological_condition_evaluation}

6.1.2 适宜性评价

{suitability_evaluation}

6.2 建议措施

6.2.1 设计建议

{design_suggestions}

6.2.2 施工建议

{construction_suggestions}

6.3 需要说明的问题

{additional_notes}
"""
        
        # 填充数据
        data = {
            'geological_condition_evaluation': project_data.get('geological_condition_evaluation', '场地工程地质条件总体较好'),
            'suitability_evaluation': project_data.get('suitability_evaluation', '场地适宜工程建设'),
            'design_suggestions': project_data.get('design_suggestions', '建议按本报告提供的地质参数进行设计'),
            'construction_suggestions': project_data.get('construction_suggestions', '施工中应注意本报告提出的各项建议'),
            'additional_notes': project_data.get('additional_notes', '无')
        }
        
        return content.format(**data)
    
    def _generate_attachments(self, project_data: Dict[str, Any]) -> str:
        """生成报告附件"""
        attachments = """
附件

1. 勘探点一览表
2. 地层分布统计表
3. 土工试验汇总表
4. 标准贯入试验统计表
5. 静力触探数据统计表
6. 工程地质剖面图
7. 钻孔柱状图
8. 其他相关图表

注：以上附件详见相关统计表格和CAD图表输出。
"""
        return attachments
    
    def export_to_word(self, report_data: Dict[str, Any], file_path: str) -> bool:
        """
        导出为Word格式
        
        Args:
            report_data: 报告数据
            file_path: 文件路径
            
        Returns:
            是否成功
        """
        try:
            # 这里应该实现实际的Word导出逻辑
            # 目前只是生成文本格式的报告文件
            
            report_content = report_data.get('report_content', {})
            
            with open(file_path, 'w', encoding='utf-8') as f:
                # 写入封面
                f.write(report_content.get('cover', '') + '\n\n')
                
                # 写入目录
                f.write(report_content.get('toc', '') + '\n\n')
                
                # 写入各章节
                chapters = ['project_overview', 'site_conditions', 'stability_evaluation', 
                           'foundation_suggestions', 'construction_notes', 'conclusions']
                
                for chapter in chapters:
                    if chapter in report_content:
                        f.write(report_content[chapter] + '\n\n')
                
                # 写入附件
                f.write(report_content.get('attachments', '') + '\n')
            
            logger.info(f"报告已导出到: {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"导出Word失败: {str(e)}")
            return False
    
    def generate_statistical_report(self, statistics_data: Dict[str, Any], 
                                  report_type: str) -> str:
        """
        生成统计报告
        
        Args:
            statistics_data: 统计数据
            report_type: 报告类型
            
        Returns:
            报告文本
        """
        try:
            if report_type == "土工试验汇总表":
                return self._generate_soil_test_report(statistics_data)
            elif report_type == "标准贯入试验统计表":
                return self._generate_sp_test_report(statistics_data)
            elif report_type == "静力触探数据统计表":
                return self._generate_cpt_report(statistics_data)
            else:
                return f"{report_type}统计报告\n\n数据统计完成。"
                
        except Exception as e:
            logger.error(f"生成统计报告失败: {str(e)}")
            return f"生成{report_type}统计报告时发生错误: {str(e)}"
    
    def _generate_soil_test_report(self, data: Dict[str, Any]) -> str:
        """生成土工试验统计报告"""
        report = "土工试验统计报告\n\n"
        
        for indicator, stats in data.items():
            report += f"{indicator}:\n"
            report += f"  样本数量: {stats.get('sample_count', 0)}\n"
            report += f"  平均值: {stats.get('mean_value', 0):.3f}\n"
            report += f"  标准差: {stats.get('std_deviation', 0):.3f}\n"
            report += f"  标准值: {stats.get('standard_value', 0):.3f}\n"
            report += f"  统计修正系数: {stats.get('statistical_correction_factor', 0):.3f}\n\n"
        
        return report
    
    def _generate_sp_test_report(self, data: Dict[str, Any]) -> str:
        """生成标准贯入试验统计报告"""
        report = "标准贯入试验统计报告\n\n"
        
        for stratum, stats in data.items():
            report += f"{stratum}地层:\n"
            report += f"  样本数量: {stats.get('sample_count', 0)}\n"
            report += f"  平均击数: {stats.get('mean_value', 0):.1f}\n"
            report += f"  标准差: {stats.get('std_deviation', 0):.1f}\n"
            report += f"  标准值: {stats.get('standard_value', 0):.1f}\n\n"
        
        return report
    
    def _generate_cpt_report(self, data: Dict[str, Any]) -> str:
        """生成静力触探统计报告"""
        report = "静力触探试验统计报告\n\n"
        
        for indicator, stats in data.items():
            report += f"{indicator}:\n"
            report += f"  样本数量: {stats.get('sample_count', 0)}\n"
            report += f"  平均值: {stats.get('mean_value', 0):.2f}\n"
            report += f"  标准差: {stats.get('std_deviation', 0):.2f}\n"
            report += f"  标准值: {stats.get('standard_value', 0):.2f}\n\n"
        
        return report


# 测试代码
if __name__ == "__main__":
    # 测试报告生成器
    generator = ReportGenerator()
    
    # 测试数据
    test_project_data = {
        'project_name': '测试工程项目',
        'project_location': '某市某区',
        'construction_company': '某建设公司',
        'survey_company': '某勘察单位',
        'survey_period': '2024年1月-2024年3月',
        'survey_area': 0.5,
        'total_drilling_depth': 150.0,
        'sp_test_count': 25,
        'cpt_test_count': 10,
        'soil_test_count': 30
    }
    
    # 生成报告
    report = generator.generate_geotechnical_report(test_project_data)
    print("报告生成完成")
    print(f"包含 {report.get('chapter_count', 0)} 个章节")
    
    # 导出测试
    generator.export_to_word(report, "test_report.docx")