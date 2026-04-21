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


class ZhihuPlatform(BasePlatform):
    """
    知乎平台处理器
    """
    
    platform_type = PlatformType.ZHIHU
    
    def recognize(self, df: pd.DataFrame, file_path: str) -> bool:
        """
        识别数据是否属于知乎平台
        """
        if self._recognize_by_unique_identifiers(df):
            return True
        
        zhihu_file_keywords = ["zhihu", "知乎", "知乎专栏", "内容分析"]
        if self._recognize_by_filename(file_path, zhihu_file_keywords):
            return True
        
        return False
    
    def extract(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        从知乎原始数据中抽取标准字段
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
            
            article_link = self._extract_link(row, link_col, ["问题链接", "回答链接", "文章链接", "链接", "URL", "链接地址"])
            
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
        生成知乎格式的模拟数据（使用标准时间戳）
        """
        columns = [
            "标题", "发布时间", "浏览量", "赞同数", "评论数", "分享数", "收藏数", "喜欢数"
        ]
        
        article_titles = [
            "如何评价2024年的互联网行业？",
            "程序员如何保持学习的动力？",
            "有哪些值得推荐的数据分析工具？",
            "产品经理需要掌握哪些核心技能？",
            "如何提升自己的写作能力？",
            "运营岗位的发展前景如何？",
            "AI会取代哪些工作岗位？",
            "创业初期需要注意什么？",
            "如何制定个人职业发展规划？",
            "有哪些好书值得反复阅读？",
            "如何高效管理自己的时间？",
            "远程办公的优缺点有哪些？",
            "如何培养批判性思维？",
            "职场新人如何快速成长？",
            "如何保持工作与生活的平衡？"
        ]
        
        data = []
        base_time = datetime.now() - timedelta(days=60)
        
        for i in range(count):
            days_offset = random.randint(0, 60)
            hours_offset = random.randint(8, 23)
            minutes_offset = random.randint(0, 59)
            publish_time = base_time + timedelta(days=days_offset, hours=hours_offset, minutes=minutes_offset)
            
            publish_time_str = publish_time.strftime("%Y-%m-%d %H:%M:%S")
            
            read_count = random.randint(5000, 200000)
            like_count = int(read_count * random.uniform(0.02, 0.08))
            comment_count = int(read_count * random.uniform(0.005, 0.03))
            share_count = int(read_count * random.uniform(0.002, 0.02))
            collect_count = int(read_count * random.uniform(0.01, 0.05))
            favorite_count = int(read_count * random.uniform(0.005, 0.03))
            
            row = {
                "标题": random.choice(article_titles),
                "发布时间": publish_time_str,
                "浏览量": read_count,
                "赞同数": like_count,
                "评论数": comment_count,
                "分享数": share_count,
                "收藏数": collect_count,
                "喜欢数": favorite_count
            }
            data.append(row)
        
        return pd.DataFrame(data, columns=columns)
