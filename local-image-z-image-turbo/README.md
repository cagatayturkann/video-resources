# Aynı prompt, 3 yapay zekâ: kendi bilgisayarında 0 TL görsel (Z-Image Turbo)

"Aynı prompt, 3 yapay zekâ: hangisi 0 TL?" Reels'indeki deneme: aynı prompt'u ChatGPT Plus'a, Gemini'ye ve kendi
bilgisayarımdaki Z-Image Turbo'ya verdim. Burada prompt, 3 çıktı, kurulum ve ölçtüğüm süreler var.
Yerel model açık kaynak (Apache 2.0): abonelik yok, hesap yok, görsel başına ücret yok.

- **Video:** Instagram [@cagatayturkann](https://www.instagram.com/cagatayturkann/) · [@cagatay.builds](https://www.instagram.com/cagatay.builds/)
- **Model:** [Z-Image Turbo](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo) (Tongyi-MAI, Apache 2.0)
- **Çalıştıran:** [freeimage-local](https://github.com/mgolcu00/freeimage-local) (Mert Gölcü, MIT), [freeimage.dev](https://freeimage.dev)'in motoru

> **English:** the experiment from the Reel "Same prompt, 3 AI models: which one is $0?". The same prompt went to ChatGPT Plus
> ($20/month), Gemini (Google AI Pro, $19.99/month) and Z-Image Turbo running on my own PC (RTX 3070, 8 GB) for $0.
> Below: the exact prompt ([`PROMPT.txt`](PROMPT.txt)), all 3 outputs, a paste-ready Claude Code prompt that installs and runs
> the local model for you, the manual setup and my timings (10.6 s per image at 1344×768, warm). The setup prompt is in Turkish;
> paste it as is, Claude Code understands it, or use the English commands under "Kurulum (elle)".

## 3 çıktı

| | Model | Nerede | Fiyat | Dosya |
|---|---|---|---|---|
| ![Z-Image Turbo](outputs/z-image-turbo-local.jpg) | Z-Image Turbo | Benim PC'm (RTX 3070, 8 GB) | **0 TL** | [`z-image-turbo-local.jpg`](outputs/z-image-turbo-local.jpg) |
| ![ChatGPT](outputs/chatgpt-plus.jpg) | ChatGPT | Bulut | ChatGPT Plus, ayda ~1.026 TL (20 $) | [`chatgpt-plus.jpg`](outputs/chatgpt-plus.jpg) |
| ![Gemini](outputs/gemini-ai-pro.jpg) | Gemini | Bulut | Google AI Pro, ayda ~700 TL (19,99 $) | [`gemini-ai-pro.jpg`](outputs/gemini-ai-pro.jpg) |

Fiyatlar Aralık 2026. ChatGPT'nin TL karşılığı 20 $ × 51,30 kurla hesaplandı, banka kesintisi hariç. Gemini'deki ~700 TL benim
ödediğim Google AI Pro tutarı.

Ne fark etti? ChatGPT en çok ayrıntıyı koydu: liman, tekneler, eldeki ağ iğnesi. Gemini ışığı en doğal verdi.
Yerel model sahneyi sade tuttu ama elleri ve ağı bozmadı.

## Prompt

Üç modele de aynısı, referans görsel yok ([`PROMPT.txt`](PROMPT.txt)):

```text
An elderly fisherman mending a fishing net on a small wooden boat in a misty harbor at dawn, soft golden side light, weathered face and hands, calm water with reflections, photorealistic, 35mm film look, no text, no logos
```

Yerelde: `--size 1344x768 --seed 42`, 8 adım. Aynı seed ile aynı görseli sen de alırsın.

## Claude Code'a yapıştır

Kurulumu ve ilk görseli Claude Code yapsın. Aşağıdaki metni olduğu gibi yapıştır.

```text
Z-Image Turbo görsel modelini bu bilgisayara freeimage-local ile kur ve benim için bir görsel üret.

1. Önce makineyi kontrol et ve bana yaz: işletim sistemi, GPU (NVIDIA / Apple Silicon) ve VRAM, RAM, boş disk.
   Gerekenler: yaklaşık 11 GB boş disk, 16 GB RAM. 12 GB'tan az VRAM'li NVIDIA kartta model RAM'den akıtılır, sorun değil.
   Windows'taysam WSL2 içinde ve NVIDIA CUDA-on-WSL sürücüsüyle çalış.
2. Eksik araçları say ve kurmadan önce onayımı al:
   - macOS (Apple Silicon): xcode-select --install, brew install cmake ninja
   - Ubuntu / Debian + NVIDIA: sudo apt install git cmake ninja-build build-essential curl, CUDA toolkit (RTX 50 serisi için 12.8+)
3. https://github.com/mgolcu00/freeimage-local reposunu klonla. install.sh yaklaşık 10,8 GB model indirecek;
   bunu söyle, onayımı bekle, sonra ./install.sh çalıştır.
4. ./fi doctor çalıştır ve ne algılandığını özetle.
5. Şu prompt'la bir görsel üret:
   ./fi "An elderly fisherman mending a fishing net on a small wooden boat in a misty harbor at dawn, soft golden side light, weathered face and hands, calm water with reflections, photorealistic, 35mm film look, no text, no logos" --size 1344x768 --seed 42
6. Çıkan dosyanın yolunu (outputs/ altında) ve kaç saniye sürdüğünü yaz.
7. Birden fazla görsel üreteceksem ./fi serve ile web arayüzünü aç (http://localhost:7861); model bellekte kalır, her görsel daha hızlı çıkar.

Kendi görselim için sadece prompt'u değiştireceğim. Prompt'u sade İngilizceyle yaz: konu, yer, ışık, stil.
Negatif prompt gerekmiyor. Boyutlar 64'ün katı olmalı: 1024x1024, 896x1152 (dikey 3:4), 768x1344 (9:16), 1344x768 (16:9).
```

Elle kurmak istersen aşağıdaki "Kurulum (elle)" bölümüne bak.

## Benim sayılarım

| Ne | Değer |
|---|---|
| Makine | Windows PC, WSL2 Ubuntu, NVIDIA RTX 3070 (8 GB VRAM) |
| Model | Z-Image Turbo int8, freeimage-local (`5cd282b`), stable-diffusion.cpp |
| Ayar | 8 adım, seed 42 |
| 1344×768 (16:9), model açıkken | **10,6 sn** |
| 896×1152 (dikey), ilk çağrı (model yüklenirken) | 46,2 sn |

Dosyadaki yerel görsel 1920×1080'e büyütülerek kaydedildi; model 1344×768 üretti.
ChatGPT ve Gemini'nin sürelerini ölçmedim.

## Kurulum (elle)

```bash
git clone https://github.com/mgolcu00/freeimage-local && cd freeimage-local
./install.sh                                   # motoru derler, ~10,8 GB model indirir (SHA-256 kontrollü)
./fi "a red fox in fresh snow, golden hour"    # → outputs/
./fi serve                                     # web arayüzü: http://localhost:7861
```

Önce gerekenler:

- **macOS (Apple Silicon):** `xcode-select --install`, `brew install cmake ninja`
- **Ubuntu / Debian + NVIDIA:** `sudo apt install git cmake ninja-build build-essential curl` ve
  [CUDA toolkit](https://developer.nvidia.com/cuda-downloads) (RTX 50 serisi için 12.8+)
- **Windows + NVIDIA:** WSL2 içinde Ubuntu adımları, NVIDIA CUDA-on-WSL sürücüsüyle (ben böyle çalıştırdım)

Diğer komutlar: `./fi bench` (makinende görsel başına saniye), `./fi doctor` (ne algılandı, hangi ayarlar kullanılıyor).
Her şey klasördeki `.fi/` içinde durur; kaldırmak için onu sil.

İpuçları (freeimage-local'dan):

- **Adım:** 8 en iyi denge; 6 yaklaşık %20 daha hızlı, ten ve tüyde hafif yumuşama olur.
- **Prompt:** sade, betimleyici İngilizce. Negatif prompt gerekmez (CFG 1.0).
- **Boyut:** 64'ün katı. 1024×1024, 896×1152, 768×1344 ve 1344×768 iyi çalışır.

Ayrıntılar, donanım tablosu ve hız ölçümleri: [freeimage-local README](https://github.com/mgolcu00/freeimage-local).

## Lisanslar ve kaynak

- **Z-Image Turbo:** Tongyi-MAI, [Apache 2.0](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo).
- **stable-diffusion.cpp:** [MIT](https://github.com/leejet/stable-diffusion.cpp).
- **freeimage-local betikleri:** [MIT](https://github.com/mgolcu00/freeimage-local), Mert Gölcü. Kurulumun ve hız ayarlarının
  hepsi onun işi; işine yaradıysa [GitHub Sponsors](https://github.com/sponsors/mgolcu00) ya da [freeimage.dev](https://freeimage.dev).
- **`outputs/` görselleri:** benim ürettiğim örnekler. ChatGPT ve Gemini görselleri kendi hesaplarımla üretildi; karşılaştırma için burada.
