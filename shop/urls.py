from django.urls import path

from . import views

app_name = 'shop'

urlpatterns = [
    path('', views.home, name='home'),
    path('catalog/', views.product_list, name='product_list'),
    path('product/<int:id>/', views.product_detail, name='product_detail'),
    path('product/<int:id>/edit/', views.product_edit, name='product_edit'),
    path('product/<int:id>/delete/', views.product_delete, name='product_delete'),
    path('product/add/', views.product_create, name='product_create'),
    path('manage/', views.product_manage, name='product_manage'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('templates/', views.template_demo, name='template_demo'),
    path('favorites/', views.favorites, name='favorites'),
    path('favorites/<int:id>/', views.favorite_toggle, name='favorite_toggle'),
]
