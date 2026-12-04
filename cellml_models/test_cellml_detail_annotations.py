import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "detailed"))

from cellml_detail_annotations import _identifier, extract_model


class CellMLRDFAnnotationTests(unittest.TestCase):
    def test_decodes_percent_encoded_miriam_accession(self):
        self.assertEqual(
            _identifier("urn:miriam:obo.chebi:CHEBI%3A17234"),
            ("ChEBI", "17234"),
        )

    def test_annotation_keeps_model_id_and_original_rdf_resource(self):
        source = b"""
        <model xmlns="http://www.cellml.org/cellml/1.1#"
               xmlns:cmeta="http://www.cellml.org/metadata/1.0#"
               xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"
               xmlns:bqbiol="http://biomodels.net/biology-qualifiers/">
          <component name="metabolite">
            <variable name="glucose" units="dimensionless" initial_value="1"
                      cmeta:id="glucose_id"/>
          </component>
          <rdf:RDF>
            <rdf:Description rdf:about="#glucose_id">
              <bqbiol:is>
                <rdf:Bag>
                  <rdf:li rdf:resource="urn:miriam:obo.chebi:CHEBI%3A17234"/>
                </rdf:Bag>
              </bqbiol:is>
            </rdf:Description>
          </rdf:RDF>
        </model>
        """
        model = {
            "model_id": "PMR:example:model.cellml",
            "model_name": "example",
            "source_file": "example.cellml",
            "exposure_id": "1",
        }

        annotations, _, inventory, _ = extract_model(model, source)

        self.assertEqual(len(annotations), 1)
        self.assertEqual(annotations[0]["Model ID"], model["model_id"])
        self.assertEqual(annotations[0]["Database ID"], "17234")
        self.assertEqual(
            annotations[0]["Annotation link"],
            "urn:miriam:obo.chebi:CHEBI%3A17234",
        )
        variable = next(row for row in inventory if row["Element type"] == "Variable")
        self.assertTrue(variable["Is directly annotated"])


if __name__ == "__main__":
    unittest.main()
