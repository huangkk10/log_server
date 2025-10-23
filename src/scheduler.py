"""
排程管理模組
定期執行 log 上傳和清理任務
"""

import logging
import schedule
import time
import threading
from datetime import datetime
from typing import Callable, Optional


class TaskScheduler:
    """任務排程器"""
    
    def __init__(self):
        """初始化排程器"""
        self.running = False
        self.thread: Optional[threading.Thread] = None
        self.logger = logging.getLogger(__name__)
    
    def add_daily_task(self, task_func: Callable, time_str: str, task_name: str = "task"):
        """
        新增每日定時任務
        
        Args:
            task_func: 要執行的函數
            time_str: 執行時間 (格式: "HH:MM")
            task_name: 任務名稱
        """
        schedule.every().day.at(time_str).do(task_func).tag(task_name)
        self.logger.info(f"Scheduled daily task '{task_name}' at {time_str}")
    
    def add_hourly_task(self, task_func: Callable, task_name: str = "task"):
        """
        新增每小時任務
        
        Args:
            task_func: 要執行的函數
            task_name: 任務名稱
        """
        schedule.every().hour.do(task_func).tag(task_name)
        self.logger.info(f"Scheduled hourly task '{task_name}'")
    
    def add_interval_task(self, task_func: Callable, hours: int, task_name: str = "task"):
        """
        新增間隔執行任務
        
        Args:
            task_func: 要執行的函數
            hours: 間隔小時數
            task_name: 任務名稱
        """
        schedule.every(hours).hours.do(task_func).tag(task_name)
        self.logger.info(f"Scheduled task '{task_name}' every {hours} hours")
    
    def start(self):
        """啟動排程器"""
        if self.running:
            self.logger.warning("Scheduler is already running")
            return
        
        self.running = True
        self.logger.info("Starting task scheduler...")
        
        # 在新執行緒中執行排程
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()
    
    def stop(self):
        """停止排程器"""
        self.logger.info("Stopping task scheduler...")
        self.running = False
        
        if self.thread:
            self.thread.join(timeout=5)
            self.thread = None
        
        # 清除所有排程
        schedule.clear()
        self.logger.info("Task scheduler stopped")
    
    def _run_loop(self):
        """排程執行迴圈"""
        while self.running:
            try:
                schedule.run_pending()
                time.sleep(1)
            except Exception as e:
                self.logger.error(f"Error in scheduler loop: {e}")
    
    def run_task_now(self, tag: str):
        """
        立即執行指定的任務
        
        Args:
            tag: 任務標籤
        """
        jobs = schedule.get_jobs(tag)
        if jobs:
            for job in jobs:
                self.logger.info(f"Running task '{tag}' immediately")
                job.run()
        else:
            self.logger.warning(f"No task found with tag '{tag}'")
    
    def get_next_run_time(self, tag: str) -> Optional[datetime]:
        """
        取得下次執行時間
        
        Args:
            tag: 任務標籤
            
        Returns:
            下次執行時間
        """
        jobs = schedule.get_jobs(tag)
        if jobs:
            return jobs[0].next_run
        return None
    
    def list_tasks(self) -> list:
        """
        列出所有任務
        
        Returns:
            任務資訊列表
        """
        tasks = []
        for job in schedule.get_jobs():
            tasks.append({
                'tags': list(job.tags),
                'next_run': job.next_run,
                'interval': job.interval,
                'unit': job.unit
            })
        return tasks
    
    def __enter__(self):
        """Context manager 進入"""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager 退出"""
        self.stop()


if __name__ == "__main__":
    # 測試程式
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    def test_task():
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Task executed!")
    
    scheduler = TaskScheduler()
    
    # 新增測試任務 (每 5 秒執行一次)
    schedule.every(5).seconds.do(test_task).tag("test")
    
    try:
        scheduler.start()
        print("Scheduler is running. Press Ctrl+C to stop...")
        
        # 保持執行
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        scheduler.stop()
