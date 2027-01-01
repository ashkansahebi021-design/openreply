import unittest
import test_public_telegram as tg
from app import channel

class ChannelTests(unittest.TestCase):
 def setUp(self):
  self.t=tg.PublicTelegramTests();self.t.setUp();self.addCleanup(self.t.doCleanups)
  self.chat={'type':'channel','username':channel.NAME}
 def update(self,i,**data):
  self.t.e.receive_telegram(dict(update_id=i,**data));self.t.e.telegram_process();self.t.drain()
 def test_search(self):
  post=dict(message_id=53,chat=self.chat,caption='#آموزش گوگل فلو')
  self.update(1,channel_post=post)
  self.assertFalse(self.t.c.tg)
  self.t.message(channel.LESSON,2);self.t.message('Flow',3);self.t.drain()
  for _,b in self.t.c.tg:self.assertIn(channel.URL+'/53',b['text'])
  self.assertEqual(len(self.t.c.tg),2)
  self.update(4,edited_channel_post=dict(post,caption='#پرامپت تعویض شخصیت'))
  self.t.message('پرامپت تعویض شخصیت',5);self.t.drain()
  self.assertIn(channel.URL+'/53',self.t.c.tg[-1][1]['text'])
  self.t.message(channel.PROMPT,6);self.t.message('تعویض شخصیت',7);self.t.drain()
  self.assertIn(channel.URL+'/53',self.t.c.tg[-1][1]['text'])
 def test_forward(self):
  for i,uid in enumerate([200,999],1):
   self.update(i,message={'from':{'id':uid},'chat':{'id':uid,'type':'private'},'forward_origin':dict(type='channel',chat=self.chat,message_id=9),'caption':'آموزش تدوین'})
   if i==1:self.assertFalse(self.t.e.store.one("SELECT 1 FROM sqlite_master WHERE name='channel_items'"))
  self.update(3,channel_post=dict(chat=dict(self.chat,username='other'),message_id=7,text='آموزش'))
  self.assertEqual(len(self.t.e.store.rows('SELECT * FROM channel_items')),1)
  self.t.message('/unindex 9',4,999)
  self.assertFalse(self.t.e.store.rows('SELECT * FROM channel_items'))
