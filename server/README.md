# Rise на домашнем сервере

Нужны Ubuntu и Tailscale. Supabase нужен один раз: программа копирует из него данные.

## Установка

```
sudo curl -fsSL https://raw.githubusercontent.com/woodlasercutshop/Rise/main/server/rise.py -o /usr/local/bin/rise && sudo python3 /usr/local/bin/rise install
```

## Команды

- `sudo rise status`: адрес и состояние.
- `sudo rise move`: перенос данных ещё раз. Команда работает только до переключения сайта.
- `sudo rise password`: новый пароль продавца или разработчика.
- `sudo rise ai`: ключ ИИ.
- `sudo rise update`: новая версия сейчас.
- `sudo rise backup`, `sudo rise backups`, `sudo rise restore КОПИЯ`: копии данных.
- `sudo rise remove`: удаление магазина. Данные и копии остаются.

## Как это работает

- Tailscale Funnel открывает адрес `/Rise` на порту 443, 10000 или 8443. Другие адреса этого порта не меняются.
- `home.mjs` раздаёт страницы и фото, отправляет уведомления, создаёт прайс-лист Kaspi. Он слушает только `127.0.0.1:8317`.
- База PostgreSQL `rise` принимает только системного пользователя `rise`. Устройство базы: `db/01_schema.sql`.
- Фото: `/var/lib/rise/photos`. Копии: `/var/backups/rise`, каждый день в 03:40, хранятся 30 копий.
- Новая версия из ветки `main` ставится каждые 10 минут. Если она не работает, старая возвращается.
- Telegram-бот контроля сайтов читает новые заказы, заявки и чаты по адресу `/Rise/bot`. Сервер отвечает только боту с ключом.
- Напоминания работают после переключения сайта: файл `config.js` содержит строку `api:`.

## Сборка `home.mjs`

`home.mjs` собран из `src/home.mjs` и библиотеки pg 8.23.1 (лицензия MIT):

```
npm i --prefix /tmp/b pg@8.23.1 esbuild
/tmp/b/node_modules/.bin/esbuild server/src/home.mjs --bundle --platform=node --format=esm --target=node20 --charset=utf8 --legal-comments=inline --alias:pg=/tmp/b/node_modules/pg --external:pg-native --banner:js="import { createRequire as __cr } from 'node:module'; const require = __cr(import.meta.url);" --outfile=server/home.mjs
```
