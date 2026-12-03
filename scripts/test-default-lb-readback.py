"""Negative controls for the read-only effective-setting probe."""
import importlib.util,copy,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('lbprobe',Path(__file__).with_name('verify-default-lb.py'))
owner=importlib.util.module_from_spec(spec);spec.loader.exec_module(owner)
CREATE='ghcr.io/pasturestack/load-balancer-service:v0.9.35'
UPDATE='ghcr.io/pasturestack/load-balancer-service:v0.9.38'
class Readback(unittest.TestCase):
    def fixture(self):return {key:{'id':key,'activeValue':value,'inDb':False} for key,value in [('lb.instance.image',CREATE),('lb.instance.image.upgrade',UPDATE)]}
    def test_old_creation_default_is_not_an_upgrade_recommendation(self):
        rows=self.fixture();calls=[]
        def reader(path):calls.append(path);return 200,rows[path.rsplit('/',1)[1]]
        result=owner.verify(reader,CREATE,UPDATE);self.assertEqual(len(calls),2);self.assertEqual(result['status'],'LB_PUBLIC_DEFAULTS_OK')
    def test_wrong_active_value_cannot_hide_behind_expected_value(self):
        for key in self.fixture():
            rows=self.fixture();rows[key].update(value=rows[key]['activeValue'],activeValue=CREATE if key.endswith('upgrade') else UPDATE)
            with self.assertRaisesRegex(ValueError,'LbEffectiveSettingMismatch'):
                owner.verify(lambda path:(200,rows[path.rsplit('/',1)[1]]),CREATE,UPDATE)
    def test_missing_wrong_id_html_or_wrong_http_status_fail(self):
        for status,body in ((404,{}),(200,{}),(200,'<html>'),(200,{'id':'another','activeValue':CREATE})):
            with self.assertRaisesRegex(ValueError,'LbSettingReadbackFailed'):
                owner.verify(lambda path:(status,copy.deepcopy(body)),CREATE,UPDATE)
    def test_probe_and_workflow_keep_creation_and_recommendation_separate(self):
        root=Path(__file__).resolve().parents[1];workflow=(root/'.github/workflows/publish-current-server.yml').read_text()
        self.assertIn('source/scripts/verify-default-lb.py',workflow)
        for phase in ('before-restart','after-restart'):self.assertIn('lb-defaults-'+phase+'.json',workflow)
        self.assertNotIn('UPDATE setting',(root/'scripts/verify-default-lb.py').read_text())
if __name__=='__main__':unittest.main()
