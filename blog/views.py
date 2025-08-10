from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth import login
from django.contrib.sites.shortcuts import get_current_site
from django.template.loader import render_to_string
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.models import User
from django.contrib import messages
from django.core.paginator import Paginator
from django.urls import reverse
from django.conf import settings
from django.http import HttpResponse

from .models import Post, Category
from .forms import PostForm, CommentForm, RegisterForm

from django.contrib.auth.decorators import login_required


def index(request):
    qs = Post.objects.filter(status='published')

    q = request.GET.get('q')
    if q:
        qs = qs.filter(title__icontains=q) | qs.filter(content__icontains=q)

    cat = request.GET.get('category')
    if cat:
        qs = qs.filter(category__slug=cat)

    tag = request.GET.get('tag')
    if tag:
        qs = qs.filter(tags__name__in=[tag])

    paginator = Paginator(qs.distinct(), 5)  # 5 posts per page
    page = request.GET.get('page')
    posts = paginator.get_page(page)

    categories = Category.objects.all()

    return render(request, 'blog/index.html', {'posts': posts, 'categories': categories})


def post_detail(request, slug):
    post = get_object_or_404(Post, slug=slug, status='published')

    if request.method == 'POST':
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.post = post
            # by default comments need approval; but staff's comments auto-approved
            if request.user.is_staff:
                comment.approved = True
            comment.save()
            messages.success(request, 'Your comment has been submitted and awaits moderation.')
            return redirect(post.get_absolute_url())
    else:
        form = CommentForm()

    # social share urls
    absolute_url = request.build_absolute_uri(post.get_absolute_url())

    return render(request, 'blog/post_detail.html', {
        'post': post, 'form': form, 'absolute_url': absolute_url
    })


@login_required
def post_create(request):
    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            form.save_m2m()
            messages.success(request, 'Post saved.')
            return redirect(post.get_absolute_url())
    else:
        form = PostForm()
    return render(request, 'blog/post_form.html', {'form': form})


@login_required
def post_update(request, slug):
    post = get_object_or_404(Post, slug=slug)
    if request.user != post.author and not request.user.is_staff:
        messages.error(request, 'You do not have permission to edit this post.')
        return redirect(post.get_absolute_url())

    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES, instance=post)
        if form.is_valid():
            form.save()
            messages.success(request, 'Post updated.')
            return redirect(post.get_absolute_url())
    else:
        form = PostForm(instance=post)
    return render(request, 'blog/post_form.html', {'form': form, 'post': post})


def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            # send activation email
            current_site = get_current_site(request)
            subject = 'Activate your blog account'
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            activation_link = request.build_absolute_uri(reverse('activate', kwargs={'uidb64': uid, 'token': token}))
            message = render_to_string('blog/activation_email.html', {
                'user': user,
                'activation_link': activation_link,
                'domain': current_site.domain,
            })
            user.email_user(subject, message)
            messages.success(request, 'Please check the console (or your email) for the activation link.')
            return redirect('index')
    else:
        form = RegisterForm()
    return render(request, 'blog/register.html', {'form': form})


def activate(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        user.is_active = True
        user.save()
        login(request, user)
        messages.success(request, 'Your account has been activated.')
        return redirect('index')
    else:
        return HttpResponse('Activation link is invalid!')
