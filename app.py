import json,sqlite3
import streamlit as st
from pydantic import ValidationError
from devbuddy.database import init,new_chat,chats,history,add,delete,pref,set_pref,metrics
from devbuddy.auth import login,register
from devbuddy.core import ask,MODES
from devbuddy.cache import clear_user,stats
st.set_page_config(page_title='DevBuddy AI 2.0',page_icon='🤖',layout='wide')
init()
st.title('🤖 DevBuddy AI 1.0')
st.caption('Developer assistant ')
if 'user' not in st.session_state:st.session_state.user=None
if not st.session_state.user:
    a,b=st.tabs(['Login','Register'])
    with a:
        with st.form('login'):
            u=st.text_input('Username');p=st.text_input('Password',type='password');go=st.form_submit_button('Sign in')
        if go:
            user=login(u,p)
            if user:st.session_state.user=user;st.rerun()
            else:st.error('Invalid username or password')
    with b:
        with st.form('register'):
            u=st.text_input('New username');e=st.text_input('Email');p=st.text_input('New password (10+ characters)',type='password');go=st.form_submit_button('Register')
        if go:
            try:register(u,e,p);st.success('Registered. Sign in on Login tab.')
            except (ValidationError,sqlite3.IntegrityError,ValueError) as exc:st.error(str(exc))
    st.stop()
uid=st.session_state.user['id']
with st.sidebar:
    st.write('Signed in: **'+st.session_state.user['username']+'**')
    if st.button('Log out'):st.session_state.user=None;st.session_state.pop('cid',None);st.rerun()
    if st.button('＋ New conversation',use_container_width=True):st.session_state.cid=new_chat(uid);st.rerun()
    items=chats(uid)
    if not items:st.session_state.cid=new_chat(uid);st.rerun()
    ids=[x['id'] for x in items]
    if st.session_state.get('cid') not in ids:st.session_state.cid=ids[0]
    cid=st.selectbox('Conversations',ids,index=ids.index(st.session_state.cid),format_func=lambda x:next(c['title'] for c in items if c['id']==x))
    if cid!=st.session_state.cid:st.session_state.cid=cid;st.rerun()
    if st.button('Delete conversation'):delete(uid,cid);st.session_state.pop('cid',None);st.rerun()
    st.download_button('Export chat JSON',json.dumps(history(uid,cid),indent=2).encode(),file_name='devbuddy_chat.json',mime='application/json')
    st.divider();st.subheader('Persona and memory')
    preferences=pref(uid)
    levels=['Beginner','Junior','Intermediate','Advanced'];langs=['Python','JavaScript','Java','SQL','General']
    level=st.selectbox('Experience',levels,index=levels.index(preferences.get('level','Junior')) if preferences.get('level','Junior') in levels else 1)
    lang=st.selectbox('Language',langs,index=langs.index(preferences.get('language','Python')) if preferences.get('language','Python') in langs else 0)
    if st.button('Save preferences'):set_pref(uid,'level',level);set_pref(uid,'language',lang);clear_user(uid);st.success('Saved and user cache invalidated')
    st.divider()
    if st.button('Invalidate my cache'):clear_user(uid);st.success('Old entries will no longer be used')
mode=st.selectbox('Assistant mode',list(MODES))
chat_tab,cache_tab=st.tabs(['Chat','Cache analytics'])
with chat_tab:
    for m in history(uid,cid):
        with st.chat_message(m['role']):
            st.markdown(m['content'])
            if m['role']=='assistant' and m['model']:st.caption(f"Model: {m['model']} | Reported tokens: {m['tokens']}")
    if q:=st.chat_input('Ask about Python, debugging, RAG, tests...'):
        try:
            with st.spinner('DevBuddy is thinking...'):result,hit,docs=ask(uid,cid,q,mode)
            st.toast('LLM cache HIT' if hit else 'LLM cache MISS')
            st.rerun()
        except Exception as exc:st.error(f'Request failed: {exc}')
with cache_tab:
    st.subheader('Your cache usage')
    for m in metrics(uid):
        st.write(f"**{m['kind']}**: {m['hits']} hits / {m['requests']} requests ({m['hits']/m['requests']*100:.1f}%), estimated {m['saved']} tokens avoided")
    st.caption('Token savings are rough estimates, not gateway billing figures. Cache size is shared across local users.')
    st.json(stats())
