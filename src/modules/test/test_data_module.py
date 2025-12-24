from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel, QTableWidget, QTableWidgetItem, QHeaderView, QGroupBox, QPushButton, QHBoxLayout, QFileDialog, QComboBox, QMessageBox
from PyQt5.QtCore import Qt, QDateTime
from src.modules.test.geotech_test_module import GeotechTestModule

class TestDataModule(QWidget):
    """
    试验数据模块，用于显示和管理试验数据
    """
    def __init__(self, business_manager=None, parent=None):
        """
        初始化试验数据模块
        
        Args:
            business_manager: 业务管理器实例
            parent: 父控件
        """
        super().__init__(parent)
        self.business_manager = business_manager
        self.geotech_module = GeotechTestModule()
        self.init_ui()
    
    def init_ui(self):
        """
        初始化用户界面
        """
        # 创建主布局
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(20)
        
        # 创建标题
        title_label = QLabel("试验数据管理")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("font-size: 20px; font-weight: bold; color: #333;")
        main_layout.addWidget(title_label)
        
        # 创建导入数据区域
        import_group = QGroupBox("导入试验数据")
        import_layout = QHBoxLayout()
        
        self.format_combobox = QComboBox()
        self.format_combobox.addItems([
            "默认格式",
            "南京土壤仪器厂",
            "理正工程地质勘察软件",
            "华宁岩土勘察软件",
            "公司自用Excel",
            "手动输入(JSON)"
        ])
        
        self.import_button = QPushButton("选择文件导入")
        self.import_button.clicked.connect(self.import_test_data)
        
        import_layout.addWidget(QLabel("选择格式:"))
        import_layout.addWidget(self.format_combobox)
        import_layout.addWidget(self.import_button)
        import_layout.addStretch()
        
        import_group.setLayout(import_layout)
        main_layout.addWidget(import_group)
        
        # 创建试验数据表格
        test_data_group = QGroupBox("试验数据列表")
        test_data_layout = QVBoxLayout()
        
        self.test_data_table = QTableWidget()
        self.test_data_table.setColumnCount(6)
        self.test_data_table.setHorizontalHeaderLabels(["试验编号", "试验类型", "试验日期", "试验地点", "送样单编号", "试验结果"])
        self.test_data_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        
        test_data_layout.addWidget(self.test_data_table)
        test_data_group.setLayout(test_data_layout)
        main_layout.addWidget(test_data_group)
        
        # 创建按钮组
        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()
        
        self.add_test_button = QPushButton("添加试验")
        self.edit_test_button = QPushButton("编辑试验")
        self.delete_test_button = QPushButton("删除试验")
        self.analyze_test_button = QPushButton("分析数据")
        
        buttons_layout.addWidget(self.add_test_button)
        buttons_layout.addWidget(self.edit_test_button)
        buttons_layout.addWidget(self.delete_test_button)
        buttons_layout.addWidget(self.analyze_test_button)
        buttons_layout.addStretch()
        
        main_layout.addLayout(buttons_layout)
        main_layout.addStretch()
        
        # 连接信号槽
        self.add_test_button.clicked.connect(self.add_test)
        self.edit_test_button.clicked.connect(self.edit_test)
        self.delete_test_button.clicked.connect(self.delete_test)
        self.analyze_test_button.clicked.connect(self.analyze_data)
    
    def import_test_data(self):
        """
        导入试验数据
        """
        # 获取选中的格式
        format_text = self.format_combobox.currentText()
        format_map = {
            "默认格式": "default",
            "南京土壤仪器厂": "nanjing_soil",
            "理正工程地质勘察软件": "lizheng",
            "华宁岩土勘察软件": "huaning",
            "公司自用Excel": "company_excel",
            "手动输入(JSON)": "manual"
        }
        import_format = format_map[format_text]
        
        # 设置文件过滤器
        if import_format == "manual":
            file_filter = "JSON Files (*.json)"
        else:
            file_filter = "Excel Files (*.xlsx *.xls)"
        
        # 打开文件选择对话框
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择试验数据文件", "", file_filter
        )
        
        if file_path:
            try:
                # 获取送样单编号（这里可以从文件中提取或让用户输入）
                delivery_code = QFileDialog.getExistingDirectory(
                    self, "选择送样单编号", ""
                ) or f"SY{QDateTime.currentDateTime().toString('yyyyMMdd')}"
                
                # 导入数据
                imported_count = self.geotech_module.import_test_data(
                    file_path, delivery_code, import_format
                )
                
                # 更新试验数据列表
                self.refresh_test_data()
                
                # 显示导入成功信息
                QMessageBox.information(
                    self, "导入成功", f"成功导入{imported_count}条试验数据！"
                )
            except Exception as e:
                QMessageBox.critical(
                    self, "导入失败", f"导入试验数据失败：{str(e)}"
                )
    
    def refresh_test_data(self):
        """
        刷新试验数据列表
        """
        # 清空表格
        self.test_data_table.setRowCount(0)
        
        # 这里可以从数据库中获取最新的试验数据并显示
        # 暂时使用模拟数据
        test_data = [
            ("SY20251207-001", "天然含水率", "2025-12-07", "实验室", "SY20251207", "25.5%"),
            ("SY20251207-002", "天然密度", "2025-12-07", "实验室", "SY20251207", "1.95 g/cm³")
        ]
        
        for i, (test_id, test_type, test_date, location, delivery_code, result) in enumerate(test_data):
            self.test_data_table.insertRow(i)
            self.test_data_table.setItem(i, 0, QTableWidgetItem(test_id))
            self.test_data_table.setItem(i, 1, QTableWidgetItem(test_type))
            self.test_data_table.setItem(i, 2, QTableWidgetItem(test_date))
            self.test_data_table.setItem(i, 3, QTableWidgetItem(location))
            self.test_data_table.setItem(i, 4, QTableWidgetItem(delivery_code))
            self.test_data_table.setItem(i, 5, QTableWidgetItem(result))
    
    def add_test(self):
        """
        添加新试验数据
        """
        row_position = self.test_data_table.rowCount()
        self.test_data_table.insertRow(row_position)
        
        # 添加空单元格
        for col in range(self.test_data_table.columnCount()):
            self.test_data_table.setItem(row_position, col, QTableWidgetItem(""))
    
    def edit_test(self):
        """
        编辑选中的试验数据
        """
        current_row = self.test_data_table.currentRow()
        if current_row >= 0:
            # 这里可以实现编辑逻辑
            print(f"编辑第{current_row}行的试验数据")
    
    def delete_test(self):
        """
        删除选中的试验数据
        """
        current_row = self.test_data_table.currentRow()
        if current_row >= 0:
            self.test_data_table.removeRow(current_row)
    
    def analyze_data(self):
        """
        分析试验数据
        """
        # 这里可以实现数据分析逻辑
        print("分析试验数据")