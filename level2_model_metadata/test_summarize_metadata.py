import tempfile
import unittest
from pathlib import Path

import summarize_metadata as metadata


class Level2SummaryTests(unittest.TestCase):
    def test_cellml_publication_year_prefers_structured_source_annotation(self):
        self.assertEqual(
            metadata.cellml_publication_year(
                {"publication_year": "2000"},
                {"publication_year": "2012"},
            ),
            "2012",
        )

    def test_cellml_publication_year_falls_back_to_exposure_citation(self):
        self.assertEqual(
            metadata.cellml_publication_year(
                {"publication_year": "2012"},
                {"publication_year": ""},
            ),
            "2012",
        )

    def test_biomodels_model_year_does_not_fall_back_to_site_submission(self):
        year, basis = metadata.biomodels_model_year({
            "dcterms_created": "",
            "site_submission_date": "2022-05-10T00:00:00Z",
        })

        self.assertEqual(year, "")
        self.assertEqual(basis, "")

    def test_biomodels_model_year_uses_dcterms_created(self):
        year, basis = metadata.biomodels_model_year({
            "dcterms_created": "2005-02-02T14:56:11Z",
            "site_submission_date": "2005-09-13T00:00:00Z",
        })

        self.assertEqual(year, "2005")
        self.assertEqual(basis, "dcterms:created")

    def test_sbml_type_uses_spatial_diffusion_as_pde_evidence(self):
        samples = {
            "ode": (
                '<sbml xmlns="http://www.sbml.org/sbml/level3/version2/core">'
                '<model><listOfReactions><reaction id="r"/></listOfReactions>'
                '</model></sbml>'
            ),
            "pde": (
                '<sbml xmlns="http://www.sbml.org/sbml/level3/version2/core" '
                'xmlns:spatial="http://www.sbml.org/sbml/level3/version1/spatial/version1">'
                '<model><listOfReactions><reaction id="r">'
                '<spatial:diffusionCoefficient spatial:variable="s"/>'
                '</reaction></listOfReactions></model></sbml>'
            ),
        }

        with tempfile.TemporaryDirectory() as directory:
            paths = {}
            for kind, xml in samples.items():
                paths[kind] = Path(directory) / f"{kind}.xml"
                paths[kind].write_text(xml, encoding="utf-8")

            self.assertEqual(metadata.vcell_sbml_type(paths["ode"])[0], "ODE")
            self.assertEqual(metadata.vcell_sbml_type(paths["pde"])[0], "PDE")

    def test_year_stats_exclude_unassessed_models_from_percent_denominators(self):
        base = {
            "database": "VCDB (VCell)",
            "model_year": "2020",
            "model_year_basis": "VCell saved_date (UTC)",
            "has_publication": True,
            "has_author": True,
            "author_list": "Alice; Bob",
            "has_model_annotation_text": True,
            "model_level_annotation_assessed": True,
            "has_model_level_annotation": True,
            "units_assessed": True,
            "has_explicit_units": True,
            "model_type_assessed": True,
            "model_type_class": "ODE",
        }
        unassessed = {
            **base,
            "has_publication": False,
            "has_author": False,
            "author_list": "",
            "has_model_annotation_text": False,
            "model_level_annotation_assessed": False,
            "has_model_level_annotation": False,
            "units_assessed": False,
            "has_explicit_units": "",
            "model_type_assessed": False,
            "model_type_class": "",
        }

        [summary] = metadata.build_vcell_year_summary([base, unassessed])

        self.assertEqual(summary["models"], 2)
        self.assertEqual(summary["unique_authors"], 2)
        self.assertEqual(summary["models_assessed_for_model_level_annotations"], 1)
        self.assertEqual(summary["models_with_model_level_annotations"], 1)
        self.assertEqual(summary["model_level_annotations_pct_of_assessed"], 100)
        self.assertEqual(summary["model_level_annotation_assessment_coverage_pct"], 50)
        self.assertEqual(summary["models_assessed_for_units"], 1)
        self.assertEqual(summary["explicit_units_pct_of_assessed"], 100)
        self.assertEqual(summary["models_assessed_for_type"], 1)
        self.assertEqual(summary["type_assessment_coverage_pct"], 50)

        [annotation_year] = metadata.build_year_summary([base, unassessed])
        self.assertEqual(annotation_year["models"], 2)
        self.assertEqual(annotation_year["models_assessed"], 1)
        self.assertEqual(annotation_year["annotated_pct"], 100)
        self.assertEqual(annotation_year["annotated_pct_of_all_models"], 50)


if __name__ == "__main__":
    unittest.main()
