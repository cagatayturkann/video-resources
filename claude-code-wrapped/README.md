# Claude Code Wrapped: kendi sayılarını çıkar

"Spotify Wrapped'ı unutun: Claude Code Wrapped" Reels'indeki sayıları kendi kullanımın için çıkaran tek dosya.
Claude Code'un bilgisayarında tuttuğu oturum kayıtlarını okur ve şunları yazar: oturum, senin yazdığın mesaj, soru,
en çok yazdığın kelimeler, gece 00:00–05:00 payı, en yoğun saat, Claude Code'un çalıştırdığı komut ve token.

- **Video:** Instagram [@cagatayturkann](https://www.instagram.com/cagatayturkann/) · [@cagatay.builds](https://www.instagram.com/cagatay.builds/)
- **Hiçbir yere bir şey göndermez:** ağ bağlantısı yok, API anahtarı istemez. Yalnız `~/.claude/projects/` altındaki kayıtları okur.

> **English:** `count.py` reads your local Claude Code logs (`~/.claude/projects/**/*.jsonl`) and prints your own
> "Wrapped": sessions, messages you typed, questions, top words, night share, busiest hour, commands run and tokens.
> No network, no API key, standard-library Python 3.9+. Run `python3 count.py`.

## Çalıştırma

Python 3.9+ yeter, kurulacak paket yok:

```bash
python3 count.py
```

Seçenekler:

```bash
python3 count.py --days 75                         # son 75 gün
python3 count.py --since 2026-10-01 --until 2026-12-14
python3 count.py --words tamam,anlamadım,devam      # bu kelimelerin geçtiği mesaj sayısı
python3 count.py --top 10                          # en çok yazdığın 10 kelime
python3 count.py --json wrapped.json               # bütün sayıları dosyaya da yaz
```

## Nasıl sayıyor

- **Senin mesajın:** Claude Code'un "bunu insan yazdı" diye işaretlediği mesajlar. Otomatik görevler, başka oturumdan gelen
  mesajlar ve alt ajanlar sayılmaz. Devam ettirilen ya da kopyalanan oturumlardaki aynı mesaj bir kez sayılır.
- **Kelimeler:** bir kelimenin geçtiği mesaj sayısı; "ve", "bir", "the" gibi dolgu kelimeleri atlanır.
- **Token ve komut:** Claude Code tek bir yanıtı kayda birkaç satır olarak yazar ve her satırda aynı kullanımı tekrarlar.
  Betik her yanıtı ve her komutu bir kez sayar; yoksa token sayısı yaklaşık iki katı çıkar. Alt ajanlar dahil.
- **Saatler:** bilgisayarının yerel saati.

Videodaki sayılar bu betikle `--since 2026-10-01 --until 2026-12-14` penceresinde çıktı.
