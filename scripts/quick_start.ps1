# ===========================================
# MemorySync - Windows快速启动脚本
# ===========================================

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "  MemorySync - Windows快速启动向导" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# 检查Python
Write-Host "🔍 检查Python安装..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ $pythonVersion 已安装" -ForegroundColor Green
    } else {
        Write-Host "❌ Python未安装，请先安装Python 3.10+" -ForegroundColor Red
        exit 1
    }
} catch {
    Write-Host "❌ Python未安装，请先安装Python 3.10+" -ForegroundColor Red
    exit 1
}

# 安装依赖
Write-Host ""
Write-Host "📦 正在安装依赖..." -ForegroundColor Yellow
pip install -e . 2>&1 | Out-Null
pip install fastapi uvicorn 2>&1 | Out-Null
Write-Host "✅ 依赖安装完成" -ForegroundColor Green

# 初始化系统
Write-Host ""
Write-Host "🚀 正在初始化系统..." -ForegroundColor Yellow
python -m memory_sync.cli init 2>&1 | Out-Null
Write-Host "✅ 系统初始化完成" -ForegroundColor Green

# 检查配置文件
Write-Host ""
Write-Host "📝 检查配置文件..." -ForegroundColor Yellow
if (Test-Path "config.yaml") {
    Write-Host "✅ 配置文件存在" -ForegroundColor Green
} else {
    Write-Host "⚠️ 未找到config.yaml，使用默认配置" -ForegroundColor Yellow
}

# 询问是否启动WebUI
Write-Host ""
$startWebUI = Read-Host "是否启动WebUI？(Y/n)"
if ($startWebUI -ne "n" -and $startWebUI -ne "N") {
    Write-Host ""
    Write-Host "🌐 启动WebUI..." -ForegroundColor Cyan
    Write-Host "请在浏览器中打开: http://127.0.0.1:8080" -ForegroundColor Green
    Write-Host "按Ctrl+C停止服务器" -ForegroundColor Yellow
    Write-Host ""

    python -m memory_sync.cli web --host 127.0.0.1 --port 8080
} else {
    Write-Host ""
    Write-Host "📖 快速命令参考:" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "  初始化系统:" -ForegroundColor White
    Write-Host "    python -m memory_sync.cli init" -ForegroundColor Gray
    Write-Host ""
    Write-Host "  启动WebUI:" -ForegroundColor White
    Write-Host "    python -m memory_sync.cli web" -ForegroundColor Gray
    Write-Host ""
    Write-Host "  查看帮助:" -ForegroundColor White
    Write-Host "    python -m memory_sync.cli --help" -ForegroundColor Gray
    Write-Host ""
    Write-Host "  系统诊断:" -ForegroundColor White
    Write-Host "    python -m memory_sync.cli doctor" -ForegroundColor Gray
    Write-Host ""
    Write-Host "✅ 配置完成！" -ForegroundColor Green
}
