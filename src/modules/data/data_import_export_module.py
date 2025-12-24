import sys
import os
import csv
import json
from datetime import datetime
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QPushButton, QLabel,
    QComboBox, QFileDialog, QMessageBox, QProgressDialog, QTabWidget,
    QCheckBox, QTableWidget, QTableWidgetItem, QHeaderView, QSplitter,
    QGridLayout, QFrame
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QUrl
from PyQt5.QtGui import QFont, QColor, QDesktopServices

# 导入错误处理模块
from utils.error_handler import ErrorHandler, handle_error, AppError
# 导入安全管理器
from utils.security_manager import SECURITY_MANAGER, secure_access, audit_log

class ImportExportThread(QThread):
    """
    后台导入导出线程，避免UI卡顿，支持数据加密解密
    """
    progress = pyqtSignal(int)
    finished = pyqtSignal(bool, str)
    error = pyqtSignal(str)
    
    def __init__(self, operation_type, data=None, file_path=None, options=None):
        """
        初始化导入导出线程
        
        Args:
            operation_type: 操作类型 ('import' 或 'export')
            data: 导出的数据
            file_path: 文件路径
            options: 操作选项
        """
        super().__init__()
        self.operation_type = operation_type
        self.data = data
        self.file_path = file_path
        self.options = options or {}
        self.running = True
        # 添加加密解密支持
        self.encrypt = self.options.get('encrypt', False)
        self.decrypt = self.options.get('decrypt', False)
    
    def run(self):
        """
        线程运行函数，支持加密导出和解密导入
        """
        try:
            if self.operation_type == 'export':
                if self.encrypt:
                    # 加密导出模式
                    temp_file = self.file_path + '.tmp'
                    
                    # 先导出到临时文件
                    original_path = self.file_path
                    self.file_path = temp_file
                    self._export_data()
                    
                    # 读取临时文件并加密
                    if os.path.exists(temp_file):
                        with open(temp_file, 'r', encoding='utf-8') as f:
                            content = f.read()
                        
                        # 加密数据
                        encrypted_content = SECURITY_MANAGER.encrypt_data(content)
                        
                        # 保存加密数据到目标文件
                        with open(original_path, 'w', encoding='utf-8') as f:
                            f.write(encrypted_content)
                        
                        # 删除临时文件
                        os.remove(temp_file)
                        
                        self.progress.emit(95)
                        self.finished.emit(True, original_path)
                else:
                    # 普通导出模式
                    self._export_data()
            elif self.operation_type == 'import':
                if self.decrypt:
                    # 解密导入模式
                    # 先读取并解密文件内容
                    with open(self.file_path, 'r', encoding='utf-8') as f:
                        encrypted_content = f.read()
                    
                    self.progress.emit(30)
                    
                    # 解密数据
                    decrypted_content = SECURITY_MANAGER.decrypt_data(encrypted_content)
                    
                    self.progress.emit(60)
                    
                    # 临时保存解密后的数据
                    temp_file = self.file_path + '.tmp'
                    with open(temp_file, 'w', encoding='utf-8') as f:
                        f.write(decrypted_content)
                    
                    # 使用临时文件进行导入
                    original_path = self.file_path
                    self.file_path = temp_file
                    self._import_data()
                    
                    # 删除临时文件
                    if os.path.exists(temp_file):
                        os.remove(temp_file)
                else:
                    # 普通导入模式
                    self._import_data()
        except Exception as e:
            # 清理临时文件
            if hasattr(self, 'file_path') and self.file_path.endswith('.tmp') and os.path.exists(self.file_path):
                try:
                    os.remove(self.file_path)
                except:
                    pass
            self.error.emit(str(e))
    
    def stop(self):
        """
        停止线程
        """
        self.running = False
    
    def _export_data(self):
        """
        导出数据实现
        """
        try:
            file_ext = os.path.splitext(self.file_path)[1].lower()
            
            if file_ext == '.csv':
                self._export_to_csv()
            elif file_ext == '.json':
                self._export_to_json()
            else:
                raise AppError("不支持的格式", f"不支持导出到 {file_ext} 格式")
        except Exception as e:
            self.error.emit(str(e))
    
    def _import_data(self):
        """
        导入数据实现
        """
        try:
            file_ext = os.path.splitext(self.file_path)[1].lower()
            
            if file_ext == '.csv':
                self._import_from_csv()
            elif file_ext == '.json':
                self._import_from_json()
            else:
                raise AppError("不支持的格式", f"不支持从 {file_ext} 格式导入")
        except Exception as e:
            self.error.emit(str(e))
    
    def _export_to_csv(self):
        """
        导出到CSV文件
        """
        try:
            # 更新进度
            self.progress.emit(10)
            
            if not self.data:
                raise AppError("错误", "没有数据可导出")
            
            # 确定列名
            if isinstance(self.data, list) and self.data:
                # 获取所有可能的字段
                all_fields = set()
                for item in self.data:
                    if isinstance(item, dict):
                        all_fields.update(item.keys())
                fieldnames = sorted(list(all_fields))
                
                # 写入CSV文件
                with open(self.file_path, 'w', newline='', encoding='utf-8-sig') as csvfile:
                    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                    writer.writeheader()
                    
                    total = len(self.data)
                    for i, row in enumerate(self.data):
                        if not self.running:
                            return
                        writer.writerow(row)
                        self.progress.emit(30 + int(60 * (i + 1) / total))
                
                self.progress.emit(100)
                self.finished.emit(True, self.file_path)
            else:
                raise AppError("错误", "数据格式不正确")
        except Exception as e:
            self.error.emit(str(e))
    
    def _export_to_json(self):
        """
        导出到JSON文件
        """
        try:
            self.progress.emit(30)
            
            with open(self.file_path, 'w', encoding='utf-8') as jsonfile:
                json.dump(self.data, jsonfile, ensure_ascii=False, indent=2, default=str)
            
            self.progress.emit(100)
            self.finished.emit(True, self.file_path)
        except Exception as e:
            self.error.emit(str(e))
    
    def _import_from_csv(self):
        """
        从CSV文件导入
        """
        try:
            self.progress.emit(20)
            
            imported_data = []
            with open(self.file_path, 'r', encoding='utf-8-sig') as csvfile:
                reader = csv.DictReader(csvfile)
                rows = list(reader)
                
                total = len(rows)
                for i, row in enumerate(rows):
                    if not self.running:
                        return
                    imported_data.append(row)
                    self.progress.emit(40 + int(50 * (i + 1) / total))
            
            self.progress.emit(100)
            self.finished.emit(True, json.dumps(imported_data))
        except Exception as e:
            self.error.emit(str(e))
    
    def _import_from_json(self):
        """
        从JSON文件导入
        """
        try:
            self.progress.emit(50)
            
            with open(self.file_path, 'r', encoding='utf-8') as jsonfile:
                imported_data = json.load(jsonfile)
            
            self.progress.emit(100)
            self.finished.emit(True, json.dumps(imported_data))
        except Exception as e:
            self.error.emit(str(e))

class DataImportExportModule(QWidget):
    """
    数据导入导出模块
    提供统一的数据导入导出功能，并集成安全机制
    """
    # 定义信号
    data_imported = pyqtSignal(list, str)  # 数据导入完成信号
    
    def __init__(self, business_manager=None, current_user=None, current_user_role=None, parent=None):
        """
        初始化数据导入导出模块
        
        Args:
            business_manager: 业务管理器实例
            current_user: 当前用户名
            current_user_role: 当前用户角色
            parent: 父窗口
        """
        super().__init__(parent)
        self.business_manager = business_manager
        self.error_handler = ErrorHandler()
        self.current_data_type = ""
        self.current_thread = None
        self.current_user = current_user
        self.current_user_role = current_user_role
        self.init_ui()
    
    def init_ui(self):
        """
        初始化用户界面
        """
        # 设置整体布局
        main_layout = QVBoxLayout(self)
        
        # 设置样式表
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
                min-width: 120px;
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
        
        # 数据类型选择
        toolbar_layout.addWidget(QLabel("数据类型:"))
        self.data_type_combo = QComboBox()
        self.data_type_combo.addItems(["试验数据", "地层数据", "平面图数据", "报告模板"])
        self.data_type_combo.currentIndexChanged.connect(self.on_data_type_changed)
        toolbar_layout.addWidget(self.data_type_combo)
        
        toolbar_layout.addStretch()
        
        # 操作按钮
        self.import_button = QPushButton("导入数据")
        self.import_button.clicked.connect(self.import_data)
        self.import_button.setMinimumWidth(100)
        toolbar_layout.addWidget(self.import_button)
        
        self.export_button = QPushButton("导出数据")
        self.export_button.clicked.connect(self.export_data)
        self.export_button.setMinimumWidth(100)
        toolbar_layout.addWidget(self.export_button)
        
        self.export_template_button = QPushButton("导出模板")
        self.export_template_button.clicked.connect(self.export_template)
        self.export_template_button.setMinimumWidth(100)
        toolbar_layout.addWidget(self.export_template_button)
        
        main_layout.addLayout(toolbar_layout)
        
        # 创建安全选项组
        security_group = QGroupBox("安全选项")
        security_layout = QHBoxLayout()
        
        self.encrypt_checkbox = QCheckBox("加密导出")
        self.decrypt_checkbox = QCheckBox("解密导入")
        
        security_layout.addWidget(self.encrypt_checkbox)
        security_layout.addWidget(self.decrypt_checkbox)
        security_layout.addStretch()
        security_group.setLayout(security_layout)
        
        main_layout.addWidget(security_group)
        
        # 创建分割器
        main_splitter = QSplitter(Qt.Vertical)
        
        # 上方：导入导出选项
        options_widget = QWidget()
        options_layout = QHBoxLayout(options_widget)
        
        # 导入选项
        import_group = QGroupBox("导入选项")
        import_group_layout = QVBoxLayout(import_group)
        
        # 导入选项内容
        import_content_layout = QGridLayout()
        
        self.import_format_combo = QComboBox()
        self.import_format_combo.addItems(["CSV 文件 (*.csv)", "JSON 文件 (*.json)"])
        import_content_layout.addWidget(QLabel("导入格式:"), 0, 0)
        import_content_layout.addWidget(self.import_format_combo, 0, 1)
        
        self.skip_header_check = QCheckBox("跳过第一行")
        self.skip_header_check.setChecked(True)
        import_content_layout.addWidget(self.skip_header_check, 1, 0, 1, 2)
        
        self.create_import_button = QPushButton("浏览...")
        self.create_import_button.clicked.connect(self.browse_import_file)
        import_content_layout.addWidget(self.create_import_button, 2, 0, 1, 2)
        
        self.import_file_label = QLabel("未选择文件")
        self.import_file_label.setStyleSheet("color: #666; font-style: italic;")
        import_content_layout.addWidget(self.import_file_label, 3, 0, 1, 2)
        
        import_group_layout.addLayout(import_content_layout)
        
        # 导出选项
        export_group = QGroupBox("导出选项")
        export_group_layout = QVBoxLayout(export_group)
        
        # 导出选项内容
        export_content_layout = QGridLayout()
        
        self.export_format_combo = QComboBox()
        self.export_format_combo.addItems(["CSV 文件 (*.csv)", "JSON 文件 (*.json)"])
        export_content_layout.addWidget(QLabel("导出格式:"), 0, 0)
        export_content_layout.addWidget(self.export_format_combo, 0, 1)
        
        self.include_headers_check = QCheckBox("包含表头")
        self.include_headers_check.setChecked(True)
        export_content_layout.addWidget(self.include_headers_check, 1, 0, 1, 2)
        
        self.include_metadata_check = QCheckBox("包含元数据")
        self.include_metadata_check.setChecked(False)
        export_content_layout.addWidget(self.include_metadata_check, 2, 0, 1, 2)
        
        export_group_layout.addLayout(export_content_layout)
        
        # 添加到选项布局
        options_layout.addWidget(import_group)
        options_layout.addWidget(export_group)
        
        # 下方：预览区域
        preview_group = QGroupBox("数据预览")
        preview_group_layout = QVBoxLayout(preview_group)
        
        self.data_preview_table = QTableWidget()
        self.data_preview_table.setColumnCount(3)
        self.data_preview_table.setHorizontalHeaderLabels(["字段名", "数据类型", "示例值"])
        self.data_preview_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        preview_group_layout.addWidget(self.data_preview_table)
        
        # 添加到分割器
        main_splitter.addWidget(options_widget)
        main_splitter.addWidget(preview_group)
        
        # 设置分割器比例
        main_splitter.setSizes([300, 500])
        
        # 添加分割器到主布局
        main_layout.addWidget(main_splitter, 1)
        
        # 底部状态栏
        status_layout = QHBoxLayout()
        
        self.status_label = QLabel("就绪")
        status_layout.addWidget(self.status_label)
        
        status_layout.addStretch()
        
        main_layout.addLayout(status_layout)
        
        # 初始化预览数据
        self.update_preview_data()
    
    def on_data_type_changed(self, index):
        """
        数据类型改变时的处理
        
        Args:
            index: 选择的索引
        """
        self.current_data_type = self.data_type_combo.currentText()
        self.status_label.setText(f"已选择数据类型: {self.current_data_type}")
        self.update_preview_data()
    
    def update_preview_data(self):
        """
        更新预览数据结构
        """
        # 清空表格
        self.data_preview_table.setRowCount(0)
        
        # 根据数据类型显示对应的预览结构
        data_type = self.data_type_combo.currentText()
        
        if data_type == "试验数据":
            sample_fields = [
                ("sample_id", "文本", "S-001"),
                ("sample_name", "文本", "标准试样1"),
                ("test_date", "日期", "2024-01-15"),
                ("test_type", "文本", "压缩试验"),
                ("soil_type", "文本", "粘性土"),
                ("moisture_content", "数值", "22.5"),
                ("dry_density", "数值", "1.8"),
                ("void_ratio", "数值", "0.65"),
                ("notes", "文本", "试验条件良好")
            ]
        elif data_type == "地层数据":
            sample_fields = [
                ("layer_id", "文本", "L-001"),
                ("layer_name", "文本", "粉质粘土"),
                ("depth_from", "数值", "0.0"),
                ("depth_to", "数值", "3.5"),
                ("description", "文本", "灰色，可塑状"),
                ("bearing_capacity", "数值", "120"),
                ("permeability", "文本", "低"),
                ("recommended_foundation", "文本", "天然地基")
            ]
        elif data_type == "平面图数据":
            sample_fields = [
                ("element_id", "文本", "P-001"),
                ("element_type", "文本", "point"),
                ("name", "文本", "控制点1"),
                ("x", "数值", "1000.5"),
                ("y", "数值", "2000.7"),
                ("z", "数值", "50.2"),
                ("color", "文本", "#FF0000"),
                ("description", "文本", "主要控制点")
            ]
        elif data_type == "报告模板":
            sample_fields = [
                ("template_id", "文本", "T-001"),
                ("template_name", "文本", "标准报告模板"),
                ("template_type", "文本", "工程地质勘察报告"),
                ("sections", "JSON", '{"summary":true,"data":true}'),
                ("created_at", "日期", "2024-01-01"),
                ("created_by", "文本", "系统管理员"),
                ("is_active", "布尔值", "true")
            ]
        else:
            sample_fields = []
        
        # 填充表格
        self.data_preview_table.setRowCount(len(sample_fields))
        for row, (field_name, field_type, example) in enumerate(sample_fields):
            # 字段名
            name_item = QTableWidgetItem(field_name)
            name_item.setFlags(name_item.flags() & ~Qt.ItemIsEditable)
            self.data_preview_table.setItem(row, 0, name_item)
            
            # 数据类型
            type_item = QTableWidgetItem(field_type)
            type_item.setFlags(type_item.flags() & ~Qt.ItemIsEditable)
            self.data_preview_table.setItem(row, 1, type_item)
            
            # 示例值
            example_item = QTableWidgetItem(example)
            example_item.setFlags(example_item.flags() & ~Qt.ItemIsEditable)
            self.data_preview_table.setItem(row, 2, example_item)
    
    @handle_error
    def browse_import_file(self):
        """
        浏览导入文件
        """
        # 根据选择的格式过滤文件
        current_format = self.import_format_combo.currentText()
        if "CSV" in current_format:
            file_filter = "CSV 文件 (*.csv)"
            default_ext = ".csv"
        else:
            file_filter = "JSON 文件 (*.json)"
            default_ext = ".json"
        
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择导入文件",
            "",
            file_filter
        )
        
        if file_path:
            self.import_file_label.setText(os.path.basename(file_path))
            self.current_import_file = file_path
            self.status_label.setText(f"已选择导入文件: {os.path.basename(file_path)}")
    
    @handle_error
    @secure_access('user', 'data', 'write')
    @audit_log(user_id_param='current_user')
    def import_data(self):
        """
        导入数据
        集成安全检查和审计日志
        """
        # 检查用户权限
        if not self.check_permission('data', 'write'):
            raise AppError("权限不足", "您没有权限导入数据")
        
        if not hasattr(self, 'current_import_file') or not self.current_import_file:
            raise AppError("错误", "请先选择导入文件")
        
        # 检查文件是否存在
        if not os.path.exists(self.current_import_file):
            raise AppError("错误", "选择的文件不存在")
        
        # 显示进度对话框
        progress_dialog = QProgressDialog("正在导入数据...", "取消", 0, 100, self)
        progress_dialog.setWindowTitle("导入进度")
        progress_dialog.setWindowModality(Qt.WindowModal)
        progress_dialog.setMinimumDuration(0)
        progress_dialog.setValue(0)
        
        # 设置选项
        options = {
            'skip_header': self.skip_header_check.isChecked(),
            'data_type': self.data_type_combo.currentText(),
            'decrypt': hasattr(self, 'decrypt_checkbox') and self.decrypt_checkbox.isChecked()
        }
        
        # 创建并启动线程
        self.current_thread = ImportExportThread(
            'import',
            file_path=self.current_import_file,
            options=options
        )
        
        # 连接信号
        self.current_thread.progress.connect(progress_dialog.setValue)
        self.current_thread.finished.connect(self.on_import_finished)
        self.current_thread.error.connect(self.on_import_error)
        
        # 启动线程
        self.current_thread.start()
        
        # 等待线程完成
        if progress_dialog.exec_() == QProgressDialog.Rejected:
            # 用户取消了操作
            if self.current_thread and self.current_thread.isRunning():
                self.current_thread.stop()
                self.current_thread.wait()
                self.status_label.setText("导入操作已取消")
    
    def on_import_finished(self, success, result):
        """
        导入完成回调，包含审计日志记录
        
        Args:
            success: 是否成功
            result: 结果数据（JSON字符串）或错误信息
        """
        decrypt_mode = hasattr(self, 'decrypt_checkbox') and self.decrypt_checkbox.isChecked()
        
        if success:
            try:
                # 解析导入的数据
                imported_data = json.loads(result)
                
                # 发送导入完成信号
                self.data_imported.emit(imported_data, self.data_type_combo.currentText())
                
                # 记录审计日志
                SECURITY_MANAGER.log_audit_event(
                    user_id=self.current_user or "unknown",
                    action=f"import_{'decrypted' if decrypt_mode else 'normal'}",
                    resource=self.data_type_combo.currentText(),
                    success=True,
                    details={"file_path": self.current_import_file, "record_count": len(imported_data)}
                )
                
                self.status_label.setText(f"成功导入 {len(imported_data)} 条数据")
                QMessageBox.information(
                    self, 
                    "成功", 
                    f"数据{'解密导入' if decrypt_mode else '导入'}成功！\n"\n                    f"共导入 {len(imported_data)} 条记录。\n"\n                    f"数据类型: {self.data_type_combo.currentText()}"
                )
            except Exception as e:
                self.error_handler.handle_error(str(e))
        else:
            # 记录失败日志
            SECURITY_MANAGER.log_audit_event(
                user_id=self.current_user or "unknown",
                action=f"import_{'decrypted' if decrypt_mode else 'normal'}",
                resource=self.data_type_combo.currentText(),
                success=False,
                details={"file_path": self.current_import_file, "error": str(result)}
            )
            self.status_label.setText("导入失败")
    
    def on_import_error(self, error_message):
        """
        导入错误回调
        
        Args:
            error_message: 错误信息
        """
        self.error_handler.handle_error(error_message)
        self.status_label.setText("导入失败")
    
    @handle_error
    @secure_access('user', 'data', 'write')
    @audit_log(user_id_param='current_user')
    def export_data(self):
        """
        导出数据
        集成安全检查和审计日志
        """
        # 检查用户权限
        if not self.check_permission('data', 'write'):
            raise AppError("权限不足", "您没有权限导出数据")
        
        # 获取导出格式
        current_format = self.export_format_combo.currentText()
        if "CSV" in current_format:
            file_filter = "CSV 文件 (*.csv)"
            default_ext = ".csv"
        else:
            file_filter = "JSON 文件 (*.json)"
            default_ext = ".json"
        
        # 获取保存路径
        data_type = self.data_type_combo.currentText()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_filename = f"{data_type}_{timestamp}{default_ext}"
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "导出数据",
            default_filename,
            file_filter
        )
        
        if not file_path:
            return
        
        # 这里应该从业务管理器获取实际数据
        # 由于是示例，我们生成一些模拟数据
        sample_data = self._generate_sample_data(data_type)
        
        # 如果包含元数据，添加额外信息
        if self.include_metadata_check.isChecked():
            # 可以在这里添加元数据
            pass
        
        # 是否加密导出
        encrypt_data = hasattr(self, 'encrypt_checkbox') and self.encrypt_checkbox.isChecked()
        
        # 显示进度对话框
        progress_dialog = QProgressDialog("正在导出数据...", "取消", 0, 100, self)
        progress_dialog.setWindowTitle("导出进度")
        progress_dialog.setWindowModality(Qt.WindowModal)
        progress_dialog.setMinimumDuration(0)
        progress_dialog.setValue(0)
        
        # 设置选项
        options = {
            'include_headers': self.include_headers_check.isChecked(),
            'encrypt': encrypt_data
        }
        
        # 创建并启动线程
        self.current_thread = ImportExportThread(
            'export',
            data=sample_data,
            file_path=file_path,
            options=options
        )
        
        # 连接信号
        self.current_thread.progress.connect(progress_dialog.setValue)
        self.current_thread.finished.connect(self.on_export_finished)
        self.current_thread.error.connect(self.on_export_error)
        
        # 启动线程
        self.current_thread.start()
        
        # 等待线程完成
        if progress_dialog.exec_() == QProgressDialog.Rejected:
            # 用户取消了操作
            if self.current_thread and self.current_thread.isRunning():
                self.current_thread.stop()
                self.current_thread.wait()
                self.status_label.setText("导出操作已取消")
    
    def check_permission(self, resource, permission):
        """
        检查用户权限
        
        Args:
            resource: 资源标识
            permission: 权限类型
            
        Returns:
            bool: 是否有权限
        """
        if not self.current_user_role:
            return False
        
        return SECURITY_MANAGER.check_permission(self.current_user_role, resource, permission)
    
    def on_export_finished(self, success, file_path):
        """
        导出完成回调，包含审计日志记录
        
        Args:
            success: 是否成功
            file_path: 导出的文件路径或错误信息
        """
        encrypt_mode = hasattr(self, 'encrypt_checkbox') and self.encrypt_checkbox.isChecked()
        
        if success:
            # 记录审计日志
            SECURITY_MANAGER.log_audit_event(
                user_id=self.current_user or "unknown",
                action=f"export_{'encrypted' if encrypt_mode else 'normal'}",
                resource=self.export_format_combo.currentText(),
                success=True,
                details={"file_path": file_path}
            )
            
            self.status_label.setText(f"成功导出至: {os.path.basename(file_path)}")
            
            # 询问是否打开文件
            reply = QMessageBox.question(
                self, 
                "成功", 
                f"数据{'加密导出' if encrypt_mode else '导出'}成功！\n"\n                f"文件路径: {file_path}\n\n"\n                "是否打开文件？",
                QMessageBox.Yes | QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                QDesktopServices.openUrl(QUrl.fromLocalFile(file_path))
        else:
            # 记录失败日志
            SECURITY_MANAGER.log_audit_event(
                user_id=self.current_user or "unknown",
                action=f"export_{'encrypted' if encrypt_mode else 'normal'}",
                resource=self.export_format_combo.currentText(),
                success=False,
                details={"error": str(file_path)}
            )
            self.status_label.setText("导出失败")
    
    def on_export_error(self, error_message):
        """
        导出错误回调
        
        Args:
            error_message: 错误信息
        """
        self.error_handler.handle_error(error_message)
        self.status_label.setText("导出失败")
    
    @handle_error
    def export_template(self):
        """
        导出数据模板
        """
        # 获取导出格式
        current_format = self.export_format_combo.currentText()
        if "CSV" in current_format:
            file_filter = "CSV 文件 (*.csv)"
            default_ext = ".csv"
        else:
            file_filter = "JSON 文件 (*.json)"
            default_ext = ".json"
        
        # 获取保存路径
        data_type = self.data_type_combo.currentText()
        default_filename = f"{data_type}_模板{default_ext}"
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "导出模板",
            default_filename,
            file_filter
        )
        
        if not file_path:
            return
        
        # 生成模板数据（只有表头和一行示例数据）
        template_data = self._generate_template_data(data_type)
        
        # 显示进度对话框
        progress_dialog = QProgressDialog("正在导出模板...", "取消", 0, 100, self)
        progress_dialog.setWindowTitle("导出进度")
        progress_dialog.setWindowModality(Qt.WindowModal)
        progress_dialog.setMinimumDuration(0)
        progress_dialog.setValue(0)
        
        # 创建并启动线程
        self.current_thread = ImportExportThread(
            'export',
            data=template_data,
            file_path=file_path,
            options={}
        )
        
        # 连接信号
        self.current_thread.progress.connect(progress_dialog.setValue)
        self.current_thread.finished.connect(self.on_template_export_finished)
        self.current_thread.error.connect(self.on_export_error)
        
        # 启动线程
        self.current_thread.start()
        
        # 等待线程完成
        if progress_dialog.exec_() == QProgressDialog.Rejected:
            if self.current_thread and self.current_thread.isRunning():
                self.current_thread.stop()
                self.current_thread.wait()
                self.status_label.setText("模板导出操作已取消")
    
    def on_template_export_finished(self, success, file_path):
        """
        模板导出完成回调
        
        Args:
            success: 是否成功
            file_path: 导出的文件路径
        """
        if success:
            self.status_label.setText(f"成功导出模板至: {os.path.basename(file_path)}")
            QMessageBox.information(
                self, 
                "成功", 
                f"数据模板导出成功！\n"\n                f"文件路径: {file_path}\n\n"\n                "请按照模板格式填写数据后进行导入。"
            )
        else:
            self.status_label.setText("模板导出失败")
    
    def _generate_sample_data(self, data_type):
        """
        生成示例数据
        
        Args:
            data_type: 数据类型
        
        Returns:
            list: 示例数据列表
        """
        # 这里应该从业务管理器获取实际数据
        # 由于是示例，我们生成一些模拟数据
        if data_type == "试验数据":
            return [
                {
                    "sample_id": "S-001",
                    "sample_name": "标准试样1",
                    "test_date": "2024-01-15",
                    "test_type": "压缩试验",
                    "soil_type": "粘性土",
                    "moisture_content": "22.5",
                    "dry_density": "1.8",
                    "void_ratio": "0.65",
                    "notes": "试验条件良好"
                },
                {
                    "sample_id": "S-002",
                    "sample_name": "标准试样2",
                    "test_date": "2024-01-16",
                    "test_type": "剪切试验",
                    "soil_type": "粉土",
                    "moisture_content": "18.2",
                    "dry_density": "1.9",
                    "void_ratio": "0.58",
                    "notes": "试验数据稳定"
                },
                {
                    "sample_id": "S-003",
                    "sample_name": "标准试样3",
                    "test_date": "2024-01-17",
                    "test_type": "渗透试验",
                    "soil_type": "砂土",
                    "moisture_content": "10.5",
                    "dry_density": "2.0",
                    "void_ratio": "0.45",
                    "notes": "渗透系数较大"
                }
            ]
        elif data_type == "地层数据":
            return [
                {
                    "layer_id": "L-001",
                    "layer_name": "粉质粘土",
                    "depth_from": "0.0",
                    "depth_to": "3.5",
                    "description": "灰色，可塑状",
                    "bearing_capacity": "120",
                    "permeability": "低",
                    "recommended_foundation": "天然地基"
                },
                {
                    "layer_id": "L-002",
                    "layer_name": "粉土",
                    "depth_from": "3.5",
                    "depth_to": "6.0",
                    "description": "灰黄色，稍密",
                    "bearing_capacity": "150",
                    "permeability": "中等",
                    "recommended_foundation": "天然地基"
                }
            ]
        elif data_type == "平面图数据":
            return [
                {
                    "element_id": "P-001",
                    "element_type": "point",
                    "name": "控制点1",
                    "x": "1000.5",
                    "y": "2000.7",
                    "z": "50.2",
                    "color": "#FF0000",
                    "description": "主要控制点"
                },
                {
                    "element_id": "P-002",
                    "element_type": "point",
                    "name": "控制点2",
                    "x": "1020.3",
                    "y": "2015.8",
                    "z": "49.8",
                    "color": "#FF0000",
                    "description": "次要控制点"
                }
            ]
        elif data_type == "报告模板":
            return [
                {
                    "template_id": "T-001",
                    "template_name": "标准报告模板",
                    "template_type": "工程地质勘察报告",
                    "sections": '{"summary":true,"data":true,"charts":true,"conclusion":true}',
                    "created_at": "2024-01-01",
                    "created_by": "系统管理员",
                    "is_active": "true"
                }
            ]
        else:
            return []
    
    def _generate_template_data(self, data_type):
        """
        生成模板数据
        
        Args:
            data_type: 数据类型
        
        Returns:
            list: 模板数据列表（只有表头和一行示例）
        """
        sample_data = self._generate_sample_data(data_type)
        if sample_data:
            # 只返回第一条作为模板示例
            return [sample_data[0]]
        return []
    
    def set_business_manager(self, business_manager):
        """
        设置业务管理器
        
        Args:
            business_manager: 业务管理器实例
        """
        self.business_manager = business_manager
    
    def closeEvent(self, event):
        """
        窗口关闭事件
        
        Args:
            event: 关闭事件
        """
        # 停止运行中的线程
        if hasattr(self, 'current_thread') and self.current_thread and self.current_thread.isRunning():
            self.current_thread.stop()
            self.current_thread.wait()
        event.accept()

if __name__ == "__main__":
    # 用于测试的主函数
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    
    # 设置应用程序样式
    app.setStyle("Fusion")
    
    # 创建并显示窗口
    window = DataImportExportModule()
    window.setWindowTitle("数据导入导出模块")
    window.resize(800, 600)
    window.show()
    
    sys.exit(app.exec_())