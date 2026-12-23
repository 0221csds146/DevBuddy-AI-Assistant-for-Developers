import uuid,bcrypt
from pydantic import BaseModel,EmailStr,Field
from .database import connect
class Signup(BaseModel):
    username:str=Field(min_length=3,max_length=40,pattern=r'^[A-Za-z0-9_.-]+$')
    email:EmailStr
    password:str=Field(min_length=10,max_length=72)
def register(username,email,password):
    s=Signup(username=username,email=email,password=password)
    uid=str(uuid.uuid4())
    with connect() as c:c.execute('INSERT INTO users VALUES(?,?,?,?)',(uid,s.username,str(s.email).lower(),bcrypt.hashpw(s.password.encode(),bcrypt.gensalt())))
    return uid
def login(username,password):
    with connect() as c:r=c.execute('SELECT * FROM users WHERE username=?',(username,)).fetchone()
    return {'id':r['id'],'username':r['username']} if r and bcrypt.checkpw(password.encode(),r['password']) else None
