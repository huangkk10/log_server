# 快速啟動指南

## 步驟 1: 安裝相依套件

```powershell
pip install -r requirements.txt
```

## 步驟 2: 確認設定

1. 檢查 `.env` 檔案中的 NAS 密碼是否正確
2. 檢查 `config/config.yaml` 中的設定

## 步驟 3: 啟動伺服器

```powershell
python main.py
```

## 測試 Switch 連線

在 switch 上設定 syslog:
```
logging host <此伺服器的IP>
logging trap informational
```

## 常用命令

### 查看即時日誌
```powershell
Get-Content log_server.log -Wait -Tail 50
```

### 停止伺服器
按 `Ctrl+C`

### 測試 NAS 連線
```powershell
python src/nas_uploader.py
```

## 排程說明

- **每日上傳**: 凌晨 2:00 自動上傳前一天的 log 到 NAS
- **每日清理**: 凌晨 3:00 自動刪除超過 7 天的本地 log
- **上傳後刪除**: 上傳成功後自動刪除本地檔案 (節省空間)

## 檔案位置

- 本地 log: `./logs/`
- NAS 位置: `\\10.250.0.1\mdt\switch_logs\`
- 系統日誌: `./log_server.log`
