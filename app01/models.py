from django.db import models

# Create your models here.

from django.db import models
from django.contrib.auth.models import AbstractUser

from django.contrib.auth.models import AbstractUser
from django.db import models
from app01 import utils

class UserInfo(AbstractUser):
    phone = models.CharField(verbose_name='手机号', max_length=15, null=True, blank=True)
    avatar = models.FileField(
        #upload_to='avatar/',
        upload_to=utils.user_avatar_path,
        default='avatar/default.png',
        verbose_name='用户头像'
    )
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    # 注意：添加 related_name 避免冲突
    groups = models.ManyToManyField(
        to='auth.Group',
        verbose_name='用户组',
        blank=True,
        help_text='The groups this user belongs to.',
        related_name='user_info_groups',  # ✅ 唯一反向名
        related_query_name='user_info_group',
    )
    user_permissions = models.ManyToManyField(
        to='auth.Permission',
        verbose_name='用户权限',
        blank=True,
        help_text='Specific permissions for this user.',
        related_name='user_info_user_permissions',  # ✅ 唯一反向名
        related_query_name='user_info_user_permission',
    )

    blog = models.OneToOneField(
        to='Blog',
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        verbose_name='个人博客站点'
    )

    class Meta:
        verbose_name = '用户信息'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.username


class Blog(models.Model):
    """
    博客站点信息，每个用户对应一个博客
    """
    site_name = models.CharField(verbose_name='站点名称', max_length=32)
    site_title = models.CharField(verbose_name='站点标题', max_length=32)
    site_theme = models.CharField(verbose_name='站点样式', max_length=64)  # 存储 CSS/JS 路径

    class Meta:
        verbose_name = '博客站点'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.site_name


class Category(models.Model):
    """
    文章分类，属于某个博客
    """
    name = models.CharField(verbose_name='文章分类', max_length=32)
    blog = models.ForeignKey(
        to='Blog',
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        verbose_name='所属站点'
    )

    class Meta:
        verbose_name = '文章分类'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.name


class Tag(models.Model):
    """
    文章标签，属于某个博客
    """
    name = models.CharField(verbose_name='文章标签', max_length=32)
    blog = models.ForeignKey(
        to='Blog',
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        verbose_name='所属站点'
    )

    class Meta:
        verbose_name = '文章标签'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.name


class Article(models.Model):
    """
    文章主表
    """
    title = models.CharField(verbose_name='文章标题', max_length=64)
    desc = models.CharField(verbose_name='文章简介', max_length=255)
    content = models.TextField(verbose_name='文章内容', blank=True) # 大文本内容使用 TextField
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    # 统计字段
    up_num = models.BigIntegerField(verbose_name='点赞数', default=0)
    down_num = models.BigIntegerField(verbose_name='点踩数', default=0)
    comment_num = models.BigIntegerField(verbose_name='评论数', default=0)

    # 外键关系
    blog = models.ForeignKey(
        to='Blog',
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        verbose_name='所属站点'
    )
    category = models.ForeignKey(
        to='Category',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,  # 分类删除时设为空，保留文章
        verbose_name='文章分类'
    )
    tags = models.ManyToManyField(
        to='Tag',
        through='Article2Tag',
        through_fields=('article', 'tag'),
        related_name='articles',  # 反向查询：tag.articles.all()
        verbose_name='文章标签'
    )

    class Meta:
        verbose_name = '文章'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.title


class Article2Tag(models.Model):
    """
    文章与标签的多对多关系表（中间表）
    """
    article = models.ForeignKey(to='Article', on_delete=models.CASCADE)
    tag = models.ForeignKey(to='Tag', on_delete=models.CASCADE)

    class Meta:
        unique_together = ('article', 'tag')  # 防止重复关联
        verbose_name = '文章标签关系'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'{self.article.title} - {self.tag.name}'


class UpAndDown(models.Model):
    """
    点赞/点踩记录
    """
    user = models.ForeignKey(to='UserInfo', on_delete=models.CASCADE, verbose_name='用户')
    article = models.ForeignKey(to='Article', on_delete=models.CASCADE, verbose_name='文章')
    is_up = models.BooleanField(verbose_name='是否点赞', help_text='True: 点赞, False: 点踩')

    class Meta:
        unique_together = ('user', 'article')  # 一个用户只能对一篇文章操作一次
        verbose_name = '点赞点踩记录'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'{self.user.username} - {self.article.title} - {"点赞" if self.is_up else "点踩"}'


class Comment(models.Model):
    """
    评论系统，支持嵌套评论（自关联）
    """
    user = models.ForeignKey(to='UserInfo', on_delete=models.CASCADE, verbose_name='评论用户')
    article = models.ForeignKey(
        to='Article',
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name='所属文章'
    )
    content = models.CharField(verbose_name='评论内容', max_length=255)
    comment_time = models.DateTimeField(auto_now_add=True, verbose_name='评论时间')

    # 自关联，实现评论回复功能
    parent = models.ForeignKey(
        to='self',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name='父级评论',
        help_text='如果是根评论，则为空'
    )

    class Meta:
        verbose_name = '评论'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'评论[{self.id}] by {self.user.username}: {self.content[:20]}...'












