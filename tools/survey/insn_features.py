import sys, collections
from elftools.elf.elffile import ELFFile
import capstone as cs
e=ELFFile(open(sys.argv[1],'rb'))
mode=cs.CS_MODE_THUMB if sys.argv[2]=='t' else cs.CS_MODE_ARM
t=e.get_section_by_name('.text'); md=cs.Cs(cs.CS_ARCH_ARM,mode); md.skipdata=True
c=collections.Counter(); prev=None
for a,s,m,o in md.disasm_lite(t.data(),t['sh_addr']):
    if m=='svc' and o=='#0': c['svc #0']+=1; 
    if m=='mrc' and 'p15, #0' in o and 'c13, c0, #3' in o: c['TLS mrc']+=1
    if m in('mcr','mrc') and 'p15' in o and 'c7' in o: c['cache-maint cp15 c7']+=1
    if m.startswith(('ldrex','strex')): c['ldrex/strex']+=1
    if m=='dmb': c['dmb']+=1
    if m.startswith('ldr') and o.startswith('pc, [pc, r'): c['switch ldr pc,[pc,rX]']+=1
    if m.startswith('add') and o.startswith('pc, pc, r'): c['switch add pc,pc,rX']+=1
    if m.startswith('blx') and not o.startswith('#'): c['blx reg']+=1
    if m=='bx' and o!='lr': c['bx reg (non-lr)']+=1
    if m=='mov' and o.startswith('pc,'): c['mov pc']+=1
    if m.startswith('vld') or m.startswith('vst') : c['neon ld/st']+=1
    if m in('vadd.f32','vmul.f32','vmla.f32') and 'q' in o: c['neon q-arith']+=1
    if m=='blx' and o.startswith('#'): c['blx imm (mode switch)']+=1
    if m=='.byte': c['undecodable words']+=1
print(sys.argv[1].split('/')[-1], dict(c))
