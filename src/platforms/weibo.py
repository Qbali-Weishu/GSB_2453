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


class WeiboPlatform(BasePlatform):
    """
    微博平台处理器
    """
    
    platform_type = PlatformType.WEIBO
    
    # 从配置文件加载或使用默认配置
    _config = None
    
    @classmethod
    def _get_config(cls):
        if cls._config is None:
            cls._config = ConfigLoader.get_platform_config("微博")
            if cls._config is None:
                cls._config = {
                    "unique_identifiers": ["微博内容", "博文内容", "微博正文"],
                    "key_columns": {
                        "标题": ["微博内容", "博文内容", "内容", "微博正文"],
                        "发布时间": ["发布时间", "发布日期", "时间"],
                        "阅读量": ["阅读量", "阅读数", "阅读", "曝光量", "浏览量", "播放量"],
                        "点赞数": ["点赞数", "点赞", "赞数"],
                        "评论数": ["评论数", "评论", "评论量"],
                        "分享数": ["转发数", "分享数", "转发", "分享"],
                        "收藏数": ["收藏数", "收藏"],
                        "文章链接": ["微博链接", "链接", "博文链接", "链接地址", "URL"]
                    },
                    "url_patterns": [
                        "https://weibo.com/{user_id}/{weibo_id}",
                        "https://m.weibo.cn/detail/{weibo_id}"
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
        识别数据是否属于微博平台
        
        识别逻辑：
        1. 首先检查是否有微博特有的列名（unique_identifiers）
        2. 检查文件路径是否包含微博相关关键词
        """
        # 检查独特标识符 - 这是最可靠的识别方式
        for col in df.columns:
            normalized = self.normalize_column_name(col)
            for identifier in self.unique_identifiers:
                if self.normalize_column_name(identifier) == normalized:
                    return True
        
        # 检查文件名
        file_name = file_path.lower()
        weibo_file_keywords = ["weibo", "微博", "新浪微博", "微博数据"]
        for keyword in weibo_file_keywords:
            if keyword in file_name:
                return True
        
        return False
    
    def extract(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        从微博原始数据中抽取标准字段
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
            
            # 构建标准行（微博内容可能很长，只取前50个字符作为标题）
            content = self.safe_get_value(row, title_col, default="")
            title = str(content)[:50] + ("..." if len(str(content)) > 50 else "")
            
            standard_row = {
                "文章标题": title,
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
        
        Args:
            row: 行数据
            link_col: 链接列名
            
        Returns:
            str: 文章链接
        """
        # 首先尝试从原始数据中获取链接
        if link_col and link_col in row.index:
            link = row[link_col]
            if link and not pd.isna(link) and str(link).strip():
                return str(link).strip()
        
        # 尝试从其他可能的列中获取链接
        possible_link_columns = ["链接", "URL", "链接地址", "原文链接", "微博链接"]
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
                # 检查是否包含URL
                import re
                url_pattern = r'https?://[^\s<>"]+|www\.[^\s<>"]+'
                urls = re.findall(url_pattern, value_str)
                if urls:
                    return urls[0]
        
        return ""
    
    def generate_mock_data(self, count: int = 10) -> pd.DataFrame:
        """
        生成微博格式的模拟数据
        """
        # 微博常见的列名格式
        columns = [
            "微博内容", "发布时间", "阅读量", "点赞数", "评论数", "转发数", "收藏数"
        ]
        
        # 模拟微博内容
        weibo_contents = [
            "【重要通知】明天将发布新版本，敬请期待！#产品更新#",
            "周末学习分享：如何快速提升工作效率？分享给大家几个实用技巧。#职场#",
            "今天的会议收获满满，感谢各位同事的精彩分享！#团队协作#",
            "新功能上线测试中，欢迎大家提出宝贵意见！#产品反馈#",
            "数据分析：本月用户增长情况良好，感谢大家的努力！#数据报告#",
            "周末福利：免费电子书下载，先到先得！#福利#",
            "行业洞察：2024年值得关注的技术趋势#行业#",
            "用户故事：分享一位资深用户的使用心得#用户#",
            "产品迭代：本次更新修复了多个已知问题#更新#",
            "招聘启事：我们正在寻找优秀的你，快来加入我们吧！#招聘#"
        ]
        
        data = []
        base_time = datetime.now() - timedelta(days=14)
        
        for i in range(count):
            # 随机生成发布时间（微博更新更频繁）
            days_offset = random.randint(0, 14)
            hours_offset = random.randint(7, 23)
            minutes_offset = random.randint(0, 59)
            publish_time = base_time + timedelta(days=days_offset, hours=hours_offset, minutes=minutes_offset)
            
            # 随机生成相对时间格式（用于测试时间解析）
            relative_time_formats = [
                publish_time.strftime("%Y-%m-%d %H:%M"),
                f"{random.randint(1, 59)}分钟前",
                f"{random.randint(1, 23)}小时前",
                f"今天 {publish_time.hour}:{publish_time.minute:02d}",
                f"昨天 {publish_time.hour}:{publish_time.minute:02d}",
            ]
            publish_time_str = random.choice(relative_time_formats)
            
            # 随机生成各项数据（微博数据波动大）
            read_count = random.randint(1000, 100000)
            like_count = int(read_count * random.uniform(0.005, 0.03))
            comment_count = int(read_count * random.uniform(0.002, 0.015))
            share_count = int(read_count * random.uniform(0.003, 0.025))
            collect_count = int(read_count * random.uniform(0.001, 0.01))
            
            row = {
                "微博内容": random.choice(weibo_contents),
                "发布时间": publish_time_str,
                "阅读量": read_count,
                "点赞数": like_count,
                "评论数": comment_count,
                "转发数": share_count,
                "收藏数": collect_count
            }
            data.append(row)
        
        return pd.DataFrame(data, columns=columns)
