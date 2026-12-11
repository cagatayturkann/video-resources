# Claude Code faturanı hesapla: API karşılığı ve Türkçe payı

"Token Nedir? Türkçe Yazınca Neden Daha Çok Ödüyorsun" videosundaki tabloyu kendi kullanımın için çıkaran tek dosya.
Claude Code'un bilgisayarında tuttuğu oturum kayıtlarını okur ve son 30 günün API fiyat listesindeki karşılığını
kalem kalem gösterir: önbellekten okuma, önbelleğe yazma, cevaplar, modeller ve Türkçe yazının payı.

- **Video:** YouTube [@cagatayturkann](https://www.youtube.com/@cagatayturkann) (bağlantı yayından sonra buraya eklenecek)
- **Hiçbir yere bir şey göndermez:** ağ bağlantısı yok, API anahtarı istemez. Yalnız `~/.claude/projects/` altındaki kayıtları okur.

> **English:** `bill.py` reads your local Claude Code logs (`~/.claude/projects/**/*.jsonl`) and prints what the last 30
> days would cost at API list prices: cache reads, cache writes, output, per model, and an estimate of the Turkish-text
> share. No network, no API key, standard-library Python 3.9+. Run `python3 bill.py`. Output labels are Turkish.

## Çalıştırma

Python 3.9+ yeter, kurulacak paket yok:

```bash
python3 bill.py
```

Seçenekler:

```bash
python3 bill.py --days 7                 # son 7 gün
python3 bill.py --usdtry 51.1            # TL karşılığını da göster (kuru sen ver, internetten çekmez)
python3 bill.py --exclude is-projesi     # yolunda bu kelime geçen proje klasörlerini atla (birden çok verilebilir)
python3 bill.py --json sonuc.json        # bütün sonucu dosyaya da yaz
```

~7 GB kayıt bir M4 Mac'te ~40 saniyede okunuyor.

## Çıktı nasıl okunur

- **Önbellekten okuma:** Claude her yeni mesajda konuşmanın tamamını önbellekten yeniden okur. Ucuzdur (normal okumanın
  yirmide biri) ama oturum uzadıkça büyür.
- **Önbelleğe yazma:** konuşma önbelleğe konurken normal okumanın 1,25 katı, 1 saatlik önbellekte 2 katı ödenir. Uzun bir
  aradan sonra eski oturuma dönünce önbellek silinmiş olur ve bütün konuşma yeniden yazılır.
- **Cevaplar:** Claude'un yazdığı token'lar; okuduğu token'ın 5 katı fiyat.
- **Türkçe kısım:** senin ve Claude'un yazdığı Türkçe metnin tahmini payı. "Hepsi İngilizce olsaydı" satırı bir üst sınırdır.

## Sınırlar

- **Abonelik (Pro / Max) kullanıyorsan** bu ödediğin para değil, aynı kullanımın API fiyat listesindeki karşılığı.
- **Fiyatlar dosyanın başındaki `PRICES` tablosunda** (Opus 5.5, Sonnet 5.5, Fable 5.2, Haiku 5.5, $/milyon token). Fiyat
  listesi değişirse ya da yeni bir model çıkarsa oraya ekle; tabloda olmayan model "atlandı" diye yazılır.
- **Türkçe payı tahmindir:** Türkçe karakter sayısı × 0,50 token (20 gerçek prompt'ta ölçüldü: 1.609 karakter = 805 token).
  İngilizce karşılığı Türkçe ÷ 1,94 (aynı 20 prompt'un İngilizcesi 415 token).
- Araç girdi ve çıktıları (okunan dosyalar, komut çıktıları) ve düşünme (thinking) blokları Türkçe payına dahil değil.
- Önbellek hesabı basitleştirildi: süresi dolup yeniden yazılan kısımlar okuma fiyatından sayılır, bu yüzden Türkçe payı
  biraz düşük çıkabilir.
