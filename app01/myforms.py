# -*- coding: utf-8 -*-
# @Time    : 2025/10/13 09:35
# @Author  : zhangdawei
# @Version : Python 3.13
# @File    : myforms.py
# @Software: PyCharm


from django import forms
from django.contrib.auth.models import User

from app01 import models
from app01 import utils
from django.contrib.auth.forms import AuthenticationForm

from app01.models import Category, Article, UserInfo


#注册使用的form表单
class RegisterForm(forms.Form):
    username = forms.CharField(
        label='用户名',
        max_length=150,
        min_length=3,
        error_messages={
            'required': '用户不能为空',
            'max_length': '用户名最大150位',
            'min_length': '用户名最小3位',
        },
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    email = forms.EmailField(
        label='邮箱',
        error_messages={
            'required': '邮箱不能为空',
            'invalid': '邮箱格式不正确',
        },
        widget=forms.EmailInput(attrs={'class': 'form-control'})
    )
    phone = forms.CharField(
        label='手机号',
        max_length=15,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '选填'})
    )
    password = forms.CharField(
        label='密码',
        min_length=6,
        error_messages={
            'required': '密码不能为空',
            'min_length': '密码最少6位',
        },
        widget=forms.PasswordInput(attrs={'class': 'form-control'})
    )
    confirm_password = forms.CharField(
        label='确认密码',
        error_messages={
            'required': '密码不能为空',
            'min_length': '密码最少6位',
        },
        widget=forms.PasswordInput(attrs={'class': 'form-control'})
    )
    # avatar = forms.ImageField(
    #     label='头像',
    #     required=False,
    #     widget=forms.FileInput(attrs={'class': 'form-control'}),
    #     help_text='支持 JPG/PNG/GIF，不超过 2MB'
    # )
    # avatar 字段保留，但 required=False，且不在注册时强制上传
    avatar = forms.ImageField(
        required=False,                    # 不是必填项
        validators=[utils.validate_image_file, utils.validate_file_size],
        widget=forms.ClearableFileInput(attrs={
            'class': 'form-control',
        }),
        label='头像（可选）',                # 友好提示
        error_messages={
            'invalid_image': '请上传一个有效的图片文件。文件可能不是图片，或已损坏。',
            'invalid': '请上传一个有效的图片文件。',
        },
        help_text='可选，之后可在个人资料中上传'  # 说明非必须
    )

    #局部钩子，校验用户名
    def clean_username(self):
        username = self.cleaned_data.get('username')
        if models.UserInfo.objects.filter(username=username).exists():
            raise forms.ValidationError('该用户名已存在。')
        return username

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if models.UserInfo.objects.filter(email=email).exists():
            raise forms.ValidationError('该邮箱已被注册。')
        return email

    #全局钩子，校验两次密码
    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')

        if password != confirm_password:
            raise forms.ValidationError('两次密码输入不一致。')
        return cleaned_data


#登录使用表单
class LoginForm(AuthenticationForm):
    captcha = forms.CharField(
        max_length=4,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '请输入验证码'
        }),
        label='验证码'
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = '用户名或邮箱'
        self.fields['username'].widget.attrs.update({'autofocus': True, 'class': 'form-control'})

        self.fields['password'].label = '密码'
        self.fields['password'].widget = forms.PasswordInput(attrs={'class': 'form-control'})
        self.fields['password'].error_messages.update({
            'required': '密码不能为空',
            'min_length': '密码最少需要6个字符',
        })

    error_messages = {
        'invalid_login': '用户名或密码错误。',
        'inactive': '此账户已被禁用。',
    }

#编辑功能表单
class ArticleForm(forms.ModelForm):
    # 允许选择已有分类，也可留空
    category = forms.ModelChoiceField(
        queryset=Category.objects.none(),  # 初始为空，视图中动态设置
        required=False,
        empty_label="请选择分类",
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    # 标签用多选（通过文本输入，后端处理）
    tags = forms.CharField(
        max_length=200,
        required=False,
        help_text="多个标签用英文逗号分隔，如：Python,Django,Web",
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )

    class Meta:
        model = Article
        fields = ['title', 'desc', 'content', 'category']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '文章标题'}),
            'desc': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '文章简介（255字以内）'}),
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 12}),
        }

    def __init__(self, *args, **kwargs):
        blog = kwargs.pop('blog', None)
        super().__init__(*args, **kwargs)
        if blog:
            self.fields['category'].queryset = Category.objects.filter(blog=blog)

#发表文章
class WriteForm(forms.ModelForm):
    category_name = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'list': 'category-options',
            'placeholder': '输入分类名称，或从下拉中选择'
        }),
        help_text="可选择已有分类，也可输入新分类名称"
    )

    tags = forms.CharField(
        max_length=200,
        required=False,
        help_text="多个标签用英文逗号分隔，如：Python,Django,Web",
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )

    class Meta:
        model = Article
        fields = ['title', 'content']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '请输入文章标题',
                # 不要加 'required': True
            }),
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 15,
                'placeholder': '使用 Markdown 编写文章内容...',
                # ❌ 删除 'required': True
            }),
        }
        labels = {
            'title': '标题',
            'content': '内容（支持 Markdown）',
        }

    def __init__(self, *args, **kwargs):
        self.blog = kwargs.pop('blog', None)
        super().__init__(*args, **kwargs)
        # 确保 content 字段不输出 HTML required 属性
        self.fields['content'].widget.attrs.pop('required', None)
        self.fields['title'].widget.attrs.pop('required', None)  # 可选，title 也可后端验证

        if self.blog:
            self.existing_categories = list(
                Category.objects.filter(blog=self.blog).values_list('name', flat=True)
            )
        else:
            self.existing_categories = []


#修改个人信息
class UserProfileForm(forms.ModelForm):
    phone = forms.CharField(
        max_length=15,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': '例如：13812345678'})
    )
    avatar = forms.ImageField(
        required=False,
        widget=forms.FileInput(attrs={'accept': 'image/*'})
    )

    class Meta:
        model = UserInfo  #  关键：必须是 UserInfo
        fields = ['email', 'phone', 'avatar']
        widgets = {
            'email': forms.EmailInput(attrs={'placeholder': 'your@email.com'}),
        }









