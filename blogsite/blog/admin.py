from django.contrib import admin
from .models import Blog, Category, Comment, Like, BlogView

# This line is the "magic" that makes the Add portal appear
admin.site.register(Blog)
admin.site.register(Category)
admin.site.register(Comment)
admin.site.register(Like)
admin.site.register(BlogView)