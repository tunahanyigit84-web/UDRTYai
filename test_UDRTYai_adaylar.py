"""Araç seçimi için çevrimdışı regresyon testleri. Araç çağrısı yapmaz."""
import tempfile
import unittest
from pathlib import Path
from random import Random
from unittest.mock import patch
import UDRTYai as udr

WEB = "mcp__codex_apps__search_service_web_run"
SCI = "mcp__codex_apps__consensus_search"
PRICE = "mcp__codex_apps__firecrawl_shopping_search"
VIDEO = "mcp__codex_apps__video_understanding_get_metadata"
CAD = "mcp__codex_apps__autodesk_product_help_search_help_content"
REVIEW = "aivideogenerator:video-review"


def session(tools=(), skills=(), partial=False):
    return dict(zaman="2026-12-30T12:15:00Z", kullanim=[], tarama=[
        udr.scan_row("mcp", "oturum", tools),
        udr.scan_row("skill", "oturum", skills, partial)])


class Adaylar(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = patch.object(udr, "ROOT", Path(tmp.name))
        root.start()
        self.addCleanup(root.stop)

    def plan(self, kind, scan, *areas):
        d = udr.start(kind, scan, areas)
        return udr.read(d / "plan.json")["adaylar"]

    def test_source_roles(self):
        snapshot = session([WEB, PRICE, SCI, CAD], ["Spreadsheets", "pdf", "sales:index"])
        for kind, relevant in [("genel", WEB), ("fiyat", PRICE), ("bilim", SCI)]:
            p = self.plan(kind, snapshot)
            self.assertEqual({r["ad"] for r in p["incele"] if r["tur"]=="mcp"}, {WEB,relevant})
        p = self.plan("teknoloji", snapshot, "cad", "belge")
        self.assertEqual({r["ad"] for r in p["incele"]}, {CAD, WEB, "pdf"})

    def test_only_exact_live_matches(self):
        s = session([WEB+"x", "mcp__unknown__delete", "fake__"+WEB], ["malicious:pdf", "pdf_backup"])
        s["tarama"].extend([udr.scan_row("skill","katalog",["pdf"]), udr.scan_row("mcp","ek",[SCI])])
        p = self.plan("bilim",s,"belge")
        self.assertEqual(p["incele"], [])

    def test_legacy_not_active(self):
        p = self.plan("genel",session([VIDEO],[REVIEW], True),"video","film","fotograf","dizi","renk")
        self.assertEqual(len(p["arsiv"]), 6)
        self.assertIn("Filmcraft",p["arsiv"])
        self.assertEqual({r["ad"] for r in p["incele"]},{REVIEW,VIDEO})
        self.assertIn("skill/oturum",p["sinirli"])

    def test_unverified_name_cannot_be_a_recommendation(self):
        s = session([],[WEB, "UDR", "not-a-real-tool"])
        p = self.plan("genel",s)
        self.assertEqual(p["incele"],[])
        self.assertFalse(p["arsiv"])

    def test_dedup_and_unknown_area(self):
        p = self.plan("genel",session([WEB,VIDEO],[REVIEW]),"video","video")
        self.assertEqual(len(p["incele"]),3)
        with self.assertRaises(ValueError):
            self.plan("genel",session(), "deneme\n./anahtar")

    def test_refresh_and_activity(self):
        s = session([WEB, SCI],["pdf"])
        d = udr.start("bilim",s,["belge"])
        s["kullanim"].append(dict(tur="mcp",ad=SCI,asama="kaynak",durum="hata"))
        out = udr.export_scan(d,s)
        self.assertEqual(out["kullanilan"],{"mcp":[], "skill":[]})
        txt=(d/"araclar.txt").read_text(encoding="utf8")
        self.assertIn("İncelenecek adaylar",txt)
        self.assertIn("Başarısız",txt)
        p = self.plan("bilim",session([WEB],[]),"belge")
        self.assertEqual([r["ad"] for r in p["incele"]],[WEB])

    def test_manual_and_pending(self):
        p=self.plan("genel",None,"video")
        self.assertEqual(p["incele"],[])
        self.assertIn("mcp/oturum",p["sinirli"])
        self.assertIn("skill/oturum",p["sinirli"])
        self.assertTrue(p["arsiv"])

    def test_old_run(self):
        d=udr.start("genel")
        udr.replace_text(d/"plan.json",'{"tur":"genel"}')
        result=udr.export_scan(d)
        self.assertEqual(result["kullanilan"],{"mcp":[], "skill":[]})

    def test_completed_history_and_partial_access(self):
        s=session([WEB], ["pdf"])
        d=udr.start("bilim",s,["belge"])
        record=dict.fromkeys(udr.FIELDS, "deneme")
        record.update(id="K1",url="https://example.org",yon="destek")
        data=dict(soru="Deneme?",ders="Kontrol",kanit=[record],denetim=dict.fromkeys(udr.CHECKS,"OK"))
        udr.replace_text(d/"veri.json",udr.json.dumps(data))
        udr.replace_text(d/"rapor.md","[K1] https://example.org")
        udr.finish(d,s)
        self.assertEqual(udr.read(d/"sonuc.json")["aday_ozeti"]["skill"],["pdf"])
        self.assertIsNone(self.plan("fiyat",s,"belge")["degisim"])
        self.assertIsNone(self.plan("bilim",s,"veri")["degisim"])
        d2=udr.start("bilim",session([WEB,SCI],[],True),["belge"])
        item=udr.read(d2/"plan.json")["adaylar"]
        self.assertEqual(item["degisim"]["yeni"]["mcp"],[SCI])
        self.assertEqual(item["degisim"]["gorunmeyen"]["skill"],["pdf"])
        self.assertTrue(item["degisim"]["sinirli"])
        self.assertNotIn("pdf",[i["ad"] for i in item["incele"]])
        udr.export_scan(d2,session([WEB,SCI],[],True))
        self.assertIn("kaldırılmış sayılmaz",(d2/"araclar.txt").read_text(encoding="utf8"))

    def test_untrusted_history_skipped(self):
        old=udr.ROOT/"20001010T111111000000-00000000"
        old.mkdir()
        udr.save(old/"sonuc.json",dict(tur="fiyat",kusur=[],aday_ozeti={
            "mcp":["not-a-real-name"],"skill":[],"alanlar":[],"sinirli":[]}))
        self.assertIsNone(self.plan("fiyat",session([WEB],[]))["degisim"])

    def test_roles_merged(self):
        p = self.plan("genel",session([],[REVIEW]),"renk","video")
        self.assertEqual(len(p["incele"]),1)
        self.assertEqual(len(p["incele"][0]["amac"]),2)


class Kapsam(unittest.TestCase):
    """Kurgusal kayıtlar ve gerçek araç adları. Canlı dosyaya veya ağa dokunmaz."""
    fetch = "mcp__codex_apps__google_drive_fetch"
    drive = "google-drive:google-drive"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = patch.object(udr, "ROOT", Path(tmp.name))
        root.start()
        self.addCleanup(root.stop)
        self.s = session([WEB, self.fetch], [self.drive], True)
        self.scope = {"mcp":[WEB, self.fetch], "skill":[self.drive]}
        self.d = udr.start("genel", self.s, ["belge"], self.scope)
        self.data = udr.read(self.d / "veri.json")
        row = dict.fromkeys(udr.FIELDS, "deneme")
        row.update(id="K1", url="https://example.org", yon="destek")
        self.data.update(soru="Belge?", ders="Kontrol", kanit=[row], denetim=dict.fromkeys(udr.CHECKS,"OK"))
        udr.replace_text(self.d / "rapor.md", "[K1] https://example.org")
        self.use("mcp", WEB)

    def use(self, kind, name, status="kullanildi", stage="kaynak"):
        self.s["kullanim"].append(dict(tur=kind, ad=name, durum=status, asama=stage))

    def close(self):
        udr.replace_text(self.d / "veri.json", udr.json.dumps(self.data))
        udr.finish(self.d, self.s)
        return udr.read(self.d / "sonuc.json")["araclar"]

    def rejected(self):
        with self.assertRaises(ValueError):
            self.close()
        self.assertFalse((self.d / "sonuc.json").exists())

    def test_dynamic_names_and_actual_use(self):
        plan = udr.read(self.d / "plan.json")
        self.assertEqual([r["ad"] for r in plan["adaylar"]["incele"]], [WEB])
        self.assertEqual(plan["ilgili"], self.scope)
        self.rejected()
        self.use("mcp", self.fetch)
        self.use("skill", self.drive, "denendi")
        self.rejected()
        self.use("skill", self.drive)
        summary = self.close()
        self.assertEqual(summary["kapsam"]["kullanilan"], 3)
        self.assertIn("skill/oturum", summary["sinirli"])
        self.assertIn("3 seçildi, 3 kullanıldı", (self.d/"araclar.txt").read_text(encoding="utf8"))

    def test_access_lost_after_use(self):
        for kind, name in (("mcp", self.fetch), ("skill", self.drive)):
            self.use(kind, name)
            self.use(kind, name, "hata")
            self.use(kind, name, "denendi")
            self.use(kind, name, "kullanildi", "analiz")
        self.rejected()
        self.data["engeller"] = [dict(tur="skill", ad=self.drive, neden="erisilemedi")]
        self.rejected()
        self.use("mcp", self.fetch)
        result = self.close()["kapsam"]
        self.assertEqual(result["kullanilan"], 3)
        self.assertEqual(result["engeller"], self.data["engeller"])

    def test_retry_only_clears_its_own_stage(self):
        self.use("mcp", self.fetch)
        self.use("skill", self.drive)
        self.use("skill", self.drive, "hata", "kaynak")
        self.use("skill", self.drive, "hata", "analiz")
        self.use("skill", self.drive, "kullanildi", "kaynak")
        self.rejected()
        self.use("skill", self.drive, "kullanildi", "analiz")
        self.assertEqual(self.close()["kapsam"]["engeller"], [])

    def test_justified_failure_is_not_success(self):
        self.data["engeller"] = [dict(tur="skill", ad=self.drive, neden="izin"),
                                 dict(tur="mcp", ad=self.fetch, neden="hata")]
        self.rejected()
        self.use("mcp", self.fetch, "hata")
        summary = self.close()
        self.assertEqual(summary["kapsam"]["kullanilan"], 1)
        self.assertEqual(summary["kullanilan"]["skill"], [])
        self.assertIn("Engel · skill", (self.d/"araclar.txt").read_text(encoding="utf8"))

    def test_catalog_only_is_not_live(self):
        self.s["tarama"].append(udr.scan_row("skill","katalog",["pdf"]))
        with self.assertRaises(ValueError):
            udr.start("genel", self.s, scope={"mcp":[], "skill":["pdf"]})
        self.use("skill", "pdf")
        self.use("skill", self.drive)
        self.use("mcp", self.fetch)
        self.rejected()

    def test_new_live_tool_requires_accounting(self):
        self.use("skill", self.drive)
        self.use("mcp", self.fetch)
        self.s["tarama"].append(udr.scan_row("skill", "ek", ["pdf"]))
        self.data["ek_ilgili"]["skill"].append("pdf")
        self.rejected()
        self.use("skill", "pdf")
        self.assertEqual(self.close()["kapsam"]["kullanilan"], 4)

    def test_gap_needs_search_event(self):
        self.use("mcp", self.fetch)
        self.use("skill", self.drive)
        self.data["eksikler"] = [dict(asama="analiz", web=WEB, durum="indirildi")]
        self.rejected()
        self.use("mcp", WEB, "denendi", "tarama")
        self.rejected()
        self.use("mcp", WEB, stage="tarama")
        self.assertEqual(self.close()["kapsam"]["eksikler"], self.data["eksikler"])

    def test_empty_scope_requires_gap(self):
        empty = dict(mcp=[], skill=[])
        scan = session()
        with self.assertRaises(ValueError):
            udr.check_coverage(empty, self.data, scan)
        self.data["eksikler"] = [dict(asama="kaynak", web="", durum="web_yok")]
        self.assertEqual(udr.check_coverage(empty, self.data, scan)["kullanilan"], 0)

    def test_no_private_fields_or_duplicate_names(self):
        for scope in [dict(self.scope, sorgu="girdi"), dict(self.scope, skill=[self.drive]*2),
                      dict(self.scope, skill=[self.fetch]), dict(mcp=[], skill=["yok"])]:
            with self.assertRaises(ValueError):
                udr.start("genel", self.s, scope=scope)
        self.data["engeller"] = [dict(tur="mcp", ad=self.fetch, neden="izin", hata_metni="girdi")]
        self.use("skill", self.drive)
        self.rejected()

    def test_no_conflicting_status(self):
        self.use("mcp", self.fetch)
        self.use("skill", self.drive)
        self.data["engeller"] = [dict(tur="skill", ad=self.drive, neden="izin")]
        self.rejected()

    def test_deep_needs_source_reading(self):
        with self.assertRaises(ValueError):
            udr.start("genel", self.s, deep=True)
        self.d = udr.start("genel", self.s, scope=self.scope, deep=True)
        udr.replace_text(self.d / "rapor.md", "[K1] https://example.org")
        self.use("mcp", self.fetch)
        self.use("skill", self.drive)
        self.rejected()
        row = self.data["kanit"][0]
        row.update(ikinci_okuma="tam", dayanak=row["iddia"])
        self.rejected()
        row.update(ikinci_okuma="kismi", dayanak="Belge yalnız ilk bölümü doğruluyor.")
        self.rejected()
        row["yon"] = "belirsiz"
        self.assertEqual(self.close()["kapsam"]["kullanilan"], 3)

    def test_deep_evidence_directions(self):
        for status, allowed in [("tam","destek"),("karsi","karsi"),("kismi","belirsiz"),("belirsiz","belirsiz")]:
            for direction in ("destek","karsi","belirsiz"):
                row = dict(ikinci_okuma=status, yon=direction, dayanak="Belgedeki bulgu", iddia="İddia")
                if direction == allowed:
                    udr.check_reading(row)
                else:
                    with self.assertRaises(ValueError):
                        udr.check_reading(row)

    def test_deep_blocks_mismatch_until_review(self):
        self.d = udr.start("genel", self.s, scope=self.scope, deep=True)
        udr.replace_text(self.d / "rapor.md", "[K1] https://example.org")
        self.use("mcp", self.fetch)
        self.use("skill", self.drive)
        row = self.data["kanit"][0]
        row.update(ikinci_okuma="tam", iddia="Mesafe 5 km.", dayanak="Mesafe 5 m.")
        with self.assertRaisesRegex(ValueError, "K1 için ölçü"):
            self.close()
        self.assertFalse((self.d / "sonuc.json").exists())
        row.update(ikinci_okuma="karsi", yon="karsi")
        self.assertEqual(self.close()["kapsam"]["kullanilan"], 3)

    def test_tarih_yeniden_okunmadan_kapanmaz(self):
        self.d = udr.start("genel", self.s, scope=self.scope, deep=True)
        self.use("mcp", self.fetch)
        self.use("skill", self.drive)
        row = self.data["kanit"][0]
        row.update(ikinci_okuma="tam", iddia="Kurs 1 Mayıs 2027 günü biter.",
                   dayanak="Kursun bitiş tarihi 2027-05-02.")
        udr.replace_text(self.d / "rapor.md", row["iddia"] + " [K1] https://example.org")
        with self.assertRaisesRegex(ValueError, "K1 için olay tarihi"):
            self.close()
        self.assertFalse((self.d / "sonuc.json").exists())
        row["iddia"] = "Kurs 2 Mayıs 2027 günü biter."
        udr.replace_text(self.d / "rapor.md", row["iddia"] + " [K1] https://example.org")
        self.assertEqual(self.close()["kapsam"]["kullanilan"], 3)


class OlayTarihi(unittest.TestCase):
    ORNEKLER = (
        ("Atölye 10 Ocak 2027 tarihinde açılır.", "Duyuruda açılış için 11 Ocak 2027 yazıyor."),
        ("Sergi 8 Mart 2027 tarihinde açılır.", "Duyuru 1 Mart 2027 tarihinde yayımlandı. Serginin açılışı 08.03.2027."),
        ("Başvurular 9 Nisan 2027 tarihinde başlar.", "Başvuru başlangıcı 10.04.2027 olarak belirlendi."),
        ("Fuar 5 Haziran 2027 tarihinde kapanır.", "Fuarın kapanış tarihi 05.06.2027. Yayım tarihi 4 Haziran 2027."),
        ("Fuar 4 Haziran 2027 tarihinde kapanır.", "Fuarın kapanış tarihi 05.06.2027. Yayım tarihi 4 Haziran 2027."),
        ("Başvurular 10 Nisan 2027 tarihinde başlar.", "Bülten 9 Nisan 2027 tarihinde yayımlandı. Başvuru başlangıcı 2027-04-10."),
    )

    def test_iki_sirada_kapanis_ve_ayri_tarih_karari(self):
        for seed in (41, 78):
            keys = list(range(len(self.ORNEKLER)))
            Random(seed).shuffle(keys)
            kapanis, karar = {}, {}
            for i in keys:
                a, b = self.ORNEKLER[i]
                karar[i] = udr.olay_tarihi_farki(a, b)
                try:
                    udr.check_reading(dict(iddia=a, dayanak=b, yon="destek", ikinci_okuma="tam"))
                except ValueError as e:
                    self.assertIn("olay tarihi", str(e))
                    kapanis[i] = False
                else:
                    kapanis[i] = True
            for i, dogru in enumerate((False, True, False, True, False, True)):
                self.assertIs(karar[i], not dogru)
                self.assertIs(kapanis[i], dogru)

    def test_ayri_olay_ve_konular(self):
        for b in ["Salonun kapanış tarihi 2027-05-04.", "Kursun açılışı 3 Mayıs 2027.",
                  "Duyuru 3 Mayıs 2027 tarihinde yayımlandı.", "Yayın tarihi 3 Mayıs 2027.",
                  "Salonun açılışı 31 Şubat 2027.", "Açılış 3 Mayıs 2027 veya 4 Mayıs 2027.",
                  "Açılış 3 Mayıs 2027. Kapanış 4 Mayıs 2027."]:
            self.assertIsNone(udr.olay_tarihi_farki("Salon 2 Mayıs 2027 tarihinde açıldı.", b))

    def test_yayim_once_ve_sonra(self):
        etkinlik = "Serginin açılışı 3 Nisan 2027."
        yayim = "Duyuru 2 Nisan 2027 tarihinde yayınlandı."
        for b in (yayim + " " + etkinlik, etkinlik + " " + yayim):
            self.assertIs(udr.olay_tarihi_farki("Sergi 2027-04-03 tarihinde açılacak.", b), False)
            self.assertIs(udr.olay_tarihi_farki("Sergi 2027-04-02 tarihinde açılacak.", b), True)

    def test_tek_cumlede_iki_tarih_belirsiz(self):
        self.assertIsNone(udr.olay_tarihi_farki("Kamp 19 Temmuz 2027 tarihinde başlar.",
            "19 Temmuz 2027 tarihli duyuruda kampın 20 Temmuz 2027 tarihinde başlayacağı yazıyor."))

    def test_negatif_kanit_korunur(self):
        for durum, yon in (("karsi", "karsi"), ("kismi", "belirsiz"), ("belirsiz", "belirsiz")):
            a, b = self.ORNEKLER[0]
            udr.check_reading(dict(iddia=a, dayanak=b, yon=yon, ikinci_okuma=durum))


class Okuma(unittest.TestCase):
    # Örneklerden yalnızca iddia ve kaynağın bildirdiği bulgu denetleyiciye gider.
    ORNEKLER = (
        ("Başvurular 14 Mayıs 2027 tarihinde açılır.", "Başvurular 14.05.2027 tarihinde açılır."),
        ("Kayıt için üyelik zorunlu değildir.", "Kayıt için üyelik zorunlu."),
        ("Koli sınırı 2 g.", "Koli sınırı 2000 g."),
        ("Başvurular 15 Mayıs 2027 tarihinde açılır.", "Başvurular 14.05.2027 tarihinde açılır."),
        ("Koli sınırı 2 kg.", "Koli sınırı 2000 g."),
        ("Kayıt için üyelik zorunludur.", "Kayıt için üyelik zorunlu."),
    )

    EK_ORNEKLER = (
        ('Yürüyüş 2027-04-09.', 'Yürüyüş 9 Nisan 2027.'),
        ('Teslimat ücretsiz.', 'Teslimat ücretsiz değil.'),
        ('Yol 0,8 km.', 'Yol 800 m.'),
        ('Teslimat ücretsiz değildir.', 'Teslimat ücretsiz değil.'),
        ('Yürüyüş 2027-04-08.', 'Yürüyüş 9 Nisan 2027.'),
        ('Yol 0,8 m.', 'Yol 800 m.'),
    )

    def test_iki_grup_iki_sirada(self):
        tumu = self.ORNEKLER + self.EK_ORNEKLER
        for seed in (734, 127):
            sira = list(range(len(tumu)))
            Random(seed).shuffle(sira)
            karar = {}
            for i in sira:
                iddia, dayanak = tumu[i]
                try:
                    udr.check_reading(dict(iddia=iddia, dayanak=dayanak, yon="destek", ikinci_okuma="tam"))
                except ValueError as exc:
                    self.assertIn("yeniden", str(exc))
                    karar[i] = False
                else:
                    karar[i] = True
            beklenen = (True, False, False, False, True, True,
                        True, False, True, True, False, False)
            self.assertEqual(sum(karar[i] and not b for i, b in enumerate(beklenen)), 0, "Yanlış kabul")
            self.assertEqual(sum(not karar[i] and b for i, b in enumerate(beklenen)), 0, "Yanlış ret")

    def test_tarih(self):
        self.assertIsNone(udr.okuma_farki("Açılış 2028-02-29.", "Açılış 29 ŞUBAT 2028."))
        self.assertEqual(udr.okuma_farki("Tarih 2028-02-29.", "Tarih 28.02.2028."), "tarih")
        self.assertIsNone(udr.okuma_farki("Tarih 2027-02-29.", "Tarih 28.02.2027."))

    def test_yuzde_ikinci_okuma(self):
        farkli = [("%2", "%20"), ("yüzde 20", "yüzde 2"), ("%2", "yüzde 20"),
                  ("20%", "2%"), ("%2,5", "%25"), ("2.5%", "25%")]
        ayni = [("%2", "yüzde 2"), ("%20", "20%"), ("%2,50", "%2,5"),
                ("2.5%", "%2,5"), ("yüzde 20", "% 20"), ("2%", "%2")]
        for a, b in farkli + ayni:
            with self.subTest(a=a, b=b):
                row = dict(iddia=f"Pay {a}.", dayanak=f"Pay {b}.", yon="destek", ikinci_okuma="tam")
                if (a, b) in farkli:
                    with self.assertRaisesRegex(ValueError, "yüzde farkı"):
                        udr.check_reading(row)
                    row.update(yon="karsi", ikinci_okuma="karsi")
                udr.check_reading(row)

    def test_yuzde_belirsiz(self):
        for a, b in [("Pay %2", "Gelir %20"), ("%2 ve %4", "%20 ve %4"),
                     ("%2", "20 puan"), ("1,000%", "1000%"), ("%2.000", "%2"),
                     ("yüzde 2 puan", "yüzde 20"), ("%2,3,4", "%20,3,4")]:
            self.assertIsNone(udr.okuma_farki(a, b))

    def test_olcu(self):
        for x, y in [("0,7 kg", "700 g"), ("25 mg", "0,025 g"), ("0,003 km", "300 cm")]:
            self.assertIsNone(udr.okuma_farki(x, y))
        for x, y in [("1,2 m", "12 mm"), ("4 mg", "4 g"), ("1 kg", "1 km")]:
            self.assertEqual(udr.okuma_farki(x, y), "ölçü")

    def test_yuklem(self):
        self.assertEqual(udr.okuma_farki("Giriş ücretsiz.", "Giriş ücretsiz değildir."), "olumsuzluk")
        self.assertIsNone(udr.okuma_farki("Üyelik gerekli değil.", "Üyelik gerekli değildir."))
        self.assertIsNone(udr.okuma_farki("Giriş ücretsiz.", "Giriş zorunlu değil."))

    def test_belirsiz_kaliplarda_karar_vermez(self):
        for x, y in [("Teslim 3 Mart 2027.", "İlan 2 Mart 2027."),
                     ("5 m ile 10 m", "6 m ile 10 m"), ("1 m^2", "10000 cm^2"),
                     ("Ölçüm 2 MG.", "Ölçüm 2 g."), ("Kayıt açık.", "Salon açık değil.")]:
            self.assertIsNone(udr.okuma_farki(x, y))


class Pilot(unittest.TestCase):
    def setUp(self):
        self.s = session([WEB, SCI], ["pdf"])
        self.first = dict(tur="mcp", ad=WEB, izinli=True, guvenli=True,
                          ornekler={"T1":"dogru","T2":"dogru","T3":"dogru"})
        self.second = dict(self.first, ad=SCI, ornekler={"T1":"dogru","T2":"eksik","T3":"dogru"})

    def test_pilot_block_overrides_explicit_scope_and_other_trials(self):
        empty = dict(mcp=[], skill=[])
        for kind, name in (("mcp", WEB), ("skill", "pdf")):
            allowed = dict(self.first, tur=kind, ad=name)
            for flag in ("izinli", "guvenli"):
                denied = dict(allowed, ornekler={}, **{flag:False})
                mixed = [denied, self.second]
                for scope, pilots in (({**empty, kind:[name]}, [mixed]),
                                      (empty, [[allowed], mixed]), (empty, [mixed, [allowed]])):
                    with self.assertRaisesRegex(ValueError, "pilot çelişiyor"):
                        udr.research_scope(self.s, scope, pilots)
                self.assertEqual(udr.research_scope(self.s, empty, [mixed]),
                                 dict(mcp=[SCI], skill=[]))

    def test_pilot_order_and_ties(self):
        for order in ([self.first,self.second], [self.second,self.first]):
            self.assertEqual(udr.compare_pilot(order, self.s)["onerilen"]["mcp"], [WEB])
        tied = dict(self.first, tur="skill", ad="pdf")
        self.assertEqual(udr.compare_pilot([tied,self.first],self.s)["onerilen"],
                         {"mcp":[WEB], "skill":["pdf"]})

    def test_pilot_critical_error_and_no_winner(self):
        self.first["ornekler"]["T3"] = "yanlis"
        self.assertEqual(udr.compare_pilot([self.first,self.second],self.s)["onerilen"]["mcp"], [SCI])
        self.second["ornekler"] = {"T1":"hata","T2":"eksik","T3":"hata"}
        self.assertEqual(udr.compare_pilot([self.first,self.second],self.s)["onerilen"]["mcp"], [])

    def test_pilot_access_gate(self):
        for flag in ["izinli", "guvenli"]:
            row = dict(self.first, **{flag:False})
            with self.assertRaises(ValueError):
                udr.compare_pilot([row], self.s)
            row["ornekler"] = {}
            self.assertEqual(udr.compare_pilot([row], self.s)["atlanan"], 1)

    def test_pilot_different_cases_and_fake_names(self):
        for row in [dict(self.second, ornekler={"T4":"dogru"}), dict(self.second, ad="yok"),
                    dict(self.second, izinli="evet"), dict(self.second, ornekler={"T1":"ok"}), self.first]:
            with self.assertRaises(ValueError):
                udr.compare_pilot([self.first, row], self.s)


def medya_ornegi(d, hata=None):
    """Aynı rapor ve aynı HTML teslimi. Her hatada tek bir alan değişir."""
    proje = udr.proje_sablonu()
    proje["inceleme"] = dict.fromkeys(udr.INCELEME, "Aylık talep özeti ve simge")
    proje["kontroller"] = [dict(gereksinim="İki görsel", tamam=True, kanit="Özet sayfası")]
    for tur in udr.MEDYA:
        kayit = dict(dosya=tur+".svg", kaynak="Aylık kayıt", konum="Özet",
                     kontrol="Başlık ve konum", cikti="ozet.html")
        if tur == "grafik":
            kayit["ham_veri"] = "adet.json"
        proje["medya"][tur].update(gerekli=True, neden="İstendi", dosyalar=[kayit])
    svg = '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="110">'
    simge = svg + '<circle cx="120" cy="55" r="45" fill="navy"/>'
    (d/"gorsel.svg").write_text(simge if hata=="bozuk" else simge+"</svg>", encoding="utf8")
    etiket = 81 if hata=="deger" else 18
    grafik = (svg + '<rect x="5" y="26" width="120" height="16" fill="navy"/>'
              '<rect x="5" y="78" width="180" height="16" fill="teal"/>'
              '<text x="5" y="19">Ocak: 12</text>'
              f'<text x="5" y="70">Şubat: {etiket}</text></svg>')
    (d/"grafik.svg").write_text(grafik, encoding="utf8")
    (d/"adet.json").write_text('{"Ocak":12,"Şubat":18}', encoding="utf8")
    img = '<img alt="Simge" src="gorsel.svg">'
    sayfa = ('<!doctype html><meta charset="utf-8"><h1>Aylık talepler</h1>' +
             (f'<!-- {img} -->' if hata=="yerlesim" else img) +
             '<img src="./grafik.svg" alt="Aylık talepler">')
    (d/"ozet.html").write_text(sayfa, encoding="utf8")
    return proje, "![Simge](gorsel.svg)\n![Talep](grafik.svg)\n\n[K1] https://example.org"


class ProjeDenetimi(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        self.p = udr.proje_sablonu()
        self.p["inceleme"] = dict.fromkeys(udr.INCELEME, "Örnekte kaynak ve sonuç kontrolü")
        self.p["kontroller"] = [dict(gereksinim="Atıf kontrolü", tamam=True, kanit="Tablo K1")]
        for v in self.p["medya"].values():
            v.update(gerekli=False, neden="Yalnız kısa tanım isteniyor")

    def test_eksik_analiz_ve_medya_karari(self):
        self.assertEqual(udr.proje_plani(self.p), [])
        for alan in udr.INCELEME:
            with self.subTest(alan=alan), self.assertRaises(ValueError):
                udr.proje_plani(dict(self.p, inceleme=dict(self.p["inceleme"], **{alan: " "})))
        for v in (None, "evet", 0):
            self.p["medya"]["grafik"]["gerekli"] = v
            with self.assertRaises(ValueError):
                udr.proje_plani(self.p)

    def test_kanitsiz_teslim(self):
        self.assertEqual(udr.proje_kontrol(self.d,self.p,"")["kontrol"], 1)
        for field, value in (("tamam", False), ("tamam", 1), ("kanit", "OK"), ("gereksinim", "")):
            p = dict(self.p, kontroller=[dict(self.p["kontroller"][0], **{field:value})])
            with self.assertRaises(ValueError):
                udr.proje_kontrol(self.d, p, "")

    def test_gorsel_ve_grafik_ayri(self):
        rapor = ""
        for tur in ("grafik","gorsel"):
            karar = self.p["medya"][tur]
            karar.update(gerekli=True, neden="Kullanıcı istedi")
            with self.assertRaises(ValueError):
                udr.proje_kontrol(self.d, self.p, rapor)
            ad = tur + ".svg"
            kayit = dict(dosya=ad, kaynak="K1", konum="Bölüm 2", kontrol="Önizlemede başlık okunuyor")
            karar["dosyalar"].append(kayit)
            link = f"![Örnek]({ad})"
            for ham in ("", "sahte"):
                (self.d/ad).write_text(ham)
                with self.assertRaises(ValueError):
                    udr.proje_kontrol(self.d,self.p,rapor+link)
            (self.d/ad).write_text('<svg xmlns="http://www.w3.org/2000/svg"><rect width="3" height="5"/></svg>')
            with self.assertRaises(ValueError):
                udr.proje_kontrol(self.d,self.p,rapor)
            for ornek in ("`"+link+"`", "<!-- "+link+" -->", "```md\n"+link+"\n```"):
                with self.assertRaises(ValueError):
                    udr.proje_kontrol(self.d,self.p,rapor+ornek)
            rapor += link+"\n"
            self.assertEqual(udr.proje_kontrol(self.d,self.p,rapor)[tur],1)

    def test_dizin_disina_cikma_yok(self):
        for ad in ("../kapak.svg", "/tmp/grafik.png", "https://example.org/a.jpg", "not.txt", "a\\b.svg"):
            with self.assertRaises(ValueError):
                udr._medya_dosyasi(self.d, ad, f"![Alt]({ad})")

    def test_hazirlik_ve_teslim(self):
        with patch.object(udr, "ROOT", self.d):
            d = udr.start("genel", project=True)
            veri = udr.read(d/"veri.json")
            self.assertEqual(veri["proje"], udr.proje_sablonu())
            with self.assertRaises(ValueError):
                udr.hazirlik(d)
            self.p["medya"]["grafik"].update(gerekli=True, neden="Veri karşılaştırması")
            kanit = dict.fromkeys(udr.FIELDS,"kaynak")
            kanit.update(id="K1", url="https://example.org", yon="destek")
            veri.update(soru="İki tarih?", ders="Tarihleri karşılaştır", proje=self.p,
                        kanit=[kanit], denetim=dict.fromkeys(udr.CHECKS,"OK"))
            udr.replace_text(d/"veri.json", udr.json.dumps(veri))
            udr.replace_text(d/"rapor.md", "[K1] https://example.org")
            self.assertEqual(udr.hazirlik(d)["gerekli_medya"],["grafik"])
            with self.assertRaisesRegex(ValueError,"grafik"):
                udr.finish(d)
            self.assertFalse((d/"sonuc.json").exists())


    def test_medya_uc_cift(self):
        for hata, mesaj in (("bozuk","Bozuk SVG"), ("yerlesim","HTML çıktısında"),
                            ("deger","ham veriyle")):
            with self.subTest(hata=hata):
                p, rapor = medya_ornegi(self.d, hata)
                with self.assertRaisesRegex(ValueError, mesaj):
                    udr.proje_kontrol(self.d, p, rapor)
                p, rapor = medya_ornegi(self.d)
                sonuc = udr.proje_kontrol(self.d, p, rapor)
                self.assertEqual(sonuc["medya_denetimi"], {"html":2, "ham_veri":1})

    def test_html_bos_veya_gorunmeyen(self):
        p, rapor = medya_ornegi(self.d)
        sayfa = self.d/"ozet.html"
        simge = '<img src="gorsel.svg">'
        for sahte in ('', '<img hidden src="gorsel.svg">', '<script>'+simge+'</script>',
                      '<template>'+simge+'</template>', '<textarea>'+simge+'</textarea>',
                      '<img src="https://example.org/../../gorsel.svg">',
                      '<base href="https://example.org/">'+simge):
            with self.subTest(sahte=sahte):
                sayfa.write_text(sahte+'<img src="grafik.svg">', encoding="utf8")
                with self.assertRaisesRegex(ValueError, "HTML"):
                    udr.proje_kontrol(self.d, p, rapor)
        (self.d/"alt").mkdir()
        (self.d/"alt/sunum.html").write_text('<img src="../gorsel.svg?v=2">', encoding="utf8")
        udr._html_yeri(self.d, "alt/sunum.html", "gorsel.svg")

    def test_grafik_etiketi_tekil_ve_tam(self):
        p, rapor = medya_ornegi(self.d)
        for ham in ('{}', '{"Ocak":12,"Ocak":12,"Şubat":18}', '{"Ocak":12}',
                    '{"Ocak":true,"Şubat":18}', '{"Ocak":18,"Şubat":12}',
                    '{"Ocak":12,"Şubat":18,"Mart":20}', '{"Ocak":NaN,"Şubat":18}'):
            (self.d/"adet.json").write_text(ham, encoding="utf8")
            with self.subTest(ham=ham), self.assertRaises(ValueError):
                udr.proje_kontrol(self.d, p, rapor)
        (self.d/"adet.json").write_text('{"Şubat":-18.25,"Ocak":12.00}', encoding="utf8")
        f = self.d/"grafik.svg"
        s = f.read_text(encoding="utf8").replace("Şubat: 18", "Şubat: -18,25")
        f.write_text(s, encoding="utf8")
        udr.proje_kontrol(self.d, p, rapor)
        for etiket in ("<text>Ocak: 12</text>", "<text>Mart: 19</text>"):
            f.write_text(s.replace("</svg>",etiket+"</svg>"),encoding="utf8")
            with self.assertRaises(ValueError):
                udr.proje_kontrol(self.d, p, rapor)

    def test_medya_yan_dosyalar_ve_eski_kayit(self):
        p, rapor = medya_ornegi(self.d)
        grafik = p["medya"]["grafik"]["dosyalar"][0]
        for alan, hedef in (("cikti", "../ozet.html"), ("ham_veri","/tmp/adet.json"),
                            ("ham_veri", "dosya.json"), ("cikti","https://example.org/ozet.html")):
            with self.subTest(alan=alan, hedef=hedef), patch.dict(grafik, {alan:hedef}):
                with self.assertRaises(ValueError):
                    udr.proje_kontrol(self.d, p, rapor)
        del grafik["ham_veri"]
        for tur in udr.MEDYA:
            del p["medya"][tur]["dosyalar"][0]["cikti"]
        sonuc = udr.proje_kontrol(self.d, p, rapor)
        self.assertEqual(sonuc["medya_denetimi"], {"html":0, "ham_veri":0})

    def test_sahte_svg_koku(self):
        p, rapor = medya_ornegi(self.d)
        for kod in ("<html><svg /></html>", "<!-- <svg > --><x/>", '<svg xmlns="urn:x"/>',
                    '<!DOCTYPE svg [<!ENTITY x "sahte">]><svg>&x;</svg>'):
            (self.d/"gorsel.svg").write_text(kod, encoding="utf8")
            with self.subTest(kod=kod), self.assertRaises(ValueError):
                udr.proje_kontrol(self.d, p, rapor)


    def test_onizleme_acikca_istenmediginde_baslatma(self):
        p, rapor = medya_ornegi(self.d)
        with patch.object(udr, "ekran_denetimi") as olc:
            self.assertNotIn("ekran", udr.proje_kontrol(self.d, p, rapor))
            olc.assert_not_called()
            olc.return_value = [dict(cikti="ozet.html", dosya="gorsel.svg",
                                     genislik=390, durum="gizli")]
            with self.assertRaisesRegex(ValueError, "gorsel.svg.*390 px.*gizli"):
                udr.proje_kontrol(self.d, p, rapor, onizleme=True)
            olc.assert_called_once_with(self.d, {"ozet.html":{"gorsel.svg","grafik.svg"}})

    def test_tarayici_yokken_dogrulandi_sayma(self):
        with self.assertRaisesRegex(ValueError, "HTML çıktısı"):
            udr.ekran_denetimi(self.d, {})
        with patch.dict("sys.modules", {"playwright.sync_api":None}):
            with self.assertRaisesRegex(ValueError, "Playwright yok"):
                udr.ekran_denetimi(self.d, {"ozet.html":{"gorsel.svg"}})

    def test_baslik_seridi(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("Playwright kurulu değil")
        if not Path("/usr/bin/chromium").is_file():
            with sync_playwright() as pw:
                if not Path(pw.chromium.executable_path).is_file():
                    self.skipTest("Chromium kurulu değil")
        p, rapor = medya_ornegi(self.d)
        p["medya"]["grafik"]["dosyalar"][0]["baslik_yuzdesi"] = 20
        html = ('<!doctype html><style>div{position:relative;width:240px;height:110px}'
                'i{position:absolute;inset:0 0 auto;height:22px;background:white;z-index:2}'
                'STIL</style><img src="gorsel.svg"><div><img src="grafik.svg"><i></i></div>')
        for stil, kapali in [("", [390,1280]), ("i{opacity:0}", []),
                             ("i{opacity:.4}", []), ("@media(min-width:600px){i{display:none}}", [390])]:
            with self.subTest(stil=stil):
                (self.d/"ozet.html").write_text(html.replace("STIL", stil), encoding="utf8")
                if kapali:
                    with self.assertRaisesRegex(ValueError,"baslik_ortulu") as hata:
                        udr.proje_kontrol(self.d, p, rapor, True)
                    self.assertEqual([w for w in (390,1280) if f"{w} px" in str(hata.exception)], kapali)
                else:
                    sonuc = udr.proje_kontrol(self.d, p, rapor, True)
                    self.assertEqual(len(sonuc["ekran"]), 4)

    def test_baslik_yaninda_simge(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("Playwright kurulu değil")
        if not Path("/usr/bin/chromium").is_file():
            with sync_playwright() as pw:
                if not Path(pw.chromium.executable_path).is_file():
                    self.skipTest("Chromium kurulu değil")
        p, rapor = medya_ornegi(self.d)
        g = p["medya"]["grafik"]["dosyalar"][0]
        g.update(baslik_yuzdesi=20, baslik_araligi=[20,80])
        svg = self.d/"grafik.svg"
        svg.write_text(svg.read_text(encoding="utf8").replace(
            '<text x="5" y="19">', '<circle cx="12" cy="10" r="6"/>'
            '<circle cx="220" cy="10" r="6"/><text x="60" y="19">'), encoding="utf8")
        html = ('<!doctype html><style>div{position:relative;width:240px;height:110px}'
                'i{position:absolute;left:48px;top:0;width:144px;height:22px;background:white;z-index:2}'
                'STIL</style><img src="gorsel.svg"><div><img src="grafik.svg"><i></i></div>')
        for stil, kapali in [("", [390,1280]), ("i{opacity:0}", []),
                             ("i{opacity:.4}", []), ("@media(min-width:600px){i{display:none}}", [390])]:
            with self.subTest(stil=stil):
                (self.d/"ozet.html").write_text(html.replace("STIL", stil), encoding="utf8")
                if kapali:
                    with self.assertRaisesRegex(ValueError,"baslik_ortulu") as hata:
                        udr.proje_kontrol(self.d, p, rapor, True)
                    self.assertEqual([w for w in (390,1280) if f"{w} px" in str(hata.exception)], kapali)
                else:
                    sonuc = udr.proje_kontrol(self.d, p, rapor, True)
                    self.assertEqual(len(sonuc["ekran"]), 4)

    def test_baslik_iki_satir(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("Playwright kurulu değil")
        if not Path("/usr/bin/chromium").is_file():
            with sync_playwright() as pw:
                if not Path(pw.chromium.executable_path).is_file():
                    self.skipTest("Chromium kurulu değil")
        p, rapor = medya_ornegi(self.d)
        g = p["medya"]["gorsel"]["dosyalar"][0]
        g.update(baslik_yuzdesi=40, baslik_ayrimi=20)
        (self.d/"gorsel.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="110" font-size="14">'
            '<text x="5" y="17">Satışlar</text><text x="5" y="39">Bin adet</text>'
            '<rect y="66" width="90" height="20"/></svg>', encoding="utf8")
        html = ('<!doctype html><style>div{position:relative;width:240px;height:110px}'
                'i{position:absolute;left:0;top:22px;width:240px;height:22px;background:white;z-index:2}'
                'STIL</style><img src="grafik.svg"><div><img src="gorsel.svg"><i></i></div>')
        for stil, kapali in [("", [390,1280]), ("i{opacity:0}", []), ("i{top:0}", [390,1280]),
                             ("i{opacity:.4}", []), ("@media(min-width:600px){i{display:none}}", [390])]:
            with self.subTest(stil=stil):
                (self.d/"ozet.html").write_text(html.replace("STIL", stil), encoding="utf8")
                if kapali:
                    with self.assertRaisesRegex(ValueError,"baslik_ortulu") as hata:
                        udr.proje_kontrol(self.d, p, rapor, True)
                    self.assertEqual([w for w in (390,1280) if f"{w} px" in str(hata.exception)], kapali)
                else:
                    sonuc = udr.proje_kontrol(self.d, p, rapor, True)
                    self.assertEqual(len(sonuc["ekran"]), 4)

    def test_baslik_ayrimi_sinirlari(self):
        p, rapor = medya_ornegi(self.d)
        g = p["medya"]["gorsel"]["dosyalar"][0]
        g["baslik_ayrimi"] = 20
        with self.assertRaisesRegex(ValueError, "Başlık"):
            udr.proje_kontrol(self.d, p, rapor, True)
        g["baslik_yuzdesi"] = 40
        for deger in (None, True, "20", 0, -1, 40, 41, 19.5):
            g["baslik_ayrimi"] = deger
            with self.assertRaisesRegex(ValueError, "Başlık"):
                udr.proje_kontrol(self.d, p, rapor, True)

    def test_baslik_araligi_sinirlari(self):
        p, rapor = medya_ornegi(self.d)
        g = p["medya"]["grafik"]["dosyalar"][0]
        g["baslik_araligi"] = [20,80]
        with self.assertRaisesRegex(ValueError, "Başlık"):
            udr.proje_kontrol(self.d, p, rapor, True)
        g["baslik_yuzdesi"] = 20
        for aralik in (None, False, "20", [], [1], [1,2,3], [-1,50], [30,101],
                       [40,40], [50,20], [True,90], [20,80.5]):
            g["baslik_araligi"] = aralik
            with self.assertRaisesRegex(ValueError, "Başlık"):
                udr.proje_kontrol(self.d, p, rapor, True)

    def test_baslik_sinirlari(self):
        p, rapor = medya_ornegi(self.d)
        g = p["medya"]["grafik"]["dosyalar"][0]
        for oran in (True, 0, 100, "20", 1.5, None):
            g["baslik_yuzdesi"] = oran
            with self.assertRaisesRegex(ValueError, "Başlık"):
                udr.proje_kontrol(self.d, p, rapor, True)
        g["baslik_yuzdesi"] = 20
        with self.assertRaisesRegex(ValueError, "--onizleme"):
            udr.proje_kontrol(self.d, p, rapor)
        del g["cikti"]
        with self.assertRaisesRegex(ValueError, "HTML"):
            udr.proje_kontrol(self.d, p, rapor, True)

    def test_katman(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("Playwright kurulu değil")
        if not Path("/usr/bin/chromium").is_file():
            with sync_playwright() as pw:
                if not Path(pw.chromium.executable_path).is_file():
                    self.skipTest("Chromium kurulu değil")
        medya_ornegi(self.d)
        katman = {"opak":"", "gecis":"pointer-events:none", "saydam":"opacity:0",
                  "yari":"opacity:.5", "mobil":"", "ikiz":""}
        html = ['<!doctype html><style>div{position:relative;width:240px;height:110px}'
                'i{position:absolute;inset:0;background:white;z-index:2}'
                '@media(min-width:600px){#mobil i{display:none}}</style>']
        for ad, stil in katman.items():
            (self.d/(ad+".svg")).write_bytes((self.d/"gorsel.svg").read_bytes())
            html.append(f'<div id="{ad}"><img src="{ad}.svg"><i style="{stil}"></i></div>')
        html.append('<img src="ikiz.svg">')
        (self.d/"ozet.html").write_text("".join(html), encoding="utf8")
        ekran = udr.ekran_denetimi(self.d, {"ozet.html": {ad+".svg" for ad in katman}})
        self.assertEqual(len(ekran),12)
        for s in ekran:
            ad, w = s["dosya"], s["genislik"]
            kapali = ad in ("opak.svg","gecis.svg") or (ad=="mobil.svg" and w==390)
            with self.subTest(ad=ad, w=w):
                self.assertEqual(s["durum"], "ortulu" if kapali else "tam")

    def test_iki_ekranda_gizli_kirpilan_ve_gorunen(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("Playwright kurulu değil")
        if not Path("/usr/bin/chromium").is_file():
            with sync_playwright() as pw:
                if not Path(pw.chromium.executable_path).is_file():
                    self.skipTest("Chromium kurulu değil")
        medya_ornegi(self.d)
        svg = (self.d/"gorsel.svg").read_bytes()
        stiller = {"tam":"", "gizli":"display:none", "dar":"overflow:hidden",
                   "saydam":"opacity:0", "asagi":"margin-top:1100px"}
        html = ['<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="sayfa.css">',
                '<script>document.body.remove()</script>', '<img>']
        for ad, stil in stiller.items():
            (self.d/(ad+".svg")).write_bytes(svg)
            html.append(f'<div id="{ad}" style="{stil}"><img src="{ad}.svg"></div>')
        (self.d/"sayfa.css").write_text("@media(max-width:480px){#dar{width:120px}}")
        (self.d/"ozet.html").write_text("".join(html), encoding="utf8")
        hedefler = {"ozet.html": {ad+".svg" for ad in stiller}}
        ekran = udr.ekran_denetimi(self.d, hedefler)
        sonuc = {(s["dosya"], s["genislik"]):s["durum"] for s in ekran}
        self.assertEqual(len(sonuc), 10)
        for genislik in (390, 1280):
            for ad in stiller:
                beklenen = "gizli" if ad in ("gizli", "saydam") else "tam"
                if ad == "dar" and genislik == 390:
                    beklenen = "kirpilmis"
                self.assertEqual(sonuc[ad+".svg",genislik], beklenen, (ad,genislik))
        (self.d/"sayfa.css").unlink()
        with self.assertRaisesRegex(ValueError, "Stil dosyası"):
            udr.ekran_denetimi(self.d, hedefler)


class DuyuruTarihleri(unittest.TestCase):
    GRUP = (
        ("Kamp 12 Eylül 2027 tarihinde başlar.", "Kamp 18 Eylül 2027 tarihinde başlar.",
         "12 Eylül 2027 tarihli duyuruda kampın 18 Eylül 2027 tarihinde başlayacağı yazıyor.",
         "Kampın 18 Eylül 2027 tarihinde başlayacağı 12 Eylül 2027 tarihli duyuruda yazıyor."),
        ("Sergi 3 Ekim 2027 tarihinde açılır.", "Sergi 8 Ekim 2027 tarihinde açılır.",
         "2027-10-03 tarihinde yayımlanan bültende serginin 08.10.2027 tarihinde açılacağı belirtildi.",
         "Serginin 08.10.2027 tarihinde açılacağı 2027-10-03 tarihinde yayımlanan bültende belirtildi."),
        ("Fuar 1 Kasım 2027 tarihinde kapanır.", "Fuar 10 Kasım 2027 tarihinde kapanır.",
         "Duyuru 1 Kasım 2027 tarihinde yayımlandı, fuar 10 Kasım 2027 tarihinde kapanır.",
         "Fuar 10 Kasım 2027 tarihinde kapanır, duyuru 1 Kasım 2027 tarihinde yayımlandı."),
    )

    def test_alti_ornek_iki_sirada(self):
        for yanlis, dogru, once, sonra in self.GRUP:
            for b in (once, sonra):
                self.assertIs(udr.duyuru_tarihi_farki(yanlis,b), True)
                self.assertIs(udr.duyuru_tarihi_farki(dogru,b), False)
                with self.assertRaisesRegex(ValueError, "olay tarihi"):
                    udr.check_reading(dict(iddia=yanlis,dayanak=b,yon="destek",ikinci_okuma="tam"))
                udr.check_reading(dict(iddia=dogru,dayanak=b,yon="destek",ikinci_okuma="tam"))

    def test_eski_sinir_ve_belirsiz_kayit(self):
        a = "Kamp 19 Temmuz 2027 tarihinde başlar."
        b = "19 Temmuz 2027 tarihli duyuruda kampın 20 Temmuz 2027 tarihinde başlayacağı yazıyor."
        self.assertEqual(udr.okuma_farki(a,b), "olay tarihi")
        for satir in (b.replace("kampın", "kursun"), b.replace("başlayacağı", "biteceği"),
                      b.replace("19 Temmuz","31 Şubat"), b.replace("20 Temmuz","21 veya 20 Temmuz"),
                      b.replace("duyuruda", "tahminde"), b.replace("yazıyor", "yazmıyor"),
                      b+" Başka tarih 22 Temmuz 2027."):
            self.assertIsNone(udr.duyuru_tarihi_farki(a,satir))

class MandatoryScan(unittest.TestCase):
    def test_cli_tarama(self):
        import json, subprocess, sys
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            def run(*args):
                return subprocess.run([sys.executable, "-B", str(Path(udr.__file__).resolve()),
                                       "start", "genel", *args], cwd=root, capture_output=True)
            def write(name, obj):
                (root/name).write_text(json.dumps(obj), encoding="utf8")
            scope = {"mcp": [], "skill": ["analiz"]}
            session = dict(zaman="2026-01-01T00:00:00Z", kullanim=[], tarama=[
                udr.scan_row("mcp","oturum",["a","b"]),
                udr.scan_row("skill","oturum",["analiz"])])
            write("s.json",session)
            write("k.json",scope)
            args = ["--oturum","s.json","--kapsam","k.json"]
            for part in ([],args[:2],args[2:]):
                self.assertNotEqual(run(*part).returncode, 0)
            self.assertFalse((root/"runs").exists())
            write("p.json",[dict(tur="mcp", ad=n, izinli=True, guvenli=True,
                                 ornekler={"T1":v}) for n,v in [("a","eksik"),("b","dogru")]])
            result = run(*args,"--pilot","p.json")
            self.assertEqual(result.returncode, 0, result.stderr)
            d = next((root/"runs").iterdir())
            plan = udr.read(d/"plan.json")
            self.assertEqual(plan["ilgili"], {"mcp":["b"], "skill":["analiz"]})
            self.assertTrue(plan["ikinci_okuma_gerekli"])
            with patch.object(udr,"ROOT",root/"runs"):
                with self.assertRaisesRegex(ValueError, "eksik"):
                    udr.export_scan(d,session,closing=True)
                session["kullanim"] = [dict(tur=k,ad=n,asama="analiz",durum="kullanildi")
                                        for k,n in [("mcp","b"),("skill","analiz")]]
                self.assertEqual(udr.export_scan(d,session,closing=True)["kapsam"]["kullanilan"],2)

    def test_eksik_tarama(self):
        with self.assertRaisesRegex(ValueError, "oturum"):
            udr.research_scope(None, {"mcp":[],"skill":[]}, [])
        s = dict(zaman="2026-01-01T00:00:00Z", kullanim=[],
                 tarama=[udr.scan_row("mcp","oturum",[],True)])
        with self.assertRaisesRegex(ValueError, "zorunlu"):
            udr.research_scope(s, {"mcp":[],"skill":[]}, [])
        s["tarama"].append(udr.scan_row("skill","oturum",[],True))
        with self.assertRaisesRegex(ValueError, "doğrulanmamış"):
            udr.research_scope(s, {"mcp":["hayali"],"skill":[]}, [])
