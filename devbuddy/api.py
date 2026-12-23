"""Optional FastAPI backend. Run: python -m uvicorn devbuddy.api:app --reload"""
from datetime import datetime,timedelta,timezone
import os
import jwt
from fastapi import FastAPI,HTTPException,Depends,Header
from pydantic import BaseModel,Field
from .database import init,new_chat,chats,history,metrics
from .auth import login,register
from .graph import workflow

app=FastAPI(title='DevBuddy AI API',version='1.0')
@app.on_event('startup')
def startup():init()
class Signup(BaseModel):
    username:str
    email:str
    password:str
class Login(BaseModel):
    username:str
    password:str
class ChatInput(BaseModel):
    chat_id:str
    question:str=Field(min_length=1,max_length=20000)
    mode:str='Auto'
def jwt_secret():
    secret=os.getenv('DEVBUDDY_JWT_SECRET','')
    if len(secret)<32:raise HTTPException(503,'Set DEVBUDDY_JWT_SECRET to a random 32+ character value')
    return secret
def current_user(authorization:str=Header(default='')):
    if not authorization.startswith('Bearer '):raise HTTPException(401,'Bearer token required')
    try:return jwt.decode(authorization[7:],jwt_secret(),algorithms=['HS256'],options={'require':['sub','exp']})['sub']
    except jwt.InvalidTokenError:raise HTTPException(401,'Invalid or expired token')
@app.post('/auth/register')
def signup(body:Signup):
    try:return {'user_id':register(body.username,body.email,body.password)}
    except Exception:raise HTTPException(400,'Invalid registration or duplicate account')
@app.post('/auth/login')
def signin(body:Login):
    user=login(body.username,body.password)
    if not user:raise HTTPException(401,'Invalid credentials')
    token=jwt.encode({'sub':user['id'],'exp':datetime.now(timezone.utc)+timedelta(hours=2)},jwt_secret(),algorithm='HS256')
    return {'access_token':token,'token_type':'bearer'}
@app.post('/chats')
def create(uid:str=Depends(current_user)):
    return {'chat_id':new_chat(uid)}
@app.get('/chats')
def list_chats(uid:str=Depends(current_user)):
    return chats(uid)
@app.get('/chats/{cid}')
def read_chat(cid:str,uid:str=Depends(current_user)):
    try:return history(uid,cid)
    except PermissionError:raise HTTPException(404,'Chat not found')
@app.post('/chat')
def chat(body:ChatInput,uid:str=Depends(current_user)):
    try:
        history(uid,body.chat_id)
        result=workflow.invoke({'uid':uid,'cid':body.chat_id,'question':body.question,'requested_mode':body.mode})
        return {k:result[k] for k in ('response','model','tokens','cache_hit','selected_mode','sources')}
    except PermissionError:raise HTTPException(404,'Chat not found')
    except ValueError as exc:raise HTTPException(400,str(exc))
@app.get('/metrics')
def cache_metrics(uid:str=Depends(current_user)):
    return metrics(uid)
@app.get('/health')
def health():return {'status':'ok'}
