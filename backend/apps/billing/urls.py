from django.urls import path
from .views import (
    InvoiceListView,
    InvoiceDetailView,
    download_invoice_pdf,
    export_invoices_csv,
    PaymentListView,
    create_checkout_session,
    dev_mock_upgrade
)

urlpatterns = [
    path('invoices/', InvoiceListView.as_view(), name='invoice-list'),
    path('invoices/<uuid:pk>/', InvoiceDetailView.as_view(), name='invoice-detail'),
    path('invoices/<uuid:pk>/download/', download_invoice_pdf, name='invoice-download-pdf'),
    path('invoices/export/csv/', export_invoices_csv, name='invoice-export-csv'),
    path('payments/', PaymentListView.as_view(), name='payment-list'),
    path('checkout/', create_checkout_session, name='billing-checkout'),
    path('dev-upgrade/', dev_mock_upgrade, name='billing-dev-upgrade'),
]
