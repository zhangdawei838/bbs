# -*- coding: utf-8 -*-
# @Time    : 2025/11/5 11:04
# @Author  : zhangdawei
# @Version : Python 3.13
# @File    : middlecustom.py
# @Software: PyCharm

import json
from django.utils.deprecation import MiddlewareMixin

#http请求，所有东西都封装在request对象里面
class JsonMiddleware(MiddlewareMixin):   #自定义类名，MiddlewareMixin类
    def process_request(self, request):   #从写该方法process_request
        if request.content_type == 'application/json':   #如果request.content_type是json格式
            try:
                request.data = json.loads(request.body or b'{}') #request.body是b'{"username":"zhangdawei","password":"123"}'
            except (ValueError, TypeError):
                request.data = {}
        else:
            request.data = request.POST
            #request.data 是 {"username":"zhangdawei","password":"123"}



