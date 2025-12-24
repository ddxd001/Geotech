#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
水质简分析模块
依据相关规范实现水质物理性质、化学性质指标分析
"""

import logging
import numpy as np
import pandas as pd
import os
import json
import re
import sqlite3
from datetime import datetime
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QGroupBox,
                            QLabel, QPushButton, QComboBox, QTextEdit, QTableWidget,
                            QTableWidgetItem, QGridLayout, QFileDialog, QMessageBox,
                            QDoubleSpinBox, QSpinBox, QCheckBox, QLineEdit, QSplitter)
from PyQt5.QtCore import Qt, pyqtSignal, QThread, QTimer
from PyQt5.QtGui import QColor, QFont

# 设置日志
logger = logging.getLogger(__name__)


class WaterQualityWorker(QThread):
    """水质分析后台工作线程"""
    
    # 信号定义
    analysis_completed = pyqtSignal(str, dict)  # 分析完成信号
    progress_updated = pyqtSignal(int)  # 进度更新信号
    
    def __init__(self, analysis_type, parameters, data=None):
        """
        初始化工作线程
        
        Args:
            analysis_type: 分析类型
            parameters: 分析参数
            data: 输入数据
        """
        super().__init__()
        self.analysis_type = analysis_type
        self.parameters = parameters
        self.data = data
        self.result = {}
    
    def run(self):
        """执行水质分析"""
        try:
            self.progress_updated.emit(10)
            
            if self.analysis_type == "水质简分析":
                self.result = self.analyze_water_quality()
            
            self.progress_updated.emit(100)
            self.analysis_completed.emit(self.analysis_type, self.result)
            
        except Exception as e:
            logger.error(f"水质分析失败: {str(e)}")
            self.result = {"error": str(e)}
            self.analysis_completed.emit(self.analysis_type, self.result)
    
    def analyze_water_quality(self):
        """水质简分析计算"""
        result = {
            "physical_properties": {},
            "chemical_properties": {},
            "comprehensive_indicators": {},
            "water_quality_assessment": "",
            "corrosivity": {},
            "summary": ""
        }
        
        # 一、物理性质指标分析
        result["physical_properties"] = self.analyze_physical_properties()
        
        # 二、化学性质指标分析
        result["chemical_properties"] = self.analyze_chemical_properties()
        
        # 三、综合指标分析
        result["comprehensive_indicators"] = self.analyze_comprehensive_indicators()
        
        # 水质综合评价
        result["water_quality_assessment"] = self.assess_water_quality(result)
        
        # 地下水腐蚀性判定
        result["corrosivity"] = self.assess_water_corrosivity(result)
        
        # 生成总结
        result["summary"] = self.generate_summary(result)
        
        return result
    
    def analyze_physical_properties(self):
        """分析物理性质指标"""
        physical = {}
        
        # 水温分析
        water_temp = self.parameters.get("water_temperature", 0)
        if water_temp < 5:
            physical["temperature_assessment"] = "低温水"
        elif water_temp < 20:
            physical["temperature_assessment"] = "常温"
        else:
            physical["temperature_assessment"] = "高温水"
        
        # 透明度分析
        transparency = self.parameters.get("transparency", 0)
        if transparency > 30:
            physical["transparency_assessment"] = "清澈"
        elif transparency > 10:
            physical["transparency_assessment"] = "微浊"
        else:
            physical["transparency_assessment"] = "浑浊"
        
        # 浑浊度分析
        turbidity = self.parameters.get("turbidity", 0)
        if turbidity < 5:
            physical["turbidity_assessment"] = "低浊度"
        elif turbidity < 20:
            physical["turbidity_assessment"] = "中浊度"
        else:
            physical["turbidity_assessment"] = "高浊度"
        
        return physical
    
    def analyze_chemical_properties(self):
        """分析化学性质指标"""
        chemical = {}
        
        # 1. 核心酸碱度与氧化还原
        ph_value = self.parameters.get("ph_value", 7.0)
        if ph_value < 6.5:
            chemical["ph_assessment"] = "酸性"
        elif ph_value < 8.5:
            chemical["ph_assessment"] = "中性"
        else:
            chemical["ph_assessment"] = "碱性"
        
        orp_value = self.parameters.get("orp_value", 0)
        if orp_value > 0:
            chemical["orp_assessment"] = "氧化环境"
        else:
            chemical["orp_assessment"] = "还原环境"
        
        # 2. 主要阳离子分析
        ca_content = self.parameters.get("ca_content", 0)
        mg_content = self.parameters.get("mg_content", 0)
        na_content = self.parameters.get("na_content", 0)
        k_content = self.parameters.get("k_content", 0)
        
        # 阳离子总量
        total_cations = ca_content + mg_content + na_content + k_content
        chemical["total_cations"] = total_cations
        
        # 3. 主要阴离子分析
        cl_content = self.parameters.get("cl_content", 0)
        so4_content = self.parameters.get("so4_content", 0)
        hco3_content = self.parameters.get("hco3_content", 0)
        co3_content = self.parameters.get("co3_content", 0)
        
        # 阴离子总量
        total_anions = cl_content + so4_content + hco3_content + co3_content
        chemical["total_anions"] = total_anions
        
        # 离子平衡检查
        ion_balance = abs(total_cations - total_anions) / max(total_cations, total_anions) * 100
        if ion_balance < 5:
            chemical["ion_balance_assessment"] = "良好"
        elif ion_balance < 10:
            chemical["ion_balance_assessment"] = "可接受"
        else:
            chemical["ion_balance_assessment"] = "需要重新分析"
        
        return chemical
    
    def analyze_comprehensive_indicators(self):
        """分析综合指标"""
        indicators = {}
        
        # 总硬度计算 (以CaCO3计)
        ca_content = self.parameters.get("ca_content", 0)
        mg_content = self.parameters.get("mg_content", 0)
        
        # 硬度计算公式: 总硬度 = 2.497 * Ca + 4.118 * Mg
        total_hardness = 2.497 * ca_content + 4.118 * mg_content
        indicators["total_hardness"] = total_hardness
        
        # 硬度分级
        if total_hardness < 75:
            indicators["hardness_level"] = "软水"
        elif total_hardness < 150:
            indicators["hardness_level"] = "中等硬度水"
        elif total_hardness < 300:
            indicators["hardness_level"] = "硬水"
        else:
            indicators["hardness_level"] = "极硬水"
        
        # 溶解性总固体 (TDS)
        tds = self.parameters.get("tds", 0)
        if tds < 500:
            indicators["tds_level"] = "低矿化度"
        elif tds < 1000:
            indicators["tds_level"] = "中矿化度"
        else:
            indicators["tds_level"] = "高矿化度"
        
        # 氨氮分析
        nh4_n = self.parameters.get("nh4_n", 0)
        if nh4_n < 0.5:
            indicators["nh4_assessment"] = "清洁"
        elif nh4_n < 1.0:
            indicators["nh4_assessment"] = "轻度污染"
        else:
            indicators["nh4_assessment"] = "污染"
        
        # 硝酸盐氮分析
        no3_n = self.parameters.get("no3_n", 0)
        if no3_n < 10:
            indicators["no3_assessment"] = "正常"
        elif no3_n < 30:
            indicators["no3_assessment"] = "轻度污染"
        else:
            indicators["no3_assessment"] = "污染"
        
        return indicators
    
    def assess_water_quality(self, result):
        """综合评价水质"""
        assessments = []
        
        # 基于pH值评价
        ph_value = self.parameters.get("ph_value", 7.0)
        if 6.5 <= ph_value <= 8.5:
            assessments.append("pH值适宜")
        else:
            assessments.append("pH值异常")
        
        # 基于硬度评价
        hardness = result["comprehensive_indicators"].get("hardness_level", "")
        if hardness in ["软水", "中等硬度水"]:
            assessments.append("硬度适宜")
        else:
            assessments.append("硬度过高")
        
        # 基于TDS评价
        tds_level = result["comprehensive_indicators"].get("tds_level", "")
        if tds_level == "低矿化度":
            assessments.append("矿化度低")
        elif tds_level == "中矿化度":
            assessments.append("矿化度适中")
        else:
            assessments.append("矿化度高")
        
        # 基于污染指标评价
        nh4_assessment = result["comprehensive_indicators"].get("nh4_assessment", "")
        no3_assessment = result["comprehensive_indicators"].get("no3_assessment", "")
        
        if nh4_assessment == "清洁" and no3_assessment == "正常":
            assessments.append("水质清洁")
        elif "污染" in [nh4_assessment, no3_assessment]:
            assessments.append("存在污染风险")
        
        return ", ".join(assessments)
    
    def assess_water_corrosivity(self, result):
        """
        根据《岩土工程勘察规范》判定地下水的腐蚀性
        
        Args:
            result: 水质分析结果
            
        Returns:
            dict: 腐蚀性判定结果
        """
        corrosivity = {
            "environment_category": self.parameters.get("environment_category", "Ⅱ类"),
            "corrosivity_assessment": {
                "ph": "",
                "cl": "",
                "so4": "",
                "hco3": "",
                "total": ""
            },
            "indicator_statistics": {
                "max": {},
                "min": {},
                "avg": {}
            }
        }
        
        # 获取场地环境类别
        env_category = corrosivity["environment_category"]
        
        # 1. 统计各项指标的最大值、最小值、平均值
        # 这里简化处理，实际应从所有水质分析数据中统计
        # 暂时使用当前分析数据作为示例
        indicators = [
            "water_temperature", "transparency", "turbidity", "ph_value", "orp_value",
            "ca_content", "mg_content", "na_content", "k_content", "cl_content",
            "so4_content", "hco3_content", "co3_content", "tds", "nh4_n", "no3_n"
        ]
        
        # 简化统计，实际应从数据库获取所有数据
        for indicator in indicators:
            value = self.parameters.get(indicator, 0)
            corrosivity["indicator_statistics"]["max"][indicator] = value
            corrosivity["indicator_statistics"]["min"][indicator] = value
            corrosivity["indicator_statistics"]["avg"][indicator] = value
        
        # 2. 根据《岩土工程勘察规范》判定腐蚀性
        ph = self.parameters.get("ph_value", 7.0)
        cl = self.parameters.get("cl_content", 0)
        so4 = self.parameters.get("so4_content", 0)
        hco3 = self.parameters.get("hco3_content", 0)
        
        # pH值腐蚀性判定
        if env_category == "Ⅰ类":
            if ph < 4.0:
                corrosivity["corrosivity_assessment"]["ph"] = "强腐蚀"
            elif ph < 5.0:
                corrosivity["corrosivity_assessment"]["ph"] = "中等腐蚀"
            elif ph < 6.0:
                corrosivity["corrosivity_assessment"]["ph"] = "弱腐蚀"
            elif ph < 6.5:
                corrosivity["corrosivity_assessment"]["ph"] = "微腐蚀"
            else:
                corrosivity["corrosivity_assessment"]["ph"] = "微腐蚀"
        elif env_category == "Ⅱ类":
            if ph < 4.0:
                corrosivity["corrosivity_assessment"]["ph"] = "强腐蚀"
            elif ph < 4.5:
                corrosivity["corrosivity_assessment"]["ph"] = "中等腐蚀"
            elif ph < 5.5:
                corrosivity["corrosivity_assessment"]["ph"] = "弱腐蚀"
            elif ph < 6.5:
                corrosivity["corrosivity_assessment"]["ph"] = "微腐蚀"
            else:
                corrosivity["corrosivity_assessment"]["ph"] = "微腐蚀"
        else:  # Ⅲ类
            if ph < 4.0:
                corrosivity["corrosivity_assessment"]["ph"] = "强腐蚀"
            elif ph < 4.5:
                corrosivity["corrosivity_assessment"]["ph"] = "中等腐蚀"
            elif ph < 5.0:
                corrosivity["corrosivity_assessment"]["ph"] = "弱腐蚀"
            elif ph < 6.5:
                corrosivity["corrosivity_assessment"]["ph"] = "微腐蚀"
            else:
                corrosivity["corrosivity_assessment"]["ph"] = "微腐蚀"
        
        # 氯离子腐蚀性判定
        if env_category == "Ⅰ类":
            if cl > 5000:
                corrosivity["corrosivity_assessment"]["cl"] = "强腐蚀"
            elif cl > 3000:
                corrosivity["corrosivity_assessment"]["cl"] = "中等腐蚀"
            elif cl > 1500:
                corrosivity["corrosivity_assessment"]["cl"] = "弱腐蚀"
            elif cl > 500:
                corrosivity["corrosivity_assessment"]["cl"] = "微腐蚀"
            else:
                corrosivity["corrosivity_assessment"]["cl"] = "微腐蚀"
        elif env_category == "Ⅱ类":
            if cl > 3000:
                corrosivity["corrosivity_assessment"]["cl"] = "强腐蚀"
            elif cl > 2000:
                corrosivity["corrosivity_assessment"]["cl"] = "中等腐蚀"
            elif cl > 1000:
                corrosivity["corrosivity_assessment"]["cl"] = "弱腐蚀"
            elif cl > 300:
                corrosivity["corrosivity_assessment"]["cl"] = "微腐蚀"
            else:
                corrosivity["corrosivity_assessment"]["cl"] = "微腐蚀"
        else:  # Ⅲ类
            if cl > 2000:
                corrosivity["corrosivity_assessment"]["cl"] = "强腐蚀"
            elif cl > 1000:
                corrosivity["corrosivity_assessment"]["cl"] = "中等腐蚀"
            elif cl > 500:
                corrosivity["corrosivity_assessment"]["cl"] = "弱腐蚀"
            elif cl > 200:
                corrosivity["corrosivity_assessment"]["cl"] = "微腐蚀"
            else:
                corrosivity["corrosivity_assessment"]["cl"] = "微腐蚀"
        
        # 硫酸根离子腐蚀性判定
        if env_category == "Ⅰ类":
            if so4 > 10000:
                corrosivity["corrosivity_assessment"]["so4"] = "强腐蚀"
            elif so4 > 5000:
                corrosivity["corrosivity_assessment"]["so4"] = "中等腐蚀"
            elif so4 > 2500:
                corrosivity["corrosivity_assessment"]["so4"] = "弱腐蚀"
            elif so4 > 1000:
                corrosivity["corrosivity_assessment"]["so4"] = "微腐蚀"
            else:
                corrosivity["corrosivity_assessment"]["so4"] = "微腐蚀"
        elif env_category == "Ⅱ类":
            if so4 > 5000:
                corrosivity["corrosivity_assessment"]["so4"] = "强腐蚀"
            elif so4 > 3000:
                corrosivity["corrosivity_assessment"]["so4"] = "中等腐蚀"
            elif so4 > 1500:
                corrosivity["corrosivity_assessment"]["so4"] = "弱腐蚀"
            elif so4 > 500:
                corrosivity["corrosivity_assessment"]["so4"] = "微腐蚀"
            else:
                corrosivity["corrosivity_assessment"]["so4"] = "微腐蚀"
        else:  # Ⅲ类
            if so4 > 3000:
                corrosivity["corrosivity_assessment"]["so4"] = "强腐蚀"
            elif so4 > 2000:
                corrosivity["corrosivity_assessment"]["so4"] = "中等腐蚀"
            elif so4 > 1000:
                corrosivity["corrosivity_assessment"]["so4"] = "弱腐蚀"
            elif so4 > 300:
                corrosivity["corrosivity_assessment"]["so4"] = "微腐蚀"
            else:
                corrosivity["corrosivity_assessment"]["so4"] = "微腐蚀"
        
        # 总腐蚀判定（取最不利结果）
        assessments = list(corrosivity["corrosivity_assessment"].values())
        if "强腐蚀" in assessments:
            corrosivity["corrosivity_assessment"]["total"] = "强腐蚀"
        elif "中等腐蚀" in assessments:
            corrosivity["corrosivity_assessment"]["total"] = "中等腐蚀"
        elif "弱腐蚀" in assessments:
            corrosivity["corrosivity_assessment"]["total"] = "弱腐蚀"
        else:
            corrosivity["corrosivity_assessment"]["total"] = "微腐蚀"
        
        return corrosivity
    
    def generate_summary(self, result):
        """生成分析总结"""
        summary = "水质简分析结果总结:\n\n"
        
        # 物理性质总结
        physical = result["physical_properties"]
        summary += f"物理性质: 水温{self.parameters.get('water_temperature', 0)}℃ ({physical.get('temperature_assessment', '')}), "
        summary += f"透明度{self.parameters.get('transparency', 0)}cm ({physical.get('transparency_assessment', '')}), "
        summary += f"浑浊度{self.parameters.get('turbidity', 0)}NTU ({physical.get('turbidity_assessment', '')})\n"
        
        # 化学性质总结
        chemical = result["chemical_properties"]
        summary += f"化学性质: pH值{self.parameters.get('ph_value', 7.0)} ({chemical.get('ph_assessment', '')}), "
        summary += f"ORP{self.parameters.get('orp_value', 0)}mV ({chemical.get('orp_assessment', '')})\n"
        
        # 综合指标总结
        indicators = result["comprehensive_indicators"]
        summary += f"综合指标: 总硬度{indicators.get('total_hardness', 0):.1f}mg/L ({indicators.get('hardness_level', '')}), "
        summary += f"TDS{self.parameters.get('tds', 0)}mg/L ({indicators.get('tds_level', '')})\n"
        
        # 水质评价
        summary += f"水质评价: {result['water_quality_assessment']}\n"
        
        # 腐蚀性评价
        if "corrosivity" in result:
            corrosivity = result["corrosivity"]
            summary += f"场地环境类别: {corrosivity['environment_category']}\n"
            summary += f"地下水腐蚀性: {corrosivity['corrosivity_assessment']['total']}\n"
        
        return summary


class WaterQualityModule(QWidget):
    """水质简分析模块主界面"""
    
    # 信号定义
    analysis_completed = pyqtSignal(str, dict)  # 分析完成信号
    
    def __init__(self, business_manager=None, parent=None):
        """
        初始化水质分析模块
        
        Args:
            business_manager: 业务管理器实例
            parent: 父窗口
        """
        try:
            super().__init__(parent)
            self.business_manager = business_manager
            self.parent = parent
            
            # 工作线程
            self.worker = None
            
            # 初始化UI
            self.init_ui()
        except Exception as e:
            logger.error(f"初始化WaterQualityModule失败: {str(e)}")
            import traceback
            logger.error(f"详细错误信息: {traceback.format_exc()}")
    
    def init_ui(self):
        """初始化用户界面"""
        try:
            # 主布局
            main_layout = QVBoxLayout(self)
            
            # 创建分割器
            splitter = QSplitter(Qt.Vertical)
            
            # 上部：参数设置区域
            param_widget = QWidget()
            param_layout = QVBoxLayout(param_widget)
            
            # 分析类型标签
            analysis_label = QLabel("水质简分析")
            analysis_label.setFont(QFont("Arial", 12, QFont.Bold))
            param_layout.addWidget(analysis_label)
            
            # 钻孔信息显示区域
            drilling_info_group = QGroupBox("钻孔信息")
            drilling_info_layout = QHBoxLayout(drilling_info_group)
            drilling_info_layout.setSpacing(20)
            
            # 当前钻孔编号显示
            current_drilling_layout = QHBoxLayout()
            current_drilling_layout.addWidget(QLabel("当前钻孔编号："))
            self.current_drilling_label = QLabel("未选择钻孔")
            self.current_drilling_label.setStyleSheet("color: blue; font-weight: bold;")
            current_drilling_layout.addWidget(self.current_drilling_label)
            drilling_info_layout.addLayout(current_drilling_layout)
            
            # 场地环境类别
            environment_layout = QHBoxLayout()
            environment_layout.addWidget(QLabel("场地环境类别："))
            self.environment_category_combo = QComboBox()
            self.environment_category_combo.addItems(["Ⅰ类", "Ⅱ类", "Ⅲ类"])
            environment_layout.addWidget(self.environment_category_combo)
            drilling_info_layout.addLayout(environment_layout)
            
            # 钻孔选择下拉框
            drilling_layout = QHBoxLayout()
            drilling_layout.addWidget(QLabel("选择钻孔："))
            self.drilling_combo = QComboBox()
            self.drilling_combo.currentTextChanged.connect(self.on_drilling_selected)
            drilling_layout.addWidget(self.drilling_combo)
            drilling_info_layout.addLayout(drilling_layout)
            
            param_layout.addWidget(drilling_info_group)
            
            # 创建参数设置标签页
            self.param_tabs = QTabWidget()
            
            # 物理性质参数标签页
            self.physical_group = self.create_physical_group()
            self.param_tabs.addTab(self.physical_group, "物理性质指标")
            
            # 化学性质参数标签页
            self.chemical_group = self.create_chemical_group()
            self.param_tabs.addTab(self.chemical_group, "化学性质指标")
            
            # 综合指标参数标签页
            self.comprehensive_group = self.create_comprehensive_group()
            self.param_tabs.addTab(self.comprehensive_group, "综合指标")
            
            param_layout.addWidget(self.param_tabs)
            
            # 操作按钮
            button_layout = QHBoxLayout()
            
            # 数据操作按钮
            self.save_data_btn = QPushButton("保存数据")
            self.save_data_btn.clicked.connect(self.save_water_quality_data)
            self.save_data_btn.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold;")
            
            self.run_analysis_btn = QPushButton("执行分析")
            self.run_analysis_btn.clicked.connect(self.run_analysis)
            self.run_analysis_btn.setStyleSheet("background-color: #2196F3; color: white; font-weight: bold;")
            
            self.export_btn = QPushButton("导出结果")
            self.export_btn.clicked.connect(self.export_results)
            self.export_btn.setStyleSheet("background-color: #FF9800; color: white; font-weight: bold;")
            
            button_layout.addWidget(self.save_data_btn)
            button_layout.addWidget(self.run_analysis_btn)
            button_layout.addWidget(self.export_btn)
            button_layout.addStretch()
            
            param_layout.addLayout(button_layout)
            
            # 添加分析结果和详细数据标签页到参数设置标签控件中
            # 分析结果标签页
            self.analysis_result_widget = QWidget()
            self.analysis_result_layout = QVBoxLayout(self.analysis_result_widget)
            self.analysis_result_text = QTextEdit()
            self.analysis_result_text.setReadOnly(True)
            self.analysis_result_layout.addWidget(self.analysis_result_text)
            self.param_tabs.addTab(self.analysis_result_widget, "分析结果")
            
            # 详细数据标签页
            self.detail_data_widget = QWidget()
            self.detail_data_layout = QVBoxLayout(self.detail_data_widget)
            self.detail_data_table = QTableWidget()
            self.detail_data_layout.addWidget(self.detail_data_table)
            self.param_tabs.addTab(self.detail_data_widget, "详细数据")
            
            # 添加到分割器
            splitter.addWidget(param_widget)
            splitter.setSizes([800])
            
            main_layout.addWidget(splitter)
            
            # 延迟加载钻孔数据
            QTimer.singleShot(100, self.load_drilling_data)
        except Exception as e:
            logger.error(f"初始化UI失败: {str(e)}")
            import traceback
            logger.error(f"详细错误信息: {traceback.format_exc()}")
    
    def load_drilling_data(self):
        """
        加载钻孔数据
        """
        try:
            # 清空下拉框
            self.drilling_combo.clear()
            
            # 直接使用SQLite连接从drilling_points表获取数据
            db_path = 'd:/1/Geotech/data/geot.db'
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # 获取当前项目ID
            current_project_id = self.get_current_project_id()
            
            # 确保current_project_id是整数类型
            try:
                project_id = int(current_project_id)
            except (TypeError, ValueError):
                # 如果转换失败，使用默认项目ID 1
                logger.warning(f"无效的项目ID: {current_project_id}, 使用默认项目ID 1")
                project_id = 1
            
            # 从drilling_points表获取数据，使用point_code作为钻孔编号
            cursor.execute("SELECT id, point_code FROM drilling_points WHERE project_id = ? ORDER BY point_code", (project_id,))
            drillings = cursor.fetchall()
            
            if drillings:
                for drilling in drillings:
                    try:
                        drilling_id = drilling[0]
                        drilling_code = drilling[1]
                        
                        # 只显示钻孔编号
                        display_text = f"{drilling_code}"
                        self.drilling_combo.addItem(display_text, drilling)
                    except Exception as e:
                        logger.error(f"处理钻孔数据失败: {str(e)}")
            else:
                self.drilling_combo.addItem("暂无钻孔数据")
            
            conn.close()
            
        except Exception as e:
            logger.error(f"加载钻孔数据失败: {str(e)}")
            self.drilling_combo.addItem(f"加载失败: {str(e)}")
            # 出错时添加示例数据
            self.drilling_combo.addItem("ZK001 (示例钻孔)")
            self.drilling_combo.addItem("ZK002 (示例钻孔)")
            self.drilling_combo.addItem("ZK003 (示例钻孔)")
    
    def get_current_project_id(self):
        """获取当前项目ID"""
        # 优先从业务管理器获取当前项目ID
        if self.business_manager:
            if hasattr(self.business_manager, 'get_current_project_id'):
                try:
                    project_id = self.business_manager.get_current_project_id()
                    # 确保返回的是数值类型
                    if isinstance(project_id, (int, str, float)):
                        return project_id
                    elif hasattr(project_id, 'id'):
                        return project_id.id
                    else:
                        logger.warning(f"业务管理器返回的项目ID类型无效: {type(project_id)}")
                except Exception as e:
                    logger.error(f"从业务管理器获取项目ID失败: {str(e)}")
        # 其次从父窗口获取
        elif self.parent and hasattr(self.parent, 'current_project_id'):
            parent_project_id = self.parent.current_project_id
            # 确保返回的是数值类型
            if isinstance(parent_project_id, (int, str, float)):
                return parent_project_id
            elif hasattr(parent_project_id, 'id'):
                return parent_project_id.id
            else:
                logger.warning(f"父窗口返回的项目ID类型无效: {type(parent_project_id)}")
        # 最后返回示例项目ID
        return 1  # 示例项目ID
    
    def on_drilling_selected(self, text):
        """
        钻孔选择事件处理
        """
        if text and text != "未选择项目" and text != "暂无钻孔数据" and text != "加载失败":
            # 更新当前钻孔编号显示
            self.current_drilling_label.setText(text)
            # 加载该钻孔的水质数据
            self.load_water_quality_data_for_drilling(text)
        else:
            self.current_drilling_label.setText("未选择钻孔")
            # 清空所有参数
            self.clear_all_parameters()
    
    def load_water_quality_data_for_drilling(self, drilling_text):
        """
        加载指定钻孔的水质数据
        
        Args:
            drilling_text: 钻孔文本，格式为 "钻孔编号 (ID: 钻孔ID)"
        """
        try:
            # 检查必要属性是否存在
            if not hasattr(self, 'water_temp_spin'):
                return
            
            # 从钻孔文本中提取钻孔编号
            drilling_code = drilling_text.split(' ')[0] if ' ' in drilling_text else drilling_text
            
            # 获取当前项目ID
            current_project_id = self.get_current_project_id()
            project_id = int(current_project_id)
            
            # 连接数据库
            db_path = 'd:/1/Geotech/data/geot.db'
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # 1. 获取钻孔ID
            cursor.execute("SELECT id FROM drilling_points WHERE project_id = ? AND point_code = ?", (project_id, drilling_code))
            drilling_result = cursor.fetchone()
            
            if not drilling_result:
                conn.close()
                return
            
            drilling_id = drilling_result[0]
            
            # 2. 查询该钻孔的水质分析数据
            cursor.execute("SELECT * FROM water_analysis_data WHERE project_id = ? AND drilling_id = ?", (project_id, drilling_id))
            water_data = cursor.fetchone()
            
            if water_data:
                # 3. 更新所有参数控件
                # 物理性质指标
                self.water_temp_spin.setValue(water_data[5] if water_data[5] is not None else 0.0)
                self.transparency_spin.setValue(water_data[6] if water_data[6] is not None else 0.0)
                self.turbidity_spin.setValue(water_data[7] if water_data[7] is not None else 0.0)
                
                # 化学性质指标
                self.ph_spin.setValue(water_data[8] if water_data[8] is not None else 7.0)
                self.orp_spin.setValue(water_data[9] if water_data[9] is not None else 0.0)
                self.ca_spin.setValue(water_data[10] if water_data[10] is not None else 0.0)
                self.mg_spin.setValue(water_data[11] if water_data[11] is not None else 0.0)
                # 其他化学性质指标默认值
                self.na_spin.setValue(0.0)
                self.k_spin.setValue(0.0)
                self.cl_spin.setValue(water_data[13] if water_data[13] is not None else 0.0)
                self.so4_spin.setValue(water_data[14] if water_data[14] is not None else 0.0)
                self.hco3_spin.setValue(0.0)
                self.co3_spin.setValue(0.0)
                
                # 综合指标
                self.total_hardness_spin.setValue(water_data[12] if water_data[12] is not None else 0.0)
                self.tds_spin.setValue(water_data[15] if water_data[15] is not None else 0.0)
                self.nh4_n_spin.setValue(0.0)
                self.no3_n_spin.setValue(0.0)
            else:
                # 清空所有参数
                self.clear_all_parameters()
            
            conn.close()
        except Exception as e:
            logger.error(f"加载钻孔水质数据失败: {str(e)}")
            # 清空所有参数
            self.clear_all_parameters()
    
    def clear_all_parameters(self):
        """
        清空所有参数控件
        """
        # 检查必要属性是否存在
        if not hasattr(self, 'water_temp_spin'):
            return
        
        # 物理性质指标
        self.water_temp_spin.setValue(0.0)
        self.transparency_spin.setValue(0.0)
        self.turbidity_spin.setValue(0.0)
        
        # 化学性质指标
        self.ph_spin.setValue(7.0)
        self.orp_spin.setValue(0.0)
        self.ca_spin.setValue(0.0)
        self.mg_spin.setValue(0.0)
        self.na_spin.setValue(0.0)
        self.k_spin.setValue(0.0)
        self.cl_spin.setValue(0.0)
        self.so4_spin.setValue(0.0)
        self.hco3_spin.setValue(0.0)
        self.co3_spin.setValue(0.0)
        
        # 综合指标
        self.total_hardness_spin.setValue(0.0)
        self.tds_spin.setValue(0.0)
        self.nh4_n_spin.setValue(0.0)
        self.no3_n_spin.setValue(0.0)
    
    def create_physical_group(self):
        """创建物理性质参数GroupBox"""
        group = QGroupBox("物理性质指标")
        layout = QGridLayout(group)
        
        layout.addWidget(QLabel("水温（℃）："), 0, 0)
        self.water_temp_spin = QDoubleSpinBox()
        self.water_temp_spin.setRange(-10, 50)
        self.water_temp_spin.setDecimals(1)
        layout.addWidget(self.water_temp_spin, 0, 1)
        
        layout.addWidget(QLabel("透明度（cm）："), 0, 2)
        self.transparency_spin = QDoubleSpinBox()
        self.transparency_spin.setRange(0, 100)
        self.transparency_spin.setDecimals(1)
        layout.addWidget(self.transparency_spin, 0, 3)
        
        layout.addWidget(QLabel("浑浊度（NTU）："), 0, 4)
        self.turbidity_spin = QDoubleSpinBox()
        self.turbidity_spin.setRange(0, 1000)
        self.turbidity_spin.setDecimals(1)
        layout.addWidget(self.turbidity_spin, 0, 5)
        
        return group
    
    def create_chemical_group(self):
        """创建化学性质参数GroupBox"""
        group = QGroupBox("化学性质指标")
        layout = QGridLayout(group)
        
        # 第1行：3个字段
        layout.addWidget(QLabel("pH 值："), 0, 0)
        self.ph_spin = QDoubleSpinBox()
        self.ph_spin.setRange(0, 14)
        self.ph_spin.setDecimals(2)
        self.ph_spin.setValue(7.0)
        layout.addWidget(self.ph_spin, 0, 1)
        
        layout.addWidget(QLabel("氧化还原电位（ORP，mV）："), 0, 2)
        self.orp_spin = QDoubleSpinBox()
        self.orp_spin.setRange(-1000, 1000)
        self.orp_spin.setDecimals(0)
        layout.addWidget(self.orp_spin, 0, 3)
        
        layout.addWidget(QLabel("钙离子（Ca²⁺）："), 0, 4)
        self.ca_spin = QDoubleSpinBox()
        self.ca_spin.setRange(0, 1000)
        self.ca_spin.setDecimals(1)
        layout.addWidget(self.ca_spin, 0, 5)
        
        # 第2行：3个字段
        layout.addWidget(QLabel("镁离子（Mg²⁺）："), 1, 0)
        self.mg_spin = QDoubleSpinBox()
        self.mg_spin.setRange(0, 1000)
        self.mg_spin.setDecimals(1)
        layout.addWidget(self.mg_spin, 1, 1)
        
        layout.addWidget(QLabel("钠离子（Na⁺）："), 1, 2)
        self.na_spin = QDoubleSpinBox()
        self.na_spin.setRange(0, 10000)
        self.na_spin.setDecimals(1)
        layout.addWidget(self.na_spin, 1, 3)
        
        layout.addWidget(QLabel("钾离子（K⁺）："), 1, 4)
        self.k_spin = QDoubleSpinBox()
        self.k_spin.setRange(0, 1000)
        self.k_spin.setDecimals(1)
        layout.addWidget(self.k_spin, 1, 5)
        
        # 第3行：3个字段
        layout.addWidget(QLabel("氯离子（Cl⁻）："), 2, 0)
        self.cl_spin = QDoubleSpinBox()
        self.cl_spin.setRange(0, 10000)
        self.cl_spin.setDecimals(1)
        layout.addWidget(self.cl_spin, 2, 1)
        
        layout.addWidget(QLabel("硫酸根离子（SO₄²⁻）："), 2, 2)
        self.so4_spin = QDoubleSpinBox()
        self.so4_spin.setRange(0, 10000)
        self.so4_spin.setDecimals(1)
        layout.addWidget(self.so4_spin, 2, 3)
        
        layout.addWidget(QLabel("碳酸氢根离子（HCO₃⁻）："), 2, 4)
        self.hco3_spin = QDoubleSpinBox()
        self.hco3_spin.setRange(0, 1000)
        self.hco3_spin.setDecimals(1)
        layout.addWidget(self.hco3_spin, 2, 5)
        
        # 第4行：1个字段
        layout.addWidget(QLabel("碳酸根离子（CO₃²⁻）："), 3, 0)
        self.co3_spin = QDoubleSpinBox()
        self.co3_spin.setRange(0, 1000)
        self.co3_spin.setDecimals(1)
        layout.addWidget(self.co3_spin, 3, 1)
        
        return group
    
    def create_comprehensive_group(self):
        """创建综合指标参数GroupBox"""
        group = QGroupBox("综合指标")
        layout = QGridLayout(group)
        
        # 第1行：3个字段
        layout.addWidget(QLabel("总硬度（以 CaCO₃计，mg/L）："), 0, 0)
        self.total_hardness_spin = QDoubleSpinBox()
        self.total_hardness_spin.setRange(0, 5000)
        self.total_hardness_spin.setDecimals(1)
        layout.addWidget(self.total_hardness_spin, 0, 1)
        
        layout.addWidget(QLabel("溶解性总固体（TDS，mg/L）："), 0, 2)
        self.tds_spin = QDoubleSpinBox()
        self.tds_spin.setRange(0, 10000)
        self.tds_spin.setDecimals(1)
        layout.addWidget(self.tds_spin, 0, 3)
        
        layout.addWidget(QLabel("氨氮（NH₄⁺-N，mg/L）："), 0, 4)
        self.nh4_n_spin = QDoubleSpinBox()
        self.nh4_n_spin.setRange(0, 100)
        self.nh4_n_spin.setDecimals(3)
        layout.addWidget(self.nh4_n_spin, 0, 5)
        
        # 第2行：1个字段
        layout.addWidget(QLabel("硝酸盐氮（NO₃⁻-N，mg/L）："), 1, 0)
        self.no3_n_spin = QDoubleSpinBox()
        self.no3_n_spin.setRange(0, 100)
        self.no3_n_spin.setDecimals(3)
        layout.addWidget(self.no3_n_spin, 1, 1)
        
        return group
    
    def run_analysis(self):
        """执行水质分析"""
        try:
            analysis_type = "水质简分析"
            parameters = self.collect_parameters()
            
            # 创建并启动工作线程
            self.worker = WaterQualityWorker(analysis_type, parameters)
            self.worker.analysis_completed.connect(self.on_analysis_completed)
            self.worker.progress_updated.connect(self.on_progress_updated)
            self.worker.start()
            
            # 禁用按钮
            self.run_analysis_btn.setEnabled(False)
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"执行分析时出错: {str(e)}")
    
    def collect_parameters(self):
        """收集分析参数"""
        try:
            parameters = {}
            
            # 场地环境类别
            if hasattr(self, 'environment_category_combo'):
                parameters["environment_category"] = self.environment_category_combo.currentText()
            else:
                parameters["environment_category"] = "Ⅱ类"
            
            # 物理性质参数
            if hasattr(self, 'water_temp_spin'):
                parameters["water_temperature"] = self.water_temp_spin.value()
            else:
                parameters["water_temperature"] = 0.0
                
            if hasattr(self, 'transparency_spin'):
                parameters["transparency"] = self.transparency_spin.value()
            else:
                parameters["transparency"] = 0.0
                
            if hasattr(self, 'turbidity_spin'):
                parameters["turbidity"] = self.turbidity_spin.value()
            else:
                parameters["turbidity"] = 0.0
            
            # 化学性质参数
            if hasattr(self, 'ph_spin'):
                parameters["ph_value"] = self.ph_spin.value()
            else:
                parameters["ph_value"] = 7.0
                
            if hasattr(self, 'orp_spin'):
                parameters["orp_value"] = self.orp_spin.value()
            else:
                parameters["orp_value"] = 0.0
                
            if hasattr(self, 'ca_spin'):
                parameters["ca_content"] = self.ca_spin.value()
            else:
                parameters["ca_content"] = 0.0
                
            if hasattr(self, 'mg_spin'):
                parameters["mg_content"] = self.mg_spin.value()
            else:
                parameters["mg_content"] = 0.0
                
            if hasattr(self, 'na_spin'):
                parameters["na_content"] = self.na_spin.value()
            else:
                parameters["na_content"] = 0.0
                
            if hasattr(self, 'k_spin'):
                parameters["k_content"] = self.k_spin.value()
            else:
                parameters["k_content"] = 0.0
                
            if hasattr(self, 'cl_spin'):
                parameters["cl_content"] = self.cl_spin.value()
            else:
                parameters["cl_content"] = 0.0
                
            if hasattr(self, 'so4_spin'):
                parameters["so4_content"] = self.so4_spin.value()
            else:
                parameters["so4_content"] = 0.0
                
            if hasattr(self, 'hco3_spin'):
                parameters["hco3_content"] = self.hco3_spin.value()
            else:
                parameters["hco3_content"] = 0.0
                
            if hasattr(self, 'co3_spin'):
                parameters["co3_content"] = self.co3_spin.value()
            else:
                parameters["co3_content"] = 0.0
            
            # 综合指标参数
            if hasattr(self, 'tds_spin'):
                parameters["tds"] = self.tds_spin.value()
            else:
                parameters["tds"] = 0.0
                
            if hasattr(self, 'nh4_n_spin'):
                parameters["nh4_n"] = self.nh4_n_spin.value()
            else:
                parameters["nh4_n"] = 0.0
                
            if hasattr(self, 'no3_n_spin'):
                parameters["no3_n"] = self.no3_n_spin.value()
            else:
                parameters["no3_n"] = 0.0
            
            return parameters
        except Exception as e:
            logger.error(f"收集参数失败: {str(e)}")
            import traceback
            logger.error(f"详细错误信息: {traceback.format_exc()}")
            # 返回默认参数
            return {
                "environment_category": "Ⅱ类",
                "water_temperature": 0.0,
                "transparency": 0.0,
                "turbidity": 0.0,
                "ph_value": 7.0,
                "orp_value": 0.0,
                "ca_content": 0.0,
                "mg_content": 0.0,
                "na_content": 0.0,
                "k_content": 0.0,
                "cl_content": 0.0,
                "so4_content": 0.0,
                "hco3_content": 0.0,
                "co3_content": 0.0,
                "tds": 0.0,
                "nh4_n": 0.0,
                "no3_n": 0.0
            }
    
    def on_analysis_completed(self, analysis_type, result):
        """分析完成事件处理"""
        # 启用按钮
        self.run_analysis_btn.setEnabled(True)
        
        # 显示结果
        self.display_results(analysis_type, result)
        
        # 发送完成信号
        self.analysis_completed.emit(analysis_type, result)
    
    def on_progress_updated(self, progress):
        """进度更新事件处理"""
        # 可以在这里更新进度条
        pass
    
    def display_results(self, analysis_type, result):
        """显示分析结果"""
        result_text = f"=== {analysis_type} 结果 ===\n\n"
        
        # 显示钻孔信息
        current_drilling = self.current_drilling_label.text()
        result_text += f"钻孔信息：{current_drilling}\n\n"
        
        if "error" in result:
            result_text += f"错误: {result['error']}\n"
        else:
            # 显示物理性质结果
            physical = result["physical_properties"]
            result_text += "一、物理性质指标分析：\n"
            result_text += f"   水温: {self.water_temp_spin.value()}℃ ({physical.get('temperature_assessment', '')})\n"
            result_text += f"   透明度: {self.transparency_spin.value()}cm ({physical.get('transparency_assessment', '')})\n"
            result_text += f"   浑浊度: {self.turbidity_spin.value()}NTU ({physical.get('turbidity_assessment', '')})\n\n"
            
            # 显示化学性质结果
            chemical = result["chemical_properties"]
            result_text += "二、化学性质指标分析：\n"
            result_text += f"   pH值: {self.ph_spin.value()} ({chemical.get('ph_assessment', '')})\n"
            result_text += f"   ORP: {self.orp_spin.value()}mV ({chemical.get('orp_assessment', '')})\n"
            result_text += f"   阳离子总量: {chemical.get('total_cations', 0):.1f}mg/L\n"
            result_text += f"   阴离子总量: {chemical.get('total_anions', 0):.1f}mg/L\n"
            result_text += f"   离子平衡: {chemical.get('ion_balance_assessment', '')}\n\n"
            
            # 显示综合指标结果
            indicators = result["comprehensive_indicators"]
            result_text += "三、综合指标分析：\n"
            result_text += f"   总硬度: {indicators.get('total_hardness', 0):.1f}mg/L ({indicators.get('hardness_level', '')})\n"
            result_text += f"   TDS: {self.tds_spin.value()}mg/L ({indicators.get('tds_level', '')})\n"
            result_text += f"   氨氮: {self.nh4_n_spin.value()}mg/L ({indicators.get('nh4_assessment', '')})\n"
            result_text += f"   硝酸盐氮: {self.no3_n_spin.value()}mg/L ({indicators.get('no3_assessment', '')})\n\n"
            
            # 显示水质评价
            result_text += f"四、水质综合评价：\n   {result['water_quality_assessment']}\n\n"
            
            # 显示总结
            result_text += f"五、分析总结：\n   {result['summary']}\n"
        
        self.analysis_result_text.setText(result_text)
        
        # 更新详细数据表格
        self.update_detail_table(analysis_type, result)
    
    def update_detail_table(self, analysis_type, result):
        """更新详细数据表格"""
        if "error" in result:
            return
        
        # 创建详细数据表格
        self.detail_data_table.setColumnCount(4)
        self.detail_data_table.setHorizontalHeaderLabels([
            "指标类别", "指标名称", "数值", "评价"
        ])
        
        # 准备数据
        data_rows = []
        
        # 物理性质数据
        physical = result["physical_properties"]
        data_rows.append(["物理性质", "水温（℃）", f"{self.water_temp_spin.value()}", physical.get("temperature_assessment", "")])
        data_rows.append(["物理性质", "透明度（cm）", f"{self.transparency_spin.value()}", physical.get("transparency_assessment", "")])
        data_rows.append(["物理性质", "浑浊度（NTU）", f"{self.turbidity_spin.value()}", physical.get("turbidity_assessment", "")])
        
        # 化学性质数据
        chemical = result["chemical_properties"]
        data_rows.append(["化学性质", "pH值", f"{self.ph_spin.value()}", chemical.get("ph_assessment", "")])
        data_rows.append(["化学性质", "ORP（mV）", f"{self.orp_spin.value()}", chemical.get("orp_assessment", "")])
        data_rows.append(["化学性质", "钙离子（mg/L）", f"{self.ca_spin.value()}", ""])
        data_rows.append(["化学性质", "镁离子（mg/L）", f"{self.mg_spin.value()}", ""])
        data_rows.append(["化学性质", "钠离子（mg/L）", f"{self.na_spin.value()}", ""])
        data_rows.append(["化学性质", "钾离子（mg/L）", f"{self.k_spin.value()}", ""])
        data_rows.append(["化学性质", "氯离子（mg/L）", f"{self.cl_spin.value()}", ""])
        data_rows.append(["化学性质", "硫酸根离子（mg/L）", f"{self.so4_spin.value()}", ""])
        data_rows.append(["化学性质", "碳酸氢根离子（mg/L）", f"{self.hco3_spin.value()}", ""])
        data_rows.append(["化学性质", "碳酸根离子（mg/L）", f"{self.co3_spin.value()}", ""])
        data_rows.append(["化学性质", "阳离子总量（mg/L）", f"{chemical.get('total_cations', 0):.1f}", ""])
        data_rows.append(["化学性质", "阴离子总量（mg/L）", f"{chemical.get('total_anions', 0):.1f}", ""])
        data_rows.append(["化学性质", "离子平衡", "", chemical.get("ion_balance_assessment", "")])
        
        # 综合指标数据
        indicators = result["comprehensive_indicators"]
        data_rows.append(["综合指标", "总硬度（mg/L）", f"{indicators.get('total_hardness', 0):.1f}", indicators.get("hardness_level", "")])
        data_rows.append(["综合指标", "TDS（mg/L）", f"{self.tds_spin.value()}", indicators.get("tds_level", "")])
        data_rows.append(["综合指标", "氨氮（mg/L）", f"{self.nh4_n_spin.value()}", indicators.get("nh4_assessment", "")])
        data_rows.append(["综合指标", "硝酸盐氮（mg/L）", f"{self.no3_n_spin.value()}", indicators.get("no3_assessment", "")])
        
        # 设置表格行数
        self.detail_data_table.setRowCount(len(data_rows))
        
        # 填充表格数据
        for row, data in enumerate(data_rows):
            for col, value in enumerate(data):
                item = QTableWidgetItem(str(value))
                self.detail_data_table.setItem(row, col, item)
        
        # 调整列宽
        self.detail_data_table.resizeColumnsToContents()
    
    def export_results(self):
        """导出分析结果"""
        try:
            # 选择保存路径
            file_path, _ = QFileDialog.getSaveFileName(
                self, "导出水质分析结果", "", "Excel Files (*.xlsx);;Text Files (*.txt)"
            )
            
            if file_path:
                if file_path.endswith('.xlsx'):
                    self.export_to_excel_with_drilling_info(file_path)
                else:
                    self.export_to_text_with_drilling_info(file_path)
                
                QMessageBox.information(self, "成功", "结果导出成功！")
                
        except Exception as e:
            QMessageBox.critical(self, "错误", f"导出失败: {str(e)}")
    
    def export_to_excel_with_drilling_info(self, file_path):
        """导出到Excel文件（包含钻孔信息）"""
        # 获取钻孔信息
        current_drilling = self.current_drilling_label.text()
        
        # 创建Excel写入器
        with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
            # 创建主数据表格
            data = {
                "指标类别": [],
                "指标名称": [],
                "数值": [],
                "评价": []
            }
            
            # 收集表格数据
            for row in range(self.detail_data_table.rowCount()):
                for col, key in enumerate(["指标类别", "指标名称", "数值", "评价"]):
                    item = self.detail_data_table.item(row, col)
                    data[key].append(item.text() if item else "")
            
            df = pd.DataFrame(data)
            df.to_excel(writer, sheet_name='水质分析结果', index=False)
            
            # 获取工作表并添加钻孔信息
            workbook = writer.book
            worksheet = writer.sheets['水质分析结果']
            
            # 插入钻孔信息行
            worksheet.insert_rows(1, 2)
            worksheet['A1'] = "水质分析结果报告"
            worksheet['A1'].font = Font(size=14, bold=True)
            worksheet.merge_cells('A1:D1')
            
            worksheet['A2'] = f"钻孔信息：{current_drilling}"
    
    def export_to_text_with_drilling_info(self, file_path):
        """导出到文本文件（包含钻孔信息）"""
        # 获取钻孔信息
        current_drilling = self.current_drilling_label.text()
        
        with open(file_path, 'w', encoding='utf-8') as f:
            # 添加钻孔信息到文本文件
            f.write(f"钻孔信息：{current_drilling}\n\n")
            f.write(self.analysis_result_text.toPlainText())
    
    def save_water_quality_data(self):
        """保存水质数据到数据库"""
        try:
            # 检查是否选择了钻孔
            current_drilling = self.current_drilling_label.text()
            
            if current_drilling == "未选择钻孔":
                QMessageBox.warning(self, "警告", "请先选择钻孔！")
                return
            
            # 收集所有参数数据
            parameters = self.collect_parameters()
            
            # 从钻孔文本中提取钻孔编号
            drilling_code = current_drilling.split(' ')[0] if ' ' in current_drilling else current_drilling
            
            # 默认深度为0.0，因为已经删除了取样位置选择
            sample_depth = 0.0
            
            # 获取当前项目ID
            current_project_id = self.get_current_project_id()
            project_id = int(current_project_id)
            
            # 直接操作数据库，实现先查询后更新/添加的逻辑
            db_path = 'd:/1/Geotech/data/geot.db'
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # 1. 查询当前项目和钻孔是否已有水质分析数据
            # 先获取钻孔ID
            cursor.execute("SELECT id FROM drilling_points WHERE project_id = ? AND point_code = ?", (project_id, drilling_code))
            drilling_result = cursor.fetchone()
            
            if not drilling_result:
                QMessageBox.warning(self, "警告", f"未找到钻孔编号为 {drilling_code} 的钻孔数据！")
                conn.close()
                return
            
            drilling_id = drilling_result[0]
            
            # 查询是否已有水质分析数据
            cursor.execute("SELECT id FROM water_analysis_data WHERE project_id = ? AND drilling_id = ?", (project_id, drilling_id))
            existing_data = cursor.fetchone()
            
            # 2. 准备保存的数据
            # 从parameters字典中提取具体的参数值
            water_temperature = parameters.get('water_temperature', 0.0)
            transparency = parameters.get('transparency', 0.0)
            turbidity = parameters.get('turbidity', 0.0)
            ph_value = parameters.get('ph_value', 7.0)
            orp_value = parameters.get('orp_value', 0.0)
            ca_content = parameters.get('ca_content', 0.0)
            mg_content = parameters.get('mg_content', 0.0)
            total_hardness = parameters.get('total_hardness', 0.0)
            chloride_content = parameters.get('cl_content', 0.0)  # 注意：参数名是cl_content，表列名是chloride_content
            sulfate_content = parameters.get('so4_content', 0.0)  # 注意：参数名是so4_content，表列名是sulfate_content
            tds = parameters.get('tds', 0.0)
            analysis_type = "水质简分析"
            
            # 3. 根据查询结果执行更新或插入操作
            if existing_data:
                # 已有数据，执行更新操作
                cursor.execute('''
                    UPDATE water_analysis_data
                    SET sample_depth = ?, analysis_type = ?, water_temperature = ?, transparency = ?, 
                        turbidity = ?, ph_value = ?, orp_value = ?, ca_content = ?, mg_content = ?, 
                        total_hardness = ?, chloride_content = ?, sulfate_content = ?, tds = ?, 
                        updated_at = datetime('now')
                    WHERE id = ?
                ''', (sample_depth, analysis_type, water_temperature, transparency, turbidity, 
                      ph_value, orp_value, ca_content, mg_content, total_hardness, 
                      chloride_content, sulfate_content, tds, existing_data[0]))
                conn.commit()
                QMessageBox.information(self, "成功", "水质数据更新成功！")
            else:
                # 无数据，执行插入操作
                cursor.execute('''
                    INSERT INTO water_analysis_data (project_id, drilling_id, sample_depth, analysis_type, 
                        water_temperature, transparency, turbidity, ph_value, orp_value, 
                        ca_content, mg_content, total_hardness, chloride_content, sulfate_content, tds, 
                        created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'))
                ''', (project_id, drilling_id, sample_depth, analysis_type, 
                      water_temperature, transparency, turbidity, ph_value, orp_value, 
                      ca_content, mg_content, total_hardness, chloride_content, sulfate_content, tds))
                conn.commit()
                QMessageBox.information(self, "成功", "水质数据添加成功！")
            
            conn.close()
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存数据时出错: {str(e)}")
    
    def save_to_local_file(self, parameters, drilling_info, sampling_info):
        """保存到本地文件（当没有数据库连接时）"""
        try:
            # 创建数据目录
            data_dir = os.path.join(os.path.dirname(__file__), "..", "..", "data", "water_quality")
            os.makedirs(data_dir, exist_ok=True)
            
            # 生成文件名
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"water_quality_data_{timestamp}.json"
            file_path = os.path.join(data_dir, filename)
            
            # 准备保存的数据
            data_to_save = {
                "drilling_info": drilling_info,
                "sampling_info": sampling_info,
                "parameters": parameters,
                "analysis_type": "水质简分析",
                "save_time": datetime.now().isoformat()
            }
            
            # 保存到JSON文件
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data_to_save, f, ensure_ascii=False, indent=2)
                
        except Exception as e:
            logger.error(f"保存到本地文件失败: {str(e)}")
            raise


if __name__ == "__main__":
    """测试水质分析模块"""
    import sys
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    
    # 创建测试窗口
    window = WaterQualityModule()
    window.setWindowTitle("水质简分析模块测试")
    window.resize(800, 600)
    window.show()
    
    sys.exit(app.exec_())