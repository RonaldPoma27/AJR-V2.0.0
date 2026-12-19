from django.urls import include, path
from rest_framework.routers import DefaultRouter
from whale import views

router = DefaultRouter(trailing_slash=False)
router.register("services", views.ServiceViewSet, basename="service")
router.register("portfolio", views.PortfolioViewSet, basename="portfolio")
router.register("blog", views.BlogPostViewSet, basename="blog")
router.register("partners", views.PartnerViewSet, basename="partner")
router.register("orders", views.ClientOrderViewSet, basename="order")
router.register("applications", views.JobApplicationViewSet, basename="application")
router.register("tickets", views.TicketViewSet, basename="ticket")
router.register("support/tickets", views.SupportTicketViewSet, basename="support-ticket")

urlpatterns = [
    path("api/health", views.health, name="health"),
    path("api/auth/register", views.register, name="register"),
    path("api/auth/login", views.login, name="login"),
    path("api/auth/me", views.me, name="me"),
    path("api/users/me", views.update_me, name="update-me"),
    path("api/users/me/password", views.change_password, name="change-password"),
    path("api/users/me/email", views.change_email, name="change-email"),
    path("api/security/backup-email", views.backup_email_state, name="backup-email-state"),
    path("api/security/backup-email/request", views.backup_email_request, name="backup-email-request"),
    path("api/security/backup-email/verify", views.backup_email_verify, name="backup-email-verify"),
    path("api/security/backup-email/resend", views.backup_email_resend, name="backup-email-resend"),
    path("api/team/technicians", views.team_technicians, name="team-technicians"),
    path("api/team/technicians/<int:user_id>", views.remove_technician, name="remove-technician"),
    path("api/audit/logs", views.audit_logs, name="audit-logs"),
    path("api/audit/filters", views.audit_filters, name="audit-filters"),
    path("api/audit/blocks", views.audit_blocks, name="audit-blocks"),
    path("api/audit/blocks/<str:ip>", views.release_ip_block, name="release-ip-block"),
    path("api/trash", views.list_trash, name="trash"),
    path("api/trash/<str:kind>/<int:item_id>/restore", views.restore_trash, name="restore-trash"),
    path("api/", include(router.urls)),
    path("<path:path>", views.frontend, name="frontend"),
    path("", views.frontend, name="frontend-root"),
]
