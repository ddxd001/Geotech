from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel, QGroupBox, QPushButton, QHBoxLayout, QSplitter
from PyQt5.QtCore import Qt

class PlanModule(QWidget):
    """
    平面图模块，用于显示和管理平面图
    """
    def __init__(self, business_manager=None, parent=None):
        """
        初始化平面图模块
        
        Args:
            business_manager: 业务管理器实例
            parent: 父控件
        """
        super().__init__(parent)
        self.business_manager = business_manager
        self.init_ui()
    
    def init_ui(self):
        """
        初始化用户界面
        """
        # 创建主布局
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(20)
        
        # 创建标题
        title_label = QLabel("平面图管理")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("font-size: 20px; font-weight: bold; color: #333;")
        main_layout.addWidget(title_label)
        
        # 创建平面图显示区域
        plan_group = QGroupBox("平面图显示")
        plan_layout = QVBoxLayout()
        
        # 创建简化的平面图显示区域
        self.plan_display = QLabel("平面图显示区域")
        self.plan_display.setAlignment(Qt.AlignCenter)
        self.plan_display.setStyleSheet("background-color: #f0f0f0; border: 1px solid #ddd; min-height: 400px;")
        
        plan_layout.addWidget(self.plan_display)
        plan_group.setLayout(plan_layout)
        main_layout.addWidget(plan_group)
        
        # 创建工具按钮组
        tools_layout = QHBoxLayout()
        tools_layout.addStretch()
        
        self.add_point_button = QPushButton("添加点")
        self.add_line_button = QPushButton("添加线")
        self.add_area_button = QPushButton("添加区域")
        self.zoom_in_button = QPushButton("放大")
        self.zoom_out_button = QPushButton("缩小")
        self.reset_view_button = QPushButton("重置视图")
        
        tools_layout.addWidget(self.add_point_button)
        tools_layout.addWidget(self.add_line_button)
        tools_layout.addWidget(self.add_area_button)
        tools_layout.addWidget(self.zoom_in_button)
        tools_layout.addWidget(self.zoom_out_button)
        tools_layout.addWidget(self.reset_view_button)
        tools_layout.addStretch()
        
        main_layout.addLayout(tools_layout)
        main_layout.addStretch()
        
        # 连接信号槽
        self.add_point_button.clicked.connect(self.add_point)
        self.add_line_button.clicked.connect(self.add_line)
        self.add_area_button.clicked.connect(self.add_area)
        self.zoom_in_button.clicked.connect(self.zoom_in)
        self.zoom_out_button.clicked.connect(self.zoom_out)
        self.reset_view_button.clicked.connect(self.reset_view)
    
    def add_point(self):
        """
        添加点
        """
        print("添加点")
        self.plan_display.setText("添加点模式")
    
    def add_line(self):
        """
        添加线
        """
        print("添加线")
        self.plan_display.setText("添加线模式")
    
    def add_area(self):
        """
        添加区域
        """
        print("添加区域")
        self.plan_display.setText("添加区域模式")
    
    def zoom_in(self):
        """
        放大视图
        """
        print("放大视图")
        self.plan_display.setText("视图已放大")
    
    def zoom_out(self):
        """
        缩小视图
        """
        print("缩小视图")
        self.plan_display.setText("视图已缩小")
    
    def reset_view(self):
        """
        重置视图
        """
        print("重置视图")
        self.plan_display.setText("平面图显示区域")