# -*- coding: utf-8 -*-
# @Time    : 2025/10/16 13:56
# @Author  : zhangdawei
# @Version : Python 3.13
# @File    : jilu-test.py
# @Software: PyCharm

#导入 Django 的表单模块，用于定义和处理表单。
from django import forms
from app01 import models
from app01 import utils
#导入 Django 内置的登录表单类 AuthenticationForm，它默认处理用户名和密码验证。我们继承它来扩展功能（比如添加验证码）。
from django.contrib.auth.forms import AuthenticationForm

#注册使用的form表单
#定义一个名为 RegisterForm 的普通表单类，继承自 forms.Form，用于处理用户注册逻辑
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
    '''
    CharField: 字符串字段。
    label='用户名': 表单字段的标签名，在模板中显示为“用户名”。
    max_length=150: 最大长度 150 字符（与 Django 默认 User 模型一致）。
    min_length=3: 最小长度 3 字符。
    error_messages: 自定义错误提示消息：
        'required': 用户未输入时提示。
        'max_length' 和 'min_length': 长度不符合时提示。
    widget=forms.TextInput(...): 控制该字段在 HTML 中如何渲染。
    attrs={'class': 'form-control'}: 给 <input> 添加 CSS 类 form-control（常用于 Bootstrap 样式）。
    '''




    email = forms.EmailField(
        label='邮箱',
        error_messages={
            'required': '邮箱不能为空',
            'invalid': '邮箱格式不正确',
        },
        widget=forms.EmailInput(attrs={'class': 'form-control'})
    )
    '''
    EmailField: 专门用于邮箱的字段，自动验证邮箱格式。
    error_messages['invalid']: 当邮箱格式错误时显示“邮箱格式不正确”。
    '''

    phone = forms.CharField(
        label='手机号',
        max_length=15,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '选填'})
    )
    '''
    required=False: 表示此字段可选，用户可以不填。
    placeholder='选填': 在输入框内显示灰色提示文字“选填”。
    '''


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
    '''
    ImageField: 专门用于上传图像文件，会检查是否为有效图片。
    required=False: 头像不是注册时必须上传的。
    validators=[...]: 使用自定义验证器：
        validate_image_file: 验证是否是合法图像类型（如 JPG/PNG/GIF）。
        validate_file_size: 验证文件大小不超过 2MB。
    widget=forms.ClearableFileInput: 提供一个带“清除”选项的文件选择控件（Django 默认用于 ImageField）。
    help_text: 显示在字段下方的辅助说明文字。
    '''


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
        'invalid_login': '用户名或密码错误。请注意，两者都区分大小写。',
        'inactive': '此账户已被禁用。',
    }













