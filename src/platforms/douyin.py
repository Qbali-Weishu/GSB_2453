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


class DouyinPlatform(BasePlatform):
    """
    抖音平台处理器
    """
    
    platform_type = PlatformType.DOUYIN
    
    def recognize(self, df: pd.DataFrame, file_path: str) -> bool:
        """
        识别数据是否属于抖音平台
        """
        if self._recognize_by_unique_identifiers(df):
            return True
        
        douyin_file_keywords = ["douyin", "抖音", "抖音视频", "抖音数据", "作品数据"]
        if self._recognize_by_filename(file_path, douyin_file_keywords):
            return True
        
        return False
    
    def extract(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        从抖音原始数据中抽取标准字段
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
            
            article_link = self._extract_link(row, link_col, ["视频链接", "作品链接", "链接", "URL", "链接地址"])
            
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
        生成抖音格式的模拟数据（使用标准时间戳）
        """
        columns = [
            "视频标题", "发布时间", "播放量", "点赞数", "评论数", "分享数", "收藏数", "完播率"
        ]
        
        article_titles = [
            "教你一招，30秒搞定这个难题",
            "这个技巧99%的人都不知道",
            "看完这个视频，你会回来感谢我",
            "建议收藏！错过就找不到了",
            "全程高能，一定要看到最后",
            "学会这个，你也能成大神",
            "干货满满，建议反复观看",
            "震惊！原来还可以这样操作",
            "必看系列：提升效率的10个技巧",
            "亲测有效！这个方法真的好用",
            "普通人如何逆袭？看完你就懂了",
            "这个功能你真的会用吗？",
            "手把手教你，小白也能学会",
            "避坑指南：这些错误千万别犯",
            "硬核科普：为什么会这样？"
        ]
        
        data = []
        base_time = datetime.now() - timedelta(days=30)
        
        for i in range(count):
            days_offset = random.randint(0, 30)
            hours_offset = random.randint(8, 22)
            minutes_offset = random.randint(0, 59)
            publish_time = base_time + timedelta(days=days_offset, hours=hours_offset, minutes=minutes_offset)
            
            publish_time_str = publish_time.strftime("%Y-%m-%d %H:%M:%S")
            
            read_count = random.randint(10000, 1000000)
            like_count = int(read_count * random.uniform(0.02, 0.08))
            comment_count = int(read_count * random.uniform(0.005, 0.025))
            share_count = int(read_count * random.uniform(0.003, 0.02))
            collect_count = int(read_count * random.uniform(0.008, 0.04))
            completion_rate = round(random.uniform(0.2, 0.8), 2)
            
            row = {
                "视频标题": random.choice(article_titles),
                "发布时间": publish_time_str,
                "播放量": read_count,
                "点赞数": like_count,
                "评论数": comment_count,
                "分享数": share_count,
                "收藏数": collect_count,
                "完播率": completion_rate
            }
            data.append(row)
        
        return pd.DataFrame(data, columns=columns)
