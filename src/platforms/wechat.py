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


class WeChatPlatform(BasePlatform):
    """
    微信公众号平台处理器
    """
    
    platform_type = PlatformType.WECHAT
    
    def recognize(self, df: pd.DataFrame, file_path: str) -> bool:
        """
        识别数据是否属于微信公众号平台
        """
        if self._recognize_by_unique_identifiers(df):
            return True
        
        wechat_file_keywords = ["wechat", "微信", "公众号", "公众平台", "图文分析"]
        if self._recognize_by_filename(file_path, wechat_file_keywords):
            return True
        
        return False
    
    def extract(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        从微信公众号原始数据中抽取标准字段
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
            
            article_link = self._extract_link(row, link_col, ["原文链接", "文章链接", "链接", "URL", "链接地址"])
            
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
        生成微信公众号格式的模拟数据（使用标准时间戳）
        """
        columns = [
            "标题", "发布时间", "阅读量", "点赞数", "在看数", "留言数", "分享数", "收藏数"
        ]
        
        article_titles = [
            "2024年最新行业分析报告",
            "如何提升用户体验的10个技巧",
            "产品经理必须掌握的5个工具",
            "数据分析入门到精通",
            "运营实战：如何从0到1做活动",
            "用户增长的核心策略",
            "内容创作的黄金法则",
            "社群运营的方法论",
            "直播带货的成功案例",
            "私域流量的玩法总结",
            "AI技术在营销中的应用",
            "短视频运营的技巧",
            "品牌建设的关键步骤",
            "客户服务的最佳实践",
            "团队管理的艺术"
        ]
        
        data = []
        base_time = datetime.now() - timedelta(days=30)
        
        for i in range(count):
            days_offset = random.randint(0, 30)
            hours_offset = random.randint(9, 21)
            minutes_offset = random.randint(0, 59)
            publish_time = base_time + timedelta(days=days_offset, hours=hours_offset, minutes=minutes_offset)
            
            publish_time_str = publish_time.strftime("%Y-%m-%d %H:%M:%S")
            
            read_count = random.randint(1000, 50000)
            like_count = int(read_count * random.uniform(0.01, 0.05))
            watch_count = int(read_count * random.uniform(0.005, 0.03))
            comment_count = int(read_count * random.uniform(0.002, 0.02))
            share_count = int(read_count * random.uniform(0.003, 0.04))
            collect_count = int(read_count * random.uniform(0.005, 0.03))
            
            row = {
                "标题": random.choice(article_titles),
                "发布时间": publish_time_str,
                "阅读量": read_count,
                "点赞数": like_count,
                "在看数": watch_count,
                "留言数": comment_count,
                "分享数": share_count,
                "收藏数": collect_count
            }
            data.append(row)
        
        return pd.DataFrame(data, columns=columns)
