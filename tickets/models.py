from django.db import models
import uuid
from django.contrib.auth.models import User

class Ticket(models.Model):

    uuid = models.UUIDField(
        default=uuid.uuid4, 
        editable=False, 
        unique=True
    )

    company_name = models.CharField(max_length=100, null=True, blank=True)
    cif = models.CharField(max_length=100, null=True, blank=True)
    invoice_number = models.CharField(max_length=100, null=True, blank=True)
    date = models.DateField(null=True, blank=True)
    igic = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    total = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    base_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tickets')
    image = models.ImageField(upload_to='tickets_images/', null=True, blank=True)

    def __str__(self):
        return f"{self.invoice_number} - {self.company_name}"
