#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
原位测试数据表格输入对话框
支持批量输入原位测试数据，提高输入效率
"""

import sys
import os
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLabel, QComboBox, QDoubleSpinBox, QSpinBox, QDateEdit,
    QGroupBox, QGridLayout, QScrollArea, QWidget, QMessageBox, QFileDialog,
    QHeaderView, QLineEdit, QCheckBox
)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QFont, QColor
import sqlite3
import csv

class InSituTestTableDialog(QDialog):
    """原位测试数据表格输入对话框"""
    
    def __init__(self, project_id, drilling_points, db_path, test_type, parent=None):
        super().__init__(parent)
        self.project_id = project_id
        self.drilling_points = drilling_points
        self.db_path = db_path
        self.test_type = test_type
        
        self.setWindowTitle(f"{self.get_test_type_name()} - 表格输入")
        self.setModal(True)
        self.setMinimumWidth(1000)
        self.setMinimumHeight(600)
        
        self.setup_ui()
    
    def get_test_type_name(self):
        """获取测试类型名称"""
        test_type_names = {
            'standard_penetration': '标准贯入试验',
            'dynamic_penetration': '动力触探试验',
            'vane_shear': '十字板剪切试验',
            'load_test': '载荷试验',
            'wave_velocity': '波速测试',
            'pressuremeter': '旁压试验',
            'permeability': '渗透性试验',
            'static_cone': '静力触探'
        }
        return test_type_names.get(self.test_type, '原位测试')
    
    def setup_ui(self):
        """设置UI界面"""
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 顶部控制区域
        control_group = QGroupBox("控制选项")
        control_layout = QGridLayout(control_group)
        
        # 钻孔选择
        control_layout.addWidget(QLabel("钻孔编号:"), 0, 0)
        self.drilling_combo = QComboBox()
        self.drilling_combo.setMinimumHeight(30)
        for drill in self.drilling_points:
            self.drilling_combo.addItem(drill[1], drill[0])
        control_layout.addWidget(self.drilling_combo, 0, 1)
        
        # 起始深度
        control_layout.addWidget(QLabel("起始深度:"), 0, 2)
        self.start_depth_spin = QDoubleSpinBox()
        self.start_depth_spin.setMinimumHeight(30)
        self.start_depth_spin.setRange(0, 1000)
        self.start_depth_spin.setDecimals(2)
        self.start_depth_spin.setSuffix(" m")
        control_layout.addWidget(self.start_depth_spin, 0, 3)
        
        # 深度间隔
        control_layout.addWidget(QLabel("深度间隔:"), 0, 4)
        self.depth_interval_spin = QDoubleSpinBox()
        self.depth_interval_spin.setMinimumHeight(30)
        self.depth_interval_spin.setRange(0.1, 100)
        self.depth_interval_spin.setDecimals(2)
        self.depth_interval_spin.setSuffix(" m")
        self.depth_interval_spin.setValue(0.5)  # 默认0.5m间隔
        control_layout.addWidget(self.depth_interval_spin, 0, 5)
        
        # 测试日期
        control_layout.addWidget(QLabel("测试日期:"), 1, 0)
        self.test_date_edit = QDateEdit()
        self.test_date_edit.setMinimumHeight(30)
        self.test_date_edit.setCalendarPopup(True)
        self.test_date_edit.setDate(QDate.currentDate())
        control_layout.addWidget(self.test_date_edit, 1, 1)
        
        # 操作人员
        control_layout.addWidget(QLabel("操作人员:"), 1, 2)
        self.operator_edit = QLineEdit()
        self.operator_edit.setMinimumHeight(30)
        control_layout.addWidget(self.operator_edit, 1, 3)
        
        # 自动复制上一行
        self.auto_copy_check = QCheckBox("自动复制上一行数据")
        self.auto_copy_check.setChecked(True)
        
        # 动力触探试验类型选择
        self.test_type_combo = None
        if self.test_type == 'dynamic_penetration':
            control_layout.addWidget(QLabel("试验类型:"), 2, 0)
            self.test_type_combo = QComboBox()
            self.test_type_combo.setMinimumHeight(30)
            self.test_type_combo.addItems(["轻型(N10)", "重型(N63.5)", "超重型(N120)"])
            control_layout.addWidget(self.test_type_combo, 2, 1, 1, 2)
            
            # 调整自动复制复选框位置
            control_layout.addWidget(self.auto_copy_check, 2, 3, 1, 3)
        else:
            control_layout.addWidget(self.auto_copy_check, 1, 4, 1, 2)
        
        main_layout.addWidget(control_group)
        
        # 表格区域
        table_group = QGroupBox("测试数据表格")
        table_layout = QVBoxLayout(table_group)
        
        # 创建表格
        self.test_table = QTableWidget()
        self.test_table.setMinimumHeight(400)
        
        # 根据测试类型设置表格列
        self.setup_table_columns()
        
        # 设置表格属性
        self.test_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.test_table.setSelectionMode(QTableWidget.SingleSelection)
        self.test_table.setEditTriggers(QTableWidget.AllEditTriggers)
        
        # 设置表头样式
        header = self.test_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        header.setFont(QFont("Arial", 10, QFont.Bold))
        
        table_layout.addWidget(self.test_table)
        main_layout.addWidget(table_group)
        
        # 底部按钮区域
        button_layout = QHBoxLayout()
        
        # 添加行按钮
        self.add_row_btn = QPushButton("添加行")
        self.add_row_btn.clicked.connect(self.add_row)
        button_layout.addWidget(self.add_row_btn)
        
        # 删除行按钮
        self.delete_row_btn = QPushButton("删除行")
        self.delete_row_btn.clicked.connect(self.delete_row)
        button_layout.addWidget(self.delete_row_btn)
        
        # 批量生成按钮
        self.generate_btn = QPushButton("批量生成")
        self.generate_btn.clicked.connect(self.generate_rows)
        button_layout.addWidget(self.generate_btn)
        
        # 导入按钮
        self.import_btn = QPushButton("导入CSV")
        self.import_btn.clicked.connect(self.import_csv)
        button_layout.addWidget(self.import_btn)
        
        # 导出按钮
        self.export_btn = QPushButton("导出CSV")
        self.export_btn.clicked.connect(self.export_csv)
        button_layout.addWidget(self.export_btn)
        
        button_layout.addStretch()
        
        # 保存按钮
        self.save_btn = QPushButton("保存数据")
        self.save_btn.setStyleSheet("QPushButton { background-color: #4CAF50; color: white; padding: 8px; }")
        self.save_btn.clicked.connect(self.save_data)
        button_layout.addWidget(self.save_btn)
        
        # 取消按钮
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_btn)
        
        main_layout.addLayout(button_layout)
        
        # 连接信号
        self.test_table.cellChanged.connect(self.on_cell_changed)
        self.drilling_combo.currentIndexChanged.connect(self.on_drilling_changed)
        
        # 加载初始钻孔的试验数据
        self.load_existing_test_data()
    
    def setup_table_columns(self):
        """根据测试类型设置表格列"""
        # 基础列 - 删除地层代号和地层名称，将备注移到最后
        basic_columns = [
            "深度(m)"  # 只保留深度列，备注列将移到最后
        ]
        
        # 测试类型特定列
        test_specific_columns = {
            'standard_penetration': ["一阵击击数(击)", "贯入量(cm)", "30cm击数(击)", "杆长(m)", "杆长校正系数", "修正N值(击)"],
            'dynamic_penetration': ["一阵击击数(击)", "贯入量(cm)", "10cm击数(击)", "杆长(m)", "杆长校正系数", "修正击数(击)"],
            'vane_shear': ["原状土剪切强度(kPa)", "重塑土剪切强度(kPa)", "剪切速率(°/min)", "灵敏度"],
            'load_test': ["荷载(kPa)", "沉降量(mm)", "回弹量(mm)"],
            'wave_velocity': ["压缩波速 Vp(m/s)", "剪切波速 Vs(m/s)", "动弹模计算值(MPa)"],
            'pressuremeter': ["临塑压力(kPa)", "极限压力(kPa)", "压力-体积变化曲线数据"],
            'permeability': ["渗透系数 k(cm/s)", "试验水头(m)", "测试段长度(m)"],
            'static_cone': ["锥头阻力 qc(MPa)", "侧壁摩阻力 fs(kPa)", "摩阻比 Rf(%)", "孔隙水压力 u(kPa)"]
        }
        
        # 合并列 - 将备注列移到最后
        columns = basic_columns + test_specific_columns.get(self.test_type, []) + ["备注"]
        
        # 设置表格列
        self.test_table.setColumnCount(len(columns))
        self.test_table.setHorizontalHeaderLabels(columns)
    
    def add_row(self):
        """添加一行数据"""
        row = self.test_table.rowCount()
        self.test_table.insertRow(row)
        
        # 设置默认深度
        if row == 0:
            default_depth = self.start_depth_spin.value()
        else:
            # 获取上一行深度
            prev_depth_item = self.test_table.item(row-1, 0)
            if prev_depth_item:
                try:
                    prev_depth = float(prev_depth_item.text())
                    default_depth = prev_depth + self.depth_interval_spin.value()
                except:
                    default_depth = self.start_depth_spin.value() + row * self.depth_interval_spin.value()
            else:
                default_depth = self.start_depth_spin.value() + row * self.depth_interval_spin.value()
        
        # 设置深度单元格
        depth_item = QTableWidgetItem(f"{default_depth:.2f}")
        self.test_table.setItem(row, 0, depth_item)
        
        # 自动复制上一行数据（如果勾选）
        if self.auto_copy_check.isChecked() and row > 0:
            for col in range(1, self.test_table.columnCount()):
                prev_item = self.test_table.item(row-1, col)
                if prev_item:
                    self.test_table.setItem(row, col, QTableWidgetItem(prev_item.text()))
    
    def delete_row(self):
        """删除选中行"""
        selected_rows = self.test_table.selectionModel().selectedRows()
        if selected_rows:
            row = selected_rows[0].row()
            self.test_table.removeRow(row)
    
    def generate_rows(self):
        """批量生成行"""
        # 清空现有行
        self.test_table.setRowCount(0)
        
        # 生成行
        start_depth = self.start_depth_spin.value()
        interval = self.depth_interval_spin.value()
        
        # 生成20行数据（可根据需要调整）
        for i in range(20):
            self.add_row()
    
    def on_cell_changed(self, row, col):
        """单元格内容变化事件"""
        # 如果是深度列，自动更新下一行深度
        if col == 0 and row < self.test_table.rowCount() - 1:
            current_depth_item = self.test_table.item(row, 0)
            if current_depth_item:
                try:
                    current_depth = float(current_depth_item.text())
                    next_depth = current_depth + self.depth_interval_spin.value()
                    next_depth_item = QTableWidgetItem(f"{next_depth:.2f}")
                    self.test_table.setItem(row+1, 0, next_depth_item)
                except:
                    pass
    
    def import_csv(self):
        """导入CSV文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "导入CSV文件", "", "CSV Files (*.csv);;All Files (*)"
        )
        
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    reader = csv.reader(f)
                    rows = list(reader)
                    
                    # 清空现有数据
                    self.test_table.setRowCount(0)
                    
                    # 导入数据
                    for row_data in rows[1:]:  # 跳过表头
                        if row_data:
                            row = self.test_table.rowCount()
                            self.test_table.insertRow(row)
                            for col, value in enumerate(row_data):
                                if col < self.test_table.columnCount():
                                    self.test_table.setItem(row, col, QTableWidgetItem(value))
                
                QMessageBox.information(self, "成功", "CSV文件导入成功")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"导入CSV文件失败: {str(e)}")
    
    def export_csv(self):
        """导出CSV文件"""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "导出CSV文件", "", "CSV Files (*.csv);;All Files (*)"
        )
        
        if file_path:
            try:
                with open(file_path, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    
                    # 写入表头
                    headers = [self.test_table.horizontalHeaderItem(col).text() 
                              for col in range(self.test_table.columnCount())]
                    writer.writerow(headers)
                    
                    # 写入数据
                    for row in range(self.test_table.rowCount()):
                        row_data = []
                        for col in range(self.test_table.columnCount()):
                            item = self.test_table.item(row, col)
                            row_data.append(item.text() if item else "")
                        writer.writerow(row_data)
                
                QMessageBox.information(self, "成功", "CSV文件导出成功")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"导出CSV文件失败: {str(e)}")
    
    def save_data(self):
        """保存数据到数据库"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 获取当前选择的钻孔ID
            drilling_point_id = self.drilling_combo.currentData()
            if not drilling_point_id:
                QMessageBox.warning(self, "警告", "请选择钻孔")
                return
            
            # 获取测试日期
            test_date = self.test_date_edit.date().toString("yyyy-MM-dd")
            
            # 遍历表格行
            saved_count = 0
            for row in range(self.test_table.rowCount()):
                # 获取深度
                depth_item = self.test_table.item(row, 0)
                if not depth_item or not depth_item.text():
                    continue
                
                try:
                    depth = float(depth_item.text())
                except:
                    continue
                
                # 根据深度查询地层信息
                stratum_code, stratum_name = self.get_stratum_info_by_depth(cursor, drilling_point_id, depth)
                
                # 获取备注（现在备注列在最后）
                notes = self.test_table.item(row, self.test_table.columnCount() - 1).text() if self.test_table.item(row, self.test_table.columnCount() - 1) else ""
                
                # 根据测试类型获取特定字段
                test_data = self.get_test_specific_data(row)
                
                # 保存到数据库
                self.save_test_data(cursor, drilling_point_id, depth, stratum_code, stratum_name, test_date, notes, test_data)
                saved_count += 1
            
            conn.commit()
            conn.close()
            
            QMessageBox.information(self, "成功", f"成功保存 {saved_count} 条测试数据")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存数据失败: {str(e)}")
    
    def get_test_specific_data(self, row):
        """获取测试类型特定数据"""
        data = {}
        
        # 获取整行数据，提高效率
        row_data = []
        # 从第1列开始（深度列之后），到倒数第1列结束（备注列之前）
        for col in range(1, self.test_table.columnCount() - 1):
            item = self.test_table.item(row, col)
            text = item.text() if item else ""
            # 如果文本为空，使用默认值0
            row_data.append(text if text.strip() else "0")
        
        # 使用索引访问已获取的行数据，避免重复调用item()方法
        if self.test_type == 'standard_penetration':
            # 标准贯入试验数据
            data['blow_count'] = row_data[0]  # 一阵击击数
            data['penetration'] = row_data[1]  # 贯入量
            data['n_per_30cm'] = row_data[2]  # 30cm击数
            data['rod_length'] = row_data[3]  # 杆长
            data['rod_correction'] = row_data[4]  # 杆长校正系数
            data['corrected_n'] = row_data[5]  # 修正N值
        elif self.test_type == 'dynamic_penetration':
            # 动力触探试验数据
            data['blow_count'] = row_data[0]  # 一阵击击数
            data['penetration'] = row_data[1]  # 贯入量
            data['n_per_10cm'] = row_data[2]  # 10cm击数
            data['rod_length'] = row_data[3]  # 杆长
            data['rod_correction'] = row_data[4]  # 杆长校正系数
            data['corrected_blow_count'] = row_data[5]  # 修正击数
            # 获取试验类型
            if self.test_type_combo:
                data['test_type'] = self.test_type_combo.currentText()
        elif self.test_type == 'vane_shear':
            # 十字板剪切试验数据
            data['peak_strength'] = row_data[0]  # 原状土剪切强度
            data['residual_strength'] = row_data[1]  # 重塑土剪切强度
            data['shear_rate'] = row_data[2]  # 剪切速率
            data['sensitivity'] = row_data[3]  # 灵敏度
        elif self.test_type == 'load_test':
            # 载荷试验数据
            data['load'] = row_data[0]  # 载荷
            data['settlement'] = row_data[1]  # 沉降量
            data['rebound'] = row_data[2]  # 回弹量
        elif self.test_type == 'wave_velocity':
            # 波速试验数据
            data['vp'] = row_data[0]  # 压缩波速Vp
            data['vs'] = row_data[1]  # 剪切波速Vs
            data['dynamic_modulus'] = row_data[2]  # 动弹模计算值
        elif self.test_type == 'pressuremeter':
            # 旁压试验数据
            data['临塑压力'] = row_data[0]  # 临塑压力
            data['limit_pressure'] = row_data[1]  # 极限压力
            data['curve_data'] = row_data[2]  # 压力-体积变化曲线数据
        elif self.test_type == 'permeability':
            # 渗透试验数据
            data['k'] = row_data[0]  # 渗透系数
            data['head'] = row_data[1]  # 试验水头
            data['test_length'] = row_data[2]  # 测试段长度
        elif self.test_type == 'static_cone':
            # 静力触探试验数据
            data['cone_resistance'] = row_data[0]  # 锥头阻力qc
            data['side_resistance'] = row_data[1]  # 侧壁摩阻力fs
            data['friction_ratio'] = row_data[2]  # 摩阻比Rf
            data['pore_pressure'] = row_data[3]  # 孔隙水压力u
        
        return data
    
    def get_stratum_info_by_depth(self, cursor, drilling_point_id, depth):
        """根据深度查询地层信息"""
        try:
            # 查询该深度对应的地层
            cursor.execute('''
                SELECT stratum_code, stratum_name 
                FROM drilling_strata 
                WHERE drilling_point_id = ? AND top_depth <= ? AND bottom_depth > ?
                LIMIT 1
            ''', (drilling_point_id, depth, depth))
            result = cursor.fetchone()
            
            if result:
                return result[0], result[1]
            else:
                # 如果没有找到对应的地层，返回空值
                return "", ""
        except Exception as e:
            print(f"[DEBUG] 查询地层信息失败: {str(e)}")
            return "", ""
    
    def save_test_data(self, cursor, drilling_point_id, depth, stratum_code, stratum_name, test_date, notes, test_data):
        """保存测试数据到数据库"""
        if self.test_type == 'standard_penetration':
            # 标准贯入试验
            # 将字符串转换为数值类型
            blow_count = float(test_data.get('blow_count', 0))
            penetration = float(test_data.get('penetration', 0))
            n_per_30cm = float(test_data.get('n_per_30cm', 0))
            rod_length = float(test_data.get('rod_length', 0))
            rod_correction = float(test_data.get('rod_correction', 1.0))
            corrected_n = float(test_data.get('corrected_n', 0))
            
            cursor.execute('''
                INSERT INTO standard_penetration_tests 
                (drilling_point_id, test_depth, blow_count, penetration, n_per_30cm, rod_length, rod_length_correction, corrected_n, stratum_code, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
            ''', (drilling_point_id, depth, 
                  blow_count, penetration, n_per_30cm, rod_length, rod_correction, corrected_n, 
                  stratum_code))
        elif self.test_type == 'dynamic_penetration':
            # 动力触探试验
            # 根据试验类型设置对应的N值字段
            test_type_text = test_data.get('test_type', '轻型(N10)')
            n_per_10cm = float(test_data.get('n_per_10cm', 0))
            rod_length = float(test_data.get('rod_length', 0))
            
            # 根据试验类型设置对应的N值
            n10_value = 0
            n635_value = 0
            n120_value = 0
            
            if test_type_text == '轻型(N10)':
                n10_value = n_per_10cm
            elif test_type_text == '重型(N63.5)':
                n635_value = n_per_10cm
            else:  # 超重型(N120)
                n120_value = n_per_10cm
            
            cursor.execute('''
                INSERT INTO dynamic_penetration_tests 
                (drilling_point_id, test_depth, n10_value, n635_value, n120_value, 
                 rod_length, test_type, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))
            ''', (drilling_point_id, depth, 
                  n10_value, n635_value, n120_value, 
                  rod_length, test_type_text))
        elif self.test_type == 'vane_shear':
            # 十字板剪切试验
            # 将字符串转换为数值类型
            peak_strength = float(test_data.get('peak_strength', 0))
            residual_strength = float(test_data.get('residual_strength', 0))
            sensitivity = float(test_data.get('sensitivity', 1.0))
            shear_rate = float(test_data.get('shear_rate', 0.0))
            
            cursor.execute('''
                INSERT INTO vane_shear_tests 
                (drilling_point_id, test_depth, undisturbed_shear_strength, remolded_shear_strength, sensitivity, shear_rate, created_at)
                VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
            ''', (drilling_point_id, depth, 
                  peak_strength, residual_strength, 
                  sensitivity, shear_rate))
        elif self.test_type == 'load_test':
            # 载荷试验
            # 将字符串转换为数值类型
            load_value = float(test_data.get('load', 0))
            rebound_value = float(test_data.get('rebound', 0))
            
            cursor.execute('''
                INSERT INTO load_tests 
                (project_id, drilling_point_id, test_depth, plate_area, ultimate_load, proportional_limit, rebound, load_settlement_data, test_date, notes, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'))
            ''', (self.project_id, drilling_point_id, depth, 
                  1.0, load_value, load_value * 0.5, 
                  rebound_value, '', test_date, notes))
        elif self.test_type == 'wave_velocity':
            # 波速试验
            # 将字符串转换为数值类型
            vp_value = float(test_data.get('vp', 0))
            vs_value = float(test_data.get('vs', 0))
            dynamic_modulus_value = float(test_data.get('dynamic_modulus', 0))
            
            cursor.execute('''
                INSERT INTO wave_velocity_tests 
                (drilling_point_id, test_method, test_depth, compression_wave_velocity, shear_wave_velocity, dynamic_modulus, created_at)
                VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
            ''', (drilling_point_id, 
                  '跨孔', depth, vp_value, vs_value, 
                  dynamic_modulus_value))
        elif self.test_type == 'pressuremeter':
            # 旁压试验
            # 将字符串转换为数值类型
            creep_pressure = float(test_data.get('临塑压力', 0))
            limit_pressure = float(test_data.get('limit_pressure', 0))
            
            cursor.execute('''
                INSERT INTO pressuremeter_tests 
                (drilling_point_id, pressuremeter_diameter, test_depth, creep_pressure, limit_pressure, created_at)
                VALUES (?, ?, ?, ?, ?, datetime('now'))
            ''', (drilling_point_id, 
                  50, depth, creep_pressure, 
                  limit_pressure))
        elif self.test_type == 'permeability':
            # 渗透试验
            # 将字符串转换为数值类型
            permeability_coefficient = float(test_data.get('k', 0))
            test_head = float(test_data.get('head', 0))
            test_section_length = float(test_data.get('test_length', 0))
            
            cursor.execute('''
                INSERT INTO permeability_tests 
                (drilling_point_id, test_type, permeability_coefficient, test_head, test_section_length, created_at)
                VALUES (?, ?, ?, ?, ?, datetime('now'))
            ''', (drilling_point_id, 
                  '抽水', permeability_coefficient, 
                  test_head, test_section_length))
        elif self.test_type == 'static_cone':
            # 静力触探试验
            # 将字符串转换为数值类型
            qc_value = float(test_data.get('cone_resistance', 0))
            fs_value = float(test_data.get('side_resistance', 0))
            rf_value = float(test_data.get('friction_ratio', 0))
            pore_pressure_value = float(test_data.get('pore_pressure', 0))
            
            cursor.execute('''
                INSERT INTO static_cone_tests 
                (drilling_point_id, test_depth, qc, fs, rf, pore_pressure, test_date, notes, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'))
            ''', (drilling_point_id, depth, 
                  qc_value, fs_value, 
                  rf_value, pore_pressure_value, 
                  test_date, notes))
        
        # 不再保存到in_situ_test_data表，只使用专门的测试表
    
    def on_drilling_changed(self, index):
        """钻孔选择变化事件"""
        self.load_existing_test_data()
    
    def load_existing_test_data(self):
        """加载现有试验数据"""
        # 清空现有表格数据
        self.test_table.setRowCount(0)
        
        # 获取当前选择的钻孔ID
        drilling_point_id = self.drilling_combo.currentData()
        if not drilling_point_id:
            return
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            if self.test_type == 'standard_penetration':
                # 查询标准贯入试验数据
                cursor.execute('''
                    SELECT test_depth, blow_count, penetration, n_per_30cm, rod_length, rod_length_correction, corrected_n
                    FROM standard_penetration_tests 
                    WHERE drilling_point_id = ?
                    ORDER BY test_depth ASC
                ''', (drilling_point_id,))
                
                rows = cursor.fetchall()
                for row_data in rows:
                    row = self.test_table.rowCount()
                    self.test_table.insertRow(row)
                    
                    # 深度(m)
                    self.test_table.setItem(row, 0, QTableWidgetItem(f"{row_data[0]:.2f}"))
                    # 一阵击击数(击)
                    self.test_table.setItem(row, 1, QTableWidgetItem(str(row_data[1])))
                    # 贯入量(cm)
                    self.test_table.setItem(row, 2, QTableWidgetItem(str(row_data[2])))
                    # 30cm击数(击)
                    self.test_table.setItem(row, 3, QTableWidgetItem(str(row_data[3])))
                    # 杆长(m)
                    self.test_table.setItem(row, 4, QTableWidgetItem(str(row_data[4])))
                    # 杆长校正系数
                    self.test_table.setItem(row, 5, QTableWidgetItem(str(row_data[5])))
                    # 修正N值(击)
                    self.test_table.setItem(row, 6, QTableWidgetItem(str(row_data[6])))
                    # 备注
                    self.test_table.setItem(row, 7, QTableWidgetItem(""))
            
            elif self.test_type == 'dynamic_penetration':
                # 查询动力触探试验数据
                cursor.execute('''
                    SELECT test_depth, n10_value, n635_value, n120_value, rod_length
                    FROM dynamic_penetration_tests 
                    WHERE drilling_point_id = ?
                    ORDER BY test_depth ASC
                ''', (drilling_point_id,))
                
                rows = cursor.fetchall()
                for row_data in rows:
                    row = self.test_table.rowCount()
                    self.test_table.insertRow(row)
                    
                    # 深度(m)
                    self.test_table.setItem(row, 0, QTableWidgetItem(f"{row_data[0]:.2f}"))
                    # 一阵击击数(击) - 这里需要根据实际数据结构调整，暂时留空
                    self.test_table.setItem(row, 1, QTableWidgetItem(""))
                    # 贯入量(cm) - 这里需要根据实际数据结构调整，暂时留空
                    self.test_table.setItem(row, 2, QTableWidgetItem(""))
                    
                    # 根据试验类型设置10cm击数
                    test_type_text = self.test_type_combo.currentText() if self.test_type_combo else "轻型(N10)"
                    n_per_10cm = 0
                    if test_type_text == "轻型(N10)":
                        n_per_10cm = row_data[1]
                    elif test_type_text == "重型(N63.5)":
                        n_per_10cm = row_data[2]
                    else:  # 超重型(N120)
                        n_per_10cm = row_data[3]
                    
                    # 10cm击数(击)
                    self.test_table.setItem(row, 3, QTableWidgetItem(str(n_per_10cm)))
                    # 杆长(m)
                    self.test_table.setItem(row, 4, QTableWidgetItem(str(row_data[4])))
                    # 杆长校正系数
                    self.test_table.setItem(row, 5, QTableWidgetItem("1.0"))
                    # 修正击数(击)
                    self.test_table.setItem(row, 6, QTableWidgetItem(""))
                    # 备注
                    self.test_table.setItem(row, 7, QTableWidgetItem(""))
            
            elif self.test_type == 'vane_shear':
                # 查询十字板剪切试验数据
                cursor.execute('''
                    SELECT test_depth, shear_strength, remolded_strength, shear_rate, sensitivity
                    FROM vane_shear_tests 
                    WHERE drilling_point_id = ?
                    ORDER BY test_depth ASC
                ''', (drilling_point_id,))
                
                rows = cursor.fetchall()
                for row_data in rows:
                    row = self.test_table.rowCount()
                    self.test_table.insertRow(row)
                    
                    # 深度(m)
                    self.test_table.setItem(row, 0, QTableWidgetItem(f"{row_data[0]:.2f}"))
                    # 原状土剪切强度(kPa)
                    self.test_table.setItem(row, 1, QTableWidgetItem(str(row_data[1])))
                    # 重塑土剪切强度(kPa)
                    self.test_table.setItem(row, 2, QTableWidgetItem(str(row_data[2])))
                    # 剪切速率(°/min)
                    self.test_table.setItem(row, 3, QTableWidgetItem(str(row_data[3])))
                    # 灵敏度
                    self.test_table.setItem(row, 4, QTableWidgetItem(str(row_data[4])))
                    # 备注
                    self.test_table.setItem(row, 5, QTableWidgetItem(""))
            
            elif self.test_type == 'load_test':
                # 查询载荷试验数据
                cursor.execute('''
                    SELECT test_depth, ultimate_load, rebound, load_settlement_data
                    FROM load_tests 
                    WHERE drilling_point_id = ?
                    ORDER BY test_depth ASC
                ''', (drilling_point_id,))
                
                rows = cursor.fetchall()
                for row_data in rows:
                    row = self.test_table.rowCount()
                    self.test_table.insertRow(row)
                    
                    # 深度(m)
                    self.test_table.setItem(row, 0, QTableWidgetItem(f"{row_data[0]:.2f}"))
                    # 荷载(kPa)
                    self.test_table.setItem(row, 1, QTableWidgetItem(str(row_data[1])))
                    # 沉降量(mm)
                    self.test_table.setItem(row, 2, QTableWidgetItem(""))
                    # 回弹量(mm)
                    self.test_table.setItem(row, 3, QTableWidgetItem(str(row_data[2])))
                    # 备注
                    self.test_table.setItem(row, 4, QTableWidgetItem(""))
            
            elif self.test_type == 'wave_velocity':
                # 查询波速试验数据
                cursor.execute('''
                    SELECT test_depth, compression_wave_velocity, shear_wave_velocity, dynamic_modulus
                    FROM wave_velocity_tests 
                    WHERE drilling_point_id = ?
                    ORDER BY test_depth ASC
                ''', (drilling_point_id,))
                
                rows = cursor.fetchall()
                for row_data in rows:
                    row = self.test_table.rowCount()
                    self.test_table.insertRow(row)
                    
                    # 深度(m)
                    self.test_table.setItem(row, 0, QTableWidgetItem(f"{row_data[0]:.2f}"))
                    # 压缩波速 Vp(m/s)
                    self.test_table.setItem(row, 1, QTableWidgetItem(str(row_data[1])))
                    # 剪切波速 Vs(m/s)
                    self.test_table.setItem(row, 2, QTableWidgetItem(str(row_data[2])))
                    # 动弹模计算值(MPa)
                    self.test_table.setItem(row, 3, QTableWidgetItem(str(row_data[3])))
                    # 备注
                    self.test_table.setItem(row, 4, QTableWidgetItem(""))
            
            elif self.test_type == 'pressuremeter':
                # 查询旁压试验数据
                cursor.execute('''
                    SELECT test_depth, creep_pressure, limit_pressure, curve_data
                    FROM pressuremeter_tests 
                    WHERE drilling_point_id = ?
                    ORDER BY test_depth ASC
                ''', (drilling_point_id,))
                
                rows = cursor.fetchall()
                for row_data in rows:
                    row = self.test_table.rowCount()
                    self.test_table.insertRow(row)
                    
                    # 深度(m)
                    self.test_table.setItem(row, 0, QTableWidgetItem(f"{row_data[0]:.2f}"))
                    # 临塑压力(kPa)
                    self.test_table.setItem(row, 1, QTableWidgetItem(str(row_data[1])))
                    # 极限压力(kPa)
                    self.test_table.setItem(row, 2, QTableWidgetItem(str(row_data[2])))
                    # 压力-体积变化曲线数据
                    self.test_table.setItem(row, 3, QTableWidgetItem(str(row_data[3])))
                    # 备注
                    self.test_table.setItem(row, 4, QTableWidgetItem(""))
            
            elif self.test_type == 'permeability':
                # 查询渗透试验数据
                cursor.execute('''
                    SELECT test_depth, permeability_coefficient, test_head, test_section_length
                    FROM permeability_tests 
                    WHERE drilling_point_id = ?
                    ORDER BY test_depth ASC
                ''', (drilling_point_id,))
                
                rows = cursor.fetchall()
                for row_data in rows:
                    row = self.test_table.rowCount()
                    self.test_table.insertRow(row)
                    
                    # 深度(m)
                    self.test_table.setItem(row, 0, QTableWidgetItem(f"{row_data[0]:.2f}"))
                    # 渗透系数 k(cm/s)
                    self.test_table.setItem(row, 1, QTableWidgetItem(str(row_data[1])))
                    # 试验水头(m)
                    self.test_table.setItem(row, 2, QTableWidgetItem(str(row_data[2])))
                    # 测试段长度(m)
                    self.test_table.setItem(row, 3, QTableWidgetItem(str(row_data[3])))
                    # 备注
                    self.test_table.setItem(row, 4, QTableWidgetItem(""))
            
            elif self.test_type == 'static_cone':
                # 查询静力触探试验数据
                cursor.execute('''
                    SELECT test_depth, qc, fs, rf, pore_pressure
                    FROM static_cone_tests 
                    WHERE drilling_point_id = ?
                    ORDER BY test_depth ASC
                ''', (drilling_point_id,))
                
                rows = cursor.fetchall()
                for row_data in rows:
                    row = self.test_table.rowCount()
                    self.test_table.insertRow(row)
                    
                    # 深度(m)
                    self.test_table.setItem(row, 0, QTableWidgetItem(f"{row_data[0]:.2f}"))
                    # 锥头阻力 qc(MPa)
                    self.test_table.setItem(row, 1, QTableWidgetItem(str(row_data[1])))
                    # 侧壁摩阻力 fs(kPa)
                    self.test_table.setItem(row, 2, QTableWidgetItem(str(row_data[2])))
                    # 摩阻比 Rf(%)
                    self.test_table.setItem(row, 3, QTableWidgetItem(str(row_data[3])))
                    # 孔隙水压力 u(kPa)
                    self.test_table.setItem(row, 4, QTableWidgetItem(str(row_data[4])))
                    # 备注
                    self.test_table.setItem(row, 5, QTableWidgetItem(""))
            
            conn.close()
            
            # 如果没有数据，添加一行空数据
            if self.test_table.rowCount() == 0:
                self.add_row()
        
        except Exception as e:
            print(f"[DEBUG] 加载现有试验数据失败: {str(e)}")
            # 如果加载失败，添加一行空数据
            self.add_row()
    

