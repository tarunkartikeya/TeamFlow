from django.urls import path
from .views import (
    SubscriptionPlanListView,
    SubscriptionPlanDetailView,
    CurrentSubscriptionView,
    cancel_subscription
)

urlpatterns = [
    path('plans/', SubscriptionPlanListView.as_view(), name='plan-list'),
    path('plans/<uuid:pk>/', SubscriptionPlanDetailView.as_view(), name='plan-detail'),
    path('current/', CurrentSubscriptionView.as_view(), name='subscription-current'),
    path('cancel/', cancel_subscription, name='subscription-cancel'),
]
