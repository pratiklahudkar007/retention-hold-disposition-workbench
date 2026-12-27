import unittest,json,csv,io
from fastapi.testclient import TestClient
from lifecycle import *
from app import app
def rec(i,expiry=AS_OF-timedelta(days=1),owner='Risk',deps=()):
    return Record(i,'Invoice evidence',owner,AS_OF-timedelta(days=100),expiry,1,('primary',),deps)
class Logic(unittest.TestCase):
    def test_fixture(self):self.assertEqual(len(RECORDS),720);self.assertEqual(len({r.id for r in RECORDS}),720);self.assertEqual(len(HOLDS),70)
    def test_due(self):self.assertEqual(evaluate([rec('a',AS_OF)],[],AS_OF)[0]['disposition'],'REVIEW_CANDIDATE')
    def test_unknown_owner(self):self.assertIn('OWNER_MISSING',evaluate([rec('a',owner=None)],[],AS_OF)[0]['reasons'])
    def test_unknown_retention(self):self.assertIn('UNKNOWN_RETENTION',evaluate([rec('a',expiry=None)],[],AS_OF)[0]['reasons'])
    def test_future_hold(self):
        r=rec('a');h=Hold('h','a',AS_OF+timedelta(days=1),None,'mock');self.assertEqual(evaluate([r],[h],AS_OF)[0]['disposition'],'REVIEW_CANDIDATE')
    def test_release(self):
        r=rec('a');h=Hold('h','a',AS_OF-timedelta(days=5),AS_OF,'mock');self.assertEqual(evaluate([r],[h],AS_OF)[0]['disposition'],'REVIEW_CANDIDATE')
    def test_active(self):
        r=rec('a');h=Hold('h','a',AS_OF,None,'mock');self.assertIn('ACTIVE_HOLD',evaluate([r],[h],AS_OF)[0]['reasons'])
    def test_path(self):
        rs=[rec('a',deps=('b',),expiry=AS_OF+timedelta(days=1)),rec('b',deps=('c',)),rec('c')]
        a,b,c=evaluate(rs,[],AS_OF);self.assertEqual(c['preservation_path'],['a','b','c']);self.assertEqual(b['disposition'],'PRESERVE')
    def test_cycle(self):
        rs=[rec('a',deps=('b',),owner=None),rec('b',deps=('a',))];self.assertEqual(evaluate(rs,[],AS_OF)[1]['disposition'],'PRESERVE')
    def test_incomplete(self):
        for rs,hs in [([rec('a',deps=('b',))],[]),([rec('a'),rec('a')],[]),([rec('a')],[Hold('h','b',AS_OF,None,'mock')])]:
            with self.assertRaises(ValueError):evaluate(rs,hs,AS_OF)
    def test_no_preserved_dependencies_eligible(self):
        by={r['id']:r for r in snapshot(AS_OF)}
        for r in by.values():
            if r['disposition']=='PRESERVE':
                self.assertTrue(all(by[k]['disposition']=='PRESERVE' for k in r['dependencies']))
    def test_benchmark(self):
        b=benchmark();self.assertEqual(b['baseline']['eligible'],332);self.assertEqual(b['baseline']['comparison']['date_only']['policy_conflicts'],148)
        with open('benchmark_results.json') as f:self.assertEqual(json.load(f),b)
class API(unittest.TestCase):
    def setUp(self):self.c=TestClient(app)
    def test_assets(self):
        for u in ['/','/style.css','/ui.js']:self.assertEqual(self.c.get(u).status_code,200)
    def test_filter(self):
        r=self.c.get('/api/records?status=PRESERVE&limit=5').json();self.assertEqual(r['total'],388);self.assertEqual(len(r['rows']),5);self.assertTrue(all(x['disposition']=='PRESERVE' for x in r['rows']))
    def test_invalid(self):
        for u in ['/api/summary?as_of=2025-01-01','/api/records?limit=999','/api/records?status=DELETE']:
            self.assertEqual(self.c.get(u).status_code,422)
    def test_details(self):self.assertEqual(self.c.get('/api/records/R-0001').status_code,200);self.assertEqual(self.c.get('/api/records/bad').status_code,404)
    def test_export(self):
        rows=list(csv.DictReader(io.StringIO(self.c.get('/api/export?status=REVIEW_CANDIDATE').text)))
        self.assertEqual(len(rows),332);self.assertTrue(all(x['disposition']=='REVIEW_CANDIDATE' for x in rows))
    def test_future(self):self.assertEqual(self.c.get('/api/summary?as_of=2027-06-25').json()['eligible'],399)
    def test_no_delete(self):self.assertEqual(self.c.delete('/api/records/R-0001').status_code,405)
if __name__=='__main__':unittest.main()
