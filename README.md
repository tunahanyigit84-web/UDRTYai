<p align="center">
  <img src="assets/UDRTYai-logo.jpg" width="168" alt="Siyah zeminde beyaz TY imzası ve mavi AI harfleri">
</p>
<h1 align="center">Ultra Deep Research TY ai</h1>
<p align="center"><b>Kaynağı bul. İddiayı sına. Belirsizliği göster.</b></p>
<p align="center">
  <a href="docs/UDRTYai-Nedir.pdf">UDRTYai nedir? (PDF)</a> ·
  <a href="docs/UDRTYai-Nedir.png">Görseli aç</a> ·
  <a href="install/UDRTYai-Claude.zip">Claude becerisi</a> ·
  <a href="docs/UDRTYai-Manifesto.pdf">Manifesto</a> ·
  <a href="docs/UDRTYai-Kullanim.md">Python rehberi</a> ·
  <a href="LICENSE">MIT</a>
</p>

**UDRTYai v6.6**, Codex ve Claude ile çalışan açık kaynaklı bir araştırma ve proje inceleme aracıdır. Kaynakları karşılaştırır, çelişkileri gösterir ve doğrulayamadığı noktaları açıklar.

## Codex veya Claude Code ile başla

[![Codex ve Claude Code bağlantı şeması](docs/UDRTYai-Baglanti.png)](docs/UDRTYai-Baglanti.png)

Proje klasörünü seçtiğin uygulamada aç. İki uygulamayı birlikte çalıştırman gerekmez.

| Uygulama | Başlangıç dosyası | Örnek mesaj |
|---|---|---|
| Codex | [AGENTS.md](AGENTS.md) | `UDR Ücretsiz planın sınırlarını araştır.` |
| Claude Code | [CLAUDE.md](CLAUDE.md) | `/udr Ücretsiz planın sınırlarını araştır.` |

Her UDR araştırmasında asistan önce erişilebilir MCP ve Skill listesini tarar, konuya göre karşılaştırır ve seçimini kısaca açıklar. Erişim sınırları geçerlidir.

Her iki yol da [UDR becerisini](.claude/skills/udr/SKILL.md) kullanır. Uygulamalar hesap veya oturum bilgilerini birbirine aktarmaz.

Araştırma, yazılım, veri, içerik, medya ve diğer projelerde asistan önce mevcut durumu, eksikleri ve kabul ölçütlerini inceler. İşin sonunda çıktıyı her gereksinime göre sınar. Görseller ve grafikler için ayrı karar verir. Statik HTML’de görsel yolları ve basit SVG grafiklerinde etiketler, bildirilen çıktı ve ham veri dosyalarıyla karşılaştırılabilir. [Kapsam ve teslim kontrolleri](.claude/skills/udr/references/evidence.md)

UDR iş bittiğinde son satırda durumu bildirir. Eksik bir gereklilik varsa hangisinin neden tamamlanamadığını açıklar. Statik HTML görselleri `finish --onizleme` ile iki genişlikte sınanabilir. Tamamen örtülen bir görsel iki filtreyle aynı kareyi verirse denetim durur. Başlığın üst şeritte kapladığı yüzde biliniyorsa [başlık denetimini](docs/UDRTYai-Kullanim.md) açabilirsin. Yan simgeleri dışarıda bırakmak için başlık alanının yatay sınırlarını da belirleyebilirsin. Kısmi örtülmeyi ayrıca gözle kontrol et.

Python denetleyicisi isteğe bağlıdır. Sürümü görmek için `python3 -B UDRTYai.py --version` çalıştır. Yeni paket yayımlandığında önceden indirilen kopyalar değişmez.

**Sürüm kontrolü** · `UDR sürüm` kullandığın kopyanın sürümünü gösterir. Kendi doğrulanmış Drive yayınına bağlı bir başlatıcın varsa her çağrıda o yayını yeniden oku. `python3 -B UDRTYai.py guncel KLASÖR` ayrı bir Drive kopyasının yedi dosyasını SURUMLER.md ile karşılaştırır. Bu komut ağ bağlantısı kurmaz. Yalnızca dosyaların birbiriyle tutarlılığını denetler. Bu taşınabilir paket kişisel Drive dağıtımı içermez.

> **Örnek** — UDR İki uygulamanın ücretsiz paketlerini resmî belgelerden karşılaştır. Kullanım sınırlarını, istisnaları ve kontrol tarihini göster.

## Claude’a kur

1. [UDRTYai-Claude.zip](install/UDRTYai-Claude.zip) dosyasını aç ve **Download raw file** düğmesiyle indir. ZIP’i çıkarmadan sakla.
2. Claude’da **Plugins → Add → Upload plugin** yolunu izle. Eski arayüzde **Customize → Skills → + → Create skill → Upload a skill** seçeneğini kullan.
3. İndirdiğin ZIP’i seç. Beceriyi etkinleştir ve yeni bir sohbette `UDR kontrol` yaz. Ardından kendi sorunu `UDR` ile başlat.

Beceri yükleme seçeneği görünmüyorsa dosya oluşturma ve kod çalıştırma ayarlarına veya kuruluş izinlerine bak. Menüler sürüme göre değişebilir. [Claude’un resmi kurulum kılavuzu](https://support.claude.com/en/articles/12512180-use-skills-in-claude)

## Claude Code

Bu depoyu klasör olarak aç. [Proje becerisi](.claude/skills/udr/SKILL.md) hazırdır. Aşağıdaki komutla çağırabilirsin.

```text
/udr Bir ürünün ücretsiz olması sınırsız kullanılabildiği anlamına gelir mi? Belgelerdeki istisnaları araştır.
```

Kendi projelerinin tamamında kullanmak için `.claude/skills/udr` klasörünü içeriğiyle birlikte kişisel `~/.claude/skills/udr` konumuna kopyala. Windows’ta karşılığı `%USERPROFILE%\.claude\skills\udr` klasörüdür. Aynı isimde bir becerin varsa üzerine yazmadan önce içeriğini karşılaştır. [Claude Code beceri rehberi](https://code.claude.com/docs/en/skills)

## Codex

Bu depoyu proje olarak aç ve mesajını `UDR` ile başlat. [AGENTS.md](AGENTS.md) aynı araştırma yöntemine yönlendirir. Projedeki bu ayar diğer sohbetlerdeki genel tercihlerini değiştirmez.

## UDR yeni araçları kurar mı?

Bu paketteki Python aracı, kaydedilen deneme sonuçlarını karşılaştırır. Bilgisayara MCP sunucusu veya beceri kurmaz. Claude becerisi, kurulumdan önce onay ister. Bir aracı ancak bağlantısını ve örnek çıktısını doğruladıktan sonra çalışıyor olarak kaydet.

## Sonuç nasıl denetlenir?

- Aynı veriyi aktaran haberler tek kökene bağlanır. Birbirinden bağımsız bulgular ayrıca belirtilir.
- Bir kaynak “ücretsiz” diyorsa “sınırsız” iddiası için ayrı kanıt aranır.
- Karşıt veya kısmi bulgular raporda açıkça işaretlenir. Gerekirse önerinin hangi koşulda değişeceği açıklanır.
- Web, MCP ve belge erişimi kullanılan uygulamaya bağlıdır. Kurulum kişisel Drive bağlantısı, dış hesap, arka plan otomasyonu veya ücretli servis eklemez.
- Python aracı kayıtların tutarlılığını kontrol eder. Bir kaynağı açıp anlamını değerlendirmek araştırmayı yapan kişiye veya asistana aittir.

## Geliştirme ve doğrulama

Python 3.9+ yeterlidir. Windows’ta `python3` yerine `py -3` kullanabilirsin.

```sh
python3 -B -m unittest discover -v
python3 -B tools/package_skill.py --check
```

Beceriyi değiştirdiysen ZIP’i `python3 -B tools/package_skill.py` ile yeniden oluştur. Deneylerini kişisel veri içermeyen örneklerle paylaş. Gerçek raporları ve kimlik bilgilerini depoya ekleme.

## Manifesto

Ultra Deep Research TY ai ile her soruda önce neyi bilmemiz gerektiğini belirleriz. İddiaları özgün kaynaklarına kadar izler, farklı dillerde karşı kanıt arar ve çelişkileri açıkça gösteririz. Amacımız, herkesin bir sonuca nasıl ulaşıldığını görebilmesi, onu sınayabilmesi ve yeni kanıt geldiğinde fikrini değiştirebilmesidir.

[MIT lisansı](LICENSE) · Bu proje bağımsızdır. Claude ve Codex adları uyumluluğu belirtir.
