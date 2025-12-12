import os
import uuid
from datetime import datetime

import markdown
from django.conf import settings
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db import transaction, IntegrityError
from django.db.models import Count
from django.db.models.functions import ExtractMonth, ExtractYear
from django.http import JsonResponse
from django.shortcuts import render, redirect, HttpResponse, get_object_or_404
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods, require_POST
from rest_framework.response import Response
from rest_framework.views import APIView

from app01 import myforms, serializers
from app01 import models
from django.contrib import messages, auth
from django.contrib.auth import authenticate, login as auth_login
from app01 import utils
from app01.models import Article, Blog, UpAndDown, Comment, UserInfo, Article2Tag, Tag, Category
from app01.myforms import ArticleForm, WriteForm, UserProfileForm
from app01.utils import generate_captcha, extract_desc_from_markdown, get_es_client
from django.contrib.auth.decorators import login_required
from utils.MyPageNation import Pagination
# Create your views here.


#验证码刷新
@require_http_methods(["GET"])  #装饰器，是有执行
def generate_captcha_view(request):
    """专门用于 AJAX 获取新验证码的视图"""
    captcha_text, captcha_img_data = utils.generate_captcha() #得到4位验证码和背景图片
    request.session['captcha_text'] = captcha_text.upper()  # 把4位验证码存入 session
    return JsonResponse({
        'captcha_image': captcha_img_data  # base64 字符串
    })   #给前端captcha_image使用

#注册功能
def register(request):
    if request.method == 'POST':
        form = myforms.RegisterForm(request.POST, request.FILES)
        #request.POST：普通文本字段数据（如用户名、密码）
        #request.FILES：上传的文件数据（如头像图片）只有同时传入这两个参数，才能正确处理包含文件上传的表单。

        if form.is_valid():
            # 获取 cleaned_data
            # 当你使用 Django 的表单系统来处理用户提交的数据时，
            # Django 会自动对这些数据进行清洗（clean），验证其有效性，
            # 并将清洗后的数据存储在 form.cleaned_data 字典中。
            username = form.cleaned_data.get('username')
            email = form.cleaned_data.get('email')
            phone = form.cleaned_data.get('phone')
            password = form.cleaned_data.get('password')
            avatar = form.cleaned_data.get('avatar')  # 可能为 None

            # 创建用户（注意：密码要加密）#存入数据库表UserInfo中
            user = models.UserInfo.objects.create_user(
                username=username,
                email=email,
                password=password,
                phone=phone,
            )

            #avatar头像单独存储
            # 处理头像   create_user 只管人，不管图；头像要另存，.save() 才入库
            if avatar:
                # 注意：FileField 需要保存文件路径
                user.avatar.save(avatar.name, avatar, save=True)
            else:
                # 如果没上传头像，使用默认头像（模型中已设 default，可省略）
                pass

            # 注册成功提示
            #使用 Django 的 消息框架
            #前端模板中可用 {% if messages %}{% for msg in messages %}...{% endfor %}{% endif %} 显示
            messages.success(request, f'欢迎，{username}！注册成功，请登录。')

            # 可选：自动登录用户
            # auth_login(request, user)
            # return redirect('home')  # 跳转首页

            # 推荐：跳转到登录页
            #return HttpResponse("okokokokokokok")
            return redirect('login')  # 确保你有 name='login' 的 URL

        else:
            # 表单验证失败，form.errors 会自动传给模板
            pass

    else:
        form = myforms.RegisterForm()

    return render(request, 'register.html', {'form': form})


#登录功能
def login(request):
    captcha_image = None

    if request.method == 'POST':
        # 获取 session 中的验证码
        #从当前用户的 session 中取出之前生成并保存的正确验证码文本
        correct_captcha = request.session.get('captcha_text')

        #获取用户在登录表单中输入的验证码
        user_input_captcha = request.POST.get('captcha', '').upper()

        # 验证验证码是否正确
        if not correct_captcha or user_input_captcha != correct_captcha:
            form = myforms.LoginForm(data=request.POST)
            form.add_error('captcha', '验证码错误')
        else:
            form = myforms.LoginForm(data=request.POST)
            if form.is_valid():
                user = form.get_user()
                auth.login(request, user)
                return redirect('home')
                #return HttpResponse("我是首页！！")
    else:
        form = myforms.LoginForm()

    # 无论 GET 或 POST 失败，都生成新验证码
    captcha_text, captcha_img_data = utils.generate_captcha()  #生成验证码和背景图片
    request.session['captcha_text'] = captcha_text.upper()  # 存入 session
    captcha_image = captcha_img_data

    return render(request, 'login.html', {
        'form': form,
        'captcha_image': captcha_image
    })


#首页
def home(request):
    # 优化查询：预加载 blog 和 category，预取 tags
    # article_list = models.Article.objects.select_related('blog', 'category') \
    #                                     .prefetch_related('tags') \
    #                                     .order_by('-create_time')
    '''
    就能高效地获取：
        文章本身
        所属博客（Blog）
        博客的主人（UserInfo）
        分类（Category）
        所有标签（Tag）
    可以获获取这些表里面所有字段
    '''
    article_list = models.Article.objects.select_related('blog__userinfo', 'category') \
                                        .prefetch_related('tags') \
                                        .order_by('-create_time')
    #想取userinfo表里面username:
    # for article in article_list:
    #     print(article.blog.userinfo.username)
    #     #print(article.blog.userinfo.email)


    # 分页：每页显示 10 篇文章
    paginator = Paginator(article_list, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'home.html', {'page_obj': page_obj})

#登录后修改密码功能
@login_required(login_url='/login/')
def set_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(user=request.user, data=request.POST)
        if form.is_valid():
            form.save()
            return JsonResponse({
                'success': True,
                'message': '密码修改成功！'
            })
        else:
            return JsonResponse({
                'success': False,
                'error': '密码不正确或新密码无效。'
            }, status=400)
    # GET 请求时，不返回页面，因为是模态框
    # 如果你想支持直接访问 URL，可以返回一个页面
    return JsonResponse({'success': False, 'error': '非法请求'}, status=400)

#退出登录
def logout(request):
    auth.logout(request)

    return redirect('home')

#个人站点
def user_blog_home(request, username):
    # 获取用户对象
    user_obj = models.UserInfo.objects.filter(username=username).first()
    if not user_obj:
        return render(request, '404.html')

    blog = user_obj.blog
    if not blog:
        return render(request, '404.html')

    # 获取筛选参数
    category_name = request.GET.get('category')
    tag_name = request.GET.get('tag')           # 新增：标签筛选
    archive_year = request.GET.get('archive_year')
    archive_month = request.GET.get('archive_month')

    # 构建基础文章查询集
    base_articles = models.Article.objects.filter(blog=blog)

    # 多条件筛选（可组合，但通常一次只用一个）
    if category_name:
        base_articles = base_articles.filter(category__name=category_name)
    if tag_name:
        base_articles = base_articles.filter(tags__name=tag_name)
    if archive_year and archive_month:
        base_articles = base_articles.filter(
            create_time__year=archive_year,
            create_time__month=archive_month
        )

    # 最终文章列表
    article_list = base_articles.order_by('-create_time').distinct()

    context = {
        'author': user_obj,
        'blog': blog,
        'article_list': article_list,
        'now': timezone.now(),

        # 当前筛选状态（用于高亮）
        'current_category': category_name,
        'current_tag': tag_name,
        'current_archive_year': archive_year,
        'current_archive_month': archive_month,
    }

    return render(request, 'user_blog.html', context)

#文章详情页
def article_detail(request, username, article_id):
    # 获取用户对象
    user_obj = models.UserInfo.objects.filter(username=username).first()
    if not user_obj:
        return render(request, '404.html')

    # 获取用户的博客对象
    blog = user_obj.blog
    if not blog:
        return render(request, '404.html')

    # 获取指定文章，确保属于该用户的博客
    article = models.Article.objects.filter(id=article_id, blog=blog).first()
    if not article:
        return render(request, '404.html')

    # 获取评论（根评论 + 子评论）
    comments = article.comments \
        .filter(parent=None) \
        .select_related('user') \
        .prefetch_related('comment_set__user') \
        .order_by('-comment_time')

    # 将 Markdown 转为 HTML
    content_html = markdown.markdown(
        article.content,
        extensions=[
            'markdown.extensions.extra',  # ✅ 包含 fenced_code（即 ``` 代码块）、表格、nl2br 等
            'markdown.extensions.codehilite',  # ✅ 语法高亮（注意：全小写！）
            'markdown.extensions.toc',  # ✅ 自动生成目录
        ]
    )

    # 构建完整上下文
    context = {
        'author': user_obj,
        'blog': blog,
        'article': article,
        'comments': comments,
        'now': timezone.now(),  # ✅ 更符合 Django 时区设置
        'content_html': content_html,
    }

    return render(request, 'article_detail.html', context)

# #点赞点踩功能
# @login_required  #Django 装饰器，表示 只有已登录用户才能访问这个视图
# @require_POST  #确保该视图 只能通过 POST 方法调用（不能用 GET、PUT 等）
# def article_vote(request, article_id):  #article_id：从 URL 路径中捕获的参数，比如 /article/123/vote/ 中的 123
#     # 方式 1：使用 .objects.filter().first()（推荐，不抛异常）
#     article = Article.objects.filter(id=article_id).first()
#     #可以到的数据--id:5	title:《Django入门》	up_num:10
#
#     if not article:
#         return render(request, '404.html')
#
#     vote_type = request.POST.get('type')   #request.POST 是一个类字典对象，包含所有 POST 表单数据
#     # .get('type') 安全地获取键为 'type' 的值（如果不存在，返回 None 而不是报错）
#     # 前端传的是 'up' 或 'down'
#     if vote_type not in ['up', 'down']:
#         return render(request, '404.html')
#
#     # 简单实现：直接增加计数（后续可扩展防重复）
#     if vote_type == 'up':   #如果up，赞
#         article.up_num += 1   #数据属性article.up_num +1
#     else:
#         article.down_num += 1    #数据属性article.down_num +1
#
#     article.save(update_fields=['up_num', 'down_num'])  # 保存数据，优化：只更新指定字段
#
#     # 返回一个 JSON 响应，包含更新后的数字
#     # 前端 JS 收到后，会用 data.up_num 和 data.down_num 更新页面上的数字
#     # 状态码默认是 200 OK
#     return JsonResponse({
#         'up_num': article.up_num,
#         'down_num': article.down_num,
#     })


#点赞点踩功能
#校验用户是否登录（已由 @login_required 实现）
#判断当前文章是否是当前用户自己写的（不能点自己的文章）
#判断当前用户是否已经给当前文章点过赞或点踩（不能重复点）
@login_required
@require_POST
def article_vote(request, article_id):
    # 获取文章（使用 get_object_or_404 更规范）
    article = get_object_or_404(Article, id=article_id)

    # 1. 判断是否是用户自己的文章
    if article.blog and article.blog.userinfo == request.user:
        return JsonResponse({
            'error': '不能给自己文章点赞或点踩！'
        }, status=400)

    # 2. 判断用户是否已经点过（查 UpAndDown 表）
    existing_vote = UpAndDown.objects.filter(user=request.user, article=article).first()
    if existing_vote:
        return JsonResponse({
            'error': '你已经点过赞或点踩了，不能重复操作！'
        }, status=400)

    # 3. 获取操作类型
    vote_type = request.POST.get('type')
    if vote_type not in ['up', 'down']:
        return JsonResponse({'error': '无效的操作类型'}, status=400)

    # 4. 创建记录并更新计数
    is_up = (vote_type == 'up')
    UpAndDown.objects.create(user=request.user, article=article, is_up=is_up)

    if is_up:
        article.up_num += 1
    else:
        article.down_num += 1

    article.save(update_fields=['up_num', 'down_num'])

    return JsonResponse({
        'up_num': article.up_num,
        'down_num': article.down_num,
    })

from django.db.models import F
#评论功能
@login_required
@require_POST
def post_comment(request, article_id):
    """
    提交评论（支持根评论和子评论）
    """

    #------#第1步：获取文章对象
    #判断文章是否存在，如果id=2，就是Article表中id为2的那行数据
    #article就是那行数据对象，例如：
    # 比如数据是：
    # id	 title	      content	        up_num	create_time   ..
    # 5	  《Django入门》	  "Django is..."	 10	    8.19          ..
    #
    # print(article.title)        # 输出：《Django入门》
    # print(article.up_num)       # 输出：10
    # print(article.create_time)  # 输出：创建时间（datetime 对象）
    # print(article.blog.site_name)  # 通过外键访问博客站点名称
    article = get_object_or_404(Article, id=article_id)

    # ------#第2步：获取评论内容
    #前端定义的formData.append('content', content)，后端可以拿到
    content = request.POST.get('content', '').strip()

    # ------#第3步：获取父评论 ID（用于回复）
    #回复某条评论，前端会传 parent_id=5
    parent_id = request.POST.get('parent_id')  # 可选，为空表示根评论

    # ------#第4步：校验评论内容
    if not content:  #如果没有评论内容
        return JsonResponse({'error': '评论内容不能为空'}, status=400)

    # ------#第5步：处理父评论（如果是回复）
    # 如果有 parent_id，验证父评论是否存在且属于当前文章
    parent_comment = None
    if parent_id:
        try:
            parent_comment = Comment.objects.get(id=parent_id, article=article)
        except Comment.DoesNotExist:
            return JsonResponse({'error': '父评论不存在'}, status=400)

    # 创建评论
    # with transaction.atomic(),开启 数据库事务：确保“创建评论”和“更新评论数”要么都成功，要么都失败。
    # 避免出现“评论创建了，但计数没加”的数据不一致问题。
    with transaction.atomic():
        comment = Comment.objects.create(     #创建新的 Comment 对象并保存到数据库
            user=request.user,
            article=article,
            content=content,
            parent=parent_comment
        )
        # 更新文章评论数
        Article.objects.filter(id=article_id).update(comment_num=F('comment_num') + 1)

    # 返回新评论数据（用于前端动态插入）
    return JsonResponse({
        'id': comment.id,
        'user': comment.user.username,
        'avatar': comment.user.avatar.url if comment.user.avatar else '/media/avatar/default.png',
        'content': comment.content,
        'create_time': comment.comment_time.strftime('%Y年%m月%d日 %H:%M'),
        'is_root': parent_comment is None,
        'parent_id': parent_id,
    })
    ##id   	comment.id	新评论的数据库 ID
    #user	comment.user.username	评论者用户名
    #avatar	comment.user.avatar.url 或默认路径	用户头像 URL
    #content	comment.content	评论原文
    #create_time	comment.comment_time 格式化	友好显示的时间
    #is_root	parent_comment is None	是否为根评论
    #parent_id	原始 request.POST.get('parent_id')	回复的父评论 ID（字符串或 null）

#后台管理
@login_required
def backend_admin(request):
    return render(request, 'backend/backend_admin.html')

#后台管理用户管理
@login_required()
def user_manage(request):
    if request.method == "POST":

        #得到前端定义的name="user_id",name="action"
        user_id = request.POST.get("user_id")
        action = request.POST.get("action")

        # 获取UserInfo表信息
        user = get_object_or_404(UserInfo, id=user_id)

        # 前端定义了：
        # <button type="submit" name="action" value="toggle_active"
        # <button type="submit" name="action" value="toggle_superuser"
        # <button type="submit" name="action" value="update_info"
        if action == "toggle_active":  #是否禁用用户
            user.is_active = not user.is_active   #is_active数据库中的属性
            user.save()
            status = "启用" if user.is_active else "禁用"
            messages.success(request, f"用户 {user.username} 已{status}。")
        elif action == "toggle_superuser":    #是否是超级用户
            user.is_superuser = not user.is_superuser  #is_superuser数据库中的属性
            user.save()
            status = "设为超级用户" if user.is_superuser else "取消超级用户"
            messages.success(request, f"用户 {user.username} 已{status}。")
        elif action == "update_info":
            email = request.POST.get('email')
            phone = request.POST.get('phone')
            if email:
                user.email = email    #数据库中的email属性
            if phone:
                user.phone = phone    #数据库中的phone属性
            user.save()
            messages.success(request, f"用户 {user.username} 的邮箱和手机号已更新。")

        return redirect('user_manage')

    users_list = UserInfo.objects.all().order_by('-create_time')  #得到所有数据

    # 分页设置
    # 获取当前页码
    current_page = request.GET.get('page', 1)
    try:
        current_page = int(current_page)
    except Exception:
        current_page = 1

    # 实例化分页器
    paginator = Pagination(
        current_page=current_page,
        total_count=users_list.count(),
        url_prefix='/backend/users/',  # 注意：要和你的URL匹配
        per_page=10,
        max_page_num=11
    )

    # 切片取数据
    page_queryset = users_list[paginator.start:paginator.end]

    return render(request, 'backend/user_manage.html', {
        'users': page_queryset,
        'page_html': paginator.page_html(),
        'total_count': paginator.total_count,
        'total_page': paginator.total_page,
    })
    #page_queryset 是一个 QuerySet 的切片结果（本质上是一个 QuerySet 或 list，取决于 Django 版本），
    # 它包含当前页的所有 UserInfo 模型实例。

    # # 分页设置
    # paginator = Paginator(users_list, 10)  # 每页显示10条记录
    # page = request.GET.get('page')
    # try:
    #     users = paginator.page(page)
    # except PageNotAnInteger:
    #     # 如果page不是整数，则显示第一页
    #     users = paginator.page(1)
    # except EmptyPage:
    #     # 如果page超出范围，则显示最后一页
    #     users = paginator.page(paginator.num_pages)
    #
    # return render(request, 'backend/user_manage.html', {'users': users})

#博客编辑功能
@login_required
def edit_article(request, username, article_id):
    # 获取文章
    # get_object_or_404:快捷函数,它内部会调用 Model.objects.get(**kwargs).
    # 172.16.136.238:8080/blog/article/999
    # 查找Article表里面是否有id=999的条目
    article = get_object_or_404(Article, id=article_id)

    # 权限校验：必须是文章所属博客的主人
    #hasattr检查当前登录用户 request.user 是否有 blog 这个属性
    #或者用户的博客是否等于这篇文章所属的博客,两个条件都满足
    if not hasattr(request.user, 'blog') or request.user.blog != article.blog:
        raise PermissionDenied("你没有权限编辑此文章")   #抛出 Django 的 PermissionDenied 异常

    if request.method == 'POST':
        form = ArticleForm(request.POST, blog=request.user.blog, instance=article)
        if form.is_valid():
            article = form.save()

            # 处理标签
            tag_names = form.cleaned_data.get('tags', '').strip()
            # 清空旧标签关系
            Article2Tag.objects.filter(article=article).delete()

            if tag_names:
                tag_list = [name.strip() for name in tag_names.split(',') if name.strip()]
                for name in tag_list:
                    # 获取或创建标签（属于当前用户的博客）
                    tag, created = Tag.objects.get_or_create(
                        name=name,
                        blog=request.user.blog
                    )
                    # 建立关联
                    Article2Tag.objects.get_or_create(article=article, tag=tag)

            messages.success(request, '文章更新成功！')
            return redirect('user_blog_home', username=request.user.username)
        else:
            messages.error(request, '表单有误，请检查。')
    else:
        # 初始化表单
        form = ArticleForm(blog=request.user.blog, instance=article)

        # 预填充标签（用逗号拼接）
        initial_tags = ','.join(article.tags.values_list('name', flat=True))
        form.fields['tags'].initial = initial_tags

    return render(request, 'blog/edit_article.html', {
        'form': form,
        'article': article
    })

#博客删除功能
@login_required
def delete_article(request, username, article_id):
    article = get_object_or_404(Article, id=article_id)

    # 权限校验
    if not hasattr(request.user, 'blog') or request.user.blog != article.blog:
        raise PermissionDenied("你没有权限删除此文章")

    if request.method == 'POST':
        article.delete()
        messages.success(request, '文章已删除！')
        return redirect('user_blog_home', username=request.user.username)

    # GET 请求：显示确认页面
    return render(request, 'blog/confirm_delete.html', {'article': article})


# #写文章功能
# @login_required
# def write_article(request, username):
#     if request.user.username != username:
#         return render(request, '404.html', status=404)
#
#     try:
#         blog = request.user.blog
#     except models.Blog.DoesNotExist:
#         return render(request, '404.html', {'error': '您尚未创建个人博客，无法发表文章。'})
#
#     existing_categories = list(
#         Category.objects.filter(blog=blog).values_list('name', flat=True)
#     )
#
#     if request.method == 'POST':
#         form = WriteForm(request.POST, blog=blog)
#         if form.is_valid():
#             content = form.cleaned_data.get('content', '').strip()
#             if not content:
#                 form.add_error('content', '文章内容不能为空。')
#             else:
#                 try:
#                     article = form.save(commit=False)
#                     article.blog = blog
#                     article.create_time = timezone.now()
#
#                     # 处理分类
#                     cat_name = form.cleaned_data.get('category_name', '').strip()
#                     if cat_name:
#                         category, created = Category.objects.get_or_create(
#                             blog=blog,
#                             name=cat_name
#                         )
#                         article.category = category
#                     else:
#                         article.category = None
#
#                     article.save()
#
#                     # 自动生成简介
#                     article.desc = article.content[:100] + ('...' if len(article.content) > 100 else '')
#                     article.save(update_fields=['desc'])
#
#                     # 处理标签
#                     tags_str = form.cleaned_data.get('tags', '').strip()
#                     if tags_str:
#                         tag_names = [t.strip() for t in tags_str.split(',') if t.strip()]
#                         tag_objects = []
#                         for name in tag_names:
#                             tag, created = models.Tag.objects.get_or_create(name=name)
#                             tag_objects.append(tag)
#                         article.tags.set(tag_objects)
#                     else:
#                         article.tags.clear()
#
#                     return redirect('article_detail', username=username, article_id=article.id)
#
#                 except Exception as e:
#                     form.add_error(None, '保存文章时发生错误，请稍后重试。')
#     else:
#         form = WriteForm(blog=blog)
#
#     return render(request, 'blog/write_article.html', {
#         'form': form,
#         'author': request.user,
#         'existing_categories': existing_categories  # 传给模板用于 datalist
#     })

#写文章功能
@login_required
def write_article(request, username):
    if request.user.username != username:
        return render(request, '404.html', status=404)

    try:
        blog = request.user.blog
    except models.Blog.DoesNotExist:
        return render(request, '404.html', {'error': '您尚未创建个人博客，无法发表文章。'})

    existing_categories = list(
        Category.objects.filter(blog=blog).values_list('name', flat=True)
    )

    if request.method == 'POST':
        form = WriteForm(request.POST, blog=blog)
        if form.is_valid():
            content = form.cleaned_data.get('content', '').strip()
            if not content:
                form.add_error('content', '文章内容不能为空。')
            else:
                try:
                    article = form.save(commit=False)
                    article.blog = blog
                    article.create_time = timezone.now()

                    # 处理分类
                    cat_name = form.cleaned_data.get('category_name', '').strip()
                    if cat_name:
                        category, created = Category.objects.get_or_create(
                            blog=blog,
                            name=cat_name
                        )
                        article.category = category
                    else:
                        article.category = None

                    # 先保存 article（因为 desc 依赖 content，而 content 已存在）
                    article.save()

                    # ✅ 自动生成干净的简介（关键修改！）
                    article.desc = extract_desc_from_markdown(article.content, max_length=150)
                    article.save(update_fields=['desc'])

                    # 处理标签
                    tags_str = form.cleaned_data.get('tags', '').strip()
                    if tags_str:
                        tag_names = [t.strip() for t in tags_str.split(',') if t.strip()]
                        tag_objects = []
                        for name in tag_names:
                            tag, created = models.Tag.objects.get_or_create(name=name)
                            tag_objects.append(tag)
                        article.tags.set(tag_objects)
                    else:
                        article.tags.clear()

                    return redirect('article_detail', username=username, article_id=article.id)

                except Exception as e:
                    form.add_error(None, '保存文章时发生错误，请稍后重试。')
    else:
        form = WriteForm(blog=blog)

    return render(request, 'blog/write_article.html', {
        'form': form,
        'author': request.user,
        'existing_categories': existing_categories
    })


#上传图片功能：
@csrf_exempt
@login_required
def upload_image(request):
    if request.method != 'POST':
        return JsonResponse({'error': '仅支持 POST 请求'}, status=405)

    image = request.FILES.get('image') #从请求中获取上传的文件，键名为image。
    if not image:
        return JsonResponse({'error': '未提供图片'}, status=400)

    # 验证文件类型
    allowed_types = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
    if image.content_type not in allowed_types:
        return JsonResponse({'error': '仅支持 JPG/PNG/GIF/WebP 格式'}, status=400)

    # 限制文件大小（例如 10MB）
    if image.size > 10 * 1024 * 1024:
        return JsonResponse({'error': '图片不能超过 10MB'}, status=400)

    # 获取当前日期目录名：20251103
    date_str = datetime.now().strftime('%Y%m%d')

    # 文件扩展名
    ext = image.name.split('.')[-1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"

    # 构建带日期的保存路径：media/articles/20251103/
    upload_dir = os.path.join(settings.MEDIA_ROOT, 'articles', date_str)
    os.makedirs(upload_dir, exist_ok=True)  # 自动创建目录

    # 保存文件
    file_path = os.path.join(upload_dir, filename)
    with open(file_path, 'wb+') as f:
        for chunk in image.chunks():
            f.write(chunk)

    # 返回完整 URL（用于 Markdown）
    image_url = f"{settings.MEDIA_URL}articles/{date_str}/{filename}"
    full_url = request.build_absolute_uri(image_url)

    return JsonResponse({
        'success': True,
        'url': full_url
    })

#修改用户个人信息
@login_required
def edit_profile(request, username):
    if request.user.username != username:
        messages.error(request, "你无权编辑他人的资料。")
        return redirect('user_blog_home')

    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "个人信息更新成功！")
            return redirect('user_blog_home', username=username)  # 假设你有这个 URL
    else:
        form = UserProfileForm(instance=request.user)
        #print("准备渲染模板，form=", form)

    return render(request, 'edit_profile.html', {'form': form})

#搜索功能：
def search_view(request):
    query = request.GET.get('q', '').strip()
    results = []
    error = None

    if query:
        try:
            es = get_es_client()
            resp = es.search(
                index="blog_articles",
                body={
                    "query": {
                        "multi_match": {
                            "query": query,
                            "fields": ["title^3", "content", "desc", "author"],  # ← 添加 "author"
                            "type": "best_fields",
                            "fuzziness": "AUTO"
                        }
                    },
                    "highlight": {
                        "fields": {
                            "title": {"pre_tags": ["<mark>"], "post_tags": ["</mark>"]},
                            "content": {
                                "pre_tags": ["<mark>"],
                                "post_tags": ["</mark>"],
                                "fragment_size": 150,
                                "number_of_fragments": 2
                            }
                            # 注意：author 不高亮（通常不需要）
                        }
                    },
                    "sort": [{"create_time": {"order": "desc"}}],
                    "size": 20
                }
            )

            for hit in resp['hits']['hits']:
                source = hit['_source']
                highlight = hit.get('highlight', {})
                results.append({
                    'id': hit['_id'],
                    'title': ''.join(highlight.get('title', [source['title']])) if highlight.get('title') else source['title'],
                    'excerpt': '...'.join(highlight.get('content', [source['content'][:200]])),
                    'blog_site_name': source.get('blog_site_name', ''),
                    'author': source.get('author', ''),  # 可选：用于前端展示作者
                    'create_time': source['create_time'],
                    'url': f"/blog/{source['blog_site_name']}/p/{hit['_id']}/"  # 根据你实际路由调整
                })

        except Exception as e:
            # 可选：记录日志
            # print("ES Error:", e)
            error = "搜索服务暂时不可用，请稍后再试。"

    return render(request, 'search_results.html', {
        'query': query,
        'results': results,
        'error': error,
        'now': timezone.now(),
    })



#表单重复提交测试
def bd(request):

    if request.method == 'POST':
        print(request.POST)   #<QueryDict: {}>
        print(request.body)    #b'{"username":"wangfen","password":"123"}'
        print(request.data)   # {'username': 'wangfen', 'password': '123'}
        print(request.data.get('username'))  #wangfen
        print(request.data.get('password'))  #123
        print(request.content_type)  #application/json
        return HttpResponse('你提交了数据！')

    return render(request, 'bd.html')


#DRF
from rest_framework.viewsets import ModelViewSet, ReadOnlyModelViewSet
from rest_framework.permissions import IsAuthenticated, AllowAny
from .models import Article, Comment
from .serializers import ArticleListSerializer, ArticleDetailSerializer, CommentSerializer, RegisterSerializer


class ArticleViewSet(ModelViewSet):
    permission_classes = [IsAuthenticated]
    queryset = Article.objects.select_related('blog__userinfo', 'category').prefetch_related('tags')

    def get_serializer_class(self):
        if self.action == 'list':
            return ArticleListSerializer
        return ArticleDetailSerializer

    def perform_create(self, serializer):
        # 自动关联当前用户的 blog
        try:
            blog = self.request.user.blog
            serializer.save(blog=blog)
        except AttributeError:
            raise serializers.ValidationError("用户没有博客，无法发布文章")


class CommentViewSet(ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = CommentSerializer

    def get_queryset(self):
        return Comment.objects.select_related('user', 'article').filter(article_id=self.kwargs.get('article_pk'))

    def perform_create(self, serializer):
        article_id = self.kwargs['article_pk']
        serializer.save(user=self.request.user, article_id=article_id)



#用户api
class RegisterView(APIView):
    permission_classes = [AllowAny]  # 允许任何人注册
    serializer_class = RegisterSerializer

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response({
                "message": "注册成功",
                "user_id": user.id,
                "username": user.username
            }, status=201)
        return Response(serializer.errors, status=400)



































