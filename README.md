# Small TV Backend

Python-сервис отдаёт данные для экрана Smart TV. Публичный маршрут [`GET /small-tv`](https://app.sboychenko.ru/small-tv) доступен без авторизации.

```json
{"youtube":{"subscribers":274,"views":123901}}
```

Значения в примере условные. YouTube округляет публичный счётчик подписчиков вниз до трёх значащих цифр. Если счётчик скрыт, сервис отдаёт `null` в поле `subscribers`. Дополнительные источники можно добавлять отдельными объектами верхнего уровня.

## Получение ключа YouTube Data API

1. Войди в Google-аккаунт и выбери или создай проект в Google Cloud Console.
2. Открой [YouTube Data API v3](https://console.cloud.google.com/apis/library/youtube.googleapis.com) и нажми **Enable**.
3. В том же проекте открой [Credentials](https://console.cloud.google.com/apis/credentials) и выбери **Create credentials → API key**.
4. В настройках созданного ключа в разделе **API restrictions** выбери **Restrict key** и укажи **YouTube Data API v3**.
5. Сохрани ключ в переменной `YOUTUBE_API_KEY` в файле `.env`. Для сервиса на VPS этот файл находится в `/root/small-tv/.env`.

## Локальный запуск

Нужны Docker и Docker Compose. Скопируй настройки и укажи свой ключ YouTube Data API v3 в `.env`. В шаблоне уже указан ID канала @sboychenko_life.

```sh
cp .env.example .env
```

```sh
docker compose up -d --build
curl -i http://127.0.0.1:18769/small-tv
```

`.env` исключён из Git и контекста сборки. Образ называется `small-tv:local`. Проверка процесса `GET /healthz` возвращает `204`.

## Обновление данных

Один рабочий процесс запрашивает статистику при запуске и затем с интервалом `YOUTUBE_REFRESH_SECONDS` (по умолчанию 300 секунд). HTTP-маршрут отдаёт готовый JSON из памяти. При сбое YouTube последняя успешная выдача доступна до 24 часов с момента обновления. Пустой или просроченный кэш возвращает `503` с телом `{"error":"unavailable"}`.

## VPS

Рабочий каталог расположен в `/root/small-tv`. Контейнер привязывает порт к `127.0.0.1:18769`. Файл `nginx.conf` содержит правило маршрутизации, которое подключается внутри существующего HTTPS-блока для `app.sboychenko.ru`.

При обновлении исходников сохрани серверный `.env`. Сборка и запуск из каталога на VPS:

```sh
cd /root/small-tv
docker compose up -d --build
curl -fsS https://app.sboychenko.ru/small-tv
```
