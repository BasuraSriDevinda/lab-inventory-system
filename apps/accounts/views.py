from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.forms import SetPasswordForm
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.conf import settings
from .forms import LoginForm, RegisterForm, ForgotPasswordForm
from .models import User
from django.core.cache import cache
import requests


# ─── Login View ───────────────────────────────────────────────────────────────
def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    form = LoginForm(request, data=request.POST or None)

    if request.method == 'POST':
        if form.is_valid():
            user = form.get_user()

            if user.user_type == 'pending':
                messages.error(request, "Your account is pending admin approval. Please wait.")
                return render(request, 'accounts/login.html', {'form': form})

            if not form.cleaned_data.get('remember_me'):
                request.session.set_expiry(0)
            else:
                request.session.set_expiry(1209600)  # 2 weeks

            login(request, user)
            messages.success(request, f"Welcome back, {user.name}!")
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid email or password.")

    return render(request, 'accounts/login.html', {'form': form})


# ─── Register View ────────────────────────────────────────────────────────────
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


# ─── Logout View ──────────────────────────────────────────────────────────────
@login_required
def logout_view(request):
    logout(request)
    messages.success(request, "You have been logged out.")
    return redirect('login')


# ─── Dashboard View ───────────────────────────────────────────────────────────
@login_required
def dashboard_view(request):
    user = request.user
    context = {'user': user}
    if user.user_type == 'admin':
        context['pending_count'] = User.objects.filter(user_type='pending').count()
    return render(request, 'accounts/dashboard.html', context)


# ─── Profile View ─────────────────────────────────────────────────────────────
@login_required
def profile_view(request):
    return render(request, 'accounts/profile.html', {'user': request.user})


# ─── Pending Users View (Admin only) ──────────────────────────────────────────
@login_required
def pending_users_view(request):
    if request.user.user_type != 'admin':
        messages.error(request, "Access denied.")
        return redirect('dashboard')

    pending = User.objects.filter(user_type='pending').order_by('date_joined')
    return render(request, 'accounts/pending_users.html', {'pending': pending})


# ─── Helper: Send email via Brevo API ─────────────────────────────────────────
def send_brevo_email(to_email, to_name, subject, html_body, text_body):
    """
    Sends real email via Brevo HTTP API.
    API key is loaded from .env — never hardcoded.
    """
    url = "https://api.brevo.com/v3/smtp/email"
    headers = {
        "accept": "application/json",
        "content-type": "application/json",
        "api-key": settings.BREVO_API_KEY,
    }
    payload = {
        "sender": {"name": "ChemLab", "email": "basuradavinda463@gmail.com"},
        "to": [{"email": to_email, "name": to_name}],
        "subject": subject,
        "htmlContent": html_body,
        "textContent": text_body,
    }
    response = requests.post(url, json=payload, headers=headers)
    response.raise_for_status()
    return response.json()


# ─── Forgot Password View ─────────────────────────────────────────────────────
def forgot_password_view(request):
    form = ForgotPasswordForm(request.POST or None)

    if request.method == 'POST':
        if form.is_valid():
            email_or_username = form.cleaned_data['email_or_username'].strip()

            # Find user by email or name
            user = None
            try:
                user = User.objects.get(email=email_or_username)
            except User.DoesNotExist:
                try:
                    user = User.objects.get(name=email_or_username)
                except User.DoesNotExist:
                    user = None

            if user:
                # Rate limit: 1 email per user every 60 seconds
                cache_key = f'pwd_reset_{user.pk}'
                if cache.get(cache_key):
                    messages.warning(
                        request,
                        'A reset link was already sent. Please wait 60 seconds before trying again.'
                    )
                    return render(request, 'accounts/forgot_password.html', {'form': form})
                cache.set(cache_key, True, timeout=60)

                # Generate secure token
                token = default_token_generator.make_token(user)
                uid   = urlsafe_base64_encode(force_bytes(user.pk))
                reset_link = request.build_absolute_uri(
                    f'/accounts/reset-password/{uid}/{token}/'
                )

                # HTML email body
                html_body = f"""
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <style>
    body {{ font-family: Arial, sans-serif; background: #f4f6f9; margin: 0; padding: 0; }}
    .wrapper {{ max-width: 560px; margin: 40px auto; background: #fff; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }}
    .header {{ background: #2563eb; padding: 28px 32px; text-align: center; }}
    .header h1 {{ color: #fff; margin: 0; font-size: 22px; }}
    .body {{ padding: 32px; color: #374151; font-size: 15px; line-height: 1.7; }}
    .body p {{ margin: 0 0 16px; }}
    .btn-wrap {{ text-align: center; margin: 28px 0; }}
    .btn {{ display: inline-block; background: #2563eb; color: #fff !important; text-decoration: none; padding: 13px 32px; border-radius: 6px; font-size: 15px; font-weight: bold; }}
    .notice {{ background: #f9fafb; border-left: 4px solid #e5e7eb; padding: 12px 16px; font-size: 13px; color: #6b7280; border-radius: 4px; }}
    .footer {{ text-align: center; padding: 20px 32px; font-size: 12px; color: #9ca3af; border-top: 1px solid #f3f4f6; }}
    .link-fallback {{ word-break: break-all; color: #2563eb; font-size: 13px; }}
  </style>
</head>
<body>
  <div class="wrapper">
    <div class="header"><h1>🔑 Password Reset — ChemLab</h1></div>
    <div class="body">
      <p>Hi <strong>{user.name}</strong>,</p>
      <p>We received a request to reset your <strong>ChemLab</strong> password.</p>
      <p>Click the button below to set a new password:</p>
      <div class="btn-wrap">
        <a href="{reset_link}" class="btn">Reset My Password</a>
      </div>
      <div class="notice">
        ⏱ This link expires in <strong>24 hours</strong>.<br>
        If you did not request this, you can safely ignore this email.
      </div>
      <p style="margin-top:20px;font-size:13px;color:#6b7280;">
        Button not working? Paste this into your browser:<br>
        <a href="{reset_link}" class="link-fallback">{reset_link}</a>
      </p>
    </div>
    <div class="footer">© ChemLab &nbsp;|&nbsp; Automated email — please do not reply.</div>
  </div>
</body>
</html>"""

                # Plain text fallback
                text_body = (
                    f"Hi {user.name},\n\n"
                    f"Reset your ChemLab password using this link:\n{reset_link}\n\n"
                    f"This link expires in 24 hours.\n\n"
                    f"If you did not request this, ignore this email.\n\n"
                    f"— ChemLab Team"
                )

                # Send via Brevo API
                try:
                    response = send_brevo_email(
                        to_email=user.email,
                        to_name=user.name,
                        subject="ChemLab — Password Reset",
                        html_body=html_body,
                        text_body=text_body,
                    )
                    print(f"[EMAIL SENT] {response}")
                    messages.success(
                        request,
                        "✅ Password reset link sent! Please check your email inbox (and spam folder)."
                    )

                except Exception as e:
                    print(f"[EMAIL ERROR] {e}")
                    messages.warning(
                        request,
                        f"Could not send email. Use this link to reset your password: {reset_link}"
                    )
            else:
                messages.error(request, "No account found with that email or username.")

    return render(request, 'accounts/forgot_password.html', {'form': form})


# ─── Reset Password View ──────────────────────────────────────────────────────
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