from secrets import compare_digest
from hashlib import pbkdf2_hmac
from os import system, urandom
system("cls")

while(True):
    password=input().encode()
    solt=urandom(16)
    quantity=33333
    
    print(f"{pbkdf2_hmac("sha256",password,solt,quantity).hex()}|{solt.hex()}|{quantity}")

