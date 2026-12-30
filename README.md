# Магазины на домашнем сервере

Эта ветка ставит магазины на ноутбук с Ubuntu и Tailscale. Магазины работают там без Supabase.
Каждый магазин работает отдельно. У каждого своя база данных, своя программа, свои фото, свои копии и свой адрес.

⚠️ Не удаляйте эту ветку. Сервер берёт отсюда новые версии.

| Имя | Магазин | База | Адрес на сервере |
|---|---|---|---|
| `rise` | Rise | `shop_rise` | `/Rise/` |
| `woodlasercut` | WoodLasercut Qazaqstan | `shop_woodlasercut` | `/WoodLasercutQazaqstan/` |
| `jasmin` | «Жасмин» | `shop_jasmin` | `/Jasmin/` |
| `bot` | Бот контроля сайтов | `shop_bot` | нет страницы |

## Установка одного магазина

```
sudo curl -fsSL https://raw.githubusercontent.com/woodlasercutshop/Rise/home-server/shops.py -o /usr/local/bin/shops && sudo python3 /usr/local/bin/shops install rise
```

Программа спросит пароль базы Supabase. Программа только читает Supabase.
Установка одного магазина не меняет другие магазины.

## Команды

Добавьте имя магазина, чтобы команда работала только с ним. Все команды: `head -30 /usr/local/bin/shops`.

## Состав

- `shops.py`: установка, перенос данных, копии, обновления.
- `rise/`, `woodlasercut/`, `jasmin/`, `bot/`: готовая программа и устройство базы. Их собирает `src/build.mjs` из `src/`, `fn/` и `db/`.

Данные людей, пароли и ключи в этой ветке не хранятся.
