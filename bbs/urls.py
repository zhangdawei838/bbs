"""
URL configuration for bbs project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.shortcuts import redirect
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework_simplejwt.views import TokenRefreshView, TokenObtainPairView

from app01 import views



from django.conf import settings
from django.conf.urls.static import static
from django import utils
from django.contrib.auth import views as auth_views
from django.views.generic import RedirectView




urlpatterns = [
    path('admin/', admin.site.urls),
    #访问/转到/home
    path('', RedirectView.as_view(url='/home/', permanent=True)),
    #首页
    path('home/', views.home, name='home'),
    #注册
    path('register/', views.register, name='register'),
    #登录
    path('login/', views.login, name='login'),
    #验证码刷新
    path('generate_captcha/', views.generate_captcha_view, name='generate_captcha'),
    #登录后修改密码
    path('set_password/', views.set_password, name='set_password'),
    #退出登录
    path('logout/', views.logout, name='logout'),
    #个人站点
    path('blog/<str:username>/', views.user_blog_home, name='user_blog_home'),  # 用户博客首页
    # 文章详情页
    path('blog/<str:username>/p/<int:article_id>/', views.article_detail, name='article_detail'),
    #点赞点踩
    path('article/<int:article_id>/vote/', views.article_vote, name='article_vote'),
    #评论功能
    path('article/<int:article_id>/comment/', views.post_comment, name='post_comment'),
    #后台管理
    path('backend_admin/', views.backend_admin, name='backend_admin'),
    #后台用户管理功能
    path('backend/users/', views.user_manage, name='user_manage'),
    #博客编辑功能
    path('blog/<str:username>/edit/<int:article_id>/', views.edit_article, name='edit_article'),
    #博客删除功能
    path('blog/<str:username>/delete/<int:article_id>/', views.delete_article, name='delete_article'),
    #写文章
    path('blog/<str:username>/write/', views.write_article, name='write_article'),
    #上传图片
    path('upload-image/', views.upload_image, name='upload_image'),
    path('user/<str:username>/edit_profile/', views.edit_profile, name='edit_profile'),
    #搜索功能
    path('search/', views.search_view, name='search'),
    #重复提交表单练习
    path('bd/', views.bd, name='bd'),

    # JWT 登录
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # API 主路由
    path('api/', include('app01.urls')),

    # API 文档
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),

]

# 开发环境：提供 media 文件服务
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)











