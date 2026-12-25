# Генератори графіки INCON

Скрипти, якими зроблено банер YouTube-каналу і анімацію «Підписатися» для сайту.
Потрібні Python 3 з Pillow, шрифт Inter (`/usr/share/fonts/opentype/inter/`) і ffmpeg.
Вхідний файл — логотип INCON (червоні слоники на білому, JPG/PNG).

## Банер YouTube-каналу (2560×1440)

```bash
python3 youtube_banner.py logo.jpg youtube-banner-incon-2560x1440.png preview.png
```

`preview.png` — зменшена копія з зеленою рамкою зони, яку видно на телефоні.

## Анімація «Підписатися» (показ 960×150, файл 1920×300)

```bash
python3 subscribe_gif.py logo.jpg frames
ffmpeg -framerate 25 -i frames/f%03d.png -vf "palettegen=max_colors=256:stats_mode=full" pal.png
ffmpeg -framerate 25 -i frames/f%03d.png -i pal.png -lavfi "paletteuse=dither=sierra2_4a:diff_mode=rectangle" -loop 0 incon-pidpyshis-youtube.gif
ffmpeg -framerate 25 -i frames/f%03d.png -c:v libx264 -pix_fmt yuv420p -crf 18 -preset slow -movflags +faststart incon-pidpyshis-youtube.mp4
```

Код для сайту (відео чіткіше й легше за GIF):

```html
<a href="https://www.youtube.com/@incon.seminar?sub_confirmation=1" target="_blank" rel="noopener">
  <video src="/wp-content/uploads/incon-pidpyshis-youtube.mp4" autoplay loop muted playsinline
         width="960" height="150" style="max-width:100%;height:auto;display:block"></video>
</a>
```

## Shorts-анонс вебінару (1080×1920, 30 fps, 19 с)

`shorts_announcement.py` — ролик «Фінішна пряма 2026» (В. Величко): червона лінія фінішу
перетворює 2026 на 2027, питання на червоному тлі, програма на «рейці», фото лекторки,
дати/ціна/реєстрація, логотип (угорі весь ролик + великий у фіналі). Тексти й таймінги — у функції `frame(t)`.
У папці assets потрібні `og.jpg` (логотип з incon.com.ua, 1200×630) і `vel.jpg` (фото лектора).
`shorts_sound.py` — синтезований звук без авторських прав, синхронізований з картинкою.

```bash
python3 shorts_announcement.py assets frames          # або 4 частини паралельно: ... frames 0 143
python3 shorts_sound.py sfx.wav
ffmpeg -framerate 30 -i frames/f%04d.png -i sfx.wav \
  -filter_complex "[0:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v];[1:a]loudnorm=I=-15:TP=-1.5:LRA=11[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -preset slow -crf 17 -colorspace bt709 -color_primaries bt709 \
  -color_trc bt709 -color_range tv -c:a aac -b:a 192k -movflags +faststart -shortest short.mp4
```

Важливо: `scale=out_color_matrix=bt709` обов'язковий, інакше фірмовий червоний стає помаранчевим.
