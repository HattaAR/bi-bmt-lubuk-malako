"""Minimal BIFF8/OLE test workbook, values only; no macros or real source bytes.

Uses the LABEL/NUMBER records consumed by installed xlrd. This small writer
exists only for a positive XLS parser regression, not application export.
"""
import struct


def workbook_bytes(sheet_name,rows):
    pack=struct.pack
    def record(code,data=b''):return pack('<HH',code,len(data))+data
    def bof(kind):return record(0x0809,pack('<HHHHII',0x0600,kind,0x0DBB,1997,0x41,6))
    sheet=bof(0x10)+record(0x0200,pack('<IIHHH',0,len(rows),0,max(map(len,rows)),0))
    for r,row in enumerate(rows):
        for col,value in enumerate(row):
            if isinstance(value,str):
                payload=pack('<HHHHB',r,col,0,len(value),1)+value.encode('utf-16le')
                sheet+=record(0x0204,payload)
            else:sheet+=record(0x0203,pack('<HHHd',r,col,0,float(value)))
    sheet+=record(0x000A)
    prefix=bof(5)+record(0x0042,pack('<H',1200))+record(0x0022,pack('<H',0))+record(0x00E0,b'\0'*20)
    def bound(offset):return record(0x0085,pack('<IBBBB',offset,0,0,len(sheet_name),0)+sheet_name.encode('ascii'))
    stream=prefix+bound(len(prefix)+len(bound(0))+4)+record(0x000A)+sheet
    assert len(stream)<=4096,'Synthetic workbook is intentionally small'
    stream=stream.ljust(4096,b'\0')
    free,end,fat=0xFFFFFFFF,0xFFFFFFFE,0xFFFFFFFD
    header=bytes.fromhex('D0CF11E0A1B11AE1')+b'\0'*16+pack('<HHHHH',0x3E,3,0xFFFE,9,6)+b'\0'*6
    header+=pack('<IIIIIIIII',0,1,0,0,4096,end,0,end,0)+pack('<109I',9,*([free]*108))
    assert len(header)==512
    def entry(name,kind,child,start,length):
        raw=(name+'\0').encode('utf-16le')
        return raw.ljust(64,b'\0')+pack('<HBBIII',len(raw),kind,1,free,free,child)+b'\0'*16+pack('<I',0)+b'\0'*16+pack('<IQ',start,length)
    directory=(entry('Root Entry',5,1,end,0)+entry('Workbook',2,free,1,4096)).ljust(512,b'\0')
    allocation=pack('<128I',end,2,3,4,5,6,7,8,end,fat,*([free]*118))
    return header+directory+stream+allocation
