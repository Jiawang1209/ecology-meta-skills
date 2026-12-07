"""Small standard-library writer for the existing value-only evidence projection.

No formulas, statistics, recalculation, renderer, or source-record mutation.
"""
import math
from pathlib import Path
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from . import review_support as io

NS='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
RID='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
REL='http://schemas.openxmlformats.org/package/2006/relationships'
CONTENT='http://schemas.openxmlformats.org/package/2006/content-types'
XML_SPACE='{http://www.w3.org/XML/1998/namespace}space'


def _tag(name):return '{'+NS+'}'+name


def _text(value):
    io.require(len(value.encode('utf-16-le',errors='surrogatepass'))//2<=32767,'Text exceeds Excel cell length')
    io.require(not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]',value),'Invalid XML text')


def _value(value):
    io.require(value is None or type(value) in (str,bool,int,float),'Unsupported value-only cell type')
    if isinstance(value,str):_text(value)
    if type(value) in (int,float):
        io.require(type(value)!=int or abs(value)<=999999999999999,'Integer exceeds exact Excel precision; retain it as source text')
        io.require(math.isfinite(value),'Nonfinite Excel value')
        io.require(type(value)!=float or value==0 or abs(value)>=sys.float_info.min,'Subnormal value is outside native Excel numeric range; retain source text')


def _address(row,col):
    name='';col+=1
    while col:col,k=divmod(col-1,26);name=chr(65+k)+name
    return name+str(row)


def _width(key):
    return 64 if 'quote' in key or 'reason' in key or key in ['extractor','reviewer'] else 40 if key.endswith('_link') else 42 if key in ['value','scope','target'] else 24


def _xml(root):
    # OPC consumers can require unprefixed Types/Relationships roots.
    ET.register_namespace('',root.tag[1:].split('}',1)[0])
    # XML literal carriage returns normalize to LF; character references preserve them.
    return ET.tostring(root,encoding='utf-8',xml_declaration=True).replace(b'\r',b'&#13;')


def _styles():
    root=ET.Element(_tag('styleSheet'));fonts=ET.SubElement(root,_tag('fonts'),count='2')
    for bold in [False,True]:
        font=ET.SubElement(fonts,_tag('font'));ET.SubElement(font,_tag('sz'),val='10');ET.SubElement(font,_tag('name'),val='Arial')
        ET.SubElement(font,_tag('color'),rgb='FFFFFFFF' if bold else 'FF000000')
        if bold:ET.SubElement(font,_tag('b'))
    fills=ET.SubElement(root,_tag('fills'),count='3')
    for kind in ['none','gray125','solid']:
        pattern=ET.SubElement(ET.SubElement(fills,_tag('fill')),_tag('patternFill'),patternType=kind)
        if kind=='solid':ET.SubElement(pattern,_tag('fgColor'),rgb='FF243B53');ET.SubElement(pattern,_tag('bgColor'),indexed='64')
    borders=ET.SubElement(root,_tag('borders'),count='1');border=ET.SubElement(borders,_tag('border'))
    for side in ['left','right','top','bottom','diagonal']:ET.SubElement(border,_tag(side))
    xfs=ET.SubElement(root,_tag('cellStyleXfs'),count='1');ET.SubElement(xfs,_tag('xf'),numFmtId='0',fontId='0',fillId='0',borderId='0')
    xfs=ET.SubElement(root,_tag('cellXfs'),count='2')
    for header in [False,True]:
        xf=ET.SubElement(xfs,_tag('xf'),numFmtId='0',fontId='1' if header else '0',fillId='2' if header else '0',borderId='0',xfId='0',applyAlignment='1')
        alignment=dict(vertical='center',wrapText='1')
        if header:alignment['horizontal']='center'
        ET.SubElement(xf,_tag('alignment'),alignment)
    styles=ET.SubElement(root,_tag('cellStyles'),count='1');ET.SubElement(styles,_tag('cellStyle'),name='Normal',xfId='0',builtinId='0')
    return root


def _worksheet(table):
    columns=table['columns'];rows=[columns]+table['rows'];last=_address(len(rows),len(columns)-1)
    root=ET.Element(_tag('worksheet'));ET.SubElement(root,_tag('dimension'),ref='A1:'+last)
    view=ET.SubElement(ET.SubElement(root,_tag('sheetViews')),_tag('sheetView'),workbookViewId='0',showGridLines='0')
    frozen=min(3,len(columns));ET.SubElement(view,_tag('pane'),xSplit=str(frozen),ySplit='1',topLeftCell=_address(2,frozen),activePane='bottomRight',state='frozen')
    ET.SubElement(view,_tag('selection'),pane='bottomRight',activeCell=_address(2,frozen),sqref=_address(2,frozen))
    ET.SubElement(root,_tag('sheetFormatPr'),defaultRowHeight='30')
    widths=ET.SubElement(root,_tag('cols'))
    for i,key in enumerate(columns,1):ET.SubElement(widths,_tag('col'),min=str(i),max=str(i),width=str(_width(key)),customWidth='1')
    body=ET.SubElement(root,_tag('sheetData'))
    for r,values in enumerate(rows,1):
        lines=1
        for key,value in zip(columns,values):
            if isinstance(value,str):
                width=64 if 'quote' in key or 'reason' in key or key in ['extractor','reviewer'] else 42 if key in ['value','scope','target'] else 24
                lines=max(lines,max((math.ceil(len(part)/max(8,width/1.5)) for part in value.split('\n')),default=1))
        height=44 if r==1 else min(409,max(28,lines*14+8))
        row=ET.SubElement(body,_tag('row'),r=str(r),ht=str(height),customHeight='1')
        for c,value in enumerate(values):
            cell=ET.SubElement(row,_tag('c'),r=_address(r,c),s='1' if r==1 else '0')
            if value is None:continue
            if isinstance(value,str):
                cell.set('t','inlineStr');ET.SubElement(ET.SubElement(cell,_tag('is')),_tag('t'),{XML_SPACE:'preserve'}).text=re.sub(r'_x[0-9A-Fa-f]{4}_',lambda m:'_x005F_'+m.group()[1:],value)
            elif type(value) is bool:cell.set('t','b');ET.SubElement(cell,_tag('v')).text='1' if value else '0'
            else:ET.SubElement(cell,_tag('v')).text=repr(value)
    if table['rows']:ET.SubElement(root,_tag('autoFilter'),ref='A1:'+last)
    ET.SubElement(root,_tag('pageMargins'),left='0.25',right='0.25',top='0.25',bottom='0.25',header='0',footer='0')
    return root


def write(path,data):
    """Write typed cells only after validating all input; do not modify the projection."""
    sheets=data.get('sheets');io.require(isinstance(sheets,list) and 0<len(sheets)<=32,'Invalid worksheet collection')
    names=set()
    for table in sheets:
        name=table['name'];io.require(isinstance(name,str) and 0<len(name)<=31 and not re.search(r'[\\/*?:\[\]]',name) and not name.startswith("'") and not name.endswith("'") and name.casefold() not in names,'Invalid/colliding worksheet name')
        _text(name);names.add(name.casefold());columns=table['columns'];rows=table['rows']
        io.require(isinstance(columns,list) and 0<len(columns)<=16384 and all(isinstance(c,str) and c for c in columns),'Invalid worksheet columns')
        io.require(isinstance(rows,list) and len(rows)<=200000,'Invalid worksheet rows')
        for values in [columns]+rows:
            io.require(isinstance(values,list) and len(values)==len(columns),'Invalid worksheet row shape')
            for value in values:_value(value)
    ET.register_namespace('',NS);ET.register_namespace('r',RID)
    workbook=ET.Element(_tag('workbook'));declared=ET.SubElement(workbook,_tag('sheets'))
    relations=ET.Element('{'+REL+'}Relationships');content=ET.Element('{'+CONTENT+'}Types')
    ET.SubElement(content,'{'+CONTENT+'}Default',Extension='rels',ContentType='application/vnd.openxmlformats-package.relationships+xml')
    ET.SubElement(content,'{'+CONTENT+'}Default',Extension='xml',ContentType='application/xml')
    for part,kind in [('workbook','sheet.main'),('styles','styles')]:
        ET.SubElement(content,'{'+CONTENT+'}Override',PartName='/xl/'+part+'.xml',ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.'+kind+'+xml')
    files={}
    for i,table in enumerate(sheets,1):
        ET.SubElement(declared,_tag('sheet'),{'name':table['name'],'sheetId':str(i),'{'+RID+'}id':'sheet'+str(i)})
        ET.SubElement(relations,'{'+REL+'}Relationship',Id='sheet'+str(i),Type=RID+'/worksheet',Target='worksheets/sheet'+str(i)+'.xml')
        ET.SubElement(content,'{'+CONTENT+'}Override',PartName='/xl/worksheets/sheet'+str(i)+'.xml',ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml')
        files['xl/worksheets/sheet'+str(i)+'.xml']=_xml(_worksheet(table))
    ET.SubElement(workbook,_tag('calcPr'),calcMode='autoNoTable',iterate='1',iterateCount='100',iterateDelta='0.001')
    ET.SubElement(relations,'{'+REL+'}Relationship',Id='styles',Type=RID+'/styles',Target='styles.xml')
    package=ET.Element('{'+REL+'}Relationships');ET.SubElement(package,'{'+REL+'}Relationship',Id='workbook',Type=RID+'/officeDocument',Target='xl/workbook.xml')
    files.update({'[Content_Types].xml':_xml(content),'_rels/.rels':_xml(package),'xl/workbook.xml':_xml(workbook),'xl/_rels/workbook.xml.rels':_xml(relations),'xl/styles.xml':_xml(_styles())})
    with zipfile.ZipFile(Path(path),'w',zipfile.ZIP_DEFLATED) as archive:
        for name,value in files.items():archive.writestr(name,value)
    return Path(path)
