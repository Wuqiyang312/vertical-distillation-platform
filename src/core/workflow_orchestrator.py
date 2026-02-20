"""
工作流编排器模块

该模块负责编排整个数据生成和训练流程，包括：
- 种子数据输入
- 数据泛化生成
- 质量过滤
- 数据集构建
- 迭代优化
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from loguru import logger


@dataclass
class WorkflowConfig:
    """
    工作流配置类
    
    Attributes:
        capability_id: 能力 ID
        seed_data_path: 种子数据文件路径
        output_dir: 输出目录
        difficulty: 难度级别
        num_variants: 每个种子生成的变体数量
        enable_mutation: 是否启用参数变异
        enable_noise: 是否启用噪声注入
        quality_threshold: 质量分数阈值
        max_iterations: 最大迭代次数
    """
    capability_id: str
    seed_data_path: str
    output_dir: str = "data/output"
    difficulty: str = "medium"
    num_variants: int = 5
    enable_mutation: bool = True
    enable_noise: bool = False
    quality_threshold: float = 0.7
    max_iterations: int = 3


@dataclass
class WorkflowState:
    """
    工作流状态类
    
    记录工作流执行过程中的状态信息。
    """
    workflow_id: str
    status: str = "initialized"  # initialized, running, completed, failed
    current_iteration: int = 0
    total_samples_generated: int = 0
    total_samples_filtered: int = 0
    start_time: str = field(default_factory=lambda: datetime.now().isoformat())
    end_time: str = ""
    error_message: str = ""


class WorkflowOrchestrator:
    """
    工作流编排器类
    
    协调各个模块完成完整的数据生成流程。
    """
    
    def __init__(self, config: WorkflowConfig) -> None:
        """
        初始化工作流编排器
        
        Args:
            config: 工作流配置对象
        """
        self.config = config
        self.state = WorkflowState(
            workflow_id=f"{config.capability_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        )
        self.output_dir = Path(config.output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def load_seed_data(self) -> list[dict[str, Any]]:
        """
        加载种子数据
        
        Returns:
            种子数据列表
        """
        logger.info(f"Loading seed data from {self.config.seed_data_path}")
        seed_path = Path(self.config.seed_data_path)
        
        if not seed_path.exists():
            raise FileNotFoundError(f"Seed data file not found: {seed_path}")
        
        with seed_path.open("r", encoding="utf-8") as f:
            if seed_path.suffix == ".jsonl":
                # JSONL 格式：每行一个 JSON
                seeds = [json.loads(line) for line in f if line.strip()]
            else:
                # JSON 格式：整个文件是一个 JSON 数组
                seeds = json.load(f)
        
        logger.info(f"Loaded {len(seeds)} seed samples")
        return seeds

    def run(self) -> str:
        """
        执行完整的工作流
        
        Returns:
            工作流执行结果描述
        """
        try:
            self.state.status = "running"
            logger.info(f"Starting workflow: {self.state.workflow_id}")
            
            # 步骤 1: 加载种子数据
            seeds = self.load_seed_data()
            
            # 步骤 2: 数据泛化生成
            logger.info("Step 2: Generating variants...")
            raw_samples = self._generate_variants(seeds)
            self.state.total_samples_generated = len(raw_samples)
            
            # 步骤 3: 质量过滤
            logger.info("Step 3: Filtering samples...")
            filtered_samples = self._filter_samples(raw_samples)
            self.state.total_samples_filtered = len(filtered_samples)
            
            # 步骤 4: 保存结果
            logger.info("Step 4: Saving results...")
            output_path = self._save_results(filtered_samples)
            
            # 步骤 5: 保存工作流状态
            self.state.status = "completed"
            self.state.end_time = datetime.now().isoformat()
            self._save_state()
            
            logger.info(f"Workflow completed: {self.state.workflow_id}")
            logger.info(f"Generated: {self.state.total_samples_generated}, Filtered: {self.state.total_samples_filtered}")
            logger.info(f"Output saved to: {output_path}")
            
            return f"workflow:{self.state.workflow_id}:completed"
            
        except Exception as e:
            self.state.status = "failed"
            self.state.error_message = str(e)
            self.state.end_time = datetime.now().isoformat()
            self._save_state()
            logger.error(f"Workflow failed: {e}")
            raise

    def _generate_variants(self, seeds: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """
        生成数据变体
        
        Args:
            seeds: 种子数据列表
            
        Returns:
            生成的变体列表
        """
        # 这里是简化实现，实际应该调用 PromptEngine 和 TeacherGateway
        variants = []
        for i, seed in enumerate(seeds):
            for j in range(self.config.num_variants):
                variant = {
                    "id": f"{seed.get('id', i)}_{j}",
                    "problem": seed.get("question", ""),
                    "chain_of_thought": f"推理过程 {j}",
                    "solution": f"解决方案 {j}",
                    "difficulty": self.config.difficulty,
                    "metadata": {
                        "seed_id": seed.get("id", i),
                        "variant_index": j
                    }
                }
                variants.append(variant)
        return variants

    def _filter_samples(self, samples: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """
        过滤样本
        
        Args:
            samples: 原始样本列表
            
        Returns:
            过滤后的样本列表
        """
        # 这里是简化实现，实际应该调用 QualityFilter
        filtered = []
        for sample in samples:
            # 简单的质量检查
            if (sample.get("problem") and 
                sample.get("chain_of_thought") and 
                sample.get("solution")):
                sample["quality_score"] = 0.8  # 模拟质量分数
                filtered.append(sample)
        return filtered

    def _save_results(self, samples: list[dict[str, Any]]) -> Path:
        """
        保存结果
        
        Args:
            samples: 过滤后的样本列表
            
        Returns:
            输出文件路径
        """
        output_path = self.output_dir / f"{self.state.workflow_id}_filtered_data.jsonl"
        
        with output_path.open("w", encoding="utf-8") as f:
            for sample in samples:
                f.write(json.dumps(sample, ensure_ascii=False) + "\n")
        
        return output_path

    def _save_state(self) -> None:
        """保存工作流状态"""
        state_path = self.output_dir / f"{self.state.workflow_id}_state.json"
        
        with state_path.open("w", encoding="utf-8") as f:
            state_dict = {
                "workflow_id": self.state.workflow_id,
                "status": self.state.status,
                "current_iteration": self.state.current_iteration,
                "total_samples_generated": self.state.total_samples_generated,
                "total_samples_filtered": self.state.total_samples_filtered,
                "start_time": self.state.start_time,
                "end_time": self.state.end_time,
                "error_message": self.state.error_message,
                "config": {
                    "capability_id": self.config.capability_id,
                    "difficulty": self.config.difficulty,
                    "num_variants": self.config.num_variants,
                    "quality_threshold": self.config.quality_threshold
                }
            }
            json.dump(state_dict, f, ensure_ascii=False, indent=2)
