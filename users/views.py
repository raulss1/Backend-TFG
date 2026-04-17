from .models import RoleRequest, Profile, TicketGroup, GroupInvitation
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from allauth.socialaccount.providers.google.views import GoogleOAuth2Adapter
from allauth.socialaccount.providers.oauth2.client import OAuth2Client
from dj_rest_auth.registration.views import SocialLoginView
from django.shortcuts import get_object_or_404
from rest_framework import status
from django.contrib.auth import get_user_model  
from tickets import models as tickets_models
from tickets import serializers as tickets_serializers
from django.db.models import Sum
from django.middleware.csrf import get_token
from allauth.account.models import EmailConfirmationHMAC, EmailConfirmation
from django.http import JsonResponse, HttpResponseRedirect, HttpResponse
from django.views import View
from django.conf import settings
from django.utils.http import url_has_allowed_host_and_scheme

from .serializers import RoleRequestSerializer, TicketGroupSerializer, GroupInvitationSerializer

User = get_user_model()

class GoogleLogin(SocialLoginView):
    adapter_class = GoogleOAuth2Adapter
    callback_url = 'http://localhost:4200/login' 
    client_class = OAuth2Client

class ConfirmEmailView(View):
    def get(self, request, key):
        user_agent = request.META.get('HTTP_USER_AGENT', '').lower()
        is_mobile = any(x in user_agent for x in ['android', 'iphone', 'ipad', 'okhttp'])

        try:
            confirmation = EmailConfirmationHMAC.from_key(key)
            if not confirmation:
                confirmation = EmailConfirmation.objects.get(key=key.lower())
            confirmation.confirm(request)
            success = True
        except Exception:
            success = False

        status = 'success' if success else 'error'

        if is_mobile:
            # Construir la URL del deep link manualmente
            deep_link = f"miapp://confirmar-correo/{status}"
            # HttpResponseRedirect normal bloquea custom schemes,
            # así que devolvemos una página HTML que redirige
            return HttpResponse(f"""
                <html>
                <head>
                    <meta http-equiv="refresh" content="0;url={deep_link}" />
                </head>
                <body>
                    <p>Redirigiendo a la app...</p>
                    <script>window.location.href = "{deep_link}";</script>
                </body>
                </html>
            """)
        else:
            web_url = settings.FRONTEND_WEB_URL
            return HttpResponseRedirect(f"{web_url}/confirmar-correo/{status}")

@api_view(['POST'])
@permission_classes([IsAuthenticated]) 
def create_group(request):
    
    if not hasattr(request.user, 'profile') or request.user.profile.role != 'supervisor':
        return Response(
            {"error": "Acceso denegado. Solo los supervisores pueden crear grupos."}, 
            status=status.HTTP_403_FORBIDDEN
        )

    # 2. Obtenemos el nombre del grupo que Angular nos enviará
    group_name = request.data.get('name')
    
    if not group_name:
        return Response(
            {"error": "Debes proporcionar un nombre para el grupo."}, 
            status=status.HTTP_400_BAD_REQUEST
        )

    # 3. Creamos el grupo (corrigiendo el typo de 'supervidor')
    grupo_creado = TicketGroup.objects.create(
        name=group_name,
        supervisor=request.user
    )

    return Response(
        {"mensaje": f"El grupo '{grupo_creado.name}' ha sido creado con éxito."}, 
        status=status.HTTP_201_CREATED
    )

@api_view(['POST'])
@permission_classes([IsAuthenticated]) 
def delete_group(request):
    group_uuid = request.data.get('uuid')

    if not group_uuid:
        return Response(
            {"error": "Debes proporcionar un uuid para eliminar el grupo."}, 
            status=status.HTTP_400_BAD_REQUEST
        )
    
    TicketGroup.objects.filter(uuid=group_uuid).delete()

    return Response(
        {"mensaje": f"El grupo '{group_uuid}' ha sido eliminado"},
        status=status.HTTP_200_OK
    )

@api_view(['POST'])
@permission_classes([IsAuthenticated]) 
def group_invitation(request):

    if not hasattr(request.user, 'profile') or request.user.profile.role != 'supervisor':
        return Response(
            {"error": "Acceso denegado. Solo los supervisores pueden enviar invitaciones."}, 
            status=status.HTTP_403_FORBIDDEN
        )

    group_uuid = request.data.get('group_uuid')
    user_email = request.data.get('email') 

    if not group_uuid or not user_email:
        return Response({"error": "Faltan datos del grupo o el email del usuario a invitar."}, status=status.HTTP_400_BAD_REQUEST)

    try:
        group = TicketGroup.objects.get(uuid=group_uuid, supervisor=request.user)
        user_to_invite = User.objects.get(email=user_email)
        
    except TicketGroup.DoesNotExist:
        return Response({"error": "El grupo no existe o no tienes permisos sobre él."}, status=status.HTTP_404_NOT_FOUND)
    except User.DoesNotExist:
        return Response({"error": f"No hemos encontrado ningún usuario con el correo {user_email}."}, status=status.HTTP_404_NOT_FOUND)

    # Evitar invitaciones duplicadas
    if GroupInvitation.objects.filter(group=group, invited_user=user_to_invite, status='PENDING').exists():
         return Response({"error": "Ya hay una invitación pendiente para este usuario."}, status=status.HTTP_400_BAD_REQUEST)

    GroupInvitation.objects.create(
        group=group, 
        invited_user=user_to_invite, 
        status='PENDING',
        group_name=group.name,
        supervisor_username=request.user.username
    )

    return Response(
        {"mensaje": "Invitación enviada con éxito"}, 
        status=status.HTTP_201_CREATED
    )

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_supervisor_dashboard_data(request):
    
    # 1. Verificamos que sea supervisor
    if not hasattr(request.user, 'profile') or request.user.profile.role != 'supervisor':
        return Response({"error": "Acceso denegado."}, status=status.HTTP_403_FORBIDDEN)

    miembros_equipo = User.objects.filter(joined_groups__supervisor=request.user).distinct()

    if not miembros_equipo.exists():
         return Response({"mensaje": "Aún no tienes miembros en tus grupos.", "raw_data": [], "chart_data": []})

    # 3. Obtenemos TODOS los gastos de esos miembros
    gastos_equipo = tickets_models.Ticket.objects.filter(user__in=miembros_equipo)

    # 4. PREPARAMOS LOS DATOS PARA LA TABLA (Raw Data)
    gastos_serializados = tickets_serializers.TicketSerializer(gastos_equipo, many=True).data

    datos_grafica = gastos_equipo.values(
        'user__username' # Queremos el nombre del usuario
    ).annotate(
        total_gastado=Sum('total')
    ).order_by('-total_gastado') # Los ordenamos del que más gasta al que menos

    # 6. Enviamos el paquete completo a Angular
    return Response({
        "raw_data": gastos_serializados,
        "chart_data": list(datos_grafica)
    }, status=status.HTTP_200_OK)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_group_details(request, group_uuid):

    grupo = get_object_or_404(TicketGroup, uuid=group_uuid)
    
    # Seguridad: Solo el supervisor (o los miembros) deberían poder ver esto
    if grupo.supervisor != request.user and request.user not in grupo.members.all():
        return Response({"error": "No tienes permiso para ver este grupo."}, status=status.HTTP_403_FORBIDDEN)
        
    # Preparamos los datos para enviarlos a Angular
    datos_grupo = {
        "uuid": grupo.uuid,
        "name": grupo.name,
        "supervisor": grupo.supervisor.username,
        # Sacamos una lista con los datos básicos de cada miembro
        "members": [
            {
                "id": miembro.id, 
                "username": miembro.username,
                "first_name": miembro.first_name,
                "last_name": miembro.last_name
            } for miembro in grupo.members.all()
        ]
    }
    
    return Response(datos_grupo, status=status.HTTP_200_OK)

@api_view(['POST']) 
def role_request(request):
    RoleRequest.objects.create(user=request.user)
    return Response({"mensaje": "Solicitud enviada con éxito"})

@api_view(['GET'])
@permission_classes([IsAdminUser])
def get_roles_request(request):

    role_requests = RoleRequest.objects.filter(status='PENDING')
    
    # 2. Pasamos el queryset al serializador (con many=True porque son varias)
    serializer = RoleRequestSerializer(role_requests, many=True)
    return Response(serializer.data)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_roles_request(request):

    user = request.user

    role_requests = RoleRequest.objects.filter(user=user, status='PENDING')

    serializer = RoleRequestSerializer(role_requests, many=True)
    return Response(serializer.data)

@api_view(['GET'])
@permission_classes([IsAdminUser])
def count_roles_request(request):

    count = RoleRequest.objects.filter(status='PENDING').count()
    return Response({"count": count})

@api_view(['PATCH'])
@permission_classes([IsAdminUser])
def accept_role_request(request):
    # 1. Extraemos el ID que Angular nos envía en el body (ej: { "id": 5 })
    request_id = request.data.get('id')

    if not request_id:
        return Response({"error": "Falta el ID de la solicitud."}, status=status.HTTP_400_BAD_REQUEST)

    # 2. Buscamos la solicitud (get_object_or_404 evita que el servidor explote si el ID no existe)
    role_request = get_object_or_404(RoleRequest, id=request_id)

    # 3. Verificamos que no esté ya aceptada (opcional pero recomendado)
    if role_request.status == 'accepted':
        return Response({"error": "Esta solicitud ya fue aceptada previamente."}, status=status.HTTP_400_BAD_REQUEST)

    # 4. Cambiamos el estado de la solicitud y guardamos
    role_request.status = 'APPROVED'
    role_request.admin_note = "¡Felicidades! Bienvenido al equipo."
    role_request.save()

    # 5. ¡LA MAGIA! Convertimos al usuario en supervisor
    usuario_solicitante = role_request.user
    
    usuario_solicitante.profile.role = 'supervisor'
    usuario_solicitante.profile.save()

    # 6. Devolvemos la confirmación a Angular
    return Response(
        {"message": "Solicitud aprobada y permisos actualizados correctamente."}, 
        status=status.HTTP_200_OK
    )

@api_view(['PATCH'])
@permission_classes([IsAdminUser])
def reject_role_request(request):
    request_id = request.data.get('id')

    if not request_id:
        return Response({"error": "Falta el ID de la solicitud."}, status=status.HTTP_400_BAD_REQUEST)

    # 2. Buscamos la solicitud (get_object_or_404 evita que el servidor explote si el ID no existe)
    role_request = get_object_or_404(RoleRequest, id=request_id)

    # 3. Verificamos que no esté ya aceptada (opcional pero recomendado)
    if role_request.status == 'accepted':
        return Response({"error": "Esta solicitud ya fue aceptada previamente."}, status=status.HTTP_400_BAD_REQUEST)

    # 4. Cambiamos el estado de la solicitud y guardamos
    role_request.status = 'REJECTED'
    role_request.admin_note = "Disculpa las molestias, su solicitud no ha sido aprobada."
    role_request.save()

    return Response(
        {"message": "Solicitud rechaza, disculpe las molestias."}, 
        status=status.HTTP_200_OK
    )

@api_view(['PATCH']) # Usamos PATCH porque estamos actualizando un dato existente
@permission_classes([IsAuthenticated]) # Protegemos la ruta
def save_profile_image(request):
    
    # 1. Extraemos el archivo físico que nos manda Angular
    # (Asumimos que desde Angular lo enviaremos con el nombre 'image')
    nueva_imagen = request.FILES.get('image')

    if not nueva_imagen:
        return Response({"error": "No se detectó ninguna imagen en la petición."}, status=400)

    # 2. Obtenemos el perfil del usuario que hace la petición
    # (Como usamos related_name='profile', es tan fácil como esto)
    perfil = request.user.profile

    # 3. Le asignamos la nueva foto y GUARDAMOS
    # Al hacer .save(), Django se encarga de subirla a Cloudinary automáticamente
    perfil.image = nueva_imagen
    perfil.save()

    return Response({
        "mensaje": "Imagen guardada con éxito", 
        "nueva_url": perfil.image.url # Opcional: le devolvemos la nueva URL a Angular
    }, status=200)

@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def save_profile_info(request):
    
    user_info = request.user

    user_info.last_name = request.data.get('last_name', user_info.last_name)
    user_info.first_name = request.data.get('first_name', user_info.first_name)
    user_info.username = request.data.get('username', user_info.username)
    user_info.save()

    return Response({
        "mensaje": "Datos guardados"
    }, status=200)

@api_view(['GET'])
@permission_classes([IsAuthenticated]) # Cualquier usuario logueado
def get_user_invitations(request):
    # Buscamos las invitaciones donde el usuario invitado sea el que hace la petición
    invitations = GroupInvitation.objects.filter(invited_user=request.user, status='PENDING')
    
    # Asumimos que crearás un GroupInvitationSerializer
    serializer = GroupInvitationSerializer(invitations, many=True)
    return Response(serializer.data)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def count_user_invitations(request):
    count = GroupInvitation.objects.filter(invited_user=request.user, status='PENDING').count()
    return Response({"count": count})

@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def accept_group_invitation(request):
    invitation_id = request.data.get('id')

    if not invitation_id:
        return Response({"error": "Falta el ID de la invitación."}, status=status.HTTP_400_BAD_REQUEST)

    # OJO: Filtramos por 'invited_user=request.user' para que nadie pueda aceptar una invitación que no es suya
    invitation = get_object_or_404(GroupInvitation, id=invitation_id, invited_user=request.user)

    if invitation.status != 'PENDING':
        return Response({"error": "Esta invitación ya ha sido procesada previamente."}, status=status.HTTP_400_BAD_REQUEST)

    # 1. Cambiamos el estado de la invitación
    invitation.status = 'ACCEPTED'
    invitation.save()

    # 2. ¡LA MAGIA! Añadimos al usuario al grupo
    # Como usamos un ManyToManyField en members, usamos el método .add()
    invitation.group.members.add(request.user)

    return Response(
        {"message": f"¡Te has unido al grupo {invitation.group.name} con éxito!"}, 
        status=status.HTTP_200_OK
    )

@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def reject_group_invitation(request):
    invitation_id = request.data.get('id')

    if not invitation_id:
        return Response({"error": "Falta el ID de la invitación."}, status=status.HTTP_400_BAD_REQUEST)

    invitation = get_object_or_404(GroupInvitation, id=invitation_id, invited_user=request.user)

    if invitation.status != 'PENDING':
        return Response({"error": "Esta invitación ya ha sido procesada previamente."}, status=status.HTTP_400_BAD_REQUEST)

    # Solo cambiamos el estado, no añadimos al usuario al grupo
    invitation.status = 'REJECTED'
    invitation.save()

    return Response(
        {"message": "Has rechazado la invitación al grupo."}, 
        status=status.HTTP_200_OK
    )

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_groups(request):
    # 1. Traemos los grupos donde este usuario es el JEFE (supervisor)
    grupos_supervisados = TicketGroup.objects.filter(supervisor=request.user)
    
    # 2. Traemos los grupos donde este usuario es un EMPLEADO (miembro)
    grupos_unidos = TicketGroup.objects.filter(members=request.user)
    
    # 3. Serializamos ambos por separado
    datos_supervisados = TicketGroupSerializer(grupos_supervisados, many=True).data
    datos_unidos = TicketGroupSerializer(grupos_unidos, many=True).data
    
    # 4. Los enviamos en un diccionario organizado
    return Response({
        "supervised": datos_supervisados,
        "joined": datos_unidos
    }, status=status.HTTP_200_OK)

def get_csrf_token(request):
    token = get_token(request)  # Esto fuerza la generación y envío de la cookie
    return JsonResponse({'csrfToken': token})