"""
NAS 上傳模組
使用 SMB 協議上傳 log 檔案到 NAS
"""

import os
import logging
from pathlib import Path
from typing import List, Optional
from smb.SMBConnection import SMBConnection
from smb.base import SharedFile
import tempfile


class NASUploader:
    """NAS SMB 上傳器"""
    
    def __init__(
        self,
        nas_ip: str,
        username: str,
        password: str,
        share_name: str,
        remote_dir: str = "switch_logs",
        timeout: int = 30
    ):
        """
        初始化 NAS 上傳器
        
        Args:
            nas_ip: NAS IP 位址
            username: 登入帳號
            password: 登入密碼
            share_name: 共享資料夾名稱
            remote_dir: NAS 上的目標子目錄
            timeout: 連線逾時 (秒)
        """
        self.nas_ip = nas_ip
        self.username = username
        self.password = password
        self.share_name = share_name
        self.remote_dir = remote_dir
        self.timeout = timeout
        
        self.conn: Optional[SMBConnection] = None
        self.logger = logging.getLogger(__name__)
    
    def connect(self) -> bool:
        """
        連接到 NAS
        
        Returns:
            是否連接成功
        """
        try:
            self.logger.info(f"Connecting to NAS at {self.nas_ip}...")
            
            # 建立 SMB 連線
            # client_machine_name 可以是任意名稱
            # server_name 通常與 IP 相同或使用 NetBIOS 名稱
            self.conn = SMBConnection(
                self.username,
                self.password,
                "log_server",  # client machine name
                self.nas_ip,   # server name
                use_ntlm_v2=True
            )
            
            # 連接到 NAS
            connected = self.conn.connect(self.nas_ip, 139, timeout=self.timeout)
            
            if connected:
                self.logger.info("Successfully connected to NAS")
                
                # 確保遠端目錄存在
                self._ensure_remote_dir()
                return True
            else:
                self.logger.error("Failed to connect to NAS")
                return False
                
        except Exception as e:
            self.logger.error(f"Error connecting to NAS: {e}")
            return False
    
    def disconnect(self):
        """中斷與 NAS 的連線"""
        if self.conn:
            try:
                self.conn.close()
                self.logger.info("Disconnected from NAS")
            except Exception as e:
                self.logger.warning(f"Error disconnecting from NAS: {e}")
            finally:
                self.conn = None
    
    def _ensure_remote_dir(self):
        """確保遠端目錄存在"""
        if not self.conn:
            return
        
        try:
            # 嘗試列出目錄內容
            self.conn.listPath(self.share_name, f"/{self.remote_dir}/")
            self.logger.debug(f"Remote directory exists: {self.remote_dir}")
        except Exception:
            # 目錄不存在，嘗試建立
            try:
                self.conn.createDirectory(self.share_name, f"/{self.remote_dir}")
                self.logger.info(f"Created remote directory: {self.remote_dir}")
            except Exception as e:
                self.logger.warning(f"Could not create remote directory: {e}")
    
    def upload_file(self, local_path: Path, remote_filename: Optional[str] = None) -> bool:
        """
        上傳單一檔案到 NAS
        
        Args:
            local_path: 本地檔案路徑
            remote_filename: 遠端檔案名稱 (預設使用本地檔名)
            
        Returns:
            是否上傳成功
        """
        if not self.conn:
            self.logger.error("Not connected to NAS")
            return False
        
        if not local_path.exists():
            self.logger.error(f"Local file does not exist: {local_path}")
            return False
        
        # 使用本地檔名或指定的遠端檔名
        remote_filename = remote_filename or local_path.name
        remote_path = f"/{self.remote_dir}/{remote_filename}"
        
        try:
            self.logger.info(f"Uploading {local_path.name} to NAS...")
            
            # 開啟本地檔案並上傳
            with open(local_path, 'rb') as local_file:
                file_size = local_path.stat().st_size
                self.conn.storeFile(
                    self.share_name,
                    remote_path,
                    local_file,
                    timeout=self.timeout
                )
            
            self.logger.info(f"Successfully uploaded {local_path.name} ({file_size} bytes)")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to upload {local_path.name}: {e}")
            return False
    
    def upload_files(self, local_paths: List[Path]) -> dict:
        """
        批次上傳多個檔案
        
        Args:
            local_paths: 本地檔案路徑列表
            
        Returns:
            上傳結果統計 {success: [...], failed: [...]}
        """
        results = {
            'success': [],
            'failed': []
        }
        
        for local_path in local_paths:
            if self.upload_file(local_path):
                results['success'].append(str(local_path))
            else:
                results['failed'].append(str(local_path))
        
        self.logger.info(
            f"Upload completed: {len(results['success'])} succeeded, "
            f"{len(results['failed'])} failed"
        )
        
        return results
    
    def list_remote_files(self, pattern: str = "*.log") -> List[str]:
        """
        列出 NAS 上的檔案
        
        Args:
            pattern: 檔案名稱模式
            
        Returns:
            檔案名稱列表
        """
        if not self.conn:
            self.logger.error("Not connected to NAS")
            return []
        
        try:
            files = self.conn.listPath(self.share_name, f"/{self.remote_dir}/")
            
            # 過濾檔案 (排除 . 和 ..)
            file_names = [
                f.filename for f in files 
                if not f.isDirectory and f.filename not in ['.', '..']
            ]
            
            return file_names
            
        except Exception as e:
            self.logger.error(f"Failed to list remote files: {e}")
            return []
    
    def __enter__(self):
        """Context manager 進入"""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager 退出"""
        self.disconnect()


if __name__ == "__main__":
    # 測試程式
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # 測試設定 (請修改為實際的 NAS 資訊)
    uploader = NASUploader(
        nas_ip="10.250.0.1",
        username="mdt",
        password="p@ssw0rd",
        share_name="mdt",
        remote_dir="switch_logs"
    )
    
    # 使用 context manager
    with uploader:
        # 列出遠端檔案
        print("\nRemote files:")
        remote_files = uploader.list_remote_files()
        for f in remote_files:
            print(f"  {f}")
        
        # 測試上傳 (需要有測試檔案)
        # test_file = Path("test.log")
        # if test_file.exists():
        #     uploader.upload_file(test_file)
