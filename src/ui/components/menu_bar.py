#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
菜单组件
提供系统菜单功能
"""

from PyQt5.QtWidgets import (
    QMenu, QMenuBar, QAction, QMenuBar, QMessageBox,
    QFileDialog, QInputDialog
)
from PyQt5.QtCore import Qt, QPoint
from PyQt5.QtGui import QIcon, QFont, QKeySequence

# 配置日志
import logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('menu_bar')


class MainMenuBar(QMenuBar):
    """
    主菜单栏组件
    """
    
    def __init__(self, parent=None):
        """
        初始化主菜单栏
        
        Args:
            parent: 父控件
        """
        super().__init__(parent)
        
        # 存储所有菜单项
        self.menu_items = {}
        
        # 存储所有动作
        self.actions = {}
        
        # 初始化菜单
        self.init_menus()
    
    def init_menus(self):
        """
        初始化所有菜单
        """
        # 创建文件菜单
        self.file_menu = self.create_file_menu()
        
        # 创建编辑菜单
        self.edit_menu = self.create_edit_menu()
        
        # 创建视图菜单
        self.view_menu = self.create_view_menu()
        
        # 创建项目菜单
        self.project_menu = self.create_project_menu()
        
        # 创建钻孔菜单
        self.drill_menu = self.create_drill_menu()
        
        # 创建地层菜单
        self.layer_menu = self.create_layer_menu()
        
        # 创建分析菜单
        self.analysis_menu = self.create_analysis_menu()
        
        # 创建报告菜单
        self.report_menu = self.create_report_menu()
        
        # 创建工具菜单
        self.tools_menu = self.create_tools_menu()
        
        # 创建帮助菜单
        self.help_menu = self.create_help_menu()
    
    def create_file_menu(self):
        """
        创建文件菜单
        
        Returns:
            QMenu: 文件菜单
        """
        file_menu = self.addMenu("&文件")
        self.menu_items["file"] = file_menu
        
        # 新建项目
        new_project_action = QAction("新建项目...", self)
        new_project_action.setShortcut(QKeySequence("Ctrl+N"))
        new_project_action.setStatusTip("创建新的工程项目")
        self.actions["new_project"] = new_project_action
        file_menu.addAction(new_project_action)
        
        # 打开项目
        open_project_action = QAction("打开项目...", self)
        open_project_action.setShortcut(QKeySequence("Ctrl+O"))
        open_project_action.setStatusTip("打开已有工程项目")
        self.actions["open_project"] = open_project_action
        file_menu.addAction(open_project_action)
        
        # 保存项目
        save_project_action = QAction("保存项目", self)
        save_project_action.setShortcut(QKeySequence("Ctrl+S"))
        save_project_action.setStatusTip("保存当前工程项目")
        self.actions["save_project"] = save_project_action
        file_menu.addAction(save_project_action)
        
        # 保存项目为
        save_project_as_action = QAction("另存为...", self)
        save_project_as_action.setShortcut(QKeySequence("Ctrl+Shift+S"))
        save_project_as_action.setStatusTip("将当前项目另存为")
        self.actions["save_project_as"] = save_project_as_action
        file_menu.addAction(save_project_as_action)
        
        # 添加分隔线
        file_menu.addSeparator()
        
        # 导入数据
        import_data_menu = QMenu("导入数据", self)
        file_menu.addMenu(import_data_menu)
        self.menu_items["import_data"] = import_data_menu
        
        # 导入钻孔数据
        import_drill_data_action = QAction("钻孔数据", self)
        self.actions["import_drill_data"] = import_drill_data_action
        import_data_menu.addAction(import_drill_data_action)
        
        # 导入地层数据
        import_layer_data_action = QAction("地层数据", self)
        self.actions["import_layer_data"] = import_layer_data_action
        import_data_menu.addAction(import_layer_data_action)
        
        # 导入测试数据
        import_test_data_action = QAction("测试数据", self)
        self.actions["import_test_data"] = import_test_data_action
        import_data_menu.addAction(import_test_data_action)
        
        # 导入CAD数据
        import_cad_data_action = QAction("CAD数据", self)
        self.actions["import_cad_data"] = import_cad_data_action
        import_data_menu.addAction(import_cad_data_action)
        
        # 导出数据
        export_data_menu = QMenu("导出数据", self)
        file_menu.addMenu(export_data_menu)
        self.menu_items["export_data"] = export_data_menu
        
        # 导出钻孔数据
        export_drill_data_action = QAction("钻孔数据", self)
        self.actions["export_drill_data"] = export_drill_data_action
        export_data_menu.addAction(export_drill_data_action)
        
        # 导出地层数据
        export_layer_data_action = QAction("地层数据", self)
        self.actions["export_layer_data"] = export_layer_data_action
        export_data_menu.addAction(export_layer_data_action)
        
        # 导出统计数据
        export_stat_data_action = QAction("统计数据", self)
        self.actions["export_stat_data"] = export_stat_data_action
        export_data_menu.addAction(export_stat_data_action)
        
        # 导出CAD数据
        export_cad_data_action = QAction("CAD数据", self)
        self.actions["export_cad_data"] = export_cad_data_action
        export_data_menu.addAction(export_cad_data_action)
        
        # 添加分隔线
        file_menu.addSeparator()
        
        # 最近打开
        recent_files_menu = QMenu("最近打开", self)
        file_menu.addMenu(recent_files_menu)
        self.menu_items["recent_files"] = recent_files_menu
        
        # 添加分隔线
        file_menu.addSeparator()
        
        # 退出
        exit_action = QAction("退出", self)
        exit_action.setShortcut(QKeySequence("Ctrl+Q"))
        exit_action.setStatusTip("退出应用程序")
        self.actions["exit"] = exit_action
        file_menu.addAction(exit_action)
        
        return file_menu
    
    def create_edit_menu(self):
        """
        创建编辑菜单
        
        Returns:
            QMenu: 编辑菜单
        """
        edit_menu = self.addMenu("&编辑")
        self.menu_items["edit"] = edit_menu
        
        # 撤销
        undo_action = QAction("撤销", self)
        undo_action.setShortcut(QKeySequence.Undo)
        undo_action.setStatusTip("撤销上一步操作")
        self.actions["undo"] = undo_action
        edit_menu.addAction(undo_action)
        
        # 重做
        redo_action = QAction("重做", self)
        redo_action.setShortcut(QKeySequence.Redo)
        redo_action.setStatusTip("重做上一步操作")
        self.actions["redo"] = redo_action
        edit_menu.addAction(redo_action)
        
        # 添加分隔线
        edit_menu.addSeparator()
        
        # 剪切
        cut_action = QAction("剪切", self)
        cut_action.setShortcut(QKeySequence.Cut)
        cut_action.setStatusTip("剪切选中内容到剪贴板")
        self.actions["cut"] = cut_action
        edit_menu.addAction(cut_action)
        
        # 复制
        copy_action = QAction("复制", self)
        copy_action.setShortcut(QKeySequence.Copy)
        copy_action.setStatusTip("复制选中内容到剪贴板")
        self.actions["copy"] = copy_action
        edit_menu.addAction(copy_action)
        
        # 粘贴
        paste_action = QAction("粘贴", self)
        paste_action.setShortcut(QKeySequence.Paste)
        paste_action.setStatusTip("从剪贴板粘贴内容")
        self.actions["paste"] = paste_action
        edit_menu.addAction(paste_action)
        
        # 删除
        delete_action = QAction("删除", self)
        delete_action.setShortcut(QKeySequence.Delete)
        delete_action.setStatusTip("删除选中内容")
        self.actions["delete"] = delete_action
        edit_menu.addAction(delete_action)
        
        # 添加分隔线
        edit_menu.addSeparator()
        
        # 查找
        find_action = QAction("查找...", self)
        find_action.setShortcut(QKeySequence.Find)
        find_action.setStatusTip("查找内容")
        self.actions["find"] = find_action
        edit_menu.addAction(find_action)
        
        # 替换
        replace_action = QAction("替换...", self)
        replace_action.setShortcut(QKeySequence.Replace)
        replace_action.setStatusTip("替换内容")
        self.actions["replace"] = replace_action
        edit_menu.addAction(replace_action)
        
        # 查找下一个
        find_next_action = QAction("查找下一个", self)
        find_next_action.setShortcut(QKeySequence.FindNext)
        find_next_action.setStatusTip("查找下一个匹配项")
        self.actions["find_next"] = find_next_action
        edit_menu.addAction(find_next_action)
        
        # 查找上一个
        find_prev_action = QAction("查找上一个", self)
        find_prev_action.setShortcut(QKeySequence.FindPrevious)
        find_prev_action.setStatusTip("查找上一个匹配项")
        self.actions["find_prev"] = find_prev_action
        edit_menu.addAction(find_prev_action)
        
        return edit_menu
    
    def create_view_menu(self):
        """
        创建视图菜单
        
        Returns:
            QMenu: 视图菜单
        """
        view_menu = self.addMenu("&视图")
        self.menu_items["view"] = view_menu
        
        # 工具栏
        show_toolbar_action = QAction("显示工具栏", self)
        show_toolbar_action.setCheckable(True)
        show_toolbar_action.setChecked(True)
        show_toolbar_action.setStatusTip("显示或隐藏工具栏")
        self.actions["show_toolbar"] = show_toolbar_action
        view_menu.addAction(show_toolbar_action)
        
        # 状态栏
        show_statusbar_action = QAction("显示状态栏", self)
        show_statusbar_action.setCheckable(True)
        show_statusbar_action.setChecked(True)
        show_statusbar_action.setStatusTip("显示或隐藏状态栏")
        self.actions["show_statusbar"] = show_statusbar_action
        view_menu.addAction(show_statusbar_action)
        
        # 导航面板
        show_nav_panel_action = QAction("显示导航面板", self)
        show_nav_panel_action.setCheckable(True)
        show_nav_panel_action.setChecked(True)
        show_nav_panel_action.setStatusTip("显示或隐藏导航面板")
        self.actions["show_nav_panel"] = show_nav_panel_action
        view_menu.addAction(show_nav_panel_action)
        
        # 属性面板
        show_property_panel_action = QAction("显示属性面板", self)
        show_property_panel_action.setCheckable(True)
        show_property_panel_action.setChecked(True)
        show_property_panel_action.setStatusTip("显示或隐藏属性面板")
        self.actions["show_property_panel"] = show_property_panel_action
        view_menu.addAction(show_property_panel_action)
        
        # 添加分隔线
        view_menu.addSeparator()
        
        # 切换到深色模式
        dark_mode_action = QAction("深色模式", self)
        dark_mode_action.setCheckable(True)
        dark_mode_action.setStatusTip("切换到深色模式")
        self.actions["dark_mode"] = dark_mode_action
        view_menu.addAction(dark_mode_action)
        
        # 切换到浅色模式
        light_mode_action = QAction("浅色模式", self)
        light_mode_action.setCheckable(True)
        light_mode_action.setChecked(True)
        light_mode_action.setStatusTip("切换到浅色模式")
        self.actions["light_mode"] = light_mode_action
        view_menu.addAction(light_mode_action)
        
        # 添加分隔线
        view_menu.addSeparator()
        
        # 视图放大
        zoom_in_action = QAction("放大", self)
        zoom_in_action.setShortcut(QKeySequence.ZoomIn)
        zoom_in_action.setStatusTip("放大视图")
        self.actions["zoom_in"] = zoom_in_action
        view_menu.addAction(zoom_in_action)
        
        # 视图缩小
        zoom_out_action = QAction("缩小", self)
        zoom_out_action.setShortcut(QKeySequence.ZoomOut)
        zoom_out_action.setStatusTip("缩小视图")
        self.actions["zoom_out"] = zoom_out_action
        view_menu.addAction(zoom_out_action)
        
        # 重置视图
        reset_zoom_action = QAction("重置视图", self)
        reset_zoom_action.setStatusTip("重置视图大小")
        self.actions["reset_zoom"] = reset_zoom_action
        view_menu.addAction(reset_zoom_action)
        
        return view_menu
    
    def create_project_menu(self):
        """
        创建项目菜单
        
        Returns:
            QMenu: 项目菜单
        """
        project_menu = self.addMenu("&项目")
        self.menu_items["project"] = project_menu
        
        # 项目信息
        project_info_action = QAction("项目信息", self)
        project_info_action.setStatusTip("查看和编辑项目信息")
        self.actions["project_info"] = project_info_action
        project_menu.addAction(project_info_action)
        
        # 项目设置
        project_settings_action = QAction("项目设置", self)
        project_settings_action.setStatusTip("设置项目参数")
        self.actions["project_settings"] = project_settings_action
        project_menu.addAction(project_settings_action)
        
        # 添加分隔线
        project_menu.addSeparator()
        
        # 导入项目数据
        import_project_data_action = QAction("导入项目数据", self)
        import_project_data_action.setStatusTip("导入完整项目数据")
        self.actions["import_project_data"] = import_project_data_action
        project_menu.addAction(import_project_data_action)
        
        # 导出项目数据
        export_project_data_action = QAction("导出项目数据", self)
        export_project_data_action.setStatusTip("导出完整项目数据")
        self.actions["export_project_data"] = export_project_data_action
        project_menu.addAction(export_project_data_action)
        
        # 添加分隔线
        project_menu.addSeparator()
        
        # 关闭项目
        close_project_action = QAction("关闭项目", self)
        close_project_action.setStatusTip("关闭当前项目")
        self.actions["close_project"] = close_project_action
        project_menu.addAction(close_project_action)
        
        return project_menu
    
    def create_drill_menu(self):
        """
        创建钻孔菜单
        
        Returns:
            QMenu: 钻孔菜单
        """
        drill_menu = self.addMenu("&钻孔")
        self.menu_items["drill"] = drill_menu
        
        # 添加钻孔
        add_drill_action = QAction("添加钻孔", self)
        add_drill_action.setStatusTip("添加新钻孔")
        self.actions["add_drill"] = add_drill_action
        drill_menu.addAction(add_drill_action)
        
        # 编辑钻孔
        edit_drill_action = QAction("编辑钻孔", self)
        edit_drill_action.setStatusTip("编辑选中的钻孔")
        self.actions["edit_drill"] = edit_drill_action
        drill_menu.addAction(edit_drill_action)
        
        # 删除钻孔
        delete_drill_action = QAction("删除钻孔", self)
        delete_drill_action.setStatusTip("删除选中的钻孔")
        self.actions["delete_drill"] = delete_drill_action
        drill_menu.addAction(delete_drill_action)
        
        # 添加分隔线
        drill_menu.addSeparator()
        
        # 钻孔列表
        drill_list_action = QAction("钻孔列表", self)
        drill_list_action.setStatusTip("查看所有钻孔列表")
        self.actions["drill_list"] = drill_list_action
        drill_menu.addAction(drill_list_action)
        
        # 钻孔查询
        drill_query_action = QAction("钻孔查询", self)
        drill_query_action.setStatusTip("按条件查询钻孔")
        self.actions["drill_query"] = drill_query_action
        drill_menu.addAction(drill_query_action)
        
        # 添加分隔线
        drill_menu.addSeparator()
        
        # 批量导入钻孔
        batch_import_drills_action = QAction("批量导入钻孔", self)
        batch_import_drills_action.setStatusTip("从文件批量导入钻孔数据")
        self.actions["batch_import_drills"] = batch_import_drills_action
        drill_menu.addAction(batch_import_drills_action)
        
        # 批量导出钻孔
        batch_export_drills_action = QAction("批量导出钻孔", self)
        batch_export_drills_action.setStatusTip("将钻孔数据批量导出到文件")
        self.actions["batch_export_drills"] = batch_export_drills_action
        drill_menu.addAction(batch_export_drills_action)
        
        return drill_menu
    
    def create_layer_menu(self):
        """
        创建地层菜单
        
        Returns:
            QMenu: 地层菜单
        """
        layer_menu = self.addMenu("&地层")
        self.menu_items["layer"] = layer_menu
        
        # 添加地层
        add_layer_action = QAction("添加地层", self)
        add_layer_action.setStatusTip("添加新地层")
        self.actions["add_layer"] = add_layer_action
        layer_menu.addAction(add_layer_action)
        
        # 编辑地层
        edit_layer_action = QAction("编辑地层", self)
        edit_layer_action.setStatusTip("编辑选中的地层")
        self.actions["edit_layer"] = edit_layer_action
        layer_menu.addAction(edit_layer_action)
        
        # 删除地层
        delete_layer_action = QAction("删除地层", self)
        delete_layer_action.setStatusTip("删除选中的地层")
        self.actions["delete_layer"] = delete_layer_action
        layer_menu.addAction(delete_layer_action)
        
        # 添加分隔线
        layer_menu.addSeparator()
        
        # 地层列表
        layer_list_action = QAction("地层列表", self)
        layer_list_action.setStatusTip("查看所有地层列表")
        self.actions["layer_list"] = layer_list_action
        layer_menu.addAction(layer_list_action)
        
        # 地层编码
        layer_codes_action = QAction("地层编码", self)
        layer_codes_action.setStatusTip("管理地层编码系统")
        self.actions["layer_codes"] = layer_codes_action
        layer_menu.addAction(layer_codes_action)
        
        # 添加分隔线
        layer_menu.addSeparator()
        
        # 批量导入地层
        batch_import_layers_action = QAction("批量导入地层", self)
        batch_import_layers_action.setStatusTip("从文件批量导入地层数据")
        self.actions["batch_import_layers"] = batch_import_layers_action
        layer_menu.addAction(batch_import_layers_action)
        
        # 批量导出地层
        batch_export_layers_action = QAction("批量导出地层", self)
        batch_export_layers_action.setStatusTip("将地层数据批量导出到文件")
        self.actions["batch_export_layers"] = batch_export_layers_action
        layer_menu.addAction(batch_export_layers_action)
        
        return layer_menu
    
    def create_analysis_menu(self):
        """
        创建分析菜单
        
        Returns:
            QMenu: 分析菜单
        """
        analysis_menu = self.addMenu("&分析")
        self.menu_items["analysis"] = analysis_menu
        
        # 剖面图
        profiles_menu = QMenu("剖面图", self)
        analysis_menu.addMenu(profiles_menu)
        self.menu_items["profiles"] = profiles_menu
        
        # 添加剖面线
        add_profile_line_action = QAction("添加剖面线", self)
        add_profile_line_action.setStatusTip("添加新的剖面线")
        self.actions["add_profile_line"] = add_profile_line_action
        profiles_menu.addAction(add_profile_line_action)
        
        # 编辑剖面线
        edit_profile_line_action = QAction("编辑剖面线", self)
        edit_profile_line_action.setStatusTip("编辑选中的剖面线")
        self.actions["edit_profile_line"] = edit_profile_line_action
        profiles_menu.addAction(edit_profile_line_action)
        
        # 删除剖面线
        delete_profile_line_action = QAction("删除剖面线", self)
        delete_profile_line_action.setStatusTip("删除选中的剖面线")
        self.actions["delete_profile_line"] = delete_profile_line_action
        profiles_menu.addAction(delete_profile_line_action)
        
        # 添加分隔线
        profiles_menu.addSeparator()
        
        # 生成剖面图
        generate_profile_action = QAction("生成剖面图", self)
        generate_profile_action.setStatusTip("生成选中剖面线的剖面图")
        self.actions["generate_profile"] = generate_profile_action
        profiles_menu.addAction(generate_profile_action)
        
        # 批量生成剖面图
        batch_generate_profiles_action = QAction("批量生成剖面图", self)
        batch_generate_profiles_action.setStatusTip("批量生成所有剖面线的剖面图")
        self.actions["batch_generate_profiles"] = batch_generate_profiles_action
        profiles_menu.addAction(batch_generate_profiles_action)
        
        # 柱状图
        columnar_menu = QMenu("柱状图", self)
        analysis_menu.addMenu(columnar_menu)
        self.menu_items["columnar"] = columnar_menu
        
        # 生成柱状图
        generate_columnar_action = QAction("生成柱状图", self)
        generate_columnar_action.setStatusTip("为选中钻孔生成柱状图")
        self.actions["generate_columnar"] = generate_columnar_action
        columnar_menu.addAction(generate_columnar_action)
        
        # 批量生成柱状图
        batch_generate_columnar_action = QAction("批量生成柱状图", self)
        batch_generate_columnar_action.setStatusTip("批量生成所有钻孔的柱状图")
        self.actions["batch_generate_columnar"] = batch_generate_columnar_action
        columnar_menu.addAction(batch_generate_columnar_action)
        
        # 平面图
        plan_menu = QMenu("平面图", self)
        analysis_menu.addMenu(plan_menu)
        self.menu_items["plan"] = plan_menu
        
        # 钻孔平面图
        drill_plan_action = QAction("钻孔平面图", self)
        drill_plan_action.setStatusTip("生成钻孔位置平面图")
        self.actions["drill_plan"] = drill_plan_action
        plan_menu.addAction(drill_plan_action)
        
        # 地层等值线图
        layer_contour_action = QAction("地层等值线图", self)
        layer_contour_action.setStatusTip("生成地层等值线图")
        self.actions["layer_contour"] = layer_contour_action
        plan_menu.addAction(layer_contour_action)
        
        # 三维视图
        view_3d_action = QAction("三维视图", self)
        view_3d_action.setStatusTip("生成三维地质模型视图")
        self.actions["3d_view"] = view_3d_action
        analysis_menu.addAction(view_3d_action)
        
        # 添加分隔线
        analysis_menu.addSeparator()
        
        # 统计分析
        statistics_action = QAction("统计分析", self)
        statistics_action.setStatusTip("进行统计分析")
        self.actions["statistics"] = statistics_action
        analysis_menu.addAction(statistics_action)
        
        # 趋势分析
        trend_analysis_action = QAction("趋势分析", self)
        trend_analysis_action.setStatusTip("进行趋势分析")
        self.actions["trend_analysis"] = trend_analysis_action
        analysis_menu.addAction(trend_analysis_action)
        
        return analysis_menu
    
    def create_report_menu(self):
        """
        创建报告菜单
        
        Returns:
            QMenu: 报告菜单
        """
        report_menu = self.addMenu("&报告")
        self.menu_items["report"] = report_menu
        
        # 生成报告
        generate_report_action = QAction("生成报告", self)
        generate_report_action.setStatusTip("生成项目报告")
        self.actions["generate_report"] = generate_report_action
        report_menu.addAction(generate_report_action)
        
        # 报告模板
        report_templates_action = QAction("报告模板", self)
        report_templates_action.setStatusTip("管理报告模板")
        self.actions["report_templates"] = report_templates_action
        report_menu.addAction(report_templates_action)
        
        # 添加分隔线
        report_menu.addSeparator()
        
        # 导出PDF
        export_pdf_action = QAction("导出PDF", self)
        export_pdf_action.setStatusTip("将报告导出为PDF格式")
        self.actions["export_pdf"] = export_pdf_action
        report_menu.addAction(export_pdf_action)
        
        # 导出Word
        export_word_action = QAction("导出Word", self)
        export_word_action.setStatusTip("将报告导出为Word格式")
        self.actions["export_word"] = export_word_action
        report_menu.addAction(export_word_action)
        
        # 导出Excel
        export_excel_action = QAction("导出Excel", self)
        export_excel_action.setStatusTip("将报告导出为Excel格式")
        self.actions["export_excel"] = export_excel_action
        report_menu.addAction(export_excel_action)
        
        return report_menu
    
    def create_tools_menu(self):
        """
        创建工具菜单
        
        Returns:
            QMenu: 工具菜单
        """
        tools_menu = self.addMenu("&工具")
        self.menu_items["tools"] = tools_menu
        
        # 数据验证
        data_validation_action = QAction("数据验证", self)
        data_validation_action.setStatusTip("验证数据完整性和一致性")
        self.actions["data_validation"] = data_validation_action
        tools_menu.addAction(data_validation_action)
        
        # 数据修复
        data_repair_action = QAction("数据修复", self)
        data_repair_action.setStatusTip("修复错误数据")
        self.actions["data_repair"] = data_repair_action
        tools_menu.addAction(data_repair_action)
        
        # 添加分隔线
        tools_menu.addSeparator()
        
        # 坐标转换
        coordinate_conversion_action = QAction("坐标转换", self)
        coordinate_conversion_action.setStatusTip("进行坐标系统转换")
        self.actions["coordinate_conversion"] = coordinate_conversion_action
        tools_menu.addAction(coordinate_conversion_action)
        
        # 地层分类设置
        layer_classification_action = QAction("地层分类设置", self)
        layer_classification_action.setStatusTip("设置地层分类")
        self.actions["layer_classification"] = layer_classification_action
        tools_menu.addAction(layer_classification_action)
        
        # 勘探点分类设置
        exploration_point_classification_action = QAction("勘探点分类设置", self)
        exploration_point_classification_action.setStatusTip("设置勘探点分类")
        self.actions["exploration_point_classification"] = exploration_point_classification_action
        tools_menu.addAction(exploration_point_classification_action)
        
        # 添加分隔线
        tools_menu.addSeparator()
        
        # 系统设置
        system_settings_action = QAction("系统设置", self)
        system_settings_action.setStatusTip("设置系统参数")
        self.actions["system_settings"] = system_settings_action
        tools_menu.addAction(system_settings_action)
        
        # 数据库设置
        database_settings_action = QAction("数据库设置", self)
        database_settings_action.setStatusTip("设置数据库连接参数")
        self.actions["database_settings"] = database_settings_action
        tools_menu.addAction(database_settings_action)
        
        # 用户管理
        user_management_action = QAction("用户管理", self)
        user_management_action.setStatusTip("管理系统用户")
        self.actions["user_management"] = user_management_action
        tools_menu.addAction(user_management_action)
        
        # 添加分隔线
        tools_menu.addSeparator()
        
        # 日志查看
        log_viewer_action = QAction("日志查看", self)
        log_viewer_action.setStatusTip("查看系统日志")
        self.actions["log_viewer"] = log_viewer_action
        tools_menu.addAction(log_viewer_action)
        
        return tools_menu
    
    def create_help_menu(self):
        """
        创建帮助菜单
        
        Returns:
            QMenu: 帮助菜单
        """
        help_menu = self.addMenu("&帮助")
        self.menu_items["help"] = help_menu
        
        # 帮助文档
        help_docs_action = QAction("帮助文档", self)
        help_docs_action.setStatusTip("打开帮助文档")
        self.actions["help_docs"] = help_docs_action
        help_menu.addAction(help_docs_action)
        
        # 视频教程
        video_tutorials_action = QAction("视频教程", self)
        video_tutorials_action.setStatusTip("观看视频教程")
        self.actions["video_tutorials"] = video_tutorials_action
        help_menu.addAction(video_tutorials_action)
        
        # 添加分隔线
        help_menu.addSeparator()
        
        # 关于我们
        about_us_action = QAction("关于我们", self)
        about_us_action.setStatusTip("查看关于我们信息")
        self.actions["about_us"] = about_us_action
        help_menu.addAction(about_us_action)
        
        # 检查更新
        check_update_action = QAction("检查更新", self)
        check_update_action.setStatusTip("检查软件更新")
        self.actions["check_update"] = check_update_action
        help_menu.addAction(check_update_action)
        
        # 联系我们
        contact_us_action = QAction("联系我们", self)
        contact_us_action.setStatusTip("联系软件支持团队")
        self.actions["contact_us"] = contact_us_action
        help_menu.addAction(contact_us_action)
        
        return help_menu
    
    def get_action(self, action_id):
        """
        获取指定ID的动作
        
        Args:
            action_id: 动作ID
            
        Returns:
            QAction: 动作对象，如果不存在返回None
        """
        return self.actions.get(action_id)
    
    def get_menu(self, menu_id):
        """
        获取指定ID的菜单
        
        Args:
            menu_id: 菜单ID
            
        Returns:
            QMenu: 菜单对象，如果不存在返回None
        """
        return self.menu_items.get(menu_id)
    
    def set_action_enabled(self, action_id, enabled):
        """
        设置动作是否可用
        
        Args:
            action_id: 动作ID
            enabled: 是否可用
        """
        action = self.get_action(action_id)
        if action:
            action.setEnabled(enabled)
    
    def set_menu_enabled(self, menu_id, enabled):
        """
        设置菜单是否可用
        
        Args:
            menu_id: 菜单ID
            enabled: 是否可用
        """
        menu = self.get_menu(menu_id)
        if menu:
            menu.setEnabled(enabled)
    
    def set_action_visible(self, action_id, visible):
        """
        设置动作是否可见
        
        Args:
            action_id: 动作ID
            visible: 是否可见
        """
        action = self.get_action(action_id)
        if action:
            action.setVisible(visible)
    
    def set_menu_visible(self, menu_id, visible):
        """
        设置菜单是否可见
        
        Args:
            menu_id: 菜单ID
            visible: 是否可见
        """
        menu = self.get_menu(menu_id)
        if menu:
            menu.menuAction().setVisible(visible)
    
    def update_recent_files(self, recent_files):
        """
        更新最近打开的文件列表
        
        Args:
            recent_files: 最近打开的文件列表
        """
        recent_files_menu = self.get_menu("recent_files")
        if recent_files_menu:
            # 清空现有菜单项
            recent_files_menu.clear()
            
            # 添加新的菜单项
            for i, file_path in enumerate(recent_files[:10]):  # 最多显示10个
                action = QAction(f"&{i+1}. {file_path}", self)
                action.setData(file_path)
                recent_files_menu.addAction(action)
            
            # 如果有文件，添加分隔线和清除菜单
            if recent_files:
                recent_files_menu.addSeparator()
                clear_action = QAction("清除列表", self)
                recent_files_menu.addAction(clear_action)
    
    def register_action_handler(self, action_id, handler_func):
        """
        注册动作处理函数
        
        Args:
            action_id: 动作ID
            handler_func: 处理函数
        """
        action = self.get_action(action_id)
        if action:
            # 断开现有的连接
            action.disconnect()
            # 连接新的处理函数
            action.triggered.connect(handler_func)
    
    def register_recent_file_handler(self, handler_func):
        """
        注册最近文件处理函数
        
        Args:
            handler_func: 处理函数，接收文件路径参数
        """
        recent_files_menu = self.get_menu("recent_files")
        if recent_files_menu:
            # 为每个最近文件动作连接处理函数
            for action in recent_files_menu.actions():
                file_path = action.data()
                if file_path:
                    # 断开现有的连接
                    action.disconnect()
                    # 连接处理函数
                    action.triggered.connect(lambda checked=False, path=file_path: handler_func(path))
            
            # 为清除列表动作连接处理函数
            clear_action = None
            for action in recent_files_menu.actions():
                if action.text() == "清除列表":
                    clear_action = action
                    break
            
            if clear_action:
                clear_action.triggered.connect(lambda checked=False: self.update_recent_files([]))


class ContextMenuCreator:
    """
    上下文菜单创建器
    用于创建各种上下文菜单
    """
    
    @staticmethod
    def create_project_context_menu(parent=None):
        """
        创建项目上下文菜单
        
        Args:
            parent: 父控件
            
        Returns:
            QMenu: 上下文菜单
        """
        menu = QMenu(parent)
        
        # 项目信息
        project_info_action = QAction("项目信息", parent)
        menu.addAction(project_info_action)
        
        # 项目设置
        project_settings_action = QAction("项目设置", parent)
        menu.addAction(project_settings_action)
        
        # 添加分隔线
        menu.addSeparator()
        
        # 关闭项目
        close_project_action = QAction("关闭项目", parent)
        menu.addAction(close_project_action)
        
        return menu
    
    @staticmethod
    def create_drill_context_menu(parent=None):
        """
        创建钻孔上下文菜单
        
        Args:
            parent: 父控件
            
        Returns:
            QMenu: 上下文菜单
        """
        menu = QMenu(parent)
        
        # 查看钻孔
        view_drill_action = QAction("查看钻孔", parent)
        menu.addAction(view_drill_action)
        
        # 编辑钻孔
        edit_drill_action = QAction("编辑钻孔", parent)
        menu.addAction(edit_drill_action)
        
        # 添加分隔线
        menu.addSeparator()
        
        # 生成柱状图
        generate_columnar_action = QAction("生成柱状图", parent)
        menu.addAction(generate_columnar_action)
        
        # 添加分隔线
        menu.addSeparator()
        
        # 删除钻孔
        delete_drill_action = QAction("删除钻孔", parent)
        menu.addAction(delete_drill_action)
        
        return menu
    
    @staticmethod
    def create_layer_context_menu(parent=None):
        """
        创建地层上下文菜单
        
        Args:
            parent: 父控件
            
        Returns:
            QMenu: 上下文菜单
        """
        menu = QMenu(parent)
        
        # 查看地层
        view_layer_action = QAction("查看地层", parent)
        menu.addAction(view_layer_action)
        
        # 编辑地层
        edit_layer_action = QAction("编辑地层", parent)
        menu.addAction(edit_layer_action)
        
        # 添加分隔线
        menu.addSeparator()
        
        # 删除地层
        delete_layer_action = QAction("删除地层", parent)
        menu.addAction(delete_layer_action)
        
        return menu
    
    @staticmethod
    def create_profile_context_menu(parent=None):
        """
        创建剖面线上下文菜单
        
        Args:
            parent: 父控件
            
        Returns:
            QMenu: 上下文菜单
        """
        menu = QMenu(parent)
        
        # 编辑剖面线
        edit_profile_action = QAction("编辑剖面线", parent)
        menu.addAction(edit_profile_action)
        
        # 添加分隔线
        menu.addSeparator()
        
        # 生成剖面图
        generate_profile_action = QAction("生成剖面图", parent)
        menu.addAction(generate_profile_action)
        
        # 添加分隔线
        menu.addSeparator()
        
        # 删除剖面线
        delete_profile_action = QAction("删除剖面线", parent)
        menu.addAction(delete_profile_action)
        
        return menu
    
    @staticmethod
    def create_table_context_menu(parent=None):
        """
        创建表格上下文菜单
        
        Args:
            parent: 父控件
            
        Returns:
            QMenu: 上下文菜单
        """
        menu = QMenu(parent)
        
        # 复制
        copy_action = QAction("复制", parent)
        copy_action.setShortcut(QKeySequence.Copy)
        menu.addAction(copy_action)
        
        # 粘贴
        paste_action = QAction("粘贴", parent)
        paste_action.setShortcut(QKeySequence.Paste)
        menu.addAction(paste_action)
        
        # 删除
        delete_action = QAction("删除", parent)
        delete_action.setShortcut(QKeySequence.Delete)
        menu.addAction(delete_action)
        
        # 添加分隔线
        menu.addSeparator()
        
        # 全选
        select_all_action = QAction("全选", parent)
        select_all_action.setShortcut(QKeySequence.SelectAll)
        menu.addAction(select_all_action)
        
        # 添加分隔线
        menu.addSeparator()
        
        # 导出
        export_action = QAction("导出数据", parent)
        menu.addAction(export_action)
        
        return menu
    
    @staticmethod
    def create_chart_context_menu(parent=None):
        """
        创建图表上下文菜单
        
        Args:
            parent: 父控件
            
        Returns:
            QMenu: 上下文菜单
        """
        menu = QMenu(parent)
        
        # 放大
        zoom_in_action = QAction("放大", parent)
        menu.addAction(zoom_in_action)
        
        # 缩小
        zoom_out_action = QAction("缩小", parent)
        menu.addAction(zoom_out_action)
        
        # 重置视图
        reset_zoom_action = QAction("重置视图", parent)
        menu.addAction(reset_zoom_action)
        
        # 添加分隔线
        menu.addSeparator()
        
        # 保存图片
        save_image_action = QAction("保存图片", parent)
        menu.addAction(save_image_action)
        
        # 打印
        print_action = QAction("打印", parent)
        menu.addAction(print_action)
        
        # 添加分隔线
        menu.addSeparator()
        
        # 显示网格
        show_grid_action = QAction("显示网格", parent)
        show_grid_action.setCheckable(True)
        show_grid_action.setChecked(True)
        menu.addAction(show_grid_action)
        
        # 显示图例
        show_legend_action = QAction("显示图例", parent)
        show_legend_action.setCheckable(True)
        show_legend_action.setChecked(True)
        menu.addAction(show_legend_action)
        
        return menu


# 示例用法
if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget, QLabel
    
    # 创建应用程序
    app = QApplication(sys.argv)
    
    # 创建主窗口
    window = QMainWindow()
    window.setWindowTitle("菜单示例")
    window.resize(800, 600)
    
    # 设置菜单栏
    menu_bar = MainMenuBar(window)
    window.setMenuBar(menu_bar)
    
    # 创建中央部件
    central_widget = QWidget()
    layout = QVBoxLayout(central_widget)
    
    # 添加提示标签
    hint_label = QLabel("请在上方菜单栏中选择操作")
    hint_label.setAlignment(Qt.AlignCenter)
    hint_label.setStyleSheet("font-size: 16px; color: #666;")
    layout.addWidget(hint_label)
    
    # 设置中央部件
    window.setCentralWidget(central_widget)
    
    # 显示窗口
    window.show()
    
    # 运行应用程序
    sys.exit(app.exec_())