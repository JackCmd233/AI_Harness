# AI Harness MCP

基于 Anthropic 文章的长期运行 AI Agent 项目管理系统。

## 快速开始

### 安装

```bash
pip install -e .
```

### 运行

```bash
python -m ai_harness.main
```

## MCP 工具

| 工具 | 描述 |
|-----|------|
| create_project | 创建新项目 |
| list_projects | 列出所有项目 |
| get_project_status | 获取项目状态 |
| start_project | 启动项目 |
| pause_project | 暂停项目 |
| resume_project | 恢复项目 |
| stop_project | 停止项目 |
| delete_project | 删除项目 |
| get_project_progress | 获取进度 |
| get_project_logs | 获取日志 |

## 开发

```bash
# 运行测试
pytest

# 类型检查
mypy ai_harness
```
