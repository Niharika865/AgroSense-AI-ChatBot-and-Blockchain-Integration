from __future__ import annotations

from types import SimpleNamespace
from typing import Optional, Tuple

from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed

from .models import AuthToken, Buyer, Farmer


class TokenAuthentication(BaseAuthentication):
	def authenticate(self, request) -> Optional[Tuple[object, Optional[object]]]:
		auth = get_authorization_header(request).split()
		if not auth:
			return None
		if auth[0].lower() != b"token" or len(auth) != 2:
			raise AuthenticationFailed("Invalid token header. Use: Authorization: Token <token>")
		key = auth[1].decode("utf-8")
		try:
			token = AuthToken.objects.get(key=key)
		except AuthToken.DoesNotExist:
			raise AuthenticationFailed("Invalid token")

		if token.user_type == AuthToken.USER_TYPE_FARMER:
			user = Farmer.objects.filter(id=token.user_id).first()
		else:
			user = Buyer.objects.filter(id=token.user_id).first()
		if not user:
			raise AuthenticationFailed("User not found")

		request.auth = token
		user_proxy = SimpleNamespace(
			id=user.id,
			name=getattr(user, "name", ""),
			email=getattr(user, "email", ""),
			user_type=token.user_type,
			is_authenticated=True,
			_instance=user,
		)
		return user_proxy, token


