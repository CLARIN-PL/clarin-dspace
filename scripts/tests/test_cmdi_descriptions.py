"""Run with: python3 scripts/tests/test_cmdi_descriptions.py (requires lxml).
Exercises the actual description fragments without unrelated DSpace extensions.
"""
import copy
from pathlib import Path
import unittest
from lxml import etree as E

BASE = Path(__file__).resolve().parents[2] / 'dspace/config/crosswalks/oai/metadataFormats'
XSL = 'http://www.w3.org/1999/XSL/Transform'
DOC = 'http://www.lyncode.com/xoai'


def transform(filename, description_path, legacy=False):
    source = E.parse(str(BASE / filename))
    ns = source.getroot().nsmap
    sheet = E.Element('{%s}stylesheet' % XSL, nsmap=ns, version='1.0')
    E.SubElement(sheet, '{%s}variable' % XSL, name='handle', select="'11321/test'")
    template = E.SubElement(sheet, '{%s}template' % XSL, match='/')
    template.append(copy.deepcopy(source.xpath(description_path, namespaces=ns)[0]))
    root = E.Element('{%s}metadata' % DOC, nsmap={'doc': DOC})
    def element(parent, name):
        return E.SubElement(parent, '{%s}element' % DOC, name=name)
    def value(parent, text):
        E.SubElement(element(parent, '0'), '{%s}field' % DOC, name='value').text = text
    dc = element(root, 'dc')
    desc = element(dc, 'description')
    for text in ['Original description', 'Availability notice EN', 'Informacja PL']:
        value(desc, text)
    value(element(desc, 'provenance'), 'PRIVATE PROVENANCE')
    if legacy:
        meta = element(element(element(root, 'metashare'), 'ResourceInfo#ContentInfo'), 'description')
        value(meta, 'Legacy description')
        value(meta, 'Original description')
    E.FunctionNamespace('http://custom.crosswalk.functions')['logMissing'] = lambda *args: 'MISSING'
    return str(E.XSLT(sheet)(root))


class DescriptionTest(unittest.TestCase):
    def assert_public_descriptions(self, text):
        for value in ['Original description', 'Availability notice EN', 'Informacja PL']:
            self.assertIn(value, text)
        self.assertNotIn('PRIVATE PROVENANCE', text)

    def test_old_cmdi_profile(self):
        self.assert_public_descriptions(transform('lindat_cmdi.xsl', '//cmd:description'))

    def test_metashare_without_legacy_description(self):
        self.assert_public_descriptions(transform('metasharev2.xsl', '//ms:description'))

    def test_legacy_description_does_not_hide_notices(self):
        text = transform('metasharev2.xsl', '//ms:description', legacy=True)
        self.assert_public_descriptions(text)
        self.assertIn('Legacy description', text)
        self.assertEqual(text.count('Original description'), 1)


if __name__ == '__main__':
    unittest.main()
