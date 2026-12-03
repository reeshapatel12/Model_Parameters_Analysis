import unittest

from extract_bmdb_created_dates import created_from_xml


class BioModelsCreatedDateTests(unittest.TestCase):
    def test_reads_creation_date_from_model_annotation(self):
        xml = b'''<sbml xmlns="http://www.sbml.org/sbml/level3/version2/core"
            xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"
            xmlns:dcterms="http://purl.org/dc/terms/">
            <model id="m">
                <annotation>
                    <rdf:RDF><rdf:Description rdf:about="#model">
                        <dcterms:created><dcterms:W3CDTF>2005-02-02</dcterms:W3CDTF></dcterms:created>
                    </rdf:Description></rdf:RDF>
                </annotation>
            </model>
        </sbml>'''

        self.assertEqual(created_from_xml(xml), "2005-02-02")

    def test_ignores_species_creation_date(self):
        xml = b'''<sbml xmlns="http://www.sbml.org/sbml/level3/version2/core"
            xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"
            xmlns:dcterms="http://purl.org/dc/terms/">
            <model id="m">
                <listOfSpecies><species id="s">
                    <annotation>
                        <rdf:RDF><rdf:Description rdf:about="#s">
                            <dcterms:created><dcterms:W3CDTF>2019-01-01</dcterms:W3CDTF></dcterms:created>
                        </rdf:Description></rdf:RDF>
                    </annotation>
                </species></listOfSpecies>
            </model>
        </sbml>'''

        self.assertEqual(created_from_xml(xml), "")


if __name__ == "__main__":
    unittest.main()
