from files.schema import db, Users, ApplicationsHomeowners, ApplicationsUser, Deals, Accounts
from datetime import date, datetime, timedelta
from hashlib import pbkdf2_hmac
from flask import Flask
from os import urandom
from faker import Faker

from files.schema import *
site=Flask(__name__,static_folder="templates")
site.config["SQLALCHEMY_TRACK_MODIFICATIONS"]=False
site.config["SQLALCHEMY_DATABASE_URI"]="sqlite:///site.db"
site.secret_key="very-very_secret_key"
db.init_app(site)
import sqlite3

# 1. Укажите имя файла вашей базы данных (обычно app.db или instance/app.db)
DB_PATH = 'instance/site.db' 

# 2. Укажите точные названия таблиц из вашей БД
# (обычно это название класса модели в нижнем регистре, например 'user' или 'post')
TABLES = ['applications_homeowners', 'deals']

def rename_columns():
    try:
        # Подключаемся к базе
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        for table in TABLES:
            print(f"Переименовываю колонку в таблице {table}...")
            # SQL-запрос для переименования
            sql = f"ALTER TABLE {table} RENAME COLUMN data TO date;"
            cursor.execute(sql)
        
        # Сохраняем изменения
        conn.commit()
        print("Готово! Колонки успешно переименованы.")

    except sqlite3.Error as e:
        print(f"Ошибка базы данных: {e}")
    except Exception as e:
        print(f"Произошла ошибка: {e}")
    finally:
        if conn:
            conn.close()

if __name__ == '__main__':
    rename_columns()
