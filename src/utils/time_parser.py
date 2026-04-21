import re
from datetime import datetime, timedelta
from typing import Optional, Tuple


class TimeParser:
    """
    时间解析工具类
    用于解析各种时间格式，包括相对时间（如"3小时前"、"5分钟前"等）
    """
    
    # 相对时间正则表达式模式
    RELATIVE_PATTERNS = [
        (re.compile(r'(\d+)\s*秒?\s*前'), timedelta(seconds=1)),
        (re.compile(r'(\d+)\s*分(?:钟)?\s*前'), timedelta(minutes=1)),
        (re.compile(r'(\d+)\s*小?\s*时\s*前'), timedelta(hours=1)),
        (re.compile(r'(\d+)\s*天\s*前'), timedelta(days=1)),
        (re.compile(r'(\d+)\s*周\s*前'), timedelta(weeks=1)),
        (re.compile(r'(\d+)\s*月\s*前'), timedelta(days=30)),
        (re.compile(r'(\d+)\s*年\s*前'), timedelta(days=365)),
    ]
    
    # 特殊时间格式
    SPECIAL_PATTERNS = [
        (re.compile(r'今天\s*(\d{1,2}):(\d{2})'), 'today'),
        (re.compile(r'昨天\s*(\d{1,2}):(\d{2})'), 'yesterday'),
        (re.compile(r'前天\s*(\d{1,2}):(\d{2})'), 'day_before_yesterday'),
        (re.compile(r'刚刚'), 'just_now'),
        (re.compile(r'现在'), 'now'),
    ]
    
    # 默认时间值（用于解析失败时）
    DEFAULT_TIME = datetime(1970, 1, 1, 0, 0, 0)
    # 时间解析失败的标记
    PARSE_FAILED_MARKER = "1970-01-01 00:00:00"
    
    @classmethod
    def parse(cls, time_str: str, reference_time: Optional[datetime] = None, 
              default_time: Optional[datetime] = None) -> Optional[datetime]:
        """
        解析时间字符串
        
        Args:
            time_str: 时间字符串
            reference_time: 参考时间，用于计算相对时间，默认为当前时间
            default_time: 解析失败时返回的默认时间，如果为None则返回None
            
        Returns:
            Optional[datetime]: 解析后的datetime对象，解析失败返回default_time或None
        """
        if not time_str or not isinstance(time_str, str):
            return default_time
        
        time_str = time_str.strip()
        if not time_str:
            return default_time
        
        if reference_time is None:
            reference_time = datetime.now()
        
        # 尝试解析相对时间
        result = cls._parse_relative(time_str, reference_time)
        if result is not None:
            return result
        
        # 尝试解析特殊时间格式
        result = cls._parse_special(time_str, reference_time)
        if result is not None:
            return result
        
        # 尝试解析标准时间格式
        result = cls._parse_standard(time_str)
        if result is not None:
            return result
        
        return default_time
    
    @classmethod
    def parse_with_fallback(cls, time_str: str, reference_time: Optional[datetime] = None,
                             fallback_to_default: bool = True) -> Tuple[datetime, bool]:
        """
        解析时间字符串，带有回退机制
        
        Args:
            time_str: 时间字符串
            reference_time: 参考时间，用于计算相对时间，默认为当前时间
            fallback_to_default: 是否回退到默认时间
            
        Returns:
            Tuple[datetime, bool]: (解析后的时间, 是否解析成功)
        """
        result = cls.parse(time_str, reference_time, default_time=None)
        
        if result is not None:
            return result, True
        
        # 解析失败，返回默认时间
        if fallback_to_default:
            return cls.DEFAULT_TIME, False
        
        # 不回退，返回当前时间并标记失败
        return datetime.now(), False
    
    @classmethod
    def _parse_relative(cls, time_str: str, reference_time: datetime) -> Optional[datetime]:
        """
        解析相对时间格式（如"3小时前"）
        """
        for pattern, delta in cls.RELATIVE_PATTERNS:
            match = pattern.search(time_str)
            if match:
                value = int(match.group(1))
                if isinstance(delta, timedelta):
                    total_seconds = delta.total_seconds() * value
                    return reference_time - timedelta(seconds=total_seconds)
        
        return None
    
    @classmethod
    def _parse_special(cls, time_str: str, reference_time: datetime) -> Optional[datetime]:
        """
        解析特殊时间格式（如"今天 12:30"、"昨天 08:00"、"刚刚"）
        """
        for pattern, pattern_type in cls.SPECIAL_PATTERNS:
            match = pattern.search(time_str)
            if match:
                if pattern_type == 'just_now' or pattern_type == 'now':
                    return reference_time
                elif pattern_type == 'today':
                    hour = int(match.group(1))
                    minute = int(match.group(2))
                    return reference_time.replace(hour=hour, minute=minute, second=0, microsecond=0)
                elif pattern_type == 'yesterday':
                    hour = int(match.group(1))
                    minute = int(match.group(2))
                    yesterday = reference_time - timedelta(days=1)
                    return yesterday.replace(hour=hour, minute=minute, second=0, microsecond=0)
                elif pattern_type == 'day_before_yesterday':
                    hour = int(match.group(1))
                    minute = int(match.group(2))
                    day_before = reference_time - timedelta(days=2)
                    return day_before.replace(hour=hour, minute=minute, second=0, microsecond=0)
        
        return None
    
    @classmethod
    def _parse_standard(cls, time_str: str) -> Optional[datetime]:
        """
        解析标准时间格式
        """
        # 支持的时间格式列表
        formats = [
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%Y-%m-%d",
            "%Y/%m/%d %H:%M:%S",
            "%Y/%m/%d %H:%M",
            "%Y/%m/%d",
            "%Y年%m月%d日 %H:%M:%S",
            "%Y年%m月%d日 %H:%M",
            "%Y年%m月%d日",
            "%m-%d %H:%M:%S",
            "%m-%d %H:%M",
            "%m/%d %H:%M:%S",
            "%m/%d %H:%M",
            "%H:%M:%S",
            "%H:%M",
        ]
        
        for fmt in formats:
            try:
                parsed = datetime.strptime(time_str, fmt)
                # 如果只有时间没有日期，使用当前日期
                if '%Y' not in fmt and '%y' not in fmt:
                    now = datetime.now()
                    parsed = parsed.replace(year=now.year, month=now.month, day=now.day)
                return parsed
            except ValueError:
                continue
        
        return None
    
    @classmethod
    def format(cls, dt: datetime, format_str: str = "%Y-%m-%d %H:%M:%S") -> str:
        """
        格式化datetime对象为字符串
        
        Args:
            dt: datetime对象
            format_str: 格式字符串
            
        Returns:
            str: 格式化后的时间字符串
        """
        if dt is None:
            return ""
        return dt.strftime(format_str)
    
    @classmethod
    def time_difference_seconds(cls, dt1: datetime, dt2: datetime) -> float:
        """
        计算两个时间的差值（秒）
        
        Args:
            dt1: 第一个时间
            dt2: 第二个时间
            
        Returns:
            float: 时间差（秒），dt1 - dt2
        """
        if dt1 is None or dt2 is None:
            return float('inf')
        return (dt1 - dt2).total_seconds()
    
    @classmethod
    def time_difference_hours(cls, dt1: datetime, dt2: datetime) -> float:
        """
        计算两个时间的差值（小时）
        
        Args:
            dt1: 第一个时间
            dt2: 第二个时间
            
        Returns:
            float: 时间差（小时），dt1 - dt2
        """
        return cls.time_difference_seconds(dt1, dt2) / 3600.0
    
    @classmethod
    def time_difference_days(cls, dt1: datetime, dt2: datetime) -> float:
        """
        计算两个时间的差值（天）
        
        Args:
            dt1: 第一个时间
            dt2: 第二个时间
            
        Returns:
            float: 时间差（天），dt1 - dt2
        """
        return cls.time_difference_seconds(dt1, dt2) / 86400.0
    
    @classmethod
    def is_same_day(cls, dt1: Optional[datetime], dt2: Optional[datetime]) -> bool:
        """
        判断两个时间是否在同一天
        
        Args:
            dt1: 第一个时间
            dt2: 第二个时间
            
        Returns:
            bool: 是否在同一天
        """
        if dt1 is None or dt2 is None:
            return False
        return dt1.date() == dt2.date()
    
    @classmethod
    def is_within_hours(cls, dt1: Optional[datetime], dt2: Optional[datetime], hours: float) -> bool:
        """
        判断两个时间是否在指定小时范围内
        
        Args:
            dt1: 第一个时间
            dt2: 第二个时间
            hours: 小时数
            
        Returns:
            bool: 是否在指定小时范围内
        """
        if dt1 is None or dt2 is None:
            return False
        diff = abs(cls.time_difference_hours(dt1, dt2))
        return diff <= hours
    
    @classmethod
    def is_within_days(cls, dt1: Optional[datetime], dt2: Optional[datetime], days: float) -> bool:
        """
        判断两个时间是否在指定天数范围内
        
        Args:
            dt1: 第一个时间
            dt2: 第二个时间
            days: 天数
            
        Returns:
            bool: 是否在指定天数范围内
        """
        if dt1 is None or dt2 is None:
            return False
        diff = abs(cls.time_difference_days(dt1, dt2))
        return diff <= days
