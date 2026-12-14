#!/usr/bin/liquidsoap

# ============================================================
#  Liquidsoap: собирает эфир радио и отдаёт его в Icecast
# ============================================================

# Логи в stdout (удобно смотреть через docker logs)
settings.log.stdout.set(true)
settings.log.level.set(3)

# --- Источники аудио ---

# Основной плейлист: все треки из папки media/music.
# mode="randomize" — случайный порядок, reload — перечитывать папку.
music = playlist(
  mode="randomize",
  reload=60,
  reload_mode="seconds",
  "/media/music"
)

# Джинглы/реклама из папки media/jingles (может быть пустой).
jingles = playlist(
  mode="randomize",
  reload=60,
  reload_mode="seconds",
  "/media/jingles"
)

# Если папка с музыкой пуста — не падаем, играем тишину-заглушку.
music = fallback(track_sensitive=false, [music, blank(duration=2.0)])

# Вставляем джингл примерно каждые 4 трека (если джинглы есть).
# rotate чередует источники: 3 трека музыки, затем 1 джингл.
radio =
  fallback(
    track_sensitive=false,
    [
      rotate(weights=[3, 1], [music, jingles]),
      music
    ]
  )

# Нормализуем громкость и делаем плавные переходы между треками.
radio = crossfade(fade_in=1.0, fade_out=1.0, duration=3.0, radio)
radio = mksafe(radio)

# --- Вывод в Icecast ---
# Пароль должен совпадать с <source-password> в icecast/icecast.xml.
output.icecast(
  %mp3(bitrate=128),
  host="icecast",
  port=8000,
  password="change_me_source",
  mount="radio",
  name="Prototype Radio",
  description="Наше радио: музыка, реклама, новости",
  genre="Various",
  radio
)
