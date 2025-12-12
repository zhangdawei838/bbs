# -*- coding: utf-8 -*-
# @Time    : 2025/10/29 15:10
# @Author  : zhangdawei
# @Version : Python 3.13
# @File    : MyPageNation.py
# @Software: PyCharm

class Pagination(object):
    def __init__(self, current_page, total_count, url_prefix, per_page=10, max_page_num=11):
        """
        :param current_page: 当前页
        :param total_count: 数据总数
        :param url_prefix: a标签href的前缀（如：/book/）
        :param per_page: 每页显示的数据条数
        :param max_page_num: 页面上最多显示多少个页码
        """
        self.current_page = current_page
        self.total_count = total_count
        self.url_prefix = url_prefix
        self.per_page = per_page
        self.max_page_num = max_page_num

        # 计算总页数
        total_page, more = divmod(total_count, per_page)
        if more:
            total_page += 1
        self.total_page = total_page

        # 做页码的边界处理
        if self.current_page < 1:
            self.current_page = 1
        elif self.current_page > total_page and total_page != 0:
            self.current_page = total_page

        # 当前页码左右偏移量
        self.half_max_page_num = max_page_num // 2

    @property
    def start(self):
        """数据切片的起始位置"""
        return (self.current_page - 1) * self.per_page

    @property
    def end(self):
        """数据切片的结束位置"""
        return self.current_page * self.per_page

    def page_html(self):
        # 如果总页数 < max_page_num，则显示所有页码
        if self.total_page <= self.max_page_num:
            page_start = 1
            page_end = self.total_page + 1
        else:
            # 如果当前页靠近左边
            if self.current_page <= self.half_max_page_num:
                page_start = 1
                page_end = self.max_page_num + 1
            # 如果当前页靠近右边
            elif self.current_page + self.half_max_page_num >= self.total_page:
                page_start = self.total_page - self.max_page_num + 1
                page_end = self.total_page + 1
            # 正常情况
            else:
                page_start = self.current_page - self.half_max_page_num
                page_end = self.current_page + self.half_max_page_num + 1

        # 生成分页HTML
        page_list = []

        # 首页
        first_page = f'<li><a href="{self.url_prefix}?page=1">首页</a></li>'

        # 上一页
        if self.current_page <= 1:
            prev_page = f'<li class="disabled"><a href="#">上一页</a></li>'
        else:
            prev_page = f'<li><a href="{self.url_prefix}?page={self.current_page - 1}">上一页</a></li>'

        page_list.append(first_page)
        page_list.append(prev_page)

        # 页码
        for i in range(page_start, page_end):
            if i == self.current_page:
                temp = f'<li class="active"><a href="{self.url_prefix}?page={i}">{i}</a></li>'
            else:
                temp = f'<li><a href="{self.url_prefix}?page={i}">{i}</a></li>'
            page_list.append(temp)

        # 下一页
        if self.current_page >= self.total_page:
            next_page = f'<li class="disabled"><a href="#">下一页</a></li>'
        else:
            next_page = f'<li><a href="{self.url_prefix}?page={self.current_page + 1}">下一页</a></li>'

        # 尾页
        last_page = f'<li><a href="{self.url_prefix}?page={self.total_page}">尾页</a></li>'

        page_list.append(next_page)
        page_list.append(last_page)

        return ''.join(page_list)






















































