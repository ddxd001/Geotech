from PyQt5.QtWidgets import QWidget, QVBoxLayout, QGroupBox, QFormLayout, QLineEdit, QComboBox, QDoubleSpinBox, QHBoxLayout, QGridLayout, QTableWidget, QTableWidgetItem, QHeaderView, QPushButton
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QFont
import logging

logger = logging.getLogger(__name__)

class ProfileSettingsModule(QWidget):
    """
    剖面图设置模块
    负责地质剖面图的设置功能
    """
    def __init__(self, business_manager=None, parent=None):
        """
        初始化剖面图设置模块
        
        Args:
            business_manager: 业务管理器实例
            parent: 父控件
        """
        super().__init__(parent)
        
        # 业务管理器
        self.business_manager = business_manager
        self.parent = parent
        
        # 当前项目ID
        self.current_project_id = None
        if business_manager:
            if hasattr(business_manager, 'get_current_project_id'):
                self.current_project_id = business_manager.get_current_project_id()
            elif hasattr(business_manager, 'get_current_project'):
                current_project = business_manager.get_current_project()
                if current_project and hasattr(current_project, 'id'):
                    self.current_project_id = current_project.id
            elif hasattr(business_manager, 'current_project_id'):
                self.current_project_id = business_manager.current_project_id
        
        # 文字样式设置数据存储
        self.text_styles_settings = {
            "标题": {"FontName": "仿宋", "Height":15.0, "WidthScale": 0.7, "ObliqueAngle": 0.0, "Color": 0},
            "层底深度": {"FontName": "仿宋", "Height": 8.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "高程系统": {"FontName": "仿宋", "Height": 6.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "两侧标尺": {"FontName": "仿宋", "Height": 6.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "孔口标注": {"FontName": "仿宋", "Height": 8.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "稳定水位": {"FontName": "仿宋", "Height": 8.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "取样编号": {"FontName": "仿宋", "Height": 8.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "标注栏-动探曲线": {"FontName": "仿宋", "Height": 8.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "土层名称": {"FontName": "仿宋", "Height": 8.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "土层编号": {"FontName": "仿宋", "Height": 8.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "时代岩性": {"FontName": "仿宋", "Height": 8.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "剖线方向": {"FontName": "仿宋", "Height": 8.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "标注栏-第一列": {"FontName": "仿宋", "Height": 8.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
            "标注栏-孔深": {"FontName": "仿宋", "Height": 8.0, "WidthScale": 1.0, "ObliqueAngle": 0.0, "Color": 0},
        }
        
        # 初始化UI
        self.init_ui()
        
        # 连接信号
        self.connect_signals()
    
    def init_ui(self):
        """
        初始化UI界面
        """
        # 主布局
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)
        
        # 创建左侧面板（剖面线选择和关联钻孔）
        left_panel = self.create_left_panel()
        
        # 创建右侧面板（剖面图参数设置）
        right_panel = self.create_right_panel()
        
        # 水平分隔器
        from PyQt5.QtWidgets import QSplitter
        splitter = QSplitter(Qt.Horizontal)
        splitter.setHandleWidth(10)
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        
        # 设置分隔器比例
        splitter.setSizes([250, 750])
        
        main_layout.addWidget(splitter)
    
    def create_left_panel(self):
        """
        创建左侧面板
        包含剖面线选择和关联钻孔功能
        """
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # 剖面线选择组
        profile_group = QGroupBox("剖面线选择")
        profile_layout = QVBoxLayout(profile_group)
        
        # 搜索框
        search_layout = QHBoxLayout()
        search_label = QLabel("搜索:")
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("输入剖面线编号搜索")
        search_layout.addWidget(search_label)
        search_layout.addWidget(self.search_edit)
        profile_layout.addLayout(search_layout)
        
        # 剖面线列表
        self.profile_list = QListWidget()
        self.profile_list.setSelectionMode(QListWidget.SingleSelection)
        profile_layout.addWidget(self.profile_list)
        
        layout.addWidget(profile_group)
        
        # 关联钻孔组
        drill_group = QGroupBox("关联钻孔")
        drill_layout = QVBoxLayout(drill_group)
        
        # 钻孔表格
        self.drill_table = QTableWidget()
        self.drill_table.setColumnCount(5)
        self.drill_table.setHorizontalHeaderLabels([
            "钻孔编号", "X坐标", "Y坐标", "孔口高程", "深度(m)"
        ])
        self.drill_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        drill_layout.addWidget(self.drill_table)
        
        layout.addWidget(drill_group)
        
        # 加载剖面线数据
        self.load_profile_lines()
        
        return panel
    
    def create_right_panel(self):
        """
        创建右侧面板
        包含剖面图参数设置
        """
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # 剖面信息与设置
        info_group = QGroupBox("剖面线信息")
        info_layout = QGridLayout(info_group)
        
        # 长度和高度范围
        self.length_edit = QLineEdit()
        self.length_edit.setReadOnly(True)
        self.length_edit.setStyleSheet("background-color: #f0f0f0;")
        self.height_edit = QLineEdit()
        self.height_edit.setReadOnly(True)
        self.height_edit.setStyleSheet("background-color: #f0f0f0;")
        
        info_layout.addWidget(QLabel("长度 (m):"), 0, 0)
        info_layout.addWidget(self.length_edit, 0, 1)
        info_layout.addWidget(QLabel("高度范围 (m):"), 0, 2)
        info_layout.addWidget(self.height_edit, 0, 3)
        
        layout.addWidget(info_group)
        
        # 适合图框
        frame_group = QGroupBox("适合图框")
        frame_layout = QHBoxLayout(frame_group)
        
        self.frame_size_combo = QComboBox()
        frame_sizes = [
            "A0 841*1189", "A0 1189*841", "A1 594*841", "A1 841*594",
            "A2 420*594", "A2 594*420", "A3 297*420", "A3 420*297",
            "A4 210*297", "A4 297*210", "自定义尺寸"
        ]
        self.frame_size_combo.addItems(frame_sizes)
        frame_layout.addWidget(self.frame_size_combo)
        
        # 自定义尺寸输入
        self.custom_width_edit = QDoubleSpinBox()
        self.custom_width_edit.setRange(100, 2000)
        self.custom_width_edit.setSingleStep(10)
        self.custom_width_edit.setValue(1189)
        self.custom_width_edit.hide()
        self.custom_height_edit = QDoubleSpinBox()
        self.custom_height_edit.setRange(100, 2000)
        self.custom_height_edit.setSingleStep(10)
        self.custom_height_edit.setValue(841)
        self.custom_height_edit.hide()
        
        frame_layout.addWidget(QLabel("长 (mm):"))
        frame_layout.addWidget(self.custom_width_edit)
        frame_layout.addWidget(QLabel("宽 (mm):"))
        frame_layout.addWidget(self.custom_height_edit)
        
        layout.addWidget(frame_group)
        
        # 比例尺设置
        scale_group = QGroupBox("比例尺设置")
        scale_layout = QGridLayout(scale_group)
        
        # 水平比例尺
        scale_layout.addWidget(QLabel("水平比例尺:"), 0, 0)
        self.horizontal_scale_combo = QComboBox()
        horizontal_scales = ["1:100", "1:200", "1:300", "1:400", "1:500", "1:1000", "1:5000"]
        self.horizontal_scale_combo.addItems(horizontal_scales)
        self.horizontal_scale_combo.setCurrentText("1:1000")
        scale_layout.addWidget(self.horizontal_scale_combo, 0, 1)
        
        # 垂直比例尺
        scale_layout.addWidget(QLabel("垂直比例尺:"), 0, 2)
        self.vertical_scale_combo = QComboBox()
        vertical_scales = ["1:50", "1:100", "1:150", "1:200", "1:300", "1:400", "1:500"]
        self.vertical_scale_combo.addItems(vertical_scales)
        self.vertical_scale_combo.setCurrentText("1:200")
        scale_layout.addWidget(self.vertical_scale_combo, 0, 3)
        
        layout.addWidget(scale_group)
        
        # 填充方式设置
        fill_group = QGroupBox("填充方式设置")
        fill_layout = QVBoxLayout(fill_group)
        
        # 创建单选按钮组
        from PyQt5.QtWidgets import QRadioButton, QButtonGroup
        self.fill_button_group = QButtonGroup()
        
        # 满填充选项
        self.full_fill_radio = QRadioButton("满填充（全部地层进行填充）")
        self.full_fill_radio.setChecked(True)  # 默认选择满填充
        self.fill_button_group.addButton(self.full_fill_radio, 0)
        fill_layout.addWidget(self.full_fill_radio)
        
        # 钻孔两侧填充选项
        self.drill_fill_radio = QRadioButton("钻孔两侧填充（钻孔两侧各50个单位宽度用所在层PAT文件填充）")
        self.fill_button_group.addButton(self.drill_fill_radio, 1)
        fill_layout.addWidget(self.drill_fill_radio)
        
        layout.addWidget(fill_group)
        
        # 文字样式设置
        self.text_style_group = QGroupBox("文字样式设置")
        text_style_layout = QVBoxLayout(self.text_style_group)
        
        # 文字样式表格
        self.text_style_table = QTableWidget(0, 5)
        self.text_style_table.setHorizontalHeaderLabels(["文字类型", "字体", "高度", "宽度因子", "颜色"])
        self.text_style_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.text_style_table.setSelectionBehavior(QTableView.SelectRows)
        self.text_style_table.setEditTriggers(QTableView.NoEditTriggers)
        text_style_layout.addWidget(self.text_style_table)
        
        # 文字样式操作按钮
        text_style_buttons_layout = QHBoxLayout()
        self.edit_text_style_btn = QPushButton("编辑文字样式")
        self.load_text_styles_btn = QPushButton("加载文字样式")
        self.save_text_styles_btn = QPushButton("保存文字样式")
        
        text_style_buttons_layout.addWidget(self.edit_text_style_btn)
        text_style_buttons_layout.addWidget(self.load_text_styles_btn)
        text_style_buttons_layout.addWidget(self.save_text_styles_btn)
        
        text_style_layout.addLayout(text_style_buttons_layout)
        
        layout.addWidget(self.text_style_group)
        
        # 加载文字样式设置
        self.load_text_styles()
        
        return panel
    
    def connect_signals(self):
        """
        连接信号
        """
        # 图框尺寸变化信号
        self.frame_size_combo.currentIndexChanged.connect(self.on_frame_size_changed)
        
        # 搜索框信号
        self.search_edit.textChanged.connect(self.on_search_text_changed)
        
        # 剖面线选择变化信号
        self.profile_list.itemSelectionChanged.connect(self.on_profile_selection_changed)
        
        # 文字样式操作信号
        self.edit_text_style_btn.clicked.connect(self.edit_text_style)
        self.load_text_styles_btn.clicked.connect(self.load_text_styles_from_file)
        self.save_text_styles_btn.clicked.connect(self.save_text_styles_to_file)
    
    def on_frame_size_changed(self, index):
        """
        图框尺寸选择变化事件处理
        
        Args:
            index: 选中项的索引
        """
        selected_size = self.frame_size_combo.currentText()
        if selected_size == "自定义尺寸":
            self.custom_width_edit.show()
            self.custom_height_edit.show()
        else:
            self.custom_width_edit.hide()
            self.custom_height_edit.hide()
    
    def on_search_text_changed(self, text):
        """
        搜索框文本变化事件
        
        Args:
            text: 搜索文本
        """
        # 过滤剖面线列表
        for i in range(self.profile_list.count()):
            item = self.profile_list.item(i)
            profile_name = item.text()
            if text.lower() in profile_name.lower():
                item.setHidden(False)
            else:
                item.setHidden(True)
    
    def on_profile_selection_changed(self):
        """
        剖面线选择变化事件
        """
        selected_items = self.profile_list.selectedItems()
        if not selected_items:
            return
        
        profile_id = selected_items[0].data(Qt.UserRole)
        # 这里可以添加加载剖面线相关数据的逻辑
        logger.info(f"选择了剖面线ID: {profile_id}")
    
    def load_profile_lines(self):
        """
        加载剖面线数据
        """
        try:
            # 清空列表
            self.profile_list.clear()
            
            # 从业务管理器获取剖面线数据
            if hasattr(self.business_manager, 'get_profile_lines'):
                profiles = self.business_manager.get_profile_lines()
            elif hasattr(self.business_manager, 'profile_manager') and hasattr(self.business_manager.profile_manager, 'get_profile_lines'):
                profiles = self.business_manager.profile_manager.get_profile_lines()
            else:
                profiles = []
            
            # 添加到列表
            for profile in profiles:
                item = QListWidgetItem(profile.get('profile_name', f"剖面线{profile.get('id')}"))
                item.setData(Qt.UserRole, profile.get('id'))
                self.profile_list.addItem(item)
                
            logger.info(f"成功加载了 {len(profiles)} 条剖面线数据")
        except Exception as e:
            logger.error(f"加载剖面线数据失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
    
    def load_text_styles(self):
        """
        加载文字样式设置到表格中
        """
        # 清空表格
        self.text_style_table.setRowCount(0)
        
        # 加载文字样式设置
        for text_type, style in self.text_styles_settings.items():
            row = self.text_style_table.rowCount()
            self.text_style_table.insertRow(row)
            
            # 文字类型
            type_item = QTableWidgetItem(text_type)
            self.text_style_table.setItem(row, 0, type_item)
            
            # 字体
            font_item = QTableWidgetItem(style["FontName"])
            self.text_style_table.setItem(row, 1, font_item)
            
            # 高度
            height_item = QTableWidgetItem(str(style["Height"]))
            height_item.setTextAlignment(Qt.AlignCenter)
            self.text_style_table.setItem(row, 2, height_item)
            
            # 宽度因子
            width_item = QTableWidgetItem(str(style["WidthScale"]))
            width_item.setTextAlignment(Qt.AlignCenter)
            self.text_style_table.setItem(row, 3, width_item)
            
            # 颜色
            color_item = QTableWidgetItem(str(style["Color"]))
            color_item.setTextAlignment(Qt.AlignCenter)
            self.text_style_table.setItem(row, 4, color_item)
        
        # 从文件加载文字样式设置
        self.load_text_styles_from_file()
    
    def load_text_styles_from_file(self):
        """
        从文件加载文字样式设置
        """
        try:
            import json
            import os
            
            # 确定保存路径
            settings_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "settings")
            settings_file = os.path.join(settings_dir, "text_styles.json")
            
            # 如果文件存在，则加载设置
            if os.path.exists(settings_file):
                with open(settings_file, 'r', encoding='utf-8') as f:
                    loaded_settings = json.load(f)
                    
                # 更新文字样式设置
                self.text_styles_settings.update(loaded_settings)
                logger.info(f"文字样式设置已从文件加载: {settings_file}")
                
                # 更新表格
                self.load_text_styles()
            else:
                logger.info(f"文字样式设置文件不存在，使用默认设置: {settings_file}")
        except Exception as e:
            logger.error(f"从文件加载文字样式设置失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
    
    def save_text_styles_to_file(self):
        """
        保存文字样式设置到文件
        """
        try:
            import json
            import os
            
            # 确定保存路径
            settings_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "settings")
            
            # 确保目录存在
            if not os.path.exists(settings_dir):
                os.makedirs(settings_dir)
            
            settings_file = os.path.join(settings_dir, "text_styles.json")
            
            # 保存设置到文件
            with open(settings_file, 'w', encoding='utf-8') as f:
                json.dump(self.text_styles_settings, f, ensure_ascii=False, indent=4)
            
            logger.info(f"文字样式设置已保存到文件: {settings_file}")
        except Exception as e:
            logger.error(f"保存文字样式设置到文件失败: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
    
    def edit_text_style(self):
        """
        编辑文字样式
        """
        selected_rows = self.text_style_table.selectionModel().selectedRows()
        if not selected_rows:
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.warning(self, "警告", "请先选择要编辑的文字样式")
            return
        
        row = selected_rows[0].row()
        text_type = self.text_style_table.item(row, 0).text()
        current_style = self.text_styles_settings.get(text_type, {})
        
        # 这里可以添加文字样式编辑对话框的逻辑
        logger.info(f"编辑文字样式: {text_type}")
