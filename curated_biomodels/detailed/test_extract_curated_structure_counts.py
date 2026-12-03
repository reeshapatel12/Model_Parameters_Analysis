import unittest

from extract_curated_structure_counts import count_model_documents


class StructureCountTests(unittest.TestCase):
    def test_counts_species_and_reactions_across_sbml_documents(self):
        first = b"""<sbml xmlns="http://www.sbml.org/sbml/level3/version2/core" level="3" version="2">
          <model id="first">
            <listOfCompartments><compartment id="c1"/></listOfCompartments>
            <listOfSpecies><species id="s1"/><species id="s2"/></listOfSpecies>
            <listOfReactions><reaction id="r1"/></listOfReactions>
          </model>
        </sbml>"""
        second = b"""<sbml xmlns="http://www.sbml.org/sbml/level3/version2/core" level="3" version="2">
          <model id="second">
            <listOfCompartments><compartment id="c2"/><compartment id="c3"/></listOfCompartments>
            <listOfSpecies><species id="s3"/></listOfSpecies>
            <listOfReactions><reaction id="r2"/><reaction id="r3"/></listOfReactions>
          </model>
        </sbml>"""

        counts, parsed, errors = count_model_documents(
            "BIOMD_TEST",
            {},
            [("first.xml", first), ("second.xml", second)],
        )

        self.assertEqual(
            counts,
            {"Total species": 3, "Total reactions": 3, "Total compartments": 3},
        )
        self.assertEqual(parsed, ["first.xml", "second.xml"])
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
