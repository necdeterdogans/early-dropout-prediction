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

**Öğrendiklerim:** _(kullanıcının cevabı eklenecek)_
