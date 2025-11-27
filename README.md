# Mini-CRM распределения лидов между операторами

Небольшой сервис на FastAPI + SQLAlchemy, который:
- хранит операторов, источники, лидов и обращения;
- настраивает распределение операторов по источникам с весами;
- автоматически распределяет новые обращения по операторам с учётом:
  - активности оператора,
  - лимита нагрузки,
  - весов (компетенций) по источнику.

## Стек

- Python 3.11+
- FastAPI
- SQLAlchemy (sync)
- SQLite (файл `crm.db`)
- Uvicorn

## Запуск

```bash
pip install "fastapi[standart]" sqlalchemy uvicorn
uvicorn main:app --reload

### Через `uv` (рекомендовано)

```bash
# из корня проекта
pip install uv
uv add "fastapi[standart]" sqlalchemy uvicorn
uv run uvicorn app.main:app --reload


После старта приложение будет доступно по адресу:

API: http://127.0.0.1:8000

Swagger UI: http://127.0.0.1:8000/docs


Шаг 1 — завести операторов

POST /operators

Пример тела:

{
  "name": "Operator A",
  "is_active": true,
  "load_limit": 3
}


И второго:

{
  "name": "Operator B",
  "is_active": true,
  "load_limit": 10
}


Запоминаешь id операторов (допустим, 1 и 2).

Шаг 2 — завести источник

POST /sources

{
  "name": "telegram_bot_main"
}


Допустим, вернулся id = 1.

Шаг 3 — настроить веса по источнику

POST /sources/1/bindings:

1-й оператор (условно 25% трафика):

{
  "operator_id": 1,
  "weight": 10,
  "is_active": true
}


2-й оператор (75% трафика):

{
  "operator_id": 2,
  "weight": 30,
  "is_active": true
}

Шаг 4 — накидать обращений

POST /contacts

Пример:

{
  "lead_external_id": "user_123",
  "lead_name": "First Lead",
  "source_id": 1
}


Продублируй этот запрос раз 10–20 с разными lead_external_id, например:

user_1, user_2, ..., user_20

После серии запросов:

GET /contacts — посмотреть, кому что прилетело.

GET /operators/stats — посмотреть, сколько контактов у каждого оператора (total_contacts).

По-хорошему, увидишь, что второй оператор получает примерно 3× больше обращений, пока оба под лимитом.


Тесты и Docker

В рамках лимита 1–2 часа:

Docker и тесты не реализованы, но архитектура разделена так, чтобы их было легко добавить:

сервис распределения (services/distribution.py) удобно покрывать unit-тестами;

FastAPI-роутеры можно тестировать через TestClient.

перенос в Docker сводится к стандартной схеме: python:3.11-slim + uvicorn app.main:app.




Структура проекта

app/
  main.py          # точка входа FastAPI-приложения
  db.py            # engine, Session, Base
  models.py        # ORM-модели (Operator, Lead, Source, OperatorSource, Contact)
  schemas.py       # Pydantic-схемы (DTO для API)
  services/
    distribution.py  # бизнес-логика распределения лидов по операторам
  routers/
    operators.py   # управление операторами + статистика
    sources.py     # источники и настройки весов по источникам
    contacts.py    # регистрация обращений, закрытие
    leads.py       # просмотр лидов и их обращений


Такая раскладка разделяет:

Web-слой (FastAPI-роутеры),
БД-слой (models + db),
Бизнес-логику (services/distribution.py),
DTO (schemas).



Модель данных
Operator

Оператор контакт-центра.

id: int — идентификатор.

name: str — имя/название оператора.

is_active: bool — может ли оператор сейчас получать новые обращения.

load_limit: int — максимальное количество «активных» обращений.

Связи:

source_settings: List[OperatorSource] — веса по источникам.

contacts: List[Contact] — обращения, которые взял оператор.

Lead

Лид (конечный клиент).

id: int

external_id: str — внешний идентификатор лида (телефон, ID в мессенджере и т.п.).

name: Optional[str] — имя лида (опционально).

Связи:

contacts: List[Contact] — все обращения этого лида.

Как определяется, что обращения принадлежат одному и тому же лиду
Лид определяется по полю external_id.
Если при создании обращения приходит уже существующий external_id, система использует уже созданного Lead и не создаёт новог

Source

Источник (бот/канал, откуда приходит обращение).

id: int

name: str — условное имя источника (например, telegram_main_bot).

Связи:

operator_settings: List[OperatorSource] — список операторов, обслуживающих источник, и их веса.

contacts: List[Contact] — обращения из этого источника.

OperatorSource

Настройки распределения оператора по конкретному источнику.

id: int

operator_id: int → Operator.id

source_id: int → Source.id

weight: int — числовой вес оператора по этому источнику (10, 30, 50 и т.д.).

is_active: bool — участвует ли оператор в распределении по этому источнику.

Связи:

operator: Operator

source: Source

Contact

Обращение лида из конкретного источника.

id: int

lead_id: int — к какому лиду относится обращение.

source_id: int — из какого источника пришло обращение.

operator_id: Optional[int] — какой оператор назначен (может быть null, если подходящих нет).

status: str — статус ("open" или "closed").

created_at: datetime — время создания.

Связи:

lead: Lead

source: Source

operator: Optional[Operator]

Что считается нагрузкой оператора
Нагрузка оператора — количество открытых обращений:
load = COUNT(Contact WHERE operator_id = <operator_id> AND status = 'open')
Лимит load_limit ограничивает максимальное количество таких обращений.



Алгоритм распределения обращений

Основная логика распределения инкапсулирована в services/distribution.py.

При вызове POST /contacts выполняются следующие шаги:

1. Определение лида

Из тела запроса берётся lead_external_id и опционально lead_name.

По lead_external_id выполняется поиск в таблице Lead:

если Lead найден — используем его;

если не найден — создаётся новый Lead с этим external_id.

Таким образом, все обращения с одним и тем же lead_external_id относятся к одному и тому же лиду.
