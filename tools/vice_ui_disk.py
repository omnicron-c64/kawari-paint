"""Exercise native save/load requesters through the Picture menu."""

import hashlib,json
from pathlib import Path
import vice_disk as disk
Base=disk.Run
class MenuRun(Base):
    def __init__(self,name,*args,**kwargs):super().__init__('ui-'+name,*args,**kwargs)
    def call(self,label):
        if label not in ('disk_save','disk_load'):return super().call(label)
        for _ in range(2):self.write('buttons',[0]);super().call('dispatch')
        self.write('pointer_x',[44,0]);self.write('pointer_y',[5]);self.write('buttons',[1]);super().call('dispatch')
        self.write('buttons',[0]);super().call('dispatch');self.write('pointer_x',[48,0]);self.write('pointer_y',[24 if label=='disk_save' else 16]);self.write('buttons',[1]);super().call('dispatch')
def main():
    disk.Run=MenuRun
    result=disk.interactive();result['entry']='Picture menu Save / Load / Cancel'
    report={'prg_sha256':hashlib.sha256((disk.B/'kawari-paint.prg').read_bytes()).hexdigest(),'runs':[result],'scope':'Actual native menu entry to filename dialog, device cycle, save/load, cancellation, palette and artwork preservation'}
    (disk.B/'ui-disk-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
