from secrets import compare_digest
from flask import Flask, request
from hashlib import pbkdf2_hmac
from os import system, urandom
from datetime import datetime
from json import loads, dumps
import flask as F
system("cls")
# system("start http://127.0.0.1:5000/")

from files.schema import *
site=Flask(__name__,static_folder="templates")
site.config["SQLALCHEMY_TRACK_MODIFICATIONS"]=False
site.config["SQLALCHEMY_DATABASE_URI"]="sqlite:///site.db"
site.secret_key="very-very_secret_key"
db.init_app(site)

with site.app_context():
    obj=ApplicationsHomeowners.query.get(5)
    db.session.delete(obj)
    db.session.commit()
    
    # apps=[ApplicationsHomeowners.query.get(x) for x in range(6,8)]
    # for i in apps: db.session.delete(i)
    
    # db.session.add_all([
    #     ApplicationsHomeowners(
    #         short_description="Уютная студия в ЖК «Skyline»",
    #         type_placement="lease",
    #         type_house="flat",
    #         price=85000.0,
    #         house_area=45.5,
    #         address="г. Москва, ул. Пресненская набережная, д. 12, кв. 412",
    #         number_floors=1,
    #         rooms=1,
    #         description="Светлая студия с панорамными окнами на 25-м этаже. Выполнен дизайнерский ремонт в стиле минимализм. Полностью укомплектована бытовой техникой премиум-класса. В шаговой доступности метро, фитнес-центр и торговый молл. В стоимость включено парковочное место в подземном паркинге."
    #     ),
    #     ApplicationsHomeowners(
    #         short_description="Двухэтажный коттедж с яблоневым садом",
    #         type_placement="sale",
    #         type_house="with_plot",
    #         price=12500000.0,
    #         house_area=180.0,
    #         address="Ленинградская область, к.п. «Зелёные холмы», ул. Озерная, д. 15",
    #         number_floors=2,
    #         rooms=5,
    #         description="Просторный семейный дом для тех, кто ценит тишину и природу. На первом этаже расположена большая гостиная с камином и кухня-столовая. На втором — три спальни и кабинет. Участок 12 соток облагорожен, высажены декоративные кустарники и плодовые деревья. Есть гараж на две машины и баня из сруба."
    #     )
    # ])
    
    # print(ApplicationsHomeowners.ascii_tables())
# a=1256.47
# print( f"{a:,}".replace(",", " ") )
