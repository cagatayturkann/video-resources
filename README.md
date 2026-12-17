# Video kaynakları

[YouTube @cagatayturkann](https://www.youtube.com/@cagatayturkann) videolarında "açıklamada ücretsiz" dediğim her şey burada:
prompt'lar, çalışan dosyalar ve kurulum notları. Her video kendi klasöründe.

| Video | Ne var | Klasör |
|---|---|---|
| Reels · Aynı prompt, 3 yapay zekâ: hangisi 0 TL? | Kendi PC'nde ücretsiz görsel: Z-Image Turbo kurulumu (Claude Code'a yapıştırılacak prompt + elle kurulum), prompt, ChatGPT / Gemini / yerel 3 çıktı, RTX 3070'te 10,6 sn | [`local-image-z-image-turbo`](local-image-z-image-turbo/) |
| Reels (EN) · Graphify claims 70x fewer tokens. I measured it | The test script: 2 FastAPI clones (with and without a Graphify graph), the same question 5 times per side with `claude -p`, and my 10 runs (107K vs 144K tokens on average; no reduction on this question) | [`graphify-measured`](graphify-measured/) |
| Reels (EN) · One prompt, one Three.js jellyfish | The prompt and all 3 runs (498 / 549 / 559 lines, $1.40–1.89), each one `index.html` ([watch it live](https://cagatayturkann.github.io/video-resources/threejs-jellyfish/)) | [`threejs-jellyfish`](threejs-jellyfish/) |
| Reels · Videolarımın müziğini de yapay zekâ yapıyor | ACE-Step 1.5 ile kendi bilgisayarında telifsiz müzik: 3 tarzın prompt'u (lo-fi 85, elektronik 120, sinematik 100 BPM), ayarlar ve kurulum | [`ai-music-ace-step`](ai-music-ace-step/) |
| Reels (EN) · Opus vs Sonnet, same landing page | Same prompt, 5 runs per model: the prompt, all 10 pages, cost and time ([side by side](https://cagatayturkann.github.io/video-resources/opus-vs-sonnet-landing/)) | [`opus-vs-sonnet-landing`](opus-vs-sonnet-landing/) |
| Reels · 25 skill kurdum, 11'i hiç açılmadı | Kurduğun her Claude Code skill'inin kaç kez açıldığını ve bir kurala ya da ajana bağlı olup olmadığını sayan betik | [`claude-code-skill-usage`](claude-code-skill-usage/) |
| Reels · Claude Code Wrapped | Kendi Claude Code sayılarını çıkaran betik: oturum, mesaj, soru, en çok yazdığın kelime, gece payı, komut, token | [`claude-code-wrapped`](claude-code-wrapped/) |
| Token Nedir? Türkçe Yazınca Neden Daha Çok Ödüyorsun | Claude Code faturanı hesaplayan betik: API karşılığı, önbellek payı, modeller, Türkçe payı | [`claude-code-bill`](claude-code-bill/) |
| Google Antigravity ile Ücretsiz 3B Short Yap: 4 Dosya | 4 katmanlı prompt şablonu (TR + [EN](antigravity-3d-short/PROMPT.en.md)), Blender + ses + birleştirme dosyaları | [`antigravity-3d-short`](antigravity-3d-short/) |
| Repo Shorts #26 · unprompted | 5 sitenin önce / sonra hâli, prompt'lar ve komutlar ([yan yana bak](https://cagatayturkann.github.io/video-resources/unprompted-before-after/)) | [`unprompted-before-after`](unprompted-before-after/) |

## Nasıl kullanılır

1. Videonun klasörünü aç; `README.md` neyin ne yaptığını ve hangi sırayla çalıştırılacağını anlatır.
2. Prompt'lar `PROMPT.md`'de: olduğu gibi kopyala, yalnız konuyu değiştir.
3. Bir şey çalışmazsa ya da farklı sonuç alırsan videonun altına yaz.

## English

Free prompts and working files from my YouTube videos, one folder per video. The notes are in Turkish; the code and comments
are in English.

## Lisans

Kod MIT lisanslı ([`LICENSE`](LICENSE)). Her klasördeki ses ve görsel dosyaların kendi lisansı yanındaki `.licence.json`
dosyasında yazar.
