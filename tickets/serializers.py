from rest_framework import serializers
from .models import Ticket
from drf_extra_fields.fields import Base64ImageField
import base64
import uuid
from django.core.files.base import ContentFile
from rest_framework import serializers

class Base64OrImageField(serializers.ImageField):
    def to_internal_value(self, data):
        # Si recibimos un string que empieza por data:image..., es Base64 (Kotlin)
        if isinstance(data, str) and data.startswith('data:image'):
            format, imgstr = data.split(';base64,')
            ext = format.split('/')[-1]
            data = ContentFile(base64.b64decode(imgstr), name=f"{uuid.uuid4()}.{ext}")
        
        return super().to_internal_value(data)

class TicketSerializer(serializers.ModelSerializer):

    image = Base64OrImageField(required=False, allow_null=True)

    class Meta:
        model = Ticket
        fields = [
            'uuid',
            'id', 
            'image', 
            'company_name', 
            'total', 
            'date',
            'igic',
            'base_amount',
            'cif',
            'invoice_number',
        ]
        
        read_only_fields = ('uuid', 'id', 'user')

    # Opcional: Validación extra para asegurar que se sube una imagen
    def validate_image(self, value):
        if not value:
            raise serializers.ValidationError("Es obligatorio subir una imagen del ticket.")
        return value