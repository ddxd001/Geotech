"""
用户认证模块
负责用户登录、注册、权限管理等功能
"""
import os
import json
import logging
from datetime import datetime
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QLineEdit,
    QPushButton, QMessageBox, QDialog, QDialogButtonBox, QComboBox,
    QCheckBox, QTabWidget, QGroupBox
)
from PyQt5.QtCore import Qt, pyqtSignal, QSettings
from PyQt5.QtGui import QFont, QIcon, QPixmap

# 导入安全管理器
from utils.security_manager import SECURITY_MANAGER, secure_access, audit_log
# 导入错误处理器
from utils.error_handler import ErrorHandler, handle_error, AppError

# 配置日志
logger = logging.getLogger(__name__)


class AuthDialog(QDialog):
    """
    认证对话框
    提供登录和注册功能
    """
    # 登录成功信号
    login_success = pyqtSignal(str, str)  # user_id, user_role
    
    def __init__(self, parent=None):
        """
        初始化认证对话框
        
        Args:
            parent: 父窗口
        """
        super().__init__(parent)
        self.error_handler = ErrorHandler()
        self.settings = QSettings("Geotech", "Authentication")
        self.setWindowTitle("用户认证")
        self.setFixedSize(400, 350)
        self.init_ui()
    
    def init_ui(self):
        """
        初始化用户界面
        """
        # 创建主布局
        main_layout = QVBoxLayout(self)
        
        # 创建标签页
        self.tab_widget = QTabWidget()
        
        # 创建登录标签页
        self.login_tab = QWidget()
        self.init_login_tab()
        self.tab_widget.addTab(self.login_tab, "登录")
        
        # 创建注册标签页
        self.register_tab = QWidget()
        self.init_register_tab()
        self.tab_widget.addTab(self.register_tab, "注册")
        
        # 添加标签页到主布局
        main_layout.addWidget(self.tab_widget)
        
        # 添加按钮
        self.button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.button_box.accepted.connect(self.handle_auth)
        self.button_box.rejected.connect(self.reject)
        main_layout.addWidget(self.button_box)
    
    def init_login_tab(self):
        """
        初始化登录标签页
        """
        layout = QVBoxLayout(self.login_tab)
        
        # 创建表单布局
        form_layout = QFormLayout()
        
        # 用户名输入
        self.username_edit = QLineEdit()
        self.username_edit.setPlaceholderText("请输入用户名")
        form_layout.addRow("用户名:", self.username_edit)
        
        # 密码输入
        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.Password)
        self.password_edit.setPlaceholderText("请输入密码")
        form_layout.addRow("密码:", self.password_edit)
        
        # 记住我
        self.remember_checkbox = QCheckBox("记住我")
        # 读取设置
        if self.settings.contains("remember_username") and self.settings.value("remember_username") == "true":
            self.remember_checkbox.setChecked(True)
            if self.settings.contains("username"):
                self.username_edit.setText(self.settings.value("username"))
        
        form_layout.addRow(self.remember_checkbox)
        
        layout.addLayout(form_layout)
        layout.addStretch()
    
    def init_register_tab(self):
        """
        初始化注册标签页
        """
        layout = QVBoxLayout(self.register_tab)
        
        # 创建表单布局
        form_layout = QFormLayout()
        
        # 用户名输入
        self.reg_username_edit = QLineEdit()
        self.reg_username_edit.setPlaceholderText("请设置用户名")
        form_layout.addRow("用户名:", self.reg_username_edit)
        
        # 密码输入
        self.reg_password_edit = QLineEdit()
        self.reg_password_edit.setEchoMode(QLineEdit.Password)
        self.reg_password_edit.setPlaceholderText("请设置密码")
        form_layout.addRow("密码:", self.reg_password_edit)
        
        # 确认密码
        self.reg_confirm_edit = QLineEdit()
        self.reg_confirm_edit.setEchoMode(QLineEdit.Password)
        self.reg_confirm_edit.setPlaceholderText("请确认密码")
        form_layout.addRow("确认密码:", self.reg_confirm_edit)
        
        # 角色选择（仅在开发环境显示完整选项）
        form_layout.addRow("角色:", QLabel("用户"))
        
        layout.addLayout(form_layout)
        layout.addStretch()
    
    def handle_auth(self):
        """
        处理认证操作
        """
        try:
            current_tab = self.tab_widget.currentIndex()
            
            if current_tab == 0:  # 登录
                self.handle_login()
            else:  # 注册
                self.handle_register()
        except Exception as e:
            self.error_handler.handle_error(str(e))
    
    def handle_login(self):
        """
        处理登录
        """
        username = self.username_edit.text().strip()
        password = self.password_edit.text()
        
        # 验证输入
        if not username or not password:
            raise AppError("输入错误", "用户名和密码不能为空")
        
        # 清理输入
        username = SECURITY_MANAGER.sanitize_input(username)
        
        # 验证用户
        auth_result = self.authenticate_user(username, password)
        
        if auth_result:
            user_id, user_role = auth_result
            
            # 保存记住我设置
            self.settings.setValue("remember_username", "true" if self.remember_checkbox.isChecked() else "false")
            if self.remember_checkbox.isChecked():
                self.settings.setValue("username", username)
            
            # 记录登录日志
            SECURITY_MANAGER.log_audit_event(
                user_id=user_id,
                action="login",
                resource="auth",
                success=True
            )
            
            # 发送登录成功信号
            self.login_success.emit(user_id, user_role)
            
            # 接受对话框
            self.accept()
        else:
            # 记录失败日志
            SECURITY_MANAGER.log_audit_event(
                user_id=username,
                action="login",
                resource="auth",
                success=False,
                details={"reason": "用户名或密码错误"}
            )
            raise AppError("登录失败", "用户名或密码错误")
    
    def handle_register(self):
        """
        处理注册
        """
        username = self.reg_username_edit.text().strip()
        password = self.reg_password_edit.text()
        confirm = self.reg_confirm_edit.text()
        
        # 验证输入
        if not username or not password:
            raise AppError("输入错误", "用户名和密码不能为空")
        
        if password != confirm:
            raise AppError("输入错误", "两次输入的密码不一致")
        
        # 验证密码强度
        if len(password) < 6:
            raise AppError("密码太弱", "密码长度至少为6位")
        
        # 清理输入
        username = SECURITY_MANAGER.sanitize_input(username)
        
        # 检查用户是否已存在
        if self.is_user_exists(username):
            raise AppError("注册失败", "用户名已存在")
        
        # 创建用户
        user_id = self.create_user(username, password, "user")
        
        if user_id:
            # 记录注册日志
            SECURITY_MANAGER.log_audit_event(
                user_id=user_id,
                action="register",
                resource="auth",
                success=True
            )
            
            QMessageBox.information(self, "注册成功", "用户注册成功，请登录")
            # 切换到登录标签
            self.tab_widget.setCurrentIndex(0)
            # 填充用户名
            self.username_edit.setText(username)
            self.password_edit.setFocus()
        else:
            raise AppError("注册失败", "创建用户失败")
    
    def authenticate_user(self, username, password):
        """
        验证用户
        
        Args:
            username: 用户名
            password: 密码
            
        Returns:
            tuple/None: (user_id, user_role) 或 None
        """
        try:
            # 从用户数据文件加载用户信息
            user_file = os.path.join(os.path.dirname(__file__), "..", "..", "data", "users.json")
            
            if not os.path.exists(user_file):
                # 如果用户文件不存在，创建默认管理员用户
                self._create_default_admin()
            
            with open(user_file, 'r', encoding='utf-8') as f:
                users = json.load(f)
            
            # 查找用户
            for user_id, user_info in users.items():
                if user_info.get('username') == username:
                    # 验证密码
                    if SECURITY_MANAGER.verify_password(password, user_info.get('password_hash', '')):
                        return user_id, user_info.get('role', 'user')
            
            return None
        except Exception as e:
            logger.error(f"验证用户失败: {str(e)}")
            return None
    
    def is_user_exists(self, username):
        """
        检查用户是否已存在
        
        Args:
            username: 用户名
            
        Returns:
            bool: 用户是否存在
        """
        try:
            user_file = os.path.join(os.path.dirname(__file__), "..", "..", "data", "users.json")
            
            if not os.path.exists(user_file):
                return False
            
            with open(user_file, 'r', encoding='utf-8') as f:
                users = json.load(f)
            
            # 查找用户
            for user_info in users.values():
                if user_info.get('username') == username:
                    return True
            
            return False
        except Exception as e:
            logger.error(f"检查用户是否存在失败: {str(e)}")
            return False
    
    def create_user(self, username, password, role='user'):
        """
        创建用户
        
        Args:
            username: 用户名
            password: 密码
            role: 用户角色
            
        Returns:
            str/None: 用户ID或None
        """
        try:
            user_file = os.path.join(os.path.dirname(__file__), "..", "..", "data", "users.json")
            
            # 确保数据目录存在
            os.makedirs(os.path.dirname(user_file), exist_ok=True)
            
            # 加载现有用户
            users = {}
            if os.path.exists(user_file):
                with open(user_file, 'r', encoding='utf-8') as f:
                    users = json.load(f)
            
            # 生成用户ID
            user_id = f"user_{len(users) + 1}"
            
            # 创建用户信息
            user_info = {
                'username': username,
                'password_hash': SECURITY_MANAGER.hash_password(password),
                'role': role,
                'created_at': datetime.now().isoformat(),
                'last_login': None
            }
            
            # 添加用户
            users[user_id] = user_info
            
            # 保存用户数据
            with open(user_file, 'w', encoding='utf-8') as f:
                json.dump(users, f, ensure_ascii=False, indent=2)
            
            return user_id
        except Exception as e:
            logger.error(f"创建用户失败: {str(e)}")
            return None
    
    def _create_default_admin(self):
        """
        创建默认管理员用户
        """
        try:
            # 创建默认管理员
            admin_id = self.create_user("admin", "admin123", "admin")
            logger.info(f"创建默认管理员用户: {admin_id}")
            
            # 添加默认访问控制规则
            self._add_default_access_control_rules()
        except Exception as e:
            logger.error(f"创建默认管理员失败: {str(e)}")
    
    def _add_default_access_control_rules(self):
        """
        添加默认访问控制规则
        """
        # 管理员规则
        SECURITY_MANAGER.add_access_control_rule("admin", "all", "read")
        SECURITY_MANAGER.add_access_control_rule("admin", "all", "write")
        SECURITY_MANAGER.add_access_control_rule("admin", "all", "execute")
        
        # 用户规则
        SECURITY_MANAGER.add_access_control_rule("user", "projects", "read")
        SECURITY_MANAGER.add_access_control_rule("user", "projects", "write")
        SECURITY_MANAGER.add_access_control_rule("user", "reports", "read")
        SECURITY_MANAGER.add_access_control_rule("user", "reports", "write")
        SECURITY_MANAGER.add_access_control_rule("user", "stratum", "read")


class AuthModule(QWidget):
    """
    认证模块
    管理用户认证和权限控制
    """
    # 用户登录信号
    user_logged_in = pyqtSignal(str, str)  # user_id, username
    # 用户登出信号
    user_logged_out = pyqtSignal()
    
    def __init__(self, parent=None):
        """
        初始化认证模块
        
        Args:
            parent: 父窗口
        """
        super().__init__(parent)
        self.error_handler = ErrorHandler()
        self.current_user = None
        self.current_role = None
        self.current_user_id = None
        self.settings = QSettings("Geotech", "Authentication")
    
    def show_login_dialog(self):
        """
        显示登录对话框
        
        Returns:
            bool: 登录是否成功
        """
        dialog = AuthDialog(self.parent())
        dialog.login_success.connect(self._on_login_success)
        
        # 显示对话框
        result = dialog.exec_()
        
        return result == QDialog.Accepted
    
    def logout(self):
        """
        用户登出
        """
        if self.current_user:
            # 记录登出日志
            SECURITY_MANAGER.log_audit_event(
                user_id=self.current_user_id,
                action="logout",
                resource="auth",
                success=True
            )
            
            # 清理当前用户信息
            self.current_user = None
            self.current_role = None
            self.current_user_id = None
            
            # 发送登出信号
            self.user_logged_out.emit()
    
    def _on_login_success(self, user_id, user_role):
        """
        登录成功处理
        
        Args:
            user_id: 用户ID
            user_role: 用户角色
        """
        # 设置当前用户信息
        self.current_user_id = user_id
        self.current_role = user_role
        
        # 获取用户名
        username = self.get_username_by_id(user_id)
        self.current_user = username
        
        # 更新用户最后登录时间
        self.update_last_login(user_id)
        
        # 发送登录信号
        self.user_logged_in.emit(user_id, username)
    
    def get_username_by_id(self, user_id):
        """
        根据用户ID获取用户名
        
        Args:
            user_id: 用户ID
            
        Returns:
            str: 用户名
        """
        try:
            user_file = os.path.join(os.path.dirname(__file__), "..", "..", "data", "users.json")
            
            if os.path.exists(user_file):
                with open(user_file, 'r', encoding='utf-8') as f:
                    users = json.load(f)
                    
                    if user_id in users:
                        return users[user_id].get('username', 'Unknown')
            
            return 'Unknown'
        except Exception as e:
            logger.error(f"获取用户名失败: {str(e)}")
            return 'Unknown'
    
    def update_last_login(self, user_id):
        """
        更新用户最后登录时间
        
        Args:
            user_id: 用户ID
        """
        try:
            user_file = os.path.join(os.path.dirname(__file__), "..", "..", "data", "users.json")
            
            if os.path.exists(user_file):
                with open(user_file, 'r', encoding='utf-8') as f:
                    users = json.load(f)
                
                if user_id in users:
                    users[user_id]['last_login'] = datetime.now().isoformat()
                    
                    # 保存更新后的用户数据
                    with open(user_file, 'w', encoding='utf-8') as f:
                        json.dump(users, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"更新最后登录时间失败: {str(e)}")
    
    def check_permission(self, resource, permission):
        """
        检查当前用户权限
        
        Args:
            resource: 资源标识
            permission: 权限类型
            
        Returns:
            bool: 是否有权限
        """
        if not self.current_role:
            return False
        
        return SECURITY_MANAGER.check_permission(self.current_role, resource, permission)
    
    def require_permission(self, resource, permission):
        """
        要求特定权限，如果没有则抛出异常
        
        Args:
            resource: 资源标识
            permission: 权限类型
        """
        if not self.check_permission(resource, permission):
            raise AppError("权限不足", f"您没有权限执行此操作")