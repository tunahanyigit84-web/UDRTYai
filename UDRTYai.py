"""Ultra Deep Research TY ai — araştırma günlüğü ve araç kapsamı denetimi."""
import argparse
import hashlib
import json
import os
import posixpath
import re
import sys
import tempfile
import uuid
import xml.etree.ElementTree as ET
from decimal import Decimal
from html.parser import HTMLParser
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

SURUM = "6.8"
ROOT = Path("runs")
TYPES = ("genel", "bilim", "teknoloji", "fiyat")
CHECKS = {
    "atif": "Her kritik iddiayı özgün bölümle eşleştir.",
    "koken": "Ortak veriye dayanan yayınları tek köken say.",
    "itiraz": "Ters yönde arama yap ve en güçlü itirazı sına.",
    "zaman": "Sürümü, veri dönemini ve güncelliği denetle.",
    "hesap": "Payda, birim, fark yönü ve hesapları tekrar kontrol et."
}
FIELDS = "id iddia url kurum bolum yayin guncelleme donem erisim_tarihi erisim koken yon gerekce".split()


def save(path, data):
    with path.open("x", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def save_result(path, data):
    # Publish only a closed file, without replacing another writer's result.
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".UDRTYai-")
    temp = Path(name)
    try:
        with os.fdopen(fd, "w", encoding="utf8") as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2)
        if os.name == "nt":
            temp.rename(path)
        else:
            os.link(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def _tekil_alanlar(ciftler, hata="Yinelenen JSON alanı. Aynı nesnede her alanı bir kez kullanın."):
    veri = dict(ciftler)
    require(len(veri) == len(ciftler), hata)
    return veri


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=_tekil_alanlar)


def plan(kind):
    history = []
    for p in sorted(ROOT.glob("*/sonuc.json"), reverse=True):
        if p.is_symlink() or p.parent.is_symlink() or p.resolve().parent.parent != ROOT.resolve():
            continue
        try:
            row = read(p)
            if not isinstance(row, dict) or row.get("tur") not in TYPES:
                raise ValueError()
            if not isinstance(row.get("kusur"), list) or any(
                not isinstance(k, str) or k not in CHECKS for k in row["kusur"]
            ):
                raise ValueError()
        except (OSError, ValueError):
            print("Geçersiz geçmiş kaydı atlandı.", file=sys.stderr)
            continue
        if row["tur"] == kind:
            history.append(row["kusur"])
            if len(history) == 10:
                break
    counts = {key: sum(key in r for r in history) for key in CHECKS}
    order = sorted(CHECKS, key=counts.get, reverse=True)
    return dict(tur=kind, ornek=len(history), sayilar=counts,
                oncelik=[k for k in order if counts[k]][:2], kontroller=CHECKS)


KINDS = ("mcp", "skill")
STAGES = ("hazirlik", "tarama", "kaynak", "itiraz", "analiz", "rapor", "kayit")
RESULTS = ("kullanildi", "denendi", "hata")
SCOPES = ("oturum", "proje", "katalog", "ek")
LABEL = re.compile(r"[\w][\w.:-]{0,159}")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def scan_row(kind, source, names, limited=False):
    safe = sorted({n for n in names if isinstance(n, str) and LABEL.fullmatch(n)})
    limited = limited or len(safe) != len(set(names))
    status = ("kismi" if safe else "erisilemedi") if limited else ("tam" if safe else "bos")
    return dict(tur=kind, kaynak=source, durum=status, adlar=safe)


def project_scan(root):
    """Yalnızca proje içindeki bildirimleri oku. Sunucu çalıştırma, ayarları dışa aktarma."""
    root = root.resolve()
    servers, skills = set(), set()
    mcp_limited = skill_limited = False
    for name in (".mcp.json", ".codex/config.toml"):
        p = root / name
        try:
            if p.is_symlink() or p.parent.is_symlink() or p.resolve() != p:
                mcp_limited = True
                continue
            if not p.exists():
                continue
            if p.suffix == ".json":
                section = read(p)["mcpServers"]
            else:
                import tomllib  # 3.11+ öncesinde bu kaynak sınırlı kalır
                section = tomllib.loads(p.read_text(encoding="utf-8-sig")).get("mcp_servers", {})
            require(isinstance(section, dict), "MCP biçimi")
            for key, config in section.items():
                if isinstance(config, dict):
                    servers.add(key)
                else:
                    mcp_limited = True
        except (OSError, ImportError, KeyError, ValueError, TypeError, RuntimeError):
            mcp_limited = True
    for base in (".agents", ".claude"):
        folder = root / base / "skills"
        try:
            if folder.is_symlink() or folder.parent.is_symlink() or folder.resolve() != folder:
                skill_limited = True
                continue
            if not folder.exists():
                continue
            for item in folder.iterdir():
                p = item / "SKILL.md"
                if item.is_symlink() or p.is_symlink() or p.resolve() != p:
                    skill_limited = True
                    continue
                if not p.is_file():
                    continue
                with p.open(encoding="utf-8-sig") as src:
                    head = src.read(8192).split("---", 2)
                match = (re.search(r"(?m)^name:[ \t]*['\"]?([\w.:-]+)['\"]?[ \t]*$", head[1])
                         if len(head) == 3 and not head[0].strip() else None)
                if match:
                    skills.add(match.group(1))
                else:
                    skill_limited = True
        except (OSError, ValueError, RuntimeError):
            skill_limited = True
    return [scan_row("mcp", "proje", servers, mcp_limited),
            scan_row("skill", "proje", skills, skill_limited)]


def check_scan(log, run):
    """Kaynak, oturum ve kullanım ilişkisini doğrula. Ham parametre veya yanıt kabul etme."""
    require(isinstance(log, dict) and set(log) == {"surum", "calisma", "zaman", "tarama", "kullanim"}
            and log["surum"] == 1 and log["calisma"] == run, "Araç kaydı çalışmayla eşleşmedi")
    require(isinstance(log["zaman"], str) and re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{3,6})?Z", log["zaman"]),
        "UTC tarama zamanı eksik")
    datetime.fromisoformat(log["zaman"][:-1] + "+00:00")
    require(isinstance(log["tarama"], list) and isinstance(log["kullanim"], list), "Araç listesi eksik")
    found = {k: set() for k in KINDS}
    used = {k: set() for k in KINDS}
    scopes, limited = set(), []
    for row in log["tarama"]:
        require(isinstance(row, dict) and set(row) == {"tur", "kaynak", "durum", "adlar"}, "Tarama alanı hatalı")
        k, src, status, names = (row[key] for key in ("tur", "kaynak", "durum", "adlar"))
        require(k in KINDS and src in SCOPES and (k, src) not in scopes, "Geçersiz veya yinelenen tarama")
        scopes.add((k, src))
        require(isinstance(names, list) and all(isinstance(n, str) and LABEL.fullmatch(n) for n in names)
                and len(names) == len(set(names)), "Geçersiz veya yinelenen araç adı")
        require(status in (("tam", "kismi") if names else ("bos", "erisilemedi")), "Tarama durumu tutarsız")
        if status in ("kismi", "erisilemedi"):
            limited.append(k + "/" + src)
        found[k].update(names)
    require(all((k, "oturum") in scopes for k in KINDS), "MCP ve Skill oturum taraması zorunlu")
    for event in log["kullanim"]:
        require(isinstance(event, dict) and set(event) == {"tur", "ad", "asama", "durum"}, "Kullanım alanı hatalı")
        k, name = event["tur"], event["ad"]
        require(k in KINDS and isinstance(name, str) and name in found[k], "Taranmamış araç")
        require(event["asama"] in STAGES and event["durum"] in RESULTS, "Kullanım durumu veya aşaması hatalı")
        if event["durum"] == "kullanildi":
            used[k].add(name)
    return dict(taranan={k: len(found[k]) for k in KINDS},
                kullanilan={k: sorted(used[k]) for k in KINDS}, sinirli=limited)


def inventory(run, project, session=None):
    if session is None:
        session = dict(zaman=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                       tarama=[scan_row(k, "oturum", [], True) for k in KINDS], kullanim=[])
    require(isinstance(session, dict) and set(session) == {"zaman", "tarama", "kullanim"}
            and isinstance(session["tarama"], list), "Oturum dosyası hatalı")
    log = dict(surum=1, calisma=run, zaman=session["zaman"],
               tarama=session["tarama"] + project_scan(project), kullanim=session["kullanim"])
    check_scan(log, run)
    return log


def render_scan(log, summary):
    lines = ["UDRTYai  |  MCP ve Skill taraması", log["calisma"] + "  ·  " + log["zaman"], ""]
    for k, title in (("mcp", "MCP"), ("skill", "Skill")):
        used = summary["kullanilan"][k]
        lines.extend([f"{title}  •  {summary['taranan'][k]} tarandı, {len(used)} kullanıldı",
                      ", ".join(used) or "Kullanım kaydı yok.", ""])
    if summary["sinirli"]:
        lines += ["Erişim sınırlı  •  " + ", ".join(summary["sinirli"]), ""]
    labels = {"kullanildi":"Kullanıldı", "denendi":"Denendi", "hata":"Başarısız",
              "tam":"Görünen liste tarandı", "bos":"Liste boş", "kismi":"Kısmi", "erisilemedi":"Erişilemedi",
              "hazirlik":"hazırlık", "kayit":"kayıt"}
    lines += ["İşlemler"]
    for e in log["kullanim"]:
        lines.append("  ·  ".join([labels[e["durum"]], e["tur"], e["ad"], labels.get(e["asama"], e["asama"])]))
    lines += ["", "Taranan adlar", "MCP sayısı görünen araç veya sunucu adlarını sayar.",
              "Bir adın listelenmesi o aracın çalıştırıldığını göstermez."]
    for row in log["tarama"]:
        lines += ["", f"{row['tur']} / {row['kaynak']}  •  {labels[row['durum']]} ({len(row['adlar'])})"]
        lines += sorted(row["adlar"])
    return "\n".join(lines) + "\n"


# Bunlar yalnızca inceleme adaylarıdır. Katalog verisi kod veya yetki vermez.
PROFILES = {
    "genel": [
        ("mcp", "search_service_web_run", "Birincil kaynağı ve karşı kanıtı ara"),
    ],
    "bilim": [
        ("mcp", "consensus_search", "Bilimsel çalışmaları bul"),
        ("mcp", "consensus_fetch", "Atıf öncesi seçilen yayın kaydını incele"),
    ],
    "fiyat": [
        ("mcp", "firecrawl_shopping_search", "Ürün fiyatlarını keşfet, satıcıdan doğrula"),
    ],
    "teknoloji": [
        ("mcp", "context7_resolve_library_id", "Yazılım kitaplığının kimliğini doğrula"),
        ("mcp", "context7_query_docs", "Sürüme uygun teknik belgeyi bul"),
    ],
    "belge": [
        ("skill", "pdf", "PDF belgesindeki sayfa, tablo ve dipnotları incele"),
        ("skill", "pdf-cloud:pdf", "PDF incelemesi için alternatif yöntemi değerlendir"),
    ],
    "veri": [
        ("skill", "data-analytics:analyze-data-quality", "Veri kalitesini incele"),
        ("skill", "data-analytics:validate-data", "Hesabı ve veriyi doğrula"),
        ("skill", "Spreadsheets", "Tabloyu ve hesapları karşılaştır"),
    ],
    "satis": [
        ("skill", "sales:index", "Satış ihtiyacına uygun incelemeyi seç"),
        ("skill", "data-analytics:market-sizing", "Pazar büyüklüğü varsayımlarını sına"),
    ],
    "cad": [
        ("mcp", "autodesk_product_help_search_help_content", "Autodesk ürün belgelerini incele"),
    ],
    "video": [
        ("mcp", "video_understanding_get_metadata", "İzinli videonun teknik özelliklerini kontrol et"),
        ("skill", "aivideogenerator:video-review", "Görüntü kalitesini değerlendir"),
        ("skill", "aivideogenerator:video-editing-plan", "Kurgu ihtiyaçlarını belirle"),
    ],
    "renk": [
        ("skill", "aivideogenerator:video-review", "Renk tutarlılığını incele"),
    ],
    "film": [
        ("skill", "ai-creative-production-studio:cinematic-camera-director", "Çekim planını değerlendir"),
    ],
    "dizi": [
        ("skill", "aivideogenerator:video-script", "Sahne ve senaryo akışını incele"),
    ],
    "fotograf": [
        ("skill", "adobe:adobe-summarize-media", "İzinli görseli incele"),
    ],
}
AREAS = tuple(k for k in PROFILES if k not in TYPES)
ARCHIVE = {"film": ["Filmcraft"], "dizi": ["Series Bible"],
           "video": ["Video Editing", "Medya Kontrol"], "renk": ["Color Grading"],
           "fotograf": ["Fotoğraf İnce Ayar"]}


def candidates(kind, log, areas=()):
    """Güncel oturumun tam adlarıyla eşleştir. Adayları çağırma veya kullanıldı sayma."""
    require(kind in TYPES and isinstance(areas, (list, tuple)) and
            all(a in AREAS for a in areas), "Geçersiz araştırma alanı")
    active = {r["tur"]: set(r["adlar"]) for r in log["tarama"] if r["kaynak"] == "oturum"}
    limited = [r["tur"] + "/oturum" for r in log["tarama"]
               if r["kaynak"] == "oturum" and r["durum"] in ("kismi", "erisilemedi")]
    chosen, past = {}, []
    for area in dict.fromkeys(("genel", kind, *areas)):
        past.extend(ARCHIVE.get(area, []))
        for family, name, reason in PROFILES[area]:
            if family == "mcp":
                name = "mcp__codex_apps__" + name
            if name in active[family]:
                item = chosen.setdefault((family, name), dict(tur=family, ad=name, amac=[]))
                item["amac"].append(reason)
    return dict(alanlar=list(dict.fromkeys(areas)), incele=list(chosen.values()),
                arsiv=past, sinirli=limited)


def candidate_snapshot(selection):
    return dict(alanlar=sorted(selection["alanlar"]), sinirli=selection["sinirli"],
                **{k: sorted(r["ad"] for r in selection["incele"] if r["tur"] == k) for k in KINDS})


def changes(kind, selection, run):
    """Sadece aynı tür ve alanlardaki son kapanmış araştırmayla karşılaştır."""
    current = candidate_snapshot(selection)
    for path in sorted(ROOT.glob("*/sonuc.json"), reverse=True):
        if path.is_symlink() or path.parent.is_symlink() or path.parent.name >= run:
            continue
        try:
            item = read(path)
        except (OSError, ValueError):
            continue
        if not isinstance(item, dict) or item.get("tur") != kind:
            continue
        old = item.get("aday_ozeti")
        if not isinstance(old, dict) or old.get("alanlar") != current["alanlar"]:
            continue
        if not all(isinstance(old.get(k), list) and len(old[k]) <= 100
                   and all(isinstance(v, str) and LABEL.fullmatch(v) for v in old[k])
                   for k in KINDS):
            continue
        allowed = {k: set() for k in KINDS}
        for area in ("genel", kind, *current["alanlar"]):
            for k, name, _ in PROFILES[area]:
                allowed[k].add(("mcp__codex_apps__" if k == "mcp" else "") + name)
        if any(set(old[k]) - allowed[k] for k in KINDS):
            continue
        return dict(yeni={k: sorted(set(current[k])-set(old[k])) for k in KINDS},
                    gorunmeyen={k: sorted(set(old[k])-set(current[k])) for k in KINDS},
                    sinirli=bool(current["sinirli"] or old.get("sinirli", True)))
    return None


def candidate_text(selection):
    lines = ["İncelenecek adaylar", "Listede görünmek kullanım veya güvenlik onayı sağlamaz."]
    for row in selection["incele"]:
        lines.append(f'{row["tur"]}  ·  {row["ad"]}  ·  ' + " / ".join(row["amac"]))
    if not selection["incele"]:
        lines.append("Görünen oturum listesinde bu ölçütlerle eşleşen aday yok.")
    if selection["arsiv"]:
        lines.append("Alan örnekleri · kurulum doğrulanmadı")
        lines.append(", ".join(selection["arsiv"]))
    diff = selection.get("degisim")
    if diff is not None:
        lines.append("Önceki benzer araştırmaya göre aday değişimi")
        for k in KINDS:
            for key, label in (("yeni","Yeni görünen"), ("gorunmeyen","Bu kez görünmeyen")):
                lines.append(f"{label} {k} · " + (", ".join(diff[key][k]) or "yok"))
        if diff["sinirli"]:
            lines.append("Erişim sınırlı. Görünmeyen araç kaldırılmış sayılmaz.")
    return "\n".join(lines)


def live_tools(log):
    return {(r["tur"], n) for r in log["tarama"] if r["kaynak"] in ("oturum", "ek")
            for n in r["adlar"]}


def selected_tools(selection, log):
    """Oturumda erişimi doğrulanmış araçları tam tür ve adla al."""
    require(isinstance(selection, dict) and set(selection) == set(KINDS), "Kapsam biçimi hatalı")
    live = live_tools(log)
    result = set()
    for k in KINDS:
        names = selection[k]
        require(isinstance(names, list) and all(isinstance(n, str) and (k, n) in live for n in names)
                and len(names) == len(set(names)), "Kapsamda yinelenen veya erişimi doğrulanmamış araç")
        result.update((k, n) for n in names)
    return result


def check_coverage(initial, data, log):
    """İlgili olduğu belirlenen araçlar kapanışta sessizce düşmesin."""
    planned = selected_tools(initial, log) | selected_tools(data["ek_ilgili"], log)
    used, failed, pending = set(), set(), set()
    for event in log["kullanim"]:
        key = event["tur"], event["ad"]
        step = key, event["asama"]
        if event["durum"] == "kullanildi":
            used.add(key)
            pending.discard(step)
        elif event["durum"] == "hata":
            failed.add(key)
            if key in used:
                pending.add(step)
    interrupted = {key for key, stage in pending}
    require(used <= live_tools(log), "Katalog veya proje kaydı tek başına gerçek kullanım göstermez")
    blocked = set()
    require(isinstance(data["engeller"], list) and isinstance(data["eksikler"], list),
            "Engel veya eksik listesi hatalı")
    for item in data["engeller"]:
        require(isinstance(item, dict) and set(item) == {"tur","ad","neden"}
                and all(map(filled, item.values())), "Engel biçimi hatalı")
        key = item["tur"], item["ad"]
        require(key in planned and (key not in used or key in interrupted) and key not in blocked, "Engel kapsamla tutarsız")
        require(item["neden"] in ("izin","maliyet","guvenlik","gizlilik","erisilemedi","uyumsuz")
                or (item["neden"] == "hata" and key in failed), "Engel nedeni doğrulanamadı")
        blocked.add(key)
    missing = sorted(planned - (used - interrupted) - blocked)
    require(not missing, "Kullanımı veya engel kaydı eksik: " + ", ".join(n for _, n in missing))
    require(planned & used or data["eksikler"], "Kapsam boşsa eksik yeteneğin araştırmasını kaydet")
    for gap in data["eksikler"]:
        require(isinstance(gap, dict) and set(gap) == {"asama","web","durum"}
                and gap["asama"] in STAGES and isinstance(gap["web"], str), "Eksik yetenek kaydı hatalı")
        if gap["durum"] == "web_yok":
            require(not gap["web"], "Erişilemeyen web aracı kullanılmış gösterilemez")
        else:
            require(gap["durum"] in ("bulunamadi","indirildi","dogrulanamadi","onay_gerekli")
                    and any(e["tur"] == "mcp" and e["ad"] == gap["web"] and e["durum"] == "kullanildi"
                            and e["asama"] == "tarama" for e in log["kullanim"]),
                    "Eksik yetenek için başarılı web taraması kaydı gerekli")
    return dict(ilgili={k: sorted(n for t, n in planned if t == k) for k in KINDS},
                kullanilan=len(planned & used), engeller=data["engeller"], eksikler=data["eksikler"])


def coverage_text(coverage):
    names = coverage["ilgili"]
    total = sum(len(names[k]) for k in KINDS)
    lines = [f"Konuya göre seçilen araçlar · {total} seçildi, {coverage['kullanilan']} kullanıldı."]
    for k in KINDS:
        lines.append(k.upper() + " · " + (", ".join(names[k]) or "yok"))
    for row in coverage["engeller"]:
        lines.append(f"Engel · {row['tur']} · {row['ad']} · {row['neden']}")
    for row in coverage["eksikler"]:
        lines.append(f"Eksik yetenek · {row['asama']} · {row['durum']} · {row['web'] or 'web yok'}")
    return "\n".join(lines)


def compare_pilot(trial, log):
    """Tek iş için aynı örneklerdeki gözlemleri karşılaştır. Kurulum veya çağrı yapmaz."""
    require(isinstance(trial, list) and trial, "Karşılaştırma listesi boş")
    live = live_tools(log)
    seen, rows, cases = set(), [], None
    for item in trial:
        require(isinstance(item, dict) and set(item) == {"tur","ad","izinli","guvenli","ornekler"}
                and isinstance(item["tur"], str) and isinstance(item["ad"], str)
                and type(item["izinli"]) is bool and type(item["guvenli"]) is bool, "Deneme biçimi hatalı")
        key = item["tur"], item["ad"]
        require(key in live and key not in seen, "Deneme aracı doğrulanamadı veya yinelendi")
        seen.add(key)
        results = item["ornekler"]
        require(isinstance(results, dict), "Örnekler nesne olmalı")
        if not (item["izinli"] and item["guvenli"]):
            require(not results, "İzinsiz veya güvensiz aday denenemez")
            continue
        require(results and all(re.fullmatch(r"T[1-9][0-9]*", k) and v in ("dogru","eksik","yanlis","hata")
                                for k, v in results.items()), "Deneme sonucu eksik veya geçersiz")
        if cases is None:
            cases = set(results)
        require(set(results) == cases, "Aynı örnekler karşılaştırılmalı")
        values = list(results.values())
        rows.append(dict(tur=key[0], ad=key[1], dogru=values.count("dogru"),
                         yanlis=values.count("yanlis"), eksik=values.count("eksik"), hata=values.count("hata")))
    valid = [r for r in rows if r["dogru"] and not r["yanlis"]]
    best = max((r["dogru"] for r in valid), default=0)
    return dict(ornek=len(cases or ()), denenen=rows, atlanan=len(seen)-len(rows),
                onerilen={k: sorted(r["ad"] for r in valid if r["tur"] == k and r["dogru"] == best)
                          for k in KINDS})


_AYLAR = "ocak şubat mart nisan mayıs haziran temmuz ağustos eylül ekim kasım aralık".split()
_TARIH = re.compile(r"(?<!\w)(?:(\d{4})-(\d\d)-(\d\d)|(\d{1,2})[. ](\d{1,2}|"
                    + "|".join(_AYLAR) + r")[. ](\d{4}))(?!\w)")
_BIRIM = {"mg": ("kütle", 1), "g": ("kütle", 1000), "kg": ("kütle", 1000000),
          "mm": ("uzunluk", 1), "cm": ("uzunluk", 10), "m": ("uzunluk", 1000),
          "km": ("uzunluk", 1000000)}
# İki ayraç birlikteyse yalnız tam üçlü grupları kabul et.
_OLCU_SAYI = (r"\d{1,3}(?:\.\d{3}){1,3},\d{1,9}|\d{1,3}(?:,\d{3}){1,3}\.\d{1,9}"
              r"|\d{1,3}(?:[ \u00a0\u202f]\d{3}){1,3}(?:[.,]\d{1,9})?"
              r"|\d{1,12}(?:,\d{1,9})?")
_OLCU = re.compile(rf"(?<![\w.,])({_OLCU_SAYI})\s*(mg|kg|g|mm|cm|km|m)\b(?!\s*[\^/])")
_ORAN_SAYI = r"[0-9]{1,12}(?:[.,][0-9]{1,9})?"
_YUZDE = re.compile(rf"(?<![\w.,%])(?:(?:%\s*|yüzde\s+)({_ORAN_SAYI})|({_ORAN_SAYI})\s*%)"
                    r"(?![\w%]|[.,]\d)")


def _yuzde(m):
    sayi = m[1] or m[2]
    # 1,000 ve 1.000 farklı yerel ayarlarda bin veya bir olabilir.
    if re.search(r"[.,][0-9]{3}$", sayi):
        return None
    return Decimal(sayi.replace(",", "."))


_YUKLEM = re.compile(r"\b(zorunlu|gerekli|ücretsiz|geçerli|mümkün|açık|uygun)"
                     r"( değil)?(?:d[ıiuü]r|t[ıiuü]r)?$")


def _tarih(m):
    yil, ay, gun, g, a, y = m.groups()
    if not yil:
        yil, ay, gun = y, _AYLAR.index(a) + 1 if a in _AYLAR else a, g
    try:
        return datetime(int(yil), int(ay), int(gun)).date()
    except ValueError:
        return None


def _olcu(m):
    tur, katsayi = _BIRIM[m[2]]
    deger = "".join(m[1].split())
    if "." in deger:
        if deger.rfind(".") > deger.rfind(","):
            deger = deger.replace(",", "").replace(".", ",")
        else:
            deger = deger.replace(".", "")
    sayi, _, kesir = deger.partition(",")
    # Ondalık virgülle girilen değerleri kayan nokta yuvarlaması olmadan karşılaştır.
    return tur, int(sayi + kesir.ljust(9, "0")) * katsayi


# Tarihi ancak iki tarafta da aynı olay açıkça tanımlanıyorsa karşılaştır.
_OLAYLAR = (
    (r"açılışı?", r"açılır|açılacak|açıldı"),
    (r"başlangıcı|başlangıç", r"başlar|başlayacak|başladı"),
    (r"kapanışı?", r"kapanır|kapanacak|kapandı"),
    (r"bitişi?", r"biter|bitecek|bitti|sona erer|sona erdi"),
)
_YAYIM = re.compile(r"\byayı[nm] tarihi\b|\byayı[nm]landı\b")


def _olay_tarihi(metin):
    metin = metin.replace("İ", "i").replace("I", "ı").lower()
    bulunan = []
    for parca in re.split(r"[;\n]|\.\s+", metin):
        parca = " ".join(parca.strip().rstrip(".").split())
        if not parca:
            continue
        tarihler = list(_TARIH.finditer(parca))
        if len(tarihler) != 1:
            return None
        tarih = tarihler[0]
        gun = _tarih(tarih)
        if gun is None:
            return None
        once, sonra = parca[:tarih.start()].strip(), parca[tarih.end():].strip()
        if _YAYIM.search(parca):
            if any(re.search(rf"\b(?:{ad}|{fiil})\b", parca) for ad, fiil in _OLAYLAR):
                return None
            continue
        for ad, fiil in _OLAYLAR:
            if re.fullmatch(rf"(?:(?:tarihinde|günü|[’'](?:de|da|te|ta)) )?(?:{fiil})", sonra):
                konu = once
            elif re.fullmatch(r"(?:yazıyor|olarak belirlendi)?", sonra):
                m = re.fullmatch(rf"(?:duyuruda )?(?:(.+?) )?(?:{ad})(?: tarihi| için)?[: ]?", once)
                if not m:
                    continue
                konu = m[1] or ""
            else:
                continue
            if re.search(r"\b(?:ve|veya|ya da|hariç|değil)\b", konu):
                return None
            bulunan.append((ad, konu, gun))
            break
        else:
            return None
    return bulunan[0] if len(bulunan) == 1 else None


def olay_tarihi_farki(iddia, dayanak):
    """True farklı, False aynı, None güvenilir bir eşleştirme yok."""
    a, b = _olay_tarihi(iddia), _olay_tarihi(dayanak)
    if not a or not b or a[0] != b[0]:
        return None
    if a[1] and b[1]:
        kisa, uzun = sorted((a[1], b[1]), key=len)
        if uzun not in {kisa + ek for ek in ("", "lar", "ler", "ın", "in", "un", "ün",
                                              "nın", "nin", "nun", "nün")}:
            return None
    return a[2] != b[2]


_BILDIRIM = re.compile(
    r"@ (?:tarihli|tarihinde yayı[nm]lanan) (?:duyuruda|bültende|ilanda)"
)
_BILDIRILEN = {"başlayacağı": "başlar", "açılacağı": "açılır",
               "kapanacağı": "kapanır", "biteceği": "biter"}


def _olay_metni(metin):
    """Yalnız açık bir yayım ifadesiyle eşleşen iki tarihli cümleyi sadeleştir."""
    s = " ".join(metin.replace("İ", "i").replace("I", "ı").lower().strip(". ").split())
    tarihler = list(_TARIH.finditer(s))
    if len(tarihler) != 2 or "@" in s or any(_tarih(t) is None for t in tarihler):
        return metin
    kalip = _TARIH.sub("@", s)
    # Virgülle ayrılmış yayım ve olay cümlelerinin sırası değişebilir.
    parcalar = kalip.split(", ")
    if len(parcalar) == 2 and all(p.count("@") == 1 for p in parcalar):
        for i, p in enumerate(parcalar):
            if re.fullmatch(r"(?:duyuru|bülten|ilan) @ (?:tarihinde|günü) yayı[nm]landı", p):
                return parcalar[1-i].replace("@", tarihler[1-i][0])
    # Dolaylı anlatımda yayım tarihini niteleyen sözcükleri birlikte ayır.
    m = _BILDIRIM.search(kalip)
    if not m or (m.start() and kalip[m.end():].strip() not in ("yazıyor", "belirtildi", "bildirildi")):
        return metin
    yayin = kalip[:m.start()].count("@")
    kalan = (kalip[:m.start()] + kalip[m.end():]).split()
    if len(kalan) not in (4, 5) or kalan[-1] not in ("yazıyor", "belirtildi", "bildirildi"):
        return metin
    if kalan[1] != "@" or (len(kalan) == 5 and kalan[2] not in ("tarihinde", "günü")):
        return metin
    fiil = _BILDIRILEN.get(kalan[-2])
    if not fiil or not re.fullmatch(r"\w+n?[ıiuü]n", kalan[0]):
        return metin
    return f"{kalan[0]} {tarihler[1-yayin][0]} {fiil}"


def duyuru_tarihi_farki(iddia, dayanak):
    return olay_tarihi_farki(_olay_metni(iddia), _olay_metni(dayanak))


def _oran_olumsuzlugu(s):
    """Yalnız açık oran cümlelerinde konu, değer ve olumsuzluğu ayır."""
    s = " ".join(s.replace("İ", "i").replace("I", "ı").lower().split()).strip(" .:;|")
    matches = list(_YUZDE.finditer(s))
    if len(matches) != 1:
        return None
    match = matches[0]
    konu = s[:match.start()].strip()
    oran = _yuzde(match)
    son = s[match.end():].strip()
    if not konu or oran is None or son not in ("", "değil", "değildir"):
        return None
    return konu, oran, bool(son)


def _oran_ters(a, b):
    x, y = _oran_olumsuzlugu(a), _oran_olumsuzlugu(b)
    return x and y and x[:2] == y[:2] and x[2] != y[2]


def _etiketli_olculer(metin):
    """Yalnız açık, benzersiz etiketleri eşleştir. Ondalık virgülü ayırma."""
    sonuc = {}
    for parca in re.split(r",(?!\d)|;|\s+(?i:ve)\s+", metin):
        parca = parca.strip()
        eslesme = list(_OLCU.finditer(parca))
        if len(eslesme) != 1 or eslesme[0].end() != len(parca):
            return {}
        m = eslesme[0]
        ad = parca[:m.start()].rstrip(" :")
        if not ad or not all(sozcuk.isalpha() for sozcuk in ad.split()) or ad in sonuc:
            return {}
        sonuc[ad] = _olcu(m)
    return sonuc


def okuma_farki(iddia, dayanak):
    """Aynı kalıptaki farkları ve açıkça eşleştirilen olay tarihlerini denetle."""
    def kucuk(s):
        return s.replace("İ", "i").replace("I", "ı").lower()

    metinler = tuple(" ".join(s.strip().rstrip(".").split()) for s in (iddia, dayanak))
    for ad, kalip, oku in (("yüzde", _YUZDE, _yuzde), ("ölçü", _OLCU, _olcu),
                           ("tarih", _TARIH, _tarih),
                           ("olumsuzluk", _YUKLEM, lambda m: (m[1], bool(m[2])))):
        # Birim simgelerinde büyük/küçük harf anlamı değiştirebilir.
        a, b = metinler if kalip is _OLCU else map(kucuk, metinler)
        x, y = list(kalip.finditer(a)), list(kalip.finditer(b))
        if kalip is _OLCU and len(x) == len(y) > 0:
            ilk, ikinci = _etiketli_olculer(a), _etiketli_olculer(b)
            if ilk and ikinci and ilk.keys() != ikinci.keys():
                # Tek ölçüde A ve a farklı değişkenler olabilir.
                if len(x) == 1 and len(next(iter(ilk))) == 1:
                    continue
                # Birimlere dokunma. A ve a gibi çakışan adları birleştirme.
                ilk = {kucuk(k): v for k, v in ilk.items()}
                ikinci = {kucuk(k): v for k, v in ikinci.items()}
                if len(ilk) != len(x) or len(ikinci) != len(y):
                    continue
            if ilk.keys() == ikinci.keys() and ilk != ikinci:
                return ad
        if len(x) != 1 or len(y) != 1:
            continue
        x, y = x[0], y[0]
        if (a[:x.start()], a[x.end():]) != (b[:y.start()], b[y.end():]):
            continue
        sol, sag = oku(x), oku(y)
        if ad == "olumsuzluk" and sol[0] != sag[0]:
            continue
        if sol is not None and sag is not None and sol != sag:
            return ad
    if _oran_ters(iddia, dayanak):
        return "olumsuzluk"
    if duyuru_tarihi_farki(iddia, dayanak):
        return "olay tarihi"
    return None


def check_reading(row):
    """İkinci okumanın bildirdiği destek düzeyini iddia yönüyle karşılaştır."""
    decision = {"tam":"destek", "kismi":"belirsiz", "karsi":"karsi", "belirsiz":"belirsiz"}
    status, detail = row.get("ikinci_okuma"), row.get("dayanak")
    require(isinstance(status, str) and status in decision and filled(detail)
            and detail.strip().casefold() not in ("ok", row["iddia"].strip().casefold()),
            "İkinci okuma ve kaynağın gösterdiği bulgu gerekli")
    require(row["yon"] == decision[status], "İkinci okuma ile kanıt yönü çelişiyor")
    if status == "tam":
        fark = okuma_farki(row["iddia"], detail)
        require(not fark, f"{row.get('id', 'İddia')} için {fark} farkı var. Kaynağı yeniden incele.")


INCELEME = ("amac", "hedef_kitle", "mevcut_durum", "kapsam", "eksikler", "kisitlar",
            "kaynaklar", "araclar", "alternatifler", "riskler", "teslimler", "kabul_olcutleri")
MEDYA = ("gorsel", "grafik")


def proje_sablonu():
    return dict(inceleme=dict.fromkeys(INCELEME, ""),
                medya={k: dict(gerekli=None, neden="", dosyalar=[]) for k in MEDYA},
                kontroller=[dict(gereksinim="", tamam=None, kanit="")])


def _aciklama(s):
    return filled(s) and s.strip().casefold() not in {"ok", "todo", "-", "...", "test", "?"}


def proje_plani(p):
    require(isinstance(p, dict), "Proje analizi eksik")
    inceleme, medya = p.get("inceleme"), p.get("medya")
    require(isinstance(inceleme, dict) and isinstance(medya, dict), "Proje planı eksik")
    eksik = [k for k in INCELEME if not _aciklama(inceleme.get(k))]
    require(not eksik, "Eksik inceleme alanları: " + ", ".join(eksik))
    for tur in MEDYA:
        secim = medya.get(tur)
        require(isinstance(secim, dict) and type(secim.get("gerekli")) is bool
                and _aciklama(secim.get("neden")), f"{tur} gereksinimi ve gerekçesi eksik")
    return [k for k in MEDYA if medya[k]["gerekli"]]


def _teslim_yolu(d, ad, uzanti):
    # Sadece teslim klasöründeki basit yollar. Ağ ve bağlantı takibi yok.
    require(isinstance(ad, str) and re.fullmatch(r"[\w-]+(?:/[\w-]+)*\." + uzanti, ad),
            "Geçersiz teslim yolu")
    dosya = d / ad
    require(dosya.resolve() == d.resolve() / ad and dosya.is_file() and dosya.stat().st_size > 0,
            f"Yerel dosya eksik veya bağlantılı: {ad}")
    return dosya


class _HtmlGorselleri(HTMLParser):
    """Statik img kaynaklarını bul. Tarayıcıdaki görünürlüğü ayrıca denetle."""
    def __init__(self):
        super().__init__()
        self.atla = []
        self.kaynaklar = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in {"template", "noscript", "textarea", "title", "script", "style"}:
            self.atla.append(tag)
        if self.atla:
            return
        require(tag != "base" or "href" not in a, "HTML base adresi için elle inceleme gerekli")
        if tag == "img" and "hidden" not in a and a.get("src"):
            self.kaynaklar.append(a["src"].strip())

    def handle_endtag(self, tag):
        if self.atla and self.atla[-1] == tag:
            self.atla.pop()


def _html_yeri(d, cikti, ad):
    belge = _teslim_yolu(d, cikti, r"html?")
    html = _HtmlGorselleri()
    html.feed(belge.read_text(encoding="utf-8-sig"))
    html.close()
    beklenen = posixpath.relpath(ad, posixpath.dirname(cikti) or ".")
    yollar = (re.split(r"[?#]", src, 1)[0] for src in html.kaynaklar)
    require(any(re.fullmatch(r"(?:[\w.-]+/)*[\w-]+\.[a-z]+", yol)
                and posixpath.normpath(yol) == beklenen for yol in yollar),
            f"HTML çıktısında görsel eksik: {ad}")


def _tekil_etiketler(ciftler):
    return _tekil_alanlar(ciftler, "Grafik etiketi tekrarlı")


def _grafik_degerleri(d, ham, svg):
    require(svg is not None, "Otomatik değer denetimi için etiketli SVG gerekli")
    kaynak = _teslim_yolu(d, ham, "json")
    veri = json.loads(kaynak.read_text(encoding="utf-8-sig"), parse_int=Decimal,
                      parse_float=Decimal, object_pairs_hook=_tekil_etiketler)
    require(isinstance(veri, dict) and veri and all(
        k.strip() and isinstance(v, Decimal) and v.is_finite() for k, v in veri.items()),
        "Grafik için etiket ve sayısal değer içeren JSON gerekli")
    ciftler = []
    for eleman in svg.iter():
        if eleman.tag not in {"text", "{http://www.w3.org/2000/svg}text"}:
            continue
        yazi = "".join(eleman.itertext()).strip()
        if ":" in yazi:
            ad, sayi = yazi.rsplit(":", 1)
            if re.fullmatch(r"[+-]?[0-9]+(?:[.,][0-9]+)?", sayi.strip()):
                ciftler.append((ad.strip(), Decimal(sayi.strip().replace(",", "."))))
    require(_tekil_etiketler(ciftler) == veri, "Grafik etiketleri veya değerleri ham veriyle uyuşmuyor")


def _medya_dosyasi(d, ad, rapor):
    dosya = _teslim_yolu(d, ad, r"(?:png|jpg|jpeg|webp|svg|gif)")
    svg = None
    with dosya.open("rb") as f:
        bas = f.read(4096)
    tur = dosya.suffix
    imza = {".png": b"\x89PNG\r\n\x1a\n", ".jpg": b"\xff\xd8\xff", ".jpeg": b"\xff\xd8\xff",
            ".gif": b"GIF8"}
    if tur == ".svg":
        try:
            metin = dosya.read_text(encoding="utf-8-sig")
            require("<!ENTITY" not in metin, "SVG içinde varlık tanımı desteklenmiyor")
            svg = ET.fromstring(metin)
        except (ET.ParseError, UnicodeError) as hata:
            raise ValueError(f"Bozuk SVG: {ad}") from hata
        uygun = svg.tag in {"svg", "{http://www.w3.org/2000/svg}svg"}
    elif tur == ".webp":
        uygun = bas.startswith(b"RIFF") and bas[8:12] == b"WEBP"
    else:
        uygun = bas.startswith(imza[tur])
    require(uygun, f"Dosya biçimi doğrulanamadı: {ad}")
    require(re.search(r"(?<!\\)!\[[^\]\n]*[^\s\]\n][^\]\n]*\]\(" + re.escape(ad) + r"\)", rapor),
            f"Raporda açıklamalı görsel eksik: {ad}")
    return svg


# Yalnız kendi ölçüm kodumuz çalışır. Belgedeki betikler devre dışıdır.
_GORUNURLUK = """([ad, basla]) => {
  let sonuc = 'eksik';
  for (let i = basla; i < document.images.length; i++) {
    const img = document.images[i];
    if (!img.currentSrc && !img.src) continue;
    try {
      const url = new URL(img.currentSrc || img.src);
      if (url.origin !== location.origin || decodeURIComponent(url.pathname) !== '/' + ad) continue;
    } catch { continue; }
    img.scrollIntoView({block:'center', inline:'nearest', behavior:'instant'});
    window.scrollTo({left:0, top:window.scrollY, behavior:'instant'});
    if (!img.complete || !img.naturalWidth) continue;
    if (!img.checkVisibility({opacityProperty:true, visibilityProperty:true})) {
      if (sonuc === 'eksik') sonuc = 'gizli';
      continue;
    }
    const r = img.getBoundingClientRect();
    let left = 0, right = innerWidth, top = 0, bottom = innerHeight;
    for (let p = img.parentElement; p; p = p.parentElement) {
      const style = getComputedStyle(p), box = p.getBoundingClientRect();
      if (style.display === 'contents' || style.display === 'inline') continue;
      if (style.overflowX !== 'visible') {
        const x = box.left + p.clientLeft;
        left = Math.max(left, x);
        right = Math.min(right, x + p.clientWidth);
      }
      if (style.overflowY !== 'visible') {
        const y = box.top + p.clientTop;
        top = Math.max(top, y);
        bottom = Math.min(bottom, y + p.clientHeight);
      }
    }
    const w = Math.min(r.right, right) - Math.max(r.left, left);
    const h = Math.min(r.bottom, bottom) - Math.max(r.top, top);
    if (w > 0 && h > 0) {
      if (r.width - w <= 0.5 && r.height - h <= 0.5) return {i, stil:img.getAttribute('style'),
        x:Math.max(0,r.left), y:Math.max(0,r.top), width:w, height:h};
      sonuc = 'kirpilmis';
    } else if (sonuc === 'eksik') sonuc = 'gizli';
  }
  return sonuc;
}"""


def _katman_durumu(sayfa, ad, baslik=None):
    """Aynı alan siyah ve beyaz filtreyle aynı kalırsa piksel katkısı doğrulanamadı."""
    basla = 0
    while True:
        kutu = sayfa.evaluate(_GORUNURLUK, [ad, basla])
        if isinstance(kutu, str):
            return ("baslik_ortulu" if baslik else "ortulu") if basla else kutu
        i, stil = kutu.pop("i"), kutu.pop("stil")
        alanlar = [kutu]
        if baslik:
            # Aşağıdaki grafiğin ilk pikselini başlığa dahil etme.
            from math import ceil
            yukseklik, sol, sag, ayrim = baslik
            ust = ceil(kutu["y"])
            alt = int(kutu["y"] + kutu["height"] * yukseklik / 100)
            require(alt > ust, "Başlık şeridi bir pikselden küçük")
            if ayrim:
                sinir = kutu["y"] + kutu["height"] * ayrim / 100
                require(ust < int(sinir) and ceil(sinir) < alt, "Başlık satırı bir pikselden küçük")
            kutu.update(y=ust, height=alt-ust)
            if (sol, sag) != (0, 100):
                x1 = ceil(kutu["x"] + kutu["width"] * sol / 100)
                x2 = int(kutu["x"] + kutu["width"] * sag / 100)
                require(x2 > x1, "Başlık aralığı bir pikselden küçük")
                kutu.update(x=x1, width=x2-x1)
            if ayrim:
                alanlar = [dict(kutu, height=int(sinir)-ust),
                           dict(kutu, y=ceil(sinir), height=alt-ceil(sinir))]
        kareler = []
        try:
            for renk in (0, 1):
                sayfa.evaluate("""([i, renk]) => {
                    const s = document.images[i].style;
                    s.setProperty('transition','none','important');
                    s.setProperty('filter','brightness(0) invert('+renk+')','important');
                }""", [i, renk])
                kareler.append([sayfa.screenshot(clip=alan, animations="disabled", timeout=5000)
                                for alan in alanlar])
        finally:
            sayfa.evaluate("""([i, stil]) => {
                const img = document.images[i];
                if (stil === null) img.removeAttribute('style');
                else img.setAttribute('style', stil);
            }""", [i, stil])
        if all(a != b for a, b in zip(*kareler)):
            return "tam"
        basla = i + 1  # Aynı dosyanın başka bir örneği açıkta olabilir.


def _ekran_sayfasi(tarayici, d, cikti, adlar, genislik):
    from urllib.parse import unquote
    adres = "https://udr.invalid/"
    eksik_stil = []
    belge = _teslim_yolu(d, cikti, r"html?")
    gorseller = {k: _teslim_yolu(d, k, "(?:png|jpg|jpeg|webp|svg|gif)") for k in adlar}

    def yanit(route):
        istek = route.request
        yol = unquote(urlsplit(istek.url).path[1:])
        if istek.url.startswith(adres):
            if istek.resource_type == "document" and yol == cikti:
                return route.fulfill(path=belge, content_type="text/html; charset=utf-8",
                                     headers={"Content-Security-Policy":
                                              "default-src 'none'; img-src 'self'; style-src 'self' 'unsafe-inline'; base-uri 'none'"})
            if istek.resource_type == "image" and yol in gorseller:
                return route.fulfill(path=gorseller[yol])
            if istek.resource_type == "stylesheet":
                try:
                    stil = _teslim_yolu(d, yol, "css")
                except (OSError, ValueError):
                    eksik_stil.append(True)
                else:
                    return route.fulfill(path=stil, content_type="text/css; charset=utf-8")
        return route.abort()

    sayfa = tarayici.new_page(viewport={"width": genislik, "height": 844}, offline=True,
                               java_script_enabled=False, service_workers="block", accept_downloads=False)
    try:
        sayfa.route("**/*", yanit)
        sayfa.goto(adres + cikti, timeout=10000)
        require(not eksik_stil and sayfa.evaluate(
            """() => [...document.querySelectorAll('link[rel~=stylesheet]')].every(l=>!!l.sheet)"""),
            "Stil dosyası okunamadı, önizleme eksik")
        return [dict(cikti=cikti, dosya=ad, genislik=genislik,
                     durum=_katman_durumu(sayfa, ad, adlar.get(ad) if isinstance(adlar, dict) else None))
                for ad in sorted(adlar)]
    finally:
        sayfa.close()


def ekran_denetimi(d, hedefler):
    """Bildirilen statik HTML ve img dosyalarını iki genişlikte, ağsız ölç."""
    require(hedefler, "Önizleme için HTML çıktısı bildirilmedi")
    try:
        from playwright.sync_api import sync_playwright, Error
    except ImportError as hata:
        raise ValueError("Playwright yok, önizleme yapılmadı") from hata
    try:
        with sync_playwright() as pw:
            sistem = Path("/usr/bin/chromium")
            yol = None if Path(pw.chromium.executable_path).is_file() else (
                str(sistem) if sistem.is_file() else None)
            tarayici = pw.chromium.launch(executable_path=yol, headless=True, timeout=10000)
            try:
                return [satir for cikti, adlar in hedefler.items() for genislik in (390, 1280)
                        for satir in _ekran_sayfasi(tarayici, d, cikti, adlar, genislik)]
            finally:
                tarayici.close()
    except Error as hata:
        raise ValueError("Chromium önizlemesi tamamlanamadı") from hata


def proje_kontrol(d, p, rapor, onizleme=False):
    gerekli = proje_plani(p)
    kontroller = p.get("kontroller")
    require(isinstance(kontroller, list) and kontroller, "Teslim kontrolü eksik")
    for k in kontroller:
        require(isinstance(k, dict) and _aciklama(k.get("gereksinim"))
                and k.get("tamam") is True and _aciklama(k.get("kanit")),
                "Açık veya kanıtsız teslim maddesi var")
    sayilar = {}
    hedefler = {}
    basliklar = {}
    denetim = dict(html=0, ham_veri=0)
    # Kod örnekleri ve yorumlar teslim kanıtı sayılmaz.
    rapor = re.sub(r"(?ms)^ {0,3}(```+|~~~+)[^\n]*\n.*?(?:^ {0,3}\1[ \t]*$|\Z)", "", rapor)
    rapor = re.sub(r"(?s)<!--.*?(?:-->|\Z)|`[^`\n]*`", "", rapor)
    for tur in MEDYA:
        dosyalar = p["medya"][tur].get("dosyalar")
        require(isinstance(dosyalar, list) and bool(dosyalar) == (tur in gerekli),
                f"{tur} planı ile teslim uyuşmuyor")
        for kayit in dosyalar:
            require(isinstance(kayit, dict) and all(_aciklama(kayit.get(k)) for k in
                    ("kaynak", "konum", "kontrol")), f"{tur} kaynağı, yeri veya kontrolü eksik")
            ad = kayit.get("dosya")
            svg = _medya_dosyasi(d, ad, rapor)
            if any(k in kayit for k in ("baslik_yuzdesi", "baslik_araligi", "baslik_ayrimi")):
                oran = kayit.get("baslik_yuzdesi")
                aralik = kayit.get("baslik_araligi", [0, 100])
                require(isinstance(aralik, list) and len(aralik) == 2
                        and all(type(v) is int for v in aralik)
                        and 0 <= aralik[0] < aralik[1] <= 100,
                        "Başlık aralığı 0-100 arasında artan iki tam sayı olmalı")
                require(type(oran) is int and 1 <= oran <= 99 and "cikti" in kayit,
                        "Başlık için HTML çıktısı ve 1-99 arası tam sayı gerekli")
                ayrim = kayit.get("baslik_ayrimi")
                if "baslik_ayrimi" in kayit:
                    require(type(ayrim) is int and 0 < ayrim < oran,
                            "Başlık ayrımı sıfır ile başlık yüzdesi arasında tam sayı olmalı")
                require(onizleme, "Başlık denetimi için --onizleme gerekli")
            if "cikti" in kayit:
                _html_yeri(d, kayit["cikti"], ad)
                hedefler.setdefault(kayit["cikti"], set()).add(ad)
                if "baslik_yuzdesi" in kayit:
                    alan = basliklar.setdefault(kayit["cikti"], {})
                    bolge = (oran, *aralik, ayrim)
                    require(alan.setdefault(ad, bolge) == bolge, "Çelişkili başlık alanı")
                denetim["html"] += 1
            if tur == "grafik" and "ham_veri" in kayit:
                _grafik_degerleri(d, kayit["ham_veri"], svg)
                denetim["ham_veri"] += 1
        sayilar[tur] = len(dosyalar)
    sonuc = dict(inceleme=len(INCELEME), kontrol=len(kontroller), medya_denetimi=denetim, **sayilar)
    if onizleme:
        for cikti, alan in basliklar.items():
            hedefler[cikti] = {ad: alan.get(ad) for ad in hedefler[cikti]}
        sonuc["ekran"] = ekran_denetimi(d, hedefler)
        sorunlar = [f"{r['cikti']} · {r['dosya']} · {r['genislik']} px · {r['durum']}"
                    for r in sonuc["ekran"] if r["durum"] != "tam"]
        require(not sorunlar, "Görsel kontrolü başarısız: " + ", ".join(sorunlar))
    return sonuc


def hazirlik(d, session=None):
    current_scan(d, session)
    require(read(d / "plan.json").get("proje_gerekli"), "Eski kayıtta proje planı yok")
    proje = read(d / "veri.json").get("proje")
    gerekli = proje_plani(proje)
    return dict(inceleme=len(INCELEME), gerekli_medya=gerekli, teslimler=proje["inceleme"]["teslimler"])


def research_scope(session, scope, trials):
    """Require a real session declaration. Merge the best measured tools per task."""
    require(session is not None, "MCP ve Skill taraması için --oturum gerekli")
    log = inventory("secim", Path.cwd(), session)
    selected_tools(scope, log)
    chosen = {k: set(scope[k]) for k in KINDS}
    blocked = set()
    for trial in trials:
        result = compare_pilot(trial, log)
        blocked.update((row["tur"], row["ad"]) for row in trial
                       if not (row["izinli"] and row["guvenli"]))
        for kind in KINDS:
            chosen[kind].update(result["onerilen"][kind])
    require(not any(name in chosen[kind] for kind, name in blocked),
            "Seçim ile pilot çelişiyor. İzinsiz veya güvensiz aracı kapsamdan çıkarın.")
    return {k: sorted(names) for k, names in chosen.items()}


def start(kind, session=None, areas=(), scope=None, deep=False, project=False):
    require(not deep or scope is not None, "Derin araştırma için --kapsam gerekli")
    data = plan(kind)
    if session is not None:
        data["oturum_gerekli"] = True
    d = ROOT / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f") + "-" + uuid.uuid4().hex[:8])
    log = inventory(d.name, Path.cwd(), session)
    data["adaylar"] = candidates(kind, log, areas)
    data["adaylar"]["degisim"] = changes(kind, data["adaylar"], d.name)
    research = dict(soru="", kanit=[dict.fromkeys(FIELDS, "")], denetim=dict.fromkeys(CHECKS, ""), ders="")
    if scope is not None:
        selected_tools(scope, log)
        data["ilgili"] = scope
        research.update(ek_ilgili={k: [] for k in KINDS}, engeller=[], eksikler=[])
    if project:
        data["surum"] = SURUM
        data["proje_gerekli"] = True
        research["proje"] = proje_sablonu()
    if deep:
        data["ikinci_okuma_gerekli"] = True
        research["kanit"][0].update(ikinci_okuma="", dayanak="")
    d.mkdir(parents=True)
    save(d / "araclar.json", log)
    save(d / "plan.json", data)
    save(d / "veri.json", research)
    (d / "rapor.md").touch()
    return d


def filled(x):
    return isinstance(x, str) and bool(x.strip())


def current_scan(d, session):
    require(d.resolve().parent == ROOT.resolve() and not d.is_symlink(), "Geçersiz dizin")
    for name in ("plan.json", "veri.json", "rapor.md", "araclar.json", "araclar.txt", "sonuc.json"):
        require(not (d / name).is_symlink(), "Bağlantılı kayıt okunamaz")
    if (d / "sonuc.json").exists():
        raise FileExistsError("Bu araştırma zaten kapandı")
    log = read(d / "araclar.json")
    check_scan(log, d.name)
    if read(d / "plan.json").get("oturum_gerekli"):
        require(session is not None, "Güncel kullanım kaydı için --oturum gerekli")
    if session is not None:
        # Başlangıç görüntüsünün başka bir araştırmanın listesiyle değişmesini önle.
        require(isinstance(session, dict) and set(session) == {"zaman","tarama","kullanim"}
                and isinstance(session["tarama"], list)
                and session["zaman"] == log["zaman"], "Farklı oturum")
        new = dict(log, tarama=session["tarama"] + [r for r in log["tarama"] if r["kaynak"] == "proje"],
                   kullanim=session["kullanim"])
        check_scan(new, d.name)
        index = {(r["tur"], r["kaynak"]): r for r in new["tarama"]}
        for old in log["tarama"]:
            row = index.get((old["tur"], old["kaynak"]))
            require(row and set(old["adlar"]) <= set(row["adlar"]), "Taranan adlar kayboldu")
            if old["kaynak"] == "oturum":
                require(row == old, "İlk oturum listesi değişti")
        require(new["kullanim"][:len(log["kullanim"])] == log["kullanim"], "Kullanım geçmişi değişti")
        log = new
    return log


def export_scan(d, session=None, closing=False):
    log = current_scan(d, session)
    summary = check_scan(log, d.name)
    rendered = render_scan(log, summary)
    data = read(d / "plan.json")
    if closing and "ilgili" in data:
        coverage = check_coverage(data["ilgili"], read(d / "veri.json"), log)
        summary["kapsam"] = coverage
        rendered = rendered.replace("\nİşlemler\n", "\n"+coverage_text(coverage)+"\n\nİşlemler\n", 1)
    if "adaylar" in data:
        # Kaydedilmiş serbest metin veya harici öneriler yerine ilk oturumdan tekrar üret.
        selection = candidates(data["tur"], log, data["adaylar"]["alanlar"])
        selection["degisim"] = changes(data["tur"], selection, d.name)
        rendered = rendered.replace("\nİşlemler\n", "\n"+candidate_text(selection)+"\n\nİşlemler\n", 1)
    if session is not None:
        replace_text(d / "araclar.json", json.dumps(log, ensure_ascii=False, indent=2))
    replace_text(d / "araclar.txt", rendered)
    require(read(d / "araclar.json") == log and
            (d / "araclar.txt").read_text(encoding="utf8") == rendered, "Araç günlüğü doğrulanamadı")
    return summary


def _gorunur_rapor(rapor):
    """Kod örnekleri ve yorumlar atıf veya teslim kanıtı sayılmaz."""
    # Tek geçiş gerekir: yorumdaki ``` veya koddaki <!-- sonraki görünür metni silmemeli.
    # Kapanış çiti açılıştan uzun olabilir. Backtick çitinin açılış satırında başka backtick olamaz.
    return re.sub(r"(?ms)^ {0,3}(?:(```+)[^`\n]*|(~~~+)[^\n]*)\n.*?(?:^ {0,3}(?:\1`*|\2~*)[ \t]*$|\Z)"
                  r"|<!--.*?(?:-->|\Z)|(?<!`)(`+)(?!`)[^\n]*?(?<!`)\3(?!`)", "", rapor)


_BAGLANTI_TANIMI = re.compile(
    r"\A((?: {0,3}#[^\n]*\n)?) {0,3}\[([^\[\]\n]+)\]:[ \t]*<?([^\s<>]+)>?"
    r"(?:[ \t]+(?:\"[^\"\n]*\"|'[^'\n]*'|\([^()\n]*\)))?[ \t]*(?:\n|\Z)")


def _girintili_kodu_ayikla(rapor):
    """Basit liste ve paragraf devamlarını koruyarak girintili kodu ayır."""
    satirlar = []
    liste = 0
    blok_basi = True
    for satir in rapor.split("\n"):
        if not satir.strip():
            satirlar.append("")
            blok_basi = True
            continue
        gorunum = satir.expandtabs(4)
        girinti = len(gorunum) - len(gorunum.lstrip(" "))
        if girinti < liste:
            liste = 0
        # Girintili kod açık bir paragrafı kesemez.
        if blok_basi and girinti >= liste + 4:
            satirlar.append("")
            continue
        oge = re.match(r" {0,3}(?:[-+*]|[0-9]{1,9}[.)]) {1,4}(?=\S)", gorunum)
        if oge:
            liste = oge.end()
        blok_basi = bool(re.match(r" {0,3}#{1,6}(?: |$)", gorunum[liste:]))
        satirlar.append(satir)
    return "\n".join(satirlar)


class _GizliHTML(HTMLParser):
    """Sadece hidden bölgelerini ayır. Markdown bağlantılarını aynen koru."""
    bos = set("area base br col embed hr img input link meta param source track wbr".split())

    def __init__(self, metin):
        super().__init__(convert_charrefs=False)
        self.metin = metin
        self.satir = [0] + [m.end() for m in re.finditer("\n", metin)]
        self.etiket = None
        self.derinlik = 0
        self.araliklar = []

    def konum(self):
        satir, sutun = self.getpos()
        return self.satir[satir - 1] + sutun

    def handle_starttag(self, tag, attrs):
        if self.derinlik:
            if tag == self.etiket:
                self.derinlik += 1
        elif any(k == "hidden" for k, _ in attrs):
            self.bas = self.konum()
            if tag in self.bos:
                self.araliklar.append((self.bas, self.bas + len(self.get_starttag_text())))
            else:
                self.etiket, self.derinlik = tag, 1

    handle_startendtag = handle_starttag

    def handle_endtag(self, tag):
        if self.derinlik and tag == self.etiket:
            self.derinlik -= 1
            if not self.derinlik:
                self.araliklar.append((self.bas, self.metin.index(">", self.konum()) + 1))

    def ayikla(self):
        self.feed(self.metin)
        self.close()
        if self.derinlik:
            self.araliklar.append((self.bas, len(self.metin)))
        parcalar, son = [], 0
        for bas, bitis in self.araliklar:
            parcalar.extend((self.metin[son:bas], " " + "\n" * self.metin.count("\n", bas, bitis)))
            son = bitis
        return "".join(parcalar) + self.metin[son:]


class _HtmlAtiflari(_GizliHTML):
    """Basit metin bağlantılarında yalnız görünür etiketi ve tek hedefi sakla."""
    acik = None

    def handle_starttag(self, tag, attrs):
        self.acik = None
        if tag == "a":
            bas = self.konum()
            son = bas + len(self.get_starttag_text())
            self.araliklar.append((bas, son, " "))
            hedef = [v for k, v in attrs if k == "href"]
            if len(hedef) == 1 and re.fullmatch(r"https?://[^\s<>\[\]]+", hedef[0] or "", re.I):
                self.acik = son, hedef[0]

    handle_startendtag = handle_starttag

    def handle_endtag(self, tag):
        if tag == "a" and self.acik:
            son, url = self.acik
            bas = self.konum()
            ad = self.metin[son:bas].strip()
            if ad and "<" not in ad and "\n" not in ad:
                self.araliklar.append((bas, self.metin.index(">", bas) + 1, f" <{url}> "))
        self.acik = None

    def ayikla(self):
        self.feed(self.metin)
        self.close()
        out, pos = [], 0
        for bas, son, yerine in self.araliklar:
            out.extend((self.metin[pos:bas], yerine))
            pos = son
        return "".join(out) + self.metin[pos:]


def _atif_paragraflari(rapor):
    """Görünür paragrafları, referans bağlantıları açılmış ve görünmeyen tanımları atılmış olarak ver."""
    adresler, paragraflar = {}, []
    metin = _girintili_kodu_ayikla(_gorunur_rapor(rapor))
    if "hidden" in metin.lower() and "<" in metin:
        metin = _GizliHTML(metin).ayikla()
    if re.search(r"<a\s", metin, re.I):
        metin = _HtmlAtiflari(metin).ayikla()
    for para in re.split(r"\n[ \t]*\n", metin):
        para = para.lstrip("\n")
        while m := _BAGLANTI_TANIMI.match(para):
            adresler.setdefault(m[2].casefold(), m[3])
            para = m[1] + para[m.end():]
        paragraflar.append(para)

    def ac(m):
        url = adresler.get((m[2] or m[1]).casefold())
        return f"[{m[1]}]({url})" if url else m[0]
    return [re.sub(r"\[([^\[\]\n]+)\](?:\[([^\[\]\n]*)\])?(?![\[(:])", ac, p) for p in paragraflar]


def _atif_var(para, url):
    u = re.escape(url)
    return re.search(rf"\]\([ \t]*<?{u}>?(?:[ \t]+(?:\"[^\"\n]*\"|'[^'\n]*'))?[ \t]*\)|<{u}>"
                     rf"|(?<!\S)\(?{u}(?=[.,;:!?)]*(?:\s|\Z))", para)



def _oran_donemi(s):
    """Yalnız dönemle başlayan tek oranlı, eş kalıplı ifadeleri karşılaştır."""
    s = " ".join(s.lower().split()).strip(" .:;|")
    tarih = _TARIH.match(s)
    if tarih:
        gun = _tarih(tarih)
        if not gun:
            return None
        yil, kalan = gun.year, s[tarih.end():]
    else:
        bas = re.match(r"((?:19|20)[0-9]{2})(?:['’](?:da|de|ta|te)| yılı(?:nda)?)?(?=\s|:)", s)
        if not bas:
            return None
        yil, kalan = int(bas[1]), s[bas.end():]
    kalip = _YUZDE.sub("%", kalan).lstrip(" :")
    if re.search(r"\d", kalip) or not re.search(r"[^\W\d_]", kalip):
        return None
    return yil, kalip


def _oran_yonu(s):
    """Tek oranın hemen ardından gelen son fiil ve karşılaştırılabilir konu."""
    s = " ".join(s.replace("İ", "i").replace("I", "ı").lower().split()).strip(" .:;|")
    konu, _, fiil = _YUZDE.sub("%", s).rpartition("%")
    fiil = fiil.strip()
    if fiil in ("arttı", "yükseldi"):
        return konu.strip(), 1
    if fiil in ("azaldı", "düştü", "geriledi"):
        return konu.strip(), -1
    return None


_YUZDE_PUAN = re.compile(
    rf"(?<![\w.,%]){_ORAN_SAYI}\s+yüzde\s+puan[ıi]?\b|"
    rf"(?:{_YUZDE.pattern})\s+puan[ıi]?\b")


def _oran_birimi(s):
    """Tek açık yüzde veya yüzde puan ifadesini çevresindeki kalıpla eşleştir."""
    s = " ".join(s.replace("İ", "i").replace("I", "ı").lower().split()).strip(" .:;|")
    puan = list(_YUZDE_PUAN.finditer(s))
    aday = puan or list(_YUZDE.finditer(s))
    if len(aday) != 1:
        return None
    m = aday[0]
    once, sonra = s[:m.start()], s[m.end():]
    if _YUZDE.search(once) or _YUZDE.search(sonra):
        return None
    return (once, sonra), bool(puan)


def _rapor_yuzdesi(paragraflar, claims, kanit):
    """Tek oranı, açıkça önce veya sonra yazılan destek kimliğiyle karşılaştır."""
    disla = {r["id"] for r in kanit if r["yon"] != "destek"}

    def oranlar(s):
        return [_yuzde(m) for m in _YUZDE.finditer(s.lower())]

    beklenen = {k: oranlar(v) for k, v in claims.items() if k not in disla}
    for para in paragraflar:
        for birim in re.split(r"\n(?=[ \t]*(?:[-+*][ \t]|\d+[.)][ \t]|\|))", para):
            metin = re.sub(r"(\[K\d+\])\([^\n)]*\)", r"\1", birim)
            # Kimliğin hemen ardındaki kaynak etiketini ayır. HTML burada Ad <URL> biçiminde.
            metin = re.sub(r"(\[K\d+\])[ \t]*(?:\[(?:Kaynak|Source)\]\([ \t]*<?https?://[^\n)]*\)"
                           r"|(?:Kaynak|Source)[ \t]+<https?://[^>\s]+>)", r"\1 ", metin, flags=re.I)
            # Bağlantı etiketi görünür, hedef ve başlık oran kanıtı değildir.
            metin = re.sub(r"(!?)\[([^\[\]\n]*)\]\([ \t]*<?https?://[^\n)]*\)",
                           lambda m: " " if m[1] else m[2], metin, flags=re.I)
            metin = re.sub(r"<?https?://\S+|[*_]|(?m:^[ \t]*[-+>] )", " ", metin)
            parca = re.split(r"\[(K\d+)\]", metin)
            ids, bolum = parca[1::2], parca[::2]
            if not ids:
                continue
            if len(ids) == 1:
                alanlar = [" ".join(bolum)]
            elif not bolum[0].strip(" .:;|\t\n"):
                alanlar = bolum[1:]
            elif not bolum[-1].strip(" .:;|\t\n"):
                alanlar = bolum[:-1]
            else:
                continue
            if len(ids) > 1 and any(not s.strip(" .:;|\t\n") for s in alanlar):
                continue  # Toplu atıflarda konumu tahmin etme.
            for key, alan in zip(ids, alanlar):
                if key not in beklenen:
                    continue
                if _OLCU.search(claims[key]):
                    # Tek atıfta kaynak etiketi veya komşu cümle ölçüyü gizlemesin.
                    adaylar = [alan]
                    if len(ids) == 1:
                        for kisim in bolum:
                            adaylar.extend(re.split(r"(?<=\.)\s+", kisim))
                    if any(okuma_farki(claims[key], s) == "ölçü" for s in adaylar if s.strip()):
                        raise ValueError(f"{key} için raporda ölçü farkı var, birimi doğrula")
                if "puan" in claims[key].lower() or "puan" in alan.lower():
                    kaynak, rapor = _oran_birimi(claims[key]), _oran_birimi(alan)
                    if kaynak and rapor and kaynak[0] == rapor[0] and kaynak[1] != rapor[1]:
                        raise ValueError(f"{key} için yüzde ve yüzde puan birimleri uyuşmuyor")
                sol = beklenen[key]
                if len(sol) != 1 or sol[0] is None:
                    continue
                sag = oranlar(alan)
                if len(sag) == 1 and sag[0] is not None and sol != sag:
                    raise ValueError(f"{key} için raporda yüzde farkı var, bağlamı doğrula")
                if sol == sag:
                    ifade = re.sub(r"[.]\s+kaynak\s*$", ".", alan, flags=re.I)
                    if _oran_ters(claims[key], ifade):
                        raise ValueError(f"{key} için raporda yüzde ifadesinin olumsuzluğu uyuşmuyor")
                    a, b = _oran_donemi(claims[key]), _oran_donemi(alan)
                    if a and b and a[1] == b[1] and a[0] != b[0]:
                        raise ValueError(f"{key} için raporda yıl farkı var, dönemi doğrula")
                    x, y = _oran_yonu(claims[key]), _oran_yonu(alan)
                    if x and y and x[0] == y[0] and x[1] != y[1]:
                        raise ValueError(f"{key} için raporda yön farkı var, artış veya azalışı doğrula")


_GIZLI_PARAMETRELER = frozenset({
    "token", "access_token", "refresh_token", "id_token", "api_key", "apikey",
    "client_secret", "password", "x_amz_signature", "x_goog_signature",
})


def _gizli_parametre(adres):
    """Kayıtlı kaynak URL'sinin açık sorgu ve parça parametrelerini incele."""
    for kisim in (adres.query, adres.fragment, adres.fragment.partition("?")[2]):
        for ad, deger in parse_qsl(kisim):
            if deger.strip() and ad.strip().casefold().replace("-", "_") in _GIZLI_PARAMETRELER:
                return True
    return False


def finish(d, session=None, onizleme=False):
    summary = export_scan(d, session, closing=True)
    initial = read(d / "plan.json")
    kind = initial["tur"]
    require(kind in TYPES, "Tür hatalı")
    data = read(d / "veri.json")
    report = (d / "rapor.md").read_text(encoding="utf-8-sig")
    require(filled(data["soru"]) and filled(data["ders"]), "Soru veya ders eksik")
    audit = data["denetim"]
    require(set(audit) == set(CHECKS) and all(map(filled, audit.values())), "Denetim eksik")
    claims = {}
    paragraflar = _atif_paragraflari(report)
    for row in data["kanit"]:
        require(all(filled(row.get(k)) for k in FIELDS), "Kanıt alanı eksik")
        key, url = row["id"], row["url"]
        require(re.fullmatch(r"K[1-9][0-9]*", key), "Kimlik hatalı")
        require(claims.setdefault(key, row["iddia"]) == row["iddia"], "Çelişkili kimlik")
        parsed = urlsplit(url)
        require(parsed.scheme in ("https", "http") and parsed.hostname and parsed.username is None
                and not re.search(r"\s", url),
                "URL hatalı")
        require(not _gizli_parametre(parsed),
                f"{key} kaynak bağlantısında gizli parametre olabilir, herkese açık adres kullan")
        require(row["yon"] in ("destek", "karsi", "belirsiz"), "Yön hatalı")
        if initial.get("ikinci_okuma_gerekli"):
            check_reading(row)
        require(any(f"[{key}]" in para and _atif_var(para, url) for para in paragraflar),
                f"{key} ve bağlantısı aynı görünür paragrafta olmalı")
    gorunen = set(re.findall(r"\[(K\d+)\]", "\n".join(paragraflar)))
    require(claims and set(claims) == gorunen, "Kanıt eşleşmedi")
    _rapor_yuzdesi(paragraflar, claims, data["kanit"])
    result = dict(tur=kind, kusur=[k for k in CHECKS if audit[k].strip() != "OK"], araclar=summary)
    if "adaylar" in initial:
        selection = candidates(kind, read(d / "araclar.json"), initial["adaylar"]["alanlar"])
        result["aday_ozeti"] = candidate_snapshot(selection)
    if initial.get("proje_gerekli"):
        result["proje"] = proje_kontrol(d, data.get("proje"), report, onizleme)
    elif onizleme:
        raise ValueError("Önizleme için proje planı gerekli")
    save_result(d / "sonuc.json", result)
    return plan(kind)


# The trusted reader and the release under inspection may be different versions.
RELEASE_FILES = ("AGENTS.md", "YONTEM.md", "TARAMA.md", "v2.5.md",
                 "KONTROL.md", "UDRTYai.py", "UDRTYai-sablon.json")


def release_file(directory, name):
    path = directory / name
    require(not path.is_symlink() and path.is_file(), f"Dosya eksik veya bağlantı: {name}")
    data = path.read_bytes()
    require(data.strip(), f"Boş dosya: {name}")
    return data


def release_snapshot(directory):
    """Read only the fixed inputs. Never load or execute the target program."""
    digest = hashlib.sha256()
    for name in RELEASE_FILES:
        data = release_file(directory, name)
        digest.update(name.encode("utf8") + b"\0" + hashlib.sha256(data).digest())
        if name == "UDRTYai.py":
            versions = re.findall(r'^SURUM = "([0-9]+\.[0-9])"$',
                                  data.decode("utf8").replace("\r\n", "\n"), re.M)
            require(len(versions) == 1, "Program sürümü eksik veya belirsiz")
    return versions[0], digest.hexdigest()


def verify_release(directory):
    """Check consistency of a freshly fetched Drive snapshot, not its origin."""
    log = release_file(directory, "SURUMLER.md")
    history = log.decode("utf8").replace("\r\n", "\n")
    header, sep, first = history.partition("\n## ")
    version, digest = release_snapshot(directory)
    require(sep and first.startswith(version + " · ") and
            re.findall(r"^Güncel sürüm \*\*([0-9]+\.[0-9])\*\*", header, re.M) == [version],
            "Sürüm kaydı ile program uyuşmuyor")
    require(re.findall(r"^Başlatma SHA-256 (.+)$", header, re.M) == [digest],
            "Dosyalar yayımlanmış sürümle uyuşmuyor")
    require(log == release_file(directory, "SURUMLER.md"), "Kontrol sırasında sürüm değişti")
    return version


def replace_text(path, text):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf8", delete=False) as f:
        f.write(text)
    os.replace(f.name, path)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--version", action="version", version=f"UDRTYai {SURUM}")
    sub = cli.add_subparsers(required=True, dest="action")
    current = sub.add_parser("guncel", help="Drive'dan alınmış sürümün dosyalarını denetle")
    current.add_argument("directory", type=Path)
    current.add_argument("--ozet", action="store_true", help="Yayıncı için yalnız dosya özeti üret")
    pilot = sub.add_parser("pilot")
    pilot.add_argument("dosya", type=Path)
    pilot.add_argument("--oturum", type=Path, required=True)
    for name in ("start", "plan"):
        cmd = sub.add_parser(name)
        cmd.add_argument("kind", choices=TYPES)
        if name == "start":
            cmd.add_argument("--oturum", type=Path, required=True)
            cmd.add_argument("--kapsam", type=Path, required=True, help="Bağımsız katkı sunan araçlar")
            cmd.add_argument("--pilot", type=Path, action="append", default=[],
                             help="Her alt görev için ayrı ölçüm dosyası. En iyi sonuçlar kapsama eklenir")
            cmd.add_argument("--derin", action="store_true", default=True, help="İkinci okuma varsayılan")
            cmd.add_argument("--alan", action="append", choices=AREAS, default=[])
    for name in ("finish", "dokum", "hazirlik"):
        cmd = sub.add_parser(name)
        cmd.add_argument("directory", type=Path)
        cmd.add_argument("--oturum", type=Path)
        if name == "finish":
            cmd.add_argument("--onizleme", action="store_true", help="Statik HTML görsellerini 390 ve 1280 px genişlikte denetle")
    args = cli.parse_args()
    try:
        session = read(args.oturum) if getattr(args, "oturum", None) else None
        if args.action == "guncel":
            if args.ozet:
                print("Başlatma SHA-256", release_snapshot(args.directory)[1])
            else:
                print("UDRTYai", verify_release(args.directory), "· sürüm ve dosyalar eşleşti")
        elif args.action == "start":
            scope = research_scope(session, read(args.kapsam), (read(p) for p in args.pilot))
            print(start(args.kind, session, args.alan, scope, args.derin, project=True))
        elif args.action == "pilot":
            log = inventory("pilot", Path.cwd(), session)
            print(json.dumps(compare_pilot(read(args.dosya), log), ensure_ascii=False, indent=2))
        elif args.action == "hazirlik":
            print(json.dumps(hazirlik(args.directory, session), ensure_ascii=False))
        elif args.action == "dokum":
            print(json.dumps(export_scan(args.directory, session), ensure_ascii=False))
        else:
            result = finish(args.directory, session, args.onizleme) if args.action == "finish" else plan(args.kind)
            print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as error:
        cli.error(str(error))
