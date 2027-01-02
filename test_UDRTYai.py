import tempfile
import unittest
from pathlib import Path
import json
import UDRTYai as udr


class Flow(unittest.TestCase):
    def test_iki_kaynak_etiketi(self):
        for bag in ("[Kaynak]({})", '<a href="{}">Kaynak</a>'):
            for a, b, x, y, hata in [
                ("A payı %5", "B payı %7", "A payı %5", "B payı %70", "yüzde"),
                ("A payı %5", "B payı %7", "A payı %7", "B payı %5", "yüzde"),
                ("A 2 kg", "B 3 kg", "A 2000 g", "B 3 g", "ölçü"),
                ("A payı %5", "B payı %7", "A payı %5", "B payı %7", None),
                ("A 2 kg", "B 3 kg", "A 2000 g", "B 3000 g", None),
            ]:
                with self.subTest(bag=bag, x=x, y=y):
                    sonuc = self.d/"sonuc.json"
                    sonuc.unlink(missing_ok=True)
                    self.row.update(iddia=a)
                    diger = dict(self.row, id="K2", iddia=b, url="https://example.net")
                    self.data["kanit"] = [self.row, diger]
                    udr.replace_text(self.d/"rapor.md",
                        f"{x} [K1] {bag.format(self.row['url'])} {y} [K2] {bag.format(diger['url'])}")
                    if hata:
                        with self.assertRaisesRegex(ValueError, hata):
                            self.close()
                        self.assertFalse(sonuc.exists())
                    else:
                        self.close()

    def test_atifli_olcu(self):
        self.row["iddia"] = "Ağırlık 2 kg"
        for kalip in ("Ağırlık {} g [K1] {url}", "Ağırlık {} g [K1] [Kaynak]({url})",
                      "[K1] Ağırlık {} g. [Kaynak]({url})",
                      'Ağırlık {} g [K1] <a href="{url}">Kaynak</a>',
                      "Ürün küçük. Ağırlık {} g [K1] {url}"):
            for deger in (2, 2000):
                with self.subTest(kalip=kalip, deger=deger):
                    sonuc = self.d/"sonuc.json"
                    sonuc.unlink(missing_ok=True)
                    udr.replace_text(self.d/"rapor.md", kalip.format(deger, url=self.row["url"]))
                    if deger == 2:
                        with self.assertRaisesRegex(ValueError, "ölçü"):
                            self.close()
                        self.assertFalse(sonuc.exists())
                    else:
                        self.close()

    def test_bosluklu_olculer(self):
        self.row["iddia"] = "Kütle 1,2505 kg"
        for deger, hata in [
            ("1 250,5 kg", True), ("1\u202f250.6 g", True), ("1\u00a0250,6 g", True),
            ("1 250,5 g", False), ("1\u202f250.5 g", False), ("1\u00a0250,5 g", False),
        ]:
            with self.subTest(deger=deger):
                (self.d/"sonuc.json").unlink(missing_ok=True)
                udr.replace_text(self.d/"rapor.md", f"Kütle {deger}. [K1] {self.row['url']}")
                if hata:
                    with self.assertRaisesRegex(ValueError, "ölçü"):
                        self.close()
                    self.assertFalse((self.d/"sonuc.json").exists())
                else:
                    self.close()
        self.assertEqual(udr.okuma_farki("1 000 001 mg", "1 kg"), "ölçü")
        self.assertIsNone(udr.okuma_farki("1 000 000 mg", "1 kg"))
        self.assertIsNone(udr._OLCU.fullmatch("12 34 g"))
        self.assertIsNone(udr._OLCU.fullmatch("1 00 000 mg"))

    def test_olcu_ayraclari(self):
        self.row["iddia"] = "Kütle 1,2505 kg"
        for deger, hata in [
            ("1.250,5 kg", True), ("1,250.5 kg", True), ("1.250,6 g", True),
            ("1.250,5 g", False), ("1,250.5 g", False), ("1250,5 g", False),
        ]:
            with self.subTest(deger=deger):
                (self.d/"sonuc.json").unlink(missing_ok=True)
                udr.replace_text(self.d/"rapor.md", f"Kütle {deger}. [K1] {self.row['url']}")
                if hata:
                    with self.assertRaisesRegex(ValueError, "ölçü"):
                        self.close()
                    self.assertFalse((self.d/"sonuc.json").exists())
                else:
                    self.close()
        self.assertEqual(udr.okuma_farki("1,000,000.01 mg", "1 kg"), "ölçü")
        self.assertIsNone(udr.okuma_farki("1.000.000,00 mg", "1 kg"))
        self.assertEqual(udr.okuma_farki("A 1.250,5 g, B 3 m", "B 3 m, A 1,250.6 g"), "ölçü")
        for bozuk in ("12.34,5 g", "12,34.5 g", "1.000.00,1 g"):
            self.assertIsNone(udr._OLCU.search(bozuk))

    def test_tek_olcu_harf(self):
        self.row["iddia"] = "İç çap 2 cm"
        for ifade, hata in [
            ("İÇ ÇAP 3 cm", True), ("iç çap 2 mm", True), ("İÇ ÇAP 2 kg", True),
            ("İÇ ÇAP 20 mm", False), ("iç çap 2 cm", False),
        ]:
            with self.subTest(ifade=ifade):
                (self.d/"sonuc.json").unlink(missing_ok=True)
                udr.replace_text(self.d/"rapor.md", f"{ifade}. [K1] {self.row['url']}")
                if hata:
                    with self.assertRaisesRegex(ValueError, "ölçü"):
                        self.close()
                    self.assertFalse((self.d/"sonuc.json").exists())
                else:
                    self.close()
        self.assertEqual(udr.okuma_farki("Dış çap 3 cm", "DIŞ ÇAP 3 mm"), "ölçü")
        self.assertIsNone(udr.okuma_farki("İç çap 2 cm", "DIŞ ÇAP 3 cm"))
        self.assertIsNone(udr.okuma_farki("Kütle 2 mg", "KÜTLE 3 Mg"))
        self.assertIsNone(udr.okuma_farki("A 2 g", "a 3 g"))

    def test_turkce_olcu_adlari(self):
        self.row["iddia"] = "İç çap 2 cm, Dış çap 3 cm"
        for ifade, hata in [
            ("İÇ ÇAP 3 cm, DIŞ ÇAP 2 cm", True),
            ("İÇ ÇAP 2 mm VE DIŞ ÇAP 3 cm", True),
            ("İç çap 2 cm, dış çap 3 kg", True),
            ("DIŞ ÇAP 30 mm, İÇ ÇAP 20 mm", False),
            ("İÇ ÇAP 2 cm VE DIŞ ÇAP 3 cm", False),
        ]:
            with self.subTest(ifade=ifade):
                (self.d/"sonuc.json").unlink(missing_ok=True)
                udr.replace_text(self.d/"rapor.md", f"{ifade}. [K1] {self.row['url']}")
                if hata:
                    with self.assertRaisesRegex(ValueError, "ölçü"):
                        self.close()
                    self.assertFalse((self.d/"sonuc.json").exists())
                else:
                    self.close()
        self.assertEqual(udr.okuma_farki("A 2 g, a 3 g", "A 3 g, a 2 g"), "ölçü")
        self.assertIsNone(udr.okuma_farki("Ad 2 g, AD 3 g", "ad 2 g, Ad 4 g"))
        self.assertIsNone(udr.okuma_farki("İç 2 g, Dış 3 g", "İÇ 3 G, DIŞ 2 g"))
        self.assertIsNone(udr.okuma_farki("I 2 g, B 3 g", "i 3 g, B 2 g"))

    def test_cok_sozcuklu_olculer(self):
        iddia = self.row["iddia"] = "Net ağırlık 2 kg, Brüt ağırlık 3 kg"
        for ifade, hata in [
            ("Net ağırlık 3 kg, Brüt ağırlık 2 kg", True),
            ("Net ağırlık 2 g, Brüt ağırlık 3 kg", True),
            ("Net ağırlık 2 kg, Brüt ağırlık 3 km", True),
            ("Net ağırlık 2000 g, Brüt ağırlık 3000 g", False),
            ("Brüt ağırlık 3 kg, Net ağırlık 2 kg", False),
            ("Brüt ağırlık: 3 kg ve Net   ağırlık: 2,0 kg", False),
        ]:
            with self.subTest(ifade=ifade):
                (self.d/"sonuc.json").unlink(missing_ok=True)
                udr.replace_text(self.d/"rapor.md", f"{ifade}. [K1] {self.row['url']}")
                if hata:
                    with self.assertRaisesRegex(ValueError, "ölçü"):
                        self.close()
                    self.assertFalse((self.d/"sonuc.json").exists())
                else:
                    self.close()
        self.assertIsNone(udr.okuma_farki(iddia, "Net ağırlık 3 kg, Net ağırlık 2 kg"))
        self.assertIsNone(udr.okuma_farki("2 kg, B 3 kg", "3 kg, B 2 kg"))
        self.assertIsNone(udr.okuma_farki("AB 2 kg, C 3 kg", "A B 3 kg, C 2 kg"))

    def test_etiketli_olculer(self):
        self.row["iddia"] = "A 2 kg, B 3 kg"
        hatali = ("A 3 kg, B 2 kg", "A 2 g, B 3 kg", "A 2 kg, B 3 km", "B 2 kg, A 3 kg")
        uygun = ("A 2000 g, B 3000 g", "B 3 kg, A 2 kg", "B 3,0 kg ve A 2000 g")
        for ifade in hatali + uygun:
            with self.subTest(ifade=ifade):
                (self.d/"sonuc.json").unlink(missing_ok=True)
                udr.replace_text(self.d/"rapor.md", f"{ifade}. [K1] {self.row['url']}")
                if ifade in hatali:
                    with self.assertRaisesRegex(ValueError, "ölçü"):
                        self.close()
                    self.assertFalse((self.d/"sonuc.json").exists())
                else:
                    self.close()
        self.assertEqual(udr.okuma_farki("En 2,5 m; Boy 3 m", "Boy 3 m; En 25 cm"), "ölçü")
        self.assertIsNone(udr.okuma_farki("A 2 g, A 3 g", "A 3 g, A 2 g"))
        self.assertIsNone(udr.okuma_farki("A 2 g, B 3 g", "A 3 g, C 2 g"))

    def test_rapor_olcu(self):
        self.row["iddia"] = "Kütle 2 kg"
        for deger in ("2 g", "200 mg", "2 km", "2 kg", "2000 g", "2000000 mg"):
            with self.subTest(deger=deger):
                (self.d/"sonuc.json").unlink(missing_ok=True)
                udr.replace_text(self.d/"rapor.md", f"Kütle {deger}. [K1] {self.row['url']}")
                if deger in ("2 g", "200 mg", "2 km"):
                    with self.assertRaisesRegex(ValueError, "ölçü"):
                        self.close()
                    self.assertFalse((self.d/"sonuc.json").exists())
                else:
                    self.close()
        for yon in ("karsi", "belirsiz"):
            (self.d/"sonuc.json").unlink(missing_ok=True)
            self.row["yon"] = yon
            udr.replace_text(self.d/"rapor.md", f"[K1] Kütle 2 g. {self.row['url']}")
            self.close()


    def test_baglanti_metninde_oran(self):
        self.row["iddia"] = "Pay %2"
        u = self.row["url"]
        hatali = [f"[Pay yüzde 20]({u}) [K1]", f"[K1] [Pay %20]({u})",
                  f'[Pay %20]({u} "veri") [K1]', f"[Pay %20][a] [K1]\n\n[a]: {u}",
                  f"[Pay %20](<{u}>) [K1]"]
        uygun = [f"[Pay yüzde 2]({u}) [K1]", f'[K1] [Pay %2]({u} "Pay %20")',
                 f"Pay %2 [K1]({u})", f"[Pay %2][a] [K1]\n\n[a]: {u}"]
        for msg in hatali + uygun:
            with self.subTest(msg=msg):
                (self.d/"sonuc.json").unlink(missing_ok=True)
                udr.replace_text(self.d/"rapor.md", msg)
                if msg in hatali:
                    with self.assertRaisesRegex(ValueError, "yüzde"):
                        self.close()
                    self.assertFalse((self.d/"sonuc.json").exists())
                else:
                    self.close()
        for yon in ("karsi", "belirsiz"):
            (self.d/"sonuc.json").unlink(missing_ok=True)
            self.row["yon"] = yon
            udr.replace_text(self.d/"rapor.md", hatali[0])
            self.close()

    def test_html_href_oran(self):
        self.row.update(iddia="Pay %2", url="https://example.org/a%20b")
        u = self.row["url"]
        for msg, error in [
            (f'[K1] <a href="{u}">Pay %2</a>', None),
            (f'<A title="Pay %20 >" HREF="{u}">Pay %2</A> [K1]', None),
            (f"<a href='{u}'>[K1]</a> Pay %2", None),
            (f'[K1] <a href="{u}">Pay %20</a>', "yüzde"),
            (f'[K1] <a href="{u}" title="%2">Pay %20</a> {u}', "yüzde"),
            (f'[K1] <a hidden href="{u}">Pay %2</a>', "paragraf"),
            (f'[K1] <a href="{u}x">Pay %2</a>', "paragraf"),
            (f'[K1] <a href="{u}"></a>', "paragraf"),
            (f'[K1] <a href="{u}" href="{u}x">Pay %2</a>', "paragraf"),
            (f'<a title="[K1]" href="{u}">Pay %2</a>', "paragraf"),
        ]:
            with self.subTest(msg=msg):
                (self.d/"sonuc.json").unlink(missing_ok=True)
                udr.replace_text(self.d/"rapor.md", msg)
                if error:
                    with self.assertRaisesRegex(ValueError, error):
                        self.close()
                else:
                    self.close()

    def test_html_hidden_atif(self):
        u = self.row["url"]
        a = f"[K1] {u} "
        gizli = [f"<span hidden>{a}</span>", f'<DIV HIDDEN="false">{a}</DIV>',
                 f'<div title=">" hidden><div>iç</div>{a}</div>',
                 f"<section\nhidden>\n\n{a}</section>", f"<span hidden>{a}",
                 f"<b hidden>[K1]</b> {u}", f"[K1] <i hidden> {u} </i>",
                 f'<span hidden="until-found">[K1]({u})</span>']
        acik = [a, f"<span>{a}</span>", f"<span data-hidden>{a}</span>",
                f'<div title="hidden">{a}</div>', f"<img hidden> {a}",
                f"<span hidden><span>x</span></span> {a}",
                f"<span hidden>x</span> [K1] <{u}>", f"\x60<span hidden>\x60 {a}"]
        for msg in gizli + acik:
            with self.subTest(msg=msg):
                (self.d/"sonuc.json").unlink(missing_ok=True)
                udr.replace_text(self.d/"rapor.md", msg)
                if msg in gizli:
                    with self.assertRaisesRegex(ValueError, "paragraf"):
                        self.close()
                    self.assertFalse((self.d/"sonuc.json").exists())
                else:
                    self.close()

    def test_yinelenen_alan_kapanisi_durdurur(self):
        self.row["iddia"] = "Pay %20"
        veri = self.d / "veri.json"
        sonuc = self.d / "sonuc.json"
        metin = json.dumps(self.data)
        for alan, ilk in [
            ("iddia", '"iddia": "Pay %2"'),
            ("yon", '"yon": "itiraz"'),
            ("yon", r'"y\u006fn": "destek"'),
            ("kanit", '"kanit": []'),
        ]:
            with self.subTest(alan=ilk):
                sonuc.unlink(missing_ok=True)
                ad = json.dumps(alan) + ":"
                kaynak = metin.replace(ad, ilk + ", " + ad, 1)
                self.assertNotEqual(kaynak, metin)
                veri.write_text(kaynak, encoding="utf8")
                with self.assertRaisesRegex(ValueError, "Yinelenen JSON"):
                    udr.finish(self.d)
                self.assertFalse(sonuc.exists())
                self.assertEqual(veri.read_text(encoding="utf8"), kaynak)
        sonuc.unlink(missing_ok=True)
        self.close()
        self.assertTrue(sonuc.exists())

    def test_ayri_nesnelerde_alan_tekrari(self):
        p = self.d / "veri.json"
        p.write_text('[{"a":1},{"a":2,"A":3}]', encoding="utf-8-sig")
        self.assertEqual(udr.read(p), [{"a":1},{"a":2,"A":3}])

    def test_kesinti_sonrasi_tekrar(self):
        from unittest.mock import patch
        def kesinti(data, stream, **kwargs):
            stream.write("{")
            raise OSError("disk dolu")
        once = set(self.d.iterdir()) | {self.d / "araclar.txt"}
        with patch.object(udr.json, "dump", kesinti):
            with self.assertRaisesRegex(OSError, "disk dolu"):
                self.close()
        self.assertEqual(once, set(self.d.iterdir()))
        self.close()
        self.assertIn("tur", udr.read(self.d / "sonuc.json"))

    def test_eszamanli_sonuc_korunur(self):
        from unittest.mock import patch
        hedef = self.d / "sonuc.json"
        dump = json.dump
        def yaris(data, stream, **kwargs):
            dump(data, stream, **kwargs)
            with hedef.open("xb") as out:
                out.write(b'{"ilk":1}')
        once = set(self.d.iterdir()) | {self.d / "araclar.txt"}
        with patch.object(udr.json, "dump", yaris):
            with self.assertRaises(FileExistsError):
                self.close()
        self.assertEqual(hedef.read_bytes(), b'{"ilk":1}')
        self.assertEqual(once | {hedef}, set(self.d.iterdir()))

    def test_kaynak_url_gizli_parametre(self):
        engel = ["?token=example", "?api_key=example", "?lang=tr&ACCESS_TOKEN=example",
                 "?%61pi%5Fkey=example", "?api-key=example", "?x=1&token=&token=example",
                 "#access_token=example", "#/callback?refresh_token=example",
                 "?client_secret=example", "?password=example"]
        izin = ["?tokenizer=example", "?q=token", "?token=", "?lang=tr&page=2",
                "#api_key", "?key=article", "?topic=access_token", "/token/example"]
        for ek in engel + izin:
            with self.subTest(ek=ek):
                (self.d/"sonuc.json").unlink(missing_ok=True)
                self.row["url"] = "https://example.org"+ek
                udr.replace_text(self.d/"rapor.md", "[K1] "+self.row["url"])
                if ek in engel:
                    with self.assertRaisesRegex(ValueError, "gizli") as err:
                        self.close()
                    self.assertNotIn("example", str(err.exception))
                    self.assertFalse((self.d/"sonuc.json").exists())
                else:
                    self.close()

    def test_girintili_atif(self):
        atif = "[K1] "+self.row["url"]
        kod = ["    ", "\t", "  \t", "Sonuç\n\n    ", "    kod\n    ",
               "# Sonuç\n    ", "- Veri\n\n      ", "1. Veri\n\n       "]
        metin = ["", "   ", "Sonuç\n    ", "- Veri\n    ", "1. Veri\n    ",
                 "- Veri\n\n    ", "1. Veri\n\n    ", "    örnek\n\n"]
        for giris in kod + metin:
            with self.subTest(giris=giris):
                (self.d/"sonuc.json").unlink(missing_ok=True)
                udr.replace_text(self.d/"rapor.md", giris+atif)
                if giris in kod:
                    with self.assertRaisesRegex(ValueError, "paragraf"):
                        self.close()
                    self.assertFalse((self.d/"sonuc.json").exists())
                else:
                    self.close()

    def test_rapor_yuzde_puan(self):
        for iddia, ifade, hata in [
            ("Pay %2 arttı", "Pay 2 yüzde puan arttı", True),
            ("Pay 2 yüzde puanı arttı", "Pay yüzde 2 arttı", True),
            ("Pay 2% düştü", "Pay yüzde 2 puan düştü", True),
            ("Pay %2 puan arttı", "Pay %2 arttı", True),
            ("Pay 2,5 yüzde puan geriledi", "Pay 2.50% geriledi", True),
            ("Pay %2 arttı", "Pay yüzde 2 arttı", False),
            ("Pay 2 yüzde puanı arttı", "Pay yüzde 2 puan arttı", False),
            ("Pay %2 puan arttı", "Pay 2 yüzde puan arttı", False),
            ("Pay %2 arttı", "Pay %2 arttı. Diğer fark 2 yüzde puan.", False),
            ("Pay %2 arttı", "Pay 2 yüzde puan arttı", None),
            ("Pay %2 arttı", "Pay 2 puan arttı", False),
            ("Pay %2 arttı", "Başka oran 2 yüzde puan arttı", False),
        ]:
            with self.subTest(iddia=iddia, ifade=ifade, hata=hata):
                self.row.update(iddia=iddia, yon="karsi" if hata is None else "destek")
                (self.d/"sonuc.json").unlink(missing_ok=True)
                udr.replace_text(self.d/"rapor.md", ifade+" [K1] "+self.row["url"])
                if hata:
                    with self.assertRaisesRegex(ValueError, "K1.*yüzde puan"):
                        self.close()
                    self.assertFalse((self.d/"sonuc.json").exists())
                else:
                    self.close()

    def test_rapor_yonu(self):
        for iddia, ifade, hata in [
            ("Pay %2 arttı", "Pay %2 azaldı", True),
            ("Pay %2 azaldı.", "Pay yüzde 2 yükseldi.", True),
            ("Pay %2 yükseldi", "Pay 2,00% düştü", True),
            ("PAY %2 DÜŞTÜ", "Pay %2 ARTTI", True),
            ("Satış %2 geriledi", "Satış %2 arttı", True),
            ("Pay %2 arttı", "Pay %2 yükseldi", False),
            ("Pay %2 azaldı", "Pay %2 geriledi", False),
            ("Pay %2 düştü", "Pay yüzde 2 azaldı.", False),
            ("Pay %2 arttı", "Pay %2 azaldı denemez.", False),
            ("Pay %2 arttı", "Pay %2 arttı. Risk azaldı.", False),
            ("Pay %2 arttı", "Pay %2 azaldı", None),
        ]:
            with self.subTest(iddia=iddia, ifade=ifade, hata=hata):
                self.row.update(iddia=iddia, yon="karsi" if hata is None else "destek")
                (self.d/"sonuc.json").unlink(missing_ok=True)
                udr.replace_text(self.d/"rapor.md", ifade+" [K1] "+self.row["url"])
                if hata:
                    with self.assertRaisesRegex(ValueError, "K1.*yön"):
                        self.close()
                    self.assertFalse((self.d/"sonuc.json").exists())
                else:
                    self.close()

    def test_oran_olumsuzlugu(self):
        url = self.row["url"]
        for claim, report, reject in [
            ("Pay %2", f"[K1] Pay %2 değil. [Kaynak]({url})", True),
            ("Pay %2 değil", f"Pay yüzde 2. [K1] {url}", True),
            ("Pay %2", f"[K1] Pay %2 DEĞİLDİR. {url}", True),
            ("Pay %2 değil", f"Pay %2 değildir. [K1] {url}", False),
            ("Pay %2", f"Gelir %2 değil. [K1] {url}", False),
            ("Pay %2", f"Pay %2 değil mi? [K1] {url}", False),
        ]:
            with self.subTest(report=report):
                self.row.update(iddia=claim, yon="destek")
                (self.d/"sonuc.json").unlink(missing_ok=True)
                udr.replace_text(self.d/"rapor.md", report)
                if reject:
                    with self.assertRaisesRegex(ValueError, "K1.*olumsuz"):
                        self.close()
                else:
                    self.close()
        self.assertEqual(udr.okuma_farki("Pay %2", "Pay yüzde 2 değildir."), "olumsuzluk")
        self.assertIsNone(udr.okuma_farki("Pay %2", "Pay %2 değil, %3."))
        udr._rapor_yuzdesi(["[K1] Pay %2 değil."], {"K1":"Pay %2"},
                            [dict(id="K1", yon="karsi")])

    def test_rapor_yili(self):
        for iddia, ifade, hata in [
            ("2025 pay %2", "2026 pay %2", True),
            ("2025’te pay %2", "2026 yılında pay yüzde 2", True),
            ("2025 yılı pay %2", "2024'te pay 2%", True),
            ("31 Aralık 2025 pay %2", "2026-12-31 pay %2", True),
            ("2025 pay %2", "2025'te pay %2,00", False),
            ("2025 yılında pay %2", "2025’te pay 2%", False),
            ("2025-12-31 pay %2", "31.12.2025 pay %2", False),
            ("2025 pay %2", "2025 pay %2. 2026 beklentisi ayrı.", False),
            ("2025 pay %2", "2026 örnek incelendi. Pay %2", False),
            ("2025 pay %2", "2025–2026 pay %2", False),
            ("2025 pay %2", "Pay %2", False),
            ("2025 pay %2", "2026 pay %2", None),
        ]:
            with self.subTest(iddia=iddia, ifade=ifade, hata=hata):
                self.row.update(iddia=iddia, yon="karsi" if hata is None else "destek")
                (self.d/"sonuc.json").unlink(missing_ok=True)
                udr.replace_text(self.d/"rapor.md", ifade+" [K1] "+self.row["url"])
                if hata:
                    with self.assertRaisesRegex(ValueError, "K1.*yıl"):
                        self.close()
                    self.assertFalse((self.d/"sonuc.json").exists())
                else:
                    self.close()

    def test_yuzde_baglam(self):
        self.row["iddia"] = "Pay %2 oldu."
        for msg, hata in [
            ("Pazar büyüyor. Pay %20 oldu. [K1]", True),
            ("Şirketin payı %20 düzeyinde [K1]", True),
            ("[K1] Pay %20 oldu. Ek bilgi.", True),
            ("Pazar büyüyor. Pay %2 oldu. [K1]", False),
            ("[K1] Pay %2,00 oldu.", False),
            ("Önce %1 iken pay %2 oldu. [K1]", False),
            ("[K1] Bağlam %1. Pay %2 oldu.", False),
            ("A payı %5 [K1] B payı %70 [K2]", True),
            ("A payı %7 [K1] B payı %5 [K2]", True),
            ("[K1] A payı %5 [K2] B payı %70", True),
            ("A payı %5. [K1] B payı %70. [K2]", True),
            ("A payı %5 [K1] B payı %7 [K2]", False),
            ("[K1] A payı %5 [K2] B payı %7", False),
            ("B payı %7 [K2] A payı %5 [K1]", False),
            ("A payı %5 ve B payı %7 [K1] [K2]", False),
        ]:
            with self.subTest(msg=msg, hata=hata):
                if "[K2]" in msg:
                    self.row["iddia"] = "A payı %5"
                    self.data["kanit"] = [self.row, dict(self.row, id="K2", iddia="B payı %7")]
                (self.d/"sonuc.json").unlink(missing_ok=True)
                udr.replace_text(self.d/"rapor.md", msg+" "+self.row["url"])
                if hata:
                    with self.assertRaisesRegex(ValueError, "yüzde"):
                        self.close()
                    self.assertFalse((self.d/"sonuc.json").exists())
                else:
                    self.close()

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
