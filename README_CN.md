# 垂直能力蒸馏平台

一个用于生成高质量训练数据的平台，通过大模型泛化、质量过滤和迭代优化，帮助构建垂直领域的专用小模型。

## 快速开始

```bash
# 1. 创建虚拟环境
python3 -m venv .venv
source .venv/bin/activate

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置环境变量
cp .env.example .env
# 编辑 .env 配置本地 AI 服务

# 4. 运行演示
python scripts/demo_platform.py
```

## 核心特性

### ✅ 能力配置中心
- 能力注册与管理
- 输入输出 Schema 验证
- 评估阈值配置

### ✅ 数据生成引擎
- 难度分级（simple/medium/hard/edge）
- 参数变异（实体/数值替换）
- 对抗注入（噪声/歧义）

### ✅ 质量过滤网关
- 逻辑校验（CoT 一致性）
- 相关性过滤
- 去重脱敏（PII 掩码）

### ✅ 教师模型网关
- 本地 AI 服务调用
- 结构化数据生成
- 自动重试机制

### ✅ 工作流编排
- 端到端自动化
- 状态管理追踪
- 详细日志记录

## 项目结构

```
├── configs/              # 配置文件
│   ├── capability_profile.yaml
│   └── schemas/
├── data/                # 数据目录
│   ├── seed_questions.jsonl
│   └── output/
├── src/                 # 源代码
│   ├── capability/      # 能力配置中心
│   ├── core/           # 核心组件
│   ├── generation/     # 数据生成
│   ├── training/       # 训练模块
│   └── evaluation/     # 评估模块
├── scripts/            # 脚本
│   └── demo_platform.py
└── docs/               # 文档
    ├── 使用指南.md
    └── 项目完成总结.md
```

## 使用示例

### 1. 能力配置

编辑 `configs/capability_profile.yaml`:

```yaml
capabilities:
  - id: sql_distillation
    name: SQL查询生成
    description: 从自然语言生成SQL查询
    domain: sql
    enabled: true
    evaluation_thresholds:
      accuracy:
        min: 0.8
```

### 2. 准备种子数据

创建 `data/seed_questions.jsonl`:

```json
{"id": "seed_001", "question": "查询所有用户", "context": "users表", "difficulty": "simple"}
```

### 3. 运行工作流

```python
from core.workflow_orchestrator import WorkflowConfig, WorkflowOrchestrator

config = WorkflowConfig(
    capability_id="sql_distillation",
    seed_data_path="data/seed_questions.jsonl",
    num_variants=5,
    quality_threshold=0.7
)

orchestrator = WorkflowOrchestrator(config)
orchestrator.run()
```

### 4. 查看结果

```bash
# 查看生成的训练数据
cat data/output/*_filtered_data.jsonl

# 查看工作流状态
cat data/output/*_state.json
```

## 核心模块

| 模块 | 文件位置 | 功能说明 |
|------|---------|---------|
| 能力配置中心 | `src/capability/registry.py` | 管理能力配置，验证数据格式 |
| 提示词引擎 | `src/generation/prompt_engine.py` | 生成提示词，支持难度分级和变异 |
| 质量过滤器 | `src/generation/quality_filter.py` | 过滤低质量数据，PII脱敏 |
| 教师模型网关 | `src/generation/teacher_gateway.py` | 调用大模型生成数据 |
| 工作流编排器 | `src/core/workflow_orchestrator.py` | 自动化执行完整流程 |

## 数据格式

### 输入（种子数据）

```json
{
  "id": "seed_001",
  "question": "查询所有用户的姓名和邮箱",
  "context": "users 表包含 id, name, email 字段",
  "difficulty": "simple"
}
```

### 输出（训练数据）

```json
{
  "id": "seed_001_0",
  "problem": "查询所有用户的姓名和邮箱",
  "chain_of_thought": "首先确定查询的表...",
  "solution": "SELECT name, email FROM users;",
  "difficulty": "simple",
  "quality_score": 0.85
}
```

## 文档

- 📖 [使用指南](docs/使用指南.md) - 详细的使用说明
- 📋 [项目完成总结](docs/项目完成总结.md) - 完成情况总结
- 📝 [需求文档](docs/requirements.md) - 详细的功能需求
- 🎯 [里程碑](docs/milestones.md) - 开发里程碑

## 依赖

核心依赖：
- `requests` - HTTP 请求
- `pyyaml` - YAML 配置解析
- `jsonschema` - JSON Schema 验证
- `loguru` - 日志管理

训练相关：
- `torch` - PyTorch
- `transformers` - Hugging Face Transformers
- `sentence-transformers` - 语义相似度

## 代码特点

✅ **完整的中文注释** - 所有核心代码都有详细的中文注释  
✅ **模块化设计** - 清晰的模块划分，易于扩展  
✅ **类型注解** - 完整的类型提示，提高代码可读性  
✅ **错误处理** - 完善的异常处理和日志记录  
✅ **可运行示例** - 提供完整的演示脚本  

## 演示输出

运行 `python scripts/demo_platform.py` 后：

```
✓ 已加载 1 个能力配置: sql_distillation
✓ 样本数据验证通过
✓ 评估指标验证通过
✓ 提示词生成正常
✓ 质量过滤功能正常
✓ PII 脱敏功能正常
✓ 工作流执行成功
  - 生成样本数: 15
  - 过滤后样本数: 15
```

## 后续优化

- [ ] 集成真实的大模型 API
- [ ] 实现迭代优化闭环
- [ ] 添加单元测试
- [ ] 支持并发生成
- [ ] 添加可视化监控

## 许可证

MIT License

## 联系方式

如有问题，请提交 Issue。

---

**版本**: 1.0.0  
**更新时间**: 2026年2月20日  
**状态**: ✅ 核心功能已完成
