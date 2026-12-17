# Videonun müziğini yapay zekâya yaptır: ACE-Step 1.5 prompt'ları

"Videolarımın müziğini de yapay zekâ yapıyor" Reels'indeki parçaların prompt'ları ve ayarları.
Model açık kaynak (MIT) ve kendi bilgisayarında çalışır: ücret yok, hesap yok, telif sorunu yok.

- **Video:** Instagram [@cagatayturkann](https://www.instagram.com/cagatayturkann/)
- **Model:** [ACE-Step 1.5](https://github.com/ACE-Step/ACE-Step-1.5) (MIT lisans)

> **English:** prompts and settings for the three instrumental tracks in the Reel. ACE-Step 1.5 is an open-source (MIT)
> music model that runs locally. Paste a prompt into "Caption", tick "Instrumental", set BPM and Duration, generate.
> Or paste the Claude Code prompt below and let it install and run the model for you.

## Claude Code'a yapıştır

Videoda yaptığım gibi: kurulumu ve üretimi Claude Code yapsın. Aşağıdaki metni olduğu gibi yapıştır.

```text
ACE-Step 1.5 müzik modelini bu bilgisayara kur ve benim için bir parça üret.

1. uv yoksa kur. Sonra https://github.com/ACE-Step/ACE-Step-1.5 reposunu klonla ve `uv sync` çalıştır.
2. GPU'mu kontrol et (NVIDIA / Apple Silicon). Modeller ilk çalıştırmada inecek; boyutunu bana söyle ve onayımı bekle.
3. Şu ayarlarla bir parça üret:
   - Caption: instrumental lo-fi hip hop, soft piano, warm vinyl crackle, laid-back drums, calm coding session
   - Instrumental: açık
   - BPM: 85
   - Duration: 30 saniye
4. Çıkan dosyanın yolunu ve üretimin kaç saniye sürdüğünü yaz.
5. Vuruş aralığını hesapla (60 / BPM) ve ilk vuruşun zamanını bul. Videoyu kesecekken bu ikisini kullanacağım.

Tarzı değiştirmek istersem sadece Caption ve BPM'i değiştireceğim:
- Elektronik, 120 BPM: instrumental energetic electronic, punchy kick, bright synth arpeggio, modern tech product reveal
- Sinematik, 100 BPM: instrumental cinematic build, deep pulses, rising strings, big drum hits, epic reveal
```

Elle kurmak istersen aşağıdaki "Kurulum (bir kez)" bölümüne bak.

## Videodaki parça (lo-fi)

| Alan | Değer |
|---|---|
| Caption (prompt) | `instrumental lo-fi hip hop, soft piano, warm vinyl crackle, laid-back drums, calm coding session` |
| Instrumental | işaretli |
| BPM | `85` |
| Duration | `30` |

Benim makinemde (RTX 3070, 8 GB) 30 saniyelik parça yaklaşık 2 dakikada çıktı.

## Aynı denemedeki diğer 2 tarz

| Tarz | Caption | BPM |
|---|---|---|
| Elektronik | `instrumental energetic electronic, punchy kick, bright synth arpeggio, modern tech product reveal` | `120` |
| Sinematik | `instrumental cinematic build, deep pulses, rising strings, big drum hits, epic reveal` | `100` |

Üçü de verdiğim tempoda çıktı.

## Kurulum (bir kez)

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
git clone https://github.com/ACE-Step/ACE-Step-1.5.git
cd ACE-Step-1.5
uv sync
uv run acestep
```

Tarayıcıda `http://localhost:7860` açılır. Modeller ilk çalıştırmada iner. Windows ve Mac için hazır paketler,
GPU ihtiyacı ve diğer kurulum yolları ACE-Step'in kendi [kurulum rehberinde](https://github.com/ACE-Step/ACE-Step-1.5/blob/main/docs/en/INSTALL.md).

## Neden tempo veriyorum

BPM belliyse vuruşların yeri baştan bellidir: 85 BPM'de vuruş arası 60 / 85 = 0,71 saniye.
Kurguda her kesimi bir vuruşa denk getirmek için ilk vuruşun zamanı ve bu aralık yeter.
Videodaki bütün kesimler bu şekilde vuruşa oturtuldu.
