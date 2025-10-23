"""
Log Server 主程式
整合 Syslog 接收、本地儲存、NAS 上傳、排程管理等功能
"""

import os
import sys
import logging
import signal
import time
import yaml
from pathlib import Path
from dotenv import load_dotenv

# 將 src 目錄加入 Python 路徑
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from syslog_receiver import SyslogReceiver
from log_storage import LogStorage
from nas_uploader import NASUploader
from scheduler import TaskScheduler
from __version__ import __version__


class LogServer:
    """Log Server 主類別"""
    
    def __init__(self, config_file: str = "config/config.yaml"):
        """
        初始化 Log Server
        
        Args:
            config_file: 設定檔路徑
        """
        # 載入環境變數
        load_dotenv()
        
        # 載入設定檔
        self.config = self._load_config(config_file)
        
        # 設定日誌
        self._setup_logging()
        
        self.logger = logging.getLogger(__name__)
        self.logger.info("=" * 60)
        self.logger.info(f"Log Server v{__version__} Starting...")
        self.logger.info("=" * 60)
        
        # 初始化各模組
        self.storage = LogStorage(
            storage_dir=self.config['storage']['local_dir'],
            retention_days=self.config['storage']['retention_days']
        )
        
        self.receiver = SyslogReceiver(
            host=self.config['syslog']['bind_address'],
            port=self.config['syslog']['port'],
            buffer_size=self.config['syslog']['buffer_size']
        )
        
        # 設定接收到訊息的回調
        self.receiver.set_callback(self._on_log_received)
        
        self.scheduler = TaskScheduler()
        
        # NAS 設定 (從環境變數讀取密碼)
        self.nas_config = {
            'nas_ip': self.config['nas']['ip'],
            'username': self.config['nas']['username'],
            'password': os.getenv('NAS_PASSWORD', self.config['nas']['password']),
            'share_name': self.config['nas']['share_name'],
            'remote_dir': self.config['nas']['remote_dir'],
            'timeout': self.config['nas']['timeout']
        }
        
        self.running = False
    
    def _load_config(self, config_file: str) -> dict:
        """載入 YAML 設定檔"""
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            return config
        except Exception as e:
            print(f"Failed to load config file: {e}")
            sys.exit(1)
    
    def _setup_logging(self):
        """設定日誌系統"""
        log_level = getattr(logging, self.config['logging']['level'].upper())
        log_file = self.config['logging']['log_file']
        
        # 建立 logger
        logging.basicConfig(
            level=log_level,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file, encoding='utf-8'),
                logging.StreamHandler(sys.stdout)
            ]
        )
    
    def _on_log_received(self, timestamp: str, source_ip: str, message: str):
        """
        接收到 log 時的回調函數
        
        Args:
            timestamp: 時間戳
            source_ip: 來源 IP
            message: log 訊息
        """
        self.storage.write_log(timestamp, source_ip, message)
    
    def _upload_logs_to_nas(self):
        """上傳 log 到 NAS 的任務"""
        try:
            self.logger.info("Starting log upload task...")
            
            # 取得需要上傳的檔案 (排除今日的檔案)
            files_to_upload = self.storage.get_log_files(exclude_today=True)
            
            if not files_to_upload:
                self.logger.info("No files to upload")
                return
            
            self.logger.info(f"Found {len(files_to_upload)} files to upload")
            
            # 連接 NAS 並上傳
            uploader = NASUploader(**self.nas_config)
            
            with uploader:
                results = uploader.upload_files(files_to_upload)
                
                # 上傳成功的檔案，根據設定決定是否刪除
                if self.config['scheduler']['cleanup_after_upload']:
                    for filepath in results['success']:
                        try:
                            Path(filepath).unlink()
                            self.logger.info(f"Deleted uploaded file: {Path(filepath).name}")
                        except Exception as e:
                            self.logger.error(f"Failed to delete {filepath}: {e}")
                
                self.logger.info(
                    f"Upload task completed: {len(results['success'])} uploaded, "
                    f"{len(results['failed'])} failed"
                )
                
        except Exception as e:
            self.logger.error(f"Error in upload task: {e}")
    
    def _cleanup_old_logs(self):
        """清理過期 log 的任務"""
        try:
            self.logger.info("Starting cleanup task...")
            deleted = self.storage.cleanup_old_logs()
            self.logger.info(f"Cleanup task completed: {deleted} files deleted")
        except Exception as e:
            self.logger.error(f"Error in cleanup task: {e}")
    
    def _setup_scheduler(self):
        """設定排程任務"""
        interval = self.config['scheduler']['upload_interval']
        
        if interval == 'daily':
            # 每日定時上傳
            upload_time = self.config['scheduler']['upload_time']
            self.scheduler.add_daily_task(
                self._upload_logs_to_nas,
                upload_time,
                'upload_logs'
            )
            self.logger.info(f"Scheduled daily upload at {upload_time}")
            
        elif interval == 'hourly':
            # 每小時上傳
            self.scheduler.add_hourly_task(self._upload_logs_to_nas, 'upload_logs')
            self.logger.info("Scheduled hourly upload")
            
        elif interval == 'every_6_hours':
            # 每 6 小時上傳
            self.scheduler.add_interval_task(self._upload_logs_to_nas, 6, 'upload_logs')
            self.logger.info("Scheduled upload every 6 hours")
        
        # 每日清理過期檔案 (凌晨 3 點)
        self.scheduler.add_daily_task(self._cleanup_old_logs, "03:00", 'cleanup_logs')
    
    def start(self):
        """啟動 Log Server"""
        try:
            self.running = True
            
            # 啟動 Syslog 接收器
            self.receiver.start()
            
            # 設定並啟動排程器
            self._setup_scheduler()
            self.scheduler.start()
            
            # 顯示統計資訊
            stats = self.storage.get_storage_stats()
            self.logger.info(f"Current storage: {stats['total_files']} files, {stats['total_size_mb']} MB")
            
            self.logger.info("Log Server is running")
            self.logger.info("Press Ctrl+C to stop")
            
            # 主迴圈
            while self.running:
                time.sleep(1)
                
        except KeyboardInterrupt:
            self.logger.info("Received interrupt signal")
        except Exception as e:
            self.logger.error(f"Error in main loop: {e}")
        finally:
            self.stop()
    
    def stop(self):
        """停止 Log Server"""
        self.logger.info("Stopping Log Server...")
        self.running = False
        
        # 停止各模組
        self.receiver.stop()
        self.scheduler.stop()
        
        self.logger.info("=" * 60)
        self.logger.info("Log Server Stopped")
        self.logger.info("=" * 60)


def main():
    """主程式進入點"""
    # 建立並啟動 Log Server
    server = LogServer()
    
    # 設定信號處理 (Ctrl+C)
    def signal_handler(sig, frame):
        print("\nReceived signal, stopping...")
        server.running = False
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # 啟動伺服器
    server.start()


if __name__ == "__main__":
    main()
