#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TimeParser 单元测试
"""

import os
import sys
import unittest
from datetime import datetime, timedelta

# 添加src目录到Python路径
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.join(os.path.dirname(current_dir), 'src')
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

from utils.time_parser import TimeParser


class TestTimeParser(unittest.TestCase):
    """TimeParser 测试类"""
    
    def test_parse_standard_format(self):
        """测试标准时间格式解析"""
        # 测试 "%Y-%m-%d %H:%M:%S"
        result = TimeParser.parse("2024-01-15 14:30:45")
        self.assertIsNotNone(result)
        self.assertEqual(result.year, 2024)
        self.assertEqual(result.month, 1)
        self.assertEqual(result.day, 15)
        self.assertEqual(result.hour, 14)
        self.assertEqual(result.minute, 30)
        self.assertEqual(result.second, 45)
        
        # 测试 "%Y/%m/%d %H:%M"
        result = TimeParser.parse("2024/01/15 14:30")
        self.assertIsNotNone(result)
        self.assertEqual(result.year, 2024)
        self.assertEqual(result.month, 1)
        self.assertEqual(result.day, 15)
        self.assertEqual(result.hour, 14)
        self.assertEqual(result.minute, 30)
        
        # 测试 "%Y-%m-%d"
        result = TimeParser.parse("2024-01-15")
        self.assertIsNotNone(result)
        self.assertEqual(result.year, 2024)
        self.assertEqual(result.month, 1)
        self.assertEqual(result.day, 15)
    
    def test_parse_relative_minutes_ago(self):
        """测试分钟前格式解析"""
        now = datetime.now()
        result = TimeParser.parse("5分钟前")
        self.assertIsNotNone(result)
        
        # 检查时间差在合理范围内（考虑测试执行时间）
        diff_seconds = (now - result).total_seconds()
        self.assertAlmostEqual(diff_seconds, 5 * 60, delta=10)  # 允许10秒误差
        
        # 测试带空格的格式
        result = TimeParser.parse("10 分钟前")
        self.assertIsNotNone(result)
    
    def test_parse_relative_hours_ago(self):
        """测试小时前格式解析"""
        now = datetime.now()
        result = TimeParser.parse("3小时前")
        self.assertIsNotNone(result)
        
        # 检查时间差在合理范围内
        diff_hours = (now - result).total_seconds() / 3600
        self.assertAlmostEqual(diff_hours, 3, delta=0.1)
        
        # 测试"小时前"不带"小"
        result = TimeParser.parse("2时前")
        self.assertIsNotNone(result)
        diff_hours = (now - result).total_seconds() / 3600
        self.assertAlmostEqual(diff_hours, 2, delta=0.1)
    
    def test_parse_relative_days_ago(self):
        """测试天前格式解析"""
        now = datetime.now()
        result = TimeParser.parse("2天前")
        self.assertIsNotNone(result)
        
        # 检查时间差在合理范围内
        diff_days = (now - result).total_seconds() / 86400
        self.assertAlmostEqual(diff_days, 2, delta=0.01)
    
    def test_parse_special_today(self):
        """测试今天格式解析"""
        now = datetime.now()
        result = TimeParser.parse("今天 14:30")
        self.assertIsNotNone(result)
        
        # 检查日期是否是今天
        self.assertEqual(result.year, now.year)
        self.assertEqual(result.month, now.month)
        self.assertEqual(result.day, now.day)
        self.assertEqual(result.hour, 14)
        self.assertEqual(result.minute, 30)
    
    def test_parse_special_yesterday(self):
        """测试昨天格式解析"""
        now = datetime.now()
        yesterday = now - timedelta(days=1)
        
        result = TimeParser.parse("昨天 09:15")
        self.assertIsNotNone(result)
        
        # 检查日期是否是昨天
        self.assertEqual(result.year, yesterday.year)
        self.assertEqual(result.month, yesterday.month)
        self.assertEqual(result.day, yesterday.day)
        self.assertEqual(result.hour, 9)
        self.assertEqual(result.minute, 15)
    
    def test_parse_special_just_now(self):
        """测试刚刚格式解析"""
        now = datetime.now()
        result = TimeParser.parse("刚刚")
        self.assertIsNotNone(result)
        
        # 检查时间差非常小
        diff_seconds = (now - result).total_seconds()
        self.assertLess(diff_seconds, 5)  # 5秒内
    
    def test_parse_chinese_date_format(self):
        """测试中文日期格式解析"""
        result = TimeParser.parse("2024年1月15日 14:30:45")
        self.assertIsNotNone(result)
        self.assertEqual(result.year, 2024)
        self.assertEqual(result.month, 1)
        self.assertEqual(result.day, 15)
        self.assertEqual(result.hour, 14)
        self.assertEqual(result.minute, 30)
        self.assertEqual(result.second, 45)
        
        result = TimeParser.parse("2024年01月15日")
        self.assertIsNotNone(result)
        self.assertEqual(result.year, 2024)
        self.assertEqual(result.month, 1)
        self.assertEqual(result.day, 15)
    
    def test_parse_invalid_format(self):
        """测试无效格式解析"""
        result = TimeParser.parse("无效的时间格式")
        self.assertIsNone(result)
        
        result = TimeParser.parse("")
        self.assertIsNone(result)
        
        result = TimeParser.parse(None)
        self.assertIsNone(result)
    
    def test_format(self):
        """测试时间格式化"""
        dt = datetime(2024, 1, 15, 14, 30, 45)
        
        # 默认格式
        result = TimeParser.format(dt)
        self.assertEqual(result, "2024-01-15 14:30:45")
        
        # 自定义格式
        result = TimeParser.format(dt, "%Y/%m/%d")
        self.assertEqual(result, "2024/01/15")
        
        # None值
        result = TimeParser.format(None)
        self.assertEqual(result, "")
    
    def test_time_difference(self):
        """测试时间差计算"""
        dt1 = datetime(2024, 1, 15, 14, 30, 45)
        dt2 = datetime(2024, 1, 15, 12, 30, 45)
        
        # 秒差
        diff_seconds = TimeParser.time_difference_seconds(dt1, dt2)
        self.assertEqual(diff_seconds, 2 * 3600)
        
        # 小时差
        diff_hours = TimeParser.time_difference_hours(dt1, dt2)
        self.assertEqual(diff_hours, 2)
        
        # 天差
        dt3 = datetime(2024, 1, 17, 14, 30, 45)
        diff_days = TimeParser.time_difference_days(dt3, dt1)
        self.assertEqual(diff_days, 2)
    
    def test_is_same_day(self):
        """测试同一天判断"""
        dt1 = datetime(2024, 1, 15, 14, 30, 45)
        dt2 = datetime(2024, 1, 15, 8, 0, 0)
        dt3 = datetime(2024, 1, 16, 14, 30, 45)
        
        self.assertTrue(TimeParser.is_same_day(dt1, dt2))
        self.assertFalse(TimeParser.is_same_day(dt1, dt3))
        self.assertFalse(TimeParser.is_same_day(dt1, None))
    
    def test_is_within_hours(self):
        """测试小时范围内判断"""
        dt1 = datetime(2024, 1, 15, 14, 30, 0)
        dt2 = datetime(2024, 1, 15, 12, 30, 0)
        dt3 = datetime(2024, 1, 15, 10, 0, 0)
        
        # 2小时范围内
        self.assertTrue(TimeParser.is_within_hours(dt1, dt2, 2))
        self.assertFalse(TimeParser.is_within_hours(dt1, dt3, 2))
        
        # 5小时范围内
        self.assertTrue(TimeParser.is_within_hours(dt1, dt3, 5))
        
        # None值
        self.assertFalse(TimeParser.is_within_hours(dt1, None, 24))
    
    def test_is_within_days(self):
        """测试天数范围内判断"""
        dt1 = datetime(2024, 1, 15, 14, 30, 0)
        dt2 = datetime(2024, 1, 14, 14, 30, 0)
        dt3 = datetime(2024, 1, 10, 14, 30, 0)
        
        # 2天范围内
        self.assertTrue(TimeParser.is_within_days(dt1, dt2, 2))
        self.assertFalse(TimeParser.is_within_days(dt1, dt3, 2))
        
        # 7天范围内
        self.assertTrue(TimeParser.is_within_days(dt1, dt3, 7))


if __name__ == '__main__':
    unittest.main()
