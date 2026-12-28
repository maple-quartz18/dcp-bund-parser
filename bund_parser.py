#!/usr/bin/env python3
"""Inspect decompressed Apple BUND images without modifying their contents."""
from img4_input import read_bundle

import argparse, hashlib, json, pathlib, re, struct, sys, uuid

class ParseError(ValueError): pass

def span(buf, off, size, label):
    if off < 0 or size < 0 or off > len(buf) or size > len(buf)-off:
        raise ParseError(f'{label}: range {off:#x}+{size:#x} exceeds file ({len(buf):#x})')
    return buf[off:off+size]

def u32(buf, off): return struct.unpack('<I',span(buf,off,4,'u32'))[0]
def u64(buf, off): return struct.unpack('<Q',span(buf,off,8,'u64'))[0]
def node(buf, pos, depth=0, budget=None):
    if budget is None: budget=[100000]
    budget[0]-=1
    if depth>64 or budget[0]<0: raise ParseError('device tree recursion or node limit exceeded')
    begin=pos; count=u32(buf,pos); children=u32(buf,pos+4); pos+=8
    if count>4096 or children>4096: raise ParseError(f'implausible device tree counts at {begin:#x}')
    props={}
    for _ in range(count):
        raw=span(buf,pos,32,'property name').split(b'\0',1)[0]
        try: name=raw.decode('ascii')
        except UnicodeDecodeError as e: raise ParseError('invalid property name') from e
        if not name or name in props: raise ParseError(f'empty or duplicate property at {pos:#x}')
        size=u32(buf,pos+32)&0x7fffffff; pos+=36
        val=bytes(span(buf,pos,size,'property value'));pos+=(size+3)&~3
        if pos>len(buf): raise ParseError('property alignment exceeds file')
        props[name]=val
    kids=[]
    for _ in range(children):
        child,pos=node(buf,pos,depth+1,budget);kids.append(child)
    return {'offset':begin,'props':props,'children':kids},pos

def property_text(x): return x.rstrip(b'\0').decode('ascii','replace')
def walk(n,path=''):
    name=property_text(n['props'].get('name',b'?')); path=path+'/'+name
    yield path,n
    for child in n['children']: yield from walk(child,path)

def macho(buf,off,header_size):
    span(buf,off,header_size,'Mach-O header')
    if span(buf,off,4,'Mach-O magic')!=b'\xcf\xfa\xed\xfe': raise ParseError(f'not a little-endian 64-bit Mach-O at {off:#x}')
    _,cpu,sub,kind,count,cmdbytes,flags,res=struct.unpack('<8I',span(buf,off,32,'Mach-O'))
    if count>8192 or 32+cmdbytes>header_size: raise ParseError('Mach-O commands exceed declared header')
    p=off+32;end=p+cmdbytes; ident=None;segments=[]
    for _ in range(count):
        if p+8>end:raise ParseError('truncated Mach-O command')
        cmd,size=struct.unpack('<II',span(buf,p,8,'Mach-O command'))
        if size<8 or p+size>end:raise ParseError('invalid Mach-O command size')
        if cmd==0x1b:
            if size<24:raise ParseError('truncated LC_UUID')
            ident=str(uuid.UUID(bytes=bytes(buf[p+8:p+24]))).upper()
        if cmd==0x19:
            if size<72:raise ParseError('truncated LC_SEGMENT_64')
            name=property_text(buf[p+8:p+24]); vm,vms,fo,fs=struct.unpack_from('<QQQQ',buf,p+24)
            segments.append({'name':name,'vmaddr':vm,'vmsize':vms,'fileoff':fo,'filesize':fs})
        p+=size
    if p!=end:raise ParseError('Mach-O load command size mismatch')
    return {'uuid':ident,'cpu_type':cpu,'file_type':kind,'segments':segments}

def locate_tree(data):
    if data[8:12] != b"DNUB":
        raise ParseError("Missing BUND magic")
    count = u32(data, 0x14)
    if not 0 < count <= 64 or 0x270 + 24 * count > len(data):
        raise ParseError("Invalid region table size")
    regions = []
    occupied = []
    for index in range(count):
        entry = 0x270 + 24 * index
        start, size, flags, tag = struct.unpack_from("<QQI4s", data, entry)
        if start > len(data) or size > len(data) - start:
            raise ParseError(f"Region at {entry:#x} exceeds bundle")
        if size:
            occupied.append((start, start + size, entry))
        if tag == b"ldbu":
            regions.append((entry, start, start + size))
    occupied.sort()
    for left, right in zip(occupied, occupied[1:]):
        if left[1] > right[0]:
            raise ParseError(f"Overlapping regions at {left[2]:#x} and {right[2]:#x}")
    if len(regions) != 1:
        raise ParseError("Expected one ubdl region")
    entry, start, end = regions[0]
    candidates = []
    bounded = data[:end]
    for offset in range(start, end - 7, 0x1000):
        count, children = struct.unpack_from("<II", data, offset)
        if not 0 < count <= 64 or not 0 < children <= 64:
            continue
        try:
            root, tree_end = node(bounded, offset)
        except ParseError:
            continue
        components = [n for _, n in walk(root) if "$__COMPONENTNAME" in n["props"]]
        if components and all("%__MACHOHEADEROFF" in n["props"] for n in components):
            candidates.append((root, tree_end))
    if len(candidates) != 1:
        raise ParseError(f"Expected one configuration tree, found {len(candidates)}")
    return (entry, start, end), candidates[0]


def parse(data):
    if len(data)<0x280 or data[8:12]!=b'DNUB':raise ParseError('not a supported BUND: expected DNUB at offset 8')
    (entry, region_start, region_end), (root, end) = locate_tree(data)
    components = []
    for path,n in walk(root):
        p=n['props']
        if '$__COMPONENTNAME' not in p:continue
        item={'tree_path':path,'name':property_text(p['$__COMPONENTNAME']),'type':property_text(p.get('$__COMPONENTTYPE',b'')),'ranges':{}}
        for prefix in ('TEXT','DATA','DATA_CONST','DATA_SHARED_RW'):
            key='%__MACHO__'+prefix
            if key+'OFF' in p and key+'SZ' in p:
                o=int.from_bytes(p[key+'OFF'],'little');s=int.from_bytes(p[key+'SZ'],'little');span(data,o,s,key);item['ranges'][prefix]={'offset':o,'size':s,'end_exclusive':o+s}
        for prefix in ('APPCONFIG','METADATA'):
            key='%__MACHO'+prefix
            if key+'OFF' in p and key+'SZ' in p:
                o=int.from_bytes(p[key+'OFF'],'little');s=int.from_bytes(p[key+'SZ'],'little');span(data,o,s,key);item['ranges'][prefix]={'offset':o,'size':s,'end_exclusive':o+s}
        ho=int.from_bytes(p.get('%__MACHOHEADEROFF',b''),'little');hs=int.from_bytes(p.get('%__MACHOHEADERSZ',b''),'little')
        if not hs:raise ParseError(f'{path}: missing Mach-O header metadata')
        item['header_offset']=ho;item['header_size']=hs;item['macho']=macho(data,ho,hs);components.append(item)
    if not components:raise ParseError('tree has no component metadata')
    strings=[]
    pattern=rb'(?:AppleDCP-[A-Za-z0-9_.~\-]+|RTKit_(?:armv8|release)[A-Za-z0-9_.\-]+)'
    for match in re.finditer(pattern,data):
        where=[]
        for component in components:
            for name,r in component['ranges'].items():
                if r['offset']<=match.start() and match.end()<=r['end_exclusive']:
                    where.append({'tree_path':component['tree_path'],'range':name})
        strings.append({'offset':match.start(),'value':match.group().decode('ascii'),'mapped_to':where})
    return {'sha256':hashlib.sha256(data).hexdigest(),'size':len(data),'configuration_region':{'entry_offset':entry,'offset':region_start,'end_exclusive':region_end},'tree_offset':root['offset'],'tree_end':end,'components':components,'version_strings':strings}

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('input',type=pathlib.Path,help='BUND binary or DCP IMG4/IM4P');a.add_argument('-o','--output',type=pathlib.Path);args=a.parse_args()
    try: result=parse(read_bundle(args.input));out=json.dumps(result,indent=2,ensure_ascii=False)+'\n'
    except (OSError,ValueError,struct.error) as e:print(f'error: {e}',file=sys.stderr);return 1
    if args.output:args.output.write_text(out,encoding='utf-8')
    else:sys.stdout.write(out)
    return 0
if __name__=='__main__':raise SystemExit(main())
