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

def hash(password):
    salt=urandom(16)
    return f"{pbkdf2_hmac("sha256",password.encode(),salt,42).hex()}|{salt.hex()}|42"

import random
fake = Faker('ru_RU') # Используем локализацию для правдоподобности

def seed_data(count_users=20, count_properties=15):
    # 1. Создаем Пользователей и Аккаунты
    users_list = []
    for _ in range(count_users):
        first_name = fake.first_name()
        last_name = fake.last_name()
        email = fake.unique.email()
        
        user = Users(
            first_name=first_name,
            last_name=last_name,
            patronymic=fake.middle_name(),
            birthday=fake.date_of_birth(minimum_age=18, maximum_age=70),
            phone_number=random.randint(79000000000, 79999999999),
            email=email
        )
        db.session.add(user)
        users_list.append(user)
        
        # Создаем связанный аккаунт
        account = Accounts(
            email=email,
            password_hash="pbkdf2:sha256:default_hash_value", # Заглушка хеша
            access_level=1
        )
        db.session.add(account)

    db.session.commit() # Сохраняем, чтобы получить ID пользователей

    # 2. Создаем Объявления от собственников (ApplicationsHomeowners)
    # Гарантируем: 1 запись = 1 уникальный объект недвижимости
    properties = []
    types_house = ["flat", "private_home", "with_plot"]
    placements = ["sale", "lease"]
    statuses = ["for_sale", "currently_rented", "sold_out", "under_consideration"]

    for _ in range(count_properties):
        owner = random.choice(users_list)
        t_placement = random.choice(placements)
        
        prop = ApplicationsHomeowners(
            owner_id=owner.id,
            short_description=f"{random.choice(['Уютная', 'Просторная', 'Светлая'])} {fake.word()} в центре",
            status=random.choice(statuses),
            type_placement=t_placement,
            type_house=random.choice(types_house),
            price=random.uniform(30000, 150000) if t_placement == "lease" else random.uniform(3000000, 20000000),
            description=fake.paragraph(nb_sentences=3),
            house_area=random.uniform(30.0, 250.0),
            address=fake.address(),
            number_floors=random.randint(1, 25),
            rooms=random.randint(1, 5)
        )
        db.session.add(prop)
        properties.append(prop)
    
    db.session.commit()

    # 3. Создаем Заявки от клиентов (ApplicationsUser)
    for _ in range(30):
        applicant = random.choice(users_list)
        target_prop = random.choice(properties)
        
        # Чтобы клиент не подавал заявку на свой же дом
        if target_prop.owner_id == applicant.id:
            continue

        app_user = ApplicationsUser(
            app_home_id=target_prop.id,
            user_id=applicant.id,
            total_people=random.randint(1, 5),
            total_children=random.randint(0, 3),
            pets=random.choice(["without", "small", "big"]),
            appeal=fake.sentence(),
            start_date=datetime.now() + timedelta(days=random.randint(1, 30))
        )
        db.session.add(app_user)

    db.session.commit()

    # 4. Создаем Сделки (Deals) для проданных или арендованных объектов
    # Берем объекты со статусом 'sold_out' или 'currently_rented'
    finalized_props = [p for p in properties if p.status in ["sold_out", "currently_rented"]]
    
    for prop in finalized_props:
        # Ищем любую заявку на этот объект, чтобы сделать её "победной"
        related_app = ApplicationsUser.query.filter_by(app_home_id=prop.id).first()
        
        if related_app:
            deal = Deals(
                app_home_id=prop.id,
                user_id=related_app.user_id, # Покупатель/Арендатор
                total_money=int(prop.price * 0.95), # Небольшая скидка при сделке
                start_date=datetime.now(),
                end_date=datetime.now() + timedelta(days=365) if prop.type_placement == "lease" else None,
                transaction_details=f"Сделка подтверждена. Тип: {prop.type_placement}"
            )
            db.session.add(deal)

    db.session.commit()
    print("Данные успешно загружены!")# Вызов функции (в контексте приложения Flask)


with site.app_context():
    db.drop_all()
    db.create_all()
    seed_data()
