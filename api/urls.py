# api/urls.py
from django.urls import path
from . import views
from .recommendation_views import (
    get_recommendations, 
    retrain_models, 
    get_model_status,
)
from .ultra_pro_views import get_upcoming_jobs

urlpatterns = [
    path('signup/', views.signup, name='signup'),
    path('login/', views.login, name='login'),
    path('logout/', views.logout, name='logout'),
    path('user/', views.get_current_user, name='get_current_user'),
    path('subscription/upgrade/', views.update_subscription, name='update_subscription'),
    path('subscription/check/', views.get_current_subscription, name='check_subscription'),
    path('skills/user/add/', views.add_user_skill, name='add_user_skill'),
    path('skills/user/add-multiple/', views.add_multiple_skills, name='add_multiple_skills'),
    path('recommendations/', get_recommendations, name='get_recommendations'),
    # path('recommendations/compare/', compare_recommendations, name='compare_recommendations'),
    path('model/retrain/', retrain_models, name='retrain_models'),
    path('model/status/', get_model_status, name='get_model_status'),
    path('upcomingjobs/', get_upcoming_jobs, name='get_upcoming_jobs'),
]