"""In-memory synthetic ZIP/schema tests; no database, extraction or model load."""
import hashlib
import importlib
import io
import json
import unittest
import zipfile

from src.services.model_features import FEATURES,DTYPES

try:
    verifier=importlib.import_module('scripts.verify_lightgbm_colab')
except ModuleNotFoundError:
    verifier=None


def payload():
    return dict(columns=list(FEATURES),dtypes=DTYPES,index=[0],index_is_excel_row=False,
                features=[[12,1200,1.25,120,10.0,10.0]],labels=[1])


def bundle(*,name='train.json',corrupt=False,duplicate_key=False):
    files={n:json.dumps(payload()).encode() for n in ('train.json','test.json')}
    files['parity_examples.json']=b'[]'
    manifest=dict(model_sha256='a'*64,files_sha256={n:hashlib.sha256(b).hexdigest() for n,b in files.items()})
    if corrupt:files['train.json']+=b' '
    files['manifest.json']=json.dumps(manifest).encode()
    if duplicate_key:files['manifest.json']=b'{"model_sha256":"x","model_sha256":"y"}'
    content=io.BytesIO()
    with zipfile.ZipFile(content,'w',compression=zipfile.ZIP_DEFLATED) as archive:
        for member,data in files.items():archive.writestr(name if member=='train.json' else member,data)
    return content.getvalue()


class BundleVerificationTests(unittest.TestCase):
    def setUp(self):self.assertIsNotNone(verifier,'Safe evidence verifier is not implemented')

    def test_valid_hashes_read_without_extraction(self):
        result=verifier.read_bundle(bundle(),expected_model_sha='a'*64)
        self.assertEqual(result['data']['train.json']['labels'],[1])

    def test_changed_member_is_rejected(self):
        with self.assertRaises(ValueError):verifier.read_bundle(bundle(corrupt=True),expected_model_sha='a'*64)

    def test_traversal_and_unexpected_names_are_rejected(self):
        for name in ('../train.json','/train.json','folder/train.json','train\\file.json'):
            with self.subTest(name=name),self.assertRaises(ValueError):
                verifier.read_bundle(bundle(name=name),expected_model_sha='a'*64)

    def test_model_binding_and_duplicate_json_keys_are_rejected(self):
        with self.assertRaises(ValueError):verifier.read_bundle(bundle(),expected_model_sha='b'*64)
        with self.assertRaises(ValueError):verifier.read_bundle(bundle(duplicate_key=True),expected_model_sha='a'*64)

    def test_declared_dtype_does_not_silently_truncate_fraction(self):
        meta=dict(features_order=list(FEATURES),feature_dtypes=DTYPES)
        d=payload();d['features'][0][0]=12.5
        with self.assertRaises(ValueError):verifier.frame_from_payload(d,meta)

    def test_wrong_feature_order_null_nonfinite_label_and_index_are_rejected(self):
        meta=dict(features_order=list(FEATURES),feature_dtypes=DTYPES)
        for kind in ('order','null','nonfinite','label','index'):
            d=payload()
            if kind=='order':d['columns']=list(reversed(FEATURES))
            elif kind=='null':d['features'][0][2]=None
            elif kind=='nonfinite':d['features'][0][2]=float('inf')
            elif kind=='label':d['labels']=[2]
            else:d['index']=[]
            with self.subTest(kind=kind),self.assertRaises(ValueError):verifier.frame_from_payload(d,meta)


class OriginalSplitHashTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(hasattr(verifier,'original_split_hash'),'Original CSV protocol is not implemented')

    def frames(self):
        import pandas as pd
        x=pd.DataFrame([[12,1200,1.25,120,10,10],[3,900,.015,90,10,30]],
                       columns=FEATURES,index=[9,2]).astype(DTYPES)
        return x,pd.Series([1,0],index=[9,2],dtype='int64')

    def test_exact_csv_protocol_and_input_not_mutated(self):
        x,y=self.frames();before=x.copy(deep=True)
        expected=(b',bi_jangka_waktu,jml_pinjaman,bi_margin,durasi_kontrak_hari,'
                  b'nilai_pinjaman_per_hari_kontrak,hari_per_unit_tenor,target_terlambat\n'
                  b'9,12,1200,1.25,120,10,10,1\n'
                  b'2,3,900,0.014999999999999999,90,10,30,0\n')
        self.assertEqual(verifier.original_split_hash(x,y),hashlib.sha256(expected).hexdigest())
        self.assertTrue(x.equals(before))
        self.assertEqual(list(x.index),[9,2])
        self.assertEqual(list(x.columns),list(FEATURES))

    def test_row_order_index_label_and_float_bits_affect_hash(self):
        import numpy as np
        x,y=self.frames();original=verifier.original_split_hash(x,y)
        self.assertNotEqual(original,verifier.original_split_hash(x.iloc[::-1],y.iloc[::-1]))
        self.assertNotEqual(original,verifier.original_split_hash(x.reset_index(drop=True),y.reset_index(drop=True)))
        self.assertNotEqual(original,verifier.original_split_hash(x,1-y))
        changed=x.copy();changed.loc[2,'bi_margin']=np.nextafter(changed.loc[2,'bi_margin'],np.inf)
        self.assertNotEqual(original,verifier.original_split_hash(changed,y))

    def test_misaligned_labels_and_wrong_dtype_are_rejected(self):
        x,y=self.frames()
        with self.assertRaises(ValueError):verifier.original_split_hash(x,y.iloc[::-1])
        wrong=x.copy();wrong['jml_pinjaman']=wrong['jml_pinjaman'].astype('float64')
        with self.assertRaises(ValueError):verifier.original_split_hash(wrong,y)

    def test_independent_comparison_rejects_changed_data_despite_manifest_flag(self):
        x,y=self.frames();expected=verifier.original_split_hash(x,y)
        recorded=dict(declared=expected,observed=expected,verified=True)
        result=verifier.verify_original_hash(x,y,expected,recorded)
        self.assertTrue(result['independently_recomputed'])
        with self.assertRaises(ValueError):verifier.verify_original_hash(x,1-y,expected,recorded)


if __name__=='__main__':unittest.main(verbosity=2)
