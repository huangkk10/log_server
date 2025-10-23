# PowerShell 測試腳本 - 發送 UDP syslog 訊息

Write-Host "`n🔵 Syslog 測試發送器" -ForegroundColor Cyan
Write-Host "=" * 60

$udpClient = New-Object System.Net.Sockets.UdpClient

$messages = @(
    "<134>Oct 23 13:00:01 192.168.1.1 %SYS-5-CONFIG_I: Configured from console by admin",
    "<134>Oct 23 13:00:02 192.168.1.1 %LINK-3-UPDOWN: Interface GigabitEthernet0/1, changed state to up",
    "<134>Oct 23 13:00:03 192.168.1.2 %LINEPROTO-5-UPDOWN: Line protocol on Interface GigabitEthernet0/1, changed state to up",
    "<134>Oct 23 13:00:04 10.250.0.100 %SYS-6-LOGGINGHOST_STARTSTOP: Logging to host started",
    "<134>Oct 23 13:00:05 10.250.0.101 %SEC_LOGIN-5-LOGIN_SUCCESS: Login Success [user: admin]"
)

$host_ip = "127.0.0.1"
$port = 514

Write-Host "發送測試訊息到 ${host_ip}:${port}" -ForegroundColor Yellow
Write-Host "=" * 60

$count = 0
foreach ($msg in $messages) {
    $count++
    try {
        $bytes = [System.Text.Encoding]::UTF8.GetBytes($msg)
        [void]$udpClient.Send($bytes, $bytes.Length, $host_ip, $port)
        Write-Host "[${count}/$($messages.Count)] ✓ 已發送: $($msg.Substring(0, [Math]::Min(60, $msg.Length)))..." -ForegroundColor Green
        Start-Sleep -Milliseconds 500
    }
    catch {
        Write-Host "[${count}/$($messages.Count)] ✗ 發送失敗: $_" -ForegroundColor Red
    }
}

$udpClient.Close()

Write-Host "=" * 60
Write-Host "✓ 完成！共發送 $($messages.Count) 條測試訊息" -ForegroundColor Green
Write-Host "`n請檢查 Log Server 是否收到訊息"
Write-Host "查看 ./logs/ 目錄中的 log 檔案`n"
