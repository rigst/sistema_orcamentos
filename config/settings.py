import os
import sys
import tempfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def load_env_file(path):
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


ENV_FILE = os.getenv("DJANGO_ENV_FILE", "").strip()

if ENV_FILE:
    load_env_file(Path(ENV_FILE))
else:
    load_env_file(BASE_DIR / ".env")
    load_env_file(Path("/var/www/sistema_orcamentos/shared/.env"))

ENV = os.getenv("DJANGO_ENV", "development").lower()
IS_PRODUCTION = ENV == "production"
# `"test" in sys.argv` cobria só `manage.py test`. O CI roda pytest, e sem a
# segunda condição o bloco `if IS_TEST` mais abaixo nunca valia para a suíte:
# ela rodava com o hasher de produção e com o HEALTHZ_TOKEN do ambiente.
# A terceira condição cobre `python -m pytest`: nessa invocação o argv[0] é o
# `__main__.py` do pacote, o prefixo não bate e IS_TEST ficava False — a suíte
# rodava com SECURE_SSL_REDIRECT ligado, o hasher de produção e o Sentry ativo.
# O pytest se denuncia pelo módulo importado, como já se faz no dojo.
IS_TEST = (
    "test" in sys.argv
    or Path(sys.argv[0]).name.startswith(("pytest", "py.test"))
    or "pytest" in sys.modules
)


def env_bool(nome, default=False):
    return os.getenv(nome, str(default)).lower() in {"1", "true", "yes", "on"}


def env_list(nome, default=""):
    return [item.strip() for item in os.getenv(nome, default).split(",") if item.strip()]


DEFAULT_SECRET_KEY = "dev-only-insecure-secret-key-change-me"
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", DEFAULT_SECRET_KEY)

if IS_PRODUCTION and SECRET_KEY == DEFAULT_SECRET_KEY:
    raise RuntimeError("Defina DJANGO_SECRET_KEY em produção.")

DEBUG = env_bool("DJANGO_DEBUG", default=not IS_PRODUCTION)
DEBUG_EXPOSE_MEDIA = env_bool("DJANGO_DEBUG_EXPOSE_MEDIA", default=False)
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS")

INSTALLED_APPS = [
    # O unfold precisa vir antes do admin: é assim que os templates dele
    # sobrescrevem os do django.contrib.admin.
    "unfold",
    "unfold.contrib.filters",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "core",
    "usuarios",
    "clientes",
    "catalogo",
    "orcamentos",
    "memoriais",
    "relatorios",
    "auditoria",
    "legal",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "core.security_headers.ContentSecurityPolicyMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    # Depois do Authentication (precisa de request.user): nova versão dos
    # termos bloqueia o uso antes de qualquer tela.
    "legal.middleware.AceiteObrigatorioMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "core.context_processors.empresa_context",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
DB_CONN_MAX_AGE = int(os.getenv("DJANGO_DB_CONN_MAX_AGE", "60"))
DB_SSL_REQUIRE = env_bool("DJANGO_DB_SSL_REQUIRE", default=IS_PRODUCTION)

if DATABASE_URL:
    try:
        import dj_database_url
    except ImportError as exc:
        raise RuntimeError(
            "DATABASE_URL foi definido, mas a dependência 'dj-database-url' não está instalada."
        ) from exc

    DATABASES = {
        "default": dj_database_url.parse(
            DATABASE_URL,
            conn_max_age=DB_CONN_MAX_AGE,
            ssl_require=DB_SSL_REQUIRE,
        )
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": str(BASE_DIR / "db.sqlite3"),
            "OPTIONS": {
                "timeout": int(os.getenv("SQLITE_TIMEOUT", "20")),
            },
        }
    }

CACHE_BACKEND = os.getenv("DJANGO_CACHE_BACKEND", "").strip().lower()
REDIS_CACHE_URL = os.getenv("DJANGO_REDIS_CACHE_URL", "").strip()

if CACHE_BACKEND == "redis" or REDIS_CACHE_URL:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": REDIS_CACHE_URL or "redis://127.0.0.1:6379/1",
        }
    }
else:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "sistema-orcamentos-cache",
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
USE_I18N = True
USE_TZ = True
USE_THOUSAND_SEPARATOR = True
DECIMAL_SEPARATOR = ","
THOUSAND_SEPARATOR = "."
DATE_FORMAT = "d/m/Y"
SHORT_DATE_FORMAT = "d/m/Y"

AUTH_USER_MODEL = "usuarios.Usuario"

# Login com trava de tentativas (usuarios/protecao_login.py): vale para a tela
# de login, o /admin/ e qualquer `authenticate()` por senha.
AUTHENTICATION_BACKENDS = ["usuarios.backends.BackendComTrava"]

# E-mail (recuperação de senha). Mesmas variáveis dos outros apps do servidor.
# Sem DJANGO_EMAIL_HOST, "Esqueci minha senha" avisa que está indisponível em
# vez de fingir que enviou. Django 6.0: ainda EMAIL_*; ao subir para 6.1, migrar
# para MAILERS, como no sistema_arq.
EMAIL_BACKEND = os.getenv("DJANGO_EMAIL_BACKEND", "django.core.mail.backends.smtp.EmailBackend")
EMAIL_HOST = os.getenv("DJANGO_EMAIL_HOST", "")
EMAIL_PORT = int(os.getenv("DJANGO_EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.getenv("DJANGO_EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("DJANGO_EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = env_bool("DJANGO_EMAIL_USE_TLS", True)
EMAIL_USE_SSL = env_bool("DJANGO_EMAIL_USE_SSL", False)
if EMAIL_USE_TLS and EMAIL_USE_SSL:
    raise RuntimeError("DJANGO_EMAIL_USE_TLS e DJANGO_EMAIL_USE_SSL não podem estar ativos juntos.")
EMAIL_TIMEOUT = int(os.getenv("DJANGO_EMAIL_TIMEOUT", "10"))
DEFAULT_FROM_EMAIL = os.getenv(
    "DJANGO_DEFAULT_FROM_EMAIL", "Stölben Orçamentos <noreply@localhost>"
)
RECUPERACAO_SENHA_ATIVA = bool(EMAIL_HOST)
# Link de nova senha vale 2 horas (o padrão do Django é 3 dias).
PASSWORD_RESET_TIMEOUT = 2 * 60 * 60

UNFOLD = {
    "SITE_TITLE": "Orçamentos",
    "SITE_HEADER": "Orçamentos",
    "SITE_SUBHEADER": "Administração",
    "SHOW_HISTORY": True,
    "SHOW_VIEW_ON_SITE": False,
    "COLORS": {
        "primary": {
            "50": "239 246 255",
            "100": "219 234 254",
            "200": "191 219 254",
            "300": "147 197 253",
            "400": "96 165 250",
            "500": "59 130 246",
            "600": "37 99 235",
            "700": "29 78 216",
            "800": "30 64 175",
            "900": "30 58 138",
            "950": "23 37 84",
        },
    },
}

# Destino após o aceite nas telas do app `legal`.
LEGAL_REDIRECT_URL = "orcamentos:lista"

# Para onde a tela de aceite de visitante posta, e o que aquela view espera.
# Aqui a criação do visitante vive no ramo `entrar_visitante` do LoginView.
LEGAL_VISITOR_ACTION = "login"
LEGAL_VISITOR_EXTRA = {"entrar_visitante": "1"}

LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "orcamentos:lista"
LOGOUT_REDIRECT_URL = "login"
HEALTHZ_TOKEN = os.getenv("DJANGO_HEALTHZ_TOKEN", "").strip()

# Importação de memorial descritivo com IA (app `memoriais`). Sem a chave, a
# opção some da tela e a rota responde que a integração não está configurada.
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "").strip()
MEMORIAL_IA_MODEL = os.getenv("MEMORIAL_IA_MODEL", "claude-sonnet-5")
MEMORIAL_IA_EFFORT = os.getenv("MEMORIAL_IA_EFFORT", "medium")
MEMORIAL_IA_MAX_TOKENS = int(os.getenv("MEMORIAL_IA_MAX_TOKENS", "32000"))
MEMORIAL_IA_TIMEOUT = float(os.getenv("MEMORIAL_IA_TIMEOUT", "600"))
MEMORIAL_IA_EXPIRA_MINUTOS = int(os.getenv("MEMORIAL_IA_EXPIRA_MINUTOS", "20"))
MEMORIAL_IA_MAX_UPLOAD_BYTES = int(os.getenv("MEMORIAL_IA_MAX_UPLOAD_BYTES", str(15 * 1024 * 1024)))
MEMORIAL_IA_MAX_CARACTERES = int(os.getenv("MEMORIAL_IA_MAX_CARACTERES", "300000"))
MEMORIAL_IA_LIMITE_DIARIO = int(os.getenv("MEMORIAL_IA_LIMITE_DIARIO", "30"))
MEMORIAL_IA_LIMITE_DIARIO_VISITANTE = int(os.getenv("MEMORIAL_IA_LIMITE_DIARIO_VISITANTE", "3"))
# Nos testes a "thread" roda no on_commit do próprio processo, sem rede.
MEMORIAL_IA_ASSINCRONO = env_bool("MEMORIAL_IA_ASSINCRONO", default=not IS_TEST)

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = Path(os.getenv("DJANGO_STATIC_ROOT", str(BASE_DIR / "staticfiles")))

USE_MANIFEST_STATICFILES = env_bool("DJANGO_USE_MANIFEST_STATICFILES", default=IS_PRODUCTION)

if USE_MANIFEST_STATICFILES:
    STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.ManifestStaticFilesStorage"},
    }

MEDIA_URL = "/media/"
MEDIA_ROOT = os.getenv(
    "DJANGO_MEDIA_ROOT",
    "/var/www/sistema_orcamentos/shared/media" if IS_PRODUCTION else str(BASE_DIR / "media"),
)

# IS_TEST já troca hasher, mailer e afins, mas não trocava o MEDIA_ROOT: a
# suíte gravava uploads de verdade: em disco, ou na mídia compartilhada (com
# DJANGO_MEDIA_ROOT setado) ou em BASE_DIR/media, que é a árvore de produção.
# Em 2026-09-10 havia 114 cópias do mesmo logo de 227 bytes em
# sistema_orcamentos/shared/media, e nenhuma referenciada no banco.
if IS_TEST:
    MEDIA_ROOT = tempfile.mkdtemp(prefix="sistema-orcamentos-test-media-")

SESSION_COOKIE_SECURE = env_bool("DJANGO_SESSION_COOKIE_SECURE", default=IS_PRODUCTION)
CSRF_COOKIE_SECURE = env_bool("DJANGO_CSRF_COOKIE_SECURE", default=IS_PRODUCTION)
SESSION_COOKIE_HTTPONLY = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_REFERRER_POLICY = os.getenv("DJANGO_SECURE_REFERRER_POLICY", "same-origin")
SECURE_CROSS_ORIGIN_OPENER_POLICY = os.getenv(
    "DJANGO_SECURE_CROSS_ORIGIN_OPENER_POLICY", "same-origin"
)
SECURE_CROSS_ORIGIN_RESOURCE_POLICY = os.getenv(
    "DJANGO_SECURE_CROSS_ORIGIN_RESOURCE_POLICY", "same-origin"
)

if env_bool("DJANGO_USE_X_FORWARDED_PROTO", default=False):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

ENABLE_CSP = env_bool("DJANGO_ENABLE_CSP", default=IS_PRODUCTION)
CONTENT_SECURITY_POLICY = os.getenv(
    "DJANGO_CONTENT_SECURITY_POLICY",
    "default-src 'self'; img-src 'self' data: blob:; script-src 'self' 'nonce-{nonce}'; "
    "style-src 'self' 'unsafe-inline'; "
    "font-src 'self' data:; object-src 'none'; "
    "frame-ancestors 'none'; base-uri 'self'; form-action 'self'",
)

ADMIN_PATH_PREFIX = "/admin/"

# Política exclusiva do admin. O 'unsafe-eval' é exigido pelo Alpine.js que o
# django-unfold usa: ele compila as expressões de `x-data`/`x-init` com
# `new Function()`. Sem isso o painel carrega sem menu, abas nem tema. A
# concessão fica presa ao /admin/, que só `is_staff` alcança — o app público
# continua sob a política estrita acima.
CONTENT_SECURITY_POLICY_ADMIN = os.getenv(
    "DJANGO_CONTENT_SECURITY_POLICY_ADMIN",
    "default-src 'self'; img-src 'self' data: blob:; "
    "script-src 'self' 'unsafe-eval' 'nonce-{nonce}'; "
    "style-src 'self' 'unsafe-inline'; font-src 'self' data:; object-src 'none'; "
    "frame-ancestors 'none'; base-uri 'self'; form-action 'self'",
)

# Mesmo valor padrão da frota (o dracma manda pelo nginx). Nenhuma tela usa
# câmera, microfone, localização, pagamento ou USB (não há getUserMedia nem
# MediaRecorder nos templates/JS), então tudo fica negado; `interest-cohort=()`
# recusa o FLoC. Vazio desliga o cabeçalho.
PERMISSIONS_POLICY = os.getenv(
    "DJANGO_PERMISSIONS_POLICY",
    "camera=(), microphone=(), geolocation=(), payment=(), usb=(), interest-cohort=()",
)

if IS_PRODUCTION:
    SECURE_HSTS_SECONDS = int(os.getenv("DJANGO_SECURE_HSTS_SECONDS", "31536000"))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = env_bool("DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS", True)
    SECURE_HSTS_PRELOAD = env_bool("DJANGO_SECURE_HSTS_PRELOAD", True)
    SECURE_SSL_REDIRECT = env_bool("DJANGO_SECURE_SSL_REDIRECT", True)
    SESSION_COOKIE_SAMESITE = "Lax"
    CSRF_COOKIE_SAMESITE = "Lax"

if IS_TEST:
    # Sem isto, rodar a suíte com o .env de produção carregado faz o
    # SecurityMiddleware devolver 301 em todo request e o healthz exigir token —
    # e a suíte inteira falha por motivo de ambiente, não de código.
    SECURE_SSL_REDIRECT = False
    HEALTHZ_TOKEN = ""
    PASSWORD_HASHERS = [
        "core.hashers.PBKDF2RapidoParaTestes",
    ]
    EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    RECUPERACAO_SENHA_ATIVA = True

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "padrao": {"format": "{asctime} {levelname} {name} {message}", "style": "{"},
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "padrao",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": os.getenv("DJANGO_LOG_LEVEL", "INFO"),
    },
    "loggers": {
        "django.request": {"handlers": ["console"], "level": "ERROR", "propagate": False},
    },
}

# ==============================================================================
# Monitoramento de erros (Sentry) — ativo só quando SENTRY_DSN está definido.
# ==============================================================================

SENTRY_DSN = os.getenv("SENTRY_DSN", "").strip()
# `not IS_TEST` porque o .env é lido em qualquer execução local, inclusive a
# da suíte, e traz o DSN de produção: sem isso, rodar os testes na máquina
# manda evento de verdade para o projeto do Sentry. Na CI não aparece — lá o
# .env não existe — o que torna o problema invisível para quem não roda local.
if SENTRY_DSN and not IS_TEST:
    try:
        import sentry_sdk
        from sentry_sdk.integrations.celery import CeleryIntegration
        from sentry_sdk.integrations.django import DjangoIntegration

        sentry_sdk.init(
            dsn=SENTRY_DSN,
            integrations=[DjangoIntegration(), CeleryIntegration()],
            environment=os.getenv("SENTRY_ENVIRONMENT", "production"),
            release=os.getenv("SENTRY_RELEASE") or None,
            traces_sample_rate=float(os.getenv("SENTRY_TRACES_SAMPLE_RATE", "0.0")),
            # O que o Sentry pode recolher junto do erro. O padrão do SDK 3 manda corpo de
            # formulário (senha inclusive), cookies e IP; aqui fica só o erro e o código.
            # As variáveis locais saem porque levam CPF, link com token e afins sem filtro.
            data_collection={
                "user_info": False,
                "cookies": {"mode": "off"},
                "http_headers": {"request": {"mode": "off"}},
                "http_bodies": [],
                "url_query_params": {"mode": "off"},
                "database_query_data": False,
                "queues": False,
                "gen_ai": {"inputs": False, "outputs": False},
                "mcp": {"inputs": False, "outputs": False},
                "stack_frame_variables": False,
            },
        )
    except Exception:
        # Pacote ausente ou integração indisponível (ex.: Celery não instalado):
        # seguimos sem monitoramento, sem quebrar o app.
        # O aviso vai para o journal: falha muda aqui é ficar sem alarme.
        import logging

        logging.getLogger(__name__).warning("Sentry não iniciou", exc_info=True)
