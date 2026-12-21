# Project Name

> 1–2 句话说清“是什么、解决什么问题、给谁用”。

[![CI](https://github.com/<owner>/<repo>/actions/workflows/ci.yml/badge.svg)](https://github.com/<owner>/<repo>/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/<owner>/<repo>)](https://github.com/<owner>/<repo>/releases)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](./LICENSE)

## 目录
- [核心特性](#核心特性)
- [快速开始](#快速开始)
- [AI Agent 一键使用](#ai-agent-一键使用)
- [目录结构](#目录结构)
- [文档与接口](#文档与接口)
- [贡献与许可](#贡献与许可)

## 核心特性
- 特性 1（面向结果，不堆术语）
- 特性 2

## 快速开始
```bash
cp .env.example .env
# 填入必要占位符后启动
just dev
```

## AI Agent 一键使用
```bash
npx -y skills@latest add <owner>/<repo> --list
```
- 技能直链：`https://raw.githubusercontent.com/<owner>/<repo>/main/skills/<skill-name>/SKILL.md`
- 机器可读索引：`https://<owner>.github.io/<repo>/llms.txt`

## 目录结构
```text
apps/       # 前端应用
services/   # 后端服务
docs/       # 规范与手册
```

## 文档与接口
- 在线文档 / OpenAPI：`https://<owner>.github.io/<repo>/`
- 安全上报：[SECURITY.md](./SECURITY.md) · 变更记录：[CHANGELOG.md](./CHANGELOG.md)

## 贡献与许可
详见 [CONTRIBUTING.md](./CONTRIBUTING.md)。本项目采用 [Apache-2.0](./LICENSE) 许可（见 [NOTICE](./NOTICE)）。
