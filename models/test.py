import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

print(f"✅ PyTorch 版本：{torch.__version__}")
print(f"✅ CUDA 可用：{torch.cuda.is_available()}")
if torch.cuda.is_available():
    print(f"✅ GPU 设备：{torch.cuda.get_device_name(0)}")
    print(f"✅ PyTorch 内部 CUDA 版本：{torch.version.cuda}")

    # 快速测试 Phi-3 加载 (只加载，不生成，节省时间)
    print("🚀 正在测试 Phi-3 模型加载...")
    try:
        # 替换为你本地 Phi-3 的路径或模型名
        model_id = "microsoft/Phi-3-mini-4k-instruct" 
        tokenizer = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)
        model = AutoModelForCausalLM.from_pretrained(
            model_id, 
            device_map="auto", 
            trust_remote_code=True,
            torch_dtype=torch.float16 # 测试半精度
        )
        print("🎉 成功！Phi-3 在新版 PyTorch 下完美运行！")
        del model # 释放显存
    except Exception as e:
        print(f"❌ 加载 Phi-3 出错：{e}")
else:
    print("⚠️ 未检测到 GPU，请检查驱动。")