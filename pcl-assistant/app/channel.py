"""Read-only index of the studio's public Telegram posts."""
import re
from .events import normalize_text

NAME='persiancreativelab'
URL='https://t.me/'+NAME
UPDATES=['message','callback_query','channel_post','edited_channel_post']
PROMPT='📝 پرامپت‌ها'
LESSON='🎓 آموزش'
CHANNEL='📢 کانال استودیو'

def init(db):
    db.execute('CREATE TABLE IF NOT EXISTS channel_items(mid INTEGER PRIMARY KEY,body TEXT,stamp INTEGER)')
    db.execute('CREATE TABLE IF NOT EXISTS channel_search(uid TEXT PRIMARY KEY,kind TEXT,expires REAL)')

def ours(chat):
    return chat.get('type')=='channel' and str(chat.get('username','')).lower()==NAME

def index(db,msg,forward=False):
    init(db)
    if forward:
        origin=msg.get('forward_origin') or {}
        if origin.get('type')!='channel':return False
        chat=origin.get('chat') or {};mid=origin.get('message_id');stamp=origin.get('date',0)
    else:
        chat=msg.get('chat') or {};mid=msg.get('message_id');stamp=msg.get('edit_date',msg.get('date',0))
    if not ours(chat) or type(mid)!=int or mid<=0:return False
    body=(msg.get('text') or msg.get('caption') or '').strip()
    if not body and not forward:
        db.execute('DELETE FROM channel_items WHERE mid=?',(mid,))
    if not body:return False
    db.execute('INSERT INTO channel_items VALUES(?,?,?) ON CONFLICT(mid) DO UPDATE SET body=excluded.body,stamp=excluded.stamp WHERE excluded.stamp>=channel_items.stamp',(mid,body[:4096],stamp))
    return True

def verify(engine):
    try:
        t=engine.clients.telegram
        info=t('getWebhookInfo',{})
        url=info.get('url','')
        if url!='https://openreply-production-1941.up.railway.app/webhooks/telegram' or not engine.s.telegram_secret:
            print('TG channel webhook mismatch',flush=True);return
        if not set(UPDATES)<=set(info.get('allowed_updates',[])):
            t('setWebhook',dict(url=url,secret_token=engine.s.telegram_secret,allowed_updates=UPDATES,drop_pending_updates=False))
            info=t('getWebhookInfo',{})
        print('TG channel updates',set(UPDATES)<=set(info.get('allowed_updates',[])),flush=True)
        me=t('getMe',{})
        chat=t('getChat',{'chat_id':'@'+NAME})
        if not ours(chat):return
        member=t('getChatMember',{'chat_id':chat['id'],'user_id':me['id']})
        with engine.store.transaction() as db:
            init(db)
            if chat.get('pinned_message'):index(db,chat['pinned_message'])
            n=db.execute('SELECT count(*) FROM channel_items').fetchone()[0]
        print('TG channel linked',member.get('status') in ('creator','administrator','member'),'indexed',n,flush=True)
    except Exception:
        print('TG channel verification unavailable',flush=True)

def norm(s):
    s=normalize_text(s).replace('_',' ')
    for a,b in [('گوگل فلو','فلو'),('google flow','فلو'),('flow','فلو'),('capcut','کپ کات'),('کپکات','کپ کات'),('پرامپت‌ها','پرامپت'),('پرومپت','پرامپت'),('prompts','پرامپت'),('پرامپتهای','پرامپت'),('پرامپتها','پرامپت'),('prompt','پرامپت'),('tutorial','آموزش'),('آموزشی','آموزش'),('ویدئو','ویدیو')]:
        s=s.replace(a,b)
    return s

def lookup(p,db,user,text,key,owner=False):
    init(db);now=p.e.clock()
    db.execute('DELETE FROM channel_search WHERE expires<=?',(now,))
    prev=db.execute('SELECT kind FROM channel_search WHERE uid=?',(user,)).fetchone()
    db.execute('DELETE FROM channel_search WHERE uid=?',(user,))
    if owner and re.fullmatch(r'/unindex [1-9][0-9]{0,11}',text):
        db.execute('DELETE FROM channel_items WHERE mid=?',(int(text.split()[1]),))
        p.send(db,key,user,'لینک از فهرست ربات حذف شد.');return True
    if text==CHANNEL or text=='/channel':
        p.send(db,key,user,'📢 کانال Persian AI\n'+URL+'\n\nبرای جست‌وجو بنویس «آموزش فلو» یا «پرامپت تغییر چهره».');return True
    if text.startswith('/') and text.split()[0] not in ('/tutorial','/prompts','/find'):return False
    words=set(norm(text).split())
    kind='آموزش' if 'آموزش' in words else 'پرامپت' if 'پرامپت' in words or text.startswith('/prompts') else ''
    explicit=bool(kind or text.startswith('/find'))
    if not kind and prev:kind=prev['kind']
    stop=set('آموزش پرامپت ها میخوام میخواستم میشه لطفا لطفاً رو را میدی بفرست برام لینک میخای میخوامش می برای اون یک یه در مورد دارید داری کانال از میشه برام بفرستی میخوام ربات میخام می خواهم می خوام پیدا کن find'.split())
    query=words-stop
    ranked=[]
    for row in db.execute('SELECT mid,body FROM channel_items ORDER BY mid DESC'):
        body=norm(row['body']);tokens=set(body.split())
        if kind and kind not in tokens:continue
        score=len(query&tokens)
        if query and (not score or score*2<len(query)):continue
        if not explicit and not prev and (score!=len(query) or len(query)<2):continue
        title=next((line.strip() for line in row['body'].splitlines() if line.strip()),'')[:63]
        ranked.append((score,row['mid'],title))
    if not ranked and not explicit and not prev:return False
    if not ranked and kind=='پرامپت' and not query:db.execute('INSERT OR REPLACE INTO channel_search VALUES(?,?,?)',(user,kind,now+300))
    if not ranked and kind=='پرامپت' and text!=PROMPT and p.catalog.answer(db,user,text,key):return True
    if not query:
        db.execute('INSERT OR REPLACE INTO channel_search VALUES(?,?,?)',(user,kind,now+300))
    if ranked:
        msg=('نتیجه‌های نزدیک به درخواستت' if query else 'تازه‌ترین مطالب کانال')+' 👇\n\n'
        msg+='\n\n'.join(title+'\n'+URL+'/'+str(mid) for _,mid,title in sorted(ranked,reverse=True)[:5])
    else:
        msg=('برای این موضوع لینک ثبت‌شده‌ای پیدا نکردم.' if query else 'هنوز مطلبی برای این بخش ثبت نشده.')+'\n'+URL
    if not query:msg+='\n\nموضوع رو بنویس، مثلاً «تعویض شخصیت».'
    else:msg+='\n\nاگه مطلب دیگه‌ای می‌خوای، /human رو بزن.'
    p.send(db,key,user,msg);return True
