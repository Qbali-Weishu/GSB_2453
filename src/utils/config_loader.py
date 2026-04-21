import os
import json
from typing import Dict, Any, List, Optional


class ConfigLoader:
    """
    配置文件加载器
    负责加载和管理平台识别配置
    """
    
    _instance = None
    _config = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    @classmethod
    def get_config(cls) -> Dict[str, Any]:
        """
        获取配置
        
        Returns:
            Dict[str, Any]: 配置字典
        """
        if cls._config is None:
            cls._load_config()
        return cls._config
    
    @classmethod
    def _load_config(cls) -> None:
        """
        加载配置文件
        """
        # 确定配置文件路径
        possible_paths = [
            os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'config', 'platforms.json'),
            os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'config', 'platforms.json'),
            os.path.join(os.getcwd(), 'config', 'platforms.json'),
            os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'config', 'platforms.json'),
        ]
        
        config_path = None
        for path in possible_paths:
            if os.path.exists(path):
                config_path = path
                break
        
        if config_path is None:
            # 如果没有找到配置文件，使用默认配置
            cls._config = cls._get_default_config()
            return
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                cls._config = json.load(f)
        except Exception as e:
            print(f"加载配置文件失败: {e}，使用默认配置")
            cls._config = cls._get_default_config()
    
    @staticmethod
    def _get_default_config() -> Dict[str, Any]:
        """
        获取默认配置
        
        Returns:
            Dict[str, Any]: 默认配置字典
        """
        return {
            "platforms": [
                {
                    "name": "微信公众号",
                    "name_en": "wechat",
                    "unique_identifiers": ["在看数", "图文标题", "阅读人数", "留言数"],
                    "key_columns": {
                        "标题": ["标题", "文章标题", "图文标题"],
                        "发布时间": ["发布时间", "发表时间", "发送时间", "时间"],
                        "阅读量": ["阅读量", "阅读人数", "总阅读", "阅读次数"],
                        "点赞数": ["点赞数", "点赞", "在看数", "在看"],
                        "评论数": ["评论数", "留言数", "评论"],
                        "分享数": ["分享数", "转发数", "分享", "转发"],
                        "收藏数": ["收藏数", "收藏"],
                        "文章链接": ["文章链接", "链接", "原文链接"]
                    },
                    "url_patterns": [
                        "https://mp.weixin.qq.com/s/{article_id}"
                    ]
                },
                {
                    "name": "知乎",
                    "name_en": "zhihu",
                    "unique_identifiers": ["赞同数", "问题标题", "回答标题", "喜欢数"],
                    "key_columns": {
                        "标题": ["标题", "文章标题", "问题标题", "回答标题"],
                        "发布时间": ["发布时间", "创建时间", "时间", "发布日期"],
                        "阅读量": ["阅读量", "浏览量", "阅读数", "阅读"],
                        "点赞数": ["点赞数", "赞同数", "点赞", "赞同"],
                        "评论数": ["评论数", "评论", "回答数"],
                        "分享数": ["分享数", "分享", "转发数"],
                        "收藏数": ["收藏数", "收藏", "喜欢数"],
                        "文章链接": ["文章链接", "链接", "问题链接", "回答链接"]
                    },
                    "url_patterns": [
                        "https://zhuanlan.zhihu.com/p/{article_id}",
                        "https://www.zhihu.com/question/{question_id}/answer/{answer_id}"
                    ]
                },
                {
                    "name": "微博",
                    "name_en": "weibo",
                    "unique_identifiers": ["微博内容", "博文内容", "微博正文"],
                    "key_columns": {
                        "标题": ["微博内容", "博文内容", "内容", "微博正文"],
                        "发布时间": ["发布时间", "发布日期", "时间"],
                        "阅读量": ["阅读量", "阅读数", "阅读", "曝光量", "浏览量"],
                        "点赞数": ["点赞数", "点赞", "赞数"],
                        "评论数": ["评论数", "评论", "评论量"],
                        "分享数": ["转发数", "分享数", "转发", "分享"],
                        "收藏数": ["收藏数", "收藏"],
                        "文章链接": ["微博链接", "链接", "博文链接"]
                    },
                    "url_patterns": [
                        "https://weibo.com/{user_id}/{weibo_id}",
                        "https://m.weibo.cn/detail/{weibo_id}"
                    ]
                },
                {
                    "name": "今日头条",
                    "name_en": "toutiao",
                    "unique_identifiers": ["推荐量", "阅读完成率", "完读率"],
                    "key_columns": {
                        "标题": ["标题", "文章标题", "内容标题", "作品标题"],
                        "发布时间": ["发布时间", "发布日期", "时间", "发表时间"],
                        "阅读量": ["阅读量", "阅读", "阅读数", "播放量", "播放"],
                        "点赞数": ["点赞数", "点赞", "赞数"],
                        "评论数": ["评论数", "评论", "评论量"],
                        "分享数": ["分享数", "分享", "转发数", "转发"],
                        "收藏数": ["收藏数", "收藏"],
                        "文章链接": ["文章链接", "链接", "作品链接"]
                    },
                    "url_patterns": [
                        "https://www.toutiao.com/article/{article_id}/"
                    ]
                },
                {
                    "name": "小红书",
                    "name_en": "xiaohongshu",
                    "unique_identifiers": ["笔记标题", "笔记数据", "互动量"],
                    "key_columns": {
                        "标题": ["笔记标题", "标题", "内容标题", "作品标题"],
                        "发布时间": ["发布时间", "发布日期", "时间", "发表时间"],
                        "阅读量": ["浏览量", "阅读量", "阅读", "播放量", "播放"],
                        "点赞数": ["点赞数", "点赞", "赞数", "喜欢数"],
                        "评论数": ["评论数", "评论", "评论量"],
                        "分享数": ["分享数", "分享", "收藏数", "收藏"],
                        "收藏数": ["收藏数", "收藏", "保存数"],
                        "文章链接": ["笔记链接", "链接", "作品链接"]
                    },
                    "url_patterns": [
                        "https://www.xiaohongshu.com/explore/{note_id}",
                        "https://www.xiaohongshu.com/discovery/item/{note_id}"
                    ]
                },
                {
                    "name": "抖音",
                    "name_en": "douyin",
                    "unique_identifiers": ["视频标题", "完播率", "互动率"],
                    "key_columns": {
                        "标题": ["视频标题", "标题", "作品标题", "内容标题"],
                        "发布时间": ["发布时间", "发布日期", "时间", "发表时间"],
                        "阅读量": ["阅读量", "阅读数", "阅读", "播放量", "播放"],
                        "点赞数": ["点赞数", "点赞", "赞数"],
                        "评论数": ["评论数", "评论", "评论量"],
                        "分享数": ["分享数", "分享", "转发数", "转发"],
                        "收藏数": ["收藏数", "收藏"],
                        "文章链接": ["视频链接", "链接", "作品链接"]
                    },
                    "url_patterns": [
                        "https://www.douyin.com/video/{video_id}"
                    ]
                }
            ],
            "deduplication": {
                "time_window_hours": 24,
                "title_similarity_threshold": 0.9
            },
            "output": {
                "standard_columns": [
                    "文章标题",
                    "发布时间",
                    "阅读量",
                    "点赞数",
                    "评论数",
                    "分享数",
                    "收藏数",
                    "平台来源",
                    "文章链接"
                ]
            }
        }
    
    @classmethod
    def get_platform_config(cls, platform_name: str) -> Optional[Dict[str, Any]]:
        """
        获取指定平台的配置
        
        Args:
            platform_name: 平台名称
            
        Returns:
            Optional[Dict[str, Any]]: 平台配置，未找到返回None
        """
        config = cls.get_config()
        platforms = config.get('platforms', [])
        
        for platform in platforms:
            if platform.get('name') == platform_name:
                return platform
            # 模糊匹配
            if platform_name.lower().replace(' ', '') in platform.get('name', '').lower().replace(' ', ''):
                return platform
        
        return None
    
    @classmethod
    def get_all_platform_names(cls) -> List[str]:
        """
        获取所有平台名称
        
        Returns:
            List[str]: 平台名称列表
        """
        config = cls.get_config()
        platforms = config.get('platforms', [])
        return [p.get('name') for p in platforms if p.get('name')]
    
    @classmethod
    def get_deduplication_config(cls) -> Dict[str, Any]:
        """
        获取去重配置
        
        Returns:
            Dict[str, Any]: 去重配置
        """
        config = cls.get_config()
        return config.get('deduplication', {
            "time_window_hours": 24,
            "title_similarity_threshold": 0.9
        })
    
    @classmethod
    def get_standard_columns(cls) -> List[str]:
        """
        获取标准输出列名
        
        Returns:
            List[str]: 标准列名列表
        """
        config = cls.get_config()
        output_config = config.get('output', {})
        return output_config.get('standard_columns', [
            "文章标题",
            "发布时间",
            "阅读量",
            "点赞数",
            "评论数",
            "分享数",
            "收藏数",
            "平台来源",
            "文章链接"
        ])
