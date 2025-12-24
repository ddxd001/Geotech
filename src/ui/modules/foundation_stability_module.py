#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
地基稳定性评价模块
依据相关规范实现地震液化判定、湿陷性评价、腐蚀性评价、冻胀性评价功能
"""

import logging
import numpy as np
import pandas as pd
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QGroupBox,
                            QLabel, QPushButton, QComboBox, QTextEdit, QTableWidget,
                            QTableWidgetItem, QGridLayout, QFileDialog, QMessageBox,
                            QDoubleSpinBox, QSpinBox, QCheckBox, QLineEdit, QSplitter)
from PyQt5.QtCore import Qt, pyqtSignal, QThread
from PyQt5.QtGui import QColor, QFont

# 设置日志
logger = logging.getLogger(__name__)


class FoundationStabilityWorker(QThread):
    """地基稳定性评价后台工作线程"""
    
    # 信号定义
    calculation_completed = pyqtSignal(str, dict)  # 计算完成信号
    progress_updated = pyqtSignal(int)  # 进度更新信号
    
    def __init__(self, evaluation_type, parameters, data=None):
        """
        初始化工作线程
        
        Args:
            evaluation_type: 评价类型
            parameters: 评价参数
            data: 输入数据
        """
        super().__init__()
        self.evaluation_type = evaluation_type
        self.parameters = parameters
        self.data = data
        self.result = {}
    
    def run(self):
        """执行评价计算"""
        try:
            self.progress_updated.emit(10)
            
            if self.evaluation_type == "地震液化判定":
                self.result = self.calculate_liquefaction()
            elif self.evaluation_type == "湿陷性评价":
                self.result = self.calculate_collapsibility()
            elif self.evaluation_type == "腐蚀性评价":
                self.result = self.calculate_corrosion()
            elif self.evaluation_type == "冻胀性评价":
                self.result = self.calculate_frost_heave()
            
            self.progress_updated.emit(100)
            self.calculation_completed.emit(self.evaluation_type, self.result)
            
        except Exception as e:
            logger.error(f"地基稳定性评价计算失败: {str(e)}")
            self.result = {"error": str(e)}
            self.calculation_completed.emit(self.evaluation_type, self.result)
    
    def calculate_liquefaction(self):
        """地震液化判定计算"""
        result = {
            "method": self.parameters.get("method", "标准贯入法"),
            "liquefaction_layers": [],
            "liquefaction_index": 0.0,
            "evaluation_level": "",
            "summary": "",
            "recommendations": []
        }
        
        # 标准贯入法计算 (GB50011-2010规范)
        if result["method"] == "标准贯入法":
            n_value = self.parameters.get("n_value", 0)
            clay_content = self.parameters.get("clay_content", 0)
            water_depth = self.parameters.get("water_depth", 0)
            depth = self.parameters.get("depth", 0)
            earthquake_level = self.parameters.get("earthquake_level", 7)
            
            # 计算临界锤击数 Ncr (GB50011-2010规范公式)
            # Ncr = N0 * β * ln(0.6 * ds + 1.5) - 0.1 * dw * (3 - ρc)
            
            # 基准锤击数 N0
            n0_values = {6: 6, 7: 10, 8: 16, 9: 24}
            n0 = n0_values.get(earthquake_level, 10)
            
            # 深度修正系数 β
            if depth <= 5:
                beta = 0.8
            elif depth <= 10:
                beta = 0.95
            elif depth <= 15:
                beta = 1.1
            else:
                beta = 1.05
            
            # 黏粒含量修正系数 ρc
            if clay_content <= 3:
                rho_c = 3
            elif clay_content <= 10:
                rho_c = clay_content
            else:
                rho_c = 10
            
            # 计算临界锤击数
            n_cr = n0 * beta * np.log(0.6 * depth + 1.5) - 0.1 * water_depth * (3 - rho_c)
            n_cr = max(n_cr, 0)  # 确保非负
            
            # 液化判定
            is_liquefied = n_value < n_cr
            
            # 计算液化指数 IlE
            if is_liquefied:
                # 液化指数计算公式: IlE = Σ(1 - Ni/Ncri) * di * wi
                # 简化计算单层液化指数
                il_e = (1 - n_value / n_cr) * 10  # 假设层厚10m，权重系数1
                
                # 划分液化等级 (GB50011-2010规范)
                if il_e <= 6:
                    level = "轻微液化"
                    result["recommendations"] = ["可不采取抗液化措施", "建议加强基础整体性"]
                elif il_e <= 18:
                    level = "中等液化"
                    result["recommendations"] = ["建议采取部分抗液化措施", "可采用桩基础或地基处理"]
                else:
                    level = "严重液化"
                    result["recommendations"] = ["必须采取抗液化措施", "建议采用桩基础或深层地基处理"]
                
                result["liquefaction_layers"].append({
                    "depth": depth,
                    "n_value": n_value,
                    "n_cr": round(n_cr, 2),
                    "is_liquefied": is_liquefied,
                    "il_e": round(il_e, 2),
                    "layer_thickness": 10,  # 假设层厚
                    "weight_factor": 1.0   # 权重系数
                })
                result["liquefaction_index"] = round(il_e, 2)
                result["evaluation_level"] = level
                result["summary"] = (f"该层位存在液化风险，液化指数 IlE = {round(il_e, 2)}，"
                                    f"液化等级：{level}。实测N值={n_value}，临界N值={round(n_cr, 2)}")
            else:
                result["summary"] = "该层位不存在液化风险"
                result["recommendations"] = ["无需采取抗液化措施"]
        
        # 静力触探法计算 (GB50011-2010规范)
        elif result["method"] == "静力触探法":
            qc_value = self.parameters.get("qc_value", 0)
            clay_content = self.parameters.get("clay_content", 0)
            water_depth = self.parameters.get("water_depth", 0)
            depth = self.parameters.get("depth", 0)
            
            # 计算临界锥头阻力 qccr (简化公式)
            # qc_cr = qc0 * α * (1 + 0.1 * (ds - 2)) * (1 - 0.05 * (ρc - 3))
            
            # 基准锥头阻力 qc0 (MPa)
            qc0 = 8.0
            
            # 深度修正系数 α
            if depth <= 5:
                alpha = 0.8
            elif depth <= 10:
                alpha = 1.0
            elif depth <= 15:
                alpha = 1.2
            else:
                alpha = 1.1
            
            # 黏粒含量修正
            clay_correction = max(0.7, 1 - 0.05 * (clay_content - 3))
            
            # 计算临界锥头阻力
            qc_cr = qc0 * alpha * (1 + 0.1 * (depth - 2)) * clay_correction
            
            # 液化判定
            is_liquefied = qc_value < qc_cr
            
            if is_liquefied:
                # 计算液化指数 (简化)
                il_e = (1 - qc_value / qc_cr) * 100
                
                # 划分液化等级
                if il_e <= 15:
                    level = "轻微液化"
                elif il_e <= 30:
                    level = "中等液化"
                else:
                    level = "严重液化"
                
                result["liquefaction_layers"].append({
                    "depth": depth,
                    "qc_value": qc_value,
                    "qc_cr": round(qc_cr, 2),
                    "is_liquefied": is_liquefied,
                    "il_e": round(il_e, 2)
                })
                result["liquefaction_index"] = round(il_e, 2)
                result["evaluation_level"] = level
                result["summary"] = f"该层位存在液化风险，qc = {qc_value} MPa < qc_cr = {round(qc_cr, 2)} MPa，液化等级：{level}"
                result["recommendations"] = ["建议采用静力触探法复核", "必要时进行标准贯入试验验证"]
            else:
                result["summary"] = "该层位不存在液化风险"
                result["recommendations"] = ["液化风险较低"]
        
        return result
    
    def calculate_collapsibility(self):
        """湿陷性评价计算"""
        result = {
            "delta_s": 0.0,  # 总湿陷量
            "delta_zs": 0.0,  # 自重湿陷量
            "collapsibility_level": "",  # 湿陷等级
            "collapsibility_type": "",  # 湿陷类型
            "layer_thicknesses": [],  # 层厚列表
            "delta_s_values": [],  # 各层δs值
            "delta_zs_values": [],  # 各层δzs值
            "recommendations": [],  # 工程建议
            "summary": ""
        }
        
        # 获取参数
        foundation_depth = self.parameters.get("foundation_depth", 1.5)
        layer_thicknesses = self.parameters.get("layer_thicknesses", [])
        delta_s_values = self.parameters.get("delta_s_values", [])
        delta_zs_values = self.parameters.get("delta_zs_values", [])
        
        # 计算总湿陷量 Δs (GB50025-2018规范)
        total_delta_s = 0.0
        total_delta_zs = 0.0
        
        for i, (thickness, delta_s, delta_zs) in enumerate(zip(layer_thicknesses, delta_s_values, delta_zs_values)):
            # 记录各层参数
            result["layer_thicknesses"].append(thickness)
            result["delta_s_values"].append(delta_s)
            result["delta_zs_values"].append(delta_zs)
            
            # 计算该层湿陷量贡献 (考虑基础埋深修正)
            if delta_s >= 0.015:  # 湿陷性土判定标准
                # 基础埋深修正系数
                beta = 1.0
                if foundation_depth > 0:
                    beta = 1.0 - 0.1 * (foundation_depth - 1.5)
                    beta = max(beta, 0.5)  # 最小修正系数0.5
                
                total_delta_s += delta_s * thickness * beta
                total_delta_zs += delta_zs * thickness * beta
        
        result["delta_s"] = total_delta_s
        result["delta_zs"] = total_delta_zs
        
        # 湿陷等级判定 (GB50025-2018规范)
        if result["delta_s"] <= 70:
            if result["delta_zs"] <= 35:
                result["collapsibility_level"] = "I级（轻微）"
                result["collapsibility_type"] = "非自重湿陷性黄土"
                result["recommendations"].append("地基可不作处理或进行简单处理")
                result["recommendations"].append("可采用天然地基，适当加强基础刚度")
            else:
                result["collapsibility_level"] = "II级（中等）"
                result["collapsibility_type"] = "自重湿陷性黄土"
                result["recommendations"].append("建议采用桩基础或地基处理措施")
                result["recommendations"].append("可考虑强夯、挤密桩等地基处理方法")
        elif result["delta_s"] <= 350:
            if result["delta_zs"] <= 70:
                result["collapsibility_level"] = "II级（中等）"
                result["collapsibility_type"] = "非自重湿陷性黄土"
                result["recommendations"].append("建议采用地基处理措施")
                result["recommendations"].append("可考虑换填、强夯、挤密桩等方法")
            else:
                result["collapsibility_level"] = "III级（严重）"
                result["collapsibility_type"] = "自重湿陷性黄土"
                result["recommendations"].append("必须采用桩基础或深层地基处理")
                result["recommendations"].append("建议采用灌注桩、预制桩等深基础")
                result["recommendations"].append("需进行详细的地基处理设计")
        else:
            result["collapsibility_level"] = "IV级（很严重）"
            result["collapsibility_type"] = "自重湿陷性黄土"
            result["recommendations"].append("必须采用深基础或特殊地基处理")
            result["recommendations"].append("建议采用桩筏基础或复合地基")
            result["recommendations"].append("需进行专项地基处理设计")
            result["recommendations"].append("建议进行现场试验验证处理效果")
        
        # 添加通用建议
        result["recommendations"].append("施工期间应采取防水措施，防止地基浸水")
        result["recommendations"].append("建筑物使用期间应定期检查地基沉降情况")
        
        result["summary"] = (f"总湿陷量 Δs = {round(result['delta_s'], 2)} mm, "
                            f"自重湿陷量 Δzs = {round(result['delta_zs'], 2)} mm, "
                            f"湿陷等级：{result['collapsibility_level']}, "
                            f"湿陷类型：{result['collapsibility_type']}")
        
        return result
    
    def calculate_corrosion(self):
        """腐蚀性评价计算 (GB50021-2017规范)"""
        result = {
            "concrete_corrosion": "",
            "rebar_corrosion": "",
            "steel_corrosion": "",
            "corrosion_layers": [],
            "ion_data": {},
            "recommendations": [],
            "summary": ""
        }
        
        # 获取参数
        ion_data = self.parameters.get("ion_data", {})
        environment_type = self.parameters.get("environment_type", "I类")
        permeability = self.parameters.get("permeability", "中等")
        depth = self.parameters.get("depth", 0)
        
        result["ion_data"] = ion_data
        
        # 混凝土结构腐蚀性评价 (GB50021-2017规范)
        if "SO4" in ion_data:
            so4_content = ion_data["SO4"]
            
            # 根据环境类型和渗透性确定腐蚀等级
            if environment_type == "I类":
                if permeability == "强":
                    if so4_content < 200:
                        result["concrete_corrosion"] = "无腐蚀"
                    elif so4_content < 500:
                        result["concrete_corrosion"] = "弱腐蚀"
                    elif so4_content < 1500:
                        result["concrete_corrosion"] = "中腐蚀"
                    else:
                        result["concrete_corrosion"] = "强腐蚀"
                elif permeability == "中等":
                    if so4_content < 300:
                        result["concrete_corrosion"] = "无腐蚀"
                    elif so4_content < 750:
                        result["concrete_corrosion"] = "弱腐蚀"
                    elif so4_content < 2250:
                        result["concrete_corrosion"] = "中腐蚀"
                    else:
                        result["concrete_corrosion"] = "强腐蚀"
                else:  # 弱渗透性
                    if so4_content < 400:
                        result["concrete_corrosion"] = "无腐蚀"
                    elif so4_content < 1000:
                        result["concrete_corrosion"] = "弱腐蚀"
                    elif so4_content < 3000:
                        result["concrete_corrosion"] = "中腐蚀"
                    else:
                        result["concrete_corrosion"] = "强腐蚀"
        
        # 钢筋腐蚀性评价 (GB50021-2017规范)
        if "Cl" in ion_data:
            cl_content = ion_data["Cl"]
            
            if environment_type == "I类":
                if cl_content < 100:
                    result["rebar_corrosion"] = "无腐蚀"
                elif cl_content < 500:
                    result["rebar_corrosion"] = "弱腐蚀"
                elif cl_content < 5000:
                    result["rebar_corrosion"] = "中腐蚀"
                else:
                    result["rebar_corrosion"] = "强腐蚀"
        
        # 钢结构腐蚀性评价 (GB50021-2017规范)
        # 综合考虑pH值、Cl含量、SO4含量等因素
        ph_value = ion_data.get("pH", 7.0)
        cl_content = ion_data.get("Cl", 0)
        so4_content = ion_data.get("SO4", 0)
        
        corrosion_score = 0
        
        # pH值评分
        if ph_value < 3.0:
            corrosion_score += 3
        elif ph_value < 5.0:
            corrosion_score += 2
        elif ph_value < 6.5:
            corrosion_score += 1
        
        # Cl含量评分
        if cl_content > 5000:
            corrosion_score += 3
        elif cl_content > 1000:
            corrosion_score += 2
        elif cl_content > 500:
            corrosion_score += 1
        
        # SO4含量评分
        if so4_content > 3000:
            corrosion_score += 3
        elif so4_content > 1000:
            corrosion_score += 2
        elif so4_content > 500:
            corrosion_score += 1
        
        # 综合判定
        if corrosion_score >= 6:
            result["steel_corrosion"] = "强腐蚀"
        elif corrosion_score >= 3:
            result["steel_corrosion"] = "中腐蚀"
        elif corrosion_score >= 1:
            result["steel_corrosion"] = "弱腐蚀"
        else:
            result["steel_corrosion"] = "无腐蚀"
        
        # 记录腐蚀层位
        result["corrosion_layers"].append({
            "depth": depth,
            "concrete_corrosion": result["concrete_corrosion"],
            "rebar_corrosion": result["rebar_corrosion"],
            "steel_corrosion": result["steel_corrosion"]
        })
        
        # 生成工程建议
        self._generate_corrosion_recommendations(result)
        
        result["summary"] = (f"混凝土结构：{result['concrete_corrosion']}, "
                            f"钢筋：{result['rebar_corrosion']}, "
                            f"钢结构：{result['steel_corrosion']}")
        
        return result
    
    def _generate_corrosion_recommendations(self, result):
        """生成腐蚀性评价的工程建议"""
        recommendations = []
        
        # 混凝土结构腐蚀建议
        if result["concrete_corrosion"] == "强腐蚀":
            recommendations.append("混凝土结构应采用抗硫酸盐水泥，水灰比≤0.40")
            recommendations.append("混凝土保护层厚度应适当增加，建议≥50mm")
            recommendations.append("可考虑采用防腐涂层或表面处理措施")
        elif result["concrete_corrosion"] == "中腐蚀":
            recommendations.append("混凝土宜采用抗硫酸盐水泥，水灰比≤0.45")
            recommendations.append("混凝土保护层厚度建议≥40mm")
        elif result["concrete_corrosion"] == "弱腐蚀":
            recommendations.append("混凝土可采用普通硅酸盐水泥，水灰比≤0.50")
            recommendations.append("混凝土保护层厚度建议≥35mm")
        
        # 钢筋腐蚀建议
        if result["rebar_corrosion"] == "强腐蚀":
            recommendations.append("钢筋应采用环氧树脂涂层或镀锌处理")
            recommendations.append("可考虑采用不锈钢钢筋或耐腐蚀钢筋")
            recommendations.append("混凝土保护层厚度应≥60mm")
        elif result["rebar_corrosion"] == "中腐蚀":
            recommendations.append("钢筋宜采用环氧树脂涂层处理")
            recommendations.append("混凝土保护层厚度建议≥50mm")
        elif result["rebar_corrosion"] == "弱腐蚀":
            recommendations.append("钢筋可采用普通钢筋，保护层厚度≥40mm")
        
        # 钢结构腐蚀建议
        if result["steel_corrosion"] == "强腐蚀":
            recommendations.append("钢结构应采用重防腐涂层体系")
            recommendations.append("可考虑采用不锈钢或耐候钢")
            recommendations.append("建议采用阴极保护措施")
        elif result["steel_corrosion"] == "中腐蚀":
            recommendations.append("钢结构应采用中等防腐涂层体系")
            recommendations.append("定期检查维护，及时修补涂层损伤")
        elif result["steel_corrosion"] == "弱腐蚀":
            recommendations.append("钢结构可采用普通防腐涂层")
        
        # 通用建议
        recommendations.append("施工期间应采取排水措施，避免地下水积聚")
        recommendations.append("定期监测地下水质变化，及时调整防护措施")
        
        result["recommendations"] = recommendations
    
    def calculate_frost_heave(self):
        """冻胀性评价计算 (GB50324-2014规范)"""
        result = {
            "frost_heave_rate": 0.0,
            "frost_heave_level": "",
            "frost_heave_type": "",
            "frost_depth": 0.0,
            "soil_type": "",
            "water_content": 0.0,
            "recommendations": [],
            "summary": ""
        }
        
        # 获取参数
        frost_heave_rate = self.parameters.get("frost_heave_rate", 0)
        frost_depth = self.parameters.get("frost_depth", 0)
        soil_type = self.parameters.get("soil_type", "粉土")
        water_content = self.parameters.get("water_content", 0)
        
        # 冻胀性判定 (GB50324-2014规范)
        if frost_heave_rate <= 1:
            result["frost_heave_level"] = "不冻胀"
            result["frost_heave_type"] = "I类"
        elif frost_heave_rate <= 3:
            result["frost_heave_level"] = "弱冻胀"
            result["frost_heave_type"] = "II类"
        elif frost_heave_rate <= 6:
            result["frost_heave_level"] = "冻胀"
            result["frost_heave_type"] = "III类"
        elif frost_heave_rate <= 12:
            result["frost_heave_level"] = "强冻胀"
            result["frost_heave_type"] = "IV类"
        else:
            result["frost_heave_level"] = "特强冻胀"
            result["frost_heave_type"] = "V类"
        
        # 记录参数
        result["frost_heave_rate"] = frost_heave_rate
        result["frost_depth"] = frost_depth
        result["soil_type"] = soil_type
        result["water_content"] = water_content
        
        # 生成工程建议
        self._generate_frost_heave_recommendations(result)
        
        result["summary"] = (f"冻胀率 η = {frost_heave_rate}%，冻胀等级：{result['frost_heave_level']}，"
                            f"冻胀类型：{result['frost_heave_type']}")
        
        return result
    
    def _generate_frost_heave_recommendations(self, result):
        """生成冻胀性评价的工程建议"""
        recommendations = []
        
        frost_level = result["frost_heave_level"]
        frost_depth = result["frost_depth"]
        soil_type = result["soil_type"]
        water_content = result["water_content"]
        
        # 基础埋深建议
        if frost_level == "不冻胀":
            recommendations.append("基础埋深可按照常规设计，无需特殊防冻胀措施")
        elif frost_level == "弱冻胀":
            recommendations.append(f"基础埋深应≥{frost_depth * 0.8:.1f}m，建议采用砂石垫层")
        elif frost_level == "冻胀":
            recommendations.append(f"基础埋深应≥{frost_depth * 1.0:.1f}m，建议采用砂石垫层+保温措施")
        elif frost_level == "强冻胀":
            recommendations.append(f"基础埋深应≥{frost_depth * 1.2:.1f}m，建议采用砂石垫层+保温+排水措施")
        else:  # 特强冻胀
            recommendations.append(f"基础埋深应≥{frost_depth * 1.5:.1f}m，建议采用桩基础或特殊防冻胀措施")
        
        # 地基处理建议
        if frost_level in ["冻胀", "强冻胀", "特强冻胀"]:
            recommendations.append("地基土宜采用砂石换填，换填厚度≥0.5m")
            
            if soil_type in ["粉土", "黏土"]:
                recommendations.append("可考虑添加石灰或水泥进行土质改良")
            
            if water_content > 25:
                recommendations.append("应采取有效排水措施，降低地下水位")
        
        # 结构措施建议
        if frost_level in ["强冻胀", "特强冻胀"]:
            recommendations.append("结构宜采用整体性好、刚度大的基础形式")
            recommendations.append("可考虑设置沉降缝，适应不均匀冻胀变形")
        
        # 保温措施建议
        if frost_level in ["冻胀", "强冻胀", "特强冻胀"]:
            recommendations.append("建筑物周边可设置保温层，减少冻深影响")
            recommendations.append("管道等地下设施应采取保温措施")
        
        # 监测建议
        recommendations.append("施工期间应监测地基土温度和含水量变化")
        recommendations.append("运营期间应定期检查基础沉降和变形情况")
        
        result["recommendations"] = recommendations


class FoundationStabilityModule(QWidget):
    """地基稳定性评价模块主界面"""
    
    # 信号定义
    evaluation_completed = pyqtSignal(str, dict)  # 评价完成信号
    
    def __init__(self, business_manager=None, parent=None):
        """
        初始化地基稳定性评价模块
        
        Args:
            business_manager: 业务管理器实例
            parent: 父窗口
        """
        super().__init__(parent)
        self.business_manager = business_manager
        self.parent = parent
        
        # 初始化数据
        self.drill_data = None
        self.strata_data = []
        self.test_data = {}
        
        # 工作线程
        self.worker = None
        
        # 初始化UI
        self.init_ui()
    
    def init_ui(self):
        """初始化用户界面"""
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 创建分割器
        splitter = QSplitter(Qt.Vertical)
        
        # 上部：参数设置区域
        param_widget = QWidget()
        param_layout = QVBoxLayout(param_widget)
        
        # 评价类型选择
        eval_type_layout = QHBoxLayout()
        eval_type_label = QLabel("评价类型：")
        self.eval_type_combo = QComboBox()
        self.eval_type_combo.addItems([
            "地震液化判定", 
            "湿陷性评价", 
            "腐蚀性评价", 
            "冻胀性评价"
        ])
        self.eval_type_combo.currentIndexChanged.connect(self.on_eval_type_changed)
        
        eval_type_layout.addWidget(eval_type_label)
        eval_type_layout.addWidget(self.eval_type_combo)
        eval_type_layout.addStretch()
        
        param_layout.addLayout(eval_type_layout)
        
        # 参数设置区域
        self.param_tabs = QTabWidget()
        
        # 地震液化判定参数
        self.liquefaction_tab = self.create_liquefaction_tab()
        self.param_tabs.addTab(self.liquefaction_tab, "液化判定参数")
        
        # 湿陷性评价参数
        self.collapsibility_tab = self.create_collapsibility_tab()
        self.param_tabs.addTab(self.collapsibility_tab, "湿陷性参数")
        
        # 腐蚀性评价参数
        self.corrosion_tab = self.create_corrosion_tab()
        self.param_tabs.addTab(self.corrosion_tab, "腐蚀性参数")
        
        # 冻胀性评价参数
        self.frost_heave_tab = self.create_frost_heave_tab()
        self.param_tabs.addTab(self.frost_heave_tab, "冻胀性参数")
        
        param_layout.addWidget(self.param_tabs)
        
        # 操作按钮
        button_layout = QHBoxLayout()
        self.run_eval_btn = QPushButton("执行评价")
        self.run_eval_btn.clicked.connect(self.run_evaluation)
        
        self.export_btn = QPushButton("导出结果")
        self.export_btn.clicked.connect(self.export_results)
        
        button_layout.addWidget(self.run_eval_btn)
        button_layout.addWidget(self.export_btn)
        button_layout.addStretch()
        
        param_layout.addLayout(button_layout)
        
        # 下部：结果显示区域
        result_widget = QWidget()
        result_layout = QVBoxLayout(result_widget)
        
        # 结果显示标签页
        self.result_tabs = QTabWidget()
        
        # 评价结果标签页
        self.eval_result_widget = QWidget()
        self.eval_result_layout = QVBoxLayout(self.eval_result_widget)
        self.eval_result_text = QTextEdit()
        self.eval_result_text.setReadOnly(True)
        self.eval_result_layout.addWidget(self.eval_result_text)
        self.result_tabs.addTab(self.eval_result_widget, "评价结果")
        
        # 详细数据标签页
        self.detail_data_widget = QWidget()
        self.detail_data_layout = QVBoxLayout(self.detail_data_widget)
        self.detail_data_table = QTableWidget()
        self.detail_data_layout.addWidget(self.detail_data_table)
        self.result_tabs.addTab(self.detail_data_widget, "详细数据")
        
        result_layout.addWidget(self.result_tabs)
        
        # 添加到分割器
        splitter.addWidget(param_widget)
        splitter.addWidget(result_widget)
        splitter.setSizes([400, 600])
        
        main_layout.addWidget(splitter)
        
        # 初始化参数显示
        self.on_eval_type_changed(0)
    
    def create_liquefaction_tab(self):
        """创建地震液化判定参数标签页"""
        tab = QWidget()
        layout = QGridLayout(tab)
        
        # 判定方法选择
        layout.addWidget(QLabel("判定方法："), 0, 0)
        self.liquefaction_method = QComboBox()
        self.liquefaction_method.addItems(["标准贯入法", "静力触探法"])
        layout.addWidget(self.liquefaction_method, 0, 1)
        
        # 标准贯入法参数
        layout.addWidget(QLabel("N63.5实测值："), 1, 0)
        self.n_value_spin = QDoubleSpinBox()
        self.n_value_spin.setRange(0, 100)
        self.n_value_spin.setDecimals(1)
        layout.addWidget(self.n_value_spin, 1, 1)
        
        layout.addWidget(QLabel("黏粒含量(%)："), 2, 0)
        self.clay_content_spin = QDoubleSpinBox()
        self.clay_content_spin.setRange(0, 50)
        self.clay_content_spin.setDecimals(1)
        layout.addWidget(self.clay_content_spin, 2, 1)
        
        # 静力触探法参数
        layout.addWidget(QLabel("qc实测值(MPa)："), 3, 0)
        self.qc_value_spin = QDoubleSpinBox()
        self.qc_value_spin.setRange(0, 50)
        self.qc_value_spin.setDecimals(1)
        layout.addWidget(self.qc_value_spin, 3, 1)
        
        # 通用参数
        layout.addWidget(QLabel("地下水位(m)："), 4, 0)
        self.water_depth_spin = QDoubleSpinBox()
        self.water_depth_spin.setRange(0, 50)
        self.water_depth_spin.setDecimals(1)
        layout.addWidget(self.water_depth_spin, 4, 1)
        
        layout.addWidget(QLabel("地震烈度："), 5, 0)
        self.earthquake_level_combo = QComboBox()
        self.earthquake_level_combo.addItems(["6度", "7度", "8度", "9度"])
        layout.addWidget(self.earthquake_level_combo, 5, 1)
        
        layout.addWidget(QLabel("层位深度(m)："), 6, 0)
        self.depth_spin = QDoubleSpinBox()
        self.depth_spin.setRange(0, 100)
        self.depth_spin.setDecimals(1)
        layout.addWidget(self.depth_spin, 6, 1)
        
        return tab
    
    def create_collapsibility_tab(self):
        """创建湿陷性评价参数标签页"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 参数输入区域
        param_group = QGroupBox("湿陷性参数")
        param_layout = QGridLayout(param_group)
        
        param_layout.addWidget(QLabel("基础埋深(m)："), 0, 0)
        self.foundation_depth_spin = QDoubleSpinBox()
        self.foundation_depth_spin.setRange(0, 10)
        self.foundation_depth_spin.setValue(1.5)
        self.foundation_depth_spin.setDecimals(1)
        param_layout.addWidget(self.foundation_depth_spin, 0, 1)
        
        # 多层位参数表格
        table_group = QGroupBox("地层湿陷参数")
        table_layout = QVBoxLayout(table_group)
        
        self.collapsibility_table = QTableWidget()
        self.collapsibility_table.setColumnCount(3)
        self.collapsibility_table.setHorizontalHeaderLabels(["层厚(m)", "δs", "δzs"])
        table_layout.addWidget(self.collapsibility_table)
        
        # 添加/删除按钮
        table_btn_layout = QHBoxLayout()
        add_row_btn = QPushButton("添加层位")
        add_row_btn.clicked.connect(self.add_collapsibility_row)
        del_row_btn = QPushButton("删除层位")
        del_row_btn.clicked.connect(self.del_collapsibility_row)
        
        table_btn_layout.addWidget(add_row_btn)
        table_btn_layout.addWidget(del_row_btn)
        table_btn_layout.addStretch()
        table_layout.addLayout(table_btn_layout)
        
        layout.addWidget(param_group)
        layout.addWidget(table_group)
        
        return tab
    
    def create_corrosion_tab(self):
        """创建腐蚀性评价参数标签页"""
        tab = QWidget()
        layout = QGridLayout(tab)
        
        # 环境类型
        layout.addWidget(QLabel("环境类型："), 0, 0)
        self.environment_combo = QComboBox()
        self.environment_combo.addItems(["I类", "II类", "III类"])
        layout.addWidget(self.environment_combo, 0, 1)
        
        # 渗透性
        layout.addWidget(QLabel("渗透性："), 1, 0)
        self.permeability_combo = QComboBox()
        self.permeability_combo.addItems(["强", "中等", "弱"])
        layout.addWidget(self.permeability_combo, 1, 1)
        
        # 离子含量
        layout.addWidget(QLabel("SO4含量(mg/L)："), 2, 0)
        self.so4_spin = QDoubleSpinBox()
        self.so4_spin.setRange(0, 10000)
        layout.addWidget(self.so4_spin, 2, 1)
        
        layout.addWidget(QLabel("Cl含量(mg/L)："), 3, 0)
        self.cl_spin = QDoubleSpinBox()
        self.cl_spin.setRange(0, 10000)
        layout.addWidget(self.cl_spin, 3, 1)
        
        layout.addWidget(QLabel("层位深度(m)："), 4, 0)
        self.corrosion_depth_spin = QDoubleSpinBox()
        self.corrosion_depth_spin.setRange(0, 100)
        layout.addWidget(self.corrosion_depth_spin, 4, 1)
        
        return tab
    
    def create_frost_heave_tab(self):
        """创建冻胀性评价参数标签页"""
        tab = QWidget()
        layout = QGridLayout(tab)
        
        layout.addWidget(QLabel("冻胀率 η(%)："), 0, 0)
        self.frost_heave_spin = QDoubleSpinBox()
        self.frost_heave_spin.setRange(0, 50)
        self.frost_heave_spin.setDecimals(1)
        layout.addWidget(self.frost_heave_spin, 0, 1)
        
        return tab
    
    def on_eval_type_changed(self, index):
        """评价类型变更事件"""
        eval_type = self.eval_type_combo.currentText()
        
        # 设置对应的参数标签页
        if eval_type == "地震液化判定":
            self.param_tabs.setCurrentIndex(0)
        elif eval_type == "湿陷性评价":
            self.param_tabs.setCurrentIndex(1)
        elif eval_type == "腐蚀性评价":
            self.param_tabs.setCurrentIndex(2)
        elif eval_type == "冻胀性评价":
            self.param_tabs.setCurrentIndex(3)
        
        # 清空结果
        self.eval_result_text.clear()
    
    def add_collapsibility_row(self):
        """添加湿陷性参数行"""
        row_count = self.collapsibility_table.rowCount()
        self.collapsibility_table.insertRow(row_count)
        
        # 添加层厚输入
        thickness_spin = QDoubleSpinBox()
        thickness_spin.setRange(0, 50)
        thickness_spin.setDecimals(1)
        self.collapsibility_table.setCellWidget(row_count, 0, thickness_spin)
        
        # 添加δs输入
        delta_s_spin = QDoubleSpinBox()
        delta_s_spin.setRange(0, 1)
        delta_s_spin.setDecimals(3)
        self.collapsibility_table.setCellWidget(row_count, 1, delta_s_spin)
        
        # 添加δzs输入
        delta_zs_spin = QDoubleSpinBox()
        delta_zs_spin.setRange(0, 1)
        delta_zs_spin.setDecimals(3)
        self.collapsibility_table.setCellWidget(row_count, 2, delta_zs_spin)
    
    def del_collapsibility_row(self):
        """删除湿陷性参数行"""
        current_row = self.collapsibility_table.currentRow()
        if current_row >= 0:
            self.collapsibility_table.removeRow(current_row)
    
    def run_evaluation(self):
        """执行地基稳定性评价"""
        try:
            eval_type = self.eval_type_combo.currentText()
            parameters = self.collect_parameters(eval_type)
            
            # 创建并启动工作线程
            self.worker = FoundationStabilityWorker(eval_type, parameters)
            self.worker.calculation_completed.connect(self.on_evaluation_completed)
            self.worker.progress_updated.connect(self.on_progress_updated)
            self.worker.start()
            
            # 禁用按钮
            self.run_eval_btn.setEnabled(False)
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"执行评价时出错: {str(e)}")
    
    def collect_parameters(self, eval_type):
        """收集评价参数"""
        parameters = {}
        
        if eval_type == "地震液化判定":
            parameters["method"] = self.liquefaction_method.currentText()
            parameters["n_value"] = self.n_value_spin.value()
            parameters["qc_value"] = self.qc_value_spin.value()
            parameters["clay_content"] = self.clay_content_spin.value()
            parameters["water_depth"] = self.water_depth_spin.value()
            parameters["earthquake_level"] = int(self.earthquake_level_combo.currentText()[0])
            parameters["depth"] = self.depth_spin.value()
        
        elif eval_type == "湿陷性评价":
            parameters["foundation_depth"] = self.foundation_depth_spin.value()
            
            # 收集表格数据
            delta_s_values = []
            delta_zs_values = []
            layer_thicknesses = []
            
            for row in range(self.collapsibility_table.rowCount()):
                thickness_widget = self.collapsibility_table.cellWidget(row, 0)
                delta_s_widget = self.collapsibility_table.cellWidget(row, 1)
                delta_zs_widget = self.collapsibility_table.cellWidget(row, 2)
                
                if thickness_widget and delta_s_widget and delta_zs_widget:
                    layer_thicknesses.append(thickness_widget.value())
                    delta_s_values.append(delta_s_widget.value())
                    delta_zs_values.append(delta_zs_widget.value())
            
            parameters["layer_thicknesses"] = layer_thicknesses
            parameters["delta_s_values"] = delta_s_values
            parameters["delta_zs_values"] = delta_zs_values
        
        elif eval_type == "腐蚀性评价":
            parameters["environment_type"] = self.environment_combo.currentText()
            parameters["permeability"] = self.permeability_combo.currentText()
            parameters["ion_data"] = {
                "SO4": self.so4_spin.value(),
                "Cl": self.cl_spin.value()
            }
            parameters["depth"] = self.corrosion_depth_spin.value()
        
        elif eval_type == "冻胀性评价":
            parameters["frost_heave_rate"] = self.frost_heave_spin.value()
        
        return parameters
    
    def on_evaluation_completed(self, eval_type, result):
        """评价完成事件处理"""
        # 启用按钮
        self.run_eval_btn.setEnabled(True)
        
        # 显示结果
        self.display_results(eval_type, result)
        
        # 发送完成信号
        self.evaluation_completed.emit(eval_type, result)
    
    def on_progress_updated(self, progress):
        """进度更新事件处理"""
        # 可以在这里更新进度条
        pass
    
    def display_results(self, eval_type, result):
        """显示评价结果"""
        result_text = f"=== {eval_type} 结果 ===\n\n"
        
        if "error" in result:
            result_text += f"错误: {result['error']}\n"
        else:
            if eval_type == "地震液化判定":
            result_text += f"判定方法: {result['method']}\n"
            result_text += f"判定结果: {result['summary']}\n"
            result_text += f"液化等级: {result['evaluation_level']}\n"
            result_text += f"液化指数 IlE: {result['liquefaction_index']}\n"
            
            if result["liquefaction_layers"]:
                result_text += "\n液化层位详情:\n"
                for layer in result["liquefaction_layers"]:
                    result_text += f"  深度: {layer['depth']}m, "
                    if result["method"] == "标准贯入法":
                        result_text += f"N值: {layer['n_value']}, "
                        result_text += f"Ncr: {layer['n_cr']}, "
                        result_text += f"IlE: {layer['il_e']}\n"
                    else:
                        result_text += f"qc值: {layer['qc_value']} MPa, "
                        result_text += f"qc_cr: {layer['qc_cr']} MPa, "
                        result_text += f"IlE: {layer['il_e']}\n"
            
            # 显示工程建议
            if result.get("recommendations"):
                result_text += "\n工程建议:\n"
                for i, rec in enumerate(result["recommendations"], 1):
                    result_text += f"  {i}. {rec}\n"
            
            elif eval_type == "湿陷性评价":
                result_text += f"总湿陷量 Δs: {round(result['delta_s'], 2)} mm\n"
                result_text += f"自重湿陷量 Δzs: {round(result['delta_zs'], 2)} mm\n"
                result_text += f"湿陷等级: {result['collapsibility_level']}\n"
                result_text += f"湿陷类型: {result['collapsibility_type']}\n"
                result_text += f"评价结果: {result['summary']}\n"
                
                # 显示工程建议
                if result.get("recommendations"):
                    result_text += "\n工程建议:\n"
                    for i, rec in enumerate(result["recommendations"], 1):
                        result_text += f"  {i}. {rec}\n"
            
            elif eval_type == "腐蚀性评价":
                result_text += f"混凝土结构腐蚀性: {result['concrete_corrosion']}\n"
                result_text += f"钢筋腐蚀性: {result['rebar_corrosion']}\n"
                result_text += f"钢结构腐蚀性: {result['steel_corrosion']}\n"
                result_text += f"评价结果: {result['summary']}\n"
                
                # 显示离子含量信息
                if result.get("ion_data"):
                    ion_data = result["ion_data"]
                    result_text += "\n离子含量信息:\n"
                    if "SO4" in ion_data:
                        result_text += f"  SO4含量: {ion_data['SO4']} mg/L\n"
                    if "Cl" in ion_data:
                        result_text += f"  Cl含量: {ion_data['Cl']} mg/L\n"
                    if "pH" in ion_data:
                        result_text += f"  pH值: {ion_data['pH']}\n"
                
                if result["corrosion_layers"]:
                    result_text += "\n腐蚀层位详情:\n"
                    for layer in result["corrosion_layers"]:
                        result_text += f"  深度: {layer['depth']}m, "
                        result_text += f"混凝土: {layer['concrete_corrosion']}, "
                        result_text += f"钢筋: {layer['rebar_corrosion']}, "
                        result_text += f"钢结构: {layer['steel_corrosion']}\n"
                
                # 显示工程建议
                if result.get("recommendations"):
                    result_text += "\n工程建议:\n"
                    for i, rec in enumerate(result["recommendations"], 1):
                        result_text += f"  {i}. {rec}\n"
            
            elif eval_type == "冻胀性评价":
                result_text += f"冻胀率 η: {result['frost_heave_rate']}%\n"
                result_text += f"冻胀等级: {result['frost_heave_level']}\n"
                result_text += f"冻胀类型: {result['frost_heave_type']}\n"
                result_text += f"标准冻深: {result['frost_depth']}m\n"
                result_text += f"土质类型: {result['soil_type']}\n"
                result_text += f"含水量: {result['water_content']}%\n"
                result_text += f"评价结果: {result['summary']}\n"
                
                # 显示工程建议
                if result.get("recommendations"):
                    result_text += "\n工程建议:\n"
                    for i, rec in enumerate(result["recommendations"], 1):
                        result_text += f"  {i}. {rec}\n"
        
        self.eval_result_text.setText(result_text)
        
        # 更新详细数据表格
        self.update_detail_table(eval_type, result)
    
    def update_detail_table(self, eval_type, result):
        """更新详细数据表格"""
        if "error" in result:
            return
        
        if eval_type == "地震液化判定":
            self.detail_data_table.setColumnCount(5)
            self.detail_data_table.setHorizontalHeaderLabels([
                "深度(m)", "判定方法", "实测值", "临界值", "液化指数"
            ])
            
            self.detail_data_table.setRowCount(len(result["liquefaction_layers"]))
            
            for row, layer in enumerate(result["liquefaction_layers"]):
                self.detail_data_table.setItem(row, 0, QTableWidgetItem(str(layer["depth"])))
                self.detail_data_table.setItem(row, 1, QTableWidgetItem(result["method"]))
                
                if result["method"] == "标准贯入法":
                    self.detail_data_table.setItem(row, 2, QTableWidgetItem(str(layer["n_value"])))
                    self.detail_data_table.setItem(row, 3, QTableWidgetItem(str(layer["n_cr"])))
                    self.detail_data_table.setItem(row, 4, QTableWidgetItem(str(layer["il_e"])))
                else:
                    self.detail_data_table.setItem(row, 2, QTableWidgetItem(str(layer["qc_value"])))
                    self.detail_data_table.setItem(row, 3, QTableWidgetItem(str(layer["qc_cr"])))
                    self.detail_data_table.setItem(row, 4, QTableWidgetItem("-"))
        
        elif eval_type == "湿陷性评价":
            self.detail_data_table.setColumnCount(4)
            self.detail_data_table.setHorizontalHeaderLabels([
                "层厚(m)", "δs", "δzs", "湿陷性"
            ])
            
            layer_thicknesses = result.get("layer_thicknesses", [])
            delta_s_values = result.get("delta_s_values", [])
            delta_zs_values = result.get("delta_zs_values", [])
            
            row_count = len(layer_thicknesses)
            self.detail_data_table.setRowCount(row_count)
            
            for row in range(row_count):
                thickness = layer_thicknesses[row] if row < len(layer_thicknesses) else 0
                delta_s = delta_s_values[row] if row < len(delta_s_values) else 0
                delta_zs = delta_zs_values[row] if row < len(delta_zs_values) else 0
                
                collapsibility = "湿陷性土" if delta_s >= 0.015 else "非湿陷性土"
                
                self.detail_data_table.setItem(row, 0, QTableWidgetItem(str(thickness)))
                self.detail_data_table.setItem(row, 1, QTableWidgetItem(str(delta_s)))
                self.detail_data_table.setItem(row, 2, QTableWidgetItem(str(delta_zs)))
                self.detail_data_table.setItem(row, 3, QTableWidgetItem(collapsibility))
        
        elif eval_type == "腐蚀性评价":
            self.detail_data_table.setColumnCount(5)
            self.detail_data_table.setHorizontalHeaderLabels([
                "深度(m)", "SO4含量", "Cl含量", "混凝土腐蚀", "钢筋腐蚀"
            ])
            
            self.detail_data_table.setRowCount(len(result["corrosion_layers"]))
            
            for row, layer in enumerate(result["corrosion_layers"]):
                self.detail_data_table.setItem(row, 0, QTableWidgetItem(str(layer["depth"])))
                self.detail_data_table.setItem(row, 1, QTableWidgetItem(str(result.get("ion_data", {}).get("SO4", 0))))
                self.detail_data_table.setItem(row, 2, QTableWidgetItem(str(result.get("ion_data", {}).get("Cl", 0))))
                self.detail_data_table.setItem(row, 3, QTableWidgetItem(layer["concrete_corrosion"]))
                self.detail_data_table.setItem(row, 4, QTableWidgetItem(layer["rebar_corrosion"]))
        
        elif eval_type == "冻胀性评价":
            self.detail_data_table.setColumnCount(6)
            self.detail_data_table.setHorizontalHeaderLabels([
                "冻胀率 η(%)", "冻胀等级", "冻胀类型", "标准冻深(m)", "土质类型", "含水量(%)"
            ])
            
            self.detail_data_table.setRowCount(1)
            self.detail_data_table.setItem(0, 0, QTableWidgetItem(str(result["frost_heave_rate"])))
            self.detail_data_table.setItem(0, 1, QTableWidgetItem(result["frost_heave_level"]))
            self.detail_data_table.setItem(0, 2, QTableWidgetItem(result["frost_heave_type"]))
            self.detail_data_table.setItem(0, 3, QTableWidgetItem(str(result["frost_depth"])))
            self.detail_data_table.setItem(0, 4, QTableWidgetItem(result["soil_type"]))
            self.detail_data_table.setItem(0, 5, QTableWidgetItem(str(result["water_content"])))
    
    def export_results(self):
        """导出评价结果"""
        try:
            eval_type = self.eval_type_combo.currentText()
            
            # 获取文件保存路径
            file_path, _ = QFileDialog.getSaveFileName(
                self, "导出评价结果", f"{eval_type}_结果.xlsx", "Excel文件 (*.xlsx)"
            )
            
            if file_path:
                # 创建Excel文件
                writer = pd.ExcelWriter(file_path, engine='openpyxl')
                
                # 获取当前结果
                result_text = self.eval_result_text.toPlainText()
                
                # 创建结果数据框
                result_data = {
                    "评价类型": [eval_type],
                    "评价时间": [pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")],
                    "评价结果": [result_text]
                }
                
                df = pd.DataFrame(result_data)
                df.to_excel(writer, sheet_name="评价结果", index=False)
                
                # 保存详细数据
                detail_data = []
                for row in range(self.detail_data_table.rowCount()):
                    row_data = {}
                    for col in range(self.detail_data_table.columnCount()):
                        header = self.detail_data_table.horizontalHeaderItem(col).text()
                        item = self.detail_data_table.item(row, col)
                        row_data[header] = item.text() if item else ""
                    detail_data.append(row_data)
                
                if detail_data:
                    detail_df = pd.DataFrame(detail_data)
                    detail_df.to_excel(writer, sheet_name="详细数据", index=False)
                
                writer.close()
                
                QMessageBox.information(self, "成功", f"评价结果已导出到: {file_path}")
                
        except Exception as e:
            QMessageBox.critical(self, "错误", f"导出结果时出错: {str(e)}")
    
    def load_drill_data(self, drill_data):
        """加载钻孔数据"""
        self.drill_data = drill_data
        
    def load_strata_data(self, strata_data):
        """加载地层数据"""
        self.strata_data = strata_data
        
    def load_test_data(self, test_data):
        """加载试验数据"""
        self.test_data = test_data
        
    def set_current_tab(self, tab_name):
        """设置当前显示的选项卡"""
        tab_names = ["地震液化判定", "湿陷性评价", "腐蚀性评价", "冻胀性评价"]
        
        if tab_name in tab_names:
            index = tab_names.index(tab_name)
            self.eval_type_combo.setCurrentIndex(index)
            self.on_eval_type_changed(index)


if __name__ == "__main__":
    # 测试代码
    import sys
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    
    # 创建测试窗口
    window = FoundationStabilityModule()
    window.show()
    
    sys.exit(app.exec_())