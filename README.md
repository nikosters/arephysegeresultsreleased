# Статус результатов ЕГЭ по физике

Сервис проверяет строку «Физика» в панели основного периода на сайте результатов ЕГЭ Санкт-Петербурга. На странице отображаются только ответ «да»/«нет» и время последней успешной проверки.

## Запуск

### Готовый образ из GHCR

После первой успешной сборки в GitHub Actions:

```bash
cp .env.example .env
docker compose pull
docker compose up -d --no-build
```

По умолчанию используется образ `ghcr.io/nikosters/arephysegeresultsreleased:latest`.
Другой тег или реестр можно задать в `.env`:

```dotenv
IMAGE_NAME=ghcr.io/nikosters/arephysegeresultsreleased:v1.0.0
```

Если пакет в GHCR приватный, перед скачиванием потребуется выполнить `docker login ghcr.io`. Для публичного сайта пакет удобнее один раз переключить в GitHub в режим Public.

### Локальная сборка

```bash
cp .env.example .env
docker compose up -d --build
```

Сайт будет доступен по адресу <http://localhost:8000>.

Настройки в `.env`:

- `CHECK_INTERVAL_SECONDS` — интервал проверок в секундах, минимум 10, по умолчанию 300;
- `REQUEST_TIMEOUT_SECONDS` — таймаут запроса к источнику;
- `APP_PORT` — внешний порт сайта;
- `SOURCE_URL` — адрес страницы-источника (можно раскомментировать для замены).

Остановка:

```bash
docker compose down
```

Последний успешный статус хранится в Docker volume `status-data`. Ошибка запроса не подменяет известный статус значением «нет».

## Публикация образа

Workflow `.github/workflows/publish.yml` публикует образ в GitHub Container Registry:

- push в `master` — теги `latest`, `master` и `sha-...`;
- Git-тег вида `v1.2.3` — теги `1.2.3`, `1.2` и `sha-...`;
- ручной запуск через вкладку Actions — тег текущей ветки и `sha-...`.

Дополнительные секреты не нужны: workflow использует автоматически выдаваемый `GITHUB_TOKEN` с правом `packages: write`.
