"""Private-chat reply keyboards. A draft is never a ticket until confirmed."""
import json

PROJECT='🎬 سفارش پروژه'
HOME='🏠 منوی اصلی'
HELP='💬 گفت‌وگو با تیم'
BACK='↩️ برگشت'
OK='✅ ثبت درخواست'
EDIT='✏️ ویرایش'
TEST='🧪 ارسال رسید آزمایشی'
MAIN=[[PROJECT],['🎓 آموزش','📝 پرامپت‌ها'],['📢 کانال استودیو','✨ خدمات'],[HELP,'🔒 حریم خصوصی']]
TYPES=[['تیزر تبلیغاتی','موزیک ویدئو'],['تعویض شخصیت','تدوین ریلز'],['سایر پروژه‌ها']]
DUR=[['۱۵ ثانیه','۳۰ ثانیه'],['۶۰ ثانیه','بیشتر از یک دقیقه'],['هنوز مشخص نیست']]
COMMANDS={'📝 پرامپت‌ها':'/prompts','📢 کانال استودیو':'/channel',PROJECT:'/project',HOME:'/menu',HELP:'/human','🎓 آموزش':'/tutorial','✨ خدمات':'/services','🔒 حریم خصوصی':'/privacy'}
WELCOME='سلام 👋 به استودیوی Persian AI خوش اومدی.\nبرای سفارش دکمه پایین یا /project رو بزن. برای نمایش دوباره منو /menu رو بفرست.\nاین بخش چت آزاد ChatGPT نیست. برای ارتباط با ما «گفت‌وگو با تیم» رو بزن.'
def keyboard(rows):
    return {'keyboard':[[{'text':x} for x in row] for row in rows],
            'resize_keyboard':True,'is_persistent':True,'input_field_placeholder':'انتخاب کن یا پیام بنویس'}

def route(db,user,text,now,show,owner=False):
    db.execute('CREATE TABLE IF NOT EXISTS order_form(uid TEXT PRIMARY KEY, draft TEXT, expires REAL)')
    db.execute('DELETE FROM order_form WHERE expires<=?',(now,))
    row=db.execute('SELECT draft FROM order_form WHERE uid=?',(user,)).fetchone()
    data=json.loads(row['draft']) if row else []
    cmd=COMMANDS.get(text,text).split()[0].split('@')[0]
    if cmd.startswith('/'):
        from . import channel
        channel.init(db)
        db.execute('DELETE FROM channel_search WHERE uid=?',(user,))
    def clear():
        db.execute('DELETE FROM order_form WHERE uid=?',(user,))
    if cmd in ('/menu','/start','/help','/cancel') or text in ('سلام','درود'):
        clear();show(('🧪 پیش‌نمایش مدیر\n' if owner else '')+WELCOME,MAIN);return True,None
    if cmd=='/project' and (len(text.split())==1 or text==PROJECT):
        data=[]
    elif text in (BACK,EDIT):
        if not row:
            show(WELCOME,MAIN);return True,None
        if not data:
            clear();show(('🧪 پیش‌نمایش مدیر\n' if owner else '')+WELCOME,MAIN);return True,None
        data=data[:-1] if text==BACK else []
    elif text==TEST and not owner:
        show('این گزینه مخصوص مدیر است.',MAIN);return True,None
    elif text in (OK,TEST):
        if len(data)!=3:
            show('فرم فعالی نداری. برای شروع، سفارش پروژه رو بزن.',MAIN);return True,None
        clear()
        if owner:
            show('🧪 رسید آزمایشی مدیر\n\n'+'\n'.join(data)+'\n\nاین رسید فقط برای خودته. سفارشی ثبت نشد.',MAIN);return True,None
        return False,'/project '+' | '.join(data)
    elif cmd.startswith('/'):
        clear()
        if owner and text in COMMANDS and cmd not in ('/tutorial','/prompts','/channel'):
            show('این گزینه برای مشتری‌هاست. برای تست، سفارش پروژه رو بزن.',MAIN);return True,None
        return False,COMMANDS.get(text,text)
    elif not row:
        if text in sum(TYPES+DUR,[]):
            from . import channel
            channel.init(db)
            if db.execute("SELECT 1 FROM channel_search WHERE uid=? AND expires>?",(user,now)).fetchone():return False,text
            show('فرم منقضی شده. دوباره سفارش پروژه رو بزن.',MAIN);return True,None
        return False,text
    elif len(data)<2:
        choices=(TYPES,DUR)[len(data)]
        if text not in sum(choices,[]):
            show('یکی از گزینه‌های پایین رو انتخاب کن.',choices+[[BACK,HOME]]);return True,None
        data.append(text)
    elif len(data)==2:
        if len(text)>320:
            show('توضیح رو در حداکثر ۳۲۰ حرف بنویس.',[[BACK,HOME]]);return True,None
        data.append(text)
    else:
        show('برای ارسال، ثبت درخواست رو بزن یا ویرایش کن.',[[TEST if owner else OK,EDIT],[HOME]]);return True,None
    db.execute('INSERT OR REPLACE INTO order_form VALUES(?,?,?)',(user,json.dumps(data,ensure_ascii=False),now+1800))
    if not data:show(('پیش‌نمایش مدیر · ' if owner else '')+'۱ از ۳  |  چه پروژه‌ای داری؟',TYPES+[[HOME]])
    elif len(data)==1:show('۲ از ۳  |  '+data[0]+'\nمدت ویدئو چقدر باشه؟',DUR+[[BACK,HOME]])
    elif len(data)==2:show('۳ از ۳  |  موضوع و زمان تحویل رو در یک پیام بنویس.\nمثلاً معرفی کافه برای شنبه. اطلاعات حساس نفرست.',[[BACK,HOME]])
    else:show(('🧪 حالت مدیر | سفارش واقعی ثبت نمی‌شود\n' if owner else '')+'پیش‌نمایش درخواست\n\n'+'\n'.join(data)+'\n\nهنوز ارسال نشده. قیمت بعد از بررسی اعلام می‌شه.',[[TEST if owner else OK,EDIT],[BACK,HOME]])
    return True,None

def step(db,user,text):
    if not isinstance(text,str):return False
    if text in sum(TYPES+DUR+MAIN,[])+[OK,BACK,HOME,EDIT,'/project','/menu','/start']:return True
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='order_form'").fetchone():return False
    return bool(db.execute('SELECT 1 FROM order_form WHERE uid=?',(user,)).fetchone())
