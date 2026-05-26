from sqlalchemy.exc import IntegrityError
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from tabulate import tabulate
from typing import Any
from json import dumps



def get_all_models() -> list: return ModelTemplate.__subclasses__()

def get_ascii_all_models() -> str:
    return "".join(sorted( [M.ascii_tables() for M in ModelTemplate.__subclasses__()], key=lambda x: len(x.split("\n")[1]), reverse=True ))

def _process_long_text(text:Any,length:int=15) -> str:
    text=str(text)
    if(len(text)<=length): return text
    if(length>8):
        text,text_c=" ".join(text[:length-4].split(" ")[:-1]),text
        if(len(text)>0): return text.ljust(length-4)+" ..."
        return text_c[:length-4]+" ..."
    return text[:length]


db=SQLAlchemy()
class ModelTemplate(db.Model):
    __abstract__=True
    
    @classmethod
    def dict_(cls,list_=False,text=False):
        res=[
            {
                (str(k) if(text) else k) : (str(v) if(text) else v)
                for k,v in obj.__dict__.items()
                if k[0]!="_"
            }
            for obj in cls.query.all()
        ]
        if(not list_ and all([("id" in obj.keys()) for obj in res])): res={obj["id"]:obj for obj in res}
        if(text): return dumps(res,ensure_ascii=False,indent=2)
        return res
    
    @classmethod
    def ascii_tables(cls):
        return f"""{cls.__name__}\n{
            tabulate(
                [
                    [_process_long_text(v,max(len(k),30)) for k,v in obj.items()]   #float("inf")
                    for obj in cls.dict_(list_=True)
                ],
                tablefmt="fancy_grid",
                headers=list(cls.dict_(list_=True)[0].keys())
            )
        }\n\n"""

class Deals(ModelTemplate):
    id=db.Column(db.Integer, primary_key=True)
    
    app_home_id=db.Column(db.Integer, db.ForeignKey("applications_homeowners.id"), nullable=False)
    user_id=db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    app_home=db.relationship("ApplicationsHomeowners", backref="Deals", passive_deletes=True)
    user=db.relationship("Users", backref="Deals", passive_deletes=True)
    
    date=db.Column(db.DateTime, default=datetime.now)
    total_money=db.Column(db.Integer)
    start_date=db.Column(db.DateTime)
    end_date=db.Column(db.DateTime)
    transaction_details=db.Column(db.Text)
    
    def __repr__(self): return f"AppUser<{self.app_home.owner.last_name} {self.app_home.owner.first_name} > {self.user.last_name} {self.user.first_name}>"

class ApplicationsUser(ModelTemplate):
    id=db.Column(db.Integer, primary_key=True)
    
    app_home_id=db.Column(db.Integer, db.ForeignKey("applications_homeowners.id"), nullable=False)
    user_id=db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    app_home=db.relationship("ApplicationsHomeowners", backref="ApplicationsUser", passive_deletes=True)
    user=db.relationship("Users", backref="ApplicationsUser", passive_deletes=True)
    
    date=db.Column(db.DateTime, default=datetime.now)
    start_date=db.Column(db.DateTime)
    end_date_lease=db.Column(db.DateTime)
    total_people=db.Column(db.Integer, nullable=False)
    total_children=db.Column(db.Integer, nullable=False)
    pets=db.Column(db.Enum("without", "small", "big"), default="without")
    appeal=db.Column(db.Text)
    
    def __repr__(self): return f"AppUser<{self.user.last_name} {self.user.first_name} {self.app_home.owner.last_name} {self.app_home.owner.first_name}>"

class ApplicationsHomeowners(ModelTemplate):
    id=db.Column(db.Integer, primary_key=True)
    
    owner_id=db.Column(db.Integer, db.ForeignKey("users.id"))
    owner=db.relationship("Users", backref="ApplicationsHomeowners", passive_deletes=True)
    
    short_description=db.Column(db.String(128), nullable=False)
    date=db.Column(db.DateTime, default=datetime.now)
    status=db.Column(db.Enum("for_sale", "currently_rented", "sold_out", "under_consideration", "cancelled"), default="under_consideration", nullable=False)
    type_placement=db.Column(db.Enum("sale", "lease"), nullable=False)
    type_house=db.Column(db.Enum("flat", "private_home", "with_plot"), nullable=False)
    price=db.Column(db.Float, nullable=False)
    description=db.Column(db.Text)
    house_area=db.Column(db.Float)
    address=db.Column(db.String(1024), nullable=False)
    number_floors=db.Column(db.Integer, default=1)
    rooms=db.Column(db.Integer, default=3)
    
    def __repr__(self): return f"AppHomeowners<{self.type_house}: {self.type_placement}>"

class Users(ModelTemplate):
    id=db.Column(db.Integer, primary_key=True)
    
    first_name=db.Column(db.String(128), nullable=False)
    last_name=db.Column(db.String(128), nullable=False)
    patronymic=db.Column(db.String(128))
    birthday=db.Column(db.Date, nullable=False)
    phone_number=db.Column(db.Integer, nullable=False)
    email=db.Column(db.String(128), nullable=False)
    
    def __repr__(self): return f"User<{self.last_name} {self.first_name}>"

class Accounts(ModelTemplate):
    email=db.Column(db.String(128), primary_key=True, nullable=False)
    password_hash=db.Column(db.Text, nullable=False)
    access_level=db.Column(db.Integer, default=0)
    
    def __repr__(self): return f"Account<{self.email}>"
