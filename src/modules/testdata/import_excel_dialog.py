#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
从公司自定义Excel模板导入试验数据的对话框
"""

import os
import json
import pandas as pd
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QFileDialog, 
    QProgressBar, QGroupBox, QCheckBox, QGridLayout, QMessageBox
)
from PyQt5.QtCore import Qt

from src.business.business_manager import BusinessManager


class ImportCustomExcelDialog(QDialog):
    """
    从公司自定义Excel模板导入试验数据的对话框
    """
    
    def __init__(self, parent=None, db_manager=None, file_path=None):
        """
        初始化导入对话框
        
        Args:
            parent: 父窗口
            db_manager: 数据库管理器
            file_path: Excel文件路径
        """
        super().__init__(parent)
        self.db_manager = db_manager
        self.file_path = file_path
        self.init_ui()
    
    def init_ui(self):
        """
        初始化用户界面
        """
        self.setWindowTitle("从公司自定义模板导入试验数据")
        self.setModal(True)
        self.resize(500, 400)
        
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 文件选择
        file_group = QGroupBox("Excel文件")
        file_layout = QHBoxLayout(file_group)
        
        self.file_label = QLabel("未选择文件")
        self.browse_btn = QPushButton("浏览")
        self.browse_btn.clicked.connect(self.browse_file)
        
        file_layout.addWidget(self.file_label)
        file_layout.addWidget(self.browse_btn)
        main_layout.addWidget(file_group)
        
        # 如果已有文件路径，直接显示
        if self.file_path:
            self.file_label.setText(self.file_path)
        
        # 试验类型选择
        test_type_group = QGroupBox("试验类型选择")
        test_type_layout = QGridLayout(test_type_group)
        
        # 土常规试验
        self.soil_routine_check = QCheckBox("土常规试验")
        self.soil_routine_check.setChecked(True)
        test_type_layout.addWidget(self.soil_routine_check, 0, 0)
        
        # 简常规试验
        self.simple_routine_check = QCheckBox("简常规试验")
        self.simple_routine_check.setChecked(True)
        test_type_layout.addWidget(self.simple_routine_check, 0, 1)
        
        # 原状样试验
        self.undisturbed_sample_check = QCheckBox("原状样试验")
        self.undisturbed_sample_check.setChecked(True)
        test_type_layout.addWidget(self.undisturbed_sample_check, 1, 0)
        
        # 扰动样试验
        self.disturbed_sample_check = QCheckBox("扰动样试验")
        self.disturbed_sample_check.setChecked(True)
        test_type_layout.addWidget(self.disturbed_sample_check, 1, 1)
        
        # 岩样试验
        self.rock_sample_check = QCheckBox("岩样试验")
        self.rock_sample_check.setChecked(True)
        test_type_layout.addWidget(self.rock_sample_check, 2, 0)
        
        main_layout.addWidget(test_type_group)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("准备导入...")
        main_layout.addWidget(self.progress_bar)
        
        # 操作按钮
        button_layout = QHBoxLayout()
        
        self.import_btn = QPushButton("导入数据")
        self.import_btn.clicked.connect(self.on_import)
        button_layout.addWidget(self.import_btn)
        
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_btn)
        
        main_layout.addLayout(button_layout)
    
    def browse_file(self):
        """
        浏览选择Excel文件
        """
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择试验报告文件", "", "Excel Files (*.xls *.xlsx)"
        )
        if file_path:
            self.file_path = file_path
            self.file_label.setText(file_path)
    
    def on_import(self):
        """
        执行数据导入
        """
        if not self.file_path:
            QMessageBox.warning(self, "警告", "请先选择Excel文件")
            return
        
        if not os.path.exists(self.file_path):
            QMessageBox.warning(self, "警告", f"文件不存在: {self.file_path}")
            return
        
        try:
            self.progress_bar.setValue(10)
            self.progress_bar.setFormat("正在读取Excel文件...")
            
            # 尝试使用不同的引擎读取Excel文件
            engines = ['xlrd', 'openpyxl']
            df = None
            
            for engine in engines:
                try:
                    # 读取Excel文件，只读取第一个工作表
                    df = pd.read_excel(self.file_path, sheet_name=0, engine=engine)
                    break
                except Exception as e:
                    continue
            
            if df is None:
                QMessageBox.critical(self, "错误", f"读取Excel文件失败: 所有引擎都尝试失败")
                self.progress_bar.setValue(0)
                self.progress_bar.setFormat("导入失败")
                return
            
            self.progress_bar.setValue(30)
            self.progress_bar.setFormat("正在解析数据...")
            
            # 处理数据导入
            imported_count = 0
            
            # 创建一个只包含第一个工作表的字典，保持原有接口不变
            df_dict = {"Sheet1": df}
            
            # 根据选择的试验类型导入数据
            if self.soil_routine_check.isChecked():
                imported_count += self.import_soil_routine_data(df_dict)
            
            if self.simple_routine_check.isChecked():
                imported_count += self.import_simple_routine_data(df_dict)
            
            if self.undisturbed_sample_check.isChecked():
                imported_count += self.import_undisturbed_sample_data(df_dict)
            
            if self.disturbed_sample_check.isChecked():
                imported_count += self.import_disturbed_sample_data(df_dict)
            
            if self.rock_sample_check.isChecked():
                imported_count += self.import_rock_sample_data(df_dict)
            
            self.progress_bar.setValue(100)
            self.progress_bar.setFormat(f"导入完成，共导入 {imported_count} 条数据")
            
            QMessageBox.information(self, "成功", f"数据导入完成，共导入 {imported_count} 条数据")
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"导入数据失败: {str(e)}")
            self.progress_bar.setValue(0)
            self.progress_bar.setFormat("导入失败")
    
    def import_soil_routine_data(self, df):
        """
        导入土常规试验数据
        """
        imported_count = 0
        
        # 从第一个工作表中读取数据
        if len(df) > 0:
            sheet_name = list(df.keys())[0]
            sheet_df = df[sheet_name]
            
            # 跳过前4行，从第5行开始才是实际数据
            for index, row in sheet_df.iterrows():
                if index < 4:
                    continue
                    
                # 提取数据字段
                borehole_code = str(row.get("钻孔编号", "")) if pd.notna(row.get("钻孔编号")) else str(row.get(0, ""))
                sample_code = str(row.get("土样编号", "")) if pd.notna(row.get("土样编号")) else str(row.get(1, ""))
                sampling_depth = str(row.get("取样深度", "")) if pd.notna(row.get("取样深度")) else str(row.get(2, ""))
                
                # 只有当钻孔编号和土样编号都存在时才保存
                if borehole_code and sample_code and borehole_code != "钻孔编号" and sample_code != "土样编号":
                    # 提取试验数据
                    test_data = {
                        "borehole_code": borehole_code,
                        "sample_code": sample_code,
                        "sampling_depth": sampling_depth,
                        "water_content": row.get(3, ""),  # 含水量
                        "specific_gravity": row.get(4, ""),  # 比重
                        "wet_density": row.get(5, ""),  # 湿密度
                        "dry_density": row.get(6, ""),  # 干密度
                        "void_ratio": row.get(7, ""),  # 孔隙比
                        "porosity": row.get(8, ""),  # 孔隙率
                        "saturation": row.get(9, ""),  # 饱和度
                        "liquid_limit": row.get(10, ""),  # 液限
                        "plastic_limit": row.get(11, ""),  # 塑限
                        "plasticity_index": row.get(12, ""),  # 塑性指数
                        "liquidity_index": row.get(13, ""),  # 液性指数
                        "compression_coefficient": row.get(14, ""),  # 压缩系数
                        "compression_modulus": row.get(15, ""),  # 压缩模量
                        "cohesion": row.get(18, ""),  # 粘聚力
                        "friction_angle": row.get(19, ""),  # 内摩擦角
                        "collapsibility_coefficient": row.get(21, ""),  # 湿陷系数
                        "self_weight_collapsibility_coefficient": row.get(22, ""),  # 自重湿陷系数
                        "soil_name": row.get(23, "")  # 土的定名
                    }
                    
                    # 保存到数据库
                    sql = "INSERT INTO test_raw_data (sample_code, test_type, raw_data) VALUES (?, ?, ?)"
                    self.db_manager.execute_update(
                        sql, 
                        (sample_code, "soil_routine", json.dumps(test_data))
                    )
                    imported_count += 1
        
        return imported_count
    
    def import_simple_routine_data(self, df):
        """
        导入简常规试验数据
        """
        imported_count = 0
        
        # 从第一个工作表中读取数据（简常规数据与土常规数据结构相似，只是字段更少）
        if len(df) > 0:
            sheet_name = list(df.keys())[0]
            sheet_df = df[sheet_name]
            
            # 跳过前4行，从第5行开始才是实际数据
            for index, row in sheet_df.iterrows():
                if index < 4:
                    continue
                    
                # 提取数据字段
                borehole_code = str(row.get("钻孔编号", "")) if pd.notna(row.get("钻孔编号")) else str(row.get(0, ""))
                sample_code = str(row.get("土样编号", "")) if pd.notna(row.get("土样编号")) else str(row.get(1, ""))
                sampling_depth = str(row.get("取样深度", "")) if pd.notna(row.get("取样深度")) else str(row.get(2, ""))
                
                # 只有当钻孔编号和土样编号都存在时才保存
                if borehole_code and sample_code and borehole_code != "钻孔编号" and sample_code != "土样编号":
                    # 提取简常规试验数据（只包含部分字段）
                    test_data = {
                        "borehole_code": borehole_code,
                        "sample_code": sample_code,
                        "sampling_depth": sampling_depth,
                        "water_content": row.get(3, ""),  # 含水量
                        "specific_gravity": row.get(4, ""),  # 比重
                        "liquid_limit": row.get(10, ""),  # 液限
                        "plastic_limit": row.get(11, ""),  # 塑限
                        "plasticity_index": row.get(12, ""),  # 塑性指数
                        "liquidity_index": row.get(13, "")  # 液性指数
                    }
                    
                    # 保存到数据库
                    sql = "INSERT INTO test_raw_data (sample_code, test_type, raw_data) VALUES (?, ?, ?)"
                    self.db_manager.execute_update(
                        sql, 
                        (sample_code, "simple_routine", json.dumps(test_data))
                    )
                    imported_count += 1
        
        return imported_count
    
    def import_undisturbed_sample_data(self, df):
        """
        导入原状样试验数据
        """
        imported_count = 0
        
        # 从第一个工作表中读取数据（原状样数据与土常规数据结构相似）
        if len(df) > 0:
            sheet_name = list(df.keys())[0]
            sheet_df = df[sheet_name]
            
            # 跳过前4行，从第5行开始才是实际数据
            for index, row in sheet_df.iterrows():
                if index < 4:
                    continue
                    
                # 提取数据字段
                borehole_code = str(row.get("钻孔编号", "")) if pd.notna(row.get("钻孔编号")) else str(row.get(0, ""))
                sample_code = str(row.get("土样编号", "")) if pd.notna(row.get("土样编号")) else str(row.get(1, ""))
                sampling_depth = str(row.get("取样深度", "")) if pd.notna(row.get("取样深度")) else str(row.get(2, ""))
                
                # 只有当钻孔编号和土样编号都存在时才保存
                if borehole_code and sample_code and borehole_code != "钻孔编号" and sample_code != "土样编号":
                    # 提取原状样试验数据
                    test_data = {
                        "borehole_code": borehole_code,
                        "sample_code": sample_code,
                        "sampling_depth": sampling_depth,
                        "water_content": row.get(3, ""),  # 含水量
                        "specific_gravity": row.get(4, ""),  # 比重
                        "wet_density": row.get(5, ""),  # 湿密度
                        "dry_density": row.get(6, ""),  # 干密度
                        "void_ratio": row.get(7, ""),  # 孔隙比
                        "porosity": row.get(8, ""),  # 孔隙率
                        "saturation": row.get(9, ""),  # 饱和度
                        "liquid_limit": row.get(10, ""),  # 液限
                        "plastic_limit": row.get(11, ""),  # 塑限
                        "plasticity_index": row.get(12, ""),  # 塑性指数
                        "liquidity_index": row.get(13, ""),  # 液性指数
                        "low_pressure_compression_coefficient": row.get(14, ""),  # 低压压缩系数
                        "low_pressure_compression_modulus": row.get(15, ""),  # 低压压缩模量
                        "medium_pressure_compression_coefficient": row.get(16, ""),  # 中压压缩系数
                        "medium_pressure_compression_modulus": row.get(17, ""),  # 中压压缩模量
                        "high_pressure_compression_coefficient": row.get(18, ""),  # 高压压缩系数
                        "high_pressure_compression_modulus": row.get(19, ""),  # 高压压缩模量
                        "cohesion": row.get(20, ""),  # 粘聚力
                        "friction_angle": row.get(21, ""),  # 内摩擦角
                        "collapse_starting_pressure": row.get(22, ""),  # 湿陷起始压力
                        "collapsibility_coefficient": row.get(23, ""),  # 湿陷系数
                        "self_weight_collapsibility_coefficient": row.get(24, "")  # 自重湿陷系数
                    }
                    
                    # 保存到数据库
                    sql = "INSERT INTO test_raw_data (sample_code, test_type, raw_data) VALUES (?, ?, ?)"
                    self.db_manager.execute_update(
                        sql, 
                        (sample_code, "undisturbed_sample", json.dumps(test_data))
                    )
                    imported_count += 1
        
        return imported_count
    
    def import_disturbed_sample_data(self, df):
        """
        导入扰动样试验数据
        """
        imported_count = 0
        
        # 从第一个工作表中读取数据（扰动样数据与简常规数据结构相似）
        if len(df) > 0:
            sheet_name = list(df.keys())[0]
            sheet_df = df[sheet_name]
            
            # 跳过前4行，从第5行开始才是实际数据
            for index, row in sheet_df.iterrows():
                if index < 4:
                    continue
                    
                # 提取数据字段
                borehole_code = str(row.get("钻孔编号", "")) if pd.notna(row.get("钻孔编号")) else str(row.get(0, ""))
                sample_code = str(row.get("土样编号", "")) if pd.notna(row.get("土样编号")) else str(row.get(1, ""))
                sampling_depth = str(row.get("取样深度", "")) if pd.notna(row.get("取样深度")) else str(row.get(2, ""))
                
                # 只有当钻孔编号和土样编号都存在时才保存
                if borehole_code and sample_code and borehole_code != "钻孔编号" and sample_code != "土样编号":
                    # 提取扰动样试验数据（简常规）
                    test_data = {
                        "borehole_code": borehole_code,
                        "sample_code": sample_code,
                        "sampling_depth": sampling_depth,
                        "water_content": row.get(3, ""),  # 含水量
                        "specific_gravity": row.get(4, ""),  # 比重
                        "liquid_limit": row.get(10, ""),  # 液限
                        "plastic_limit": row.get(11, ""),  # 塑限
                        "plasticity_index": row.get(12, ""),  # 塑性指数
                        "liquidity_index": row.get(13, "")  # 液性指数
                    }
                    
                    # 保存到数据库
                    sql = "INSERT INTO test_raw_data (sample_code, test_type, raw_data) VALUES (?, ?, ?)"
                    self.db_manager.execute_update(
                        sql, 
                        (sample_code, "disturbed_sample", json.dumps(test_data))
                    )
                    imported_count += 1
        
        return imported_count
    
    def import_rock_sample_data(self, df):
        """
        导入岩样试验数据
        """
        imported_count = 0
        
        # 从第一个工作表中读取数据（岩样数据与土常规数据结构相似）
        if len(df) > 0:
            sheet_name = list(df.keys())[0]
            sheet_df = df[sheet_name]
            
            # 跳过前4行，从第5行开始才是实际数据
            for index, row in sheet_df.iterrows():
                if index < 4:
                    continue
                    
                # 提取数据字段
                borehole_code = str(row.get("钻孔编号", "")) if pd.notna(row.get("钻孔编号")) else str(row.get(0, ""))
                sample_code = str(row.get("土样编号", "")) if pd.notna(row.get("土样编号")) else str(row.get(1, ""))
                sampling_depth = str(row.get("取样深度", "")) if pd.notna(row.get("取样深度")) else str(row.get(2, ""))
                
                # 只有当钻孔编号和土样编号都存在时才保存
                if borehole_code and sample_code and borehole_code != "钻孔编号" and sample_code != "土样编号":
                    # 提取岩样试验数据
                    test_data = {
                        "borehole_code": borehole_code,
                        "sample_code": sample_code,
                        "sampling_depth": sampling_depth,
                        "water_content": row.get(3, ""),  # 含水量
                        "specific_gravity": row.get(4, ""),  # 比重
                        "wet_density": row.get(5, ""),  # 湿密度
                        "dry_density": row.get(6, ""),  # 干密度
                        "void_ratio": row.get(7, ""),  # 孔隙比
                        "porosity": row.get(8, ""),  # 孔隙率
                        "saturation": row.get(9, ""),  # 饱和度
                        "liquid_limit": row.get(10, ""),  # 液限
                        "plastic_limit": row.get(11, ""),  # 塑限
                        "plasticity_index": row.get(12, ""),  # 塑性指数
                        "liquidity_index": row.get(13, ""),  # 液性指数
                        "compression_coefficient": row.get(14, ""),  # 压缩系数
                        "compression_modulus": row.get(15, ""),  # 压缩模量
                        "cohesion": row.get(18, ""),  # 粘聚力
                        "friction_angle": row.get(19, "")  # 内摩擦角
                    }
                    
                    # 保存到数据库
                    sql = "INSERT INTO test_raw_data (sample_code, test_type, raw_data) VALUES (?, ?, ?)"
                    self.db_manager.execute_update(
                        sql, 
                        (sample_code, "rock_sample", json.dumps(test_data))
                    )
                    imported_count += 1
        
        return imported_count
