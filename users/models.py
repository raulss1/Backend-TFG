# users/models.py
from django.db import models
from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver
import uuid

# Traemos el Usuario original que ya te está funcionando bien
User = get_user_model() 

# 1. Creamos una "mochila" para el usuario
class Profile(models.Model):
    ROLE_CHOICES = (
        ('SUPERVISOR', 'Supervisor'),
        ('USER', 'Usuario Común'),
    )
    # Se vincula 1 a 1 con el usuario de Django
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='USER')
    image = models.ImageField(upload_to='avatares/', null=True, blank=True)

    def __str__(self):
        return f"Perfil de {self.user.username} - {self.get_role_display()}"


# 2. Tu tabla de grupos (usando el User normal)
class TicketGroup(models.Model):

    uuid = models.UUIDField(
        default=uuid.uuid4, 
        editable=False, 
        unique=True,
        null=True,
    )

    name = models.CharField(max_length=100, unique=True)
    
    supervisor = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='supervised_groups'
    )
    
    members = models.ManyToManyField(
        User, 
        related_name='joined_groups', 
        blank=True
    )
    
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name
    
class GroupInvitation(models.Model):
    # El grupo al que se le está invitando
    group = models.ForeignKey(
        TicketGroup, 
        on_delete=models.CASCADE, 
        related_name='invitations'
    )
    
    # El usuario que recibe la invitación
    invited_user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='received_invitations'
    )
    
    # Estado de la invitación
    STATUS_CHOICES = (
        ('PENGING', 'Pendiente'),
        ('APPROVED', 'Aceptada'),
        ('REJECTED', 'Rechazada'),
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    group_name = models.CharField(max_length=256, default='')
    supervisor_username = models.CharField(max_length=256, default='')
    
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Invitación a {self.invited_user.username} para {self.group.name} - {self.status}"
    
class RoleRequest(models.Model):
    
    STATUS_CHOICES = (
        ('PENDING', 'Pendiente'),
        ('APPROVED', 'Aprobada'),
        ('REJECTED', 'Rechazada'),
    )
    
    user = models.ForeignKey(get_user_model(), on_delete=models.CASCADE, related_name='role_requests')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Solicitud de {self.user.username} - {self.get_status_display()}"
    
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)

# 2. Cuando se ACTUALIZA un usuario, guardamos también su perfil por si acaso
@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    instance.profile.save()