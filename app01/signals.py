# -*- coding: utf-8 -*-
# @Time    : 2025/11/4 15:58
# @Author  : zhangdawei
# @Version : Python 3.13
# @File    : signals.py
# @Software: PyCharm
from django.db.models.signals import post_save
from django.dispatch import receiver

from app01.datasync.mysql_to_es import sync_article_to_es
from app01.models import Article


#同步信号mysql_to_es
@receiver(post_save, sender=Article)
def article_saved(sender, instance, **kwargs):
    """当 Article 保存后，自动同步到 ES"""
    sync_article_to_es(instance)




