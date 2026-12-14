fb_map_pointer:
    lda pointer_y
    sec
    sbc #18
    cmp #152
    bcs fb_map_invalid
    sta fb_map_y
    lda pointer_x
    sec
    sbc #140
    sta fb_map_x
    lda pointer_x+1
    sbc #0
    bne fb_map_reference
    lda fb_map_x
    cmp #128
    bcs fb_map_reference
    lsr fb_map_x
    lsr fb_map_x
    lsr fb_map_y
    lsr fb_map_y
    lda fb_scale
    cmp #8
    bne fb_map_zoom_doc
    lsr fb_map_x
    lsr fb_map_y
fb_map_zoom_doc:
    lda fb_map_x
    clc
    adc fb_origin_x
    sta fb_doc_x
    lda fb_origin_x+1
    adc #0
    sta fb_doc_x+1
    lda fb_map_y
    clc
    adc fb_origin_y
    sta fb_doc_y
    lda #2
    rts
fb_map_reference:
    lda pointer_x+1
    bne fb_map_invalid
    lda pointer_x
    sec
    sbc #4
    cmp #128
    bcs fb_map_invalid
    clc
    adc fb_ref_x
    sta fb_doc_x
    lda #0
    adc #0
    sta fb_doc_x+1
    lda fb_map_y
    clc
    adc fb_ref_y
    sta fb_doc_y
    lda #1
    rts
fb_map_invalid:
    lda #0
    rts
fb_mouse:
    lda buttons
    bne fb_mouse_down
    jsr fb_shape_finish
    lda #0
    sta fb_block_buttons
    sta fb_stroke
    sta fb_path_active
    sta fb_last_buttons
    rts
fb_mouse_down:
    lda fb_block_buttons
    bne fb_mouse_done
    lda pointer_y
    cmp #11
    bcs wide_fatbits_input_10
    jmp fb_mouse_header
wide_fatbits_input_10:
    lda pointer_x+1
    beq fb_mouse_canvas_test
    lda pointer_x
    cmp #24
    bcs fb_mouse_other
fb_mouse_canvas_test:
    lda pointer_y
    cmp #172
    bcc fb_mouse_below_controls
    jmp fb_mouse_controls
fb_mouse_below_controls:
    jsr fb_map_pointer
    cmp #2
    beq fb_mouse_paint
    cmp #1
    bne fb_mouse_other
    jsr fb_center_doc
    jmp fb_request_render
fb_mouse_paint:
    lda fb_view_ready
    beq fb_mouse_done
    lda tool
    cmp #3
    bcc fb_mouse_freehand_ink
    jsr fb_shape_drag
    jmp fb_mouse_painted
fb_mouse_freehand_ink:
    lda buttons
    and #1
    bne fb_mouse_ink_button
    lda #2
fb_mouse_ink_button:
    cmp fb_stroke_button
    beq fb_mouse_same_ink
    sta fb_stroke_button
    lda #0
    sta fb_stroke
    sta fb_path_active
fb_mouse_same_ink:
    jsr fb_paint
fb_mouse_painted:
    lda buttons
    sta fb_last_buttons
fb_mouse_done:
    rts
fb_mouse_other:
    lda fb_last_buttons
    bne fb_mouse_done
    lda pointer_x+1
    beq fb_mouse_done
    lda pointer_x
    cmp #24
    bcc fb_mouse_done
    lda pointer_y
    cmp #167
    bcc fb_mouse_toolbar
    cmp #199
    bcs fb_mouse_done
    jsr ui_palette_click
    lda buttons
    sta fb_last_buttons
    rts
fb_mouse_toolbar:
    cmp #110
    bcs fb_mouse_nav_toolbar
    jmp fb_tool_click
fb_mouse_nav_toolbar:
    cmp #110
    bcc fb_mouse_done
    cmp #122
    bcs wide_fatbits_input_9
    lda pointer_x
    cmp #44
    bcs fb_mouse_done
    jmp fb_grid_toggle
wide_fatbits_input_9:
    cmp #134
    bcs fb_mouse_undo_route
    lda pointer_x
    cmp #44
    bcc fb_mouse_exit
    jmp fb_zoom_toggle
fb_mouse_undo_route:
    cmp #146
    bcs fb_mouse_done
    lda pointer_x
    cmp #44
    bcs fb_mouse_done
    jmp fb_undo
fb_mouse_header:
    lda #1
    sta fb_handoff
fb_mouse_exit:
    jmp fb_signal_exit
fb_mouse_controls:
    cmp #182
    bcs fb_mouse_other
    lda pointer_x+1
    bne fb_mouse_done
    lda pointer_x
    cmp #22
    bcs wide_fatbits_input_17
    jmp fb_zoom_four
wide_fatbits_input_17:
    cmp #42
    bcs wide_fatbits_input_16
    jmp fb_zoom_eight
wide_fatbits_input_16:
    cmp #78
    bcs wide_fatbits_input_12
    jmp fb_grid_toggle
wide_fatbits_input_12:
    cmp #98
    bcs wide_fatbits_input_11
    jmp fb_pan_left
wide_fatbits_input_11:
    cmp #118
    bcs wide_fatbits_input_13
    jmp fb_pan_right
wide_fatbits_input_13:
    cmp #138
    bcs wide_fatbits_input_14
    jmp fb_pan_up
wide_fatbits_input_14:
    cmp #158
    bcs wide_fatbits_input_15
    jmp fb_pan_down
wide_fatbits_input_15:
    cmp #182
    bcc fb_mouse_layer_one
    cmp #206
    bcc fb_mouse_layer_two
    cmp #230
    bcc fb_mouse_layer_three
    lda #3
    jmp fb_select_layer
fb_mouse_layer_one:
    lda #0
    jmp fb_select_layer
fb_mouse_layer_two:
    lda #1
    jmp fb_select_layer
fb_mouse_layer_three:
    lda #2
    jmp fb_select_layer
fb_center_doc:
    lda fb_source_width
    lsr a
    sta fb_center_half
    lda fb_doc_x
    sec
    sbc fb_center_half
    sta fb_origin_x
    lda fb_doc_x+1
    sbc #0
    bpl fb_center_x_ok
    lda #0
    sta fb_origin_x
fb_center_x_ok:
    sta fb_origin_x+1
    lda fb_source_height
    lsr a
    sta fb_center_half
    lda fb_doc_y
    sec
    sbc fb_center_half
    bcs fb_center_y_ok
    lda #0
fb_center_y_ok:
    sta fb_origin_y
    rts
fb_zoom_four:
    lda #4
    sta fb_scale
    jmp fb_request_render
fb_zoom_eight:
    lda #8
    sta fb_scale
    jmp fb_request_render
fb_zoom_toggle:
    lda fb_scale
    cmp #4
    beq fb_zoom_eight
    bne fb_zoom_four
fb_grid_toggle:
    lda fb_grid
    eor #1
    sta fb_grid
    jmp fb_request_render
fb_pan_left:
    lda fb_origin_x
    ora fb_origin_x+1
    beq fb_pan_done
    lda fb_origin_x
    bne fb_pan_left_low
    dec fb_origin_x+1
fb_pan_left_low:
    dec fb_origin_x
    jmp fb_request_render
fb_pan_right:
    inc fb_origin_x
    bne fb_pan_right_ready
    inc fb_origin_x+1
fb_pan_right_ready:
    jmp fb_request_render
fb_pan_up:
    lda fb_origin_y
    beq fb_pan_done
    dec fb_origin_y
    jmp fb_request_render
fb_pan_down:
    inc fb_origin_y
    jmp fb_request_render
fb_pan_done:
    rts
fb_select_layer:
    sta layer_active
    jsr render_status
    jmp fb_request_render
fb_visibility:
    ldx layer_active
    lda ui_bit_masks,x
    eor layer_visible
    sta layer_visible
    jsr layer_dirty_all
    jsr layer_compose
    jsr render_status
    jmp fb_request_render
fb_lock:
    ldx layer_active
    lda ui_bit_masks,x
    eor layer_locked
    sta layer_locked
    jsr render_status
    jmp fb_request_render
fb_erase_toggle:
    lda layer_erase
    eor #1
    sta layer_erase
    jsr render_status
    jmp fb_request_render
fb_pick:
    jsr fb_map_pointer
    beq fb_pick_done
    jsr fb_sample_doc
    lda buttons
    and #2
    beq fb_pick_fg
    lda fb_color
    sta background
    jmp fb_pick_status
fb_pick_fg:
    lda fb_color
    sta foreground
fb_pick_status:
    jsr render_status
fb_pick_done:
    rts
fb_keyboard:
    ; 1351 buttons share keyboard column bits. Never interpret a paint press
    ; as M or a digit. Comma remains safe for foreground/background picking.
    lda buttons
    beq fb_keyboard_idle
    lda input_mode
    beq fb_keyboard_mouse_pick
    rts
fb_keyboard_mouse_pick:
    lda #$ff
    sta $dc02
    lda #$df
    sta $dc00
    lda $dc01
    and #$80
    bne fb_paint_key_none
    lda #6
    jmp fb_key_restore
fb_paint_key_none:
    lda #0
    jmp fb_key_restore
fb_keyboard_idle:
    lda input_mode
    beq fb_keyboard_scan_start
    lda joy
    and #$1f
    cmp #$1f
    beq fb_keyboard_scan_start
    rts
fb_keyboard_scan_start:
    lda #$ff
    sta $dc02
    ldx #0
fb_key_scan:
    lda fb_key_rows,x
    sta $dc00
    lda $dc01
    and fb_key_masks,x
    beq fb_key_found
    inx
    cpx #33
    bne fb_key_scan
    lda #0
    beq fb_key_restore
fb_key_found:
    lda fb_key_codes,x
fb_key_restore:
    sta fb_key
    lda #$40
    sta $dc00
    lda #$c0
    sta $dc02
    lda fb_key_old
    cmp #255
    bne fb_key_entry_released
    lda buttons
    beq fb_key_entry_no_buttons
    rts
fb_key_entry_no_buttons:
    lda fb_key
    beq fb_key_entry_release
    rts
fb_key_entry_release:
    lda #0
    sta fb_key_old
    rts
fb_key_entry_released:
    lda fb_key
    cmp fb_key_old
    bne fb_key_new
    cmp #14
    bcc fb_keyboard_done
    cmp #18
    bcs fb_keyboard_done
    dec fb_key_repeat
    bne fb_keyboard_done
fb_key_new:
    sta fb_key_old
    lda #4
    sta fb_key_repeat
    lda fb_key
    beq fb_keyboard_done
    cmp #14
    bcc fb_key_dispatch
    cmp #16
    bcs fb_key_dispatch
    jsr key_shift
    bne fb_key_dispatch
    lda fb_key
    clc
    adc #2
    sta fb_key
fb_key_dispatch:
    lda fb_key
    asl a
    tax
    lda fb_key_actions,x
    sta fb_key_jump+1
    lda fb_key_actions+1,x
    sta fb_key_jump+2
fb_key_jump:
    jmp $ffff
fb_keyboard_done:
    rts
fb_signal_exit:
    jsr fb_hover_hide
    jsr fb_cancel_shape
    lda #1
    sta fb_exit_requested
    rts
fb_key_layer_one:
    lda #0
    jmp fb_select_layer
fb_key_layer_two:
    lda #1
    jmp fb_select_layer
fb_key_layer_three:
    lda #2
    jmp fb_select_layer
fb_key_layer_four:
    lda #3
    jmp fb_select_layer
fb_center:
    lda #160
    sta fb_doc_x
    lda #0
    sta fb_doc_x+1
    lda #100
    sta fb_doc_y
    jsr fb_center_doc
    jmp fb_request_render
fb_key_rows: .byte $ef,$7f,$df,$df,$f7,$f7,$df,$ef,$df,$ef,$7f,$7f,$fd,$fd,$fe,$fe,$7f,$bf,$ef,$7f,$bf,$fe,$fb,$f7,$fb,$fb,$fd,$f7,$fe,$fe,$bf,$7f,$fe
fb_key_masks: .byte 16,128,8,1,4,64,128,64,4,2,1,8,1,8,4,128,2,64,128,16,32,2,4,128,2,16,64,16,16,32,16,4,64
fb_key_codes: .byte 1,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,1,3,1,19,20,21,22,23,24,25,26,0,27,28
fb_key_actions: .word fb_keyboard_done,fb_signal_exit,fb_zoom_four,fb_zoom_eight,fb_grid_toggle,fb_undo,fb_pick,fb_visibility,fb_lock,fb_erase_toggle,fb_key_layer_one,fb_key_layer_two,fb_key_layer_three,fb_key_layer_four,fb_pan_right,fb_pan_down,fb_pan_left,fb_pan_up,fb_center,fb_tool_key,fb_tool_key,fb_tool_key,fb_tool_key,fb_tool_key,fb_tool_key,fb_mode_key,fb_replace_key,cycle_toggle,fb_shade_key
fb_map_x: .byte 0
fb_map_y: .byte 0
fb_center_half: .byte 0

fb_shade_key:
    jsr key_shift
    beq fb_shade_key_done
    jmp shade_toggle
fb_shade_key_done:
    rts
