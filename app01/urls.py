# -*- coding: utf-8 -*-
# @Time    : 2025/11/5 16:57
# @Author  : zhangdawei
# @Version : Python 3.13
# @File    : urls.py
# @Software: PyCharm


# app01/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
from .views import RegisterView

router = DefaultRouter()
router.register(r'articles', views.ArticleViewSet, basename='article')

# 嵌套路由：文章下的评论
article_router = DefaultRouter()
article_router.register(r'comments', views.CommentViewSet, basename='article-comments')

urlpatterns = [
    path('', include(router.urls)),
    path('articles/<int:article_pk>/', include(article_router.urls)),
    path('register/', RegisterView.as_view(), name='register'),
]





