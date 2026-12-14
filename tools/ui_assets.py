"""Original pixel icons laid out after the supplied Deluxe Paint reference."""
from PIL import Image,ImageDraw
TOOLS=['DOTS','CONTINUOUS','LINE','CURVE','FILL','AIRBRUSH','RECTANGLE','CIRCLE','ELLIPSE','POLYGON','PICKUP','TEXT','GRID','SYMMETRY','MAGNIFY','ZOOM','UNDO','CLR']
ENABLED={0,1,2,3,4,5,6,7,8,9,10,12,14,15,16,17}
MENU_X=[40,76,104,128,152,180,212,100]
POPUP_X=[40,76,104,128,152,180,204,100]
MENUS=[['LOAD','SAVE','UNDO       U','CLEAR      K','SHOW PAGE  S','LAYERS','EXPORT KWP1','SCREEN FORMAT','ABOUT'],['STORE SPARE','PICK UP    B','HALF       H','DOUBLE   SH-H','FLIP X','FLIP Y','ROTATE     Z','RESTORE SPARE','LOAD BRUSH','SAVE BRUSH','HANDLE','BUILT-IN'],['MATTE     F1','COLOR     F2','REPLACE   F3','SMEAR','SHADE     F5','BLEND     F6','CYCLE     F7','SMOOTH    F8'],['ANIMBRUSH','LOAD ANIM','SAVE ANIM','MOVE','FRAMES','CONTROL'],['PALETTE    P','RANGES','CYCLE','COLOR SET','BG TO FG','SWAP BG FG','REMAP'],['STENCIL','LIGHT TABLE','BACKGROUND','ANTIALIAS','PROCESS','TRANSLUCENCY','PERSPECTIVE'],['1351 MOUSE','JOYSTICK','ERASE PAINT','COORDS','CACHE DISK TOOLS','NO ICONS','AUTOGRID','REU INFO / RESCAN','KEYBOARD SHORTCUTS','JOYSTICK SPEED'],['SOLID','PATTERN','GRADIENT']]
MENUS += [
 ['REU INFORMATION','FOUND:','SIZE KB:','SLOTS:','UNDO USED:','LAYERS RESERVED: 4','ARENA: 448 KB','REFRESH INFO','BACK'],
 ['SH-M MOUSE / SH-J JOY','F4 SLOW / FAST JOYSTICK','S DOT / D CONTINUOUS','SH-D FILLED FREEHAND','V LINE / Q CURVE','F FILL / A AIRBRUSH','M FATBITS / +/- 4X 8X','SH: FILLED SHAPES','W POLY / SH-W FILL','B GRAB / SH-B RESTORE','COMMA EYEDROPPER','NEXT PAGE'],
 ['F1 MATTE F2 COLOR','F3 REPLACE U UNDO','SH-K CLEAR / P COLOR','+/- BRUSH SIZE','H HALF / SH-H DOUBLE','X/Y FLIP Z ROTATE 90','SH-Z CORNER / SH-X Y SIZE','SPACE HIDE / SHOW UI','RUN-STOP CANCEL','BRUSH LIMIT 1536 BYTES','64X48 OR 48X64 MAX','BACK'],
 ['JOYSTICK SPEED','SLOW: 1 PX/FRAME','MEDIUM: 2 PX/FRAME','FAST: 4 PX/FRAME','F4 SLOW / FAST JOYSTICK','BACK'],
 ['KAWARI PAINT 0.16.0','320X200 / 16 COLORS','KAWARI 1.20+','512KB REU REQUIRED','BRUSH LIMIT 1536 BYTES','64X48 OR 48X64 MAX','Z ROTATES 90 DEGREES','BACK']]
POPUP_X += [164,104,104,104,104]

def make_ui(palette,font):
    im=Image.new('P',(320,200),11);rgb=[int(c[i:i+2],16) for c in palette for i in (1,3,5)];im.putpalette(rgb+[0]*(768-len(rgb)));d=ImageDraw.Draw(im)
    def text(x,y,s,c=0):
        for ch in s:
            for n,b in enumerate(font.get(ch,font[' '])):
                if b=='1':d.point((x+n%3,y+n//3),fill=c)
            x+=4
    d.rectangle((0,0,319,10),fill=1);text(4,3,'KAWARI')
    for x,label in zip(MENU_X,('PICTURE','BRUSH','MODE','ANIM','COLOR','EFFECT','PREFS')):text(x+2,3,label)
    d.rectangle((3,13,274,182),fill=15);d.rectangle((4,14,273,181),fill=0)
    d.rectangle((276,12,319,199),fill=1)
    for k in range(12):
        x=280+(k%4)*10;y=13+(k//4)*7
        if k<8:
            r=k%4
            if k==0:d.point((x+4,y+3),fill=0)
            elif k<4:d.ellipse((x+4-r,y+3-r,x+4+r,y+3+r),fill=0)
            else:d.rectangle((x+4-r,y+3-r,x+4+max(1,r),y+3+max(1,r)),fill=0)
        elif k==11:
            d.rectangle((x+1,y+1,x+7,y+5),outline=12);d.point((x+3,y+3),fill=12)
        else:
            for yy in range(7):
                for xx in range(7):
                    if (k==8 and (xx^yy)&1==0) or (k==9 and xx==yy) or (k==10 and (xx==3 or yy==3)):d.point((x+1+xx,y+yy),fill=0)
    for k in range(18):
        x=280+(k%2)*20;y=38+(k//2)*12;c=0 if k in ENABLED else 12
        d.rectangle((x,y,x+19,y+11),outline=0)
        def line(points,fill=c):d.line([(x+a,y+b) for a,b in points],fill=fill)
        def rect(box,filled=False,fill=c):d.rectangle(tuple((x if i%2==0 else y)+v for i,v in enumerate(box)),fill=fill if filled else None,outline=fill)
        def oval(box,filled=False,fill=c):d.ellipse(tuple((x if i%2==0 else y)+v for i,v in enumerate(box)),fill=fill if filled else None,outline=fill)
        if k==0:
            for a,b in ((4,2),(8,4),(6,7),(13,8)):d.point((x+a,y+b),fill=c)
        elif k==1:
            line([(3,8),(5,3),(8,6),(11,2),(14,5)]);line([(18,1),(1,10)],12);rect((12,8,16,9),True,c)
        elif k==2:line([(3,9),(14,2)])
        elif k==3:line([(3,9),(4,5),(7,2),(11,2),(15,5),(16,9)])
        elif k==4:
            line([(4,4),(8,1),(13,4),(9,7),(4,4)]);line([(4,4),(3,9),(7,9)]);d.point((x+14,y+8),fill=c)
        elif k==5:
            rect((3,4,7,8));line([(6,3),(10,3)]);
            for a,b in ((12,2),(15,3),(11,5),(15,6),(12,8)):d.point((x+a,y+b),fill=c)
        elif k in (6,7,8):
            line([(18,1),(1,10)],12)
            if k==6:rect((3,2,9,5));rect((11,7,16,9),True)
            elif k==7:oval((3,1,8,6));oval((12,6,17,10),True)
            else:oval((2,2,10,5));oval((10,7,17,9),True)
        elif k==9:
            line([(18,1),(1,10)],12);line([(3,5),(4,1),(9,4),(3,5)])
            d.polygon([(x+a,y+b) for a,b in ((11,7),(14,5),(17,7),(15,10),(11,9))],fill=c)
        elif k==10:
            for points in (((3,4),(3,2),(6,2)),((12,2),(15,2),(15,4)),((15,7),(15,9),(12,9)),((6,9),(3,9),(3,7))):line(points)
        elif k==11:text(x+6,y+3,'A',c)
        elif k==12:
            rect((3,2,15,9));line([(7,2),(7,9)]);line([(11,2),(11,9)]);line([(3,5),(15,5)])
        elif k==13:
            line([(9,1),(9,10)]);line([(3,5),(15,5)]);oval((6,2,12,8))
        elif k==14:oval((3,1,12,7));line([(11,7),(16,10)])
        elif k==15:rect((3,2,14,9));rect((6,4,11,7));line([(14,8),(17,10)])
        elif k==16:line([(15,7),(13,3),(7,2),(3,5),(7,5)]);line([(3,5),(4,1)])
        else:text(x+3,y+4,'CLR',c)
    text(280,150,'F');text(300,150,'B');d.ellipse((288,151,297,160),fill=0,outline=0);d.rectangle((306,153,315,160),fill=0,outline=0)
    for k in range(16):
        x=280+(k%4)*9;y=167+(k//4)*8
        d.rectangle((x,y,x+8,y+7),fill=0);d.rectangle((x+1,y+1,x+7,y+6),fill=k)
    d.line((0,184,274,184),fill=15);text(6,186,'MODE',15);text(52,186,'TOOL',15);text(230,186,'V0.15.0',15);text(6,193,'MATTE',15);text(52,193,'CONTINUOUS',15);text(174,193,'JOYSTICK',15)
    return im

def font_bytes(font):
    return b''.join(int(font.get(chr(ch),font[' ']),2).to_bytes(2,'little') for ch in range(32,96))
