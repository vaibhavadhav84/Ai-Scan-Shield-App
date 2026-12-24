# SMS phishing experiment · 2026-12-22

The existing TF-IDF and logistic regression pipeline trained a temporary candidate on [Mishra and Soni, Mendeley Data v1 (2022)](https://doi.org/10.17632/f45bkkt8pr.1), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Case-normalized labels yielded 4,844 ham and 638 smishing messages. We excluded all 489 generic spam messages. Template deduplication left 5,293 messages. The stratified split used seed 42 and assigned 3,705 examples to training, 794 to validation and 794 to testing.

| Actual label | Predicted ham | Predicted smishing |
|---|---:|---:|
| Ham | 723 | 2 |
| Smishing | 2 | 67 |

Precision, recall and F1 each reached 0.971 on this test split. Only 69 positives were tested. Random splitting within one source can reward collection artifacts and related campaign wording. Excluding generic spam leaves an important false-positive case unmeasured. These results apply only to the temporary classifier. The shipped rules engine, combined risk score, existing spam model and other channels were outside this evaluation.

To reproduce, obtain `Dataset_5971.zip` from the linked version and run `python ml/training/evaluate_smishing.py /path/to/Dataset_5971.zip` from the repository root. The script checks the publisher digest, reads only the CSV, discards temporary training files and emits [aggregate results](../ml/evaluation/smishing-report.json). No candidate was enabled. Before deployment, evaluate on independent recent campaigns, representative legitimate and spam traffic, languages and channels. Assess calibration and false-positive costs separately.

# Executed offline baseline evaluation
Executed on 2026-10-10 using Python 3.12.14, scikit-learn 1.6.1.
Dataset: licensed SMS Spam Collection; label 1 means spam, not independently verified fraud.
Source/license: https://archive.ics.uci.edu/dataset/228/sms+spam+collection (CC BY 4.0).
Dataset hash: `e4ff45a2a42d53e0dd0139bef2bb404a88fe897f36a26be27da62255df538494`. Seed 42.
After template deduplication: 5137 examples; split {'train': 3595, 'validation': 771, 'test': 771}.

| Held-out spam metric | Actual value |
|---|---|
| Precision | 0.926316 |
| Recall | 0.946237 |
| F1 | 0.936170 |
| PR-AUC (average precision) | 0.979566 |

Confusion matrix, rows actual ham/spam, columns predicted ham/spam:
`[[671, 7], [5, 88]]`. False positives 7, false negatives 5 on this held-out split.
These values are **SMS spam** evaluation only. They do not establish fraud detection accuracy,
voice/email/URL performance, multilingual performance or protection against current scams.
The model is uncalibrated and disabled by default. Rule risk scores are product heuristics.
Functional training/loading/checksum/version tests passed separately; synthetic tests are not
used to report accuracy. The raw corpus and model artifacts are gitignored; the aggregate
report is in ml/evaluation/baseline-report.json. Representative fraud validation is pending.
