#!/usr/bin/env python3
"""
垂直能力蒸馏平台演示脚本

演示完整的数据生成和训练流程：
1. 加载能力配置
2. 加载种子数据
3. 生成数据变体
4. 质量过滤
5. 构建数据集
6. 评估结果
"""

from __future__ import annotations

import sys
from pathlib import Path

# 添加 src 目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from capability.registry import CapabilityRegistry
from core.workflow_orchestrator import WorkflowConfig, WorkflowOrchestrator
from generation.prompt_engine import Difficulty, PromptEngine
from generation.quality_filter import QualityFilter
from generation.teacher_gateway import TeacherGateway


def demo_capability_registry():
    """演示能力配置中心功能"""
    print("\n" + "="*60)
    print("演示 1: 能力配置中心")
    print("="*60)
    
    # 创建注册中心
    registry = CapabilityRegistry()
    
    # 加载配置文件
    config_path = Path("configs/capability_profile.yaml")
    registry.load_from_yaml(config_path)
    
    # 列出所有能力
    capability_ids = registry.list_ids()
    print(f"\n✓ 已加载 {len(capability_ids)} 个能力配置:")
    for cap_id in capability_ids:
        profile = registry.get(cap_id)
        print(f"  - {cap_id}: {profile.name} ({profile.description})")
    
    # 验证样本数据
    sample_input = {
        "id": "test_001",
        "question": "查询所有用户",
        "context": "users 表",
        "difficulty": "simple"
    }
    
    try:
        registry.validate_sample("sql_distillation", sample_input, "input")
        print(f"\n✓ 样本数据验证通过")
    except Exception as e:
        print(f"\n✗ 样本数据验证失败: {e}")
    
    # 验证评估指标
    metrics = {
        "accuracy": 0.85,
        "robustness": 0.75,
        "latency": 1.5
    }
    
    try:
        registry.validate_thresholds("sql_distillation", metrics)
        print(f"✓ 评估指标验证通过: {metrics}")
    except Exception as e:
        print(f"✗ 评估指标验证失败: {e}")


def demo_prompt_engine():
    """演示提示词引擎功能"""
    print("\n" + "="*60)
    print("演示 2: 提示词引擎")
    print("="*60)
    
    # 创建提示词引擎
    engine = PromptEngine()
    
    # 设置模板
    template = """请根据以下需求生成 SQL 查询：

问题：{question}
上下文：{context}

请提供：
1. 思考过程（Chain of Thought）
2. SQL 查询语句
3. 解释说明
"""
    
    engine.set_template(template)
    
    # 添加实体池
    engine.add_entity_pool("table", ["users", "orders", "products", "employees"])
    engine.add_entity_pool("action", ["查询", "统计", "计算", "分析"])
    
    # 生成基础提示词
    base_prompt = engine.render(
        question="查询所有用户的姓名和邮箱",
        context="users 表包含 id, name, email 字段"
    )
    
    print("\n✓ 基础提示词:")
    print(base_prompt[:200] + "...")
    
    # 生成不同难度的变体
    print("\n✓ 生成不同难度级别的提示词:")
    difficulties = [Difficulty.SIMPLE, Difficulty.MEDIUM, Difficulty.HARD]
    
    for diff in difficulties:
        prompt = engine.render_with_difficulty(
            diff,
            question="查询数据",
            context="表结构"
        )
        print(f"\n  [{diff.value}] 长度: {len(prompt)} 字符")


def demo_quality_filter():
    """演示质量过滤网关功能"""
    print("\n" + "="*60)
    print("演示 3: 质量过滤网关")
    print("="*60)
    
    # 创建质量过滤器
    filter = QualityFilter(
        min_length=10,
        max_length=10000,
        min_quality_score=0.7
    )
    
    # 测试样本
    good_sample = {
        "problem": "查询所有用户的姓名和邮箱",
        "chain_of_thought": "首先需要确定查询的表是 users 表，然后选择 name 和 email 两个字段。使用 SELECT 语句可以完成这个查询。",
        "solution": "SELECT name, email FROM users;",
        "difficulty": "simple"
    }
    
    bad_sample = {
        "problem": "查询",
        "chain_of_thought": "思考",
        "solution": "SQL",
        "difficulty": "simple"
    }
    
    print("\n✓ 测试好的样本:")
    result1 = filter.filter_sample(good_sample, target_domain="sql")
    if result1:
        print(f"  - 质量分数: {result1['quality_score']:.2f}")
        print(f"  - 通过过滤: 是")
    else:
        print(f"  - 通过过滤: 否")
    
    print("\n✓ 测试差的样本:")
    result2 = filter.filter_sample(bad_sample, target_domain="sql")
    if result2:
        print(f"  - 质量分数: {result2['quality_score']:.2f}")
        print(f"  - 通过过滤: 是")
    else:
        print(f"  - 通过过滤: 否")
    
    # 测试 PII 脱敏
    text_with_pii = "我的手机号是 13812345678，邮箱是 test@example.com"
    masked_text = filter.mask_pii(text_with_pii)
    print(f"\n✓ PII 脱敏测试:")
    print(f"  - 原文: {text_with_pii}")
    print(f"  - 脱敏: {masked_text}")


def demo_teacher_gateway():
    """演示教师模型网关功能"""
    print("\n" + "="*60)
    print("演示 4: 教师模型网关")
    print("="*60)
    
    # 创建教师模型网关
    gateway = TeacherGateway(
        model_name="qwen/qwen3-coder-30b",
        api_base_url="http://localhost:1234/api/v1/chat"
    )
    
    print(f"\n✓ 教师模型配置:")
    print(f"  - 模型: {gateway.model_name}")
    print(f"  - API: {gateway.api_base_url}")
    print(f"  - 超时: {gateway.timeout}s")
    print(f"  - 重试: {gateway.max_retries}次")
    
    print(f"\n✓ 注意: 需要启动本地 AI 服务才能实际调用模型")
    print(f"  示例命令: 参考 README.md 中的 curl 示例")


def demo_workflow():
    """演示完整工作流"""
    print("\n" + "="*60)
    print("演示 5: 完整工作流编排")
    print("="*60)
    
    # 创建工作流配置
    config = WorkflowConfig(
        capability_id="sql_distillation",
        seed_data_path="data/seed_questions.jsonl",
        output_dir="data/output",
        difficulty="medium",
        num_variants=3,
        enable_mutation=True,
        enable_noise=False,
        quality_threshold=0.7
    )
    
    print(f"\n✓ 工作流配置:")
    print(f"  - 能力ID: {config.capability_id}")
    print(f"  - 种子数据: {config.seed_data_path}")
    print(f"  - 输出目录: {config.output_dir}")
    print(f"  - 难度级别: {config.difficulty}")
    print(f"  - 变体数量: {config.num_variants}")
    print(f"  - 质量阈值: {config.quality_threshold}")
    
    # 创建工作流编排器
    orchestrator = WorkflowOrchestrator(config)
    
    print(f"\n✓ 工作流ID: {orchestrator.state.workflow_id}")
    
    try:
        # 执行工作流
        print(f"\n正在执行工作流...")
        result = orchestrator.run()
        
        print(f"\n✓ 工作流执行完成!")
        print(f"  - 状态: {orchestrator.state.status}")
        print(f"  - 生成样本数: {orchestrator.state.total_samples_generated}")
        print(f"  - 过滤后样本数: {orchestrator.state.total_samples_filtered}")
        print(f"  - 开始时间: {orchestrator.state.start_time}")
        print(f"  - 结束时间: {orchestrator.state.end_time}")
        
    except Exception as e:
        print(f"\n✗ 工作流执行失败: {e}")


def main():
    """主函数"""
    print("\n" + "="*60)
    print("垂直能力蒸馏平台 - 功能演示")
    print("="*60)
    
    try:
        # 1. 能力配置中心
        demo_capability_registry()
        
        # 2. 提示词引擎
        demo_prompt_engine()
        
        # 3. 质量过滤网关
        demo_quality_filter()
        
        # 4. 教师模型网关
        demo_teacher_gateway()
        
        # 5. 完整工作流
        demo_workflow()
        
        print("\n" + "="*60)
        print("所有演示完成!")
        print("="*60 + "\n")
        
    except Exception as e:
        print(f"\n✗ 演示过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
