from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path("", views.welcome, name="welcome"),
    path("feed/", views.feed, name="feed"),
    path("register/", views.register, name="register"),
    path("login/", auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("submit/", views.submit_report, name="submit_report"),
    path("submit/<int:pk>/edit/", views.submit_report, name="edit_report"),
    path("submit/<int:pk>/preview/", views.article_preview, name="article_preview"),
    path("submit/<int:pk>/publish/", views.publish_article, name="publish_article"),
    path("submissions/<int:pk>/delete/", views.delete_article, name="delete_article"),
    path("my-reports/", views.my_reports, name="my_reports"),
    path("profile/", views.profile, name="profile"),
    path("verify-claim/", views.verify_claim, name="verify_claim"),
    path("claims/<int:pk>/", views.claim_detail, name="claim_detail"),
    path("claims/<int:pk>/retry-assessment/", views.retry_claim_assessment, name="retry_claim_assessment"),
    path("reports/<int:pk>/", views.report_detail, name="report_detail"),
    path("review/", views.review_queue, name="review_queue"),
    path("review/<int:pk>/", views.review_report, name="review_report"),
    path("review/claim/<int:pk>/", views.review_claim, name="review_claim"),
]
