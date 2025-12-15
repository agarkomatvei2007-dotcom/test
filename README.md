# Методическая копилка / Әдістемелік қоржын

Платформа для обмена методическими материалами между учителями Казахстана.

## Технологии

### Backend
- **FastAPI** - современный асинхронный веб-фреймворк
- **SQLAlchemy 2.0** - ORM с async поддержкой
- **PostgreSQL 15** - основная база данных
- **Redis** - кэширование и очереди
- **Celery** - фоновые задачи
- **MinIO** - S3-совместимое хранилище файлов
- **Meilisearch** - полнотекстовый поиск
- **FFmpeg** - обработка видео и генерация HLS

### Frontend
- **Next.js 14** - React фреймворк с App Router
- **TypeScript** - типизация
- **Tailwind CSS** - стилизация
- **shadcn/ui** - UI компоненты
- **Zustand** - управление состоянием
- **next-intl** - интернационализация (ru/kk)
- **Video.js** - видеоплеер с HLS поддержкой

## Быстрый старт

### Требования
- Docker и Docker Compose
- Node.js 18+ (для локальной разработки)
- Python 3.11+ (для локальной разработки)

### Запуск через Docker

1. Скопируйте файл окружения:
```bash
cp .env.example .env
```

2. Отредактируйте `.env` файл:
- Установите `SECRET_KEY` (можно сгенерировать: `openssl rand -hex 32`)
- Настройте `GOOGLE_CLIENT_ID` и `GOOGLE_CLIENT_SECRET` для Google OAuth
- Настройте `SMTP_*` переменные для отправки email

3. Запустите все сервисы:
```bash
docker-compose up -d
```

4. Приложение будет доступно:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API документация: http://localhost:8000/docs
- MinIO Console: http://localhost:9001

### Локальная разработка

#### Backend

```bash
cd backend

# Создайте виртуальное окружение
python -m venv venv
source venv/bin/activate  # Linux/Mac
# или
.\venv\Scripts\activate  # Windows

# Установите зависимости
pip install -r requirements.txt

# Запустите
uvicorn app.main:app --reload
```

#### Frontend

```bash
cd frontend

# Установите зависимости
npm install

# Запустите dev сервер
npm run dev
```

## Структура проекта

```
├── backend/
│   ├── app/
│   │   ├── api/v1/          # API endpoints
│   │   ├── models/          # SQLAlchemy модели
│   │   ├── schemas/         # Pydantic схемы
│   │   ├── services/        # Бизнес-логика
│   │   ├── tasks/           # Celery задачи
│   │   ├── config.py        # Конфигурация
│   │   ├── database.py      # Настройка БД
│   │   └── main.py          # FastAPI приложение
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── app/[locale]/    # Next.js страницы
│   │   ├── components/      # React компоненты
│   │   ├── hooks/           # React хуки
│   │   ├── lib/             # Утилиты
│   │   ├── messages/        # Локализация
│   │   ├── services/        # API клиент
│   │   ├── stores/          # Zustand сторы
│   │   └── types/           # TypeScript типы
│   └── Dockerfile
├── nginx/
│   └── nginx.conf           # Nginx конфигурация
├── docker-compose.yml
└── .env.example
```

## Основные функции

### Для пользователей
- Регистрация/вход через email и Google OAuth
- Загрузка видео, документов, презентаций
- Полнотекстовый поиск с фильтрами
- Рейтинги и комментарии
- Избранное и коллекции
- Двуязычный интерфейс (русский/казахский)

### Для администраторов
- Модерация материалов
- Управление пользователями
- Управление категориями и тегами
- Статистика платформы

## API документация

После запуска доступна:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Переменные окружения

Смотрите [.env.example](.env.example) для полного списка переменных.

### Основные переменные

| Переменная | Описание |
|-----------|----------|
| `SECRET_KEY` | Секретный ключ для JWT |
| `DATABASE_URL` | URL подключения к PostgreSQL |
| `REDIS_URL` | URL подключения к Redis |
| `MINIO_ENDPOINT` | Адрес MinIO сервера |
| `GOOGLE_CLIENT_ID` | ID приложения Google OAuth |
| `SMTP_HOST` | SMTP сервер для email |

## Лицензия

MIT
