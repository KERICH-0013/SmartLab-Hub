from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model
from django.db.models import Q

UserModel = get_user_model()

class EmailOrUsernameBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        if username is None:
            username = kwargs.get(UserModel.USERNAME_FIELD)
        # Use filter().first() to avoid MultipleObjectsReturned
        user = UserModel.objects.filter(Q(username=username) | Q(email=username)).first()
        if user and user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None