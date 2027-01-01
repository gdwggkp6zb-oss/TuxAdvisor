"""Versioned, offline distribution catalog: facts and filters, not recommendations."""
import calendar
from datetime import date
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlsplit

from .hardware import arch as normalize_arch

CATALOG_PATH = Path(__file__).parent / "data" / "distributions.json"
ARCHITECTURES = ("x86-64", "x86", "ARM64", "ARM32", "RISC-V 64", "PowerPC64 LE", "s390x")
CHANNELS = {
    "lts": {"fr":"LTS", "en":"LTS"},
    "stable": {"fr":"Stable", "en":"Stable"},
    "regular": {"fr":"Version régulière", "en":"Regular release"},
    "rolling": {"fr":"Continue (rolling)", "en":"Rolling"},
    "image": {"fr":"Mises à jour par images", "en":"Image-based updates"},
}
METRICS = {
    "ram": {"fr":"RAM", "en":"RAM"},
    "free_storage": {"fr":"Stockage libre", "en":"Free storage"},
    "cpu_cores": {"fr":"Cœurs CPU", "en":"CPU cores"},
    "cpu_clock": {"fr":"Fréquence CPU", "en":"CPU clock"},
}
LEVELS = {
    "minimum": {"fr":"minimum publié", "en":"published minimum"},
    "recommended": {"fr":"recommandé", "en":"recommended"},
    "comfortable":{"fr":"usage confortable", "en":"comfortable use"},
}


class CatalogError(ValueError):
    """Missing or malformed catalog data."""


def _check(condition, detail):
    if not condition:
        raise CatalogError(detail)


def _string(value):
    return isinstance(value, str) and bool(value.strip())


def _translation(value):
    return isinstance(value, dict) and all(_string(value.get(k)) for k in ("fr","en"))


def _url(value):
    if not _string(value):
        return False
    try:
        p = urlsplit(value)
        return p.scheme == "https" and bool(p.hostname) and p.username is None and p.password is None
    except ValueError:
        return False


def end_date(value):
    """Month-only dates are inclusive through the published month."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise CatalogError("Invalid support date")
    try:
        if re.fullmatch(r"\d{4}-\d{2}", value):
            year, month = map(int,value.split("-"))
            return date(year,month,calendar.monthrange(year,month)[1])
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",value):
            raise ValueError("Invalid date format")
        return date.fromisoformat(value)
    except ValueError as exc:
        raise CatalogError("Invalid support date") from exc


def validate(data):
    _check(isinstance(data,dict) and type(data.get("schema")) is int and data["schema"] == 1, "Unsupported catalog schema")
    _check(_string(data.get("catalog_version")), "Missing catalog version")
    _check(isinstance(data.get("checked_on"),str) and bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}",data["checked_on"])), "Missing check date")
    end_date(data["checked_on"])
    _check(isinstance(data.get("entries"),list) and bool(data["entries"]), "Empty catalog")
    ids=set()
    for e in data["entries"]:
        _check(isinstance(e,dict), "Invalid entry")
        _check(all(_string(e.get(k)) for k in ("id","name","family","version")), "Missing distribution metadata")
        _check(bool(re.fullmatch(r"[a-z0-9][a-z0-9.-]*", e["id"])) and e["id"] not in ids, "Invalid or duplicate ID")
        ids.add(e["id"])
        _check(_string(e.get("channel")) and e["channel"] in CHANNELS, "Invalid release channel")
        for key in ("desktops","architectures"):
            values=e.get(key)
            _check(isinstance(values,list) and bool(values) and all(_string(x) for x in values) and len(values)==len(set(values)), f"Invalid {key}")
        _check(all(a in ARCHITECTURES for a in e["architectures"]), "Unknown architecture")
        _check(e.get("architecture_scope") in ("desktop","installer"),"Missing architecture scope")
        _check(_translation(e.get("description")) and _translation(e.get("notes")), "Missing translation")
        _check(_url(e.get("official_url")), "Invalid official URL")
        sources=e.get("sources")
        _check(isinstance(sources,list) and bool(sources) and all(_url(x) for x in sources) and e["official_url"] in sources, "Invalid sources")
        support=e.get("support")
        _check(isinstance(support,dict) and "standard_end" in support and "lts_end" in support, "Missing support data")
        standard,extended=end_date(support["standard_end"]),end_date(support["lts_end"])
        _check(not extended or (standard is not None and extended>=standard), "Invalid extended support date")
        rules=e.get("requirements")
        _check(isinstance(rules,list),"Invalid requirements")
        seen=set()
        units={"ram":"GB","free_storage":"GB","cpu_cores":"cores","cpu_clock":"GHz"}
        for r in rules:
            _check(isinstance(r,dict),"Invalid requirement")
            metric,level=r.get("metric"),r.get("level")
            _check(_string(metric) and _string(level) and metric in units and level in LEVELS and r.get("unit")==units[metric],"Invalid requirement metric or unit")
            val=r.get("value")
            _check(type(val) in (int,float) and 0<val<10**9, "Invalid requirement value")
            _check((metric,level) not in seen and r.get("source") in sources,"Duplicate or unsourced requirement")
            seen.add((metric,level))
    return data


def load_catalog(path=CATALOG_PATH):
    try:
        data=json.loads(Path(path).read_text(encoding="utf-8"))
        return validate(data)
    except CatalogError:
        raise
    except (OSError,ValueError,TypeError,KeyError) as exc:
        raise CatalogError(f"Unable to read catalog: {exc}") from exc


def _norm(s):
    return "".join(c for c in unicodedata.normalize("NFKD",str(s).casefold()) if not unicodedata.combining(c))


def architecture(value):
    normalized = normalize_arch(value)
    if normalized in ARCHITECTURES:
        return normalized
    return next((a for a in ARCHITECTURES if _norm(a)==_norm(value)),None)


def display_desktop(value,lang):
    return ("À configurer" if lang=="fr" else "Custom") if value=="Custom" else value


def compact_list(values, limit=2):
    """Short table labels; complete values remain in the detailed record."""
    values=list(values)
    text=", ".join(values[:limit])
    return text+(f" +{len(values)-limit}" if len(values)>limit else "")


def filter_entries(data, query="", arch=None, desktop=None, channel=None):
    """Only explicit filters; architecture availability is not compatibility."""
    a=architecture(arch) if arch else None
    if arch and not a:
        return []
    tokens=_norm(query).split()
    output=[]
    for e in data["entries"]:
        if a and a not in e["architectures"]:
            continue
        if desktop and not any(_norm(desktop) in (_norm(d),_norm(display_desktop(d,"fr"))) for d in e["desktops"]):
            continue
        if channel and channel != e["channel"]:
            continue
        fields=[e["id"],e["name"],e["family"],e["version"],e["channel"],*e["desktops"],*e["architectures"],
                *e["description"].values(),*e["notes"].values()]
        haystack=_norm(" ".join(fields))
        if all(token in haystack for token in tokens):
            output.append(e)
    return sorted(output,key=lambda e: (_norm(e["name"]),e["id"]))


def support_state(e, today=None):
    today=today or date.today()
    standard=end_date(e["support"]["standard_end"])
    extended=end_date(e["support"]["lts_end"])
    if standard and today<=standard:
        return "published_standard"
    if extended and today<=extended:
        return "extended_check"
    if standard:
        return "past_date"
    return "check_policy"


def support_text(e,lang,today=None):
    fr=lang=="fr"
    standard=e["support"]["standard_end"]
    extended=e["support"]["lts_end"]
    state=support_state(e,today)
    if state=="published_standard":
        result=("Fin standard publiée : " if fr else "Published standard end: ")+standard
    elif state=="extended_check":
        result=("Phase prolongée à vérifier ; échéance : " if fr else "Check extended coverage; end: ")+extended
    elif state=="past_date":
        result=("Échéance publiée dépassée — vérifier" if fr else "Published end passed — check")
    else:
        result=("Pas de date confirmée ici — vérifier la politique officielle" if fr else "No confirmed end date here — check official policy")
    if extended and state=="published_standard":
        result+=(" ; LTS conditionnel : " if fr else "; conditional LTS: ")+extended
    return result


def freshness_text(data,lang,today=None):
    fr=lang=="fr"
    checked=date.fromisoformat(data["checked_on"])
    age=((today or date.today())-checked).days
    result=("Catalogue vérifié le " if fr else "Catalog checked on ")+data["checked_on"]
    if age>90:
        result+=(" — données à actualiser" if fr else " — data needs review")
    return result


def entry_text(e,lang="fr",today=None):
    fr=lang=="fr"
    scope=("Images bureau" if fr else "Desktop images") if e["architecture_scope"]=="desktop" else ("Installateur (bureaux selon plateforme)" if fr else "Installer (desktops depend on platform)")
    lines=[f'{e["name"]} — {e["version"]}',"",
           ("Famille : " if fr else "Family: ")+e["family"],
           ("Cycle : " if fr else "Release model: ")+CHANNELS[e["channel"]][lang],
           ("Bureau(x) : " if fr else "Desktop(s): ")+", ".join(display_desktop(d,lang) for d in e["desktops"]),
           ("Architectures : " if fr else "Architectures: ")+", ".join(e["architectures"]),
           ("Périmètre : " if fr else "Scope: ")+scope,
           support_text(e,lang,today),"",e["description"][lang],"",e["notes"][lang],"",
           "Configuration documentée" if fr else "Documented requirements"]
    if not e["requirements"]:
        lines.append("Non renseignée dans ce catalogue." if fr else "Not recorded in this catalog.")
    for r in e["requirements"]:
        unit={"GB":"Go","cores":"cœurs"}.get(r["unit"],r["unit"]) if fr else r["unit"]
        lines.append(f'• {METRICS[r["metric"]][lang]} : {r["value"]:g} {unit} ({LEVELS[r["level"]][lang]})')
    lines+=["","Sources officielles" if fr else "Official sources",*e["sources"],"",
            "Architecture proposée ≠ compatibilité matérielle garantie." if fr else "An offered architecture does not guarantee hardware compatibility."]
    return "\n".join(lines)
