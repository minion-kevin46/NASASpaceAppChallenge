from django.urls import path
from . import views

app_name = 'Shym'

urlpatterns = [
    path('', views.index, name='index'),
    path('pollen/', views.pollen, name='pollen'),
    path('10days/', views.weather_10days, name='weather_10days'),
    path('uv-index/', views.uv_index, name='uv_index'),
    path('month/', views.weather_month, name='weather_month'),
    path('assistant/', views.assistant_page, name='assistant'),
    path('api/assistant/', views.assistant_api, name='assistant_api'),
    path('api/nasa/', views.get_nasa_data, name='get_nasa_data'),
    path('api/nasa-weather/', views.get_nasa_weather, name='get_nasa_weather'),
]