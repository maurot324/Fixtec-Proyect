from django.shortcuts import render, redirect
from django.http import HttpResponse, JsonResponse
from django.contrib import messages
from .models import userData, num_counters, Employee, Order, Customer, ServiceType
import random
from django.contrib.auth.models import User, auth
from django.utils import timezone

# Variables globales básicas
uid = 0
counters = {}
# endpoints y vistas generales del sistema
def index(request):
    return render(request, 'index.html')

def register(request):
    if request.method == "POST":
        name = request.POST['name']
        email = request.POST['email']
        phoneNumber = request.POST['phoneNumber']
        
        # Validaciones básicas
        if name == '':
            messages.info(request, 'Enter a name')
            return redirect('register')
        
        # Generar OTP
        otpNum = ''.join([str(random.randint(0, 9)) for _ in range(6)])
        
        try:
            data = userData(name=name, email=email, phoneNumber=phoneNumber, otp=otpNum)
            data.save()
            return redirect('otp', phoneNumber)
        except:
            messages.info(request, 'This Phone Number is already registered')
            return redirect('register')
    
    return render(request, 'register.html')

def otp(request, phoneNumber):
    d = userData.objects.get(phoneNumber=phoneNumber)
    if request.method == 'POST':
        input_otp = request.POST['input_otp']
        if input_otp == d.otp:
            messages.success(request, 'Registration successful!')
            return redirect('queue details')
        else:
            messages.info(request, 'Invalid OTP')
            return redirect('otp', phoneNumber)
    
    return render(request, 'otp.html', {'phoneNumber': phoneNumber})

def view_queue(request):
    return render(request, 'view_queue.html')

def login(request):
    if request.method == "POST":
        username = request.POST['username']
        password = request.POST['password']
        
        user = auth.authenticate(username=username, password=password) 
        if user is not None:
            auth.login(request, user)
            return redirect('selectCounter')
        else:
            messages.info(request, 'Invalid credentials')
            return redirect('login')
    
    return render(request, 'login.html')

def logout(request):
    auth.logout(request)
    return redirect('login')

def employee(request):
    if request.user.is_authenticated:
        return render(request, 'employee.html')
    else:
        return redirect('login')

def selectCounter(request):
    if request.user.is_authenticated and request.user.username != 'admin':
        if request.method == 'POST':
            new_counter = int(request.POST['counter'])
            
            # Asignar contador al empleado
            user = request.user
            user.employee.counterNumber = new_counter
            user.employee.save()
            
            return redirect('employee')
        else:
            # Obtener total de contadores desde la base de datos
            try:
                counter_config = num_counters.objects.first()
                total_counters = counter_config.num_counters if counter_config else 4
            except:
                total_counters = 4
            
            # Crear lista de contadores disponibles (1 al total)
            all_counters = list(range(1, total_counters + 1))
            
            # Quitar contadores ocupados por otros empleados
            occupied_counters = Employee.objects.filter(
                counterNumber__gt=0
            ).values_list('counterNumber', flat=True)
            
            available_counters = [c for c in all_counters if c not in occupied_counters]
            
            return render(request, 'selectCounter.html', {
                'availableCounters': available_counters
            })
    else:
        return redirect('login')

# Panel interno para técnicos
def technician_panel(request):
    if not request.user.is_authenticated:
        return redirect('login')
    
    # Órdenes listas para entrega
    ready_orders = Order.objects.filter(status='ready_for_delivery').order_by('created_at')
    
    # Orden actualmente siendo llamada
    calling_order = Order.objects.filter(status='calling').first()
    
    context = {
        'ready_orders': ready_orders,
        'calling_order': calling_order,
    }
    return render(request, 'technician_panel.html', context)

# Llamar cliente (AJAX)
def call_customer(request, order_id):
    if request.method == 'POST' and request.user.is_authenticated:
        try:
            order = Order.objects.get(id=order_id, status='ready_for_delivery')
            
            # Llamar al nuevo cliente
            order.call_customer()
            
            return JsonResponse({'success': True, 'message': f'Llamando a {order.customer.name}'})
        except Order.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Orden no encontrada'})
    
    return JsonResponse({'success': False, 'message': 'Método no permitido'})

# Finalizar entrega (AJAX)
def finish_delivery(request, order_id):
    if request.method == 'POST' and request.user.is_authenticated:
        try:
            order = Order.objects.get(id=order_id, status='calling')
            order.mark_as_delivered()
            
            return JsonResponse({'success': True, 'message': f'Entrega finalizada para {order.customer.name}'})
        except Order.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Orden no encontrada'})
    
    return JsonResponse({'success': False, 'message': 'Método no permitido'})
# API para pantalla pública (solo lectura)
def api_cola_estado(request):
    """API que retorna el estado actual de la cola para pantalla pública"""
    
    # TODAS las órdenes siendo llamadas (no solo la primera)
    ordenes_llamando = Order.objects.filter(
        status='calling'
    ).select_related('customer', 'service_type').order_by('called_at')[:5]  # Máximo 5
    
    # Órdenes en fila de entrega (lista secundaria)
    ordenes_en_fila = Order.objects.filter(
        status='ready_for_delivery'
    ).select_related('customer', 'service_type').order_by('created_at')[:10]
    
    data = {
        'timestamp': timezone.now().isoformat(),
        'ordenes_llamando': [],  # CAMBIO: ahora es una lista
        'ordenes_en_fila': []
    }
    
    # TODAS las órdenes llamando (no solo una)
    for orden in ordenes_llamando:
        data['ordenes_llamando'].append({
            'numero_orden': orden.order_number,
            'nombre_cliente': orden.customer.name,
            'equipo': f"{orden.brand} {orden.model}",
            'tipo_servicio': orden.service_type.name,
            'llamado_desde': orden.called_at.isoformat() if orden.called_at else None
        })
    
    # Lista de espera
    for orden in ordenes_en_fila:
        tiempo_espera = timezone.now() - orden.created_at
        horas = int(tiempo_espera.total_seconds() // 3600)
        minutos = int((tiempo_espera.total_seconds() % 3600) // 60)
        
        if horas > 0:
            tiempo_str = f"{horas}H {minutos}M"
        else:
            tiempo_str = f"{minutos}MIN" if minutos > 0 else "NEW"
        
        data['ordenes_en_fila'].append({
            'numero_orden': orden.order_number,
            'nombre_cliente': orden.customer.name,
            'equipo': f"{orden.brand} {orden.model}",
            'tipo_servicio': orden.service_type.name,
            'tiempo_espera': tiempo_str
        })
    
    return JsonResponse(data)

def pantalla_publica(request):
    """Pantalla pública para mostrar estado de colas"""
    return render(request, 'pantalla_publica.html')
# Dashboard Administrativo
def admin_dashboard(request):
    """Dashboard principal para administradores"""
    if not request.user.is_authenticated or not request.user.is_staff:
        return redirect('login')
    
    # Estadísticas básicas
    total_orders = Order.objects.count()
    orders_today = Order.objects.filter(created_at__date=timezone.now().date()).count()
    orders_pending = Order.objects.filter(status__in=['pending', 'in_progress']).count()
    orders_ready = Order.objects.filter(status='ready_for_delivery').count()
    orders_calling = Order.objects.filter(status='calling').count()
    
    # Técnicos activos
    active_technicians = Employee.objects.filter(counterNumber__gt=0).count()
    
    # Órdenes recientes
    recent_orders = Order.objects.all().order_by('-created_at')[:10]
    
    # Órdenes por estado para gráfico
    status_counts = {
        'pending': Order.objects.filter(status='pending').count(),
        'in_progress': Order.objects.filter(status='in_progress').count(),
        'ready_for_delivery': Order.objects.filter(status='ready_for_delivery').count(),
        'calling': Order.objects.filter(status='calling').count(),
        'delivered': Order.objects.filter(status='delivered').count(),
    }
    
    context = {
        'total_orders': total_orders,
        'orders_today': orders_today,
        'orders_pending': orders_pending,
        'orders_ready': orders_ready,
        'orders_calling': orders_calling,
        'active_technicians': active_technicians,
        'recent_orders': recent_orders,
        'status_counts': status_counts,
    }
    
    return render(request, 'admin_dashboard.html', context)

# API para dashboard (datos en tiempo real)
def api_dashboard_stats(request):
    """API para actualizar estadísticas del dashboard en tiempo real"""
    if not request.user.is_authenticated or not request.user.is_staff:
        return JsonResponse({'error': 'Unauthorized'}, status=401)
    
    data = {
        'timestamp': timezone.now().isoformat(),
        'total_orders': Order.objects.count(),
        'orders_today': Order.objects.filter(created_at__date=timezone.now().date()).count(),
        'orders_pending': Order.objects.filter(status__in=['pending', 'in_progress']).count(),
        'orders_ready': Order.objects.filter(status='ready_for_delivery').count(),
        'orders_calling': Order.objects.filter(status='calling').count(),
        'active_technicians': Employee.objects.filter(counterNumber__gt=0).count(),
        'status_distribution': {
            'pending': Order.objects.filter(status='pending').count(),
            'in_progress': Order.objects.filter(status='in_progress').count(),
            'ready_for_delivery': Order.objects.filter(status='ready_for_delivery').count(),
            'calling': Order.objects.filter(status='calling').count(),
            'delivered': Order.objects.filter(status='delivered').count(),
        }
    }
    
    return JsonResponse(data)