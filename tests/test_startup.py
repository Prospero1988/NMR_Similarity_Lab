import tempfile,json,unittest,shutil
from pathlib import Path
from nsl.startup import application_settings,packaged_default_project,startup_project,remember_project

class StartupTests(unittest.TestCase):
    def make_package(self,root):
        root.mkdir();(root/'projects').mkdir();p=root/'projects/example.nsl';p.write_bytes(b'fixture')
        (root/'deployment.json').write_text(json.dumps({'default_project':'projects/example.nsl'}),encoding='utf-8');return p
    def test_default_and_settings_follow_relocated_package(self):
        with tempfile.TemporaryDirectory() as td:
            a=Path(td)/'first';p=self.make_package(a);settings=application_settings(a)
            remember_project(settings,p,a);self.assertEqual(settings.value('last_project'),'projects/example.nsl')
            b=Path(td)/'przeniesiony folder';shutil.copytree(a,b)
            # Windows CI may supply an 8.3 TEMP path; startup returns its canonical path.
            self.assertEqual(startup_project(application_settings(b),b),(b/'projects/example.nsl').resolve())
            self.assertEqual(packaged_default_project(b),(b/'projects/example.nsl').resolve())
    def test_old_absolute_installation_does_not_override_bundled_project(self):
        with tempfile.TemporaryDirectory() as td:
            a=Path(td)/'first';old=self.make_package(a);b=Path(td)/'second';new=self.make_package(b)
            settings=application_settings(b);settings.setValue('last_project',str(old));settings.sync()
            self.assertEqual(startup_project(settings,b),new.resolve())
    def test_invalid_default_path_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/'deployment.json').write_text(json.dumps({'default_project':'../outside.nsl'}),encoding='utf-8')
            with self.assertRaises(ValueError):packaged_default_project(root)

if __name__=='__main__':unittest.main()
