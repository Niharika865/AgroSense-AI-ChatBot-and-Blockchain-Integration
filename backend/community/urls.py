from django.urls import path
from .views import CreatePostView, FeedView, LikePostView, UnlikePostView, CommentPostView

urlpatterns = [
	path("community/posts", CreatePostView.as_view(), name="create-post"),
	path("community/feed", FeedView.as_view(), name="community-feed"),
	path("community/posts/<int:post_id>/like", LikePostView.as_view(), name="like-post"),
	path("community/posts/<int:post_id>/unlike", UnlikePostView.as_view(), name="unlike-post"),
	path("community/posts/<int:post_id>/comments", CommentPostView.as_view(), name="comment-post"),
]


