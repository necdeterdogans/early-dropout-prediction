# Notlar

## Adım 1 — Ortam kurulumu, indirme ve veri temizleme (2026-12-28)

**Ne yaptık:**
- Proje için `.venv`, sabitlenmiş sürümlerle `requirements.txt` ve `.gitignore` oluşturuldu.
- `dropout/download.py`: OULAD zip'ini standart kütüphane ile indirip CSV'leri
  `data/` klasörüne çıkarıyor. İndirme yarıda kesilirse yarım dosya kalmasın
  diye önce `.part` dosyasına yazılıp sonra yeniden adlandırılıyor.
- `dropout/data.py`: `studentInfo` + `studentRegistration` tablolarını
  birleştiren (`load_students`) ve `studentVle`'deki tıklamaları
  öğrenci + ders + gün bazında toplayan (`to_daily_clicks`,
  `load_daily_clicks`) iki fonksiyon yazıldı; günlük tıklamalar parquet
  olarak önbelleğe alınıyor.
- Her iki modül için testler yazıldı (`tests/test_download.py`,
  `tests/test_data.py`), gerçek veri yerine küçük uydurma tablolar kullanıldı.
- Bir hata bulundu ve düzeltildi: `download_zip` içinde, bağlantı başarısız
  olduğunda açık kalan bir geçici dosya tutamacı siliniyordu; bu Windows'ta
  gerçek hatayı (`URLError`) gizleyip `PermissionError`'a dönüştürüyordu.

**Neden:**
- İndirme ve temizleme farklı nedenlerle değişeceği için ayrı dosyalara
  kondu (`download.py` vs `data.py`).
- Testler gerçek veri yerine küçük tablolarla yazıldı ki hızlı çalışsın ve
  davranışı net göstersin; gerçek veri olmadan da çalışabilsinler.

**Sonuç:**
- 32.593 kayıt (enrolments), UCI'deki yayınlanmış sayıyla eşleşiyor.
- `studentVle`'de 10.655.280 ham satır, UCI ile eşleşiyor.
- Günlük tıklamalara indirgeme sonrası 1.808.119 satır; toplam `sum_click`
  öncesi ve sonrası aynı (39.605.099) — veri kaybı yok.
- `final_result` dağılımı: Pass 12.361, Withdrawn 10.156, Fail 7.052,
  Distinction 3.024.
- `imd_band`'de 1.111, `date_registration`'da 45, `date_unregistration`'da
  22.521 eksik değer var.
- 93 "Withdrawn" öğrencinin `date_unregistration`'ı yok; 9 öğrenci
  "Withdrawn" olmadığı halde `date_unregistration`'a sahip — bunlar ileride
  incelenmesi gereken tutarsızlıklar.
- Yükleme süresi ~5.7 saniye, tepe bellek kullanımı ~891 MB.

**Sıradaki adım:**
- Adım 2: kurs haftasına göre "snapshot" oluşturma (belirli bir haftaya
  kadarki veriyle özellik çıkarma).

**Öğrendiklerim:** _(kullanıcının cevabı eklenecek)_

## Adım 2 — Haftalık "snapshot" ve özellik çıkarma (2026-12-28)

**Ne yaptık:**
- Repo git ile başlatıldı (`git init -b main`), sadece bu repo için
  `user.name`/`user.email` ayarlandı.
- Rapor artık terminale değil `REPORT.md`'ye yazılıyor (terminal
  kopyaları bozuk geliyordu); `REPORT.md` `.gitignore`'a eklendi.
- `dropout/snapshot.py`: `take_snapshot(students, daily_clicks, week)` —
  bir hafta sonundaki (cutoff = week * 7) bilgiyle, öğrenci+ders başına
  tek satır üretiyor. Sadece saf fonksiyonlar var; dosya okuma, yazdırma
  veya çizim yok.
  - Dahil etme kuralları: cutoff'tan önce kayıtlı (eksik kayıt tarihi
    kayıtlı sayılıyor), henüz ayrılmamış (ayrılma tarihi eksik veya
    >= cutoff), ve "Withdrawn" olup ayrılma tarihi bilinmeyenler hariç.
  - Hedef (`left`): sadece `date_unregistration`'ın dolu olup olmadığına
    bakıyor, `final_result` kullanılmıyor.
  - Özellikler: `clicks_before_start`, `clicks`, `active_days`,
    `clicks_last_week`, `days_idle`. Hiç tıklaması olmayan öğrenciler
    0 değerleriyle tabloda kalıyor.
  - `final_result` ve `date_unregistration` çıktıdan çıkarıldı.
- `tests/test_snapshot.py`: küçük uydurma tablolarla her dahil etme
  kuralı, cutoff gününde ayrılma sınır durumu, tam özellik değerleri,
  gelecekteki verinin sızmadığı ve iki "cevap" sütununun çıktıda
  olmadığı test edildi.

**Neden:**
- Üç dışlama nedeni (henüz kayıtlı değil, bilinmeyen ayrılma tarihi,
  zaten gitmiş) öncelik sırasıyla kontrol edildi ki her öğrenci tam
  olarak bir kovaya düşsün ve included + excluded sayısı her zaman
  32.593 etsin.
- `clicks_last_week` cutoff'tan önceki son 7 günü (işaretine bakmaksızın)
  kapsıyor; `active_days` ve `days_idle` ise yalnızca 0. günden itibaren
  sayılıyor (ders öncesi aktivite "idle" hesabına karışmasın diye).

**Sonuç (hafta 2 / 4 / 8):**
- Dahil edilen: 27.977 / 27.442 / 26.430 — ileride ayrılacakların oranı:
  %20,0 / %18,3 / %15,2.
- Hariç tutulan toplam: 4.616 / 5.151 / 6.163 — her seferinde
  dahil + hariç = 32.593, tutarlı.
- Hiç aktif olmayan dahil öğrenci: 1.672 / 901 / 581.
- Tekrarlanan öğrenci-ders satırı: 0. Özelliklerde eksik değer: 0.
- Tüm sayılar birbirini tutuyor; kod zorlanmadı, değişiklik gerekmedi.

**Sıradaki adım:**
- Adım 3: keşifsel analiz / ilk model (henüz planlanmadı, kullanıcıdan
  prompt bekleniyor).

**Öğrendiklerim:**

**TR:** Makine öğrenmesinin sonucu önceden görüp ona göre öğrenmesini istemiyoruz. 4. haftada tahmin yaparken 10. haftanın verisi henüz yok, onu kullanırsak sonuç iyi görünür ama gerçekte işe yaramaz. Buna veri sızıntısı deniyor.

**EN:** We don't want the machine learning model to see the outcome in advance and learn from it. When we predict in week 4, the data from week 10 doesn't exist yet. If we use it, the results look good but don't work in real life. This is called data leakage.

## Adım 3 — Ne zaman ayrılıyorlar, ne zaman farklı davranmaya başlıyorlar? (2026-12-28)

**Ne yaptık:**
- `dropout/explore.py`: iki saf hesaplama fonksiyonu
  (`leaving_by_week`, `weekly_activity`) ve iki çizim fonksiyonu
  (`plot_leaving_by_week`, `plot_weekly_activity`); dosya okuma/yazma
  sadece `main()`'de.
  - `leaving_by_week(students)`: sadece ayrılma tarihi bilinen
    öğrencileri sayıyor, ders başlamadan önce ayrılanları tek "before
    start" grubunda topluyor, geri kalanını 7 günlük haftalara
    bölüyor.
  - `weekly_activity(students, daily_clicks, weeks)`: her hafta için
    `take_snapshot` çağırıp, "ileride ayrılacak" ve "kalacak"
    gruplarının son görünür haftada aktif olma yüzdesini ve grup
    büyüklüğünü döndürüyor.
- `tests/test_explore.py`: küçük uydurma tablolarla her iki fonksiyon
  test edildi.
- `reports/leaving_by_week.png` ve `reports/weekly_activity.png`
  grafikleri üretildi ve commit'e eklenecek (`reports/` gitignore'da
  değil).

**Neden:**
- Çizgiler ayrı etiket kutusu (legend) yerine çizginin ucunda doğrudan
  etiketlendi; okuyucunun etiket kutusu ile çizgiler arasında gidip
  gelmesi gerekmiyor. Bu projede birden fazla seri içeren ilk grafik
  olduğu için bu seçim ilk kez burada ortaya çıktı.
- `leaving_by_week` grafiğinde x ekseni etiketleri 90 derece döndürüldü
  çünkü gerçek veride 37 farklı hafta kovası var ve yatay etiketler
  okunamaz hale geliyordu.

**Sonuç:**
- 10.072 ayrılma tarihi bilinen öğrencinin %26,6'sı ders başlamadan
  önce ayrılmış; hafta 2 sonunda kümülatif %44,3'ü, hafta 4'te %50,0'ı,
  hafta 8'de %60,2'si ayrılmış durumda.
- "Kalacak" ve "ileride ayrılacak" gruplarının son haftadaki aktiflik
  farkı hafta 2'de 6,5 puan, hafta 4'te 5,4 puan, hafta 8'de 10,0 puan,
  hafta 16'da 15,8 puan — fark zamanla büyüyor.
- "İleride ayrılacak" grubunun büyüklüğü her hafta küçülüyor (6.654 →
  1.772), çünkü zaten ayrılmış öğrenciler o haftanın snapshot'ından
  tamamen çıkarılıyor; bu, öğrencilerin ayrılma olasılığının azaldığı
  anlamına gelmiyor.
- Veri neden ayrıldıklarını göstermiyor, sadece ne zaman ayrıldıklarını
  ve önceden ne kadar aktif olduklarını gösteriyor.

**Ek bulgular (adım 4 öncesi, 2026-12-28):**
- `leaving_by_week.png`'deki hafta 64'teki tek satır incelendi: öğrenci
  FFF/2013J/586851, 444. günde ayrılmış ama bu kursun uzunluğu
  `courses.csv`'ye göre sadece 268 gün — yani kurs bitiminden 176 gün
  sonra. Tüm veri setinde kurs bitiminden sonra ayrılan tek öğrenci bu.
  Hiçbir şey silinmedi, sadece not edildi.
- Grafik düzeltildi: barlar artık kategorik değil gerçek sayısal hafta
  pozisyonunda duruyor, x ekseni hafta 40'ta kesiliyor ve grafiğin
  üzerinde "1 record at week 64 not shown" notu var.
- `weekly_activity.png`'deki hafta 11-12 düşüşü, sunumun başlangıç
  ayına göre ayrıştırıldı: Ekim başlangıçlı ("J") sunumlarda keskin bir
  düşüş var (kalanlar: %68→%52→%45, sonra %62'ye toparlanıyor), Şubat
  başlangıçlı ("B") sunumlarda bu haftalarda böyle bir düşüş yok, düşüş
  daha geç ve yumuşak (hafta 14-16). Bu örüntü, Ekim başlangıcında
  hafta 11-12'nin Aralık ortasına (kış tatiline) denk gelmesiyle
  tutarlı ama veri setinde tatil takvimi olmadığı için bu bir **kanıt
  değil, sadece bir gözlem**.

**Sıradaki adım:**
- Adım 4: henüz planlanmadı, kullanıcıdan prompt bekleniyor.

## Adım 4 — Basit bir kural (2026-12-28)

**Ne yaptık:**
- `snapshot.py`'ye ikinci bir hedef eklendi: `left_within_4_weeks`
  (ayrılma tarihi `cutoff + 28`'den önce mi). `left` aynen kaldı. İkisi
  de hedef, özellik değil. Sınır günü (tam `cutoff+28`) ayrı test
  edildi: bir gün önce `True`, tam o günde `False`.
- `dropout/rule.py`: `flag_idle(snapshot, min_days=14)` — `days_idle`
  değeri `min_days`'e eşit veya büyükse `True`.
- `dropout/evaluate.py`: `score(flagged, actual)` — flaglenen sayı,
  precision, recall, base rate döndüren küçük bir `Score` veri sınıfı.
  Hesaplanamayan değerler (örn. kimse flaglenmemişse precision) `NaN`
  oluyor, hata vermiyor. Adım 5'te tekrar kullanılacak.
- Yeni testler: sınır günü, `flag_idle`, `score` için elle hesaplanmış
  küçük bir örnek.

**Neden:**
- `Score` bir dataclass olarak tanımlandı ki adım 5 alanlara isimle
  erişebilsin (`.precision` gibi), tuple/dict sırası ezberlemesin.
- `base_rate` sadece gerçek hedeften hesaplanıyor, kuraldan bağımsız —
  "bu sonuç ne kadar yaygın" sorusuna cevap veriyor.

**Ana tablo (min_days=14):**

| hafta | hedef | öğrenci | flaglenen | precision | recall | base_rate |
|---|---|---|---|---|---|---|
| 2 | left | 27977 | 2665 | 27.1% | 12.9% | 20.0% |
| 2 | left_within_4_weeks | 27977 | 2665 | 9.3% | 22.8% | 3.9% |
| 4 | left | 27442 | 2611 | 22.1% | 11.5% | 18.3% |
| 4 | left_within_4_weeks | 27442 | 2611 | 6.9% | 17.7% | 3.7% |
| 8 | left | 26430 | 3958 | 21.8% | 21.5% | 15.2% |
| 8 | left_within_4_weeks | 26430 | 3958 | 7.3% | 36.0% | 3.0% |
| 12 | left | 25636 | 7978 | 16.1% | 40.1% | 12.5% |
| 12 | left_within_4_weeks | 25636 | 7978 | 4.6% | 46.6% | 3.1% |
| 16 | left | 24846 | 5778 | 14.1% | 33.7% | 9.7% |
| 16 | left_within_4_weeks | 24846 | 5778 | 4.8% | 42.8% | 2.6% |

**Hafta 12, J/B karşılaştırması (min_days=14):**

| sunum | hedef | öğrenci | flaglenen | precision | recall | base_rate |
|---|---|---|---|---|---|---|
| J (Ekim başlangıç) | left | 15795 | 5839 | 15.6% | 47.9% | 12.0% |
| J (Ekim başlangıç) | left_within_4_weeks | 15795 | 5839 | 4.5% | 53.9% | 3.1% |
| B (Şubat başlangıç) | left | 9841 | 2139 | 17.7% | 28.8% | 13.4% |
| B (Şubat başlangıç) | left_within_4_weeks | 9841 | 2139 | 4.9% | 34.7% | 3.0% |

**Sonuç (hafta 2/4/8/12/16, min_days=14):**
- `left` hedefinde precision %27,1'den %14,1'e düşüyor, recall
  %12,9'dan %33,7'ye çıkıyor (hafta 12'de recall zirve, %40,1).
- `left_within_4_weeks` hedefinde precision her zaman düşük (%4,6-9,3)
  ama recall hafta 12'de %46,6'ya kadar çıkıyor — kural, yakın zamanda
  ayrılacakların neredeyse yarısını yakalıyor ama çok sayıda yanlış
  alarm pahasına.
- Duyarlılık kontrolü (min_days=7 ve 21): hafta 2'de min_days=21 hiç
  kimseyi flaglemiyor çünkü o haftada `days_idle` en fazla 14 olabiliyor
  (cutoff=14) — precision doğru şekilde NaN dönüyor, hata değil. 14
  günlük kural değiştirilmedi, bu sadece bir duyarlılık bakışı.
- Hafta 12'de J (Ekim) sunumlarında kural öğrencilerin ~%37'sini
  flagliyor (recall %47,9), B (Şubat) sunumlarında ~%22'sini (recall
  %28,8) — bu, adım 3'teki J'ye özgü hafta 11-12 aktiflik düşüşüyle
  tutarlı ama yeni bir neden iddiası değil.

**Sıradaki adım:**
- Adım 5: henüz planlanmadı, kullanıcıdan prompt bekleniyor.

**Öğrendiklerim:** _(kullanıcının cevabı eklenecek)_

## Adım 4.5 — Çalışma tasarımı: inceleme ve onay (2026-12-29)

**Ne yaptık:**
- Model kodu yazmadan, `study-design` branch'inde akademik seviyede bir
  çalışma tasarımı hazırlandı: `docs/PROTOCOL.md` (ana soru, 3 RQ, hedef
  sonuç önceden sabitlendi, train/validation/test ayrımı ve refit
  mantığı, özellik listesi, metrikler ve beraberlik kuralı, bootstrap
  belirsizlik, gruplar, sınırlamalar), `docs/DESIGN_NUMBERS.md` (tüm
  destekleyici sayılar), `docs/TRIPOD_AI.md` (TRIPOD+AI kontrol listesi),
  `dropout/splits.py` ve `dropout/flow.py` (hafta 4 katılımcı akışı,
  train/model-seçimi/test dallarıyla).
- Kullanıcı tasarımı inceledi ve küçük düzeltmeler istedi: akış
  grafiğinin düzeni (kutular arası net boşluk, oklar kutu sınırlarına
  dokunmuyor, dallar üstündeki boş alan azaltıldı); `DESIGN_NUMBERS.md`
  içindeki hatalı bir cümle (12 gruptan 4'ünün `left_within_4_weeks`
  için 100'ün üzerinde ayrılan sayısı olduğu, 8'inin altında kaldığı,
  önceki yanlış "hepsi 100'ün altında" ifadesinin düzeltilmesi);
  protokolde "modüle yeni" yerine "veri setinde daha önce görülmemiş"
  ifadesi; model seçiminin `left_within_4_weeks`/hafta 4'te 2014B'de
  PR-AUC ile yapılacağı ve bunun nedeni (recall@10 validation'da sadece
  227 ayrılanla seçim için çok gürültülü); durumun "Approved 2026-12-29"
  olarak işaretlenmesi.
- Tüm düzeltmeler uygulandı, `study-design` branch'ine commit'lendi,
  push edildi, sonra `main`'e merge edilip push edildi.

**Neden:**
- Tasarım dokümanları ayrı bir branch'te tutuldu ki `main` her zaman
  çalışan/temiz kalsın ve inceleme/onay süreci kod review'u gibi
  işleyebilsin.
- Birincil sonucun (hafta 4, `left_within_4_weeks`, top %10 recall,
  model−kural farkı, test setinde, %95 güven aralığı) önceden
  sabitlenmesi, sonradan "işe yarayan" bir metrik seçip onu öne çıkarma
  riskini (p-hacking benzeri) baştan engellemek için.

**Sonuç:**
- `CCC` modülü eğitimde hiç yok ama validation'da 1.372, test'te 1.600
  kayıt var — durduran bir sorun değil, refit adımıyla kısmen
  hafifletiliyor ve her yerde açıkça not ediliyor.
- Grup bazlı karşılaştırma (`RQ3`) `left_within_4_weeks` yerine `left`
  hedefini kullanıyor çünkü ilk hedefte 12 gruptan sadece 4'ü 100
  ayrılan eşiğini geçiyor.
- Tasarım onaylandı (2026-12-29), henüz hiçbir model eğitilmeden; dış
  geri bildirim bekleniyor.

**Sıradaki adım:**
- Adım 5: model kodu (henüz planlanmadı, kullanıcıdan prompt
  bekleniyor).

**Öğrendiklerim:** _(kullanıcının cevabı eklenecek)_

## Adım 5, bölüm 1/2 — Özellikler ve değerlendirme, henüz model yok (2026-12-29)

**Ne yaptık:**
- `study-design` branch'inden ayrı, yeni `step-5` branch'inde çalışıldı.
  2014J'yi tamamen kilitlemek için `splits.train_and_validation()`
  eklendi ve adım 5 boyunca her yerde kullanıldı; bir test, 2014J'den
  hiçbir satırın çıkmadığını doğruluyor.
- `dropout/data.py`: `load_assessments()` — `studentAssessment` ile
  `assessments`'ı birleştiriyor, `score` sütunu hiç yüklenmiyor.
- `dropout/assessments.py`: `assessment_features()` — hafta sonunda
  öğrenci+ders başına `n_submitted` (bankalanmamış, cutoff'tan önce
  teslim), `n_due_not_submitted` (teslim tarihi cutoff'tan önce ama
  teslim edilmemiş, tarihi olmayan ödevler hiç "due" sayılmıyor),
  `n_banked`.
- `dropout/features.py`: `build_features()` — snapshot'a assessment
  özelliklerini ve 4 tıklama özelliği + `days_idle`'ın aynı modül ve
  sunum içindeki yüzdelik dilimini ekliyor. Yüzdelikler, tekrar eden
  öğrenciler çıkarılmadan önceki tüm popülasyon üzerinden hesaplanıyor.
  `MODEL_INPUT_COLUMNS` sabiti hiçbir hedef/id/modül/sunum/demografi
  sütunu içermiyor (test edildi).
- `dropout/evaluate.py`: `budget_score()` — top-%k bütçeyle iletişime
  geçilen öğrencilerde recall/precision; bütçe sınırındaki beraberlikler
  rastgele seçim yerine beklenen değerle (protokol §6) çözülüyor.
- `dropout/uncertainty.py`: `bootstrap_interval()` (1.000 tekrar, sabit
  tohum, öğrenci bazlı resample) ve `paired_difference_interval()` (iki
  skor için aynı resample).

**Neden:**
- Yüzdelikler, tekrar eden öğrenciler çıkarılmadan önce hesaplanıyor ki
  bir öğrencinin yüzdelik sırası, başka bir sunumla çakışıp çakışmamasına
  göre değişmesin — bu modelleme bölünmesinden bağımsız, gerçek kohort
  özelliği.
- `n_banked` cutoff'a göre filtrelenmiyor çünkü bankalama kayıt anında
  idari olarak belirleniyor, "ders sırasında olan bir olay" değil.
- Beraberlik kuralı sabit bir rastgele tohum yerine beklenen değer
  kullanıyor ki sonuç her zaman aynı ve tekrarlanabilir olsun.

**Sonuç (train ve 2014B, hafta 2/4/8/12, ana hedef = `left_within_4_weeks`, 14 günlük kural, %95 bootstrap aralığı):**

| Set | Hafta | Bütçe | Recall | Precision |
|---|---|---|---|---|
| train | 2 | %10 | 0,319 [0,280, 0,356] | 0,124 [0,106, 0,141] |
| 2014B | 2 | %10 | 0,185 [0,139, 0,237] | 0,070 [0,050, 0,092] |
| train | 4 | %10 | 0,236 [0,194, 0,274] | 0,077 [0,061, 0,090] |
| 2014B | 4 | %10 | 0,130 [0,088, 0,172] | 0,051 [0,034, 0,070] |
| train | 8 | %10 | 0,264 [0,217, 0,314] | 0,069 [0,054, 0,085] |
| 2014B | 8 | %10 | 0,128 [0,080, 0,180] | 0,038 [0,023, 0,055] |
| train | 12 | %10 | 0,158 [0,121, 0,192] | 0,050 [0,038, 0,062] |
| 2014B | 12 | %10 | 0,117 [0,065, 0,167] | 0,032 [0,017, 0,046] |

(Tam tablo — %5/%10/%20 bütçelerin hepsi — `REPORT.md`'de.)

- Satır sayısı, ayrılan sayısı, her hafta ve sette doğrulandı; 13
  model-girdi sütununun hiçbirinde eksik değer yok.
- Veri setinde tuhaf bulgular: 1.218 teslim ders başlamadan önce
  yapılmış (muhtemelen erken açılan bir ödev); `FFF`/`2013J`'de 5 CMA
  ödevi tam olarak 608. günde teslim edilmiş görünüyor — son tarihten
  372 gün sonra ve sunumun kendi uzunluğundan (268 gün) bile uzun, bu
  büyük olasılıkla gerçek bir teslim değil, OULAD'ın bilinen bir veri
  tuhaflığı. Hiçbiri yukarıdaki sayıları değiştirmedi.
- Protokolle çelişen hiçbir şey bulunmadı.

**Sıradaki adım:**
- Adım 5, bölüm 2/2: model kodu (henüz planlanmadı, kullanıcıdan
  prompt bekleniyor).

**Öğrendiklerim:** _(kullanıcının cevabı eklenecek)_

## Adım 5, bölüm 2/2 — Veri sızıntısı düzeltmesi ve ilk modeller (2026-12-29)

**Ne yaptık — Part A (veri sızıntısı düzeltmesi):**
- `n_due_not_submitted` özelliğinde gerçek bir sızıntı bulundu: bu
  özellik sadece `studentAssessment`'taki satırlardan hesaplanıyordu,
  yani bir ödevi hiç teslim etmeyen öğrenci hiç satıra sahip olmadığı
  için sessizce 0 "eksik ödev" görünüyordu; cutoff'tan sonra teslim
  edilen bir satırın var/yok olması bile özelliği değiştirebiliyordu.
- Önce bunu gösteren iki test yazıldı ve eski koda karşı çalıştırılıp
  başarısız oldukları gösterildi.
- Düzeltme: `assessment_features()` artık ders takvimini
  (`assessments.csv`, `load_assessment_schedule()`) ve o haftanın
  snapshot'ındaki öğrenci listesini alıyor; "eksik" artık "cutoff'tan
  önce vadesi gelen" eksi "cutoff'tan önce teslim edilen veya
  bankalanan" olarak hesaplanıyor — öğrencinin hiç satırı olup
  olmamasından bağımsız.
- Bootstrap artık satır değil `id_student` örnekliyor (bir öğrencinin
  tüm satırları birlikte çekiliyor); bu aynı zamanda vektörleştirilmiş
  bir indeks hesabıyla ~9 kat hızlandı (264s → 29,4s).
- Hafta 4, train setinde `n_due_not_submitted` dağılımı: düzeltme
  öncesi toplam 530 eksik ödev, sonrası 2.097 — neredeyse 4 kat artış.
  Kuralın kendisi (`days_idle`) bu hatayı hiç kullanmadığı için kural
  tablosu neredeyse değişmedi.

**Ne yaptık — Part B (ilk modeller):**
- Sabit model ayarları önce `docs/PROTOCOL.md`'ye işlendi ve commit'lendi
  (lojistik regresyon: log1p + standardizasyon + C∈{0,01;0,1;1;10};
  gradient boosting: learning_rate∈{0,03;0,1}, max_leaf_nodes∈{5;15;31},
  max_iter∈{100;300}, erken durdurma yok; sınıf ağırlığı/yeniden
  örnekleme yok).
- `dropout/models.py`: model kurup eğitme; `dropout/compare.py`: tüm
  karşılaştırmayı çalıştırma (grid search, bütçeye göre skor, ablasyon,
  grafikler).
- Model, 2014B'de hafta 4'te `left_within_4_weeks` için PR-AUC'a göre
  seçildi: en iyi ham skor C=10 lojistik regresyonken, 4 ayar 0,002
  içinde birbirine yakın çıktı (3 lojistik + 1 boosting), bu yüzden
  basitlik kuralı C=0,1'i seçti.
- **Gerçek bir hata bulundu ve düzeltildi**: ilk kodda "seçilen model"
  yanlışlıkla C=10'u kullanıyordu (basitlik kuralının seçtiği C=0,1
  yerine); fark edilip düzeltildi, tüm sayılar yeniden hesaplandı.

**Sonuç (2014B, model-seçim verisi — bu sayılar iyimser, kesin cevap
sadece 2014J'den gelecek):**
- Hafta 4'te seçilen model (lojistik, C=0,1) %10 bütçede recall
  %31,7 — kuralın %13,0'ı ve rastgelenin %10,6'sının çok üzerinde.
  Fark (model−kural): +18,7 puan [+12,4, +25,0].
- Hafta 2 ve 12'de (ana hedef) model kuraldan daha iyi ama fark
  istatistiksel olarak net değil (güven aralığının alt sınırı 0'a
  dokunuyor). İkincil hedefte (`left`) model her haftada kuralı açıkça
  geçiyor.
- **Dürüstçe bildirilen olumsuz bir sonuç**: hafta 12, %5 bütçede
  modelin recall'ı (%4,8) hem kuraldan (%5,5) hem rastgeleden (%6,2)
  düşük çıktı — güven aralıkları büyük ölçüde örtüşüyor (sadece ~7
  gerçek pozitif bekleniyor) ama sayı olduğu gibi raporlandı, gizlenmedi.
- Assessment özellikleri olmadan recall %31,7'den %18,5'e düşüyor —
  çok önemliler. `CCC` çıkarılınca recall %31,7'den %38,4'e çıkıyor
  (beklenen, çünkü `CCC` eğitimde hiç yoktu). Permütasyon önemine göre
  en önemli özellik tam olarak Part A'da düzeltilen
  `n_due_not_submitted`.

**Sıradaki adım:**
- Adım 6: henüz planlanmadı, kullanıcıdan prompt bekleniyor.

**Öğrendiklerim:** _(kullanıcının cevabı eklenecek)_

## Adım 5 — tamamlama: ikinci bir temel kural ve düzeltmeler (2026-12-29)

**Ne yaptık:**
- İkinci bir basit temel kural eklendi: **"missed-work rule"** —
  önce `n_due_not_submitted`'a göre, eşitlikte `days_idle`'a göre
  sıralıyor. Bu, modelin kazancının çoğunun assessment verisinden
  geldiği görüldüğü için eklendi; önce `PROTOCOL.md`'ye işlenip
  commit'lendi (2014B sonuçları görüldükten sonra, 2014J'den hiçbir
  sonuç görmeden). 14 günlük kural ana temel kural olarak kalıyor.
- `n_banked` artık sadece `date_submitted < cutoff` olan bankalanmış
  işleri sayıyor (önceden tüm bankalanmış işleri sayıyordu); yeni test
  eklendi.
- Rastgele referans artık tek bir rastgele çekiliş değil, **tam
  beklenen değer** (recall = iletişim payı) — sabit (eşit) bir skor
  dizisi vererek `budget_score`'un beraberlik matematiğinden otomatik
  çıkıyor.
- Grafiklerde: `recall_by_week`'in y ekseni etiketi kısaltıldı
  (kırpılmıyordu ama uzundu); hafta 12'de "14 günlük kural" ve
  "missed-work rule" etiketleri üst üste biniyordu, otomatik bir
  "aç/seyrelt" fonksiyonuyla düzeltildi; kalibrasyon grafiği artık
  çizgisiz, sadece noktalarla çiziliyor.

**Önemli bulgu — açıkça söylenmesi istenen soru: missed-work rule
model kadar iyi mi?**
- **Ana hedefte (`left_within_4_weeks`):** hafta 4'te fark küçük (0,9
  puan, %95 aralık -0,2 ile +3,2); hafta 2, 8 ve 12'de net bir fark
  gösterilmedi, ama aralıklar daha geniş, bu yüzden bu ikisinin eşit
  olduğunun kanıtı değil. Tam sayılar: hafta 2 +3,0 puan [-0,0; +6,2],
  hafta 4 +0,9 puan [-0,2; +3,2], hafta 8 +2,4 puan [-3,7; +9,3],
  hafta 12 +5,8 puan [-0,7; +13,0]. Recall@%10 sayıları da birbirine
  yakın: hafta 4 model %31,7 — missed-work rule %30,8; hafta 8 model
  %29,3 — missed-work rule %26,9.
- İkincil hedefte (`left`) model, missed-work rule'u hafta 2, 8 ve
  12'de anlamlı şekilde geçiyor, ama hafta 4'te (tam model seçim
  haftasında) fark yine anlamlı değil.
- Her iki temel kural da 14 günlük kuraldan çok daha iyi (hafta 4'te
  missed-work rule recall %30,8 — 14 günlük kural %13,0).

**Durum: Adım 5 tamamlandı** (2026-12-29) — onaylandı, `step-5`
branch'i `main`'e merge edildi. 2014J hâlâ kilitli.

**Sıradaki adım:**
- Danışman geri bildirimi, sonra Adım 6 (henüz planlanmadı).

**Öğrendiklerim:** _(kullanıcının cevabı eklenecek)_
