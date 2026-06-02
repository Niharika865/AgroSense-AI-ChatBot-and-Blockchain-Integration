from __future__ import annotations

from django.db.models import Count
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Post
from .serializers import (
	CommentCreateSerializer,
	LikeSerializer,
	PostCreateSerializer,
	PostSerializer,
)


class CreatePostView(APIView):
	permission_classes = [permissions.IsAuthenticated]

	def post(self, request):
		serializer = PostCreateSerializer(data=request.data, context={"request": request})
		serializer.is_valid(raise_exception=True)
		post = serializer.save()
		out = PostSerializer(
			post, context={"request": request, "include_comments": True}
		).data
		return Response(out, status=status.HTTP_201_CREATED)


class FeedView(APIView):
	permission_classes = [permissions.AllowAny]

	def get(self, request):
		qs = (
			Post.objects.all()
			.order_by("-created_at")
			.annotate(like_count=Count("likes"))
			.select_related()
		)
		data = PostSerializer(qs, context={"request": request}, many=True).data
		return Response(data)


class LikePostView(APIView):
	permission_classes = [permissions.IsAuthenticated]

	def post(self, request, post_id: int):
		post = Post.objects.filter(id=post_id).first()
		if not post:
			return Response({"detail": "Post not found"}, status=404)
		serializer = LikeSerializer(data={}, context={"request": request, "post": post})
		serializer.is_valid(raise_exception=True)
		serializer.save()
		return Response({"status": "liked"})


class UnlikePostView(APIView):
	permission_classes = [permissions.IsAuthenticated]

	def post(self, request, post_id: int):
		post = Post.objects.filter(id=post_id).first()
		if not post:
			return Response({"detail": "Post not found"}, status=404)
		post.likes.filter(
			user_type=getattr(request.user, "user_type"),
			user_id=getattr(request.user, "id"),
		).delete()
		return Response({"status": "unliked"})


class CommentPostView(APIView):
	permission_classes = [permissions.IsAuthenticated]

	def post(self, request, post_id: int):
		post = Post.objects.filter(id=post_id).first()
		if not post:
			return Response({"detail": "Post not found"}, status=404)
		serializer = CommentCreateSerializer(
			data=request.data, context={"request": request, "post": post}
		)
		serializer.is_valid(raise_exception=True)
		comment = serializer.save()
		return Response(
			{
				"id": comment.id,
				"content": comment.content,
				"author_type": comment.author_type,
				"author_id": comment.author_id,
				"created_at": comment.created_at,
				"parent_comment": comment.parent_comment_id,
			},
			status=status.HTTP_201_CREATED,
		)


