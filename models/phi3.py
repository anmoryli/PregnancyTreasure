from huggingface_hub import snapshot_download

# 指定模型 ID
model_id = "microsoft/Phi-3-mini-4k-instruct"

# 下载到当前目录下的 'phi3_model' 文件夹
snapshot_download(
    repo_id=model_id,
    local_dir="./phi3_model",
    local_dir_use_symlinks=False,
    revision="main"
)