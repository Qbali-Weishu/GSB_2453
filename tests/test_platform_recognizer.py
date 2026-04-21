#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PlatformRecognizer 单元测试
"""

import os
import sys
import unittest
import pandas as pd
from datetime import datetime, timedelta
import tempfile

# 添加src目录到Python路径
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.join(os.path.dirname(current_dir), 'src')
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

from utils.platform_recognizer import PlatformRecognizer
from platforms.weibo import WeiboPlatform
from platforms.zhihu import ZhihuPlatform
from platforms.douyin import DouyinPlatform
from platforms.xiaohongshu import XiaohongshuPlatform
from platforms.toutiao import ToutiaoPlatform
from platforms.wechat import WeChatPlatform


class TestPlatformRecognizer(unittest.TestCase):
    """PlatformRecognizer 测试类"""
    
    def test_get_supported_platforms(self):
        """测试获取支持的平台列表"""
        platforms = PlatformRecognizer.get_supported_platforms()
        self.assertIsInstance(platforms, list)
        self.assertGreater(len(platforms), 0)
        
        # 检查是否包含主要平台
        self.assertIn("微信公众号", platforms)
        self.assertIn("微博", platforms)
        self.assertIn("知乎", platforms)
        self.assertIn("抖音", platforms)
        self.assertIn("小红书", platforms)
        self.assertIn("今日头条", platforms)
    
    def test_weibo_recognize_by_columns(self):
        """测试微博平台通过列名识别"""
        # 创建微博风格的数据框（包含独特标识符"微博内容"）
        df = pd.DataFrame({
            "微博内容": ["测试微博1", "测试微博2"],
            "发布时间": ["2024-01-15 14:30", "2024-01-16 10:00"],
            "阅读量": [1000, 2000],
            "点赞数": [100, 200],
            "评论数": [50, 100],
            "转发数": [30, 60],
            "收藏数": [20, 40]
        })
        
        handler = WeiboPlatform()
        self.assertTrue(handler.recognize(df, "test.xlsx"))
        
        # 测试不包含独特标识符的情况（应该识别失败）
        df_no_unique = pd.DataFrame({
            "标题": ["测试1", "测试2"],
            "发布时间": ["2024-01-15 14:30", "2024-01-16 10:00"],
            "阅读量": [1000, 2000],
            "点赞数": [100, 200],
            "评论数": [50, 100]
        })
        self.assertFalse(handler.recognize(df_no_unique, "test.xlsx"))
    
    def test_zhihu_recognize_by_columns(self):
        """测试知乎平台通过列名识别"""
        # 创建知乎风格的数据框（包含独特标识符"赞同数"）
        df = pd.DataFrame({
            "标题": ["测试文章1", "测试文章2"],
            "发布时间": ["2024-01-15 14:30", "2024-01-16 10:00"],
            "浏览量": [1000, 2000],
            "赞同数": [100, 200],  # 独特标识符
            "评论数": [50, 100],
            "分享数": [30, 60],
            "收藏数": [20, 40]
        })
        
        handler = ZhihuPlatform()
        self.assertTrue(handler.recognize(df, "test.xlsx"))
        
        # 测试不包含独特标识符的情况
        df_no_unique = pd.DataFrame({
            "标题": ["测试1", "测试2"],
            "发布时间": ["2024-01-15 14:30", "2024-01-16 10:00"],
            "阅读量": [1000, 2000],
            "点赞数": [100, 200],
            "评论数": [50, 100]
        })
        self.assertFalse(handler.recognize(df_no_unique, "test.xlsx"))
    
    def test_douyin_recognize_by_columns(self):
        """测试抖音平台通过列名识别"""
        # 创建抖音风格的数据框（包含独特标识符"视频标题"或"完播率"）
        df = pd.DataFrame({
            "视频标题": ["测试视频1", "测试视频2"],  # 独特标识符
            "发布时间": ["2024-01-15 14:30", "2024-01-16 10:00"],
            "播放量": [10000, 20000],
            "点赞数": [1000, 2000],
            "评论数": [500, 1000],
            "分享数": [300, 600],
            "收藏数": [200, 400],
            "完播率": [0.5, 0.6]  # 独特标识符
        })
        
        handler = DouyinPlatform()
        self.assertTrue(handler.recognize(df, "test.xlsx"))
    
    def test_xiaohongshu_recognize_by_columns(self):
        """测试小红书平台通过列名识别"""
        # 创建小红书风格的数据框（包含独特标识符"笔记标题"或"互动量"）
        df = pd.DataFrame({
            "笔记标题": ["测试笔记1", "测试笔记2"],  # 独特标识符
            "发布时间": ["2024-01-15 14:30", "2024-01-16 10:00"],
            "浏览量": [5000, 10000],
            "点赞数": [500, 1000],
            "评论数": [200, 400],
            "分享数": [100, 200],
            "收藏数": [300, 600],
            "互动量": [1100, 2200]  # 独特标识符
        })
        
        handler = XiaohongshuPlatform()
        self.assertTrue(handler.recognize(df, "test.xlsx"))
    
    def test_toutiao_recognize_by_columns(self):
        """测试今日头条平台通过列名识别"""
        # 创建今日头条风格的数据框（包含独特标识符"推荐量"）
        df = pd.DataFrame({
            "作品标题": ["测试作品1", "测试作品2"],
            "发布时间": ["2024-01-15 14:30", "2024-01-16 10:00"],
            "播放量": [10000, 20000],
            "点赞数": [1000, 2000],
            "评论数": [500, 1000],
            "分享数": [300, 600],
            "收藏数": [200, 400],
            "推荐量": [50000, 100000]  # 独特标识符
        })
        
        handler = ToutiaoPlatform()
        self.assertTrue(handler.recognize(df, "test.xlsx"))
    
    def test_wechat_recognize_by_columns(self):
        """测试微信公众号平台通过列名识别"""
        # 创建微信公众号风格的数据框（包含独特标识符"在看数"或"留言数"）
        df = pd.DataFrame({
            "标题": ["测试图文1", "测试图文2"],
            "发布时间": ["2024-01-15 14:30", "2024-01-16 10:00"],
            "阅读量": [1000, 2000],
            "点赞数": [100, 200],
            "在看数": [50, 100],  # 独特标识符
            "留言数": [30, 60],  # 独特标识符
            "分享数": [20, 40],
            "收藏数": [10, 20]
        })
        
        handler = WeChatPlatform()
        self.assertTrue(handler.recognize(df, "test.xlsx"))
    
    def test_recognize_by_filename(self):
        """测试通过文件名识别平台"""
        # 创建通用数据框（不包含任何平台的独特标识符）
        df = pd.DataFrame({
            "标题": ["测试1", "测试2"],
            "发布时间": ["2024-01-15 14:30", "2024-01-16 10:00"],
            "阅读量": [1000, 2000],
            "点赞数": [100, 200],
            "评论数": [50, 100]
        })
        
        # 测试微博文件名
        handler = WeiboPlatform()
        self.assertTrue(handler.recognize(df, "/path/to/微博数据_202401.xlsx"))
        self.assertTrue(handler.recognize(df, "/path/to/weibo_202401.xlsx"))
        
        # 测试知乎文件名
        handler = ZhihuPlatform()
        self.assertTrue(handler.recognize(df, "/path/to/知乎专栏_202401.xlsx"))
        self.assertTrue(handler.recognize(df, "/path/to/zhihu_202401.xlsx"))
    
    def test_weibo_extract(self):
        """测试微博数据抽取"""
        df = pd.DataFrame({
            "微博内容": ["这是一条很长的微博内容，超过50个字符，需要截取前50个字符显示为标题", "短微博"],
            "发布时间": ["2024-01-15 14:30:00", "2024-01-16 10:00:00"],
            "阅读量": [1000, 2000],
            "点赞数": [100, 200],
            "评论数": [50, 100],
            "转发数": [30, 60],
            "收藏数": [20, 40]
        })
        
        handler = WeiboPlatform()
        result = handler.extract(df)
        
        # 检查列数（标准列是10列，包含时间解析状态）
        self.assertEqual(len(result.columns), 10)
        
        # 检查数据条数
        self.assertEqual(len(result), 2)
        
        # 检查平台来源
        self.assertEqual(result.iloc[0]["平台来源"], "微博")
        
        # 检查阅读量抽取
        self.assertEqual(result.iloc[0]["阅读量"], 1000)
        self.assertEqual(result.iloc[1]["阅读量"], 2000)
        
        # 检查标题截取
        title1 = result.iloc[0]["文章标题"]
        self.assertTrue(len(title1) <= 53)  # 50个字符 + "..."
        
        # 检查点赞数（在微博中是"点赞数"）
        self.assertEqual(result.iloc[0]["点赞数"], 100)
        
        # 检查分享数（在微博中是"转发数"）
        self.assertEqual(result.iloc[0]["分享数"], 30)
    
    def test_zhihu_extract(self):
        """测试知乎数据抽取"""
        df = pd.DataFrame({
            "标题": ["测试文章1", "测试文章2"],
            "发布时间": ["2024-01-15 14:30:00", "2024-01-16 10:00:00"],
            "浏览量": [1000, 2000],  # 知乎用浏览量作为阅读量
            "赞同数": [100, 200],  # 知乎用赞同数作为点赞数
            "评论数": [50, 100],
            "分享数": [30, 60],
            "收藏数": [20, 40]
        })
        
        handler = ZhihuPlatform()
        result = handler.extract(df)
        
        # 检查平台来源
        self.assertEqual(result.iloc[0]["平台来源"], "知乎")
        
        # 检查阅读量抽取（浏览量 -> 阅读量）
        self.assertEqual(result.iloc[0]["阅读量"], 1000)
        
        # 检查点赞数抽取（赞同数 -> 点赞数）
        self.assertEqual(result.iloc[0]["点赞数"], 100)
    
    def test_get_platform_handler(self):
        """测试获取平台处理器"""
        # 精确匹配
        handler = PlatformRecognizer.get_platform_handler("微博")
        self.assertIsNotNone(handler)
        self.assertEqual(handler.platform_type.value, "微博")
        
        # 模糊匹配
        handler = PlatformRecognizer.get_platform_handler("微信")
        self.assertIsNotNone(handler)
        
        # 不存在的平台
        handler = PlatformRecognizer.get_platform_handler("不存在的平台")
        self.assertIsNone(handler)


if __name__ == '__main__':
    unittest.main()
