#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
通用UI组件模块
提供系统中常用的UI组件
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QHeaderView, QLabel, QPushButton, QLineEdit, QComboBox, QDateEdit,
    QTextEdit, QCheckBox, QGroupBox, QSpinBox, QDoubleSpinBox, QProgressBar,
    QMessageBox, QDialog, QDialogButtonBox, QSplitter, QFrame, QFormLayout,
    QStackedWidget, QListWidget, QListWidgetItem, QTreeWidget, QTreeWidgetItem,
    QMenu, QToolButton, QTabWidget
)
from PyQt5.QtCore import Qt, QSize, QDate, QSortFilterProxyModel
from PyQt5.QtGui import QFont, QColor, QBrush, QPalette

from PyQt5.QtWidgets import QHeaderView

# 配置日志
import logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('common_components')


class VerticalHeaderView(QHeaderView):
    """
    自定义表头视图类，用于实现垂直表头文字
    支持两行布局：字段名 + 单位
    """
    def __init__(self, orientation, parent=None):
        super().__init__(orientation, parent)
        # 设置默认高度以容纳垂直文字，增加到400px以适应更长的文字
        self.setDefaultSectionSize(400)
    
    def paintSection(self, painter, rect, logicalIndex):
        painter.save()
        
        # 绘制背景
        painter.fillRect(rect, self.palette().base())
        
        # 设置字体和颜色 - 缩小字体大小
        font = self.font()
        # 将字体大小缩小2个点
        font.setPointSize(font.pointSize() - 2)
        painter.setFont(font)
        painter.setPen(self.palette().text().color())
        
        # 获取文本
        text = self.model().headerData(logicalIndex, self.orientation(), Qt.DisplayRole)
        if not text:
            text = ""
        text = str(text)
        
        # 解析字段名和单位
        field_name = text
        unit = ""
        
        # 检查是否包含括号，提取单位
        if '(' in text and ')' in text:
            # 找到最后一个左括号和对应的右括号
            open_paren = text.rfind('(')
            close_paren = text.rfind(')')
            if open_paren < close_paren:
                # 提取字段名和单位
                field_name = text[:open_paren].strip()
                unit = text[open_paren:close_paren+1].strip()
        
        # 计算字体指标
        metrics = painter.fontMetrics()
        line_height = metrics.height()
        
        # 第一行：字段名，垂直排列，每行3个字符
        max_chars_per_line = 3
        
        # 将字段名分割成多行
        field_lines = []
        if field_name:
            for i in range(0, len(field_name), max_chars_per_line):
                field_lines.append(field_name[i:i+max_chars_per_line])
        
        # 计算总高度：字段名占用的行数 + 单位行
        field_height = line_height * len(field_lines)
        # 单位行固定一行
        unit_height = line_height
        # 总高度 = 字段名高度 + 单位高度
        total_height = field_height + unit_height
        
        # 计算起始位置
        start_y = rect.top() + (rect.height() - total_height) / 2
        
        # 绘制字段名，垂直排列
        for i, line in enumerate(field_lines):
            baseline_y = start_y + (i * line_height) + metrics.ascent()
            rect_y = int(baseline_y - metrics.ascent())
            
            painter.drawText(rect.left(), rect_y, rect.width(), line_height, 
                            Qt.AlignCenter | Qt.TextSingleLine, line)
        
        # 绘制单位，水平居中显示
        unit_start_y = start_y + field_height
        unit_rect = rect.adjusted(0, int(unit_start_y), 0, 0)
        painter.drawText(unit_rect, Qt.AlignCenter, unit)
        
        painter.restore()


class EnhancedTableWidget(QTableWidget):
    """
    增强的表格控件
    提供常用的表格操作功能
    """
    
    def __init__(self, parent=None):
        """
        初始化增强表格控件
        
        Args:
            parent: 父控件
        """
        super().__init__(parent)
        
        # 设置表格属性
        self.setAlternatingRowColors(True)
        self.setSortingEnabled(True)
        self.setEditTriggers(QTableWidget.NoEditTriggers)
        self.setSelectionBehavior(QTableWidget.SelectRows)
        self.setSelectionMode(QTableWidget.SingleSelection)
        
        # 设置表头 - 使用自定义垂直表头
        header = VerticalHeaderView(Qt.Horizontal)
        self.setHorizontalHeader(header)
        header.setSectionResizeMode(QHeaderView.Stretch)
        header.setStretchLastSection(True)
    
    def set_headers(self, headers):
        """
        设置表头
        
        Args:
            headers: 表头列表
        """
        self.setColumnCount(len(headers))
        self.setHorizontalHeaderLabels(headers)
    
    def add_row(self, data_list):
        """
        添加一行数据
        
        Args:
            data_list: 数据列表
        """
        row_position = self.rowCount()
        self.insertRow(row_position)
        
        for col, data in enumerate(data_list):
            item = QTableWidgetItem(str(data))
            
            # 设置单元格居中显示
            item.setTextAlignment(Qt.AlignCenter)
            
            # 如果是数字类型，右对齐
            if isinstance(data, (int, float)):
                item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            
            self.setItem(row_position, col, item)
    
    def add_rows(self, data_rows):
        """
        添加多行数据
        
        Args:
            data_rows: 数据行列表
        """
        for row_data in data_rows:
            self.add_row(row_data)
    
    def clear_data(self):
        """
        清空数据
        """
        self.setRowCount(0)
    
    def get_selected_row_index(self):
        """
        获取选中行的索引
        
        Returns:
            int: 选中行的索引，如果没有选中返回-1
        """
        selected_rows = self.selectionModel().selectedRows()
        if not selected_rows:
            return -1
        return selected_rows[0].row()
    
    def get_selected_row_data(self):
        """
        获取选中行的数据
        
        Returns:
            list: 选中行的数据列表，如果没有选中返回空列表
        """
        row_index = self.get_selected_row_index()
        if row_index == -1:
            return []
        
        data = []
        for col in range(self.columnCount()):
            item = self.item(row_index, col)
            if item:
                data.append(item.text())
            else:
                data.append('')
        
        return data
    
    def set_row_color(self, row_index, color):
        """
        设置行的颜色
        
        Args:
            row_index: 行索引
            color: 颜色
        """
        if 0 <= row_index < self.rowCount():
            for col in range(self.columnCount()):
                item = self.item(row_index, col)
                if item:
                    item.setBackground(QBrush(color))
    
    def set_cell_color(self, row_index, col_index, color):
        """
        设置单元格的颜色
        
        Args:
            row_index: 行索引
            col_index: 列索引
            color: 颜色
        """
        if 0 <= row_index < self.rowCount() and 0 <= col_index < self.columnCount():
            item = self.item(row_index, col_index)
            if item:
                item.setBackground(QBrush(color))
    
    def find_and_select(self, value, column=0):
        """
        查找并选中包含指定值的行
        
        Args:
            value: 要查找的值
            column: 要查找的列
            
        Returns:
            bool: 是否找到
        """
        for row in range(self.rowCount()):
            item = self.item(row, column)
            if item and value in item.text():
                self.selectRow(row)
                self.scrollToItem(item)
                return True
        return False


class FormGroup(QWidget):
    """
    表单组控件
    提供表单布局的控件组
    """
    
    def __init__(self, title="", parent=None):
        """
        初始化表单组控件
        
        Args:
            title: 表单组标题
            parent: 父控件
        """
        super().__init__(parent)
        
        # 创建布局
        self.layout = QVBoxLayout(self)
        
        # 创建组框
        self.group_box = QGroupBox(title)
        self.form_layout = QFormLayout()
        self.group_box.setLayout(self.form_layout)
        
        self.layout.addWidget(self.group_box)
        
        # 存储字段引用
        self.fields = {}
    
    def add_field(self, label_text, field_widget, field_name=None):
        """
        添加字段
        
        Args:
            label_text: 标签文本
            field_widget: 字段控件
            field_name: 字段名称（用于引用）
        """
        # 添加到表单布局
        self.form_layout.addRow(label_text, field_widget)
        
        # 存储字段引用
        if field_name:
            self.fields[field_name] = field_widget
    
    def add_line_edit(self, label_text, field_name=None, default_value=""):
        """
        添加文本输入框
        
        Args:
            label_text: 标签文本
            field_name: 字段名称
            default_value: 默认值
            
        Returns:
            QLineEdit: 创建的文本输入框
        """
        line_edit = QLineEdit()
        line_edit.setText(default_value)
        self.add_field(label_text, line_edit, field_name)
        return line_edit
    
    def add_combo_box(self, label_text, items, field_name=None, default_index=0):
        """
        添加下拉框
        
        Args:
            label_text: 标签文本
            items: 选项列表
            field_name: 字段名称
            default_index: 默认选中的索引
            
        Returns:
            QComboBox: 创建的下拉框
        """
        combo_box = QComboBox()
        combo_box.addItems(items)
        if 0 <= default_index < len(items):
            combo_box.setCurrentIndex(default_index)
        self.add_field(label_text, combo_box, field_name)
        return combo_box
    
    def add_date_edit(self, label_text, field_name=None, default_date=None):
        """
        添加日期选择器
        
        Args:
            label_text: 标签文本
            field_name: 字段名称
            default_date: 默认日期（None表示当前日期）
            
        Returns:
            QDateEdit: 创建的日期选择器
        """
        date_edit = QDateEdit()
        date_edit.setCalendarPopup(True)
        date_edit.setDisplayFormat("yyyy-MM-dd")
        
        if default_date:
            date_edit.setDate(default_date)
        else:
            date_edit.setDate(QDate.currentDate())
        
        self.add_field(label_text, date_edit, field_name)
        return date_edit
    
    def add_spin_box(self, label_text, field_name=None, min_value=0, max_value=999999,
                    default_value=0, step=1):
        """
        添加整数微调框
        
        Args:
            label_text: 标签文本
            field_name: 字段名称
            min_value: 最小值
            max_value: 最大值
            default_value: 默认值
            step: 步长
            
        Returns:
            QSpinBox: 创建的整数微调框
        """
        spin_box = QSpinBox()
        spin_box.setRange(min_value, max_value)
        spin_box.setValue(default_value)
        spin_box.setSingleStep(step)
        self.add_field(label_text, spin_box, field_name)
        return spin_box
    
    def add_double_spin_box(self, label_text, field_name=None, min_value=0.0, max_value=999999.99,
                          default_value=0.0, step=0.1, decimals=2):
        """
        添加浮点数微调框
        
        Args:
            label_text: 标签文本
            field_name: 字段名称
            min_value: 最小值
            max_value: 最大值
            default_value: 默认值
            step: 步长
            decimals: 小数位数
            
        Returns:
            QDoubleSpinBox: 创建的浮点数微调框
        """
        double_spin_box = QDoubleSpinBox()
        double_spin_box.setRange(min_value, max_value)
        double_spin_box.setValue(default_value)
        double_spin_box.setSingleStep(step)
        double_spin_box.setDecimals(decimals)
        self.add_field(label_text, double_spin_box, field_name)
        return double_spin_box
    
    def add_text_edit(self, label_text, field_name=None, default_text=""):
        """
        添加多行文本输入框
        
        Args:
            label_text: 标签文本
            field_name: 字段名称
            default_text: 默认文本
            
        Returns:
            QTextEdit: 创建的多行文本输入框
        """
        text_edit = QTextEdit()
        text_edit.setPlainText(default_text)
        self.add_field(label_text, text_edit, field_name)
        return text_edit
    
    def add_check_box(self, label_text, field_name=None, default_checked=False):
        """
        添加复选框
        
        Args:
            label_text: 标签文本
            field_name: 字段名称
            default_checked: 默认是否选中
            
        Returns:
            QCheckBox: 创建的复选框
        """
        check_box = QCheckBox(label_text)
        check_box.setChecked(default_checked)
        self.form_layout.addRow(check_box)
        
        if field_name:
            self.fields[field_name] = check_box
        
        return check_box
    
    def get_field_value(self, field_name):
        """
        获取字段值
        
        Args:
            field_name: 字段名称
            
        Returns:
            字段值
        """
        if field_name not in self.fields:
            logger.error(f"字段 '{field_name}' 不存在")
            return None
        
        field = self.fields[field_name]
        
        if isinstance(field, QLineEdit):
            return field.text()
        elif isinstance(field, QComboBox):
            return field.currentText()
        elif isinstance(field, QDateEdit):
            return field.date()
        elif isinstance(field, QSpinBox):
            return field.value()
        elif isinstance(field, QDoubleSpinBox):
            return field.value()
        elif isinstance(field, QTextEdit):
            return field.toPlainText()
        elif isinstance(field, QCheckBox):
            return field.isChecked()
        else:
            logger.warning(f"不支持的字段类型: {type(field).__name__}")
            return None
    
    def set_field_value(self, field_name, value):
        """
        设置字段值
        
        Args:
            field_name: 字段名称
            value: 要设置的值
        """
        if field_name not in self.fields:
            logger.error(f"字段 '{field_name}' 不存在")
            return False
        
        field = self.fields[field_name]
        
        try:
            if isinstance(field, QLineEdit):
                field.setText(str(value))
            elif isinstance(field, QComboBox):
                index = field.findText(str(value))
                if index >= 0:
                    field.setCurrentIndex(index)
            elif isinstance(field, QDateEdit):
                if isinstance(value, QDate):
                    field.setDate(value)
            elif isinstance(field, QSpinBox):
                field.setValue(int(value))
            elif isinstance(field, QDoubleSpinBox):
                field.setValue(float(value))
            elif isinstance(field, QTextEdit):
                field.setPlainText(str(value))
            elif isinstance(field, QCheckBox):
                field.setChecked(bool(value))
            else:
                logger.warning(f"不支持的字段类型: {type(field).__name__}")
                return False
            
            return True
        except Exception as e:
            logger.error(f"设置字段值失败: {str(e)}")
            return False
    
    def get_all_values(self):
        """
        获取所有字段的值
        
        Returns:
            dict: 字段名称到值的映射
        """
        values = {}
        for field_name in self.fields:
            values[field_name] = self.get_field_value(field_name)
        return values
    
    def set_all_values(self, values_dict):
        """
        设置所有字段的值
        
        Args:
            values_dict: 字段名称到值的映射
        """
        for field_name, value in values_dict.items():
            self.set_field_value(field_name, value)
    
    def clear_all(self):
        """
        清空所有字段的值
        """
        for field_name, field in self.fields.items():
            if isinstance(field, QLineEdit):
                field.clear()
            elif isinstance(field, QComboBox):
                field.setCurrentIndex(0)
            elif isinstance(field, QDateEdit):
                field.setDate(QDate.currentDate())
            elif isinstance(field, QSpinBox):
                field.setValue(0)
            elif isinstance(field, QDoubleSpinBox):
                field.setValue(0.0)
            elif isinstance(field, QTextEdit):
                field.clear()
            elif isinstance(field, QCheckBox):
                field.setChecked(False)


class BaseDialog(QDialog):
    """
    基础对话框类
    提供常用的对话框功能
    """
    
    def __init__(self, title="对话框", parent=None):
        """
        初始化基础对话框
        
        Args:
            title: 对话框标题
            parent: 父窗口
        """
        super().__init__(parent)
        
        # 设置窗口属性
        self.setWindowTitle(title)
        self.resize(600, 400)
        
        # 创建主布局
        self.main_layout = QVBoxLayout(self)
        
        # 创建内容区域
        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout(self.content_widget)
        
        # 创建按钮区域
        self.button_box = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        
        # 添加到主布局
        self.main_layout.addWidget(self.content_widget)
        self.main_layout.addWidget(self.button_box)
        
        # 连接信号槽
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
    
    def add_content(self, widget):
        """
        添加内容
        
        Args:
            widget: 要添加的控件
        """
        self.content_layout.addWidget(widget)
    
    def add_form_group(self, title):
        """
        添加表单组
        
        Args:
            title: 表单组标题
            
        Returns:
            FormGroup: 创建的表单组
        """
        form_group = FormGroup(title)
        self.add_content(form_group)
        return form_group
    
    def set_ok_button_text(self, text):
        """
        设置确认按钮文本
        
        Args:
            text: 按钮文本
        """
        self.button_box.button(QDialogButtonBox.Ok).setText(text)
    
    def set_cancel_button_text(self, text):
        """
        设置取消按钮文本
        
        Args:
            text: 按钮文本
        """
        self.button_box.button(QDialogButtonBox.Cancel).setText(text)
    
    def hide_cancel_button(self):
        """
        隐藏取消按钮
        """
        self.button_box.button(QDialogButtonBox.Cancel).hide()
    
    def accept(self):
        """
        确认按钮点击处理
        """
        # 这里可以添加验证逻辑
        super().accept()
    
    def reject(self):
        """
        取消按钮点击处理
        """
        super().reject()


class InputDialog(BaseDialog):
    """
    输入对话框
    用于简单的输入操作
    """
    
    def __init__(self, title="输入", label_text="输入内容:", default_value="", parent=None):
        """
        初始化输入对话框
        
        Args:
            title: 对话框标题
            label_text: 标签文本
            default_value: 默认值
            parent: 父窗口
        """
        super().__init__(title, parent)
        
        # 设置对话框大小
        self.resize(400, 150)
        
        # 创建标签
        self.label = QLabel(label_text)
        
        # 创建输入框
        self.input_field = QLineEdit()
        self.input_field.setText(default_value)
        
        # 添加到内容布局
        self.content_layout.addWidget(self.label)
        self.content_layout.addWidget(self.input_field)
    
    def get_value(self):
        """
        获取输入值
        
        Returns:
            str: 输入的值
        """
        return self.input_field.text()


class ConfirmDialog(BaseDialog):
    """
    确认对话框
    用于需要用户确认的操作
    """
    
    def __init__(self, title="确认", message="确认执行此操作？", parent=None):
        """
        初始化确认对话框
        
        Args:
            title: 对话框标题
            message: 确认消息
            parent: 父窗口
        """
        super().__init__(title, parent)
        
        # 设置对话框大小
        self.resize(400, 150)
        
        # 创建消息标签
        self.message_label = QLabel(message)
        self.message_label.setWordWrap(True)
        
        # 添加到内容布局
        self.content_layout.addWidget(self.message_label)


class ProgressDialog(BaseDialog):
    """
    进度对话框
    用于显示长时间操作的进度
    """
    
    def __init__(self, title="处理中", message="正在处理...", parent=None):
        """
        初始化进度对话框
        
        Args:
            title: 对话框标题
            message: 提示消息
            parent: 父窗口
        """
        super().__init__(title, parent)
        
        # 隐藏取消按钮
        self.button_box.button(QDialogButtonBox.Cancel).hide()
        self.button_box.button(QDialogButtonBox.Ok).hide()
        
        # 创建消息标签
        self.message_label = QLabel(message)
        self.message_label.setWordWrap(True)
        
        # 创建进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setRange(0, 100)
        
        # 添加到内容布局
        self.content_layout.addWidget(self.message_label)
        self.content_layout.addWidget(self.progress_bar)
    
    def set_progress(self, value, message=None):
        """
        设置进度
        
        Args:
            value: 进度值（0-100）
            message: 提示消息（可选）
        """
        self.progress_bar.setValue(value)
        
        if message:
            self.message_label.setText(message)
    
    def closeEvent(self, event):
        """
        关闭事件处理
        进度对话框不允许用户关闭
        """
        event.ignore()


class EnhancedTreeWidget(QTreeWidget):
    """
    增强的树控件
    提供常用的树操作功能
    """
    
    def __init__(self, parent=None):
        """
        初始化增强树控件
        
        Args:
            parent: 父控件
        """
        super().__init__(parent)
        
        # 设置树属性
        self.setHeaderHidden(True)
        self.setSelectionMode(QTreeWidget.SingleSelection)
    
    def add_root_item(self, text, data=None):
        """
        添加根节点
        
        Args:
            text: 节点文本
            data: 节点数据
            
        Returns:
            QTreeWidgetItem: 创建的根节点
        """
        item = QTreeWidgetItem([text])
        item.setData(0, Qt.UserRole, data)
        self.addTopLevelItem(item)
        return item
    
    def add_child_item(self, parent_item, text, data=None):
        """
        添加子节点
        
        Args:
            parent_item: 父节点
            text: 节点文本
            data: 节点数据
            
        Returns:
            QTreeWidgetItem: 创建的子节点
        """
        item = QTreeWidgetItem([text])
        item.setData(0, Qt.UserRole, data)
        parent_item.addChild(item)
        return item
    
    def get_selected_item(self):
        """
        获取选中的节点
        
        Returns:
            QTreeWidgetItem: 选中的节点，如果没有选中返回None
        """
        selected_items = self.selectedItems()
        if not selected_items:
            return None
        return selected_items[0]
    
    def get_selected_item_data(self):
        """
        获取选中节点的数据
        
        Returns:
            节点数据，如果没有选中返回None
        """
        item = self.get_selected_item()
        if item:
            return item.data(0, Qt.UserRole)
        return None
    
    def expand_all(self):
        """
        展开所有节点
        """
        self.expandAll()
    
    def collapse_all(self):
        """
        折叠所有节点
        """
        self.collapseAll()
    
    def clear_tree(self):
        """
        清空树
        """
        self.clear()


class StatusPanel(QWidget):
    """
    状态面板
    用于显示状态信息
    """
    
    # 状态类型
    INFO = 0
    SUCCESS = 1
    WARNING = 2
    ERROR = 3
    
    # 状态颜色
    _status_colors = {
        INFO: QColor(0, 117, 170),      # 蓝色
        SUCCESS: QColor(15, 157, 88),   # 绿色
        WARNING: QColor(245, 158, 11),  # 橙色
        ERROR: QColor(220, 38, 38)      # 红色
    }
    
    # 状态文本
    _status_texts = {
        INFO: "信息",
        SUCCESS: "成功",
        WARNING: "警告",
        ERROR: "错误"
    }
    
    def __init__(self, parent=None):
        """
        初始化状态面板
        
        Args:
            parent: 父控件
        """
        super().__init__(parent)
        
        # 创建布局
        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(5, 5, 5, 5)
        
        # 创建状态标签
        self.status_label = QLabel()
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setMinimumHeight(24)
        
        # 添加到布局
        self.layout.addWidget(self.status_label)
        
        # 初始状态为隐藏
        self.hide()
    
    def show_info(self, message):
        """
        显示信息状态
        
        Args:
            message: 信息内容
        """
        self._show_status(self.INFO, message)
    
    def show_success(self, message):
        """
        显示成功状态
        
        Args:
            message: 成功信息
        """
        self._show_status(self.SUCCESS, message)
    
    def show_warning(self, message):
        """
        显示警告状态
        
        Args:
            message: 警告信息
        """
        self._show_status(self.WARNING, message)
    
    def show_error(self, message):
        """
        显示错误状态
        
        Args:
            message: 错误信息
        """
        self._show_status(self.ERROR, message)
    
    def _show_status(self, status_type, message):
        """
        显示状态
        
        Args:
            status_type: 状态类型
            message: 状态消息
        """
        # 获取状态颜色
        color = self._status_colors.get(status_type, self._status_colors[self.INFO])
        status_text = self._status_texts.get(status_type, self._status_texts[self.INFO])
        
        # 设置标签样式
        self.status_label.setText(f"[{status_text}] {message}")
        self.status_label.setStyleSheet(
            f"background-color: rgba({color.red()}, {color.green()}, {color.blue()}, 20); "
            f"border: 1px solid {color.name()}; "
            f"color: {color.name()}; "
            f"border-radius: 4px; "
            f"padding: 4px 8px;"
        )
        
        # 显示面板
        self.show()
    
    def hide_status(self):
        """
        隐藏状态面板
        """
        self.hide()


# 工具函数
def create_info_message_box(title, message, parent=None):
    """
    创建信息消息框
    
    Args:
        title: 标题
        message: 消息内容
        parent: 父窗口
        
        Returns:
            QMessageBox: 信息消息框
    """
    return QMessageBox.information(parent, title, message, QMessageBox.Ok)

def create_warning_message_box(title, message, parent=None):
    """
    创建警告消息框
    
    Args:
        title: 标题
        message: 警告内容
        parent: 父窗口
        
        Returns:
            QMessageBox: 警告消息框
    """
    return QMessageBox.warning(parent, title, message, QMessageBox.Ok)

def create_error_message_box(title, message, parent=None):
    """
    创建错误消息框
    
    Args:
        title: 标题
        message: 错误内容
        parent: 父窗口
        
        Returns:
            QMessageBox: 错误消息框
    """
    return QMessageBox.critical(parent, title, message, QMessageBox.Ok)

def create_question_message_box(title, message, parent=None):
    """
    创建问题消息框
    
    Args:
        title: 标题
        message: 问题内容
        parent: 父窗口
        
        Returns:
            QMessageBox: 问题消息框
    """
    return QMessageBox.question(parent, title, message, QMessageBox.Yes | QMessageBox.No)

def create_splitter(orientation=Qt.Horizontal, widgets=None):
    """
    创建分割器
    
    Args:
        orientation: 方向
        widgets: 要添加的控件列表
        
        Returns:
            QSplitter: 分割器
    """
    splitter = QSplitter(orientation)
    
    if widgets:
        for widget in widgets:
            splitter.addWidget(widget)
    
    return splitter

def create_hline():
    """
    创建水平分割线
    
    Returns:
        QFrame: 水平分割线
    """
    line = QFrame()
    line.setFrameShape(QFrame.HLine)
    line.setFrameShadow(QFrame.Sunken)
    return line

def create_vline():
    """
    创建垂直分割线
    
    Returns:
        QFrame: 垂直分割线
    """
    line = QFrame()
    line.setFrameShape(QFrame.VLine)
    line.setFrameShadow(QFrame.Sunken)
    return line

def create_stacked_widget(widgets=None):
    """
    创建堆叠窗口
    
    Args:
        widgets: 要添加的控件列表
        
        Returns:
            QStackedWidget: 堆叠窗口
    """
    stacked_widget = QStackedWidget()
    
    if widgets:
        for widget in widgets:
            stacked_widget.addWidget(widget)
    
    return stacked_widget

def create_tool_button(icon=None, text="", parent=None):
    """
    创建工具按钮
    
    Args:
        icon: 图标
        text: 文本
        parent: 父控件
        
        Returns:
            QToolButton: 工具按钮
    """
    tool_button = QToolButton(parent)
    
    if icon:
        tool_button.setIcon(icon)
    
    if text:
        tool_button.setText(text)
    
    return tool_button


# 示例用法
if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication
    
    # 创建应用程序
    app = QApplication(sys.argv)
    
    # 创建表格示例
    table = EnhancedTableWidget()
    table.set_headers(["ID", "名称", "数值", "日期"])
    table.add_rows([
        [1, "项目1", 100.5, "2024-01-01"],
        [2, "项目2", 200.7, "2024-01-02"],
        [3, "项目3", 300.9, "2024-01-03"]
    ])
    table.resize(600, 400)
    table.show()
    
    # 运行应用程序
    sys.exit(app.exec_())