#!/usr/bin/python3
"""Магазины WoodLasercut Qazaqstan, Rise и «Жасмин» на домашнем сервере (Ubuntu + Tailscale).

  sudo shops install            поставить магазины и перенести данные из Supabase
  sudo shops status             адреса и состояние
  sudo shops sync               взять свежие данные из Supabase ещё раз (до переключения)
  sudo shops live               переключить магазины на этот ноутбук и открыть их для всех
  sudo shops update             взять новую версию сейчас
  sudo shops secret telegram    сохранить токен бота Telegram
  sudo shops secret anthropic   сохранить ключ ИИ
  sudo shops backup             сделать копию сейчас
  sudo shops backups            список копий
  sudo shops restore [копия]    вернуть данные из копии
  sudo shops remove             убрать магазины, данные и копии остаются

Пароль базы Supabase вводится только на этом ноутбуке. Программа не хранит его. Он уходит только в Supabase.
Из Supabase программа только читает.
Другие сайты сервера программа не меняет.
"""
import builtins, datetime, getpass, hashlib, io, json, os, pwd, re, secrets, shutil, signal, socket, subprocess, sys, tarfile, time, urllib.error, urllib.parse, urllib.request

GH = 'https://codeload.github.com/woodlasercutshop/%s/tar.gz/refs/heads/%s'
OLD = 'https://diolhyjjjkvzlnxosvpb.supabase.co'
SRC, TLS = OLD, 'verify-ca'             # отсюда программа берёт фото; база: только с сертификатом Supabase
# Адрес базы Supabase (Session pooler). Номер перед областью у проектов разный, программа находит свой.
REF = 'diolhyjjjkvzlnxosvpb'
FROM = [(f'aws-{n}-eu-central-1.pooler.supabase.com', '5432', f'postgres.{REF}') for n in (1, 0, 2, 3, 4, 5)] + [(f'db.{REF}.supabase.co', '5432', 'postgres')]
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
SIG = '1192a955959257e07b45fe0a0e2854b3'                            # подпись устройства базы Supabase, для которой проверен перенос
# Имя на сервере: хранилище, папка страниц внутри хранилища, файл настроек, замены в файлах.
APPS = {
    'Rise': ('Rise', '', "window.RISE = { url: location.origin, key: 'home' };\n", 'js/protect.js',
             ('sw.js', "u.origin !== location.origin) return;")),
    'WoodLasercutQazaqstan': ('WoodLasercutQazaqstan', '', "window.SHOP = { name: 'WoodLasercut Qazaqstan', url: location.origin, key: 'home' };\n", 'js/protect.js',
             ('sw.js', "u.origin !== location.origin) return;")),
    'Jasmin': ('OtbasyDukeni', 'public/', "window.OD_CONFIG = { SUPABASE_URL: location.origin, SUPABASE_ANON_KEY: 'home' };\n", 'protect.js',
             ('sw.js', "u.origin!==location.origin)return;")),
}
HOME = ('Rise', 'home-server')           # отсюда сервер берёт свою программу и устройство базы
BIN = '/usr/local/bin/shops'
STAGE = '/var/lib/shops-fetch'           # создаёт systemd, StateDirectory
LIB, DATA, COPIES = '/usr/local/lib/shops', '/var/lib/shops', '/var/backups/shops'
WWW = LIB + '/www'
SOCK, PORT, KEEP = '/run/shops/http.sock', 10000, 30
SECRETS = '/etc/shops/secrets.env'
OK_PATH = re.compile(r'^(?!(?:demo|tools|supabase|\.github)/)(?:[\w-]+/)*[\w-][\w.-]*\.(?:html|js|css|json|webmanifest|woff2|png|jpe?g|webp|svg|ico|txt)$')
MAX_FILE, MAX_ALL = 12 << 20, 200 << 20
UNITS = ('shops-update.timer', 'shops-copy.timer', 'shops-update.service', 'shops-copy.service', 'shops.service')
SCHEMAS = ('public', 'rise', 'wlc', 'bot')
# Порядок записи: сначала таблицы, на которые ссылаются другие.
ORDER = ['auth.users', 'auth.tokens'] + ['public.' + t for t in ('profiles', 'reg_requests', 'products', 'promos', 'reviews', 'client_ads', 'orders', 'debtors', 'settings', 'sales_archive', 'client_book', 'push_config', 'push_subs')] \
    + [f'{s}.{t}' for s in ('rise', 'wlc') for t in ('settings', 'users', 'sessions', 'devices', 'requests', 'categories', 'products', 'promos', 'orders', 'reviews', 'notifications', 'push_subs', 'chats', 'messages', 'kaspi')] \
    + ['bot.' + t for t in ('settings', 'sites', 'staff', 'people', 'channels', 'problems', 'queue', 'hits')]
BUCKETS = ('photos', 'media', 'private', 'wlc-media', 'wlc-private')
SIG_SQL = r'''select md5((select json_build_object(
'f',(select md5(string_agg(x,',' order by x collate "C")) from (select n.nspname||'.'||p.proname||'('||pg_get_function_identity_arguments(p.oid)||')'||md5(replace(pg_get_functiondef(p.oid),chr(13),'')) x from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname in ('public','rise','wlc','bot') and p.proname not in ('push_send','http_get','http_post','http_delete','_http_response','jasmin_moved') and not exists (select 1 from pg_depend d where d.objid=p.oid and d.deptype='e')) q),
'c',(select json_object_agg(s,m order by s) from (select n.nspname s, md5(string_agg(c.relname||'.'||a.attname||'|'||format_type(a.atttypid,a.atttypmod)||'|'||a.attnotnull::text||a.attidentity::text||a.attgenerated::text||'|'||coalesce(replace(pg_get_expr(d.adbin,d.adrelid),'extensions.',''),''),',' order by c.relname collate "C",a.attname collate "C")) m from pg_attribute a join pg_class c on c.oid=a.attrelid join pg_namespace n on n.oid=c.relnamespace left join pg_attrdef d on d.adrelid=a.attrelid and d.adnum=a.attnum where c.relkind='r' and a.attnum>0 and not a.attisdropped and n.nspname in ('public','rise','wlc','bot') group by 1) q),
'k',(select json_object_agg(s,m order by s) from (select n.nspname s, md5(string_agg(r.relname||' '||regexp_replace(pg_get_constraintdef(c.oid),'(public|auth)\.','','g'),',' order by (r.relname||' '||regexp_replace(pg_get_constraintdef(c.oid),'(public|auth)\.','','g')) collate "C")) m from pg_constraint c join pg_class r on r.oid=c.conrelid join pg_namespace n on n.oid=r.relnamespace where c.contype<>'n' and n.nspname in ('public','rise','wlc','bot') group by 1) q),
'p',(select md5(string_agg(x,',' order by x collate "C")) from (select tablename||policyname||permissive||cmd||roles::text||regexp_replace(coalesce(qual,'')||'/'||coalesce(with_check,''),'public\.','','g') x from pg_policies where schemaname='public') q),
'g',(select md5(string_agg(x,',' order by x collate "C")) from (select c.relname||r||pr||has_table_privilege(r,c.oid,pr) x from pg_class c, unnest(array['anon','authenticated']) r, unnest(array['select','insert','update','delete']) pr where c.relkind='r' and c.relnamespace='public'::regnamespace) q),
'e',(select md5(string_agg(x,',' order by x collate "C")) from (select p.oid::regprocedure::text||r||has_function_privilege(r,p.oid,'execute') x from pg_proc p, unnest(array['anon','authenticated']) r where p.pronamespace='public'::regnamespace and p.proname not like 'http%' and not exists (select 1 from pg_depend d where d.objid=p.oid and d.deptype='e')) q),
't',(select md5(string_agg(x,',' order by x collate "C")) from (select replace(replace(pg_get_triggerdef(t.oid),'public.',''),'auth.','') x from pg_trigger t join pg_class c on c.oid=t.tgrelid where not tgisinternal and (c.relnamespace='public'::regnamespace or tgname='on_auth_user_created')) q)))::text) sig'''
# Чтение из Supabase: один снимок всех таблиц, запись запрещена.
READ = '''set client_min_messages = error; begin isolation level repeatable read read only;
set local statement_timeout = '180s'; set local search_path = "$user", public, extensions;
select json_build_object('at', now(), 'sig', (%s),
 'seq', (select coalesce(json_object_agg(schemaname || '.' || sequencename, last_value), '{}') from pg_sequences where schemaname in ('public','rise','wlc','bot') and last_value is not null),
 'files', (select coalesce(json_agg(json_build_object('b', bucket_id, 'n', name, 's', (metadata->>'size')::bigint)), '[]') from storage.objects where bucket_id in (%s)),
 'tables', (select json_object_agg(t, r) from (%s) q));
rollback;''' % (SIG_SQL, ','.join(f"'{b}'" for b in BUCKETS), ' union all '.join(f"select '{t}' t, (select coalesce(json_agg(x), '[]') from {src} x) r" for t, src in [(t, t) for t in ORDER if not t.startswith('auth.')] + [
    ('auth.users', '(select id, email, encrypted_password, email_confirmed_at, last_sign_in_at, created_at, updated_at from auth.users where email is not null)'),
    ('auth.tokens', '(select r.token, r.user_id, r.updated_at from auth.refresh_tokens r join auth.users u on u.id::text = r.user_id where not r.revoked)')]))
PUSH = ('public.push_subs', 'rise.push_subs', 'wlc.push_subs')
# Язык сортировки и время такие же, как в Supabase.
CREATE = "create database %s owner shops encoding 'UTF8' locale 'C.UTF-8' locale_provider icu icu_locale 'en-US' template template0;"
TUNE = ('revoke all on database shops from public;', 'alter database shops set search_path = "$user", public, extensions;', "alter database shops set timezone = 'UTC';")
NO_LAN = '127.0.0.0/8 10.0.0.0/8 172.16.0.0/12 192.168.0.0/16 169.254.0.0/16 100.64.0.0/10 ::1/128 fc00::/7 fe80::/10'

FETCH_UNIT = f"""[Unit]
Description=Shops: new version from GitHub
Wants=network-online.target
After=network-online.target

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 -I {BIN} fetch
ExecStartPost=+/usr/bin/python3 -I {BIN} apply
DynamicUser=yes
StateDirectory=shops-fetch
UMask=0022
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateDevices=yes
CapabilityBoundingSet=
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX AF_NETLINK
MemoryMax=900M
TimeoutStartSec=1200
"""
TIMER = """[Unit]
Description=Shops: check for a new version

[Timer]
OnBootSec=4min
OnUnitActiveSec=30min
RandomizedDelaySec=120

[Install]
WantedBy=timers.target
"""
APP_UNIT = f"""[Unit]
Description=Shops WoodLasercut Qazaqstan, Rise, Jasmin
Wants=postgresql.service network-online.target
After=postgresql.service network-online.target tailscaled.service
StartLimitIntervalSec=0

[Service]
User=shops
Group=shops
ExecStart=/usr/bin/node {LIB}/srv/current/server.mjs
Environment=NODE_ENV=production SHOPS_SOCK={SOCK} SHOPS_FILES={DATA}/files SHOPS_WWW={WWW} SHOPS_PGPORT=@PORT@ SHOPS_BASE=@BASE@
EnvironmentFile=-{SECRETS}
Restart=always
RestartSec=3
RuntimeDirectory=shops
RuntimeDirectoryMode=0750
StateDirectory=shops
StateDirectoryMode=0700
UMask=0077
RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6 AF_NETLINK
IPAddressDeny={NO_LAN}
IPAddressAllow=127.0.0.53 127.0.0.54 100.100.100.100 @SELF@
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
MemoryMax=1200M

[Install]
WantedBy=multi-user.target
"""
COPY_UNIT = f"""[Unit]
Description=Shops: daily copy of data
After=postgresql.service

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 -I {BIN} backup
Nice=10
"""
COPY_TIMER = """[Unit]
Description=Shops: daily copy of data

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


def write(path, text, mode=0o644):
    with open(path + '.new', 'w' if isinstance(text, str) else 'wb', opener=lambda p, f: os.open(p, f, mode)) as f:
        f.write(text)
    os.chmod(path + '.new', mode)
    os.replace(path + '.new', path)


def point(link, target):
    """Заменяет ссылку без перерыва."""
    if os.path.lexists(link + '.new'):
        os.unlink(link + '.new')
    os.symlink(target, link + '.new')
    os.replace(link + '.new', link)


# ---------- загрузка с GitHub (без прав root, запускает systemd) ----------
def download(repo, branch, name):
    """Архив хранилища или None, если версия не изменилась."""
    tag_file = f'{STAGE}/{name}.etag'
    tag = open(tag_file).read() if os.path.exists(tag_file) else ''
    req = urllib.request.Request(GH % (repo, branch), headers={'User-Agent': 'home-shops', **({'If-None-Match': tag} if tag else {})})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            data, new = r.read(MAX_ALL + 1), r.headers.get('ETag', '')
    except urllib.error.HTTPError as e:
        if e.code == 304:
            return None
        raise
    if len(data) > MAX_ALL:
        raise SystemExit('Архив слишком большой.')
    files, total = {}, 0
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as t:
        for m in t:
            n = m.name.partition('/')[2]
            if not m.isreg() or m.size > MAX_FILE:
                continue
            total += m.size
            if total > MAX_ALL:
                raise SystemExit('Архив слишком большой.')
            files[n] = t.extractfile(m).read()
    return files, new


def stage(name, files, tag):
    ver = time.strftime('%Y%m%d-%H%M%S', time.gmtime())
    top = f'{STAGE}/{name}.d'
    shutil.rmtree(top, ignore_errors=True)
    for n, body in files.items():
        p = f'{top}/{ver}/{n}'
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(body)
    for n, v in ((f'{name}.etag', tag), (f'{name}.next', ver)):
        with open(f'{STAGE}/{n}', 'w') as f:
            f.write(v)
    print(f'{name}: загружена версия {ver}, файлов {len(files)}.')


def fetch():
    os.umask(0o022)
    bad = []
    for name in ('home', *APPS):
        try:
            got = download(*(HOME if name == 'home' else (APPS[name][0], 'main')), name)
            if not got:
                print(f'{name}: версия не изменилась.')
                continue
            files, tag = got
            if name == 'home':
                files = {n: b for n, b in files.items() if n == 'server.mjs' or re.fullmatch(r'db/\d{3}_\w+\.sql', n)}
                if 'server.mjs' not in files or len(files) < 6:
                    raise ValueError('нет файлов сервера')
            else:
                _, sub, config, guard, (sw, mark) = APPS[name]
                files = {n[len(sub):]: b for n, b in files.items() if n.startswith(sub) and OK_PATH.match(n[len(sub):])}
                miss = [n for n in ('index.html', 'config.js', sw, guard) if not files.get(n)]
                if miss:
                    raise ValueError('нет файлов: ' + ', '.join(miss))
                if not re.search(rb'<script src="' + guard.encode() + rb'(\?[^"]*)?">', files['index.html']):
                    raise ValueError('нет защиты от копирования')
                code = files[sw].decode()
                if code.count(mark) != 1:
                    raise ValueError('другой вид файла ' + sw)
                # Сервер стоит на том же адресе, что и страницы. Память приложения не должна хранить ответы базы.
                files[sw] = code.replace(mark, mark.replace('location.origin)', r'location.origin || /^\/(rest|auth|storage|functions)\/v1\//.test(u.pathname))')).encode()
                files['config.js'] = ('// Домашний сервер. Supabase здесь не используется.\n' + config).encode()
            stage(name, files, tag)
        except (OSError, ValueError, tarfile.TarError) as e:
            bad.append(f'{name}: {e}')
    if bad:
        print('Старая версия осталась. ' + '; '.join(bad))
        if not all(os.path.exists(f'{STAGE}/{n}.next') for n in ('home', *APPS)):
            raise SystemExit(1)


def apply():
    """Ставит загруженное: база, сервер, страницы. Новый сервер не отвечает: возвращается старый."""
    def take(name, root):
        f = f'{STAGE}/{name}.next'
        ver = open(f).read().strip() if os.path.exists(f) else ''
        if not re.fullmatch(r'\d{8}-\d{6}', ver) or os.path.exists(f'{root}/{ver}') or not os.path.isdir(f'{STAGE}/{name}.d/{ver}'):
            return ''
        os.makedirs(root, exist_ok=True)
        shutil.copytree(f'{STAGE}/{name}.d/{ver}', f'{root}/{ver}.part', symlinks=True)
        for d, _, names in os.walk(f'{root}/{ver}.part'):
            for p in (d, *(os.path.join(d, n) for n in names)):
                os.chown(p, 0, 0, follow_symlinks=False)
                if not os.path.islink(p):
                    os.chmod(p, 0o755 if os.path.isdir(p) else 0o644)
        os.rename(f'{root}/{ver}.part', f'{root}/{ver}')
        return ver

    def clean(root, cur):
        for x in sorted(v for v in os.listdir(root) if re.fullmatch(r'\d{8}-\d{6}', v))[:-2]:
            if x != cur:
                shutil.rmtree(f'{root}/{x}', ignore_errors=True)

    for name in APPS:
        root = f'{LIB}/pages/{name}'
        if ver := take(name, root):
            os.makedirs(WWW, exist_ok=True)
            point(f'{WWW}/{name}', f'{root}/{ver}')
            clean(root, ver)
            print(f'{name}: версия {ver} работает.')
    srv, cur = LIB + '/srv', LIB + '/srv/current'
    ver = take('home', srv)
    if not ver:
        return
    old = os.readlink(cur) if os.path.islink(cur) else ''
    try:
        schema(f'{srv}/{ver}/db')
        point(cur, ver)
        run('systemctl', 'restart', 'shops.service')
        if not healthy():
            raise RuntimeError('Сервер магазинов не отвечает.\n' + run('journalctl', '-u', 'shops.service', '-n', '8', '-o', 'cat', '--no-pager', check=False))
    except (RuntimeError, SystemExit) as e:
        if old:
            point(cur, old)
            run('systemctl', 'restart', 'shops.service')
            healthy()
            print('Вернул старую версию сервера.')     # папка новой версии остаётся: повторной попытки не будет
        raise SystemExit(str(e) or 1)
    clean(srv, ver)
    print(f'Сервер: версия {ver} работает.')


def http(path, method='GET', body=b'', head=''):
    """Запрос к серверу магазинов через файл-сокет."""
    try:
        with socket.socket(socket.AF_UNIX) as c:
            c.settimeout(20)
            c.connect(SOCK)
            c.sendall(f'{method} {path} HTTP/1.1\r\nHost: home\r\nConnection: close\r\nContent-Type: application/json\r\n{head}Content-Length: {len(body)}\r\n\r\n'.encode() + body)
            out = b''
            while d := c.recv(65536):
                out += d
        return out if out.startswith(b'HTTP/1.1 200') else b''
    except OSError:
        return b''


def healthy(wait=60):
    end = time.time() + wait
    while time.time() < end:
        if b'"ok":true' in http('/health') and b'"products"' in http('/rest/v1/rpc/api', 'POST', b'{"a":"catalog","t":null,"p":{}}') \
                and b'"products"' in http('/rest/v1/rpc/wlc_api', 'POST', b'{"a":"catalog","t":null,"p":{}}') and http('/rest/v1/products?select=id&limit=1'):
            return True
        if run('systemctl', 'show', 'shops.service', '-p', 'NRestarts', '--value', check=False).strip() not in ('', '0', '1'):
            return False
        time.sleep(1)
    return False


# ---------- база ----------
def pg_port():
    rows = [r.split() for r in run('pg_lsclusters', '-h', check=False).splitlines()] if shutil.which('pg_lsclusters') else []
    ports = sorted((int(r[2]) for r in rows if len(r) > 3 and r[3].startswith('online')), key=lambda p: (p != 5432, p))
    return ports[0] if ports else None


def unit_port():
    f = '/etc/systemd/system/shops.service'
    m = re.search(r'SHOPS_PGPORT=(\d+)', open(f).read()) if os.path.exists(f) else None
    return m.group(1) if m else stop('Магазины не стоят. Введите: sudo shops install')


def base_url():
    return re.search(r'SHOPS_BASE=(\S+)', open('/etc/systemd/system/shops.service').read()).group(1)


def psql(text, user='shops', db='shops', port=None, **v):
    args = [x for k, val in v.items() for x in ('-v', f'{k}={val}')]
    r = subprocess.run(['runuser', '-u', user, '--', 'psql', '-XqAt', '-p', str(port or unit_port()), '-d', db, '-v', 'ON_ERROR_STOP=1', *args, '-f', '-'],
                       cwd='/', capture_output=True, input=text if isinstance(text, bytes) else text.encode())
    if r.returncode:
        err = re.sub(r'^.*?ERROR:\s*', '', r.stderr.decode(errors='replace').strip(), flags=re.S).splitlines()
        stop('База: ' + (err[0][:300] if err else 'ошибка'))
    return r.stdout.decode().strip()


def kv(k, v=None):
    if v is None:
        return psql("select value from home.kv where key = :'k';", k=k)
    psql("insert into home.kv values (:'k', :'v') on conflict (key) do update set value = excluded.value;", k=k, v=v)


def schema(folder):
    """Устройство базы: все файлы сразу или ничего."""
    parts = [open(f'{folder}/{n}', 'rb').read() for n in sorted(os.listdir(folder))]
    mark = hashlib.sha256(b'\0'.join(parts)).hexdigest()
    have = psql("select to_regclass('home.kv') is not null;") == 't'
    if have and kv('schema') == mark:
        return
    if have:
        backup('до обновления')
    psql(b'set client_min_messages = warning;\nbegin;\n' + b'\n'.join(parts) + b"\ninsert into home.kv values ('schema', '" + mark.encode() + b"') on conflict (key) do update set value = excluded.value;\ncommit;\n")
    print('Устройство базы обновлено.')


def packages():
    need = []
    if not pg_port():
        need.append('postgresql')
    if not os.path.exists('/usr/bin/node'):
        need.append('nodejs')
    if need:
        print('    Ставлю из Ubuntu: ' + ', '.join(need) + '. Это занимает несколько минут.', flush=True)
        env = {'DEBIAN_FRONTEND': 'noninteractive', 'NEEDRESTART_SUSPEND': '1', 'LC_ALL': 'C.UTF-8'}
        run('apt-get', '-o', 'DPkg::Lock::Timeout=600', '-qq', 'update', env=env, check=False)
        run('apt-get', '-o', 'DPkg::Lock::Timeout=600', '-qq', 'install', '-y', '--no-install-recommends', *need, env=env)
    v = run('/usr/bin/node', '--version')
    if int(re.match(r'v(\d+)', v).group(1)) < 20:
        stop('Нужен Node.js 20 или новее. На сервере стоит ' + v.strip())
    for _ in range(30):
        if p := pg_port():
            return p
        time.sleep(1)
    stop('База PostgreSQL не запустилась. Пришлите снимок ответа команды: pg_lsclusters')


def make_base(port):
    try:
        pwd.getpwnam('shops')
    except KeyError:
        run('useradd', '--system', '--user-group', '--no-create-home', '--home-dir', DATA, '--shell', '/usr/sbin/nologin', 'shops')
    q = lambda t: psql(t, 'postgres', 'postgres', port)
    for r, opt in (('anon', 'nologin'), ('authenticated', 'nologin'), ('service_role', 'nologin bypassrls'), ('shops', 'login')):
        if not q(f"select 1 from pg_roles where rolname = '{r}';"):
            q(f'create role {r} {opt};')
    q('grant anon, authenticated, service_role to shops;')
    if not q("select 1 from pg_database where datname = 'shops';"):
        q(CREATE % 'shops')
    for t in TUNE:
        q(t)


# ---------- перенос данных ----------
def get(url, body=None, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, body, {'Content-Type': 'application/json', 'User-Agent': 'home-shops'}), timeout=120) as r:
                return r.read(MAX_ALL)
        except urllib.error.HTTPError as e:
            if e.code < 500 or i == tries - 1:
                raise
        except OSError:
            if i == tries - 1:
                raise
        time.sleep(3)


def ask_data():
    """Спрашивает пароль базы Supabase и читает данные магазинов."""
    ca, seen, no, same = '/run/shops-ca.crt', '', [], ''
    write(ca, CA)
    for n in range(3):
        try:
            pw = same or getpass.getpass('Вставьте пароль базы Supabase. Экран не показывает пароль: ').strip()
            same = ''
        except (EOFError, OSError):
            stop('Пароль не введён. Повторите команду.')
        if not pw:
            continue
        print('    Читаю данные из Supabase', flush=True)
        for host, port, user in FROM:
            if (host, port) in no:
                continue
            r = subprocess.run(['psql', '-XqAt', '-v', 'ON_ERROR_STOP=1', '-f', '-'], input=READ.encode(), capture_output=True, cwd='/', env={'PATH': os.environ.get('PATH', '/usr/bin'), 'PGHOST': host, 'PGPORT': port, 'PGUSER': user,
                               'PGPASSWORD': pw, 'PGDATABASE': 'postgres', 'PGSSLMODE': TLS, 'PGSSLROOTCERT': ca, 'PGCONNECT_TIMEOUT': '15', 'PGCLIENTENCODING': 'UTF8', 'PGOPTIONS': ''})
            if not r.returncode:
                return r.stdout
            err = r.stderr.decode(errors='replace').strip().replace(pw, '…')
            if re.search(r'password|SASL|authentication', err, re.I) and not re.search(r'tenant|not found', err, re.I):
                FROM[:] = [(host, port, user)]                       # адрес верный, пароль нет
                print('    Пароль не подходит. Попробуйте ещё раз.')
                break
            no.append((host, port))
            seen += f'\n    {host}: {err.split('failed:')[-1].strip().splitlines()[0][:160] if err else "нет ответа"}'
        else:
            print('    Адрес базы не найден сам.' + seen)
            print('    Откройте Supabase. Нажмите Connect. Выберите Session pooler. Скопируйте строку.')
            try:
                m = re.search(r'aws-\d+-[a-z0-9-]+\.pooler\.supabase\.com', input('Вставьте строку сюда: '))
            except (EOFError, OSError):
                m = None
            if not m:
                stop('В строке нет адреса базы. Данные не изменены. Пришлите снимок этого текста.')
            FROM[:], no, seen = [(m.group(0), '5432', f'postgres.{REF}')], [], ''
            same = pw
    stop('Пароль не подошёл. Нужен пароль базы: Supabase, Database, Settings, Reset database password. Повторите команду.')


def sync(live=False):
    if kv('mode') == 'live':
        stop('Магазины уже работают на этом ноутбуке. Повторный перенос сотрёт новые заказы. Данные не изменены.')
    url = base_url()
    data = json.loads(ask_data().decode().replace(OLD, url).replace(OLD.replace('/', r'\/'), url))
    if data.get('sig') != SIG:
        stop('Магазины в Supabase изменились после подготовки переноса. Данные не записаны. Сообщите об этом Claude.')
    T = data['tables']
    if set(T) != set(ORDER):
        stop('Supabase прислала не все таблицы. Данные не записаны. Сообщите об этом Claude.')
    T['auth.tokens'] = [{'hash': '\\x' + hashlib.sha256(r['token'].encode()).hexdigest(), 'user_id': r['user_id'], 'created_at': r['updated_at']} for r in T['auth.tokens']]
    if not live:                         # до переключения сервер не отправляет уведомления на телефоны
        for t in PUSH:
            T[t] = []
    # Закрытые фото клиентов Supabase отдаёт только своему серверу.
    closed = [f for f in data['files'] if f['b'].endswith('private') and not os.path.exists(f'{DATA}/files/{f["b"]}/{f["n"]}')]
    data['files'] = [f for f in data['files'] if not f['b'].endswith('private')]
    print(f'    Фото: {len(data["files"])}', flush=True)
    if any((f['s'] or 0) > 1000 for f in closed):
        print(f'    Закрытые фото клиентов не перенесены: {len(closed)}. Сообщите об этом Claude.')
    u = pwd.getpwnam('shops')
    for f in data['files']:
        if not re.fullmatch(r'[\w-]+', f['b']) or not re.fullmatch(r'(?:[\w-]+/){0,3}[\w-]+\.\w{2,5}', f['n']):
            stop('Неверное имя фото. Данные не записаны. Сообщите об этом Claude.')
        p = f'{DATA}/files/{f["b"]}/{f["n"]}'
        if os.path.exists(p) and os.path.getsize(p) == f['s']:
            continue
        try:
            body = get(f'{SRC}/storage/v1/object/public/{f["b"]}/{urllib.parse.quote(f["n"])}')
        except OSError as e:
            stop(f'Фото не скачалось: {e}. Данные не записаны. Повторите команду.')
        if f['s'] is not None and len(body) != f['s']:
            stop('Фото скачалось не полностью. Данные не записаны. Повторите команду.')
        d = os.path.dirname(p)
        os.makedirs(d, exist_ok=True)
        write(p, body, 0o600)
    for d, _, names in os.walk(DATA + '/files'):
        for p in (d, *(os.path.join(d, n) for n in names)):
            os.chown(p, u.pw_uid, u.pw_gid)
    if psql('select count(*) from rise.products;') != '0':
        backup('до переноса')
    q = lambda s: '$' + tag + '$' + s + '$' + tag + '$'
    tag = 'x' + secrets.token_hex(12)
    plain = json.dumps(T, ensure_ascii=False)
    while tag in plain:
        tag = 'x' + secrets.token_hex(12)
    S = ['set client_min_messages = warning;', 'begin;', f'truncate {", ".join(ORDER)}, net.queue;']
    S += [f'alter table {t} disable trigger user;' for t in ORDER]
    for t in ORDER:
        if T[t]:
            cols = ', '.join('"' + c.replace('"', '') + '"' for c in T[t][0])
            S.append(f'insert into {t} ({cols}) overriding system value select {cols} from json_populate_recordset(null::{t}, {q(json.dumps(T[t], ensure_ascii=False))}::json);')
    S += [f'alter table {t} enable trigger user;' for t in ORDER]
    for name, v in data['seq'].items():
        if not re.fullmatch(r'\w+\.\w+', name) or name.split('.')[0] not in SCHEMAS:
            stop('Неверное имя счётчика. Данные не записаны.')
        S.append(f"select setval('{name}', {int(v)}) is null where to_regclass('{name}') is null;")
        S.append(f"do $q$ begin perform setval('{name}', {int(v)}); end $q$;")
    S += [f"insert into home.kv values ('synced', {q(data['at'])}), ('mode', '{'live' if live else 'check'}') on conflict (key) do update set value = excluded.value;",
          'commit;', 'select json_object_agg(t, n) from (' + ' union all '.join(f"select '{t}' t, count(*) n from {t}" for t in ORDER) + ') q;']
    have = json.loads(psql('\n'.join(S)).splitlines()[-1])
    diff = [t for t in ORDER if have[t] != len(T[t])]
    if diff:
        stop('Число строк не совпало: ' + ', '.join(diff) + '. Сообщите об этом Claude.')
    run('systemctl', 'restart', 'shops.service')
    if not healthy():
        stop('Сервер магазинов не отвечает. Введите: sudo journalctl -u shops -n 20 --no-pager')
    print(f'    Перенесено. Товаров: WoodLasercut {have["wlc.products"]}, Rise {have["rise.products"]}, «Жасмин» {have["public.products"]}.')
    print(f'    Заказов: WoodLasercut {have["wlc.orders"]}, Rise {have["rise.orders"]}, «Жасмин» {have["public.orders"]}. Все строки совпали с Supabase.')


# ---------- копии ----------
def link_tree(a, b):
    """Копия папки фото. Фото не меняются, поэтому копия не занимает место второй раз."""
    def one(x, y):
        try:
            os.link(x, y)
        except OSError:
            shutil.copy2(x, y)
    shutil.copytree(a, b, copy_function=one, ignore=shutil.ignore_patterns('*.tmp', '*.new'))


def copies():
    return sorted((x for x in (os.listdir(COPIES) if os.path.isdir(COPIES) else []) if re.fullmatch(r'\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d', x)), reverse=True)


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
    um = os.umask(0o077)
    with open(tmp + '/base.dump', 'wb') as f:
        r = subprocess.run(['runuser', '-u', 'shops', '--', 'pg_dump', '-p', port, '-d', 'shops', '-Fc'], cwd='/', stdout=f, stderr=subprocess.PIPE)
        f.flush()
        os.fsync(f.fileno())
    if r.returncode or subprocess.run(['pg_restore', '-l', tmp + '/base.dump'], capture_output=True).returncode:
        shutil.rmtree(tmp)
        stop('Копия не сделана: ' + r.stderr.decode(errors='replace')[-300:])
    if os.path.isdir(DATA + '/files'):
        link_tree(DATA + '/files', tmp + '/files')
    if why:
        write(tmp + '/why.txt', why, 0o600)
    os.rename(tmp, f'{COPIES}/{name}')
    for x in copies()[KEEP:]:
        shutil.rmtree(f'{COPIES}/{x}')
    os.umask(um)
    print(f'Копия готова: {name}')


def backups():
    for x in copies() or stop('Копий ещё нет. Введите: sudo shops backup'):
        why = open(f'{COPIES}/{x}/why.txt').read() if os.path.exists(f'{COPIES}/{x}/why.txt') else ''
        print(f'{x}  {os.path.getsize(f"{COPIES}/{x}/base.dump") / 1024:.0f} КБ  {why}'.rstrip())


def restore(which=''):
    port = unit_port()
    src = which if which.startswith('/') else f'{COPIES}/{which or (copies() or [stop("Копий нет.")])[0]}'
    if not os.path.isfile(src + '/base.dump'):
        stop('Нет такой копии. Введите: sudo shops backups')
    adm, mode = lambda t: psql(t, 'postgres', 'postgres', port), kv('mode')
    print('1/4 Сохраняю нынешние данные')
    backup('до восстановления')
    print('2/4 Читаю копию ' + os.path.basename(src))
    adm('drop database if exists shops_new;')
    adm(CREATE % 'shops_new')
    with open(src + '/base.dump', 'rb') as f:
        r = subprocess.run(['runuser', '-u', 'shops', '--', 'pg_restore', '-p', port, '-d', 'shops_new', '--no-owner', '--exit-on-error'], cwd='/', stdin=f, capture_output=True)
    if r.returncode:
        adm('drop database if exists shops_new;')
        stop('Копия не читается. Данные не изменены.\n' + r.stderr.decode(errors='replace')[-300:])
    new = DATA + '/files.new'
    shutil.rmtree(new, ignore_errors=True)
    if os.path.isdir(src + '/files'):
        link_tree(src + '/files', new)
    else:
        os.mkdir(new)
    u = pwd.getpwnam('shops')
    for d, _, names in os.walk(new):
        for p in (d, *(os.path.join(d, n) for n in names)):
            os.chown(p, u.pw_uid, u.pw_gid)
    print('3/4 Меняю данные')
    run('systemctl', 'stop', 'shops.service')
    adm("select pg_terminate_backend(pid) from pg_stat_activity where datname = 'shops';")
    adm('drop database if exists shops_old;')
    adm('begin; alter database shops rename to shops_old; alter database shops_new rename to shops; commit;')
    for t in TUNE:
        adm(t)
    shutil.rmtree(DATA + '/files', ignore_errors=True)
    os.rename(new, DATA + '/files')
    print('4/4 Запускаю сервер')
    schema(LIB + '/srv/current/db')
    if mode:
        kv('mode', mode)                 # старая копия не возвращает режим проверки
    run('systemctl', 'start', 'shops.service')
    if not healthy():
        stop('Сервер не отвечает после восстановления. Пришлите снимок этого текста.')
    adm('drop database if exists shops_old;')
    print('ГОТОВО. Данные восстановлены.')


# ---------- Tailscale ----------
def ts_json(*a):
    try:
        return json.loads(run('tailscale', *a, '--json') or '{}') or {}
    except ValueError:
        return {}


def ts_ready():
    exe = shutil.which('tailscale') or stop('Tailscale не найден на этом сервере.')
    if '/snap/' in exe:
        stop('Tailscale стоит как snap. Пришлите снимок этого текста.')
    st = ts_json('status')
    if st.get('BackendState') != 'Running':
        stop('Tailscale не подключён. Введите: sudo tailscale up')
    return st['Self']['DNSName'].rstrip('.'), ' '.join(st['Self'].get('TailscaleIPs') or [])


def ours():
    """Стоят ли магазины на своём порту и открыты ли они для всех."""
    cfg = ts_json('serve', 'status')
    for hp, web in (cfg.get('Web') or {}).items():
        if hp.endswith(f':{PORT}') and any(h.get('Proxy') == 'unix:' + SOCK for h in (web.get('Handlers') or {}).values()):
            return True, bool((cfg.get('AllowFunnel') or {}).get(hp))
    return False, False


def port_busy():
    cfg = ts_json('serve', 'status')
    used = {int(p) for p in (cfg.get('TCP') or {})}
    for fg in (cfg.get('Foreground') or {}).values():
        used |= {int(p) for p in (fg.get('TCP') or {})}
    for f in ('/proc/net/tcp', '/proc/net/tcp6'):
        try:
            used |= {int(x.split()[1].rpartition(':')[2], 16) for x in open(f).readlines()[1:] if x.split()[3] == '0A'}
        except OSError:
            pass
    return PORT in used


def serve(public):
    r = subprocess.run(['tailscale', 'funnel' if public else 'serve', '--bg', '--yes', f'--https={PORT}', 'unix:' + SOCK], stdin=subprocess.DEVNULL, stdout=None if public else subprocess.DEVNULL)
    if r.returncode or ours() != (True, public):
        stop('Tailscale не открыл адрес. Если выше есть ссылка, откройте её. Потом повторите команду. Если ссылки нет, пришлите снимок.')


def answer(url):
    try:
        for n in APPS:
            if b'protect.js' not in get(f'{url}/{n}/', tries=1):
                return f'страница {n} не та'
        for f in ('api', 'wlc_api'):
            if b'"products"' not in get(f'{url}/rest/v1/rpc/{f}', b'{"a":"catalog","t":null,"p":{}}', 1):
                return 'сервер магазинов не отвечает'
        return get(url + '/rest/v1/products?select=id&limit=1', tries=1).startswith(b'[') or '«Жасмин» не отвечает'
    except Exception as e:
        return str(e)


def wait_answer(url):
    end = time.time() + 120
    while (r := answer(url)) is not True and time.time() < end:
        time.sleep(4)
    return r


# ---------- команды ----------
def install():
    print('1/6 Проверяю Tailscale')
    host, ips = ts_ready()
    if not ours()[0] and port_busy():
        stop(f'Порт {PORT} занят другой программой. Ничего не изменено. Пришлите снимок этого текста.')
    print('2/6 Готовлю программы и базу', flush=True)
    if os.path.realpath(__file__) != BIN:
        shutil.copyfile(__file__, BIN)
    os.chmod(BIN, 0o755)
    db, url = packages(), f'https://{host}:{PORT}'
    make_base(db)
    for d in (LIB, WWW):
        os.makedirs(d, exist_ok=True)
    os.makedirs('/etc/shops', mode=0o700, exist_ok=True)
    for name, text in (('shops-update.service', FETCH_UNIT), ('shops-update.timer', TIMER), ('shops.service', APP_UNIT.replace('@PORT@', str(db)).replace('@BASE@', url).replace('@SELF@', ips)),
                       ('shops-copy.service', COPY_UNIT), ('shops-copy.timer', COPY_TIMER)):
        write('/etc/systemd/system/' + name, text)
    run('systemctl', 'daemon-reload')
    run('systemctl', 'enable', 'shops.service')
    print('3/6 Ставлю магазины с GitHub. Это занимает несколько минут', flush=True)
    if os.path.exists(LIB + '/srv/current'):
        run('systemctl', 'restart', 'shops.service')
    update()
    if not healthy():
        stop('Сервер магазинов не отвечает. Введите: sudo journalctl -u shops -n 20 --no-pager')
    print('4/6 Переношу данные')
    if kv('mode') == 'live':
        print('    Магазины уже работают здесь. Данные не меняю.')
    else:
        sync()
    run('systemctl', 'enable', '--now', 'shops-update.timer', 'shops-copy.timer')
    backup('после установки')
    print(f'5/6 Открываю адрес, порт {PORT}')
    if not ours()[0]:
        serve(False)
    print('6/6 Проверяю адрес. Первый раз это занимает до двух минут', flush=True)
    wait_answer(url)
    print()
    status()


def live():
    ts_ready()
    if kv('mode') != 'live':
        print('1/3 Переношу последние данные')
        sync(live=True)
        backup('перед переключением')
    print('2/3 Открываю магазины для всех')
    if not ours()[1]:
        serve(True)
    print('3/3 Проверяю адрес', flush=True)
    wait_answer(base_url())
    print()
    status()


def update():
    if subprocess.run(['systemctl', 'start', 'shops-update.service']).returncode:
        stop('Загрузка не удалась.\n' + run('journalctl', '-u', 'shops-update.service', '-n', '8', '-o', 'cat', '--no-pager', check=False))


def secret(what=''):
    name, form, title = {'telegram': ('TELEGRAM_BOT_TOKEN', r'\d+:[\w-]{30,}', 'токен бота Telegram'), 'anthropic': ('ANTHROPIC_API_KEY', r'sk-ant-[\w-]+', 'ключ Anthropic')}.get(what) or stop('Введите: sudo shops secret telegram')
    v = getpass.getpass(f'Вставьте {title}. Экран не показывает текст: ').strip()
    if not re.fullmatch(form, v):
        stop('Текст имеет неверный вид. Ничего не сохранено.')
    old = [x for x in (open(SECRETS).read().splitlines() if os.path.exists(SECRETS) else []) if x and not x.startswith(name + '=')]
    write(SECRETS, '\n'.join([*old, f'{name}={v}']) + '\n', 0o600)
    run('systemctl', 'restart', 'shops.service')
    print('Сохранено.' if healthy() else 'Сервер не отвечает. Пришлите снимок этого текста.')


def lid():
    r = run('systemd-analyze', 'cat-config', 'systemd/logind.conf', check=False)
    v = dict(re.findall(r'^\s*(HandleLidSwitch\w*)\s*=\s*(\S+)', r, re.M))
    return v.get('HandleLidSwitchExternalPower', v.get('HandleLidSwitch', 'suspend'))


def status():
    ts_ready()
    unit_port()
    (here, public), url, mode = ours(), base_url(), kv('mode')
    res = answer(url) if here else 'адрес не открыт'
    print('ГОТОВО' if res is True else 'НЕ ОТВЕЧАЕТ: ' + str(res))
    print(f'Адрес:    {url}/')
    print('Доступ:   ' + ('ОТКРЫТ ДЛЯ ВСЕХ' if public else 'только ваша сеть Tailscale'))
    print('Режим:    ' + {'live': 'рабочий, данные на этом ноутбуке', 'check': 'проверка, покупатели пока на Supabase'}.get(mode, 'данных ещё нет'))
    n = psql('select (select count(*) from wlc.products), (select count(*) from rise.products), (select count(*) from public.products), (select count(*) from wlc.orders) + (select count(*) from rise.orders) + (select count(*) from public.orders);').split('|')
    print(f'Товары:   WoodLasercut {n[0]}, Rise {n[1]}, «Жасмин» {n[2]}. Заказов: {n[3]}')
    last = (copies() or [''])[0]
    print('Копия:    каждый день' + (', последняя ' + re.sub(r'^(\d+)-(\d+)-(\d+)_(\d+)-(\d+)-\d+$', r'\3.\2.\1 \4:\5', last) if last else ''))
    if lid() != 'ignore':
        print('Внимание: ноутбук может уснуть с закрытой крышкой. Не закрывайте крышку.')


def remove():
    if os.path.exists('/etc/systemd/system/shops.service') and pg_port():
        backup('до удаления')
    if shutil.which('tailscale') and ours()[0]:
        run('tailscale', 'serve', f'--https={PORT}', 'off')
    for u in UNITS:
        run('systemctl', 'disable', '--now', u, check=False)
        if os.path.exists('/etc/systemd/system/' + u):
            os.unlink('/etc/systemd/system/' + u)
    run('systemctl', 'daemon-reload')
    for p in ('/var/lib/private/shops-fetch', LIB):
        shutil.rmtree(p, ignore_errors=True)
    if os.path.islink(STAGE):
        os.unlink(STAGE)
    if os.path.exists(BIN):
        os.unlink(BIN)
    print('Магазины убраны. Другие сайты сервера не изменены.')
    print(f'Данные остались: база shops, фото в {DATA}, копии в {COPIES}.')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'status'
    todo = {'install': install, 'status': status, 'sync': lambda: (sync(), status()), 'live': live, 'remove': remove, 'fetch': fetch, 'apply': apply, 'secret': secret,
            'backup': backup, 'backups': backups, 'restore': restore, 'update': lambda: (update(), status())}.get(cmd)
    if not todo:
        stop('Команды: install, status, sync, live, update, secret, backup, backups, restore, remove')
    if cmd != 'fetch' and os.geteuid():
        stop('Введите команду с sudo: sudo shops ' + cmd)
    os.umask(0o022)
    signal.signal(signal.SIGHUP, signal.SIG_IGN)  # связь с телефоном прервалась: работа идёт дальше
    todo(*sys.argv[2:3])
