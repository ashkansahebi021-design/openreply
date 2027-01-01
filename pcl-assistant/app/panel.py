"""Private studio desk. Only called after private owner authentication."""
from datetime import datetime,timezone,timedelta
import re,time
from . import channel,advisor
from .menu import MAIN
TZ=timezone(timedelta(hours=3,minutes=30))
P='🎛 پنل اشکان'
ROWS=[['📅 برنامه امروز','💡 ثبت ایده'],['📩 درخواست‌ها','🩺 وضعیت ربات'],['📋 متن برای دات','👁 منوی مشتری']]
CMDS=dict(zip(sum(ROWS,[]),['/today','/idea','/orders','/health','/dot','/preview']))
TRACKS={
 '📱 استوری':'امروز چه پشت‌صحنه یا نظرسنجی‌ای برای مخاطب داری؟',
 '🎬 ریلز':'تو سه ثانیه اول چی ببینیم که مخاطب بمونه؟',
 '🗂 پست اسلایدی':'مخاطب بعد از ورق زدن چه چیزی یاد بگیره؟',
 '▶️ یوتیوب':'موضوع آموزش و نتیجه‌ای که اول ویدئو نشون می‌دی چیه؟',
 '📢 کانال تلگرام':'کدوم آموزش یا پرامپت رو برای کانال آماده کنیم؟',
 '🎙 2AA Record':'امروز روی بیت، ضبط وکال یا میکس کار کنیم؟ اسم ترک رو هم بنویس.'}
FOLLOW={
 '/story':('تعامل','دوست داری مخاطب چه جوابی بده یا بین کدوم گزینه‌ها رأی بده؟'),
 '/reel':('پایان','بعد از اون شروع، آخر ریلز چه اتفاقی بیفته؟'),
 '/slides':('مثال','کدوم مثال عملی رو روی اسلایدها نشون بدیم؟'),
 '/ytplan':('مراحل','برای رسیدن به نتیجه، چه مراحلی رو جلوی دوربین اجرا می‌کنی؟'),
 '/tgplan':('ضمیمه','چه فایل یا لینکی باید همراه پیام باشه؟'),
 '/record':('خروجی','تا پایان جلسه چه خروجی‌ای می‌خوای؟ مثلاً دمو یا وکال خام')}
DONE='✅ همین ایده کافیه'
labels=list(TRACKS)
ROWS[1:1]=[labels[i:i+2] for i in range(0,6,2)]
CMDS.update(zip(labels,['/story','/reel','/slides','/ytplan','/tgplan','/record']))
ROWS.append(['🗒 همه ایده‌های امروز'])
CMDS[ROWS[-1][0]]='/ideas'
CMDS[DONE]="/panel"
ROWS.extend([list(advisor.buttons)[:2],list(advisor.buttons)[2:]])
CMDS.update(advisor.buttons)
PRIVATE=set(CMDS.values())|{'/panel','/card','/morning'}
def day(now):return datetime.fromtimestamp(now,TZ)
def setup(db):
    db.execute('CREATE TABLE IF NOT EXISTS studio_ideas(id INTEGER PRIMARY KEY,day TEXT,body TEXT)')
    db.execute('CREATE TABLE IF NOT EXISTS studio_settings(k TEXT PRIMARY KEY,v INTEGER)')
def setting(db,k,default=0):
    r=db.execute('SELECT v FROM studio_settings WHERE k=?',(k,)).fetchone()
    return r[0] if r else default
def put(db,k,v):db.execute('INSERT OR REPLACE INTO studio_settings VALUES(?,?)',(k,v))
def plan(db,d):
    topic=['آموزش تدوین در کپ‌کات','فان تعویض شخصیت','آموزش فلو و نسخه کامل یوتیوب','پشت صحنه و نمونه‌کار','فان با نیما و سورن','جمع‌بندی هفته و نظرسنجی','مرور اخبار هفتهٔ هوش مصنوعی، موبایل، اپ‌ها، رباتیک و علم'][d.weekday()]
    ideas=[r[0] for r in db.execute('SELECT body FROM studio_ideas WHERE day=? ORDER BY id DESC LIMIT 3',(d.date().isoformat(),))]
    return ('برنامه پیشنهادی شش‌ساعته | '+str(d.date())+'\n'+('ایده‌های اشکان\n'+'\n'.join(ideas) if ideas else topic)+
        '\n\n۳۰ دقیقه بررسی آمار و انتخاب هوک\n۴۵ دقیقه سناریو و شات‌لیست\n۹۰ دقیقه تولید با Flow\n۷۵ دقیقه تدوین، تلفظ و افکت صدا\n۴۵ دقیقه استوری پشت صحنه و نظرسنجی\n۴۵ دقیقه نسخه یوتیوب یا اسلایدی\n۳۰ دقیقه بررسی سفارش‌ها و بازبینی\nانتشار و ترایال با اشکان.')
def handle(p,db,text,update):
    if not text:return False
    user=p.e.s.owner_id;now=p.e.clock();d=day(now);setup(db)
    raw=CMDS.get(text,'/panel' if text==P else text)
    cmd,_,arg=raw.partition(' ');arg=arg.strip()
    waiting=setting(db,'idea')>now
    if waiting and not text.startswith('/') and text not in CMDS and text!=P and text not in sum(MAIN,[]) and text not in ('سلام','درود'):
        cmd='/idea';arg=text
    follow=setting(db,'follow') if waiting and cmd=='/idea' and raw==text and not text.startswith('/') else 0
    put(db,'follow',0)
    put(db,'idea',0)
    if cmd not in PRIVATE:return False
    db.execute('CREATE TABLE IF NOT EXISTS order_form(uid TEXT PRIMARY KEY,draft TEXT,expires REAL)')
    db.execute('DELETE FROM order_form WHERE uid=?',(user,))
    def show(msg,rows=ROWS):
        p.send(db,'public:desk:'+str(update),user,msg,buttons=rows)
        return True
    if cmd in advisor.tasks:
        return show(advisor.enqueue(p.e,db,cmd,arg,str(update),str(d.date())))
    if cmd=='/preview':return show('پیش‌نمایش مشتری | ثبت آزمایشی برای مدیر اعلان نمی‌سازد.',MAIN+[[P]])
    if cmd=='/ideas':
        page=max(1,int(arg)) if re.fullmatch('[0-9]{1,5}',arg) else 1
        items=list(db.execute('SELECT body FROM studio_ideas WHERE day=? ORDER BY id DESC LIMIT 5 OFFSET ?', (str(d.date()),4*(page-1))))
        more=[['/ideas '+str(page+1)]] if len(items)>4 else []
        return show('اشکان، ایده‌های امروز\n' + ('\n\n'.join(r[0] for r in items[:4]) or 'هنوز ایده‌ای ثبت نشده.'),more+[[P]])
    track=setting(db,'track') if waiting and not text.startswith('/') else 0
    for index,label in enumerate(labels,1):
        if cmd==CMDS[label]:
            put(db,'track',index)
            put(db,'idea',int(now+300))
            return show(label+'\n'+TRACKS[label]+'\nتا پنج دقیقه در یک پیام تا ۶۰۰ حرف بنویس.',[[P]])
    if cmd=='/idea':
        if text==ROWS[0][1] or text.startswith('/idea'):track=0
        if follow and track:
            title,question=FOLLOW[CMDS[labels[track-1]]]
            if len(arg)>200:
                put(db,'follow',follow)
                put(db,'idea',int(now+300))
                return show('جواب رو تا ۲۰۰ حرف کوتاه کن. '+question,[[DONE],[P]])
            row=db.execute('SELECT body FROM studio_ideas WHERE id=? AND day=?',(follow,str(d.date()))).fetchone()
            if not row:return show('روز عوض شده. ایده قبلی ذخیره شده و پاسخت به اون اضافه نشد.')
            body=row[0]+'\n'+title+' — '+arg
            db.execute('UPDATE studio_ideas SET body=? WHERE id=?',(body,follow))
            return show('✅ ایده تکمیل شد.\n'+body)
        put(db,'track',track)
        if not arg or len(arg)>600:
            put(db,'idea',int(now+300))
            return show('ایده امروزت رو تا پنج دقیقه دیگه در یک پیام متنی تا ۶۰۰ حرف بفرست. برای لغو /panel رو بزن.',[[P]])
        if track:arg=labels[track-1]+' | '+arg
        saved=db.execute('INSERT INTO studio_ideas(day,body) VALUES(?,?)',(str(d.date()),arg))
        if track:
            put(db,'follow',saved.lastrowid)
            put(db,'idea',int(now+300))
            return show('✅ ذخیره شد.\n'+arg+'\n\n'+FOLLOW[CMDS[labels[track-1]]][1]+'\nتا پنج دقیقه، حداکثر ۲۰۰ حرف. پاسخ اختیاریه.',[[DONE],[P]])
        return show('✅ ذخیره شد. برنامه امروز از سه ایده آخرت استفاده می‌کنه.\n'+plan(db,d))
    if cmd in ('/today','/dot'):
        return show(('دات، برای هر قالب متناسب با ایده‌اش پیش‌نویس آماده کن. برای ویدئو هوک و شات‌لیست بده. کار موسیقی 2AA Record را جدا از Persian AI برنامه‌ریزی کن. هیچ محتوا یا پیامی منتشر نکن و خرید انجام نده.\n' if cmd=='/dot' else '')+plan(db,d))
    if cmd=='/morning' and arg in ('on','off'):put(db,'morning',int(arg=='on'))
    if cmd=='/card':
        t=db.execute("SELECT * FROM public_tickets WHERE id=? AND status IN ('pending','editing')",(arg,)).fetchone()
        if not t:return show('درخواست قابل پاسخ پیدا نشد. /orders')
        db.execute("UPDATE public_tickets SET version=version+1,status='pending',notice_id=NULL,edit_prompt_id=NULL WHERE id=?",(arg,))
        p.notice(db,arg);return True
    if cmd=='/orders':
        page=int(arg) if re.fullmatch('[0-9]{1,5}',arg) else 1
        rows=list(db.execute("""SELECT id,category,status,notice_id FROM public_tickets WHERE status IN ('pending','editing','approved','unknown_delivery','failed') ORDER BY updated DESC LIMIT 9 OFFSET ?""",(max(page-1,0)*8,)))
        lines=[];buttons=[]
        for r in rows[:8]:
            tid=r['id'];state=r['status']
            lines.append(('سفارش' if r['category']=='project_inquiry' else 'پیام')+' · '+tid[-6:]+' · '+{'pending':'منتظر پاسخ' if r['notice_id'] else 'بدون رسید اعلان','editing':'در حال پاسخ','approved':'در صف','failed':'ناموفق','unknown_delivery':'تحویل نامشخص'}[state])
            if state in ('pending','editing'):buttons.append(['/card '+tid])
        if len(rows)>8:buttons.append(['/orders '+str(page+1)])
        return show(('\n'.join(lines)+'\nبرای دریافت کارت تازه، دکمه با شش رقم آخر شناسه رو بزن. کارت قبلی غیرفعال می‌شه.' if lines else 'در این صفحه درخواست بازی وجود نداره.'),buttons+[[P]])
    channel.init(db)
    count=lambda sql:db.execute(sql).fetchone()[0]
    summary='درخواست‌های باز: '+str(count("SELECT count(*) FROM public_tickets WHERE status IN ('pending','editing','approved')"))
    if cmd=='/health':
        return show(summary+'\nپست‌های فهرست‌شده: '+str(count('SELECT count(*) FROM channel_items'))+'\nاعلان‌های باز بدون رسید: '+str(count("SELECT count(*) FROM public_tickets WHERE status='pending' AND notice_id IS NULL"))+'\nارسال‌های تلگرام در صف: '+str(count("SELECT count(*) FROM outbox WHERE channel='telegram' AND status='pending'"))+'\nارسال ناموفق یا نامشخص تلگرام: '+str(count("SELECT count(*) FROM outbox WHERE channel='telegram' AND status IN ('failed','unknown_delivery')")))
    return show('اشکان، امروز چه ایده‌ای داری؟\n'+summary+'\n'+('پیام صبح ساعت ۹ تهران فعاله. توقف با /morning off' if setting(db,'morning',1) else 'پیام صبح خاموشه. فعال‌سازی با /morning on')+'\nتحلیل ایده، آخرین ایده و انتخاب امروز، شش ایده اخیر امروز رو به OpenAI می‌فرسته. هر تحلیل یک درخواست از سهمیه API مصرف می‌کنه.')
def tick(e):
    d=day(e.clock())
    if d.hour!=9:return False
    key='public:morning:'+str(d.date())
    with e.store.transaction() as db:
        setup(db)
        if not setting(db,'morning',1) or db.execute('SELECT 1 FROM outbox WHERE id=?',(key,)).fetchone():return False
        e.public.send(db,key,e.s.owner_id,'صبح بخیر اشکان 👋 برای استوری، ریلز، پست اسلایدی و یوتیوب چه ایده‌هایی داری؟ برای کانال و 2AA Record هم می‌تونی جدا برنامه بچینی. از دکمه‌ها شروع کن.',buttons=ROWS)
        return True
def run(app):
    import threading
    threading.Thread(target=advisor.run,args=(app,ROWS),daemon=True).start()
    print('TG private desk ready',flush=True)
    while True:
        try:
            if tick(app.engine):app.notify_telegram()
        except Exception:print('TG private desk timer interrupted',flush=True)
        time.sleep(45)
