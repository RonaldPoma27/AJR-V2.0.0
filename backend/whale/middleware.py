from datetime import timedelta
from django.http import JsonResponse
from django.utils import timezone
from whale.models import IpBlock, AuditLog
from whale.security.rate_limit import consume
from whale.security.client_ip import client_ip

class PersistentIpGuardMiddleware:
    """Flood guard compartido entre réplicas con contadores PostgreSQL atómicos."""
    EXEMPT = {"/api/health"}
    def __init__(self, get_response): self.get_response = get_response
    def __call__(self, request):
        path = request.path
        if not path.startswith("/api") or path in self.EXEMPT or request.method == "OPTIONS":
            return self.get_response(request)
        ip = client_ip(request)
        now = timezone.now()
        block = IpBlock.objects.filter(ip=ip, kind="flood_ban", released_at__isnull=True, blocked_until__gt=now).order_by("-blocked_until").first()
        if block:
            retry = max(1, int((block.blocked_until-now).total_seconds()))
            return JsonResponse({"detail": "Tu IP fue bloqueada por actividad sospechosa.", "code": "ip_banned", "retry_after": retry}, status=429, headers={"Retry-After": str(retry)})
        if not consume("api_flood", ip, limit=59, window_seconds=60):
            until = now + timedelta(hours=1)
            IpBlock.objects.create(ip=ip, kind="flood_ban", reason="60+ requests in 60 seconds", blocked_until=until)
            AuditLog.objects.create(action="ip_banned", entity="ip", entity_id=ip, entity_label=ip,
                                    ip=ip, method=request.method, path=path, detail="60+ requests in 60 seconds")
            return JsonResponse({"detail": "Tu IP fue bloqueada por actividad sospechosa.", "code": "ip_banned", "retry_after": 3600}, status=429, headers={"Retry-After": "3600"})
        return self.get_response(request)
