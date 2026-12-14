; Toolbox event routing. C=1 consumes a UI click; C=0 is artwork.
ui_dispatch:
    lda ui_visible
    beq ui_not_consumed
    lda ui_menu
    bne ui_modal
    jsr inside
    bcs ui_not_consumed
ui_modal:
    lda last_buttons
    beq ui_new_click
    lda ui_menu
    beq ui_not_consumed
    bne ui_consumed
ui_new_click:
    lda pointer_y
    cmp #11
    bcc ui_header_click
    lda ui_menu
    beq ui_panel_route
    jsr ui_menu_click
    sec
    rts
ui_panel_route:
    lda pointer_x+1
    beq ui_consumed
    lda pointer_x
    cmp #24
    bcc ui_consumed
    jsr ui_panel_click
ui_consumed:
    sec
    rts
ui_not_consumed:
    clc
    rts
ui_header_click:
    lda pointer_x+1
    bne ui_consumed
    lda pointer_x
    cmp #40
    bcc ui_consumed
    ldx #7
ui_header_find:
    dex
    cmp ui_header_x,x
    bcc ui_header_find
    inx
    txa
    cmp ui_menu
    bne ui_header_open
    lda #0
ui_header_open:
    pha
    lda #0
    sta rotation_mode
    jsr ui_close_menu
    jsr brush_preview_hide
    pla
    sta ui_menu
    lda #0
    sta ui_notice
    sta ui_notice+1
    jsr ui_menu_render
    sec
    rts
ui_panel_click:
    lda pointer_y
    cmp #13
    bcc ui_panel_done
    cmp #34
    bcc ui_preset_click
    cmp #38
    bcc ui_panel_done
    cmp #146
    bcc ui_icon_click
    cmp #167
    bcc ui_panel_done
    cmp #199
    bcs ui_panel_done
    jmp ui_palette_click
ui_panel_done:
    rts
ui_preset_click:
    sec
    sbc #13
    ldx #0
ui_preset_row:
    cmp #7
    bcc ui_preset_column
    sbc #7
    inx
    inx
    inx
    inx
    bne ui_preset_row
ui_preset_column:
    stx ui_click_index
    lda pointer_x
    sec
    sbc #24
ui_preset_col_loop:
    cmp #10
    bcc ui_preset_found
    sbc #10
    inc ui_click_index
    bne ui_preset_col_loop
ui_preset_found:
    lda ui_click_index
    cmp #12
    bcs ui_panel_done
    cmp #11
    bne ui_builtin_found
    jmp choose_brush
ui_builtin_found:
    jsr ui_builtin_select
    lda buttons
    and #2
    beq ui_panel_done
    lda #1
    sta ui_resize_armed
    sta input_lock
    lda #<ui_resize_hint
    sta ui_notice
    lda #>ui_resize_hint
    sta ui_notice+1
    jmp render_status
ui_icon_click:
    sec
    sbc #38
    ldx #0
ui_icon_row:
    cmp #12
    bcc ui_icon_col
    sbc #12
    inx
    inx
    bne ui_icon_row
ui_icon_col:
    sta ui_click_y
    lda pointer_x
    sec
    sbc #24
    cmp #20
    bcc ui_icon_index
    sbc #20
    inx
ui_icon_index:
    sta ui_click_x
    stx ui_click_index
    lda #0
    sta ui_resize_armed
    cpx #14
    bne wide_toolbox_events_2
    jmp ui_magnify_click
wide_toolbox_events_2:
    cpx #15
    bne wide_toolbox_events_3
    jmp ui_magnify_click
wide_toolbox_events_3:
    cpx #12
    bne wide_toolbox_events_4
    jmp ui_magnify_click
wide_toolbox_events_4:
    cpx #16
    beq ui_undo_click
    cpx #17
    beq ui_clear_click
    cpx #0
    beq ui_dotted_click
    cpx #1
    beq ui_continuous_click
    lda buttons
    and #2
    beq ui_icon_left
    cpx #4
    beq ui_shape_options
    cpx #2
    bne ui_icon_left
    jmp ui_not_yet
ui_icon_left:
    cpx #6
    bcc ui_icon_plain
    cpx #10
    bcs ui_icon_plain
    lda buttons
    and #2
    beq ui_shape_half
ui_shape_options:
    lda #8
    jmp ui_header_open
ui_shape_half:
    ; Top-left / bottom-right diagonal hit regions, 20x12 pixels.
    lda ui_click_y
    asl a
    clc
    adc ui_click_x
    cmp #20
    bcc ui_icon_plain
    lda ui_icon_filled,x
    jmp ui_icon_select
ui_icon_plain:
    lda ui_icon_tools,x
ui_icon_select:
    cmp #255
    beq ui_icon_disabled
    jmp select_tool
ui_dotted_click:
    jmp ui_choose_dotted
ui_continuous_click:
    lda ui_click_y
    asl a
    clc
    adc ui_click_x
    cmp #20
    bcc ui_continuous_go
    jmp choose_freefill
ui_continuous_go:
    jmp ui_choose_continuous
ui_undo_click:
    jmp undo
ui_clear_click:
    jmp clear_canvas
ui_icon_disabled:
    txa
    asl a
    tax
    lda ui_icon_names,x
    sta ui_notice
    lda ui_icon_names+1,x
    sta ui_notice+1
    jmp render_status
ui_close_menu:
    lda ui_menu
    bne ui_branch_6
    jmp ui_panel_done_far
ui_branch_6:
    jmp menu_restore
ui_menu_click:
    ldx ui_menu
    dex
    lda pointer_x+1
    bne ui_menu_outside
    lda pointer_x
    sec
    sbc ui_popup_x,x
    bcc ui_menu_outside
    cmp #116
    bcs ui_menu_outside
    lda pointer_y
    sec
    sbc #14
    bcc ui_menu_outside
    lsr a
    lsr a
    lsr a
    cmp ui_menu_counts,x
    bcs ui_menu_outside
    sta ui_click_index
    lda ui_menu_offsets,x
    clc
    adc ui_click_index
    asl a
    tax
    lda ui_menu_actions,x
    sta ui_action
    lda ui_menu_actions+1,x
    sta ui_action+1
    jsr ui_close_menu
    lda ui_action
    ora ui_action+1
    beq ui_menu_disabled
    jmp (ui_action)
ui_menu_disabled:
    jsr ui_not_yet
    sec
    rts
ui_menu_outside:
    jsr ui_close_menu
    sec
    rts

ui_status_presets:
    lda module_error
    bne ui_presets_error
    lda #8
    jmp ui_module_call
ui_presets_error:
    rts
ui_key_h:
    jsr key_shift
    beq ui_key_double
    lda ui_custom_selected
    bne ui_half_custom
    lda tool
    cmp #1
    beq ui_half_custom
    lsr pen_radius
    jmp render_status
ui_key_double:
    lda ui_custom_selected
    bne ui_double_custom
    lda tool
    cmp #1
    beq ui_double_custom
    lda pen_radius
    asl a
    clc
    adc #1
    cmp #4
    bcc ui_double_builtin
    lda #3
ui_double_builtin:
    sta pen_radius
    jmp render_status
ui_half_custom:
    lda #5
    jmp transform_brush
ui_double_custom:
    lda #4
    jmp transform_brush


gradient_prepare_rect:
    lda anchor_x
    sta gradient_min
    lda anchor_x+1
    sta gradient_min+1
    lda end_x
    sta gradient_max
    lda end_x+1
    sta gradient_max+1
    lda gradient_mode
    cmp #2
    bne gradient_sort
    lda anchor_y
    sta gradient_min
    lda end_y
    sta gradient_max
    lda #0
    sta gradient_min+1
    sta gradient_max+1
gradient_sort:
    lda gradient_max
    sec
    sbc gradient_min
    lda gradient_max+1
    sbc gradient_min+1
    bcc pr_wide_auto_14
    jmp gradient_build
pr_wide_auto_14:
    ldx #1
gradient_swap:
    lda gradient_min,x
    pha
    lda gradient_max,x
    sta gradient_min,x
    pla
    sta gradient_max,x
    dex
    bpl gradient_swap
    jmp gradient_build

shade_native:
    lda shade_mode
    beq shade_native_normal
    lda gradient_mode
    bne shade_native_normal
    lda preview_mode
    ora brush_preview_drawing
    ora layer_erase
    bne shade_native_normal
    jsr layer_pixel_mask_address
    lda $d03b
    and layer_mask_bit
    beq shade_native_skip
    ldy #0
    lda (ptr),y
    ldx px
    pha
    txa
    and #1
    bne shade_native_low
    pla
    lsr a
    lsr a
    lsr a
    lsr a
    jmp shade_native_index
shade_native_low:
    pla
    and #15
shade_native_index:
    jsr shade_index
    bcs shade_native_skip
    sta ink
shade_native_normal:
    ldy #0
    clc
    rts
shade_native_skip:
    sec
    rts
