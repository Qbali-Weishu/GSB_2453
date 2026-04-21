import os
import sys
import pandas as pd
import random
from datetime import datetime, timedelta
from typing import Optional

current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.dirname(current_dir)
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

from platforms.base import BasePlatform, PlatformType
from utils.time_parser import TimeParser


class ToutiaoPlatform(BasePlatform):
    """
    今日头条平台处理器
    """
    
    platform_type = PlatformType.TOUTIAO
    
    def recognize(self, df: pd.DataFrame, file_path: str) -> bool:
        """
        识别数据是否属于今日头条平台
        """
        if self._recognize_by_unique_identifiers(df):
            return True
        
        toutiao_file_keywords = ["toutiao", "今日头条", "头条", "头条号", "头条数据"]
        if self._recognize_by_filename(file_path, toutiao_file_keywords):
            return True
        
        return False
    
    def extract(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        从今日头条原始数据中抽取标准字段
        """
        title_col = self.find_column(df, self.key_columns.get("标题", []))
        publish_time_col = self.find_column(df, self.key_columns.get("发布时间", []))
        read_count_col = self.find_column(df, self.key_columns.get("阅读量", []))
        like_count_col = self.find_column(df, self.key_columns.get("点赞数", []))
        comment_count_col = self.find_column(df, self.key_columns.get("评论数", []))
        share_count_col = self.find_column(df, self.key_columns.get("分享数", []))
        collect_count_col = self.find_column(df, self.key_columns.get("收藏数", []))
        link_col = self.find_column(df, self.key_columns.get("文章链接", []))
        
        result = []
        
        for _, row in df.iterrows():
            publish_time_str = self.safe_get_value(row, publish_time_col, default="")
            publish_time_dt, time_parsed = TimeParser.parse_with_fallback(str(publish_time_str))
            publish_time = TimeParser.format(publish_time_dt)
            time_parse_status = "成功" if time_parsed else "失败"
            
            article_link = self._extract_link(row, link_col, ["作品链接", "文章链接", "链接", "URL", "链接地址"])
            
            standard_row = {
                "文章标题": self.safe_get_value(row, title_col, default=""),
                "发布时间": publish_time,
                "时间解析状态": time_parse_status,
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
    
    def generate_mock_data(self, count: int = 10) -> pd.DataFrame:
        """
        生成今日头条格式的模拟数据（使用标准时间戳）
        """
        columns = [
            "作品标题", "发布时间", "播放量", "点赞数", "评论数", "分享数", "收藏数", "推荐量"
        ]
        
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
            days_offset = random.randint(0, 30)
            hours_offset = random.randint(6, 22)
            minutes_offset = random.randint(0, 59)
            publish_time = base_time + timedelta(days=days_offset, hours=hours_offset, minutes=minutes_offset)
            
            publish_time_str = publish_time.strftime("%Y-%m-%d %H:%M:%S")
            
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
