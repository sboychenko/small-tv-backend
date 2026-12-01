# Small TV Backend

Python-сервис отдаёт данные для экрана Smart TV. Публичный маршрут [`GET /small-tv`](https://example.ru/small-tv) доступен без авторизации.

```json
{"youtube":{"subscribers":274,"views":123901}}
```

Значения в примере условные. YouTube округляет публичный счётчик подписчиков вниз до трёх значащих цифр. Если счётчик скрыт, сервис отдаёт `null` в поле `subscribers`. Дополнительные источники можно добавлять отдельными объектами верхнего уровня.

В примерах и файлах проекта `example.ru` — заглушка. Перед развёртыванием подставь свой домен в конфигурацию Nginx и URL источника данных в теме.

## Устройство и тема

Проект рассчитан на настольный Wi-Fi-дисплей **GeekMagic SmallTV Ultra**. Тема в репозитории использует экран 240 × 240 пикселей. [Репозиторий производителя](https://github.com/GeekMagicClock/smalltv-ultra)

Для запуска темы нужна кастомная прошивка **smalltv-mod** с поддержкой формата `.stheme` и режима **Theme clock**. Бэкенд работает на VPS, а прошивка сама запрашивает JSON и подставляет значения в тему. Инструкции по установке прошивки зависят от модели устройства. [Документация smalltv-mod](https://giovi321.github.io/smalltv-mod/) · [Документация по темам](https://giovi321.github.io/smalltv-mod/features/themes/)

Чтобы изменить оформление, открой [`youtube-dash-1.stheme`](youtube-dash-1.stheme) в редакторе и экспортируй обновлённый пакет. Установи его через веб-интерфейс устройства и выбери **Theme clock**. [Открыть SmallTV Studio](https://giovi321.github.io/smalltv-studio/)

Тема опрашивает `http://example.ru/small-tv` каждые 300 секунд и отображает `youtube.subscribers` и `youtube.views`. Для проверки источника в браузерном редакторе, открытом по HTTPS, используй [HTTPS-адрес API](https://example.ru/small-tv).

### Как выглядит экран

![Экран темы YouTube с числом подписчиков, просмотрами и датой](docs/youtube-dashboard.png)

Превью отрисовано из текущего `.stheme` с примером данных API. На устройстве дата и счётчики обновляются, а кот анимирован.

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

Рабочий каталог расположен в `/root/small-tv`. Контейнер привязывает порт к `127.0.0.1:18769`.

При обновлении исходников сохрани серверный `.env`. Сборка и запуск из каталога на VPS:

```sh
cd /root/small-tv
docker compose up -d --build
curl -fsS https://example.ru/small-tv
```

### Nginx и доступ по HTTP

Маршрут [`http://example.ru/small-tv`](http://example.ru/small-tv) отдаёт JSON напрямую, без TLS и редиректа. HTTPS тоже доступен. Остальные пути на порту 80, включая `/small-tv/` со слешем, перенаправляются на HTTPS.

1. Установи `nginx.conf` как `/etc/nginx/snippets/small-tv.conf` и подключи его через `include /etc/nginx/snippets/small-tv.conf;` внутри существующего HTTPS-блока домена.
2. Замени существующий блок `server` для порта 80 содержимым `nginx-http.conf`. Редирект задан внутри `location /`, чтобы точное правило `location = /small-tv` могло обработать запрос. Правила `return` и `if` с редиректом на уровне HTTP-блока нужно удалить, поскольку они выполняются до выбора `location`.
3. Проверь конфигурацию и перечитай её.

```sh
sudo nginx -t && sudo systemctl reload nginx
curl -i http://example.ru/small-tv
curl -I http://example.ru/
```

Первый запрос должен вернуть `200` с JSON при заполненном кэше, второй — `301` на HTTPS. Для редактора темы, открытого по HTTPS, используй HTTPS-адрес API, поскольку браузер может блокировать HTTP-запрос как смешанный контент.
