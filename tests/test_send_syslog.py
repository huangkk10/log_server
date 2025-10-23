"""
測試用 Syslog 發送器
發送測試訊息到 UDP 514
"""

import socket
import time

def send_test_syslog(host='127.0.0.1', port=514):
    """發送測試 syslog 訊息"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    # 模擬 Switch 的 syslog 訊息
    messages = [
        "<134>Oct 23 12:00:01 192.168.1.1 %SYS-5-CONFIG_I: Configured from console by admin",
        "<134>Oct 23 12:00:02 192.168.1.1 %LINK-3-UPDOWN: Interface GigabitEthernet0/1, changed state to up",
        "<134>Oct 23 12:00:03 192.168.1.2 %LINEPROTO-5-UPDOWN: Line protocol on Interface GigabitEthernet0/1, changed state to up",
        "<134>Oct 23 12:00:04 10.250.0.100 %SYS-6-LOGGINGHOST_STARTSTOP: Logging to host started - CLI initiated",
        "<134>Oct 23 12:00:05 10.250.0.101 %SEC_LOGIN-5-LOGIN_SUCCESS: Login Success [user: admin]",
    ]
    
    print(f"發送測試訊息到 {host}:{port}")
    print("=" * 60)
    
    for i, msg in enumerate(messages, 1):
        try:
            sock.sendto(msg.encode('utf-8'), (host, port))
            print(f"[{i}/{len(messages)}] ✓ 已發送: {msg[:60]}...")
            time.sleep(0.5)  # 每條訊息間隔 0.5 秒
        except Exception as e:
            print(f"[{i}/{len(messages)}] ✗ 發送失敗: {e}")
    
    sock.close()
    print("=" * 60)
    print(f"✓ 完成！共發送 {len(messages)} 條測試訊息")

if __name__ == "__main__":
    print("\n🔵 Syslog 測試發送器")
    print("=" * 60)
    send_test_syslog()
    print("\n請檢查 Log Server 是否收到訊息")
    print("查看 ./logs/ 目錄中的 log 檔案\n")
