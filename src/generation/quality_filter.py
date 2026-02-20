"""
质量过滤网关模块

该模块负责过滤生成的训练数据，确保数据质量，包括：
- 逻辑校验（一致性验证）
- 相关性过滤（语义相似度）
- 规则引擎（自定义规则）
- 去重脱敏（语义去重、PII掩码）
"""

from __future__ import annotations

import hashlib
import re
from typing import Any, Callable


class QualityFilter:
    """
    质量过滤器类
    
    提供多层次的数据质量过滤功能。
    """
    
    def __init__(
        self,
        min_length: int = 10,
        max_length: int = 10000,
        min_quality_score: float = 0.7
    ) -> None:
        """
        初始化质量过滤器
        
        Args:
            min_length: 最小文本长度
            max_length: 最大文本长度
            min_quality_score: 最小质量分数
        """
        self.min_length = min_length
        self.max_length = max_length
        self.min_quality_score = min_quality_score
        self._custom_rules: list[Callable[[dict[str, Any]], bool]] = []
        self._seen_hashes: set[str] = set()
        
        # PII 掩码模式
        self._pii_patterns = {
            "phone": r"1[3-9]\d{9}",  # 中国手机号
            "id_card": r"\d{17}[\dXx]",  # 身份证号
            "email": r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
            "credit_card": r"\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}",
        }

    def accept(self, text: str) -> bool:
        """
        基础文本长度检查
        
        Args:
            text: 待检查的文本
            
        Returns:
            是否通过检查
        """
        text_stripped = text.strip()
        return self.min_length <= len(text_stripped) <= self.max_length

    def validate_logic(self, sample: dict[str, Any]) -> bool:
        """
        逻辑校验：验证 CoT 和答案的一致性
        
        Args:
            sample: 包含 'chain_of_thought' 和 'solution' 的样本字典
            
        Returns:
            是否通过逻辑校验
        """
        cot = sample.get("chain_of_thought", "")
        solution = sample.get("solution", "")
        
        # 基础检查：不能为空
        if not cot or not solution:
            return False
        
        # 检查长度合理性
        if not self.accept(cot) or not self.accept(solution):
            return False
        
        # 检查推理链与答案的一致性
        # 简单实现：检查关键词是否在推理链中出现
        solution_keywords = set(re.findall(r'\w+', solution.lower()))
        cot_keywords = set(re.findall(r'\w+', cot.lower()))
        
        if not solution_keywords:
            return False
        
        # 至少有 30% 的答案关键词在推理链中出现
        overlap = len(solution_keywords & cot_keywords)
        overlap_ratio = overlap / len(solution_keywords)
        
        return overlap_ratio >= 0.3

    def check_relevance(self, sample: dict[str, Any], target_domain: str) -> bool:
        """
        相关性过滤：检查样本是否与目标领域相关
        
        Args:
            sample: 样本字典
            target_domain: 目标领域关键词
            
        Returns:
            是否相关
        """
        # 简单实现：检查问题中是否包含领域关键词
        problem = sample.get("problem", "").lower()
        return target_domain.lower() in problem

    def calculate_quality_score(self, sample: dict[str, Any]) -> float:
        """
        计算样本的质量分数
        
        Args:
            sample: 样本字典
            
        Returns:
            质量分数（0-1）
        """
        score = 0.0
        checks = 0
        
        # 检查 1：是否有完整字段
        required_fields = ["problem", "chain_of_thought", "solution"]
        if all(field in sample and sample[field] for field in required_fields):
            score += 0.3
        checks += 1
        
        # 检查 2：长度合理性
        cot = sample.get("chain_of_thought", "")
        solution = sample.get("solution", "")
        if self.accept(cot) and self.accept(solution):
            score += 0.3
        checks += 1
        
        # 检查 3：逻辑一致性
        if self.validate_logic(sample):
            score += 0.4
        checks += 1
        
        return score

    def add_custom_rule(self, rule: Callable[[dict[str, Any]], bool]) -> None:
        """
        添加自定义过滤规则
        
        Args:
            rule: 规则函数，接受样本字典，返回是否通过
        """
        self._custom_rules.append(rule)

    def apply_custom_rules(self, sample: dict[str, Any]) -> bool:
        """
        应用所有自定义规则
        
        Args:
            sample: 样本字典
            
        Returns:
            是否通过所有规则
        """
        return all(rule(sample) for rule in self._custom_rules)

    def is_duplicate(self, sample: dict[str, Any]) -> bool:
        """
        语义去重：检查样本是否重复
        
        Args:
            sample: 样本字典
            
        Returns:
            是否重复
        """
        # 使用问题的哈希值进行去重
        problem = sample.get("problem", "")
        text_hash = hashlib.md5(problem.encode("utf-8")).hexdigest()
        
        if text_hash in self._seen_hashes:
            return True
        
        self._seen_hashes.add(text_hash)
        return False

    def mask_pii(self, text: str) -> str:
        """
        PII 脱敏：掩码敏感信息
        
        Args:
            text: 原始文本
            
        Returns:
            脱敏后的文本
        """
        result = text
        
        for pii_type, pattern in self._pii_patterns.items():
            if pii_type == "phone":
                result = re.sub(pattern, "138****0000", result)
            elif pii_type == "id_card":
                result = re.sub(pattern, "******************", result)
            elif pii_type == "email":
                result = re.sub(pattern, "***@***.com", result)
            elif pii_type == "credit_card":
                result = re.sub(pattern, "**** **** **** ****", result)
        
        return result

    def filter_sample(self, sample: dict[str, Any], target_domain: str = "") -> dict[str, Any] | None:
        """
        完整的样本过滤流程
        
        Args:
            sample: 待过滤的样本字典
            target_domain: 目标领域（可选）
            
        Returns:
            过滤后的样本字典，如果不通过则返回 None
        """
        # 1. 去重检查
        if self.is_duplicate(sample):
            return None
        
        # 2. 质量分数检查
        quality_score = self.calculate_quality_score(sample)
        if quality_score < self.min_quality_score:
            return None
        
        # 3. 相关性检查
        if target_domain and not self.check_relevance(sample, target_domain):
            return None
        
        # 4. 自定义规则检查
        if not self.apply_custom_rules(sample):
            return None
        
        # 5. PII 脱敏
        filtered_sample = sample.copy()
        for field in ["problem", "chain_of_thought", "solution"]:
            if field in filtered_sample:
                filtered_sample[field] = self.mask_pii(filtered_sample[field])
        
        # 添加质量分数
        filtered_sample["quality_score"] = quality_score
        
        return filtered_sample

    def filter_batch(
        self,
        samples: list[dict[str, Any]],
        target_domain: str = ""
    ) -> list[dict[str, Any]]:
        """
        批量过滤样本
        
        Args:
            samples: 样本列表
            target_domain: 目标领域（可选）
            
        Returns:
            过滤后的样本列表
        """
        filtered = []
        for sample in samples:
            result = self.filter_sample(sample, target_domain)
            if result is not None:
                filtered.append(result)
        return filtered
