"""Assemble public page data with eager-loaded SQL queries."""
import re
from urllib.parse import quote_plus, urlsplit
from sqlalchemy import case
from sqlalchemy.orm import selectinload
from ..models import Profile, Experience, Education, Skill, Project, Technology, SocialLink

def safe_http_url(value):
    """Return normalized http(s) URL or None for unsafe/malformed values."""
    if not value: return None
    try:
        candidate = value.strip()
        if any(character in candidate for character in "\\\r\n\t"):
            return None
        parsed = urlsplit(candidate)
        if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname: return None
        return candidate
    except (TypeError, ValueError):
        return None

def safe_contact_url(value):
    if not value: return None
    safe_web = safe_http_url(value)
    if safe_web: return safe_web
    try:
        candidate = value.strip()
        if any(character in candidate for character in "\\\r\n\t"): return None
        parsed = urlsplit(candidate)
        if parsed.scheme.lower() == "mailto" and re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", parsed.path) and not parsed.query and not parsed.fragment:
            return candidate
    except (TypeError, ValueError):
        pass
    return None

class PortfolioPageService:
    """Read and shape database content for templates, without mutating it."""
    @staticmethod
    def get_page_data():
        profile = Profile.get_primary()
        experiences = Experience.query.order_by(Experience.sort_order, Experience.start_date.desc()).all()
        education = Education.query.order_by(Education.sort_order, Education.start_date.desc()).all()
        skills = Skill.query.order_by(Skill.sort_order, Skill.name).all()
        projects = (Project.query.options(selectinload(Project.technologies))
                    .order_by(Project.sort_order,
                              case((Project.completed_on.is_(None), 1), else_=0),
                              Project.completed_on.desc(), Project.id.desc()).all())
        social_links = SocialLink.query.order_by(SocialLink.sort_order, SocialLink.id).all()
        technologies = Technology.query.order_by(Technology.name).all()
        project_cards = [{"project": p, "repository_url": safe_http_url(p.repository_url),
                          "demo_url": safe_http_url(p.demo_url)} for p in projects]
        contacts = [{"link": link, "url": safe_contact_url(link.url)} for link in social_links]
        map_url = None
        if profile and profile.location and profile.location.strip():
            map_url = "https://maps.google.com/maps?q=" + quote_plus(profile.location.strip()) + "&output=embed"
        hard_skills = [s for s in skills if s.category == "hard"]
        hard_groups = {}
        for skill in hard_skills:
            hard_groups.setdefault(skill.group_name or "", []).append(skill)
        return {"profile": profile, "experiences": experiences, "education_items": education,
                "hard_skills": hard_skills,
                "hard_skill_groups": [{"name": name, "skills": items} for name, items in hard_groups.items()],
                "soft_skills": [s for s in skills if s.category == "soft"],
                "projects": project_cards, "technologies": technologies,
                "social_links": contacts, "map_embed_url": map_url}
