import os
import sys
import pandas as pd
import random
from datetime import datetime, timedelta
from typing import Optional

# 确保可以导入同级模块
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.dirname(current_dir)
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

from platforms.base import BasePlatform, PlatformType
from utils.time_parser import TimeParser
from utils.config_loader import ConfigLoader


class ToutiaoPlatform(BasePlatform):
    """
    今日头条平台处理器
    """
    
    platform_type = PlatformType.TOUTIAO
    
    _config = None
    
    @classmethod
    def _get_config(cls):
        if cls._config is None:
            cls._config = ConfigLoader.get_platform_config("今日头条")
            if cls._config is None:
                cls._config = {
                    "unique_identifiers": ["推荐量", "阅读完成率", "完读率"],
                    "key_columns": {
                        "标题": ["标题", "文章标题", "内容标题", "作品标题"],
                        "发布时间": ["发布时间", "发布日期", "时间", "发表时间"],
                        "阅读量": ["阅读量", "阅读", "阅读数", "播放量", "播放"],
                        "点赞数": ["点赞数", "点赞", "赞数"],
                        "评论数": ["评论数", "评论", "评论量"],
                        "分享数": ["分享数", "分享", "转发数", "转发"],
                        "收藏数": ["收藏数", "收藏"],
                        "文章链接": ["文章链接", "链接", "作品链接", "URL"]
                    },
                    "url_patterns": [
                        "https://www.toutiao.com/article/{article_id}/"
                    ]
                }
        return cls._config
    
    @property
    def key_columns(self):
        config = self._get_config()
        return config.get("key_columns", {})
    
    @property
    def unique_identifiers(self):
        config = self._get_config()
        return config.get("unique_identifiers", [])
    
    @property
    def url_patterns(self):
        config = self._get_config()
        return config.get("url_patterns", [])
    
    def recognize(self, df: pd.DataFrame, file_path: str) -> bool:
        """
        识别数据是否属于今日头条平台
        
        识别逻辑：
        1. 首先检查是否有今日头条特有的列名（unique_identifiers）
        2. 检查文件路径是否包含今日头条相关关键词
        """
        # 检查独特标识符 - 这是最可靠的识别方式
        for col in df.columns:
            normalized = self.normalize_column_name(col)
            for identifier in self.unique_identifiers:
                if self.normalize_column_name(identifier) == normalized:
                    return True
        
        # 检查文件名
        file_name = file_path.lower()
        toutiao_file_keywords = ["toutiao", "今日头条", "头条", "头条号", "头条数据"]
        for keyword in toutiao_file_keywords:
            if keyword in file_name:
                return True
        
        return False
    
    def extract(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        从今日头条原始数据中抽取标准字段
        """
        # 查找各列的实际列名
        title_col = self.find_column(df, self.key_columns.get("标题", []))
        publish_time_col = self.find_column(df, self.key_columns.get("发布时间", []))
        read_count_col = self.find_column(df, self.key_columns.get("阅读量", []))
        like_count_col = self.find_column(df, self.key_columns.get("点赞数", []))
        comment_count_col = self.find_column(df, self.key_columns.get("评论数", []))
        share_count_col = self.find_column(df, self.key_columns.get("分享数", []))
        collect_count_col = self.find_column(df, self.key_columns.get("收藏数", []))
        link_col = self.find_column(df, self.key_columns.get("文章链接", []))
        
        # 构建标准数据框
        result = []
        
        for _, row in df.iterrows():
            # 提取发布时间 - 使用TimeParser正确解析
            publish_time_str = self.safe_get_value(row, publish_time_col, default="")
            publish_time_dt = TimeParser.parse(str(publish_time_str))
            publish_time = TimeParser.format(publish_time_dt) if publish_time_dt else ""
            
            # 提取文章链接
            article_link = self._extract_link(row, link_col)
            
            # 构建标准行
            standard_row = {
                "文章标题": self.safe_get_value(row, title_col, default=""),
                "发布时间": publish_time,
                "阅读量": self.safe_get_value(row, read_count_col, default=0),
                "点赞数": self.safe_get_value(row, like_count_col, default=0),
                "评论数": self.safe_get_value(row, comment_count_col, default=0),
                "分享数": self.safe_get_value(row, share_count_col, default=0),
                "收藏数": self.safe_get_value(row, collect_count_col, default=0),
                "平台来源": self.platform_type.value,
                "文章链接": article_link
            }
            result.append(standard_row)
        
        return pd.DataFrame(result, columns=self.standard_columns)
    
    def _extract_link(self, row: pd.Series, link_col: Optional[str]) -> str:
        """
        提取文章链接
        """
        # 首先尝试从原始数据中获取链接
        if link_col and link_col in row.index:
            link = row[link_col]
            if link and not pd.isna(link) and str(link).strip():
                return str(link).strip()
        
        # 尝试从其他可能的列中获取链接
        possible_link_columns = ["链接", "URL", "链接地址", "文章链接", "作品链接"]
        for col in possible_link_columns:
            if col in row.index:
                link = row[col]
                if link and not pd.isna(link) and str(link).strip():
                    return str(link).strip()
        
        # 如果没有找到链接，尝试从行数据中查找URL格式的字符串
        for col in row.index:
            value = row[col]
            if value and not pd.isna(value):
                value_str = str(value)
                import re
                url_pattern = r'https?://[^\s<>"]+|www\.[^\s<>"]+'
                urls = re.findall(url_pattern, value_str)
                if urls:
                    return urls[0]
        
        return ""
    
    def generate_mock_data(self, count: int = 10) -> pd.DataFrame:
        """
        生成今日头条格式的模拟数据
        """
        # 今日头条常见的列名格式
        columns = [
            "作品标题", "发布时间", "播放量", "点赞数", "评论数", "分享数", "收藏数", "推荐量"
        ]
        
        # 模拟文章标题（今日头条风格）
        article_titles = [
            "2024年最值得关注的10大技术趋势",
            "揭秘：程序员如何年薪百万？",
            "震惊！这个功能竟然隐藏了这么久",
            "干货收藏：30个提升效率的实用技巧",
            "深度解析：AI时代的职业发展方向",
            "必看：职场新人必须知道的5个真相",
            "独家：行业大佬分享成功秘诀",
            "科普：为什么越来越多人选择远程办公？",
            "分析：2024年创业方向有哪些？",
            "实用：如何在30天内掌握一门新技能？",
            "揭秘：互联网大厂的工作日常",
            "干货：产品经理必备的10个工具",
            "深度：数据分析师的成长之路",
            "独家：运营高手的工作方法论",
            "科普：AI技术在日常生活中的应用"
        ]
        
        data = []
        base_time = datetime.now() - timedelta(days=30)
        
        for i in range(count):
            # 随机生成发布时间
            days_offset = random.randint(0, 30)
            hours_offset = random.randint(6, 22)
            minutes_offset = random.randint(0, 59)
            publish_time = base_time + timedelta(days=days_offset, hours=hours_offset, minutes=minutes_offset)
            
            # 随机生成相对时间格式（用于测试时间解析）
            relative_time_formats = [
                publish_time.strftime("%Y-%m-%d %H:%M:%S"),
                f"{random.randint(1, 59)}分钟前",
                f"{random.randint(1, 23)}小时前",
                f"{random.randint(1, 7)}天前",
            ]
            publish_time_str = random.choice(relative_time_formats)
            
            # 随机生成各项数据（今日头条数据通常较大）
            read_count = random.randint(10000, 500000)
            recommend_count = int(read_count * random.uniform(5, 20))
            like_count = int(read_count * random.uniform(0.01, 0.05))
            comment_count = int(read_count * random.uniform(0.003, 0.02))
            share_count = int(read_count * random.uniform(0.002, 0.015))
            collect_count = int(read_count * random.uniform(0.005, 0.03))
            
            row = {
                "作品标题": random.choice(article_titles),
                "发布时间": publish_time_str,
                "播放量": read_count,
                "点赞数": like_count,
                "评论数": comment_count,
                "分享数": share_count,
                "收藏数": collect_count,
                "推荐量": recommend_count
            }
            data.append(row)
        
        return pd.DataFrame(data, columns=columns)
