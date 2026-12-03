import unittest

from cellml_models import enrich_physiome_metadata as metadata
from cellml_models import extract_physiome_params as extraction


class CellMLPublicationYearTests(unittest.TestCase):
    def test_metadata_csv_row_keeps_extracted_publication_year_and_source(self):
        row = extraction.metadata_row({
            "publication_year": "2012",
            "publication_year_source": "PMR exposure original-publication citation",
        })

        self.assertEqual(row["publication_year"], "2012")
        self.assertEqual(
            row["publication_year_source"],
            "PMR exposure original-publication citation",
        )

    def test_reads_year_from_labeled_exposure_citation(self):
        description = (
            "Abstract published in 2010. The original publication reference "
            "is cited below: Study title. A. Author and B. Author. 2012 "
            "Journal. 2012 Sep 15."
        )

        self.assertEqual(
            extraction.publication_year_from_description(description), "2012"
        )

    def test_reads_explicit_original_publication_year_before_later_dates(self):
        description = (
            'Original publication: Weinstein, A. M. (2000): "Study title" '
            "Journal. 2019 Sep 1."
        )

        self.assertEqual(
            extraction.publication_year_from_description(description), "2000"
        )

    def test_does_not_infer_a_year_from_unlabeled_description_text(self):
        self.assertIsNone(
            extraction.publication_year_from_description("Abstract from 2010.")
        )

    def test_extracts_issued_year_from_journal_article_metadata(self):
        source = b"""
        <model xmlns="http://www.cellml.org/cellml/1.0#"
               xmlns:bqs="http://www.cellml.org/bqs/1.0#"
               xmlns:dcterms="http://purl.org/dc/terms/">
          <dcterms:created>2015-12-09</dcterms:created>
          <bqs:reference>
            <bqs:JournalArticle>
              <dcterms:issued>
                <dcterms:W3CDTF>2012-09-15</dcterms:W3CDTF>
              </dcterms:issued>
            </bqs:JournalArticle>
          </bqs:reference>
        </model>
        """

        self.assertEqual(
            metadata.extract_publication_date(source),
            ("2012-09-15", "2012"),
        )

    def test_ignores_dates_outside_a_journal_article(self):
        source = b"""
        <model xmlns="http://www.cellml.org/cellml/1.0#"
               xmlns:dcterms="http://purl.org/dc/terms/">
          <dcterms:created>2015-12-09</dcterms:created>
          <dcterms:issued>2010-01-01</dcterms:issued>
        </model>
        """

        self.assertEqual(metadata.extract_publication_date(source), ("", ""))


if __name__ == "__main__":
    unittest.main()
