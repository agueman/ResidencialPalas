# PadelUrban

Aplicación Django para gestionar reservas de pistas de pádel del Residencial Las Palas.

## Requisitos

- Python 3
- Django 5
- SQLite3

## Instalación

```powershell
py -m pip install -r requirements.txt
py manage.py migrate
py manage.py createsuperuser
py manage.py runserver
```

Abre <http://127.0.0.1:8000/> y crea al menos dos pistas desde <http://127.0.0.1:8000/admin/>.
