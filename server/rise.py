#!/usr/bin/python3
"""Магазин Rise полностью на домашнем сервере (Ubuntu + Tailscale).

  sudo rise install             поставить магазин и перенести данные из Supabase
  sudo rise status              адрес и состояние
  sudo rise move                перенести данные из Supabase ещё раз (до переключения сайта)
  sudo rise password            новый пароль продавца или разработчика
  sudo rise ai                  ключ ИИ
  sudo rise update              взять новую версию сейчас
  sudo rise backup              сделать копию сейчас
  sudo rise backups             список копий
  sudo rise restore [копия]     вернуть данные из копии
  sudo rise remove              убрать магазин, данные и копии остаются

Страницы, база и фото работают на этом ноутбуке. Пароля у базы нет: доступ есть только у системного
пользователя rise. Пароль базы Supabase программа не хранит. Из Supabase программа только читает.
Другие сайты сервера программа не меняет.
"""
import builtins, datetime, getpass, io, json, os, pwd, re, shutil, signal, socket, subprocess, sys, tarfile, time, urllib.error, urllib.parse, urllib.request

APP = 'Rise'
SRC = f'https://codeload.github.com/woodlasercutshop/{APP}/tar.gz/refs/heads/main'
BIN = '/usr/local/bin/rise'
STATE = '/var/lib/rise-new'              # новая версия, создаёт systemd (StateDirectory)
UNIT = '/etc/systemd/system/rise-update'
LIB, DATA, COPIES = '/usr/local/lib/rise', '/var/lib/rise', '/var/backups/rise'
LOCAL, ENV = 8317, '/etc/rise.env'         # порт сервера: только внутри ноутбука
REF = 'diolhyjjjkvzlnxosvpb'            # прежний сервер: только для переноса
OLD = f'https://{REF}.supabase.co'
FROM = [(f'aws-{n}-eu-central-1.pooler.supabase.com', f'postgres.{REF}') for n in (1, 0, 2, 3)] + [(f'db.{REF}.supabase.co', 'postgres')]
TLS = 'verify-ca'                       # база Supabase: только с её сертификатом
CA = '''-----BEGIN CERTIFICATE-----
MIIDxDCCAqygAwIBAgIUbLxMod62P2ktCiAkxnKJwtE9VPYwDQYJKoZIhvcNAQEL
BQAwazELMAkGA1UEBhMCVVMxEDAOBgNVBAgMB0RlbHdhcmUxEzARBgNVBAcMCk5l
dyBDYXN0bGUxFTATBgNVBAoMDFN1cGFiYXNlIEluYzEeMBwGA1UEAwwVU3VwYWJh
c2UgUm9vdCAyMDIxIENBMB4XDTIxMDQyODEwNTY1M1oXDTMxMDQyNjEwNTY1M1ow
azELMAkGA1UEBhMCVVMxEDAOBgNVBAgMB0RlbHdhcmUxEzARBgNVBAcMCk5ldyBD
YXN0bGUxFTATBgNVBAoMDFN1cGFiYXNlIEluYzEeMBwGA1UEAwwVU3VwYWJhc2Ug
Um9vdCAyMDIxIENBMIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAqQXW
QyHOB+qR2GJobCq/CBmQ40G0oDmCC3mzVnn8sv4XNeWtE5XcEL0uVih7Jo4Dkx1Q
DmGHBH1zDfgs2qXiLb6xpw/CKQPypZW1JssOTMIfQppNQ87K75Ya0p25Y3ePS2t2
GtvHxNjUV6kjOZjEn2yWEcBdpOVCUYBVFBNMB4YBHkNRDa/+S4uywAoaTWnCJLUi
cvTlHmMw6xSQQn1UfRQHk50DMCEJ7Cy1RxrZJrkXXRP3LqQL2ijJ6F4yMfh+Gyb4
O4XajoVj/+R4GwywKYrrS8PrSNtwxr5StlQO8zIQUSMiq26wM8mgELFlS/32Uclt
NaQ1xBRizkzpZct9DwIDAQABo2AwXjALBgNVHQ8EBAMCAQYwHQYDVR0OBBYEFKjX
uXY32CztkhImng4yJNUtaUYsMB8GA1UdIwQYMBaAFKjXuXY32CztkhImng4yJNUt
aUYsMA8GA1UdEwEB/wQFMAMBAf8wDQYJKoZIhvcNAQELBQADggEBAB8spzNn+4VU
tVxbdMaX+39Z50sc7uATmus16jmmHjhIHz+l/9GlJ5KqAMOx26mPZgfzG7oneL2b
VW+WgYUkTT3XEPFWnTp2RJwQao8/tYPXWEJDc0WVQHrpmnWOFKU/d3MqBgBm5y+6
jB81TU/RG2rVerPDWP+1MMcNNy0491CTL5XQZ7JfDJJ9CCmXSdtTl4uUQnSuv/Qx
Cea13BX2ZgJc7Au30vihLhub52De4P/4gonKsNHYdbWjg7OWKwNv/zitGDVDB9Y2
CMTyZKG3XEu5Ghl1LEnI3QmEKsqaCLv12BnVjbkSeZsMnevJPs1Ye6TjjJwdik5P
o/bKiIz+Fq8=
-----END CERTIFICATE-----
'''
KEEP = 30                               # сколько копий хранить
TARGET = f'http://127.0.0.1:{LOCAL}/{APP}'
PORTS = (443, 10000, 8443)              # Tailscale открывает для всех только эти порты
OK_PATH = re.compile(r'^(?!(?:server|supabase|tools|db|demo)/)(?:[\w-]+/)*[\w-][\w.-]*\.(?:html|js|css|json|webmanifest|woff2|png|jpe?g|webp|avif|svg|ico|gif|mp4|txt|pdf)$')
CORE = {'db/01_schema.sql': 'schema.sql', 'server/home.mjs': 'home.mjs', 'config.js': 'config.js'}
CREATE = "create database %s owner rise encoding 'UTF8' locale 'C.UTF-8' locale_provider icu icu_locale 'en-US' template template0;"
TUNE = ('revoke all on database rise from public;', "alter database rise set timezone = 'UTC';")
MAX_FILE, MAX_ALL = 6 << 20, 160 << 20

SERVICE = f"""[Unit]
Description=Rise: new version from GitHub
Wants=network-online.target
After=network-online.target

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 -I {BIN} fetch
ExecStartPost=+/usr/bin/python3 -I {BIN} apply
DynamicUser=yes
StateDirectory=rise-new
UMask=0022
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateDevices=yes
CapabilityBoundingSet=
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
MemoryMax=600M
TimeoutStartSec=600
"""
TIMER = """[Unit]
Description=Rise: check for a new version

[Timer]
OnBootSec=2min
OnUnitActiveSec=10min
RandomizedDelaySec=60

[Install]
WantedBy=timers.target
"""
APP_UNIT = """[Unit]
Description=Rise: application server
Wants=postgresql.service
After=postgresql.service
StartLimitIntervalSec=0

[Service]
User=rise
Group=rise
ExecStart=/usr/bin/node {LIB}/srv/current/home.mjs
EnvironmentFile=-/etc/rise.env
Environment=NODE_ENV=production RISE_PORT={LOCAL} RISE_FILES={DATA}/photos RISE_SRV={LIB}/srv/current RISE_PGPORT=@PORT@ RISE_URL=@URL@
Restart=always
RestartSec=3
StateDirectory=rise
StateDirectoryMode=0700
UMask=0077
RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6
IPAddressDeny=10.0.0.0/8 172.16.0.0/12 192.168.0.0/16 169.254.0.0/16 100.64.0.0/10 fc00::/7 fe80::/10
IPAddressAllow=127.0.0.0/8 ::1/128 100.100.100.100
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictSUIDSGID=yes
RestrictNamespaces=yes
LockPersonality=yes
CapabilityBoundingSet=
MemoryMax=700M

[Install]
WantedBy=multi-user.target
""".replace('{LIB}', LIB).replace('{LOCAL}', str(LOCAL)).replace('{DATA}', DATA)
COPY_UNIT = f"""[Unit]
Description=Rise: daily copy of data
After=postgresql.service

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 -I {BIN} backup
Nice=10
"""
COPY_TIMER = """[Unit]
Description=Rise: daily copy of data

[Timer]
OnCalendar=*-*-* 03:40:00 Asia/Almaty
Persistent=true

[Install]
WantedBy=timers.target
"""


def print(*a, **k):
    try:
        builtins.print(*a, **k)
    except OSError:
        pass


def stop(text):
    print('\nСТОП. ' + text)
    sys.exit(1)


def run(*a, check=True, env=None):
    r = subprocess.run(a, stdin=subprocess.DEVNULL, capture_output=True, text=True, env={**os.environ, **(env or {})})
    if check and r.returncode:
        stop(f'Команда не сработала: {" ".join(a)}\n{(r.stderr or r.stdout).strip()[-600:]}')
    return r.stdout


# ---------- загрузка файлов (без прав root, запускает systemd) ----------
def fetch():
    os.umask(0o022)
    tag_file = STATE + '/etag'
    tag = open(tag_file).read() if os.path.exists(tag_file) and os.path.exists(STATE + '/next') else ''
    req = urllib.request.Request(SRC, headers={'User-Agent': 'home-apps', **({'If-None-Match': tag} if tag else {})})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data, new = r.read(MAX_ALL + 1), r.headers.get('ETag', '')
    except urllib.error.HTTPError as e:
        if e.code != 304:
            raise
        return print('Версия не изменилась.')
    if len(data) > MAX_ALL:
        raise SystemExit('Архив слишком большой.')
    files, total = {}, 0
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as t:
        for m in t:
            name = m.name.partition('/')[2]
            if not m.isreg() or not (OK_PATH.match(name) or name in CORE):
                continue
            total += m.size
            if m.size > MAX_FILE or total > MAX_ALL:
                raise SystemExit('Файл слишком большой: ' + name)
            files[name] = t.extractfile(m).read()
    need = ('index.html', 'sw.js', 'manifest.webmanifest', 'js/app.js', 'js/api.js', 'js/protect.js', 'css/app.css', *CORE)
    bad = [n for n in need if not files.get(n)]
    if bad:
        raise SystemExit('В новой версии нет файлов: ' + ', '.join(bad) + '. Старая версия осталась.')
    if b'js/protect.js' not in files['index.html']:
        raise SystemExit('В новой версии нет защиты от копирования. Старая версия осталась.')
    ver = time.strftime('%Y%m%d-%H%M%S', time.gmtime())
    top = f'{STATE}/srv/{ver}'
    shutil.rmtree(top, ignore_errors=True)
    for name, body in files.items():
        p = f'{top}/' + CORE.get(name, 'www/' + name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(body)
    with open(tag_file, 'w') as f:
        f.write(new)
    with open(STATE + '/next', 'w') as f:
        f.write(ver)
    print(f'Загружена версия {ver}. Файлов: {len(files)}.')


def point(link, target):
    """Заменяет ссылку без перерыва."""
    tmp = link + '.new'
    if os.path.lexists(tmp):
        os.unlink(tmp)
    os.symlink(target, tmp)
    os.replace(tmp, link)


def http(path=f'/{APP}/health', body=None):
    """Запрос к серверу магазина внутри ноутбука."""
    try:
        with socket.create_connection(('127.0.0.1', LOCAL), 60) as c:
            data = b'' if body is None else json.dumps(body).encode()
            c.sendall(f'{"GET" if body is None else "POST"} {path} HTTP/1.0\r\nHost: home\r\nConnection: close\r\nContent-Type: application/json\r\n'
                      f'Content-Length: {len(data)}\r\n\r\n'.encode() + data)
            out = b''
            while d := c.recv(65536):
                out += d
        head, _, text = out.partition(b'\r\n\r\n')
        return text if b' 200 ' in head.split(b'\r\n')[0] else b''
    except OSError:
        return b''


def api(a, p=None, t=None):
    """Действие магазина на этом сервере."""
    try:
        return json.loads(http(f'/{APP}/api', {'a': a, 't': t, 'p': p or {}}) or b'{"error":"server"}')
    except ValueError:
        return {'error': 'server'}


def healthy(wait=60):
    end = time.time() + wait
    while time.time() < end:
        if b'"ok":true' in http() and 'products' in api('catalog') and b'js/protect.js' in http(f'/{APP}/'):
            return True
        if run('systemctl', 'show', 'rise.service', '-p', 'NRestarts', '--value', check=False).strip() not in ('', '0', '1'):
            return False                # сервер падает снова и снова
        time.sleep(1)
    return False


def apply():
    """Ставит загруженную версию: сервер, база, страницы. Если сервер не отвечает, возвращает старую версию."""
    if not os.path.exists(STATE + '/next') or not os.path.exists('/etc/systemd/system/rise.service'):
        return
    ver = open(STATE + '/next').read().strip()
    if not re.fullmatch(r'\d{8}-\d{6}', ver):
        raise SystemExit('Неверный номер версии.')
    srv, cur = LIB + '/srv', LIB + '/srv/current'
    old = os.readlink(cur) if os.path.islink(cur) else ''
    if old == ver:
        return
    os.makedirs(srv, exist_ok=True)
    if old != ver:
        shutil.rmtree(f'{srv}/{ver}', ignore_errors=True)
        shutil.copytree(f'{STATE}/srv/{ver}', f'{srv}/{ver}')
        same = old and open(f'{srv}/{old}/schema.sql', 'rb').read() == open(f'{srv}/{ver}/schema.sql', 'rb').read()
        if old and not same:
            backup('до обновления')
        point(cur, ver)
    run('systemctl', 'restart', 'rise.service')
    if not healthy():
        log = run('journalctl', '-u', 'rise.service', '-n', '8', '-o', 'cat', '--no-pager', check=False)
        if old and old != ver:
            point(cur, old)
            run('systemctl', 'restart', 'rise.service')
            shutil.rmtree(f'{srv}/{ver}', ignore_errors=True)
            with open(STATE + '/next', 'w') as f:
                f.write(old)             # плохая версия не ставится второй раз
            raise SystemExit(f'Новая версия не работает. Вернул старую.\n{log}')
        raise SystemExit(f'Сервер приложения не отвечает.\n{log}')
    for d in (STATE + '/srv', srv):
        names = sorted(x for x in os.listdir(d) if re.fullmatch(r'\d{8}-\d{6}', x))
        for x in names[:-2]:
            if x != ver:
                shutil.rmtree(f'{d}/{x}', ignore_errors=True)
    print(f'Версия {ver} работает.')


# ---------- база и копии ----------
def pg_port():
    """Порт запущенной базы Ubuntu. Основной порт 5432 берём первым."""
    rows = [r.split() for r in run('pg_lsclusters', '-h', check=False).splitlines()]
    ports = sorted((int(r[2]) for r in rows if len(r) > 3 and r[3].startswith('online')), key=lambda p: (p != 5432, p))
    return ports[0] if ports else None


def unit_port():
    m = re.search(r'RISE_PGPORT=(\d+)', open('/etc/systemd/system/rise.service').read()) if os.path.exists('/etc/systemd/system/rise.service') else None
    return m.group(1) if m else stop('Магазин не стоит. Введите: sudo rise install')


def as_user(user, *a, **k):
    return subprocess.run(['runuser', '-u', user, '--', *a], cwd='/', capture_output=True, **k)


def sql(text, user='rise', db='rise', port=None, **v):
    """Запрос к базе. Значения идут отдельно от текста запроса."""
    args = [x for k, val in v.items() for x in ('-v', f'{k}={val}')]
    r = as_user(user, 'psql', '-XqAt', '-p', str(port or unit_port()), '-d', db, '-v', 'ON_ERROR_STOP=1', *args, '-f', '-', input=text.encode())
    if r.returncode:
        err = re.sub(r'^.*?ERROR:\s*', '', r.stderr.decode(errors='replace').strip(), flags=re.S).splitlines()
        stop('База: ' + (err[0] if err else 'ошибка'))
    return r.stdout.decode().strip()


def phone(t):
    d = re.sub(r'\D', '', t)
    d = '7' + d[-10:] if len(d) in (10, 11) and (len(d) == 10 or d[0] in '78') else ''
    return d or stop('Проверьте номер телефона: ' + t)


def link_tree(a, b):
    """Копия папки фото. Фото не меняются, поэтому копия не занимает место второй раз."""
    def one(x, y):
        try:
            os.link(x, y)
        except OSError:
            shutil.copy2(x, y)
    shutil.copytree(a, b, copy_function=one, ignore=shutil.ignore_patterns('*.tmp'))


def backup(why=''):
    os.makedirs(COPIES, exist_ok=True)
    os.chmod(COPIES, 0o700)
    while True:
        name = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5))).strftime('%Y-%m-%d_%H-%M-%S')
        if not os.path.exists(f'{COPIES}/{name}') and not os.path.exists(f'{COPIES}/.{name}'):
            break
        time.sleep(0.3)
    tmp, port = f'{COPIES}/.{name}', unit_port()
    os.mkdir(tmp, 0o700)
    os.umask(0o077)
    with open(tmp + '/base.dump', 'wb') as f:
        r = subprocess.run(['runuser', '-u', 'rise', '--', 'pg_dump', '-p', port, '-d', 'rise', '-Fc'], cwd='/', stdout=f, stderr=subprocess.PIPE)
        f.flush()
        os.fsync(f.fileno())
    ok = r.returncode == 0 and subprocess.run(['pg_restore', '-l', tmp + '/base.dump'], capture_output=True).returncode == 0
    if not ok:
        shutil.rmtree(tmp)
        stop('Копия не сделана: ' + r.stderr.decode(errors='replace')[-300:])
    if os.path.isdir(DATA + '/photos'):
        link_tree(DATA + '/photos', tmp + '/photos')
    if why:
        open(tmp + '/why.txt', 'w').write(why)
    os.rename(tmp, f'{COPIES}/{name}')
    for x in copies()[KEEP:]:
        shutil.rmtree(f'{COPIES}/{x}')
    os.umask(0o022)
    print(f'Копия готова: {name}')
    return name


def copies():
    """Готовые копии, новые первыми."""
    return sorted((x for x in (os.listdir(COPIES) if os.path.isdir(COPIES) else []) if re.fullmatch(r'\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d', x)), reverse=True)


def backups():
    for x in copies() or stop('Копий ещё нет. Введите: sudo rise backup'):
        why = open(f'{COPIES}/{x}/why.txt').read() if os.path.exists(f'{COPIES}/{x}/why.txt') else ''
        print(f'{x}  {os.path.getsize(f"{COPIES}/{x}/base.dump") / 1024:.0f} КБ  {why}'.rstrip())


def restore(which=''):
    port = unit_port()
    src = which if which.startswith('/') else f'{COPIES}/{which or (copies() or [stop("Копий нет.")])[0]}'
    if not os.path.isfile(src + '/base.dump'):
        stop('Нет такой копии. Введите: sudo rise backups')
    print('1/4 Сохраняю нынешние данные')
    backup('до восстановления')
    print('2/4 Читаю копию ' + os.path.basename(src))
    sql('drop database if exists rise_new;', 'postgres', 'postgres', port)
    sql(CREATE % 'rise_new', 'postgres', 'postgres', port)
    with open(src + '/base.dump', 'rb') as f:
        r = subprocess.run(['runuser', '-u', 'rise', '--', 'pg_restore', '-p', port, '-d', 'rise_new', '--no-owner', '--exit-on-error'], cwd='/', stdin=f, capture_output=True)
    if r.returncode:
        sql('drop database if exists rise_new;', 'postgres', 'postgres', port)
        stop('Копия не читается. Данные не изменены.\n' + r.stderr.decode(errors='replace')[-300:])
    new = DATA + '/photos.new'
    shutil.rmtree(new, ignore_errors=True)
    if os.path.isdir(src + '/photos'):
        link_tree(src + '/photos', new)
    else:
        os.mkdir(new)
    u = pwd.getpwnam('rise')
    for d, _, names in os.walk(new):
        for p in (d, *(os.path.join(d, n) for n in names)):
            os.chown(p, u.pw_uid, u.pw_gid)
    print('3/4 Меняю данные')
    run('systemctl', 'stop', 'rise.service')
    sql("select pg_terminate_backend(pid) from pg_stat_activity where datname = 'rise';", 'postgres', 'postgres', port)
    sql('drop database if exists rise_old;', 'postgres', 'postgres', port)
    sql('begin; alter database rise rename to rise_old; alter database rise_new rename to rise; commit;', 'postgres', 'postgres', port)
    for t in TUNE:
        sql(t, 'postgres', 'postgres', port)
    if os.path.isdir(DATA + '/photos'):
        shutil.rmtree(DATA + '/photos')
    os.rename(new, DATA + '/photos')
    print('4/4 Запускаю сервер')
    run('systemctl', 'start', 'rise.service')
    if not healthy():
        stop('Сервер не отвечает после восстановления. Пришлите снимок этого текста.')
    sql('drop database if exists rise_old;', 'postgres', 'postgres', port)
    print('ГОТОВО. Данные восстановлены.')


def packages():
    """Ставит базу и Node.js из Ubuntu, если их ещё нет."""
    need = []
    if not shutil.which('pg_lsclusters') or not pg_port():
        need.append('postgresql')
    v = run('/usr/bin/node', '--version', check=False) if os.path.exists('/usr/bin/node') else ''
    if not v:
        need.append('nodejs')
    if need:
        print('    Ставлю из Ubuntu: ' + ', '.join(need) + '. Это занимает несколько минут.', flush=True)
        env = {'DEBIAN_FRONTEND': 'noninteractive', 'NEEDRESTART_SUSPEND': '1', 'LC_ALL': 'C.UTF-8'}
        lock = ('-o', 'DPkg::Lock::Timeout=600', '-qq')
        run('dpkg', '--configure', '-a', env=env, check=False)
        run('apt-get', *lock, 'update', env=env, check=False)
        run('apt-get', *lock, 'install', '-y', '--no-install-recommends', *need, env=env)
    v = run('/usr/bin/node', '--version')
    if int(re.match(r'v(\d+)', v).group(1)) < 20:
        stop('Нужен Node.js 20 или новее. На сервере стоит ' + v.strip())
    for _ in range(30):
        if pg_port():
            return pg_port()
        time.sleep(1)
    stop('База PostgreSQL не запустилась. Пришлите снимок ответа команды: pg_lsclusters')


def base(port):
    """Системный пользователь, роль и база. Повторный запуск ничего не портит."""
    try:
        pwd.getpwnam('rise')
    except KeyError:
        run('useradd', '--system', '--user-group', '--no-create-home', '--home-dir', DATA, '--shell', '/usr/sbin/nologin', 'rise')
    q = lambda t: sql(t, 'postgres', 'postgres', port)
    if not q("select 1 from pg_roles where rolname = 'rise';"):
        q('create role rise login;')
    if not q("select 1 from pg_database where datname = 'rise';"):
        q(CREATE % 'rise')
    for t in TUNE:
        q(t)


def tty(text, secret=False):
    """Вопрос на экране. Пароль экран не показывает."""
    try:
        return (getpass.getpass(text) if secret else input(text)).strip()
    except EOFError:
        return ''


def password():
    who = phone(tty('Номер продавца или разработчика: '))
    pw = tty('Новый пароль, от 8 знаков (экран его не показывает): ', True)
    if pw != tty('Повторите пароль: ', True):
        stop('Пароли не совпадают. Ничего не изменено.')
    # Пароль идёт в psql через поток ввода: список программ сервера его не показывает.
    q = lambda v: "'" + v.replace("'", "''") + "'"
    if sql(f"select count(*) from rise.users where phone = {q(who)} and role <> 'customer';") != '1':
        stop('Это не номер продавца или разработчика. Ничего не изменено.')
    print(sql(f'set standard_conforming_strings = on; select rise.set_password({q(who)}, {q(pw)});'))


def ai():
    key = tty('Ключ ANTHROPIC_API_KEY (экран его не показывает): ', True)
    if not re.fullmatch(r'sk-ant-[\w-]{20,}', key):
        stop('Ключ имеет неверный вид. Ничего не изменено.')
    fd = os.open(ENV, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as f:
        f.write(f'ANTHROPIC_API_KEY={key}\n')
    run('systemctl', 'restart', 'rise.service')
    print('ГОТОВО. Ключ сохранён.')


# ---------- перенос из Supabase ----------
COUNT = "select json_object_agg(c.relname, (xpath('/row/n/text()', query_to_xml(format('select count(*) n from rise.%I', c.relname), false, true, '')))[1]::text::int order by c.relname) from pg_class c where c.relkind = 'r' and c.relnamespace = 'rise'::regnamespace;"
COLS = "select json_object_agg(t, c) from (select table_name t, json_agg(column_name::text order by column_name::text collate \"C\") c from information_schema.columns where table_schema = 'rise' group by 1) q;"


def source():
    """Спрашивает пароль базы Supabase и находит её адрес. Возвращает настройки для psql и pg_dump."""
    fd = os.open('/run/rise-ca.crt', os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    with os.fdopen(fd, 'w') as f:
        f.write(CA)
    hosts, seen = list(FROM), ''
    for _ in range(3):
        pw = tty('Пароль базы Supabase (экран его не показывает): ', True)
        if not pw:
            stop('Пароль не введён. Повторите: sudo rise move')
        for host, user in list(hosts):
            env = {'PATH': os.environ.get('PATH', '/usr/bin'), 'PGHOST': host, 'PGPORT': '5432', 'PGUSER': user, 'PGPASSWORD': pw, 'PGDATABASE': 'postgres', 'PGSSLMODE': TLS,
                   'PGSSLROOTCERT': '/run/rise-ca.crt', 'PGCONNECT_TIMEOUT': '15', 'PGCLIENTENCODING': 'UTF8', 'PGOPTIONS': '-c default_transaction_read_only=on'}
            r = subprocess.run(['psql', '-XqAt', '-c', 'select 1'], capture_output=True, text=True, cwd='/', env=env, stdin=subprocess.DEVNULL)
            if not r.returncode:
                return env
            err = r.stderr.strip().replace(pw, '…')
            if re.search(r'password|SASL|authentication', err, re.I) and not re.search(r'tenant|not found', err, re.I):
                hosts = [(host, user)]           # адрес верный, пароль нет
                print('    Пароль не подходит. Попробуйте ещё раз.')
                break
            hosts.remove((host, user))
            seen += f"\n    {host}: {err.split('failed:')[-1].strip().splitlines()[0][:160] if err else 'нет ответа'}"
        else:
            stop('Supabase не отвечает. Данные не изменены.' + seen + '\nПришлите снимок этого текста.')
    stop('Пароль не подошёл. Создайте новый: Supabase, Database, Settings, Reset database password.\nПотом введите: sudo rise move')


def move():
    """Копирует все данные Rise. В Supabase программа только читает."""
    port, live = unit_port(), json.loads(http() or b'{}').get('live')
    if live is None:
        stop('Сервер магазина не отвечает. Введите: sudo journalctl -u rise -n 20 --no-pager')
    if live:
        stop('Магазин уже работает на этом ноутбуке. Повторный перенос сотрёт новые заказы. Данные не изменены.')
    env = source()

    def ask(q):
        r = subprocess.run(['psql', '-XqAt', '-v', 'ON_ERROR_STOP=1', '-c', q], capture_output=True, text=True, cwd='/', env=env, stdin=subprocess.DEVNULL)
        return r.stdout.strip() if not r.returncode else stop('Supabase не отдала данные. Данные сервера не изменены.\n' + r.stderr.strip()[-300:])

    print('1/4 Читаю данные', flush=True)
    if json.loads(ask(COLS)) != json.loads(sql(COLS)):
        stop('Устройство базы в Supabase отличается. Данные не изменены. Сообщите об этом Claude.')
    r = subprocess.run(['pg_dump', '--data-only', '-n', 'rise', '--no-owner'], capture_output=True, cwd='/', env=env, stdin=subprocess.DEVNULL)
    if r.returncode:
        stop('Копия не создана. Данные сервера не изменены.\n' + r.stderr.decode(errors='replace').strip()[-300:])
    want, text, url = json.loads(ask(COUNT)), r.stdout.decode(), app_url()
    text = text.replace(OLD + '/storage/v1/object/public/media/', url + '/media/')
    names = [n for n in ask("select name from storage.objects where bucket_id = 'media' order by 1").splitlines() if n]
    print(f'2/4 Копирую фото: {len(names)}', flush=True)
    u = pwd.getpwnam('rise')
    for n in names:
        if not re.fullmatch(r'[0-9a-f-]{36}/[0-9a-f-]{36}\.(?:jpg|png|webp)', n):
            stop('Неверное имя фото. Данные не изменены. Сообщите об этом Claude.')
        f = f'{DATA}/photos/media/{n}'
        if os.path.exists(f):
            continue
        try:
            with urllib.request.urlopen(urllib.request.Request(f'{OLD}/storage/v1/object/public/media/{n}', headers={'User-Agent': 'home-apps'}), timeout=120) as q:
                body = q.read(20 << 20)
        except OSError as e:
            stop(f'Фото не скачалось: {e}. Данные не изменены. Повторите: sudo rise move')
        os.makedirs(os.path.dirname(f), 0o700, exist_ok=True)
        with open(f + '.new', 'wb') as h:
            h.write(body)
        os.chmod(f + '.new', 0o600)
        os.chown(f + '.new', u.pw_uid, u.pw_gid)
        os.chown(os.path.dirname(f), u.pw_uid, u.pw_gid)
        os.replace(f + '.new', f)
    print('3/4 Записываю данные', flush=True)
    if sql('select count(*) from rise.products;') != '0':
        backup('до переноса')
    # Всё или ничего. Старые уведомления телефоны уже получили.
    tables = ', '.join(f'rise."{t}"' for t in want)
    at = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    sql(f"set client_min_messages = warning;\nbegin;\nset local session_replication_role = replica;\ntruncate {tables};\n{text}\nreset search_path;\n"
        f"update rise.notifications set pushed = true where not pushed;\ninsert into home.kv values ('moved', '{at}') on conflict (key) do update set value = excluded.value;\ncommit;\n", 'postgres', 'rise', port)
    print('4/4 Сравниваю данные')
    have = json.loads(sql(COUNT))
    bad = [t for t in want if have.get(t) != want[t]]
    if bad:
        stop('Число строк отличается: ' + ', '.join(bad) + '. Пришлите снимок этого текста.')
    print(f"    Товары: {have['products']}. Заказы: {have['orders']}. Пользователи: {have['users']}. Все строки совпали.")
    lost = len(set(re.findall(r'private:[0-9a-f-]{36}/[0-9a-f-]{36}', text)))
    if lost:
        print(f'    Закрытые фото (чеки, эскизы) не перенесены: {lost}. Сообщите об этом Claude.')
    if '.supabase.co' in text:
        print('    Часть ссылок ведёт в Supabase. Сообщите об этом Claude.')
    run('systemctl', 'restart', 'rise.service')
    if not healthy():
        stop('Сервер магазина не отвечает. Введите: sudo journalctl -u rise -n 20 --no-pager')
    backup('после переноса')


# ---------- Tailscale ----------
def ts_json(*a):
    try:
        return json.loads(run('tailscale', *a, '--json') or '{}') or {}
    except ValueError:
        return {}


def ts_ready():
    exe = shutil.which('tailscale')
    if not exe:
        stop('Tailscale не найден на этом сервере.')
    if '/snap/' in exe or os.path.realpath(exe) == '/usr/bin/snap':
        stop('Tailscale стоит как snap. Он не раздаёт файлы. Пришлите снимок этого текста.')
    st = ts_json('status')
    if st.get('BackendState') != 'Running':
        stop('Tailscale не подключён. Введите: sudo tailscale up')
    return st['Self']['DNSName'].rstrip('.')


def ours(cfg):
    """Порт, на котором уже стоит магазин, и признак доступа для всех."""
    for hp, web in (cfg.get('Web') or {}).items():
        if ((web.get('Handlers') or {}).get('/' + APP) or {}).get('Proxy') == TARGET:
            return int(hp.rpartition(':')[2]), bool((cfg.get('AllowFunnel') or {}).get(hp))
    return None, False


def choose(cfg):
    """Порт для магазина. Общий порт подходит, только если он уже открыт для всех и адрес /Rise свободен."""
    used = {int(p) for p in (cfg.get('TCP') or {})}
    for fg in (cfg.get('Foreground') or {}).values():
        used |= {int(p) for p in (fg.get('TCP') or {})}
    busy = listening()
    for p in PORTS:
        if p not in used and p not in busy:
            return p
        for hp, web in (cfg.get('Web') or {}).items():
            if hp.endswith(f':{p}') and (cfg.get('AllowFunnel') or {}).get(hp) and '/' + APP not in (web.get('Handlers') or {}):
                return p
    stop('Нет свободного порта для магазина. Ничего не изменено. Пришлите снимок ответа команды: sudo tailscale serve status')


def app_url():
    return re.search(r'RISE_URL=(\S+)', open('/etc/systemd/system/rise.service').read()).group(1)


def listening():
    """Порты, которые уже слушают другие программы."""
    out = set()
    for f in ('/proc/net/tcp', '/proc/net/tcp6'):
        try:
            for line in open(f).readlines()[1:]:
                p = line.split()
                if p[3] == '0A':
                    out.add(int(p[1].rpartition(':')[2], 16))
        except OSError:
            pass
    return out


def answer(url):
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            if b'js/protect.js' not in r.read(100000):
                return 'страница не та'
        q = urllib.request.Request(url + 'api', b'{"a":"catalog","p":{}}', {'Content-Type': 'application/json'})
        with urllib.request.urlopen(q, timeout=20) as r:
            return b'"products"' in r.read(20 << 20) or 'сервер магазина не отвечает'
    except Exception as e:
        return str(e)


# ---------- команды ----------
def install():
    print('1/6 Проверяю Tailscale')
    if os.path.exists('/usr/local/bin/shops') or os.path.exists('/etc/systemd/system/shops.service'):
        stop('На сервере уже стоит программа shops. Ничего не изменено. Введите: sudo shops status\nПришлите снимок ответа.')
    host = ts_ready()
    cfg = ts_json('serve', 'status')
    port = ours(cfg)[0] or choose(cfg)
    if not os.path.exists('/etc/systemd/system/rise.service') and LOCAL in listening():
        stop(f'Порт {LOCAL} занят другой программой. Ничего не изменено. Пришлите снимок этого текста.')
    url = f'https://{host}' + ('' if port == 443 else f':{port}') + f'/{APP}'
    print('2/6 Готовлю программы', flush=True)
    if os.path.realpath(__file__) != BIN:
        shutil.copyfile(__file__, BIN)
    os.chmod(BIN, 0o755)
    db = packages()
    print('3/6 Готовлю базу')
    base(db)
    os.makedirs(LIB, exist_ok=True)
    for name, text in (('rise-update.service', SERVICE), ('rise-update.timer', TIMER), ('rise.service', APP_UNIT.replace('@PORT@', str(db)).replace('@URL@', url)),
                       ('rise-copy.service', COPY_UNIT), ('rise-copy.timer', COPY_TIMER)):
        with open('/etc/systemd/system/' + name, 'w') as f:
            f.write(text)
        os.chmod('/etc/systemd/system/' + name, 0o644)
    run('systemctl', 'daemon-reload')
    print('4/6 Ставлю магазин с GitHub', flush=True)
    run('systemctl', 'enable', 'rise.service')
    if os.path.exists(LIB + '/srv/current'):
        run('systemctl', 'restart', 'rise.service')
    update()
    if not healthy():
        stop('Сервер магазина не отвечает. Введите: sudo journalctl -u rise -n 20 --no-pager')
    run('systemctl', 'enable', '--now', 'rise-update.timer', 'rise-copy.timer')
    print('5/6 Переношу данные из Supabase')
    if sql("select count(*) from home.kv where key = 'moved';") == '1':
        print('    Данные уже перенесены. Не меняю их.')
    else:
        move()
    print('6/6 Открываю адрес для покупателей', flush=True)
    if ours(cfg) != (port, True):
        r = subprocess.run(['tailscale', 'funnel', '--bg', '--yes', f'--https={port}', f'--set-path=/{APP}', TARGET], stdin=subprocess.DEVNULL)
        if r.returncode or ours(ts_json('serve', 'status')) != (port, True):
            stop('Адрес не открыт. Если выше есть ссылка, откройте её и включите Funnel.\nПотом введите: sudo rise install. Если ссылки нет, пришлите снимок.')
    end = time.time() + 120
    while answer(url + '/') is not True and time.time() < end:
        time.sleep(4)
    print()
    status()


def update():
    if subprocess.run(['systemctl', 'start', 'rise-update.service']).returncode:
        log = run('journalctl', '-u', 'rise-update.service', '-n', '6', '-o', 'cat', '--no-pager', check=False)
        stop('Загрузка не удалась.\n' + log)


def lid():
    r = run('systemd-analyze', 'cat-config', 'systemd/logind.conf', check=False)
    v = dict(re.findall(r'^\s*(HandleLidSwitch\w*)\s*=\s*(\S+)', r, re.M))
    return v.get('HandleLidSwitchExternalPower', v.get('HandleLidSwitch', 'suspend'))


def status():
    ts_ready()
    port, public = ours(ts_json('serve', 'status'))
    url = app_url() if os.path.exists('/etc/systemd/system/rise.service') else stop('Магазин не стоит. Введите: sudo rise install')
    res = answer(url + '/') if port else 'адрес не открыт. Введите: sudo rise install'
    h = json.loads(http() or b'{}')
    print('ГОТОВО' if res is True else 'НЕ ОТВЕЧАЕТ: ' + str(res))
    print(f'Адрес:      {url}/')
    print('Доступ:     ' + ('открыт для всех' if public else 'закрыт'))
    print('Режим:      ' + ('рабочий' if h.get('live') else 'проверка, старый сайт пока использует Supabase'))
    print('Данные:     ' + (f'этот ноутбук, товаров: {h.get("products")}' if h.get('moved') else 'ещё не перенесены. Введите: sudo rise move'))
    last = re.sub(r'^(\d+)-(\d+)-(\d+)_(\d+)-(\d+)-\d+$', r'\3.\2.\1 \4:\5', (copies() or ['нет'])[0])
    print('Копия:      каждый день, последняя ' + last)
    if lid() != 'ignore':
        print('Внимание:   ноутбук может уснуть с закрытой крышкой. Не закрывайте крышку.')


def remove():
    if os.path.exists('/etc/systemd/system/rise.service') and pg_port():
        backup('до удаления')
    port, _ = ours(ts_json('serve', 'status')) if shutil.which('tailscale') else (None, False)
    if port:
        run('tailscale', 'funnel', f'--https={port}', f'--set-path=/{APP}', 'off', check=False)
    for u in ('rise-update.timer', 'rise-copy.timer', 'rise-update.service', 'rise.service'):
        run('systemctl', 'disable', '--now', u, check=False)
    for u in ('rise-update.service', 'rise-update.timer', 'rise-copy.service', 'rise-copy.timer', 'rise.service'):
        if os.path.exists('/etc/systemd/system/' + u):
            os.unlink('/etc/systemd/system/' + u)
    run('systemctl', 'daemon-reload')
    real = os.path.realpath(STATE)
    if real in ('/var/lib/rise-new', '/var/lib/private/rise-new') and os.path.isdir(real):
        shutil.rmtree(real)
    if os.path.islink(STATE):
        os.unlink(STATE)
    shutil.rmtree(LIB, ignore_errors=True)
    if os.path.exists(BIN):
        os.unlink(BIN)
    if os.path.exists(ENV):
        os.unlink(ENV)
    print('Приложение убрано. Другие сайты сервера не изменены.')
    print(f'Данные остались: база rise, фото в {DATA}, копии в {COPIES}.')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'status'
    todo = {'install': install, 'status': status, 'remove': remove, 'fetch': fetch, 'apply': apply, 'move': move, 'password': password, 'ai': ai,
            'backup': backup, 'backups': backups, 'restore': restore, 'update': lambda: (update(), status())}.get(cmd)
    if not todo:
        stop('Команды: install, status, move, password, ai, update, backup, backups, restore, remove')
    if cmd != 'fetch' and os.geteuid():
        stop('Введите команду с sudo: sudo rise ' + cmd)
    os.umask(0o022)
    signal.signal(signal.SIGHUP, signal.SIG_IGN)  # связь с телефоном прервалась: работа идёт дальше
    todo(*sys.argv[2:3])
