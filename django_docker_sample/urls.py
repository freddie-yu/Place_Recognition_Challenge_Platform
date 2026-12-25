from django.contrib import admin
from django.contrib.auth import views as auth
from django.urls import path
from challenge import views
urlpatterns = [
    path("admin/",admin.site.urls),
    path("login/",auth.LoginView.as_view(template_name="challenge/login.html"),name="login"),
    path("logout/",auth.LogoutView.as_view(),name="logout"),
    path("",views.home,name="home"),
    path("health/live/",views.live), path("health/ready/",views.ready),
    path("challenges/<int:pk>/submit/",views.submit,name="submit"),
    path("challenges/<int:pk>/leaderboard/",views.leaderboard,name="leaderboard"),
    path("api/challenges/<int:pk>/leaderboard/",views.leaderboard_api,name="leaderboard_api"),
    path("submissions/<uuid:pk>/",views.detail,name="detail"),
    path("submissions/<uuid:pk>/download/",views.download,name="download"),
    path("submissions/<uuid:pk>/<str:action>/",views.decision,name="decision"),
]
