from django.contrib.auth import authenticate, get_user_model
from dj_rest_auth.serializers import LoginSerializer
from dj_rest_auth.registration.serializers import RegisterSerializer
from rest_framework import serializers

from allauth.account.models import EmailAddress 
from django.conf import settings
from .models import Profile, RoleRequest, TicketGroup, GroupInvitation

User = get_user_model()

class TicketGroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = TicketGroup
        fields = ['uuid', 'name', 'created_at']

class UserBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name'] # Añade los que necesites

class RoleRequestSerializer(serializers.ModelSerializer):
    # Aquí anidamos el serializador del usuario (read_only porque solo lo vamos a leer)
    user = UserBasicSerializer(read_only=True)

    class Meta:
        model = RoleRequest
        # Ajusta estos campos a los que realmente tenga tu modelo RoleRequest
        fields = ['id', 'user', 'status']

class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profile
        fields = ('role', 'image')

class CustomLoginSerializer(LoginSerializer):

    def validate(self, attrs):
        username = attrs.get("username")
        password = attrs.get("password")

        if not username or not password:
            raise serializers.ValidationError("Must include username/email and password.")

        # Detectar si es email
        if "@" in username:
            try:
                user_obj = User.objects.get(email=username)
                username = user_obj.username
            except User.DoesNotExist:
                raise serializers.ValidationError("Invalid credentials.")

        user = authenticate(
            request=self.context.get("request"),
            username=username,
            password=password
        )

        if not user:
            raise serializers.ValidationError("Invalid credentials.")

        if getattr(settings, 'ACCOUNT_EMAIL_VERIFICATION', None) == 'mandatory':
            # Buscamos si el usuario tiene su email verificado en la tabla de Allauth
            email_is_verified = EmailAddress.objects.filter(user=user, verified=True).exists()
            
            if not email_is_verified:
                # Si no está verificado, bloqueamos el inicio de sesión
                raise serializers.ValidationError("E-mail is not verified.")

        attrs["user"] = user
        return attrs

class CustomRegisterSerializer(RegisterSerializer):
    # 1. Definimos los nuevos campos que queremos pedir
    firstName = serializers.CharField(max_length=30, required=True)
    lastName = serializers.CharField(max_length=30, required=True)

    def get_cleaned_data(self):
        # 2. Obtenemos los datos limpios originales (email, username, password)
        data = super().get_cleaned_data()
        
        # 3. Añadimos nuestros nuevos campos a esos datos limpios
        data['firstName'] = self.validated_data.get('firstName', '')
        data['lastName'] = self.validated_data.get('lastName', '')
        return data

    def save(self, request):
        # 4. Guardamos el usuario original primero
        user = super().save(request)
        
        # 5. Le asignamos los nuevos datos y guardamos en la base de datos
        user.first_name = self.cleaned_data.get('firstName')
        user.last_name = self.cleaned_data.get('lastName')

        user.save()
        
        return user
    
class CustomUserDetailsSerializer(serializers.ModelSerializer):
    profile = ProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'first_name', 'last_name', 'is_superuser', 'profile')
        read_only_fields = ('id', 'email', 'is_superuser')

class GroupInvitationSerializer(serializers.ModelSerializer):
    group_name = serializers.CharField(source='group.name', read_only=True)
    supervisor_username = serializers.CharField(source='group.supervisor.username', read_only=True)

    class Meta:
        model = GroupInvitation
        # Definimos los campos que se enviarán en el JSON
        fields = [
            'id', 
            'status', 
            'created_at', # Asumiendo que añadiste este campo al modelo
            'group_name', 
            'supervisor_username',
        ]