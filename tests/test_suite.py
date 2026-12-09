import io, unittest
import numpy as np
from scipy.io import wavfile
from fastapi.testclient import TestClient
from voiceadapt.core import decode,features,evaluate
from pupilsense.core import process
from demo import voice_demo,pupil_demo
from app import app
class Suite(unittest.TestCase):
    def test_unsigned_pcm_silence(self):
        b=io.BytesIO(); wavfile.write(b,16000,np.full(16000,128,dtype=np.uint8)); x,_=decode(b.getvalue()); self.assertTrue(np.all(x==0))
    def test_coach_example(self):
        c=TestClient(app); c.post('/demo'); c.post('/train')
        try:
            clip=c.get('/example.wav'); self.assertEqual(clip.status_code,200)
            result=c.post('/analyze',files={'file':('clip.wav',clip.content)}).json()
            self.assertEqual(result['prediction']['label'],'synthetic A')
        finally: c.delete('/all')
    def test_audio(self):
        b=io.BytesIO();t=np.arange(32000)/16000;wavfile.write(b,16000,(10000*np.sin(2*np.pi*150*t)).astype(np.int16))
        x,s=decode(b.getvalue());v,q=features(x,s);self.assertTrue(np.isfinite(v).all());self.assertEqual(q['duration'],2)
        with self.assertRaises(ValueError):features(np.zeros(16000))
    def test_grouped_eval(self):
        result=evaluate(voice_demo(),'svm');self.assertEqual(result['sessions'],5);self.assertEqual(sum(map(sum,result['confusion'])),30)
    def test_gaps(self):
        df=process(pupil_demo());self.assertFalse(df.left_clean.iloc[207:210].isna().any());self.assertTrue(df.left_clean.iloc[650:660].isna().all())
    def test_invalid_inputs(self):
        c=TestClient(app)
        self.assertEqual(c.post('/practice',json={'duration':-1}).status_code,400)
        self.assertEqual(c.post('/pupil',data={'margin':-1}).status_code,400)
        self.assertEqual(c.post('/enroll',data={'label':' ','session':'x'},files={'file':('bad.wav',b'bad')}).status_code,400)
        self.assertEqual(c.post('/analyze',files={'file':('bad.wav',b'bad')}).status_code,400)
    def test_endpoints(self):
        c=TestClient(app);self.assertEqual(c.get('/').status_code,200);self.assertEqual(c.post('/demo').json()['samples'],30);self.assertEqual(c.post('/train').status_code,200);self.assertEqual(c.post('/evaluate').status_code,200);self.assertTrue(c.post('/pupil').json()['synthetic']);c.delete('/all')
if __name__=='__main__':unittest.main()
