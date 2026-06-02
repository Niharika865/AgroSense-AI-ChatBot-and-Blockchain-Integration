from __future__ import annotations

from django.db import models
from django.utils import timezone


class TimeStampedModel(models.Model):
	created_at = models.DateTimeField(default=timezone.now, editable=False)
	updated_at = models.DateTimeField(auto_now=True)

	class Meta:
		abstract = True


class Post(TimeStampedModel):
	AUTHOR_TYPE_FARMER = "farmer"
	AUTHOR_TYPE_BUYER = "buyer"
	AUTHOR_TYPE_CHOICES = [
		(AUTHOR_TYPE_FARMER, "Farmer"),
		(AUTHOR_TYPE_BUYER, "Buyer"),
	]

	author_type = models.CharField(max_length=10, choices=AUTHOR_TYPE_CHOICES)
	author_id = models.PositiveIntegerField()
	content = models.CharField(max_length=280)
	image_url = models.URLField(blank=True)

	def __str__(self) -> str:  # pragma: no cover
		return f"Post<{self.id}> by {self.author_type}:{self.author_id}"


class Comment(TimeStampedModel):
	post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="comments")
	author_type = models.CharField(max_length=10, choices=Post.AUTHOR_TYPE_CHOICES)
	author_id = models.PositiveIntegerField()
	content = models.CharField(max_length=280)
	parent_comment = models.ForeignKey(
		"self", null=True, blank=True, on_delete=models.CASCADE, related_name="replies"
	)

	def __str__(self) -> str:  # pragma: no cover
		return f"Comment<{self.id}> on Post<{self.post_id}>"


class Like(models.Model):
	post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="likes")
	user_type = models.CharField(max_length=10, choices=Post.AUTHOR_TYPE_CHOICES)
	user_id = models.PositiveIntegerField()
	created_at = models.DateTimeField(default=timezone.now, editable=False)

	class Meta:
		constraints = [
			models.UniqueConstraint(
				fields=["post", "user_type", "user_id"], name="unique_like_per_user"
			)
		]


