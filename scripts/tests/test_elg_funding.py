"""Exercise the real ELG funding template with Saxon HE (XSLT 2 XPath support).
Run: python3 scripts/tests/test_elg_funding.py
Set SAXON_JAR if it is not installed at /usr/share/java/Saxon-HE.jar.
"""
import copy,os,subprocess,tempfile,unittest
from pathlib import Path
from lxml import etree as E
XSL='http://www.w3.org/1999/XSL/Transform'
DOC='http://www.lyncode.com/xoai'
MS='http://w3id.org/meta-share/meta-share/'
BASE=Path(__file__).resolve().parents[2]
class FundingTest(unittest.TestCase):
 def test_funding_projects(self):
  source=E.parse(str(BASE/'dspace/config/crosswalks/oai/metadataFormats/elg.xsl'))
  sheet=E.Element('{%s}stylesheet'%XSL,version='1.0',nsmap=source.getroot().nsmap)
  sheet.append(copy.deepcopy(source.xpath('//xsl:template[@name="fundingProject"]',namespaces={'xsl':XSL})[0]))
  template=E.SubElement(sheet,'{%s}template'%XSL,match='/')
  E.SubElement(E.SubElement(template,'results'),'{%s}call-template'%XSL,name='fundingProject')
  cases=[('N/A;N/A;N/A;N/A;',None,None),(' n/a ; N/A ; n/a ; N/A ;',None,None),(';;;',None,None),('broken',None,None),('euFunds;G1;European Commission;EU project;info:eu-repo/grantAgreement/EC/H2020/1','EU project','euFunds'),('nationalFunds;G2;NCN;National project;','National project','nationalFunds'),('ownFunds;G3;University;Own project;','Own project','ownFunds'),('Other;G4;Foundation;Other project;','Other project','other'),('N/A;G5;University;Known project;','Known project',None),('unknown;G6;University;Unknown type project;','Unknown type project',None),('N/A;N/A;N/A;Project only;','Project only',None)]
  root=E.Element('{%s}metadata'%DOC,nsmap={'doc':DOC});local=E.SubElement(root,'{%s}element'%DOC,name='local');sponsor=E.SubElement(local,'{%s}element'%DOC,name='sponsor')
  for i,(value,_,__) in enumerate(cases):E.SubElement(E.SubElement(sponsor,'{%s}element'%DOC,name=str(i)),'{%s}field'%DOC,name='value').text=value
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);E.ElementTree(sheet).write(str(p/'test.xsl'));E.ElementTree(root).write(str(p/'input.xml'))
   subprocess.run(['java','-cp',os.environ.get('SAXON_JAR','/usr/share/java/Saxon-HE.jar'),'net.sf.saxon.Transform','-s:'+str(p/'input.xml'),'-xsl:'+str(p/'test.xsl'),'-o:'+str(p/'output.xml')],check=True,capture_output=True)
   output=E.parse(str(p/'output.xml'));projects=output.findall('{%s}fundingProject'%MS)
   expected=[(name,kind) for _,name,kind in cases if name]
   self.assertEqual(len(projects),len(expected))
   for project,(name,kind) in zip(projects,expected):
    self.assertEqual(project.findtext('{%s}projectName'%MS),name)
    self.assertEqual(project.findtext('{%s}fundingType'%MS),MS+kind if kind else None)
   self.assertEqual(projects[0].findtext('{%s}ProjectIdentifier'%MS),'info:eu-repo/grantAgreement/EC/H2020/1')
   self.assertIsNone(projects[-1].find('{%s}grantNumber'%MS));self.assertIsNone(projects[-1].find('{%s}funder'%MS))
   self.assertNotIn('N/A',E.tostring(output).decode())
if __name__=='__main__':unittest.main()
