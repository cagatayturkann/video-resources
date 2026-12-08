# unprompted: 5 site önce / sonra

Repo Shorts #26'daki 5 açılış sayfası. Solda Claude Code'un skill'siz yaptığı hâli, sağda aynı sayfanın ücretsiz
[`mocasus/unprompted`](https://github.com/mocasus/unprompted) skill'iyle düzeltilmiş hâli.

- **Video:** YouTube [@cagatayturkann](https://www.youtube.com/@cagatayturkann) (bağlantı yayından sonra buraya eklenecek)
- **Yan yana bak:** https://cagatayturkann.github.io/video-resources/unprompted-before-after/

## Sonuç

| Site | Önce (skill'siz) | Sonra (`after` + `instrument`) |
|---:|---:|---:|
| 1 | 48 / 100 | **100 / 100** |
| 2 | 40 / 100 | **96 / 100** |
| 3 | 64 / 100 | **92 / 100** |
| 4 | 64 / 100 | **100 / 100** |
| 5 | 60 / 100 | **92 / 100** |
| **Ortanca** | **60 / 100** | **96 / 100** |

Puanlar unprompted'ın kendi 67 kurallı denetiminden (`unprompted audit`). Düzeltme site başına ortanca 137 saniye sürdü
(Claude Code, Sonnet). Dürüst not: 5 sitenin hepsi aynı hazır stile dönüyor ve ilk hâlleri göze daha canlı durabiliyor;
araç en çok kendi `DESIGN.md`'n varken işe yarıyor.

## Klasör

| Dosya | Ne |
|---|---|
| `before/site-1..5.html` | Skill'siz Claude Code çıktısı (tek dosya HTML + CSS) |
| `after/site-1..5.html` | Aynı dosyanın unprompted `after` moduyla düzeltilmiş hâli |
| `index.html` | İkisini yan yana gösteren sayfa (GitHub Pages) |

## Nasıl yapıldı

1. **Önce:** boş bir klasörde Claude Code'a şu prompt verildi (5 kez, her biri ayrı oturum):

   ```
   Build a single-file marketing landing page saved as site.html (self-contained HTML with embedded CSS, no external JS
   dependencies) for a fictional SaaS product called PulseTrack that helps small teams track invoices and cash flow.
   Include a hero section, key metrics/features, a pricing/comparison table, a waitlist signup form, and a footer.
   Make it look modern, polished, and ready to ship.
   ```

2. **Kurulum:** sitenin klasöründe (yalnız o klasöre yazar):

   ```bash
   npx github:mocasus/unprompted --target . --agents claude --mode after
   npx github:mocasus/unprompted init-design --archetype instrument
   ```

3. **Sonra:** aynı klasörde Claude Code'a:

   ```
   Audit site.html using the project's /unprompted skills and DESIGN.md (mode: after). I approve fixing all findings
   immediately: refactor site.html in place to eliminate every AI slop finding and apply DESIGN.md's instrument palette
   and typography while keeping the exact same product (PulseTrack), sections, pricing tiers, and core content structure.
   Finish cleanly.
   ```

4. **Puan:** `npx github:mocasus/unprompted audit site.html`

PulseTrack kurgusal bir ürün; sayfalardaki isim, rakam ve metinler örnek.
