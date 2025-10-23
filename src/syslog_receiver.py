"""
Syslog 接收模組
監聽 UDP 514 port，接收來自 switch 的 syslog 訊息
"""

import socket
import logging
import threading
from datetime import datetime
from typing import Callable, Optional


class SyslogReceiver:
    """Syslog UDP 接收器"""
    
    def __init__(self, host: str = '0.0.0.0', port: int = 514, buffer_size: int = 65535):
        """
        初始化 Syslog 接收器
        
        Args:
            host: 綁定的 IP 位址
            port: 監聽的 port (預設 514)
            buffer_size: UDP 緩衝區大小
        """
        self.host = host
        self.port = port
        self.buffer_size = buffer_size
        self.socket: Optional[socket.socket] = None
        self.running = False
        self.thread: Optional[threading.Thread] = None
        self.callback: Optional[Callable] = None
        
        # 設定 logger
        self.logger = logging.getLogger(__name__)
    
    def set_callback(self, callback: Callable[[str, str, str], None]):
        """
        設定接收到訊息時的回調函數
        
        Args:
            callback: 回調函數，接收 (timestamp, source_ip, message) 參數
        """
        self.callback = callback
    
    def start(self):
        """啟動 Syslog 接收器"""
        if self.running:
            self.logger.warning("Syslog receiver is already running")
            return
        
        try:
            # 建立 UDP socket
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.socket.bind((self.host, self.port))
            self.running = True
            
            self.logger.info(f"Syslog receiver started on {self.host}:{self.port}")
            
            # 在新執行緒中執行接收
            self.thread = threading.Thread(target=self._receive_loop, daemon=True)
            self.thread.start()
            
        except PermissionError:
            self.logger.error(f"Permission denied to bind port {self.port}. Try running as administrator or use a port > 1024")
            raise
        except Exception as e:
            self.logger.error(f"Failed to start syslog receiver: {e}")
            raise
    
    def stop(self):
        """停止 Syslog 接收器"""
        self.logger.info("Stopping syslog receiver...")
        self.running = False
        
        if self.socket:
            self.socket.close()
            self.socket = None
        
        if self.thread:
            self.thread.join(timeout=5)
            self.thread = None
        
        self.logger.info("Syslog receiver stopped")
    
    def _receive_loop(self):
        """接收訊息的主迴圈"""
        while self.running:
            try:
                # 接收 UDP 封包
                data, addr = self.socket.recvfrom(self.buffer_size)
                
                # 解碼訊息
                message = data.decode('utf-8', errors='ignore').strip()
                source_ip = addr[0]
                timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                
                self.logger.debug(f"Received from {source_ip}: {message[:100]}...")
                
                # 呼叫回調函數
                if self.callback:
                    try:
                        self.callback(timestamp, source_ip, message)
                    except Exception as e:
                        self.logger.error(f"Error in callback function: {e}")
                
            except Exception as e:
                if self.running:
                    self.logger.error(f"Error receiving syslog message: {e}")
    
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
    
    def test_callback(timestamp, source_ip, message):
        print(f"[{timestamp}] From {source_ip}: {message}")
    
    receiver = SyslogReceiver(port=514)
    receiver.set_callback(test_callback)
    
    try:
        receiver.start()
        print("Syslog receiver is running. Press Ctrl+C to stop...")
        
        # 保持執行
        import time
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        receiver.stop()
