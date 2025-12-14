
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('api.urls')),
    path('api/', include('apps.account.urls')),
    path('api/agency/', include('apps.agency.urls')),
    path('api/artist/', include('apps.artist.urls')),
    path('api/events/', include('apps.events.urls')),
    path('api/promoter/', include('apps.promoter.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
