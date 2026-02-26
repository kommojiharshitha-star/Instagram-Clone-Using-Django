from django.urls import path
from . import views

app_name = 'posts'

urlpatterns = [
    path('', views.feed_view, name='feed'),
    path('explore/', views.explore_view, name='explore'),
    path('create/', views.create_post, name='create_post'),
    path('p/<int:pk>/', views.post_detail, name='post_detail'),
    path('p/<int:pk>/delete/', views.delete_post, name='delete_post'),
    path('p/<int:pk>/like/', views.like_post, name='like_post'),
    path('p/<int:pk>/save/', views.save_post, name='save_post'),
    path('saved/', views.saved_posts_view, name='saved_posts'),
    path('stories/create/', views.create_story, name='create_story'),
    path('tags/<str:name>/', views.hashtag_view, name='hashtag'),
]
