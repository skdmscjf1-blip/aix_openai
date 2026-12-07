
from django.urls import path,include
from . import views

app_name = 'cook'

urlpatterns = [
    path('aicook/', views.aicook,name='aicook'),
    path('image_read/', views.image_read,name='image_read'),
    path('result_cook/', views.result_cook,name='result_cook'),
]
