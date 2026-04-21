import pandas as pd
import random
from datetime import datetime, timedelta
from .base import BasePlatform, PlatformType


class XiaohongshuPlatform(BasePlatform):
    """
    小红书平台处理器
    """
    
    platform_type = PlatformType.XIAOHONGSHU
    
    # 小红书导出文件的关键列名和可能的变体
    key_columns = {
        "标题": ["笔记标题", "标题", "内容标题", "作品标题"],
        "发布时间": ["发布时间", "发布日期", "时间", "发表时间"],
        "阅读量": ["浏览量", "阅读量", "阅读", "播放量", "播放"],
        "点赞数": ["点赞数", "点赞", "赞数", "喜欢数"],
        "评论数": ["评论数", "评论", "评论量"],
        "分享数": ["分享数", "分享", "收藏数", "收藏"],
        "收藏数": ["收藏数", "收藏", "保存数"]
    }
    
    def recognize(self, df: pd.DataFrame, file_path: str) -> bool:
        """
        识别数据是否属于小红书平台
        """
        # 检查列名
        xhs_keywords = ["笔记标题", "互动量", "笔记数据", "浏览量", "互动数"]
        matched_columns = 0
        
        for col in df.columns:
            normalized = self.normalize_column_name(col)
            for keyword in xhs_keywords:
                if self.normalize_column_name(keyword) == normalized:
                    matched_columns += 1
                    break
        
        # 如果有2个以上的匹配列，则认为是小红书
        if matched_columns >= 2:
            return True
        
        # 检查文件名
        file_name = file_path.lower()
        xhs_file_keywords = ["xiaohongshu", "xhs", "小红书", "笔记", "小红书数据"]
        for keyword in xhs_file_keywords:
            if keyword in file_name:
                return True
        
        return False
    
    def extract(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        从小红书原始数据中抽取标准字段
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
                    # 小红书的时间格式可能是：2024-01-01 12:00:00 或 2024/01/01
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
                "文章链接": ""
            }
            result.append(standard_row)
        
        return pd.DataFrame(result, columns=self.standard_columns)
    
    def generate_mock_data(self, count: int = 10) -> pd.DataFrame:
        """
        生成小红书格式的模拟数据
        """
        # 小红书常见的列名格式
        columns = [
            "笔记标题", "发布时间", "浏览量", "点赞数", "评论数", "分享数", "收藏数", "互动量"
        ]
        
        # 模拟笔记标题（小红书风格）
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
            # 随机生成发布时间
            days_offset = random.randint(0, 60)
            hours_offset = random.randint(10, 22)
            minutes_offset = random.randint(0, 59)
            publish_time = base_time + timedelta(days=days_offset, hours=hours_offset, minutes=minutes_offset)
            
            # 随机生成各项数据（小红书数据互动率较高）
            read_count = random.randint(5000, 150000)
            like_count = int(read_count * random.uniform(0.03, 0.1))
            comment_count = int(read_count * random.uniform(0.008, 0.03))
            share_count = int(read_count * random.uniform(0.01, 0.05))
            collect_count = int(read_count * random.uniform(0.02, 0.08))
            interaction_count = like_count + comment_count + share_count + collect_count
            
            row = {
                "笔记标题": random.choice(article_titles),
                "发布时间": publish_time.strftime("%Y-%m-%d %H:%M:%S"),
                "浏览量": read_count,
                "点赞数": like_count,
                "评论数": comment_count,
                "分享数": share_count,
                "收藏数": collect_count,
                "互动量": interaction_count
            }
            data.append(row)
        
        return pd.DataFrame(data, columns=columns)
