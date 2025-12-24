#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
导航面板组件
提供系统导航功能
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTreeWidget, QTreeWidgetItem,
    QLabel, QPushButton, QFrame, QSplitter
)
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QFont, QIcon, QColor

# 配置日志
import logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('navigation_panel')


class NavigationPanel(QWidget):
    """
    导航面板组件
    """
    
    def __init__(self, parent=None):
        """
        初始化导航面板
        
        Args:
            parent: 父控件
        """
        super().__init__(parent)
        
        # 设置最小宽度
        self.setMinimumWidth(220)
        
        # 初始化UI
        self.init_ui()
        
        # 导航项目列表
        self.nav_items = {}
    
    def init_ui(self):
        """
        初始化UI
        """
        # 创建主布局
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)
        
        # 创建顶部标题
        self.create_title_bar()
        
        # 创建导航树
        self.create_navigation_tree()
        
        # 创建底部工具栏
        self.create_tool_bar()
    
    def create_title_bar(self):
        """
        创建标题栏
        """
        # 创建标题栏
        title_bar = QWidget()
        title_bar.setStyleSheet("background-color: #f0f0f0;")
        title_layout = QHBoxLayout(title_bar)
        title_layout.setContentsMargins(10, 8, 10, 8)
        
        # 创建标题标签
        title_label = QLabel("导航")
        title_label.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        title_label.setStyleSheet("color: #333;")
        
        title_layout.addWidget(title_label)
        title_layout.addStretch()
        
        # 添加到主布局
        self.main_layout.addWidget(title_bar)
    
    def create_navigation_tree(self):
        """
        创建导航树
        """
        # 创建导航树
        self.nav_tree = QTreeWidget()
        self.nav_tree.setHeaderHidden(True)
        self.nav_tree.setSelectionMode(QTreeWidget.SingleSelection)
        self.nav_tree.setIndentation(16)
        
        # 设置样式
        self.nav_tree.setStyleSheet(""
            "QTreeWidget {"
                "background-color: #ffffff;"
                "border: none;"
                "font-size: 13px;"
                "color: #333;"
            "}"
            "QTreeWidget::item {"
                "height: 28px;"
                "padding-left: 8px;"
            "}"
            "QTreeWidget::item:hover {"
                "background-color: #e6f7ff;"
            "}"
            "QTreeWidget::item:selected {"
                "background-color: #1890ff;"
                "color: #ffffff;"
            "}"
        )
        
        # 添加到主布局
        self.main_layout.addWidget(self.nav_tree, 1)
    
    def create_tool_bar(self):
        """
        创建底部工具栏
        """
        # 创建工具栏
        tool_bar = QWidget()
        tool_bar.setStyleSheet("background-color: #f0f0f0;")
        tool_layout = QHBoxLayout(tool_bar)
        tool_layout.setContentsMargins(5, 5, 5, 5)
        
        # 创建折叠按钮
        self.collapse_button = QPushButton("展开/折叠")
        self.collapse_button.setMinimumHeight(24)
        self.collapse_button.setStyleSheet(""
            "QPushButton {"
                "background-color: #ffffff;"
                "border: 1px solid #d9d9d9;"
                "border-radius: 4px;"
                "padding: 2px 8px;"
                "font-size: 12px;"
            "}"
            "QPushButton:hover {"
                "border-color: #40a9ff;"
            "}"
        )
        
        tool_layout.addWidget(self.collapse_button)
        
        # 添加到主布局
        self.main_layout.addWidget(tool_bar)
        
        # 连接信号
        self.collapse_button.clicked.connect(self.toggle_expand_collapse)
    
    def add_nav_item(self, text, parent=None, icon=None, data=None, expanded=True):
        """
        添加导航项
        
        Args:
            text: 导航项文本
            parent: 父导航项（None表示根节点）
            icon: 图标
            data: 附加数据
            expanded: 是否默认展开
            
        Returns:
            QTreeWidgetItem: 创建的导航项
        """
        # 创建导航项
        if parent:
            item = QTreeWidgetItem(parent, [text])
        else:
            item = QTreeWidgetItem(self.nav_tree, [text])
        
        # 设置图标
        if icon:
            item.setIcon(0, icon)
        
        # 设置数据
        item.setData(0, Qt.UserRole, data)
        
        # 设置展开状态
        item.setExpanded(expanded)
        
        # 存储导航项
        if data and isinstance(data, dict) and 'id' in data:
            self.nav_items[data['id']] = item
        
        return item
    
    def add_category(self, text, icon=None, expanded=True):
        """
        添加导航分类
        
        Args:
            text: 分类文本
            icon: 图标
            expanded: 是否默认展开
            
        Returns:
            QTreeWidgetItem: 创建的分类项
        """
        return self.add_nav_item(
            text, 
            parent=None, 
            icon=icon,
            data={'type': 'category', 'id': text},
            expanded=expanded
        )
    
    def add_sub_item(self, parent_item, text, action_id, icon=None, data=None):
        """
        添加子项
        
        Args:
            parent_item: 父项
            text: 子项文本
            action_id: 动作ID
            icon: 图标
            data: 附加数据
            
        Returns:
            QTreeWidgetItem: 创建的子项
        """
        item_data = {'type': 'action', 'id': action_id}
        if data:
            item_data.update(data)
        
        return self.add_nav_item(
            text, 
            parent=parent_item, 
            icon=icon,
            data=item_data,
            expanded=True
        )
    
    def setup_default_navigation(self):
        """
        设置默认导航结构
        """
        # 添加项目管理分类
        project_category = self.add_category("项目管理")
        self.add_sub_item(project_category, "项目信息", "project_info")
        self.add_sub_item(project_category, "新建项目", "new_project")
        self.add_sub_item(project_category, "打开项目", "open_project")
        
        # 添加钻孔数据分类
        drill_category = self.add_category("钻孔数据")
        self.add_sub_item(drill_category, "钻孔列表", "drill_list")
        self.add_sub_item(drill_category, "添加钻孔", "add_drill")
        self.add_sub_item(drill_category, "批量导入", "batch_import_drills")
        
        # 添加地层数据分类
        layer_category = self.add_category("地层数据")
        self.add_sub_item(layer_category, "地层列表", "layer_list")
        self.add_sub_item(layer_category, "添加地层", "add_layer")
        self.add_sub_item(layer_category, "地层编码", "layer_codes")
        
        # 添加剖面分析分类
        profile_category = self.add_category("剖面分析")
        self.add_sub_item(profile_category, "剖面图", "profiles")
        self.add_sub_item(profile_category, "添加剖面线", "add_profile_line")
        self.add_sub_item(profile_category, "批量生成", "batch_generate_profiles")
        
        # 添加图形报表分类
        report_category = self.add_category("图形报表")
        self.add_sub_item(report_category, "柱状图", "columnar")
        self.add_sub_item(report_category, "平面图", "plan")
        self.add_sub_item(report_category, "统计报表", "statistics")
        
        # 添加系统设置分类
        system_category = self.add_category("系统设置")
        self.add_sub_item(system_category, "数据库设置", "database_settings")
        self.add_sub_item(system_category, "用户管理", "user_management")
        self.add_sub_item(system_category, "日志查看", "log_viewer")
    
    def expand_all(self):
        """
        展开所有导航项
        """
        self.nav_tree.expandAll()
    
    def collapse_all(self):
        """
        折叠所有导航项
        """
        self.nav_tree.collapseAll()
    
    def toggle_expand_collapse(self):
        """
        切换展开/折叠状态
        """
        # 检查是否所有项都已展开
        all_expanded = True
        for i in range(self.nav_tree.topLevelItemCount()):
            if not self.nav_tree.topLevelItem(i).isExpanded():
                all_expanded = False
                break
        
        # 如果所有项都已展开，则折叠所有项；否则展开所有项
        if all_expanded:
            self.collapse_all()
        else:
            self.expand_all()
    
    def get_selected_item(self):
        """
        获取选中的导航项
        
        Returns:
            QTreeWidgetItem: 选中的导航项，如果没有选中返回None
        """
        selected_items = self.nav_tree.selectedItems()
        if not selected_items:
            return None
        return selected_items[0]
    
    def get_selected_item_data(self):
        """
        获取选中导航项的数据
        
        Returns:
            导航项数据，如果没有选中返回None
        """
        item = self.get_selected_item()
        if item:
            return item.data(0, Qt.UserRole)
        return None
    
    def select_item_by_id(self, item_id):
        """
        根据ID选中导航项
        
        Args:
            item_id: 导航项ID
            
        Returns:
            bool: 是否成功选中
        """
        if item_id in self.nav_items:
            item = self.nav_items[item_id]
            # 展开父项
            parent = item.parent()
            if parent:
                parent.setExpanded(True)
            # 选中项
            self.nav_tree.setCurrentItem(item)
            # 滚动到可见
            self.nav_tree.scrollToItem(item)
            return True
        return False
    
    def clear_navigation(self):
        """
        清空导航树
        """
        self.nav_tree.clear()
        self.nav_items.clear()
    
    def set_navigation_enabled(self, enabled):
        """
        设置导航面板是否可用
        
        Args:
            enabled: 是否可用
        """
        self.nav_tree.setEnabled(enabled)
        self.collapse_button.setEnabled(enabled)
    
    def set_item_visible(self, item_id, visible):
        """
        设置导航项是否可见
        
        Args:
            item_id: 导航项ID
            visible: 是否可见
        """
        if item_id in self.nav_items:
            item = self.nav_items[item_id]
            item.setHidden(not visible)
    
    def set_item_enabled(self, item_id, enabled):
        """
        设置导航项是否可用
        
        Args:
            item_id: 导航项ID
            enabled: 是否可用
        """
        if item_id in self.nav_items:
            item = self.nav_items[item_id]
            item.setDisabled(not enabled)


class ProjectNavigationPanel(NavigationPanel):
    """
    项目导航面板
    针对项目数据的专用导航面板
    """
    
    def __init__(self, parent=None):
        """
        初始化项目导航面板
        
        Args:
            parent: 父控件
        """
        super().__init__(parent)
        
        # 项目相关数据
        self.current_project = None
        
        # 设置默认导航结构
        self.setup_project_navigation()
    
    def setup_project_navigation(self):
        """
        设置项目导航结构
        """
        # 添加项目信息
        self.project_info_item = self.add_nav_item(
            "项目信息", 
            icon=None,
            data={'type': 'project', 'id': 'project_info'}
        )
        
        # 添加钻孔数据分类
        self.drills_category = self.add_category("钻孔数据")
        self.add_sub_item(self.drills_category, "钻孔列表", "drill_list")
        self.add_sub_item(self.drills_category, "钻孔数据管理", "drill_management")
        
        # 添加地层数据分类
        self.layers_category = self.add_category("地层数据")
        self.add_sub_item(self.layers_category, "地层列表", "layer_list")
        self.add_sub_item(self.layers_category, "地层数据管理", "layer_management")
        
        # 添加测试数据分类
        self.test_category = self.add_category("测试数据")
        self.add_sub_item(self.test_category, "原位测试", "field_test")
        self.add_sub_item(self.test_category, "室内试验", "lab_test")
        self.add_sub_item(self.test_category, "样品信息", "sample_info")
        
        # 添加数字化管理分类
        self.digital_category = self.add_category("数字化管理")
        self.add_sub_item(self.digital_category, "钻孔影像资料", "drilling_images")
        
        # 添加图形分析分类
        self.graph_category = self.add_category("图形分析")
        
        # 添加剖面图子项
        self.profiles_item = self.add_sub_item(
            self.graph_category, 
            "剖面图", 
            "profiles"
        )
        
        # 添加柱状图子项
        self.columnar_item = self.add_sub_item(
            self.graph_category, 
            "柱状图", 
            "columnar"
        )
        
        # 添加平面图子项
        self.plan_item = self.add_sub_item(
            self.graph_category, 
            "平面图", 
            "plan"
        )
        
        # 添加报告分类
        self.report_category = self.add_category("报告")
        self.add_sub_item(self.report_category, "报告生成", "report_generate")
        self.add_sub_item(self.report_category, "报告管理", "report_management")
    
    def load_project_data(self, project_data):
        """
        加载项目数据到导航面板
        
        Args:
            project_data: 项目数据字典
        """
        try:
            # 保存当前项目
            self.current_project = project_data
            
            # 更新项目信息显示
            if 'name' in project_data:
                self.project_info_item.setText(0, f"项目信息 - {project_data['name']}")
            
            # 清除现有的钻孔子项
            self._clear_category_children(self.drills_category)
            
            # 添加项目钻孔列表（如果有）
            if 'drills' in project_data and project_data['drills']:
                for drill in project_data['drills']:
                    drill_name = drill.get('name', f"钻孔_{drill.get('id', 'unknown')}")
                    self.add_sub_item(
                        self.drills_category, 
                        drill_name, 
                        f"drill_{drill.get('id', 'unknown')}",
                        data={'type': 'drill', 'drill_id': drill.get('id')}
                    )
            
            # 清除现有的地层子项
            self._clear_category_children(self.layers_category)
            
            # 添加项目地层列表（如果有）
            if 'layers' in project_data and project_data['layers']:
                for layer in project_data['layers']:
                    layer_name = layer.get('name', f"地层_{layer.get('id', 'unknown')}")
                    self.add_sub_item(
                        self.layers_category, 
                        layer_name, 
                        f"layer_{layer.get('id', 'unknown')}",
                        data={'type': 'layer', 'layer_id': layer.get('id')}
                    )
            
            # 清除现有的剖面线子项
            self._clear_category_children(self.profiles_item)
            
            # 添加项目剖面线列表（如果有）
            if 'profiles' in project_data and project_data['profiles']:
                for profile in project_data['profiles']:
                    profile_name = profile.get('name', f"剖面线_{profile.get('id', 'unknown')}")
                    self.add_sub_item(
                        self.profiles_item, 
                        profile_name, 
                        f"profile_{profile.get('id', 'unknown')}",
                        data={'type': 'profile', 'profile_id': profile.get('id')}
                    )
            
            # 展开所有节点
            self.expand_all()
            
            return True
            
        except Exception as e:
            logger.error(f"加载项目数据失败: {str(e)}")
            return False
    
    def _clear_category_children(self, category_item):
        """
        清除分类的所有子项
        
        Args:
            category_item: 分类项
        """
        # 获取分类的子项数量
        child_count = category_item.childCount()
        
        # 移除所有子项（从最后一个开始，避免索引问题）
        for i in range(child_count - 1, -1, -1):
            # 获取子项数据
            child = category_item.child(i)
            child_data = child.data(0, Qt.UserRole)
            
            # 从导航项列表中移除
            if child_data and isinstance(child_data, dict) and 'id' in child_data:
                if child_data['id'] in self.nav_items:
                    del self.nav_items[child_data['id']]
            
            # 移除子项
            category_item.removeChild(child)
    
    def clear_project_data(self):
        """
        清除项目数据
        """
        # 重置项目信息显示
        self.project_info_item.setText(0, "项目信息")
        
        # 清除分类子项
        self._clear_category_children(self.drills_category)
        self._clear_category_children(self.layers_category)
        self._clear_category_children(self.profiles_item)
        
        # 清除当前项目
        self.current_project = None
    
    def update_navigation_by_project_type(self, project_type):
        """
        根据项目类型更新导航
        
        Args:
            project_type: 项目类型
        """
        # 根据项目类型显示/隐藏不同的导航项
        if project_type == "simple":
            # 简单项目，隐藏一些高级功能
            self.set_item_visible("3d_view", False)
        else:
            # 复杂项目，显示所有功能
            self.set_item_visible("3d_view", True)


class NavigationEventHandler:
    """
    导航事件处理器
    用于处理导航面板的事件
    """
    
    def __init__(self, navigation_panel):
        """
        初始化导航事件处理器
        
        Args:
            navigation_panel: 导航面板
        """
        self.navigation_panel = navigation_panel
        
        # 连接信号
        self.navigation_panel.nav_tree.itemClicked.connect(self.on_item_clicked)
        self.navigation_panel.nav_tree.itemDoubleClicked.connect(self.on_item_double_clicked)
        
        # 注册处理函数
        self.handlers = {}
        
        # 设置默认处理函数
        self.set_default_handlers()
    
    def set_default_handlers(self):
        """
        设置默认处理函数
        """
        # 可以在这里注册默认的处理函数
        pass
    
    def register_handler(self, action_id, handler_func):
        """
        注册处理函数
        
        Args:
            action_id: 动作ID
            handler_func: 处理函数
        """
        self.handlers[action_id] = handler_func
    
    def unregister_handler(self, action_id):
        """
        注销处理函数
        
        Args:
            action_id: 动作ID
        """
        if action_id in self.handlers:
            del self.handlers[action_id]
    
    def on_item_clicked(self, item, column):
        """
        导航项点击事件处理
        
        Args:
            item: 点击的导航项
            column: 点击的列
        """
        # 获取导航项数据
        item_data = item.data(0, Qt.UserRole)
        
        if item_data and isinstance(item_data, dict):
            action_id = item_data.get('id')
            
            # 如果有对应的处理函数，则调用
            if action_id and action_id in self.handlers:
                try:
                    # 调用处理函数，传递导航项数据
                    self.handlers[action_id](item_data)
                except Exception as e:
                    logger.error(f"处理导航项点击事件失败: {str(e)}")
    
    def on_item_double_clicked(self, item, column):
        """
        导航项双击事件处理
        
        Args:
            item: 双击的导航项
            column: 双击的列
        """
        # 获取导航项数据
        item_data = item.data(0, Qt.UserRole)
        
        if item_data and isinstance(item_data, dict):
            action_id = f"{item_data.get('id')}_double"
            
            # 优先查找双击特定的处理函数
            if action_id and action_id in self.handlers:
                try:
                    self.handlers[action_id](item_data)
                except Exception as e:
                    logger.error(f"处理导航项双击事件失败: {str(e)}")
            else:
                # 否则使用普通点击的处理函数
                self.on_item_clicked(item, column)


# 示例用法
if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget
    
    # 创建应用程序
    app = QApplication(sys.argv)
    
    # 创建主窗口
    window = QMainWindow()
    window.setWindowTitle("导航面板示例")
    window.resize(800, 600)
    
    # 创建中央部件
    central_widget = QWidget()
    layout = QVBoxLayout(central_widget)
    
    # 创建导航面板
    nav_panel = NavigationPanel()
    nav_panel.setup_default_navigation()
    
    # 添加到布局
    layout.addWidget(nav_panel)
    
    # 设置中央部件
    window.setCentralWidget(central_widget)
    
    # 显示窗口
    window.show()
    
    # 运行应用程序
    sys.exit(app.exec_())