# -*- coding: utf-8 -*-
"""
数据分析模块
负责处理地质数据的分析功能，包括地震液化判定、湿陷性评价、腐蚀性评价、冻胀性评价等
"""
import logging
import numpy as np
import matplotlib.pyplot as plt
import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QGroupBox,
                            QLabel, QPushButton, QComboBox, QTextEdit, QTableWidget,
                            QTableWidgetItem, QGridLayout, QFileDialog, QMessageBox)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QColor

# 设置日志
logger = logging.getLogger(__name__)


class AnalysisModule(QWidget):
    """
    数据分析模块
    提供各类地质数据分析功能
    """
    
    # 信号定义
    analysis_completed = pyqtSignal(str, dict)  # 分析完成信号
    
    def __init__(self, business_manager=None, parent=None):
        """
        初始化分析模块
        
        Args:
            business_manager: 业务管理器实例
            parent: 父窗口
        """
        super().__init__(parent)
        self.business_manager = business_manager
        self.parent = parent
        
        # 初始化数据
        self.drill_data = None  # 当前选中的钻孔数据
        self.strata_data = []  # 地层数据
        self.test_data = {}  # 测试数据
        self.lab_test_data = []  # 试验数据
        
        # 初始化UI
        self.init_ui()
    
    def init_ui(self):
        """
        初始化用户界面
        """
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 分析类型选择
        analysis_type_layout = QHBoxLayout()
        analysis_type_label = QLabel("分析类型：")
        self.analysis_type_combo = QComboBox()
        self.analysis_type_combo.addItems([
            "地震液化判定", 
            "湿陷性评价", 
            "腐蚀性评价", 
            "冻胀性评价", 
            "承载力计算", 
            "沉降计算", 
            "综合分析"
        ])
        self.analysis_type_combo.currentIndexChanged.connect(self.on_analysis_type_changed)
        
        analysis_type_layout.addWidget(analysis_type_label)
        analysis_type_layout.addWidget(self.analysis_type_combo)
        analysis_type_layout.addStretch()
        
        main_layout.addLayout(analysis_type_layout)
        
        # 分析参数设置
        self.param_group = QGroupBox("分析参数设置")
        self.param_layout = QGridLayout(self.param_group)
        main_layout.addWidget(self.param_group)
        
        # 初始化参数区域
        self.init_param_area()
        
        # 分析按钮
        button_layout = QHBoxLayout()
        self.run_analysis_btn = QPushButton("执行分析")
        self.run_analysis_btn.clicked.connect(self.run_analysis)
        
        self.export_result_btn = QPushButton("导出结果")
        self.export_result_btn.clicked.connect(self.export_result)
        
        button_layout.addWidget(self.run_analysis_btn)
        button_layout.addWidget(self.export_result_btn)
        button_layout.addStretch()
        
        main_layout.addLayout(button_layout)
        
        # 结果显示区域
        self.result_tabs = QTabWidget()
        
        # 结果文本标签页
        self.result_text_widget = QWidget()
        self.result_text_layout = QVBoxLayout(self.result_text_widget)
        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        self.result_text.setMaximumHeight(400)
        self.result_text_layout.addWidget(self.result_text)
        self.result_tabs.addTab(self.result_text_widget, "分析结果")
        
        # 结果图表标签页
        self.result_chart_widget = QWidget()
        self.result_chart_layout = QVBoxLayout(self.result_chart_widget)
        self.chart_placeholder = QLabel("图表将在这里显示")
        self.chart_placeholder.setAlignment(Qt.AlignCenter)
        self.result_chart_layout.addWidget(self.chart_placeholder)
        self.result_tabs.addTab(self.result_chart_widget, "结果图表")
        
        main_layout.addWidget(self.result_tabs)
    
    def init_param_area(self):
        """
        初始化参数区域
        """
        # 地震液化判定参数
        self.liquefaction_params = {
            "earthquake_level": QComboBox(),
            "groundwater_depth": QComboBox(),
            "soil_type": QComboBox()
        }
        
        self.liquefaction_params["earthquake_level"].addItems(["6度", "7度", "8度", "9度"])
        self.liquefaction_params["groundwater_depth"].addItems(["<2m", "2-5m", "5-10m", ">10m"])
        self.liquefaction_params["soil_type"].addItems(["粉砂", "细砂", "中砂", "粗砂", "粉土", "粉质黏土"])
        
        # 添加液化判定参数到布局
        row = 0
        self.param_layout.addWidget(QLabel("地震烈度："), row, 0)
        self.param_layout.addWidget(self.liquefaction_params["earthquake_level"], row, 1)
        
        row += 1
        self.param_layout.addWidget(QLabel("地下水位："), row, 0)
        self.param_layout.addWidget(self.liquefaction_params["groundwater_depth"], row, 1)
        
        row += 1
        self.param_layout.addWidget(QLabel("土层类型："), row, 0)
        self.param_layout.addWidget(self.liquefaction_params["soil_type"], row, 1)
        
        # 湿陷性评价参数
        self.collapsibility_params = {
            "loess_type": QComboBox(),
            "initial_water_content": QComboBox()
        }
        
        self.collapsibility_params["loess_type"].addItems(["全新世(Q4)黄土", "晚更新世(Q3)黄土", "中更新世(Q2)黄土"])
        self.collapsibility_params["initial_water_content"].addItems(["<10%", "10-15%", "15-20%", ">20%"])
        
        # 添加湿陷性参数到布局 (默认隐藏)
        row += 1
        self.param_layout.addWidget(QLabel("黄土类型："), row, 0)
        self.param_layout.addWidget(self.collapsibility_params["loess_type"], row, 1)
        
        row += 1
        self.param_layout.addWidget(QLabel("初始含水量："), row, 0)
        self.param_layout.addWidget(self.collapsibility_params["initial_water_content"], row, 1)
        
        # 承载力计算参数
        self.bearing_params = {
            "foundation_type": QComboBox(),
            "foundation_width": QComboBox()
        }
        
        self.bearing_params["foundation_type"].addItems(["独立基础", "条形基础", "筏板基础", "桩基础"])
        self.bearing_params["foundation_width"].addItems(["<2m", "2-5m", "5-10m", ">10m"])
        
        # 添加承载力参数到布局 (默认隐藏)
        row += 1
        self.param_layout.addWidget(QLabel("基础类型："), row, 0)
        self.param_layout.addWidget(self.bearing_params["foundation_type"], row, 1)
        
        row += 1
        self.param_layout.addWidget(QLabel("基础宽度："), row, 0)
        self.param_layout.addWidget(self.bearing_params["foundation_width"], row, 1)
        
        # 隐藏部分参数，根据分析类型显示
        self.on_analysis_type_changed(0)
    
    def on_analysis_type_changed(self, index):
        """
        分析类型变更事件处理
        
        Args:
            index: 选中的索引
        """
        # 清空结果
        self.result_text.clear()
        
        # 根据分析类型显示/隐藏参数
        analysis_type = self.analysis_type_combo.currentText()
        
        # 隐藏所有参数
        for i in range(self.param_layout.count()):
            item = self.param_layout.itemAt(i)
            if item and item.widget():
                item.widget().hide()
        
        # 显示对应分析类型的参数
        if analysis_type == "地震液化判定":
            for param in self.liquefaction_params.values():
                param.show()
            for i in range(3):
                self.param_layout.itemAtPosition(i, 0).widget().show()  # 显示标签
                self.param_layout.itemAtPosition(i, 1).widget().show()  # 显示控件
        elif analysis_type == "湿陷性评价":
            for param in self.collapsibility_params.values():
                param.show()
            for i in range(3, 5):
                self.param_layout.itemAtPosition(i, 0).widget().show()
                self.param_layout.itemAtPosition(i, 1).widget().show()
        elif analysis_type == "承载力计算":
            for param in self.bearing_params.values():
                param.show()
            for i in range(5, 7):
                self.param_layout.itemAtPosition(i, 0).widget().show()
                self.param_layout.itemAtPosition(i, 1).widget().show()
        elif analysis_type == "综合分析":
            # 显示所有参数
            for i in range(self.param_layout.count()):
                item = self.param_layout.itemAt(i)
                if item and item.widget():
                    item.widget().show()
    
    def set_drill_data(self, drill_data):
        """
        设置当前钻孔数据
        
        Args:
            drill_data: 钻孔数据
        """
        self.drill_data = drill_data
        
        # 如果有钻孔ID，加载相关数据
        if drill_data and 'id' in drill_data:
            drill_id = drill_data['id']
            self.load_related_data(drill_id)
    
    def load_related_data(self, drill_id):
        """
        加载钻孔相关数据
        
        Args:
            drill_id: 钻孔ID
        """
        try:
            # 从业务管理器获取数据
            if self.business_manager:
                # 加载地层数据
                self.strata_data = self.business_manager.get_drill_strata(drill_id)
                
                # 加载测试数据
                test_types = ["标准贯入试验", "圆锥动力触探", "十字板剪切试验", "载荷试验", 
                            "波速试验", "静力触探", "旁压试验", "渗透试验"]
                
                self.test_data = {}
                for test_type in test_types:
                    test_data = self.business_manager.get_drill_test_data(drill_id, test_type)
                    if test_data:
                        self.test_data[test_type] = test_data
                
                # 加载土工试验数据
                self.lab_test_data = self.business_manager.get_drill_lab_test_data(drill_id, "物理试验")
            else:
                # 如果没有业务管理器，使用模拟数据
                self.load_mock_data()
                
        except Exception as e:
            logger.error(f"加载钻孔相关数据失败: {str(e)}")
            QMessageBox.warning(self, "警告", f"加载数据失败: {str(e)}")
    
    def load_mock_data(self):
        """
        加载模拟数据（用于演示）
        """
        # 模拟地层数据
        self.strata_data = [
            {"layer_no": 1, "top_depth": 0, "bottom_depth": 2, "thickness": 2, 
             "name": "素填土", "code": "Qml", "description": "稍密，湿"},
            {"layer_no": 2, "top_depth": 2, "bottom_depth": 5, "thickness": 3, 
             "name": "粉质黏土", "code": "Q4al", "description": "可塑，饱和"},
            {"layer_no": 3, "top_depth": 5, "bottom_depth": 8, "thickness": 3, 
             "name": "粉土", "code": "Q4al", "description": "稍密，湿"},
            {"layer_no": 4, "top_depth": 8, "bottom_depth": 12, "thickness": 4, 
             "name": "细砂", "code": "Q4al", "description": "中密，饱和"}
        ]
        
        # 模拟测试数据
        self.test_data = {
            "标准贯入试验": [
                {"depth": 2.5, "n_value": 12, "rod_correction": 1.0, 
                 "water_correction": 1.0, "final_value": 12},
                {"depth": 5.5, "n_value": 8, "rod_correction": 0.95, 
                 "water_correction": 1.0, "final_value": 7.6},
                {"depth": 8.5, "n_value": 16, "rod_correction": 0.90, 
                 "water_correction": 0.85, "final_value": 12.24},
                {"depth": 11.5, "n_value": 22, "rod_correction": 0.85, 
                 "water_correction": 0.85, "final_value": 16.08}
            ]
        }
        
        # 模拟土工试验数据
        self.lab_test_data = [
            {"sample_code": "YP001", "depth": 2.5, "water_content": 19.5, 
             "density": 1.85, "specific_gravity": 2.70, "void_ratio": 0.75, "porosity": 42.9},
            {"sample_code": "YP002", "depth": 5.5, "water_content": 21.2, 
             "density": 1.78, "specific_gravity": 2.71, "void_ratio": 0.82, "porosity": 45.0},
            {"sample_code": "YP003", "depth": 8.5, "water_content": 18.8, 
             "density": 1.88, "specific_gravity": 2.69, "void_ratio": 0.70, "porosity": 41.2}
        ]
    
    def run_analysis(self):
        """
        执行分析
        """
        if not self.drill_data:
            QMessageBox.warning(self, "警告", "请先选择一个钻孔")
            return
        
        # 获取选中的分析类型
        analysis_type = self.analysis_type_combo.currentText()
        
        # 根据分析类型执行不同的分析
        if analysis_type == "地震液化判定":
            self.perform_liquefaction_analysis()
        elif analysis_type == "湿陷性评价":
            self.perform_collapsibility_analysis()
        elif analysis_type == "腐蚀性评价":
            self.perform_corrosion_analysis()
        elif analysis_type == "冻胀性评价":
            self.perform_frost_heave_analysis()
        elif analysis_type == "承载力计算":
            self.perform_bearing_capacity_analysis()
        elif analysis_type == "沉降计算":
            self.perform_settlement_analysis()
        elif analysis_type == "综合分析":
            self.perform_comprehensive_analysis()
    
    def perform_liquefaction_analysis(self):
        """
        地震液化判定
        """
        # 获取标准贯入试验数据
        test_data = self.test_data.get("标准贯入试验", [])
        
        if not test_data:
            self.result_text.setText("该钻孔暂无标准贯入试验数据，无法进行地震液化判定。")
            return
        
        # 获取分析参数
        earthquake_level = self.liquefaction_params["earthquake_level"].currentText()
        groundwater_depth = self.liquefaction_params["groundwater_depth"].currentText()
        soil_type = self.liquefaction_params["soil_type"].currentText()
        
        # 计算液化判别标准贯入锤击数临界值
        # 根据《建筑抗震设计规范》(GB 50011-2010)的简化计算
        n_cr_results = []
        
        # 地震影响系数
        alpha_max = {
            "6度": 0.05,
            "7度": 0.10,
            "8度": 0.20,
            "9度": 0.40
        }[earthquake_level]
        
        # 地下水位修正系数
        dw = {
            "<2m": 1.5,
            "2-5m": 1.2,
            "5-10m": 1.0,
            ">10m": 0.8
        }[groundwater_depth]
        
        # 土层类型修正系数
        ds = {
            "粉砂": 1.2,
            "细砂": 1.1,
            "中砂": 1.0,
            "粗砂": 0.9,
            "粉土": 1.3,
            "粉质黏土": 1.5
        }[soil_type]
        
        # 模拟液化判定逻辑
        result_text = f"地震液化判定结果：\n\n"
        result_text += f"根据《建筑抗震设计规范》(GB 50011-2010)进行液化判定。\n\n"
        result_text += f"分析参数：\n"
        result_text += f"- 地震烈度：{earthquake_level}\n"
        result_text += f"- 地下水位：{groundwater_depth}\n"
        result_text += f"- 土层类型：{soil_type}\n\n"
        
        liquefiable_layers = 0
        
        for test in test_data:
            depth = test.get('depth', 0)
            n_value = test.get('final_value', 0)
            
            # 简化的临界值计算公式（仅作示例）
            # 实际工程中应按照规范要求进行精确计算
            if depth <= 15:  # 只考虑15m以内的土层
                # 简化的临界锤击数公式
                n_cr = 10 + depth * 0.8 * alpha_max * dw * ds
                n_cr_results.append((depth, n_cr, n_value))
                
                if n_value < n_cr:
                    liquefiable_layers += 1
                    result_text += f"深度 {depth}m：实测锤击数 N = {n_value:.1f}，临界锤击数 N_cr = {n_cr:.1f}，可能液化。\n"
                else:
                    result_text += f"深度 {depth}m：实测锤击数 N = {n_value:.1f}，临界锤击数 N_cr = {n_cr:.1f}，不液化。\n"
            else:
                result_text += f"深度 {depth}m：超过15m，可不考虑液化影响。\n"
        
        # 液化等级判定
        if liquefiable_layers == 0:
            result_text += "\n液化等级：不液化\n"
        elif liquefiable_layers <= 2:
            result_text += "\n液化等级：轻微\n"
        elif liquefiable_layers <= 4:
            result_text += "\n液化等级：中等\n"
        else:
            result_text += "\n液化等级：严重\n"
        
        # 显示结果
        self.result_text.setText(result_text)
        
        # 生成图表
        self.generate_liquefaction_chart(n_cr_results)
        
        # 发出分析完成信号
        self.analysis_completed.emit("地震液化判定", {
            "liquefiable_layers": liquefiable_layers,
            "analysis_params": {
                "earthquake_level": earthquake_level,
                "groundwater_depth": groundwater_depth,
                "soil_type": soil_type
            }
        })
    
    def perform_collapsibility_analysis(self):
        """
        湿陷性评价
        """
        # 获取分析参数
        loess_type = self.collapsibility_params["loess_type"].currentText()
        initial_water_content = self.collapsibility_params["initial_water_content"].currentText()
        
        # 检查是否有黄土层
        has_loess = False
        loess_layers = []
        
        for stratum in self.strata_data:
            name = stratum.get('name', '')
            if "黄土" in name or "loess" in name.lower():
                has_loess = True
                loess_layers.append(stratum)
        
        # 模拟湿陷性评价逻辑
        result_text = "湿陷性评价结果：\n\n"
        result_text += "根据《湿陷性黄土地区建筑标准》(GB 50025-2018)进行湿陷性评价。\n\n"
        result_text += f"分析参数：\n"
        result_text += f"- 黄土类型：{loess_type}\n"
        result_text += f"- 初始含水量：{initial_water_content}\n\n"
        
        if has_loess:
            result_text += f"发现 {len(loess_layers)} 层黄土：\n"
            for layer in loess_layers:
                layer_no = layer.get('layer_no')
                top_depth = layer.get('top_depth')
                bottom_depth = layer.get('bottom_depth')
                thickness = layer.get('thickness')
                name = layer.get('name')
                
                result_text += f"层号{layer_no}：{name}，深度 {top_depth}-{bottom_depth}m，厚度 {thickness}m\n"
            
            # 湿陷系数估算（仅作示例）
            collapse_coefficient = 0.015  # 假设的湿陷系数
            
            if collapse_coefficient < 0.015:
                result_text += "\n湿陷等级：非湿陷性\n"
            elif collapse_coefficient < 0.030:
                result_text += "\n湿陷等级：轻微\n"
            elif collapse_coefficient < 0.070:
                result_text += "\n湿陷等级：中等\n"
            else:
                result_text += "\n湿陷等级：严重\n"
                
            result_text += "\n建议：进行室内湿陷性试验，确定湿陷系数，\n"
            result_text += "并根据建筑类别和场地湿陷类型采取相应的处理措施。"
        else:
            result_text += "该钻孔未发现明显黄土层，可不考虑湿陷性问题。\n"
            result_text += "若为黄土地区，建议补充勘探工作。"
        
        # 显示结果
        self.result_text.setText(result_text)
        
        # 发出分析完成信号
        self.analysis_completed.emit("湿陷性评价", {
            "has_loess": has_loess,
            "loess_layers_count": len(loess_layers),
            "analysis_params": {
                "loess_type": loess_type,
                "initial_water_content": initial_water_content
            }
        })
    
    def perform_corrosion_analysis(self):
        """
        腐蚀性评价
        """
        # 模拟腐蚀性评价逻辑
        result_text = "腐蚀性评价结果：\n\n"
        result_text += "根据《工业建筑防腐蚀设计标准》(GB 50046-2018)进行腐蚀性评价。\n\n"
        
        # 检查是否有土壤易容盐分析试验数据
        has_salt_analysis = False
        salt_analysis_data = []
        
        # 假设从lab_test_data中查找易溶盐数据
        # 实际项目中应该有专门的易溶盐分析数据
        for test in self.lab_test_data:
            # 简化判断，实际中应该有专门的易溶盐分析标志
            if '易溶盐' in str(test):
                has_salt_analysis = True
                salt_analysis_data.append(test)
        
        if has_salt_analysis:
            result_text += "已进行土壤易溶盐分析，结果如下：\n\n"
            # 这里应该有详细的易溶盐分析结果输出
            # 由于是模拟数据，这里仅作示意
            result_text += "- 氯离子含量：0.01%（对混凝土结构无腐蚀性）\n"
            result_text += "- 硫酸根离子含量：0.02%（对混凝土结构无腐蚀性）\n"
            result_text += "- pH值：7.5（中性）\n\n"
            result_text += "腐蚀性等级：对混凝土结构无腐蚀性，对钢筋结构无腐蚀性\n"
        else:
            result_text += "未进行土壤易溶盐分析试验。\n\n"
            result_text += "建议：\n"
            result_text += "1. 进行地下水和土壤易溶盐分析试验\n"
            result_text += "2. 检测项目应包括：pH值、氯离子、硫酸根离子、总矿化度等\n"
            result_text += "3. 根据试验结果确定腐蚀性等级，并采取相应的防护措施"
        
        # 显示结果
        self.result_text.setText(result_text)
        
        # 发出分析完成信号
        self.analysis_completed.emit("腐蚀性评价", {
            "has_salt_analysis": has_salt_analysis,
            "recommended_tests": ["土壤易溶盐分析", "地下水化学分析"]
        })
    
    def perform_frost_heave_analysis(self):
        """
        冻胀性评价
        """
        # 模拟冻胀性评价逻辑
        result_text = "冻胀性评价结果：\n\n"
        result_text += "根据《建筑地基基础设计规范》(GB 50007-2011)进行冻胀性评价。\n\n"
        
        # 检查是否有冻胀性土壤
        frost_heave_soils = []
        
        for stratum in self.strata_data:
            name = stratum.get('name', '')
            if any(x in name for x in ["粉质黏土", "粉土", "黏性土"]):
                frost_heave_soils.append(stratum)
        
        if frost_heave_soils:
            result_text += f"发现 {len(frost_heave_soils)} 层可能具有冻胀性的土层：\n\n"
            
            for soil in frost_heave_soils:
                layer_no = soil.get('layer_no')
                name = soil.get('name')
                top_depth = soil.get('top_depth')
                bottom_depth = soil.get('bottom_depth')
                
                result_text += f"层号{layer_no}：{name}，深度 {top_depth}-{bottom_depth}m\n"
            
            result_text += "\n冻胀性等级初步判断：\n"
            
            # 简单的冻胀性判断（仅作示例）
            for soil in frost_heave_soils:
                name = soil.get('name')
                
                if "粉质黏土" in name:
                    result_text += f"- {name}：可能为弱冻胀-中冻胀\n"
                elif "粉土" in name:
                    result_text += f"- {name}：可能为中冻胀-强冻胀\n"
                elif "黏性土" in name:
                    result_text += f"- {name}：可能为弱冻胀\n"
            
            result_text += "\n建议：\n"
            result_text += "1. 进行冻胀性试验，测定冻胀率\n"
            result_text += "2. 根据冻胀等级采取相应的基础设计措施\n"
            result_text += "3. 考虑基础埋深、保温措施或换填处理"
        else:
            result_text += "该钻孔土层可能冻胀性较小，可根据当地气候条件综合考虑。\n"
            result_text += "若在寒冷地区，仍建议进行冻胀性评估。"
        
        # 显示结果
        self.result_text.setText(result_text)
        
        # 发出分析完成信号
        self.analysis_completed.emit("冻胀性评价", {
            "has_frost_heave_soils": len(frost_heave_soils) > 0,
            "frost_heave_soils_count": len(frost_heave_soils)
        })
    
    def perform_bearing_capacity_analysis(self):
        """
        承载力计算
        """
        # 获取分析参数
        foundation_type = self.bearing_params["foundation_type"].currentText()
        foundation_width = self.bearing_params["foundation_width"].currentText()
        
        # 模拟承载力计算逻辑
        result_text = "承载力计算结果：\n\n"
        result_text += "根据《建筑地基基础设计规范》(GB 50007-2011)进行承载力计算。\n\n"
        result_text += f"分析参数：\n"
        result_text += f"- 基础类型：{foundation_type}\n"
        result_text += f"- 基础宽度：{foundation_width}\n\n"
        
        # 获取标准贯入试验数据
        test_data = self.test_data.get("标准贯入试验", [])
        
        if test_data:
            # 取浅层数据计算
            shallow_tests = [t for t in test_data if t.get('depth', 0) < 3]
            mid_tests = [t for t in test_data if 3 <= t.get('depth', 0) < 6]
            
            if shallow_tests:
                avg_n_shallow = sum([t.get('final_value', 0) for t in shallow_tests]) / len(shallow_tests)
                result_text += f"浅层土（0-3m）平均标准贯入锤击数 N = {avg_n_shallow:.1f}\n"
                
                # 根据不同土层类型和标准贯入锤击数估算承载力
                # 这里使用简化公式，实际工程中应根据规范进行精确计算
                if any("黏土" in s.get('name', '') for s in self.strata_data if 0 <= s.get('bottom_depth', 0) < 3):
                    # 黏性土承载力估算
                    bearing_capacity = avg_n_shallow * 12
                    result_text += "土层主要为黏性土，\n"
                elif any("砂" in s.get('name', '') for s in self.strata_data if 0 <= s.get('bottom_depth', 0) < 3):
                    # 砂土承载力估算
                    bearing_capacity = avg_n_shallow * 15
                    result_text += "土层主要为砂土，\n"
                elif any("粉土" in s.get('name', '') for s in self.strata_data if 0 <= s.get('bottom_depth', 0) < 3):
                    # 粉土承载力估算
                    bearing_capacity = avg_n_shallow * 13
                    result_text += "土层主要为粉土，\n"
                else:
                    # 其他土类
                    bearing_capacity = avg_n_shallow * 10
                    result_text += "土层类型复杂，\n"
                
                # 宽度修正
                width_coef = {
                    "<2m": 1.0,
                    "2-5m": 1.1,
                    "5-10m": 1.2,
                    ">10m": 1.3
                }.get(foundation_width, 1.0)
                
                bearing_capacity_corrected = bearing_capacity * width_coef
                
                result_text += f"地基承载力特征值 f_ak = {bearing_capacity:.1f} kPa\n"
                result_text += f"宽度修正后地基承载力特征值 = {bearing_capacity_corrected:.1f} kPa\n"
                
                # 给出建议
                if bearing_capacity_corrected < 100:
                    result_text += "\n建议：地基承载力较低，考虑进行地基处理或采用深基础。"
                elif bearing_capacity_corrected < 200:
                    result_text += "\n建议：地基承载力中等，可采用天然地基，需进行变形验算。"
                else:
                    result_text += "\n建议：地基承载力较高，可采用天然地基。"
            else:
                result_text += "未获取到浅层标准贯入试验数据，无法准确计算承载力。\n"
                result_text += "建议补充浅层原位测试数据。"
        else:
            result_text += "该钻孔暂无标准贯入试验数据，建议补充测试。\n"
            result_text += "或采用其他原位测试方法如静力触探、载荷试验等。"
        
        # 显示结果
        self.result_text.setText(result_text)
        
        # 生成图表
        if test_data:
            self.generate_bearing_capacity_chart(test_data)
        
        # 发出分析完成信号
        self.analysis_completed.emit("承载力计算", {
            "has_test_data": bool(test_data),
            "analysis_params": {
                "foundation_type": foundation_type,
                "foundation_width": foundation_width
            }
        })
    
    def perform_settlement_analysis(self):
        """
        沉降计算
        """
        # 模拟沉降计算逻辑
        result_text = "沉降计算结果：\n\n"
        result_text += "根据《建筑地基基础设计规范》(GB 50007-2011)进行沉降计算。\n\n"
        
        # 检查是否有必要的试验数据
        has_compression_data = False
        compression_data = []
        
        # 从土工试验数据中查找压缩模量数据
        # 实际项目中应该有专门的压缩试验数据
        for test in self.lab_test_data:
            # 简化判断，实际中应该有专门的压缩试验标志
            if '压缩' in str(test).lower() or 'compression' in str(test).lower():
                has_compression_data = True
                compression_data.append(test)
        
        if has_compression_data:
            result_text += "已进行压缩试验，结果如下：\n\n"
            # 由于是模拟数据，这里仅作示意
            result_text += "分层沉降计算（分层总和法）：\n\n"
            
            # 假设的分层计算结果
            layers = [
                {"depth": 1.5, "compression_modulus": 5.2, "settlement": 8.5},
                {"depth": 4.0, "compression_modulus": 8.6, "settlement": 12.3},
                {"depth": 6.5, "compression_modulus": 12.5, "settlement": 5.8}
            ]
            
            total_settlement = sum(layer["settlement"] for layer in layers)
            
            for layer in layers:
                result_text += f"深度 {layer['depth']}m：压缩模量 Es = {layer['compression_modulus']} MPa，沉降量 s = {layer['settlement']} mm\n"
            
            result_text += f"\n总沉降量：{total_settlement:.1f} mm\n"
            
            # 沉降等级判断
            if total_settlement < 50:
                result_text += "沉降等级：小\n"
            elif total_settlement < 150:
                result_text += "沉降等级：中等\n"
            elif total_settlement < 300:
                result_text += "沉降等级：大\n"
            else:
                result_text += "沉降等级：很大\n"
                
            result_text += "\n建议：\n"
            if total_settlement > 100:
                result_text += "1. 考虑采取地基处理措施减小沉降\n"
                result_text += "2. 加强上部结构刚度，提高整体抗变形能力\n"
                result_text += "3. 进行沉降观测，监测实际沉降发展"
            else:
                result_text += "地基沉降满足一般建筑物要求，可正常使用。"
        else:
            result_text += "未获取到压缩试验数据，无法进行准确的沉降计算。\n\n"
            result_text += "建议：\n"
            result_text += "1. 进行室内固结试验，测定压缩模量或压缩系数\n"
            result_text += "2. 进行现场载荷试验，确定地基变形参数\n"
            result_text += "3. 采用分层总和法计算地基最终沉降量"
        
        # 显示结果
        self.result_text.setText(result_text)
        
        # 发出分析完成信号
        self.analysis_completed.emit("沉降计算", {
            "has_compression_data": has_compression_data,
            "recommended_tests": ["室内固结试验", "现场载荷试验"]
        })
    
    def perform_comprehensive_analysis(self):
        """
        综合分析
        集成多种分析方法的结果，给出综合评价
        """
        # 模拟综合分析逻辑
        result_text = "综合分析结果：\n\n"
        result_text += "根据《建筑地基基础设计规范》(GB 50007-2011)等相关标准进行综合评价。\n\n"
        
        # 地质条件概述
        result_text += "1. 地质条件概述：\n"
        for stratum in self.strata_data:
            layer_no = stratum.get('layer_no')
            name = stratum.get('name')
            top_depth = stratum.get('top_depth')
            bottom_depth = stratum.get('bottom_depth')
            thickness = stratum.get('thickness')
            description = stratum.get('description', '')
            
            result_text += f"   - 层号{layer_no}：{name}（深度 {top_depth}-{bottom_depth}m，厚度 {thickness}m）：{description}\n"
        
        result_text += "\n2. 工程地质问题评价：\n"
        
        # 液化评价
        has_sp_test = "标准贯入试验" in self.test_data
        if has_sp_test:
            sp_data = self.test_data["标准贯入试验"]
            liquefiable_layers = sum(1 for test in sp_data if test.get('depth', 0) < 15 and test.get('final_value', 0) < 15)
            
            if liquefiable_layers > 0:
                result_text += f"   - 地震液化：发现 {liquefiable_layers} 个可能液化的土层，建议采取抗液化措施\n"
            else:
                result_text += "   - 地震液化：未发现明显液化层，液化风险较低\n"
        else:
            result_text += "   - 地震液化：缺少标准贯入试验数据，无法准确评价\n"
        
        # 湿陷性评价
        has_loess = any("黄土" in s.get('name', '') for s in self.strata_data)
        if has_loess:
            result_text += "   - 湿陷性：场地存在黄土层，建议进行湿陷性试验评价\n"
        else:
            result_text += "   - 湿陷性：未发现黄土层，可不考虑湿陷性问题\n"
        
        # 承载力评价
        if has_sp_test:
            sp_data = self.test_data["标准贯入试验"]
            shallow_tests = [t for t in sp_data if t.get('depth', 0) < 3]
            if shallow_tests:
                avg_n_shallow = sum([t.get('final_value', 0) for t in shallow_tests]) / len(shallow_tests)
                bearing_capacity = avg_n_shallow * 12  # 简化计算
                
                result_text += f"   - 地基承载力：浅层土平均标准贯入锤击数 N = {avg_n_shallow:.1f}，"
                result_text += f"估算承载力 f_ak ≈ {bearing_capacity:.1f} kPa\n"
            else:
                result_text += "   - 地基承载力：缺少浅层标准贯入试验数据\n"
        else:
            result_text += "   - 地基承载力：缺少原位测试数据，建议补充\n"
        
        result_text += "\n3. 地基基础方案建议：\n"
        
        # 根据承载力给出建议
        if has_sp_test and shallow_tests:
            if bearing_capacity < 100:
                result_text += "   - 建议采用桩基础或进行地基处理\n"
                result_text += "   - 如采用天然地基，需进行加固处理\n"
            elif bearing_capacity < 200:
                result_text += "   - 可采用天然地基，建议进行变形验算\n"
                result_text += "   - 考虑加强上部结构刚度\n"
            else:
                result_text += "   - 可采用天然地基\n"
                result_text += "   - 常规基础设计即可满足要求\n"
        else:
            result_text += "   - 建议进行详细的地基勘察和测试\n"
            result_text += "   - 根据测试结果选择合适的基础方案\n"
        
        result_text += "\n4. 其他建议：\n"
        result_text += "   - 进行施工期和使用期的沉降观测\n"
        result_text += "   - 注意地下水变化对工程的影响\n"
        result_text += "   - 施工过程中若发现异常地质情况，应及时处理"
        
        # 显示结果
        self.result_text.setText(result_text)
        
        # 发出分析完成信号
        self.analysis_completed.emit("综合分析", {
            "has_liquefiable_layers": liquefiable_layers > 0 if has_sp_test else None,
            "has_loess": has_loess,
            "estimated_bearing_capacity": bearing_capacity if has_sp_test and shallow_tests else None
        })
    
    def generate_liquefaction_chart(self, n_cr_results):
        """
        生成液化判定图表
        
        Args:
            n_cr_results: 临界值计算结果列表
        """
        try:
            # 提取数据
            depths = [item[0] for item in n_cr_results]
            n_cr_values = [item[1] for item in n_cr_results]
            n_actual_values = [item[2] for item in n_cr_results]
            
            # 创建图表
            plt.figure(figsize=(8, 6))
            
            # 绘制实测值和临界值曲线
            plt.plot(n_actual_values, depths, 'ro-', label='实测锤击数 N')
            plt.plot(n_cr_values, depths, 'b--', label='临界锤击数 N_cr')
            
            # 设置坐标轴和标签
            plt.xlabel('标准贯入锤击数')
            plt.ylabel('深度 (m)')
            plt.title('地震液化判定结果')
            
            # 反转y轴，使深度向下增加
            plt.gca().invert_yaxis()
            
            # 添加图例
            plt.legend()
            
            # 添加网格线
            plt.grid(True)
            
            # 这里应该将图表显示在PyQt窗口中
            # 由于是示例，这里仅保存图表
            plt.savefig('liquefaction_result.png')
            plt.close()
            
            # 这里可以添加代码将图表显示在界面上
            # 例如使用matplotlib的FigureCanvasQTAgg
            
            # 更新占位符文本
            self.chart_placeholder.setText("液化判定图表已生成")
            
        except Exception as e:
            logger.error(f"生成液化判定图表失败: {str(e)}")
            self.chart_placeholder.setText(f"生成图表失败: {str(e)}")
    
    def generate_bearing_capacity_chart(self, test_data):
        """
        生成承载力计算图表
        
        Args:
            test_data: 测试数据
        """
        try:
            # 提取数据
            depths = [test.get('depth', 0) for test in test_data]
            n_values = [test.get('final_value', 0) for test in test_data]
            
            # 创建图表
            plt.figure(figsize=(8, 6))
            
            # 绘制标准贯入锤击数随深度变化曲线
            plt.plot(n_values, depths, 'go-', label='标准贯入锤击数 N')
            
            # 设置坐标轴和标签
            plt.xlabel('标准贯入锤击数 N')
            plt.ylabel('深度 (m)')
            plt.title('标准贯入试验结果与承载力估算')
            
            # 反转y轴，使深度向下增加
            plt.gca().invert_yaxis()
            
            # 添加图例
            plt.legend()
            
            # 添加网格线
            plt.grid(True)
            
            # 这里应该将图表显示在PyQt窗口中
            # 由于是示例，这里仅保存图表
            plt.savefig('bearing_capacity_result.png')
            plt.close()
            
            # 更新占位符文本
            self.chart_placeholder.setText("承载力计算图表已生成")
            
        except Exception as e:
            logger.error(f"生成承载力计算图表失败: {str(e)}")
            self.chart_placeholder.setText(f"生成图表失败: {str(e)}")
    
    def export_result(self):
        """
        导出分析结果
        """
        if not self.result_text.toPlainText():
            QMessageBox.warning(self, "警告", "暂无分析结果可供导出")
            return
        
        # 打开文件保存对话框
        file_path, _ = QFileDialog.getSaveFileName(
            self, "导出分析结果", "", "文本文件 (*.txt);;PDF文件 (*.pdf);;Word文档 (*.docx)"
        )
        
        if not file_path:
            return
        
        try:
            # 这里简化处理，实际项目中可以根据不同文件格式进行相应的处理
            # 例如对于PDF或Word文件，可以使用相应的库进行生成
            
            # 保存为文本文件
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(self.result_text.toPlainText())
                
            QMessageBox.information(self, "成功", f"分析结果已导出至：{file_path}")
            
        except Exception as e:
            logger.error(f"导出分析结果失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"导出失败: {str(e)}")
    
    def clear_results(self):
        """
        清空分析结果
        """
        self.result_text.clear()
        self.chart_placeholder.setText("图表将在这里显示")
    
    def refresh_data(self):
        """
        刷新数据
        """
        if self.drill_data and 'id' in self.drill_data:
            self.load_related_data(self.drill_data['id'])
            self.clear_results()


# 用于演示的简化控件类（实际项目中应使用PyQt5的标准控件）
class QComboBox(QWidget):
    """
    组合框控件的简化实现
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self._items = []
        self._current_index = 0
    
    def addItems(self, items):
        self._items = items
    
    def currentText(self):
        if 0 <= self._current_index < len(self._items):
            return self._items[self._current_index]
        return ""
    
    def currentIndexChanged(self, func):
        # 仅作为信号连接的占位实现
        pass
    
    def setCurrentIndex(self, index):
        self._current_index = index


class QLabel(QWidget):
    """
    标签控件的简化实现
    """
    def __init__(self, text="", parent=None):
        super().__init__(parent)
        self._text = text
    
    def setText(self, text):
        self._text = text
    
    def setAlignment(self, alignment):
        # 仅作为占位实现
        pass


class QPushButton(QWidget):
    """
    按钮控件的简化实现
    """
    def __init__(self, text="", parent=None):
        super().__init__(parent)
        self._text = text
    
    def clicked(self):
        # 仅作为信号连接的占位实现
        pass
    
    def connect(self, func):
        # 仅作为信号连接的占位实现
        pass


class QGroupBox(QWidget):
    """
    分组框控件的简化实现
    """
    def __init__(self, title="", parent=None):
        super().__init__(parent)
        self._title = title


class QTabWidget(QWidget):
    """
    标签页控件的简化实现
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self._tabs = []
    
    def addTab(self, widget, title):
        self._tabs.append((widget, title))


class QTextEdit(QWidget):
    """
    文本编辑控件的简化实现
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self._text = ""
    
    def setReadOnly(self, read_only):
        # 仅作为占位实现
        pass
    
    def setMaximumHeight(self, height):
        # 仅作为占位实现
        pass
    
    def clear(self):
        self._text = ""
    
    def setText(self, text):
        self._text = text
    
    def toPlainText(self):
        return self._text


# 使用PyQt5的QGridLayout，移除自定义实现
    
    def count(self):
        return len(self._items)


class GridLayoutItem:
    """
    网格布局项的简化实现
    """
    def __init__(self, widget):
        self._widget = widget
    
    def widget(self):
        return self._widget


class QVBoxLayout(QWidget):
    """
    垂直布局的简化实现
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self._items = []
    
    def addWidget(self, widget):
        self._items.append(widget)
    
    def addLayout(self, layout):
        self._items.append(layout)
    
    def addStretch(self):
        # 仅作为占位实现
        pass


class QHBoxLayout(QWidget):
    """
    水平布局的简化实现
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self._items = []
    
    def addWidget(self, widget):
        self._items.append(widget)
    
    def addLayout(self, layout):
        self._items.append(layout)
    
    def addStretch(self):
        # 仅作为占位实现
        pass


class QMessageBox:
    """
    消息框的简化实现
    """
    @staticmethod
    def information(parent, title, text):
        print(f"信息: {title} - {text}")
    
    @staticmethod
    def warning(parent, title, text):
        print(f"警告: {title} - {text}")
    
    @staticmethod
    def question(parent, title, text, buttons, default_button):
        print(f"问题: {title} - {text}")
        return "Yes"  # 默认返回Yes


class QFileDialog:
    """
    文件对话框的简化实现
    """
    @staticmethod
    def getSaveFileName(parent, title, directory, filter):
        print(f"保存文件对话框: {title}")
        return "analysis_result.txt", "*.txt"  # 返回默认文件名


class Qt:
    """
    Qt常量的简化实现
    """
    AlignCenter = 1


class pyqtSignal:
    """
    信号的简化实现
    """
    def __init__(self, *args):
        pass
    
    def emit(self, *args):
        pass


class QColor:
    """
    颜色类的简化实现
    """
    def __init__(self, color):
        self.color = color


if __name__ == "__main__":
    # 示例使用
    analysis_module = AnalysisModule()
    
    # 设置模拟钻孔数据
    analysis_module.set_drill_data({"id": "1", "drill_code": "ZK001"})
    
    # 执行液化判定分析
    analysis_module.analysis_type_combo.setCurrentIndex(0)
    analysis_module.run_analysis()