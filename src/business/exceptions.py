"""
业务层异常定义
"""


class AppError(Exception):
    """
    应用程序异常基类，用于标识业务操作中的错误
    """
    def __init__(self, message, error_code=None):
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)


class DatabaseConnectionError(AppError):
    """
    数据库连接错误
    """
    def __init__(self, message="数据库连接失败", error_code="DB_CONNECTION_ERROR"):
        super().__init__(message, error_code)


class DataValidationError(AppError):
    """
    数据验证错误
    """
    def __init__(self, message="数据验证失败", error_code="DATA_VALIDATION_ERROR"):
        super().__init__(message, error_code)


class ProjectError(AppError):
    """
    项目相关错误
    """
    def __init__(self, message="项目操作失败", error_code="PROJECT_ERROR"):
        super().__init__(message, error_code)
