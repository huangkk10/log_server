# Log Server 打包說明

## ✅ 打包成功！

### 📦 打包結果

**本地檔案:**
- `log_server_v1.0.0_20251023.zip` (約 5 MB)

**包含內容:**
- `log_server.exe` - 主執行檔
- `config/` - 設定檔目錄
- `.env.example` - 環境變數範本
- `logs/` - 日誌目錄
- `README.md`, `QUICKSTART.md`, `CHANGELOG.md` - 說明文件

---

## 🚀 使用方式

### 1. 解壓縮
將 `log_server_v1.0.0_20251023.zip` 解壓縮到目標位置

### 2. 設定
1. 編輯 `config/config.yaml` 設定檔
2. 複製 `.env.example` 為 `.env` 並填入 NAS 密碼:
   ```
   NAS_USERNAME=mdt
   NAS_PASSWORD=p@ssw0rd
   ```

### 3. 執行
直接雙擊 `log_server.exe` 或在命令列執行:
```cmd
log_server.exe
```

### 4. 停止
按 `Ctrl+C` 停止

---

## 📁 手動上傳到 NAS

由於權限問題，請手動上傳到 NAS:

**目標位置:**
```
\\10.250.0.1\mdt\Script\chunwei_tset\tools\log_server\
```

**步驟:**
1. 在 Windows 檔案總管開啟: `\\10.250.0.1\mdt`
2. 導航到 `Script\chunwei_tset\tools\`
3. 建立 `log_server` 資料夾(如不存在)
4. 將 `log_server_v1.0.0_20251023.zip` 複製到該資料夾

---

## 🔄 重新打包

### 更新版本號
編輯 `src/__version__.py`:
```python
__version__ = "1.0.1"  # 修改版本號
```

### 執行打包
```powershell
.\build.ps1
```

### 只打包不上傳
```powershell
.\build.ps1 -SkipUpload
```

### 只清理建置檔案
```powershell
.\build.ps1 -CleanOnly
```

---

## 📊 打包檔案大小

- **壓縮前:** 約 15-20 MB
- **壓縮後:** 約 5 MB
- **執行檔:** 約 1.2 MB
- **依賴檔案:** 約 18 MB (_internal 目錄)

---

## ⚙️ 進階使用

### 設定為 Windows 服務

1. 下載 NSSM: https://nssm.cc/download
2. 以管理員身份執行命令列:
   ```cmd
   nssm install LogServer "C:\path\to\log_server.exe"
   nssm set LogServer AppDirectory "C:\path\to\log_server\"
   nssm start LogServer
   ```

### 查看日誌
- 系統日誌: `log_server.log`
- Switch logs: `logs\` 目錄

---

## ✨ 功能測試

測試執行檔是否正常:
```powershell
# 進入發佈目錄
cd dist\log_server_release

# 執行
.\log_server.exe

# 發送測試訊息 (另開視窗)
..\..\venv\Scripts\python.exe ..\..\tests\test_send_syslog.py
```

---

建置日期: 2025-10-23
版本: 1.0.0
