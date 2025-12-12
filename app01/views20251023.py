from datetime import datetime

from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Count
from django.db.models.functions import ExtractMonth, ExtractYear
from django.http import JsonResponse
from django.shortcuts import render, redirect, HttpResponse, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from app01 import myforms
from app01 import models
from django.contrib import messages, auth
from django.contrib.auth import authenticate, login as auth_login
from app01 import utils
from app01.models import Article, Blog
from app01.utils import generate_captcha
from django.contrib.auth.decorators import login_required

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
    #     #print(article.blog.userinfo.username)
    #     print(article.blog.userinfo.email)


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

    # # 我的标签（带文章数）—— 基于当前筛选范围
    # tags = base_articles.values('tags__name') \
    #                     .annotate(article_count=Count('id')) \
    #                     .exclude(tags__name=None) \
    #                     .order_by('-article_count')
    #
    # # 随笔分类
    # categories = base_articles.values('category__name') \
    #                          .annotate(article_count=Count('id')) \
    #                          .order_by('-article_count')
    #
    # # 随笔档案
    # archives = base_articles.extra(select={
    #                 'year': 'YEAR(create_time)',
    #                 'month': 'MONTH(create_time)'
    #             }) \
    #             .values('year', 'month') \
    #             .annotate(count=Count('id')) \
    #             .order_by('-year', '-month')
    #
    # # 阅读排行榜
    # top_articles = base_articles.order_by('-up_num')[:5]

    context = {
        'author': user_obj,
        'blog': blog,
        'article_list': article_list,
        # 'tags': tags,
        # 'categories': categories,
        # 'archives': archives,
        # 'top_articles': top_articles,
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
    # print("文章标题:", article.title)
    # print("文章内容:", article.content)  # 看看是不是空的
    # print("创建时间:", article.create_time)
    if not article:
        return render(request, '404.html')

    # # === 我的标签 ===
    # tags = models.Article.objects.filter(blog=blog) \
    #                 .values('tags__name') \
    #                 .annotate(article_count=Count('id')) \
    #                 .exclude(tags__name=None) \
    #                 .order_by('-article_count')
    #
    # # === 随笔分类 ===
    # categories = models.Article.objects.filter(blog=blog) \
    #                          .values('category__name') \
    #                          .annotate(article_count=Count('id')) \
    #                          .order_by('-article_count')
    #
    # # === 随笔档案 === 使用 ExtractYear / ExtractMonth
    # archives = models.Article.objects.filter(blog=blog) \
    #             .annotate(
    #                 year=ExtractYear('create_time'),
    #                 month=ExtractMonth('create_time')
    #             ) \
    #             .values('year', 'month') \
    #             .annotate(count=Count('id')) \
    #             .order_by('-year', '-month')
    #
    # # === 阅读排行榜 ===
    # top_articles = models.Article.objects.filter(blog=blog) \
    #                     .order_by('-up_num')[:5]

    context = {
        'author': user_obj,
        'blog': blog,
        'article': article,           # 当前文章
        # 'tags': tags,
        # 'categories': categories,
        # 'archives': archives,
        # 'top_articles': top_articles,
        'now': datetime.now(),
    }

    return render(request, 'article_detail.html', context)


