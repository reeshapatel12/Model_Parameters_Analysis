from __future__ import annotations

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import extract_vcell_detailed as detailed
from jws_sbml import harvest_xml


class _SBMLResponse:
    content = (
        b'<sbml><model id="demo"><listOfCompartments/>'
        b'<listOfSpecies/><listOfReactions/><listOfParameters/>'
        b'</model></sbml>'
    )
    text = content.decode("utf-8")

    def raise_for_status(self):
        pass


class VCellDetailedExtractionTests(unittest.TestCase):
    def test_retry_selection_includes_only_connection_failed_audit_rows(self):
        rows = [
            {"Model ID": "success", "Status": "ok", "Error": ""},
            {
                "Model ID": "connection-failure",
                "Status": "ERROR",
                "Error": "RetryError: connection timed out",
            },
            {
                "Model ID": "parse-failure",
                "Status": "ERROR",
                "Error": "ValueError: invalid SBML",
            },
            {
                "Model ID": "partial",
                "Status": "PARTIAL",
                "Error": "RetryError: connection timed out",
            },
        ]

        selected = detailed._retryable_audit_rows(rows)

        self.assertEqual([row["Model ID"] for row in selected], ["connection-failure"])

    def test_complete_listing_skips_model_detail_request(self):
        tables = {
            **{name: [] for name in detailed.SBML_HEADERS},
            "Model Metadata": [],
            "Linked Publications": [],
            "Model Audit": [],
        }
        listing = {
            "name": "demo model",
            "ownerName": "Education",
            "ownerKey": "owner1",
            "privacy": 0,
            "savedDate": 1,
            "branchID": "branch1",
            "modelKey": "model1",
            "annot": "",
        }
        item = {"listing": listing, "collections": {"education"}, "publications": []}

        with TemporaryDirectory() as cache_dir:
            with (
                patch.object(detailed, "CACHE_DIR", Path(cache_dir)),
                patch.object(
                    detailed.vcell,
                    "request_json",
                    side_effect=AssertionError("complete listing should be used"),
                ),
                patch.object(
                    detailed.vcell.session, "get", return_value=_SBMLResponse()
                ),
            ):
                audit = detailed._process_model("demo1", item, tables)

        self.assertEqual(audit["Status"], "ok")
        self.assertEqual(tables["Model Metadata"][0]["owner_name"], "Education")

    def test_detail_api_failure_falls_back_and_keeps_publications(self):
        tables = {
            **{name: [] for name in detailed.SBML_HEADERS},
            "Model Metadata": [],
            "Linked Publications": [],
            "Model Audit": [],
        }
        item = {
            "listing": {"name": "demo model", "privacy": 0},
            "collections": {"education"},
            "publications": [
                {"publication_id": "pub1", "publication_title": "Demo"}
            ],
        }

        with TemporaryDirectory() as cache_dir:
            with (
                patch.object(detailed, "CACHE_DIR", Path(cache_dir)),
                patch.object(
                    detailed.vcell,
                    "request_json",
                    side_effect=RuntimeError("temporary detail failure"),
                ),
                patch.object(
                    detailed.vcell.session, "get", return_value=_SBMLResponse()
                ),
            ):
                audit = detailed._process_model("demo1", item, tables)

        self.assertEqual(audit["Status"], "PARTIAL")
        self.assertIn("temporary detail failure", audit["Error"])
        self.assertEqual(tables["Model Metadata"][0]["model_name"], "demo model")
        self.assertEqual(len(tables["Linked Publications"]), 1)
        self.assertEqual(len(tables["Model Inventory"]), 1)

    def test_sbml_annotations_support_rdf_about_and_resource(self):
        xml = b'''<sbml xmlns="http://www.sbml.org/sbml/level3/version2/core"
          xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"
          xmlns:bqbiol="http://biomodels.net/biology-qualifiers/">
          <model id="demo">
            <listOfCompartments><compartment id="c" size="1"/></listOfCompartments>
            <listOfSpecies>
              <species id="s" compartment="c" initialConcentration="1">
                <annotation><rdf:RDF>
                  <rdf:Description rdf:about="#s">
                    <bqbiol:is><rdf:Bag>
                      <rdf:li><rdf:Description rdf:about="http://identifiers.org/chebi/C00001"/></rdf:li>
                    </rdf:Bag></bqbiol:is>
                    <bqbiol:isVersionOf><rdf:Bag>
                      <rdf:li rdf:resource="http://identifiers.org/kegg.compound/C00002"/>
                    </rdf:Bag></bqbiol:isVersionOf>
                    <bqbiol:hasPart><rdf:Bag>
                      <rdf:li><rdf:Description rdf:about="urn:miriam:uniprot:Q570C0"/></rdf:li>
                    </rdf:Bag></bqbiol:hasPart>
                  </rdf:Description>
                </rdf:RDF></annotation>
              </species>
            </listOfSpecies>
            <listOfReactions/>
            <listOfParameters/>
          </model>
        </sbml>'''
        tables, stats = harvest_xml("demo", xml, {})
        identifiers = {row[5] for row in tables["Annotation Links"]}

        self.assertEqual(stats["Directly annotated elements"], 1)
        self.assertEqual(stats["Direct RDF links"], 3)
        self.assertIn("ChEBI:C00001", identifiers)
        self.assertIn("KEGG Compound:C00002", identifiers)
        self.assertIn("UniProt:Q570C0", identifiers)


if __name__ == "__main__":
    unittest.main()
