import uuid
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.http import JsonResponse
from django.db.models import Q

from .models import CustomUser, Follow, EmailVerificationToken
from .forms import RegisterForm, ProfileEditForm
from notifications.models import Notification


def register_view(request):
    if request.user.is_authenticated:
        return redirect('posts:feed')
    
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = True  # Set False to require email verification
            user.save()
            
            # Send welcome / verification email via Google SMTP
            try:
                token = str(uuid.uuid4())
                EmailVerificationToken.objects.create(user=user, token=token)
                verification_link = f"{request.scheme}://{request.get_host()}/users/verify-email/{token}/"
                
                send_mail(
                    subject='Welcome to Instagram Clone – Verify your email',
                    message=f"""
Hi {user.first_name or user.username},

Welcome to Instagram Clone! Please verify your email address by clicking the link below:

{verification_link}

If you did not sign up, please ignore this email.

– The Instagram Clone Team
                    """,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email],
                    fail_silently=True,
                )
                messages.success(request, f"Account created! A verification email has been sent to {user.email}.")
            except Exception as e:
                messages.warning(request, f"Account created! Could not send verification email: {e}")
            
            login(request, user)
            return redirect('posts:feed')
    else:
        form = RegisterForm()
    
    return render(request, 'registration/register.html', {'form': form})


def verify_email(request, token):
    try:
        token_obj = EmailVerificationToken.objects.get(token=token)
        token_obj.user.email_verified = True
        token_obj.user.save()
        token_obj.delete()
        messages.success(request, "Email verified successfully!")
    except EmailVerificationToken.DoesNotExist:
        messages.error(request, "Invalid or expired verification token.")
    return redirect('posts:feed')


@login_required
def profile_view(request, username):
    profile_user = get_object_or_404(CustomUser, username=username)
    is_own_profile = request.user == profile_user
    is_following = request.user.is_following(profile_user) if not is_own_profile else False
    
    posts = profile_user.posts.all().order_by('-created_at')
    
    context = {
        'profile_user': profile_user,
        'posts': posts,
        'is_own_profile': is_own_profile,
        'is_following': is_following,
        'followers_count': profile_user.followers_count,
        'following_count': profile_user.following_count,
        'posts_count': profile_user.posts_count,
    }
    return render(request, 'users/profile.html', context)


@login_required
def edit_profile_view(request):
    if request.method == 'POST':
        form = ProfileEditForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated successfully!")
            return redirect('users:profile', username=request.user.username)
    else:
        form = ProfileEditForm(instance=request.user)
    
    return render(request, 'users/edit_profile.html', {'form': form})


@login_required
def follow_toggle(request, username):
    target_user = get_object_or_404(CustomUser, username=username)
    
    if request.user == target_user:
        return JsonResponse({'error': 'Cannot follow yourself'}, status=400)
    
    follow_obj = Follow.objects.filter(follower=request.user, following=target_user)
    
    if follow_obj.exists():
        follow_obj.delete()
        is_following = False
        action = 'unfollowed'
    else:
        Follow.objects.create(follower=request.user, following=target_user)
        is_following = True
        action = 'followed'
        # Create follow notification
        Notification.objects.get_or_create(
            recipient=target_user,
            sender=request.user,
            notification_type='follow',
        )
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'is_following': is_following,
            'action': action,
            'followers_count': target_user.followers_count,
        })
    
    return redirect('users:profile', username=username)


@login_required
def followers_list(request, username):
    profile_user = get_object_or_404(CustomUser, username=username)
    followers = profile_user.followers.all()
    return render(request, 'users/followers_list.html', {
        'profile_user': profile_user,
        'users_list': followers,
        'list_type': 'Followers'
    })


@login_required
def following_list(request, username):
    profile_user = get_object_or_404(CustomUser, username=username)
    following = profile_user.following.all()
    return render(request, 'users/followers_list.html', {
        'profile_user': profile_user,
        'users_list': following,
        'list_type': 'Following'
    })


@login_required
def search_users(request):
    query = request.GET.get('q', '')
    users = []
    if query:
        users = CustomUser.objects.filter(
            Q(username__icontains=query) | Q(first_name__icontains=query)
        ).exclude(id=request.user.id)[:20]
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        data = [{
            'username': u.username,
            'full_name': u.get_full_name() or u.username,
            'profile_picture': u.profile_picture.url if u.profile_picture else '',
            'url': u.get_absolute_url(),
        } for u in users]
        return JsonResponse({'users': data})
    
    return render(request, 'users/search.html', {'users': users, 'query': query})


@login_required
def send_password_reset_email(request):
    """Custom password reset via Google SMTP."""
    if request.method == 'POST':
        email = request.POST.get('email')
        try:
            user = CustomUser.objects.get(email=email)
            token = str(uuid.uuid4())
            from .models import PasswordResetToken
            PasswordResetToken.objects.create(user=user, token=token)
            reset_link = f"{request.scheme}://{request.get_host()}/accounts/reset/{token}/confirm/"
            
            send_mail(
                subject='Password Reset – Instagram Clone',
                message=f"""
Hi {user.first_name or user.username},

You requested a password reset. Click the link below to reset your password:

{reset_link}

This link is valid for 24 hours. If you did not request this, ignore this email.

– The Instagram Clone Team
                """,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[email],
                fail_silently=False,
            )
            messages.success(request, "Password reset email sent!")
        except CustomUser.DoesNotExist:
            messages.error(request, "No account found with that email.")
        except Exception as e:
            messages.error(request, f"Failed to send email: {e}")
    
    return redirect('users:forgot_password')


def forgot_password_view(request):
    return render(request, 'registration/forgot_password.html')
