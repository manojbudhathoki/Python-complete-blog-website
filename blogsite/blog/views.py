from django.shortcuts import render, get_object_or_404, redirect
from .models import Blog, BlogView, Like
from .forms import BlogForm, CommentForm
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.core.paginator import Paginator
from django.db.models import Q
from .models import Blog, BlogView, Like, Category
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.forms import UserCreationForm
from django.urls import reverse_lazy
from django.views import generic


class SignUpView(generic.CreateView):
    form_class = UserCreationForm
    success_url = reverse_lazy('login')
    template_name = 'registration/signup.html'

def get_client_ip(request):
    x_forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    return x_forwarded.split(',')[0] if x_forwarded else request.META.get('REMOTE_ADDR')


# Blog List
def blog_list(request):
    query = request.GET.get('q')
    category = request.GET.get('category')
    tag = request.GET.get('tag')

    blogs = Blog.objects.all().order_by('-created_at')

    # 🔎 Search
    if query:
        blogs = blogs.filter(
            Q(title__icontains=query) |
            Q(content__icontains=query)
        )

    # 📂 Filter by category
    if category:
        blogs = blogs.filter(category__name=category)

    # 🏷️ Filter by tag
    if tag:
        blogs = blogs.filter(tags__name__in=[tag])

    # 📄 Pagination
    paginator = Paginator(blogs, 5)  # 5 blogs per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = Category.objects.all()

    return render(request, 'blog/list.html', {
        'page_obj': page_obj,
        'categories': categories
    })


# Blog Detail + View Count + Comments
def blog_detail(request, pk):
    blog = get_object_or_404(Blog, pk=pk)

    ip = get_client_ip(request)
    if not BlogView.objects.filter(blog=blog, ip_address=ip).exists():
        BlogView.objects.create(blog=blog, ip_address=ip)
        blog.views += 1
        blog.save()

    comments = blog.comments.all().order_by('-created_at') 
    
    form = CommentForm()# Initialize the empty form for the GET request

    if request.method == "POST":
        # Only allow logged-in NON-staff users to comment
        if request.user.is_authenticated and not request.user.is_staff:
            form = CommentForm(request.POST)
            if form.is_valid():
                comment = form.save(commit=False)
                comment.blog = blog
                comment.user = request.user
                comment.save()
                return redirect('blog_detail', pk=pk)
        else:
            # If admin tries to post, we just refresh or show an error
            return redirect('blog_detail', pk=pk)
        pass

    return render(request, 'blog/detail.html', {
        'blog': blog,
        'comments': comments,
        'form': form, # <--- CRITICAL: This must be sent to the template
    })


# Create Blog
@staff_member_required
def blog_create(request):
    form = BlogForm(request.POST or None)
    if form.is_valid():
        blog = form.save(commit=False)
        blog.author = request.user
        blog.save()
        return redirect('blog_list')
    return render(request, 'blog/form.html', {'form': form})


# Update Blog
@staff_member_required
def blog_update(request, pk):
    blog = get_object_or_404(Blog, pk=pk)

    if request.user != blog.author:
        return redirect('blog_list')

    form = BlogForm(request.POST or None, instance=blog)
    if form.is_valid():
        form.save()
        return redirect('blog_detail', pk=pk)

    return render(request, 'blog/form.html', {'form': form})


# Delete Blog
@staff_member_required
def blog_delete(request, pk):
    blog = get_object_or_404(Blog, pk=pk)

    if request.method == "POST":
        blog.delete()
        return redirect('blog_list')

    return render(request, 'blog/confirm_delete.html', {'blog': blog})


# Like System
@login_required
def like_blog(request, pk):
    blog = get_object_or_404(Blog, pk=pk)

    like, created = Like.objects.get_or_create(blog=blog, user=request.user)

    if not created:
        like.delete()  # toggle unlike

    return redirect('blog_detail', pk=pk)