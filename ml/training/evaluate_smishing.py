"""Offline evaluation of the pinned CC BY 4.0 Mendeley dataset, DOI 10.17632/f45bkkt8pr.1."""

import argparse
import csv
import hashlib
import io
import json
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

from train import train

ARCHIVE_HASH = "9bbf3188fdad81495d8e82825648b9b63b53fc86841a3d26c02629990b233cc3"
SOURCE = {
    "source": "https://doi.org/10.17632/f45bkkt8pr.1",
    "attribution": "Mishra and Soni, SMS Phishing Dataset for Machine Learning and Pattern Recognition, Mendeley Data, v1 (2022)",
    "license": "CC BY 4.0 https://creativecommons.org/licenses/by/4.0/",
    "label_definition": "0=ham, 1=smishing. Exclude generic spam. Case-fold labels.",
    "archive_sha256": ARCHIVE_HASH,
}


def evaluate(archive):
    with archive.open("rb") as stream:
        data = stream.read(500001)
    if hashlib.sha256(data).hexdigest() != ARCHIVE_HASH:
        raise ValueError("Expected the published Dataset_5971.zip version 1")
    with zipfile.ZipFile(io.BytesIO(data)) as source:
        raw = source.read("Dataset_5971.csv").decode("utf-8-sig")
    counts = Counter()
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        dataset = root / "sms.csv"
        provenance = root / "source.json"
        provenance.write_text(json.dumps(SOURCE), encoding="utf-8")
        with dataset.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["text", "label"])
            for row in csv.DictReader(io.StringIO(raw)):
                label = row["LABEL"].strip().casefold()
                counts[label] += 1
                if label != "spam":
                    writer.writerow([row["TEXT"], {"ham": 0, "smishing": 1}[label]])
        if counts != {"ham": 4844, "spam": 489, "smishing": 638}:
            raise ValueError("Unexpected source class counts")
        report = train(
            dataset,
            root / "candidate.joblib",
            provenance,
            version="sms-phishing-eval-1",
        )
        report["source_counts"] = dict(counts)
        report["limitations"].append(
            "Single-source random split. Collection artifacts may predict labels. "
            "No independent campaign, geography or temporal holdout. Candidate discarded."
        )
        return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    print(json.dumps(evaluate(parser.parse_args().archive), indent=2))
