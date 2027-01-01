import unittest
import test_public_telegram as tg
from app import panel

class PanelTests(unittest.TestCase):
 def setUp(self):
  self.t=tg.PublicTelegramTests();self.t.setUp();self.addCleanup(self.t.doCleanups)
 def send(self,text,i,user=999):
  self.t.message(text,i,user);self.t.drain()
  return self.t.c.tg[-1][1]
 def test_access(self):
  self.assertIn('مخصوص مدیر',self.send('/panel',1,200)['text'])
  self.assertNotIn(panel.P,str(self.send('/start',2,200)))
  self.assertIn(panel.P,str(self.send('/start',3)))
  self.assertIn('اشکان',self.send('/panel',4)['text'])
  self.send('💡 ثبت ایده',5);self.send('قهوه نیما',6)
  self.assertIn('قهوه نیما',self.send('/dot',7)['text'])
  self.assertIn('فهرست',self.send('/health',8)['text'])
 def test_recover(self):
  self.send('/project example',1,200);t=self.t.ticket()
  self.assertIn(t['id'],str(self.send('/orders',2)))
  card=self.send('/card '+t['id'],3)
  self.assertEqual(card['chat_id'],'999');self.assertIn('pubreply',str(card))
  self.assertEqual(self.t.ticket()['version'],t['version']+1)
  self.assertEqual(len([b for _,b in self.t.c.tg if b['chat_id']=='200']),1)
 def test_timer(self):
  self.t.now=panel.datetime(2027,1,2,9,0,tzinfo=panel.TZ).timestamp()
  self.assertTrue(panel.tick(self.t.e));self.assertFalse(panel.tick(self.t.e))
  self.t.drain();self.assertEqual(self.t.c.tg[-1][1]['chat_id'],'999')
  self.send('/morning off',1);self.t.now+=86400
  self.assertFalse(panel.tick(self.t.e))
 def test_tracks(self):
  for i,label in enumerate(panel.labels):
   self.assertIn(label,self.send(label,10+i*2)['text'])
   self.assertIn(label+' | نمونه',self.send('نمونه',11+i*2)['text'])
  self.assertIn('2AA Record',self.send('/ideas',30)['text'])
  self.assertIn('استوری',self.send('/ideas 2',31)['text'])
  self.assertIn('مخصوص مدیر',self.send('/ideas',32,200)['text'])
  self.assertIn('مخصوص مدیر',self.send('/record',33,200)['text'])
 def test_follow(self):
  self.send('/reel',1)
  self.assertIn('آخر ریلز',self.send('شروع',2)['text'])
  self.assertIn('۲۰۰',self.send('س'*201,3)['text'])
  self.assertIn('شروع',self.send('غافلگیری',4)['text'])
  self.assertIn('غافلگیری',self.send('/dot',5)['text'])
  self.send('/story',6)
  self.send('پشت صحنه',7)
  self.send(panel.DONE,8)
  self.assertIn('پشت صحنه',self.send('/ideas',9)['text'])
  self.assertEqual(self.t.e.store.one('SELECT count(*) AS n FROM studio_ideas')['n'],2)
 def test_advisor(self):
  from unittest.mock import Mock
  e=self.t.e
  e.s.openai_key='mock'
  e.s.ai_daily_limit=2
  e.clients.request=Mock(return_value={'status':'completed','output':[{'content':[{'type':'output_text','text':'نمونه مشاوره'}]}]})
  self.assertIn('مخصوص مدیر',self.send('/coach',1,200)['text'])
  self.send('/idea ویدیو',2)
  self.assertIn('OpenAI',self.send('/coach',3)['text'])
  self.assertIn('جریانه',self.send('/pick',4)['text'])
  self.assertTrue(panel.advisor.process(e,panel.ROWS))
  self.t.drain()
  self.assertEqual(self.t.c.tg[-1][1]['chat_id'],'999')
  self.assertEqual(e.clients.request.call_args.args[1]['input'],'ویدیو')
  self.send('/ask کوتاه کن',5)
  self.assertTrue(panel.advisor.process(e,panel.ROWS))
  self.assertIn('نمونه مشاوره',e.clients.request.call_args.args[1]['input'])
  self.assertIn('سهمیه',self.send('/stats تست',6)['text'])
 def test_probe_once(self):
  from unittest.mock import Mock
  from app.clients import APIError
  e=self.t.e
  self.t.now=panel.datetime(2027,1,1,9,0,tzinfo=panel.TZ).timestamp()
  e.s.openai_key='mock'
  e.clients.request=Mock(side_effect=APIError('rate_limit'))
  panel.advisor.diagnose(e)
  panel.advisor.diagnose(e)
  self.assertEqual(e.clients.request.call_count,1)
  self.assertFalse(self.t.c.tg)
