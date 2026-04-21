import os
import sys
import pandas as pd
from typing import Optional, List, Type

# 确保可以导入同级和上级模块
src_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

from platforms.base import BasePlatform, PlatformType
from platforms.wechat import WeChatPlatform
from platforms.zhihu import ZhihuPlatform
from platforms.weibo import WeiboPlatform
from platforms.toutiao import ToutiaoPlatform
from platforms.xiaohongshu import XiaohongshuPlatform
from platforms.douyin import DouyinPlatform


class PlatformRecognizer:
    """
    平台识别器
    负责根据文件内容和路径识别平台类型
    """
    
    # 所有支持的平台处理器类
    platform_handlers: List[Type[BasePlatform]] = [
        WeChatPlatform,
        ZhihuPlatform,
        WeiboPlatform,
        ToutiaoPlatform,
        XiaohongshuPlatform,
        DouyinPlatform
    ]
    
    @classmethod
    def recognize_file(cls, file_path: str) -> Optional[BasePlatform]:
        """
        识别文件属于哪个平台
        
        Args:
            file_path: 文件路径
            
        Returns:
            Optional[BasePlatform]: 对应的平台处理器实例，如果无法识别则返回None
        """
        # 检查文件是否存在
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        # 读取文件内容
        df = cls._read_file(file_path)
        
        # 遍历所有平台处理器，尝试识别
        for handler_class in cls.platform_handlers:
            handler = handler_class()
            if handler.recognize(df, file_path):
                return handler
        
        # 无法识别平台
        return None
    
    @classmethod
    def _read_file(cls, file_path: str) -> pd.DataFrame:
        """
        读取文件为数据框
        
        Args:
            file_path: 文件路径
            
        Returns:
            pd.DataFrame: 数据框
        """
        file_ext = os.path.splitext(file_path)[1].lower()
        
        if file_ext == '.csv':
            # 尝试不同的编码和分隔符
            try:
                return pd.read_csv(file_path, encoding='utf-8')
            except UnicodeDecodeError:
                return pd.read_csv(file_path, encoding='gbk')
            except:
                try:
                    return pd.read_csv(file_path, sep='\t', encoding='utf-8')
                except:
                    return pd.read_csv(file_path, sep='\t', encoding='gbk')
        
        elif file_ext in ['.xlsx', '.xls']:
            return pd.read_excel(file_path)
        
        else:
            raise ValueError(f"不支持的文件格式: {file_ext}")
    
    @classmethod
    def get_supported_platforms(cls) -> List[str]:
        """
        获取所有支持的平台名称
        
        Returns:
            List[str]: 平台名称列表
        """
        return [handler.platform_type.value for handler in cls.platform_handlers]
    
    @classmethod
    def get_platform_handler(cls, platform_name: str) -> Optional[Type[BasePlatform]]:
        """
        根据平台名称获取对应的处理器类
        
        Args:
            platform_name: 平台名称
            
        Returns:
            Optional[Type[BasePlatform]]: 处理器类，如果不存在则返回None
        """
        for handler_class in cls.platform_handlers:
            if handler_class.platform_type.value == platform_name:
                return handler_class
        
        # 尝试模糊匹配
        normalized_name = platform_name.lower().replace(' ', '')
        for handler_class in cls.platform_handlers:
            handler_value = handler_class.platform_type.value.lower().replace(' ', '')
            if normalized_name in handler_value or handler_value in normalized_name:
                return handler_class
        
        return None
