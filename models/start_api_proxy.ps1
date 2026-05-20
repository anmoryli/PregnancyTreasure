# Phi-3 OBGYN vLLM API 代理启动脚本
# 确保先启动 vLLM 后端服务 (start_vllm_server.bat)

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Phi-3 OBGYN API 代理服务" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

$proxyUrl = "http://localhost:8001"
$vllmUrl = "http://localhost:8000"

Write-Host "检查 vLLM 后端服务状态..." -ForegroundColor Yellow
try {
    $response = Invoke-WebRequest -Uri "$vllmUrl/v1/models" -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop
    if ($response.StatusCode -eq 200) {
        Write-Host "  [OK] vLLM 后端服务已就绪 ($vllmUrl)" -ForegroundColor Green
    }
} catch {
    Write-Host "  [警告] vLLM 后端服务未启动!" -ForegroundColor Red
    Write-Host "  请先运行: start_vllm_server.bat" -ForegroundColor Yellow
    Write-Host ""
    Read-Host "按回车键退出"
    exit 1
}

Write-Host ""
Write-Host "正在启动 API 代理服务 (端口 8001)..." -ForegroundColor Yellow
Write-Host "访问地址: $proxyUrl/docs" -ForegroundColor Cyan
Write-Host ""
Write-Host "按 Ctrl+C 停止服务" -ForegroundColor Gray
Write-Host ""

# 激活虚拟环境并启动
& ".venv\Scripts\Activate.ps1"
python vllm_api_proxy.py

Read-Host "按回车键退出"
