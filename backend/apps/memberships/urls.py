from django.urls import path
from .views import MemberListView, MemberDetailView, InviteMemberView, RoleListView

urlpatterns = [
    path('', MemberListView.as_view(), name='member-list'),
    path('invite/', InviteMemberView.as_view(), name='member-invite'),
    path('roles/', RoleListView.as_view(), name='role-list'),
    path('<uuid:pk>/', MemberDetailView.as_view(), name='member-detail'),
]
