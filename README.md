# Marketing Analytics Cluster

Учебная контейнеризированная платформа для обработки синтетических метрик рекламных кампаний.
Состав: PostgreSQL, FastAPI, Streamlit, JupyterLab, Metabase и Nginx. Управление сервисами — Docker Compose.

## Требования

- Docker Engine и Docker Compose V2;
- свободные локальные порты 80, 81 и 82;
- доступ к реестрам Docker Hub и Quay.io при первой сборке.

## Первый запуск

```bash
cp .env.example .env
```

Откройте `.env` и замените `POSTGRES_PASSWORD` и `JUPYTER_TOKEN` на длинные уникальные значения (удобно сгенерировать их командой `openssl rand -hex 32`).
Не добавляйте `.env` в Git.

```bash
docker compose config --quiet
docker compose up -d --build
docker compose ps
```

После готовности сервисов доступны локальные адреса:

- Streamlit: http://127.0.0.1:80
- Metabase: http://127.0.0.1:81
- JupyterLab: http://127.0.0.1:82

JupyterLab строится из закреплённого образа Jupyter Docker Stacks (см. `jupyter/Dockerfile`); в образ дополнительно устанавливается `psycopg2-binary` для подключения ноутбука к PostgreSQL.

В интерфейсе Streamlit нажмите «Загрузить новые метрики», затем «Пересчитать витрину данных (ETL)».
API-документация FastAPI доступна по адресу http://127.0.0.1:80/api/docs.

## Хранилище Metabase

При первом создании пустого тома `pg_data` скрипт `postgres/init-metabase.sh` создаёт отдельную
базу `metabase_app` для служебных данных Metabase. Бизнес-данные хранятся в `marketing_db`.
Скрипты инициализации PostgreSQL выполняются только при первоначальном создании тома.

Если у вас уже есть существующий том `pg_data` от предыдущей версии проекта, создайте базу Metabase
один раз вручную, не удаляя том и не теряя исходные данные:

```bash
docker compose exec postgres createdb -U market_admin metabase_app
```

Если в `.env` изменено имя пользователя PostgreSQL, подставьте его вместо `market_admin`.

## Проверки

```bash
python -m pip install -r backend/requirements.txt flake8
python -m unittest discover -s backend -p 'test_*.py' -v
flake8 backend/main.py backend/etl.py backend/test_etl.py frontend/app.py frontend/ui_components.py --max-line-length=120
docker compose config --quiet
```

GitHub Actions дополнительно создаёт временную среду, запускает сервисы и проверяет API/Streamlit.
Это CI с интеграционным тестированием, а не автоматическая публикация в постоянную production-среду.

## Важные допущения

- Данные синтетические; подключения к реальным рекламным кабинетам нет.
- ROAS = суммарная выручка / суммарные рекламные расходы.
- CPA = суммарные рекламные расходы / суммарные конверсии.
- `ad_contribution` = выручка минус рекламные расходы. Это не бухгалтерская чистая прибыль.
- Анализ в интерфейсе является сравнением рекламных кампаний, а не статистическим A/B-тестом.
- Внешние порты привязаны к `127.0.0.1`; для удалённого доступа требуется отдельная безопасная схема публикации.

## Остановка

```bash
docker compose down
```

Команда ниже удаляет также именованные тома и все сохранённые в них данные, поэтому запускайте её
только при осознанном желании полностью очистить стенд:

```bash
docker compose down -v
```
