"""
安全管理器模块
负责系统的安全性管理，包括数据加密、访问控制、安全审计等功能
"""
import os
import json
import hashlib
import base64
import logging
from datetime import datetime, timedelta
# from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
# from cryptography.hazmat.backends import default_backend
# from cryptography.hazmat.primitives import padding
import secrets
import string

# 配置日志
logger = logging.getLogger(__name__)


class SecurityManager:
    """
    安全管理器类
    提供加密、解密、哈希计算、令牌管理等安全功能
    """
    def __init__(self):
        """
        初始化安全管理器
        """
        # 初始化加密相关参数（临时注释掉cryptography相关代码）
        # self.backend = default_backend()
        # 应用配置的密钥（实际应用中应从配置文件或环境变量安全读取）
        self._app_secret_key = os.environ.get('APP_SECRET_KEY', 'default_app_secret_key_change_in_production')
        # 确保密钥长度
        self._app_secret_key = self._ensure_key_length(self._app_secret_key)
        # 为了兼容性，确保_encryption_key被初始化
        self._encryption_key = self._app_secret_key
        # 初始化访问控制列表
        self._access_control_list = {}
        # 初始化会话令牌存储
        self._session_tokens = {}
        # 初始化审计日志
        self._audit_logs = []
        # 标记是否已初始化
        self._initialized = False
    
    def _ensure_key_length(self, key, required_length=32):
        """
        确保密钥长度符合要求
        
        Args:
            key: 原始密钥
            required_length: 要求的密钥长度（字节）
            
        Returns:
            str: 处理后的密钥
        """
        # 使用SHA-256哈希生成固定长度的密钥
        key_bytes = key.encode('utf-8')
        hashed_key = hashlib.sha256(key_bytes).digest()
        return base64.urlsafe_b64encode(hashed_key).decode('utf-8')[:required_length]
    
    def encrypt_data(self, data, additional_key=None):
        """
        加密数据（临时模拟）
        
        Args:
            data: 要加密的数据（字符串或字典）
            additional_key: 额外的加密密钥（可选）
            
        Returns:
            str: 加密后的数据（模拟）
        """
        try:
            # 如果数据是字典，转换为JSON字符串
            if isinstance(data, dict):
                data = json.dumps(data, ensure_ascii=False)
            
            # 临时模拟加密
            logger.info("数据模拟加密成功")
            return f"MOCK_ENC:{data}"
        except Exception as e:
            logger.error(f"数据加密失败: {str(e)}")
            raise
    
    def decrypt_data(self, encrypted_data, additional_key=None):
        """
        解密数据（临时模拟）
        
        Args:
            encrypted_data: 加密的数据
            additional_key: 额外的解密密钥（可选）
            
        Returns:
            str/dict: 解密后的数据
        """
        try:
            # 临时模拟解密
            if encrypted_data.startswith("MOCK_ENC:"):
                result_str = encrypted_data[9:]
                # 尝试解析为JSON（如果可能）
                try:
                    result = json.loads(result_str)
                    logger.info("数据模拟解密成功（JSON格式）")
                    return result
                except json.JSONDecodeError:
                    logger.info("数据模拟解密成功（字符串格式）")
                    return result_str
            else:
                # 如果不是模拟加密的数据，尝试直接解析
                try:
                    result = json.loads(encrypted_data)
                    return result
                except json.JSONDecodeError:
                    return encrypted_data
        except Exception as e:
            logger.error(f"数据解密失败: {str(e)}")
            raise
    
    def hash_password(self, password, salt=None, iterations=100000):
        """
        计算密码哈希值（使用PBKDF2增强安全性）
        
        Args:
            password: 原始密码
            salt: 盐值（可选）
            iterations: 迭代次数（默认100000次）
            
        Returns:
            str: 哈希后的密码（格式：salt$iterations$hash）
        """
        try:
            # 密码强度检查
            if not self._check_password_strength(password):
                raise ValueError("密码强度不符合要求：至少8位，包含大小写字母、数字和特殊字符")
            
            # 如果没有提供盐值，生成随机盐值
            if not salt:
                salt = self._generate_secure_salt()
            
            # 使用PBKDF2进行密码哈希
            password_bytes = password.encode('utf-8')
            salt_bytes = salt.encode('utf-8')
            
            hashed_bytes = hashlib.pbkdf2_hmac(
                'sha256', 
                password_bytes, 
                salt_bytes, 
                iterations,
                dklen=32  # 输出长度32字节
            )
            
            hashed_password = base64.b64encode(hashed_bytes).decode('utf-8')
            
            # 返回格式：salt$iterations$hash
            result = f"{salt}${iterations}${hashed_password}"
            
            logger.info("密码哈希计算成功")
            return result
        except Exception as e:
            logger.error(f"密码哈希计算失败: {str(e)}")
            raise
    
    def _check_password_strength(self, password):
        """
        检查密码强度
        
        Args:
            password: 密码字符串
            
        Returns:
            bool: 密码是否符合强度要求
        """
        if not password or len(password) < 8:
            return False
        
        # 检查是否包含大小写字母、数字和特殊字符
        has_upper = any(c.isupper() for c in password)
        has_lower = any(c.islower() for c in password)
        has_digit = any(c.isdigit() for c in password)
        has_special = any(c in string.punctuation for c in password)
        
        return has_upper and has_lower and has_digit and has_special
    
    def _generate_secure_salt(self, length=32):
        """
        生成安全的随机盐值
        
        Args:
            length: 盐值长度
            
        Returns:
            str: 安全的随机盐值
        """
        return secrets.token_urlsafe(length)[:32]
    
    def verify_password(self, password, hashed_password):
        """
        验证密码（支持新旧哈希格式）
        
        Args:
            password: 待验证的密码
            hashed_password: 哈希后的密码（格式：salt$hash 或 salt$iterations$hash）
            
        Returns:
            bool: 验证是否成功
        """
        try:
            # 提取哈希参数
            parts = hashed_password.split('$')
            
            if len(parts) == 2:
                # 旧格式：salt$hash
                salt, stored_hash = parts
                expected_hashed_password = self._hash_password_legacy(password, salt)
                is_valid = (f"{salt}${stored_hash}" == expected_hashed_password)
            elif len(parts) == 3:
                # 新格式：salt$iterations$hash
                salt, iterations_str, stored_hash = parts
                iterations = int(iterations_str)
                expected_hashed_password = self.hash_password(password, salt, iterations)
                is_valid = (f"{salt}${iterations_str}${stored_hash}" == expected_hashed_password)
            else:
                logger.error("无效的哈希格式")
                return False
            
            # 记录验证结果
            if is_valid:
                logger.info("密码验证成功")
                self._log_security_event("password_verification_success", "密码验证成功")
            else:
                logger.warning("密码验证失败")
                self._log_security_event("password_verification_failure", "密码验证失败")
            
            return is_valid
            
        except Exception as e:
            logger.error(f"密码验证失败: {str(e)}")
            self._log_security_event("password_verification_error", f"密码验证错误: {str(e)}")
            return False
    
    def _hash_password_legacy(self, password, salt):
        """
        旧版密码哈希方法（用于兼容性）
        
        Args:
            password: 密码
            salt: 盐值
            
        Returns:
            str: 旧格式哈希值
        """
        password_with_salt = password + salt
        hashed_bytes = hashlib.sha256(password_with_salt.encode('utf-8')).digest()
        hashed_password = base64.b64encode(hashed_bytes).decode('utf-8')
        return f"{salt}${hashed_password}"
    
    def _log_security_event(self, event_type, message):
        """
        记录安全事件
        
        Args:
            event_type: 事件类型
            message: 事件消息
        """
        timestamp = datetime.now().isoformat()
        security_log = {
            'timestamp': timestamp,
            'event_type': event_type,
            'message': message,
            'ip_address': getattr(self, '_current_ip', 'unknown')
        }
        
        # 添加到审计日志
        self._audit_logs.append(security_log)
        
        # 记录到系统日志
        logger.info(f"安全事件 [{event_type}]: {message}")
        
        # 如果审计日志过多，清理旧记录
        if len(self._audit_logs) > 1000:
            self._audit_logs = self._audit_logs[-500:]  # 保留最近500条记录
    
    def generate_token(self, user_id, expires_in=3600):
        """
        生成会话令牌
        
        Args:
            user_id: 用户ID
            expires_in: 过期时间（秒）
            
        Returns:
            str: 会话令牌
        """
        try:
            # 生成随机令牌
            token = self._generate_random_string(64)
            
            # 计算过期时间
            expires_at = datetime.now() + timedelta(seconds=expires_in)
            
            # 存储令牌信息
            self._session_tokens[token] = {
                'user_id': user_id,
                'created_at': datetime.now(),
                'expires_at': expires_at
            }
            
            logger.info(f"为用户 {user_id} 生成会话令牌")
            return token
        except Exception as e:
            logger.error(f"生成会话令牌失败: {str(e)}")
            raise
    
    def validate_token(self, token):
        """
        验证会话令牌
        
        Args:
            token: 会话令牌
            
        Returns:
            dict/None: 令牌有效返回用户信息，无效返回None
        """
        try:
            # 检查令牌是否存在
            if token not in self._session_tokens:
                logger.warning("无效的会话令牌")
                return None
            
            token_info = self._session_tokens[token]
            
            # 检查令牌是否过期
            if datetime.now() > token_info['expires_at']:
                # 删除过期令牌
                del self._session_tokens[token]
                logger.warning("会话令牌已过期")
                return None
            
            logger.info(f"会话令牌验证成功，用户ID: {token_info['user_id']}")
            return token_info
        except Exception as e:
            logger.error(f"验证会话令牌失败: {str(e)}")
            return None
    
    def revoke_token(self, token):
        """
        撤销会话令牌
        
        Args:
            token: 会话令牌
            
        Returns:
            bool: 撤销是否成功
        """
        try:
            if token in self._session_tokens:
                del self._session_tokens[token]
                logger.info(f"会话令牌已撤销")
                return True
            return False
        except Exception as e:
            logger.error(f"撤销会话令牌失败: {str(e)}")
            return False
    
    def add_access_control_rule(self, user_role, resource, permission):
        """
        添加访问控制规则
        
        Args:
            user_role: 用户角色
            resource: 资源标识
            permission: 权限类型（read, write, execute等）
        """
        try:
            if user_role not in self._access_control_list:
                self._access_control_list[user_role] = {}
            
            if resource not in self._access_control_list[user_role]:
                self._access_control_list[user_role][resource] = []
            
            if permission not in self._access_control_list[user_role][resource]:
                self._access_control_list[user_role][resource].append(permission)
                logger.info(f"添加访问控制规则: 角色={user_role}, 资源={resource}, 权限={permission}")
        except Exception as e:
            logger.error(f"添加访问控制规则失败: {str(e)}")
            raise
    
    def check_permission(self, user_role, resource, permission):
        """
        检查用户权限
        
        Args:
            user_role: 用户角色
            resource: 资源标识
            permission: 权限类型
            
        Returns:
            bool: 是否有相应权限
        """
        try:
            # 超级管理员角色拥有所有权限
            if user_role == 'admin':
                return True
            
            # 检查访问控制列表
            if (user_role in self._access_control_list and
                resource in self._access_control_list[user_role] and
                permission in self._access_control_list[user_role][resource]):
                logger.info(f"权限检查通过: 角色={user_role}, 资源={resource}, 权限={permission}")
                return True
            
            logger.warning(f"权限检查失败: 角色={user_role}, 资源={resource}, 权限={permission}")
            return False
        except Exception as e:
            logger.error(f"权限检查失败: {str(e)}")
            return False
    
    def log_audit_event(self, user_id, action, resource, success=True, details=None):
        """
        记录审计事件
        
        Args:
            user_id: 用户ID
            action: 执行的操作
            resource: 操作的资源
            success: 操作是否成功
            details: 附加详细信息
        """
        try:
            audit_record = {
                'timestamp': datetime.now(),
                'user_id': user_id,
                'action': action,
                'resource': resource,
                'success': success,
                'details': details or {},
                'ip_address': '127.0.0.1'  # 实际应用中应获取真实IP
            }
            
            self._audit_logs.append(audit_record)
            
            # 限制审计日志大小，避免内存溢出
            if len(self._audit_logs) > 10000:
                self._audit_logs = self._audit_logs[-10000:]
            
            logger.info(f"审计日志记录: 用户={user_id}, 操作={action}, 资源={resource}, 成功={success}")
        except Exception as e:
            logger.error(f"记录审计日志失败: {str(e)}")
    
    def initialize_security(self, func):
        """
        安全初始化装饰器
        用于确保安全管理器在函数执行前被正确初始化
        
        Args:
            func: 要装饰的函数
        
        Returns:
            装饰后的函数
        """
        from functools import wraps
        
        @wraps(func)
        def wrapper(*args, **kwargs):
            # 执行安全初始化
            if not self._initialized:
                self._initialize_security_components()
                self._initialized = True
                logger.info("安全管理器已初始化")
            
            # 执行原始函数
            return func(*args, **kwargs)
        return wrapper
    
    def _initialize_security_components(self):
        """
        初始化安全组件
        执行额外的安全检查和配置
        """
        # 验证加密密钥强度
        if hasattr(self, '_encryption_key') and len(self._encryption_key) < 16:
            logger.warning("加密密钥强度不足，建议使用至少16字节的密钥")
        elif hasattr(self, '_encryption_key'):
            logger.info("密钥强度验证通过")
        else:
            # 确保_encryption_key存在
            self._encryption_key = self._app_secret_key
            logger.info("已创建默认加密密钥")
        
        # 初始化访问控制规则
        # 在当前实现中，默认规则已通过add_access_control_rule方法添加
        
        # 记录安全初始化事件
        self.log_audit_event(
            user_id="system",
            action="initialize_security",
            resource="security_manager",
            success=True,
            details={"version": "1.0"}
        )
    
    def _generate_random_string(self, length=32):
        """
        生成随机字符串
        
        Args:
            length: 字符串长度
            
        Returns:
            str: 随机字符串
        """
        characters = string.ascii_letters + string.digits
        return ''.join(secrets.choice(characters) for _ in range(length))
    
    def generate_password_reset_token(self, user_id, expires_in=3600):
        """
        生成密码重置令牌
        
        Args:
            user_id: 用户ID
            expires_in: 过期时间（秒）
            
        Returns:
            str: 密码重置令牌
        """
        try:
            # 生成更安全的重置令牌
            token = secrets.token_urlsafe(64)
            
            # 计算过期时间
            expires_at = datetime.now() + timedelta(seconds=expires_in)
            
            # 存储重置令牌信息
            self._session_tokens[f"reset_{token}"] = {
                'user_id': user_id,
                'type': 'password_reset',
                'created_at': datetime.now(),
                'expires_at': expires_at
            }
            
            logger.info(f"为用户 {user_id} 生成密码重置令牌")
            self._log_security_event("password_reset_token_generated", f"用户{user_id}请求密码重置")
            return token
        except Exception as e:
            logger.error(f"生成密码重置令牌失败: {str(e)}")
            raise
    
    def validate_password_reset_token(self, token):
        """
        验证密码重置令牌
        
        Args:
            token: 密码重置令牌
            
        Returns:
            dict/None: 令牌有效返回用户信息，无效返回None
        """
        try:
            reset_token_key = f"reset_{token}"
            
            # 检查令牌是否存在
            if reset_token_key not in self._session_tokens:
                logger.warning("无效的密码重置令牌")
                return None
            
            token_info = self._session_tokens[reset_token_key]
            
            # 检查令牌类型
            if token_info.get('type') != 'password_reset':
                logger.warning("令牌类型不匹配")
                return None
            
            # 检查令牌是否过期
            if datetime.now() > token_info['expires_at']:
                # 删除过期令牌
                del self._session_tokens[reset_token_key]
                logger.warning("密码重置令牌已过期")
                return None
            
            logger.info(f"密码重置令牌验证成功，用户ID: {token_info['user_id']}")
            return token_info
        except Exception as e:
            logger.error(f"验证密码重置令牌失败: {str(e)}")
            return None
    
    def reset_password(self, token, new_password):
        """
        重置用户密码
        
        Args:
            token: 密码重置令牌
            new_password: 新密码
            
        Returns:
            bool: 重置是否成功
        """
        try:
            # 验证重置令牌
            token_info = self.validate_password_reset_token(token)
            if not token_info:
                return False
            
            # 检查新密码强度
            if not self._check_password_strength(new_password):
                raise ValueError("新密码强度不符合要求")
            
            # 生成新的密码哈希
            new_hashed_password = self.hash_password(new_password)
            
            # 撤销重置令牌
            reset_token_key = f"reset_{token}"
            del self._session_tokens[reset_token_key]
            
            # 撤销该用户的所有其他会话令牌（强制重新登录）
            self._revoke_all_user_sessions(token_info['user_id'])
            
            logger.info(f"用户 {token_info['user_id']} 密码重置成功")
            self._log_security_event("password_reset_success", f"用户{token_info['user_id']}密码重置成功")
            return True
            
        except Exception as e:
            logger.error(f"重置密码失败: {str(e)}")
            self._log_security_event("password_reset_failure", f"密码重置失败: {str(e)}")
            return False
    
    def _revoke_all_user_sessions(self, user_id):
        """
        撤销指定用户的所有会话令牌
        
        Args:
            user_id: 用户ID
        """
        try:
            tokens_to_revoke = []
            for token, token_info in self._session_tokens.items():
                if (token_info.get('user_id') == user_id and 
                    token_info.get('type') != 'password_reset'):
                    tokens_to_revoke.append(token)
            
            for token in tokens_to_revoke:
                del self._session_tokens[token]
            
            logger.info(f"已撤销用户 {user_id} 的 {len(tokens_to_revoke)} 个会话令牌")
        except Exception as e:
            logger.error(f"撤销用户会话失败: {str(e)}")
    
    def check_account_security(self, user_id):
        """
        检查账户安全性
        
        Args:
            user_id: 用户ID
            
        Returns:
            dict: 安全性检查结果
        """
        try:
            security_status = {
                'user_id': user_id,
                'active_sessions': 0,
                'recent_failed_attempts': 0,
                'security_warnings': [],
                'last_password_change': None,
                'overall_security_score': 100
            }
            
            # 统计活跃会话
            for token, token_info in self._session_tokens.items():
                if (token_info.get('user_id') == user_id and 
                    token_info.get('type') != 'password_reset' and
                    datetime.now() <= token_info.get('expires_at')):
                    security_status['active_sessions'] += 1
            
            # 检查会话数量
            if security_status['active_sessions'] > 3:
                security_status['security_warnings'].append("活跃会话数量过多")
                security_status['overall_security_score'] -= 20
            
            # 检查最近的审计日志
            recent_logs = [log for log in self._audit_logs[-100:] 
                          if 'user_id' in log.get('message', '') and 
                          str(user_id) in log['message'] and
                          log.get('timestamp', '')]
            
            for log in recent_logs[-10:]:
                if 'password_verification_failure' in log.get('event_type', ''):
                    security_status['recent_failed_attempts'] += 1
            
            if security_status['recent_failed_attempts'] > 5:
                security_status['security_warnings'].append("最近密码验证失败次数过多")
                security_status['overall_security_score'] -= 30
            
            return security_status
            
        except Exception as e:
            logger.error(f"检查账户安全性失败: {str(e)}")
            return {'error': str(e)}
    
    def sanitize_input(self, input_data):
        """
        清理用户输入，防止注入攻击
        
        Args:
            input_data: 输入数据
            
        Returns:
            str: 清理后的输入
        """
        if not isinstance(input_data, str):
            return input_data
        
        # 移除可能的危险字符
        dangerous_chars = ['<script', '</script>', 'javascript:', 'onerror=', 'onload=']
        result = input_data
        for dangerous_char in dangerous_chars:
            result = result.replace(dangerous_char.lower(), '')
            result = result.replace(dangerous_char.upper(), '')
            result = result.replace(dangerous_char.title(), '')
        
        return result.strip()


# 创建全局安全管理器实例
SECURITY_MANAGER = SecurityManager()


# 安全装饰器
def secure_access(user_role, resource, permission):
    """
    访问控制装饰器
    
    Args:
        user_role: 所需用户角色
        resource: 资源标识
        permission: 所需权限
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            # 检查权限
            if SECURITY_MANAGER.check_permission(user_role, resource, permission):
                return func(*args, **kwargs)
            else:
                raise PermissionError(f"权限不足: 需要 {user_role} 角色对 {resource} 的 {permission} 权限")
        return wrapper
    return decorator


def audit_log(user_id_param='user_id'):
    """
    审计日志装饰器
    
    Args:
        user_id_param: 用户ID参数名
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            # 获取用户ID
            user_id = kwargs.get(user_id_param, 'unknown')
            
            # 获取函数信息
            func_name = func.__name__
            resource = func.__module__
            
            try:
                # 执行函数
                result = func(*args, **kwargs)
                
                # 记录成功的审计日志
                SECURITY_MANAGER.log_audit_event(
                    user_id=user_id,
                    action=func_name,
                    resource=resource,
                    success=True
                )
                
                return result
            except Exception as e:
                # 记录失败的审计日志
                SECURITY_MANAGER.log_audit_event(
                    user_id=user_id,
                    action=func_name,
                    resource=resource,
                    success=False,
                    details={'error': str(e)}
                )
                
                # 重新抛出异常
                raise
        return wrapper
    return decorator