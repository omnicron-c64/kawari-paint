; Shared native UI/brush state and keyboard adapters.
ui_builtin_select:
    sta ui_selected_preset
    lda #0
    sta ui_custom_selected
    sta eraser
    sta ui_notice
    sta ui_notice+1
    sta ui_resize_armed
    lda ui_selected_preset
    cmp #4
    bcc ui_preset_round
    cmp #8
    bcs ui_preset_pattern
    and #3
    sta pen_radius
    lda #0
    beq ui_preset_shape
ui_preset_round:
    sta pen_radius
    lda #1
    bne ui_preset_shape
ui_preset_pattern:
    sec
    sbc #6
    pha
    lda #3
    sta pen_radius
    pla
ui_preset_shape:
    sta ui_builtin_shape
    lda tool
    cmp #1
    bne ui_preset_keep_tool
    lda #0
    sta tool
ui_preset_keep_tool:
    jmp render_status
ui_builtin_default:
    lda #4
    jmp ui_builtin_select
ui_choose_dotted:
    lda #1
    sta ui_dotted
    bne ui_choose_freehand
ui_choose_continuous:
    lda #0
    sta ui_dotted
ui_choose_freehand:
    lda ui_custom_selected
    beq ui_choose_builtin_tool
    lda brush_valid
    beq ui_choose_builtin_tool
    lda #1
    bne ui_freehand_select
ui_choose_builtin_tool:
    lda #0
ui_freehand_select:
    jmp select_tool
ui_mode_matte:
    lda #0
    beq ui_mode_set
ui_mode_color:
    lda #1
    bne ui_mode_set
ui_mode_replace:
    lda #2
ui_mode_set:
    pha
    jsr brush_preview_hide
    pla
    sta brush_mode
    lda #0
    sta shade_mode
    sta ui_notice
    sta ui_notice+1
    sta eraser
    jmp render_status
ui_toggle_erase:
    lda eraser
    eor #1
    sta eraser
    jmp render_status
ui_full_page:
    lda ui_visible
    beq ui_quiet_return
    jmp toggle_ui
ui_not_yet:
    lda #<ui_unavailable
    sta ui_notice
    lda #>ui_unavailable
    sta ui_notice+1
    jmp render_status
ui_quiet_return:
    rts
ui_key_s:
    jsr key_shift
    beq ui_full_page
    jmp ui_choose_dotted
ui_key_d:
    jsr key_shift
    beq ui_key_freefill
    jmp ui_choose_continuous
ui_key_freefill:
    jmp choose_freefill
ui_key_b:
    jsr key_shift
    beq ui_key_custom
    jmp choose_grab
ui_key_custom:
    jmp choose_brush
ui_key_z:
    jsr ui_require_custom
    bcs ui_z_custom
    jmp ui_not_yet
ui_z_custom:
    jsr key_shift
    bne ui_rotate_key
    jmp rotate_arm_checked
ui_rotate_key:
    jmp rotate_brush
ui_key_unsupported:
    jmp ui_not_yet
; Shifted input selectors leave plain M/J available for future DPaint tools.
ui_key_m:
    jsr key_shift
    bne ui_m_fatbits
    jmp choose_mouse
ui_m_fatbits:
    jmp fatbits_toggle
ui_key_j:
    jsr key_shift
    bne ui_key_unsupported
    jmp choose_joy
ui_key_f1:
    jsr key_shift
    bne ui_branch_0
    jmp ui_mode_color
ui_branch_0:
    jmp ui_mode_matte
ui_key_f3:
    jsr key_shift
    bne ui_f3_replace
    jmp joy_toggle
ui_f3_replace:
    jmp ui_mode_replace
ui_key_f5:
    jsr key_shift
    bne ui_shade_key
    jmp ui_not_yet
ui_shade_key:
    jmp shade_toggle
ui_key_f7:
    jmp ui_not_yet
ui_pen_mask:
    lda ui_builtin_shape
    beq ui_mask_yes
    cmp #1
    beq ui_mask_round
    cmp #2
    beq ui_mask_checker
    cmp #3
    beq ui_mask_diagonal
    lda pen_row
    cmp pen_radius
    beq ui_mask_yes
    lda pen_col
    cmp pen_radius
    beq ui_mask_yes
    clc
    rts
ui_mask_checker:
    lda pen_row
    eor pen_col
    and #1
    beq ui_mask_yes
    clc
    rts
ui_mask_diagonal:
    lda pen_row
    cmp pen_col
    beq ui_mask_yes
    clc
    rts
ui_mask_round:
    lda pen_radius
    asl a
    asl a
    asl a
    clc
    adc pen_row
    tax
    lda ui_round_masks,x
    ldx pen_col
    and ui_bit_masks,x
    beq ui_mask_no
ui_mask_yes:
    sec
    rts
ui_mask_no:
    clc
    rts
ui_resize_dispatch:
    lda ui_resize_armed
    bne ui_branch_1
    jmp ui_resize_no
ui_branch_1:
    lda ui_resize_drag
    bne ui_resize_active
    lda buttons
    bne ui_branch_2
    jmp ui_resize_no
ui_branch_2:
    jsr inside
    bcs ui_branch_3
    jmp ui_resize_no
ui_branch_3:
    lda pointer_x
    sta ui_resize_x
    lda pointer_x+1
    sta ui_resize_x+1
    lda pointer_y
    sta ui_resize_y
    lda #1
    sta ui_resize_drag
ui_resize_active:
    lda buttons
    bne ui_resize_sample
    sta ui_resize_armed
    sta ui_resize_drag
    sta ui_notice
    sta ui_notice+1
    jsr render_status
    sec
    rts
ui_resize_sample:
    lda pointer_x
    sec
    sbc ui_resize_x
    sta temp
    lda pointer_x+1
    sbc ui_resize_x+1
    bpl ui_resize_positive
    eor #$ff
    sta ui_resize_hi
    lda temp
    eor #$ff
    clc
    adc #1
    sta temp
    lda ui_resize_hi
    adc #0
ui_resize_positive:
    bne ui_resize_max
    lda temp
    cmp #6
    bcs ui_resize_max
    sta ui_resize_distance
    lda pointer_y
    sec
    sbc ui_resize_y
    bcs ui_resize_y_positive
    eor #$ff
    clc
    adc #1
ui_resize_y_positive:
    cmp ui_resize_distance
    bcs ui_resize_bound
    lda ui_resize_distance
ui_resize_bound:
    cmp #6
    bcs ui_resize_max
    clc
    adc #1
    lsr a
    jmp ui_resize_apply
ui_resize_max:
    lda #3
ui_resize_apply:
    cmp pen_radius
    beq ui_resize_consumed
    sta pen_radius
    jsr render_status
ui_resize_consumed:
    sec
    rts
ui_resize_no:
    clc
    rts
ui_menu: .byte 0
ui_notice: .word 0
ui_action: .word 0
ui_custom_selected: .byte 0
ui_builtin_shape: .byte 1
ui_dotted: .byte 0
ui_selected_preset: .byte 4
ui_resize_armed: .byte 0
ui_resize_drag: .byte 0
ui_resize_x: .word 0
ui_resize_y: .byte 0
ui_resize_distance: .byte 0
ui_click_index: .byte 0
ui_click_x: .byte 0
ui_click_y: .byte 0
ui_round_masks: .byte 1,0,0,0,0,0,0,0,2,7,2,0,0,0,0,0,14,31,31,31,14,0,0,0,28,62,127,127,127,62,28,0
ui_bit_masks: .byte 1,2,4,8,16,32,64,128

toolbox_status:
    lda worker_lease
    ora geometry_lease
    beq ui_branch_4
    jmp ui_status_return
ui_branch_4:
    lda ui_visible
    bne ui_branch_5
    jmp ui_status_return
ui_branch_5:
    lda #0
    sta ui_byte_x
    lda #137
    sta ui_width
    lda #7
    sta ui_height
    lda #$bb
    ldx #192
    jsr ui_box
    jsr render_brush_label
    lda ui_notice
    ora ui_notice+1
    beq ui_tool_caption
    lda ui_notice
    sta ui_str
    lda ui_notice+1
    sta ui_str+1
    jmp ui_tool_caption_ready
ui_tool_caption:
    lda tool
    asl a
    tax
    lda ui_tool_names,x
    sta ui_str
    lda ui_tool_names+1,x
    sta ui_str+1
    lda tool
    cmp #2
    bcs ui_tool_caption_normal
    lda ui_dotted
    beq ui_tool_caption_normal
    lda #<ui_dot_name
    sta ui_str
    lda #>ui_dot_name
    sta ui_str+1
ui_tool_caption_normal:
    jsr air_caption
    lda eraser
    beq ui_tool_caption_ready
    lda #<ui_erase_name
    sta ui_str
    lda #>ui_erase_name
    sta ui_str+1
ui_tool_caption_ready:
    lda #26
    sta ui_text_x
    jsr ui_status_text
    lda #87
    sta ui_text_x
    lda input_mode
    beq ui_caption_mouse
    lda #<ui_joy_text
    ldx #>ui_joy_text
    bne ui_caption_input
ui_caption_mouse:
    lda #<ui_mouse_text
    ldx #>ui_mouse_text
ui_caption_input:
    sta ui_str
    stx ui_str+1
    jsr ui_status_text
    jsr layer_status
    lda #3
    sta ui_width
    lda #6
    sta ui_height
    lda #145
    sta ui_byte_x
    lda foreground
    jsr duplicate_nibble
    ldx #153
    jsr ui_box
    lda #3
    sta ui_width
    lda #6
    sta ui_height
    lda #154
    sta ui_byte_x
    lda background
    jsr duplicate_nibble
    ldx #154
    jsr ui_box
    lda #129
    sta ui_byte_x
    lda #2
    sta ui_width
    sta ui_height
    lda #$77
    ldx reu_present
    beq ui_status_reu
    lda #$55
ui_status_reu:
    ldx #194
    jsr ui_box
    jsr ui_status_presets
    jsr ui_status_tools
    jmp ui_menu_render
ui_status_return:
    rts
ui_status_tools:
    ldx tool
    lda ui_tool_cells,x
    sta ui_active_cell
    cpx #2
    bcs ui_status_shape
    lda ui_dotted
    beq ui_status_shape
    lda #0
    sta ui_active_cell
ui_status_shape:
    lda #0
    sta ui_active_half
    lda tool
    cmp #14
    bcs ui_status_filled
    cmp #5
    beq ui_status_filled
    cmp #9
    bcc ui_status_start
    cmp #11
    bcs ui_status_start
ui_status_filled:
    inc ui_active_half
ui_status_start:
    lda #0
    sta status_index
ui_status_icon:
    ldx status_index
    txa
    and #1
    beq ui_status_left
    lda #159
    bne ui_status_x
ui_status_left:
    lda #149
ui_status_x:
    sta ui_byte_x
    lda #1
    sta ui_width
    lda #2
    sta ui_height
    lda status_index
    lsr a
    sta temp
    asl a
    clc
    adc temp
    asl a
    asl a
    clc
    adc #39
    sta ui_marker_y
    tax
    lda #0
    ldy ui_active_half
    bne ui_status_top
    lda status_index
    cmp ui_active_cell
    bne ui_status_top_black
    lda #$33
    bne ui_status_top
ui_status_top_black:
    lda #0
ui_status_top:
    jsr ui_box
    lda #2
    sta ui_height
    lda ui_marker_y
    clc
    adc #8
    tax
    lda #0
    ldy ui_active_half
    beq ui_status_bottom
    lda status_index
    cmp ui_active_cell
    bne ui_status_bottom_black
    lda #$33
    bne ui_status_bottom
ui_status_bottom_black:
    lda #0
ui_status_bottom:
    jsr ui_box
    inc status_index
    lda status_index
    cmp #18
    bne ui_status_icon
    rts
ui_active_cell: .byte 1
ui_active_half: .byte 0
ui_marker_y: .byte 0

ui_resize_hi: .byte 0

ui_key_k:
    jsr key_shift
    bne ui_k_unavailable
    jmp clear_canvas
ui_k_unavailable:
    jmp ui_not_yet

ui_key_x:
    jsr ui_require_custom
    bcs ui_x_custom
    jmp ui_not_yet
ui_x_custom:
    jsr key_shift
    beq ui_double_x
    jmp flip_brush_x
ui_key_y:
    jsr ui_require_custom
    bcs ui_y_custom
    jmp ui_not_yet
ui_y_custom:
    jsr key_shift
    beq ui_double_y
    jmp flip_brush_y
ui_double_x:
    lda brush_width
    asl a
    sta new_width
    lda brush_height
    sta new_height
    jmp resize_brush
ui_double_y:
    lda brush_width
    sta new_width
    lda brush_height
    asl a
    sta new_height
    jmp resize_brush

ui_magnify_click:
    jmp fatbits_toggle
