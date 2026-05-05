# GitHub User Finder

**Автор:** ШИГОТОВ АЗАМАТ РУСЛАНОВИЧ

---

## Описание программы

Приложение для поиска пользователей GitHub через публичное API. Позволяет искать пользователей по имени, просматривать аватар и ссылку на профиль, добавлять в избранное и управлять списком избранного. Избранное сохраняется в JSON-файл и загружается при запуске. Встроена валидация ввода и защита от дубликатов.

---

## Инструкция по запуску

```bash
git clone https://github.com/shazamat2008/github-user-finder.git
cd github-user-finder
pip install -r requirements.txt
python main.py
```

## Для запуска тестов выполните:

```bash
pip install pytest
python -m pytest tests/ -v
```