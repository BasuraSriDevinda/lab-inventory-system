from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models


class UserManager(BaseUserManager):
    def create_user(self, email, name, user_type, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, name=name, user_type=user_type, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, name, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(email, name, user_type='admin', password=password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    USER_TYPES = [
    ('pending',               'Pending Approval'),   # ← add this
    ('undergraduate_student', 'Undergraduate Student'),
    ('research_assistant',    'Research Assistant'),
    ('lecturer',              'Lecturer'),
    ('lab_incharge',          'Lab In-Charge'),
    ('technical_officer',     'Technical Officer'),
    ('admin',                 'Admin'),
    ]

    user_id   = models.AutoField(primary_key=True)
    name      = models.CharField(max_length=150)
    email     = models.EmailField(unique=True)
    phone     = models.CharField(max_length=20, blank=True, null=True)
    user_type = models.CharField(max_length=30, choices=USER_TYPES)

    is_active   = models.BooleanField(default=True)
    is_staff    = models.BooleanField(default=False)
    date_joined = models.DateTimeField(auto_now_add=True)

    # These override PermissionsMixin's fields with unique related_names
    groups = models.ManyToManyField(
        'auth.Group',
        blank=True,
        related_name='chemlab_users',
        verbose_name='groups',
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        blank=True,
        related_name='chemlab_users',
        verbose_name='user permissions',
    )

    USERNAME_FIELD  = 'email'
    REQUIRED_FIELDS = ['name']

    objects = UserManager()

    class Meta:
        app_label = 'accounts'

    def __str__(self):
        return f"{self.name} ({self.get_user_type_display()})"
class UndergraduateStudent(models.Model):
    ugs_id     = models.AutoField(primary_key=True)
    user       = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile')
    student_id = models.CharField(max_length=50, unique=True)
    program    = models.CharField(max_length=100)
    batch      = models.CharField(max_length=20)

    def __str__(self):
        return f"{self.user.name} - {self.student_id}"


class ResearchAssistant(models.Model):
    gra_id        = models.AutoField(primary_key=True)
    user          = models.OneToOneField(User, on_delete=models.CASCADE, related_name='ra_profile')
    gra_id_number = models.CharField(max_length=50, unique=True)
    research_area = models.CharField(max_length=150)

    def __str__(self):
        return f"{self.user.name} - {self.gra_id_number}"


class Lecturer(models.Model):
    lecturer_id = models.AutoField(primary_key=True)
    user        = models.OneToOneField(User, on_delete=models.CASCADE, related_name='lecturer_profile')
    staff_id    = models.CharField(max_length=50, unique=True)
    department  = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.user.name} - {self.department}"


class LabInCharge(models.Model):
    lab_incharge_id = models.AutoField(primary_key=True)
    user            = models.OneToOneField(User, on_delete=models.CASCADE, related_name='incharge_profile')

    def __str__(self):
        return f"{self.user.name} (Lab In-Charge)"


class TechnicalOfficer(models.Model):
    to_id       = models.AutoField(primary_key=True)
    user        = models.OneToOneField(User, on_delete=models.CASCADE, related_name='to_profile')
    employee_id = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return f"{self.user.name} - {self.employee_id}"


class Supervision(models.Model):
    SUPERVISION_TYPES = [
        ('undergraduate', 'Undergraduate'),
        ('research',      'Research'),
    ]
    supervision_id   = models.AutoField(primary_key=True)
    student          = models.ForeignKey(User, on_delete=models.CASCADE, related_name='supervised_by')
    supervisor       = models.ForeignKey(User, on_delete=models.CASCADE, related_name='supervises')
    start_date       = models.DateField()
    supervision_type = models.CharField(max_length=30, choices=SUPERVISION_TYPES)

    def __str__(self):
        return f"{self.supervisor.name} to {self.student.name}"