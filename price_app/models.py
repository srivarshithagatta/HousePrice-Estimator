
from django.db import models
from django.contrib.auth.models import User


class EmailOTP(models.Model):

    PURPOSE_CHOICES = [
        ('signup', 'Signup'),
        ('login', 'Login'),
        ('google', 'Google Login'),
    ]

    email = models.EmailField(db_index=True)

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='otp_records'
    )

    purpose = models.CharField(
        max_length=20,
        choices=PURPOSE_CHOICES
    )

    otp_hash = models.CharField(max_length=128)

    expires_at = models.DateTimeField()

    last_sent_at = models.DateTimeField()

    attempts = models.PositiveSmallIntegerField(default=0)

    verified = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.email} - {self.purpose}'


class PredictionHistory(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='prediction_history'
    )

    location = models.CharField(max_length=150)

    bhk = models.FloatField()

    area_sqft = models.FloatField()

    bathrooms = models.FloatField(null=True, blank=True)

    balconies = models.FloatField(null=True, blank=True)

    floor_number = models.FloatField(null=True, blank=True)

    total_floors = models.FloatField(null=True, blank=True)

    parking_spaces = models.FloatField(null=True, blank=True)

    status = models.CharField(
        max_length=150,
        null=True,
        blank=True
    )

    transaction = models.CharField(
        max_length=150,
        null=True,
        blank=True
    )

    furnishing = models.CharField(
        max_length=150,
        null=True,
        blank=True
    )

    facing = models.CharField(
        max_length=150,
        null=True,
        blank=True
    )

    overlooking = models.CharField(
        max_length=150,
        null=True,
        blank=True
    )

    ownership = models.CharField(
        max_length=150,
        null=True,
        blank=True
    )

    predicted_price = models.DecimalField(
        max_digits=15,
        decimal_places=2
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username} - {self.location} - {self.predicted_price}'
