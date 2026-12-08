"""
전체 주소 연결 (config/urls.py)
  - /admin/ : 관리자 페이지 (python manage.py createsuperuser 로 계정 만들기)
  - 나머지 주소는 cook/urls.py 에서 관리
"""
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from . import views

app_name = 'board'

urlpatterns = [
    path('blist/', views.blist,name='blist'),
    path('bview/<int:id>', views.bview,name='bview'),
]

# 개발 중(DEBUG=True)에는 업로드한 사진(media)을 Django 가 직접 보여 줌
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
