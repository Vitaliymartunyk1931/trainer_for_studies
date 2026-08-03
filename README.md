<<<<<<< HEAD
# trainer_for_studies
Exam preparation trainer built with Django. Practice tests with error cause tracking, personal mistake log with anchor rules, spaced-repetition vocabulary (SM-2), and progress analytics by topic.
=======
# Тренажер ЄВІ / ЄВВ

Веб-застосунок для підготовки до вступних випробувань. Ключова відмінність
від звичайних тестових платформ: тренажер фіксує не лише правильність
відповіді, а й **причину помилки** та показує **якір** — правило, що не дасть
повторити цю помилку на іспиті.

Етап 1 (поточний): контент зберігається у JSON-файлах.
Етап 2: перехід на PostgreSQL без зміни шаблонів і представлень.

---

## 1. Швидкий старт

```bash
# 1. Віртуальне середовище
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. Залежності
pip install -r requirements.txt

# 3. Таблиці для користувачів і сесій
python manage.py migrate

# 4. Адміністратор
python manage.py createsuperuser

# 5. Запуск
python manage.py runserver
```

Відкрити: <http://127.0.0.1:8000/>

### Тестові облікові записи

Якщо ви створювали їх командою з розділу 6:

| Логін | Пароль | Роль |
|---|---|---|
| `admin` | `admin12345` | адміністратор |
| `student` | `student12345` | учасник |

---

## 2. Структура проєкту

```
trainer/
├── manage.py
├── requirements.txt
├── config/                 # налаштування, кореневі URL
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── apps/
│   ├── accounts/           # реєстрація, вхід, профіль
│   ├── pages/              # головна, дашборд, про нас, контакти
│   ├── quiz/               # тести, результати, зошит помилок, адмінка
│   │   ├── store.py        # ← шар доступу до JSON (майбутні ORM-запити)
│   │   ├── views.py
│   │   └── urls.py
│   └── library/            # бібліотека матеріалів
├── data/                   # JSON-сховище
│   ├── content.json        # іспити, блоки, теми, пастки, якорі, питання
│   ├── attempts.json       # спроби користувачів
│   └── materials.json      # навчальні матеріали
├── templates/
└── static/
    ├── css/main.css
    └── js/app.js
```

---

## 3. Модель даних

Структура JSON навмисно повторює майбутні Django-моделі.

```
Exam (іспит)
 └── Block (блок завдань)
      └── Topic (тема)
           └── Question (питання)
                ├── options[]   — варіанти відповіді
                ├── trap_type   → TrapType (тип пастки)
                └── anchor      → Anchor (правило-протиотрута)

Attempt (спроба)
 └── answers[]
      ├── question_id
      ├── chosen
      ├── correct
      └── cause      — причина помилки
```

### Причини помилок

| Код | Значення | Що робити |
|---|---|---|
| `unknown_material` | Не знав матеріалу | вчити теорію |
| `trap` | Потрапив у пастку | відпрацьовувати техніку |
| `rush` | Поспішив | контролювати темп |
| `changed_answer` | Змінив правильну відповідь | довіряти першому рішенню |

Саме розподіл причин показує, куди спрямувати підготовку — це головна
аналітична цінність тренажера.

---

## 4. Наповнення контентом

### Через інтерфейс
Увійдіть як адміністратор → **Адміністрування → Питання → Додати питання**.

### Через файл
Відредагуйте `data/content.json`. Формат питання:

```json
{
  "id": "q_eng_007",
  "exam": "yevi_eng",
  "block": "eng_vocab",
  "topic": "eng_collocations",
  "text": "Текст питання з пропуском ______ .",
  "options": [
    { "key": "A", "text": "перший варіант" },
    { "key": "B", "text": "другий варіант" }
  ],
  "correct": "B",
  "trap_type": "close_synonym",
  "anchor": "a_collocation",
  "explanation": "Чому правильна саме ця відповідь.",
  "difficulty": 2
}
```

Коди `exam`, `block`, `topic`, `trap_type`, `anchor` мають існувати
у відповідних масивах того самого файлу.

### Додати новий іспит
Достатньо дописати запис у масив `exams` і відповідні `blocks` — код
змінювати не потрібно. Структура універсальна: підійде для НМТ, сесійних
іспитів або внутрішніх заліків.

---

## 5. Перехід на PostgreSQL (етап 2)

1. Встановити драйвер:
   ```bash
   pip install "psycopg[binary]"
   ```
2. У `config/settings.py` розкоментувати блок `DATABASES` для PostgreSQL
   і задати змінні оточення `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`.
3. Описати моделі в `apps/quiz/models.py`:

   ```python
   class Question(models.Model):
       topic = models.ForeignKey(Topic, on_delete=models.PROTECT,
                                 related_name="questions")
       trap_types = models.ManyToManyField(TrapType, blank=True,
                                           related_name="questions")
       anchor = models.ForeignKey(Anchor, on_delete=models.SET_NULL,
                                  null=True, blank=True)
       ...
   ```

4. Виконати `makemigrations` і `migrate`.
5. Написати команду `python manage.py import_json` для перенесення даних.
6. Замінити тіла функцій у `store.py` на ORM-запити — **представлення
   і шаблони змінювати не доведеться**, бо вони працюють лише через цей шар.

### Типи зв'язків у майбутній схемі

| Зв'язок | Де застосовується |
|---|---|
| `ForeignKey` (one-to-many) | Block → Exam, Question → Topic, Answer → Attempt |
| `ManyToManyField` | Question ↔ TrapType |
| `OneToOneField` | User ↔ UserProfile (розширений профіль) |

Параметр `on_delete`: `PROTECT` для довідників (щоб випадково не втратити
питання), `CASCADE` для залежних записів (відповіді разом зі спробою).

---

## 6. Корисні команди

```bash
python manage.py check                  # перевірка конфігурації
python manage.py runserver 0.0.0.0:8000 # доступ з інших пристроїв мережі
python manage.py collectstatic          # збірка статики для продакшену
```

Створення тестових користувачів:

```bash
python manage.py shell -c "
from django.contrib.auth.models import User
User.objects.create_superuser('admin','admin@example.com','admin12345')
User.objects.create_user('student', password='student12345')
"
```

---

## 7. Що реалізовано

- [x] Реєстрація, вхід, вихід, профіль
- [x] Дашборд: результати, динаміка, найслабші блоки, причини помилок
- [x] Каталог питань із пошуком і фільтрами (іспит, блок, складність)
- [x] Проходження тесту з довільною вибіркою та таймером
- [x] Позначення причини помилки під час відповіді
- [x] Розбір після завершення: пояснення, тип пастки, якір
- [x] Зошит помилок із фільтром за причиною
- [x] Історія спроб
- [x] Бібліотека матеріалів із пошуком і читанням
- [x] Панель адміністратора: CRUD питань, статистика бази
- [x] Світла й темна теми зі збереженням вибору
- [x] Адаптивність: сайдбар перетворюється на висувне меню
- [x] Доступність: видимий фокус, підтримка `prefers-reduced-motion`

## 8. Плани розвитку

- Інтервальне повторення (алгоритм SM-2) для карток
- Режим симуляції іспиту: обидва блоки поспіль із загальним таймером
- Маячки темпу: попередження, якщо швидкість завищена
- Адаптивний добір питань за слабкими блоками
- Експорт зошита помилок у PDF
- REST API (Django REST Framework) для мобільного клієнта
>>>>>>> 3bb87f2 (Exam trainer: Django app with error tracking and spaced repetition)
