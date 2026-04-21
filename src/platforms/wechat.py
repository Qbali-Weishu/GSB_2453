import pandas as pd
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any
from .base import BasePlatform, PlatformType


class WeChatPlatform(BasePlatform):
    """
    微信公众号平台处理器
    """
    
    platform_type = PlatformType.WECHAT
    
    # 微信公众号导出文件的关键列名和可能的变体
    key_columns = {
        "标题": ["标题", "文章标题", "图文标题"],
        "发布时间": ["发布时间", "发表时间", "发送时间", "时间"],
        "阅读量": ["阅读量", "阅读人数", "总阅读", "阅读次数"],
        "点赞数": ["点赞数", "点赞", "在看数", "在看"],
        "评论数": ["评论数", "留言数", "评论"],
        "分享数": ["分享数", "转发数", "分享", "转发"],
        "收藏数": ["收藏数", "收藏"]
    }
    
    def recognize(self, df: pd.DataFrame, file_path: str) -> bool:
        """
        识别数据是否属于微信公众号平台
        
        识别逻辑：
        1. 检查是否有微信公众号特有的列名
        2. 检查文件路径是否包含"微信"、"公众号"等关键词
        """
        # 检查列名
        wechat_keywords = ["阅读量", "点赞数", "在看数", "图文标题", "阅读人数", "留言数"]
        matched_columns = 0
        
        for col in df.columns:
            normalized = self.normalize_column_name(col)
            for keyword in wechat_keywords:
                if self.normalize_column_name(keyword) == normalized:
                    matched_columns += 1
                    break
        
        # 如果有2个以上的匹配列，则认为是微信公众号
        if matched_columns >= 2:
            return True
        
        # 检查文件名
        file_name = file_path.lower()
        wechat_file_keywords = ["wechat", "微信", "公众号", "公众平台", "图文分析"]
        for keyword in wechat_file_keywords:
            if keyword in file_name:
                return True
        
        return False
    
    def extract(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        从微信公众号原始数据中抽取标准字段
        """
        # 查找各列的实际列名
        title_col = self.find_column(df, self.key_columns["标题"])
        publish_time_col = self.find_column(df, self.key_columns["发布时间"])
        read_count_col = self.find_column(df, self.key_columns["阅读量"])
        like_count_col = self.find_column(df, self.key_columns["点赞数"])
        comment_count_col = self.find_column(df, self.key_columns["评论数"])
        share_count_col = self.find_column(df, self.key_columns["分享数"])
        collect_count_col = self.find_column(df, self.key_columns["收藏数"])
        
        # 构建标准数据框
        result = []
        
        for _, row in df.iterrows():
            # 提取发布时间
            publish_time = self.safe_get_value(row, publish_time_col, default="")
            # 尝试解析时间格式
            if publish_time:
                try:
                    # 微信公众号的时间格式可能是：2024-01-01 12:00:00 或 2024/01/01 12:00
                    if isinstance(publish_time, str):
                        publish_time = publish_time.replace('/', '-')
                        if len(publish_time) == 10:  # 只有日期
                            publish_time += " 00:00:00"
                except:
                    pass
            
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
                "文章链接": ""  # 微信公众号导出通常不包含链接
            }
            result.append(standard_row)
        
        return pd.DataFrame(result, columns=self.standard_columns)
    
    def generate_mock_data(self, count: int = 10) -> pd.DataFrame:
        """
        生成微信公众号格式的模拟数据
        """
        # 微信公众号常见的列名格式
        columns = [
            "标题", "发布时间", "阅读量", "点赞数", "在看数", "留言数", "分享数", "收藏数"
        ]
        
        # 模拟文章标题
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
            # 随机生成发布时间
            days_offset = random.randint(0, 30)
            hours_offset = random.randint(9, 21)
            minutes_offset = random.randint(0, 59)
            publish_time = base_time + timedelta(days=days_offset, hours=hours_offset, minutes=minutes_offset)
            
            # 随机生成各项数据
            read_count = random.randint(1000, 50000)
            like_count = int(read_count * random.uniform(0.01, 0.05))
            watch_count = int(read_count * random.uniform(0.005, 0.03))
            comment_count = int(read_count * random.uniform(0.002, 0.02))
            share_count = int(read_count * random.uniform(0.003, 0.04))
            collect_count = int(read_count * random.uniform(0.005, 0.03))
            
            row = {
                "标题": random.choice(article_titles),
                "发布时间": publish_time.strftime("%Y-%m-%d %H:%M:%S"),
                "阅读量": read_count,
                "点赞数": like_count,
                "在看数": watch_count,
                "留言数": comment_count,
                "分享数": share_count,
                "收藏数": collect_count
            }
            data.append(row)
        
        return pd.DataFrame(data, columns=columns)
