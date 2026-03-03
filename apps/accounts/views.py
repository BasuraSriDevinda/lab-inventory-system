from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.forms import SetPasswordForm
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.core.mail import send_mail
from django.conf import settings as django_settings
from .forms import LoginForm, RegisterForm, ForgotPasswordForm
from .models import User


# Login View
def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    form = LoginForm(request, data=request.POST or None)

    if request.method == 'POST':
        if form.is_valid():
            user = form.get_user()

            # Block pending users
            if user.user_type == 'pending':
                messages.error(request, "Your account is pending admin approval. Please wait.")
                return render(request, 'accounts/login.html', {'form': form})

            # Remember me
            if not form.cleaned_data.get('remember_me'):
                request.session.set_expiry(0)  # session expires on browser close
            else:
                request.session.set_expiry(1209600)  # 2 weeks

            login(request, user)
            messages.success(request, f"Welcome back, {user.name}!")
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid email or password.")

    return render(request, 'accounts/login.html', {'form': form})


# Register View
def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    form = RegisterForm(request.POST or None)

    if request.method == 'POST':
        if form.is_valid():
            user = form.save()
            if user.user_type == 'undergraduate_student':
                messages.success(request, "Account created! You can now log in.")
            else:
                messages.info(request, "Account created! Please wait for admin approval before logging in.")
            return redirect('login')
        else:
            messages.error(request, "Please fix the errors below.")

    return render(request, 'accounts/register.html', {'form': form})


# Logout View
@login_required
def logout_view(request):
    logout(request)
    messages.success(request, "You have been logged out.")
    return redirect('login')


# Dashboard View
@login_required
def dashboard_view(request):
    return render(request, 'accounts/dashboard.html', {'user': request.user})


# Profile View
@login_required
def profile_view(request):
    return render(request, 'accounts/profile.html', {'user': request.user})


# Forgot Password View
def forgot_password_view(request):
    form = ForgotPasswordForm(request.POST or None)

    if request.method == 'POST':
        if form.is_valid():
            email = form.cleaned_data['email']
            try:
                user = User.objects.get(email=email)
                # Generate reset token
                token = default_token_generator.make_token(user)
                uid   = urlsafe_base64_encode(force_bytes(user.pk))
                reset_link = request.build_absolute_uri(
                    f'/accounts/reset-password/{uid}/{token}/'
                )
                # Send email
                send_mail(
                    subject='ChemLab — Password Reset',
                    message=f'Hi {user.name},\n\nClick the link to reset your password:\n{reset_link}\n\nThis link expires in 24 hours.',
                    from_email=django_settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[email],
                    fail_silently=False,
                )
                messages.success(request, "Password reset link sent to your email!")
            except User.DoesNotExist:
                messages.error(request, "No account found with that email address.")

    return render(request, 'accounts/forgot_password.html', {'form': form})


# Reset Password View
def reset_password_view(request, uidb64, token):
    try:
        uid  = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, User.DoesNotExist):
        user = None

    if user and default_token_generator.check_token(user, token):
        form = SetPasswordForm(user, request.POST or None)
        if request.method == 'POST' and form.is_valid():
            form.save()
            messages.success(request, "Password reset successful! Please log in.")
            return redirect('login')
        return render(request, 'accounts/reset_password.html', {'form': form})
    else:
        messages.error(request, "Invalid or expired reset link.")
        return redirect('forgot_password')