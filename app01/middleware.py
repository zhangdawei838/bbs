# -*- coding: utf-8 -*-
# @Time    : 2025/12/8 16:51
# @Author  : zhangdawei
# @Version : Python 3.13
# @File    : middleware.py
# @Software: PyCharm

import time
import logging

logger = logging.getLogger('perf')

class ResponseTimeMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        print("✅ ResponseTimeMiddleware 初始化成功！")

    def __call__(self, request):
        print(f"🚀 中间件处理请求: {request.path}")
        start = time.time()
        response = self.get_response(request)
        duration = time.time() - start
        print(f"⏱️ 准备记录日志: {request.path} 耗时 {duration:.3f}s")
        logger.info(f"{request.method} {request.get_full_path()} | {duration:.3f}s | {response.status_code}")
        return response









