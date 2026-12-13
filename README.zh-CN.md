# n3n — 说明指南

[![Unit Tests](https://github.com/Cris-Diaz-EP/n3n/actions/workflows/tests.yml/badge.svg)](https://github.com/Cris-Diaz-EP/n3n/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)

🌐 *语言 / Languages:* [English](README.md) | [Español](README.es.md) | [简体中文](README.zh-CN.md)

确定性评估引擎，配备本地网页界面与轻量级 HTTP API，提供 `fail-closed` 输入校验、安全运行日志以及针对模糊情况的人工介入（`HITL`）监督。

> **仓库文档顺序：**
> 1. [说明指南](./docs/EXPLANATORY_GUIDE.md)
> 2. [错误与改进](./docs/ERRORS_AND_IMPROVEMENTS.md)
> 3. [测试与测量](./docs/TESTS_AND_MEASUREMENTS.md)

## 环境要求
- Python 3.10 或更高版本（仅使用 Python 标准库）。
- Git（可选，用于克隆和更新仓库）。

## 本地安装与运行

1. 克隆仓库：
   ```bash
   git clone https://github.com/Cris-Diaz-EP/n3n.git
   cd n3n
   ```

2. 启动网页界面与 HTTP API：
   ```bash
   python app.py
   ```
   默认监听 `127.0.0.1` 的 `8765` 端口（`http://127.0.0.1:8765`）。

## 接口说明

### `GET /health`
检查服务健康状态，无副作用。

### `POST /evaluate`
通过 `runner.py` 依据 `criteria.md` 对结构化载荷进行评估。
- 要求请求头包含 `Content-Type: application/json`。
- 请求体最大限制：`1 MiB`（`1,048,576` 字节）。
- `fail-closed` 校验：在调用评估引擎前，拒绝根对象和需求条目中的未知字段、无效类型或无效结构。
- 统一错误响应格式：
  ```json
  {"error": {"code": "ERROR_CODE", "message": "Error description."}}
  ```

## 人工介入监督（`HITL`）

1. **`fail-closed` 校验：** 无效 JSON、超限载荷、畸形结构或错误类型会在调用 `runner.py` 前被拒绝。
2. **`HITL` 闸门：** 部分翻译、可核实缺口或覆盖不足时，可返回 `REQUIRES_HITL` 而不是自动通过。
3. **责任归属：** 引擎输出确定性裁决与建议操作，最终批准、文档核验和运行决策仍由人工审核者负责。

## 透明度、治理与 AI 占用说明

- **私有 AI 治理协议：** `n3n` 的设计与审计遵循作者的私有 AI 治理协议（`fail-closed` 边界、确定性执行、零虚构证据与强制 `HITL` 审查）。为保护知识产权与方法完整性，该治理协议的源码、内部规则与文档保持严格私密。
- **运行时零 Token 消耗：** 在运行时（`app.py` 与 `runner.py`），`n3n` 完全基于 Python 标准库确定性运行，不调用 LLM API（每次评估消耗 `0` 个 token）。
- **开发辅助与估算占用：** 在审计、测试设计与文档编写期间，**Google Gemini（Google AI Plus 方案，128k 上下文窗口）** 仅作为辅助工具在人工监督（`HITL`）下使用。
  - *估算开发占用：* 在约 `2.1` 小时的主动审计、测试与版本审查中估算消耗约 `~79,360` 个 token（前期会话约 `1` 小时 + `2026-12-11` `03:43` 至 `04:46` 重置后 `63` 分钟，根据累计约 `62%` 的会话配额使用率估算——基准 `40%` + 额外验证与文档 `22%`，其中重置后窗口占 `50%`；平台仪表板仅显示配额百分比而非精确 API token 计数；确定性评估运行时消耗 `0` 个 LLM token）。

## 项目结构
- `README.md`：英文概述及 `docs/` 有序链接。
- `README.es.md`：西班牙语说明指南。
- `README.zh-CN.md`：简体中文说明指南。
- `docs/EXPLANATORY_GUIDE.md`：使用说明、架构与 `HITL` 闸门指南。
- `docs/ERRORS_AND_IMPROVEMENTS.md`：问题记录、根本原因与已应用改进。
- `docs/TESTS_AND_MEASUREMENTS.md`：单元测试执行与测量记录。
- `app.py`：本地 HTTP 服务、网页界面、输入校验与运行日志（`v1.1`）。
- `runner.py`：确定性评估引擎（`MAX_DEPTH = 3`）。
- `criteria.md`：评估规则与准则。
- `examples/sample_report.json`：评估报告输出示例。
- `tests/test_n3n.py`：单元测试套件（通过 `unittest` 运行 `43` 项测试）。

## 运行测试
```bash
python -m unittest discover -s tests -v
```

## 范围与安全
适用于本地使用与测试（`127.0.0.1`）。暴露到网络或生产环境前，请添加身份认证、HTTPS、速率限制以及事先的人工授权。

## 作者与联系方式

创建与维护者：

**Cristian Felipe Gonzalez Diaz**
*（在技术与开发环境中标识为 **Cris-Diaz-EP**）*

- **GitHub：** [@Cris-Diaz-EP](https://github.com/Cris-Diaz-EP)
- **LinkedIn：** [Cristian Felipe Gonzalez Diaz](https://www.linkedin.com/in/cristian-gonzalez-diaz-azimut/)
- **直接联系：** [azimut.protocol@proton.me](mailto:azimut.protocol@proton.me)

## 许可证
基于 [MIT 许可证](LICENSE)。

