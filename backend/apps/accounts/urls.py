from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import RegisterView, TeamflowLoginView, LogoutView, ProfileView, PasswordResetRequestView

urlpatterns = [
    path('register/', RegisterView.as_view(), name='auth-register'),
    path('login/', TeamflowLoginView.as_view(), name='auth-login'),
    path('refresh/', TokenRefreshView.as_view(), name='auth-refresh'),
    path('logout/', LogoutView.as_view(), name='auth-logout'),
    path('profile/', ProfileView.as_view(), name='auth-profile'),
    path('password-reset/', PasswordResetRequestView.as_view(), name='auth-password-reset'),
]
