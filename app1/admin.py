from django.contrib import admin
from .models import Customer, Order, ServiceType, Employee

admin.site.register(Customer)
admin.site.register(Order)
admin.site.register(ServiceType)
admin.site.register(Employee)