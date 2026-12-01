
from decimal import Decimal
from functools import wraps

from django.contrib import messages
from django.contrib.auth import (
    authenticate,
    login,
    logout,
    get_user_model,
)
from django.shortcuts import render, redirect
from django.views.decorators.http import require_http_methods, require_POST

from .forms import SignupForm, LoginForm
from .models import PredictionHistory
from .ml.prediction import predict_price, format_inr, load_metadata
from .otp import send_otp_email, verify_otp

User = get_user_model()


def otp_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')

        if not request.session.get('otp_verified'):
            return redirect('login')

        return view_func(request, *args, **kwargs)

    return wrapper


@otp_required
def home(request):
    try:
        metadata = load_metadata()
        locations = metadata['locations']
        metrics = metadata['metrics']
    except FileNotFoundError:
        locations = []
        metrics = None

    return render(request, 'price_app/index.html', {
        'locations': locations,
        'metrics': metrics,
    })


def signup(request):
    if request.method == 'POST':
        form = SignupForm(request.POST)

        if form.is_valid():
            email = form.cleaned_data['email'].strip().lower()

            user = User.objects.create_user(
                username=email,
                email=email,
                first_name=form.cleaned_data['first_name'],
                password=form.cleaned_data['password1'],
                is_active=False,
            )

            try:
                send_otp_email(user, email, 'signup')
            except Exception:
                user.delete()
                messages.error(
                    request,
                    'Unable to send verification email. Please try again.'
                )
                return render(
                    request,
                    'price_app/signup.html',
                    {'form': form}
                )

            request.session['pending_user_id'] = user.id
            request.session['pending_email'] = email
            request.session['pending_purpose'] = 'signup'

            return redirect('verify_otp')

    else:
        form = SignupForm()

    return render(request, 'price_app/signup.html', {
        'form': form
    })


def user_login(request):
    if request.method == 'POST':
        form = LoginForm(request.POST)

        if form.is_valid():
            email = form.cleaned_data['email'].strip().lower()
            password = form.cleaned_data['password']

            user = authenticate(
                request,
                username=email,
                password=password
            )

            if user is not None:
                if not user.is_active:
                    messages.error(
                        request,
                        'Please complete email verification first.'
                    )
                    return render(
                        request,
                        'price_app/login.html',
                        {'form': form}
                    )

                try:
                    send_otp_email(user, email, 'login')
                except Exception:
                    messages.error(
                        request,
                        'Unable to send OTP. Please try again.'
                    )
                    return render(
                        request,
                        'price_app/login.html',
                        {'form': form}
                    )

                logout(request)

                request.session['pending_user_id'] = user.id
                request.session['pending_email'] = email
                request.session['pending_purpose'] = 'login'

                return redirect('verify_otp')

            messages.error(request, 'Invalid email or password.')

    else:
        form = LoginForm()

    return render(request, 'price_app/login.html', {
        'form': form
    })


def google_otp_start(request):
    if not request.user.is_authenticated:
        return redirect('login')

    user = request.user
    email = user.email.strip().lower()

    if not email:
        logout(request)
        messages.error(
            request,
            'Your Google account does not have an email address.'
        )
        return redirect('login')

    user_id = user.id

    try:
        send_otp_email(user, email, 'google')
    except Exception:
        logout(request)
        messages.error(
            request,
            'Unable to send Google login OTP. Please try again.'
        )
        return redirect('login')

    logout(request)

    request.session['pending_user_id'] = user_id
    request.session['pending_email'] = email
    request.session['pending_purpose'] = 'google'

    return redirect('verify_otp')


def verify_otp_view(request):
    email = request.session.get('pending_email')
    purpose = request.session.get('pending_purpose')
    user_id = request.session.get('pending_user_id')

    if not email or not purpose or not user_id:
        return redirect('login')

    if request.method == 'POST':
        entered_otp = request.POST.get('otp', '').strip()

        if not entered_otp.isdigit() or len(entered_otp) != 6:
            messages.error(request, 'Enter a valid 6-digit OTP.')

        elif verify_otp(email, purpose, entered_otp):

            try:
                user = User.objects.get(
                    id=user_id,
                    email__iexact=email
                )
            except User.DoesNotExist:
                messages.error(
                    request,
                    'Account not found. Please sign in again.'
                )
                return redirect('login')

            if purpose == 'signup':
                user.is_active = True
                user.save(update_fields=['is_active'])

            login(
                request,
                user,
                backend='django.contrib.auth.backends.ModelBackend'
            )

            request.session['otp_verified'] = True

            for key in [
                'pending_user_id',
                'pending_email',
                'pending_purpose'
            ]:
                request.session.pop(key, None)

            return redirect('home')

        else:
            messages.error(
                request,
                'Incorrect or expired OTP. Please try again.'
            )

    return render(request, 'price_app/verify_otp.html', {
        'email': email
    })


def resend_otp(request):
    if request.method != 'POST':
        return redirect('verify_otp')

    email = request.session.get('pending_email')
    purpose = request.session.get('pending_purpose')
    user_id = request.session.get('pending_user_id')

    if not email or not purpose or not user_id:
        return redirect('login')

    try:
        user = User.objects.get(id=user_id)
        send_otp_email(user, email, purpose)
        messages.success(
            request,
            'A new OTP has been sent to your email.'
        )
    except Exception as error:
        messages.error(request, str(error))

    return redirect('verify_otp')


@require_POST
def user_logout(request):
    logout(request)
    return redirect('login')


@otp_required
@require_http_methods(['POST'])
def predict(request):

    values = {
        'location': request.POST.get('location', ''),
        'bhk': request.POST.get('bhk'),
        'area_sqft': request.POST.get('area_sqft'),
        'bathrooms': request.POST.get('bathrooms') or None,
        'balconies': request.POST.get('balconies') or None,
        'floor_number': request.POST.get('floor_number') or None,
        'total_floors': request.POST.get('total_floors') or None,
        'parking_spaces': request.POST.get('parking_spaces') or None,
        'status': request.POST.get('status') or None,
        'transaction': request.POST.get('transaction') or None,
        'furnishing': request.POST.get('furnishing') or None,
        'facing': request.POST.get('facing') or None,
        'overlooking': request.POST.get('overlooking') or None,
        'ownership': request.POST.get('ownership') or None,
    }

    try:
        amount = predict_price(values)

        formatted_amount = format_inr(amount)

        PredictionHistory.objects.create(
            user=request.user,
            location=values['location'],
            bhk=float(values['bhk']),
            area_sqft=float(values['area_sqft']),
            bathrooms=float(values['bathrooms']) if values['bathrooms'] else None,
            balconies=float(values['balconies']) if values['balconies'] else None,
            floor_number=float(values['floor_number']) if values['floor_number'] else None,
            total_floors=float(values['total_floors']) if values['total_floors'] else None,
            parking_spaces=float(values['parking_spaces']) if values['parking_spaces'] else None,
            status=values['status'],
            transaction=values['transaction'],
            furnishing=values['furnishing'],
            facing=values['facing'],
            overlooking=values['overlooking'],
            ownership=values['ownership'],
            predicted_price=Decimal(str(round(float(amount), 2))),
        )

        return render(
            request,
            'price_app/result.html',
            {
                'amount': formatted_amount,
                'predicted_price': formatted_amount,
                'amount_raw': round(float(amount), 2),
                'values': values,
            }
        )

    except (ValueError, TypeError, FileNotFoundError, ArithmeticError) as error:

        metadata = load_metadata()

        return render(
            request,
            'price_app/index.html',
            {
                'locations': metadata['locations'],
                'error': str(error),
                'form_values': request.POST,
                'metrics': metadata['metrics'],
            },
            status=400
        )


@otp_required
def prediction_history(request):
    history = PredictionHistory.objects.filter(
        user=request.user
    )

    return render(request, 'price_app/history.html', {
        'history': history,
    })
