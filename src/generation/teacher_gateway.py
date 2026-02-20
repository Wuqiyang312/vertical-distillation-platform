"""
教师模型网关模块

该模块负责与大模型（教师模型）进行交互，支持：
- 本地 AI 服务调用
- 结构化数据生成
- 批量生成请求
- 错误处理和重试
"""

from __future__ import annotations

import json
import os
import time
from typing import Any

import requests

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # 如果没有安装 python-dotenv，跳过
    pass


class TeacherGateway:
    """
    教师模型网关类
    
    封装与大模型的交互逻辑，提供统一的调用接口。
    """
    
    def __init__(
        self, 
        model_name: str | None = None,
        api_base_url: str | None = None,
        api_token: str | None = None,
        timeout: int = 60,
        max_retries: int = 3
    ) -> None:
        """
        初始化教师模型网关
        
        Args:
            model_name: 模型名称，默认从环境变量 MODEL_NAME 读取
            api_base_url: API 服务地址，默认从环境变量 API_BASE_URL 读取
            api_token: API 认证令牌，默认从环境变量 API_TOKEN 读取
            timeout: 请求超时时间（秒）
            max_retries: 最大重试次数
        """
        self.model_name = model_name or os.getenv("MODEL_NAME", "qwen/qwen3-coder-30b")
        self.api_base_url = api_base_url or os.getenv("API_BASE_URL", "http://localhost:1234/api/v1/chat")
        self.api_token = api_token or os.getenv("API_TOKEN", "")
        self.timeout = timeout
        self.max_retries = max_retries

    def generate(
        self, 
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> str:
        """
        生成文本内容
        
        Args:
            prompt: 用户输入提示词
            system_prompt: 系统提示词（可选）
            temperature: 温度参数，控制生成的随机性
            max_tokens: 最大生成 token 数
            
        Returns:
            生成的文本内容
            
        Raises:
            RuntimeError: 当 API 调用失败时抛出
        """
        payload = {
            "model": self.model_name,
            "input": prompt,
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        
        if system_prompt:
            payload["system_prompt"] = system_prompt
            
        headers = {
            "Content-Type": "application/json"
        }
        
        if self.api_token:
            headers["Authorization"] = f"Bearer {self.api_token}"
        
        # 重试逻辑
        for attempt in range(self.max_retries):
            try:
                response = requests.post(
                    self.api_base_url,
                    json=payload,
                    headers=headers,
                    timeout=self.timeout
                )
                response.raise_for_status()
                
                result = response.json()
                # 根据不同的 API 响应格式提取内容
                if isinstance(result, dict):
                    if "output" in result:
                        return result["output"]
                    elif "response" in result:
                        return result["response"]
                    elif "text" in result:
                        return result["text"]
                    elif "content" in result:
                        return result["content"]
                
                return str(result)
                
            except requests.exceptions.RequestException as e:
                if attempt == self.max_retries - 1:
                    raise RuntimeError(f"Failed to call teacher model after {self.max_retries} attempts: {e}")
                # 等待后重试
                time.sleep(2 ** attempt)  # 指数退避
        
        # 所有重试都失败
        raise RuntimeError(f"Failed to call teacher model after {self.max_retries} attempts")
    
    def generate_structured(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.7
    ) -> dict[str, Any]:
        """
        生成结构化 JSON 数据
        
        Args:
            prompt: 用户输入提示词
            system_prompt: 系统提示词（可选）
            temperature: 温度参数
            
        Returns:
            解析后的 JSON 对象
            
        Raises:
            RuntimeError: 当生成的内容不是有效的 JSON 时抛出
        """
        # 在系统提示词中要求返回 JSON 格式
        json_system_prompt = (system_prompt or "") + "\n\n请以 JSON 格式返回结果。"
        
        response = self.generate(
            prompt=prompt,
            system_prompt=json_system_prompt,
            temperature=temperature
        )
        
        try:
            # 尝试提取 JSON 内容（处理代码块格式）
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.startswith("```"):
                response = response[3:]
            if response.endswith("```"):
                response = response[:-3]
            
            return json.loads(response.strip())
        except json.JSONDecodeError as e:
            raise RuntimeError(f"Failed to parse JSON response: {e}\nResponse: {response}")
    
    def generate_batch(
        self,
        prompts: list[str],
        system_prompt: str | None = None,
        temperature: float = 0.7
    ) -> list[str]:
        """
        批量生成文本内容
        
        Args:
            prompts: 提示词列表
            system_prompt: 系统提示词（可选）
            temperature: 温度参数
            
        Returns:
            生成的文本列表
        """
        results = []
        for prompt in prompts:
            result = self.generate(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=temperature
            )
            results.append(result)
        return results
