import tempfile
import unittest
from pathlib import Path
import json
import UDRTYai as udr


class Flow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(setattr, udr, "ROOT", udr.ROOT)
        udr.ROOT = Path(tmp.name)
        self.d = udr.start("bilim")
        self.data = udr.read(self.d / "veri.json")
        self.data.update(soru="Test?", ders="Test", denetim=dict.fromkeys(udr.CHECKS, "OK"))
        self.data["denetim"]["koken"] = "Çift sayım"
        self.row = dict.fromkeys(udr.FIELDS, "test")
        self.row.update(id="K1", url="https://example.org", yon="destek")
        self.data["kanit"] = [self.row]
        (self.d / "rapor.md").write_text("[K1] https://example.org")

    def close(self):
        (self.d / "veri.json").write_text(json.dumps(self.data))
        return udr.finish(self.d)

    def test_finish_includes_used_and_excludes_failed(self):
        session = dict(zaman="2026-02-02T02:02:02Z", tarama=[
            udr.scan_row("mcp", "oturum", ["mcp__a__get","mcp__b__try"]),
            udr.scan_row("skill", "oturum", ["test"], True)], kullanim=[])
        d = udr.start("bilim", session)
        udr.replace_text(d/"veri.json",json.dumps(self.data))
        udr.replace_text(d/"rapor.md","[K1] https://example.org")
        self.assertRaises(ValueError,udr.finish,d)
        self.assertFalse((d/"sonuc.json").exists())
        session["kullanim"] = [
            dict(tur="mcp",ad="mcp__a__get",asama="kaynak",durum="kullanildi"),
            dict(tur="mcp",ad="mcp__b__try",asama="kaynak",durum="hata"),
            dict(tur="skill",ad="test",asama="analiz",durum="kullanildi")]
        udr.finish(d,session)
        result = udr.read(d/"sonuc.json")["araclar"]
        self.assertEqual(result["kullanilan"],dict(mcp=["mcp__a__get"], skill=["test"]))
        self.assertIn("skill/oturum",result["sinirli"])
        self.assertRaises(FileExistsError,udr.export_scan,d,session)

    def test_missing_scan_blocks_completion(self):
        (self.d/"araclar.json").rename(self.d/"missing.json")
        self.assertRaises(FileNotFoundError,self.close)
        self.assertFalse((self.d/"sonuc.json").exists())

    def test_learning(self):
        self.assertEqual(self.close()["oncelik"], ["koken"])
        self.assertEqual(udr.read(udr.start("bilim") / "plan.json")["oncelik"], ["koken"])
        self.assertEqual(udr.plan("fiyat")["oncelik"], [])
        self.assertRaises(FileExistsError, self.close)

    def test_invalid(self):
        for k,v in [("yon","yanlış"),("url","file:///x"),("id","K2"),("kurum","")]:
            old = self.row[k]
            self.row[k] = v
            self.assertRaises(ValueError, self.close)
            self.row[k] = old
        self.assertEqual(udr.plan("bilim")["ornek"], 0)

    def test_hidden_citation(self):
        cite = "[K1] https://example.org"
        report = self.d / "rapor.md"
        for hidden in (f"<!-- {cite} -->", f"<!--\n\n{cite}", f"```\n{cite}\n```", f"~~~md\n{cite}\n~~~",
                       f"`{cite}`", f"[K1]\n<!-- https://example.org -->"):
            with self.subTest(hidden), self.assertRaises(ValueError):
                report.write_text(hidden)
                self.close()
        # Gizli örnekler görünür atıfı bozmaz.
        report.write_text(f"<!--\n```\n[K8]\n-->\n{cite}\n\n```\n<!--\n[K9]\n```\n\n`<!--` {cite}")
        self.close()

    def test_visible_citation_forms(self):
        url = "https://example.org"
        report = self.d / "rapor.md"
        bodies = (f"[K1] {url}.", f"[K1] ({url}),", f"[K1] (Kaynak: {url})", f'[K1] [Ad]({url} "Başlık")',
                  f"[K1] [Ad][1]\n\n## Kaynaklar\n[0]: https://example.com\n[1]: <{url}> 'Başlık'",
                  f"[K1] İddia\n\n[K1]: {url}", f"[K1] İddia\n[K1]: {url}",
                  f"```\nx\n````\n[K1] {url}", f"```x```\n[K1] {url}", f"~~~ a`b\nx\n~~~~\n[K1] {url}")
        for body in bodies:
            with self.subTest(body):
                report.write_text(body, encoding="utf-8")
                self.close()
                (self.d / "sonuc.json").unlink()
        for body in (f"[K1] {url}/baska", f"[K1] {url}.tr", f"[K1] [Ad]({url}/x)", f"Metin\n\n[K1]: {url}",
                     f"[K1] [Ad][2]\n\n[1]: {url}", f"[K1] İddia\n\n[1]: {url}",
                     f"```[K1] {url}```", f"``[K1] {url}``", f"````\n```\n[K1] {url}\n````"):
            with self.subTest(body), self.assertRaises(ValueError):
                report.write_text(body, encoding="utf-8")
                self.close()

    def test_report_matches_claim(self):
        url = "https://example.org/a%20b"
        self.row["url"] = url
        report = self.d / "rapor.md"

        def kapat(metin, iddia="Pay %2", yon="destek"):
            self.row.update(iddia=iddia, yon=yon)
            report.write_text(metin.replace("URL", url), encoding="utf-8")
            self.close()
            (self.d / "sonuc.json").unlink()

        for metin, iddia in (
                ("[K1] Pay %20 URL", "Pay %2"), ("Şirketin payı **%20** oldu [K1](URL).", "Pay %2"),
                ("[Pay yüzde 20](URL) [K1]", "Pay %2"), ("| [K1] | %20 | URL |\n| Eski | %2 |", "Pay %2"),
                ("[K1] Pay %2 değil. [Kaynak](URL)", "Pay %2"), ("Pay %2,4 [K1] URL", "Pay %2"),
                ("Plan ücretsiz değil [K1]. URL", "Plan ücretsiz"), ("- Ağırlık 2 g [K1] <URL>", "Ağırlık 2 kg")):
            with self.subTest(metin), self.assertRaisesRegex(ValueError, "K1"):
                kapat(metin, iddia)
        for metin, iddia, yon in (
                ("[K1] Pay yüzde 2,0. URL", "Pay %2", "destek"), ("[K1] Payı ikiye katlandı URL", "Pay %2", "destek"),
                ("Pay yaklaşık %20 [K1] URL", "Pay %19,8", "destek"), ("[K1] Pay %1'den %2'ye çıktı URL", "Pay %2", "destek"),
                ("Pay %2,\ngelir %20 arttı [K1] URL", "Pay %2", "destek"), ("[K1] Oran %25 URL", "Dörtte biri", "destek"),
                ("[K1] Pay %20 URL", "Pay %2", "karsi"), ("Plan ücretsiz değil [K1] URL", "Plan ücretsiz", "karsi"),
                ("[K1] Pay %1.000 URL", "Pay %2", "destek")):
            with self.subTest(metin):
                kapat(metin, iddia, yon)
        # Aynı birimdeki başka iddianın oranı uyumsuzluk sayılmaz.
        self.data["kanit"].append(dict(self.row, id="K2", iddia="Gelir %20", yon="destek"))
        kapat("[K1] Pay düştü. [K2] Gelir %20 URL")
        with self.assertRaisesRegex(ValueError, "K1"):
            kapat("- [K1] Pay %20 URL\n- [K2] Gelir %20 URL")

    def test_decay(self):
        self.close()
        for _ in range(10):
            self.d = udr.start("bilim")
            (self.d / "rapor.md").write_text("[K1] https://example.org")
            self.data["denetim"]["koken"] = "OK"
            self.close()
        self.assertEqual(udr.plan("bilim")["oncelik"], [])

    def test_bom_and_windows_paragraphs(self):
        self.row["iddia"] = "İşlem ücreti 15 ₺"
        self.row["kurum"] = "Örnek Şirket"
        (self.d / "veri.json").write_text(json.dumps(self.data, ensure_ascii=False), encoding="utf-8-sig")
        (self.d / "rapor.md").write_bytes("[K1] İşlem ücreti 15 ₺. [Örnek](https://example.org)\r\n\r\nÖzet".encode("utf-8-sig"))
        self.assertEqual(udr.finish(self.d)["oncelik"], ["koken"])

    def test_file_mode_history(self):
        (self.d / "sonuc.json").write_text('{"tur":"bilim","kusur":["zaman","hesap","koken","koken"]}',encoding="utf-8-sig")
        plan = udr.plan("bilim")
        self.assertEqual(plan["oncelik"],["koken","zaman"])
        self.assertEqual(plan["sayilar"]["koken"],1)

    def test_malformed_history(self):
        import contextlib, io
        (self.d / "sonuc.json").write_text('{"tur":"bilim",')
        with contextlib.redirect_stderr(io.StringIO()) as log:
            self.assertEqual(udr.plan("bilim")["ornek"], 0)
        self.assertIn("atlandı",log.getvalue())

    def test_report_extra_sentence(self):
        for metin in ("Pazar büyüyor. Pay %20 oldu. [K1] https://example.org",
                      "Pay %20 oldu. Pazar büyüyor. [K1] https://example.org"):
            with self.subTest(metin), self.assertRaisesRegex(ValueError, "K1"):
                self.row["iddia"] = "Pay %2 oldu."
                (self.d / "rapor.md").write_text(metin, encoding="utf-8")
                self.close()

    def test_rapor_kanit(self):
        self.row["iddia"] = "Pay %2."
        u = self.row["url"]
        yanlis = [f"Pay %20. [K1] {u}", f"[K1] Pay yüzde 20. [veri]({u})",
                  f"**Pay %20** [K1]({u})", f"Pay %2. [K1] {u}\n\nPay %20. [K1] {u}"]
        gizli = [f"<!-- [K1] {u} -->", f"`[K1] {u}`", f"```md\n[K1] {u}\n```", f"~~~\n[K1] {u}\n~~~"]
        dogru = [f"Pay %2. [K1] {u}.", f"Pay %2. [K1] ({u})",
                 f'Pay %2. [K1] [veri]({u} "Ad")', f"Pay %2. [K1] [veri][a]\n\n[a]: {u}",
                 f"Pay yüzde 2. [K1] {u}", f"Pay %2,00. [K1]({u})"]
        for grup, liste in [("yanlis", yanlis), ("gizli", gizli), ("dogru", dogru)]:
            for msg in liste:
                with self.subTest(grup=grup, msg=msg):
                    (self.d/"sonuc.json").unlink(missing_ok=True)
                    udr.replace_text(self.d/"rapor.md", msg)
                    if grup == "dogru":
                        self.close()
                    else:
                        with self.assertRaisesRegex(ValueError, "yüzde" if grup=="yanlis" else "paragraf"):
                            self.close()
                        self.assertFalse((self.d/"sonuc.json").exists())

    def test_rapor_karsi_ve_belirsiz(self):
        for yon in ("karsi", "belirsiz"):
            self.row.update(iddia="Pay %2.", yon=yon)
            (self.d/"sonuc.json").unlink(missing_ok=True)
            udr.replace_text(self.d/"rapor.md", "Pay %20. [K1] https://example.org")
            self.close()

    def test_wrong_source(self):
        for msg in ("[K1] https://example.org.invalid","[K1]\n  \nhttps://example.org"):
            (self.d / "rapor.md").write_text(msg,encoding="utf8")
            self.assertRaises(ValueError,self.close)
        self.assertFalse((self.d / "sonuc.json").exists())

    def test_templates(self):
        example = udr.read(Path(__file__).with_name("UDRTYai-sablon.json"))
        self.assertEqual(example["plan"],udr.plan("genel"))
        self.assertEqual(example["veri"],udr.read(self.d/"veri.json"))

    def test_outside_project(self):
        self.assertRaises(ValueError,udr.finish,udr.ROOT.parent)

class ToolLog(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(setattr, udr, "ROOT", udr.ROOT)
        self.base = Path(tmp.name)
        udr.ROOT = self.base / "runs"
        self.session = dict(zaman="2026-02-03T12:01:02.321Z", tarama=[
            udr.scan_row("mcp", "oturum", ["mcp__bilim__ara", "mcp__veri__oku"]),
            udr.scan_row("skill", "oturum", ["tablo", "pdf", "pdf"], True)
        ], kullanim=[])

    def test_project_metadata_only(self):
        skill = self.base / ".agents" / "skills" / "ornek"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text("---\nname: örnek\ndescription: gizli\n---\n", encoding="utf8")
        (self.base / ".mcp.json").write_text(json.dumps({
            "mcpServers": {"kaynak": {"env":{"TOKEN":"gizli"}}, "https://invalid":{}}
        }))
        log = udr.inventory("test", self.base)
        self.assertNotIn("gizli", json.dumps(log))
        self.assertNotIn("https:", json.dumps(log))
        self.assertEqual(log["tarama"][2]["adlar"], ["kaynak"])
        self.assertEqual(log["tarama"][3]["adlar"], ["örnek"])
        self.assertEqual(log["tarama"][0]["durum"], "erisilemedi")
        self.assertEqual(log["kullanim"], [])
        (self.base / ".mcp.json").write_text("broken")
        self.assertEqual(udr.project_scan(self.base)[0]["durum"], "erisilemedi")

    def test_project_codex_config(self):
        import sys
        folder = self.base / ".codex"
        folder.mkdir()
        (folder / "config.toml").write_text('[mcp_servers.catalog]\ncommand="never-execute"')
        row = udr.project_scan(self.base)[0]
        if sys.version_info >= (3,11):
            self.assertEqual(row["adlar"], ["catalog"])
        else:
            self.assertEqual(row["durum"], "erisilemedi")

    def test_separate_scan_and_use(self):
        d = udr.start("bilim", self.session)
        self.session["kullanim"] += [
            dict(tur="mcp", ad="mcp__bilim__ara", asama="kaynak", durum="kullanildi"),
            dict(tur="mcp", ad="mcp__bilim__ara", asama="itiraz", durum="kullanildi"),
            dict(tur="mcp", ad="mcp__veri__oku", asama="kaynak", durum="hata"),
            dict(tur="skill", ad="tablo", asama="tarama", durum="denendi")]
        self.session["tarama"].append(udr.scan_row("skill","katalog",["ek-1"]))
        result = udr.export_scan(d, self.session)
        self.assertEqual(result["kullanilan"], {"mcp":["mcp__bilim__ara"],"skill":[]})
        self.assertIn("skill/oturum", result["sinirli"])
        self.assertIn("Başarısız", (d / "araclar.txt").read_text(encoding="utf8"))
        self.assertFalse((d / "sonuc.json").exists())
        self.session["kullanim"].clear()
        self.assertRaises(ValueError, udr.export_scan, d, self.session)

    def test_start_rescans_without_reusing_prior_usage(self):
        d = udr.start("fiyat", self.session)
        self.session["tarama"][0] = udr.scan_row("mcp","oturum",[])
        d2 = udr.start("fiyat", self.session)
        self.assertNotEqual(d, d2)
        self.assertEqual(udr.read(d2/"araclar.json")["tarama"][0]["durum"],"bos")
        self.assertEqual(udr.read(d/"araclar.json")["tarama"][0]["durum"],"tam")

    def test_no_unseen_used_names_or_arguments(self):
        d = udr.start("genel", self.session)
        e = dict(tur="skill", ad="unseen", asama="analiz", durum="kullanildi")
        self.session["kullanim"].append(e)
        self.assertRaises(ValueError, udr.export_scan, d, self.session)
        e.update(ad="tablo", args="private")
        self.assertRaises(ValueError, udr.export_scan, d, self.session)
        self.assertNotIn("private", (d/"araclar.json").read_text(encoding="utf8"))

    def test_incomplete_and_stale(self):
        d = udr.start("genel", self.session)
        self.assertRaises(ValueError, udr.export_scan, d)
        self.assertRaises(ValueError, udr.export_scan, d, dict(self.session, zaman="2026-02-01T00:00:00Z"))
        self.session["tarama"][0]["adlar"] = ["another"]
        self.assertRaises(ValueError, udr.export_scan, d, self.session)
        self.session["tarama"].pop()
        self.assertRaises(ValueError, udr.start, "genel", self.session)
        self.assertFalse((d / "sonuc.json").exists())

    def test_symlink_skipped(self):
        d = udr.start("bilim")
        f = self.base/"original.txt"
        f.write_text("original")
        try:
            (d/"araclar.txt").symlink_to(f)
        except OSError:
            self.skipTest("No symlink permission")
        self.assertRaises(ValueError, udr.export_scan, d)
        self.assertEqual(f.read_text(), "original")

    def test_template_for_file_mode(self):
        doc = udr.read(Path(__file__).with_name("UDRTYai-sablon.json"))["araclar"]
        doc.update(calisma="mobil", zaman="2026-02-02T02:02:02Z")
        self.assertEqual(udr.check_scan(doc, "mobil")["sinirli"], ["mcp/oturum","skill/oturum"])


class ReleaseChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for name in udr.RELEASE_FILES:
            (self.root / name).write_bytes(b"fixture")
        self.publish("3.9")

    def publish(self, version):
        # Deliberately non-importable payload. The reader must only parse the version.
        code = f'SURUM = "{version}"\nraise RuntimeError("must not import")\n'
        (self.root / "UDRTYai.py").write_bytes(code.encode())
        _, digest = udr.release_snapshot(self.root)
        log = f"Güncel sürüm **{version}**.\nBaşlatma SHA-256 {digest}\n\n## {version} · Test\n"
        (self.root / "SURUMLER.md").write_bytes(log.encode())

    def test_next_call_uses_new_publication(self):
        self.assertEqual(udr.verify_release(self.root), "3.9")
        self.publish("4.0")
        self.assertEqual(udr.verify_release(self.root), "4.0")
        self.assertFalse((self.root / "runs").exists())

    def test_changed_file_rejected_even_at_same_version(self):
        for name in udr.RELEASE_FILES:
            path = self.root / name
            original = path.read_bytes()
            with self.subTest(name=name):
                path.write_bytes(original + b"\n")
                with self.assertRaisesRegex(ValueError, "yayımlanmış"):
                    udr.verify_release(self.root)
                path.write_bytes(original)

    def test_incomplete_or_mixed_release(self):
        for name, content in (("YONTEM.md", b" "), ("UDRTYai.py", b'SURUM = "4.0"\n'),
                              ("SURUMLER.md", b"## 3.9\n")):
            path = self.root / name
            original = path.read_bytes()
            with self.subTest(name=name):
                path.write_bytes(content)
                with self.assertRaises(ValueError):
                    udr.verify_release(self.root)
                path.write_bytes(original)
        (self.root / "AGENTS.md").unlink()
        with self.assertRaises(ValueError):
            udr.verify_release(self.root)

    def test_log_switch_mid_read(self):
        from unittest.mock import patch
        read_snapshot = udr.release_snapshot

        def switch(directory):
            snapshot = read_snapshot(directory)
            (directory / "SURUMLER.md").write_bytes(b"in progress")
            return snapshot

        with patch.object(udr, "release_snapshot", switch):
            with self.assertRaisesRegex(ValueError, "sırasında"):
                udr.verify_release(self.root)
