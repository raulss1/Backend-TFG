from rest_framework import viewsets, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import JSONParser, MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.shortcuts import get_object_or_404
from .models import Ticket
from users import models as users_models
from .serializers import TicketSerializer
from .utils import procesar_ticket_con_ia
import pandas as pd

class TicketViewSet(viewsets.ModelViewSet):
    serializer_class = TicketSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_queryset(self):
        return Ticket.objects.filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        serializer_input = self.get_serializer(data=request.data)
        serializer_input.is_valid(raise_exception=True)

        imagen_raw = request.FILES.get('image')
        datos_ia = {}

        if imagen_raw:
            print("Procesando imagen con IA...")
            resultado = procesar_ticket_con_ia(imagen_raw)
            if resultado:
                datos_ia = resultado
                print("Datos obtenidos de la IA.")
            else:
                print("La IA falló, se guardará vacío.")

        ticket_creado = serializer_input.save(
            user=self.request.user,
            **datos_ia
        )
        
        ticket_creado.refresh_from_db()
        
        
        serializer_output = self.get_serializer(ticket_creado)

        headers = self.get_success_headers(serializer_output.data)
        
        return Response(serializer_output.data, status=status.HTTP_201_CREATED, headers=headers)

@api_view(['GET'])
def get_all_user_tickets(request):
    user = request.user
    tickets = Ticket.objects.filter(user=user)
    serializer = TicketSerializer(tickets, many=True)
    return Response(serializer.data)

@api_view(['GET'])
def get_user_ticket(request, ticket_uuid):
    user = request.user
    ticket = get_object_or_404(Ticket, user=user, uuid=ticket_uuid)
    serializer = TicketSerializer(ticket)
    return Response(serializer.data)

@api_view(['DELETE'])
def delete_user_ticket(request, ticket_uuid):
    ticket = get_object_or_404(Ticket, uuid=ticket_uuid, user=request.user)
    ticket.delete()

    return Response(status=status.HTTP_204_NO_CONTENT)

@api_view(['POST'])
def get_expenses_per_month(request):
    user = request.user

    year = request.data.get('year')

    expenses = Ticket.objects.filter(user=user, date__year=year) \
        .annotate(month=TruncMonth('date')) \
        .values('month') \
        .annotate(total_spent=Sum('total')) \
        .order_by('month')

    return Response(list(expenses))

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_group_expenses_by_employee(request, group_uuid):
    
    grupo = get_object_or_404(users_models.TicketGroup, uuid=group_uuid)
    
    if grupo.supervisor != request.user:
        return Response({"error": "No tienes permiso para ver las estadísticas de este grupo."}, status=403)
    
    gastos_empleados = Ticket.objects.filter(user__in=grupo.members.all()) \
        .values(
            'user__id', 
            'user__first_name', 
            'user__last_name', 
            'user__username'
        ) \
        .annotate(total_gastado=Sum('total')) \
        .order_by('-total_gastado') # El signo '-' es para ordenar de mayor a menor

    return Response(list(gastos_empleados))

@api_view(['POST'])
def get_expenses_per_company(request):
    user = request.user

    year = request.data.get('year')

    expenses = Ticket.objects.filter(user=user, date__year=year) \
        .values('company_name') \
        .annotate(total_spent=Sum('total'))
    
    return Response(list(expenses))

@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def update_ticket_info(request, ticket_uuid):
    ticket_bd = get_object_or_404(Ticket, uuid=ticket_uuid, user=request.user)

    serializer = TicketSerializer(ticket_bd, data=request.data, partial=True)

    if serializer.is_valid():
        serializer.save() # ¡Reemplazo hecho en la base de datos!
        return Response(serializer.data, status=200)
    
    return Response(serializer.errors, status=400)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def get_employee_expenses_per_month(request):
    
    target_user_id = request.data.get('user_id')
    year = request.data.get('year')

    if not target_user_id or not year:
        return Response(
            {"error": "Faltan datos. Necesitas enviar el user_id y el year."}, 
            status=status.HTTP_400_BAD_REQUEST
        )

    tiene_permiso = users_models.TicketGroup.objects.filter(
        supervisor=request.user, 
        members__id=target_user_id
    ).exists()

    if not tiene_permiso:
        return Response(
            {"error": "No tienes permiso para ver los gastos de este empleado."}, 
            status=status.HTTP_403_FORBIDDEN
        )

    expenses = Ticket.objects.filter(user_id=target_user_id, date__year=year) \
        .annotate(month=TruncMonth('date')) \
        .values('month') \
        .annotate(total_spent=Sum('total')) \
        .order_by('month')

    return Response(list(expenses), status=status.HTTP_200_OK)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def get_employee_expenses_per_company(request):
    
    target_user_id = request.data.get('user_id')
    year = request.data.get('year')

    if not target_user_id or not year:
        return Response(
            {"error": "Faltan datos. Necesitas enviar el user_id y el year."}, 
            status=status.HTTP_400_BAD_REQUEST
        )

    tiene_permiso = users_models.TicketGroup.objects.filter(
        supervisor=request.user, 
        members__id=target_user_id
    ).exists()

    if not tiene_permiso:
        return Response(
            {"error": "No tienes permiso para ver los gastos de este empleado."}, 
            status=status.HTTP_403_FORBIDDEN
        )

    expenses = Ticket.objects.filter(user_id=target_user_id, date__year=year) \
        .values('company_name') \
        .annotate(total_spent=Sum('total')) 

    return Response(list(expenses), status=status.HTTP_200_OK)