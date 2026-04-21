import os
import re
import pandas as pd
from abc import ABC, abstractmethod
from enum import Enum
from typing import Dict, List, Any, Optional


class PlatformType(Enum):
    WECHAT = "微信公众号"
    ZHIHU = "知乎"
    WEIBO = "微博"
    TOUTIAO = "今日头条"
    XIAOHONGSHU = "小红书"
    DOUYIN = "抖音"
    UNKNOWN = "未知平台"


class BasePlatform(ABC):
    """
    平台处理器基类
    定义所有平台处理器需要实现的接口
    """
    
    # 平台类型，需要在子类中设置
    platform_type: PlatformType = PlatformType.UNKNOWN
    
    # 平台配置（从配置文件加载）
    _config: Optional[Dict] = None
    
    # 平台识别的关键列名，用于自动识别平台来源
    # 格式: {列名: 可能的列名变体列表}
    key_columns: Dict[str, List[str]] = {}
    
    # 标准输出列名
    standard_columns: List[str] = [
        "文章标题",
        "发布时间",
        "时间解析状态",
        "阅读量",
        "点赞数",
        "评论数",
        "分享数",
        "收藏数",
        "平台来源",
        "文章链接"
    ]
    
    @classmethod
    def _get_config(cls) -> Dict:
        """
        获取平台配置（从配置文件加载，子类可重写）
        """
        if cls._config is None:
            # 延迟导入避免循环依赖
            from utils.config_loader import ConfigLoader
            cls._config = ConfigLoader.get_platform_config(cls.platform_type.value)
            if cls._config is None:
                cls._config = {}
        return cls._config
    
    @property
    def key_columns(self) -> Dict[str, List[str]]:
        config = self._get_config()
        return config.get("key_columns", {})
    
    @property
    def unique_identifiers(self) -> List[str]:
        config = self._get_config()
        return config.get("unique_identifiers", [])
    
    @property
    def url_patterns(self) -> List[str]:
        config = self._get_config()
        return config.get("url_patterns", [])
    
    @property
    def file_keywords(self) -> List[str]:
        config = self._get_config()
        return config.get("file_keywords", [])
    
    @abstractmethod
    def recognize(self, df: pd.DataFrame, file_path: str) -> bool:
        """
        识别数据是否属于当前平台
        
        Args:
            df: 数据框
            file_path: 文件路径
            
        Returns:
            bool: 是否识别成功
        """
        pass
    
    @abstractmethod
    def extract(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        从原始数据中抽取标准字段
        
        Args:
            df: 原始数据框
            
        Returns:
            pd.DataFrame: 标准格式的数据框
        """
        pass
    
    def normalize_column_name(self, col: str) -> str:
        """
        标准化列名，去除空格和特殊字符
        
        Args:
            col: 原始列名
            
        Returns:
            str: 标准化后的列名
        """
        return str(col).strip().lower().replace(' ', '').replace('_', '').replace('-', '')
    
    def find_column(self, df: pd.DataFrame, possible_names: List[str]) -> Optional[str]:
        """
        在数据框中查找匹配的列名
        
        Args:
            df: 数据框
            possible_names: 可能的列名列表
            
        Returns:
            Optional[str]: 找到的列名，未找到返回None
        """
        normalized_possible = [self.normalize_column_name(name) for name in possible_names]
        
        for col in df.columns:
            normalized_col = self.normalize_column_name(col)
            if normalized_col in normalized_possible:
                return col
        
        return None
    
    def safe_get_value(self, row: pd.Series, col_name: Optional[str], default: Any = 0) -> Any:
        """
        安全获取行中的值，处理空值和异常
        
        Args:
            row: 行数据
            col_name: 列名
            default: 默认值
            
        Returns:
            Any: 获取到的值或默认值
        """
        if col_name is None or col_name not in row.index:
            return default
        
        value = row[col_name]
        
        # 处理空值
        if pd.isna(value) or value == '' or value is None:
            return default
        
        # 处理数值类型
        if isinstance(default, (int, float)):
            try:
                return int(value) if isinstance(default, int) else float(value)
            except (ValueError, TypeError):
                return default
        
        return value
    
    def _extract_link(self, row: pd.Series, link_col: Optional[str], 
                      possible_link_columns: Optional[List[str]] = None) -> str:
        """
        提取文章链接（基类通用实现）
        
        Args:
            row: 行数据
            link_col: 链接列名
            possible_link_columns: 可能的链接列名列表（可选）
            
        Returns:
            str: 文章链接
        """
        # 首先尝试从原始数据中获取链接
        if link_col and link_col in row.index:
            link = row[link_col]
            if link and not pd.isna(link) and str(link).strip():
                return str(link).strip()
        
        # 尝试从其他可能的列中获取链接
        if possible_link_columns is None:
            possible_link_columns = ["链接", "URL", "链接地址", "原文链接", "文章链接"]
        
        for col in possible_link_columns:
            if col in row.index:
                link = row[col]
                if link and not pd.isna(link) and str(link).strip():
                    return str(link).strip()
        
        # 如果没有找到链接，尝试从行数据中查找URL格式的字符串
        url_pattern = r'https?://[^\s<>"]+|www\.[^\s<>"]+'
        for col in row.index:
            value = row[col]
            if value and not pd.isna(value):
                value_str = str(value)
                urls = re.findall(url_pattern, value_str)
                if urls:
                    return urls[0]
        
        return ""
    
    def _recognize_by_unique_identifiers(self, df: pd.DataFrame) -> bool:
        """
        通过独特标识符识别平台（基类通用实现）
        
        Args:
            df: 数据框
            
        Returns:
            bool: 是否识别成功
        """
        for col in df.columns:
            normalized = self.normalize_column_name(col)
            for identifier in self.unique_identifiers:
                if self.normalize_column_name(identifier) == normalized:
                    return True
        return False
    
    def _recognize_by_filename(self, file_path: str, keywords: List[str]) -> bool:
        """
        通过文件名识别平台（基类通用实现）
        
        Args:
            file_path: 文件路径
            keywords: 平台相关关键词
            
        Returns:
            bool: 是否识别成功
        """
        file_name = file_path.lower()
        for keyword in keywords:
            if keyword in file_name:
                return True
        return False
    
    def generate_mock_data(self, count: int = 10) -> pd.DataFrame:
        """
        生成该平台的模拟数据
        子类应该重写此方法以生成符合平台格式的模拟数据
        
        Args:
            count: 生成的数据条数
            
        Returns:
            pd.DataFrame: 模拟数据
        """
        raise NotImplementedError("子类必须实现 generate_mock_data 方法")
