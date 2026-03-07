from django import forms
from django.contrib.auth.forms import AuthenticationForm
from .models import User


# Login Form
class LoginForm(AuthenticationForm):
    username = forms.EmailField(
        label='Email Address',
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'university of kelaniya',
        })
    )
    password = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': '........',
        })
    )
    remember_me = forms.BooleanField(
        required=False,
        label='Remember me',
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )


# Register Form — no role field
class RegisterForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': '........'})
    )
    password2 = forms.CharField(
        label='Confirm Password',
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': '........'})
    )

    class Meta:
        model  = User
        fields = ['name', 'email', 'phone']
        widgets = {
            'name':  forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Full Name'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'you@kln.ac.lk'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+94 71 000 0000'}),
        }

    def clean_email(self):
        email = self.cleaned_data.get('email', '').lower()

        # Only allow University of Kelaniya emails
        #if not email.endswith('@kln.ac.lk') and not email.endswith('@stu.kln.ac.lk'):
        if not email.endswith('kln.ac.lk'):
            raise forms.ValidationError(
                "Only University of Kelaniya email addresses are allowed (@kln.ac.lk)."
            )
        return email

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get('password') != cleaned_data.get('password2'):
            raise forms.ValidationError("Passwords do not match.")
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])

        # Auto-assign role based on email
        email = self.cleaned_data.get('email', '')
        if 'stu' in email.lower():
            user.user_type = 'undergraduate_student'
        else:
            user.user_type = 'pending'

        if commit:
            user.save()
        return user

# Forgot Password Form
class ForgotPasswordForm(forms.Form):
    email_or_username = forms.CharField(
        label='Email or Username',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your email or username',
        })
    )