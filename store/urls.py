from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),

    path('add-to-cart/<int:bag_id>/', views.add_to_cart, name='add_to_cart'),

    path('bag/<int:id>/', views.bag_detail, name='bag_detail'),
    path('more-bags/', views.more_bags, name='more_bags'),

    path('newsletter/', views.newsletter_view, name='newsletter'),
    path('newsletter-success/', views.newsletter_success_view, name='newsletter_success'),
    path('cart/', views.cart, name='cart'),
    path('remove-from-cart/<int:bag_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('sales-statistics/', views.sales_statistics, name='sales_statistics'),
    path('place_order/', views.place_order, name='place_order'),

]
