# -*- coding: utf-8 -*-
"""四则运算与百分比 —— retrolens 演示用最小项目。"""
from __future__ import annotations


def add(a, b):
    return a + b


def sub(a, b):
    return a - b


def mul(a, b):
    return a * b


def div(a, b):
    if b == 0:
        raise ValueError("除数不能为 0")
    return a / b


def percent(part, whole):
    if whole == 0:
        raise ValueError("整体不能为 0")
    return round(100.0 * part / whole, 2)


def safe_div(a, b, default=None):
    """除零时返回默认值，供报表层调用。"""
    try:
        return div(a, b)
    except ValueError:
        return default
