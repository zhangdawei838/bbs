# -*- coding: utf-8 -*-
# @Time    : 2025/10/23 10:41
# @Author  : zhangdawei
# @Version : Python 3.13
# @File    : blog_tags.py
# @Software: PyCharm

from django import template
from django.db.models import Count
from django.db.models.functions import ExtractYear, ExtractMonth
from app01.models import Article

register = template.Library()

#统计当前博客（blog）下，每个标签（Tag）被使用了多少次（即关联了多少篇文章）。
#{
#    'tags': <QuerySet of dicts>,  # ← 每个 dict 是一个标签名 + 文章计数
#    'blog': <Blog instance>   # ← 当前博客对象
#}
@register.inclusion_tag('tags/tags_list.html')
def show_tags(blog):
    tags = Article.objects.filter(blog=blog) \
                .values('tags__name') \
                .annotate(article_count=Count('id')) \
                .exclude(tags__name=None) \
                .order_by('-article_count')
    return {'tags': tags, 'blog': blog}

#统计了每个分类下的文章数量，并按照文章数量降序排序
#{
#    'category__name': 'Django 教程',
#    'article_count': 7
#}
@register.inclusion_tag('tags/categories_list.html')  #定义一个 inclusion template tag，渲染模板 tags/categories_list.html。
def show_categories(blog):   #接收一个参数 blog：是 Blog 模型的一个实例（代表某个用户的博客）。 为什么不能在 \ 续行符后面加 # 注释
    categories = Article.objects.filter(blog=blog) \
                      .values('category__name') \
                      .annotate(article_count=Count('id')) \
                      .order_by('-article_count')
    return {'categories': categories, 'blog': blog}

#按年月归档当前博客（blog）中的文章，统计每个月的文章数量，并按时间倒序排列（最新在前）
#{
#    'year': 2025,
#    'month': 10,
#    'count': 5
#}
@register.inclusion_tag('tags/archives_list.html')
def show_archives(blog):
    archives = Article.objects.filter(blog=blog) \
                .annotate(
                    year=ExtractYear('create_time'),
                    month=ExtractMonth('create_time')
                ) \
                .values('year', 'month') \
                .annotate(count=Count('id')) \
                .order_by('-year', '-month')
    return {'archives': archives, 'blog': blog}

#获取当前博客（blog）中“点赞数”（up_num）最高的前 5 篇文章，用于在侧边栏展示“热门文章”或“点赞最多的文章”。
#{
#    'top_articles': <QuerySet of Article model instances>,
#    'blog': <Blog model instance>
#}
@register.inclusion_tag('tags/top_articles.html')
def show_top_articles(blog):
    top_articles = Article.objects.filter(blog=blog) \
                        .order_by('-up_num')[:5]
    return {'top_articles': top_articles, 'blog': blog}








