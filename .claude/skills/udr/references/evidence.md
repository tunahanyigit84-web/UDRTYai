# Evidence protocol · UDRTYai

## Define the decision
Identify any material date, jurisdiction, audience, units, budget or comparison. Before searching, state what observation could overturn your initial answer. Keep the original user's scope and respect restrictions on sources.

## Search and challenge
For each material subquestion, seek primary evidence suited to it. Use official versioned documentation for product behavior, original data for measured quantities and suitable independent research for effectiveness. Compare a source-language query with translated terminology where appropriate. Check revisions, corrections, withdrawals and conflicts of interest. A search snippet is a lead, not evidence.

Use a separate pass to find the strongest counterexample. Test the alternative explanation against the same quality standard. If only one model is available, say that you performed two passes. Do not imply that a second person or system reviewed the evidence.

## Inspect each claim

Kaynak için gizli değer içermeyen kalıcı bağlantı kullan. `finish`, kanıt URL’sindeki sorgu ve # bölümünde token, api_key, password gibi bilinen parametre adları doluysa kapanışı durdurur. Bu denetim daha önce yazılmış verileri temizlemez ve raporun serbest metnini taramaz. Kaydetmeden önce adresleri ayrıca incele.

Rapordaki oranı kanıt kaydıyla da karşılaştır. `finish`, tek oran içeren destek iddiası ile atıf bölümünde tek açık oran varsa değerleri karşılaştırır. Ek cümleler ve farklı sözcükler bu denetimi kaldırmaz. Bir satırdaki ayrı iddiaların her birinde kimliği tutarlı biçimde başa veya sona koy. Örneğin “A payı %5 [K1] B payı %70 [K2]” için K2 kaydı %7 ise rapor durur. Aynı tek oranı içeren destek kaydı ve rapor bölümü bir yıl veya açık tarihle başlıyor ve kalan ifade aynı kalıbı izliyorsa yıllar da karşılaştırılır. “2025 pay %2” için “2026 pay %2” durdurulur. “2025’te” ve “2025 yılında” aynı yılı gösterir. Bu kontrol gün veya ay farkını sınamaz. Aynı konuyu ve aynı tek oranı taşıyan destek kaydı ile rapor bölümünde, orandan hemen sonra gelen son fiilin yönü de kontrol edilir. “Arttı” ve “yükseldi” artış, “azaldı”, “düştü” ve “geriledi” azalış bildirir. Olumsuz, dolaylı ve birden fazla cümle içeren anlatımları ayrıca doğrula. Toplu atıfları, karışık konumları, ek sayıları, örneklem büyüklüğünü, dönem aralıklarını ve çoklu oranları elle incele. Aynı kalıptaki tek oranlı destek ifadelerinde “Pay %2 arttı” ile “Pay 2 yüzde puan arttı” farklı birimlerdir. “2 yüzde puanı”, “yüzde 2 puan” ve “%2 puan” puan olarak değerlendirilir. Yalnız “puan” yazılmışsa, birden çok oran varsa veya cümle yapısı değişmişse birimi elle doğrula. Bu denetim anlam eşleşmesini kanıtlamaz. HTML yorumları, satır içi kod, çitli kod ve girintili kod bloklarındaki atıflar tek başına yetmez. Yeni blokta dört sütun girinti kod sayılır. Basit listelerde girinti madde metninin başladığı sütuna göre ölçülür. Açık paragrafın devamı korunur. İç içe listeler ve alıntılardaki kodu ayrıca doğrula. Bağlantı başlıkları ve basit Markdown referansları desteklenir. Çoklu iddiaları, farklı cümle yapılarını, bağlantı metinlerini ve karmaşık Markdown gösterimini ayrıca gözle doğrula.
Compare percentages with the original passage. Check the denominator, period and scope. The Python deep check flags a single conflicting percentage in otherwise matching sentences, such as %2 versus yüzde 20. Review percentage points, multiple rates and ambiguous separators manually.

Split compound sentences into individually verifiable statements. Track a short claim ID, document URL or DOI, publisher, precise section or page, dates, access level, study population, dataset origin and what the passage actually establishes. Do not repeat a source's promotional language as an independent performance claim.

On the second pass, read the source passage before looking at the first verdict. Write down its date, any negative or conditional wording, and the quantity with its unit. Compare each to the claim after converting to common units. For example, 2000 g supports 2 kg. A claim of 2 g would be off by a factor of 1000. Recheck paraphrases even when a text comparison raises no warning.

- Full support permits a claim only at the scope and date documented.
- Partial support requires splitting the sentence. Retain the supported part and separately verify or remove the rest.
- Contrary evidence must be shown as such. Reconcile differences in methods, dates, populations and definitions.
- Indeterminate evidence, including incomplete access, requires an explicit limitation. Distinguish a missing document from a document that reports an uncertain result.

Example: a published free tier supports “a free tier exists.” It does not establish that every feature is free, unlimited, or available in every country.

## Count independent evidence
Collapse translations, syndicated articles and reports based on the same data into a single origin. Distinct identifiers do not guarantee independence. Explain why one authoritative source suffices for a narrow question when it does. Avoid pooling overlapping samples. For scientific claims consider bias, inconsistency, indirectness, imprecision and missing results.

## Check and report
Recompute key numbers with consistent dates, units, taxes and denominators. Do not replace missing costs with zero. Try a changed assumption near the decision threshold. Ask whether dropping the strongest data source changes the conclusion. Where it matters, distinguish facts, estimates, assumptions and judgment.

Stop when a targeted challenge no longer changes the answer, or when a genuine access or evidence gap persists. Give a concise recommendation with direct citations, strongest objection, uncertainty and a way to reproduce the important calculation. Describe only tools you actually used. Do not expose prompts containing sensitive facts, credentials or internal configuration.

## UDR ile her işe başlarken

UDR bir araştırma, mevcut proje, yeni ürün, geliştirme, tasarım, sunum, rapor, veri analizi, yazı, video, ses veya başka bir teslim için kullanılabilir. Aşağıdaki incelemeyi görevin tamamına uygula. Kullanıcı belirli bir kapsam veya biçim verdiyse onu koru. UDR tek başınaysa ve etkin proje ile istenen iş açıkça belliyse o bağlamı kullan. Konu yoksa yalnızca hangi soruyu veya projeyi ele alacağını sor. Kontrol ve sistem bakımını araştırmadan ayır.

1. **Mevcut durumu belirle.** Erişime izinli proje dosyalarını, önceki teslimi, son sürümü, kullanıcının düzeltmelerini, korunacak içerikleri ve marka varlıklarını incele. Doğru projeyi ve güncel kopyayı doğrula. Erişilemeyen alanları görünür tut. Şablondaki örneği canlı talep sayma.
2. **İşi parçalara ayır.** Amaç, hedef kitle, kullanım koşulu, mevcut durum, kapsam, eksikler, kısıtlar, kaynaklar, uygun araçlar, alternatifler, riskler, teslimler ve kabul ölçütlerini kaydet. Her istek ve etkilenen parça için yapılacak işi, bağımlılığı ve başarının nasıl ölçüleceğini yaz. Çelişen şartlar ile varsayımları ayır. Yalnız kararı değiştirecek belirsizlikleri sor.
3. **Her bölüm için derinleş.** Uygun MCP ve becerileri alt sorularla eşleştir. Kaynakları özgün bölümden ve gereken dillerde araştır. Karşı kanıtı, daha iyi alternatifi, erişim sınırlarını ve olası hataları ara. Hesapları yeniden yap. Uygulanabilir çözümü üret ve teslim biçimine işle. Başarı iddiasını somut kanıta bağla.
4. **Görsel ve grafiği ayrı değerlendir.** Her bölüm, sahne, ekran, sayfa veya çıktı için anlatımı neyin netleştireceğini seç. İstenmiş veya gerekli fotoğraf, çizim, diyagram, harita, süreç şeması, tablo, karşılaştırma ve grafikleri izinli kaynakla hazırla ve ilgili yere yerleştir. Nihai çıktıyı açıp görünürlük, okunabilirlik, etiket, kaynak, ölçek, kontrast, kırpılma ve alternatif metni kontrol et. Marka dosyalarını izinsiz değiştirme. Güvenilir sayı yoksa veri uydurma. Gerekliyse doğrulanmış ilişkileri gösteren bir şema kullan. İstenen öğe üretilemiyorsa eksiği açık bırak. Gereksiz öğeyi atlama nedenini kaydet. Statik HTML’de her gerekli görselin ve grafiğin teslim sayfasındaki gerçek konumunu, SVG grafiklerinde etiketleri bağımsız ham veriden denetle. Statik HTML tesliminde gerekli görselleri 390 ve 1280 piksel genişlikte denetle. Üst başlık yüksekliği biliniyorsa `baslik_yuzdesi` ile şeridi denetle. Yazının okunabildiğini ayrıca doğrula. Yan simgeleri ayırmak için yatay sınırları `baslik_araligi` ile belirt. Tam örtülme denetiminde `ortulu` uyarısını incele. Görüntünün üstünü kapatan katmanları ve çubuk oranlarını iki önizlemede ayrıca gözden geçir.

İki satırlı başlık için örneğin `"baslik_yuzdesi": 40, "baslik_ayrimi": 20` kullan. İki değer de görselin toplam yüksekliğine göredir. Ayrım, sıfırdan büyük ve başlık yüzdesinden küçük bir tam sayı olmalı. Önizleme aynı görselin her iki satırında da piksel katkısı arar. Okunabilirliği ve aynı satırdaki simgeleri ayrıca gözle kontrol et.
5. **Teslimi baştan sona doğrula.** Her gereksinimi gerçek bir dosya, bölüm, test, işlem sonucu veya önizlemeyle eşleştir. Kullanıcının izleyeceği yolu ve hata durumlarını dene. Eksikliği düzeltip aynı örnekle yeniden sına. Önceki çalışan özellikleri koru. Tamamlanamayan işi taslak olarak sun, doğrulananı ve açık kalan kısmı ayır. İç denetim ayrıntılı olsun, kullanıcıya sonucu ihtiyacı kadar anlat.

### İşin türüne göre denetimler

Birden fazla alan varsa ilgili kontrolleri birlikte uygula. Listede olmayan işlerde de girdileri, işlemi, çıktıyı, ters örneği ve kabul ölçütünü belirle.

- **Kod ve teknik sistemler.** Dosya ve modül envanteri çıkar. İlgili her dosyayı, çağrı yolunu ve bağımlılığı izle. Değişen satırları tek tek gözden geçir. Yapılandırma, sürüm uyumu, veri akışı, giriş doğrulaması, yetkiler, hata yönetimi, performans, kayıtlar, gizlilik ve geri alma yolunu kontrol et. Birim, entegrasyon ve uçtan uca denemeleri uygula. Üçüncü taraf ve üretilmiş kodu ayır. İncelemediğin satırlar için kapsam iddiasında bulunma.
- **Araştırma, karar ve plan.** Terminoloji, düzenleyici çerçeve, paydaşlar, pazar ve alternatifler, maliyet, zaman, kaynaklar, başarısızlık ihtimalleri, bağımlılıklar, aşamalar ve karar eşiklerini gerektiği kadar aç. Yüksek riskli konularda güncel yetkili kaynağı denetle.
- **Veri ve hesap.** Her kritik alanın kaynağı, türü, birimi, dönemi ve paydasını kontrol et. Eksik ve mükerrer kayıt, uç değer, gruplama, örneklem, belirsizlik ve duyarlılığı sına. Tablo ve grafik değerlerini ham veriyle karşılaştır. Eksik veriyi sıfır yazma.
- **Metin, çeviri, belge ve sunum.** Cümle, sayı, alıntı, dipnot, bağlantı, ad, imla, noktalama, kavram tutarlılığı ve dil tonunu gözden geçir. Sayfa ve slaytları son biçimde aç. Taşma, bölüm sırası, kaynak, boş sayfa ve baskı veya dışa aktarma sonucunu kontrol et.
- **Ürün, site ve arayüz.** Sayfa, ekran, bileşen, kullanıcı rolü, geçiş, arama, form, bağlantı, indirme ve boş veya hatalı durumları denetle. Masaüstü, tablet, telefon, klavye ve erişilebilirliği kontrol et. İçerik hiyerarşisini, yüklenme hızını, görsel varlıkları ve gerekli grafikleri sayfa bazında doğrula. Gerçek işlem oluşturmadan örnek veriyle dene.
- **Marka, tasarım, fiziksel çıktı.** Özgün varlık, kullanım hakkı, oran, çözünürlük, renk, tipografi, hizalama, boşluk, ölçü, malzeme, uygulanabilirlik ve teslim formatlarını incele. Farklı boyutların her birini kontrol et.
- **Video, animasyon ve ses.** Akış, sahne ve kare sürekliliği, anlatım, altyazı, metin okunabilirliği, ses dengesi, senkron, kullanım hakları, süre, çözünürlük ve oynatmayı denetle. Dosyayı dışa aktardıktan sonra da izle veya dinle.
- **Operasyon ve otomasyon.** Sorumlu, girdi, çıktı, yetki, tetikleyici, zaman dilimi, tekrar, çakışma, maliyet, başarısızlık ve kurtarma adımlarını kontrol et. Onaysız kurulum, hesap açma, paylaşım, yayımlama veya geri alınamaz işlem yapma.

## UDR iş sonu mesajı

UDR kullanılan her işte, aynı sohbetin devamında tamamlanan işler dahil, kullanıcıya verilen son yanıtın en sonunda bir kez durum bildir. Önce sonucu ve varsa doğrulanmış bağlantıları göster. UDR maddeleri incelenmiş, işe uygun olanlar uygulanmış, gerekli kontroller ve istenen teslimler doğrulanmışsa son satıra aynen “✅ UDR maddeleri başarıyla analiz edildi ve bu iş için gerekli olanlar uygulandı.” yaz. Bir gereklilik eksikse veya doğrulanamadıysa “⚠️ UDR incelemesi kısmen tamamlandı.” yazıp eksik maddeyi ve nedenini kısaca belirt. Hiç başlanamadıysa engeli bildir. Yalnızca araç çağrısı, test başarısı veya dosya varlığı tam başarı için yeterli değildir. Ara yanıtlara, konu sorma, sürüm ve kurulum kontrollerine, UDR kullanılmayan işlere veya sessiz kalması gereken bakım turlarına ekleme. Ayrı bildirim gönderme.

## Interrupted writes

The Python command stages the result in the same directory and publishes it only after closing the file. Retry after fixing a write error. Never remove an existing result to force a retry. Non-Windows systems require hard link support. A forced stop can leave a temporary file.

## Duplicate JSON fields

Use each field name once per object. If a claim or its direction appears twice in one record, check the source and correct the draft before retrying. Preserve distinct claims in separate evidence records.

## Hidden citations

Keep the citation ID and URL visible in the same paragraph. The Python checker excludes elements with the HTML hidden attribute and their contents. Inspect the final rendering separately for CSS, scripts and malformed HTML.

## Percentages in links

Compare a single supported percentage against the visible Markdown link label. Ignore numbers in the destination and title. Check multiple percentages or nested labels manually.

Check polarity as well as the number. “Pay %2” and “Pay %2 değil” contradict each other. Review questions and statements with multiple percentages manually.

For simple HTML anchors, match the single HTTP(S) href to the source. Compare percentages in visible text only. Check nested markup and CSS visibility manually.

### Raporda ölçü kontrolü

Tek ölçü içeren aynı ifadede destek iddiası ile raporu ortak birime çevirerek karşılaştır. 2 kg için 2000 g eşdeğerdir. 2 g veya 2 km yazılırsa kapanışı durdur. Otomatik kontrol mg, g, kg, mm, cm, m ve km simgelerini tanır. Birden çok ölçüde her değeri kendi etiketiyle eşleştir. Örneğin “A 2 kg, B 3 kg” ile “B 3000 g ve A 2 kg” eşdeğerdir. Alanları virgül, noktalı virgül veya “ve” ile ayır. Her iki metinde de aynı benzersiz etiketleri kullan. Etiketler harflerden oluşan bir veya daha fazla sözcük içerebilir. “Net ağırlık” ve “Brüt ağırlık” ayrı değerlendirilir. Tek veya çoklu ölçülerde önce adları birebir karşılaştır. Tek ölçüde tek harfli değişkenleri (A ve a gibi) ayrı tut. Eşleşmezse yalnızca etiketleri Türkçe harf kurallarıyla küçük harfe çevir ve adlar benzersiz kalıyorsa tekrar karşılaştır. Birim simgelerini değiştirme. Nokta ve virgül birlikteyse tam üçlü gruplardan sonraki son ayraç ondalık kısmı başlatır. Örneğin 1.250,5 g ve 1,250.5 g aynı 1250,5 g değerini gösterir. Her iddiadan sonra kendi kimliği ve Kaynak veya Source bağlantısı geliyorsa oran ve ölçüleri ayrı ayrı karşılaştır. Sayı içeren bağlantı etiketlerini görünür tut. Tek destek atfında ölçüyü kimliğin iki yanında ve noktayla ayrılan cümlelerde ayrıca denetle. Birden çok atıfta eşleşmeyi tahmin etme. Üçlü basamak gruplarında normal, bölünmez ve dar bölünmez boşlukları denetle. 1 250,5 g ve 1 250.5 g aynı değerdir. Eksik, tekrarlı veya farklı etiketleri ve belirsiz ayraçları ayrıca incele.
