#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
岩土工程勘察数据管理系统 - 主入口文件
"""

import sys
import os
import logging

# 确保项目根目录在Python路径中
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)
sys.path.insert(0, os.path.join(project_root, 'src'))

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('geotech.log', encoding='utf-8'), 
        logging.StreamHandler()
    ]
)

logger = logging.getLogger('GeotechMain')

# 直接导入修复后的MainWindow类
from src.ui.main_window import MainWindow
from PyQt5.QtWidgets import QApplication, QAction

# 导入业务管理器
from src.business.business_manager import BusinessManager

def initialize_environment():
    """初始化应用环境"""
    logger.info("初始化应用环境")
    # 这里可以添加环境初始化逻辑
    return True

def load_configuration():
    """加载配置"""
    logger.info("加载配置")
    # 这里可以添加配置加载逻辑
    return {}

def initialize_database():
    """初始化数据库连接"""
    logger.info("初始化数据库连接")
    try:
        logger.info("尝试创建BusinessManager实例")
        db_manager = BusinessManager()
        logger.info(f"成功创建BusinessManager实例: {type(db_manager)}")
        
        logger.info("检查BusinessManager的方法")
        methods = ['set_current_project', 'get_current_project', 'get_current_project_id']
        for method in methods:
            if hasattr(db_manager, method):
                logger.info(f"[OK] BusinessManager包含{method}方法")
            else:
                logger.warning(f"[ERROR] BusinessManager缺少{method}方法")
        
        logger.info("尝试连接数据库")
        if db_manager.connect():
            logger.info("数据库连接成功")
            
            # 尝试获取所有项目并设置默认项目
            try:
                projects = db_manager.get_all_projects()
                logger.info(f"获取到 {len(projects)} 个项目")
                
                if projects:
                    # 设置第一个项目为默认当前项目
                    default_project = projects[0]
                    default_project_id = getattr(default_project, 'project_id', None) or getattr(default_project, 'id', None)
                    
                    if default_project_id:
                        logger.info(f"尝试设置默认项目: ID={default_project_id}, 名称={default_project.project_name}")
                        if db_manager.set_current_project(default_project_id):
                            logger.info("默认项目设置成功")
                        else:
                            logger.warning("默认项目设置失败")
            except Exception as e:
                logger.error(f"设置默认项目失败: {str(e)}")
        else:
            logger.warning("数据库连接失败")
        return db_manager
    except Exception as e:
        logger.error(f"初始化数据库失败: {str(e)}")
        import traceback
        logger.error(f"详细错误信息: {traceback.format_exc()}")
        return None

def create_main_window(business_manager=None):
    """创建主窗口"""
    logger.info("创建主窗口")
    try:
        app = QApplication(sys.argv)
        main_window = MainWindow(business_manager=business_manager)
        
        # 验证exit_action属性存在
        if hasattr(main_window, 'exit_action'):
            logger.info("[OK] exit_action属性存在")
        else:
            logger.error("[ERROR] exit_action属性不存在")
        
        main_window.show()
        return app, main_window
    except Exception as e:
        logger.error(f"创建主窗口失败: {str(e)}")
        raise

def main():
    """
    主函数
    """
    logger.info("启动岩土工程勘察数据管理系统")
    
    try:
        # 初始化环境
        initialize_environment()
        
        # 加载配置
        config_manager = load_configuration()
        
        # 初始化数据库
        db_manager = initialize_database()
        
        # 创建主窗口
        app, main_window = create_main_window(business_manager=db_manager)
        
        # 运行应用程序
        logger.info("应用程序开始运行")
        sys.exit(app.exec_())
        
    except Exception as e:
        logger.critical(f"程序运行出错: {str(e)}")
        print(f"错误: {str(e)}")
        sys.exit(1)
    
    finally:
        # 清理资源
        if 'db_manager' in locals() and db_manager:
            try:
                db_manager.disconnect()
                logger.info("数据库连接已关闭")
            except:
                pass
        
        logger.info("程序已退出")

if __name__ == "__main__":
    main()