# -*- coding: utf-8 -*-
# @Time    : 2025/11/5 16:53
# @Author  : zhangdawei
# @Version : Python 3.13
# @File    : serializers.py
# @Software: PyCharm
from django.contrib.auth.password_validation import validate_password
# app01/serializers.py
from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field  # ← 新增导入
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import UserInfo, Blog, Article, Comment, Tag, Category


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserInfo
        fields = ['id', 'username', 'phone', 'avatar', 'create_time']
        read_only_fields = ['id', 'create_time']


class BlogSerializer(serializers.ModelSerializer):
    owner = serializers.CharField(source='userinfo.username', read_only=True)

    class Meta:
        model = Blog
        fields = ['id', 'site_name', 'site_title', 'site_theme', 'owner']


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ['id', 'name']


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name']


class ArticleListSerializer(serializers.ModelSerializer):
    author = serializers.CharField(source='blog.userinfo.username', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    tag_names = serializers.SerializerMethodField()

    class Meta:
        model = Article
        fields = [
            'id', 'title', 'desc', 'author', 'create_time',
            'up_num', 'comment_num', 'category_name', 'tag_names'
        ]

    @extend_schema_field(serializers.ListField(child=serializers.CharField()))
    def get_tag_names(self, obj):
        return [tag.name for tag in obj.tags.all()]


class ArticleDetailSerializer(ArticleListSerializer):
    content = serializers.CharField()
    tags = TagSerializer(many=True, read_only=True)
    category = CategorySerializer(read_only=True)

    class Meta(ArticleListSerializer.Meta):
        fields = ArticleListSerializer.Meta.fields + ['content', 'tags', 'category']


class CommentSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    parent = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Comment
        fields = ['id', 'user', 'content', 'comment_time', 'parent']
        read_only_fields = ['id', 'comment_time']

#用户
class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = UserInfo
        fields = ('username', 'password', 'password2', 'phone')

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({"password": "两次密码不一致"})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password2')

        # 1. 先创建 Blog（不需要关联用户，因为 Blog 不知道 UserInfo）
        blog = Blog.objects.create(
            site_name=f"{validated_data['username']}的博客",
            site_title=f"欢迎来到{validated_data['username']}的博客",
            site_theme="default.css"
        )

        # 2. 再创建用户，并把 blog 关联上去
        user = UserInfo.objects.create_user(
            username=validated_data['username'],
            password=validated_data['password'],
            phone=validated_data.get('phone'),
            blog=blog  # ← 关键：通过 UserInfo 的 blog 字段关联
        )

        return user









