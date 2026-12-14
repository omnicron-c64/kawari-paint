from pathlib import Path
import sys
sys.path.insert(0,'Dev/kawari-paint/tools')
from ui_assets import MENUS,MENU_X,POPUP_X,TOOLS
p=Path(__file__).resolve().parents[1]
strings={};lines=[]
def label(text):
 if text not in strings:
  name='ui_string_'+str(len(strings));strings[text]=name;lines.extend([name+':', '.text '+repr(text).replace("'",'"'),'.byte 0'])
 return strings[text]
def ptrtable(name,seq):return name+': .word '+','.join(seq)+'\n'
icontexts=[name if k in {0,1,2,3,4,5,6,7,8,9,10,12,14,15,16,17} else name+' NOT YET' for k,name in enumerate(TOOLS)]
labels=[[label(t) for t in menu] for menu in MENUS[:8]]
iconnames=[label(t) if k in {0,1,2,3,4,5,6,7,8,9,10,12,14,15,16,17} else 'ui_unavailable' for k,t in enumerate(icontexts)]
toolnames=[label(t) for t in ('CONTINUOUS','CUSTOM BRUSH','BRUSH PICKUP','STRAIGHT LINE','RECT OUTLINE','RECT FILLED','CIRCLE OUTLINE','ELLIPSE OUTLINE','FLOOD FILL','CIRCLE FILLED','ELLIPSE FILLED','CURVE','AIRBRUSH','POLY OUTLINE','POLY FILLED','FREEHAND FILLED')]
actions=[['disk_load','disk_save','undo','clear_canvas','ui_full_page','layers_panel','export_file','0','ui_about'],['brush_store_spare','choose_grab','ui_half_custom','ui_double_custom','flip_brush_x','flip_brush_y','rotate_brush','brush_restore_spare','brush_file_load','brush_file_save','brush_handle_dialog','ui_builtin_default'],['ui_mode_matte','ui_mode_color','ui_mode_replace','0','shade_toggle','0','0','0'],['0']*6,['palette_editor','palette_editor','cycle_toggle','0']+['ui_copy_bg','ui_swap_colors','0'],['0']*7,['choose_mouse','choose_joy','ui_toggle_erase','0','preload_tools','toggle_ui','0','prefs_reu','prefs_help','prefs_speed'],['ui_fill_solid','0','ui_fill_gradient']]
actions += [['ui_quiet_return']*7+['prefs_rescan','ui_quiet_return'],['prefs_help_next']*12,['ui_quiet_return']*12,['ui_quiet_return','joy_slow','joy_medium','joy_fast','joy_toggle','ui_quiet_return'],['ui_quiet_return']*8]
extra_strings=[]
extra_names={}
for menu in MENUS[8:]:
 group=[]
 for text in menu:
  if text not in extra_names:
   name='pref_string_'+str(len(extra_strings));extra_strings.append((name,text));extra_names[text]=name
  group.append(extra_names[text])
 labels.append(group)
# New text is resident in otherwise unused low RAM and the two spare pages.
# $02e0-$0333 and vectors $fffa-$ffff are deliberately excluded.
bins=[bytearray(),bytearray(),bytearray(),bytearray()];limits=[224,256,216,2000];bases=[0x200,0xcf00,0xff00,0]
equates=[]
for name,text in extra_strings:
 raw=text.encode('ascii')+bytes([0]);i=next(i for i in range(4) if len(bins[i])+len(raw)<=limits[i])
 if i<3:equates.append(name+' = $'+format(bases[i]+len(bins[i]),'04x'))
 else:equates.append(name+' = prefs_text_tail+'+str(len(bins[i])))
 bins[i].extend(raw)
for i,raw in enumerate(bins):(p/('build/extra-strings-'+str(i)+'.bin')).write_bytes(raw)
lines += equates

extra={'ui_unavailable':'NOT YET','ui_path_limit':'PATH LIMIT: CANCELLED','ui_resize_hint':'RESIZE BRUSH: DRAG','ui_dot_name':'DOTTED FREEHAND','ui_mouse_text':'MOUSE','ui_joy_text':'JOY 1PX'}
for k,v in extra.items():lines.extend([k+':','.text '+repr(v).replace("'",'"'),'.byte 0'])
(p/'build/ui-data.inc').write_text('\n'.join(lines)+'\nui_erase_name = '+strings['ERASE PAINT']+'\n'+ptrtable('ui_icon_names',iconnames)+ptrtable('ui_tool_names',toolnames))
(p/'build/ui-actions.inc').write_text(ptrtable('ui_menu_actions',[x for a in actions for x in a]))
(p/'build/ui-tables.inc').write_text(ptrtable('ui_menu_labels',[x for a in labels for x in a])+'ui_menu_enabled: .byte '+','.join('0' if x=='0' else '1' for a in actions for x in a)+'\n'+'ui_menu_offsets: .byte '+','.join(str(sum(map(len,MENUS[:i]))) for i in range(len(MENUS)))+'\n'+'ui_header_x: .byte '+','.join(map(str,MENU_X))+'\nui_popup_x: .byte '+','.join(map(str,POPUP_X))+'\nui_menu_counts: .byte '+','.join(str(len(m)) for m in MENUS)+'\nui_tool_cells: .byte 1,1,10,2,6,6,7,8,4,7,8,3,5,9,9,1\nui_icon_tools: .byte 0,0,3,11,8,12,4,6,7,13,2,255,255,255,255,255,254,253\nui_icon_filled: .byte 0,15,3,11,8,12,5,9,10,14,2,255,255,255,255,255,254,253\nui_font:\n.incbin "build/font3x5.bin"\n')
# Preserve generator for deterministic normal builds.

with (p/'build/ui-data.inc').open('a') as f:
 f.write('air_squares: .word '+','.join(str(i*i) for i in range(17))+'\n')
 f.write('air_caption_ptrs: .word air_caption_0,air_caption_1,air_caption_2,air_caption_3\n')
 for i,n in enumerate((1,4,8,16)):f.write('air_caption_'+str(i)+': .text "SPRAY '+str(n)+' SIZE +/-"\n.byte 0\n')
