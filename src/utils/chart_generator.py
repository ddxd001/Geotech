#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
试验曲线绘制工具类
实现各种试验曲线的绘制功能
"""

import os
import logging
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.ticker import LogLocator, LogFormatter
from typing import Dict, List, Any, Optional, Tuple

logger = logging.getLogger('chart_generator')


class ChartGenerator:
    """试验曲线绘制工具类"""
    
    def __init__(self):
        """初始化图表生成器"""
        self.figures = {}
        self.canvases = {}
    
    def create_grain_size_curve(self, grain_data: Dict[str, Any], 
                              title: str = "颗粒粒径累计曲线") -> Figure:
        """
        创建颗粒粒径累计曲线（对数坐标）
        
        Args:
            grain_data: 颗粒分析数据
            title: 图表标题
            
        Returns:
            matplotlib Figure对象
        """
        try:
            fig = Figure(figsize=(10, 8))
            ax = fig.add_subplot(111)
            
            # 设置对数坐标
            ax.set_xscale('log')
            
            # 获取粒径和累计百分比数据
            diameters = grain_data.get('diameters', [])
            cumulative_percentages = grain_data.get('cumulative_percentages', [])
            
            if diameters and cumulative_percentages:
                # 绘制曲线
                ax.plot(diameters, cumulative_percentages, 'b-', linewidth=2, marker='o', markersize=4)
                
                # 设置坐标轴标签
                ax.set_xlabel('粒径 (mm)', fontsize=12)
                ax.set_ylabel('累计百分比 (%)', fontsize=12)
                ax.set_title(title, fontsize=14, fontweight='bold')
                
                # 设置网格
                ax.grid(True, which='both', linestyle='--', alpha=0.7)
                
                # 设置x轴刻度
                ax.xaxis.set_major_locator(LogLocator(base=10.0, numticks=12))
                ax.xaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=12))
                ax.xaxis.set_major_formatter(LogFormatter())
                
                # 设置y轴范围
                ax.set_ylim(0, 100)
                
                # 添加有效粒径标注
                d10 = grain_data.get('d10')
                d30 = grain_data.get('d30')
                d60 = grain_data.get('d60')
                
                if d10:
                    ax.axvline(x=d10, color='r', linestyle='--', alpha=0.7, label=f'd10={d10:.3f}mm')
                if d30:
                    ax.axvline(x=d30, color='g', linestyle='--', alpha=0.7, label=f'd30={d30:.3f}mm')
                if d60:
                    ax.axvline(x=d60, color='m', linestyle='--', alpha=0.7, label=f'd60={d60:.3f}mm')
                
                # 添加图例
                ax.legend()
                
                # 添加不均匀系数和曲率系数
                cu = grain_data.get('cu')
                cc = grain_data.get('cc')
                
                if cu and cc:
                    textstr = f'Cu={cu:.2f}\nCc={cc:.2f}'
                    props = dict(boxstyle='round', facecolor='wheat', alpha=0.5)
                    ax.text(0.05, 0.95, textstr, transform=ax.transAxes, fontsize=10,
                           verticalalignment='top', bbox=props)
            
            return fig
            
        except Exception as e:
            logger.error(f"创建颗粒粒径累计曲线失败: {str(e)}")
            return self._create_empty_figure(title)
    
    def create_cpt_curves(self, cpt_data: Dict[str, Any], 
                         title: str = "静力触探曲线") -> Figure:
        """
        创建静力触探 qc-fs-depth 三曲线
        
        Args:
            cpt_data: 静力触探数据
            title: 图表标题
            
        Returns:
            matplotlib Figure对象
        """
        try:
            fig = Figure(figsize=(12, 10))
            
            # 创建三个子图
            ax1 = fig.add_subplot(131)  # qc-depth
            ax2 = fig.add_subplot(132)  # fs-depth
            ax3 = fig.add_subplot(133)  # Rf-depth
            
            # 获取数据
            depths = cpt_data.get('depths', [])
            qc_values = cpt_data.get('qc_values', [])
            fs_values = cpt_data.get('fs_values', [])
            
            if depths and qc_values and fs_values:
                # 计算摩阻比 Rf = fs/qc * 100
                rf_values = []
                for i in range(min(len(qc_values), len(fs_values))):
                    if qc_values[i] > 0:
                        rf_values.append(fs_values[i] / qc_values[i] * 100)
                    else:
                        rf_values.append(0)
                
                # 绘制 qc-depth 曲线
                ax1.plot(qc_values, depths, 'b-', linewidth=1.5)
                ax1.set_xlabel('锥尖阻力 qc (MPa)')
                ax1.set_ylabel('深度 (m)')
                ax1.set_title('锥尖阻力曲线')
                ax1.grid(True, linestyle='--', alpha=0.7)
                ax1.invert_yaxis()  # 深度向下为正
                
                # 绘制 fs-depth 曲线
                ax2.plot(fs_values, depths, 'r-', linewidth=1.5)
                ax2.set_xlabel('侧壁摩阻力 fs (kPa)')
                ax2.set_ylabel('深度 (m)')
                ax2.set_title('侧壁摩阻力曲线')
                ax2.grid(True, linestyle='--', alpha=0.7)
                ax2.invert_yaxis()
                
                # 绘制 Rf-depth 曲线
                ax3.plot(rf_values, depths, 'g-', linewidth=1.5)
                ax3.set_xlabel('摩阻比 Rf (%)')
                ax3.set_ylabel('深度 (m)')
                ax3.set_title('摩阻比曲线')
                ax3.grid(True, linestyle='--', alpha=0.7)
                ax3.invert_yaxis()
                
                # 设置整体标题
                fig.suptitle(title, fontsize=14, fontweight='bold')
                
                # 调整子图间距
                fig.tight_layout(rect=[0, 0, 1, 0.95])
            
            return fig
            
        except Exception as e:
            logger.error(f"创建静力触探曲线失败: {str(e)}")
            return self._create_empty_figure(title)
    
    def create_consolidation_curves(self, consolidation_data: Dict[str, Any], 
                                  title: str = "固结试验曲线") -> Figure:
        """
        创建固结试验 e-p 曲线及 e-lgp 曲线
        
        Args:
            consolidation_data: 固结试验数据
            title: 图表标题
            
        Returns:
            matplotlib Figure对象
        """
        try:
            fig = Figure(figsize=(12, 6))
            
            # 创建两个子图
            ax1 = fig.add_subplot(121)  # e-p 曲线
            ax2 = fig.add_subplot(122)  # e-lgp 曲线
            
            # 获取数据
            pressures = consolidation_data.get('pressures', [])
            void_ratios = consolidation_data.get('void_ratios', [])
            
            if pressures and void_ratios:
                # 计算对数压力
                log_pressures = [np.log10(p) if p > 0 else 0 for p in pressures]
                
                # 绘制 e-p 曲线
                ax1.plot(pressures, void_ratios, 'bo-', linewidth=1.5, markersize=4)
                ax1.set_xlabel('压力 p (kPa)')
                ax1.set_ylabel('孔隙比 e')
                ax1.set_title('e-p 曲线')
                ax1.grid(True, linestyle='--', alpha=0.7)
                
                # 计算压缩系数 av
                if len(pressures) >= 2:
                    p1, p2 = pressures[0], pressures[1]
                    e1, e2 = void_ratios[0], void_ratios[1]
                    av = (e1 - e2) / (p2 - p1) if p2 != p1 else 0
                    
                    # 标注压缩系数
                    ax1.text(0.05, 0.95, f'av = {av:.4f} 1/kPa', 
                            transform=ax1.transAxes, fontsize=10,
                            bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.5))
                
                # 绘制 e-lgp 曲线
                ax2.plot(log_pressures, void_ratios, 'ro-', linewidth=1.5, markersize=4)
                ax2.set_xlabel('lg(p)')
                ax2.set_ylabel('孔隙比 e')
                ax2.set_title('e-lgp 曲线')
                ax2.grid(True, linestyle='--', alpha=0.7)
                
                # 计算先期固结压力 pc
                pc = self._calculate_preconsolidation_pressure(pressures, void_ratios)
                if pc:
                    log_pc = np.log10(pc)
                    # 找到对应的孔隙比
                    pc_void_ratio = self._interpolate_void_ratio(pressures, void_ratios, pc)
                    
                    # 标注先期固结压力
                    ax2.axvline(x=log_pc, color='g', linestyle='--', alpha=0.7)
                    ax2.text(log_pc, pc_void_ratio, f'pc={pc:.1f}kPa', 
                            fontsize=10, ha='center', va='bottom',
                            bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.5))
                
                # 设置整体标题
                fig.suptitle(title, fontsize=14, fontweight='bold')
                
                # 调整子图间距
                fig.tight_layout(rect=[0, 0, 1, 0.95])
            
            return fig
            
        except Exception as e:
            logger.error(f"创建固结试验曲线失败: {str(e)}")
            return self._create_empty_figure(title)
    
    def create_shear_test_curves(self, shear_data: Dict[str, Any], 
                               test_type: str = "三轴试验",
                               title: str = "抗剪强度试验曲线") -> Figure:
        """
        创建三轴/直剪试验应力-应变曲线及抗剪强度包线
        
        Args:
            shear_data: 剪切试验数据
            test_type: 试验类型（三轴试验/直剪试验）
            title: 图表标题
            
        Returns:
            matplotlib Figure对象
        """
        try:
            fig = Figure(figsize=(12, 6))
            
            # 创建两个子图
            ax1 = fig.add_subplot(121)  # 应力-应变曲线
            ax2 = fig.add_subplot(122)  # 抗剪强度包线
            
            # 获取数据
            confining_pressures = shear_data.get('confining_pressures', [])
            stress_strain_curves = shear_data.get('stress_strain_curves', [])
            
            if confining_pressures and stress_strain_curves:
                # 绘制应力-应变曲线
                colors = ['b', 'r', 'g', 'm', 'c', 'y']
                for i, (confining_pressure, curve) in enumerate(zip(confining_pressures, stress_strain_curves)):
                    strains = curve.get('strains', [])
                    stresses = curve.get('stresses', [])
                    
                    if strains and stresses:
                        color = colors[i % len(colors)]
                        ax1.plot(strains, stresses, f'{color}o-', linewidth=1.5, 
                                markersize=3, label=f'σ3={confining_pressure}kPa')
                
                ax1.set_xlabel('轴向应变 ε (%)')
                ax1.set_ylabel('偏应力 (σ1-σ3) (kPa)')
                ax1.set_title(f'{test_type}应力-应变曲线')
                ax1.grid(True, linestyle='--', alpha=0.7)
                ax1.legend()
                
                # 计算抗剪强度参数
                shear_strength_params = self._calculate_shear_strength_params(confining_pressures, stress_strain_curves)
                
                if shear_strength_params:
                    cohesion = shear_strength_params.get('cohesion', 0)
                    friction_angle = shear_strength_params.get('friction_angle', 0)
                    
                    # 绘制抗剪强度包线
                    normal_stresses = []
                    shear_stresses = []
                    
                    for i, (confining_pressure, curve) in enumerate(zip(confining_pressures, stress_strain_curves)):
                        peak_stress = max(curve.get('stresses', [0]))
                        normal_stress = confining_pressure + peak_stress / 2
                        shear_stress = peak_stress / 2
                        
                        normal_stresses.append(normal_stress)
                        shear_stresses.append(shear_stress)
                        
                        ax2.plot(normal_stress, shear_stress, 'bo', markersize=6)
                    
                    # 绘制包线
                    if len(normal_stresses) >= 2:
                        x_fit = np.linspace(min(normal_stresses), max(normal_stresses), 100)
                        y_fit = cohesion + x_fit * np.tan(np.radians(friction_angle))
                        ax2.plot(x_fit, y_fit, 'r-', linewidth=2, label=f'c={cohesion:.1f}kPa, φ={friction_angle:.1f}°')
                    
                    ax2.set_xlabel('法向应力 σ (kPa)')
                    ax2.set_ylabel('剪应力 τ (kPa)')
                    ax2.set_title('抗剪强度包线')
                    ax2.grid(True, linestyle='--', alpha=0.7)
                    ax2.legend()
                    
                    # 标注抗剪强度参数
                    ax2.text(0.05, 0.95, f'c = {cohesion:.1f} kPa\nφ = {friction_angle:.1f}°', 
                            transform=ax2.transAxes, fontsize=10,
                            bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.5))
                
                # 设置整体标题
                fig.suptitle(title, fontsize=14, fontweight='bold')
                
                # 调整子图间距
                fig.tight_layout(rect=[0, 0, 1, 0.95])
            
            return fig
            
        except Exception as e:
            logger.error(f"创建剪切试验曲线失败: {str(e)}")
            return self._create_empty_figure(title)
    
    def _calculate_preconsolidation_pressure(self, pressures: List[float], 
                                          void_ratios: List[float]) -> Optional[float]:
        """计算先期固结压力 pc"""
        try:
            if len(pressures) < 3:
                return None
            
            # 使用Casagrande方法计算pc
            # 找到曲率最大点
            max_curvature_index = 0
            max_curvature = 0
            
            for i in range(1, len(pressures) - 1):
                # 计算曲率
                curvature = self._calculate_curvature(pressures[i-1:i+2], void_ratios[i-1:i+2])
                if curvature > max_curvature:
                    max_curvature = curvature
                    max_curvature_index = i
            
            return pressures[max_curvature_index]
            
        except Exception as e:
            logger.error(f"计算先期固结压力失败: {str(e)}")
            return None
    
    def _calculate_curvature(self, x: List[float], y: List[float]) -> float:
        """计算三点曲率"""
        if len(x) != 3 or len(y) != 3:
            return 0
        
        # 使用三点法计算曲率
        h1 = x[1] - x[0]
        h2 = x[2] - x[1]
        
        if h1 == 0 or h2 == 0:
            return 0
        
        delta1 = (y[1] - y[0]) / h1
        delta2 = (y[2] - y[1]) / h2
        
        curvature = 2 * (delta2 - delta1) / (h1 + h2)
        return abs(curvature)
    
    def _interpolate_void_ratio(self, pressures: List[float], 
                              void_ratios: List[float], 
                              target_pressure: float) -> float:
        """插值计算指定压力下的孔隙比"""
        for i in range(len(pressures) - 1):
            if pressures[i] <= target_pressure <= pressures[i + 1]:
                # 线性插值
                ratio = (target_pressure - pressures[i]) / (pressures[i + 1] - pressures[i])
                return void_ratios[i] + ratio * (void_ratios[i + 1] - void_ratios[i])
        
        return void_ratios[-1] if target_pressure > pressures[-1] else void_ratios[0]
    
    def _calculate_shear_strength_params(self, confining_pressures: List[float], 
                                       stress_strain_curves: List[Dict[str, List[float]]]) -> Dict[str, float]:
        """计算抗剪强度参数（c, φ）"""
        try:
            if len(confining_pressures) < 2:
                return {'cohesion': 0, 'friction_angle': 0}
            
            # 收集峰值应力点
            normal_stresses = []
            shear_stresses = []
            
            for confining_pressure, curve in zip(confining_pressures, stress_strain_curves):
                peak_stress = max(curve.get('stresses', [0]))
                normal_stress = confining_pressure + peak_stress / 2
                shear_stress = peak_stress / 2
                
                normal_stresses.append(normal_stress)
                shear_stresses.append(shear_stress)
            
            # 线性回归计算c和φ
            if len(normal_stresses) >= 2:
                x = np.array(normal_stresses)
                y = np.array(shear_stresses)
                
                # 最小二乘法拟合
                A = np.vstack([x, np.ones(len(x))]).T
                m, c = np.linalg.lstsq(A, y, rcond=None)[0]
                
                # 计算摩擦角 φ = arctan(m)
                friction_angle = np.degrees(np.arctan(m))
                cohesion = c
                
                return {
                    'cohesion': max(0, cohesion),  # 内聚力不能为负
                    'friction_angle': max(0, friction_angle)  # 摩擦角不能为负
                }
            
            return {'cohesion': 0, 'friction_angle': 0}
            
        except Exception as e:
            logger.error(f"计算抗剪强度参数失败: {str(e)}")
            return {'cohesion': 0, 'friction_angle': 0}
    
    def create_triaxial_test_curves(self, triaxial_data: Dict[str, Any], 
                                  title: str = "三轴压缩试验曲线") -> Figure:
        """
        创建三轴压缩试验曲线
        
        Args:
            triaxial_data: 三轴试验数据
            title: 图表标题
            
        Returns:
            matplotlib Figure对象
        """
        try:
            fig = Figure(figsize=(12, 8))
            
            # 创建2x2的子图布局
            ax1 = fig.add_subplot(221)  # 应力-应变曲线
            ax2 = fig.add_subplot(222)  # 体变-应变曲线
            ax3 = fig.add_subplot(223)  # 孔压-应变曲线
            ax4 = fig.add_subplot(224)  # 应力路径
            
            # 获取试验数据
            strains = triaxial_data.get('strains', [])  # 轴向应变
            stresses = triaxial_data.get('stresses', [])  # 偏应力
            volume_changes = triaxial_data.get('volume_changes', [])  # 体变
            pore_pressures = triaxial_data.get('pore_pressures', [])  # 孔压
            confining_stress = triaxial_data.get('confining_stress', 0)  # 围压
            
            if strains and stresses:
                # 1. 应力-应变曲线
                ax1.plot(strains, stresses, 'b-', linewidth=2, marker='o', markersize=3)
                ax1.set_xlabel('轴向应变 ε (%)')
                ax1.set_ylabel('偏应力 q (kPa)')
                ax1.set_title('应力-应变关系')
                ax1.grid(True, linestyle='--', alpha=0.7)
                
                # 标注最大值
                max_stress_idx = np.argmax(stresses)
                ax1.axhline(y=stresses[max_stress_idx], color='r', linestyle='--', alpha=0.7)
                ax1.text(strains[max_stress_idx], stresses[max_stress_idx], 
                        f'max: {stresses[max_stress_idx]:.1f}kPa', 
                        ha='left', va='bottom')
                
                # 2. 体变-应变曲线
                if volume_changes:
                    ax2.plot(strains, volume_changes, 'g-', linewidth=2, marker='s', markersize=3)
                    ax2.set_xlabel('轴向应变 ε (%)')
                    ax2.set_ylabel('体积应变 εv (%)')
                    ax2.set_title('体积变化')
                    ax2.grid(True, linestyle='--', alpha=0.7)
                    ax2.axhline(y=0, color='k', linestyle='-', alpha=0.3)
                
                # 3. 孔压-应变曲线
                if pore_pressures:
                    ax3.plot(strains, pore_pressures, 'm-', linewidth=2, marker='^', markersize=3)
                    ax3.set_xlabel('轴向应变 ε (%)')
                    ax3.set_ylabel('孔隙水压力 u (kPa)')
                    ax3.set_title('孔隙水压力变化')
                    ax3.grid(True, linestyle='--', alpha=0.7)
                    ax3.axhline(y=0, color='k', linestyle='-', alpha=0.3)
                
                # 4. 应力路径
                if len(stresses) > 1 and len(pore_pressures) > 1:
                    # 计算有效应力
                    effective_stresses = [s - u for s, u in zip(stresses, pore_pressures)]
                    p_stresses = [(s + 2 * confining_stress) / 3 for s in stresses]  # 平均应力
                    
                    ax4.plot(p_stresses, effective_stresses, 'c-', linewidth=2, marker='d', markersize=3)
                    ax4.set_xlabel('平均应力 p (kPa)')
                    ax4.set_ylabel('偏应力 q (kPa)')
                    ax4.set_title('应力路径')
                    ax4.grid(True, linestyle='--', alpha=0.7)
                    
                    # 添加破坏线
                    if len(effective_stresses) > 0:
                        phi = triaxial_data.get('friction_angle', 30)  # 摩擦角
                        sin_phi = np.sin(np.radians(phi))
                        failure_line_p = np.linspace(0, max(p_stresses) * 1.2, 100)
                        failure_line_q = failure_line_p * sin_phi
                        ax4.plot(failure_line_p, failure_line_q, 'r--', alpha=0.7, 
                                label=f'破坏线 φ={phi}°')
                        ax4.legend()
            
            # 设置整体标题
            fig.suptitle(title, fontsize=14, fontweight='bold')
            
            # 调整子图间距
            fig.tight_layout(rect=[0, 0, 1, 0.95])
            
            return fig
            
        except Exception as e:
            logger.error(f"创建三轴压缩试验曲线失败: {str(e)}")
            return self._create_empty_figure(title)
    
    def create_load_settlement_curve(self, load_data: Dict[str, Any], 
                                   title: str = "载荷试验曲线") -> Figure:
        """
        创建载荷试验沉降曲线
        
        Args:
            load_data: 载荷试验数据
            title: 图表标题
            
        Returns:
            matplotlib Figure对象
        """
        try:
            fig = Figure(figsize=(12, 6))
            
            # 创建1x2的子图布局
            ax1 = fig.add_subplot(121)  # P-S曲线
            ax2 = fig.add_subplot(122)  # S-√t曲线
            
            # 获取试验数据
            pressures = load_data.get('pressures', [])  # 压力
            settlements = load_data.get('settlements', [])  # 沉降
            time_values = load_data.get('time_values', [])  # 时间值
            
            if pressures and settlements:
                # 1. P-S曲线
                ax1.plot(pressures, settlements, 'b-', linewidth=2, marker='o', markersize=4)
                ax1.set_xlabel('压力 P (kPa)', fontsize=12)
                ax1.set_ylabel('沉降 S (mm)', fontsize=12)
                ax1.set_title('压力-沉降曲线', fontsize=12)
                ax1.grid(True, linestyle='--', alpha=0.7)
                
                # 标注比例界限
                proportional_limit = load_data.get('proportional_limit')
                if proportional_limit:
                    limit_idx = next((i for i, p in enumerate(pressures) if p >= proportional_limit), None)
                    if limit_idx:
                        ax1.axvline(x=proportional_limit, color='r', linestyle='--', alpha=0.7, 
                                  label=f'比例界限: {proportional_limit}kPa')
                        ax1.legend()
                
                # 标注极限承载力
                ultimate_capacity = load_data.get('ultimate_capacity')
                if ultimate_capacity:
                    ax1.axhline(y=settlements[-1], color='g', linestyle='--', alpha=0.7, 
                              label=f'极限承载力: {ultimate_capacity}kPa')
                    ax1.legend()
                
                # 2. S-√t曲线（如果有时间数据）
                if time_values and len(time_values) == len(settlements):
                    sqrt_times = [np.sqrt(t) if t > 0 else 0 for t in time_values]
                    ax2.plot(sqrt_times, settlements, 'g-', linewidth=2, marker='s', markersize=3)
                    ax2.set_xlabel('√时间 (√min)', fontsize=12)
                    ax2.set_ylabel('沉降 S (mm)', fontsize=12)
                    ax2.set_title('沉降-√时间曲线', fontsize=12)
                    ax2.grid(True, linestyle='--', alpha=0.7)
                    
                    # 拟合直线段
                    if len(sqrt_times) > 3:
                        # 取中间部分进行线性拟合
                        mid_start = len(sqrt_times) // 4
                        mid_end = len(sqrt_times) * 3 // 4
                        
                        fit_times = sqrt_times[mid_start:mid_end]
                        fit_settlements = settlements[mid_start:mid_end]
                        
                        if fit_times and fit_settlements:
                            coeffs = np.polyfit(fit_times, fit_settlements, 1)
                            fit_line = np.polyval(coeffs, sqrt_times)
                            ax2.plot(sqrt_times, fit_line, 'r--', alpha=0.7, 
                                   label=f'拟合直线: y={coeffs[0]:.2f}x+{coeffs[1]:.2f}')
                            ax2.legend()
            
            # 设置整体标题
            fig.suptitle(title, fontsize=14, fontweight='bold')
            
            # 调整子图间距
            fig.tight_layout(rect=[0, 0, 1, 0.95])
            
            return fig
            
        except Exception as e:
            logger.error(f"创建载荷试验曲线失败: {str(e)}")
            return self._create_empty_figure(title)
    
    def create_permeability_curve(self, permeability_data: Dict[str, Any], 
                                  title: str = "渗透试验曲线") -> Figure:
        """
        创建渗透试验曲线
        
        Args:
            permeability_data: 渗透试验数据
            title: 图表标题
            
        Returns:
            matplotlib Figure对象
        """
        try:
            fig = Figure(figsize=(10, 6))
            
            # 创建子图布局
            ax1 = fig.add_subplot(121)  # 水头-时间曲线
            ax2 = fig.add_subplot(122)  # 渗透系数-水头曲线
            
            # 获取试验数据
            time_values = permeability_data.get('time_values', [])
            heads = permeability_data.get('heads', [])
            permeabilities = permeability_data.get('permeabilities', [])
            
            if time_values and heads:
                # 1. 水头-时间曲线
                ax1.plot(time_values, heads, 'b-', linewidth=2, marker='o', markersize=3)
                ax1.set_xlabel('时间 t (min)', fontsize=12)
                ax1.set_ylabel('水头 h (cm)', fontsize=12)
                ax1.set_title('水头变化曲线', fontsize=12)
                ax1.grid(True, linestyle='--', alpha=0.7)
                
                # 标注初始和最终水头
                if len(heads) > 0:
                    ax1.axhline(y=heads[0], color='g', linestyle='--', alpha=0.7, 
                              label=f'初始水头: {heads[0]:.1f}cm')
                    ax1.axhline(y=heads[-1], color='r', linestyle='--', alpha=0.7, 
                              label=f'最终水头: {heads[-1]:.1f}cm')
                    ax1.legend()
                
                # 2. 渗透系数变化
                if permeabilities and len(permeabilities) == len(heads):
                    ax2.plot(heads, permeabilities, 'r-', linewidth=2, marker='s', markersize=3)
                    ax2.set_xlabel('水头 h (cm)', fontsize=12)
                    ax2.set_ylabel('渗透系数 k (cm/s)', fontsize=12)
                    ax2.set_title('渗透系数变化', fontsize=12)
                    ax2.grid(True, linestyle='--', alpha=0.7)
                    
                    # 设置y轴为对数坐标
                    ax2.set_yscale('log')
                    
                    # 标注平均渗透系数
                    if permeabilities:
                        avg_k = np.mean([k for k in permeabilities if k > 0])
                        ax2.axhline(y=avg_k, color='m', linestyle='--', alpha=0.7, 
                                  label=f'平均渗透系数: {avg_k:.2e}cm/s')
                        ax2.legend()
            
            # 设置整体标题
            fig.suptitle(title, fontsize=14, fontweight='bold')
            
            # 调整子图间距
            fig.tight_layout(rect=[0, 0, 1, 0.95])
            
            return fig
            
        except Exception as e:
            logger.error(f"创建渗透试验曲线失败: {str(e)}")
            return self._create_empty_figure(title)
    
    def create_comprehensive_test_report(self, test_data: Dict[str, Any], 
                                       test_types: List[str] = None,
                                       title: str = "综合试验报告") -> Figure:
        """
        创建综合试验报告图表
        
        Args:
            test_data: 综合试验数据
            test_types: 要包含的试验类型列表
            title: 图表标题
            
        Returns:
            matplotlib Figure对象
        """
        try:
            if test_types is None:
                test_types = ['grain', 'cpt', 'consolidation', 'shear', 'triaxial']
            
            # 根据试验类型创建子图布局
            num_plots = len([t for t in test_types if test_data.get(t)])
            
            if num_plots == 0:
                return self._create_empty_figure(title)
            
            # 动态创建子图布局
            if num_plots == 1:
                fig, ax = plt.subplots(figsize=(10, 6))
                axes = [ax]
            elif num_plots == 2:
                fig, axes = plt.subplots(1, 2, figsize=(12, 6))
                axes = axes.flatten()
            elif num_plots <= 4:
                fig, axes = plt.subplots(2, 2, figsize=(12, 10))
                axes = axes.flatten()
            else:
                fig, axes = plt.subplots(3, 2, figsize=(15, 12))
                axes = axes.flatten()
            
            plot_idx = 0
            
            for test_type in test_types:
                if test_type == 'grain' and test_data.get('grain'):
                    # 颗粒分析曲线
                    grain_data = test_data['grain']
                    ax = axes[plot_idx]
                    
                    diameters = grain_data.get('diameters', [])
                    cumulative_percentages = grain_data.get('cumulative_percentages', [])
                    
                    if diameters and cumulative_percentages:
                        ax.set_xscale('log')
                        ax.plot(diameters, cumulative_percentages, 'b-', linewidth=2)
                        ax.set_xlabel('粒径 (mm)')
                        ax.set_ylabel('累计百分比 (%)')
                        ax.set_title('颗粒粒径累计曲线')
                        ax.grid(True, which='both', linestyle='--', alpha=0.7)
                        ax.set_ylim(0, 100)
                    
                    plot_idx += 1
                
                elif test_type == 'cpt' and test_data.get('cpt'):
                    # 静力触探曲线
                    cpt_data = test_data['cpt']
                    ax = axes[plot_idx]
                    
                    depths = cpt_data.get('depths', [])
                    qc_values = cpt_data.get('qc_values', [])
                    fs_values = cpt_data.get('fs_values', [])
                    
                    if depths and qc_values:
                        ax.plot(qc_values, depths, 'b-', linewidth=2, label='qc')
                        if fs_values:
                            ax_fs = ax.twiny()
                            ax_fs.plot(fs_values, depths, 'r-', linewidth=2, label='fs')
                            ax_fs.set_xlabel('侧壁阻力 fs (kPa)', color='r')
                            ax_fs.tick_params(axis='x', labelcolor='r')
                        
                        ax.set_xlabel('锥尖阻力 qc (kPa)', color='b')
                        ax.set_ylabel('深度 z (m)')
                        ax.set_title('静力触探曲线')
                        ax.grid(True, linestyle='--', alpha=0.7)
                        ax.invert_yaxis()
                        ax.tick_params(axis='x', labelcolor='b')
                    
                    plot_idx += 1
                
                elif test_type == 'consolidation' and test_data.get('consolidation'):
                    # 固结试验曲线
                    consolidation_data = test_data['consolidation']
                    ax = axes[plot_idx]
                    
                    pressures = consolidation_data.get('pressures', [])
                    void_ratios = consolidation_data.get('void_ratios', [])
                    
                    if pressures and void_ratios:
                        ax.set_xscale('log')
                        ax.plot(pressures, void_ratios, 'g-', linewidth=2, marker='o', markersize=3)
                        ax.set_xlabel('压力 (kPa)')
                        ax.set_ylabel('孔隙比 e')
                        ax.set_title('固结试验曲线')
                        ax.grid(True, which='both', linestyle='--', alpha=0.7)
                    
                    plot_idx += 1
                
                elif test_type == 'shear' and test_data.get('shear'):
                    # 直剪试验曲线
                    shear_data = test_data['shear']
                    ax = axes[plot_idx]
                    
                    normal_stresses = shear_data.get('normal_stresses', [])
                    shear_stresses = shear_data.get('shear_stresses', [])
                    
                    if normal_stresses and shear_stresses:
                        ax.plot(normal_stresses, shear_stresses, 'r-', linewidth=2, marker='s', markersize=4)
                        ax.set_xlabel('法向应力 σ (kPa)')
                        ax.set_ylabel('剪应力 τ (kPa)')
                        ax.set_title('直剪试验曲线')
                        ax.grid(True, linestyle='--', alpha=0.7)
                    
                    plot_idx += 1
                
                elif test_type == 'triaxial' and test_data.get('triaxial'):
                    # 三轴试验曲线（简化版）
                    triaxial_data = test_data['triaxial']
                    ax = axes[plot_idx]
                    
                    strains = triaxial_data.get('strains', [])
                    stresses = triaxial_data.get('stresses', [])
                    
                    if strains and stresses:
                        ax.plot(strains, stresses, 'm-', linewidth=2, marker='d', markersize=3)
                        ax.set_xlabel('轴向应变 ε (%)')
                        ax.set_ylabel('偏应力 q (kPa)')
                        ax.set_title('三轴压缩试验曲线')
                        ax.grid(True, linestyle='--', alpha=0.7)
                    
                    plot_idx += 1
            
            # 隐藏未使用的子图
            for i in range(plot_idx, len(axes)):
                axes[i].set_visible(False)
            
            # 设置整体标题
            fig.suptitle(title, fontsize=14, fontweight='bold')
            
            # 调整子图间距
            fig.tight_layout(rect=[0, 0, 1, 0.95])
            
            return fig
            
        except Exception as e:
            logger.error(f"创建综合试验报告失败: {str(e)}")
            return self._create_empty_figure(title)
    
    def _create_empty_figure(self, title: str) -> Figure:
        """创建空图表"""
        fig = Figure(figsize=(8, 6))
        ax = fig.add_subplot(111)
        ax.text(0.5, 0.5, '暂无数据', transform=ax.transAxes, 
               ha='center', va='center', fontsize=14)
        ax.set_title(title)
        return fig
    
    def save_chart(self, fig: Figure, file_path: str, dpi: int = 300) -> bool:
        """
        保存图表到文件
        
        Args:
            fig: matplotlib Figure对象
            file_path: 文件路径
            dpi: 分辨率
            
        Returns:
            是否成功
        """
        try:
            fig.savefig(file_path, dpi=dpi, bbox_inches='tight', 
                       facecolor='white', edgecolor='none')
            logger.info(f"图表已保存到: {file_path}")
            return True
        except Exception as e:
            logger.error(f"保存图表失败: {str(e)}")
            return False
    
    def export_all_charts(self, chart_data: Dict[str, Any], 
                         output_dir: str) -> Dict[str, str]:
        """
        导出所有图表
        
        Args:
            chart_data: 图表数据
            output_dir: 输出目录
            
        Returns:
            文件路径字典
        """
        file_paths = {}
        
        # 确保输出目录存在
        os.makedirs(output_dir, exist_ok=True)
        
        # 生成颗粒粒径累计曲线
        if 'grain_data' in chart_data:
            fig = self.create_grain_size_curve(chart_data['grain_data'])
            file_path = os.path.join(output_dir, 'grain_size_curve.png')
            if self.save_chart(fig, file_path):
                file_paths['grain_size_curve'] = file_path
        
        # 生成静力触探曲线
        if 'cpt_data' in chart_data:
            fig = self.create_cpt_curves(chart_data['cpt_data'])
            file_path = os.path.join(output_dir, 'cpt_curves.png')
            if self.save_chart(fig, file_path):
                file_paths['cpt_curves'] = file_path
        
        # 生成固结试验曲线
        if 'consolidation_data' in chart_data:
            fig = self.create_consolidation_curves(chart_data['consolidation_data'])
            file_path = os.path.join(output_dir, 'consolidation_curves.png')
            if self.save_chart(fig, file_path):
                file_paths['consolidation_curves'] = file_path
        
        # 生成剪切试验曲线
        if 'shear_data' in chart_data:
            fig = self.create_shear_test_curves(chart_data['shear_data'])
            file_path = os.path.join(output_dir, 'shear_test_curves.png')
            if self.save_chart(fig, file_path):
                file_paths['shear_test_curves'] = file_path
        
        return file_paths


# 测试代码
if __name__ == "__main__":
    # 测试图表生成器
    generator = ChartGenerator()
    
    # 测试数据
    test_grain_data = {
        'diameters': [10, 5, 2, 1, 0.5, 0.25, 0.1, 0.075, 0.05, 0.01, 0.005, 0.001],
        'cumulative_percentages': [100, 95, 85, 75, 60, 45, 30, 20, 15, 10, 5, 0],
        'd10': 0.02,
        'd30': 0.15,
        'd60': 0.8,
        'cu': 40.0,
        'cc': 1.4
    }
    
    # 生成颗粒粒径累计曲线
    fig = generator.create_grain_size_curve(test_grain_data)
    generator.save_chart(fig, 'test_grain_curve.png')
    print("颗粒粒径累计曲线生成完成")
    
    # 测试静力触探数据
    test_cpt_data = {
        'depths': [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0],
        'qc_values': [2.5, 3.2, 4.1, 5.3, 6.8, 8.2, 9.5, 10.8, 11.5, 12.0],
        'fs_values': [25, 32, 41, 53, 68, 82, 95, 108, 115, 120]
    }
    
    fig = generator.create_cpt_curves(test_cpt_data)
    generator.save_chart(fig, 'test_cpt_curves.png')
    print("静力触探曲线生成完成")