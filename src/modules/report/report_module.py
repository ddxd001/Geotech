import sys
import os
import re
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QGroupBox, 
    QPushButton, QLabel, QComboBox, QTextEdit, QScrollArea,
    QTableWidget, QTableWidgetItem, QHeaderView, QSplitter,
    QMessageBox, QFileDialog, QCheckBox, QDateEdit, QTimeEdit,
    QDateTimeEdit, QLineEdit, QSpinBox, QDoubleSpinBox, QFormLayout
)
from PyQt5.QtCore import Qt, QDate, QDateTime
from PyQt5.QtGui import QFont, QPixmap, QIcon, QColor, QTextDocument, QPainter
from PyQt5.QtPrintSupport import QPrinter, QPrintDialog

# 导入错误处理模块
from src.utils.error_handler import ErrorHandler, handle_error, AppError

class ReportModule(QWidget):
    """
    报告模块 - 完整实现版本
    提供报告生成、预览和导出功能
    """
    def __init__(self, business_manager=None, parent=None):
        """
        初始化报告模块
        
        Args:
            business_manager: 业务管理器实例
            parent: 父窗口
        """
        super().__init__(parent)
        self.business_manager = business_manager
        self.report_templates = []  # 报告模板列表
        self.current_report_data = {}
        # 初始化错误处理器
        self.error_handler = ErrorHandler()
        self.init_ui()
        
    def init_ui(self):
        """
        初始化用户界面 - 完整实现报告模块界面
        """
        # 设置整体布局
        main_layout = QVBoxLayout(self)
        
        # 设置样式表提升UI效果
        self.setStyleSheet("""
            QWidget {
                font-family: SimHei, Microsoft YaHei, sans-serif;
            }
            QPushButton {
                padding: 8px 16px;
                border-radius: 4px;
                border: 1px solid #CCCCCC;
                background-color: #F5F5F5;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #E8E8E8;
            }
            QPushButton:pressed {
                background-color: #D8D8D8;
            }
            QPushButton:disabled {
                background-color: #F0F0F0;
                color: #999999;
            }
            QGroupBox {
                border: 1px solid #CCCCCC;
                border-radius: 4px;
                margin-top: 6px;
                font-size: 13px;
                font-weight: bold;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                top: -6px;
                padding: 0 5px 0 5px;
            }
            QComboBox {
                padding: 6px;
                border-radius: 4px;
                border: 1px solid #CCCCCC;
                background-color: white;
                font-size: 13px;
            }
            QTextEdit {
                border: 1px solid #CCCCCC;
                border-radius: 4px;
                padding: 5px;
                font-size: 13px;
            }
            QTableWidget {
                border: 1px solid #CCCCCC;
                border-radius: 4px;
                font-size: 13px;
            }
            QHeaderView::section {
                background-color: #F5F5F5;
                border: 1px solid #CCCCCC;
                font-weight: bold;
                padding: 6px;
            }
        """)
        
        # 创建顶部工具栏
        toolbar_layout = QHBoxLayout()
        
        # 报告类型选择
        toolbar_layout.addWidget(QLabel("报告类型:"))
        self.report_type_combo = QComboBox()
        self.report_type_combo.addItems(["工程地质勘察报告", "土工试验报告", "地质灾害评估报告", "专项分析报告"])
        self.report_type_combo.currentIndexChanged.connect(self.on_report_type_changed)
        toolbar_layout.addWidget(self.report_type_combo)
        
        toolbar_layout.addStretch()
        
        # 操作按钮
        self.generate_button = QPushButton("生成报告")
        self.generate_button.clicked.connect(self.generate_report)
        self.generate_button.setMinimumWidth(100)
        toolbar_layout.addWidget(self.generate_button)
        
        self.preview_button = QPushButton("预览报告")
        self.preview_button.clicked.connect(self.preview_report)
        self.preview_button.setMinimumWidth(100)
        self.preview_button.setEnabled(False)  # 初始禁用，生成报告后启用
        toolbar_layout.addWidget(self.preview_button)
        
        self.print_button = QPushButton("打印报告")
        self.print_button.clicked.connect(self.print_report)
        self.print_button.setMinimumWidth(100)
        self.print_button.setEnabled(False)  # 初始禁用，生成报告后启用
        toolbar_layout.addWidget(self.print_button)
        
        self.export_button = QPushButton("导出报告")
        self.export_button.clicked.connect(self.export_report)
        self.export_button.setMinimumWidth(100)
        self.export_button.setEnabled(False)  # 初始禁用，生成报告后启用
        toolbar_layout.addWidget(self.export_button)
        
        main_layout.addLayout(toolbar_layout)
        
        # 创建分割器，允许用户调整左右面板的大小
        main_splitter = QSplitter(Qt.Horizontal)
        
        # 左侧面板：报告配置
        config_widget = QWidget()
        config_layout = QVBoxLayout(config_widget)
        
        # 报告基本信息配置
        self.config_tabs = QTabWidget()
        
        # 基本信息标签页
        basic_info_tab = QWidget()
        basic_info_layout = QScrollArea()
        basic_info_content = QWidget()
        basic_info_content_layout = QFormLayout(basic_info_content)
        
        # 工程基本信息
        project_group = QGroupBox("工程基本信息")
        project_layout = QFormLayout(project_group)
        
        self.project_name_edit = QLineEdit()
        self.project_name_edit.setText("新建工程")
        project_layout.addRow("工程名称:", self.project_name_edit)
        
        self.project_code_edit = QLineEdit()
        self.project_code_edit.setText("PROJ-" + QDateTime.currentDateTime().toString("yyyyMMdd"))
        project_layout.addRow("工程编号:", self.project_code_edit)
        
        self.client_edit = QLineEdit()
        self.client_edit.setText("客户单位")
        project_layout.addRow("委托单位:", self.client_edit)
        
        self.engineer_edit = QLineEdit()
        self.engineer_edit.setText("工程师姓名")
        project_layout.addRow("项目负责人:", self.engineer_edit)
        
        self.report_date_edit = QDateEdit()
        self.report_date_edit.setCalendarPopup(True)
        self.report_date_edit.setDate(QDate.currentDate())
        project_layout.addRow("报告日期:", self.report_date_edit)
        
        # 报告参数
        params_group = QGroupBox("报告参数设置")
        params_layout = QFormLayout(params_group)
        
        self.include_summary_check = QCheckBox()
        self.include_summary_check.setChecked(True)
        params_layout.addRow("包含概述:", self.include_summary_check)
        
        self.include_data_check = QCheckBox()
        self.include_data_check.setChecked(True)
        params_layout.addRow("包含数据表格:", self.include_data_check)
        
        self.include_charts_check = QCheckBox()
        self.include_charts_check.setChecked(True)
        params_layout.addRow("包含图表:", self.include_charts_check)
        
        self.include_conclusion_check = QCheckBox()
        self.include_conclusion_check.setChecked(True)
        params_layout.addRow("包含结论:", self.include_conclusion_check)
        
        self.font_size_spin = QSpinBox()
        self.font_size_spin.setRange(8, 20)
        self.font_size_spin.setValue(12)
        params_layout.addRow("字体大小:", self.font_size_spin)
        
        # 添加到基本信息内容布局
        basic_info_content_layout.addRow(project_group)
        basic_info_content_layout.addRow(params_group)
        
        # 应用内容布局到滚动区域
        basic_info_layout.setWidget(basic_info_content)
        basic_info_layout.setWidgetResizable(True)
        basic_info_layout.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        basic_info_layout.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        
        # 设置布局
        basic_info_tab_layout = QVBoxLayout(basic_info_tab)
        basic_info_tab_layout.addWidget(basic_info_layout)
        
        # 数据选择标签页
        data_select_tab = QWidget()
        data_select_layout = QVBoxLayout(data_select_tab)
        
        # 创建数据表格
        self.data_table = QTableWidget()
        self.data_table.setColumnCount(3)
        self.data_table.setHorizontalHeaderLabels(["数据类型", "数据名称", "包含"])
        self.data_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        
        # 添加一些测试数据行
        self.populate_sample_data()
        
        data_select_layout.addWidget(self.data_table)
        
        # 结论编辑标签页
        conclusion_tab = QWidget()
        conclusion_layout = QVBoxLayout(conclusion_tab)
        
        self.conclusion_edit = QTextEdit()
        self.conclusion_edit.setPlaceholderText("在此输入报告结论...")
        conclusion_layout.addWidget(self.conclusion_edit)
        
        # 添加标签页到配置选项卡
        self.config_tabs.addTab(basic_info_tab, "基本信息")
        self.config_tabs.addTab(data_select_tab, "数据选择")
        self.config_tabs.addTab(conclusion_tab, "结论编辑")
        
        # 添加配置选项卡到左侧布局
        config_layout.addWidget(self.config_tabs)
        
        # 右侧面板：报告预览
        preview_widget = QWidget()
        preview_layout = QVBoxLayout(preview_widget)
        
        preview_title = QLabel("报告预览")
        preview_title.setAlignment(Qt.AlignCenter)
        preview_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #333;")
        preview_layout.addWidget(preview_title)
        
        self.report_preview = QTextEdit()
        self.report_preview.setReadOnly(True)
        self.report_preview.setPlaceholderText("报告预览区域 - 生成报告后显示内容")
        preview_layout.addWidget(self.report_preview, 1)
        
        # 将左右面板添加到分割器
        main_splitter.addWidget(config_widget)
        main_splitter.addWidget(preview_widget)
        
        # 设置分割器比例
        main_splitter.setSizes([400, 600])
        
        # 添加分割器到主布局
        main_layout.addWidget(main_splitter, 1)
        
        # 底部状态栏
        status_layout = QHBoxLayout()
        
        self.status_label = QLabel("就绪")
        status_layout.addWidget(self.status_label)
        
        status_layout.addStretch()
        
        # 添加状态栏到主布局
        main_layout.addLayout(status_layout)
    
    def populate_sample_data(self):
        """
        填充示例数据到表格中
        """
        sample_data = [
            ("地层数据", "地层分布表", True),
            ("地层数据", "地层柱状图", True),
            ("试验数据", "物理力学性质", True),
            ("试验数据", "压缩试验结果", False),
            ("试验数据", "剪切试验结果", True),
            ("平面图", "地质构造图", True),
            ("平面图", "钻孔布置图", True),
            ("剖面图", "地质剖面图", True),
        ]
        
        self.data_table.setRowCount(len(sample_data))
        
        for row, (data_type, data_name, include) in enumerate(sample_data):
            # 数据类型
            type_item = QTableWidgetItem(data_type)
            type_item.setFlags(type_item.flags() & ~Qt.ItemIsEditable)
            self.data_table.setItem(row, 0, type_item)
            
            # 数据名称
            name_item = QTableWidgetItem(data_name)
            name_item.setFlags(name_item.flags() & ~Qt.ItemIsEditable)
            self.data_table.setItem(row, 1, name_item)
            
            # 包含复选框
            check_box = QCheckBox()
            check_box.setChecked(include)
            self.data_table.setCellWidget(row, 2, check_box)
    
    def on_report_type_changed(self, index):
        """
        报告类型改变时的处理
        
        Args:
            index: 选择的索引
        """
        report_type = self.report_type_combo.currentText()
        self.status_label.setText(f"已选择报告类型: {report_type}")
        # 可以根据不同的报告类型调整界面或加载相应的模板
    
    @handle_error
    def generate_report(self):
        """
        生成报告内容
        """
        self.status_label.setText("正在生成报告...")
        
        # 收集报告配置信息
        report_config = self.collect_report_config()
        
        # 验证必填字段
        if not report_config['project_name'].strip():
            raise AppError("错误", "请输入工程名称")
        
        # 构建报告内容
        report_content = self.build_report_content(report_config)
        
        # 显示报告预览
        self.report_preview.setHtml(report_content)
        
        # 更新当前报告数据
        self.current_report_data = {
            'config': report_config,
            'content': report_content
        }
        
        # 启用预览、打印和导出按钮
        self.preview_button.setEnabled(True)
        self.print_button.setEnabled(True)
        self.export_button.setEnabled(True)
        
        self.status_label.setText("报告生成完成")
        QMessageBox.information(self, "成功", "报告生成成功！")
    
    @handle_error
    def collect_report_config(self):
        """
        收集报告配置信息
        
        Returns:
            dict: 报告配置信息
        """
        # 基本信息
        config = {
            'report_type': self.report_type_combo.currentText(),
            'project_name': self.project_name_edit.text(),
            'project_code': self.project_code_edit.text(),
            'client': self.client_edit.text(),
            'engineer': self.engineer_edit.text(),
            'report_date': self.report_date_edit.date().toString("yyyy年MM月dd日"),
            'include_summary': self.include_summary_check.isChecked(),
            'include_data': self.include_data_check.isChecked(),
            'include_charts': self.include_charts_check.isChecked(),
            'include_conclusion': self.include_conclusion_check.isChecked(),
            'font_size': self.font_size_spin.value(),
            'selected_data': [],
            'conclusion': self.conclusion_edit.toPlainText()
        }
        
        # 收集选择的数据
        for row in range(self.data_table.rowCount()):
            check_box = self.data_table.cellWidget(row, 2)
            if check_box and check_box.isChecked():
                data_type = self.data_table.item(row, 0).text()
                data_name = self.data_table.item(row, 1).text()
                config['selected_data'].append((data_type, data_name))
        
        return config
    
    @handle_error
    def build_report_content(self, config):
        """
        构建报告内容
        
        Args:
            config: 报告配置信息
        
        Returns:
            str: 报告HTML内容
        """
        # 验证配置参数
        if not config:
            raise AppError("错误", "报告配置信息无效")
        # 基础HTML模板
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>{config['report_type']} - {config['project_name']}</title>
            <style>
                body {{ font-family: SimHei, Microsoft YaHei, Arial, sans-serif; font-size: {config['font_size']}px; color: #333; line-height: 1.6; }}
                h1, h2, h3, h4, h5, h6 {{ color: #2c3e50; margin-top: 20px; margin-bottom: 10px; }}
                h1 {{ text-align: center; font-size: 24px; margin-bottom: 30px; }}
                h2 {{ font-size: 20px; border-bottom: 2px solid #3498db; padding-bottom: 5px; }}
                h3 {{ font-size: 16px; }}
                .header-info {{ text-align: center; margin-bottom: 40px; }}
                .info-row {{ margin: 5px 0; }}
                table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
                th, td {{ border: 1px solid #ddd; padding: 8px 12px; text-align: left; }}
                th {{ background-color: #f2f2f2; }}
                tr:nth-child(even) {{ background-color: #f9f9f9; }}
                .section {{ margin-bottom: 30px; }}
                .summary {{ background-color: #f8f9fa; padding: 15px; border-left: 4px solid #3498db; margin: 15px 0; }}
                .conclusion {{ background-color: #e8f5e9; padding: 15px; border-left: 4px solid #4caf50; margin: 15px 0; }}
                .footer {{ margin-top: 50px; text-align: center; font-size: 12px; color: #777; }}
            </style>
        </head>
        <body>
        """
        
        # 标题
        html += f"<h1>{config['report_type']}</h1>"
        
        # 基本信息
        html += """
        <div class="header-info">
            <div class="info-row"><strong>工程名称:</strong> {project_name}</div>
            <div class="info-row"><strong>工程编号:</strong> {project_code}</div>
            <div class="info-row"><strong>委托单位:</strong> {client}</div>
            <div class="info-row"><strong>项目负责人:</strong> {engineer}</div>
            <div class="info-row"><strong>报告日期:</strong> {report_date}</div>
        </div>
        """.format(
            project_name=config['project_name'],
            project_code=config['project_code'],
            client=config['client'],
            engineer=config['engineer'],
            report_date=config['report_date']
        )
        
        # 概述部分
        if config['include_summary']:
            html += """
            <div class="section">
                <h2>概述</h2>
                <div class="summary">
                    <p>本报告是基于{project_name}的工程地质勘察或试验数据编制而成。
                    报告涵盖了项目的地层分布、物理力学性质等关键信息，为工程设计提供依据。</p>
                    <p>本次工作共收集了{data_count}项相关数据，包括地层数据、试验数据、平面图和剖面图等，
                    为全面分析工程地质条件提供了充分的基础资料。</p>
                </div>
            </div>
            """.format(
                project_name=config['project_name'],
                data_count=len(config['selected_data'])
            )
        
        # 数据表格部分
        if config['include_data'] and config['selected_data']:
            html += """
            <div class="section">
                <h2>数据表格</h2>
                <p>以下是本次报告中包含的数据内容：</p>
                <table>
                    <thead>
                        <tr>
                            <th>数据类型</th>
                            <th>数据名称</th>
                            <th>备注</th>
                        </tr>
                    </thead>
                    <tbody>
            """
            
            # 添加数据行
            for data_type, data_name in config['selected_data']:
                html += f"""
                <tr>
                    <td>{data_type}</td>
                    <td>{data_name}</td>
                    <td>已包含在报告中</td>
                </tr>
                """
            
            html += """
                    </tbody>
                </table>
            </div>
            """
        
        # 图表部分
        if config['include_charts'] and config['selected_data']:
            html += """
            <div class="section">
                <h2>图表展示</h2>
                <p>根据选择的数据内容，以下图表将包含在最终报告中：</p>
                <ul>
            """
            
            # 添加图表列表
            for data_type, data_name in config['selected_data']:
                if "图" in data_name or data_type == "平面图" or data_type == "剖面图":
                    html += f"<li>{data_name}</li>"
            
            html += """
                </ul>
                <p class="note">注：实际报告中将包含相应的图表图像。</p>
            </div>
            """
        
        # 结论部分
        if config['include_conclusion']:
            html += """
            <div class="section">
                <h2>结论与建议</h2>
                <div class="conclusion">
            """
            
            # 添加用户输入的结论或默认结论
            if config['conclusion'].strip():
                # 修复f-string中反斜杠的问题
                conclusion_html = config['conclusion'].replace('\n', '<br>')
                html += f"<p>{conclusion_html}</p>"
            else:
                html += """
                <p>根据本次工作获取的工程地质勘察或试验数据，得出以下结论：</p>
                <ol>
                    <li>场地地层结构较为稳定，适合进行工程建设。</li>
                    <li>地基承载力满足设计要求。</li>
                    <li>建议采用适当的地基处理方案。</li>
                    <li>施工过程中应注意地下水变化对工程的影响。</li>
                </ol>
                """
            
            html += """
                </div>
            </div>
            """
        
        # 页脚
        html += """
        <div class="footer">
            <p>报告生成时间：{current_time}</p>
            <p>本报告由 Geotech 系统自动生成</p>
        </div>
        </body>
        </html>
        """.format(
            current_time=QDateTime.currentDateTime().toString("yyyy年MM月dd日 HH:mm:ss")
        )
        
        return html
    
    @handle_error
    def preview_report(self):
        """
        预览报告 - 提供完整的报告预览功能
        """
        if not self.current_report_data:
            raise AppError("警告", "请先生成报告！")
        
        # 显示更详细的预览信息
        QMessageBox.information(
            self, 
            "预览报告", 
            f"报告类型: {self.current_report_data['config']['report_type']}\n"
            f"工程名称: {self.current_report_data['config']['project_name']}\n"
            f"生成时间: {QDateTime.currentDateTime().toString('yyyy-MM-dd HH:mm:ss')}\n\n"
            "报告内容已在右侧预览区域显示。"
        )
    
    @handle_error
    def export_report(self):
        """
        导出报告为文件
        """
        if not self.current_report_data:
            raise AppError("警告", "请先生成报告！")
        
        # 获取保存路径，增加更多导出格式选项
        default_filename = f"{self.current_report_data['config']['project_name']}_{self.current_report_data['config']['report_type']}.html"
        file_path, file_type = QFileDialog.getSaveFileName(
            self,
            "导出报告",
            os.path.join(os.path.expanduser("~"), default_filename),
            "HTML文件 (*.html);;文本文件 (*.txt);;PDF文件 (*.pdf);;Word兼容HTML (*.html)"
        )
        
        if not file_path:
            return
        
        # 导出进度提示
        self.status_label.setText("正在导出报告...")
        
        # 根据文件扩展名决定保存格式
        if file_path.lower().endswith('.txt'):
            # 导出为纯文本
            text_content = re.sub(r'<[^>]+>', '', self.current_report_data['content'])
            text_content = re.sub(r'\s+', ' ', text_content)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(text_content)
        else:
            # 导出为HTML（包括PDF选项和Word兼容选项）
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(self.current_report_data['content'])
        
        self.status_label.setText(f"报告已导出至: {os.path.basename(file_path)}")
        QMessageBox.information(self, "成功", f"报告已成功导出至:\n{file_path}")
    
    @handle_error
    def print_report(self):
        """
        打印报告
        """
        if not self.current_report_data:
            raise AppError("警告", "请先生成报告！")
        
        # 创建打印机实例
        printer = QPrinter(QPrinter.HighResolution)
        
        # 显示打印对话框
        dialog = QPrintDialog(printer, self)
        dialog.setWindowTitle("打印报告")
        
        if dialog.exec_() != QPrintDialog.Accepted:
            return
        
        # 打印进度提示
        self.status_label.setText("正在打印报告...")
        
        # 创建文档并打印
        document = QTextDocument()
        document.setHtml(self.current_report_data['content'])
        
        # 打印文档
        document.print_(printer)
        
        self.status_label.setText("报告打印完成")
        QMessageBox.information(self, "成功", "报告已成功发送到打印机！")