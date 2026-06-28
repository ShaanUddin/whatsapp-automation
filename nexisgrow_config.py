"""Load NexisGrow brand configuration for pipeline scripts."""

import json
import os
from datetime import date

ROOT = os.path.dirname(os.path.abspath(__file__))
BRAND_PATH = os.path.join(ROOT, "nexisgrow-brand.json")


def load_brand_config():
    with open(BRAND_PATH, encoding="utf-8") as f:
        return json.load(f)


def resolve_logo_path():
    """Return absolute path to logo file, or None if not configured/found."""
    cfg = load_brand_config()
    logo = cfg.get("logo", {})
    rel = logo.get("path", "assets/nexisgrow/logo.png")
    candidates = [
        rel if os.path.isabs(rel) else os.path.join(ROOT, rel),
        os.path.join(ROOT, "assets", "nexisgrow", "logo.png"),
        os.path.join(ROOT, "assets", "nexisgrow", "logo.svg"),
    ]
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    return None


def logo_data_uri():
    """Base64 data URI for embedding logo in HTML (infographic screenshots)."""
    path = resolve_logo_path()
    if not path:
        return None
    ext = os.path.splitext(path)[1].lower()
    mime = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".svg": "image/svg+xml",
    }.get(ext, "image/png")
    import base64

    with open(path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def brand_footer_html(for_infographic=False):
    """HTML snippet for footer watermark: logo image or text fallback."""
    cfg = load_brand_config()
    logo = cfg.get("logo", {})
    alt = logo.get("alt", cfg.get("brand_name", "NexisGrow"))
    width = logo.get(
        "width_infographic_px" if for_infographic else "width_carousel_px",
        140 if for_infographic else 120,
    )
    uri = logo_data_uri()
    if uri:
        return (
            f'<img src="{uri}" alt="{alt}" '
            f'style="height:{width}px;width:auto;object-fit:contain;display:block;" />'
        )
    return f'<span class="brand-text">{cfg.get("brand_name", "NexisGrow")}</span>'


def copy_logo_to_dir(target_dir):
    """Copy configured logo into a target assets folder. Returns dest path or None."""
    src = resolve_logo_path()
    if not src:
        return None
    os.makedirs(target_dir, exist_ok=True)
    ext = os.path.splitext(src)[1].lower() or ".png"
    dest = os.path.join(target_dir, f"logo{ext}")
    import shutil

    shutil.copy2(src, dest)
    return dest


def today_pillar():
    """Return today's primary content pillar name."""
    cfg = load_brand_config()
    day = date.today().strftime("%A").lower()
    return cfg["content_pillars"].get(day, "Hiring Radar")


def brand_urls_block():
    cfg = load_brand_config()
    u = cfg["urls"]
    return f"""
NexisGrow URLs:
- Jobs: {u['jobs']}
- Freshers: {u['freshers_jobs']}
- Tech: {u['tech_jobs']}
- Non-tech: {u['non_tech_jobs']}
- Resume Builder: {u['resume_builder']}
- Certifications: {u['certifications']}
- WhatsApp: {u['whatsapp_channel']}
- LinkedIn: {u['linkedin_page']}
"""


def writing_rules_block():
    cfg = load_brand_config()
    ctas = "\n".join(f'   - "{c}"' for c in cfg["ctas"])
    banned = ", ".join(cfg["banned_ctas"])
    locations = ", ".join(cfg["target_locations_primary"][:8])
    hashtags = " ".join(cfg["hashtags"][:10])

    return f"""
NEXISGROW CONTENT DOCTRINE & WRITING RULES:
1. Voice: India's most practical career mentor. Simple, student-friendly, founder-led, trust-building.
2. Tone: Helpful before promotional. Practical enough to save and share. Use Hinglish-friendly phrasing where natural.
3. Structure per post: Hook → Problem → Insight/Actionable advice → Outcome → NexisGrow connection → Engagement question → ONE CTA.
4. Soft CTAs (rotate naturally):
{ctas}
5. Banned: {banned}. No fake salary hype. No generic motivation. No political/religious content. No AI tool tutorials unless career-connected.
6. Target locations: {locations}, and PAN India.
7. Preferred hashtags: {hashtags}
8. Brand line: {cfg['tagline']}
9. Formatting: No em-dashes. Short paragraphs. Start posts directly with the hook (no title headers).
"""
