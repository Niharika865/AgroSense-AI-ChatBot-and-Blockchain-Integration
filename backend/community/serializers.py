from __future__ import annotations

from typing import Any
from rest_framework import serializers

from .models import Comment, Like, Post
from accounts.models import Buyer, Farmer


class PostCreateSerializer(serializers.Serializer):
	content = serializers.CharField(max_length=280)
	image_url = serializers.URLField(required=False, allow_blank=True)

	def create(self, validated_data: dict[str, Any]) -> Post:
		request = self.context["request"]
		user = request.user
		return Post.objects.create(
			author_type=getattr(user, "user_type"),
			author_id=getattr(user, "id"),
			content=validated_data["content"],
			image_url=validated_data.get("image_url", ""),
		)


class CommentCreateSerializer(serializers.Serializer):
	content = serializers.CharField(max_length=280)
	parent_comment_id = serializers.IntegerField(required=False)

	def create(self, validated_data: dict[str, Any]) -> Comment:
		request = self.context["request"]
		post: Post = self.context["post"]
		parent = None
		if "parent_comment_id" in validated_data:
			parent = Comment.objects.filter(
				id=validated_data["parent_comment_id"], post=post
			).first()
		return Comment.objects.create(
			post=post,
			author_type=getattr(request.user, "user_type"),
			author_id=getattr(request.user, "id"),
			content=validated_data["content"],
			parent_comment=parent,
		)


class LikeSerializer(serializers.Serializer):
	def create(self, validated_data: dict[str, Any]) -> Like:
		request = self.context["request"]
		post: Post = self.context["post"]
		like, _ = Like.objects.get_or_create(
			post=post,
			user_type=getattr(request.user, "user_type"),
			user_id=getattr(request.user, "id"),
		)
		return like


class ReplySerializer(serializers.ModelSerializer):
	class Meta:
		model = Comment
		fields = ["id", "content", "author_type", "author_id", "created_at"]


class CommentSerializer(serializers.ModelSerializer):
	replies = ReplySerializer(many=True, read_only=True)
	author_name = serializers.SerializerMethodField()

	class Meta:
		model = Comment
		fields = [
			"id",
			"content",
			"author_type",
			"author_id",
			"author_name",
			"created_at",
			"parent_comment",
			"replies",
		]

	def get_author_name(self, obj: Comment) -> str:
		try:
			if obj.author_type == "farmer":
				return Farmer.objects.get(id=obj.author_id).name
			elif obj.author_type == "buyer":
				return Buyer.objects.get(id=obj.author_id).name
		except (Farmer.DoesNotExist, Buyer.DoesNotExist):
			pass
		return "Unknown User"


class PostSerializer(serializers.ModelSerializer):
	like_count = serializers.IntegerField(read_only=True)
	comments = CommentSerializer(many=True, read_only=True)
	author_name = serializers.SerializerMethodField()

	class Meta:
		model = Post
		fields = [
			"id",
			"content",
			"image_url",
			"author_type",
			"author_id",
			"author_name",
			"created_at",
			"like_count",
			"comments",
		]

	def get_author_name(self, obj: Post) -> str:
		try:
			if obj.author_type == "farmer":
				return Farmer.objects.get(id=obj.author_id).name
			elif obj.author_type == "buyer":
				return Buyer.objects.get(id=obj.author_id).name
		except (Farmer.DoesNotExist, Buyer.DoesNotExist):
			pass
		return "Unknown User"


