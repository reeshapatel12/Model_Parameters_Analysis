# Curated BioModels unit configuration

[`default_units.json`](default_units.json) is written by [`curated_biomodels/analyze_units.py`](../../../curated_biomodels/analyze_units.py). It maps each supported physical dimension to a selected default unit based on the curated parameter inventory. The associated unit counts and modal-unit table are documented in [`../statistics/README.md`](../statistics/README.md). The current parameter normalizer reads this configuration, but presently marks conversion as not attempted.
