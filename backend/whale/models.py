from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models
from django.utils import timezone
import bcrypt

class UserManager(BaseUserManager):
    use_in_migrations = True
    def create_user(self, email, password=None, **extra_fields):
        if not email: raise ValueError("El email es obligatorio")
        user = self.model(email=self.normalize_email(email).strip().lower(), **extra_fields)
        if password: user.set_password(password)
        else: user.set_unusable_password()
        user.save(using=self._db)
        return user
    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("role", "ADMIN")
        return self.create_user(email, password, **extra_fields)

class User(AbstractBaseUser):
    ROLE_CHOICES = [("USER", "USER"), ("TECHNICIAN", "TECHNICIAN"), ("ADMIN", "ADMIN")]
    id = models.AutoField(primary_key=True)
    email = models.EmailField(max_length=255, unique=True, db_index=True)
    password = models.CharField(max_length=255, db_column="hashed_password")
    first_name = models.CharField(max_length=75, null=True, blank=True)
    last_name = models.CharField(max_length=75, null=True, blank=True)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default="USER")
    last_login = None
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    objects = UserManager()
    class Meta:
        db_table = "users"
        managed = False
    @property
    def is_staff(self): return self.role in ("TECHNICIAN", "ADMIN")
    @property
    def is_active(self): return True
    @property
    def full_name(self): return " ".join(x for x in (self.first_name, self.last_name) if x) or None
    def get_full_name(self): return self.full_name or self.email
    def get_short_name(self): return self.first_name or self.email
    def check_password(self, raw_password):
        # Haniel stored passlib/bcrypt hashes directly. Verify them in place, then
        # transparently upgrade successful logins to Django's configured hasher.
        encoded = self.password or ""
        if encoded.startswith(("$2a$", "$2b$", "$2y$")):
            try: valid = bcrypt.checkpw(raw_password.encode(), encoded.encode())
            except (ValueError, TypeError): valid = False
            if valid:
                self.set_password(raw_password)
                self.save(update_fields=["password"])
            return valid
        from django.contrib.auth.hashers import check_password
        return check_password(raw_password, encoded)
    def __str__(self): return self.email


class BackupEmailRateEvent(models.Model):
    id = models.AutoField(primary_key=True)
    key = models.CharField(max_length=64, null=False)
    created_at = models.DateTimeField(null=False, db_index=True, default=timezone.now)
    class Meta:
        db_table = 'backup_email_rate_events'
        managed = False


class BlogPost(models.Model):
    content = models.TextField(null=False)
    image_url = models.CharField(max_length=500, null=True)
    id = models.AutoField(primary_key=True)
    title = models.CharField(max_length=200, null=False)
    created_at = models.DateTimeField(null=False, default=timezone.now)
    class Meta:
        db_table = 'blog_posts'
        managed = False


class IpBlock(models.Model):
    id = models.AutoField(primary_key=True)
    ip = models.CharField(max_length=64, null=False, db_index=True)
    kind = models.CharField(max_length=20, null=False)
    reason = models.CharField(max_length=255, null=True)
    blocked_until = models.DateTimeField(null=False, db_index=True)
    released_at = models.DateTimeField(null=True)
    released_by = models.IntegerField(null=True)
    created_at = models.DateTimeField(null=False, default=timezone.now)
    class Meta:
        db_table = 'ip_blocks'
        managed = False


class JobApplication(models.Model):
    id = models.AutoField(primary_key=True)
    full_name = models.CharField(max_length=150, null=False)
    email = models.CharField(max_length=320, null=False)
    phone = models.CharField(max_length=50, null=True)
    location = models.CharField(max_length=150, null=False)
    area = models.CharField(max_length=60, null=False)
    experience_level = models.CharField(max_length=30, null=True)
    linkedin_url = models.CharField(max_length=500, null=True)
    github_url = models.CharField(max_length=500, null=True)
    cv_url = models.CharField(max_length=500, null=True)
    motivation = models.TextField(null=False)
    availability = models.CharField(max_length=30, null=True)
    consent = models.BooleanField(null=False, default=False)
    consent_at = models.DateTimeField(null=True)
    status = models.CharField(max_length=11, null=False, db_index=True, default='nueva', choices=[('nueva', 'nueva'), ('en_revision', 'en_revision'), ('entrevista', 'entrevista'), ('descartada', 'descartada'), ('contratada', 'contratada')])
    deleted_at = models.DateTimeField(null=True, db_index=True)
    updated_at = models.DateTimeField(null=False, default=timezone.now)
    created_at = models.DateTimeField(null=False, default=timezone.now)
    class Meta:
        db_table = 'job_applications'
        managed = False


class Partner(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=200, null=False)
    logo_url = models.CharField(max_length=500, null=True)
    industry = models.CharField(max_length=120, null=False)
    updated_at = models.DateTimeField(null=False, default=timezone.now)
    created_at = models.DateTimeField(null=False, default=timezone.now)
    class Meta:
        db_table = 'partners'
        managed = False


class PortfolioItem(models.Model):
    description = models.TextField(null=False)
    status = models.CharField(max_length=11, null=False, default='en_progreso', choices=[('terminado', 'terminado'), ('en_progreso', 'en_progreso')])
    client_name = models.CharField(max_length=200, null=True)
    project_url = models.CharField(max_length=500, null=True)
    logo_url = models.CharField(max_length=1000, null=True)
    position = models.IntegerField(null=False, db_index=True, default=0)
    style = models.JSONField(null=False, default=dict)
    blocks = models.JSONField(null=False, default=list)
    id = models.AutoField(primary_key=True)
    title = models.CharField(max_length=200, null=False)
    created_at = models.DateTimeField(null=False, default=timezone.now)
    class Meta:
        db_table = 'portfolio_items'
        managed = False


class Service(models.Model):
    description = models.TextField(null=False)
    image_url = models.CharField(max_length=500, null=True)
    id = models.AutoField(primary_key=True)
    title = models.CharField(max_length=200, null=False)
    created_at = models.DateTimeField(null=False, default=timezone.now)
    class Meta:
        db_table = 'services'
        managed = False


class AgileProject(models.Model):
    id = models.AutoField(primary_key=True)
    key = models.CharField(max_length=10, null=False)
    name = models.CharField(max_length=140, null=False)
    description = models.TextField(null=False, default='')
    status = models.CharField(max_length=16, null=False, default='ACTIVE')
    sprint_length_weeks = models.IntegerField(null=False, default=2)
    owner = models.ForeignKey("whale.User", on_delete=models.RESTRICT, db_column='owner_id', related_name="+")
    updated_at = models.DateTimeField(null=False, default=timezone.now)
    created_at = models.DateTimeField(null=False, default=timezone.now)
    class Meta:
        db_table = 'agile_projects'
        managed = False
        constraints = [models.UniqueConstraint(fields=['key'], name='uq_agile_projects_key')]


class AuditLog(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey("whale.User", on_delete=models.SET_NULL, db_column='user_id', related_name="+", null=True)
    user_email = models.CharField(max_length=255, null=True, db_index=True)
    user_role = models.CharField(max_length=20, null=True)
    action = models.CharField(max_length=40, null=False, db_index=True)
    entity = models.CharField(max_length=60, null=True, db_index=True)
    entity_id = models.CharField(max_length=40, null=True)
    entity_label = models.CharField(max_length=255, null=True)
    changes = models.JSONField(null=True)
    ip = models.CharField(max_length=64, null=True)
    method = models.CharField(max_length=10, null=True)
    path = models.CharField(max_length=300, null=True)
    detail = models.TextField(null=True)
    created_at = models.DateTimeField(null=False, default=timezone.now)
    class Meta:
        db_table = 'audit_logs'
        managed = False

class BackupEmailChallenge(models.Model):
    user = models.OneToOneField("whale.User", primary_key=True, on_delete=models.CASCADE, db_column='user_id', related_name="+")
    email = models.CharField(max_length=255, null=False)
    purpose = models.CharField(max_length=30, null=False, default='backup_email_verify')
    nonce = models.CharField(max_length=32, null=False)
    code_digest = models.CharField(max_length=64, null=False)
    expires_at = models.DateTimeField(null=False, db_index=True)
    sent_at = models.DateTimeField(null=False)
    attempts = models.IntegerField(null=False, default=0)
    class Meta:
        db_table = 'backup_email_challenges'
        managed = False


class BackupEmail(models.Model):
    user = models.OneToOneField("whale.User", primary_key=True, on_delete=models.CASCADE, db_column='user_id', related_name="+")
    email = models.CharField(max_length=255, null=False, unique=True)
    verified_at = models.DateTimeField(null=False)
    class Meta:
        db_table = 'backup_emails'
        managed = False
        constraints = [models.UniqueConstraint(fields=['email'], name='uq_backup_emails_email')]


class ClientOrder(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey("whale.User", on_delete=models.SET_NULL, db_column='user_id', related_name="+", null=True)
    company_name = models.CharField(max_length=200, null=False)
    contact_name = models.CharField(max_length=200, null=False)
    contact_email = models.CharField(max_length=320, null=False)
    contact_phone = models.CharField(max_length=50, null=True)
    industry = models.CharField(max_length=120, null=False)
    problem_description = models.TextField(null=False)
    regret_requested_at = models.DateTimeField(null=True)
    regret_code = models.CharField(max_length=40, null=True, unique=True)
    status = models.CharField(max_length=11, null=False, db_index=True, default='nuevo', choices=[('nuevo', 'nuevo'), ('en_revision', 'en_revision'), ('contactado', 'contactado'), ('finalizado', 'finalizado'), ('descartado', 'descartado')])
    deleted_at = models.DateTimeField(null=True, db_index=True)
    updated_at = models.DateTimeField(null=False, default=timezone.now)
    created_at = models.DateTimeField(null=False, default=timezone.now)
    class Meta:
        db_table = 'client_orders'
        managed = False

class PortfolioMedia(models.Model):
    id = models.AutoField(primary_key=True)
    item = models.ForeignKey("whale.PortfolioItem", on_delete=models.CASCADE, db_column='item_id', related_name="+")
    url = models.CharField(max_length=1000, null=False)
    media_type = models.CharField(max_length=5, null=False, default='image', choices=[('image', 'image'), ('video', 'video'), ('file', 'file')])
    caption = models.CharField(max_length=300, null=True)
    public_id = models.CharField(max_length=300, null=True)
    position = models.IntegerField(null=False, default=0)
    created_at = models.DateTimeField(null=False, default=timezone.now)
    class Meta:
        db_table = 'portfolio_media'
        managed = False


class PromptTemplate(models.Model):
    id = models.AutoField(primary_key=True)
    title = models.CharField(max_length=255, null=False)
    content = models.TextField(null=False)
    category = models.CharField(max_length=120, null=False, db_index=True)
    tags = models.JSONField(null=False, default=list)
    author = models.ForeignKey("whale.User", on_delete=models.CASCADE, db_column='author_id', related_name="+")
    updated_at = models.DateTimeField(null=False, default=timezone.now)
    created_at = models.DateTimeField(null=False, default=timezone.now)
    class Meta:
        db_table = 'prompt_templates'
        managed = False


class SupportTicket(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey("whale.User", on_delete=models.CASCADE, db_column='user_id', related_name="+")
    title = models.CharField(max_length=200, null=False)
    status = models.CharField(max_length=10, null=False, db_index=True, default='abierto', choices=[('abierto', 'abierto'), ('respondido', 'respondido'), ('cerrado', 'cerrado')])
    last_message_at = models.DateTimeField(null=False, default=timezone.now)
    first_response_at = models.DateTimeField(null=True)
    updated_at = models.DateTimeField(null=False, default=timezone.now)
    created_at = models.DateTimeField(null=False, default=timezone.now)
    class Meta:
        db_table = 'support_tickets'
        managed = False


class Ticket(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey("whale.User", on_delete=models.CASCADE, db_column='user_id', related_name="+")
    title = models.CharField(max_length=200, null=False)
    description = models.TextField(null=False)
    status = models.CharField(max_length=16, null=False, db_index=True, default='PENDING', choices=[('PENDING', 'PENDING'), ('DIAGNOSING', 'DIAGNOSING'), ('WAITING_APPROVAL', 'WAITING_APPROVAL'), ('APPROVED', 'APPROVED'), ('IN_PROGRESS', 'IN_PROGRESS'), ('RESOLVED', 'RESOLVED'), ('CLOSED', 'CLOSED')])
    estimated_cost = models.FloatField(null=True)
    updated_at = models.DateTimeField(null=False, default=timezone.now)
    created_at = models.DateTimeField(null=False, default=timezone.now)
    class Meta:
        db_table = 'tickets'
        managed = False


class AgileMembership(models.Model):
    id = models.AutoField(primary_key=True)
    project = models.ForeignKey("whale.AgileProject", on_delete=models.CASCADE, db_column='project_id', related_name="+")
    user = models.ForeignKey("whale.User", on_delete=models.CASCADE, db_column='user_id', related_name="+")
    role = models.CharField(max_length=20, null=False)
    joined_at = models.DateTimeField(null=False, default=timezone.now)
    class Meta:
        db_table = 'agile_memberships'
        managed = False
        constraints = [models.UniqueConstraint(fields=['project', 'user'], name='uq_agile_memberships_project_user')]


class AgileSprint(models.Model):
    id = models.AutoField(primary_key=True)
    project = models.ForeignKey("whale.AgileProject", on_delete=models.CASCADE, db_column='project_id', related_name="+")
    name = models.CharField(max_length=120, null=False)
    goal = models.TextField(null=False, default='')
    start_date = models.DateField(null=False)
    end_date = models.DateField(null=False)
    status = models.CharField(max_length=16, null=False, default='PLANNED')
    created_by = models.ForeignKey("whale.User", on_delete=models.RESTRICT, db_column='created_by_id', related_name="+")
    completed_at = models.DateTimeField(null=True)
    updated_at = models.DateTimeField(null=False, default=timezone.now)
    created_at = models.DateTimeField(null=False, default=timezone.now)
    class Meta:
        db_table = 'agile_sprints'
        managed = False
        constraints = [models.UniqueConstraint(fields=['project', 'name'], name='uq_agile_sprints_project_name')]


class EmailOutbox(models.Model):
    id = models.AutoField(primary_key=True)
    dedupe_key = models.CharField(max_length=120, null=False, unique=True)
    event_type = models.CharField(max_length=60, null=False, db_index=True)
    order = models.ForeignKey("whale.ClientOrder", on_delete=models.SET_NULL, db_column='order_id', related_name="+", null=True)
    recipient = models.CharField(max_length=320, null=False)
    payload = models.JSONField(null=False)
    status = models.CharField(max_length=16, null=False, default='PENDING')
    attempts = models.IntegerField(null=False, default=0)
    next_attempt_at = models.DateTimeField(null=False, default=timezone.now)
    sent_at = models.DateTimeField(null=True)
    last_alerted_at = models.DateTimeField(null=True)
    last_error = models.TextField(null=True)
    created_at = models.DateTimeField(null=False, default=timezone.now)
    class Meta:
        db_table = 'email_outbox'
        managed = False
        constraints = [models.UniqueConstraint(fields=['dedupe_key'], name='uq_email_outbox_dedupe_key')]

class SupportMessage(models.Model):
    id = models.AutoField(primary_key=True)
    ticket = models.ForeignKey("whale.SupportTicket", on_delete=models.CASCADE, db_column='ticket_id', related_name="+")
    sender = models.ForeignKey("whale.User", on_delete=models.DO_NOTHING, db_column='sender_id', related_name="+")
    content = models.TextField(null=False)
    created_at = models.DateTimeField(null=False, default=timezone.now)
    class Meta:
        db_table = 'support_messages'
        managed = False


class TicketComment(models.Model):
    id = models.AutoField(primary_key=True)
    ticket = models.ForeignKey("whale.Ticket", on_delete=models.CASCADE, db_column='ticket_id', related_name="+")
    author = models.ForeignKey("whale.User", on_delete=models.DO_NOTHING, db_column='author_id', related_name="+")
    content = models.TextField(null=False)
    created_at = models.DateTimeField(null=False, default=timezone.now)
    class Meta:
        db_table = 'ticket_comments'
        managed = False


class TicketUpdate(models.Model):
    id = models.AutoField(primary_key=True)
    ticket = models.ForeignKey("whale.Ticket", on_delete=models.CASCADE, db_column='ticket_id', related_name="+")
    author = models.ForeignKey("whale.User", on_delete=models.DO_NOTHING, db_column='author_id', related_name="+")
    previous_status = models.CharField(max_length=16, null=True, choices=[('PENDING', 'PENDING'), ('DIAGNOSING', 'DIAGNOSING'), ('WAITING_APPROVAL', 'WAITING_APPROVAL'), ('APPROVED', 'APPROVED'), ('IN_PROGRESS', 'IN_PROGRESS'), ('RESOLVED', 'RESOLVED'), ('CLOSED', 'CLOSED')])
    new_status = models.CharField(max_length=16, null=False, choices=[('PENDING', 'PENDING'), ('DIAGNOSING', 'DIAGNOSING'), ('WAITING_APPROVAL', 'WAITING_APPROVAL'), ('APPROVED', 'APPROVED'), ('IN_PROGRESS', 'IN_PROGRESS'), ('RESOLVED', 'RESOLVED'), ('CLOSED', 'CLOSED')])
    message = models.TextField(null=False)
    created_at = models.DateTimeField(null=False, default=timezone.now)
    class Meta:
        db_table = 'ticket_updates'
        managed = False


class AgileWorkItem(models.Model):
    id = models.AutoField(primary_key=True)
    project = models.ForeignKey("whale.AgileProject", on_delete=models.CASCADE, db_column='project_id', related_name="+")
    key = models.CharField(max_length=24, null=False, default='PENDING')
    title = models.CharField(max_length=240, null=False)
    description = models.TextField(null=False, default='')
    acceptance_criteria = models.TextField(null=False, default='')
    item_type = models.CharField(max_length=16, null=False, default='STORY')
    status = models.CharField(max_length=16, null=False, default='TODO')
    priority = models.CharField(max_length=16, null=False, default='MEDIUM')
    assigned_role = models.CharField(max_length=20, null=True)
    estimate_points = models.IntegerField(null=True)
    order_index = models.IntegerField(null=False, default=0)
    project_epic = models.ForeignKey("whale.AgileWorkItem", on_delete=models.SET_NULL, db_column='project_epic_id', related_name="+", null=True)
    assignee = models.ForeignKey("whale.User", on_delete=models.SET_NULL, db_column='assignee_id', related_name="+", null=True)
    sprint = models.ForeignKey("whale.AgileSprint", on_delete=models.SET_NULL, db_column='sprint_id', related_name="+", null=True)
    due_date = models.DateField(null=True)
    created_by = models.ForeignKey("whale.User", on_delete=models.RESTRICT, db_column='created_by_id', related_name="+")
    is_archived = models.BooleanField(null=False, default=False)
    completed_at = models.DateTimeField(null=True)
    updated_at = models.DateTimeField(null=False, default=timezone.now)
    created_at = models.DateTimeField(null=False, default=timezone.now)
    class Meta:
        db_table = 'agile_work_items'
        managed = False
        constraints = [models.UniqueConstraint(fields=['project', 'key'], name='uq_agile_work_items_project_key')]
class AgileSprintItem(models.Model):
    id = models.AutoField(primary_key=True)
    sprint = models.ForeignKey("whale.AgileSprint", on_delete=models.CASCADE, db_column='sprint_id', related_name="+")
    work_item = models.ForeignKey("whale.AgileWorkItem", on_delete=models.CASCADE, db_column='work_item_id', related_name="+")
    estimate_points_snapshot = models.IntegerField(null=True)
    outcome = models.CharField(max_length=24, null=True)
    added_at = models.DateTimeField(null=False, default=timezone.now)
    closed_at = models.DateTimeField(null=True)
    class Meta:
        db_table = 'agile_sprint_items'
        managed = False
        constraints = [models.UniqueConstraint(fields=['sprint', 'work_item'], name='uq_agile_sprint_items_sprint_item')]


class AgileWorkItemComment(models.Model):
    id = models.AutoField(primary_key=True)
    project = models.ForeignKey("whale.AgileProject", on_delete=models.CASCADE, db_column='project_id', related_name="+")
    work_item = models.ForeignKey("whale.AgileWorkItem", on_delete=models.CASCADE, db_column='work_item_id', related_name="+")
    author = models.ForeignKey("whale.User", on_delete=models.RESTRICT, db_column='author_id', related_name="+")
    content = models.TextField(null=False)
    created_at = models.DateTimeField(null=False, default=timezone.now)
    updated_at = models.DateTimeField(null=False, default=timezone.now)
    class Meta:
        db_table = 'agile_work_item_comments'
        managed = False


class AgileWorkItemHistory(models.Model):
    id = models.AutoField(primary_key=True)
    project = models.ForeignKey("whale.AgileProject", on_delete=models.CASCADE, db_column='project_id', related_name="+")
    work_item = models.ForeignKey("whale.AgileWorkItem", on_delete=models.CASCADE, db_column='work_item_id', related_name="+")
    actor = models.ForeignKey("whale.User", on_delete=models.RESTRICT, db_column='actor_id', related_name="+")
    field_name = models.CharField(max_length=40, null=False)
    old_value = models.TextField(null=True)
    new_value = models.TextField(null=True)
    created_at = models.DateTimeField(null=False, default=timezone.now)
    class Meta:
        db_table = 'agile_work_item_history'
        managed = False


class SecurityRateEvent(models.Model):
    """Rate-limit persistente compartido entre réplicas web."""
    id = models.AutoField(primary_key=True)
    scope = models.CharField(max_length=40)
    subject_hash = models.CharField(max_length=64)
    created_at = models.DateTimeField(default=timezone.now)
    class Meta:
        db_table = "security_rate_events"
        managed = False
        indexes = [models.Index(fields=["scope", "subject_hash", "created_at"], name="ix_sec_rate_subject_time")]
