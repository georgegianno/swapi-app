from django.urls import path
from .views import *

urlpatterns = [
    path('', api_home, name='api-home'),
    path('sync-db/', sync_db, name='sync-db'),
    path('characters/', characters_list, name='characters-list'),
    path('starships/', starships_list, name='starships-list'),
    path('films/', films_list, name='films-list'),
]
