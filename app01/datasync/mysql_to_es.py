# -*- coding: utf-8 -*-
# @Time    : 2025/11/4 15:53
# @Author  : zhangdawei
# @Version : Python 3.13
# @File    : mysql_to_es.py
# @Software: PyCharm

from django.db.models.signals import post_delete
from django.dispatch import receiver

from app01.models import Article
from app01.utils import get_es_client

#单篇文章同步
def sync_article_to_es(article):
    """将单篇文章同步到 ES"""
    es = get_es_client()
    index_name = "blog_articles"

    # 获取作者用户名
    author_username = ""
    if article.blog and hasattr(article.blog, 'userinfo'):
        author_username = article.blog.userinfo.username

    doc = {
        "title": article.title,
        "content": article.content,
        "desc": article.desc,
        "blog_site_name": article.blog.site_name if article.blog else "",
        "author": author_username,
        "create_time": article.create_time.isoformat()
    }

    es.index(index=index_name, id=article.id, document=doc)

#文章删除
@receiver(post_delete, sender=Article)
def article_deleted(sender, instance, **kwargs):
    """文章删除时，从 ES 移除"""
    es = get_es_client()
    es.delete(index="blog_articles", id=instance.id)


















