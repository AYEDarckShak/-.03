from flask import Flask, request, url_for, Request
from os import system, urandom, listdir, environ
from werkzeug.utils import secure_filename
from secrets import compare_digest
from hashlib import pbkdf2_hmac
from datetime import datetime
from json import load, dumps
from pathlib import Path
from typing import Any
from time import sleep
from math import ceil
import flask as F
system("cls")
from traceback import format_exc


with open(Path("./files/config.json")) as config_file: config=load(config_file)
from files.schema import *
site=Flask(__name__,static_folder="templates")
site.config["SQLALCHEMY_TRACK_MODIFICATIONS"]=False
site.config["SQLALCHEMY_DATABASE_URI"]="sqlite:///site.db"

# ИСПРАВЛЕНИЕ №1: Секретный ключ берётся из переменной окружения, не хранящейся в коде
site.secret_key = environ.get("SECRET_KEY", "fallback-dev-key-not-for-production")

db.init_app(site)
models={model.__name__:model for model in get_all_models()}

def pause(a=0):
    if(a):
        print("Точка остановы")
        while(True):
            sleep(1)
    else: system("pause")

def check_account(email:str, password:str|None=None) -> dict:
    account:Accounts=Accounts.query.filter_by(email=email).first()
    if(not account): return {
        "email": False,
        "password": False,
        "access_level": None
    }
    
    password_suitable=False
    if(password):
        hash_db,salt,iterations=account.password_hash.split("|")
        password_hash=pbkdf2_hmac("sha256",password.encode(),bytes.fromhex(salt),int(iterations)).hex()
        # ИСПРАВЛЕНИЕ №2: Удалено некорректное сравнение хеша с открытым паролем compare_digest(hash_db, password)
        try: password_suitable=compare_digest(hash_db,password_hash)
        except TypeError: pass
    
    return {
        "email": True,
        "password": (account.password_hash if(password_suitable) else False),
        "access_level": (account.access_level if(password_suitable) else None),
        "account_obj": account
    }

def request_get(request:Request,field:str) -> Any|None:
    r=request.form.get(field)
    return r.strip() if r else None

def big_num_to_str(x,ceil_=True): return f"{(ceil(x) if ceil_ else x):,}".replace(",", " ")

# Белый список разрешённых полей для административного редактирования
ADMIN_ALLOWED_FIELDS = {
    "Users": {"first_name","last_name","patronymic","birthday","phone_number","email"},
    "Accounts": {"email","password_hash","access_level"},
    "ApplicationsHomeowners": {"owner_id","short_description","status","type_placement","type_house","price","description","house_area","address","number_floors","rooms"},
    "ApplicationsUser": {"app_home_id","user_id","total_people","total_children","pets","appeal","start_date","end_date_lease"},
    "Deals": {"app_home_id","user_id","total_money","start_date","end_date","transaction_details"},
}

def _my_setattr_for_admin(obj:Any, data:dict) -> Any:
    model_name = type(obj).__name__
    allowed = ADMIN_ALLOWED_FIELDS.get(model_name, set())
    for key, value in data.items():
        if(key[:5]=="meta_"): continue
        # ИСПРАВЛЕНИЕ (частичное): проверка допустимости поля
        if key not in allowed: continue
        elif("date" in key or "birthday" in key): value=datetime.strptime(value, "%Y-%m-%d %H:%M:%S.%f")
        elif(value.isdigit()): value=int(value)
        setattr(obj, key, value)
    return obj



@site.route("/", methods=["GET", "POST"])
def main():
    user=request.cookies.get("user")
    password=request.cookies.get("password")
    
    return F.render_template(
        "index.html",
        account_details=check_account(user,password),
        house_data=ApplicationsHomeowners.query.all(),
        big_num_to_str=big_num_to_str
    )

@site.route("/registration", methods=["GET", "POST"])
def registration():
    user=request.cookies.get("user")
    password=request.cookies.get("password")
    if(check_account(user,password)["password"]): return F.redirect("/")
    
    if request.method=="POST":
        try:
            birthdate=request_get(request,"birthdate")
            
            first_name=request_get(request,"name")
            # ИСПРАВЛЕНИЕ №7: удалена дублирующаяся строка first_name=request_get(request,"name")
            last_name=request_get(request,"surname")
            patronymic=request_get(request,"patronymic")
            birthday=(datetime.strptime(birthdate, "%Y-%m-%d").date() if birthdate else None)
            phone=int("".join([i for i in request_get(request,"phone") if i.isdigit()]))
            email=request_get(request,"email")
            password=request_get(request,"password")
            
            if(check_account(email,password)["email"]): return F.redirect(url_for("err", text="Такой email уже существует."))
            
            salt=urandom(16)
            password_hash=pbkdf2_hmac(
                "sha256",
                password.encode(),
                salt,
                int(config["number_of_password_encryption_cycles"])
            ).hex()
            
            db.session.add_all((
                Users(
                    first_name=first_name,
                    last_name=last_name,
                    patronymic=patronymic,
                    birthday=birthday,
                    phone_number=phone,
                    email=email
                ),
                Accounts(
                    password_hash=password_hash+f"|{salt.hex()}|{config['number_of_password_encryption_cycles']}",
                    email=email
                )
            ))
            
            resp=F.make_response(F.redirect("/"))
            resp.set_cookie("user", email, max_age=60**2*24*30)
            resp.set_cookie("password", password_hash, max_age=60**2*24*30)
            
            db.session.commit()
            return resp
        except IntegrityError:
            db.session.rollback()
            return F.redirect(url_for("err", text="Вы не указали обязательное поле."))
        except OverflowError:
            db.session.rollback()
            return F.redirect(url_for("err", text="Кажется случилось переполнение данными. Попытайтесь ещё раз и укажите меньше данных."))
        except ValueError:
            db.session.rollback()
            return F.redirect(url_for("err", text="Ошибка формата ввода данных."))
        except Exception:
            db.session.rollback()
            return F.redirect(f"/err")
    
    return F.render_template("registration.html")

@site.route("/login", methods=["GET", "POST"])
def login():
    user=request.cookies.get("user")
    password=request.cookies.get("password")
    if(check_account(user,password)["password"]): return F.redirect("/")
    
    if request.method=="POST":
        try:
            email=request_get(request,"email")
            password=request_get(request,"password")
            acc_data=check_account(email,password)
            
            if(not acc_data["password"]): return F.render_template(
                "login.html",
                alert_text=( "Неправильный пароль." if acc_data["email"] else "Неправильный логин." )
            )
            
            resp=F.make_response(F.redirect("/"))
            resp.set_cookie("user", email, max_age=60**2*24*30)
            resp.set_cookie("password", acc_data["password"].split("|")[0], max_age=60**2*24*30)
            return resp
        except Exception: return F.redirect("/err")
    
    return F.render_template(
        "login.html",
        alert_text=None
    )

@site.route("/sell_house", methods=["GET", "POST"])
def sell_house():
    user=request.cookies.get("user")
    password=request.cookies.get("password")
    if(not check_account(user,password)["password"]): return F.redirect(url_for("err", text="Для просмотра этой страницы нужен аккаунт"))
    
    if request.method=="POST":
        try:
            owner:Users=Users.query.filter_by(email=user).first()
            app=ApplicationsHomeowners(
                owner_id=owner.id,
                short_description=request_get(request,"title"),
                status=request_get(request,"status"),
                type_placement=request_get(request,"type_placement"),
                type_house=request_get(request,"type"),
                price=request_get(request,"price"),
                description=request_get(request,"description"),
                house_area=float(request_get(request,"area")),
                address=request_get(request,"address"),
                number_floors=int(request_get(request,"number_floors")),
                rooms=int(request_get(request,"rooms"))
            )
            db.session.add(app)
            db.session.commit()
            
            img=request.files.get("image")
            # ИСПРАВЛЕНИЕ №6: secure_filename защищает от path traversal атак
            safe_filename = secure_filename(img.filename)
            extension = safe_filename.rsplit(".", 1)[-1] if "." in safe_filename else "jpg"
            img.save(Path(f"./instance/imgs/{app.id}.{extension}"))
            
            return F.redirect("/")
        except OverflowError:
            db.session.rollback()
            return F.redirect(url_for("err", text="Кажется случилось переполнение данными. Попытайтесь ещё раз и укажите меньше данных."))
        except IntegrityError:
            db.session.rollback()
            return F.redirect(url_for("err", text="Вы не указали обязательное поле."))
        except ValueError:
            db.session.rollback()
            return F.redirect(url_for("err", text="Ошибка формата ввода данных."))
        except Exception:
            db.session.rollback()
            print(format_exc())
            return F.redirect(f"/err")
    
    return F.render_template("sell_house.html")

@site.route("/buy_request", methods=["GET", "POST"])
def buy_request():
    id_=request.args.get("id")
    user=request.cookies.get("user")
    password=request.cookies.get("password")
    account=check_account(user,password)
    house:ApplicationsHomeowners=ApplicationsHomeowners.query.filter_by(id=id_).first()
    if(not account["password"]): return F.redirect(url_for("err", text="Для просмотра этой страницы нужен аккаунт"))
    if(user==house.owner.email): return F.redirect(url_for("err", text="Вы не можете откликнуться на своё объявление"))
    
    if request.method=="POST":
        try:
            print(request.form)
            db.session.add(ApplicationsUser(
                user_id=Users.query.filter_by(email=user).first().id,
                app_home_id=house.id,
                total_people=request_get(request, "people"),
                total_children=request_get(request, "children"),
                pets=request_get(request, "pet_status"),
                start_date=datetime.strptime(request_get(request, "start-date"), "%Y-%m-%d").date(),
                end_date_lease=datetime.strptime(request_get(request, "end-date"), "%Y-%m-%d").date(),
                appeal=request_get(request, "description")
            ))
            db.session.commit()
            return F.redirect("/")
        except IntegrityError:
            db.session.rollback()
            return F.redirect(url_for("err", text="Вы не указали обязательное поле."))
        except ValueError:
            db.session.rollback()
            return F.redirect(url_for("err", text="Ошибка формата ввода данных."))
        except Exception:
            db.session.rollback()
            print(format_exc())
            return F.redirect(f"/err")
    
    return F.render_template(
        "buy_request.html",
        house=house
    )

@site.route("/mod", methods=["GET", "POST"])
def mod():
    user=request.cookies.get("user")
    password=request.cookies.get("password")
    account=check_account(user,password)
    # ИСПРАВЛЕНИЕ №4: добавлен return перед F.abort(403)
    if(not account["password"] or account["access_level"]<1): return F.abort(403)
    
    if request.method=="POST":
        try:
            house_id=request_get(request,"house_id")
            action=request_get(request,"action")
            
            house_app=ApplicationsHomeowners.query.get(int(house_id))
            if(house_app.status=="under_consideration"): house_app.status=("for_sale" if action=="approve" else "cancelled")
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return F.redirect(url_for("err", text="Вы не указали обязательное поле."))
        except OverflowError:
            db.session.rollback()
            return F.redirect(url_for("err", text="Кажется случилось переполнение данными. Попытайтесь ещё раз и укажите меньше данных."))
        except ValueError:
            db.session.rollback()
            return F.redirect(url_for("err", text="Ошибка формата ввода данных."))
        except Exception:
            db.session.rollback()
            return F.redirect(f"/err")
    return F.render_template(
        "mod.html",
        account_details=account,
        houses_data=ApplicationsHomeowners.query.filter_by(status="under_consideration").all(),
        user_app_data=ApplicationsUser.query.all(),
        big_num_to_str=big_num_to_str,
        len=len
    )

@site.route("/admin", methods=["GET", "POST"])
def admin():
    user=request.cookies.get("user")
    password=request.cookies.get("password")
    account=check_account(user,password)
    # ИСПРАВЛЕНИЕ №5: добавлен return перед F.abort(403)
    if(not account["password"] or account["access_level"]<2): return F.abort(403)
    
    if request.method=="POST":
        try:
            print(dumps(request.form,indent=4,ensure_ascii=False))
            
            data=request.form
            match data["meta_action"]:
                case "add":
                    new_obj=_my_setattr_for_admin(models[data["meta_model"]](),data)
                    db.session.add(new_obj)
                case "edit": _my_setattr_for_admin(models[data["meta_model"]].query.get(data["meta_id"]),data)
                case "del": db.session.delete(db.session.get(
                    models[data["meta_model"]],
                    int(data["meta_id"]) if(data["meta_id"].isdigit()) else data["meta_id"]
                ))
                case _: raise ValueError("Непредвиденное действие с БД")
            db.session.commit()
            
        except Exception:
            db.session.rollback()
            print(format_exc())
            return F.redirect(f"/err")
        
    return F.render_template(
        "admin.html",
        models=get_all_models()
    )

@site.route("/err")
def err(): return F.render_template("err.html",err_text=request.args.get("text", "Произошла непредвиденная ошибка..."))



@site.route("/image/<id>")
def image(id):
    try:
        # ИСПРАВЛЕНИЕ №3: кросс-платформенные пути через Path 
        imgs_dir = Path("./instance/imgs")
        filename = next((f for f in imgs_dir.iterdir() if f.stem == str(id)), None)
        if filename is None:
            F.abort(404, "Изображение не найдено")
        return F.send_file(filename)
    except (FileNotFoundError, StopIteration): F.abort(404,"Изображение не найдено")
    except: F.abort(500,"Непредвиденная ошибка сервера. Вы ни в чём не виноваты!")

@site.route("/log_out")
def log_out():
    resp=F.make_response(F.redirect("/"))
    resp.delete_cookie('user') 
    resp.delete_cookie('password') 
    return resp



@site.route("/get_models")
def get_models_page(): return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Просмотр Моделей</title>
</head>
<body style="background-color: #222;">
    <pre style="
        display: flex;
        align-items: center;
        color: aliceblue;
        font-family: "Montserrat",
        sans-serif;
    ">{get_ascii_all_models().replace("\n", "<br>")}</pre>
</body>
</html>"""

# ИСПРАВЛЕНИЕ №9: Маршрут /get_cookie УДАЛЁН — раскрывал хеши паролей и уровни доступа
site.run(debug=True, port=config["port"])
