import ipaddress


def client_ip(request) -> str:
    """Resolve the visitor IP when the origin is protected by Render/Cloudflare.

    Trust CF-Connecting-IP only when deployment routing guarantees that requests
    reach the service through the Cloudflare edge. Verify this on staging and
    prevent direct-origin bypass before enabling IP-based security controls.
    Never parse an untrusted X-Forwarded-For chain. Otherwise fall back to
    REMOTE_ADDR until a trusted proxy chain is configured and verified.
    """
    candidate = (request.META.get("HTTP_CF_CONNECTING_IP") or "").strip()
    if candidate:
        try:
            return str(ipaddress.ip_address(candidate))
        except ValueError:
            pass
    return request.META.get("REMOTE_ADDR") or "unknown"
