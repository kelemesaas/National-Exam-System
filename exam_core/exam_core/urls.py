from django.contrib import admin
from django.urls import path
from exam_api import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.portal_home, name='home'),
    path('api/institution/', views.institution_login_or_register, name='institution'),
    path('api/active-exam/', views.get_active_exam, name='active_exam'),
    path('api/publish-exam/', views.publish_exam, name='publish_exam'),
    path('api/submit-exam/', views.submit_exam, name='submit_exam'),
    path('api/results/', views.get_results, name='get_results'),
]
