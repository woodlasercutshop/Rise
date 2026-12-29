# Магазины на домашнем сервере

Эта ветка ставит магазины WoodLasercut Qazaqstan, Rise и «Жасмин» на ноутбук с Ubuntu и Tailscale.
Магазины работают там без Supabase. Код страниц сервер берёт из веток `main`.

⚠️ Не удаляйте эту ветку. Сервер берёт отсюда новые версии.

## Установка

```
sudo curl -fsSL https://raw.githubusercontent.com/woodlasercutshop/Rise/home-server/shops.py -o /usr/local/bin/shops && sudo python3 /usr/local/bin/shops install
```

Программа спросит пароль базы Supabase. Программа только читает Supabase.

## Команды

| Команда | Действие |
|---|---|
| `sudo shops status` | показать адрес и состояние |
| `sudo shops sync` | взять свежие данные из Supabase до переключения |
| `sudo shops live` | переключить магазины на ноутбук и открыть их для всех |
| `sudo shops update` | взять новую версию сейчас |
| `sudo shops secret telegram` | сохранить токен бота Telegram |
| `sudo shops backup` | сделать копию данных |
| `sudo shops backups` | показать копии |
| `sudo shops restore` | вернуть данные из последней копии |
| `sudo shops remove` | убрать магазины, данные и копии остаются |

## Состав

- `shops.py`: установка, перенос данных, копии, обновления.
- `server.mjs`: готовый сервер. Файл собирает `src/build.mjs` из `src/` и `fn/`.
- `db/`: устройство базы. `fn/`: функции магазинов, такие же, как в Supabase.

Данные людей, пароли и ключи в этой ветке не хранятся.
