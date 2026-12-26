# 在本地运行 MiniMax H3

先阅读 [MiniMax H3 模型页](https://huggingface.co/MiniMaxAI/MiniMax-H3) 与 [许可和可接受使用条款](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/LICENSE)。其中第 V.4 条涉及模型和生成结果的地域限制。使用、展示或分发前请核对适用范围。此仓库只提供部署脚本与链接。

## 四个模型文件

[Comfy-Org 权重页](https://huggingface.co/Comfy-Org/MiniMax-H3) 提供多个版本。本工作流使用下表的组合，总计约 36.44 GB。链接固定到同一个仓库快照。相对路径以 `DOVE_H3_HOME` 为起点。完整校验值在 [models.sha256](../doveart/models.sha256)。

| 文件与直接下载 | 用途 | 目录 | 约 GB |
| --- | --- | --- | ---: |
| [minimax_h3_fl2va_pruned_w6a8.safetensors](https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/7361244d1a5a44bb6d1b3e72b9b2fe3d7bba968e/diffusion_models/minimax_h3_fl2va_pruned_w6a8.safetensors) | FL2VA 主模型 | `models/diffusion_models/` | 15.98 |
| [qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors](https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/7361244d1a5a44bb6d1b3e72b9b2fe3d7bba968e/text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors) | Qwen3-VL 32B 编码器 | `models/text_encoders/` | 15.69 |
| [minimax_h3_video_vae_int8_convrot.safetensors](https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/7361244d1a5a44bb6d1b3e72b9b2fe3d7bba968e/vae/minimax_h3_video_vae_int8_convrot.safetensors) | 视频 VAE | `models/vae/` | 2.81 |
| [minimax_h3_fl2v_turbo_4step_v1.0_768p_comfyui_bf16.safetensors](https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/7361244d1a5a44bb6d1b3e72b9b2fe3d7bba968e/loras/minimax_h3_fl2v_turbo_4step_v1.0_768p_comfyui_bf16.safetensors) | 四步 Turbo LoRA | `models/loras/` | 1.96 |

本工作流只解码画面，直接保存每一张 PNG，无需音频 VAE。另见 [ComfyUI 官方 H3 教程](https://docs.comfy.org/tutorials/video/minimax/minimax-h3) 和 [MiniMax 英文提示词规范](https://github.com/MiniMax-AI/MiniMax-H3/blob/main/skills/h3-prompt-writing/references/base-en.txt)。

## 已验证的本机环境

- Arch Linux on WSL，x86-64，Python 3.12，NVIDIA RTX 4060 Laptop 8 GB，系统内存约 31 GiB，SSD。显存不足以同时常驻所有权重，服务会根据内存情况换入换出。实测可跑示例的短镜头。其他显卡、操作系统和驱动需要自行验证。
- [ComfyUI 固定版本](https://github.com/Comfy-Org/ComfyUI/tree/908b255d84823bcd8449ce149bdd1ef3706a6490)，PyTorch 2.14.1+cu130，torchvision 0.29.1+cu130。服务环境由 [版本清单](../scripts/comfy-linux-cu130.lock) 单独安装。先检查 `nvidia-smi`，确保驱动能够运行相应 CUDA 构建。
- 建议先留 60 GB 以上空闲空间。权重、服务、安装缓存和无损视频会分别占用磁盘。实际用量随镜头数量变化。分辨率、帧数和并行任务影响内存峰值。

## 部署和启动

在工作流仓库根目录操作。先准备 Bash、curl、tar、GNU coreutils、aria2c、可创建 venv 的 `python3.12`。此脚本面向上述 Linux 环境，Windows 用户在 WSL 内执行。默认位置为 `$XDG_CACHE_HOME/kingdomrushdove-art/h3`，未设置缓存目录时在用户主目录的 `.cache` 下。可指定其他绝对路径。

```bash
export DOVE_H3_HOME="$HOME/.cache/kingdomrushdove-art/h3"
bash scripts/setup.sh urls
bash scripts/setup.sh hf
bash scripts/setup.sh check
bash scripts/serve.sh
```

- `urls` 只列链接。`hf` 安装独立运行时并使用 Hugging Face 下载。网络条件需要时可改用 `bash scripts/setup.sh modelscope`，从 [ModelScope](https://www.modelscope.cn/models/Comfy-Org/MiniMax-H3) 取同名文件并核对固定哈希。二者选一个。ModelScope 的主分支可能变动。
- 手动下载时保持文件名和表中的目录，再运行安装与 `check`。中断后使用同一缓存重新运行相同命令，保留对应的 `.aria2` 文件。安装脚本检查 ComfyUI 压缩包、Python 依赖和 CUDA 可用性。`check` 复查依赖、运行时入口和四个 SHA-256。
- `serve.sh` 只监听 `127.0.0.1:8813`，关闭第三方节点、自动拉取模型和浏览器自启。等待日志中显示本机地址。用另一个终端运行 `curl --fail -s http://127.0.0.1:8813/api/system_stats` 验证。服务终端按 Ctrl+C 停止。

另一个终端也要设置相同的 `DOVE_H3_HOME` 和端口。若有本地服务占用端口，两边都设 `H3_PORT`。`H3_RESERVE` 可调整服务预留显存，默认 0.8 GB。按 [实操手册](workflow.md) 激活工具环境后提交。

## 常见问题

- **模型已存在却重新下载**　确认两个终端指向同一缓存，大小写和文件名完全匹配。校验失败时先检查是否下载成网页、是否还有分片和是否为同名的另一量化版本。下载站点临时错误时可改用另一个来源，但继续核对原哈希。
- **出现显存或系统内存不足**　先结束其他大模型任务，每次提交一段。试着降低 `video.scale` 并保留 32 的倍数，再检查构图。缩短视频时同步改首尾位置和引导时点。用新的任务名重新规划。低内存环境会明显变慢。
- **保留了任务编号但终端断开**　原服务仍在时，对同一目录重跑 `render` 会继续查询，已完成则只核对帧。服务已重启且历史丢失时，保留现有文件。核对输出目录确为该镜头后，在新目录规划同一段，再用 `ingest` 导入连续 PNG。导入记录会注明来源为手工导入。
- **多次试片**　每次新任务用唯一的简单英文名字，如 `hero_back_02`。避免复用旧服务输出。缓存中的 `input/doveart/` 是实际输入，`output/doveart/` 是服务原片。CLI 工作目录中也保留核对过的副本。归档后再自行管理缓存。
