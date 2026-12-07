# Google Antigravity ile ücretsiz 3B Short: Titanik kesiti

Videodaki 31 saniyelik dikey 3B Short'u baştan sona üreten dosyalar. Blender'ın arayüzü hiç açılmaz; her şey koddan çalışır.

- **Video:** YouTube [@cagatayturkann](https://www.youtube.com/@cagatayturkann) (bağlantı yayından sonra buraya eklenecek)
- **Prompt şablonu:** [`PROMPT.md`](PROMPT.md)

## İçindekiler

| Dosya | Ne yapar |
|---|---|
| `gen_vo.py` | Türkçe seslendirmeyi ücretsiz Edge TTS ile çıkarır, her kelimenin saniyesini `short-timing.json`'a yazar |
| `build_titanic.py` | Blender'da 3B Titanik kesitini kodla kurar; önce kontrol fotoğrafları, sonra tam render |
| `build_audio.py` | Seslendirme + Atlantik dalga ortamı + darbe ve şelale efektlerini tek miks yapar (`short-mix.wav`) |
| `compose_short.mjs` | 3B kareleri, üstteki bölme göstergesini (`hud-compositor.html`) ve altyazıyı sesle birleştirip MP4 çıkarır |
| `sfx/` | 2 Kenney darbe sesi (CC0, telifsiz) |

## Kurulum (bir kez)

Hepsi ücretsiz:

- [Blender](https://www.blender.org) 4.2 veya üstü (biz 5.2.3 LTS kullandık)
- Python 3.10+ ve `pip install edge-tts`
- [FFmpeg](https://ffmpeg.org) (macOS: `brew install ffmpeg`)
- Node.js 22+ ve Google Chrome (başka bir yerdeyse `CHROME_PATH` ile göster)

## Çalıştırma

Bu klasörün içinde, sırayla:

```bash
python3 gen_vo.py                                                        # 1. ses + zamanlama (~10 sn)
blender --background --python build_titanic.py -- --stills 20,260,480,650,860   # 2a. 5 kontrol fotoğrafı (stills/)
blender --background --python build_titanic.py -- --render-anim          # 2b. tam render, 931 kare (~16 dk, M4)
python3 build_audio.py                                                   # 3. ses miksi (~5 sn)
node compose_short.mjs /tmp/ag-blender-titanic/frames                    # 4. final MP4 (~1 dk)
```

Çıktı: `titanic-3d-short-final.mp4` (1080×1920, 30 fps, 31 sn).

Kendi sesinle istersen: `short-vo.wav`'ı kendi kaydınla değiştir ve `short-timing.json`'daki kelime zamanlarını ona göre güncelle.

## Başka bir konuya uyarlamak

`PROMPT.md`'deki şablonu kendi konunla Antigravity'ye ver. Bu dosyalar ona çalışan bir örnek olur: klasöre koy, "bu örnekteki gibi kur" de.

## Not

Google Antigravity'nin ücretsiz planında günlük ve haftalık model kotası var. Blender, Edge TTS, FFmpeg ve efektler ise kalıcı olarak ücretsiz.
