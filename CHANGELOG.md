# Changelog

All notable changes to this project will be documented in this file.

## [1.0.0] - 2025-10-23

### Added
- Syslog UDP 514 接收功能
- 本地 log 儲存管理 (按日期和來源 IP 分類)
- NAS SMB 自動上傳功能 (\\10.250.0.1\mdt\Script\chunwei_tset\switch_log\switch_log)
- 排程任務管理 (每日自動上傳和清理)
- 自動清理過期檔案
- 完整的設定檔系統 (YAML + .env)

### Features
- 支援標準 Syslog 格式
- 多執行緒接收和處理
- 檔案執行緒安全寫入
- NAS 連線自動重試
- 完整的日誌記錄系統
