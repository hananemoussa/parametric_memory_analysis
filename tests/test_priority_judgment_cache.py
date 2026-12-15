import asyncio,json,multiprocessing,sys,tempfile,time,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from priority_judgment_cache import cached_judgment

def process_request(directory):
 async def producer():
  with (Path(directory)/'producer_calls').open('a') as f:f.write('called\n')
  await asyncio.sleep(.15)
  return {'request_hash':'request','usage':time.time_ns(),'parsed':{'correct':True}}
 return asyncio.run(cached_judgment(directory,'same','request',producer))

class JudgmentCacheTests(unittest.TestCase):
 def test_duplicate_async_requests_compute_once_and_reuse_original_metadata(self):
  with tempfile.TemporaryDirectory() as directory:
   async def run():
    calls=[]
    async def producer():
     calls.append(1);await asyncio.sleep(.05);return {'request_hash':'request','usage':len(calls),'parsed':{'correct':True}}
    results=await asyncio.gather(*(cached_judgment(directory,'same','request',producer) for _ in range(16)))
    self.assertEqual(len(calls),1);self.assertTrue(all(r==results[0] for r in results))
   asyncio.run(run())
 def test_independent_processes_do_not_race(self):
  with tempfile.TemporaryDirectory() as directory:
   with multiprocessing.get_context('fork').Pool(4) as pool:results=pool.map(process_request,[directory]*4)
   self.assertEqual((Path(directory)/'producer_calls').read_text().splitlines(),['called']);self.assertTrue(all(r==results[0] for r in results))
 def test_failed_request_leaves_no_partial_record(self):
  with tempfile.TemporaryDirectory() as directory:
   async def run():
    async def fail():raise ValueError('test failure')
    with self.assertRaises(ValueError):await cached_judgment(directory,'same','request',fail)
    self.assertFalse((Path(directory)/'same.json').exists())
    async def succeed():return {'request_hash':'request','parsed':{'correct':True}}
    self.assertTrue((await cached_judgment(directory,'same','request',succeed))['parsed']['correct'])
   asyncio.run(run())
