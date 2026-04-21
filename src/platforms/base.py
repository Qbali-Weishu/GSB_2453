import os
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
    
    # 平台识别的关键列名，用于自动识别平台来源
    # 格式: {列名: 可能的列名变体列表}
    key_columns: Dict[str, List[str]] = {}
    
    # 标准输出列名
    standard_columns: List[str] = [
        "文章标题",
        "发布时间",
        "阅读量",
        "点赞数",
        "评论数",
        "分享数",
        "收藏数",
        "平台来源",
        "文章链接"
    ]
    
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
