# 贡献规范

## 开始之前

1. 阅读 [`CLAUDE.md`](CLAUDE.md)（AI 工具和人类开发者均适用）
2. 检查 [`docs/TASKS.md`](docs/TASKS.md) 确认当前进度
3. 选择一个 `⏳ 待开始` 的 Task，将其状态改为 `🔄 进行中` 并提交

## 分支规范

```bash
git checkout -b feature/{功能名}   # 新功能
git checkout -b fix/{bug描述}      # bug 修复
git checkout -b docs/{文档名}      # 文档
```

## Commit 规范（Conventional Commits）

```
feat: add clarification agent with A2UI form generation
fix: handle empty scratchpad in itinerary agent
test: add booking store unit tests
docs: update architecture diagram
chore: add httpx dependency
refactor: extract search service from content agent
```

## 提交前检查

```bash
# 运行相关测试
cd backend && pytest tests/test_{module}.py -v

# 全量测试（提交前必须全部通过）
cd backend && pytest -v --tb=short
```

## Pull Request

- 标题遵循 Conventional Commits 格式
- 描述中说明：实现了哪个 Plan 的哪个 Task
- 附上测试通过截图或命令输出
- 更新 `docs/TASKS.md` 中对应 Task 的状态和 commit hash

## 禁止事项

- ❌ 提交 `.env` 文件
- ❌ 跳过测试
- ❌ 一个 PR 包含多个无关 Task
- ❌ 不更新 `docs/TASKS.md` 就标记任务完成
