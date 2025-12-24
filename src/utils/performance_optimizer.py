import time
import threading
import functools
import gc
import logging
from collections import OrderedDict
from datetime import datetime, timedelta

# 配置性能日志
perf_logger = logging.getLogger(__name__)

# 配置日志
logger = logging.getLogger(__name__)

class AdvancedCache:
    """
    高级缓存管理器
    支持自动过期、LRU淘汰、大小限制等功能
    """
    def __init__(self, max_size=100, ttl=3600, cleanup_interval=60):
        """
        初始化高级缓存
        
        Args:
            max_size: 缓存最大条目数
            ttl: 缓存条目生存时间(秒)
            cleanup_interval: 清理间隔(秒)
        """
        self.cache = OrderedDict()  # 使用OrderedDict实现LRU
        self.max_size = max_size
        self.ttl = ttl
        self.lock = threading.RLock()  # 可重入锁保证线程安全
        self.cleanup_interval = cleanup_interval
        
        # 启动自动清理线程
        self._stop_cleanup = False
        self._cleanup_thread = threading.Thread(target=self._auto_cleanup, daemon=True)
        self._cleanup_thread.start()
    
    def get(self, key):
        """
        获取缓存值
        
        Args:
            key: 缓存键
            
        Returns:
            缓存的值，如果不存在或已过期返回None
        """
        with self.lock:
            if key not in self.cache:
                return None
            
            value, expiry = self.cache[key]
            
            # 检查是否过期
            if time.time() > expiry:
                self.cache.pop(key)
                return None
            
            # 更新访问顺序（LRU）
            self.cache.move_to_end(key)
            return value
    
    def set(self, key, value, ttl=None):
        """
        设置缓存值
        
        Args:
            key: 缓存键
            value: 缓存值
            ttl: 可选的自定义过期时间(秒)
        """
        with self.lock:
            # 如果达到最大大小，移除最久未使用的条目
            if len(self.cache) >= self.max_size and key not in self.cache:
                self.cache.popitem(last=False)
            
            # 设置过期时间
            expiry_time = time.time() + (ttl or self.ttl)
            self.cache[key] = (value, expiry_time)
            
            # 更新访问顺序
            self.cache.move_to_end(key)
    
    def delete(self, key):
        """
        删除缓存项
        
        Args:
            key: 缓存键
        """
        with self.lock:
            if key in self.cache:
                self.cache.pop(key)
    
    def clear(self):
        """
        清空缓存
        """
        with self.lock:
            self.cache.clear()
    
    def size(self):
        """
        获取缓存大小
        
        Returns:
            int: 缓存条目数量
        """
        with self.lock:
            self._remove_expired()  # 先移除过期项
            return len(self.cache)
    
    def _remove_expired(self):
        """
        移除所有过期的缓存项
        """
        current_time = time.time()
        expired_keys = [key for key, (_, expiry) in self.cache.items() if current_time > expiry]
        
        for key in expired_keys:
            self.cache.pop(key)
    
    def _auto_cleanup(self):
        """
        自动清理过期项的后台线程
        """
        while not self._stop_cleanup:
            try:
                time.sleep(self.cleanup_interval)
                with self.lock:
                    self._remove_expired()
                    # 如果缓存过大，清理部分最久未使用的项
                    if len(self.cache) > self.max_size * 0.8:
                        while len(self.cache) > self.max_size * 0.7:
                            self.cache.popitem(last=False)
            except Exception as e:
                logger.error(f"缓存自动清理失败: {str(e)}")
    
    def __del__(self):
        """
        析构函数，停止清理线程
        """
        self._stop_cleanup = True
        if hasattr(self, '_cleanup_thread') and self._cleanup_thread.is_alive():
            try:
                # 尝试等待线程结束，但不阻塞
                self._cleanup_thread.join(timeout=1)
            except:
                pass

# 创建全局缓存实例
GLOBAL_CACHE = AdvancedCache(max_size=500, ttl=7200)  # 2小时过期

class AsyncTaskManager:
    """
    异步任务管理器
    管理和执行异步任务，避免阻塞UI
    """
    def __init__(self):
        """
        初始化异步任务管理器
        """
        self.tasks = {}
        self.lock = threading.RLock()
        self.max_concurrent_tasks = 4  # 最大并发任务数
        self.active_tasks = 0
    
    def run_async(self, task_func, callback=None, priority=0, **kwargs):
        """
        异步运行任务
        
        Args:
            task_func: 要运行的任务函数
            callback: 任务完成后的回调函数
            priority: 任务优先级（数字越小优先级越高）
            **kwargs: 传递给任务函数的参数
            
        Returns:
            str: 任务ID
        """
        task_id = f"task_{time.time()}_{threading.get_ident()}"
        
        with self.lock:
            # 如果活跃任务太多，将任务加入队列
            if self.active_tasks >= self.max_concurrent_tasks:
                self.tasks[task_id] = (task_func, callback, priority, kwargs)
                logger.debug(f"任务 {task_id} 已加入队列，等待执行")
                return task_id
            
            self.active_tasks += 1
        
        # 启动任务线程
        thread = threading.Thread(
            target=self._execute_task,
            args=(task_id, task_func, callback, kwargs),
            daemon=True
        )
        thread.start()
        
        logger.debug(f"任务 {task_id} 已启动执行")
        return task_id
    
    def _execute_task(self, task_id, task_func, callback, kwargs):
        """
        执行任务的内部方法
        
        Args:
            task_id: 任务ID
            task_func: 任务函数
            callback: 回调函数
            kwargs: 任务参数
        """
        result = None
        error = None
        
        try:
            # 执行任务
            result = task_func(**kwargs)
        except Exception as e:
            logger.error(f"异步任务 {task_id} 执行失败: {str(e)}")
            error = e
        finally:
            # 更新活跃任务计数
            with self.lock:
                self.active_tasks -= 1
                
                # 执行下一个优先级最高的任务
                if self.tasks:
                    try:
                        self._execute_next_task()
                    except Exception as e:
                        logger.error(f"执行下一个任务时出错: {str(e)}")
                        import traceback
                        traceback.print_exc()
            
            # 执行回调
            if callback:
                try:
                    callback(result=result, error=error, task_id=task_id)
                except Exception as e:
                    logger.error(f"任务 {task_id} 回调执行失败: {str(e)}")
    
    def _execute_next_task(self):
        """
        执行队列中下一个优先级最高的任务
        """
        # 按优先级排序任务
        sorted_tasks = sorted(
            self.tasks.items(),
            key=lambda x: x[1][2]  # 优先级是元组的第三个元素
        )
        
        if not sorted_tasks:
            return
        
        task_id, (task_func, callback, priority, kwargs) = sorted_tasks[0]
        del self.tasks[task_id]  # 从队列中移除
        
        self.active_tasks += 1
        
        # 启动新任务
        thread = threading.Thread(
            target=self._execute_task,
            args=(task_id, task_func, callback, kwargs),
            daemon=True
        )
        thread.start()
        
        logger.debug(f"从队列启动任务 {task_id}，优先级: {priority}")
    
    def cancel_task(self, task_id):
        """
        取消任务
        
        Args:
            task_id: 任务ID
            
        Returns:
            bool: 是否成功取消
        """
        with self.lock:
            if task_id in self.tasks:
                del self.tasks[task_id]
                logger.debug(f"任务 {task_id} 已从队列中取消")
                return True
        return False
    
    def get_active_task_count(self):
        """
        获取当前活跃任务数
        
        Returns:
            int: 活跃任务数
        """
        with self.lock:
            return self.active_tasks
    
    def get_queued_task_count(self):
        """
        获取队列中的任务数
        
        Returns:
            int: 队列任务数
        """
        with self.lock:
            return len(self.tasks)

# 创建全局异步任务管理器实例
ASYNC_MANAGER = AsyncTaskManager()

def async_task(callback=None, priority=0):
    """
    异步任务装饰器
    
    Args:
        callback: 任务完成后的回调函数
        priority: 任务优先级
        
    Returns:
        装饰后的函数
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # 将self或cls参数转换为kwargs
            if args:
                # 如果是实例方法，第一个参数是self
                if hasattr(args[0], func.__name__):
                    kwargs['self'] = args[0]
                    args = args[1:]
                # 如果是类方法，第一个参数是cls
                elif isinstance(args[0], type) and hasattr(args[0], func.__name__):
                    kwargs['cls'] = args[0]
                    args = args[1:]
            
            # 处理剩余的位置参数
            if args:
                kwargs['args'] = args
            
            # 运行异步任务
            return ASYNC_MANAGER.run_async(
                task_func=func,
                callback=callback,
                priority=priority,
                **kwargs
            )
        return wrapper
    return decorator

class ResourceOptimizer:
    """
    资源优化器
    提供内存管理、对象池等功能
    """
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        """
        单例模式
        """
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(ResourceOptimizer, cls).__new__(cls)
                cls._instance._init()
        return cls._instance
    
    def _init(self):
        """
        初始化资源优化器
        """
        self.object_pools = {}
        self.pool_locks = {}
        self.last_gc_time = time.time()
        self.gc_interval = 300  # 5分钟进行一次垃圾回收
    
    def create_object_pool(self, pool_name, create_func, max_size=100, validate_func=None):
        """
        创建对象池
        
        Args:
            pool_name: 池名称
            create_func: 创建对象的函数
            max_size: 池的最大大小
            validate_func: 验证对象有效性的函数
        """
        with self._lock:
            self.object_pools[pool_name] = {
                'pool': [],
                'create_func': create_func,
                'max_size': max_size,
                'validate_func': validate_func or (lambda obj: True)
            }
            self.pool_locks[pool_name] = threading.RLock()
            logger.debug(f"对象池 '{pool_name}' 已创建，最大大小: {max_size}")
    
    def get_object(self, pool_name):
        """
        从对象池获取对象
        
        Args:
            pool_name: 池名称
            
        Returns:
            对象实例
        """
        if pool_name not in self.object_pools:
            raise ValueError(f"对象池 '{pool_name}' 不存在")
        
        pool_info = self.object_pools[pool_name]
        lock = self.pool_locks[pool_name]
        
        with lock:
            # 尝试从池中获取有效对象
            while pool_info['pool']:
                obj = pool_info['pool'].pop()
                if pool_info['validate_func'](obj):
                    return obj
            
            # 池中没有可用对象，创建新对象
            logger.debug(f"对象池 '{pool_name}' 中无可用对象，创建新对象")
            return pool_info['create_func']()
    
    def return_object(self, pool_name, obj):
        """
        将对象归还到对象池
        
        Args:
            pool_name: 池名称
            obj: 要归还的对象
        """
        if pool_name not in self.object_pools:
            raise ValueError(f"对象池 '{pool_name}' 不存在")
        
        pool_info = self.object_pools[pool_name]
        lock = self.pool_locks[pool_name]
        
        with lock:
            # 检查池是否已满
            if len(pool_info['pool']) < pool_info['max_size']:
                # 验证对象有效性
                if pool_info['validate_func'](obj):
                    pool_info['pool'].append(obj)
                    logger.debug(f"对象已归还到池 '{pool_name}'")
                    return True
            
            # 池已满或对象无效，丢弃对象
            logger.debug(f"对象池 '{pool_name}' 已满或对象无效，丢弃对象")
            return False
    
    def optimize_memory(self, force=False):
        """
        优化内存使用
        
        Args:
            force: 是否强制进行垃圾回收
            
        Returns:
            dict: 垃圾回收统计信息
        """
        current_time = time.time()
        
        # 检查是否需要进行垃圾回收
        if not force and (current_time - self.last_gc_time < self.gc_interval):
            return None
        
        # 记录垃圾回收前的统计信息
        gc_stats_before = {
            'collected': gc.get_count(),
            'threshold': gc.get_threshold()
        }
        
        # 执行垃圾回收
        logger.info("开始内存优化和垃圾回收")
        
        # 分代垃圾回收
        collected = gc.collect(0)  # 第0代
        collected += gc.collect(1)  # 第1代
        collected += gc.collect(2)  # 第2代
        
        # 更新最后回收时间
        self.last_gc_time = current_time
        
        # 记录垃圾回收后的统计信息
        gc_stats_after = {
            'collected': gc.get_count(),
            'threshold': gc.get_threshold()
        }
        
        stats = {
            'collected_objects': collected,
            'before': gc_stats_before,
            'after': gc_stats_after,
            'timestamp': current_time
        }
        
        logger.info(f"内存优化完成，回收了 {collected} 个对象")
        return stats
    
    def clear_object_pool(self, pool_name):
        """
        清空对象池
        
        Args:
            pool_name: 池名称
        """
        if pool_name not in self.object_pools:
            raise ValueError(f"对象池 '{pool_name}' 不存在")
        
        with self.pool_locks[pool_name]:
            cleared_count = len(self.object_pools[pool_name]['pool'])
            self.object_pools[pool_name]['pool'] = []
            logger.info(f"对象池 '{pool_name}' 已清空，共 {cleared_count} 个对象")
        
        return cleared_count

# 创建全局资源优化器实例
RESOURCE_OPTIMIZER = ResourceOptimizer()

def cached(cache_key=None, ttl=3600):
    """
    方法缓存装饰器
    
    Args:
        cache_key: 缓存键（可选，默认基于函数名和参数生成）
        ttl: 缓存时间（秒）
        
    Returns:
        装饰后的函数
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # 生成缓存键
            if cache_key:
                # 如果提供了缓存键，使用它
                key = cache_key
            else:
                # 否则基于函数名和参数生成
                key_parts = [func.__module__, func.__qualname__]
                
                # 添加位置参数
                for arg in args:
                    # 避免包含不可哈希的对象
                    try:
                        key_parts.append(str(arg))
                    except:
                        key_parts.append(repr(arg)[:50])  # 限制长度
                
                # 添加关键字参数（排序确保一致性）
                for k, v in sorted(kwargs.items()):
                    try:
                        key_parts.append(f"{k}:{v}")
                    except:
                        key_parts.append(f"{k}:{repr(v)[:50]}")
                
                # 组合成最终的键
                key = ":".join(key_parts)
                # 限制键的长度
                if len(key) > 1000:
                    key = key[:1000]
            
            # 尝试从缓存获取
            cached_value = GLOBAL_CACHE.get(key)
            if cached_value is not None:
                logger.debug(f"缓存命中: {key}")
                return cached_value
            
            # 执行函数
            result = func(*args, **kwargs)
            
            # 缓存结果
            GLOBAL_CACHE.set(key, result, ttl)
            logger.debug(f"缓存设置: {key}")
            
            return result
        
        # 添加清除缓存的方法
        def clear_cache():
            """清除此函数的所有缓存"""
            # 由于无法直接获取所有相关键，这里我们只能记录
            logger.info(f"请求清除函数 '{func.__qualname__}' 的缓存")
            # 实际应用中可能需要更复杂的缓存管理策略
        
        wrapper.clear_cache = clear_cache
        return wrapper
    return decorator

class PerformanceMonitor:
    """
    性能监控器
    用于监控函数执行时间和资源使用情况
    """
    def __init__(self):
        """
        初始化性能监控器
        """
        self.metrics = {}
        self.lock = threading.RLock()
        
    def measure(self, func):
        """
        函数执行时间测量装饰器
        测量并记录函数的执行时间
        
        Args:
            func: 要测量的函数
        
        Returns:
            装饰后的函数
        """
        import functools
        
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                end_time = time.time()
                execution_time = end_time - start_time
                
                # 记录执行时间
                func_name = f"{func.__module__}.{func.__qualname__}"
                perf_logger.info(f"函数 {func_name} 执行时间: {execution_time:.4f} 秒")
                
                # 更新性能监控器中的指标
                with self.lock:
                    if func_name not in self.metrics:
                        self.metrics[func_name] = {
                            'total_time': 0,
                            'calls': 0,
                            'min_time': float('inf'),
                            'max_time': 0
                        }
                    
                    self.metrics[func_name]['total_time'] += execution_time
                    self.metrics[func_name]['calls'] += 1
                    self.metrics[func_name]['min_time'] = min(self.metrics[func_name]['min_time'], execution_time)
                    self.metrics[func_name]['max_time'] = max(self.metrics[func_name]['max_time'], execution_time)
        
        return wrapper
    
    def get_all_metrics(self):
        """
        获取所有函数的性能指标
        
        Returns:
            dict: 所有函数的性能指标
        """
        with self.lock:
            # 返回副本以避免并发问题
            return dict(self.metrics)
    
    def reset_metrics(self):
        """
        重置所有性能指标
        """
        with self.lock:
            self.metrics.clear()
            logger.info("性能指标已重置")

# 全局性能监控器实例
_performance_monitor = PerformanceMonitor()

# 初始化性能监控器装饰器
def initialize_performance_monitor(func):
    """
    初始化性能监控的装饰器
    用于确保性能监控器在函数执行前被正确初始化
    
    Args:
        func: 要装饰的函数
    
    Returns:
        装饰后的函数
    """
    import functools
    
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        # 确保全局性能监控器已初始化
        global _performance_monitor
        if _performance_monitor is None:
            _performance_monitor = PerformanceMonitor()
            perf_logger.info("性能监控器已初始化")
        
        # 执行原始函数
        return func(*args, **kwargs)
    return wrapper

# 创建全局性能监控器实例
PERFORMANCE_MONITOR = _performance_monitor

# 导出常用装饰器和类
performance_measure = PERFORMANCE_MONITOR.measure

__all__ = [
    'AdvancedCache',
    'GLOBAL_CACHE',
    'AsyncTaskManager',
    'ASYNC_MANAGER',
    'async_task',
    'ResourceOptimizer',
    'RESOURCE_OPTIMIZER',
    'cached',
    'PerformanceMonitor',
    'PERFORMANCE_MONITOR',
    'performance_measure'
]