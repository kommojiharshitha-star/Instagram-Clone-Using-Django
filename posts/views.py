import re
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from datetime import timedelta

from .models import Post, PostImage, Comment, Story, Hashtag, SavedPost
from .forms import PostCreateForm, CommentForm
from users.models import CustomUser
from notifications.models import Notification


@login_required
def feed_view(request):
    """Main feed – posts from people you follow + your own posts."""
    following_users = request.user.following.all()
    posts = Post.objects.filter(
        user__in=list(following_users) + [request.user]
    ).prefetch_related('images', 'comments', 'likes').select_related('user').order_by('-created_at')[:50]

    # Stories (active ones from followed users)
    now = timezone.now()
    stories = Story.objects.filter(
        user__in=list(following_users),
        expires_at__gt=now
    ).select_related('user').order_by('-created_at')

    # Suggestions (users not followed)
    suggestions = CustomUser.objects.exclude(
        id__in=list(following_users.values_list('id', flat=True)) + [request.user.id]
    ).order_by('?')[:5]

    comment_form = CommentForm()

    context = {
        'posts': posts,
        'stories': stories,
        'suggestions': suggestions,
        'comment_form': comment_form,
    }
    return render(request, 'posts/feed.html', context)


@login_required
def create_post(request):
    if request.method == 'POST':
        form = PostCreateForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.user = request.user
            post.save()

            # Handle multiple images
            images = request.FILES.getlist('images')
            if not images:
                post.delete()
                messages.error(request, "Please select at least one image.")
                return render(request, 'posts/create_post.html', {'form': form})

            for i, img in enumerate(images):
                PostImage.objects.create(post=post, image=img, order=i)

            # Extract and save hashtags
            caption = form.cleaned_data.get('caption', '')
            hashtags = re.findall(r'#(\w+)', caption)
            for tag in hashtags:
                hashtag, _ = Hashtag.objects.get_or_create(name=tag.lower())
                hashtag.posts.add(post)

            messages.success(request, "Post created successfully!")
            return redirect('posts:feed')
    else:
        form = PostCreateForm()

    return render(request, 'posts/create_post.html', {'form': form})


@login_required
def post_detail(request, pk):
    post = get_object_or_404(Post, pk=pk)
    comments = post.comments.filter(parent=None).prefetch_related('replies', 'replies__user').select_related('user')
    comment_form = CommentForm()
    is_saved = SavedPost.objects.filter(user=request.user, post=post).exists()
    is_liked = post.likes.filter(id=request.user.id).exists()

    if request.method == 'POST':
        comment_form = CommentForm(request.POST)
        if comment_form.is_valid():
            comment = comment_form.save(commit=False)
            comment.post = post
            comment.user = request.user
            parent_id = request.POST.get('parent_id')
            if parent_id:
                comment.parent = get_object_or_404(Comment, pk=parent_id)
            comment.save()

            # Notify post owner
            if post.user != request.user:
                Notification.objects.create(
                    recipient=post.user,
                    sender=request.user,
                    notification_type='comment',
                    post=post,
                    comment=comment,
                )
            messages.success(request, "Comment added!")
            return redirect('posts:post_detail', pk=pk)

    context = {
        'post': post,
        'comments': comments,
        'comment_form': comment_form,
        'is_saved': is_saved,
        'is_liked': is_liked,
    }
    return render(request, 'posts/post_detail.html', context)


@login_required
def delete_post(request, pk):
    post = get_object_or_404(Post, pk=pk, user=request.user)
    if request.method == 'POST':
        post.delete()
        messages.success(request, "Post deleted.")
    return redirect('users:profile', username=request.user.username)


@login_required
def like_post(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if post.likes.filter(id=request.user.id).exists():
        post.likes.remove(request.user)
        liked = False
    else:
        post.likes.add(request.user)
        liked = True
        if post.user != request.user:
            Notification.objects.get_or_create(
                recipient=post.user,
                sender=request.user,
                notification_type='like',
                post=post,
            )

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'liked': liked, 'count': post.likes_count})
    return redirect(request.META.get('HTTP_REFERER', 'posts:feed'))


@login_required
def save_post(request, pk):
    post = get_object_or_404(Post, pk=pk)
    saved = SavedPost.objects.filter(user=request.user, post=post)
    if saved.exists():
        saved.delete()
        is_saved = False
    else:
        SavedPost.objects.create(user=request.user, post=post)
        is_saved = True

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'saved': is_saved})
    return redirect(request.META.get('HTTP_REFERER', 'posts:feed'))


@login_required
def saved_posts_view(request):
    saved = SavedPost.objects.filter(user=request.user).select_related('post').prefetch_related('post__images')
    posts = [sp.post for sp in saved]
    return render(request, 'posts/saved_posts.html', {'posts': posts})


@login_required
def create_story(request):
    if request.method == 'POST':
        image = request.FILES.get('image')
        caption = request.POST.get('caption', '')
        if image:
            Story.objects.create(
                user=request.user,
                image=image,
                caption=caption,
                expires_at=timezone.now() + timedelta(hours=24)
            )
            messages.success(request, "Story added!")
        return redirect('posts:feed')
    return render(request, 'posts/create_story.html')


@login_required
def explore_view(request):
    """Explore page – trending posts."""
    posts = Post.objects.all().prefetch_related('images').order_by('-likes')[:50]
    return render(request, 'posts/explore.html', {'posts': posts})


@login_required
def hashtag_view(request, name):
    hashtag = get_object_or_404(Hashtag, name=name.lower())
    posts = hashtag.posts.all().prefetch_related('images').order_by('-created_at')
    return render(request, 'posts/hashtag.html', {'hashtag': hashtag, 'posts': posts})
