# 第A086组：基于 VQ-VAE 与韵律参数的说话人匿名化

> 提交前仍需填写成员 GitHub 用户名、Fork 地址和公开接口地址。

## 1. 小组与项目

| 信息 | 内容 |
| --- | --- |
| 组号 | A086 |
| 选题名称 | Exploring VQ-VAE with Prosody Parameters for Speaker Anonymization |
| 成员 | 孙鼎（1120241810，系统实现、训练调试、评测与演示）；谭子聪（学号待补，论文调研与资料整理） |
| 方法 ID | `a086_speaker_anonymization` |
| 本组仓库与提交分支 | 待填写 Fork 地址与分支 |

本项目面向短时 WAV/FLAC 语音，替换说话人身份条件，尽量保留语音内容、停顿和韵律。平台展示的是课程项目的可运行推理接口和实际输入输出样例。

## 2. 论文与代码来源

- 论文：2024 年 SPSC 论文《Exploring VQ-VAE with Prosody Parameters for Speaker Anonymization》。
- 本组源码：[`EXIAXXX/speech-recognition-course`](https://github.com/EXIAXXX/speech-recognition-course)。提交时请锁定到实际使用的分支或提交链接。
- 平台适配器：[`algorithms/a086_speaker_anonymization/platform_api.py`](algorithms/a086_speaker_anonymization/platform_api.py)。
- 项目报告和实验资料：见原项目 `docs/delivery/`，提交时只保留需要公开的文档入口。
- 第三方代码和许可证：以原项目和论文引用记录为准。

## 3. 本组实现内容

| 功能 | 状态 | 实现位置与验证方式 |
| --- | --- | --- |
| 内容、韵律、身份条件分路 | 已完成 | 原项目 `src/vqanon/`，本地和云端推理已验证 |
| 身份条件替换 | 已完成 | `f0_strategy` 与说话人池推理参数 |
| WAV/FLAC 上传和匿名 WAV 输出 | 已完成 | `platform_api.py`，平台 HTTP 协议适配 |
| 多指标评测 | 已完成 | 原项目 `docs/delivery/results/` |
| 工频污染诊断 | 部分完成 | 原项目加分项记录，低音伪影仍有已知限制 |

## 4. 输入、输出与参数

| 输入字段 | 类型 | 必填 | 限制 |
| --- | --- | --- | --- |
| `audio` | WAV 或 FLAC 音频 | 是 | 0.25–30 秒，最大 25 MiB，单声道或双声道 |

| 参数 | 类型 | 默认值与范围 | 作用 |
| --- | --- | --- | --- |
| `f0_strategy` | select | `random`，可选 `original`、`target_mean` | 选择音高条件策略 |
| `seed` | integer | 42，范围 0–2147483647 | 固定随机结果，便于复现 |
| `source_speaker` | text | 可选 | 仅用于实验记录 |

输出为 16 kHz 单声道 WAV 匿名语音。服务返回一个 `audio` 类型 artifact，并提供可下载 URL。

## 5. 环境与安装

- 已验证环境：Windows 本地和华为云 Ubuntu 22.04；Python 3.10；项目依赖见原项目 `requirements-lock.txt`。
- 推理可使用 CPU，GPU 可缩短耗时。模型权重和说话人池不提交到本仓库，由服务端通过环境变量配置。
- 服务端必须设置 `VQANON_PROJECT_ROOT`（原项目源码根目录）、`VQANON_CHECKPOINT`、`VQANON_POOL` 和公开的 `PUBLIC_BASE_URL`。

## 6. 启动与运行

在算法服务主机上：

```bash
export VQANON_PROJECT_ROOT=/srv/speech-recognition-course
export VQANON_CHECKPOINT=/srv/a086/weights/model.pt
export VQANON_POOL=/srv/a086/weights/speaker_pool.pt
export PUBLIC_BASE_URL=https://YOUR_PUBLIC_DOMAIN
export PORT=8780
python algorithms/a086_speaker_anonymization/platform_api.py
```

平台配置文件是 [`public/methods/a086_speaker_anonymization.json`](public/methods/a086_speaker_anonymization.json)。其中 `adapter.endpoint` 必须替换为 `https://YOUR_PUBLIC_DOMAIN/process`。

服务必须通过 HTTPS 公开 `/process`，并允许浏览器跨域访问。当前答辩用的 SSH 隧道地址 `127.0.0.1:18767` 不能直接填写到平台配置，因为平台浏览器无法访问组员电脑的本地端口。

## 7. 样例与实际结果

| 样例 | 输入 | 输出 | 参数 | 观察重点 |
| --- | --- | --- | --- | --- |
| 6.96 秒语音匿名化 | [`input.wav`](public/samples/a086_speaker_anonymization/input.wav) | [`output.wav`](public/samples/a086_speaker_anonymization/output.wav) | `f0_strategy=random`, `seed=42` | 说话人音色变化、词语清晰度、语调和停顿 |

样例输出来自本项目实际推理记录。公开提交前请确认样例具有公开展示权限。

## 8. 验证与已知限制

- 已验证本机网页和华为云 ECS 端到端推理，云端样句约 8.3 秒完成。
- 公开平台接口适配器已按 `multipart/form-data`、`parameters` JSON 和 `artifacts` 响应格式实现，部署后的 HTTPS、CORS 和公网可达性仍需现场验证。
- 当前主要限制是内容清晰度、低音气泡音和金属感。EER 仅代表固定攻击器下的结果，不是对所有攻击者的匿名保证。
- 服务端会保存本次输出到 `runs/`。正式部署时应配置定期清理，并限制并发和请求大小。

## 9. 附加文档

- [原项目仓库](https://github.com/EXIAXXX/speech-recognition-course)
- [平台算法接入规范](https://github.com/lym-lab/algorithm_research_frontend/blob/main/docs/%E7%AE%97%E6%B3%95%E6%8E%A5%E5%85%A5%E8%A7%84%E8%8C%83.md)
- [课程项目报告](https://github.com/EXIAXXX/speech-recognition-course/blob/main/docs/delivery/report.md)
- [华为云部署说明](https://github.com/EXIAXXX/speech-recognition-course/blob/main/docs/delivery/cloud_demo.md)



