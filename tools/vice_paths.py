"""Actual VICE polygon/freehand previews, fill, brush, cancellation and undo."""
from brush_cache import pack,unpack

from pathlib import Path
import hashlib,json,subprocess
from PIL import Image
from vice_worker import Run,B,S,VICE,DATA
from framebuffer import compose
from test_paths import polygon,trace,document
from test_geometry import clipped
from test_tools import set_pixel

def suite(standard,reu):
    r=Run(standard,reu,'path');r.commands=[f'break ${S["ready"]:04x}',f'load "{B}/kawari-paint.prg" 0','g $0810'];r.count=0
    from vice_modules import warm_cache
    warm_cache(r)
    r.hook(['LDA #0','STA $d015']);doc=bytearray(32000);frames=[];states=[];state={'foreground':1,'background':0,'tool':0,'reu':bool(reu),'input_mode':1,'custom_selected':False,'pen_radius':0}
    def w(k,v):r.write(k,[v&255,v>>8] if k.endswith('_x') or k in ('next_slot','undo_count') else [v])
    if reu==16384:w('next_slot',248);w('undo_count',0)
    def point(p,button=0):w('pointer_x',p[0]);w('pointer_y',p[1]);w('buttons',button);r.call('dispatch')
    def capture(name,preview=None,visible=True):
        r.hook(['LDA #0','STA $d015']);r.dump(name+'-doc.bin',0x4000,0xbcff);r.call('frame_wait');r.call('frame_wait');r.commands.append(f'screenshot "{r.out/(name+".png")}" 2')
        expected=bytearray(compose(doc,(B/'ui.bin').read_bytes(),**state)) if visible else bytearray(doc)
        if preview:
            for x,y in clipped(preview,visible):expected[y*160+x//2]^=15<<(0 if x&1 else 4)
        frames.append((name,bytes(doc),bytes(expected)))
    def select(tool,fg=7,bg=3):w('tool',tool);w('foreground',fg);w('background',bg);state.update(tool=tool,foreground=fg,background=bg);r.call('render_status')
    def shape(points,tool,button=1,close_first=False):
        if tool==15:
            for p in points:point(p,button)
            point(points[-1])
        else:
            for p in points:point(p,button if p==points[0] else 1);point(p)
            point(points[0] if close_first else points[-1],1 if close_first else 2);point(points[0] if close_first else points[-1])
    capture('calibration')
    pts=[(35,35),(245,35),(150,85),(245,155),(35,155)]
    select(14);point(pts[0],1);point(pts[0]);point(pts[1],1);point(pts[1]);point((100,140));capture('polygon-preview',preview=polygon(pts[:2]+[(100,140)],False))
    for p in pts[2:]:point(p,1);point(p)
    # Capture the display during the first filled scanline, then resume the
    # original native stack/register state. The fill must remain visible.
    poll=S['geometry_feedback_ready'];r.commands.append(f'break ${poll:04x}');r.manual_frame_boundary=True;point(pts[-1],2);r.manual_frame_boundary=False;r.commands.append('disable 2')
    from assemble import assemble
    hook=r.out/'partial-fill.asm';hook.write_text('.org $ff00\nPHA\nTXA\nPHA\nTYA\nPHA\nPHP\n'+f'JSR ${S["frame_wait"]:04x}\nJSR ${S["frame_wait"]:04x}\n'+'PLP\nPLA\nTAY\nPLA\nTAX\nPLA\npark: JMP park\n')
    _,raw,hs=assemble(hook,r.out);r.commands += ['> $ff00 '+raw.hex(' '),f'break ${hs["park"]:04x}','g $ff00']
    mid=document(pts,7,True,False);r.dump('partial-fill-doc.bin',0x4000,0xbcff);r.commands.append(f'screenshot "{r.out/"partial-fill.png"}" 2');frames.append(('partial-fill',mid,bytes(compose(mid,(B/'ui.bin').read_bytes(),**state))))
    r.commands += ['disable 3',f'g ${poll:04x}'];point(pts[-1]);doc=bytearray(document(pts,7,True));capture('concave-filled');r.call('undo');doc=bytearray(32000);capture('polygon-undo')
    for name,points,tool,button,closed in [('outline',pts,13,1,True),('background',pts,14,2,False),('crossing',[(30,30),(250,160),(30,160),(250,30)],14,1,False),('freehand',[(40,40),(190,40),(150,95),(230,150),(40,150)],15,1,False),('freehand-bg',[(40,40),(190,40),(150,95),(230,150),(40,150)],15,2,False)]:
        select(tool);shape(points,tool,button,closed);doc=bytearray(document(points,3 if button==2 else 7,True,tool!=13));capture(name);r.call('undo');doc=bytearray(32000);capture(name+'-undo')
    select(14);point((40,40),1);point((40,40));point((220,140));r.commands.append(f'> ${S["pointer_x"]:04x} 0a 00');w('pointer_y',5);w('buttons',1);r.call('dispatch');w('buttons',0);r.call('dispatch');capture('ui-cancel')
    select(15);point((30,40),1);point((130,40),1);point((130,140),1);point((30,140));doc=bytearray(document([(30,40),(130,40),(130,140),(30,140)],7,True));capture('release-coordinate');r.call('undo');doc=bytearray(32000)
    # Keyboard cancellation uses the real CIA matrix via monitor keybuf Run/Stop
    # is covered by native oracle; direct cancellation here verifies exact erasure.
    select(13);point((40,40),1);point((40,40));point((200,140));r.call('path_cancel');capture('preview-cancel')
    rows=[[2,0,3],[4,5,6]];raw=pack(rows)
    f=r.out/'brush.bin';f.write_bytes(raw);r.commands.append(f'bload "{f}" 0 $e000')
    for k,v in [('brush_width',3),('brush_height',2),('brush_stride',2),('brush_valid',1),('brush_key',0),('ui_custom_selected',1),('pen_radius',2)]:w(k,v)
    state.update(custom_selected=True,pen_radius=2);r.call('sync_brush');r.hook(['LDA #0','STA $d015'])
    for tool,name in [(13,'custom-outline'),(14,'custom-filled'),(15,'custom-freehand')]:
        select(tool);shape(pts,tool);doc=bytearray(32000)
        if tool==13:
            for x,y in trace(pts):
                for yy,row in enumerate(rows):
                    for xx,c in enumerate(row):
                        if c:set_pixel(doc,x+xx,y+yy,c)
        else:doc=bytearray(document(pts,7,True))
        capture(name);r.call('undo');doc=bytearray(32000);capture(name+'-undo')
    r.dump('brush-after.bin',0xe000,0xe7ff)
    w('ui_custom_selected',0);w('pen_radius',0);state.update(custom_selected=False,pen_radius=0);r.call('toggle_ui');select(15);corners=[(0,0),(319,0),(319,199),(0,199)];shape(corners,15);doc=bytearray(document(corners,7,False));capture('full-page-freehand',visible=False);r.call('undo');doc=bytearray(32000);r.call('toggle_ui');capture('ui-restored')
    r.dump('capacity.bin',S['capacity'],S['capacity']+1);r.dump('history.bin',S['next_slot'],S['undo_count']+1);r.commands.append('quit');mon=r.out/'run.mon';mon.write_text('\n'.join(r.commands)+'\n')
    cmd=[VICE,'-default','-'+standard,'-warp','+sound','-directory',DATA,'-VICIIfilter','0','-moncommands',str(mon),'-initbreak','ready','-limitcycles','900000000']+(['-reu','-reusize',str(reu)] if reu else ['+reu'])
    with (r.out/'vice.log').open('w') as log:p=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=300)
    assert p.returncode==0,(r.out,p.returncode)
    im=Image.open(r.out/'calibration.png').convert('RGB');ox,oy=im.getbbox()[:2];palette=[im.getpixel((ox+2*(284+9*(c%4)),oy+170+8*(c//4))) for c in range(16)]
    for name,ed,ef in frames:
        assert (r.out/(name+'-doc.bin')).read_bytes()==ed,(standard,reu,name,'document')
        im=Image.open(r.out/(name+'.png')).convert('RGB')
        for y in range(200):
            for x in range(320):assert im.getpixel((ox+2*x,oy+y))==palette[(ef[y*160+x//2]>>(0 if x&1 else 4))&15],(standard,reu,name,x,y)
    assert (r.out/'brush-after.bin').read_bytes()==raw
    if reu==16384:
        assert int.from_bytes((r.out/'capacity.bin').read_bytes(),'little')==249
        assert int.from_bytes((r.out/'history.bin').read_bytes()[:2],'little')==248 and not int.from_bytes((r.out/'history.bin').read_bytes()[2:4],'little')
    result={'standard':standard,'reu_kb':reu,'passed':True,'exact_frames':len(frames),'upper_reu_wrap_verified':reu==16384};print('PASS paths',result,flush=True);return result

def main():
    import concurrent.futures
    profiles=[(s,k) for s in ('pal','ntsc') for k in (512,2048,16384)]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        runs=list(pool.map(lambda profile:suite(*profile),profiles))
    report={'prg_sha256':hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest(),'vice_binary_sha256':hashlib.sha256(Path(VICE).read_bytes()).hexdigest(),'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'runs':runs,'scope':'Exact preview/commit/undo for polygons and filled freehand, concavity/self-crossings, FG/BG/custom brushes, cancellation, full canvas and 16MB slot-248 wrap'}
    (B/'path-vice-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
