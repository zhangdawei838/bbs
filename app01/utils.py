# -*- coding: utf-8 -*-
# @Time    : 2025/10/13 14:42
# @Author  : zhangdawei
# @Version : Python 3.13
# @File    : utils.py
# @Software: PyCharm


import os
import uuid
from datetime import date


from django.http import JsonResponse
from django.utils import timezone
from django.core.exceptions import ValidationError

#es链接
from elasticsearch import Elasticsearch
from django.conf import settings

def get_es_client():
    # 构造 CA 证书的绝对路径（Django 项目根目录下的 static/ssl/...）
    ca_cert_path = os.path.join(settings.BASE_DIR, settings.ELASTICSEARCH_CA)

    return Elasticsearch(
        hosts=settings.ELASTICSEARCH_HOSTS,
        basic_auth=(settings.ELASTICSEARCH_USERNAME, settings.ELASTICSEARCH_PASSWORD),
        ca_certs=ca_cert_path,          # ← 指定 CA 证书路径
        verify_certs=True,              # ← 显式启用证书验证（默认就是 True，可省略）
        retry_on_timeout=True,
        max_retries=3
    )

#用户头像名字随机，放在当前日期文件夹下
def user_avatar_path(instance, filename):
    """
    自定义头像上传路径：
    media/avatar/2025-10-13/唯一文件名.jpg
    """
    # 获取文件后缀（保留原格式）
    #os.path.splitext(filename)-->就是('123', '.jpg')
    #[-1]就是后缀，如jpg
    #.lower()转小写
    #ext就是图片后缀名，如.jpg,.gif,.png，注意是有点
    ext = os.path.splitext(filename)[-1].lower()

    # 生成唯一文件名（如：abc123def456.jpg）
    unique_filename = f"{uuid.uuid4().hex}{ext}"

    # 获取当前日期作为目录名
    today = date.today()  # 格式：2025-10-13
    # 或者使用 timezone.now().date() 更安全（考虑时区）
    # today = timezone.now().date()

    # 返回完整路径  avatar/20251016/abc123def456.jpg
    return f"avatar/{today}/{unique_filename}"

#限制上传头像文件类型
def validate_image_file(value):
    valid_extensions = ['.jpg', '.jpeg', '.png', '.gif']  #一个范围

    #value.name：是这个文件的原始文件名（字符串），比如："avatar.jpg","photo.PNG","secret.txt"
    #os.path.splitext("avatar.jpg")[1]  → '.jpg'  注意有点
    ext = os.path.splitext(value.name)[1].lower()
    if ext not in valid_extensions:
        raise ValidationError('仅支持 JPG、PNG、GIF 格式图片。')

#限制上传头像文件大小
def validate_file_size(value):
    limit = 2 * 1024 * 1024  # 2MB
    if value.size > limit:
        raise ValidationError('文件大小不能超过 2MB。')
    #value.size 是上传文件对象自带的属性，表示文件的大小（单位：字节）
    #该文件的大小，单位为字节（bytes）


#登录验证码
import random
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO
import base64

#验证码生成接口
def generate_captcha():
    """生成验证码图片和文本"""
    # 验证码长度
    length = 4
    # 生成随机验证码文本
    chars = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    captcha_text = ''.join(random.choice(chars) for _ in range(length))
    # captcha_text=H5NS,得到4位码

    # 创建图片
    width, height = 120, 40
    image = Image.new('RGB', (width, height), (255, 255, 255))
    draw = ImageDraw.Draw(image)
    #draw是一个 ImageDraw.Draw 对象，相当于“画笔”
    #调用 draw.text()、draw.line()、draw.rectangle() 等方法

    # 字体（使用默认字体，您也可以指定路径）
    try:     #调用系统arial.ttf
        font = ImageFont.truetype("arial.ttf", 30)
    except IOError:   #如果系统没有
        font = ImageFont.load_default()

    # 绘制验证码文本
    text_width = draw.textlength(captcha_text, font=font)
    x = (width - text_width) / 2
    y = (height - 30) / 2
    draw.text((x, y), captcha_text, fill=(0, 0, 0), font=font)

    # 添加干扰线
    for _ in range(5):
        x1 = random.randint(0, width)
        y1 = random.randint(0, height)
        x2 = random.randint(0, width)
        y2 = random.randint(0, height)
        draw.line((x1, y1, x2, y2), fill=(random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)),
                  width=1)

    # 添加噪点
    for _ in range(50):
        x = random.randint(0, width)
        y = random.randint(0, height)
        draw.point((x, y), fill=(random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)))

    # 将图片转换为 base64
    buffer = BytesIO()
    image.save(buffer, format='PNG')
    img_str = base64.b64encode(buffer.getvalue()).decode()

    return captcha_text, img_str   #返回4位验证码和背景图片


#自动提取文本简介
import re
from markdown import markdown
import bleach

def extract_desc_from_markdown(md_content, max_length=150):
    """
    从 Markdown 内容中提取干净的纯文本简介
    """
    if not md_content:
        return ""

    # 1. 转为 HTML
    html = markdown(md_content, output_format='html')

    # 2. 使用 bleach 清理所有 HTML 标签，只保留文本
    clean_text = bleach.clean(html, tags=[], strip=True)

    # 3. 合并连续空白字符（包括换行、制表符等）
    clean_text = re.sub(r'\s+', ' ', clean_text).strip()

    # 4. 截断到指定长度
    if len(clean_text) > max_length:
        clean_text = clean_text[:max_length].rsplit(' ', 1)[0] + '...'  # 尽量在空格处截断

    return clean_text













