"""
URL configuration for backend project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include, re_path
from dj_rest_auth.jwt_auth import get_refresh_view
from rest_framework_simplejwt import views as jwt_views
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView

from dj_rest_auth.views import (
    LoginView, LogoutView, PasswordChangeView, PasswordResetConfirmView,
    PasswordResetView, UserDetailsView,
)

from rest_framework.routers import DefaultRouter
from tickets.views import TicketViewSet
from tickets import views as tickets_views
from users import views as users_views

# 2. CONFIGURAR EL ROUTER
router = DefaultRouter()
# Esto crea automáticamente las rutas: GET /tickets/, POST /tickets/, GET /tickets/{id}/...
router.register(r'tickets', TicketViewSet, basename='ticket')

class Protegida(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        return Response({"content": "Esta vista está protegida"})

urlpatterns = [
    path('admin/', admin.site.urls),

    path('api/', include(router.urls)),
    path('api/authentication/', include('dj_rest_auth.urls')),
    path('api/authentication/userdetails/', UserDetailsView.as_view(), name='rest_user_details'),
    re_path(
        r'^api/registration/account-confirm-email/(?P<key>[-:\w]+)/$',
        users_views.ConfirmEmailView.as_view(),
        name='account_confirm_email'
    ),
    path('api/registration/', 
          include('dj_rest_auth.registration.urls')),
    path('api/authentication/token/refresh/', get_refresh_view().as_view(), name='token_refresh'),

    path('api/token/',  jwt_views.TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', jwt_views.TokenRefreshView.as_view(), name='token_refresh'),
    path('api/token/verify/', jwt_views.TokenVerifyView.as_view(), name='token_verify'),
    path('api/token/blacklist/', jwt_views.TokenBlacklistView.as_view(), name='token_blacklist'),

    path('api/my-tickets/', tickets_views.get_all_user_tickets),
    path('api/my-tickets/ticketdetail/<uuid:ticket_uuid>/', tickets_views.get_user_ticket),
    path('api/delete/<uuid:ticket_uuid>/', tickets_views.delete_user_ticket),
    path('api/getExpensesMonth/', tickets_views.get_expenses_per_month),
    path('api/getExpensesCompany/', tickets_views.get_expenses_per_company),
    path('api/getExpensesPerEmployee/<uuid:group_uuid>/', tickets_views.get_group_expenses_by_employee),
    path('api/getExpensesEmployeePerMonth/', tickets_views.get_employee_expenses_per_month),
    path('api/getExpensesEmployeePerCompany/', tickets_views.get_employee_expenses_per_company),
    path('api/updateTicket/<uuid:ticket_uuid>/', tickets_views.update_ticket_info),
    path('api/profile/updateImage/', users_views.save_profile_image, name='update_profile_image'),
    path('api/profile/updateInfo/', users_views.save_profile_info, name='update_profile_info'),
    path('api/google/login/', users_views.GoogleLogin.as_view(), name='google_login'),
    path('api/roleRequest/', users_views.role_request, name='role_request'),
    path('api/getRoleRequests/', users_views.get_roles_request),
    path('api/countRoleRequests/', users_views.count_roles_request),
    path('api/getMyRoleRequests/', users_views.get_user_roles_request),
    path('api/acceptRoleRequest/', users_views.accept_role_request),
    path('api/rejectRoleRequest/', users_views.reject_role_request),

    path('api/createGroup/', users_views.create_group),
    path('api/deleteGroup/', users_views.delete_group),
    path('api/inviteMember/', users_views.group_invitation),
    path('api/getSupervisorDashboard/', users_views.get_supervisor_dashboard_data),
    path('api/getGroupDetails/<uuid:group_uuid>/', users_views.get_group_details),

    path('api/countInvitations/', users_views.count_user_invitations),
    path('api/rejectGroupInvitation/', users_views.reject_group_invitation),
    path('api/accepGroupInvitation/', users_views.accept_group_invitation),
    path('api/getUserInvitation/', users_views.get_user_invitations),

    path('api/getUserGroups/', users_views.get_user_groups),
    path('api/csrf/', users_views.get_csrf_token),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
