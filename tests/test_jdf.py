"""Synthetic JDF decoder tests with known storage, gain and scan metadata."""
import tempfile,unittest,hashlib,struct
from pathlib import Path
import numpy as np
from jdf_fixture import encode_1d
from nsl.jeol import read_jdf

class JDFTests(unittest.TestCase):
    def test_endianness_precision_sign_and_no_gain_division(self):
        fid=np.array([1+2j,3-4j,-2+.5j,0+1j])
        for little in (True,False):
            for dtype in (0,1):
                params=dict(x_sweep=1200.,x_freq=600e6,x_offset=4.5,digital_filter='FALSE',recvr_gain=36.,scans=32.)
                blob=encode_1d(fid,params,little=little,dtype_code=dtype)
                with tempfile.TemporaryDirectory() as td:
                    path=Path(td)/'sample.jdf';path.write_bytes(blob);raw=read_jdf(path)
                    np.testing.assert_equal(raw.fid[0],fid);self.assertEqual(raw.metadata['parameters']['recvr_gain']['value'],36)
                    self.assertFalse(raw.fid.flags.writeable);self.assertEqual(path.read_bytes(),blob);self.assertEqual(raw.metadata['source_sha256'],hashlib.sha256(blob).hexdigest())
    def test_corruption_and_unsupported_dimension(self):
        for change in ('dimension','truncation','magic'):
            blob=bytearray(encode_1d(np.ones(32,complex)))
            if change=='dimension':blob[12]=2
            elif change=='magic':blob[0]=0
            else:blob=blob[:-1]
            with tempfile.TemporaryDirectory() as td:
                path=Path(td)/'bad.jdf';path.write_bytes(blob)
                with self.assertRaises(ValueError):read_jdf(path)

if __name__=='__main__':unittest.main()
