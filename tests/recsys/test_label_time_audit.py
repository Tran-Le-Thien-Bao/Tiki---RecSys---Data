"""Dữ liệu giả hoàn toàn trong bộ nhớ."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from scripts import label_time_audit as e1

try:
    import pyarrow  # noqa: F401
    HAVE_PYARROW = True
except ImportError:
    HAVE_PYARROW = False


def _cutoff(iso, t=100):
    prep = {"cutoffs": {"t_val": t, "t_val_iso": iso}}
    with patch.object(Path, "read_text", return_value=json.dumps(prep)):
        return e1.cutoff(Path("fake.json"))


class TestAudit(unittest.TestCase):
    def test_csv_and_cli(self):
        for sep in [",", ";"]:
            with self.subTest(sep=sep):
                source = (
                    "review_id,dau_hieu,nhan,ignored\n"
                    "001,promo,0,secret\n002,promo,1,secret\n003,promo,1.0,secret\n"
                    "001,burst, ,secret\n001,dup_content,NA,secret\n001,other,1,secret\n"
                ).replace(",", sep).encode("utf-8-sig")
                reviews = pd.DataFrame(dict(review_id=["001", "002", "003"],
                                            created_at=[99, 100, 101]))
                prep = '{"cutoffs":{"t_val":100,"t_val_iso":"1970-01-01 00:01:40 UTC"}}'
                output = io.StringIO()
                with (patch.object(Path, "is_file", return_value=True),
                      patch.object(Path, "read_text", return_value=prep),
                      patch.object(Path, "open", side_effect=lambda *a, **kw:
                                   io.TextIOWrapper(io.BytesIO(source), encoding=kw["encoding"])),
                      patch.object(pd, "read_csv", wraps=pd.read_csv) as csv_read,
                      patch.object(pd, "read_parquet", return_value=reviews) as parquet,
                      redirect_stdout(output)):
                    self.assertEqual(e1.main(["--labels", "fake.csv", "--reviews", "fake.pq",
                                              "--prep", "fake.json"]), 0)
                self.assertEqual(csv_read.call_args.kwargs["usecols"], e1.FIELDS)
                self.assertEqual(parquet.call_args.kwargs["columns"], ["review_id", "created_at"])
                for value in ["secret", "001", "other"]:
                    self.assertNotIn(value, output.getvalue())
                result = json.loads(output.getvalue())
                self.assertEqual(result["outside"], 1)
                flags = result["flags"]
                promo = flags["promo"]
                self.assertEqual((promo["valid_before"], promo["valid_from_cutoff"]), (1, 2))
                self.assertEqual(promo["ratio"], 2 / 3)
                self.assertEqual(flags["burst"]["blank"], 1)
                self.assertEqual(flags["burst"]["ratio"], "N/A")
                self.assertEqual(flags["dup_content"]["invalid"], 1)

    def test_duplicates_and_unknown(self):
        rows = pd.DataFrame(dict(review_id=["a", "a", "b", "c", "", "d", "e"],
                                 dau_hieu="burst", nhan=["0", "1", "1", "0", "1", "1", "1"]))
        times = pd.DataFrame(dict(review_id=["a", "a", "b", "b", "c", "", "e", "e"],
                                  created_at=[99, 99, 99, 101, "bad", 100, 99, None]))
        result = e1.audit(rows, times, 100)
        self.assertEqual((result["source"], result["joined"]), (7, 7))
        group = result["flags"]["burst"]
        self.assertEqual(group["reasons"], dict(missing_id=1, unmatched=1,
                                                conflicting_time=1, invalid_time=2))
        self.assertEqual(group["valid_unknown"], 5)
        self.assertEqual(group["before"], 2)
        self.assertEqual(group["duplicate_keys"], 1)
        self.assertEqual(group["conflicting_labels"], 1)
        self.assertTrue(group["suspended"])
        self.assertFalse(result["flags"]["promo"]["suspended"])

    def test_conflict_0_with_2_is_not_conflict(self):
        rows = pd.DataFrame(dict(dau_hieu="promo", review_id="k", nhan=["0", "2"]))
        times = pd.DataFrame(dict(review_id=["k"], created_at=[99]))
        group = e1.audit(rows, times, 100)["flags"]["promo"]
        self.assertEqual((group["valid"], group["invalid"]), (1, 1))
        self.assertEqual(group["valid_before"], 1)
        self.assertEqual(group["duplicate_keys"], 1)
        self.assertEqual(group["conflicting_labels"], 0)
        self.assertFalse(group["suspended"])

    def test_conflict_0_with_1_suspends_only_that_flag(self):
        rows = pd.DataFrame(dict(dau_hieu=["promo", "promo", "burst"],
                                 review_id=["k", "k", "k"], nhan=["0", "1", "0"]))
        times = pd.DataFrame(dict(review_id=["k"], created_at=[99]))
        flags = e1.audit(rows, times, 100)["flags"]
        promo = flags["promo"]
        self.assertEqual((promo["valid"], promo["valid_before"]), (2, 2))
        self.assertEqual(promo["conflicting_labels"], 1)
        self.assertTrue(promo["suspended"])
        self.assertEqual(flags["burst"]["conflicting_labels"], 0)
        self.assertFalse(flags["burst"]["suspended"])

    def test_conflict_ignores_blank_invalid_duplicates_missing_id_and_other_flags(self):
        rows = pd.DataFrame(dict(
            dau_hieu=["promo"] * 8 + ["burst", "dup_content", "dup_content"],
            review_id=["r1", "r1", "r2", "r2", "r3", "r3", "", "",
                       "r1", "r4", "r4"],
            nhan=["0", " ", "2", "3", "1", "1.0", "0", "1", "1", "0", "2"],
        ))
        times = pd.DataFrame(dict(review_id=["r1", "r2", "r3", "r4"],
                                  created_at=[99, 99, 99, 99]))
        flags = e1.audit(rows, times, 100)["flags"]
        promo = flags["promo"]
        self.assertEqual((promo["valid"], promo["blank"], promo["invalid"]), (5, 1, 2))
        self.assertEqual(promo["reasons"]["missing_id"], 2)
        self.assertEqual(promo["duplicate_keys"], 3)
        self.assertEqual(promo["conflicting_labels"], 0)
        self.assertFalse(promo["suspended"])
        self.assertEqual(flags["burst"]["conflicting_labels"], 0)
        self.assertFalse(flags["burst"]["suspended"])
        self.assertEqual((flags["dup_content"]["valid"], flags["dup_content"]["invalid"]), (1, 1))
        self.assertFalse(flags["dup_content"]["suspended"])

    def test_ids_preserve_leading_zeros_and_reject_float(self):
        values = e1.ids(pd.Series(["001", " 1 ", "", None], dtype="object"))
        self.assertEqual(values.iloc[0], "001")
        self.assertEqual(values.iloc[1], "1")
        self.assertTrue(pd.isna(values.iloc[2]))
        self.assertTrue(pd.isna(values.iloc[3]))
        self.assertEqual(e1.ids(pd.Series([1, 2], dtype="int64")).tolist(), ["1", "2"])
        for bad in [pd.Series([1.0, 2.0]), pd.Series([True, False]),
                    pd.Series(["001", 1.0], dtype="object")]:
            with self.subTest(dtype=bad.dtype, values=bad.tolist()):
                with self.assertRaises(ValueError):
                    e1.ids(bad)

    def test_id_links_001_to_001_and_keeps_1_distinct(self):
        labels = pd.DataFrame(dict(dau_hieu=["promo", "promo"],
                                   review_id=["001", "1"], nhan=["0", "1"]))
        reviews = pd.DataFrame(dict(review_id=["001", "1"], created_at=[99, 101]))
        group = e1.audit(labels, reviews, 100)["flags"]["promo"]
        self.assertEqual((group["valid_before"], group["valid_from_cutoff"]), (1, 1))
        self.assertEqual(group["valid"], 2)
        self.assertEqual(group["duplicate_keys"], 0)
        self.assertEqual(group["conflicting_labels"], 0)
        self.assertEqual(group["reasons"], dict(missing_id=0, unmatched=0,
                                                invalid_time=0, conflicting_time=0))

    def test_id_unmatched_missing_key_and_no_leak(self):
        labels = pd.DataFrame(dict(dau_hieu="burst", review_id=["001", "", "1"],
                                   nhan=["1", "1", "0"]))
        reviews = pd.DataFrame(dict(review_id=["1"], created_at=[101]))
        result = e1.audit(labels, reviews, 100)
        group = result["flags"]["burst"]
        self.assertEqual(group["reasons"]["unmatched"], 1)
        self.assertEqual(group["reasons"]["missing_id"], 1)
        self.assertEqual(group["valid_from_cutoff"], 1)
        self.assertEqual(group["valid_unknown"], 2)
        self.assertNotIn("001", json.dumps(result, ensure_ascii=False))

    def test_read_labels_preserves_string_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "labels.csv"
            path.write_text(
                "dau_hieu;review_id;nhan;ghi_chu\n"
                "promo;001;0;secret\npromo;1;1;secret\n",
                encoding="utf-8-sig",
            )
            frame = e1.read_labels(path)
            self.assertEqual(frame["review_id"].tolist(), ["001", "1"])
            self.assertEqual(frame["nhan"].tolist(), ["0", "1"])

    def test_missing(self):
        output = io.StringIO()
        with patch.object(Path, "is_file", return_value=False), redirect_stdout(output):
            self.assertEqual(e1.main([]), 2)
        self.assertIn("CHỜ DỮ LIỆU", output.getvalue())

    def test_units_and_iso(self):
        with self.assertRaises(ValueError):
            e1.lookup(pd.DataFrame(dict(review_id=["a"], created_at=[1700000000000])), 100)
        with patch.object(Path, "read_text", return_value='{"cutoffs":{"t_val":1,"t_val_iso":"bad"}}'):
            with self.assertRaises(ValueError):
                e1.cutoff(Path("fake"))

    def test_cutoff_iso_equivalent_times(self):
        for iso in [
            "1970-01-01 00:01:40 UTC",
            "1970-01-01T00:01:40Z",
            "1970-01-01T07:01:40+07:00",
            "1970-01-01T00:01:40+00:00",
            "1969-12-31T19:01:40-05:00",
        ]:
            with self.subTest(iso=iso):
                self.assertEqual(_cutoff(iso), 100)

    def test_cutoff_rejects_wrong_naive_and_invalid_iso(self):
        bad = [
            "1970-01-01 00:01:41 UTC",
            "1970-01-01T00:01:41Z",
            "1970-01-01T07:01:41+07:00",
            "1970-01-01T00:01:40+07:00",
            "1970-01-01 00:01:40",
            "1970-01-01T00:01:40",
            "1970-02-30T00:00:00Z",
            "bad",
            "",
            "1970-01-01T00:01:40Zjunk",
            None,
            100,
        ]
        for iso in bad:
            with self.subTest(iso=iso):
                with self.assertRaises(ValueError):
                    _cutoff(iso)

    def test_cutoff_rejects_invalid_t_val(self):
        for t in [True, 100.0, 0, -1, 10**10, "100"]:
            with self.subTest(t=t):
                with self.assertRaises(ValueError):
                    _cutoff("1970-01-01T00:01:40Z", t=t)

    @unittest.skipUnless(HAVE_PYARROW, "thiếu pyarrow nên bỏ qua kiểm thử đầu cuối Parquet")
    def test_end_to_end_csv_parquet_prep_in_tempdir(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            labels_path = root / "labels.csv"
            reviews_path = root / "reviews_clean.parquet"
            prep_path = root / "prep_summary.json"
            labels_path.write_text(
                "dau_hieu,review_id,nhan,ghi_chu\n"
                "promo,001,0,SECRET_A\n"
                "promo,002,1,SECRET_B\n"
                "promo,003,2,SECRET_C\n"
                "promo,1,1,SECRET_D\n"
                "burst,001,1,SECRET_E\n"
                "burst,002, ,SECRET_F\n"
                "dup_content,1,1,SECRET_G\n",
                encoding="utf-8-sig",
            )
            pd.DataFrame(dict(
                review_id=["001", "002", "003", "1"],
                created_at=[99, 100, 101, 101],
                content=["SECRET_A", "SECRET_B", "SECRET_C", "SECRET_D"],
            )).to_parquet(reviews_path, index=False)
            prep_path.write_text(json.dumps({"cutoffs": {
                "t_val": 100, "t_val_iso": "1970-01-01T00:01:40Z"}}), encoding="utf-8")
            output = io.StringIO()
            with redirect_stdout(output):
                code = e1.main(["--labels", str(labels_path), "--reviews", str(reviews_path),
                                "--prep", str(prep_path)])
            self.assertEqual(code, 0)
            text = output.getvalue()
            result = json.loads(text)
            self.assertEqual((result["source"], result["joined"], result["outside"]), (7, 7, 0))
            promo = result["flags"]["promo"]
            self.assertEqual(promo["reasons"], dict(missing_id=0, unmatched=0,
                                                    invalid_time=0, conflicting_time=0))
            self.assertEqual((promo["before"], promo["from_cutoff"], promo["unknown"]), (1, 3, 0))
            self.assertEqual((promo["valid"], promo["blank"], promo["invalid"]), (3, 0, 1))
            self.assertEqual((promo["valid_before"], promo["valid_from_cutoff"]), (1, 2))
            self.assertEqual(promo["ratio"], 2 / 3)
            self.assertFalse(promo["suspended"])
            burst = result["flags"]["burst"]
            self.assertEqual((burst["valid"], burst["blank"]), (1, 1))
            self.assertEqual((burst["valid_before"], burst["valid_from_cutoff"]), (1, 0))
            self.assertEqual(result["flags"]["dup_content"]["valid_from_cutoff"], 1)
            for secret in ("SECRET", "ghi_chu", "001", "002"):
                self.assertNotIn(secret, text)
