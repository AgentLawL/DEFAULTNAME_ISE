"""
异步非阻塞日志系统 - 不影响性能测试时间测量
所有日志操作都是异步的，不阻塞主流程
"""
import json
import queue
import threading
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional

class AsyncISELogger:
    """异步日志系统 - 不阻塞主流程"""
    
    def __init__(self, log_dir: Path = None, buffer_size: int = 1000):
        self.log_dir = log_dir or Path("logs")
        self.log_dir.mkdir(exist_ok=True)
        
        # 内存队列 - 快速写入，不阻塞
        self.log_queue = queue.Queue(maxsize=buffer_size)
        
        # 后台线程标志
        self._stop_event = threading.Event()
        self._worker_thread = None
        
        # 当前查询上下文（仅内存，不涉及 I/O）
        self.current_query_id = None
        self.current_query = None
        
        # 启动后台写入线程
        self._start_worker()
    
    def _start_worker(self):
        """启动后台日志写入线程"""
        if self._worker_thread is None or not self._worker_thread.is_alive():
            self._worker_thread = threading.Thread(
                target=self._log_worker,
                daemon=True,
                name="ISELoggerWorker"
            )
            self._worker_thread.start()
    
    def _log_worker(self):
        """后台线程：从队列读取日志并写入文件"""
        # 为每个日志类型创建文件处理器
        workflow_file = None
        api_file = None
        error_file = None
        
        try:
            workflow_file = open(self.log_dir / "workflow.log", "a", encoding="utf-8")
            api_file = open(self.log_dir / "api_calls.log", "a", encoding="utf-8")
            error_file = open(self.log_dir / "errors.log", "a", encoding="utf-8")
            
            files = {
                "workflow": workflow_file,
                "api": api_file,
                "error": error_file
            }
            
            while not self._stop_event.is_set():
                try:
                    # 从队列获取日志条目（超时1秒，避免无限阻塞）
                    log_entry = self.log_queue.get(timeout=1.0)
                    
                    if log_entry is None:  # 停止信号
                        break
                    
                    # 写入对应的日志文件
                    log_type = log_entry.get("type", "workflow")
                    file = files.get(log_type, workflow_file)
                    
                    # 写入 JSON 格式的日志
                    file.write(json.dumps(log_entry, ensure_ascii=False, default=str) + "\n")
                    file.flush()  # 立即刷新到磁盘
                    
                    self.log_queue.task_done()
                    
                except queue.Empty:
                    # 队列为空，继续等待
                    continue
                except Exception as e:
                    # 日志写入错误不应该影响主流程
                    print(f"⚠️ Log write error (non-blocking): {e}")
                    
        finally:
            # 关闭所有文件
            for f in [workflow_file, api_file, error_file]:
                if f:
                    try:
                        f.close()
                    except:
                        pass
    
    def start_query(self, query: str, query_id: str = None):
        """开始记录查询 - 仅内存操作，立即返回"""
        self.current_query_id = query_id or datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        self.current_query = query
        
        # 放入队列（非阻塞，如果队列满则丢弃）
        try:
            self.log_queue.put_nowait({
                "type": "workflow",
                "event": "query_started",
                "query_id": self.current_query_id,
                "query": query,
                "timestamp": datetime.now().isoformat()
            })
        except queue.Full:
            pass  # 队列满时静默丢弃，不影响主流程
    
    def log_workflow_step(
        self,
        step_name: str,
        step_type: str,
        input_data: Dict[str, Any],
        output_data: Dict[str, Any] = None,
        duration: float = None,
        success: bool = True,
        error: str = None
    ):
        """记录 workflow 步骤 - 仅内存操作，立即返回"""
        try:
            self.log_queue.put_nowait({
                "type": "workflow",
                "event": "workflow_step",
                "query_id": self.current_query_id,
                "query": self.current_query,
                "step_name": step_name,
                "step_type": step_type,
                "input": input_data,
                "output": output_data,
                "duration_seconds": duration,
                "success": success,
                "error": error,
                "timestamp": datetime.now().isoformat()
            })
        except queue.Full:
            pass
    
    def log_api_call(
        self,
        api_name: str,
        endpoint: str,
        method: str,
        request_data: Dict[str, Any],
        response_data: Dict[str, Any] = None,
        status_code: int = None,
        duration: float = None,
        is_mock: bool = False,
        error: str = None
    ):
        """记录 API 调用 - 仅内存操作，立即返回"""
        # 清理 API keys
        sanitized_request = self._sanitize_api_keys(request_data)
        
        try:
            self.log_queue.put_nowait({
                "type": "api",
                "event": "api_call",
                "query_id": self.current_query_id,
                "query": self.current_query,
                "api_name": api_name,
                "endpoint": endpoint,
                "method": method,
                "request": sanitized_request,
                "response": response_data,
                "status_code": status_code,
                "duration_seconds": duration,
                "is_mock": is_mock,  # 关键：标记 mock 数据
                "error": error,
                "timestamp": datetime.now().isoformat()
            })
        except queue.Full:
            pass
    
    def log_agent_execution(
        self,
        agent_name: str,
        input_data: Dict[str, Any],
        result: Any,
        has_real_data: bool,
        duration: float = None,
        error: str = None
    ):
        """记录 agent 执行 - 仅内存操作，立即返回"""
        is_mock = not has_real_data
        
        try:
            self.log_queue.put_nowait({
                "type": "workflow",
                "event": "agent_execution",
                "query_id": self.current_query_id,
                "query": self.current_query,
                "agent_name": agent_name,
                "input": input_data,
                "result": result,
                "has_real_data": has_real_data,
                "is_mock": is_mock,  # 关键：标记 mock 数据
                "duration_seconds": duration,
                "error": error,
                "timestamp": datetime.now().isoformat()
            })
        except queue.Full:
            pass
    
    def log_error(
        self,
        error_type: str,
        error_message: str,
        traceback_str: str,
        context: Dict[str, Any] = None
    ):
        """记录错误 - 仅内存操作，立即返回"""
        try:
            self.log_queue.put_nowait({
                "type": "error",
                "event": "error",
                "query_id": self.current_query_id,
                "query": self.current_query,
                "error_type": error_type,
                "error_message": error_message,
                "traceback": traceback_str,
                "context": context or {},
                "timestamp": datetime.now().isoformat()
            })
        except queue.Full:
            pass
    
    def end_query(self, success: bool, total_duration: float, summary: Dict[str, Any] = None):
        """结束查询记录 - 仅内存操作，立即返回"""
        try:
            self.log_queue.put_nowait({
                "type": "workflow",
                "event": "query_completed",
                "query_id": self.current_query_id,
                "query": self.current_query,
                "success": success,
                "total_duration_seconds": total_duration,
                "summary": summary or {},
                "timestamp": datetime.now().isoformat()
            })
        except queue.Full:
            pass
    
    def _sanitize_api_keys(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """清理 API keys（仅内存操作）"""
        if not isinstance(data, dict):
            return data
        
        sanitized = {}
        key_fields = ['api_key', 'apikey', 'key', 'token', 'authorization', 'x-api-key']
        
        for k, v in data.items():
            if k.lower() in key_fields:
                sanitized[k] = "***MASKED***"
            elif isinstance(v, dict):
                sanitized[k] = self._sanitize_api_keys(v)
            elif isinstance(v, list):
                sanitized[k] = [self._sanitize_api_keys(item) if isinstance(item, dict) else item 
                               for item in v]
            else:
                sanitized[k] = v
        
        return sanitized
    
    def flush(self):
        """等待所有日志写入完成（仅在测试结束时调用）"""
        self.log_queue.join()  # 等待队列中的所有任务完成
    
    def shutdown(self):
        """关闭日志系统"""
        self._stop_event.set()
        self.log_queue.put(None)  # 发送停止信号
        if self._worker_thread:
            self._worker_thread.join(timeout=5.0)

# 全局日志实例
_logger_instance = None

def get_logger() -> AsyncISELogger:
    """获取全局日志实例"""
    global _logger_instance
    if _logger_instance is None:
        _logger_instance = AsyncISELogger()
    return _logger_instance

