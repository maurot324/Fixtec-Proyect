from django.db import models
from django.contrib.auth.models import User
from django.core.validators import RegexValidator
from phonenumber_field.modelfields import PhoneNumberField
from django.utils import timezone
import uuid

class Customer(models.Model):
    """Cliente del sistema FIXTEC"""
    name = models.CharField('Nombre Completo', max_length=200)
    phone = PhoneNumberField('Teléfono', unique=True)
    email = models.EmailField('Email', blank=True)
    ci_number = models.CharField('Número de CI', max_length=20, unique=True)
    address = models.TextField('Dirección', blank=True)
    created_at = models.DateTimeField('Creado', auto_now_add=True)
    
    class Meta:
        verbose_name = 'Cliente'
        verbose_name_plural = 'Clientes'
        ordering = ['name']
    
       # AGREGAR ESTE CAMPO AQUÍ:
    ci_number = models.CharField(
        max_length=20, 
        unique=True,
        help_text="Cédula de identidad paraguaya"
    )
    def __str__(self):
        return self.name

class ServiceType(models.Model):
    """Tipos de servicio disponibles"""
    name = models.CharField('Nombre del Servicio', max_length=100)
    description = models.TextField('Descripción', blank=True)
    estimated_time = models.DurationField('Tiempo Estimado', null=True, blank=True)
    base_price = models.DecimalField('Precio Base', max_digits=10, decimal_places=2, default=0)
    is_active = models.BooleanField('Activo', default=True)
    
    class Meta:
        verbose_name = 'Tipo de Servicio'
        verbose_name_plural = 'Tipos de Servicios'
    
    def __str__(self):
        return self.name

class Order(models.Model):
    """Órdenes de reparación - Núcleo del sistema"""
    
    STATUS_CHOICES = [
        ('registered', 'Registrado'),
        ('in_diagnosis', 'En Diagnóstico'),
        ('waiting_approval', 'Esperando Aprobación'),
        ('in_repair', 'En Reparación'),
        ('ready_for_delivery', 'En Fila de Entrega'),
        ('calling', 'Llamando'),
        ('delivered', 'Entregado'),
        ('cancelled', 'Cancelado'),
    ]
    
    PRIORITY_CHOICES = [
        ('low', 'Baja'),
        ('normal', 'Normal'),
        ('high', 'Alta'),
        ('urgent', 'Urgente'),
    ]
    
    # Identificación
    order_number = models.CharField('Número de Orden', max_length=20, unique=True, editable=False)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, verbose_name='Cliente')
    
    # Información del equipo
    brand = models.CharField('Marca', max_length=100)
    model = models.CharField('Modelo', max_length=100)
    serial_number = models.CharField('Número de Serie', max_length=100, blank=True)
    equipment_type = models.CharField('Tipo de Equipo', max_length=50, 
                                    choices=[('laptop', 'Laptop'), ('desktop', 'PC Escritorio'), 
                                           ('tablet', 'Tablet'), ('phone', 'Teléfono')])
    
    # Servicio
    service_type = models.ForeignKey(ServiceType, on_delete=models.CASCADE, verbose_name='Tipo de Servicio')
    reported_issue = models.TextField('Problema Reportado')
    diagnosis = models.TextField('Diagnóstico', blank=True)
    
    # Estado y progreso
    status = models.CharField('Estado', max_length=20, choices=STATUS_CHOICES, default='registered')
    priority = models.CharField('Prioridad', max_length=10, choices=PRIORITY_CHOICES, default='normal')
    
    # Personal asignado
    technician = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, 
                                 related_name='assigned_orders', verbose_name='Técnico Asignado')
    
    # Fechas y tiempos
    created_at = models.DateTimeField('Creado', auto_now_add=True)
    updated_at = models.DateTimeField('Actualizado', auto_now=True)
    estimated_completion = models.DateTimeField('Finalización Estimada', null=True, blank=True)
    completed_at = models.DateTimeField('Completado', null=True, blank=True)
    delivered_at = models.DateTimeField('Entregado', null=True, blank=True)
    
    # Precios
    estimated_cost = models.DecimalField('Costo Estimado', max_digits=10, decimal_places=2, default=0)
    final_cost = models.DecimalField('Costo Final', max_digits=10, decimal_places=2, default=0)
    
    # Control de cola
    queue_position = models.PositiveIntegerField('Posición en Cola', null=True, blank=True)
    called_at = models.DateTimeField('Llamado a las', null=True, blank=True)
    
    # Notas adicionales
    notes = models.TextField('Notas Adicionales', blank=True)
    
    class Meta:
        verbose_name = 'Orden de Reparación'
        verbose_name_plural = 'Órdenes de Reparación'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['order_number']),
            models.Index(fields=['customer']),
            models.Index(fields=['queue_position']),
        ]
    
    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = self.generate_order_number()
        super().save(*args, **kwargs)
    
    def generate_order_number(self):
        """Generar número de orden único"""
        today = timezone.now()
        prefix = f"FX{today.strftime('%Y%m%d')}"
        
        # Buscar el último número del día
        last_order = Order.objects.filter(
            order_number__startswith=prefix
        ).order_by('order_number').last()
        
        if last_order:
            last_num = int(last_order.order_number[-3:])
            new_num = last_num + 1
        else:
            new_num = 1
        
        return f"{prefix}{new_num:03d}"
    
    def __str__(self):
        return f"{self.order_number} - {self.customer.name}"
    
    # Métodos para el sistema de colas
    def call_customer(self):
        """Llamar al cliente (cambiar estado a 'calling')"""
        self.status = 'calling'
        self.called_at = timezone.now()
        self.save(update_fields=['status', 'called_at'])
    
    def mark_as_delivered(self):
        """Marcar como entregado"""
        self.status = 'delivered'
        self.delivered_at = timezone.now()
        self.save(update_fields=['status', 'delivered_at'])
    
    def set_ready_for_delivery(self):
        """Marcar como listo para entrega"""
        self.status = 'ready_for_delivery'
        self.save(update_fields=['status'])

# Mantener modelos existentes para compatibilidad
class Employee(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    counterNumber = models.IntegerField(default=0)
    
    def __str__(self):
        return f"{self.user}"

class userData(models.Model):
    name = models.CharField(max_length=100)
    phoneNumber = PhoneNumberField(unique=True, null=False, blank=False)
    email = models.EmailField()
    otp = models.CharField(max_length=6)
    counter = models.IntegerField(null=True)
    pos = models.IntegerField(null=True)
    token = models.IntegerField(null=True)
    
    def __str__(self):
        return f"{self.name}"

class num_counters(models.Model):
    num_counters = models.IntegerField(null=True)
     # AGREGAR ESTOS CAMPOS:
    assigned_technician = models.ForeignKey(
        Employee, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        verbose_name='Técnico Asignado'
    )
    diagnosis_notes = models.TextField(
        'Diagnóstico',
        blank=True,
        help_text="Diagnóstico técnico detallado"
    )
    estimated_cost = models.DecimalField(
        'Costo Estimado',
        max_digits=10, 
        decimal_places=2, 
        default=0
    )
    estimated_completion = models.DateTimeField(
        'Fecha Estimada',
        null=True, 
        blank=True
    )