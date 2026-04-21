import pandas as pd
import random
from datetime import datetime, timedelta
from .base import BasePlatform, PlatformType


class WeiboPlatform(BasePlatform):
    """
    微博平台处理器
    """
    
    platform_type = PlatformType.WEIBO
    
    # 微博导出文件的关键列名和可能的变体
    key_columns = {
        "标题": ["微博内容", "博文内容", "内容", "微博正文"],
        "发布时间": ["发布时间", "发布日期", "时间"],
        "阅读量": ["阅读量", "阅读数", "阅读", "曝光量"],
        "点赞数": ["点赞数", "点赞", "赞数"],
        "评论数": ["评论数", "评论", "评论量"],
        "分享数": ["转发数", "分享数", "转发", "分享"],
        "收藏数": ["收藏数", "收藏"]
    }
    
    def recognize(self, df: pd.DataFrame, file_path: str) -> bool:
        """
        识别数据是否属于微博平台
        """
        # 检查列名
        weibo_keywords = ["微博内容", "博文内容", "转发数", "曝光量", "点赞数", "评论数"]
        matched_columns = 0
        
        for col in df.columns:
            normalized = self.normalize_column_name(col)
            for keyword in weibo_keywords:
                if self.normalize_column_name(keyword) == normalized:
                    matched_columns += 1
                    break
        
        # 如果有2个以上的匹配列，则认为是微博
        if matched_columns >= 2:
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
                    # 微博的时间格式可能是：2024-01-01 12:00 或 1分钟前 或 今天 12:00
                    if isinstance(publish_time, str):
                        publish_time = publish_time.replace('/', '-')
                        # 处理相对时间格式（简化处理）
                        if '分钟前' in publish_time or '小时前' in publish_time or '今天' in publish_time:
                            publish_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        elif '昨天' in publish_time:
                            yesterday = datetime.now() - timedelta(days=1)
                            publish_time = yesterday.strftime("%Y-%m-%d") + " 00:00:00"
                        elif len(publish_time) == 10:  # 只有日期
                            publish_time += " 00:00:00"
                except:
                    pass
            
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
                "文章链接": ""
            }
            result.append(standard_row)
        
        return pd.DataFrame(result, columns=self.standard_columns)
    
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
            
            # 随机生成各项数据（微博数据波动大）
            read_count = random.randint(1000, 100000)
            like_count = int(read_count * random.uniform(0.005, 0.03))
            comment_count = int(read_count * random.uniform(0.002, 0.015))
            share_count = int(read_count * random.uniform(0.003, 0.025))
            collect_count = int(read_count * random.uniform(0.001, 0.01))
            
            row = {
                "微博内容": random.choice(weibo_contents),
                "发布时间": publish_time.strftime("%Y-%m-%d %H:%M"),
                "阅读量": read_count,
                "点赞数": like_count,
                "评论数": comment_count,
                "转发数": share_count,
                "收藏数": collect_count
            }
            data.append(row)
        
        return pd.DataFrame(data, columns=columns)
