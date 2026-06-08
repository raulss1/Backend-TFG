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
        fields = ['id', 'username', 'email', 'first_name', 'last_name']

class RoleRequestSerializer(serializers.ModelSerializer):
    user = UserBasicSerializer(read_only=True)

    class Meta:
        model = RoleRequest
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
            email_is_verified = EmailAddress.objects.filter(user=user, verified=True).exists()
            
            if not email_is_verified:
                raise serializers.ValidationError("E-mail is not verified.")

        attrs["user"] = user
        return attrs

class CustomRegisterSerializer(RegisterSerializer):
    firstName = serializers.CharField(max_length=30, required=True)
    lastName = serializers.CharField(max_length=30, required=True)

    def get_cleaned_data(self):
        data = super().get_cleaned_data()
        
        data['firstName'] = self.validated_data.get('firstName', '')
        data['lastName'] = self.validated_data.get('lastName', '')
        return data

    def save(self, request):
        user = super().save(request)
        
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
        fields = [
            'id', 
            'status', 
            'created_at',
            'group_name', 
            'supervisor_username',
        ]