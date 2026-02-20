"""
能力配置中心模块

该模块负责管理和验证能力配置，包括：
- 能力注册与查询
- 输入输出数据验证
- 评估阈值校验
- 配置文件加载
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import json

import yaml
from jsonschema import Draft7Validator, validate


# 能力配置文件的 JSON Schema 定义
CONFIG_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["capabilities"],
    "properties": {
        "capabilities": {
            "type": "array",
            "items": {
                "type": "object",
                "required": [
                    "id",
                    "name",
                    "description",
                    "domain",
                    "enabled",
                    "input_schema",
                    "output_schema",
                    "evaluation_thresholds",
                ],
                "properties": {
                    "id": {"type": "string"},
                    "name": {"type": "string"},
                    "description": {"type": "string"},
                    "domain": {"type": "string"},
                    "enabled": {"type": "boolean"},
                    "input_schema": {"type": "string"},
                    "output_schema": {"type": "string"},
                    "evaluation_thresholds": {
                        "type": "object",
                        "additionalProperties": {
                            "type": "object",
                            "properties": {
                                "min": {"type": "number"},
                                "max": {"type": "number"},
                            },
                            "additionalProperties": False,
                            "anyOf": [
                                {"required": ["min"]},
                                {"required": ["max"]},
                            ],
                        },
                    },
                },
                "additionalProperties": False,
            },
        }
    },
    "additionalProperties": False,
}


@dataclass(frozen=True)
class EvaluationThreshold:
    """
    评估阈值类
    
    用于定义能力评估的阈值范围，支持最小值和最大值约束。
    
    Attributes:
        min: 最小阈值（可选）
        max: 最大阈值（可选）
    """
    min: float | None = None
    max: float | None = None

    def validate(self, value: float, metric: str) -> None:
        """
        验证指标值是否在阈值范围内
        
        Args:
            value: 待验证的指标值
            metric: 指标名称
            
        Raises:
            ValueError: 当指标值超出阈值范围时抛出
        """
        if self.min is not None and value < self.min:
            raise ValueError(
                f"Metric '{metric}' below min threshold: {value} < {self.min}"
            )
        if self.max is not None and value > self.max:
            raise ValueError(
                f"Metric '{metric}' above max threshold: {value} > {self.max}"
            )


@dataclass(frozen=True)
class CapabilityProfile:
    """
    能力配置描述类
    
    定义一个垂直能力的完整配置信息。
    
    Attributes:
        id: 能力唯一标识
        name: 能力名称
        description: 能力描述
        domain: 适用领域
        enabled: 是否启用
        input_schema: 输入数据的 JSON Schema
        output_schema: 输出数据的 JSON Schema
        evaluation_thresholds: 评估阈值字典，键为指标名称，值为阈值对象
    """
    id: str
    name: str
    description: str
    domain: str
    enabled: bool
    input_schema: dict[str, Any]
    output_schema: dict[str, Any]
    evaluation_thresholds: dict[str, EvaluationThreshold]


class CapabilityRegistry:
    """
    能力注册中心
    
    管理所有已注册的能力配置，提供注册、查询、验证等功能。
    """
    
    def __init__(self) -> None:
        """初始化能力注册中心"""
        self._profiles: dict[str, CapabilityProfile] = {}

    def register(self, profile: CapabilityProfile) -> None:
        """
        注册一个能力配置
        
        Args:
            profile: 要注册的能力配置对象
            
        Raises:
            ValueError: 当能力 ID 已存在时抛出
        """
        if profile.id in self._profiles:
            raise ValueError(f"Capability '{profile.id}' already registered")
        self._profiles[profile.id] = profile

    def get(self, capability_id: str) -> CapabilityProfile:
        """
        获取指定的能力配置
        
        Args:
            capability_id: 能力 ID
            
        Returns:
            对应的能力配置对象
            
        Raises:
            KeyError: 当能力 ID 不存在时抛出
        """
        if capability_id not in self._profiles:
            raise KeyError(f"Capability '{capability_id}' not found")
        return self._profiles[capability_id]

    def list_ids(self) -> list[str]:
        """
        列出所有已注册的能力 ID
        
        Returns:
            按字母顺序排序的能力 ID 列表
        """
        return sorted(self._profiles.keys())

    def validate_sample(self, capability_id: str, sample: dict[str, Any], io: str) -> None:
        """
        验证样本数据是否符合能力的输入/输出 Schema
        
        Args:
            capability_id: 能力 ID
            sample: 待验证的样本数据
            io: 'input' 或 'output'，指定验证输入还是输出
            
        Raises:
            ValueError: 当 io 参数不是 'input' 或 'output' 时抛出
            jsonschema.ValidationError: 当样本不符合 Schema 时抛出
        """
        profile = self.get(capability_id)
        if io == "input":
            schema = profile.input_schema
        elif io == "output":
            schema = profile.output_schema
        else:
            raise ValueError("io must be 'input' or 'output'")
        validate(instance=sample, schema=schema)

    def validate_thresholds(self, capability_id: str, metrics: dict[str, float]) -> None:
        """
        验证评估指标是否在阈值范围内
        
        Args:
            capability_id: 能力 ID
            metrics: 指标字典，键为指标名称，值为指标值
            
        Raises:
            ValueError: 当指标缺失或超出阈值范围时抛出
        """
        profile = self.get(capability_id)
        for metric, threshold in profile.evaluation_thresholds.items():
            if metric not in metrics:
                raise ValueError(f"Missing metric '{metric}'")
            threshold.validate(metrics[metric], metric)

    def load_from_yaml(self, config_path: str | Path) -> None:
        """
        从 YAML 配置文件加载能力配置
        
        Args:
            config_path: 配置文件路径
            
        Raises:
            jsonschema.ValidationError: 当配置文件格式不符合 Schema 时抛出
        """
        config_path = Path(config_path)
        with config_path.open("r", encoding="utf-8") as handle:
            raw_config = yaml.safe_load(handle)
        Draft7Validator(CONFIG_SCHEMA).validate(raw_config)

        base_dir = config_path.parent
        for item in raw_config["capabilities"]:
            input_schema = self._load_schema(base_dir / item["input_schema"])
            output_schema = self._load_schema(base_dir / item["output_schema"])
            thresholds = {
                metric: EvaluationThreshold(
                    min=value.get("min"),
                    max=value.get("max"),
                )
                for metric, value in item["evaluation_thresholds"].items()
            }
            profile = CapabilityProfile(
                id=item["id"],
                name=item["name"],
                description=item["description"],
                domain=item["domain"],
                enabled=item["enabled"],
                input_schema=input_schema,
                output_schema=output_schema,
                evaluation_thresholds=thresholds,
            )
            self.register(profile)

    @staticmethod
    def _load_schema(schema_path: Path) -> dict[str, Any]:
        """
        加载 JSON Schema 文件
        
        Args:
            schema_path: Schema 文件路径
            
        Returns:
            解析后的 Schema 字典
        """
        with schema_path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
