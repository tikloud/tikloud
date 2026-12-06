from django.urls import path

from .views import HomeView, PrivacyView, TermsView, waitlist_signup

app_name = "pages"

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("waitlist/", waitlist_signup, name="waitlist"),
    path("privacy/", PrivacyView.as_view(), name="privacy"),
    path("terms/", TermsView.as_view(), name="terms"),
]
