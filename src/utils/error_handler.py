#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
错误处理模块
提供统一的异常类定义和错误处理功能
"""

import sys
import traceback
from PyQt5.QtWidgets import QMessageBox, QApplication
from PyQt5.QtCore import Qt, QObject, pyqtSignal


class AppError(Exception):
    """
    应用程序基础异常类
    """
    def __init__(self, message, error_code=500, details=None):
        """
        初始化异常
        
        Args:
            message: 错误消息
            error_code: 错误代码，默认为500
            details: 错误详情
        """
        super().__init__(message)
        self.error_code = error_code
        self.details = details or ""
        self.traceback = traceback.format_exc()


class DatabaseError(AppError):
    """
    数据库相关异常
    """
    def __init__(self, message, error_code=400, details=None):
        super().__init__(message, error_code, details)


class ValidationError(AppError):
    """
    数据验证异常
    """
    def __init__(self, message, error_code=400, field=None, details=None):
        super().__init__(message, error_code, details)
        self.field = field


class FileError(AppError):
    """
    文件操作异常
    """
    def __init__(self, message, error_code=500, file_path=None, details=None):
        super().__init__(message, error_code, details)
        self.file_path = file_path


class PermissionError(AppError):
    """
    权限异常
    """
    def __init__(self, message, error_code=403, details=None):
        super().__init__(message, error_code, details)


class ErrorHandler(QObject):
    """
    错误处理器类
    用于统一处理应用程序中的错误，并提供友好的用户界面反馈
    """
    
    # 信号定义
    error_occurred = pyqtSignal(str, str, str)  # 错误发生信号
    info_message = pyqtSignal(str, str)        # 信息提示信号
    warning_message = pyqtSignal(str, str)     # 警告提示信号
    success_message = pyqtSignal(str, str)     # 成功提示信号
    
    def __init__(self, parent=None):
        """
        初始化错误处理器
        
        Args:
            parent: 父对象
        """
        super().__init__(parent)
        
        # 连接信号
        self.error_occurred.connect(self.show_error_dialog)
        self.info_message.connect(self.show_info_dialog)
        self.warning_message.connect(self.show_warning_dialog)
        self.success_message.connect(self.show_success_dialog)
        
        # 设置是否在控制台显示详细错误信息
        self.debug_mode = True
    
    def handle_error(self, error, title="操作失败", show_dialog=True):
        """
        处理错误
        
        Args:
            error: 异常对象或错误消息字符串
            title: 错误对话框标题
            show_dialog: 是否显示对话框
        """
        # 获取错误消息和详情
        error_message, error_details = self._extract_error_info(error)
        
        # 在控制台输出详细错误信息（如果开启debug模式）
        if self.debug_mode:
            print(f"[ERROR] {title}: {error_message}")
            if error_details:
                print(f"[DETAILS] {error_details}")
            
            # 如果是异常对象，还打印堆栈信息
            if isinstance(error, Exception):
                print(f"[TRACEBACK] {traceback.format_exc()}")
        
        # 显示错误对话框
        if show_dialog:
            self.error_occurred.emit(title, error_message, error_details)
        
        return error_message
    
    def _extract_error_info(self, error):
        """
        从错误对象中提取错误信息
        
        Args:
            error: 异常对象或错误消息字符串
            
        Returns:
            tuple: (错误消息, 错误详情)
        """
        # 默认错误消息和详情
        error_message = "未知错误"
        error_details = ""
        
        # 处理AppError及其子类
        if isinstance(error, AppError):
            error_message = str(error)
            error_details = error.details
            
            # 根据不同类型的错误提供更具体的信息
            if isinstance(error, DatabaseError):
                error_message = f"数据库操作错误: {error_message}"
            elif isinstance(error, ValidationError):
                if error.field:
                    error_message = f"字段 '{error.field}' 验证失败: {error_message}"
                else:
                    error_message = f"数据验证失败: {error_message}"
            elif isinstance(error, FileError):
                if error.file_path:
                    error_message = f"文件 '{error.file_path}' 操作失败: {error_message}"
                else:
                    error_message = f"文件操作失败: {error_message}"
            elif isinstance(error, PermissionError):
                error_message = f"权限不足: {error_message}"
        
        # 处理其他类型的异常
        elif isinstance(error, Exception):
            error_message = str(error)
            # 根据不同类型的Python内置异常提供更友好的消息
            if isinstance(error, FileNotFoundError):
                error_message = f"文件不存在: {str(error)}"
            elif isinstance(error, PermissionError):
                error_message = f"没有权限: {str(error)}"
            elif isinstance(error, ValueError):
                error_message = f"值错误: {str(error)}"
            elif isinstance(error, TypeError):
                error_message = f"类型错误: {str(error)}"
            elif isinstance(error, IndexError):
                error_message = f"索引错误: {str(error)}"
            elif isinstance(error, KeyError):
                error_message = f"键错误: {str(error)}"
        
        # 处理字符串类型的错误消息
        elif isinstance(error, str):
            error_message = error
        
        return error_message, error_details
    
    def show_error_dialog(self, title, message, details=""):
        """
        显示错误对话框
        
        Args:
            title: 对话框标题
            message: 错误消息
            details: 错误详情
        """
        # 创建消息框
        msg_box = QMessageBox()
        msg_box.setIcon(QMessageBox.Critical)
        msg_box.setWindowTitle(title)
        msg_box.setText(message)
        
        # 如果有详情，添加到对话框中
        if details:
            msg_box.setInformativeText("详细信息:")
            msg_box.setDetailedText(details)
        
        # 添加按钮
        msg_box.setStandardButtons(QMessageBox.Ok)
        
        # 显示对话框
        msg_box.exec_()
    
    def show_info_dialog(self, title, message):
        """
        显示信息对话框
        
        Args:
            title: 对话框标题
            message: 信息消息
        """
        QMessageBox.information(
            None, title, message,
            QMessageBox.Ok, QMessageBox.Ok
        )
    
    def show_warning_dialog(self, title, message):
        """
        显示警告对话框
        
        Args:
            title: 对话框标题
            message: 警告消息
        """
        QMessageBox.warning(
            None, title, message,
            QMessageBox.Ok, QMessageBox.Ok
        )
    
    def show_success_dialog(self, title, message):
        """
        显示成功对话框
        
        Args:
            title: 对话框标题
            message: 成功消息
        """
        QMessageBox.information(
            None, title, message,
            QMessageBox.Ok, QMessageBox.Ok
        )
    
    def confirm_action(self, title, message):
        """
        确认操作对话框
        
        Args:
            title: 对话框标题
            message: 确认消息
            
        Returns:
            bool: 用户是否确认
        """
        reply = QMessageBox.question(
            None, title, message,
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        return reply == QMessageBox.Yes
    
    def log_error(self, error, module_name="Unknown"):
        """
        记录错误日志
        
        Args:
            error: 错误对象
            module_name: 模块名称
        """
        # 这里可以扩展为实际写入日志文件
        timestamp = "Unknown"
        try:
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        except:
            pass
        
        error_info = f"[{timestamp}] [{module_name}] ERROR: {str(error)}"
        print(error_info)
        
        # 如果是异常对象，还记录堆栈信息
        if isinstance(error, Exception):
            print(traceback.format_exc())
    
    def try_except(self, func):
        """
        装饰器，用于捕获函数中的异常
        
        Args:
            func: 要装饰的函数
            
        Returns:
            装饰后的函数
        """
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                # 获取调用者类名或模块名作为标题
                title = "操作失败"
                if args and hasattr(args[0], '__class__'):
                    title = f"{args[0].__class__.__name__}操作失败"
                
                # 处理错误
                self.handle_error(e, title)
                return None
        
        wrapper.__name__ = func.__name__
        wrapper.__doc__ = func.__doc__
        return wrapper


# 创建全局错误处理器实例
global_error_handler = ErrorHandler()


def handle_db_error(func):
    """
    数据库操作错误处理装饰器
    
    Args:
        func: 要装饰的数据库操作函数
        
    Returns:
        装饰后的函数
    """
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except DatabaseError:
            # 数据库错误直接重新抛出
            raise
        except Exception as e:
            error_msg = f"数据库操作失败: {str(e)}"
            global_error_handler.log_error(e, "Database")
            # 重新抛出为DatabaseError，保持异常链
            raise DatabaseError(error_msg) from e
    
    wrapper.__name__ = func.__name__
    wrapper.__doc__ = func.__doc__
    return wrapper


def show_notification(title, message, icon=QMessageBox.Information):
    """
    显示通知消息
    
    Args:
        title: 通知标题
        message: 通知消息
        icon: 通知图标
    """
    msg = QMessageBox()
    msg.setIcon(icon)
    msg.setText(message)
    msg.setWindowTitle(title)
    msg.setStandardButtons(QMessageBox.Ok)
    
    # 设置对话框的窗口标志，使其不模态
    msg.setWindowFlags(msg.windowFlags() | Qt.WindowStaysOnTopHint)
    
    # 设置自动关闭定时器（可选）
    # QTimer.singleShot(3000, msg.close)
    
    msg.exec_()


def safe_call(func, *args, **kwargs):
    """
    安全调用函数，捕获所有异常
    
    Args:
        func: 要调用的函数
        *args: 位置参数
        **kwargs: 关键字参数
        
    Returns:
        函数的返回值，如果出错则返回None
    """
    try:
        return func(*args, **kwargs)
    except Exception as e:
        global_error_handler.handle_error(e, f"{func.__name__}调用失败")
        return None


def handle_error(func):
    """
    错误处理装饰器
    捕获函数执行过程中的异常并进行处理
    
    Args:
        func: 要装饰的函数
    
    Returns:
        function: 装饰后的函数
    """
    from functools import wraps
    
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            # 使用全局错误处理器处理异常
            error_title = "操作失败"
            if args and hasattr(args[0], '__class__'):
                error_title = f"{args[0].__class__.__name__}操作失败"
            
            global_error_handler.handle_error(e, error_title)
            
            # 如果是主函数错误，尝试安全退出
            if func.__name__ == 'main':
                # 确保应用程序能够正确退出
                app = QApplication.instance()
                if app is not None:
                    app.exit(1)
            
            # 重新抛出异常，让调用者可以继续处理
            raise
    return wrapper


def validate_input(value, min_value=None, max_value=None, required=False, error_msg=None):
    """
    验证输入值
    
    Args:
        value: 要验证的值
        min_value: 最小值
        max_value: 最大值
        required: 是否必填
        error_msg: 自定义错误消息
        
    Returns:
        bool: 验证是否通过
        
    Raises:
        ValidationError: 验证失败时抛出
    """
    # 检查是否必填
    if required and (value is None or (isinstance(value, str) and not value.strip())):
        raise ValidationError(error_msg or "此项为必填项")
    
    # 检查最小值
    if min_value is not None and value < min_value:
        raise ValidationError(
            error_msg or f"值不能小于{min_value}",
            field=getattr(value, 'name', None)
        )
    
    # 检查最大值
    if max_value is not None and value > max_value:
        raise ValidationError(
            error_msg or f"值不能大于{max_value}",
            field=getattr(value, 'name', None)
        )
    
    return True