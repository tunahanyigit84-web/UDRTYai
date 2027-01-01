# UDRTYai ile araştırma kaydı

En kolay kullanım Claude becerisidir. Bu sayfa ayrıca kayıt tutmak ve denetlemek isteyenler içindir. Python programının yaptığı işlemler yereldir. İnternetten kaynakları sen veya yetkili asistan toplarsınız. Python kodu kendi başına model çağırmaz, hesap açmaz ve MCP kurmaz.

## Zorunlu MCP ve Skill taraması

İlk bağımsız sözcüğü UDR olan her araştırma ve proje isteğinde, büyük küçük harf ayırmadan, esas işe başlamadan önce bu taramayı kendin yürüt. Claude Code’da /udr için de aynı kural geçerli. Önceki oturumun listesini kullanma. Yalnız UDR için konuyu sor. Sürüm ve kontrol komutlarını kendi kurallarına göre işle, araştırma başlatma.

1. İşi alt sorulara ayır. Oturumda erişilebilen tüm MCP araçlarını ve becerileri son sayfaya kadar listele. Ad ve açıklamaları her alt soruyla eşleştir. İlgili becerilerin talimatını oku. İzinli kataloglarda konuya uygun yeni adayları genel terimlerle ara. Özel veri gönderme. Liste eksikse veya katalog kapalıysa bunu belirt.
2. Aynı işi yapan güvenli ve izinli adayları aynı hassas olmayan, cevabı bilinen örnekle karşılaştır. Doğruluk, kapsam, güncellik, güvenilirlik ve tekrar başarısına göre görev başına en iyi olanları gerçekten kullan. Farklı kanıt veya denetim sağlayanların tümünü uygula. Kullanılmayan, başarısız ve erişilemeyenleri nedenleriyle ayır. Ölçüm yoksa üstünlük iddia etme. Bu kural kurulum veya ek izin vermez.
3. İlgili araç yoksa resmî katalog ve yayıncı belgelerinde alternatif ara. Katalog, web veya oturum erişimi yoksa sınırlamayı açıkça kaydet. Yetkili alternatiflerle devam et. Görünmeyen aracı yok sayma. Hiçbir uygun aday bulunamıyorsa eksik yeteneği belirt.
4. Python ile yeni kayıt açarken iki türü de içeren --oturum ve --kapsam dosyaları zorunlu. Bağımsız katkıları kapsama koy. Karşılaştırılabilir grupların her biri için ayrı --pilot DOSYA geçir. Program ölçülen kazananları kapsama ekler. Pilotun kazananı yoksa eksikliği kaydet. Sonuçta tek kısa satırda kullanılan MCP ve becerileri, gerekçeyi ve varsa sınırı belirt. Salt keşif kullanım değildir. Kısa işlerde de tara, açıklamayı kısa tut. Zorunlu adım doğrulanamıyorsa tam başarı bildirme.

## İlk deneme

Önce aşağıdaki oturum.json ve secim.json dosyalarını gerçek taramayla hazırla. Depo kökünde çalıştır.

```sh
python3 -B UDRTYai.py plan genel
python3 -B UDRTYai.py start genel --oturum oturum.json --kapsam secim.json
```

İlk komut tamamlanmış yerel kayıtları inceler. İkincisi `runs/` altında yeni çalışma başlatır ve dizin yolunu yazdırır. Araştırma türleri `genel`, `bilim`, `teknoloji` ve `fiyat`. Tüm seçenekler için `python3 -B UDRTYai.py start --help` kullan.

- `plan.json` öncelik ve adayları gösterir.
- `veri.json` içinde `soru`, `ders`, `kanit` ve beş denetim alanını doldur. Kusur görülmeyen denetimlere `OK` yaz. Birden çok kaynak aynı iddiayı sınadığında ayrı satırlarda aynı kimlik ve metni koru.
- `rapor.md` içinde her kritik iddia için kimliği ve aynı paragrafta gerçek bağlantıyı kullan. Biçim örneği `[K1] İddia. [Kaynak](https://example.org)`. Örnek adresi gerçek kanıt sayma.
- `araclar.json` kayıtlı araç adlarını ve kullanımlarını içerir. Yalnızca gerçek eylemleri kaydet. Oturum listesini alamıyorsan kısıtı belirt.

### Programla başlangıç ve teslim kontrolü

Yeni komut satırı çalışmalarında `start` ile `veri.json` içinde `proje` açılır. `inceleme` altındaki 12 alanı gerçek bulgularla doldur. `medya.gorsel` ve `medya.grafik` için ayrı ayrı `gerekli` değeri ve `neden` yaz. Başlamadan `python3 -B UDRTYai.py hazirlik CALISMA_DIZINI --oturum OTURUM_DOSYASI` çalıştır. Oturum dosyası kullanılmadıysa bu seçeneği çıkar. Bulgular değişirse planı güncelle.

Her gereksinim için `kontroller` listesine `gereksinim`, `tamam` ve somut `kanit` koy. Her gerekli medya için `dosyalar` içine örneğin `{"dosya":"medya/akis.svg","kaynak":"Onaylı süreç kaydı","konum":"Bölüm 2","kontrol":"Önizlemede tüm adımlar okunuyor"}` yaz. Rapora `![Başvuru süreci](medya/akis.svg)` biçiminde ekle. Dosya adı sade ve göreli olsun. Asıl teslim bir site, sunum veya video ise son hâlini aç, güvenli bir yerel önizleme kullan ve gerçek konumu yaz. Özel verileri ekran görüntüsüne alma. Gerekmeyen türün dosya listesi boş kalır.

Statik HTML teslimlerinde her medya kaydına `"cikti":"ozet.html"` ekle. İlgili sayfadaki göreli `img src` yolunu kullan. Rapor bağlantısı tek başına HTML yerleşimini kanıtlamaz. Basit, tek serili SVG grafiklerinde `"ham_veri":"adet.json"` ekle. Kaynağı doğrulanmış veriden ayrı üret, grafik etiketlerinden geri türetme. Örneğin `{"Ocak":12,"Şubat":18}` için SVG’de her kategori ayrı bir `text` öğesinde `Ocak: 12` ve `Şubat: 18` olarak yer alsın. Her etiket tekil, her değer sayısal olmalı. Birim ve dönemi de ayrıca doğrula.

`finish` SVG’nin XML yapısını, bildirilen HTML’deki görsel yolunu ve belirtilen JSON’daki değerlerle SVG metinlerini sınar. `sonuc.json` içindeki `proje.medya_denetimi` alanında `html` ile `ham_veri` denetimlerinin sayısı bulunur. Sıfır, o denetimin yapılmadığını gösterir. Eski kayıtlarda bu iki giriş alanı aranmaz. Diğer biçimlerde, dinamik sayfalarda ve farklı grafik türlerinde gerçek çıktıyı açarak elle denetle ve konumuyla birlikte kaydet. Tüm teslimlerde CSS görünürlüğünü, kırpılmayı, çubuk oranlarını ve eksen ölçeğini son önizlemede kontrol et. Doğrulanamayan maddeleri açık bırak.

Statik HTML çıktısı bildirildiğinde önceden kurulu, güvenilir Python Playwright ve Chromium varsa kapanış komutuna `--onizleme` ekle. Örneğin `python3 -B UDRTYai.py finish DIZIN --onizleme` çalıştır. Oturum dosyası kullanılıyorsa `--oturum SON_DOSYA` seçeneğini de koru. Tarayıcı kaynakları yerel kopyadan okur, sayfanın betiklerini çalıştırmaz. Yerel CSS kullan. Her bildirilen görsel için 390 ve 1280 piksel genişlikte en az bir tam görünen örnek aranır. Gizlenen, kırpılan ya da yüklenemeyen öğede kapanış durur. Başarılı ölçümler `sonuc.json` içindeki `proje.ekran` alanında listelenir.

Başlık görselin üstünde ayrı bir şeritteyse ve yüksekliği biliniyorsa HTML medya kaydına örneğin `"baslik_yuzdesi":20` ekle. 1 ile 99 arasında tam sayı ve `--onizleme` gerekir. Bu seçenek, iki filtreyi tam kare yerine üstteki belirtilen yüzdeye uygular. İki genişlikte de en az bir örnekte bu alanın ekrana katkısı olmalı. Şerit tümüyle örtülürse veya saydamsa `baslik_ortulu` uyarısı verir. Başlığın yanında simge varsa aynı kayda isteğe bağlı `"baslik_araligi":[20,80]` ekleyebilirsin. Bu örnekte denetim soldan %20 ile %80 arasını kapsar. Sınırlar 0 ile 100 arasında artan iki tam sayı olmalı. Yükseklik olmadan aralık kullanılamaz. Aralık verilmezse şeridin tamamı ölçülür. Seçilen alan içindeki başka bir çizim sonucu etkileyebilir. Metni ve okunabilirliği ayrıca gözle denetle.

İki satırlı başlık için örneğin `"baslik_yuzdesi": 40, "baslik_ayrimi": 20` kullan. İki değer de görselin toplam yüksekliğine göredir. Ayrım, sıfırdan büyük ve başlık yüzdesinden küçük bir tam sayı olmalı. Önizleme aynı görselin her iki satırında da piksel katkısı arar. Okunabilirliği ve aynı satırdaki simgeleri ayrıca gözle kontrol et.

Düz `finish` yapısal denetim yapar. Tarayıcı kullanılamıyorsa iki genişliği elle incele ve sınırı bildir. Doğrulanamayan teslimi açık bırak. Önizleme, aynı görsel alanını geçici siyah ve beyaz filtrelerle karşılaştırır. İki kare aynıysa görselin ekrana katkısı doğrulanamaz. Aynı dosyanın başka bir görünür örneği de yoksa `ortulu` uyarısı kapanışı durdurur. Tamamen saydam görsel de bu uyarıyı verebilir. Kısmi örtülme, hareket, filtrelerin katman sırasına etkisi, karmaşık maskeler ve grafik oranları için elle kontrol gerekir. Son görünümü ayrıca incele.

`finish` eksik inceleme, açık kabul maddesi, eksik dosya, yanlış dosya imzası veya raporda eksik görsel bağlantısı varsa kapanışı durdurur. Dosya ve kayıt denetimi, görselin gerçek çıktıda yer aldığını, kalitesini veya anlatımın doğruluğunu tek başına garanti etmez. Son hâli ayrıca incele. Önceki çalışmaların biçimi korunur. Python yoksa aynı adımları elle uygula.

Kapanışta `DIZIN` yerine programın verdiği çalışma yolunu kullan.

```sh
python3 -B UDRTYai.py dokum DIZIN --oturum son.json
python3 -B UDRTYai.py finish DIZIN --oturum son.json
```

Başarılı kapanışta `sonuc.json` oluşur. Kapanan kayıtların üzerine yazılmaz. Ham raporlar `runs/` altındadır. Bu dizin Git takibinin dışında tutulur.

## Kapsam ve ikinci okuma

Aşağıdaki biçimlerde güncel verilerle iki JSON dosyası hazırla. Örnekler yalnızca biçimi gösterir. Gerçek tarama zamanını ve durumunu kullan.

`oturum.json`

```json
{
  "zaman":"2026-01-01T10:00:00Z",
  "tarama":[
    {"tur":"mcp","kaynak":"oturum","adlar":["ornek_arac"],"durum":"tam"},
    {"tur":"skill","kaynak":"oturum","adlar":[],"durum":"erisilemedi"}
  ],
  "kullanim":[]
}
```

`secim.json`

```json
{"mcp":["ornek_arac"],"skill":[]}
```

```sh
python3 -B UDRTYai.py start genel --derin --oturum oturum.json --kapsam secim.json
python3 -B UDRTYai.py finish DIZIN --oturum son.json
```

`son.json` ilk zaman ve tarama listelerini korur. Gerçekleşen işlemleri `kullanim` listesine ekle. Örnek biçim `{"tur":"mcp","ad":"ornek_arac","asama":"kaynak","durum":"kullanildi"}`. Denemeler ve hatalar başarılı sayılmaz. Kullanılamayan seçili araçları `engeller` listesinde gerekçelendir. Kapsam dışı hassas bilgi veya anahtar kaydetme.

Derin araştırmada her kanıtta kaynağın somut bulgusunu `dayanak` alanına yaz. `ikinci_okuma` ve `yon` alanları aşağıdaki gibi eşleşmelidir.

| İkinci okuma | Yön | Karar |
|---|---|---|
| tam | destek | Yalnız kanıtın kapsadığı ifadeyi koru |
| kismi | belirsiz | İddiayı böl ve yeniden incele |
| karsi | karsi | Karşı kanıtı göster |
| belirsiz | belirsiz | Eksik bilgiyi belirt |

**Yüzde, tarih, olumsuzluk ve birim kontrolü**

İkinci okumada önce özgün bölümü incele. Mümkünse ilk karar ve gerekçe görünmeden tarih, koşul ve ölçüyü ayrı çıkar. Sonra iddiayla karşılaştır. Örneğin 2000 g ile 2 kg eşdeğerdir. Aynı sınırı 2 g diye yazmak sonucu değiştirir. Fark varsa kaynağı yeniden aç, iddiayı düzelt veya karşı kanıtı kaydet.

`--derin` ile `tam` işaretlenen kanıtlarda Python, aynı cümle kalıbındaki tek tarih, kütle veya uzunluk ölçüsü ve bazı “değil” ifadeleri farklıysa kapanışı durdurur. Türkçe ay adlarını, gün.ay.yıl ve yıl-ay-gün biçimlerini, virgüllü ondalık ölçüleri, mg/g/kg ve mm/cm/m/km dönüşümlerini tanır. Açılış, kapanış, başlangıç ve bitiş için tanınan kalıplarda olay tarihiyle duyuru tarihini ayrı değerlendirir. Birden fazla olay veya belirsiz anlatım gözden kaçabilir. Uyarı çıkmasa da kaynağı kontrol et.

Aynı kalıpta tek bir açık yüzde varsa `--derin`, “Pay %2” iddiasına “Pay yüzde 20” bulgusuyla tam destek verilmesini durdurur. %2,5 ve 2.5% eşdeğerdir. Birden çok oranı, yüzde puan farklarını ve ayırıcıdan sonra üç basamak bulunan belirsiz sayıları elle incele. Payda, dönem ve kapsamı her zaman kaynaktan doğrula.

Kaynak için gizli değer içermeyen kalıcı bağlantı kullan. `finish`, kanıt URL’sindeki sorgu ve # bölümünde token, api_key, password gibi bilinen parametre adları doluysa kapanışı durdurur. Bu denetim daha önce yazılmış verileri temizlemez ve raporun serbest metnini taramaz. Kaydetmeden önce adresleri ayrıca incele.

Rapordaki oranı kanıt kaydıyla da karşılaştır. `finish`, tek oran içeren destek iddiası ile atıf bölümünde tek açık oran varsa değerleri karşılaştırır. Ek cümleler ve farklı sözcükler bu denetimi kaldırmaz. Bir satırdaki ayrı iddiaların her birinde kimliği tutarlı biçimde başa veya sona koy. Örneğin “A payı %5 [K1] B payı %70 [K2]” için K2 kaydı %7 ise rapor durur. Aynı tek oranı içeren destek kaydı ve rapor bölümü bir yıl veya açık tarihle başlıyor ve kalan ifade aynı kalıbı izliyorsa yıllar da karşılaştırılır. “2025 pay %2” için “2026 pay %2” durdurulur. “2025’te” ve “2025 yılında” aynı yılı gösterir. Bu kontrol gün veya ay farkını sınamaz. Aynı konuyu ve aynı tek oranı taşıyan destek kaydı ile rapor bölümünde, orandan hemen sonra gelen son fiilin yönü de kontrol edilir. “Arttı” ve “yükseldi” artış, “azaldı”, “düştü” ve “geriledi” azalış bildirir. Olumsuz, dolaylı ve birden fazla cümle içeren anlatımları ayrıca doğrula. Toplu atıfları, karışık konumları, ek sayıları, örneklem büyüklüğünü, dönem aralıklarını ve çoklu oranları elle incele. Aynı kalıptaki tek oranlı destek ifadelerinde “Pay %2 arttı” ile “Pay 2 yüzde puan arttı” farklı birimlerdir. “2 yüzde puanı”, “yüzde 2 puan” ve “%2 puan” puan olarak değerlendirilir. Yalnız “puan” yazılmışsa, birden çok oran varsa veya cümle yapısı değişmişse birimi elle doğrula. Bu denetim anlam eşleşmesini kanıtlamaz. HTML yorumları, satır içi kod, çitli kod ve girintili kod bloklarındaki atıflar tek başına yetmez. Yeni blokta dört sütun girinti kod sayılır. Basit listelerde girinti madde metninin başladığı sütuna göre ölçülür. Açık paragrafın devamı korunur. İç içe listeler ve alıntılardaki kodu ayrıca doğrula. Bağlantı başlıkları ve basit Markdown referansları desteklenir. Çoklu iddiaları, farklı cümle yapılarını, bağlantı metinlerini ve karmaşık Markdown gösterimini ayrıca gözle doğrula.

## Araçları karşılaştırma

`python3 -B UDRTYai.py pilot deneme.json --oturum oturum.json` komutu aynı görevde önceden toplanan sonuçları karşılaştırır. Araçları veya izinleri kendisi sınamaz.

```json
[
  {"tur":"mcp","ad":"ornek_arac","izinli":true,"guvenli":true,"ornekler":{"T1":"dogru","T2":"eksik"}}
]
```

Her ad oturumda yer almalı. Aynı görevdeki araçlar için aynı örnek kimliklerini kullan. Sonuçlar `dogru`, `eksik`, `yanlis` veya `hata` olabilir. Kritik yanlışı bulunan araç önerilmez. Tek aday bir üstünlük ölçümü sağlamaz.

## Kesintiden sonra yeniden deneme

`finish` sonucu aynı dizinde geçici dosyaya yazar ve kapattıktan sonra mevcut bir sonucun üzerine yazmadan `sonuc.json` adıyla kaydeder. Yazma hatasında nedeni giderip kapanışı yeniden dene. Önceki sonuçları silme. Windows dışında dosya sistemi sabit bağlantıları desteklemelidir. İşlem zorla sonlandırılırsa geçici dosya kalabilir.

## Yinelenen JSON alanları

Bir nesnede her alan adını yalnız bir kez kullan. Örneğin aynı kanıtta iki farklı `iddia` varsa kapanış durur. Kaynaktan doğru ifadeyi doğrula, taslağı düzelt ve tekrar dene. Her ikisi de gerekliyse ayrı kanıt kayıtları kullan. Farklı nesnelerde aynı alan adına izin verilir.

## Gizli HTML atıfları

Atıf numarası ve bağlantı aynı görünür paragrafta yer almalı. Python denetimi HTML `hidden` niteliğini taşıyan öğeleri ve içeriklerini atıf eşleştirmesinden çıkarır. Kapanmayan bir gizli öğe devamındaki metni de gizleyebilir. CSS, betikler ve tarayıcının bozuk HTML yorumunu son önizlemede ayrıca kontrol et.

## Bağlantı metnindeki yüzdeler

Tek oranlı destek iddiasını kontrol ederken Markdown bağlantısının görünen metnindeki oranı da karşılaştır. Hedef adresindeki veya bağlantı başlığındaki sayıları kullanma. Birden fazla oran veya iç içe etiket varsa özgün cümleyi ayrıca denetle.
