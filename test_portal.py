import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import secrets
import sqlite3
import tempfile
import unittest
from uuid import uuid4

import portal
import studio
from trial_gateway import open_trial, execute


class Portal(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.home=Path(d.name)
        self.p=dict(name='<Example>',about='Sample only',items=[dict(id='A',name='item',description='<script>')])

    def test_export(self):
        portal.export(self.p,self.home/'site')
        self.assertNotIn('<script>',(self.home/'site/index.html').read_text('utf-8'))
        self.assertEqual(json.loads((self.home/'site/catalog.json').read_text('utf-8')),self.p)
        with self.assertRaises(FileExistsError):
            portal.export(self.p,self.home/'site')
        with self.assertRaises(ValueError):
            portal.validate(dict(self.p,key='bad'))

    def test_kits(self):
        for i,name in enumerate(studio.CHANNELS):
            data=dict(channel=name,title='Example',intro='OK',web='',mcp='',key='never-export')
            path=self.home/str(i)
            studio.prepare(self.p,data,path)
            for f in path.rglob('*'):
                if f.is_file():
                    self.assertNotIn('never-export',f.read_text('utf-8'))
            with self.assertRaises(ValueError):
                studio.channel(self.p,dict(data,web='https://shop.example/?key=bad'))

    def test_wallet(self):
        db=self.home/'trial.sqlite'
        key=secrets.token_hex(32)
        open_trial(db,key,1)
        request=str(uuid4())
        with self.assertRaises(RuntimeError):
            execute(db,key,str(uuid4()),'test',lambda n:1/0)
        def attempt(i):
            try:
                return execute(db,key,request,'test',lambda n:self.p)['balance']
            except FileExistsError:
                return 'duplicate'
        with ThreadPoolExecutor(6) as pool:
            result=list(pool.map(attempt,range(10)))
        self.assertEqual(result.count(0),1)
        self.assertEqual(result.count('duplicate'),9)
        with self.assertRaises(PermissionError):
            execute(db,key,str(uuid4()),'test',lambda n:self.p)
        with self.assertRaises(PermissionError):
            execute(db,'other',str(uuid4()),'test',lambda n:self.p)
        self.assertNotIn(key.encode(),db.read_bytes())
