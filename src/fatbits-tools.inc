; Native drawing callbacks: document coordinates, independent REU coverage.
; Phase 1/2 draws/restores zoom feedback only; neither writes layer records.
fb_dot:
    jsr point_inside
    bcc fb_dot_done
    lda px
    sta fb_doc_x
    lda px+1
    sta fb_doc_x+1
    lda py
    sta fb_doc_y
    lda fb_phase
    beq fb_dab
    jsr fb_zoom_cell
    bcs fb_dot_done
    jsr fb_sample_doc
    lda fb_phase
    cmp #1
    bne fb_feedback_draw
    lda #15
    sta fb_color
fb_feedback_draw:
    jmp fb_draw_cell
fb_dot_done:
    rts
fb_dab:
    lda ui_custom_selected
    bne fb_wide_new_1
    jmp fb_pixel_dab
fb_wide_new_1:
    lda brush_valid
    bne fb_wide_new_2
    jmp fb_pixel_dab
fb_wide_new_2:
    jsr fb_brush_position
    lda fb_ink
    sta fb_stamp_ink
    lda #0
    sta brush_row
fb_stamp_row:
    jsr brush_cache_row
    lda #0
    sta brush_col
fb_stamp_pixel:
    ldy brush_col
    jsr cache_get
    sta fb_brush_color
    cmp brush_key
    bne fb_stamp_opaque
    lda brush_mode
    cmp #2
    bne fb_stamp_next
fb_stamp_opaque:
    lda fb_stamp_ink
    sta fb_ink
    lda fb_stroke_button
    cmp #2
    beq fb_stamp_coord
    lda brush_mode
    cmp #1
    beq fb_stamp_coord
    lda fb_brush_color
    sta fb_ink
fb_stamp_coord:
    lda fb_stamp_x
    clc
    adc brush_col
    sta fb_doc_x
    lda fb_stamp_x+1
    adc #0
    sta fb_doc_x+1
    cmp #1
    bcc fb_stamp_y_coord
    bne fb_stamp_next
    lda fb_doc_x
    cmp #64
    bcs fb_stamp_next
fb_stamp_y_coord:
    lda fb_stamp_y
    clc
    adc brush_row
    sta fb_doc_y
    lda fb_stamp_y_hi
    adc #0
    bne fb_stamp_next
    lda fb_doc_y
    cmp #200
    bcs fb_stamp_next
    sta fb_doc_y
    jsr fb_put_pixel
fb_stamp_next:
    inc brush_col
    lda brush_col
    cmp brush_width
    bne fb_stamp_pixel
    inc brush_row
    lda brush_row
    cmp brush_height
    beq pr_wide_auto_46
    jmp fb_stamp_row
pr_wide_auto_46:
    lda fb_stamp_ink
    sta fb_ink
    rts
fb_pixel_dab:
    jmp fb_put_pixel
; Filled geometry uses solid ink, rather than tiling the current brush.
fb_span:
    lda fill_row
    sta fb_doc_y
fb_span_row:
    lda fill_left
    sta fb_doc_x
    lda fill_left+1
    sta fb_doc_x+1
fb_span_pixel:
    jsr fb_put_pixel
    lda fb_doc_x
    cmp fill_right
    bne fb_span_next
    lda fb_doc_x+1
    cmp fill_right+1
    beq fb_span_row_done
fb_span_next:
    inc fb_doc_x
    bne fb_span_pixel
    inc fb_doc_x+1
    jmp fb_span_pixel
fb_span_row_done:
    lda fb_doc_y
    cmp fill_bottom
    bne fb_wide_new_3
    jmp fb_dot_done
fb_wide_new_3:
    inc fb_doc_y
    jmp fb_span_row
fb_dirty_reset:
    lda #0
    sta fb_changed
    sta fb_dirty_right
    sta fb_dirty_right+1
    sta fb_dirty_bottom
    ldx #151
fb_dirty_clear:
    sta $4400,x
    dex
    cpx #255
    bne fb_dirty_clear
    lda #255
    sta fb_dirty_left
    sta fb_dirty_left+1
    sta fb_dirty_top
    rts
fb_mark_cell:
    jsr fb_zoom_cell
    bcs fb_mark_done
    lda fb_cell_y
    asl a
    asl a
    sta fb_mark_index
    lda fb_cell_x
    lsr a
    lsr a
    lsr a
    clc
    adc fb_mark_index
    tax
    lda fb_cell_x
    and #7
    tay
    lda layer_mask_bits,y
    ora $4400,x
    sta $4400,x
fb_mark_done:
    rts
fb_finish_edit:
    lda fb_changed
    bne fb_finish_changed
    rts
fb_finish_changed:
    jsr layer_compose
    jsr fb_reference_dirty
    lda #0
    sta fb_update_y
fb_update_row:
    lda #0
    sta fb_update_x
fb_update_pixel:
    lda fb_update_y
    asl a
    asl a
    sta fb_mark_index
    lda fb_update_x
    lsr a
    lsr a
    lsr a
    clc
    adc fb_mark_index
    tax
    lda $4400,x
    bne fb_update_nonempty
    lda fb_update_x
    and #$f8
    clc
    adc #8
    sta fb_update_x
    jmp fb_update_column_test
fb_update_nonempty:
    lda fb_update_x
    and #7
    tay
    lda layer_mask_bits,y
    and $4400,x
    beq fb_update_next
    lda fb_update_x
    sta fb_cell_x
    clc
    adc fb_origin_x
    sta fb_doc_x
    lda fb_origin_x+1
    adc #0
    sta fb_doc_x+1
    lda fb_update_y
    sta fb_cell_y
    clc
    adc fb_origin_y
    sta fb_doc_y
    jsr fb_sample_doc
    jsr fb_draw_cell
fb_update_next:
    inc fb_update_x
fb_update_column_test:
    lda fb_update_x
    cmp fb_source_width
    bne fb_update_pixel
    inc fb_update_y
    lda fb_update_y
    cmp fb_source_height
    bne fb_update_row
    jmp fb_locator
; Refresh just the dirty packed reference rows, without per-pixel REU reads.
fb_reference_dirty:
    lda fb_dirty_left
    sec
    sbc fb_ref_x
    sta fb_partial_left
    lda fb_dirty_left+1
    sbc #0
    bmi fb_partial_left_zero
    beq fb_wide_dirty_0
    jmp fb_partial_done
fb_wide_dirty_0:
    lda fb_partial_left
    cmp #128
    bcc fb_wide_dirty_1
    jmp fb_partial_done
fb_wide_dirty_1:
    bcc fb_partial_left_ok
fb_partial_left_zero:
    lda #0
fb_partial_left_ok:
    lsr a
    sta fb_partial_left
    lda fb_dirty_right
    sec
    sbc fb_ref_x
    sta fb_partial_right
    lda fb_dirty_right+1
    sbc #0
    bpl fb_wide_dirty_2
    jmp fb_partial_done
fb_wide_dirty_2:
    bne fb_partial_right_max
    lda fb_partial_right
    cmp #128
    bcc fb_partial_right_ok
fb_partial_right_max:
    lda #127
fb_partial_right_ok:
    lsr a
    sec
    sbc fb_partial_left
    clc
    adc #1
    sta fb_partial_width
    lda fb_dirty_top
    sec
    sbc fb_ref_y
    bcs fb_partial_top_ok
    lda #0
fb_partial_top_ok:
    cmp #152
    bcc fb_wide_dirty_3
    jmp fb_partial_done
fb_wide_dirty_3:
    sta fb_partial_row
    lda fb_dirty_bottom
    sec
    sbc fb_ref_y
    bcc fb_partial_done
    cmp #152
    bcc fb_partial_bottom_ok
    lda #151
fb_partial_bottom_ok:
    sta fb_partial_bottom
fb_partial_row_loop:
    lda fb_partial_left
    asl a
    clc
    adc fb_ref_x
    sta fb_read_x
    lda #0
    adc #0
    sta fb_read_x+1
    lda fb_partial_row
    clc
    adc fb_ref_y
    sta fb_read_y
    lda fb_partial_width
    sta fb_length
    jsr fb_read_composite
    lda fb_partial_row
    clc
    adc #18
    tax
    lda row_lo,x
    clc
    adc #2
    clc
    adc fb_partial_left
    sta $d039
    lda row_hi,x
    adc canvas_base
    sta $d03a
    lda #0
    sta $d035
    sta $d036
    lda #1
    sta $d03f
    ldx #0
fb_partial_emit:
    lda $4100,x
    sta $d03b
    inx
    cpx fb_partial_width
    bne fb_partial_emit
    lda #0
    sta $d03f
    lda fb_partial_row
    cmp fb_partial_bottom
    beq fb_partial_done
    inc fb_partial_row
    jmp fb_partial_row_loop
fb_partial_done:
    rts
fb_zoom_cell:
    lda fb_doc_x
    sec
    sbc fb_origin_x
    sta fb_cell_x
    lda fb_doc_x+1
    sbc fb_origin_x+1
    bne fb_cell_outside
    lda fb_cell_x
    cmp fb_source_width
    bcs fb_cell_outside
    lda fb_doc_y
    sec
    sbc fb_origin_y
    sta fb_cell_y
    cmp fb_source_height
    bcs fb_cell_outside
    clc
    rts
fb_cell_outside:
    sec
    rts
; Keep the press-time ink and anchor until release; moving feedback is clean.
fb_shape_drag:
    lda fb_shape_active
    beq fb_shape_begin
    lda #2
    sta fb_phase
    jsr fb_draw_shape
    jmp fb_shape_endpoint
fb_shape_begin:
    jsr layer_can_paint
    bcc fb_shape_allowed
    rts
fb_shape_allowed:
    lda fb_doc_x
    sta anchor_x
    lda fb_doc_x+1
    sta anchor_x+1
    lda fb_doc_y
    sta anchor_y
    lda #1
    sta fb_shape_active
    jsr fb_set_ink
fb_shape_endpoint:
    jsr fb_map_pointer
    lda fb_doc_x
    sta end_x
    lda fb_doc_x+1
    sta end_x+1
    lda fb_doc_y
    sta end_y
    lda #1
    sta fb_phase
    jmp fb_draw_shape
fb_draw_shape:
    lda fb_phase
    beq fb_shape_commit_mode
    lda #1
fb_shape_commit_mode:
    sta preview_mode
    jsr draw_shape
    lda #0
    sta preview_mode
    rts
fb_shape_finish:
    lda fb_shape_active
    beq fb_shape_done
    lda #2
    sta fb_phase
    jsr fb_draw_shape
    lda #0
    sta fb_phase
    sta fb_shape_active
    jsr layer_can_paint
    bcs fb_shape_done
    jsr fb_dirty_reset
    jsr fb_draw_shape
    jmp fb_finish_edit
fb_cancel_shape:
    lda fb_shape_active
    beq fb_shape_done
    lda #2
    sta fb_phase
    jsr fb_draw_shape
    lda #0
    sta fb_phase
    sta fb_shape_active
fb_shape_done:
    rts
fb_set_ink:
    lda buttons
    and #1
    beq fb_ink_bg
    lda #1
    sta fb_stroke_button
    lda foreground
    jmp fb_ink_save
fb_ink_bg:
    lda #2
    sta fb_stroke_button
    lda background
fb_ink_save:
    sta fb_ink
    sta ink
    lda fb_stroke_button
    and #2
    sta shade_direction
    rts
fb_tool_key:
    lda fb_key
    sec
    sbc #19
    tax
    lda fb_tool_ids,x
    sta fb_new_tool
    cpx #2
    bcc fb_tool_choose
    cpx #5
    bcs fb_tool_choose
    jsr key_shift
    bne fb_tool_choose
    inc fb_new_tool
    lda fb_new_tool
    cmp #7
    bcc fb_tool_choose
    clc
    adc #2
    sta fb_new_tool
fb_tool_choose:
    jsr fb_hover_hide
    jsr fb_cancel_shape
    lda fb_new_tool
    cmp #1
    bne fb_tool_selected
    lda brush_valid
    beq fb_shape_done
    lda #1
    sta ui_custom_selected
fb_tool_selected:
    lda fb_new_tool
    sta tool
    cmp #0
    bne fb_tool_keep_custom
    sta ui_custom_selected
fb_tool_keep_custom:
    lda #0
    sta fb_path_active
    sta fb_stroke
    jsr fb_controls
    rts
fb_tool_ids: .byte 0,3,4,6,7,1
fb_new_tool: .byte 0
fb_phase: .byte 0
fb_shape_active: .byte 0
fb_changed: .byte 0
fb_stamp_x: .word 0
fb_stamp_y: .byte 0
fb_stamp_y_hi: .byte 0
fb_stamp_ink: .byte 0
fb_brush_color: .byte 0
fb_dirty_left: .word 0
fb_dirty_right: .word 0
fb_dirty_top: .byte 0
fb_dirty_bottom: .byte 0
fb_update_x: .word 0
fb_update_y: .byte 0

; Supported toolbox cells retain their normal DPaint diagonal fill selection.
fb_tool_click:
    lda pointer_y
    cmp #27
    bcc fb_tool_click_done
    cmp #34
    bcs fb_tool_icon_test
    lda pointer_x
    cmp #54
    bcc fb_tool_click_done
    lda #1
    sta fb_new_tool
    jmp fb_tool_choose
fb_tool_icon_test:
    sec
    sbc #38
    bcc fb_tool_click_done
    ldx #0
fb_tool_icon_row:
    cmp #12
    bcc fb_tool_icon_col
    sbc #12
    inx
    inx
    cpx #10
    bcs fb_tool_click_done
    bcc fb_tool_icon_row
fb_tool_icon_col:
    sta ui_click_y
    lda pointer_x
    sec
    sbc #24
    cmp #20
    bcc fb_tool_icon_index
    sbc #20
    inx
fb_tool_icon_index:
    sta ui_click_x
    cpx #1
    bcc fb_tool_pen
    beq fb_tool_pen
    cpx #2
    beq fb_tool_icon_plain
    cpx #6
    bcc fb_tool_click_done
    cpx #9
    bcs fb_tool_click_done
    lda ui_click_y
    asl a
    clc
    adc ui_click_x
    cmp #20
    bcc fb_tool_icon_plain
    lda ui_icon_filled,x
    bne fb_tool_icon_select
fb_tool_icon_plain:
    lda ui_icon_tools,x
fb_tool_icon_select:
    sta fb_new_tool
    jsr fb_tool_choose
    lda #1
    sta fb_block_buttons
fb_tool_click_done:
    rts
fb_tool_pen:
    lda #0
    beq fb_tool_icon_select

fb_mode_key:
    jsr key_shift
    beq fb_mode_color
    lda #0
    beq fb_mode_save
fb_mode_color:
    lda #1
    bne fb_mode_save
fb_replace_key:
    lda #2
fb_mode_save:
    sta brush_mode
    lda #0
    sta shade_mode
    jmp fb_controls
; Lightweight zoom-space brush footprint. No document or undo writes.
fb_hover_update:
    lda buttons
    ora fb_busy
    beq fb_wide_hover_0
    jmp fb_hover_hide
fb_wide_hover_0:
    lda fb_view_ready
    bne fb_wide_hover_1
    jmp fb_hover_hide
fb_wide_hover_1:
    lda tool
    cmp #3
    bcc fb_wide_hover_2
    jmp fb_hover_hide
fb_wide_hover_2:
    lda ui_custom_selected
    bne fb_wide_hover_3
    jmp fb_hover_hide
fb_wide_hover_3:
    lda brush_valid
    bne fb_wide_hover_4
    jmp fb_hover_hide
fb_wide_hover_4:
    jsr fb_map_pointer
    cmp #2
    beq pr_wide_auto_48
    jmp fb_hover_hide
pr_wide_auto_48:
    lda fb_hover_active
    beq fb_hover_move
    lda fb_doc_x
    cmp fb_hover_x
    bne fb_hover_move
    lda fb_doc_x+1
    cmp fb_hover_x+1
    bne fb_hover_move
    lda fb_doc_y
    cmp fb_hover_hot_y
    bne fb_wide_hover_5
    jmp fb_hover_done
fb_wide_hover_5:
fb_hover_move:
    jsr fb_hover_hide
    jsr fb_map_pointer
    lda fb_doc_x
    sta fb_hover_x
    lda fb_doc_x+1
    sta fb_hover_x+1
    lda fb_doc_y
    sta fb_hover_hot_y
    jsr fb_brush_position
    lda fb_stamp_x
    clc
    adc brush_width
    sta end_x
    lda fb_stamp_x+1
    adc #0
    sta end_x+1
    lda end_x
    bne fb_hover_end_low
    dec end_x+1
fb_hover_end_low:
    dec end_x
    lda end_x+1
    beq fb_hover_x_start
    lda end_x
    cmp #64
    bcc fb_hover_x_start
    lda #63
    sta end_x
fb_hover_x_start:
    lda fb_stamp_x
    sta anchor_x
    lda fb_stamp_x+1
    sta anchor_x+1
    bpl fb_hover_y
    lda #0
    sta anchor_x
    sta anchor_x+1
fb_hover_y:
    lda fb_stamp_y
    clc
    adc brush_height
    sta end_y
    lda fb_stamp_y_hi
    adc #0
    bne fb_hover_y_clip
    lda end_y
    beq fb_hover_y_clip
    sec
    sbc #1
    cmp #200
    bcc fb_hover_y_ready
fb_hover_y_clip:
    lda #199
fb_hover_y_ready:
    sta end_y
    lda fb_stamp_y
    sta anchor_y
    lda fb_stamp_y_hi
    bpl fb_hover_y_start
    lda #0
    sta anchor_y
fb_hover_y_start:
    lda #1
    sta fb_hover_active
    sta fb_phase
    jmp fb_hover_draw
fb_hover_hide:
    lda fb_hover_active
    beq fb_hover_done
    lda #0
    sta fb_hover_active
    lda #2
    sta fb_phase
fb_hover_draw:
    lda tool
    pha
    lda #4
    sta tool
    jsr fb_draw_shape
    pla
    sta tool
    lda #0
    sta fb_phase
fb_hover_done:
    rts
fb_hover_active: .byte 0
fb_hover_x: .word 0
fb_hover_hot_y: .byte 0

fb_mark_index: .byte 0
fb_partial_left: .byte 0
fb_partial_right: .byte 0
fb_partial_width: .byte 0
fb_partial_row: .byte 0
fb_partial_bottom: .byte 0

fb_gradient_point:
    lda px
    sta fb_doc_x
    lda px+1
    sta fb_doc_x+1
    lda py
    sta fb_doc_y
    lda ink
    sta fb_ink
    jmp fb_put_pixel

fb_brush_position:
    lda fb_doc_x
    sec
    sbc brush_hx
    sta fb_stamp_x
    lda fb_doc_x+1
    sbc #0
    sta fb_stamp_x+1
    lda fb_doc_y
    sec
    sbc brush_hy
    sta fb_stamp_y
    lda #0
    sbc #0
    sta fb_stamp_y_hi
    rts
