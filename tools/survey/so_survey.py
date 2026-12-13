import sys, collections, re
from elftools.elf.elffile import ELFFile
from elftools.elf.dynamic import DynamicSection
from elftools.elf.sections import SymbolTableSection
import capstone as cs
p=sys.argv[1]
f=open(p,'rb'); e=ELFFile(f)
print('==',p.split('/')[-1], 'machine',e['e_machine'],'flags',hex(e['e_flags']))
needed=[];soname=None
for s in e.iter_sections():
    if isinstance(s,DynamicSection):
        for t in s.iter_tags():
            if t.entry.d_tag=='DT_NEEDED': needed.append(t.needed)
            if t.entry.d_tag=='DT_SONAME': soname=t.soname
            if t.entry.d_tag in('DT_TEXTREL','DT_FLAGS'): print('  tag',t.entry.d_tag,t.entry.d_val)
print('  soname',soname,'needed',needed)
print('  sections',[ (s.name,s['sh_size']) for s in e.iter_sections() if s.name and s['sh_flags']&4])
ds=e.get_section_by_name('.dynsym')
und=[];exp=[];thumb=arm=0
for sym in ds.iter_symbols():
    if not sym.name: continue
    if sym['st_shndx']=='SHN_UNDEF': und.append(sym.name)
    else:
        exp.append(sym.name)
        if sym['st_info']['type']=='STT_FUNC':
            if sym['st_value']&1: thumb+=1
            else: arm+=1
print('  exports',len(exp),'func exports thumb/arm',thumb,arm)
print('  exports sample',[x for x in exp if 'JNI' in x or x.startswith('Java_')][:20], exp[:8] if len(exp)<40 else '')
print('  imports',len(und))
print('  IMPORTS:',' '.join(sorted(und)))
symtab=e.get_section_by_name('.symtab')
if symtab:
    ms=collections.Counter(s.name for s in symtab.iter_symbols() if s.name in('$a','$t','$d'))
    print('  symtab present; mapping syms',dict(ms))
# disasm text: count svc, mcr p15, ldrex, vfp/neon, tbb/tbh, blx reg, bx reg
text=e.get_section_by_name('.text')
data=text.data(); base=text['sh_addr']
def scan(mode,name):
    md=cs.Cs(cs.CS_ARCH_ARM,mode); md.skipdata=True
    c=collections.Counter(); n=0
    for i in md.disasm_lite(data,base):
        m=i[2]; n+=1
        if m=='.byte': c['bad']+=1; continue
        if m.startswith('svc'): c['svc']+=1
        elif m in('mcr','mrc'): c[m+' '+i[3][:6]]+=1
        elif m.startswith(('ldrex','strex','dmb')): c['atomic']+=1
        elif m.startswith(('tbb','tbh')): c['tbb/tbh']+=1
        elif m.startswith('v'): c['vfp/neon']+=1
        elif m in('blx','bx') and not i[3].startswith(('#','0x')) and i[3]!='lr': c['indirect '+m]+=1
        elif m.startswith('ldr') and i[3].startswith('pc,'): c['ldr pc']+=1
        elif m.startswith('pop') and 'pc' in i[3]: c['pop pc']+=1
        elif m.startswith('bl'): c['bl/blx imm']+=1
    print('  ',name,'insns',n,dict(c.most_common(14)))
scan(cs.CS_MODE_ARM,'ARM-decode')
scan(cs.CS_MODE_THUMB,'Thumb-decode')
