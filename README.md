# Log Server

一個專門接收 Switch Syslog 訊息並自動上傳到 NAS 的日誌伺服器。

## 🌟 功能特色

- ✅ **接收 Syslog**: 監聽 UDP Port 514，接收來自網路設備的 syslog 訊息
- 📁 **本地儲存**: 自動按日期和來源 IP 分類儲存 log 檔案
- ☁️ **NAS 同步**: 定期將 log 檔案上傳到 NAS (SMB/CIFS)
- 🗑️ **自動清理**: 上傳成功後自動刪除本地檔案，節省空間
- ⏰ **排程管理**: 可設定每日、每小時或自訂間隔上傳
- 📊 **日誌記錄**: 完整的運作日誌，方便監控和除錯

## 📋 系統需求

- Python 3.7+
- Windows / Linux / macOS
- 網路連線到 NAS

## 🚀 快速開始

### 1. 安裝相依套件

```powershell
pip install -r requirements.txt
```

### 2. 設定環境變數

編輯 `.env` 檔案，設定 NAS 密碼:

```env
NAS_USERNAME=mdt
NAS_PASSWORD=p@ssw0rd
```

### 3. 修改設定檔

編輯 `config/config.yaml`，調整設定:

```yaml
# NAS 設定
nas:
  ip: "10.250.0.1"
  share_name: "mdt"
  remote_dir: "switch_logs"
  username: "mdt"

# 排程設定
scheduler:
  upload_interval: "daily"  # daily, hourly, every_6_hours
  upload_time: "02:00"      # 每日上傳時間
  cleanup_after_upload: true
```

### 4. 啟動伺服器

```powershell
python main.py
```

## 📂 專案結構

```
log_server_new/
├── config/
│   └── config.yaml          # 主設定檔
├── logs/                    # 本地 log 暫存目錄
├── src/
│   ├── syslog_receiver.py   # Syslog 接收器
│   ├── log_storage.py       # Log 儲存管理
│   ├── nas_uploader.py      # NAS 上傳模組
│   └── scheduler.py         # 排程管理
├── main.py                  # 主程式
├── requirements.txt         # Python 套件相依
├── .env                     # 環境變數 (敏感資訊)
└── README.md
```

## 🔧 設定說明

### Syslog 設定

```yaml
syslog:
  port: 514                # 監聽 port
  bind_address: "0.0.0.0"  # 綁定的 IP (0.0.0.0 表示所有介面)
  buffer_size: 65535       # UDP 緩衝區大小
```

### 儲存設定

```yaml
storage:
  local_dir: "./logs"      # 本地儲存目錄
  retention_days: 7        # 本地保留天數 (備援)
  max_file_size_mb: 100    # 單一檔案大小上限
```

### NAS 設定

```yaml
nas:
  ip: "10.250.0.1"         # NAS IP
  share_name: "mdt"        # 共享資料夾名稱
  remote_dir: "switch_logs"  # NAS 上的子目錄
  username: "mdt"          # 登入帳號
  password: ""             # 從 .env 讀取
  timeout: 30              # 連線逾時 (秒)
```

### 排程設定

```yaml
scheduler:
  upload_interval: "daily"     # 上傳頻率
  upload_time: "02:00"         # 每日上傳時間
  cleanup_after_upload: true   # 上傳後刪除
  retry_failed: true           # 重試失敗的上傳
  max_retries: 3               # 最大重試次數
```

**上傳頻率選項**:
- `daily`: 每日定時上傳
- `hourly`: 每小時上傳
- `every_6_hours`: 每 6 小時上傳

## 📝 Log 檔案命名規則

本地儲存的 log 檔案命名格式:
```
{source_ip}_{YYYY-MM-DD}.log

範例:
192_168_1_1_2025-10-23.log
10_250_0_100_2025-10-23.log
```

## 🖥️ 部署為 Windows 服務

### 使用 NSSM (推薦)

1. 下載 NSSM: https://nssm.cc/download
2. 安裝服務:

```powershell
nssm install LogServer "C:\Python39\python.exe" "C:\path\to\log_server_new\main.py"
nssm set LogServer AppDirectory "C:\path\to\log_server_new"
nssm start LogServer
```

3. 管理服務:

```powershell
nssm start LogServer
nssm stop LogServer
nssm restart LogServer
nssm remove LogServer
```

## 🔍 監控與維護

### 查看運作日誌

```powershell
# 即時查看日誌
Get-Content log_server.log -Wait -Tail 50
```

### 手動測試 NAS 連線

```powershell
python -c "from src.nas_uploader import NASUploader; from dotenv import load_dotenv; import os; load_dotenv(); u = NASUploader('10.250.0.1', 'mdt', os.getenv('NAS_PASSWORD'), 'mdt'); print('Connected!' if u.connect() else 'Failed'); u.disconnect()"
```

### 手動觸發上傳

修改 `main.py` 或使用 Python 互動模式:

```python
from main import LogServer
server = LogServer()
server._upload_logs_to_nas()
```

## ⚠️ 注意事項

### Port 514 權限

- **Windows**: 一般使用者即可綁定 port 514
- **Linux**: 需要 root 權限或使用 `setcap`:
  ```bash
  sudo setcap 'cap_net_bind_service=+ep' /usr/bin/python3.9
  ```

### 防火牆設定

確保防火牆允許 UDP 514 port:

```powershell
# Windows Firewall
New-NetFirewallRule -DisplayName "Syslog UDP 514" -Direction Inbound -Protocol UDP -LocalPort 514 -Action Allow
```

### Switch Syslog 設定

在您的 switch 上設定 syslog server:
```
logging host <log_server_ip>
logging trap informational
```

## 🐛 故障排除

### 無法綁定 port 514

**錯誤**: `Permission denied to bind port 514`

**解決方案**:
- Windows: 以系統管理員身份執行
- Linux: 使用 `sudo` 或修改 port 為 5140

### 無法連線到 NAS

**檢查事項**:
1. 確認 NAS IP 可以 ping 通
2. 確認帳號密碼正確
3. 確認共享資料夾名稱正確
4. 檢查 `.env` 檔案中的密碼設定

### Log 未寫入

**檢查事項**:
1. 確認 `logs/` 目錄存在且可寫入
2. 檢查 `log_server.log` 中的錯誤訊息
3. 確認 switch 有正確發送 syslog

## 📊 效能建議

- 每日 log 量 < 1GB: 使用預設設定
- 每日 log 量 1-10GB: 調整 `upload_interval` 為 `every_6_hours`
- 每日 log 量 > 10GB: 調整為 `hourly` 並增加 `retention_days`

## 📄 授權

本專案僅供內部使用。

## 🤝 支援

如有問題請聯繫系統管理員。

---

**版本**: 1.0.0  
**最後更新**: 2025-10-23
