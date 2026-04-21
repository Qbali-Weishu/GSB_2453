import pandas as pd
import random
from datetime import datetime, timedelta
from .base import BasePlatform, PlatformType


class DouyinPlatform(BasePlatform):
    """
    抖音平台处理器
    """
    
    platform_type = PlatformType.DOUYIN
    
    # 抖音导出文件的关键列名和可能的变体
    key_columns = {
        "标题": ["视频标题", "标题", "作品标题", "内容标题"],
        "发布时间": ["发布时间", "发布日期", "时间", "发表时间"],
        "阅读量": ["播放量", "播放次数", "播放", "观看量", "阅读量"],
        "点赞数": ["点赞数", "点赞", "赞数"],
        "评论数": ["评论数", "评论", "评论量"],
        "分享数": ["分享数", "分享", "转发数", "转发"],
        "收藏数": ["收藏数", "收藏"]
    }
    
    def recognize(self, df: pd.DataFrame, file_path: str) -> bool:
        """
        识别数据是否属于抖音平台
        """
        # 检查列名
        douyin_keywords = ["视频标题", "播放量", "完播率", "互动率", "作品标题", "转发数"]
        matched_columns = 0
        
        for col in df.columns:
            normalized = self.normalize_column_name(col)
            for keyword in douyin_keywords:
                if self.normalize_column_name(keyword) == normalized:
                    matched_columns += 1
                    break
        
        # 如果有2个以上的匹配列，则认为是抖音
        if matched_columns >= 2:
            return True
        
        # 检查文件名
        file_name = file_path.lower()
        douyin_file_keywords = ["douyin", "抖音", "抖音视频", "抖音数据", "作品数据"]
        for keyword in douyin_file_keywords:
            if keyword in file_name:
                return True
        
        return False
    
    def extract(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        从抖音原始数据中抽取标准字段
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
                    # 抖音的时间格式可能是：2024-01-01 12:00:00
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
        生成抖音格式的模拟数据
        """
        # 抖音常见的列名格式
        columns = [
            "视频标题", "发布时间", "播放量", "点赞数", "评论数", "分享数", "收藏数", "完播率"
        ]
        
        # 模拟视频标题（抖音风格）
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
            # 随机生成发布时间
            days_offset = random.randint(0, 30)
            hours_offset = random.randint(8, 22)
            minutes_offset = random.randint(0, 59)
            publish_time = base_time + timedelta(days=days_offset, hours=hours_offset, minutes=minutes_offset)
            
            # 随机生成各项数据（抖音数据通常非常大）
            read_count = random.randint(10000, 1000000)
            like_count = int(read_count * random.uniform(0.02, 0.08))
            comment_count = int(read_count * random.uniform(0.005, 0.025))
            share_count = int(read_count * random.uniform(0.003, 0.02))
            collect_count = int(read_count * random.uniform(0.008, 0.04))
            completion_rate = round(random.uniform(0.2, 0.8), 2)
            
            row = {
                "视频标题": random.choice(article_titles),
                "发布时间": publish_time.strftime("%Y-%m-%d %H:%M:%S"),
                "播放量": read_count,
                "点赞数": like_count,
                "评论数": comment_count,
                "分享数": share_count,
                "收藏数": collect_count,
                "完播率": completion_rate
            }
            data.append(row)
        
        return pd.DataFrame(data, columns=columns)
