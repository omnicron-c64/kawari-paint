toggle_ui:
    jsr brush_preview_hide
    jsr layer_refresh
    lda #7
    jmp ui_module_call
; Packed rectangle for VRAM-only UI samples. X=start row, A=packed ink,
; ui_byte_x=byte column, ui_width=byte count, ui_height=row count.
ui_box:
    sta ui_color
ui_box_row:
    lda row_lo,x
    clc
    adc ui_byte_x
    sta $d039
    lda row_hi,x
    adc #0
    clc
    adc canvas_base
    sta $d03a
    lda #1
    sta $d03f
    ldy ui_width
    lda ui_color
ui_box_byte:
    sta $d03b
    dey
    bne ui_box_byte
    inx
    dec ui_height
    bne ui_box_row
    lda #0
    sta $d03f
    rts
reu_lamp:
render_status:
    jmp toolbox_status
toggle_brush_mode:
    jsr brush_preview_hide
    lda brush_mode
    clc
    adc #1
    cmp #3
    bcc brush_mode_next
    lda #0
brush_mode_next:
    sta brush_mode
    jmp render_status
render_brush_label:
    lda shade_mode
    beq render_regular_mode
    lda #<shade_caption
    sta ui_str
    lda #>shade_caption
    sta ui_str+1
    jmp ui_status_text
render_regular_mode:
    lda worker_busy
    beq label_not_busy
    lda #3
    bne label_index
label_not_busy:
    lda brush_error
    beq label_mode
    cmp #1
    beq label_size_error
    lda #4
    bne label_index
label_size_error:
    lda #2
    bne label_index
label_mode:
    lda brush_mode
    cmp #2
    bne label_index
    lda #5
label_index:
    asl a
    tax
    lda brush_label_ptrs,x
    sta ui_str
    lda brush_label_ptrs+1,x
    sta ui_str+1
    lda #3
    sta ui_text_x
    jmp ui_status_text
duplicate_nibble:
    sta temp
    asl a
    asl a
    asl a
    asl a
    ora temp
    rts
; UI hit testing only occurs on the initial press.
dispatch:
    jsr brush_preview_prepare
    lda input_lock
    beq dispatch_unlocked
    lda buttons
    bne dispatch_locked
    sta input_lock
    sta last_buttons
dispatch_locked:
    rts
dispatch_unlocked:
    jsr rotate_dispatch
    bcc dispatch_rotate_done
    jmp dispatch_exit
dispatch_rotate_done:
    jsr ui_resize_dispatch
    bcc dispatch_not_resizing
    jmp dispatch_exit
dispatch_not_resizing:
    jsr path_dispatch
    bcc dispatch_path_done
    jmp dispatch_exit
dispatch_path_done:
    jsr curve_dispatch
    bcc dispatch_curve_done
    jmp dispatch_exit
dispatch_curve_done:
    lda buttons
    bne dispatch_down
    lda preview_active
    beq dispatch_release
    jsr finish_gesture
dispatch_release:
    lda #0
    sta stroke
    sta last_buttons
    rts
dispatch_held:
    jmp dispatch_exit
dispatch_down:
    jsr ui_dispatch
    bcc dispatch_canvas
    jmp dispatch_exit
dispatch_canvas:
    lda stroke
    ora preview_active
    bne dispatch_valid
    jsr inside
    bcs dispatch_valid
    ; Keep geometric gestures clipped to their last valid endpoint.
    lda preview_active
    bne dispatch_held
    lda #0
    sta stroke
    jmp dispatch_exit
dispatch_valid:
    lda tool
    cmp #8
    bne dispatch_not_fill
    lda last_buttons
    bne dispatch_fill_exit
    jsr flood_fill
dispatch_fill_exit:
    jmp dispatch_exit
dispatch_not_fill:
    cmp #12
    bne dispatch_not_air
    jsr airbrush_paint
    jmp dispatch_exit
dispatch_not_air:
    cmp #2
    bcc dispatch_paint
    jsr geometry_drag
    jmp dispatch_exit
dispatch_paint:
    lda stroke
    bne dispatch_continue
    jsr snapshot
    lda #1
    sta stroke
    lda pointer_x
    sta draw_x
    lda pointer_x+1
    sta draw_x+1
    lda pointer_y
    sta draw_y
    jsr pencil
    jmp dispatch_exit
dispatch_continue:
    lda tool
    cmp #1
    bne dispatch_draw
    lda pointer_x
    cmp draw_x
    bne dispatch_draw
    lda pointer_x+1
    cmp draw_x+1
    bne dispatch_draw
    lda pointer_y
    cmp draw_y
    beq dispatch_exit
dispatch_draw:
    jsr pencil
dispatch_exit:
    lda buttons
    sta last_buttons
    rts
palette_click = ui_palette_click
toolbar = ui_panel_click
choose_brush:
    lda brush_valid
    beq choose_grab
    lda #1
    sta ui_custom_selected
    bne select_tool
choose_grab:
    lda #2
    bne select_tool
choose_line:
    lda #3
    bne select_tool
choose_rect:
    lda #4
    bne select_tool
choose_filled_circle:
    lda #9
    bne select_tool
choose_filled_ellipse:
    lda #10
    bne select_tool
choose_circle:
    lda #6
    bne select_tool
choose_ellipse:
    lda #7
    bne select_tool
choose_fill:
    lda #8
    bne select_tool
choose_filled_rect:
    lda #5
    bne select_tool
; Match DPaint's r/R distinction without changing the RECT button.
key_rect:
    jsr key_shift
    beq choose_filled_rect
    jmp choose_rect
key_shift:
    lda #$ff
    sta $dc02
    lda #$fd
    sta $dc00
    lda $dc01
    and #$80
    beq key_rect_filled
    lda #$bf
    sta $dc00
    lda $dc01
    and #$10
key_rect_filled:
    pha
    lda #$40
    sta $dc00
    lda #$c0
    sta $dc02
    pla
    rts
select_tool:
    sta tool
    cmp #12
    bne select_tool_normal
    jsr airbrush_options
select_tool_normal:
    lda #0
    sta rotation_mode
    jsr brush_preview_hide
    lda #0
    sta eraser
    sta brush_error
    sta ui_notice
    sta ui_notice+1
    sta ui_resize_armed
    sta ui_resize_drag
    jmp render_status
drawing_ink:
    lda buttons
    and #2
    sta shade_direction
    lda foreground
    sta ink
    lda eraser
    bne drawing_background
    lda buttons
    and #2
    beq drawing_ink_done
drawing_background:
    lda background
    sta ink
drawing_ink_done:
    rts
pencil:
    jsr drawing_ink
    lda ui_dotted
    beq pencil_continuous
    lda pointer_x
    sta px
    sta draw_x
    lda pointer_x+1
    sta px+1
    sta draw_x+1
    lda pointer_y
    sta py
    sta draw_y
    jmp dot
pencil_continuous:
    lda pointer_x
    sta target_x
    lda pointer_x+1
    sta target_x+1
    lda pointer_y
    sta target_y
    jmp line
; Signed 16-bit Bresenham. Includes both endpoints and all octants.
line:
    lda #1
    sta step_x
    sta step_y
    lda target_x
    sec
    sbc draw_x
    sta line_dx
    lda target_x+1
    sbc draw_x+1
    sta line_dx+1
    bpl line_x_positive
    lda #$ff
    sta step_x
    lda #0
    sec
    sbc line_dx
    sta line_dx
    lda #0
    sbc line_dx+1
    sta line_dx+1
line_x_positive:
    lda target_y
    sec
    sbc draw_y
    bcs line_y_down
    sta line_dy
    lda #$ff
    sta step_y
    jmp line_y_negative
line_y_down:
    eor #$ff
    clc
    adc #1
    sta line_dy
line_y_negative:
    lda #$ff
    ldx line_dy
    bne line_y_high
    lda #0
line_y_high:
    sta line_dy+1
    lda line_dx
    clc
    adc line_dy
    sta line_error
    lda line_dx+1
    adc line_dy+1
    sta line_error+1
line_loop:
    lda draw_x
    sta px
    lda draw_x+1
    sta px+1
    lda draw_y
    sta py
    jsr dot
    lda draw_x
    cmp target_x
    bne line_more
    lda draw_x+1
    cmp target_x+1
    bne line_more
    lda draw_y
    cmp target_y
    bne line_more
    rts
line_more:
    lda line_error
    asl a
    sta line_e2
    lda line_error+1
    rol a
    sta line_e2+1
    lda line_e2
    sec
    sbc line_dy
    lda line_e2+1
    sbc line_dy+1
    bvc line_compare_x
    eor #$80
line_compare_x:
    bmi line_test_y
    lda line_error
    clc
    adc line_dy
    sta line_error
    lda line_error+1
    adc line_dy+1
    sta line_error+1
    lda step_x
    bmi line_left
    inc draw_x
    bne line_test_y
    inc draw_x+1
    jmp line_test_y
line_left:
    lda draw_x
    bne line_left_low
    dec draw_x+1
line_left_low:
    dec draw_x
line_test_y:
    lda line_dx
    sec
    sbc line_e2
    lda line_dx+1
    sbc line_e2+1
    bvc line_compare_y
    eor #$80
line_compare_y:
    bpl line_step_y
    jmp line_loop
line_step_y:
    lda line_error
    clc
    adc line_dx
    sta line_error
    lda line_error+1
    adc line_dx+1
    sta line_error+1
    lda draw_y
    clc
    adc step_y
    sta draw_y
    jmp line_loop
; Clipping applies to every brush/shape sample before touching memory.
point_inside:
    lda px+1
    bmi point_out
    cmp #1
    bcc point_x_low
    bne point_out
    lda px
    cmp #64
    bcs point_out
point_x_low:
    lda py
    cmp #200
    bcs point_out
point_in:
    sec
    rts
point_out:
    clc
    rts
dot:
    lda fb_active
    beq dot_normal
    jmp (fb_dot_vector)
dot_normal:
    lda preview_mode
    bne dot_single
    lda tool
    cmp #1
    beq dot_custom
    cmp #9
    beq dot_single
    cmp #10
    beq dot_single
    lda ui_custom_selected
    beq dot_single
dot_custom:
    jmp stamp_brush
dot_single:
    lda preview_mode
    bne dot_clipped
    lda pen_radius
    bne dot_sized
    lda ui_builtin_shape
    bne dot_clipped
dot_sized:
    jmp sized_dot
dot_clipped:
    jsr point_inside
    bcc dot_done
    jmp plot
dot_done:
    rts
geometry_drag:
    lda preview_active
    beq geometry_begin
    lda #2
    sta preview_mode
    jsr draw_shape
    jmp geometry_endpoint
geometry_begin:
    lda #0
    sta curve_cache_valid
    jsr drawing_ink
    lda ink
    sta gesture_ink
    lda pointer_x
    sta anchor_x
    lda pointer_x+1
    sta anchor_x+1
    lda pointer_y
    sta anchor_y
    lda #1
    sta preview_active
geometry_endpoint:
    lda pointer_x
    sta end_x
    lda pointer_x+1
    sta end_x+1
    lda pointer_y
    sta end_y
    jsr pickup_check
    lda #1
    sta preview_mode
    jsr draw_shape
    lda #0
    sta preview_mode
    rts
finish_gesture:
    lda #2
    sta preview_mode
    jsr draw_shape
    lda #0
    sta preview_mode
    sta preview_active
    lda tool
    cmp #2
    bne finish_shape
    jmp capture_brush
finish_shape:
    jsr snapshot
    lda gesture_ink
    sta ink
    jmp draw_shape
shape_start:
    lda anchor_x
    sta draw_x
    lda anchor_x+1
    sta draw_x+1
    lda anchor_y
    sta draw_y
    lda end_x
    sta target_x
    lda end_x+1
    sta target_x+1
    lda end_y
    sta target_y
    rts
draw_shape:
    lda tool
    cmp #2
    bne draw_shape_valid
    lda pickup_invalid
    beq draw_shape_valid
    rts
draw_shape_valid:
    lda tool
    cmp #11
    bne draw_other_shape
    lda curve_stage
    bne draw_curve_shape
    jsr shape_start
    jmp line
draw_curve_shape:
    jmp draw_curve
draw_other_shape:
    lda tool
    cmp #9
    beq shape_circle
    cmp #6
    bne shape_not_circle
shape_circle:
    jmp draw_circle
shape_not_circle:
    cmp #10
    beq shape_ellipse
    cmp #7
    bne shape_not_ellipse
shape_ellipse:
    jmp draw_ellipse
shape_not_ellipse:
    cmp #5
    bne draw_outline_shape
    lda preview_mode
    bne draw_outline_shape
    jmp draw_filled_rect
draw_outline_shape:
    jsr shape_start
    lda tool
    cmp #3
    beq draw_line_shape
    ; Four edges; rectangle/grab share a reversible marquee.
    lda anchor_y
    sta target_y
    jsr line
    lda end_y
    sta target_y
    jsr line
    lda anchor_x
    sta target_x
    lda anchor_x+1
    sta target_x+1
    jsr line
    lda anchor_y
    sta target_y
draw_line_shape:
    jmp line
clear_canvas:
    jmp layer_clear
fill_document:
    sta clear_color
    lda #0
    sta ptr
    lda #$40
    sta ptr+1
    ldy #0
clear_loop:
    lda clear_color
    sta (ptr),y
    iny
    bne clear_loop
    inc ptr+1
    lda ptr+1
    cmp #$bd
    bne clear_loop
    rts
vram_undo:
    jsr worker_abort_if_busy
    lda vram_undo_valid
    bne vram_undo_read
    rts
vram_undo_read:
    lda #0
    sta vram_undo_valid
    sta $d039
    sta $d035
    sta ptr
    lda #$7d
    sta $d03a
    lda #1
    sta $d03f
    lda #$40
    sta ptr+1
    ldy #0
vram_undo_byte:
    lda $d03b
    sta (ptr),y
    iny
    bne vram_undo_byte
    inc ptr+1
    lda ptr+1
    cmp #$bd
    bne vram_undo_byte
    lda #0
    sta $d03f
    sta stroke
    jmp upload
; Read document pixel px,py into A. CPU shadow, never UI or stale VRAM.
read_pixel:
    ldy py
    lda px+1
    lsr a
    lda px
    ror a
    clc
    adc row_lo,y
    sta ptr
    lda row_hi,y
    adc #$40
    sta ptr+1
    ldy #0
    lda px
    and #1
    bne read_odd
    lda (ptr),y
    lsr a
    lsr a
    lsr a
    lsr a
    rts
read_odd:
    lda (ptr),y
    and #15
    rts
eyedropper:
    jsr inside
    bcc eyedropper_done
    lda pointer_x
    sta px
    lda pointer_x+1
    sta px+1
    lda pointer_y
    sta py
    jsr layer_read_visible
    sta foreground
    jmp render_status
eyedropper_done:
    rts
keyboard:
    jsr curve_escape
    lda worker_busy
    bne keyboard_busy
    lda preview_active
    bne keyboard_busy
    ; Deselect rows 6/7 first: otherwise Space on row 7 looks like fire.
    lda #$c0
    sta $dc00
    lda $dc00
    and #$1f
    cmp #$1f
    bne keyboard_busy
    lda $dc01
    and #$11
    cmp #$11
    beq keyboard_idle
keyboard_busy:
    lda #$40
    sta $dc00
    rts
keyboard_idle:
    lda #$ff
    sta $dc02
    ldx #0
    lda #0
    sta key_selected
key_scan:
    lda key_rows,x
    sta $dc00
    lda $dc01
    and key_masks,x
    bne key_next
    txa
    clc
    adc #1
    sta key_selected
    jmp key_restore
key_next:
    inx
    cpx #34
    bne key_scan
key_restore:
    lda #$40
    sta $dc00
    lda #$c0
    sta $dc02
    lda old_key
    cmp #255
    bne key_compare
    lda key_selected
    bne key_done
    sta old_key
    rts
key_compare:
    lda key_selected
    cmp old_key
    beq key_done
    sta old_key
    lda #0
    sta rotation_mode
    jsr brush_preview_hide
    jsr ui_close_menu
    lda key_selected
    asl a
    tax
    lda key_actions,x
    sta ptr
    lda key_actions+1,x
    sta ptr+1
    jmp (ptr)
key_done:
    rts
key_rows: .byte 253,251,247,127,251,253,251,251,253,253,247,251,247,191,239,247,239,223,223,247,251,247,253,223,223,191,254,254,254,254,127,127,239,127
key_masks: .byte 32,4,128,64,32,4,2,16,64,2,16,64,4,128,16,64,32,2,128,32,128,2,16,1,8,32,16,32,64,8,16,128,4,4
key_actions: .word key_done,ui_key_s,ui_key_d,choose_line,choose_curve,choose_fill,choose_airbrush,key_rect,key_circle,key_ellipse,choose_polygon,ui_key_b,ui_not_yet,ui_not_yet,ui_not_yet,ui_key_m,undo,ui_key_k,ui_open_color,eyedropper,ui_key_h,ui_key_x,ui_key_y,ui_key_z,grow_brush,shrink_brush,grow_brush,ui_key_f1,ui_key_f3,ui_key_f5,ui_key_f7,toggle_ui,ui_escape,ui_key_j,cycle_toggle
ui_visible: .byte 1
background: .byte 0
tool: .byte 0
preview_mode: .byte 0
preview_active: .byte 0
shadow_only: .byte 0
vram_undo_valid: .byte 0
target_x: .word 0
target_y: .byte 0
anchor_x: .word 0
anchor_y: .byte 0
end_x: .word 0
end_y: .byte 0
step_x: .byte 0
step_y: .byte 0
line_dx: .word 0
line_dy: .word 0
line_error: .word 0
line_e2: .word 0
ui_byte_x: .byte 0
ui_width: .byte 0
ui_height: .byte 0
ui_color: .byte 0
status_index: .byte 0
clear_color: .byte 0
key_selected: .byte 0
gesture_ink: .byte 0
brush_mode: .byte 0
brush_label_ptrs: .word ui_label_matte,ui_label_color,ui_label_size,ui_label_busy,ui_label_error,ui_label_replace
ui_label_matte: .text "MATTE"
.byte 0
ui_label_color: .text "COLOR"
.byte 0
ui_label_size: .text "TOO BIG"
.byte 0
ui_label_busy: .text "BUSY"
.byte 0
ui_label_error: .text "JOB ERR"
.byte 0
ui_label_replace: .text "REPLACE"
.byte 0
