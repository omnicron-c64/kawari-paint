"""Independent logical-pixel oracle for the DPaint-style toolbox."""
def compose(document,ui,foreground=1,background=0,tool=0,eraser=False,reu=True,input_mode=1,brush_mode=0,brush_error=False,labels=None,brush_busy=False,custom_selected=False,builtin_shape=1,pen_radius=0,dotted=False,notice='',menu=0,air_density=1,joy_step=1,capacity=0,undo_count=0,total_slots=None,layer_active=0,layer_visible=1,layer_locked=0,layer_erase=False,shade_mode=False):
    from build import FONT
    from ui_assets import MENUS,POPUP_X
    out=bytearray(document)
    for y in range(200):
        for b in range(160):
            if not (14<=y<182 and 2<=b<137):out[y*160+b]=ui[y*160+b]
    def pixel(x,y,c):
        a=y*160+x//2;s=0 if x&1 else 4;out[a]=(out[a]&(255^(15<<s)))|(c<<s)
    def rect(x,y,w,h,c):
        for yy in range(y,y+h):
            for xx in range(x,x+w):pixel(xx,yy,c)
    def text(x,y,s,fg=15,bg=11):
        for ch in s:
            bits=FONT.get(ch,FONT[' '])
            for yy in range(5):
                for xx in range(4):pixel(x+xx,y+yy,fg if xx<3 and bits[yy*3+xx]=='1' else bg)
            x+=4
    rect(0,192,274,7,11)
    mode='SHADE' if shade_mode else 'BUSY' if brush_busy else 'JOB ERR' if brush_error==2 else 'TOO BIG' if brush_error else ('MATTE','COLOR','REPLACE')[brush_mode]
    text(6,193,mode)
    names=['CONTINUOUS','CUSTOM BRUSH','BRUSH PICKUP','STRAIGHT LINE','RECT OUTLINE','RECT FILLED','CIRCLE OUTLINE','ELLIPSE OUTLINE','FLOOD FILL','CIRCLE FILLED','ELLIPSE FILLED','CURVE','AIRBRUSH','POLY OUTLINE','POLY FILLED','FREEHAND FILLED']
    text(52,193,notice or ('ERASE PAINT' if eraser else 'DOTTED FREEHAND' if dotted and tool<2 else ('SPRAY '+str((1,4,8,16)[air_density])+' SIZE +/-' if tool==12 else names[tool])))
    text(222,193,'L'+str(layer_active+1)+' '+('V' if layer_visible&(1<<layer_active) else '-')+('K' if layer_locked&(1<<layer_active) else '-')+('E' if layer_erase else '-'))
    text(174,193,'JOY '+str(joy_step)+'PX' if input_mode else 'MOUSE')
    rect(290,153,6,6,foreground);rect(308,154,6,6,background);rect(258,194,4,2,5 if reu else 7)
    preset=11 if custom_selected or tool==1 else pen_radius+4 if builtin_shape==0 else pen_radius if builtin_shape==1 else builtin_shape+6
    for k in range(12):rect(288+10*(k%4),14+7*(k//4),2,5,3 if k==preset else 1)
    active=[1,1,10,2,6,6,7,8,4,7,8,3,5,9,9,1][tool]
    if tool<2 and dotted:active=0
    filled=tool in (5,9,10,14,15)
    for k in range(18):
        x=298+(k%2)*20;y=39+(k//2)*12
        rect(x,y,2,2,3 if k==active and not filled else 0);rect(x,y+8,2,2,3 if k==active and filled else 0)
    if menu:
        enabled=[{0,1,2,3,4,5,6,8},set(range(12)),{0,1,2,4},set(),{0,1,2,4,5},set(),{0,1,2,4,5,7,8,9},{0,2}]+[set(range(len(rows))) for rows in MENUS[8:]]
        x=POPUP_X[menu-1];rows=MENUS[menu-1];rect(x,11,116,len(rows)*8+4,0);rect(x+2,12,112,len(rows)*8+2,1)
        for i,row in enumerate(rows):text(x+4,14+8*i,row,0 if i in enabled[menu-1] else 12,1)
    if menu==9:
        text(248,22,'01' if reu else '00',0,1)
        for y,value in ((30,(capacity if total_slots is None else total_slots)*32),(38,capacity),(46,undo_count)):text(248,y,str(value).zfill(5),0,1)
    return out
