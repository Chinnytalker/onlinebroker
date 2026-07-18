"""Authentication backend allowing login with either email or username."""

from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models import Q


class EmailOrUsernameBackend(ModelBackend):
    """Authenticate against username OR email (case-insensitive)."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        User = get_user_model()
        identifier = username or kwargs.get('email')
        if not identifier or password is None:
            return None

        try:
            user = User.objects.get(Q(username__iexact=identifier) | Q(email__iexact=identifier))
        except User.DoesNotExist:
            # Run the hasher once to keep timing consistent (mitigate user enumeration).
            User().set_password(password)
            return None
        except User.MultipleObjectsReturned:
            # A username that equals another account's email — prefer exact email.
            user = (
                User.objects.filter(email__iexact=identifier).first()
                or User.objects.filter(username__iexact=identifier).first()
            )

        if user and user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
