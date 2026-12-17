# repair 校园维修管理系统

> Flask + 三个 Vue 端（管理端 / 用户端 / 维修工端）

## 简介
校园维修管理系统：Flask 后端 + 管理端、用户端、维修工端三个 Vue 前端，含 AI 对话报修、工单流转与统计。

## 功能与内容
- 报修 / 派单 / 维修 / 验收 工单流转
- 管理端、用户端、维修工端三套前端
- AI 对话报修服务
- 数据统计与看板

## 技术栈
Flask、SQLAlchemy、JWT、Vue 3、Element Plus、MySQL、DeepSeek

## 目录结构
```text
repair-system/
├── backend/
├── frontend-admin/
├── frontend-user/
├── frontend-worker/
├── .gitignore
├── QUICK_START_SPARK.md
├── SPARK_ANALYSIS_README.md
├── SPARK_IMPLEMENTATION_SUMMARY.md
```

## 运行说明
backend：pip install -r requirements.txt 后启动 Flask；三个前端分别 npm install && npm run dev

## 备注
已剔除 .env、zip 打包件、node_modules 与构建产物；数据库口令与 API Key 已脱敏。
本仓库由本地项目整理后上传：已剔除 node_modules、虚拟环境、构建产物、模型权重、数据库等大文件，敏感配置（.env、API Key、口令）已移除或脱敏。
