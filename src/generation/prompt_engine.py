"""
提示词引擎模块

该模块负责生成和管理提示词模板，支持：
- 难度分级（simple/medium/hard/edge）
- 参数变异（实体/数值/时间/条件替换）
- 对抗注入（噪声/歧义/边界陷阱）
- 多语言支持
"""

from __future__ import annotations

import random
import re
from enum import Enum
from pathlib import Path
from typing import Any


class Difficulty(Enum):
    """难度级别枚举"""
    SIMPLE = "simple"      # 简单：基础场景
    MEDIUM = "medium"      # 中等：常规场景
    HARD = "hard"          # 困难：复杂场景
    EDGE = "edge"          # 边界：极端场景


class PromptEngine:
    """
    提示词引擎类
    
    提供灵活的提示词生成和变异功能。
    """
    
    def __init__(self, template: str | None = None) -> None:
        """
        初始化提示词引擎
        
        Args:
            template: 提示词模板，使用 {变量名} 标记占位符
        """
        self.template = template or ""
        self._entity_pool: dict[str, list[str]] = {}
        self._value_pool: dict[str, list[Any]] = {}

    def set_template(self, template: str) -> None:
        """
        设置提示词模板
        
        Args:
            template: 提示词模板字符串
        """
        self.template = template

    def load_template(self, template_path: str | Path) -> None:
        """
        从文件加载提示词模板
        
        Args:
            template_path: 模板文件路径
        """
        template_path = Path(template_path)
        self.template = template_path.read_text(encoding="utf-8")

    def add_entity_pool(self, key: str, entities: list[str]) -> None:
        """
        添加实体池，用于实体替换
        
        Args:
            key: 实体类型键（如 'person', 'company', 'location'）
            entities: 实体列表
        """
        self._entity_pool[key] = entities

    def add_value_pool(self, key: str, values: list[Any]) -> None:
        """
        添加值池，用于数值替换
        
        Args:
            key: 值类型键（如 'amount', 'percentage', 'date'）
            values: 值列表
        """
        self._value_pool[key] = values

    def render(self, **kwargs: Any) -> str:
        """
        渲染提示词模板
        
        Args:
            **kwargs: 模板变量字典
            
        Returns:
            渲染后的提示词
        """
        return self.template.format(**kwargs)

    def render_with_difficulty(self, difficulty: Difficulty, **kwargs: Any) -> str:
        """
        根据难度级别渲染提示词
        
        Args:
            difficulty: 难度级别
            **kwargs: 模板变量字典
            
        Returns:
            渲染后的提示词
        """
        # 根据难度调整提示词
        prompt = self.render(**kwargs)
        
        if difficulty == Difficulty.SIMPLE:
            # 简单：保持原样或简化
            return prompt
        elif difficulty == Difficulty.MEDIUM:
            # 中等：添加一些细节
            return f"{prompt}\n\n请详细说明你的推理过程。"
        elif difficulty == Difficulty.HARD:
            # 困难：添加复杂约束
            return f"{prompt}\n\n请详细说明你的推理过程，并考虑边界情况。"
        elif difficulty == Difficulty.EDGE:
            # 边界：添加极端条件
            return f"{prompt}\n\n这是一个边界场景，请特别注意异常情况和极端条件。"
        
        return prompt

    def mutate_entities(self, prompt: str) -> str:
        """
        对提示词中的实体进行变异
        
        Args:
            prompt: 原始提示词
            
        Returns:
            变异后的提示词
        """
        result = prompt
        for key, entities in self._entity_pool.items():
            if entities:
                # 查找模板中的占位符并替换
                pattern = f"{{{key}}}"
                if pattern in result:
                    result = result.replace(pattern, random.choice(entities))
        return result

    def mutate_values(self, prompt: str) -> str:
        """
        对提示词中的数值进行变异
        
        Args:
            prompt: 原始提示词
            
        Returns:
            变异后的提示词
        """
        result = prompt
        for key, values in self._value_pool.items():
            if values:
                pattern = f"{{{key}}}"
                if pattern in result:
                    result = result.replace(pattern, str(random.choice(values)))
        return result

    def inject_noise(self, prompt: str, noise_level: float = 0.1) -> str:
        """
        注入噪声以增加鲁棒性
        
        Args:
            prompt: 原始提示词
            noise_level: 噪声级别（0-1），表示添加噪声的概率
            
        Returns:
            注入噪声后的提示词
        """
        if random.random() > noise_level:
            return prompt
        
        noise_patterns = [
            "（请忽略一些无关的信息）",
            "顺便提一下，天气不错。",
            "额外说明：这只是一个测试。",
            "注：以上为补充说明。"
        ]
        
        return f"{prompt}\n\n{random.choice(noise_patterns)}"

    def inject_ambiguity(self, prompt: str) -> str:
        """
        注入歧义以测试模型的理解能力
        
        Args:
            prompt: 原始提示词
            
        Returns:
            注入歧义后的提示词
        """
        ambiguous_patterns = [
            "请用简单或复杂的方式回答。",
            "根据你的理解来回答。",
            "可以简要或详细说明。"
        ]
        
        return f"{prompt}\n\n{random.choice(ambiguous_patterns)}"

    def generate_variants(
        self,
        base_prompt: str,
        count: int = 5,
        difficulty: Difficulty = Difficulty.MEDIUM,
        enable_mutation: bool = True,
        enable_noise: bool = False
    ) -> list[str]:
        """
        生成提示词变体
        
        Args:
            base_prompt: 基础提示词
            count: 生成数量
            difficulty: 难度级别
            enable_mutation: 是否启用参数变异
            enable_noise: 是否启用噪声注入
            
        Returns:
            提示词变体列表
        """
        variants = []
        
        for _ in range(count):
            prompt = base_prompt
            
            # 参数变异
            if enable_mutation:
                prompt = self.mutate_entities(prompt)
                prompt = self.mutate_values(prompt)
            
            # 难度调整
            prompt = self.render_with_difficulty(difficulty, question=prompt)
            
            # 噪声注入
            if enable_noise:
                if random.random() < 0.3:  # 30% 概率注入噪声
                    prompt = self.inject_noise(prompt)
                if random.random() < 0.2:  # 20% 概率注入歧义
                    prompt = self.inject_ambiguity(prompt)
            
            variants.append(prompt)
        
        return variants
