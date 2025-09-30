#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import time


def safe_int(v: str, default: int = 0) -> int:
    try:
        return int(v)
    except Exception:
        return default


def ts() -> str:
    return time.strftime("%H:%M:%S")


