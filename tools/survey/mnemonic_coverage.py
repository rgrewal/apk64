import sys, collections
from elftools.elf.elffile import ELFFile
import capstone as cs
tot=collections.Counter()
for p in sys.argv[1:]:
    e=ELFFile(open(p,'rb')); t=e.get_section_by_name('.text')
    md=cs.Cs(cs.CS_ARCH_ARM,cs.CS_MODE_ARM); md.skipdata=True
    for a,s,m,o in md.disasm_lite(t.data(),t['sh_addr']):
        if m!='.byte': tot[m.split('.')[0]]+=1
n=sum(tot.values()); v=sum(c for m,c in tot.items() if m.startswith('v'))
print('insns',n,'distinct base mnemonics',len(tot),'VFP/NEON share %.1f%%'%(100*v/n))
cum=0
for i,(m,c) in enumerate(tot.most_common()):
    cum+=c
    if i+1 in (20,50,100,150): print('top',i+1,'cover %.2f%%'%(100*cum/n))
print(' '.join(m for m,_ in tot.most_common(40)))
