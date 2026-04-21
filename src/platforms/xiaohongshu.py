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


class XiaohongshuPlatform(BasePlatform):
    """
    小红书平台处理器
    """
    
    platform_type = PlatformType.XIAOHONGSHU
    
    def recognize(self, df: pd.DataFrame, file_path: str) -> bool:
        """
        识别数据是否属于小红书平台
        """
        if self._recognize_by_unique_identifiers(df):
            return True
        
        xhs_file_keywords = ["xiaohongshu", "xhs", "小红书", "笔记", "小红书数据"]
        if self._recognize_by_filename(file_path, xhs_file_keywords):
            return True
        
        return False
    
    def extract(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        从小红书原始数据中抽取标准字段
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
            
            article_link = self._extract_link(row, link_col, ["笔记链接", "作品链接", "链接", "URL", "链接地址"])
            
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
        生成小红书格式的模拟数据（使用标准时间戳）
        """
        columns = [
            "笔记标题", "发布时间", "浏览量", "点赞数", "评论数", "分享数", "收藏数", "互动量"
        ]
        
        article_titles = [
            "超实用！5个提升生活品质的小技巧",
            "好物分享：这款产品真的太香了",
            "干货收藏：新手入门必看指南",
            "探店日记：发现一家宝藏小店",
            "穿搭分享：春天这样穿太美了",
            "护肤心得：我的日常护肤流程",
            "美食教程：零失败的家常菜做法",
            "旅行攻略：这个地方一定要去",
            "职场干货：新人如何快速成长",
            "健身打卡：坚持30天的变化",
            "家居改造：小户型也能有大空间",
            "美妆教程：日常妆容分享",
            "书单推荐：这几本书值得反复阅读",
            "数码好物：提升效率的必备工具",
            "生活感悟：关于成长的一些思考"
        ]
        
        data = []
        base_time = datetime.now() - timedelta(days=60)
        
        for i in range(count):
            days_offset = random.randint(0, 60)
            hours_offset = random.randint(10, 22)
            minutes_offset = random.randint(0, 59)
            publish_time = base_time + timedelta(days=days_offset, hours=hours_offset, minutes=minutes_offset)
            
            publish_time_str = publish_time.strftime("%Y-%m-%d %H:%M:%S")
            
            read_count = random.randint(5000, 150000)
            like_count = int(read_count * random.uniform(0.03, 0.1))
            comment_count = int(read_count * random.uniform(0.008, 0.03))
            share_count = int(read_count * random.uniform(0.01, 0.05))
            collect_count = int(read_count * random.uniform(0.02, 0.08))
            interaction_count = like_count + comment_count + share_count + collect_count
            
            row = {
                "笔记标题": random.choice(article_titles),
                "发布时间": publish_time_str,
                "浏览量": read_count,
                "点赞数": like_count,
                "评论数": comment_count,
                "分享数": share_count,
                "收藏数": collect_count,
                "互动量": interaction_count
            }
            data.append(row)
        
        return pd.DataFrame(data, columns=columns)
