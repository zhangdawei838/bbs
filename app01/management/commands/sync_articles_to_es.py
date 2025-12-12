# -*- coding: utf-8 -*-
# @Time    : 2025/11/4 13:51
# @Author  : zhangdawei
# @Version : Python 3.13
# @File    : sync_articles_to_es.py
# @Software: PyCharm
import os

#同步数据MySQL--->es
from django.core.management.base import BaseCommand
from app01.models import Article
from django.conf import settings
from elasticsearch import Elasticsearch

class Command(BaseCommand):
    help = '将 Article 数据同步到 Elasticsearch，并包含作者用户名'

    def handle(self, *args, **options):
        # 构建 CA 证书的绝对路径
        ca_cert_path = os.path.join(settings.BASE_DIR, settings.ELASTICSEARCH_CA)

        es = Elasticsearch(
            settings.ELASTICSEARCH_HOSTS,
            basic_auth=(settings.ELASTICSEARCH_USERNAME, settings.ELASTICSEARCH_PASSWORD),
            ca_certs=ca_cert_path,      # ← 指定 CA 证书
            # verify_certs=True 是默认值，无需显式写
            retry_on_timeout=True,
            max_retries=3
        )

        index_name = "blog_articles"

        # 删除旧索引（确保新 mapping 生效）
        if es.indices.exists(index=index_name):
            es.indices.delete(index=index_name)
            self.stdout.write(f'已删除旧索引 "{index_name}"')

        # 创建新索引，带完整 mapping
        es.indices.create(index=index_name, body={
            "mappings": {
                "properties": {
                    "title": {"type": "text"},
                    "content": {"type": "text"},
                    "desc": {"type": "text"},
                    "blog_site_name": {"type": "keyword"},
                    "author": {"type": "keyword"},
                    "create_time": {"type": "date"}
                }
            }
        })

        # 同步所有文章
        articles = Article.objects.select_related('blog__userinfo').all()
        count = 0
        for article in articles:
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
            count += 1

        self.stdout.write(
            self.style.SUCCESS(f'成功同步 {count} 篇文章到 Elasticsearch 索引 "{index_name}"')
        )
