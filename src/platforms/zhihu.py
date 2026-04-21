import pandas as pd
import random
from datetime import datetime, timedelta
from .base import BasePlatform, PlatformType


class ZhihuPlatform(BasePlatform):
    """
    知乎平台处理器
    """
    
    platform_type = PlatformType.ZHIHU
    
    # 知乎导出文件的关键列名和可能的变体
    key_columns = {
        "标题": ["标题", "文章标题", "问题标题", "回答标题"],
        "发布时间": ["发布时间", "创建时间", "时间", "发布日期"],
        "阅读量": ["阅读量", "浏览量", "阅读数", "阅读"],
        "点赞数": ["点赞数", "赞同数", "点赞", "赞同"],
        "评论数": ["评论数", "评论", "回答数"],
        "分享数": ["分享数", "分享", "转发数"],
        "收藏数": ["收藏数", "收藏", "喜欢数"]
    }
    
    def recognize(self, df: pd.DataFrame, file_path: str) -> bool:
        """
        识别数据是否属于知乎平台
        """
        # 检查列名
        zhihu_keywords = ["赞同数", "浏览量", "问题标题", "回答标题", "收藏数", "喜欢数"]
        matched_columns = 0
        
        for col in df.columns:
            normalized = self.normalize_column_name(col)
            for keyword in zhihu_keywords:
                if self.normalize_column_name(keyword) == normalized:
                    matched_columns += 1
                    break
        
        # 如果有2个以上的匹配列，则认为是知乎
        if matched_columns >= 2:
            return True
        
        # 检查文件名
        file_name = file_path.lower()
        zhihu_file_keywords = ["zhihu", "知乎", "知乎专栏", "内容分析"]
        for keyword in zhihu_file_keywords:
            if keyword in file_name:
                return True
        
        return False
    
    def extract(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        从知乎原始数据中抽取标准字段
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
                    # 知乎的时间格式可能是：2024-01-01 12:00:00 或 2024/01/01 或 1天前
                    if isinstance(publish_time, str):
                        publish_time = publish_time.replace('/', '-')
                        # 处理相对时间格式（简化处理）
                        if '小时前' in publish_time or '分钟前' in publish_time or '天前' in publish_time:
                            publish_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        elif len(publish_time) == 10:  # 只有日期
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
                "文章链接": ""
            }
            result.append(standard_row)
        
        return pd.DataFrame(result, columns=self.standard_columns)
    
    def generate_mock_data(self, count: int = 10) -> pd.DataFrame:
        """
        生成知乎格式的模拟数据
        """
        # 知乎常见的列名格式
        columns = [
            "标题", "发布时间", "浏览量", "赞同数", "评论数", "分享数", "收藏数", "喜欢数"
        ]
        
        # 模拟文章标题（知乎风格）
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
            # 随机生成发布时间
            days_offset = random.randint(0, 60)
            hours_offset = random.randint(8, 23)
            minutes_offset = random.randint(0, 59)
            publish_time = base_time + timedelta(days=days_offset, hours=hours_offset, minutes=minutes_offset)
            
            # 随机生成各项数据（知乎数据通常比微信大一些）
            read_count = random.randint(5000, 200000)
            like_count = int(read_count * random.uniform(0.02, 0.08))
            comment_count = int(read_count * random.uniform(0.005, 0.03))
            share_count = int(read_count * random.uniform(0.002, 0.02))
            collect_count = int(read_count * random.uniform(0.01, 0.05))
            favorite_count = int(read_count * random.uniform(0.005, 0.03))
            
            row = {
                "标题": random.choice(article_titles),
                "发布时间": publish_time.strftime("%Y-%m-%d %H:%M:%S"),
                "浏览量": read_count,
                "赞同数": like_count,
                "评论数": comment_count,
                "分享数": share_count,
                "收藏数": collect_count,
                "喜欢数": favorite_count
            }
            data.append(row)
        
        return pd.DataFrame(data, columns=columns)
