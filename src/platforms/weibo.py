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


class WeiboPlatform(BasePlatform):
    """
    微博平台处理器
    """
    
    platform_type = PlatformType.WEIBO
    
    def recognize(self, df: pd.DataFrame, file_path: str) -> bool:
        """
        识别数据是否属于微博平台
        """
        if self._recognize_by_unique_identifiers(df):
            return True
        
        weibo_file_keywords = ["weibo", "微博", "新浪微博", "微博数据"]
        if self._recognize_by_filename(file_path, weibo_file_keywords):
            return True
        
        return False
    
    def extract(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        从微博原始数据中抽取标准字段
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
            
            article_link = self._extract_link(row, link_col, ["微博链接", "博文链接", "链接", "URL", "链接地址"])
            
            content = self.safe_get_value(row, title_col, default="")
            title = str(content)[:50] + ("..." if len(str(content)) > 50 else "")
            
            standard_row = {
                "文章标题": title,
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
        生成微博格式的模拟数据（使用标准时间戳）
        """
        columns = [
            "微博内容", "发布时间", "阅读量", "点赞数", "评论数", "转发数", "收藏数"
        ]
        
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
            days_offset = random.randint(0, 14)
            hours_offset = random.randint(7, 23)
            minutes_offset = random.randint(0, 59)
            publish_time = base_time + timedelta(days=days_offset, hours=hours_offset, minutes=minutes_offset)
            
            publish_time_str = publish_time.strftime("%Y-%m-%d %H:%M:%S")
            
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
