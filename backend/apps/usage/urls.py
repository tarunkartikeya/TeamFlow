from django.urls import path
from .views import UsageCounterListView, UsageRecordListView, usage_analytics

urlpatterns = [
    path('counters/', UsageCounterListView.as_view(), name='usage-counters'),
    path('records/', UsageRecordListView.as_view(), name='usage-records'),
    path('analytics/', usage_analytics, name='usage-analytics'),
]
