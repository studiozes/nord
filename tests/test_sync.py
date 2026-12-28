import importlib.util
import pathlib
import unittest

spec=importlib.util.spec_from_file_location('sync', pathlib.Path(__file__).resolve().parents[1]/'scripts'/'sync-polarsteps.py')
sync=importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)

def step(order, date, name, nights=1):
    return {'order':order,'uuid':str(order),'name':name,'start_time':date+'T12:00:00+01:00',
            'timezone_id':'Europe/Oslo','night_count':nights,
            'location':{'lat':60+order,'lon':10+order,'country_code':'NO'}}

def trip(steps):
    return {'id':30116417,'planned_steps_visible':True,'timezone_id':'Europe/Oslo','planned_steps':steps}

class SyncTest(unittest.TestCase):
    def test_sparse_plan(self):
        rows=sync.convert(trip([step(1,'2027-01-21','Alvdal'),step(2,'2027-01-24','Mo i Rana')]))
        self.assertEqual([r['date'] for r in rows],['2027-01-21','2027-01-22','2027-01-23','2027-01-24'])
        self.assertTrue(rows[1]['unplanned'] and rows[2]['unplanned'])
        self.assertEqual(rows[1]['place'],'Alvdal')
        self.assertEqual(rows[1]['steps'],[])
        self.assertNotIn('ferry',rows[1])
        self.assertTrue(rows[-1]['fromUncertain'])
        self.assertEqual(rows[-1]['place'],'Mo i Rana')
    def test_multi_night(self):
        rows=sync.convert(trip([step(1,'2027-01-21','Reine',2),step(2,'2027-01-23','Tromsø')]))
        self.assertEqual([r['place'] for r in rows],['Reine','Reine','Tromsø'])
        self.assertFalse(any(r.get('unplanned') for r in rows))
    def test_ferry_only_on_departure_day(self):
        data=trip([step(1,'2027-01-21','Kiel',2),step(2,'2027-01-23','Gothenburg')])
        data['route_segments']=[{'start_object_uuid':'1','end_object_uuid':'2','transport_mode':'sail'}]
        rows=sync.convert(data)
        self.assertNotIn('ferry',rows[0])
        self.assertEqual(rows[1]['ferry'],'stena')
        self.assertEqual(rows[2]['from'],'Göteborg')
    def test_bad_source_rejected(self):
        data=trip([step(1,'2027-01-21','Alvdal'),step(2,'2027-01-22','Mo i Rana')])
        data['planned_steps_visible']=False
        with self.assertRaises(ValueError): sync.convert(data)

if __name__=='__main__': unittest.main()
