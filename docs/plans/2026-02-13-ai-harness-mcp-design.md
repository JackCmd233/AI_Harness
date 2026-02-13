# AI Harness MCP - 设计文档

**日期**: 2026-02-13
**基于**: [Anthropic 文章 - Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)

## 1. 项目概述

构建一个基于 Anthropic 文章理念的 AI 项目管理 MCP 服务器，作为"AI 项目管理器"供 Claude Code 使用，支持 5-15 个 AI 项目并行运行。

### 目标

- 让 Claude Code 能够创建和管理长期运行的 AI 项目
- 实现 Anthropic 文章中的双层 Agent 架构（Initializer + Coding Agent）
- 通过 MCP 协议暴露项目管理工具

---

## 2. 架构设计

### 2.1 系统架构图

```
Claude Code <--MCP--> FastAPI Backend <---> SQLite + 文件系统
                       │
                       v
                Project Manager
                (进程管理)
                       │
                       v
              独立 Worker 进程
              (每个项目一个)
```

### 2.2 技术栈

| 组件 | 技术 |
|-----|------|
| MCP Server | FastAPI + MCP SDK (Python) |
| 数据库 | SQLite |
| 进程管理 | subprocess + asyncio |
| 前端管理(可选) | Vue 3 |

---

## 3. MCP 工具设计

### 3.1 项目管理工具

| 工具名称 | 功能 | 参数 |
|---------|------|------|
| `create_project` | 创建新项目 | `name`, `description`, `spec` |
| `list_projects` | 列出所有项目 | `status?` |
| `get_project_status` | 获取项目状态 | `project_id` |
| `delete_project` | 删除项目 | `project_id` |

### 3.2 任务控制工具

| 工具名称 | 功能 | 参数 |
|---------|------|------|
| `start_project` | 启动项目执行 | `project_id` |
| `pause_project` | 暂停项目 | `project_id` |
| `resume_project` | 恢复项目 | `project_id` |
| `stop_project` | 停止项目 | `project_id` |

### 3.3 状态查询工具

| 工具名称 | 功能 | 参数 |
|---------|------|------|
| `get_project_progress` | 获取进度 | `project_id` |
| `get_project_logs` | 获取日志 | `project_id`, `lines?` |

---

## 4. 项目内部结构

遵循 Anthropic 文章的最佳实践，每个项目包含：

```
projects/
└── {project_id}/
    ├── init.sh              # 启动脚本 (由 Initializer Agent 生成)
    ├── claude-progress.txt  # 进度记录
    ├── features.json        # 功能列表 (JSON 格式)
    ├── .git/                # Git 仓库
    └── src/                 # 项目代码
```

### 4.1 features.json 结构

```json
[
  {
    "category": "functional",
    "description": "功能描述",
    "steps": ["步骤1", "步骤2"],
    "passes": false
  }
]
```

### 4.2 claude-progress.txt 格式

```
# Progress Update

## Last Session
- Completed feature: [feature name]
- Files modified: [file list]

## Current Work
- Working on: [feature name]

## Next Steps
- [ ] Implement feature X
- [ ] Test feature Y
```

---

## 5. 数据模型

### 5.1 项目状态

```python
class ProjectStatus(str, Enum):
    CREATED = "created"      # 已创建，未启动
    RUNNING = "running"       # 运行中
    PAUSED = "paused"         # 暂停
    COMPLETED = "completed"   # 完成
    FAILED = "failed"         # 失败
```

### 5.2 项目元数据 (SQLite)

| 字段 | 类型 | 描述 |
|-----|------|------|
| id | UUID | 项目唯一标识 |
| name | TEXT | 项目名称 |
| description | TEXT | 项目描述 |
| spec | TEXT | 初始需求描述 |
| status | TEXT | 项目状态 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |
| current_task | TEXT | 当前任务描述 |
| progress | FLOAT | 进度 0.0-1.0 |

---

## 6. 核心流程

### 6.1 创建项目流程

```
1. Claude Code 调用 create_project
2. MCP Server 创建项目目录
3. 生成 features.json (基于 spec)
4. 初始化 Git 仓库，首 commit
5. 保存项目元数据到 SQLite
6. 返回 project_id
```

### 6.2 项目执行流程

```
1. Claude Code 调用 start_project
2. Project Manager 启动 Worker 子进程
3. Worker 运行 init.sh，启动开发服务器
4. Worker 循环执行：
   - 读取 features.json
   - 选择一个未完成的功能
   - 实现功能
   - 写 Git 提交
   - 更新 progress.txt
5. Project Manager 监控状态，存储进度
```

---

## 7. 错误处理

| 场景 | 处理方式 |
|-----|---------|
| Worker 进程崩溃 | 自动重启，记录错误日志 |
| 项目目录不存在 | 返回明确错误信息 |
| 并行项目超限 | 返回 "max projects reached" |
| API 调用失败 | 重试 3 次，记录错误 |

---

## 8. 后续扩展

- [ ] 添加 Vue 3 管理后台
- [ ] 支持更多 AI 模型
- [ ] 添加 WebSocket 实时进度推送
- [ ] 添加项目模板功能
