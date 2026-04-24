from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import RegistrationForm, EquipmentForm
from datetime import datetime
from .models import Booking, Equipment, Transaction, MaintenanceLog, CalibrationSchedule, DowntimeRecord, EquipmentDocument
from .decorators import vendor_required
from django.utils import timezone
from django.http import HttpResponse, Http404
import csv
import re
from calendar import monthrange

# Dummy equipment data (fallback)
EQUIPMENT = {
    1: {'name': 'Zeiss Axio Observer 7', 'price_per_day': 44850},
    2: {'name': 'Eppendorf 5425 Centrifuge', 'price_per_day': 12000},
    3: {'name': 'Thermo Scientific CO2 Incubator', 'price_per_day': 21000},
    4: {'name': 'Shimadzu UV-1900i', 'price_per_day': 24000},
    5: {'name': 'PHCbi Ultra-Low Freezer', 'price_per_day': 41000},
    6: {'name': 'Mettler Toledo Balance', 'price_per_day': 7500},
    7: {'name': 'Olympus BX53 Microscope', 'price_per_day': 52000},
    8: {'name': 'Beckman Coulter Centrifuge', 'price_per_day': 18000},
    9: {'name': 'Agilent 8890 GC System', 'price_per_day': 35000},
    10: {'name': 'Bio-Rad CFX96 Real-Time PCR', 'price_per_day': 29000},
    11: {'name': 'Thermo Fisher Ultrafreezer', 'price_per_day': 48000},
    12: {'name': 'Sartorius Analytical Balance', 'price_per_day': 9500},
}

def home_redirect(request):
    if request.user.is_authenticated:
        return redirect('marketplace')
    else:
        return redirect('register')

def register(request):
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.role = form.cleaned_data['role']
            user.save()
            user.backend = 'accounts.backends.EmailOrUsernameBackend'
            login(request, user)
            messages.success(request, 'Registration successful.')
            return redirect('marketplace')
    else:
        form = RegistrationForm()
    return render(request, 'accounts/register.html', {'form': form})

@login_required
def dashboard(request):
    return render(request, 'accounts/dashboard.html', {'user': request.user})

@login_required
def marketplace(request):
    real_equipment = Equipment.objects.filter(is_active=True).order_by('-created_at')
    return render(request, 'accounts/marketplace.html', {
        'user': request.user,
        'real_equipment': real_equipment,
    })

@login_required
def marketplace2(request):
    return render(request, 'accounts/marketplace2.html', {'user': request.user})

@login_required
def maintenance(request):
    return render(request, 'accounts/maintenance.html', {'user': request.user})

@login_required
def maintenance2(request):
    if request.user.role not in ['admin', 'vendor', 'customer']:
        messages.error(request, 'Access denied.')
        return redirect('marketplace')

    total_assets = Equipment.objects.filter(is_active=True).count()
    today = timezone.now().date()
    compliant_count = CalibrationSchedule.objects.filter(next_calibration__gte=today).count()
    calibration_compliance = (compliant_count / total_assets * 100) if total_assets else 0

    ongoing_downtime = DowntimeRecord.objects.filter(end_time__isnull=True)
    ongoing_hours = sum([d.duration_hours() for d in ongoing_downtime])

    next_cal = CalibrationSchedule.objects.filter(next_calibration__gte=today).order_by('next_calibration').first()

    equipment_list = Equipment.objects.filter(is_active=True).prefetch_related('calibration', 'maintenance_logs')
    for eq in equipment_list:
        if hasattr(eq, 'calibration'):
            if eq.calibration.next_calibration < today:
                eq.condition = 'critical'
            elif eq.calibration.next_calibration < today + timezone.timedelta(days=7):
                eq.condition = 'warning'
            else:
                eq.condition = 'good'
        else:
            eq.condition = 'unknown'

    recent_logs = MaintenanceLog.objects.select_related('equipment').order_by('-date')[:10]
    upcoming_cals = CalibrationSchedule.objects.filter(next_calibration__gte=today).order_by('next_calibration')[:20]

    thirty_days_ago = timezone.now() - timezone.timedelta(days=30)
    downtime_events = DowntimeRecord.objects.filter(start_time__gte=thirty_days_ago).select_related('equipment')

    total_downtime_hours = sum([d.duration_hours() for d in downtime_events if d.end_time])
    total_hours = 30 * 24 * total_assets
    availability = ((total_hours - total_downtime_hours) / total_hours * 100) if total_hours else 100

    context = {
        'total_assets': total_assets,
        'calibration_compliance': round(calibration_compliance, 1),
        'ongoing_downtime_hours': round(ongoing_hours, 1),
        'next_calibration': next_cal,
        'equipment_list': equipment_list,
        'recent_logs': recent_logs,
        'upcoming_calibrations': upcoming_cals,
        'downtime_events': downtime_events[:20],
        'availability': round(availability, 1),
        'user': request.user,
    }
    return render(request, 'accounts/maintenance2.html', context)

@login_required
def booking(request, equipment_id):
    return render(request, 'accounts/booking.html', {'user': request.user, 'equipment_id': equipment_id})

@login_required
def equipment_detail(request, equipment_id):
    try:
        equip = Equipment.objects.get(id=equipment_id, is_active=True)
        context = {'user': request.user, 'equipment': equip}
    except Equipment.DoesNotExist:
        if equipment_id in EQUIPMENT:
            equip = EQUIPMENT[equipment_id]
            context = {'user': request.user, 'equipment_id': equipment_id,
                       'equipment': {'name': equip['name'], 'price': equip['price_per_day']}}
        else:
            raise Http404("Equipment not found")
    return render(request, 'accounts/equipment_detail.html', context)

@login_required
def rental(request, equipment_id):
    try:
        equip = Equipment.objects.get(id=equipment_id, is_active=True)
        is_db = True
    except Equipment.DoesNotExist:
        if equipment_id in EQUIPMENT:
            equip = EQUIPMENT[equipment_id]
            is_db = False
        else:
            messages.error(request, 'Equipment not found.')
            return redirect('marketplace')

    if request.method == 'POST':
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')

        if not start_date or not end_date:
            messages.error(request, 'Please select both dates.')
            return redirect('rental', equipment_id=equipment_id)

        try:
            start = datetime.strptime(start_date, '%Y-%m-%d')
            end = datetime.strptime(end_date, '%Y-%m-%d')
            days = (end - start).days
            if days <= 0:
                messages.error(request, 'End date must be after start date.')
                return redirect('rental', equipment_id=equipment_id)
        except (TypeError, ValueError):
            messages.error(request, 'Invalid date format.')
            return redirect('rental', equipment_id=equipment_id)

        overlapping = Booking.objects.filter(
            equipment_id=equipment_id,
            status__in=['confirmed', 'pending'],
            start_date__lt=end_date,
            end_date__gt=start_date
        ).exists()
        if overlapping:
            messages.error(request, 'This equipment is already booked.')
            return redirect('rental', equipment_id=equipment_id)

        if is_db:
            price_per_day = equip.price_per_day
            name = equip.name
        else:
            price_per_day = equip['price_per_day']
            name = equip['name']

        total_price = days * price_per_day

        Booking.objects.filter(
            user=request.user,
            equipment_id=equipment_id,
            status='pending',
            start_date=start_date,
            end_date=end_date
        ).delete()

        pending_booking = Booking.objects.create(
            user=request.user,
            equipment_name=name,
            equipment_id=equipment_id,
            start_date=start_date,
            end_date=end_date,
            days=days,
            total_price=total_price,
            status='pending'
        )

        request.session['pending_booking_id'] = pending_booking.id
        request.session['rental_details'] = {
            'equipment_id': equipment_id,
            'equipment_name': name,
            'start_date': start_date,
            'end_date': end_date,
            'days': days,
            'total_price': total_price,
        }
        return redirect('payment')

    if is_db:
        template_equip = equip
    else:
        template_equip = type('DummyEquipment', (), {'name': equip['name'], 'price_per_day': equip['price_per_day']})()
    return render(request, 'accounts/rental.html', {'equipment': template_equip})

# ========== LUHN CHECK FUNCTION ==========
def luhn_check(card_number):
    """Luhn algorithm to validate card number"""
    digits = [int(d) for d in card_number if d.isdigit()]
    if len(digits) != 16:
        return False
    checksum = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        checksum += d
    return checksum % 10 == 0

# ========== UPDATED PAYMENT VIEW WITH BALANCE CHECK ==========
@login_required
def payment(request):
    rental_details = request.session.get('rental_details')
    if not rental_details:
        messages.error(request, 'No rental information found.')
        return redirect('marketplace')

    if request.method == 'POST':
        card_number = request.POST.get('card_number', '').replace(' ', '').replace('-', '')
        expiry_month = request.POST.get('expiry_month')
        expiry_year = request.POST.get('expiry_year')
        cvv = request.POST.get('cvv')

        # 1. Card number validation (Luhn)
        errors = []
        if not card_number or not card_number.isdigit() or len(card_number) != 16:
            errors.append('Card number must be 16 digits.')
        elif not luhn_check(card_number):
            errors.append('Invalid card number (Luhn check failed).')

        # 2. Expiry validation
        if not expiry_month or not expiry_year:
            errors.append('Expiry date is required.')
        else:
            try:
                month = int(expiry_month)
                year = int(expiry_year)
                current_year = datetime.now().year % 100
                current_month = datetime.now().month
                if month < 1 or month > 12:
                    errors.append('Invalid expiry month.')
                elif year < current_year or (year == current_year and month < current_month):
                    errors.append('Card has expired.')
            except ValueError:
                errors.append('Invalid expiry date.')

        # 3. CVV validation
        if not cvv or not cvv.isdigit() or len(cvv) not in [3, 4]:
            errors.append('CVV must be 3 or 4 digits.')

        if errors:
            for err in errors:
                messages.error(request, err)
            return redirect('payment')

        # 4. Detect card type from first digit
        first_digit = card_number[0]
        if first_digit == '4':
            card_type = 'Visa'
        elif first_digit == '5':
            card_type = 'Mastercard'
        elif first_digit == '3':
            card_type = 'American Express'
        else:
            card_type = 'Unknown'

        amount = float(rental_details['total_price'])

        # 5. REALISTIC BANK SIMULATION: check user's balance
        user_balance = request.user.bank_balance  # from the new field

        if user_balance < amount:
            messages.error(request, f'Insufficient funds. Your balance is KES {user_balance:.2f}.')
            return redirect('payment')

        # 6. Deduct balance
        request.user.bank_balance -= amount
        request.user.save()

        # 7. Record transaction
        Transaction.objects.create(
            user=request.user,
            amount=amount,
            card_number=card_number[-4:],
            card_type=card_type,
            status='success'
        )

        # 8. Update pending booking to confirmed
        booking_id = request.session.get('pending_booking_id')
        if booking_id:
            try:
                booking = Booking.objects.get(id=booking_id, user=request.user, status='pending')
                booking.status = 'confirmed'
                booking.save()
                messages.success(request, f'Payment of KES {amount} successful! Booking #{booking.id} confirmed.')
            except Booking.DoesNotExist:
                messages.warning(request, 'Booking not found, but payment recorded.')
        else:
            messages.warning(request, 'No pending booking associated, but payment recorded.')

        # 9. Clean session
        request.session.pop('rental_details', None)
        request.session.pop('pending_booking_id', None)

        return redirect('my_bookings')

    context = {
        'total_price': rental_details['total_price'],
        'equipment_name': rental_details['equipment_name'],
    }
    return render(request, 'accounts/payment.html', context)

@login_required
def payment_success(request):
    return render(request, 'accounts/payment_success.html')

@login_required
def my_bookings(request):
    bookings = Booking.objects.filter(user=request.user).order_by('-booking_date')
    return render(request, 'accounts/bookings.html', {'bookings': bookings})

# ========== CHECKOUT BOOKING ==========
@login_required
def checkout_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user, status='pending')
    rental_details = {
        'equipment_id': booking.equipment_id,
        'equipment_name': booking.equipment_name,
        'start_date': booking.start_date.strftime('%Y-%m-%d'),
        'end_date': booking.end_date.strftime('%Y-%m-%d'),
        'days': booking.days,
        'total_price': str(booking.total_price),
    }
    request.session['rental_details'] = rental_details
    request.session['pending_booking_id'] = booking.id
    messages.info(request, 'Please complete your payment to confirm the booking.')
    return redirect('payment')

# ========== VENDOR, ADMIN, OTHER VIEWS ==========
@login_required
def vendor_dashboard(request):
    if request.user.role not in ['vendor', 'admin']:
        messages.error(request, 'Access denied. Vendor area only.')
        return redirect('marketplace')
    my_listings = Equipment.objects.filter(owner=request.user)
    return render(request, 'accounts/vendor_dashboard.html', {'listings': my_listings})

@login_required
def admin_dashboard(request):
    if request.user.role != 'admin':
        messages.error(request, 'Access denied.')
        return redirect('marketplace')
    return redirect('/admin/')

@login_required
def role_redirect(request):
    if request.user.role == 'admin':
        return redirect('admin_dashboard')
    elif request.user.role == 'vendor':
        return redirect('vendor_dashboard')
    else:
        return redirect('marketplace')

@login_required
@vendor_required
def add_equipment(request):
    if request.method == 'POST':
        form = EquipmentForm(request.POST, request.FILES)
        if form.is_valid():
            equipment = form.save(commit=False)
            equipment.owner = request.user
            equipment.save()
            messages.success(request, 'Equipment added successfully.')
            return redirect('vendor_dashboard')
    else:
        form = EquipmentForm()
    return render(request, 'accounts/add_equipment.html', {'form': form})

@login_required
@vendor_required
def edit_equipment(request, equipment_id):
    equipment = get_object_or_404(Equipment, id=equipment_id, owner=request.user)
    if request.method == 'POST':
        form = EquipmentForm(request.POST, request.FILES, instance=equipment)
        if form.is_valid():
            form.save()
            messages.success(request, 'Equipment updated successfully.')
            return redirect('vendor_dashboard')
    else:
        form = EquipmentForm(instance=equipment)
    return render(request, 'accounts/edit_equipment.html', {'form': form})

@login_required
@vendor_required
def delete_equipment(request, equipment_id):
    equipment = get_object_or_404(Equipment, id=equipment_id, owner=request.user)
    equipment.delete()
    messages.success(request, 'Equipment deleted.')
    return redirect('vendor_dashboard')

@login_required
def purchase(request, equipment_id):
    equip = get_object_or_404(Equipment, id=equipment_id, is_active=True)
    if equip.listing_type not in ['sale', 'both']:
        messages.error(request, 'This item is not for sale.')
        return redirect('marketplace')
    if request.method == 'POST':
        quantity = int(request.POST.get('quantity', 1))
        if quantity > equip.quantity_available:
            messages.error(request, 'Not enough stock.')
            return redirect('purchase', equipment_id=equipment_id)
        total = quantity * equip.sale_price
        messages.success(request, f'Purchase of {equip.name} for KES {total} initiated.')
        return redirect('marketplace')
    else:
        return render(request, 'accounts/purchase.html', {'equipment': equip})

@login_required
def log_maintenance(request):
    if request.method == 'POST':
        equipment_id = request.POST.get('equipment_id')
        technician = request.POST.get('technician')
        service_type = request.POST.get('service_type')
        cost = request.POST.get('cost') or 0
        description = request.POST.get('description')
        next_due = request.POST.get('next_due_date')
        equipment = get_object_or_404(Equipment, id=equipment_id)
        MaintenanceLog.objects.create(
            equipment=equipment,
            technician=technician,
            service_type=service_type,
            cost=cost,
            description=description,
            next_due_date=next_due if next_due else None
        )
        messages.success(request, 'Maintenance logged.')
    return redirect('maintenance2')

@login_required
def schedule_calibration(request):
    if request.method == 'POST':
        equipment_id = request.POST.get('equipment_id')
        last_cal = request.POST.get('last_calibration')
        next_cal = request.POST.get('next_calibration')
        equipment = get_object_or_404(Equipment, id=equipment_id)
        cal_schedule, created = CalibrationSchedule.objects.get_or_create(equipment=equipment)
        if last_cal:
            cal_schedule.last_calibration = last_cal
        if next_cal:
            cal_schedule.next_calibration = next_cal
        cal_schedule.save()
        messages.success(request, 'Calibration schedule updated.')
    return redirect('maintenance2')

@login_required
def upload_document(request):
    if request.method == 'POST':
        equipment_id = request.POST.get('equipment_id')
        title = request.POST.get('title')
        file = request.FILES.get('file')
        equipment = get_object_or_404(Equipment, id=equipment_id)
        if file:
            EquipmentDocument.objects.create(
                equipment=equipment,
                title=title,
                file=file
            )
            messages.success(request, 'Document uploaded.')
        else:
            messages.error(request, 'No file selected.')
    return redirect('maintenance2')

@login_required
def export_maintenance_logs(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="maintenance_logs.csv"'
    writer = csv.writer(response)
    writer.writerow(['Equipment', 'Date', 'Technician', 'Service Type', 'Cost', 'Description', 'Next Due'])
    logs = MaintenanceLog.objects.select_related('equipment').order_by('-date')
    for log in logs:
        writer.writerow([log.equipment.name, log.date, log.technician, log.get_service_type_display(), log.cost, log.description, log.next_due_date])
    return response