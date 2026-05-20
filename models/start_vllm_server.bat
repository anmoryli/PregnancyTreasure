@echo off
chcp 65001 >nul
echo ========================================
echo   Phi-3 OBGYN vLLM 服务启动脚本
echo ========================================
echo.

set MODEL_PATH=F:\Phi3\phi3_model
set LORA_PATH=F:\Phi3\saves\Phi-3-4B-4k-Instruct\lora\train_2026-04-11-19-57-36
set PORT=8000
set MODEL_NAME=phi3-obgyn

echo 模型路径: %MODEL_PATH%
echo LoRA 路径: %LORA_PATH%
echo 服务端口: %PORT%
echo.

echo 正在启动 vLLM 服务...
echo 此过程需要加载模型，请耐心等待...
echo.

vllm serve %MODEL_PATH% ^
    --served-model-name %MODEL_NAME% ^
    --lora-modules obgyn=%LORA_PATH% ^
    --trust-remote-code ^
    --dtype float16 ^
    --gpu-memory-utilization 0.85 ^
    --max-model-len 4096 ^
    --port %PORT% ^
    --host 0.0.0.0

pause
