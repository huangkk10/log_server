"""
Log 儲存模組
管理本地 log 檔案的寫入、輪轉、清理
"""

import os
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional
import threading


class LogStorage:
    """本地 Log 檔案管理器"""
    
    def __init__(self, storage_dir: str = "./logs", retention_days: int = 7):
        """
        初始化 Log 儲存管理器
        
        Args:
            storage_dir: log 儲存目錄
            retention_days: 本地保留天數
        """
        self.storage_dir = Path(storage_dir)
        self.retention_days = retention_days
        self.lock = threading.Lock()
        
        # 確保目錄存在
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        # 設定 logger
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Log storage initialized at {self.storage_dir}")
    
    def write_log(self, timestamp: str, source_ip: str, message: str):
        """
        寫入 log 到檔案
        
        Args:
            timestamp: 時間戳
            source_ip: 來源 IP
            message: log 訊息
        """
        # 產生檔案名稱: {source_ip}_{YYYY-MM-DD}.log
        today = datetime.now().strftime('%Y-%m-%d')
        filename = f"{source_ip.replace('.', '_')}_{today}.log"
        filepath = self.storage_dir / filename
        
        # 格式化 log 行
        log_line = f"[{timestamp}] {message}\n"
        
        # 寫入檔案 (使用 lock 確保執行緒安全)
        with self.lock:
            try:
                with open(filepath, 'a', encoding='utf-8') as f:
                    f.write(log_line)
                self.logger.debug(f"Written log to {filename}")
            except Exception as e:
                self.logger.error(f"Failed to write log to {filename}: {e}")
    
    def get_log_files(self, exclude_today: bool = False) -> List[Path]:
        """
        取得所有 log 檔案
        
        Args:
            exclude_today: 是否排除今日的檔案
            
        Returns:
            log 檔案路徑列表
        """
        log_files = []
        today = datetime.now().strftime('%Y-%m-%d')
        
        for file in self.storage_dir.glob("*.log"):
            if exclude_today and today in file.name:
                continue
            log_files.append(file)
        
        return sorted(log_files)
    
    def cleanup_old_logs(self) -> int:
        """
        清理過期的 log 檔案
        
        Returns:
            刪除的檔案數量
        """
        cutoff_date = datetime.now() - timedelta(days=self.retention_days)
        deleted_count = 0
        
        self.logger.info(f"Cleaning up logs older than {cutoff_date.strftime('%Y-%m-%d')}")
        
        for file in self.storage_dir.glob("*.log"):
            try:
                # 從檔名解析日期
                # 格式: {ip}_{YYYY-MM-DD}.log
                parts = file.stem.split('_')
                if len(parts) >= 5:  # IP有4段 + 日期
                    date_str = f"{parts[-3]}-{parts[-2]}-{parts[-1]}"
                    file_date = datetime.strptime(date_str, '%Y-%m-%d')
                    
                    if file_date < cutoff_date:
                        file.unlink()
                        deleted_count += 1
                        self.logger.info(f"Deleted old log file: {file.name}")
                        
            except Exception as e:
                self.logger.warning(f"Could not parse or delete {file.name}: {e}")
        
        self.logger.info(f"Cleanup completed. Deleted {deleted_count} files")
        return deleted_count
    
    def get_file_info(self, filepath: Path) -> dict:
        """
        取得檔案資訊
        
        Args:
            filepath: 檔案路徑
            
        Returns:
            檔案資訊字典
        """
        try:
            stat = filepath.stat()
            return {
                'name': filepath.name,
                'path': str(filepath),
                'size': stat.st_size,
                'size_mb': round(stat.st_size / (1024 * 1024), 2),
                'modified': datetime.fromtimestamp(stat.st_mtime),
                'modified_str': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S')
            }
        except Exception as e:
            self.logger.error(f"Failed to get file info for {filepath}: {e}")
            return {}
    
    def get_storage_stats(self) -> dict:
        """
        取得儲存統計資訊
        
        Returns:
            統計資訊字典
        """
        log_files = self.get_log_files()
        total_size = sum(f.stat().st_size for f in log_files)
        
        return {
            'total_files': len(log_files),
            'total_size_mb': round(total_size / (1024 * 1024), 2),
            'storage_dir': str(self.storage_dir),
            'retention_days': self.retention_days
        }


if __name__ == "__main__":
    # 測試程式
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    storage = LogStorage(storage_dir="./test_logs")
    
    # 寫入測試 log
    print("Writing test logs...")
    storage.write_log("2025-10-23 10:00:00", "192.168.1.1", "Test message 1")
    storage.write_log("2025-10-23 10:00:01", "192.168.1.1", "Test message 2")
    storage.write_log("2025-10-23 10:00:02", "192.168.1.2", "Test message 3")
    
    # 列出檔案
    print("\nLog files:")
    for file in storage.get_log_files():
        info = storage.get_file_info(file)
        print(f"  {info['name']} - {info['size_mb']} MB - {info['modified_str']}")
    
    # 統計資訊
    print("\nStorage stats:")
    stats = storage.get_storage_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")
