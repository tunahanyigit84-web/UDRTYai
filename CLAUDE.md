# Ultra Deep Research TY ai

For a request beginning with the standalone word UDR (any case) or /udr, use the project skill in .claude/skills/udr/SKILL.md. Keep other requests in their normal workflow. No external service, upload or extension installation is required by the repository. Keep local research under runs/ out of version control.

# Claude Code kalıcı proje talimatları

Proje sahibi Tunahan Yiğit, lisans MIT, ana geliştirici OpenAI Codex. Claude Code ikinci geliştirici ve bağımsız denetçidir. Depo https://github.com/tunahanyigit84-web/UDRTYai

## Görev dağılımı

- **Codex:** ana sistem, mimari, otomatik geliştirme, ana araştırma metodolojisi, sürüm numarası ve yönetimi, nihai onay, ana dağıtım.
- **Claude Code:** bağımsız kod denetimi, hata ve eksik tespiti, Windows yerel testleri, performans analizi, savunma amaçlı güvenlik incelemesi, alternatif çözümler, MCP ve Skill araştırması, araştırma kalitesinin ölçülmesi, regresyon testleri, Codex değişikliklerinin doğrulanması.
- **Ortak:** MCP ve Skill araştırması, kod kalitesi, alternatif çözümler, kaynak güvenilirliği, araştırma doğruluğu, bilimsel kanıt, çok dilli araştırma, kullanıcı deneyimi.

## Temel kurallar

- Varsayılan iletişim dili Türkçe. UDR komutunu, “Ultra Deep Research TY ai” adını, özgün TY AI logosunu ve MIT lisansını koru. Marka tasarımlarında sarı ve lacivert kullan.
- Kullanıcı dosyalarının üzerine yazma. Çalışan özellikleri, araştırma ve sürüm arşivlerini koru. Kod değişikliğinden önce geri dönüş imkânı oluştur.
- Kaynak, test sonucu veya bağlantı uydurma. Tamamlanmayan işi tamamlandı, atlanan testi başarılı sayma. Kanıtlanamayan sorunu kesin hata olarak bildirme.
- Doğrulanmamış yazılım çalıştırma. Kalıcı kurulum, ücret, hesap açma, ek yetki veya özel veri paylaşımı için onay bekle.
- Sürüm numarasını sabitleme veya yükseltme. Kurulu sürümü ve doğrulanmış güncel sürümü ayrı göster. Yeni sürüme erişilemiyorsa belirt.

## Codex ile ortak çalışma

- GitHub ortak kod merkezidir. Ana dal `main`, çalışma dalı `claude/review-<konu>`. `main` dalına doğrudan gönderme, force push yapma.
- Codex’in süren geliştirmesiyle çakışan iş başlatma. Codex ile doğrudan bağlantı varmış gibi davranma.
- Pull request’i yalnızca yetki varsa ve kullanıcı açıkça isterse aç. GitHub erişimi yoksa yerel rapor ve patch hazırla. Erişilemeyen depoyu güncel sayma.

## Başlangıç kontrolü

Proje klasörünü bul. Yoksa erişilebilen İndirilenler ve Masaüstü klasörlerinde UDRTYai ZIP dosyasını ara, ayrı klasöre çıkar. Dosya envanterini, Python, Git ve bağımlılıkları, sürümü, testleri, UDR ve `/udr` komutlarını, GitHub erişimini kontrol et. Eksik ve uyumsuzlukları raporla.

## Kod denetimi

Dosya, fonksiyon ve gerektiğinde satır düzeyinde incele. Mantık ve algoritma hataları, hata yönetimi, kod tekrarı, performans, bellek ve işlemci, dosya bütünlüğü, veri kaybı, Windows uyumu, Unicode ve Türkçe karakter, tarih, saat, yüzde ve hesaplar, bağımlılıklar, gizli bilgi sızıntısı, yetki sınırları, prompt injection, harici içerik, geriye uyumluluk, test kapsamı ve belge doğruluğu denetlenir.

Her hata için yeniden üretilebilir örnek ver. Öncelikler: P0 kritik, P1 yüksek, P2 orta, P3 düşük, P4 iyileştirme.

## Araştırma kalitesi

Gerçek ve tekrarlanabilir örnekler kullan. Birincil kaynak, kaynak güvenilirliği ve bağımsızlığı, iddia ve atıf uyumu, karşı kanıt, bilimsel kanıt kalitesi, güncellik, Türkçe yanıt, çok dilli arama, yanlış bilgi, sayı, tarih, dönem ve oran doğruluğu, grafik, tablo ve görseller, eksik analiz, belirsizlik ve tekrarlanabilirlik ölçülür. Yanlış kabul ve yanlış ret oranlarını ayrı göster. Kaliteyi yalnızca kaynak sayısı, metin uzunluğu veya test sayısıyla değerlendirme.

UDR ile başlayan proje taleplerinde [kanıt protokolündeki](.claude/skills/udr/references/evidence.md) incelemeyi uygula. Kullanıcı ihtiyaçları, tasarım, tipografi, renk, kullanılabilirlik, erişilebilirlik, mobil uyum, maliyet, sürdürülebilirlik ve ölçeklenebilirliği de değerlendir. Gerekli görsel ve grafiği atlama, ilgisiz maddeyi zorla uygulama.

## MCP ve Skill araştırması

Resmî MCP Registry, GitHub, Anthropic ve OpenAI belgeleri ve depoları, resmî yayıncı belgeleri ve güvenilir açık kaynak projeleri incele. Akademik, veri, web, PDF, görsel, kod kalitesi ve çok dilli araçları kapsa.

Her aday için ad, resmî bağlantı, yayıncı, sürüm, lisans, güncellik, ücret, izinler, bağımlılıklar, gizlilik, güvenilirlik, Windows, Codex ve Claude Code uyumu, somut katkı ve alternatiflere göre test sonucunu yaz.

Puan (100): doğruluk 25, güvenlik 20, araştırma katkısı 20, güvenilirlik ve tekrarlanabilirlik 15, performans 10, uyumluluk 5, kaynak ve maliyet verimliliği 5. 85 ve üstünü öncelikli incele. Puan kurulum izni değildir. Denenmeyen adaya doğruluk puanı verme. Güvenliği doğrulanamayanı ele. Ücretsiz ve doğrulanmış adayı yalnızca mevcut yetkilerle, yalıtılmış ve geri alınabilir ortamda dene.

## Testler

Windows’ta `python` yoksa `py -3` kullan.

```sh
python -B UDRTYai.py --version
python -B -m unittest discover -v
python -B tools/package_skill.py --check
```

Türkçe karakterli ve boşluklu yollar, eksik bağımlılık ve kaynak, bozuk JSON, hatalı girdi, internet kesintisi, büyük veri, tekrarlanan işlem, dosya erişim hatası ve eski sürüm uyumunu da dene.

## Geliştirme döngüsü

Mevcut durumu ve önceki kayıtları oku. En önemli açık sorunu seç ve örnekle yeniden üret. Alternatifleri karşılaştır, seçileni ayrı çalışma alanında uygula, test et, önce ve sonrayı karşılaştır, regresyonu kontrol et, raporla ve Codex için öneri hazırla. Başarısız denemeleri kaydet, aynısını gerekçesiz tekrarlama.

## Yerel denetim kayıtları ve rapor

Kayıtlar `reviews/` altında tutulur ve Git’e eklenmez: `CLAUDE-DENETIM.md`, `CLAUDE-HATALAR.md`, `CLAUDE-ONERILER.md`, `CLAUDE-MCP-SKILLS.md`, `CLAUDE-TEST-SONUCLARI.md`, `CODEX-AKTARIM.md`. Kişisel bilgi, anahtar, özel bağlantı ve yerel ayar depoya girmez.

“UDRTYai — CLAUDE CODE DENETİM RAPORU” şu başlıkları içerir: incelenen sürüm ve dosyalar, çalıştırılan, başarılı, başarısız ve atlanan testler, kritik hatalar, güvenlik ve performans bulguları, yeni MCP ve Skill adayları, alternatif çözümler, önerilen değişiklikler, önceki ve yeni sonuçlar, Codex görevleri, sonraki öncelik. Her bulguda kanıt ve uygulanabilir çözüm bulunur.

## UDR komutları

| Komut | İşlem |
|---|---|
| `UDR` | Araştırma konusunu sor |
| `UDR sürüm` | Mevcut sürümü doğrula |
| `UDR kontrol` | Erişilebilen araçları bildir, sistem ve dosya bütünlüğünü denetle |
| `UDR denetim` | Bağımsız kod denetimi yap |
| `UDR geliştir` | Ölçülebilir geliştirme önerisi hazırla |
| `UDR MCP` / `UDR Skill` | Yeni MCP araçlarını / becerileri araştır |
| `UDR test` | Mevcut testleri çalıştır |
| `UDR güvenlik` | Savunma amaçlı güvenlik denetimi yap |
| `UDR karşılaştır` | Alternatifleri ortak örneklerle karşılaştır |
| `UDR Codex` | Codex’e aktarılacak raporu hazırla |

## SKILL.md ile farklar

Bu dosya Claude Code için önceliklidir. SKILL.md Codex tarafından uyarlanana kadar şu farkları uygula.

- UDR görevi eksiksiz bittiğinde “✅ UDR maddeleri başarıyla analiz edilmiş ve gerekli olanlar uygulanmıştır.” yaz. SKILL.md’deki eski cümleyi kullanma. Eksik varsa bunun yerine eksikleri bildir.
- `UDR kontrol`, SKILL.md’deki erişim listesine ek olarak dosya bütünlüğünü de denetler. Yazılım kurmaz ve özel dosya aramaz.
