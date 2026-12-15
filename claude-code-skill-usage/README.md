# Claude Code skill sayımı: kurduğun skill'ler gerçekten açılıyor mu?

"25 skill kurdum, 11'i hiç açılmadı" Reels'indeki sayıları kendi bilgisayarın için çıkaran tek dosya.
Kurduğun her skill'in kaç kez açıldığını sayar ve skill'in bir kurala ya da ajana bağlı olup olmadığını yazar.

- **Video:** Instagram [@cagatayturkann](https://www.instagram.com/cagatayturkann/)
- **Hiçbir yere bir şey göndermez:** ağ bağlantısı yok, API anahtarı istemez. Yalnız `~/.claude/` altındaki dosyaları okur.

> **English:** `count.py` reads your local Claude Code logs (`~/.claude/projects/**/*.jsonl`) and the skills in
> `~/.claude/skills`, then prints how often each installed skill was actually opened and whether a rule file
> (`CLAUDE.md` / `AGENTS.md`) or an agent file (`~/.claude/agents/*.md`) links it. No network, no API key,
> standard-library Python 3.9+. Run `python3 count.py`.

## Çalıştırma

Python 3.9+ yeter, kurulacak paket yok:

```bash
python3 count.py
```

Seçenekler:

```bash
python3 count.py --days 30                          # son 30 gün
python3 count.py --since 2026-10-01 --until 2026-12-14
python3 count.py --project ~/code/app               # o projenin .claude/skills klasörü ve kural dosyaları da
python3 count.py --json skills.json                 # bütün sayıları dosyaya da yaz
```

Çıktının ilk satırı özet: `installed 25 · opened 14 · never opened 11`. Altında her skill için bir satır var.

## Nasıl sayıyor

Bir skill şu dört yoldan biriyle açılmış sayılır (tablodaki sütunlar):

- **tool:** Claude, Skill aracıyla skill'i kendisi açtı.
- **cmd:** `/skill-adı` komutu kayıtta var. Bunu sen yazmış olabilirsin. Bir ajan da tanım dosyasındaki `skills:` satırından yüklemiş olabilir.
- **read:** Claude skill'in `SKILL.md` dosyasını okudu.
- **ran:** Claude skill klasöründeki bir betiği çalıştırdı.

**linked in** sütunu skill'in nereye bağlı olduğunu yazar:

- Bir ajan dosyasında `skills:` satırında geçiyorsa bağlıdır.
- Kural dosyasında adı `` `skill-adı` `` ya da `/skill-adı` biçiminde geçiyorsa ve aynı cümlede "skill" kelimesi de varsa bağlıdır. Örnek: "run the `security-check` skill".
- Düz bir kelime bağlantı sayılmaz. "pipeline" kelimesi, `pipeline` adlı bir skill'i bağlamaz.

Kayıtta aynı çağrı birden çok satırda görünebilir. Betik her çağrıyı bir kez sayar.

Videodaki sayılar bu betikle `--since 2026-10-01 --until 2026-12-14T15:00:00Z` penceresinde çıktı. Claude Code eski
kayıtları zamanla sildiği için aynı pencere sonradan biraz daha küçük sayı verebilir. Videodaki security-check 53'tü,
15 Aralık'ta aynı pencerede Skill aracı sütunu 49 gösteriyor.
